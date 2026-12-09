# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Review helpers (the step that makes or breaks a video):
   python -m studio.review sheets <slug> [ids]   contact sheets of every clip with 'wanted vs got' labels -> projects/<slug>/rv_N.jpg
   python -m studio.review lines  <slug> [ids]   LINE CHECK: 3 frames per shot (start / middle / end) + the exact words spoken over it
                                                 -> projects/<slug>/lines_N.jpg and lines.txt; every frame must show what those words name
   python -m studio.review split  <slug> [ids] [--agents N] [--new-round]   TEAM REVIEW: scores every shot once, deals the line
                                                 check into batches (one per 40 shots or fewer - a small round gets ONE agent -,
                                                 all agents at once) -> review/b<N>_*.jpg + b<N>.prompt.md. The stop rule in code:
                                                 a 3rd full split (no ids) of the same plan is refused - one line says why - unless
                                                 the member asks for another full round: --new-round
   python -m studio.review merge  <slug>         the agents' review/b<N>.result.json -> review/misses.json: every miss with how bad
                                                 (hard / soft), the agent's search words and its route (redo / rushes /
                                                 hardmiss: a hard miss on an extinct animal's line - footage round 3, gap 32)
   python -m studio.review redo   <slug> [ids] [--hard] [--plan-only] [--detach]   the misses get NEW footage: the agent's search
                                                 words first, the old video avoided for good, then the fetch of just those shots (a
                                                 long one with --detach: its own process, output in projects/<slug>/redo.log; a redo
                                                 that stopped carries on at the next `redo` - review/redo_run.json: its finished shots
                                                 kept, only the rest fetched) - a shot where nothing better comes KEEPS its old clip
                                                 (never a card in its place); --hard = the named shots are clear rejects (a talking
                                                 head, text, a slide, black).
                                                 The review's verdict goes with each shot (plan "miss_why"): the videos earlier fetches
                                                 refused for a burnt-in mark / a slide / a still and the uploads of channels the review
                                                 refused for a burnt-in mark are avoided before any try, and a new clip that repeats the
                                                 refused problem (that mark or slide - no exemption -, the same picture from another site,
                                                 a refused channel, a soft miss's lower score or any gate refusal) gets its old clip
                                                 back - those shots are searched once more, never a 3rd time. A shot with NO footage
                                                 gets the searches a reviewer would write (its names, its town's state, its must_show)
   python -m studio.review agents <slug>         the page's automatic footage check without Gemini: split + headless Claude agents
                                                 (studio.headless) + merge -> "QCRESULT {id: why}" (app/jobs.py auto_qc)
   python -m studio.review fill   <slug> <ids>   fill bad / empty shots with what the job holds that shows THEIR line: the subject's
                                                 own photo (pool_photos, picture check >= POOL_FILL_MIN), else an on-topic clip whose
                                                 picture check for the target's words is >= FILL_MIN - the best pairs first (never more
                                                 than 2 uses per clip; long shots split into 2 cuts when both get one; a shot nothing
                                                 fits keeps its old one; a plan card is left out); each filled shot gets its OWN copy
                                                 of the clip (media/shot_<id>.<ext>), never another shot's file
   python -m studio.review hardmiss <slug> [ids] the hard misses still wrong after the review (its 2nd look): fill first, then for
                                                 each shot fill could not place ONE agent picks, in this order: a real moment of the
                                                 video's own films (pool/), a full-screen device of the request's style (a map, a
                                                 chart, a timeline, a document page, a quote), a text card only as the last resort
                                                 (max(3, 3 % of the shots) per video) -> review/cards.todo.json + cards.prompt.md
                                                 (the agent writes review/cards.result.json)
   python -m studio.review cards <slug> [file]   apply the agent's answer, every row checked: a pick goes to studio.rushes place
                                                 (recorded in pool/picks.json once cut; a fetch of the project running: the shot's
                                                 next row now, a pick with none waits), a device through the graphics merge's
                                                 template checks, a text card as before within the cap (a shot with no file at all
                                                 counts as one: hf_build draws it so); a device / card shot leaves pool/picks.json;
                                                 a refused row is printed with why (its shot keeps its clip) - plan_before_cards.json
                                                 / sources_before_cards.json once
EFFORT (studio/effort.py, the member's choice: job.json options.effort): Full = everything above, today's process. Faster = round 1's
prompt asks one more field ("near": the named subject IS on screen, only the moment / part / angle is off - a soft miss), redo keeps
those clips (review/near.json) and redoes every other miss as on Full, and the 2nd look of the changed shots is ONE batch (one agent,
Full's prompt: nothing is redone after it) - Full the same since 2026-11-28: one reviewer per 40 shots on every round.
Every step that starts agents writes the ledger (projects/<slug>/effort.json).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import collections, contextlib, copy, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from PIL import Image, ImageDraw, ImageFile, ImageFont

# the assembly line (studio/assembly.py) reviews one PART of the video while the next parts still download: each part keeps its own
# review files in review/<SUB>/ (batches, misses, the redo's marks, cards) - "" = review/ itself, every command as before.
# BESIDE_FETCH: fill / cards of a finished part may run while a fetch downloads the other parts (sources.json is merged, studio.srcjson)
SUB = os.environ.get("RONA_REVIEW_SUB", "")
BESIDE_FETCH = False
FETCH_WHAT = "footage fetch (studio.fetch)"         # (studio.fetch's lock holder name)


def _rvrel():
    return os.path.join("review", SUB) if SUB else "review"


def _rv(root):
    return os.path.join(root, _rvrel())


def _guard(slug, doing):
    from studio import joblock
    joblock.guard_plan(slug, doing, allow=(FETCH_WHAT,) if BESIDE_FETCH else ())


def _ff():
    """folder holding ffmpeg/ffprobe: PATH first (Mac, Linux, most Windows setups), else the winget folder on Windows"""
    import shutil
    p = shutil.which("ffprobe")
    if p:
        return os.path.dirname(p)
    return glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg*\bin"))[0]


def sheets(slug, ids=None):
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    S = {s["id"]: s for s in plan["shots"]}
    ids = ids or [s["id"] for s in plan["shots"]]
    f1 = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts", "Montserrat-Bold.ttf"), 15); f2 = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts", "Montserrat-Medium.ttf"), 13)
    TW, TH, LB = 320, 180, 34
    empty = [i for i in ids if not reg.get(str(i), {}).get("file")]
    for n, k in enumerate(range(0, len(ids), 20), 1):
        ch = ids[k:k + 20]
        sh = Image.new("RGB", (5 * TW, 4 * (TH + LB)), (14, 14, 14)); d = ImageDraw.Draw(sh)
        for q, i in enumerate(ch):
            x, y = (q % 5) * TW, (q // 5) * (TH + LB); e = reg.get(str(i), {}); p = os.path.join(root, "_thumbs", f"{i}.jpg")
            if os.path.exists(p) and e.get("file"):
                sh.paste(Image.open(p).convert("RGB").resize((TW, TH)), (x, y))
            tag = f"{i}" + (" PHOTO" if e.get("kind") == "image" else "")
            d.rectangle([x, y, x + 90, y + 22], fill=(245, 200, 0)); d.text((x + 4, y + 2), tag, fill=(0, 0, 0), font=f1)
            d.text((x + 3, y + TH + 2), (S[i].get("must_show") or "")[:44], fill=(255, 255, 120), font=f2)
            d.text((x + 3, y + TH + 17), (e.get("title") or "")[:46], fill=(160, 200, 255), font=f2)
        sh.save(os.path.join(root, f"rv_{n}.jpg"), quality=80)
    print(f"[review] {n} sheets in {root}; shots without footage: {empty}")
    print("  look for: talking heads, slides/text, game/screen captures, namesakes (a brand that is also a place / person), duplicates")


def _scorer(root):
    """picture-check score of a shot, cached: reuses the score fetch already saved in sources.json ("match") and keeps every
    computed one in projects/<slug>/gate_cache.json (file + size + mtime + wanted text) - re-runs only score new / changed shots"""
    from studio import gate as G, vlang as VL
    lang = VL.video_lang(root)                       # (2026-11-16, bug mwf3kh6m: a non-English video - the fetch's words, gate.wanted)
    cp = os.path.join(root, "gate_cache.json")
    try:
        cache = json.load(open(cp, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    def _key(s, f):
        want = G.wanted(s, lang)
        if not (f and os.path.exists(f) and want):
            return None, want
        st = os.stat(f)
        return f"{os.path.relpath(f, root)}|{st.st_size}|{int(st.st_mtime)}|{'/'.join(want)}", want

    def need(s, e, f):
        """True when this shot needs the model (no cached / fetch score)"""
        key, _ = _key(s, f)
        return bool(key) and key not in cache and not (e.get("match") is not None and e.get("query") not in (None, "hand-cut"))

    def score(s, e, f):
        key, want = _key(s, f)
        if not key:
            return None
        if key in cache:
            return cache[key]
        if e.get("match") is not None and e.get("query") not in (None, "hand-cut"):
            sc = float(e["match"])                                     # scored by fetch when it downloaded this clip
        else:
            sc = G.score(f, want)
        if sc is not None:
            cache[key] = round(float(sc), 5)
            json.dump(cache, open(cp, "w", encoding="utf-8"))
        return sc
    score.need = need
    return score


def _red(plan, slug):
    """the picture-check score below which a row is red ("likely miss"): gate.MIN_MATCH; a commentary video (movie / comic / game
    explainer) gate.MIN_MATCH_WORK, as fetch uses there - the picture check does not know the work's characters, so the official
    footage itself scores low"""
    from studio import gate as G, commentary as CM
    return G.MIN_MATCH_WORK if CM.for_plan(plan, slug)[0] else G.MIN_MATCH


def _seen(e, f):
    """the clip a reviewer looked at: platform, video / title, window, file + the file's size and mtime (s). A redo later skips a
    miss whose shot holds another clip now (fixed by hand, redone already) - its new clip was never reviewed"""
    e = e or {}
    try:
        st = os.stat(f) if f else None
    except OSError:
        st = None
    return [e.get("platform"), e.get("id") or e.get("title") or e.get("url"), e.get("from"), e.get("to"), e.get("file"),
            [st.st_size, int(st.st_mtime)] if st else None]


def _seen_now(root, e):
    """_seen of a shot's CURRENT sources.json entry"""
    return _seen(e, os.path.join(root, e["file"]) if (e or {}).get("file") else None)


def _same_clip(a, b, stats=True):
    """two _seen records name the same clip: platform, video / title, window (+ size and mtime) - the file NAME may differ (a
    review-fill shot a redo gave its own copy: the same bytes, copied with their time); stats=False: the entry fields only"""
    if a is None or b is None:
        return a == b
    a, b = list(a), list(b)
    return a[:4] == b[:4] and (not stats or a[5:] == b[5:])


LINE_TW, LINE_TH = 300, 169


def _end(root, a):
    """end of the LAST shot = end of the voice-over (+0.4 s like the renderer); it was start + 6 s, so a shorter last clip
    gave an 'end' frame past its last frame (ffmpeg error, empty tile on the sheet)"""
    try:
        W = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
        return max(a + 0.5, float(W["duration"]) + 0.4)
    except (OSError, ValueError, KeyError, TypeError):
        return a + 6


def _webcard(s, e):
    """a website card: a web page (sources.json "platform": "web") hf_build draws as a card that zooms in (not a shot's own "layout":
    "full") - the page the plan named, a page of text by design; the line check's 3rd tile is what it shows at the END of its zoom"""
    if (e or {}).get("platform") != "web" or not (e or {}).get("file"):
        return False
    from studio import stillmotion as SM
    return SM.layout_of(s or {}, e) == "inset"


def _frame_out(tmp, sid, j, f, t):
    """a line-check frame's cache file: named by the shot AND its clip + time - a fill / reuse can point a shot at an OLDER file of
    another shot (or move its window): a name by shot id alone kept showing the clip it had before (test 2026-11-05)"""
    import hashlib
    return os.path.join(tmp, f"{sid}_{j}_{hashlib.md5(f'{os.path.abspath(f)}|{t:.2f}'.encode()).hexdigest()[:8]}.jpg")


def _frame_jobs(root, shots, reg, ids=None):
    """(clip, time, out path) of every line-check frame (start / middle / end of what is SEEN) - shared by lines() and split()"""
    tmp = os.path.join(root, "_lines_tmp"); os.makedirs(tmp, exist_ok=True); jobs = []
    for k, s in enumerate(shots):
        if ids is not None and s["id"] not in ids:
            continue
        e = reg.get(str(s["id"]), {})
        if e.get("kind") == "image" or not e.get("file"):
            continue
        f = os.path.join(root, e["file"])
        if not os.path.exists(f):
            continue
        a = s["start"]; b = shots[k + 1]["start"] if k + 1 < len(shots) else _end(root, a)
        for j, frac in enumerate((0.08, 0.5, 0.92)):
            t = max(0.05, min((b - a) * frac, b - a - 0.12))
            jobs.append((f, t, _frame_out(tmp, s["id"], j, f, t)))
    return jobs


def _grab_frames(jobs):
    """extract the line-check frames in parallel (one ffmpeg per frame was run one after another); cached until the clip changes"""
    from concurrent.futures import ThreadPoolExecutor
    ff = os.path.join(_ff(), "ffmpeg")

    def one(job):
        f, t, out = job
        if not (os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f)):
            subprocess.run([ff, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", f"scale={LINE_TW}:{LINE_TH},format=yuvj420p", out])   # (full range: mjpeg refuses some limited-range sources - test 9)
    with ThreadPoolExecutor(min(8, os.cpu_count() or 4)) as ex:
        list(ex.map(one, jobs))


# 2026-11-22 handoff item 1 (bug mwq3d8sq, an 8-min War Tech video): `review split` crashed on cut-off JPEGs the fetch had saved (a
# download cut short, a save stopped half-way - fetch writes its pictures whole since). Such a picture is read as far as it goes (PIL's
# LOAD_TRUNCATED_IMAGES, for that one read): its lost rows come out flat at its bottom, one colour each. CUT_OK of its height lost at
# most = still the picture, drawn as it is; more, or a file with no picture in it at all, = UNREAD: its sheet cell says so and it is a
# hard miss (review/unread.json - split lists it, merge adds it whatever its reviewer says, like a shot with no footage).
# Only a picture stored top to bottom in one pass (a baseline JPEG - an MPO too: a phone's JPEG with a 2nd picture inside - or a PNG
# that is not interlaced) loses its rows that way. A cut-off PROGRESSIVE JPEG (common on the web, mozjpeg's default - the fetch keeps
# Commons / Openverse bytes as they came) covers the whole frame from its first pass on: what it lost is detail everywhere, never a flat
# row (the split's review: one missing 80 % of its bytes was kept, normal on its sheet tile, blurry at full size). So it, an interlaced
# PNG or GIF, a BMP (stored bottom-up) and any other format are UNREAD whenever they are cut off at all - their loss has no measure
# here, and a picture nobody can judge is never passed
CUT_OK = 0.02
UNREAD = "picture unreadable - re-fetch"
UNREAD_FILE = "unread.json"
_CUT_LOCK = threading.Lock()       # (LOAD_TRUNCATED_IMAGES is one switch for the whole process: on for one read at a time, then back -
#                                    never on while another read here means to be strict)


def _picture(f):
    """a picture file as RGB, or None when it cannot be read (a cut-off one: when more than CUT_OK of its height was lost - or any of
    it, when it is not stored top to bottom in one pass)"""
    with _CUT_LOCK:
        try:
            with Image.open(f) as src:
                return src.convert("RGB")
        except Exception:                               # noqa: BLE001 - cut off / broken: read as far as it goes below
            pass
        was, ImageFile.LOAD_TRUNCATED_IMAGES = ImageFile.LOAD_TRUNCATED_IMAGES, True
        try:
            with Image.open(f) as src:
                if src.format not in ("JPEG", "MPO", "PNG") or any(src.info.get(k) for k in ("progressive", "progression", "interlace")):
                    return None                         # (in passes, bottom-up or another format: no flat rows to count - UNREAD)
                im = src.convert("RGB")
        except Exception:                               # noqa: BLE001 - no picture in it at all (its header cut, not a picture)
            return None
        finally:
            ImageFile.LOAD_TRUNCATED_IMAGES = was
    w, h = im.size
    lost = 0
    while lost < h and all(a == b for a, b in im.crop((0, h - 1 - lost, w, h - lost)).getextrema()):
        lost += 1
    return im if lost <= CUT_OK * h else None


def lines(slug, ids=None, prefix="lines", order=None):
    """Line check: for every shot, 3 frames (start / middle / end of what is SEEN) next to the words spoken over it.
    The question for each row: does every frame show exactly the thing those words name? If not, replace the shot."""
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    W = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    words = W["words"] if isinstance(W, dict) else W
    shots = plan["shots"]; ids = set(ids or [s["id"] for s in shots])
    pre = order or {}                                                  # split(): scores already computed (one model load)
    score = _scorer(root)
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts")
    f1 = ImageFont.truetype(os.path.join(base, "Montserrat-Bold.ttf"), 17); f2 = ImageFont.truetype(os.path.join(base, "Montserrat-Medium.ttf"), 19)
    ff = os.path.join(_ff(), "ffmpeg")
    TW, TH, TXT = 300, 169, 560
    thr = _red(plan, slug)                                             # (a commentary video: the work's own footage is never red)
    rows, txt, scores = [], [], {}
    wspan = None                                                       # (the web cards' spans: webcard.spans, as hf_build reads them)
    for k, s in enumerate(shots):
        if s["id"] not in ids:
            continue
        a = s["start"]; b = shots[k + 1]["start"] if k + 1 < len(shots) else _end(root, a)
        said = " ".join(w.get("w", w.get("word", "")) for w in words if a - 0.05 <= w.get("s", w.get("start", 0)) < b).strip()
        e = reg.get(str(s["id"]), {}); f = os.path.join(root, e["file"]) if e.get("file") else None
        sc = None
        if _webcard(s, e):                                             # a website card: the page the plan named - no picture-check
            if wspan is None:                                          # score (a page of text is no "likely miss"); its 3rd tile =
                from studio import webcard as WC                       # the end of its zoom, zoomed or not as the render decides
                wspan = WC.spans(root, shots, _end(root, shots[-1]["start"]))   # (webcard.zooms on its span - never on a lead-in)
        elif s["id"] in pre:
            sc = pre[s["id"]]; scores[s["id"]] = sc
        else:
            sc = score(s, e, f)
            if sc is not None:
                scores[s["id"]] = sc
        flag = "" if sc is None else (f"  match {sc:.3f}" + ("  <- LIKELY MISS" if sc < thr else ""))
        rows.append((s, a, b, said, e, f)); txt.append(f"{s['id']:>4} {a:7.1f}-{b:7.1f}  [{e.get('kind', '-')}] "
                                                       f"{REUP_TAG if e.get('reupload') else ''}{e.get('title', '')[:50]}{flag}\n      SAID: {said}")
    if order is not None:                                              # a review batch: likely misses first
        rows.sort(key=lambda r: scores.get(r[0]["id"], 1))
    if prefix == "lines":
        open(os.path.join(root, "lines.txt"), "w", encoding="utf-8").write("\n".join(txt))
    # (2026-12-07, round 5: "asked" - each shot's ask as this file is written, "" for none: in a review batch, the ask its look
    # is dealt; merge puts it on the shot's row, and _rows_before hands that row to a named redo only while the ask is the same)
    json.dump({str(r[0]["id"]): {"a": round(r[1], 2), "b": round(r[2], 2), "said": r[3], "title": r[4].get("title", ""),
                                 **({"reupload": True} if r[4].get("reupload") else {}),
                                 "score": None if scores.get(r[0]["id"]) is None else round(scores[r[0]["id"]], 4),
                                 "seen": _seen(r[4], r[5]),
                                 "asked": r[0].get("must_show") or ""} for r in rows},
              open(os.path.join(root, prefix + ".json"), "w", encoding="utf-8"), indent=1)
    tmp = os.path.join(root, "_lines_tmp"); os.makedirs(tmp, exist_ok=True)
    _grab_frames(_frame_jobs(root, shots, reg, ids))                   # all frames at once (cached: split() already made them)
    per, unread = 8, []
    for n, c in enumerate(range(0, len(rows), per), 1):
        sh = Image.new("RGB", (3 * TW + TXT, per * (TH + 6)), (14, 14, 14)); d = ImageDraw.Draw(sh)
        for q, (s, a, b, said, e, f) in enumerate(rows[c:c + per]):
            y = q * (TH + 6)
            pic = _picture(f) if e.get("kind") == "image" and f and os.path.exists(f) else None   # (one read a row, not one a tile)
            for j, frac in enumerate((0.08, 0.5, 0.92)):
                if not f or not os.path.exists(f):
                    continue
                if e.get("kind") == "image":
                    if pic is None:
                        continue
                    im = pic
                    if j == 2 and _webcard(s, e):                    # a website card: its 3rd tile = what the card shows at the
                        from studio import webcard as WC             # end of its zoom (2026-11-16: shot 38's cut words were on no
                        box = WC.end_box(f, s.get("focus"), s.get("zoom"), (wspan or {}).get(s["id"], b - a))   # sheet)
                        im = im.crop(box) if box else im
                else:
                    t = max(0.05, min((b - a) * frac, b - a - 0.12))
                    out = _frame_out(tmp, s["id"], j, f, t)
                    if not (os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f)):   # frames cached until the clip changes
                        subprocess.run([ff, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", f"scale={TW}:{TH},format=yuvj420p", out])
                    if not os.path.exists(out):
                        continue
                    im = _picture(out)
                    if im is None:                                     # (a frame a stopped run cut off: grabbed again next time)
                        with contextlib.suppress(OSError):
                            os.remove(out)
                        continue
                sh.paste(im.resize((TW, TH)), (j * TW, y))
            if pic is None and e.get("kind") == "image" and f and os.path.exists(f):   # (a cut-off / broken picture: UNREAD)
                unread.append(s["id"])
                d.text((3 * TW // 2, y + TH // 2), UNREAD, fill=(255, 90, 90), font=f2, anchor="mm")
            d.rectangle([0, y, 70, y + 22], fill=(245, 200, 0)); d.text((4, y + 2), str(s["id"]), fill=(0, 0, 0), font=f1)
            sc = scores.get(s["id"])
            if sc is not None:                                         # picture-check score (studio.gate): red = likely miss
                d.rectangle([72, y, 200, y + 22], fill=(220, 40, 40) if sc < thr else (40, 140, 60))
                d.text((76, y + 2), f"match {sc:.3f}", fill=(255, 255, 255), font=f1)
            x0 = 3 * TW + 12; line, yy = "", y + 6
            for w in ("SAID: " + said).split():
                if d.textlength(line + " " + w, font=f2) > TXT - 24:
                    d.text((x0, yy), line, fill=(255, 255, 140), font=f2); yy += 24; line = w
                else:
                    line = (line + " " + w).strip()
            d.text((x0, yy), line, fill=(255, 255, 140), font=f2)
            d.text((x0, y + TH - 24), ((REUP_TAG if e.get("reupload") else "") + (e.get("title") or ""))[:52], fill=(160, 200, 255),
                   font=f1)                                    # (RE-UPLOAD: its burnt-in subtitles are its uploader's - RULES_WORK)
        sh.save(os.path.join(root, f"{prefix}_{n}.jpg"), quality=82)
    print(f"[review] line check: {len(rows)} shots -> {root}/{prefix}_*.jpg + {prefix}.json")
    if prefix != "lines":
        return n, scores
    miss = sorted((sc, i) for i, sc in scores.items() if sc is not None and sc < thr)
    if miss:
        print(f"  picture check: {len(miss)} likely misses (red on the sheets) - check these first: " + ", ".join(str(i) for _, i in miss))
    if unread:
        print(f"  {UNREAD} ({len(unread)}: the file is cut off or broken - replace it like a miss): " + ", ".join(map(str, unread)))
    from studio import progress
    progress.set(slug, "linecheck", 30, f"{len(rows)} shots on {n} sheets - checking each line")
    print("  for EVERY row: do all 3 frames show exactly what the SAID words name (the named ship, person, place, part, number)?")
    print("  no -> replace it (studio.rushes for the real subject, a real photo, or a map / name card) - never generic filler")
    web = [r[0]["id"] for r in rows if _webcard(r[0], r[4])]
    if web:                                                            # (2026-11-16 review: RULES_WEB, as the team's agents read it)
        print(f"  website cards ({','.join(map(str, web))}): the page the plan named - judge only the 3rd frame, the end of the card's "
              f"zoom: a word / line cut at its edge or no text in it -> \"zoom\": 1.0 on that shot in plan.json (the whole page)")


# ------------------------------------------------------------------ team review: the line check split across parallel agents
# One template for the console's agents (they write their result file) and the studio's headless ones (they answer the JSON).
# Every miss says how bad it is (severity: a hard miss may take a clean library clip in a redo, a soft one keeps its old clip over
# generic stock) and what to search instead (queries: `review redo` puts them first). The reject list includes what the page's
# Gemini check flagged and the agents' prompt lacked (watermark / channel banner, title card / slate / disclaimer, slide / diagram /
# screen recording). Since the token savers' S5 (2026-11-28) the chat never looks again at a sheet its agents covered, so the list
# also names the one thing of the make-video pitfall "Round 2, redo" no other rule had: a picture repeated inside another clip's
# frame (the gate's hash finds one inside black bars, not after a zoom / pan - fetch.py's C gap 4 limit; 2026-12-02) - within one
# reviewer's own sheets (its batch / part; a 2nd look holds only the redone shots).
REVIEW_AGENT = "review-batch"      # the console's batch agent (.claude/agents/review-batch.md, 2026-11-15): Sonnet without CLAUDE.md
CARD_AGENT = "card-picker"         # the hard misses' card agent (.claude/agents/card-picker.md, 2026-11-28): Sonnet without CLAUDE.md
AGENT_PROMPT = """You review footage for a video. Project: projects/{slug}. Your batch: {batch} ({n} shots, ids {ids}).
Read ALL these sheets in ONE message (one Read call per sheet, all in the same message; open no other file), then look at EVERY
row (3 frames per shot: start / middle / end + the words spoken over it):
{sheets}
{rules}
Every miss also gets:
- "severity": "hard" = {hard}; "soft" = {soft}.
- "queries": 2-3 YouTube searches for what the line needs - {queries}.
{out}"""

RULES = """Rows are sorted likely-misses first (red "match" score = the picture check thinks the frames do not show the line; green is NOT a pass on
its own). For each shot answer one question: do ALL 3 frames show exactly what the SAID words name - the named product / person /
place / part / number, not a similar one, not mood filler? Also reject: talking heads / presenters, burnt-in text or subtitles, logos,
a watermark or channel banner (a stock site's preview mark too - VIDEOHIVE, ENVATO, POND5, SHUTTERSTOCK, STORYBLOCKS, MOTION ARRAY,
ADOBE STOCK, iSTOCK, GETTY IMAGES ..., often faint or see-through across the middle), an ad / promo banner (a seller's, broker's or
travel agency's overlay, a price, a phone number or a website on the picture), a sponsor segment of another creator's video (a
product held up next to a QR code, a discount link, "X% off"), a title card / intro slate / disclaimer,
a slide / diagram / screen recording, a text-only screen (a list of book / chapter titles,
a "to download this video click the link below" screen), game / screen captures, black frames, the same clip twice in a row,
a picture already shown on another row of these sheets, repeated inside this clip's frame.
EXCEPT the subject's OWN mark on its OWN footage: the port's / brand's / company's logo or name in the corner of its official
film (the line names that port / brand / company) is the right picture - NOT a miss (test 8: three official Tanger Med films were
refused for their "TANGER MED" logo). Another channel's watermark, a re-uploader's banner or burnt-in captions still are."""
HARD = ("a talking head / presenter, burnt-in text or subtitles, a logo / watermark / channel banner (a stock site's preview mark "
        "too: videohive, envato, pond5, shutterstock ...), an ad / promo banner (seller, "
        "broker, travel agency, a price / phone number / website on the picture), another video's sponsor segment (QR code, "
        "discount link, '% off'), a title card / slate / disclaimer, "
        "a slide / diagram / screen or game capture, a text-only screen (a chapter list, a 'click the link below' download screen), "
        "a black frame, or ANOTHER named subject than the one said (another ship / person / place / model)")
SOFT = "the right kind of thing but not exactly what is said (a similar model, a generic view, mood filler)"
QUERIES = ("the exact names / numbers the line says{subj}, 2-6 words each, no stock words (b-roll, 4k, footage, stock, drone, no "
           "copyright)")

# movie / comic / anime / game explainers (studio.commentary): the footage IS the work - its title logo, a character's close-up, a
# lettered comic panel are the RIGHT picture there (qc_gemini's PROMPT_WORK rules); generic stock is the miss
# a commentary video's re-upload on the review sheet (sources.json "reupload": true - 2026-11-18 review: the reviewer saw no channel,
# so it refused an official channel's own subtitled upload that fetch keeps on purpose)
REUP_TAG = "RE-UPLOAD · "
RULES_WORK = """This is a COMMENTARY video about a film / comic / anime / game: the right footage is the WORK itself, from any upload
(2026-11-17) - trailer / film / show / game frames (actors' and characters' close-ups), the work's own title logo, comic panels,
covers and pages with their lettering, official stills and posters. Those are NOT misses. For each shot answer: do ALL 3 frames
show the work and the moment / character the SAID words name? Reject: generic stock or footage that is not from the named work;
a YouTuber / presenter / reaction face-cam, a podcast or another channel's video essay with its own graphics; another channel's
logo / watermark / banner over the work's picture (the work's own titles and credits, and an official clip channel's small
corner logo, are fine); burnt-in captions / subtitles on a clip whose title on the sheet starts RE-UPLOAD (its uploader's - an
official channel's own subtitled upload is fine); fan art, an AI image, a toy / cosplay / merch photo; a black / blank frame;
the WRONG work or character; the same clip twice in a row."""
HARD_WORK = ("generic stock / footage not from the work, a presenter / reaction cam / another channel's essay graphics, another "
             "channel's logo / watermark over the work, a RE-UPLOAD's burnt-in captions / subtitles, fan art / an AI image / merch, a "
             "black frame, or the WRONG work or character")
SOFT_WORK = "the right work but not the moment or character said"
QUERIES_WORK = "the work's name + the character / scene the line says (official trailer / clip / scene words are fine), 2-7 words each"

# a TOP LIST (plan "list", plan_gemini.apply_list - stage 6 of the Smart finder, 2026-11-16): its lines say "she" / "it" / "the
# boat" and name nothing, so a reviewer who sees only the line passed the Arksen 85 on Hanse Explorer lines (5 of 8 wrong boats).
# Each shot of the batch gets one short line with its entry (smartlib.shot_entry); a shot of no entry gets none
RULES_LIST = """This is a TOP LIST video: every shot belongs to ONE entry of the list - a line that says "she" / "it" / "the boat" is
still about its entry - and its frames must show THAT entry. Footage of ANOTHER named boat / model / person / place than the shot's
entry (another entry of the list, or a look-alike of the same kind) is a hard miss (another named subject), unless the line itself
names that other one - the line's own words always win. The entry of each shot (a shot not listed: judge it by its line alone):
{entries}"""
RULES_ARCHIVE = """This is an ARCHIVE video (every year in it is before 1950): no film of most of it exists. A real period photo, newspaper,
map or document OF THE EVENT the line is about is the right picture even when it shows another moment of that event (the wreckage
on a line about the day it happened) - ok, or soft at most, never hard. Modern footage (colour HD stock, today's cars, phones,
streets) on a line about the past is a hard miss: the viewer sees today, not then."""
# footage round 3, gap 32 (the C2 shark sample's megalodon line): the plan marks a line about an extinct animal (plan "nofilm_name":
# plan_gemini.plan_nofilm) and plans its fossils / reconstructions / drawings - a reviewer who reads the house rules alone calls a
# drawing a "diagram" or a skeleton "not the animal". Named per batch: only its marked shots. Never a deep-time line alone ("450
# million years ago", "these Jurassic cliffs"): it is often about something filmed today - a living shark, the canyon, the cliffs
RULES_NOFILM = """Shots {ids}: no camera ever filmed what these lines say (an extinct animal - the plan marked them). For them its
fossils, a museum skeleton or reconstruction, or a drawing (paleo-art) of THAT animal is the right picture - ok, not a
miss and not a "diagram". A LIVING animal (today's shark for a megalodon), another species, a game, a toy or a film monster is a hard
miss; a caption, a size chart or a diagram with text burnt in still is one."""
# 2026-11-16 review: a website card (a planned page drawn as a card that zooms in - review._webcard) is on the batch sheets now, its 3rd
# frame the END of its zoom (webcard.end_box): judged on that alone - its page of text is the picture the plan named, and a new search
# would bring the same page back (merge turns a refused card's zoom off instead: the whole page, nothing cut). Every edge, the bottom one
# too (2026-11-17, final check: since the 2nd review a card never ends on a line cut across its bottom edge - the rule still said "left,
# right or top", so a reviewer passed such a card)
RULES_WEB = """Shots {ids} are WEBSITE CARDS: the web page the plan named (an article, a news page), shown as a card that zooms in.
Their page of text IS the right picture - never a miss for its text, a logo, a title or for being a screenshot / screen capture.
Judge ONLY their 3rd frame, what the card shows at the END of its zoom: a word or a line of text cut at its left, right, top or
bottom edge, or no text at all in it (an empty part of the page), is a hard miss - problem "card zoom: <what is cut>", no searches
(its zoom is turned off: the card shows the whole page); anything else is ok."""
QUERIES_ARCHIVE = ("period searches, 2-6 words each: \"{subj}\" + the thing for its real photos / newspapers (\"{subj} wreckage photo\"), "
                   "or the decade + the thing + archival footage / newsreel (\"1910s city street archival footage\") - never 4k, drone, "
                   "stock or b-roll")

OUT = """Write ONLY this file and nothing else: projects/{slug}/{rv}/{batch}.result.json =
[{{"id": <shot id>, "ok": true|false, "severity": "hard"|"soft" (empty when ok), "problem": "<short, empty when ok>",
  "fix": "<what to show instead: the exact subject>", "queries": ["<search>", "<search>"] (empty when ok)}}]
one entry per shot of your batch. Do not edit plan.json, sources.json or any code. Reply with one line: "<batch>: N ok, M misses"."""
OUT_HEADLESS = """You cannot write files here: reply with ONLY this JSON list - one entry per shot of your batch - and no other text:
[{"id": <shot id>, "ok": true|false, "severity": "hard"|"soft" (empty when ok), "problem": "<short, empty when ok>",
  "fix": "<what to show instead: the exact subject>", "queries": ["<search>", "<search>"] (empty when ok)}]"""
# EFFORT "Faster" (studio/effort.py, 2026-11-12): the SAME prompt + ONE field, "near" - a soft miss whose frames DO show the named
# subject and only miss the moment / part / angle keeps its clip in Faster's redo (review/near.json). Full's prompt never has it.
NEAR_LINE = ('- "near": true ONLY on a SOFT miss whose frames DO show the named subject / event / place the words name - just not '
             'the exact moment, part or angle they say (the named ship, but not the part the line names; the right crash site on a '
             'line about its report). A similar model, another place, generic / mood footage, a presenter, text, a logo, or the same '
             'clip as the shot before / after, or a picture already shown on another row, is never "near".')
_NEAR_OUT = ('(empty when ok)}]', '(empty when ok), "near": true (that soft case only - else leave it out)}]')
# a near row the redo still redoes (the reviewer's words say the subject is NOT the named one, whatever its flag says). The repeat
# words come first: a back-to-back duplicate of the RIGHT subject reads as near to a reviewer, but RULES rejects "the same clip twice
# in a row" (the make-video floor) and HARD does not list it, so it arrives soft + near - Full redoes it, Faster must too (review 2).
# The same for a picture already shown on another row, repeated inside this clip's frame (RULES since 2026-12-02), in the words a
# reviewer uses for it: "the same (Iowa) photo / picture / image / still", "already / previously shown", "shown / seen / used
# before / earlier", "seen in shot 4", "shot 4's photo", "the photo again", "reused", "reappears", "identical", "a second time" -
# NEAR_LINE says it is never near; this is the backstop for a reviewer who marks it near anyway
_NOT_NEAR = re.compile(r"\b(twice|repeat\w*|duplicat\w*|same (?:clip|footage|shot|video|scene|pictures?|photos?|images?|frames?)|"
                       r"already (?:shown|seen|used|on screen)|previously (?:shown|seen|used)|"
                       r"(?:shown|seen|used) (?:before|earlier|already)|(?:seen|shown|used) (?:in|on) (?:shot|row) \d+|"
                       r"(?:shot|row) \d+'s (?:photo\w*|pictures?|images?|stills?)|same stills?|"
                       r"same \w+ (?:clip|footage|shot|video|scene|pictures?|photos?|images?|stills?|frames?)|"
                       r"(?:photo\w*|pictures?|images?|stills?|clips?|footage) again|re-?us(?:e|es|ed|ing)|re-?appear\w*|identical|"
                       r"a second time|"
                       r"similar|generic|mood|filler|unrelated|random|namesake|look-?alike|stock|(?:wrong|another|different|other) "
                       r"(?:\w+ )?(?:model|subject|place|person|people|plane|aircraft|jet|ship|boat|vessel|car|vehicle|truck|train|"
                       r"city|town|country|state|region|company|brand|product|event|building|animal|species|team|player|game|work|"
                       r"character|object|thing))\b", re.I)


def headless_out(prompt):
    """the headless answer block for a console prompt the assembly line runs itself (Faster's keeps its "near" field)"""
    return OUT_HEADLESS.replace(*_NEAR_OUT) if NEAR_LINE in (prompt or "") else OUT_HEADLESS

# the AI check's "clearly wrong" words (the same as app/jobs.py SEVERE): an old 4-key row without "severity" is hard when its problem
# says one of them (or starts with "HARD", as the agents wrote by themselves)
SEVERE = ("talking", "person", "presenter", "face", "vlog", "text", "title", "slate", "disclaimer", "subtitle", "logo",
          "watermark", "banner", "black", "blank", "screen", "slide", "diagram", "unrelated", "ad", "advert", "advertisement",
          "promo", "sponsor", "sponsored", "qr", "discount")
_STOCK_RE = re.compile(r"\b(b-roll|drone footage|stock footage 4k|footage no copyright|footage|stock video|stock|drone)\b", re.I)
_SEVERE_RE = re.compile(r"\b(" + "|".join(w if w != "black" else r"black(?!\s+sea)" for w in SEVERE) + r")\b", re.I)   # whole
# words: "surface", "personnel", "context", "smokescreen", the "Black Sea" are no clear rejects


def _subject(plan):
    """the plan's subject for the agents' search words - "" when none (an old Gemini plan's placeholder "the topic" is none)"""
    s = " ".join((plan.get("subject") or "").split())
    return "" if s.lower() in ("the topic", "topic") else s


def _entries(plan, gid, slug=None):
    """a top list's shots of this batch with their entry -> [(id, entry)] in id order ([] = no list): the shot's "entry"
    (plan_gemini.apply_list; a piece fill cut off a long shot: its parent's - smartlib.shot_entry); a shot of no entry is left out,
    and so is a shot the plan may have under the WRONG entry (smartlib.stale_shots: a countdown heading the list does not have -
    the boat test's run B labelled Polar Bound's 13 lines Northabout, the 11-16 verifier): the line alone judges it"""
    if not (plan or {}).get("list"):
        return []
    stale_shots = None
    try:
        from studio.smartlib import shot_entry, stale_shots
    except Exception:                                   # noqa: BLE001 - (no Smart finder module: the shot's own entry)
        def shot_entry(_p, s):
            return " ".join(str(s.get("entry") or "").split())
    stale = set()
    if slug and stale_shots is not None:
        with contextlib.suppress(Exception):
            wd = json.load(open(os.path.join("projects", slug, "words.json"), encoding="utf-8"))
            stale = stale_shots(plan, wd.get("words") if isinstance(wd, dict) else wd)
    gs = set(gid)
    return [(s["id"], e) for s in sorted((s for s in plan.get("shots") or [] if isinstance(s, dict) and s.get("id") in gs),
                                         key=lambda s: s["id"]) if s.get("id") not in stale for e in [shot_entry(plan, s)] if e]


def _prompt(slug, plan, batch, gid, sheet_names, com=False, headless=False, fast=False):
    """one batch's instructions: the console's agent (writes review/<batch>.result.json) or a headless one (answers the JSON).
    fast = the request's effort is Faster: the same prompt + the "near" field (NEAR_LINE); Full's is today's, byte for byte"""
    subj = _subject(plan)
    q = QUERIES_WORK if com else QUERIES.format(subj=f', with "{subj}" in it when the line is about {subj}' if subj else "")
    rules = RULES_WORK if com else RULES
    if plan.get("archive") and not com:               # 1919: only photos exist - test 4's agents made a real flood photo a hard miss
        rules += "\n" + RULES_ARCHIVE
        q = QUERIES_ARCHIVE.format(subj=subj or "the event")
    gs = set(gid)
    nof = [s["id"] for s in plan.get("shots") or [] if s.get("nofilm_name") and s.get("id") in gs] if not com else []
    if nof:                                           # gap 32: this batch's extinct-animal lines (a fossil / drawing is right; a
        #                                               deep-time line alone is often filmed today - a living shark is no miss there)
        rules += "\n" + RULES_NOFILM.format(ids=", ".join(map(str, nof)))
    ent = _entries(plan, gid, slug)
    if ent:                                           # a top list: each shot's entry, one short line a shot (round 1 and the 2nd look)
        rules += "\n" + RULES_LIST.format(entries="\n".join(f"- shot {i}: ENTRY {e}" for i, e in ent))
    reg = _jload(os.path.join("projects", slug, "sources.json"))
    web = [s["id"] for s in plan.get("shots") or [] if s.get("id") in gs and _webcard(s, reg.get(str(s.get("id"))))]
    if web:                                           # this batch's website cards: judged on the end of their zoom only
        rules += "\n" + RULES_WEB.format(ids=", ".join(map(str, web)))
    out = OUT_HEADLESS if headless else OUT.format(slug=slug, batch=batch, rv=_rvrel().replace(os.sep, "/"))
    if fast:
        out = NEAR_LINE + "\n" + out.replace(*_NEAR_OUT)
    return AGENT_PROMPT.format(slug=slug, batch=batch, n=len(gid), ids=",".join(map(str, gid)), sheets="\n".join(sheet_names),
                               rules=rules, hard=HARD_WORK if com else HARD, soft=SOFT_WORK if com else SOFT,
                               queries=q, out=out)


def _fast(slug):
    """the request's effort is Faster (studio/effort.py; anything it cannot read = Full, today's process)"""
    try:
        from studio import effort as EF
        return EF.for_project(slug, os.path.join("projects", slug)) == EF.FAST
    except Exception:                                   # noqa: BLE001
        return False


def _ledger(slug, step, **kw):
    """one event in projects/<slug>/effort.json (studio/effort.py: what each effort costs, measured) - never stops a step"""
    try:
        from studio import effort as EF
        EF.ledger(slug, step, os.path.join("projects", slug), part=SUB or None, **kw)
    except Exception:                                   # noqa: BLE001
        pass


def _bnum(path):
    m = re.search(r"b(\d+)", os.path.basename(path))
    return int(m.group(1)) if m else 0


# the stop rule in code (2026-11-28, the token audit's S8 - a member's 16-min video ran 3-4 review rounds where the stop rule allows
# one round + its 2nd look: a new full `review split` started another round unchecked). Every full look (no ids) of a plan goes into
# review/rounds.json; a 3rd of the SAME plan is refused unless the member asked for one (--new-round) - what is still weak goes in the
# final report. Another plan starts its own count: one the planner writes (plan_gemini.finish - Gemini's plan or the planner agents'
# merge) removes the record when it is not the plan before (plan_gemini.replan_sig: the rule that sets an earlier plan's footage
# aside - rounds_reset); a plan changed any other way (re-timed to a new take, by hand) is another one when under 80 % of its shots
# keep their id and start (_same_plan) - a shot cut in two keeps both (review fill; the footage's two clean takes, 2026-12-01,
# studio/twotake.py): the same plan. A look at some shots (ids: the 2nd look, an assembly part) is never counted; the page's own
# check (agents(), quiet) is counted but never refused (it runs once per job). A round counts once its batches are dealt: when the
# last deal's reviewers never answered (or stopped short), their answers were never merged, or a redo's new clips were never
# looked at, the refusal names that step - never the final report (_refusal, 2026-12-02).
ROUNDS_FILE = "rounds.json"
MAX_FULL = 2                       # full looks of one plan without the member's ask
NEW_ROUND = "--new-round"


def _plan_sig(plan):
    """a plan's shots as [id, start] pairs - what a full look of it reviewed"""
    out = []
    for s in (plan or {}).get("shots") or []:
        try:
            out.append([int(s["id"]), round(float(s.get("start") or 0), 2)])
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _same_plan(was, now):
    """True when the plan recorded at a full look is still the plan: 80 % of its shots keep their id and start (a shot review fill
    or the footage's two-take cut in two, a card the graphics merge moved: the same plan; re-timed to a new take: another one).
    Only the fallback: a plan the planner writes again is judged when it is written (rounds_reset - planned again on the same
    take, it keeps its pairs)"""
    a, b = {tuple(x) for x in was or [] if isinstance(x, list) and len(x) == 2}, {tuple(x) for x in now or []}
    return bool(a) and len(a & b) >= 0.8 * len(a)


def rounds_reset(root):
    """plan_gemini.finish wrote ANOTHER plan (plan_gemini.replan_sig): the full looks counted for the plan before go - review/
    rounds.json and an assembly part's review/p<K>/rounds.json -, so the new plan's first full split is its round 1 (2026-11-30
    review: a plan made again on the same take - the same sentence starts, every kind and search new - kept its shots' ids and
    starts, inherited the old plan's 2 rounds, and its first full split was refused) -> how many records went"""
    n = 0
    for f in [os.path.join(root, "review", ROUNDS_FILE)] + glob.glob(os.path.join(root, "review", "*", ROUNDS_FILE)):
        with contextlib.suppress(OSError):
            os.remove(f)
            n += 1
    return n


def full_rounds(slug):
    """the times of the full looks already made of the project's plan as it is now (review/rounds.json; another plan: [])"""
    root = os.path.join("projects", slug)
    d = _jload(os.path.join(_rv(root), ROUNDS_FILE))
    if not _same_plan(d.get("plan"), _plan_sig(_jload(os.path.join(root, "plan.json")))):
        return []
    return [t for t in d.get("full") or [] if isinstance(t, (int, float))]


def _open_deal(rv):
    """what the folder's round still waits for -> (the batches of its last deal merge calls NOT DONE, each "b<N> (why)": no
    b<N>.result.json, one it cannot read, or no row for some of its shots - an UNREAD picture needs none -; True when every
    batch has its answer and merge never read them: no misses.json, or one older than an answer; the shots a redo gave a NEW
    clip AFTER that deal - redone.json newer than split.json, misses.json's "redone": "new" -, which no look has seen yet). The
    first that holds, in that order"""
    names = [os.path.basename(p)[:-len(".prompt.md")] for p in sorted(glob.glob(os.path.join(rv, "b*.prompt.md")), key=_bnum)]
    unread, left = {i for i in _lst(os.path.join(rv, UNREAD_FILE)) if isinstance(i, int)}, []
    for b in names:                                    # (merge's own reading: _rows, _row, the batch's b<N>.json)
        try:
            got = {r["id"] for r in map(_row, _rows(os.path.join(rv, b + ".result.json"))) if r}
        except FileNotFoundError:
            left.append(f"{b} (no result file)")
            continue
        except (OSError, ValueError):
            left.append(f"{b} (a result file merge cannot read)")
            continue
        try:
            want = {int(k) for k in _jload(os.path.join(rv, b + ".json"))} - unread
        except (TypeError, ValueError):
            want = set()
        if want - got:
            left.append(f"{b} (no row for {len(want - got)} shot(s))")
    if left:
        return left, False, []
    mp = os.path.join(rv, "misses.json")
    if names:
        try:
            at = os.path.getmtime(mp)
            unmerged = any(os.path.getmtime(os.path.join(rv, b + ".result.json")) > at for b in names)
        except OSError:
            unmerged = not os.path.exists(mp)
        if unmerged:
            return [], True, []
    sp, rd, new = _jload(os.path.join(rv, "split.json")), _jload(os.path.join(rv, "redone.json")), set()
    try:
        later = float(rd.get("at") or 0) > float(sp.get("at") or 0)
    except (TypeError, ValueError):
        later = False
    for m in _lst(mp) if later else []:
        with contextlib.suppress(AttributeError, KeyError, TypeError, ValueError):
            if m.get("redone") == "new":
                new.add(int(m["id"]))
    return [], False, sorted(new)


def _refusal(slug, rv, n):
    """the ONE line of a full split the stop rule refuses (split prints it and returns None; the console exits 3). A full look is
    counted when its batches are DEALT, not when they are judged, so the line first reads what the round still waits for
    (2026-12-02 review: two full deals whose reviewers never answered - a usage limit, a restart during their turn -, then a
    3rd: refused with "what is still weak goes in the final report" though no shot had been judged). Batches merge calls NOT
    DONE (no result file, one it cannot read, a row missing): their agents, then merge; every answer there but never merged:
    merge; a redo's new clips no look has seen: their 2nd look, by ids - each finishes that round, none is a new one. Else the
    stop rule's own line: the final report, and --new-round only on the member's ask"""
    head = f"[review] split: not started - this plan had {n} full review rounds already"
    left, unmerged, relook = _open_deal(rv)
    rvp = _rvrel().replace(os.sep, "/")
    if left:
        return (f"{head}, but its last batches are not all judged - {', '.join(left)} (a reviewer that never answered or "
                f"stopped short: a usage limit, a restart): run them now (subagent_type \"{REVIEW_AGENT}\": \"read projects/{slug}/{rvp}/"
                f"<bN>.prompt.md and follow it\"), then python -m studio.review merge {slug} - that finishes this round, it is no "
                f"new one")
    if unmerged:
        return (f"{head}, but its last batches' answers were never merged: python -m studio.review merge {slug} - that finishes "
                f"this round, it is no new one")
    if relook:
        return (f"{head}, but the new clips of its last redo were never looked at ({len(relook)} shot(s)): python -m studio.review "
                f"split {slug} {','.join(map(str, relook))} - their 2nd and last look (a look at some shots is never refused) -, "
                f"then its agents and python -m studio.review merge {slug}; that finishes this round, it is no new one")
    return (f"{head} (the stop rule: what is still weak goes in the final report to the member, no 3rd round); only when the member "
            f"asks for another full round: python -m studio.review split {slug} {NEW_ROUND}")


def _round_add(rv, plan, asked=False):
    """one more full look of this plan in review/rounds.json (another plan's record: this plan's first); asked = --new-round"""
    p = os.path.join(rv, ROUNDS_FILE)
    d, sig, now = _jload(p), _plan_sig(plan), round(time.time(), 1)
    if not _same_plan(d.get("plan"), sig):
        d = {}
    d = {"plan": sig, "full": list(d.get("full") or []) + [now], "asked": list(d.get("asked") or []) + ([now] if asked else [])}
    with contextlib.suppress(OSError):
        json.dump(d, open(p, "w", encoding="utf-8"))


def split(slug, ids=None, agents=None, quiet=False, new_round=False):
    """Score every shot ONCE (one picture-check model in memory - matters on 8 GB PCs), then cut the line check into review
    batches for parallel agents: projects/<slug>/review/b<N>_*.jpg + b<N>.prompt.md (the agent's full instructions).
    One batch per 40 shots or fewer, every agent at once: they only read pictures, so the PC's RAM does not limit them (the
    old RAM rule needed psutil, which is not installed: every member got 2 at a time, 3-4 waves on a 20-min video). A small round
    (a 2nd look, a short video, an assembly part) gets ONE reviewer (2026-11-28, the token audit's S9 - Full took 2 at least): each
    shot goes to exactly one reviewer either way. The stop rule: a full look (no ids) of a plan that had MAX_FULL already is refused
    before anything of the last round is touched - one line says why and how, None comes back - unless new_round (--new-round:
    the member asked for another full round).
    A plan card shows no footage: never reviewed. A shot with no footage goes straight to the redo list (review/nofile.json - merge
    adds it; no agent looks at an empty row); a picture whose file is cut off or broken stays on its sheet, its cell saying UNREAD,
    and is a hard miss too (review/unread.json). agents=N: N batches at least, N at a time. quiet: no console launch line (`agents`)."""
    root = os.path.join("projects", slug); rv = _rv(root); os.makedirs(rv, exist_ok=True)
    if not ids and not quiet and not new_round:                        # the stop rule (S8): before any file of the last round goes
        done = full_rounds(slug)
        if len(done) >= MAX_FULL:
            print(_refusal(slug, rv, len(done)))                       # (ONE line: why, and the step that is right now)
            return None
    if ids:                                                            # (2026-12-05 review: a 2nd look merged before this update -
        try:                                                           #  its verdicts kept before its b<N> answers go: _fold_look2;
            _fold_look2(rv)                                            #  one merged since is in already)
        except OSError as e:                                           # (its re-review: the file held by another program - stop
            sys.exit(f"[review] split: review/misses_before_redo.json could not be written, or it or review/misses.json read "
                     f"({type(e).__name__}: {str(e)[:80]}) - another program holds that file (a sync client, an editor, the "
                     f"page's status): close it and run the split again - the last look's answers stay until then")
        #                                                                 BEFORE its answers go: a skipped fold lost that look;
        #                                                                 repair 3: a refused READ of either file, the same)
        except Exception:                                              # noqa: BLE001 - anything else never stops a look
            pass
    for f in glob.glob(os.path.join(rv, "b*")):
        if os.path.isfile(f):
            os.remove(f)
    if not ids:                                                        # a new round: a Faster redo's near list of the round before
        #                                                                goes (this round's redo writes its own) - a root round also
        #                                                                drops the assembly parts' review/p<K>/near.json (it looks at
        #                                                                every shot again; studio.effort's near_ids reads them all)
        for f in [os.path.join(rv, NEAR_FILE)] + ([] if SUB else glob.glob(os.path.join(rv, "p*", NEAR_FILE))):
            with contextlib.suppress(OSError):
                os.remove(f)
    try:                                                               # the member's OWN file on a shot (studio/ownshot.py): into
        from studio import ownshot as _OWN                             # the video's files before any look at them
        _OWN.apply(slug)
    except Exception:                                                  # noqa: BLE001 - never stops a review
        pass
    try:                                                               # (2026-12-01) a two-take's shot: its two plan shots before
        from studio import twotake as _TT                              # any look at them (studio/twotake.py - the fetch's end
        _TT.apply(slug)                                                # does it already; a fetch cut short left it waiting)
    except Exception as e:                                             # noqa: BLE001 - never stops a review
        print(f"[review] two-take shots not split now ({type(e).__name__}: {str(e)[:100]})")
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    from studio import gate as G, commentary as CM
    com, thr = CM.for_plan(plan, slug)[0], _red(plan, slug)

    def _f(s):
        e = reg.get(str(s["id"]), {}); return e, (os.path.join(root, e["file"]) if e.get("file") else None)
    # a planned website screenshot (the named article's page) is the picture the plan asked for - a page of text by design, never a
    # "screen capture" miss (a redo brings the same page back). Drawn full-frame it is left out like a card; drawn as a card that
    # zooms in (_webcard) it is dealt like the rest, judged on the END of its zoom only (RULES_WEB; merge turns a refused one's zoom
    # off) - 2026-11-16 review: team review, the make-video skill's line check and the page's, left every website card out, so the
    # end-of-zoom tile of lines() was on no sheet they read
    # (2026-11-23, channel-test item 7) a shot with no footage goes to the redo list FIRST - a planned website screenshot whose page
    # file is not there too: left out with the website pages before its file was looked at, it was never in nofile.json, never
    # redone, and the build drew its must_show as its card
    cand = [s for s in plan["shots"] if (not ids or s["id"] in ids) and s.get("kind") != "card"]
    nofile = [s["id"] for s in cand if not (_f(s)[1] and os.path.exists(_f(s)[1]))]
    shots = [s for s in cand if s["id"] not in nofile
             and (reg.get(str(s["id"])) or {}).get("platform") != "own"     # the member's own file: their choice - never judged,
             and not (s.get("kind") == "screenshot" and (reg.get(str(s["id"])) or {}).get("platform") == "web"   # never replaced
                      and not _webcard(s, reg.get(str(s["id"]))))]
    json.dump(nofile, open(os.path.join(rv, "nofile.json"), "w", encoding="utf-8"))
    unread = [s["id"] for s in shots if _f(s)[0].get("kind") == "image" and _picture(_f(s)[1]) is None]   # (on its sheet: UNREAD)
    json.dump(unread, open(os.path.join(rv, UNREAD_FILE), "w", encoding="utf-8"))
    try:                                                               # the round: a full look starts one ("full_at"), a look at
        full = (json.load(open(os.path.join(rv, "split.json"), encoding="utf-8")) or {}).get("full_at")   # some shots keeps it
    except (OSError, ValueError, AttributeError):
        full = None
    # the 2nd look (a look at some shots after this round's redo - merge's round2 rule) and the request's effort: Faster asks round 1
    # for "near" and deals its 2nd look as ONE batch per 40 shots, one agent each, all at once (Full the same since 2026-11-28 - the
    # token audit's S9: one reviewer per 40 shots on every round)
    try:
        rd_at = float(_jload(os.path.join(rv, "redone.json")).get("at") or 0)
    except (TypeError, ValueError):
        rd_at = 0.0
    look2 = bool(ids) and rd_at > 0 and rd_at >= float(full or 0)
    fast = _fast(slug)
    # Faster's 2nd look = a look at SOME shots after this folder's full round: after its redo (look2), or after fixes by hand / rushes
    # / fill with no redo at all (merge's line promises ONE batch there too). An assembly part's first look (its ids, no full round in
    # its folder) stays round 1. The 2nd look asks no "near": nothing is redone after it (the stop rule) - its prompt is Full's
    again = bool(ids) and (look2 or full is not None)
    one = fast and again and agents is None
    now = time.time()
    sp_ = {"ids": sorted(ids) if ids else None, "at": now, "full_at": full if ids else now}
    if ids:                                                            # (2026-12-05 review: the redo a look by ids follows - its
        sp_["after_redo"] = rd_at                                      #  merge knows a 2nd look by it, a redo since its deal or not:
    #                                                                    _dealt_as_look2; a split.json an older version wrote has no
    #                                                                    key - that version's effort.json "split" line decides)
    json.dump(sp_, open(os.path.join(rv, "split.json"), "w", encoding="utf-8"))
    # (2026-12-07, round 5, repair 4: a full look no longer removes the round before's misses_before_redo.json and its marker -
    # a split stopped before its batches, or a full look never merged, lost the last real look's refusals for hard_misses and
    # smartlib.kept_shots, where main keeps them. That marker names the round before: _rows_before reads no row of the file as
    # this round's; this look's COMPLETE merge writes the round's rows over it - _copy_misses, then its marker - repair 4b)
    scores, score = {}, _scorer(root)
    if any(score.need(s, *_f(s)) for s in shots if not _webcard(s, _f(s)[0])):
        G.warm()                                                       # the model loads while the frames are extracted
    _grab_frames(_frame_jobs(root, plan["shots"], reg, {s["id"] for s in shots}))
    for s in shots:                                                    # one pass, one model load, cached
        e = reg.get(str(s["id"]), {}); f = os.path.join(root, e["file"]) if e.get("file") else None
        if _webcard(s, e):                                             # (a website card: no picture-check score - lines())
            continue
        sc = score(s, e, f)
        if sc is not None:
            scores[s["id"]] = sc
    order = sorted(shots, key=lambda s: (scores.get(s["id"]) is None, scores.get(s["id"]) or 0))
    nb = max(agents or 1, -(-len(order) // 40))                        # <= 40 shots per batch: an agent stays sharp on 5 sheets; a
    #                                                                    small round ONE reviewer (S9 - Full took 2 at least before)
    agents = nb if one else agents or nb
    groups = [order[k::nb] for k in range(nb)]                         # deal the shots like cards: every batch gets some misses
    made = []
    for k, g in enumerate(x for x in groups if x):
        name = f"b{k + 1}"; gid = sorted(s["id"] for s in g)
        n, _ = lines(slug, gid, prefix=os.path.join(_rvrel(), name), order={i: scores[i] for i in gid if i in scores})
        sheets = [os.path.abspath(os.path.join(rv, f"{name}_{j}.jpg")) for j in range(1, n + 1)]
        open(os.path.join(rv, name + ".prompt.md"), "w", encoding="utf-8").write(_prompt(slug, plan, name, gid, sheets, com,
                                                                                          fast=fast and not again))
        made.append((name, len(gid)))
    if not ids and made:                                               # (the stop rule: one full look more of this plan)
        _round_add(rv, plan, asked=new_round)
    miss = sum(1 for v in scores.values() if v is not None and v < thr)
    _ledger(slug, "look2" if look2 else "review", do="split", agents=len(made), shots=len(shots))
    print(f"[review] {len(shots)} shots -> {len(made)} batches ({', '.join(f'{a}: {b}' for a, b in made)}), {miss} likely misses spread across them"
          + ((" - Faster: the 2nd look as ONE batch, one agent" if len(made) == 1 else " - Faster: one batch per 40 shots, all at once")
             if one and made else ""))
    if nofile:
        print(f"  no footage - straight to the redo list (merge adds them, no agent needed): {','.join(map(str, nofile))}")
    if unread:
        print(f"  {UNREAD} - the file is cut off or broken: a hard miss whatever its reviewer says (merge adds them): "
              f"{','.join(map(str, unread))}")
    if not made or quiet:
        return made
    waves = -(-len(made) // agents)
    if waves > 1:
        print(f"  run {agents} agents at a time ({waves} waves: one message per wave).")
    # 2026-11-15: the batches go to the project's review agent (.claude/agents/review-batch.md: Sonnet without CLAUDE.md - each
    # prompt file already holds every rule, so a reviewer no longer reads ~10k tokens of CLAUDE.md first)
    print(f"  Claude Code: ONE message with {min(agents, len(made))} Agent calls, subagent_type \"{REVIEW_AGENT}\" (Sonnet without "
          f"CLAUDE.md; a session that does not list it yet: model \"sonnet\"), NOT in the background (run_in_background: false - all "
          f"results come back in one turn), each prompt = \"read projects/{slug}/review/b<N>.prompt.md and follow it\" (or its contents). "
          f"OpenCode / Codex: the same with their sub-agent / task tool. No agent tool: review the "
          f"batches yourself one after another. Then: python -m studio.review merge {slug}")
    return made


def _bool(v, problem=""):
    """an agent's "ok": true / "true" / "yes" = ok; false / "false" / anything else = a miss; none written = ok only without a problem"""
    if isinstance(v, bool):
        return v
    if v is None:
        return not (problem or "").strip()
    return str(v).strip().lower() in ("true", "yes", "ok", "1", "pass")


def _clean_q(q):
    """a search the agent proposed, without stock words (fetch's rephrasings add those) - 80 characters at most"""
    return " ".join(_STOCK_RE.sub(" ", str(q or "")).replace('"', " ").split())[:80]


def _row(r):
    """one agent row, cleaned -> {id int, ok bool, severity hard / soft ("" when ok), problem, fix, queries (<= 3)} or None (no id).
    An old 4-key row has no severity: hard when its problem starts with HARD or names a clearly-wrong thing (SEVERE), else soft."""
    if not isinstance(r, dict):
        return None
    try:
        i = int(str(r.get("id")).strip().lstrip("#"))
    except (TypeError, ValueError):
        return None
    prob = " ".join(str(r.get("problem") or "").split())
    ok_ = _bool(r.get("ok"), prob)
    sev = str(r.get("severity") or "").strip().lower()
    soft_said = sev == "soft"                                          # (the agent's OWN severity - Faster's "near" needs it)
    if not ok_ and sev not in ("hard", "soft"):
        up = prob.upper()
        sev = "soft" if up.startswith("SOFT") else "hard" if up.startswith("HARD") or _SEVERE_RE.search(prob) else "soft"
    qs = r.get("queries") or []
    qs = [qs] if isinstance(qs, str) else qs if isinstance(qs, list) else []
    qs = [q for q in dict.fromkeys(_clean_q(q) for q in qs if isinstance(q, str)) if len(q) > 2][:3]
    out = {"id": i, "ok": ok_, "severity": "" if ok_ else sev, "problem": prob, "fix": " ".join(str(r.get("fix") or "").split()),
           "queries": [] if ok_ else qs}
    # Faster's "near" (studio/effort.py) only on a miss the agent itself called soft: a row without a severity (made soft above),
    # a hard one or an ok one never carries it - those are redone as on Full
    if not ok_ and soft_said and (r.get("near") is True or str(r.get("near")).strip().lower() in ("true", "yes", "1")):
        out["near"] = True
    return out


def _rows(path):
    """a batch's result file -> its rows: a list (as asked), or a dict an agent wrote instead ({"rows": [...]}, one row, {id: row})"""
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if isinstance(d, dict):
        lst = next((d[k] for k in ("rows", "results", "shots") if isinstance(d.get(k), list)), None)
        if lst is not None:
            d = lst
        elif "id" in d:
            d = [d]
        else:
            d = [dict(v, id=v.get("id", k)) if isinstance(v, dict) else {"id": k, "ok": v} for k, v in d.items()]
    if not isinstance(d, list):
        raise ValueError("not a list of rows")
    return d


# C gap 6 of footage round 3 (lines with no clean footage stay empty or weak - the Abilene / Ediacaran samples of section C) has no
# system of its own: in practice it is gap 2(a) (a closest clip's title must name the line's place), gap 17 (an empty redo shot
# searches what a reviewer would write, no stock rewordings), gap 24 (the hard misses still wrong are named for `review hardmiss`:
# a real moment of the films, a style device, a card) and gap 32 (a line no camera filmed is planned as such: an extinct animal's
# hard miss goes to that step at once - _route; a deep-time line keeps the redo, its subject films and closest clip - it is often
# about something filmed today, the Ediacaran sample's fossils, a canyon, a living shark). Its "weak" half (which soft misses the
# redo takes, kept soft clips) is gap 19's soft-miss policy: Rona's call, not built
def _route(s, e, sev=None):
    """where a miss gets fixed: "card" (a plan card - never a miss), "rushes" (a hand-cut / hand-picked clip of the real subject:
    change its pick in picks.json + rushes place - a generic fetch is the wrong tool there), "hardmiss" (a HARD miss - sev, its row's
    severity - on an extinct animal's line, plan "nofilm_name": no redo, `review hardmiss` - footage round 3, gap 32 with C gap 6:
    the megalodon line went miss -> an empty redo shot searching the same YouTube -> card; a SOFT one keeps its clip or the redo, its
    fossil searches only - critic C: the soft-miss policy is gap 19, Rona's call; a deep-time line alone - "450 million years
    ago", "these Jurassic cliffs" - keeps the redo: often filmed today), else "redo" (`review redo`)"""
    if (s or {}).get("kind") == "card":
        return "card"
    e = e or {}
    if str(e.get("query") or "").startswith("hand-") or e.get("pool_src"):
        return "rushes"
    if (s or {}).get("nofilm_name") and sev == "hard":
        return "hardmiss"
    return "redo"


def _web_nozoom(slug, root, ids):
    """website cards (_webcard) whose reviewer refused the END of their zoom (a word / line cut at the card's edge, no text): their
    shots get "zoom": 1.0 in plan.json - the card shows the whole page, nothing cut (a redo would bring the same page back, the
    hard-miss step would replace the page itself) -> the ids set. Beside a running fetch too (it never writes plan.json; a redo shot
    it takes re-reads its entry whole); a plan another step holds (Team mode, ...) is left as it is, the line says what to set"""
    from studio import joblock
    pp = os.path.join(root, "plan.json")
    try:
        joblock.guard_plan(slug, "turn a website card's zoom off", allow=(FETCH_WHAT, "rushes download"))
        plan = json.load(open(pp, encoding="utf-8"))
        for s in plan.get("shots") or []:
            if s.get("id") in ids:
                s["zoom"] = 1.0
        _write_json(pp, plan)
    except (SystemExit, OSError, ValueError, AttributeError) as e:
        print(f"[review] website card(s) {','.join(map(str, ids))}: the end of their zoom cut the page's text - plan.json not written "
              f"({str(e).strip()[:120]}): set \"zoom\": 1.0 on them by hand (the whole page; a redo brings the same page back)")
        return []
    print(f"[review] website card(s) {','.join(map(str, ids))}: the end of their zoom cut the page's text (their reviewer) - their zoom is off "
          f"now (\"zoom\": 1.0 in plan.json: the card shows the whole page; a redo would bring the same page back)")
    return list(ids)


def merge(slug, ids=None, quiet=False):
    """Collect the agents' review/b<N>.result.json -> review/misses.json: every shot to fix with its problem, severity (hard /
    soft), the agent's search words and its ROUTE (redo = new footage with `review redo`; rushes = a hand-cut shot: picks.json +
    rushes place). Checked: each batch covers its shots (missing rows = NOT DONE for that batch), ids are ints of the batch, "ok"
    is a real true ("false" as text is a miss), a shot twice = any miss wins. A plan card is never a miss; a shot with no footage
    and a picture whose file is cut off or broken (split listed them) are hard ones, whatever a reviewer said. Hard misses first,
    no cap - fix them all. quiet: no console commands (`agents`)."""
    root = os.path.join("projects", slug); rv = _rv(root)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    try:
        reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    except (OSError, ValueError):
        reg = {}
    by = {s["id"]: s for s in plan["shots"]}
    unread = set()                                                     # split's UNREAD pictures still on that cut-off / broken file
    for i in _lst(os.path.join(rv, UNREAD_FILE)):                      # (one fetched again since is judged as usual)
        e = reg.get(str(i)) or {}
        if i in by and e.get("kind") == "image" and e.get("file") and _picture(os.path.join(root, e["file"])) is None:
            unread.add(i)
    res, missing, dropped = {}, [], 0
    fast = _fast(slug)                                                 # (Faster keeps the agents' "near"; Full: today's rows)
    for pr in sorted(glob.glob(os.path.join(rv, "b*.prompt.md")), key=_bnum):
        b = os.path.basename(pr)[:-len(".prompt.md")]; f = os.path.join(rv, b + ".result.json")
        try:
            bj = json.load(open(os.path.join(rv, b + ".json"), encoding="utf-8"))
            want = {int(k) for k in bj}
            seen = {int(k): (v or {}).get("seen") for k, v in bj.items()}
            asked = {int(k): (v or {}).get("asked") for k, v in bj.items()}   # (2026-12-07, round 5: the ask each shot was dealt)
        except (OSError, ValueError, TypeError, AttributeError):
            want, seen, asked = None, {}, {}                           # (no batch list: no coverage check)
        if not os.path.exists(f):
            missing.append(b); continue
        try:
            rows = _rows(f)
        except (OSError, ValueError):
            missing.append(b + " (bad json)"); continue
        got = set()
        for r in map(_row, rows):
            if r is None or r["id"] not in by or (want is not None and r["id"] not in want):
                dropped += 1; continue
            if not fast:
                r.pop("near", None)                                    # (Full never asks for it: an unasked one is left out)
            got.add(r["id"]); r["batch"] = b; r["seen"] = seen.get(r["id"])   # (the clip the agent judged: redo skips it if it changed)
            r["asked"] = asked.get(r["id"])                            # (round 5: the ask it judged - None: an older version dealt)
            o = res.get(r["id"])
            if o is None or (o["ok"] and not r["ok"]):                 # a shot twice: any miss wins
                res[r["id"]] = r
            elif not o["ok"] and not r["ok"] and o["severity"] == "soft" and r["severity"] == "hard":   # ...and a hard one beats a soft
                r["queries"] = list(dict.fromkeys(r["queries"] + o["queries"]))[:3]
                res[r["id"]] = r
        left = (want or set()) - got - unread                          # (an UNREAD picture needs no row: added below)
        if left:
            missing.append(f"{b} (no row for {len(left)} shot(s): {','.join(map(str, sorted(left)))})")
    try:
        nofile = json.load(open(os.path.join(rv, "nofile.json"), encoding="utf-8"))
    except (OSError, ValueError):
        nofile = []
    for i in nofile if isinstance(nofile, list) else []:
        e = reg.get(str(i)) or {}
        if i in by and not (e.get("file") and os.path.exists(os.path.join(root, e["file"]))):
            res[i] = {"id": i, "ok": False, "severity": "hard", "problem": "no footage", "fix": by[i].get("must_show") or "",
                      "queries": [], "batch": "", "asked": by[i].get("must_show") or ""}   # (round 5: the plan's ask at merge)
    for i in sorted(unread):                                           # (its reviewer saw no picture: its row never counts)
        res[i] = {"id": i, "ok": False, "severity": "hard", "problem": UNREAD, "fix": by[i].get("must_show") or "",
                  "queries": [], "batch": "", "seen": _seen_now(root, reg[str(i)]), "asked": by[i].get("must_show") or ""}
    nrev = sum(1 for r in res.values() if r.get("batch"))
    web = sorted(i for i, r in res.items() if not r["ok"] and r.get("batch") and _webcard(by.get(i), reg.get(str(i))))
    if web:                                                            # website cards whose END of zoom was refused: no redo (the
        for i in web:                                                  # same page would come back), their zoom off - the whole page
            res.pop(i)
        _web_nozoom(slug, root, web)
    bad = []
    for r in res.values():
        if r["ok"]:
            continue
        r["route"] = _route(by.get(r["id"]), reg.get(str(r["id"])), r["severity"])
        if r["route"] != "card":
            bad.append(r)
    bad.sort(key=lambda r: (r["severity"] != "hard", r["id"]))
    # the 2nd look: a look at some shots, made after this round's redo (the redo came after the round's full look): its misses go to
    # the final report - the stop rule, no 3rd round. Whatever shots it covers (redone ones, rushes / hand-fixed ones too) and however
    # many times the redo ran (a rerun after a stopped fetch)
    try:
        sp = json.load(open(os.path.join(rv, "split.json"), encoding="utf-8")) or {}
        rd = json.load(open(os.path.join(rv, "redone.json"), encoding="utf-8")) or {}
    except (OSError, ValueError, AttributeError):
        sp, rd = {}, {}
    round2 = bool(sp.get("ids") and rd.get("at") and rd["at"] >= (sp.get("full_at") or 0) and (sp.get("at") or 0) >= rd["at"])
    round2 = round2 or _dealt_as_look2(sp, rv)                         # (2026-12-05 review: also when a redo ran after its deal - an
    #                                                                    Editor note's, while its batches were out: _dealt_as_look2;
    #                                                                    its re-review: a look an older version dealt - no
    #                                                                    "after_redo" - by that version's effort.json split line)
    for r in bad:
        if round2:
            r["round"] = 2
    json.dump(bad, open(os.path.join(rv, "misses.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # (its re-review: the round these rows belong to - review/misses.at.json right after misses.json, read by _copy_due in place of
    # the file's time, which an older version's redo marks moved; a full look's COMPLETE merge - every batch answered, at least
    # one dealt (2026-12-07, round 5, repair 4b) - starts the round's misses_before_redo.json with them, over the round
    # before's, which its deal keeps (repair 4). split.json is read again: sp above is {} while there is no redone.json)
    spn = _jload(os.path.join(rv, "split.json"))
    held = None
    try:
        _write_json(os.path.join(rv, MISSES_AT), {"full_at": spn.get("full_at"), "ids": spn.get("ids"), "at": round(time.time(), 3)})
    except OSError as e:
        # (no marker: the next redo reads this merge's ledger line. 2026-12-05: a hold that refuses the rename mostly refuses the
        # removal too - the earlier marker stays, and the line says so: a redo decides its copy by it until the next merge -
        # 2026-12-07, round 5, read 2: and by this merge's ledger line, which _copy_due reads where the marker names another round.
        # 2026-12-07, round 5: that line comes after the full look's copy below, and names the copy only when it worked)
        held = e
        with contextlib.suppress(OSError):
            os.remove(os.path.join(rv, MISSES_AT))
    copied = False
    # (2026-12-07, round 5, repair 4b: only a COMPLETE merge of the full look copies - every batch answered, at least one
    # dealt. One with a batch NOT DONE, or after a split stopped before its batches, leaves the round before's rows file and its
    # marker as they are, as main keeps them: until the complete merge, or the round's first redo with a target - _copy_due)
    if (not spn.get("ids") and spn.get("full_at") is not None and not missing
            and glob.glob(os.path.join(rv, "b*.prompt.md"))):
        try:
            _copy_misses(rv, os.path.join(rv, "misses.json"), "merge")
            copied = True
        except OSError as e:
            print(f"[review] merge: review/misses_before_redo.json could not be written ({type(e).__name__}: {str(e)[:80]}) - "
                  f"another program holds it; close it and run merge again before any look by ids or redo")
    if held is not None:
        if os.path.exists(os.path.join(rv, MISSES_AT)):
            then = "its earlier marker stays until the next merge"
        else:
            then = "the next redo reads this merge from its effort.json line"
        print(f"[review] merge: review/{MISSES_AT} could not be written ({type(held).__name__}: {str(held)[:80]}) - another "
              f"program holds it; {then}" + ("; this merge copied the full look's rows to review/misses_before_redo.json"
                                             if copied else ""))
    if round2:                                                         # (2026-12-05 review: that look's verdicts kept for good -
        try:                                                           #  the next look (a new split.json) forgets the look; a
            _fold_look2(rv)                                            #  later redo only one an older version dealt with no "look2"
        #                                                                 split line (_dealt_as_look2; 2026-12-07, round 5, repair
        #                                                                 3). NOT DONE: the shots it answered only)
        except OSError as e:                                           # (its re-review: misses_before_redo.json held by another
            print(f"[review] merge: the look's verdicts were not folded into review/misses_before_redo.json ({type(e).__name__}: "
                  f"{str(e)[:80]}) - another program holds it or review/misses.json; they are in misses.json - the next redo or "
                  f"look by ids folds them (a redo that carries a stopped one on does not)")
    #                                                                    program, or either rows file refused to the fold's READ -
    #                                                                    repair 3 - the verdicts are saved; the ledger line, the
    #                                                                    summary and the stop rule's line still come, as on main)
    elif spn.get("ids"):
        # (2026-12-05 re-review: a look by ids that is no 2nd look - fixes by hand, rushes or fill before the round's redo, or
        # dealt before a redo of this round: the shots it PASSED leave the rows file - the round's, which the full look's merge
        # started, or, whatever its marker (2026-12-07, round 5, repair 4b), the round before's or an older version's: a pass
        # is that look's verdict on the shot's clip, and only passed rows go.
        # Their rows would stay a hard miss for `review hardmiss` and a refusal for smartlib.kept_shots and fill - a plain redo
        # with no shot copies nothing over them; the first redo WITH A TARGET after this merge copies this look's misses.json
        # over the whole file, as main does at every redo (2026-12-07, round 5 - after a redo of the round too: _copy_due; a look
        # an older version dealt, merged after the round's first redo, keeps them until the next full look - 2026-12-07, round 5,
        # repair 3; repair 4b: on an older version's copy, with no marker, this take-out runs too - the shots such a look
        # PASSED leave it, where main forgets them at its next redo). A shot it gave no
        # row for (NOT DONE) keeps its row until then; its refusals are in misses.json, which hard_misses reads first. The file
        # keeps its marker)
        passed = {i for i, r in res.items() if r["ok"]}
        mbp = os.path.join(rv, "misses_before_redo.json")
        was = _lst(mbp)
        still = [m for m in was if (_row(m) or {}).get("id") not in passed]
        if still != was:
            try:
                _write_json(mbp, still)
            except OSError as e:
                print(f"[review] merge: the shots this look passed are still in review/misses_before_redo.json "
                      f"({type(e).__name__}: {str(e)[:80]}) - another program holds it; merge again once it is closed")
    nh = sum(1 for r in bad if r["severity"] == "hard")
    near = [r["id"] for r in bad if r.get("near")]
    _ledger(slug, "look2" if round2 else "review", do="not_done" if missing else "merge", misses=len(bad), hard=nh,
            marked_near=len(near) if fast else None)
    print(f"[review] {nrev} shots reviewed, {len(bad)} to fix ({nh} hard, {len(bad) - nh} soft)"
          + (f" - NOT DONE: {', '.join(missing)}" if missing else "") + (f" ({dropped} row(s) for shots not in their batch left out)" if dropped else ""))
    for r in bad:
        print(f"  {r['id']:>4}  {r['severity'].upper():4}  {r['problem'][:64]}  ->  {r['fix'][:60]}  [{r['route']}]")
    if fast and near and not round2:
        print(f"  Faster: {len(near)} soft miss(es) marked near by their reviewer (the named subject is on screen, only the moment / "
              f"part / angle is off): {','.join(map(str, near))} - review redo keeps the clips of those it may keep (review/near.json); "
              f"every other miss is redone as on Full")
    if missing and not quiet:
        print(f"  NOT DONE batches: run their agent again (subagent_type \"{REVIEW_AGENT}\": \"read projects/{slug}/review/<bN>.prompt.md "
              f"and follow it\"), then merge again "
              f"- the redo comes once every batch is done")
        return bad
    if round2 and not quiet:
        print(f"  2nd look done: {len(bad)} still weak -> the final report to the member (the stop rule: no 3rd round)"
              + (f": {','.join(str(r['id']) for r in bad)}" if bad else " - every changed shot passes"))
        _hardmiss_hint(slug)                            # (footage round 3, gap 24: the hard misses still wrong - kept ones too)
        return bad
    if bad and not quiet:
        redo_ = [r["id"] for r in bad if r["route"] == "redo"]
        rush = [r["id"] for r in bad if r["route"] == "rushes"]
        if redo_:
            print(f"  redo ({len(redo_)}: new footage, the agent's search words first, the old video avoided - a shot where nothing better "
                  f"comes KEEPS its old clip): python -m studio.review redo {slug} --detach   (its own process - never a Claude "
                  f"background task -, watched with python -m app.status check {slug}; before any `review lines`)")
        if rush:
            print(f"  rushes ({len(rush)} hand-cut shots: change only these in picks.json, then python -m studio.rushes place {slug} "
                  f"picks.json - every other shot is kept): {','.join(map(str, rush))}")
        hm_ = [r["id"] for r in bad if r["route"] == "hardmiss"]
        if hm_:                                         # (footage round 3, gap 32: no redo searches the same YouTube again)
            print(f"  no film exists ({len(hm_)} hard miss(es) on lines no camera filmed - an extinct animal: "
                  f"{','.join(map(str, hm_))}): no redo - " + (
                      f"python -m studio.review hardmiss {slug} {','.join(map(str, hm_))}" if not redo_ else
                      f"with the other hard misses after the redo and its 2nd look: python -m studio.review hardmiss {slug}")
                  + " (a real moment of the video's films, a style device, an AI image when on, a card last)")
        print("  (or by hand: a real photo, a name / map card, review fill) - then the 2nd and last look at every shot that changed: "
              f"python -m studio.review split {slug} <ids> -> the agents -> python -m studio.review merge {slug}"
              + (" (Faster: split deals the 2nd look as ONE batch - one agent)" if fast else ""))
    return bad


# ------------------------------------------------------------------ redo: new footage for the misses, never worse than before
SUFFIXES = (" b-roll", " drone footage", " stock footage 4k", " footage no copyright")
WORK_SUFFIXES = (" official trailer", " clip", " scene", " featurette")     # commentary videos: the work's own footage, never stock
ARCHIVE_SUFFIXES = (" archival footage", " newsreel", " historical footage", " vintage film")   # plan "archive": no modern stock
#                    (test 4's 1919 redo searched "Great Molasses engineering law requirement drone footage": 0 hits)


def requery(s, com=False, archive=False):
    """new search words for a shot whose clip was rejected: the same subject, phrased the way clean b-roll is titled (a commentary
    video: its trailers / clips / scenes; an archive video - plan.json "archive", every year said before 1950 -: period film;
    photo shots: their names rotated) -> the new list; s["tried"] counts the rounds. The page's rotate_queries (app/jobs.py) and
    `review redo` share it."""
    suf = WORK_SUFFIXES if com else ARCHIVE_SUFFIXES if archive else SUFFIXES   # movie / comic / game explainer: trailers, clips
    from studio.queryclean import clean_query          # (test 12's no-footage shots were redone on "Petrol engine then an electric")
    base = []
    for q in s.get("queries", []):
        q = clean_query(" ".join(_STOCK_RE.sub("", q).split()))
        if com:                                         # only the suffix this function added itself, at the end ("crime scene",
            q = re.sub(r"\s+(official trailer|featurette|clip|scene)$", "", q, flags=re.I)   # "paper clip" stay)
        if q and q not in base:
            base.append(q)
    tried = s.get("tried", 0)
    if s.get("kind") in ("image", "screenshot"):        # photo searches: plain names, no video words
        s["queries"] = (base[1:] + base[:1]) if len(base) > 1 else base
        s["tried"] = tried + 1
        return s["queries"]
    new = [q + suf[(tried + i) % len(suf)] for i, q in enumerate(base[:3])] + [q + suf[(tried + 2) % len(suf)] for q in base[:2]]
    s["queries"] = new or s.get("queries", [])
    s["tried"] = tried + 1
    return s["queries"]


def _empty_searches(plan, s, words, end):
    """the searches a reviewer would write for a shot that has NO footage - merge's "no footage" row carries none, so the redo
    searched the plan's failed searches again with stock words only (member report 2026-11-10: Stargate shot 2, "This is
    Abilene", stayed a card in both rounds): the names said over the line (subjectpool.name_runs), a town with the state the
    voice-over / the plan puts it in ("Abilene Texas"), the video's setting when the line names no place of its own ("OpenAI
    Oracle Abilene"), then its must_show as written -> up to 2 searches ([] = the line names nothing and has no must_show), and
    on a wildlife video the line's species phrase as a 3rd ("hammerhead shark" for "a hammerhead school": a lower-case species
    gives no name - footage round 3, gap 17 with gap 12's subjectpool.line_species). The fetch tries the subject's own films and
    photos on such a shot first (studio.fetch: an empty redo shot). An extinct animal's line (plan "nofilm_name" - footage round 3,
    gap 32 with C gap 6 and gap 17's "fossil searches"): its fossil and its reconstruction, never its bare name (a hard miss there
    goes to `review hardmiss`: this is for a redo named by hand)"""
    from studio import subjectpool as SP
    nfn = " ".join(str(s.get("nofilm_name") or "").split())
    if s.get("nofilm") and nfn:
        return [f"{nfn} fossil", f"{nfn} reconstruction"]
    runs = SP.name_runs(words or [])
    a = float(s.get("start", 0)) - 0.3
    said = list(dict.fromkeys(r["name"] for r in runs if a <= r["s"] < float(end) and r["name"].lower() not in SP.MONTHS_DAYS
                              and not r["name"].replace(",", "").isdigit()))
    shots = plan.get("shots") or []
    mss = [str(x.get("must_show") or "") for x in shots]
    texts = mss + [str(q) for x in shots for q in (x.get("queries") or [])]
    places = SP.place_names(runs, " ".join(texts), " | ".join(mss))
    paired = SP.town_states(places, texts + [" ".join(str(w.get("w", "")) for w in words or [])])
    setting = sorted(SP.setting_words(plan.get("subject") or "", words or [], " ".join(texts), " | ".join(mss)))

    def placed(n):                                                  # a town with its one state: "Abilene Texas"
        st = sorted(paired.get(n.lower()) or ())
        return SP.name_query(n) + (f" {st[0].title()}" if len(st) == 1 and st[0] not in n.lower() else "")
    from studio.queryclean import search_from
    nq = " ".join(placed(n) for n in said[:3])
    if said and setting and not any(n.lower() in places for n in said):
        nq += "".join(f" {w.title()}" for w in setting if w not in nq.lower())
    ms = " ".join(re.sub(r"[^\w&'-]+", " ", str(s.get("must_show") or "")).split())
    lack = [n for n in said if not SP.has_name(ms, n)]
    if ms and lack:                                                 # (the names it lacks first: "Texas Gas turbines wind farms ...")
        ms = " ".join(x for x in (" ".join(placed(n) for n in lack[:3]), search_from(ms) or ms) if x)
    # (one bare word - "Texas", "Earth", a must_show "Part" / "NTSB" / "subscribe" - is no search, whatever it came from: the code
    # review 2026-11-11 found 21 footage shots on this PC whose must_show cleans to one word - that word was their first search)
    out = [q for q in dict.fromkeys(_clean_q(x) for x in (nq, ms) if x) if len(q) > 2 and len(q.split()) >= 2][:2]
    # footage round 3, gap 17's 2nd half (critic J): the line's species phrase, "<modifiers> <head>" - from the words said over it
    # ([start, end), as the names) and its own must_show (never a split piece's parent's), the first one it names. The redo's
    # 6-search cap is unchanged (review.redo)
    vo = " ".join(str(w.get("w", "")) for w in words or [])
    subj = plan.get("subject_full") or plan.get("subject") or ""
    head = SP.species_head(subj, [vo] + mss)
    if head:
        said_t = " ".join(str(w.get("w", "")) for w in words or []
                          if isinstance(w.get("s"), (int, float)) and a <= w["s"] < float(end))
        lsp = SP.line_species(head, said_t, "" if s.get("ms_parent") else str(s.get("must_show") or ""),
                              SP.video_species(head, [vo] + mss, subj))
        sq = next((_clean_q(f"{' '.join(raw)} {head}") for raw in lsp.values()), "")
        if len(sq.split()) >= 2 and sq.lower() not in {q.lower() for q in out}:
            out.append(sq)
    return out


def avoid_old(s, e, root=None):
    """the shot's current YouTube video (its sources.json entry e) avoided for good: plan.json "avoid" - a later redo never brings
    it back (A -> B -> A); never a None id (photos have none). A library clip: plan.json "avoid_stock" (a hard miss may take a library
    clip - never the one it was rejected with). root = the project folder, after _verdict put the review's verdict on the shot: a
    subject film's take on this PC refused for one take's presenter / captions / another animal is avoided as THAT TAKE (plan.json
    "avoid_takes", fetch.take_ban - footage round 3, gap 21: the whole film went, its clean takes too); no root (the page's Replace:
    no verdict) = the whole video, as before"""
    e = e or {}
    vid = e.get("id") if e.get("platform") == "youtube" else None
    tb = None
    if vid and root and e.get("film"):
        from studio import fetch as F
        tb = F.take_ban(s, e, root)
    if tb:
        if tb not in s.get("avoid_takes", []):
            s.setdefault("avoid_takes", []).append(tb)
    elif vid and vid not in s.get("avoid", []):
        s.setdefault("avoid", []).append(vid)
    if e.get("platform") == "library" and e.get("title") and e["title"] not in s.get("avoid_stock", []):
        s.setdefault("avoid_stock", []).append(e["title"])
    if e.get("lib") and str(e["lib"]).isdigit() and int(e["lib"]) not in s.get("avoid_lib", []) and _lib_here(e):
        s.setdefault("avoid_lib", []).append(int(e["lib"]))   # (Smart finder: that row of the member's own library, for good)


def _lib_here(e):
    """a sources.json library shot whose "lib" is a row of THIS PC's library (its lib_uid - a project from another PC names
    another library's rows)"""
    try:
        from studio import smartlib
        u = smartlib.uid_here()
    except Exception:                                                  # noqa: BLE001
        return False
    return bool(u) and str(e.get("lib_uid") or "") == u


def _lib_refused(slug, s, e, why):
    """a library shot (Smart finder: sources.json "lib") the review refused -> its row learns it (studio.smartlib.refuse: refused_for,
    a "refused" use, retired at its 2nd refusal). A community library shot (sources.json "community", studio/communitylib.py): this
    PC never offers that row again and the index hears "wrong". Never what stops a redo"""
    if isinstance(e, dict) and e.get("community") and str(e["community"]).isdigit():
        with contextlib.suppress(Exception):
            from studio import communitylib
            communitylib.refused(e, slug, s["id"] if isinstance(s, dict) else int(s), why)
        return None
    if not (isinstance(e, dict) and e.get("lib") and str(e["lib"]).isdigit()):
        return None
    try:
        from studio import smartlib                                     # (only THIS library's row of THIS item: refuse_entry)
        return smartlib.refuse_entry(e, slug, s["id"] if isinstance(s, dict) else int(s), why)
    except Exception as ex:                                             # noqa: BLE001
        print(f"[review] your library: row {e.get('lib')}'s refusal not recorded ({type(ex).__name__}: {str(ex)[:80]})")
        return None


# ------------------------------------------------------------------ the review's verdict goes into the redo (member report 2026-11-10)
# A member's two samples: the redo brought back the same KIND of clip the review had just refused - a Fox Business ticker for a drone
# company's logo (the fetch skipped its overlay check there: the shot's searches said "data center"), the identical paleo-art drawing
# again from another site, a 3D render for a soft miss whose old still scored 0.95 on the same words, a stock seller's watermarked
# preview after a stock watermark - because the redo got new search words and ONE avoided video id, nothing else: the review's
# problem was read nowhere, and 18 of the 64 redo tries were moments / videos the first fetch had refused already. Now the verdict
# rides on the shot ("miss_why"), the videos earlier fetches refused for a burnt-in mark / a slide / a still and the uploads of
# channels the review refused for a burnt-in mark are avoided before any try (_seed_avoid), and every new clip is checked against
# the verdict before it counts (_redo_check): refused = its old clip back, its video / picture / channel avoided, and the console's
# redo searches those shots once more.
from studio.gate import MARK_WORDS as _MARK_WORDS, stock_mark_wide as _stock_wide, news_channel as _news_chan  # noqa: E402
#                     (round 3, gap 23: a see-through mark / an emblem is a burnt-in mark; 2026-11-15: a stock site's; 2026-11-16: across it)
_OVL_WHY = re.compile(r"\b(watermark\w*|logos?|banners?|tickers?|chyrons?|captions?|subtitles?|burn(?:t|ed)[- ]in|credits?|"
                      r"signatures?|texts?|lettering|lower[- ]thirds?|picture[- ]in[- ]picture|overlays?|" + _MARK_WORDS + r")\b", re.I)
_SLIDE_WHY = re.compile(r"\b(slides?|slideshows?|diagrams?|charts?|graphs?|infographics?|screen ?(?:recordings?|captures?|grabs?)|"
                        r"screenshots?|presentations?|lectures?)\b", re.I)
# (2026-11-15, bug mwi43ab8: a text-only screen - a book / chapter list on black, a "click the link below" download screen. Its
# review, 2026-11-15: as a slide verdict it took every "title card" too - the redo's no-exemption slide / overlay checks then
# refused a code screen on a line about code. A kind of its own, "screen": the new clip's text-screen test keeps the LINE's own
# exemption - 3+ lines of the on-screen content it names, a light page of the document it names - and a 1-2 line card is refused
# on any line, as in the fetch)
_SCREEN_WHY = re.compile(r"\b(text[- ]only|(?:text|end|download|link|title) (?:screens?|cards?)|plain text|(?:chapter|book|title) "
                         r"lists?|lists? of (?:\w+ ){0,3}?(?:chapters?|titles?|books?)|click the link|link below|download link)\b", re.I)
# footage round 3, gap 21: a presenter / host / reporter / interview / someone talking to the camera, and another species / breed /
# animal - one TAKE's problem on a subject film (fetch.take_ban), and the redo's face check on a presenter verdict (_redo_check).
# Never "an anchor chain", "a host city", "Michael and Lester talking" (no camera); a species only in explicit words ("another
# shark", "wrong fish", "the wrong subspecies") - "a tiger shark, not a great white" names none (a reviewer prompt line is Rona's option)
_PRES_WHY = re.compile(r"\b(presenters?|(?:tv|show|news|studio) hosts?|hosted by|talking[- ]heads?|news ?anchors?|anchorm[ae]n|"
                       r"reporters?|correspondents?|interview\w*|vlogg\w*|youtubers?|"
                       r"(?:man|woman|person|people|someone|guy) (?:talking|speaking) (?:to|into|at) (?:the )?camera|"
                       r"(?:talking|speaking|faces?) (?:to|into) (?:the )?camera|"
                       # (never a bare "on camera": "a diver on camera next to the shark" is no presenter - it counted a face
                       # refusal of the film and turned the 1-of-5 face rule on for that shot's redo clips)
                       r"(?:talking|speaking|presenting) on[- ]camera|on[- ]camera (?:hosts?|presenters?|interviews?))\b", re.I)
# (a species only in NEGATIVE words - never a bare "species": the soft "right species but a generic view, not the breach" became a
# species kind, and two of them on a subject film's takes retired the film for the whole video)
_SPECIES_WHY = re.compile(r"\b((?:wrong|another|different|other|similar|non-target) (?:sub)?species|"
                          r"(?:sub)?species (?:is |looks )?(?:wrong|different)|breeds?|"
                          r"wrong (?:animal|fish|bird|shark|whale|creature|kind)|"
                          r"(?:another|different|other) (?:animal|fish|bird|shark|whale|creature|kind of \w+))\b", re.I)


def _miss_kinds(problem):
    """what kind of miss a reviewer's problem names: "overlay" (another channel's logo / watermark / ticker / chyron, burnt-in text
    or captions, a credit, a picture-in-picture card, a see-through / corner / station mark, an emblem - gate.MARK_WORDS), "slide"
    (a slide / chart / diagram / screen capture), "screen" (a text-only screen, a title / end / download card - 2026-11-15),
    "presenter" (a presenter / host / reporter / interview / a person talking to the camera) and "species" (another species / breed
    / animal: explicit words only) - [] = a wrong subject or place, a generic view, no footage (the fetch's own checks decide those
    as before). The consumers test membership: each kind is its own test"""
    p = str(problem or "")
    return [k for k, rx in (("overlay", _OVL_WHY), ("slide", _SLIDE_WHY), ("screen", _SCREEN_WHY), ("presenter", _PRES_WHY),
                            ("species", _SPECIES_WHY)) if rx.search(p)]


def _chan(c):
    """a channel name as compared: lower case, letters and digits only ("Media Whale Stock" -> "mediawhalestock")"""
    return re.sub(r"[^a-z0-9]", "", str(c or "").lower())


def _norm_title(t):
    """a picture's title without its site's dress: Commons' "File:Cephalonega_stepanovi_life_restoration_From_Ediacaran_biota.jpg"
    and Openverse's "Cephalonega stepanovi life restoration From Ediacaran biota" are ONE picture (the Ediacaran redo brought the
    refused drawing back that way: the photo claim compares urls, and the two urls differ)"""
    t = re.sub(r"^\s*file:", "", str(t or ""), flags=re.I).strip()
    t = re.sub(r"\.(jpe?g|png|gif|tiff?|webp|svg|webm|ogv|bmp)$", "", t, flags=re.I)
    return " ".join(re.sub(r"[_\s]+", " ", t).lower().split())


def _md5(path):
    """the md5 of a file (None: not readable)"""
    import hashlib
    h = hashlib.md5()
    try:
        with open(path, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 20), b""):
                h.update(b)
    except (OSError, TypeError):
        return None
    return h.hexdigest()


def _unread(r):
    """a miss for an UNREAD picture (split's cut-off / broken file - r a merge row or a shot's miss_why): its FILE was the problem,
    never its content (the War Tech review, 2026-11-24)"""
    return isinstance(r, dict) and " ".join(str(r.get("problem") or "").split()) == UNREAD


def _pic_id(e, path):
    """a picture as the redo compares it: its url, its title without the site's dress, its bytes (md5) and its CONTENT (studio.fetch
    .pic_hash, hex: the same picture in another size / from another site - member report 2026-11-10: the Ediacaran redo gave shot
    14 Openverse's copy of the diorama shot 11 showed from Commons)"""
    from studio import fetch as F
    h = F.pic_hash(path) if path else None
    return {"url": (e or {}).get("url"), "title": _norm_title((e or {}).get("title")), "md5": _md5(path) if path else None,
            "dhash": f"{h:016x}" if h is not None else None}


def _same_picture(p, q):
    """two _pic_id records of ONE picture: the same url, the same named title (3+ words: a bare "IMG 1234" names no one picture),
    the same bytes, or the same content (fetch.same_pic)"""
    from studio import fetch as F
    named = len(str(q.get("title") or "").split()) >= 3
    return bool((p.get("url") and p.get("url") == q.get("url")) or (named and p.get("title") == q.get("title"))
                or (p.get("md5") and p.get("md5") == q.get("md5")) or F.same_pic(p.get("dhash"), q.get("dhash")))


def _fetch_checks(path, e, line, score=None, archive=False, owner=None):
    """the first fetch's own refusals on a redo's new clip / picture - studio.gate's checks, the same functions the fetch calls
    (never a copy: they get stricter there) -> the first reason, or None: a title / channel rule (a YouTube upload; an archive
    video: modern footage too); a video: another channel's mark / captions / burnt-in text, a slide, a still / black clip, the
    picture check's slide score; a picture: a logo / flat graphic by its name or pixels, a drawing with text on a page (a search's
    picture - never a subject-pool photo, as in the fetch), burnt-in text / a slide as far as the gate reads a still. line = the
    subject + what the narrator says over the shot + its must_show (a gate.LineWords: what the narrator says alone keeps a text
    screen, never the subject - 2026-11-15 review) -
    only a line ABOUT text keeps text (gate.DOC_WORDS / LOGO_LINE), never a search's words (member report 2026-11-10: the fetch's
    exemption came from the searches). owner = gate.owner_mark's answer for this line and clip: its corner mark is the owner's
    own bug, as in the fetch (footage round 3, batch 12)"""
    from studio import gate as G
    okw = {"owner": owner} if owner else {}                     # (keyword only when set: the selftests' fakes take 2 arguments)
    title, ch = str(e.get("title") or ""), str(e.get("channel") or "")
    why = ((G.title_reason(title, line) or G.channel_reason(ch) or G.reupload_reason(title, ch)   # (round 3 gap 10: a re-upload)
            or (G.modern_reason(title, line) if archive else None))
           if e.get("platform") == "youtube" else None)
    if e.get("kind") == "image":
        # a subject-pool photo gets no logo / flat-graphic test, as in the fetch (only a SEARCH's picture does - fetch._no_logo):
        # graphic_reason calls a plane against a clear sky a flat graphic (the code review 2026-11-11: both Learjet videos' pool
        # photos of a Learjet 60 in flight, "match 0.600", refused 78 % / 70 % flat colour)
        pool = bool(e.get("pool")) or e.get("query") == "subject photos"
        return (why or (None if pool else G.logo_name_reason(f"{title} {e.get('url') or ''}", line) or G.graphic_reason(path, line))
                or G.overlay_reason(path, line, **okw) or G.slide_reason(path, line))
    G.prefetch(path)
    return (why or G.overlay_reason(path, line, **okw) or G.slide_reason(path, line) or G.file_reason(path)
            or (G.slide_prob(path, score, line) or (None, None))[1])


def _film_rows(root):
    """the subject films of this project (pool/subject_films.json, studio.fetch.subject_films) -> [film dict]; [] = none"""
    from studio import fetch as F
    return [f for f in _jload(os.path.join(root, "pool", F.FILMS_FILE)).get("films") or [] if isinstance(f, dict)]


def _films_gone(root):
    """the subject films retired for this video (a mark, an essay: "bad" in pool/subject_films.json - fetch.film_note) -> {name}"""
    return {f.get("name") for f in _film_rows(root) if f.get("bad") and str(f.get("name") or "").startswith("sf_")}


def _film_mark(why):
    """a refusal that is a channel's MARK burnt into the clip - gate.overlay_reason's logo / watermark / burnt-in text-logo, the
    fetch's own rule for a subject film (fetch._film_pick) - on every take of its film. Never its captions, a face, a slide or a
    still: those are one take's (footage round 3, gap 22)"""
    from studio import gate as G
    w = str(why or "")
    return w.startswith(G.OVERLAY_WHY) and bool(re.search(r"logo|watermark|mark", w))


def _rejected_videos(root, owner=None):
    """{video id: {"overlay" / "slide" / "still"}} - the videos a fetch of this project refused for a burnt-in logo / watermark /
    captions / text, a sure slide deck, a 3D render or a still picture (rejected.jsonl, "<id>@<s>" rows; the reasons' starts:
    gate.OVERLAY_WHY / RENDER_WHY). fetch keeps these verdicts for ONE run (Claims.bad_vids) and a redo is a run of its own: the
    Ediacaran redo downloaded 14 such moments again in its 34 tries.
    A subject film's rows (fetch's "<id>@<s> (subject film '...')", and the redo check's plain "<id>@<s>" of a film id that
    pool/subject_films.json lists) count only for its MARK - one take's captions / face / slide never stand for the whole film, its
    other takes are cut on this PC (footage round 3, gap 22: fetch's rows never parsed, the redo's plain caption row banned the
    whole film on every later redo shot).
    owner(video id) -> True: that video is the line's own broadcaster's upload (gate.owner_mark - footage round 3, batch 12, the
    test day's shark 12: BBC Earth's Planet Earth clip refused for its BBC corner bug went on the BBC line's avoid list) - its
    CORNER-mark rows count for nothing; its captions / ticker / text rows still do"""
    from studio import gate as G
    out = {}
    try:
        fh = open(os.path.join(root, "rejected.jsonl"), encoding="utf-8")
    except OSError:
        return out
    fids = {f.get("id") for f in _film_rows(root) if f.get("id")}
    with fh:
        for ln in fh:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            m = (re.fullmatch(r"([A-Za-z0-9_-]{11})@\d+(?:\.\d+)?( \(subject film .*\))?", str((r or {}).get("source") or "").strip(),
                              re.S) if isinstance(r, dict) else None)
            why = str(r.get("reason") or "") if m else ""
            if not m or "remembered" in why:                            # (a moment fetch's own memory skipped: no new verdict)
                continue
            if r.get("check") == "overlay_more":                        # (footage round 3, batch 9: the stricter passes' verdict -
                continue                                                # one shot's, its false alarm kept the old clip there: never
            #                                                             a whole-video verdict for every later redo shot)
            if owner is not None and _corner_mark(why) and owner(m.group(1)):
                continue                                                # (batch 12: the owner's own bug on its owner's line)
            if m.group(2) or m.group(1) in fids:                        # (a subject film: its mark only)
                kind = "overlay" if _film_mark(why) else None
            else:
                kind = ("overlay" if why.startswith(G.OVERLAY_WHY)
                        else "still" if why.startswith("still image")
                        else "slide" if ((why.startswith("slide / ") and ("left for this run" in why or "picture check: slide" in why))
                                         or why.startswith(G.RENDER_WHY))
                        else None)                                      # (a deck seen once by the pixel test alone: tried last there)
            if kind:
                out.setdefault(m.group(1), set()).add(kind)
    return out


def _search_hits(root):
    """every hit of the project's search memory (searches.json) once: [{"id", "title", "channel", "verified"}]"""
    out, seen = [], set()
    for s in _jload(os.path.join(root, "searches.json")).get("searches") or []:
        for h in (s.get("hits") if isinstance(s, dict) else None) or []:
            if isinstance(h, dict) and h.get("id") and h["id"] not in seen:
                seen.add(h["id"])
                out.append({"id": h["id"], "title": h.get("title") or "", "channel": h.get("channel") or h.get("uploader") or "",
                            "verified": h.get("channel_is_verified")})
    return out


def _corner_mark(why):
    """a refusal for a static mark in a frame's corner (gate._mark "corner") - the one gate.owner_mark's exemption covers"""
    from studio import fetch as F
    return F._corner_mark(why)


def _owner_lines(root, plan):
    """{shot id: what the line says and shows, as written} - the words said over it, its must_show, its overlays' kickers / texts
    (fetch._owner_text's words; footage round 3, batch 12: gate.owner_mark reads them)"""
    words = _jload(os.path.join(root, "words.json")).get("words") or []
    st = lambda x: float(x.get("start") or 0) if isinstance(x.get("start"), (int, float)) else 0.0
    S = sorted([s for s in plan.get("shots") or [] if isinstance(s, dict)], key=st)
    out = {}
    for k, s in enumerate(S):
        end = st(S[k + 1]) if k + 1 < len(S) else st(s) + 8.0
        a = st(s) - 0.3
        said = " ".join(str(w.get("w", "")) for w in words if isinstance(w.get("s"), (int, float)) and a <= w["s"] < end)
        ov = [str(o.get(x) or "") for o in s.get("overlays") or [] if isinstance(o, dict) for x in ("kicker", "text")]
        ms = "" if s.get("ms_parent") else str(s.get("must_show") or "")
        out[s.get("id")] = " | ".join(x for x in [said, str(s.get("text") or ""), ms, *ov] if x.strip())
    return out


def _owner_of(line, e, hits):
    """gate.owner_mark for a clip entry / a video id on this line (hits: {id: search hit} - its channel's verified mark lives only
    in the search memory) -> the owner's name, or None"""
    from studio import gate as G
    e = e if isinstance(e, dict) else {"id": e}
    h = hits.get(e.get("id")) or {}
    return G.owner_mark(line, e.get("title") or h.get("title"), e.get("channel") or h.get("channel"), h.get("verified"))


MARK_SHOTS = 2              # a channel whose clips were refused for a burnt-in mark on this many shots is banned for every shot


def _mark_chans(plan, com=False):
    """the channel bans of a redo -> ({shot id: {channel}}, {channel}): the channels whose clip the review - or a redo's own check -
    refused ON that shot for a burnt-in mark (the shot's "avoid_channels"; an older plan: its miss_why), and the ones refused so on
    MARK_SHOTS+ shots (a channel that marks every upload - a news ticker, a drone company's logo: banned for every shot). One
    credit line in one upload never bans a channel from the whole video (the fix-up review 2026-11-11: Ediacaran shot 14's
    "credit: Franz Anthony" put all 8 Life Through Time uploads, its Dickinsonia film too, in the avoid list of every redo shot).
    Channel keys as _chan gives them. com = a commentary video (2026-11-18 review): only its RE-UPLOADERS - a refused clip marked
    "reupload" (miss_why) / an "avoid_channels" name that is no official channel; its official channels' own logo never bans them."""
    from studio import commentary as CM
    own, stock = {}, set()
    for s in plan.get("shots") or []:
        mw = s.get("miss_why") if isinstance(s.get("miss_why"), dict) else {}
        cs = {_chan(c) for c in s.get("avoid_channels") or [] if _chan(c) and not (com and CM.official_channel(c))}
        if com and not mw.get("reupload"):
            mw = {}                                                     # (an official channel's verdict: never a ban)
        # (footage round 3, gap 21 - critic A: a verdict on ONE TAKE of a subject film - its captions, "take" in miss_why, _verdict -
        # bans that take only; its channel derived here came back through _seed_avoid and fetch._chan_bans, and the whole film went)
        if "overlay" in (mw.get("kinds") or []) and _chan(mw.get("channel")) and not mw.get("take"):
            cs.add(_chan(mw.get("channel")))
            # (2026-11-15, bug mwi43ab8: a stock site's preview mark - a channel that re-uploads them carries it on every upload:
            # banned at once. Its review: only the site's MARK - gate.STOCK_MARK, never a Getty photo credit or a "Shutterstock-
            # style" look - and never a news channel's: its one licensed still with an agency's mark waits for MARK_SHOTS.
            # 2026-11-16 review 4: only a mark across the picture - never one in a corner / at the bottom / small (gate.
            # stock_mark_wide) - and a news channel by its outlet's name too: CNN, Reuters, AP, Bloomberg ... (gate.news_channel)
            if _stock_wide(mw.get("problem")) and not _news_chan(mw.get("channel")):
                stock.add(_chan(mw.get("channel")))
        if cs:
            own[s.get("id")] = cs
    n = collections.Counter(c for cs in own.values() for c in cs)
    return own, {c for c, k in n.items() if k >= MARK_SHOTS} | stock


def _seed_avoid(root, plan, targets):
    """before a redo's fetch: each redo shot avoids for good (plan.json "avoid": the fetch skips those videos, no try spent) the
    videos an earlier fetch of this project refused for a burnt-in mark or a slide (not on a line about text / screens - fetch's
    own rule, gate.DOC_WORDS -, but always when the review refused THIS shot for text) or a still, and every upload in the search
    memory of a channel the review refused for a burnt-in mark on THIS shot, or on MARK_SHOTS+ shots (_mark_chans) -> (the ids
    refused earlier, the ids of refused channels) it added. A commentary video: no channel ban (its official channels' logo)."""
    from studio import gate as G, commentary as CM
    com = CM.for_plan(plan, os.path.basename(os.path.normpath(root)))[0]
    bad, (own, wide) = _rejected_videos(root), _mark_chans(plan, com)   # (a commentary video: its re-uploaders only)
    # (footage round 3, batch 12: a line that names a broadcaster keeps that broadcaster's own uploads refused for their corner bug
    # only - gate.owner_mark - the test day's BBC line had BBC Earth's Planet Earth clip on its avoid list)
    olines = {} if com else _owner_lines(root, plan)
    named = {i for i, t in olines.items() if any(re.search(rx, t.lower()) for rx, _ in G.BROADCASTERS)}
    allh = _search_hits(root) if own or wide or named else []
    hits = allh if own or wide else []
    hmap = {h["id"]: h for h in allh}
    by = {s["id"]: s for s in plan["shots"]}
    n_bad, n_ch = set(), set()
    for i in targets:
        s = by.get(i)
        if not s or s.get("kind") == "card":
            continue
        kinds = set((s.get("miss_why") or {}).get("kinds") or []) if isinstance(s.get("miss_why"), dict) else set()
        line = " ".join([plan.get("subject") or "", s.get("text", ""), *s.get("queries", [])])   # (fetch's line words - an
        #                                                         English line's on a non-English video too: fetch._line_words)
        docs = bool(G.DOC_WORDS.search(line)) and not kinds & {"overlay", "slide"}
        av = s.setdefault("avoid", [])
        bad_i = (_rejected_videos(root, owner=lambda v, t=olines[i]: bool(_owner_of(t, v, hmap)))
                 if i in named and "overlay" not in kinds else bad)   # (the review refused THIS shot for a mark: no exemption)
        for v, ks in bad_i.items():
            if ("still" in ks or (ks & {"overlay", "slide"} and not docs)) and v not in av:
                av.append(v); n_bad.add(v)
        chans = own.get(i, set()) | wide
        for v in (h["id"] for h in hits if _chan(h["channel"]) in chans) if chans else ():
            if v not in av:
                av.append(v); n_ch.add(v)
        if not av:
            s.pop("avoid")                                              # (no empty list, never a None id)
    return n_bad, n_ch


def _keep_dir(root):
    return os.path.join(_rv(root), "redo_keep")


def _keep_old(root, before):
    """a copy of each redo shot's clip before its fetch (review/redo_keep/<id>.<ext>): the redo's own check (_redo_check) scores it
    and puts it back when the new clip repeats the refused problem - fetch's own copy (media/shot_<id>.prev.*) goes once the new
    clip is saved. A copy that cannot be made (a full disk): that shot's new clip is checked but never refused (said)"""
    from studio import fetch as F                                       # (2026-12-01: F._rm - a copy another program holds open
    kd = _keep_dir(root)                                                #  is tried again for fetch.LOCK_WAIT_S, never raised)
    for sid, e in before.items():
        for f in glob.glob(os.path.join(glob.escape(kd), glob.escape(str(sid)) + ".*")):
            F._rm(f)
        src = os.path.join(root, e["file"]) if isinstance(e, dict) and e.get("file") else ""
        if not os.path.isfile(src):
            continue
        dst = os.path.join(kd, f"{sid}{os.path.splitext(src)[1].lower()}")
        try:
            os.makedirs(kd, exist_ok=True)
            shutil.copy2(src, dst)                                      # (its time too: the judged clip as it was)
        except OSError as x:
            F._rm(dst)
            print(f"[review] redo: shot {sid}'s clip could not be kept aside ({type(x).__name__}) - its new clip is checked, never refused")


def _drop_keep(root, ids):
    from studio import fetch as F
    kd = _keep_dir(root)
    for i in ids:
        for f in glob.glob(os.path.join(glob.escape(kd), glob.escape(str(i)) + ".*")):
            F._rm(f)                                                    # (held by another program: retried - fetch.LOCK_WAIT_S)
    with contextlib.suppress(OSError):
        os.rmdir(kd)                                                    # (only when empty: another part's copies stay)


def _kept_copy(root, sid):
    return next(iter(sorted(glob.glob(os.path.join(glob.escape(_keep_dir(root)), glob.escape(str(sid)) + ".*")))), None)


def _put_back(root, reg, sid, old, keep_f, now, why, moved=None, how="search"):
    """a refused new clip -> the old clip back as this shot's OWN file (fetch's "nothing better" put-back: stamped "kept" - still a
    miss), a shot that had no footage gets its no-footage entry back; the refused clip's file goes when no other shot plays it.
    reg changed in place (a shot that plays the name written gets its own copy first: its id into moved) -> the entry, or None
    (no copy to put back). Its "refused" record holds how (_redo_check's "search" / "keep"): a redo stopped later in its check
    carries the once-more search of these shots on from it (redo_after)"""
    sid = str(sid)
    if old.get("file"):
        if not (keep_f and os.path.isfile(keep_f)):
            return None
        rel = f"media/shot_{sid}{os.path.splitext(keep_f)[1]}"
        _give_own(root, reg, lambda f: f == rel, keep=(sid,), changed=moved)
        try:
            shutil.copy2(keep_f, os.path.join(root, rel))
        except OSError:                                # (2026-12-01, the media-lock review: the shot's own file held by another
            from studio import srcjson as SJ           #  program that shares only reading - a player: the old clip goes back
            rel = SJ.free_media(reg, sid, os.path.splitext(keep_f)[1], avoid={rel})   # under a name no entry plays, as the
            shutil.copy2(keep_f, os.path.join(root, rel))                              # fetch's own put-back does)
        os.utime(os.path.join(root, rel))              # newer than check frames cached for the refused clip (as fetch's put-back)
        ent = {**old, "file": rel, "kept": time.strftime("%Y-%m-%d %H:%M:%S")}
    else:
        ent = dict(old) if old else {"platform": "none", "file": None, "kind": "card", "from": 0, "to": 0}
    if now.get("redo_at"):
        ent["redo_at"] = now["redo_at"]                # (the fetch's stamp: the assembly line sees the shot done)
    ent["refused"] = dict({k: now.get(k) for k in ("platform", "id", "title", "channel", "url", "from", "to") if now.get(k) is not None},
                          why=why[:200], how=how)
    nf = now.get("file")
    if nf and nf != ent.get("file") and not any(isinstance(e, dict) and e.get("file") == nf for k, e in reg.items() if k != sid):
        from studio import fetch as F                  # (2026-12-01: the refused clip held by another program - the Editor window,
        F._rm(os.path.join(root, nf))                  #  a player: tried again for fetch.LOCK_WAIT_S, never raised; no entry plays it)
    reg[sid] = ent
    return ent


def _redo_check(slug, targets, before, again=False):
    """the redo's NEW clips checked against the review's verdict (the shot's "miss_why") before they count -> {shot id: (why, how,
    youtube)}, how = "search" (another video may do: the console's redo - again=True - searches it once more) or "keep" (a soft
    miss keeps its higher-scoring old clip; a photo search would bring the same picture back). Refused:
    - the same picture as the refused one (its url, its title without the site's dress, its bytes or its content - _pic_id: the
      same picture in another size) - from another site too;
    - an upload of a watermarking stock / archive seller (gate.channel_reason), one whose title names a stock site as its source
      (gate.stock_reason, read against the fetch's own line words - its searches too: its preview re-uploaded, 2026-11-15; the
      channel banned for that shot, for every shot after MARK_SHOTS shots - never at once on a title, its review) or of a channel
      the review refused for a burnt-in mark on this shot, or on MARK_SHOTS+ shots (_mark_chans);
    - for a miss refused for a burnt-in mark / a slide: the overlay and slide checks with no exemption (on the member's tool a
      line about "data centers" skipped them in the fetch - the Fox Business ticker came back that way; a line about screens,
      documents or maps still skips them there); for a miss refused for a text-only screen / a title card ("screen", 2026-11-15
      review): the text-screen test with the LINE's own exemption (gate.LineWords); for a miss refused for a presenter: a big
      face in even 1 of its 5 frames (gap 21);
    - for a soft miss: a clip that scores lower than its old clip for the shot's words (both scored the same way: a relative test;
      both under gate.NEAR_ZERO = a tie, the old clip stays - gate.soft_worse), and any clip / picture the first fetch's gate
      checks refuse, with no exemption from the searches' words (_fetch_checks);
    - footage round 3, batch 9: a soft miss's new video and an overlay verdict's new clip also get the gate's stricter passes
      (gate.overlay_more: one frame's wide subtitle, a mark in 4 of 5 frames, 3-frame medians - measured, not yet on the first
      fetch). Their refusal is this shot's only: kept / searched once more as above, but no channel ban, no retired subject film
      (that take avoided) and its rejected.jsonl row ("check": "overlay_more") is no whole-video verdict for later redos.
    Each refused clip: rejected.jsonl, its old clip back (_put_back), its video avoided for the shot (a picture: "avoid_photos"; a
    subject film's take refused for something of that take: only the take, "avoid_takes" - gap 21), its channel in the shot's
    "avoid_channels" when the reason was a burnt-in mark (never for a film take's captions). A commentary video: only the same picture and the
    watermarking sellers - its official channels' footage carries their logo (never a forced overlay check, never a channel ban;
    a re-upload's new clip - "reupload": true, 2026-11-17 - gets the overlay / slide check of an overlay / slide verdict)
    and fetch's picture check is off for it (no soft-score test). Never while a fetch of the project runs (the assembly line: its
    redo shots are checked when that fetch has ended - the 2nd look sees the others)."""
    from studio import gate as G, joblock, commentary as CM, srcjson as SJ
    root = os.path.join("projects", slug)
    info = joblock.holder(slug)
    if info and info.get("pid") != os.getpid():
        print(f"[review] redo: {info.get('what', 'a footage fetch')} of this project is running - its new clips are not checked "
              f"against the review here (the 2nd look sees them)")
        return {}
    pp, sp = os.path.join(root, "plan.json"), os.path.join(root, "sources.json")
    try:
        plan = json.load(open(pp, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    reg = SJ.read(sp)
    by = {s["id"]: s for s in plan.get("shots") or []}
    com = CM.for_plan(plan, slug)[0]
    own, wide = _mark_chans(plan, com)
    bare = lambda e: {k: v for k, v in (e or {}).items() if k not in ("file", "redo_at")}
    refused = {}
    words = _jload(os.path.join(root, "words.json")).get("words") or []
    S = sorted(plan.get("shots") or [], key=lambda x: x.get("start", 0))
    end = {x["id"]: (S[k + 1]["start"] if k + 1 < len(S) else x.get("start", 0) + 8.0) for k, x in enumerate(S)}
    said = lambda s: " ".join([plan.get("subject") or "", _said(words, s.get("start", 0), end.get(s["id"], 0)), str(s.get("must_show") or "")])
    # (2026-11-15 review: the line alone - what is said over the shot - for the text-screen test's exemption (gate.LineWords), and
    # the fetch's own line words - subject + line + its searches - for the stock-site title rule: a clip the fetch kept because
    # its searches named the site was refused here, and its channel banned)
    line = lambda s: _said(words, s.get("start", 0), end.get(s["id"], 0)) or str(s.get("text") or "")
    fwords = lambda s: " ".join([plan.get("subject") or "", str(s.get("text") or ""), *map(str, s.get("queries") or [])])
    from studio import vlang as VL
    lang = VL.video_lang(root)                                          # (2026-11-16, bug mwf3kh6m) a non-English voice-over:
    if G.foreign(lang):                                                 # its line is read in English - its must_show_en, never
        said = lambda s: " ".join([plan.get("subject") or "", str(s.get("must_show_en") or "")])   # the words said nor the
        #   must_show (its title card), as an English line's own words and must_show here. Its review (2026-11-16): the line
        #   alone (`line`, the text-screen test's exemption) stays the words said and the fetch's line words (`fwords`) an
        #   English line's - the planner's caption named a website and kept a typed list of casinos (fetch._line_words)
    olines, hmap = (None, None)                                         # (batch 12: gate.owner_mark's words, read when asked)

    def owner_kw(s, e):                                                 # the line's own broadcaster's upload: its corner bug is
        nonlocal olines, hmap                                           # no refusal (gate.owner_mark - the test day's shark 12)
        if com or e.get("platform") != "youtube" or not e.get("id"):
            return {}
        if olines is None:
            olines, hmap = _owner_lines(root, plan), {h["id"]: h for h in _search_hits(root)}
        o = _owner_of(olines.get(s.get("id"), ""), e, hmap)
        return {"owner": o} if o else {}
    for i in targets:
        sid, s = str(i), by.get(i)
        now, old = reg.get(sid) or {}, before.get(sid) or {}
        if (s is None or sid not in before or not now.get("file") or now.get("kind") == "card" or bare(now) == bare(old)
                or (now.get("kept") and now.get("kept") != old.get("kept"))):
            continue                                                    # no new clip: nothing to judge
        f = os.path.join(root, now["file"])
        if not os.path.isfile(f):
            continue
        mw = s.get("miss_why") if isinstance(s.get("miss_why"), dict) else {}
        kinds, keep_f = set(mw.get("kinds") or []), _kept_copy(root, sid)
        why, how, pic, whole, more = None, "search", None, False, False
        try:
            if now.get("kind") == "image":
                pic = _pic_id(now, f)                                   # (its url, title, bytes and content)
                pics = [p for p in s.get("avoid_photos") or [] if isinstance(p, dict)]
                if old.get("kind") == "image" and not _unread(mw):      # (an UNREAD file's own picture may come back, whole - the
                    pics.append(_pic_id(old, keep_f))                   #  shot's earlier refusals still hold: War Tech round 2)
                if any(_same_picture(p, pic) for p in pics):
                    why, how = "the same picture the review refused came back (from another site)", "keep"
            if not why and now.get("platform") == "youtube":
                ch = now.get("channel") or ""
                # (footage round 3, gap 10: a broadcaster's / its show's title on another channel - a re-upload, refused with one
                # more search, this video avoided; no channel ban - that is for marks only; on any line: Rona's call)
                why = G.channel_reason(ch) or (None if com else G.reupload_reason(now.get("title"), ch)) or (
                    f"an upload of '{ch}', a channel whose clip the review refused for a burnt-in mark"
                    + ("" if _chan(ch) in own.get(i, set()) else f" on {MARK_SHOTS}+ shots"
                       if sum(1 for cs in own.values() if _chan(ch) in cs) >= MARK_SHOTS else " (a stock site's mark across the picture)")
                    if _chan(ch) in own.get(i, set()) | wide and (not com or now.get("reupload")) else None)
                # (2026-11-15, bug mwi43ab8: a stock site's preview, any channel - read against the fetch's own line words)
                why = why or G.stock_reason(now.get("title"), f"{fwords(s)} {said(s)}")
                whole = bool(why)                                       # (a seller / a re-upload / a banned channel: the video's)
            # (2026-11-17: a commentary video's re-upload - "reupload": true, not the work's own channel - gets them too; its
            # official channels' own logo never)
            if not why and (not com or now.get("reupload")) and kinds & {"overlay", "slide"} and now.get("kind") == "video":
                why = G.overlay_reason(f, "") or G.slide_reason(f, "")    # (no exemption: the review refused THIS shot's clip for it)
                # (footage round 3, batch 9 - gaps 27 / 28 / C1: the review saw a burnt-in mark / text on THIS shot and the gate
                # missed it once - the measured stricter passes too, after the gate's own (its verdicts stay as they were). One
                # more search as for any overlay; a false alarm costs that search and the old clip back - never a channel)
                if not why and "overlay" in kinds:
                    why = G.overlay_more(f, "")
                    more = bool(why)
            # (2026-11-15 review: a text-only screen / a title card verdict - "screen" - the text-screen test with the line's own
            # exemption, never the overlay check: a code screen on a line about code stays, a 1-2 line card goes on any line)
            if not why and not com and "screen" in kinds and now.get("kind") == "video":
                why = G.slide_reason(f, G.LineWords(fwords(s), line(s)))
            # footage round 3, gap 21: the review refused THIS shot for a presenter - the fetch's face check (a big face in 2 of 5
            # frames, fetch.HEAD_MIN) had passed that clip, so the new clip is refused for a big face in even 1 of its 5 frames
            # (only on a presenter verdict: the 1-of-5 rule refuses riders / workers in clean clips - fetch's 2026-11-04 numbers)
            if not why and not com and "presenter" in kinds and now.get("kind") == "video":
                from studio import fetch as F
                d = G.memo_dur(f)
                if F._head_at(f, F._head_times(d if d is not None else F._probe(f)[2]), need=1):
                    why = "talking head (1 of 5 frames; the review refused this shot for a presenter)"
            # (never the reviewer's "fix" as a picture-check wording: in a real redo of the Stargate sample its "... without another
            # channel's watermark" scored Oracle's own aerial of the campus on red dirt - the best clip there is - at 0.0063, and
            # the picture check does not know "Stargate Abilene"; a refusal bans the video from the shot for good)
            if not why and not com and s.get("miss") == "soft" and keep_f:   # (a commentary video: fetch's picture check is off
                w = G.wanted(s, lang)                                           # for the work's own uploads - it knows no character)
                n_sc, o_sc = G.score(f, w), G.score(keep_f, w)
                # (footage round 3, gap 3: gate.soft_worse - two scores both under gate.NEAR_ZERO are a tie, not an order: in the
                # QA redos it refused a photo on 0.000 < 0.001 and let 0.003 > 0.001 through. A tie keeps the old clip - NOT decided,
                # it sits next to gap 19 (Rona's soft-miss policy); the same test is fetch's bar for a soft redo's picks)
                if G.soft_worse(n_sc, o_sc):
                    why, how = ((f"it scores lower than the old clip for this line (match {n_sc:.3f} < {o_sc:.3f}) - a soft miss keeps "
                                 f"its old clip") if n_sc < o_sc else
                                (f"neither it nor the old clip shows the line to the picture check (match {n_sc:.3f} / {o_sc:.3f}, "
                                 f"both under {G.NEAR_ZERO}) - a soft miss keeps its old clip")), "keep"
                # ...and never for a clip the first fetch would refuse (member report 2026-11-10: the Ediacaran redo swapped shot
                # 4's soft ice-floe clip for a photo with a burnt-in caption bar - its score was higher): every gate check the
                # fetch runs, with no exemption from the searches' words (_fetch_checks)
                okw = {} if why else owner_kw(s, now)               # (a text screen's exemption: the line alone - 2026-11-15)
                g = None if why else _fetch_checks(f, now, G.LineWords(said(s), line(s)), n_sc, bool(plan.get("archive")), **okw)
                if g:
                    why, how = f"{g} - a soft miss keeps its old clip", ("search" if now.get("platform") == "youtube" else "keep")
                # (footage round 3, batch 9 - gaps 27 / 28 / C1: a soft miss's new VIDEO also passes the gate's measured stricter
                # passes - gate.overlay_more: a single wide subtitle, a mark from the 2nd frame on, a logo on 3 frames, all missed
                # by the gate today - with the same line words (a line about text keeps it). Kept, never searched again: on a
                # possible false alarm the shot only keeps its old clip)
                if not why and now.get("kind") == "video":
                    g = G.overlay_more(f, said(s), **okw)
                    if g:
                        why, how, more = f"{g} - a soft miss keeps its old clip", "keep", True
        except Exception as e:                                          # noqa: BLE001 - a check that fails never loses the clip
            print(f"[review] redo: shot {i}'s new clip could not be checked ({type(e).__name__}: {str(e)[:100]}) - it stays")
            continue
        if not why:
            continue
        if now.get("film") and now.get("platform") == "youtube" and now.get("id") and not com and _film_mark(why) and not more:
            from studio import fetch as F                               # (footage round 3, gap 22: a subject film's take refused
            F.film_note(root, now["id"], why, by="redo")                # for its mark - the mark is on every take: retired for the
            #                                                             whole video in pool/subject_films.json, every later run)
        moved = set()
        ent = _put_back(root, reg, sid, old, keep_f, now, why, moved, how)
        if ent is None:
            print(f"[review] redo: shot {i}'s new clip repeats the review's problem ({why}) - but its old clip was not kept aside: "
                  f"the new one stays (its 2nd look decides)")
            continue
        SJ.merge(sp, {k: reg[k] for k in moved | {sid}}, [str(x["id"]) for x in plan.get("shots") or []])   # (at once: its file
        #                                                                                                    is the old one now)
        yt = now.get("platform") == "youtube" and bool(now.get("id"))
        refused[i] = (why, how, yt)
        # footage round 3, gap 21: a subject film's take on this PC refused for something of THAT take (its captions, a face, a
        # slide, a lower score) - never its mark (retired above), never the video's own (a seller, a re-upload, a banned channel)
        # - is avoided as that take ("avoid_takes"), with no channel ban: the film's other takes are cut here, no download
        tk = None
        if yt and now.get("film") and not com and not whole and (more or not _film_mark(why)):   # (batch 9: a stricter pass's
            from studio import fetch as F                                                         # mark - that take only)
            tk = F.take_rec(now, root)
        c = _chan(now.get("channel")) if yt else ""
        ban = bool(c and (not com or now.get("reupload")) and not tk and not more   # (batch 9: never for a stricter pass's verdict)
                   and (why.startswith(("another channel's logo", "burnt-in caption", "watermarked")) or "a channel whose clip" in why)
                   and c not in own.get(i, set()))
        if ban:
            own.setdefault(i, set()).add(c)                             # (this shot's: a 2nd shot bans it for all - a stock-site
            if sum(1 for cs in own.values() if c in cs) >= MARK_SHOTS:  # title too, never at once: the title alone is no mark seen,
                wide.add(c)                                             # and a news upload naming the company was one - 2026-11-15)
        # (at once too, never only after the last shot: a redo stopped later in this check keeps them - the fix-up review
        # 2026-11-11: its carry-on skips the shots refused before the stop, and their refused video / channel came back)
        _avoid_add(pp, i, [now["id"]] if yt and not tk else [], [pic] if pic else [], now["channel"] if ban else None,
                   [tk] if tk else [], [now["lib"]] if now.get("lib") and _lib_here(now) else [])
        _lib_refused(slug, s, now, why)                                 # (Smart finder: a library pick refused - its row learns it)
        G.log(slug, sid, f"{now['id']}@{float(now.get('from') or 0):.0f}" if yt else (now.get("title") or now.get("url") or ""),
              f"{why} (review redo: refused before its 2nd look)", **({"check": "overlay_more"} if more else {}))
        print(f"[review] redo: shot {i}'s new clip '{(now.get('title') or '')[:50]}' refused - {why} -> its old clip is back"
              + ((" (searched once more, this take of the subject film avoided)" if tk else " (searched once more, this video avoided)")
                 if again and how == "search" and yt else ""), flush=True)
    return refused


def _avoid_add(pp, i, vids, pics, chan=None, takes=(), libs=()):
    """a clip _redo_check refused -> its video / picture into shot i's "avoid" / "avoid_photos", its channel (refused for a burnt-in
    mark) into the shot's and the console's "avoid_channels" - in the LATEST plan.json (a graphics merge may have written it);
    takes = a subject film's take refused for something of that take: shot i's "avoid_takes" (footage round 3, gap 21); libs =
    a library pick's row (Smart finder): shot i's "avoid_lib" - never offered to that shot again"""
    with open(pp, encoding="utf-8") as fh:
        plan = json.load(fh)
    s = next((x for x in plan.get("shots") or [] if x.get("id") == i), None)
    for v in vids if s is not None else []:
        if v not in s.get("avoid", []):
            s.setdefault("avoid", []).append(v)
    for v in libs if s is not None else []:
        if str(v).isdigit() and int(v) not in s.get("avoid_lib", []):
            s.setdefault("avoid_lib", []).append(int(v))
    for t in takes if s is not None else []:
        if t not in s.get("avoid_takes", []):
            s.setdefault("avoid_takes", []).append(t)
    for p in pics if s is not None else []:
        if p not in s.get("avoid_photos", []):
            s.setdefault("avoid_photos", []).append(p)
    if chan:
        if s is not None and _chan(chan) not in {_chan(x) for x in s.get("avoid_channels") or []}:
            s.setdefault("avoid_channels", []).append(chan)
        if _chan(chan) not in {_chan(x) for x in plan.get("avoid_channels") or []}:
            plan.setdefault("avoid_channels", []).append(chan)                  # (every channel refused so: the console's list)
    _write_json(pp, plan)


def _jload(path):
    """a small JSON object file -> its dict ({} when missing / broken / not an object)"""
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _write_json(path, data):
    """a JSON file written whole: its own tmp file, then os.replace - retried while a reader holds the file (Windows), the error
    raised after the 5th try; the tmp never stays behind"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)       # (review/ may not exist yet: a redo right after `review sheets`)
    tmp = path + f".{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        for k in range(5):                                             # (2026-12-05 re-review: on Windows a reader holding the
            try:                                                       #  file open for a moment - the page's status, kept_shots,
                os.replace(tmp, path)                                  #  a sync client - blocks the rename: studio/effort.py's own
                break                                                  #  retry; then the error goes up, and no .tmp stays behind)
            except PermissionError:
                if k == 4:
                    raise
                time.sleep(0.05 * (k + 1))
    finally:
        if os.path.exists(tmp):
            with contextlib.suppress(OSError):
                os.remove(tmp)


# ------------------------------------------------------------------ a console redo that stopped carries on (member report 2026-11-11)
# A member's 402-shot video (290 line-check misses, ~1.3 min a shot without an NVIDIA card): `review redo`, run as a Claude background
# task, died 3 times with no error (such a task ends when the Claude app restarts / updates or the chat closes). Everything a redo
# does after its fetch - the check of the new clips, misses.json's "redone" marks, redone.json, the clips kept aside - came only once
# the WHOLE fetch was over, so each `review redo` again rephrased the searches of every unmarked shot once more (requery: its earlier
# searches no longer matched), fetched the finished shots that had kept their clip again, re-searched a no-footage shot's NEW clip
# with its video avoided for good, and never checked the new clips it left out as "changed since the review". Now the console's redo
# keeps a journal, review/redo_run.json (its shots, their entries before the fetch, who runs it), and the next `review redo` carries
# a stopped one on FIRST: the shots its fetch finished stay as they are (never searched again), only the others are fetched - with
# the searches it gave them -, then the bookkeeping of every shot (redo_after). The assembly line's parts never keep one.
REDO_RUN = "redo_run.json"


def _run_path(root):
    return os.path.join(_rv(root), REDO_RUN)


def _run_get(root):
    """the console redo's journal ({} = none)"""
    jr = _jload(_run_path(root))
    return jr if isinstance(jr.get("targets"), list) and isinstance(jr.get("before"), dict) else {}


_PC = []


def _pc():
    """this computer in a journal: the licence's device code (a hash of the operating system's own id of this PC, the same in every
    process) - None when it cannot be read"""
    if not _PC:
        try:
            from rona_license import device_code
            _PC.append(device_code())
        except Exception:                                               # noqa: BLE001
            _PC.append(None)
    return _PC[0]


def _run_put(root, jr, **kw):
    """the journal written - its redo run by THIS process from now on (pid + when it took it over, on this computer)"""
    jr.update(kw, pid=os.getpid(), pid_at=round(time.time(), 1), pc=_pc())
    _write_json(_run_path(root), jr)


def _run_drop(root):
    with contextlib.suppress(OSError):
        os.remove(_run_path(root))


def _run_live(jr):
    """another process runs this journal's redo right now: its pid AND that process's start time (Windows / macOS give old pids
    to new processes - animindex.lock_alive), on THIS computer - a project copied from the member's other PC (a licence works on
    two) holds that PC's pid: here it is any process that started earlier, and the redo and app.status check pointed at each other
    (the fix-up review 2026-11-11). No computer in it (it could not be read): the pid alone"""
    from studio.animindex import lock_alive
    pid, pc = jr.get("pid"), jr.get("pc")
    if pc and _pc() and pc != _pc():
        return False
    return bool(pid) and pid != os.getpid() and lock_alive(pid, jr.get("pid_at"))


def _run_split(root, before):
    """a stopped redo's shots that changed since it began -> (finished by its own process: a newer "redo_at" - studio.fetch stamps
    every redo shot it ends, also one where nothing better came, and _put_back keeps the stamp -, changed WITHOUT one: by hand - a
    `rushes place` cut, a photo placed by hand; the fetch's own put-back and a shot's own copy change only its "file")"""
    reg = _jload(os.path.join(root, "sources.json"))
    bare = lambda e: {k: v for k, v in (e or {}).items() if k not in ("file", "redo_at")}
    at = lambda e: float((e or {}).get("redo_at") or 0)
    done = [int(i) for i, b in before.items() if at(reg.get(i)) > at(b)]
    return done, [int(i) for i, b in before.items() if int(i) not in done and bare(reg.get(i)) != bare(b)]


def _hm(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t or 0))


def _fetch(slug, ids):
    """the fetch of a redo's shots -> its exit code (RONA_REDO_FETCH_CMD, env: tests only - a JSON list, the selftests' fake fetch).
    No end-of-run contact sheets of the WHOLE video (RONA_FETCH_NO_SHEETS, as the assembly line's fetches - footage round 3, gap 25:
    every redo / resume / once-more search redrew one frame per shot of the plan, which nothing reads after a redo): the 2nd look
    draws its own (split -> lines). The rest of the environment is kept (RONA_REDO_FETCH_CMD, the proxies, PATH), with the fetch's
    own marker - never a detached redo's (2026-11-15: it ends right after its work, studio.detach marked_env). Started and waited
    for by _fetch_wait (2026-11-15)."""
    from studio import detach
    cmd = json.loads(os.environ["RONA_REDO_FETCH_CMD"]) if os.environ.get("RONA_REDO_FETCH_CMD") else [sys.executable, "-u", "-m", "studio.fetch"]
    return _fetch_wait(slug, cmd + [slug, ",".join(map(str, ids))],
                       detach.marked_env("studio.fetch", dict(os.environ, RONA_FETCH_NO_SHEETS="1")))


FETCH_EXIT_GRACE = 60          # s a fetch whose run file says it ended may take to close (RONA_FETCH_EXIT_GRACE: the selftests) -
                               # longer than a marked fetch's own hard end takes (detach.hard_exit: about 30 s at most)


class FetchWatch:
    """a fetch child whose run says it ended but whose process lives on (2026-11-15, bug mwfjey50: a member's finished fetch wrote
    its end mark and its last line, then its python.exe never closed - and the redo waiting on it hung 40 min). Each step that starts
    a fetch and waits on it asks check() while it waits: the redo here (_fetch_wait), the page's footage step (app/jobs.py run_proc)
    and the assembly line (studio/assembly.py watch_fetch). The run file of THIS run (<root>/projects/<slug>/fetch_run.json - root:
    the folder the fetch runs in - started after the fetch did, its pid p's or that of the Python its .venv launcher started) with
    an end ("how") while p still runs `grace` s later (RONA_FETCH_EXIT_GRACE, FETCH_EXIT_GRACE by default): p is ended with every
    process it started, `say` tells it, and check() gives the exit code the fetch gives that end - its run file's "rc" (the review
    2026-11-15: "done" 0 - its shots are written -, no download lane 5 - the page's stale-logins message -, an error 1), without
    one "done" 0 and any other end 1; else None. A fetch that closes by itself keeps its own exit code; one still at work is never
    touched."""

    def __init__(self, p, slug, root="", say=None, t0=None):
        self.p, self.rp = p, os.path.join(root or "", "projects", slug, "fetch_run.json")
        self.t0 = time.time() if t0 is None else t0                        # (its start: an earlier run's file is not this run's)
        self.grace = float(os.environ.get("RONA_FETCH_EXIT_GRACE") or FETCH_EXIT_GRACE)
        self.say, self.seen = say or (lambda m: print(m, flush=True)), None

    def check(self):
        if self.p.poll() is not None:                                       # (it closed by itself: its own exit code)
            return None
        d = _jload(self.rp)
        how = d.get("how")
        try:
            mine = float(d.get("started") or 0) >= self.t0 - 2             # (an earlier run's file is not this run's)
        except (TypeError, ValueError):
            mine = False
        if not how or not mine:                                             # (no end yet, or not this run's file)
            self.seen = None
            return None
        if self.seen is None:
            self.seen = time.monotonic()
        if time.monotonic() - self.seen < self.grace:
            return None
        try:
            from studio import procprio
            ours = d.get("pid") == self.p.pid or d.get("pid") in procprio.tree(self.p.pid)
        except Exception:                                                   # noqa: BLE001 - not known: never ended on a guess
            ours = False
        if not ours:                                                        # (another process's run file)
            return None
        with contextlib.suppress(Exception):                                # (the message never holds the end up)
            self.say(f"the fetch ended ({str(how)[:100]}) but its process did not close {self.grace:.0f} s later (pid {self.p.pid}) "
                     f"- it is ended now" + ("; its shots are saved" if how == "done" else ""))
        _end_tree(self.p)
        rc = d.get("rc")                                                    # (the exit code the fetch gives that end: NoLane's 5
        return rc if type(rc) is int else 0 if how == "done" else 1         # keeps the page's stale-logins message - 2026-11-15)


def _fetch_wait(slug, argv, env):
    """the redo's fetch started and waited for -> its exit code; one whose run says it ended but whose process never closes is ended
    after the grace and counts as that end says (FetchWatch - 2026-11-15, bug mwfjey50: a member's redo waited on one 40 min). A
    fetch that closes by itself keeps its own exit code; one still at work is never touched. Ctrl+C / an error here stops the fetch
    too, as subprocess.run did."""
    t0 = time.time()
    p = subprocess.Popen(argv, env=env)
    w = FetchWatch(p, slug, say=lambda m: print("[review] redo: " + m, flush=True), t0=t0)
    try:
        while True:
            try:
                return p.wait(timeout=min(5.0, max(0.2, w.grace / 4)))
            except subprocess.TimeoutExpired:
                pass
            rc = w.check()
            if rc is not None:
                return rc
    except BaseException:
        with contextlib.suppress(OSError):
            p.kill()
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(timeout=30)
        raise


def _end_tree(p):
    """a process that did not close, with every process it started - Windows: taskkill /F /T (behind a .venv launcher the Python it
    started goes with it); elsewhere SIGKILL to each process of its tree -, then waited for"""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            from studio import procprio
            for q in reversed(procprio.tree(p.pid)):
                with contextlib.suppress(OSError):
                    os.kill(q, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    with contextlib.suppress(OSError):
        p.kill()
    with contextlib.suppress(subprocess.TimeoutExpired):
        p.wait(timeout=30)


def _run_open(slug, root):
    """the journal of a console redo that stopped and can carry on ({} = none). One that runs right now: refused (never two redos
    at once). One older than this round's last look (a `review split` after it): dropped with its kept clips - that look saw what
    it left."""
    jr = _run_get(root)
    if not jr:
        return {}
    if _run_live(jr):
        sys.exit(f"[review] redo: the redo of this video started {_hm(jr.get('started'))} runs right now (pid {jr.get('pid')}) - wait "
                 f"for it: python -m app.status check {slug} says how far it is")
    if float(_jload(os.path.join(_rv(root), "split.json")).get("at") or 0) > float(jr.get("pid_at") or jr.get("started") or 0):
        print(f"[review] redo: the redo started {_hm(jr.get('started'))} stopped before its end and the shots were looked at again "
              f"after it - it is left as it is (its journal and the clips it kept aside go)")
        _drop_keep(root, [int(i) for i in jr["targets"]])
        _run_drop(root)
        return {}
    return jr


def _redo_resume(slug, root, jr, ids=None, hard=False):
    """carry on a console redo that stopped (killed, the PC restarted, a fetch error): the shots its fetch finished are kept as they
    are and never searched again, only the others are fetched - with the searches it gave them (never rephrased twice) -, then the
    bookkeeping of all of them (_redo_close). A shot changed by hand since it stopped (no fetch stamp: a rushes cut, a photo placed
    by hand) leaves it as it is - no fetch, no check, no mark: its 2nd look first. Shots named that were not part of it get their own
    redo afterwards."""
    # (the fix-up review 2026-11-11: a hand cut made between the stop and the carry-on counted as the fetch's - it was judged, the
    # old clip the review refused went back over it and the member's film into the shot's "avoid" for good)
    done, hand = _run_split(root, jr["before"])
    if hand:
        print(f"[review] redo: shots {','.join(map(str, sorted(hand)))} hold another clip than the one the agents judged (fixed by "
              f"hand?) - changed since the review: the 2nd look first (review split {slug} <ids>)")
        _drop_keep(root, hand)
        ag = jr.get("again") or {}
        jr = dict(jr, targets=[i for i in jr["targets"] if int(i) not in hand],
                  before={k: v for k, v in jr["before"].items() if int(k) not in hand},
                  again=dict(ag, ids=[i for i in ag.get("ids") or [] if int(i) not in hand]) if ag else ag)
    targets, before = [int(i) for i in jr["targets"]], jr["before"]
    if not targets:                                     # (every shot of it was changed by hand: nothing of it is left)
        _run_drop(root)
        return redo(slug, ids, hard=hard) if ids else []
    if jr.get("phase") == "keep":                       # it stopped while it kept the clips aside: no fetch had started
        done = set()
        _keep_old(root, before)
    else:
        done = set(done)
        reg = _jload(os.path.join(root, "sources.json"))
        lost = {str(i): reg.get(str(i)) or before[str(i)] for i in targets if i not in done and not _kept_copy(root, i)
                and not os.path.exists(os.path.join(root, "media", f"shot_{i}.prev.json"))}
        if lost:                                        # (a fetch that ended with an error: redo_after dropped their copies, and
            _keep_old(root, lost)                       # its own put-back has the old clips in place again)
    ag = jr.get("again") or {}                          # it stopped in the once-more search of refused clips: those finish it
    agb = {str(i): (ag.get("before") or {}).get(str(i)) or {} for i in ag.get("ids") or []}
    agd = set(redo_done(slug, agb)) if agb else set()
    left = [i for i in targets if i not in done]
    left += [int(i) for i in agb if int(i) not in agd and int(i) not in left]
    print(f"[review] redo: carrying on the redo started {_hm(jr.get('started'))} that stopped before its end - {len(done)} of its "
          f"{len(targets)} shot(s) were finished then: kept as they are, never searched again" +
          (f"; fetching only the {len(left)} it never finished: {','.join(map(str, left))} (with the searches it gave them)" if left
           else "; nothing left to fetch - only its bookkeeping"), flush=True)
    named = [i for i in dict.fromkeys(ids or []) if i in done]
    if named:
        print(f"[review] redo: shot(s) {','.join(map(str, named))} you named were finished by it - to search one again after this: "
              f"python -m studio.review redo {slug} <ids>")
    _run_put(root, jr, phase="fetch", resumed=int(jr.get("resumed") or 0) + 1)
    out = _redo_close(slug, jr, _fetch(slug, left) if left else 0)
    extra = [i for i in dict.fromkeys(ids or []) if i not in targets]
    if extra:
        print(f"[review] redo: now the shot(s) you named that were not part of it: {','.join(map(str, extra))}", flush=True)
        out = list(out or []) + list(redo(slug, extra, hard=hard) or [])
    return out


def _redo_close(slug, jr, rc):
    """a console redo's bookkeeping over its journal's shots (redo_after) -> its targets. The journal then goes - or, when the
    fetch ended with an error, keeps only the shots it never finished (the next `review redo` fetches just those)"""
    root = os.path.join("projects", slug)
    targets, before = [int(i) for i in jr["targets"]], jr["before"]
    fin = set(redo_done(slug, before))
    try:
        out = redo_after(slug, targets, before, rc, bool(jr.get("hard")), jr.get("ids"), again=True, run=jr)
    except SystemExit:
        left = [i for i in targets if i not in fin]
        if rc and left:
            _run_put(root, dict(jr, targets=left, before={str(i): before[str(i)] for i in left}, again=None))
        else:
            _run_drop(root)
        raise
    _run_drop(root)
    return out


NEAR_FILE = "near.json"


def _near_ok(r, e):
    """Faster (studio/effort.py): may this miss keep its clip? Only a SOFT miss the agent itself marked near (merge keeps "near" on
    nothing else: a row without its own severity, a hard or an ok one never has it) on a shot that still holds its judged footage,
    whose reviewer's words name no presenter / text / logo / ad / slide (the hard kinds) and no similar / generic / wrong subject"""
    e = e or {}
    if not r or r.get("near") is not True or r.get("severity") != "soft" or r.get("route") != "redo":
        return False
    if not e.get("file") or e.get("kind") == "card" or r.get("problem") == "no footage":
        return False
    p, f = str(r.get("problem") or ""), str(r.get("fix") or "")
    return not (_SEVERE_RE.search(p) or _miss_kinds(p) or _NOT_NEAR.search(p) or _NOT_NEAR.search(f))


def _soft_ok(r, e):
    """the member chose Faster MATCHING (studio/footage.py, 2026-11-30): may this miss keep its clip? Every SOFT miss on a shot that
    still holds its judged footage and whose reviewer names none of the hard kinds (a presenter, text, a logo, an ad, a slide)"""
    e = e or {}
    if not r or r.get("severity") != "soft" or r.get("route") != "redo":
        return False
    if not e.get("file") or e.get("kind") == "card" or r.get("problem") == "no footage":
        return False
    p = str(r.get("problem") or "")
    return not (_SEVERE_RE.search(p) or _miss_kinds(p))


def _fast_match(slug):
    """the member's footage matching is Faster (the request's own choice, else the saved one; unreadable = exact)"""
    try:
        from studio import footage as FP
        return FP.matching(slug, job=_jload(os.path.join("projects", slug, "job.json"))) == "fast"
    except Exception:                                    # noqa: BLE001
        return False


def _near_split(slug, root, rows, targets, reg):
    """a plain `redo` on a Faster request -> (the targets to redo, the near ones that keep their clip - review/near.json, the final
    report names them). Full: (targets, []) - today's redo. The member's rules asking for exact footage = the near ones are redone too.
    Faster MATCHING (the member's footage choice): every soft miss keeps its clip, on Full effort too"""
    fm = bool(targets) and _fast_match(slug)
    if not targets or not (fm or _fast(slug)):
        return targets, []
    keep = [i for i in targets if (_soft_ok if fm else _near_ok)(rows.get(i), reg.get(str(i)))]
    if not keep:
        return targets, []
    try:
        from studio import effort as EF
        ex = EF.exact_rule(EF.rules_of(EF.project_job(slug, root)))
    except Exception as e:                               # noqa: BLE001 - unreadable: the safe side, every miss redone
        print(f"[review] redo: Faster, but the member's rules could not be read ({type(e).__name__}) - every miss is redone, as on Full")
        return targets, []
    if ex:
        print(f"[review] redo: Faster, but the member's rules ask for exact footage (\"{ex}\") - the {len(keep)} near miss(es) are redone "
              f"too: {','.join(map(str, keep))}")
        return targets, []
    rv = _rv(root)
    _write_json(os.path.join(rv, NEAR_FILE), {"at": round(time.time(), 1), "ids": sorted(keep),
                                              "rows": [{k: rows[i].get(k) for k in ("id", "problem", "fix", "seen")} for i in sorted(keep)]})
    how = ("Faster matching (the member's footage choice) - " + str(len(keep)) + " close miss(es) keep their clip, no new search (the "
           "line's theme is on screen, not the exact thing said" if fm else
           "Faster - " + str(len(keep)) + " near miss(es) keep their clip, no new search (the named subject is on screen, only the "
           "moment / part / angle is off")
    print(f"[review] redo: {how}): {','.join(map(str, keep))} -> {_rvrel().replace(os.sep, '/')}/{NEAR_FILE} (name them in the "
          f"final report: \"close, not exact\"); every other miss is redone as on Full", flush=True)
    return [i for i in targets if i not in keep], keep


def _near_drop(root, ids):
    """shots a redo is about to fetch leave EVERY near list of the project - review/near.json and each assembly part's review/p<K>/
    near.json (studio.effort's near_ids reads them all): a shot named by the member who wants it exact, or a plain redo after a switch
    to Full, is redone now, so the final report must not call it "close, not exact" (review 2: the plain redo after `effort full` kept
    all five redone shots listed). Full never writes a near list: a silent no-op there"""
    gone = {int(i) for i in ids}
    for p in [os.path.join(root, "review", NEAR_FILE)] + glob.glob(os.path.join(root, "review", "p*", NEAR_FILE)):
        nj = _jload(p)
        if not nj.get("ids"):
            continue
        left = [i for i in nj["ids"] if int(i) not in gone]
        if len(left) != len(nj["ids"]):
            _write_json(p, dict(nj, ids=left, rows=[x for x in nj.get("rows") or [] if isinstance(x, dict) and x.get("id") not in gone]))


# ---- 2026-12-05, the redo speed plan (the Dec 4 fair test: 3 h 23 before the render, the redo after the review its largest
# part): misses_before_redo.json is copied while misses.json holds this round's verdicts and no 2nd look's (_copy_due) and
# each 2nd look's verdicts are folded into it (_fold_look2 - the 2nd look known by its deal too: _dealt_as_look2); a named shot
# with no row in misses.json takes its row from there (_rows_before); the redo's start names the shots whose footage was scarce
# in their earlier fetches (_scarce - logged only). Its re-review (the same day): each file's round is written down, never read
# from a file time - review/misses.at.json beside misses.json (merge), review/misses_before_redo.at.json beside
# misses_before_redo.json (a full look's complete merge, the redo's copy, a fold that starts it); a full look's COMPLETE merge
# (every batch answered, at least one dealt: repair 4b) replaces the round before's rows file and its marker - its deal no longer
# removes them (2026-12-07, round 5, repair 4: their marker names the round before) -, and a look by ids before the round's redo
# takes the shots it passed out of the rows file, whatever its marker (repair 4b)
# (merge). A folder an older version wrote has no marker: no row from its file, as on main; a copy on its effort.json merge
# line, or by the file time while no redo ran in the round. 2026-12-07, round 5: where nothing proves the round (no marker of
# this round - none, or another round's: repair 3 -, no such line, a redo ran) and no deal is open, the redo copies as main
# does and removes the file's marker first (_copy_unproven);
# a row goes to a named redo only with the ask its look was dealt ("asked": the batch, then merge; merge's own no footage /
# UNREAD rows: the plan's ask at merge) equal to the shot's ask now
SCARCE_WINDOWS = 2          # (triage C6, logged only) a redo shot whose earlier fetches refused this many windows / film takes
MISSES_AT = "misses.at.json"               # (its re-review) the review round review/misses.json holds - merge writes it
BEFORE_AT = "misses_before_redo.at.json"   # (its re-review) the review round review/misses_before_redo.json holds


def _same_round(a, b):
    """(2026-12-05 re-review) two "full_at" values name one review round: both None (no full look in the folder - an assembly
    part) or the same number; anything unreadable: no"""
    if a is None or b is None:
        return a is None and b is None
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return False


def _marked(rv, name):
    """(2026-12-05 re-review) review/<name> (MISSES_AT, BEFORE_AT) names the round split.json names ("full_at"). No marker - a
    file an older version wrote - or another round's: False"""
    m = _jload(os.path.join(rv, name))
    return "full_at" in m and _same_round(m["full_at"], _jload(os.path.join(rv, "split.json")).get("full_at"))


def _mark_rows(rv, by):
    """(2026-12-05 re-review) BEFORE_AT for the misses_before_redo.json just written: this round (split.json "full_at"), by merge /
    copy / fold. Always AFTER the rows file - a stop between the two leaves no marker: no row read from it, as on main. Never
    stops a step"""
    with contextlib.suppress(OSError):
        _write_json(os.path.join(rv, BEFORE_AT), {"full_at": _jload(os.path.join(rv, "split.json")).get("full_at"), "by": by,
                                                  "at": round(time.time(), 3)})


def _copy_misses(rv, mp, by):
    """(2026-12-05 re-review) misses.json copied over misses_before_redo.json - a plain write, as the copy always was (it survives
    a reader's hold) - then its marker"""
    open(os.path.join(rv, "misses_before_redo.json"), "w", encoding="utf-8").write(open(mp, encoding="utf-8").read())
    _mark_rows(rv, by)


def _ledger_events(rv, dos, since):
    """(2026-12-05 re-review) the lines this review folder's own split / merge wrote in effort.json - step "review" or "look2" (the
    sound designer writes a "merge" of its own), this folder's part ("part" == SUB) - whose "do" is in dos, at or after since, in
    the ledger's order. No ledger, or one it cannot read: []"""
    root = os.path.dirname(os.path.dirname(rv)) if SUB else os.path.dirname(rv)
    try:
        ev = json.load(open(os.path.join(root, "effort.json"), encoding="utf-8")).get("events")
    except (OSError, ValueError, AttributeError):
        return []
    out = []
    for e in ev if isinstance(ev, list) else []:
        try:
            if (e.get("step") in ("review", "look2") and e.get("do") in dos and (e.get("part") or None) == (SUB or None)
                    and float(e.get("at")) >= since):
                out.append(e)
        except (AttributeError, TypeError, ValueError):
            continue
    return out


def _redone_this_round(rv):
    """(2026-12-05 review) a redo already ran in this review round: redone.json "at" >= split.json "full_at" - redo_after's own
    test for "this round's earlier redo". Every redo moves "at" on and a look by ids keeps "full_at": only a new full look ends
    it. No redone.json, or one it cannot read: False (the round's first redo)"""
    rd, sp = _jload(os.path.join(rv, "redone.json")), _jload(os.path.join(rv, "split.json"))
    try:
        return bool(rd.get("at")) and float(rd["at"]) >= float(sp.get("full_at") or 0)
    except (TypeError, ValueError):
        return False


def _written_this_round(rv, name):
    """(2026-12-05 review) review/<name> was written in this review round: its file time is on or after split.json "full_at" (the
    round's full look - 2 s of slack for a file's time against the clock, as smartlib._unjudged). No full look in this folder (a
    look by ids only): every file is. No such file: False. Its re-review: one caller left - _copy_due's rule for a misses.json with
    no marker while no redo ran in the round (no redo's marks can have moved its time then)"""
    try:
        t = os.path.getmtime(os.path.join(rv, name))
    except OSError:
        return False
    try:
        full = float(_jload(os.path.join(rv, "split.json")).get("full_at") or 0)
    except (TypeError, ValueError):
        full = 0.0
    return t >= full - 2.0


def _dealt_as_look2(sp, rv=None):
    """(2026-12-05 review) split.json sp is a 2nd look by its deal: a look by ids dealt after a redo of this round - split notes
    that redo's redone.json "at" ("after_redo"), the round's full look before it. merge's round2 rule and _look2_ids read the
    deal by it too: "split.json at >= redone.json at" alone ends at the next redo, and a redo between that look's deal and its
    merge (an Editor note's, while its batches were out) made its merge a round-1 one - its verdicts not folded, its rows not
    marked round 2, a shot it passed a hard miss for the rest of the round. No redo before the deal (0), or the round before's:
    False. Its re-review: a split.json an older version wrote has no "after_redo" - that version's own word decides: the
    effort.json line its split wrote at its end (do "split", this folder's part), the first at or after split.json "at" (0.1 s:
    the ledger rounds its time) - "look2" is a 2nd look. Never a sources.json "redo_at" stamp: a fetch by hand of named shots, or
    a redo that stopped, stamps them too. No such line, no ledger, no rv: False (the rule before decides alone)"""
    if "after_redo" not in sp:
        if rv is None or not sp.get("ids") or sp.get("at") is None:
            return False
        try:
            ev = _ledger_events(rv, ("split",), float(sp["at"]) - 0.1)
        except (TypeError, ValueError):
            return False
        return bool(ev) and ev[0].get("step") == "look2"
    try:
        return bool(sp.get("ids") and sp.get("after_redo")) and float(sp["after_redo"]) >= float(sp.get("full_at") or 0)
    except (TypeError, ValueError):
        return False


def _copy_due(rv):
    """(2026-12-05 review, and its re-review) this redo copies misses.json to misses_before_redo.json: misses.json holds this
    round's verdicts and no 2nd look's. This round's: review/misses.at.json, written by merge right after misses.json, names the
    round split.json names ("full_at") - while a new full look is still out, the round before's misses.json is never copied,
    whatever its file time (an older version's redo marks moved it). A marker of another round that this round's merge could
    not replace (its write and its removal refused - another program held it; 2026-12-07, round 5, its read 2): this round's
    merge / NOT DONE line in effort.json since the round's full look decides, as with no marker - before, no redo of the round
    copied, and a shot a later look by ids refused, that no redo fetched, fell out of kept_shots and hard_misses (main copies).
    With no such line nothing proves the round: no copy here while no redo ran in the round (the file-time rule is only for a
    file with no marker), and after a redo of the round _copy_unproven decides, as with no marker (2026-12-07, round 5, repair
    3: with no deal open the redo copies as main does and certifies nothing - before, no copy there either).
    A misses.json an older version merged has no marker: this
    round's when effort.json holds a merge / NOT DONE line of this folder's review since the round's full look was dealt - or, no
    redo in this round yet, by its file time (_written_this_round: no redo's marks can have moved it); else no copy here (that
    version's copy there brought the round before's rows back) - _copy_unproven decides that case (2026-12-07, round 5): after a
    redo of the round, with no deal open, the redo copies as main does and certifies nothing. No 2nd look's: no redo ran in this
    round yet (_redone_this_round), or no look by ids was dealt since the round's full look (split.json "ids" None: misses.json
    is that full look's merge - also one merged after a named redo ran while its batches were out, an Editor note, or merged
    again once a NOT DONE batch was answered), or the look by ids this version dealt is no 2nd look (2026-12-07, round 5, its
    read: split.json "after_redo" older than the round's full look - dealt before the round's first redo, merged before a redo
    of the round or after one; _look2_ids None - its misses.json is copied, as main; a split.json an older version wrote has no
    "after_redo": no copy here). A 2nd look's verdicts are folded in, never copied (_fold_look2). Not probed: a FAT drive's
    2-s file times and the 2-s slack - only in the rule for a file with no marker"""
    try:
        full = float(_jload(os.path.join(rv, "split.json")).get("full_at") or 0)
    except (TypeError, ValueError):
        full = 0.0
    if "full_at" in _jload(os.path.join(rv, MISSES_AT)):
        # (2026-12-07, round 5, read 2: another round's marker this round's merge could not replace - its ledger line decides)
        if not (_marked(rv, MISSES_AT) or _ledger_events(rv, ("merge", "not_done"), full)):
            return False
    elif not (_ledger_events(rv, ("merge", "not_done"), full)
              or (not _redone_this_round(rv) and _written_this_round(rv, "misses.json"))):
        return False
    if not _redone_this_round(rv):
        return True
    sp = _jload(os.path.join(rv, "split.json"))
    # (2026-12-07, round 5, its read: a look by ids this version dealt before the round's first redo - "after_redo" older than
    # the round's full look - and merged after a redo of the round started is no 2nd look: no later redo copied it, and a shot
    # it refused and no redo fetched fell out of hard_misses. Copied, as main does at every redo. No "after_redo" - an older
    # version dealt it -: no copy here, as before)
    return not sp.get("ids") or ("after_redo" in sp and _look2_ids(rv) is None)


def _copy_unproven(rv):
    """(2026-12-07, round 5) the redo copies misses.json over misses_before_redo.json as main does at every redo, and certifies
    nothing: its caller removes review/misses_before_redo.at.json first, so _rows_before reads no row from that copy. Asked only
    when _copy_due says no copy. True only when ALL hold: misses.json has no marker of this round (_marked - none at all:
    review/misses.at.json with no "full_at", an older version merged it or this version's marker could not be written and was
    removed; or another round's, which this round's merge could neither replace nor remove - 2026-12-07, round 5, repair 3:
    before, any marker with "full_at" said no copy), effort.json holds no merge / NOT DONE line of this folder's review since
    the round's full look (_ledger_events), a redo already ran in this round (_redone_this_round), and no deal is open
    (_open_deal: no batch waits for its answer, no answer waits for merge). Why (R1, never worse than main): there nothing
    proves which round misses.json holds - a lost effort.json line, a deleted ledger, a marker another program held through
    the round's merge - and _copy_due's "no copy" kept older rows (in an older version's folder, the round before's): a shot
    the round passed listed by `review hardmiss` and refused by
    smartlib.kept_shots, where main copies. Two corners stay with no copy, as round 4: a deal _open_deal sees open (a batch with
    no answer, a NOT DONE batch, or an answer newer than misses.json), and a marker that cannot be removed (another program
    holds it - the redo prints one line and goes on). misses_before_redo.json then keeps its older rows until a full look's
    merge or a later redo that copies - a look by ids' merge changes only its own shots' rows (2026-12-07, round 5, read 2: a
    2nd look's fold; a look that is no 2nd look takes out the shots it passed while the file's marker names the round) -,
    and `review hardmiss` and smartlib.kept_shots read them until then: a shot a look by ids
    refused, that no redo fetched and the older rows do not hold, is kept by kept_shots once the next look by ids overwrites
    misses.json, where main refuses it. An answer that a redo's marks made look merged where their file time could not be kept
    (an older version's redo, or this version's when os.utime is refused - 2026-12-07, round 5, repair 3) - misses.json newer
    than it - is no open deal: copied, as main - when that deal is a full look, its merge copies again"""
    if _marked(rv, MISSES_AT):                                         # (repair 3: this round's marker - _copy_due decided; none,
        return False                                                   #  or another round's, proves nothing)
    try:
        full = float(_jload(os.path.join(rv, "split.json")).get("full_at") or 0)
    except (TypeError, ValueError):
        full = 0.0
    if _ledger_events(rv, ("merge", "not_done"), full) or not _redone_this_round(rv):
        return False
    left, unmerged, _new = _open_deal(rv)
    return not left and not unmerged


def _rows_before(root, rv, ids, rows, by, reg):
    """(2026-12-05) a shot named for a redo with no row in misses.json takes its row from misses_before_redo.json - round 1's, or
    a 2nd look's refusal folded in there (_fold_look2; a shot a 2nd look passed has none): its severity, route, verdict (miss_why)
    and the reviewer's searches. Only while that row is about the shot as it is (2026-12-05 review): the file is this round's - a
    redo ran in this round (_redone_this_round) and review/misses_before_redo.at.json names this round (its re-review: this
    version's merge, copy or fold writes it right after the file; a file an older version wrote, or the round before's, has none
    of this round - no row, as on main) -, the shot still holds the clip the row judged (a clip changed since was never judged)
    and the RAW row carries the ask its look was dealt, equal to the shot's must_show now (2026-12-07, round 5: "asked" - the
    deal writes it into the batch, merge puts it on the row; the no footage / UNREAD rows merge makes itself take the plan's ask
    at merge; an Editor note rewrites the ask: the row judged another one; a row with no "asked" - an older version merged it,
    or a batch an older version dealt - gives none, as on main). Else no row, as before -> rows, changed in place"""
    if not _redone_this_round(rv):
        return                                                         # (no redo in this round: the file is an earlier round's)
    if not _marked(rv, BEFORE_AT):
        return                                                         # (not this round's file by its marker - an older version's,
    #                                                                    the round before's, or none: no row, as on main)
    for m in _lst(os.path.join(rv, "misses_before_redo.json")):
        r = _row(m)
        if not r or r["ok"] or r["id"] not in by or r["id"] in rows or r["id"] not in ids:
            continue
        if not (isinstance(m.get("asked"), str) and m["asked"] == (by[r["id"]].get("must_show") or "")):
            continue                                                   # (round 5: no ask on the raw row - an older version's -,
            #                                                            or an Editor note rewrote it since that look)
        cur = reg.get(str(r["id"]))
        if not (_same_clip(_seen_now(root, cur), m.get("seen"), stats=False) if m.get("seen") is not None
                else not (cur or {}).get("file")):
            continue
        if m.get("severity") in ("hard", "soft"):
            r["severity"] = m["severity"]
        r["route"] = _route(by[r["id"]], cur, r["severity"])
        r.update(seen=m.get("seen"), redone=m.get("redone"), round=m.get("round"))
        rows[r["id"]] = r


def _look2_ids(rv):
    """(2026-12-05) the shots of the 2nd look made after this round's redo (merge's own rule: split.json's ids, that look after
    redone.json, the round's full look before it - or, its review, dealt after a redo of this round: _dealt_as_look2, a redo
    since its deal changes nothing; a look an older version dealt: its effort.json split line) -> their ids, or None (no such
    look)"""
    sp, rd = _jload(os.path.join(rv, "split.json")), _jload(os.path.join(rv, "redone.json"))
    try:
        if (sp.get("ids") and rd.get("at") and float(rd["at"]) >= float(sp.get("full_at") or 0)
                and float(sp.get("at") or 0) >= float(rd["at"])) or _dealt_as_look2(sp, rv):
            return {int(str(i).lstrip("#")) for i in sp["ids"] if str(i).lstrip("#").isdigit()}
    except (TypeError, ValueError):
        pass
    return None


def _look2_passed(rv):
    """(2026-12-05) the shots the 2nd look PASSED: _look2_ids' shots with an ok row - and no miss row - in that look's batch answers
    (merge's own reading: b<N>.result.json, a row only for a shot of its batch). A batch not answered yet, or a shot its agent left
    out (merge: NOT DONE), passed nothing -> a set (empty: no 2nd look, or nothing passed)"""
    ids = _look2_ids(rv)
    if not ids:
        return set()
    good, bad = set(), set()
    for pr in glob.glob(os.path.join(rv, "b*.prompt.md")):
        b = os.path.basename(pr)[:-len(".prompt.md")]
        try:
            want = {int(k) for k in json.load(open(os.path.join(rv, b + ".json"), encoding="utf-8"))}
        except (OSError, ValueError, TypeError, AttributeError):
            want = None                                                # (no batch list: no coverage check, as merge)
        try:
            rows = _rows(os.path.join(rv, b + ".result.json"))
        except (OSError, ValueError):
            continue
        for r in map(_row, rows):
            if r is not None and (want is None or r["id"] in want):
                (good if r["ok"] else bad).add(r["id"])
    return (good - bad) & ids


def _fold_look2(rv):
    """(2026-12-05 review) a 2nd look's verdicts kept for good in misses_before_redo.json - what derives them (_look2_ids:
    split.json "at" >= redone.json "at", or the look's deal - _dealt_as_look2: a look this version dealt after a redo of the
    round stays the 2nd look through later redos; _look2_passed: its b<N> answers) ends at the next look, a new split.json
    (2026-12-07, round 5, repair 3: at a later redo too only for a look an older version dealt with no effort.json "look2"
    split line). Only that look's own shots change:
    one it refused takes its misses.json row ("round" 2, "seen" = the clip it judged) in place of the old one, one it PASSED loses
    its row (a miss row wins), one it gave no row for (merge: NOT DONE) keeps its row; every other row stays. A look whose answers
    merge never read (a b<N>.result.json newer than misses.json - _open_deal's test) is no verdict yet. merge calls it after a 2nd
    look; a redo's start and a look by ids call it for a 2nd look merged before this update. No such look: nothing. No
    misses_before_redo.json (no redo copied one - the member approved the page's review or the console reviewed by sheets, then
    an Editor note's redo): the look's refusals start the file - a later named redo never copies them where the round is proven
    (_copy_due; 2026-12-07, round 5: where nothing proves it - no marker of this round, no merge line, a redo ran, no deal
    open - _copy_unproven copies misses.json over them as main does, with no marker), and the next look's misses.json
    forgets them; nothing refused, no file. Its re-review: a file it starts is this round's when the
    misses.json it folds is (review/misses.at.json) - it takes the marker _rows_before reads; a file it folds into keeps its
    marker, or its lack of one (an older version's file). Run again: nothing is written - also after a redo marked that look's
    rows in misses.json (2026-12-07, round 5, repair 3: the rows are compared without "redone", the one key a redo sets on a
    misses.json row; a row written for another change is the row as misses.json holds it, its mark too). Its two files are
    read by _lst_strict before any write (repair 3): one that is there and cannot be opened or read - another program holds
    it - raises OSError, its caller's held-file line, and is never taken for an empty one; no file, a broken one, one that
    holds no list: [] as before (no misses_before_redo.json, or a broken one: the look's refusals start it afresh)"""
    p, mp = os.path.join(rv, "misses_before_redo.json"), os.path.join(rv, "misses.json")
    ids = _look2_ids(rv)
    if not ids:
        return
    try:
        at = os.path.getmtime(mp)
        if any(os.path.getmtime(f) > at for f in glob.glob(os.path.join(rv, "b*.result.json"))):
            return                                                     # (answers merge never read: _open_deal's own test)
    except OSError:
        return                                                         # (no misses.json: no look merged)
    passed, new = _look2_passed(rv), {}
    for m in _lst_strict(mp):                                          # (that look's refusals - merge marks them "round" 2; a
        r = _row(m)                                                    #  look not merged yet left round 1's rows, none of its own)
        if r and not r["ok"] and r["id"] in ids and isinstance(m, dict) and m.get("round") == 2:
            new.setdefault(r["id"], m)
    old, out, put = _lst_strict(p), [], set()                          # (no file: [] - its refusals start it; one
    #                                                                     there, unreadable: OSError before any write)
    for m in old:
        i = (_row(m) or {}).get("id")
        if i in new:
            if i not in put:                                           # (one row a shot, in its old row's place)
                out.append(new[i])
                put.add(i)
        elif i not in passed:
            out.append(m)
    out += [m for i, m in new.items() if i not in put]                 # (a shot it refused with no row here yet)
    unmarked = lambda rows: [{k: v for k, v in m.items() if k != "redone"} if isinstance(m, dict) else m for m in rows]
    if unmarked(out) != unmarked(old):                                 # (2026-12-07, round 5, repair 3: a redo's "redone" marks
    #                                                                     alone are no change - nothing written; any other change
    #                                                                     writes as before: the row as misses.json holds it)
        start = not os.path.exists(p)                                  # (its re-review: a file this fold starts is this round's
        _write_json(p, out)                                            #  when the misses.json it folds is; a file it folds into
        if start and _marked(rv, MISSES_AT):                           #  keeps its marker, or its lack of one)
            _mark_rows(rv, "fold")


def _scarce(root, ids):
    """(2026-12-05, triage C6 - logged only, no behaviour) the redo's shots whose earlier fetches - every run of this video: the
    first, a resumed one, an earlier redo's - refused SCARCE_WINDOWS+ downloaded windows or subject-film takes (rejected.jsonl
    "<video id>@<s>" rows of that shot - never a moment the fetch's memory skipped, never the redo check's own refusals, never a
    download that was too slow: a throttled lane judged no window, it is tried again later) -> {shot: rows}, by shot"""
    want, out = {int(i) for i in ids}, {}
    try:
        fh = open(os.path.join(root, "rejected.jsonl"), encoding="utf-8")
    except OSError:
        return {}
    with fh:
        for ln in fh:
            try:
                r = json.loads(ln)
                i = int(str(r.get("shot")).strip())
            except (ValueError, TypeError, AttributeError):
                continue
            why = str(r.get("reason") or "")
            if (i in want and re.match(r"[A-Za-z0-9_-]{11}@\d", str(r.get("source") or "").strip())
                    and "remembered" not in why and "(review redo" not in why
                    and not why.startswith("too slow")):               # (2026-12-05 review: a throttled lane judged no window)
                out[i] = out.get(i, 0) + 1
    return {i: n for i, n in sorted(out.items()) if n >= SCARCE_WINDOWS}


def redo(slug, ids=None, fetch=True, hard=False):
    """the misses get NEW footage - and none can end up worse. For each shot (default: every "redo" miss of review/misses.json that
    still holds the clip the agent judged - a shot fixed by hand or redone since is skipped, its new clip was never reviewed; ids =
    those shots): the agent's search words first, then rephrasings of its old ones (requery - a shot with NO footage: only the
    searches a reviewer would write, _empty_searches, when it names something: never its exhausted ones with stock words, footage
    round 3 gap 17); its current video avoided for good (plan.json "avoid"; a subject film's take refused for that take's presenter /
    captions / another animal: only that take, "avoid_takes" - gap 21); its miss marked ("miss": hard = a clean library clip / weak clip may replace it, soft = its old clip beats
    generic stock; hard=True: the named shots are hard - talking heads, text, slides, black frames found by hand). plan_before_redo
    .json / sources_before_redo.json once, misses.json copied to misses_before_redo.json while it holds this round's verdicts
    (_copy_due); afterwards each redone row is marked ("redone": new / kept / card / unchanged - a 2nd `redo` never redoes them).
    Then the fetch of just those shots (fetch=False: only the plan): a shot where nothing better comes keeps its old clip. Run it
    BEFORE any `review lines` - that moves the video on to review and ends its turn to source footage (another video's fetch
    would go first) - and a long one with --detach (its own process). A redo that stopped (review/redo_run.json) carries on
    first: only its shots not finished are fetched (_redo_resume).
    2026-12-05 (the redo speed plan, and its review): misses_before_redo.json is copied while misses.json holds this round's
    verdicts and no 2nd look's (_copy_due: the round's first redo, or any redo while no look by ids followed the round's full
    look or the one that did was dealt by this version before the round's first redo - an Editor note's redo while the full
    look was out no longer blocks the copy of its merge), and each 2nd look's verdicts
    are folded into it (_fold_look2: a shot it passed loses its row, one it refused holds that look's row); a shot named without
    a row in misses.json takes its row from there (_rows_before) - in this round, while it holds the clip that row judged and
    the ask that row's look was dealt (merge's own no footage / UNREAD rows: the plan's ask at merge) is the shot's must_show
    now. Its re-review: each file's round is its marker (misses.at.json, misses_before_redo.at.json in review/), never its
    time - a folder an older version wrote gives no row from its file, as on
    main, and is copied on its effort.json merge line (or by its time while no redo ran in the round). A file the FOLD at the
    start meets held (another program holds misses_before_redo.json) stops the console's redo and a named one with one line
    before any write - a plain redo in-process (the assembly line) says so and goes on without the fold.
    2026-12-07, round 5: a row's ask is the one its batch was dealt ("asked"; merge's own no footage / UNREAD rows: the plan's
    ask at merge - plan_before_redo.json is no longer read for it).
    Where nothing proves the round - no marker of this round on misses.json (none, or another round's: repair 3), no merge /
    NOT DONE line since the round's full look, a redo already ran - and no deal is open, this redo copies misses.json as main
    does, the copy's marker removed first: no row is read from it (_copy_unproven). The round's copy is a plain write, as on
    main: a hold that refuses writes ends the redo with
    an error after plan.json and, for a redo that fetches, its journal (review/redo_run.json) are written - the next `review
    redo` carries that one on (its fetch and bookkeeping - the copy is not made again, as on main)."""
    from studio import commentary as CM
    _guard(slug, "change the shots' searches (review redo)")      # (BESIDE_FETCH: the assembly line hands the part to the RUNNING
    #                                                                fetch - it re-reads these shots' plan entries when it takes them)
    root = os.path.join("projects", slug); rv = _rv(root)
    jr = _run_open(slug, root)
    if jr and not fetch:
        sys.exit(f"[review] redo: the redo started {_hm(jr.get('started'))} stopped before its end - carry it on first (it fetches only "
                 f"its shots not finished, with the searches it gave them): python -m studio.review redo {slug}")
    if jr:
        return _redo_resume(slug, root, jr, ids, hard)
    pp, sp = os.path.join(root, "plan.json"), os.path.join(root, "sources.json")
    plan = json.load(open(pp, encoding="utf-8"))
    reg = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    by = {s["id"]: s for s in plan["shots"]}
    mp = os.path.join(rv, "misses.json")
    try:
        misses = json.load(open(mp, encoding="utf-8"))
    except (OSError, ValueError):
        misses = []
    misses = misses if isinstance(misses, list) else []
    try:
        _fold_look2(rv)                # (2026-12-05 review: a 2nd look merged before this update - its verdicts kept for good
        #                                before the next look's split.json ends that look - a later redo does not end a look this
        #                                version dealt after a redo of the round: _dealt_as_look2, 2026-12-07, round 5, repair 3;
        #                                _rows_before and every reader see them. A fold already applied - a redo's "redone"
        #                                marks alone - writes nothing. Else nothing)
    except OSError as e:               # (its re-review: the file held by another program - one line and stop, before any write;
        #                                a skipped fold would hand a shot the 2nd look passed its old row - _rows_before. Repair
        #                                3: a rows file the fold cannot READ - either one - takes this same path)
        line = (f"[review] redo: review/misses_before_redo.json could not be written, or it or review/misses.json read "
                f"({type(e).__name__}: {str(e)[:80]}) - another program holds that file (a sync client, an editor, the page's "
                f"status)")
        if __name__ == "__main__":
            sys.exit(line + ": close it and run the redo again")     # (the console: the line, no traceback)
        if ids:
            print(line + ": close it and run the redo again")
            raise
        # (2026-12-05: a plain redo in-process - assembly.redo_targets' RV.redo(fetch=False), which runs OUTSIDE the line's per-part
        # try: a part the line's resume reviews again keeps its redone.json, so its look by ids is a 2nd look whose fold can meet
        # a held file at its merge and again here. A raise would stop the whole line, every part. It reads no row from that file
        # and _copy_due copies nothing over a 2nd look (_copy_unproven copies as main, only where nothing proves the round),
        # so it goes on without the fold - the next redo (not one that carries a stopped one on) or look by ids folds it;
        # hard_misses reads that look from its answers until then. After a 2nd look's merge every row is that look's: no shot)
        print(line + ": the 2nd look's verdicts stay in misses.json - the next redo or look by ids folds them (a redo that "
              "carries a stopped one on does not); this redo goes on")
    rows, changed, done_, round2, fetched = {}, [], [], [], []
    looked = float(_jload(os.path.join(rv, "split.json")).get("at") or 0)   # (when the look these rows come from was made)
    for m in misses:
        r = _row(m)
        if r and not r["ok"] and r["id"] in by:
            if m.get("severity") in ("hard", "soft"):
                r["severity"] = m["severity"]
            cur = reg.get(str(r["id"]))
            r["route"] = _route(by[r["id"]], cur, r["severity"])       # (the CURRENT clip: one placed by hand since is a rushes cut;
            #                                                            gap 32: a hard miss on a line no camera filmed - hardmiss)
            r.update(seen=m.get("seen"), redone=m.get("redone"), round=m.get("round"))
            rows[r["id"]] = r
            # (a stopped redo's copy still waiting - media/shot_<id>.prev.json: the judged clip is due back, only its entry counts)
            pending = os.path.exists(os.path.join(root, "media", f"shot_{r['id']}.prev.json"))
            if r["redone"]:
                done_.append(r["id"])
            elif looked and float((cur or {}).get("redo_at") or 0) > looked:
                fetched.append(r["id"])                                 # (a redo fetch finished it after that look: one that stopped
                #                                                         before its marks - never searched again, its new clip kept)
            elif r["seen"] is not None and not _same_clip(_seen_now(root, cur), r["seen"], stats=not pending):
                changed.append(r["id"])
            elif r["round"] == 2:
                round2.append(r["id"])
    near_kept = []
    if ids:
        _rows_before(root, rv, ids, rows, by, reg)                     # (2026-12-05: a named shot with no row - the 1st round's)
        targets = [i for i in dict.fromkeys(ids) if i in by and by[i].get("kind") != "card"]
        skipped = [i for i in ids if i not in targets]
        if skipped:
            print(f"[review] redo: shots {','.join(map(str, skipped))} left out (not in the plan, or a card)")
        rush = [i for i in targets if (rows.get(i) or {}).get("route") == "rushes"]
        if rush:
            print(f"[review] redo: shots {','.join(map(str, rush))} are hand-cut (rushes): fetched as you asked - a rushes pick of the "
                  f"real subject is usually better (picks.json + rushes place)")
    else:
        live = {i: r for i, r in rows.items() if i not in done_ and i not in changed and i not in round2 and i not in fetched}
        targets = sorted((i for i, r in live.items() if r["route"] == "redo"), key=lambda i: (rows[i]["severity"] != "hard", i))
        targets, near_kept = _near_split(slug, root, rows, targets, reg)    # (Faster only: Full keeps every target, as today)
        rush = sorted(i for i, r in live.items() if r["route"] == "rushes")
        if rush:
            print(f"[review] redo: not fetched - hand-cut shots {','.join(map(str, rush))}: change their picks in picks.json, then "
                  f"python -m studio.rushes place {slug} picks.json")
        nof = sorted(i for i, r in live.items() if r["route"] == "hardmiss")
        if nof:                                                        # (footage round 3, gap 32: hard_misses takes them)
            print(f"[review] redo: not fetched - shots {','.join(map(str, nof))} are hard misses on lines no camera filmed (an "
                  f"extinct animal): python -m studio.review hardmiss {slug} after the redo's 2nd look (name the ids to "
                  f"redo one anyway)")
        if changed:
            print(f"[review] redo: shots {','.join(map(str, sorted(changed)))} hold another clip than the one the agents judged (fixed by "
                  f"hand?) - changed since the review: the 2nd look first (review split {slug} <ids>)")
        if done_:
            print(f"[review] redo: shots {','.join(map(str, sorted(done_)))} were redone already - their 2nd look decides (name the ids "
                  f"to redo one again)")
        if fetched:
            print(f"[review] redo: shots {','.join(map(str, sorted(fetched)))} were fetched again after this review by a redo that "
                  f"stopped before its end - kept as they are, their 2nd look decides (name the ids to redo one again)")
        if round2:
            print(f"[review] redo: shots {','.join(map(str, sorted(round2)))} are the 2nd look's misses - the stop rule sends them to "
                  f"the final report (name the ids to redo one anyway)")
    # every shot fetched now leaves every near list (the named ids, and a plain redo's targets: Faster's exclude the near ones it just
    # kept, so its fresh near.json keeps them; after a switch to Full the near ones are targets again and leave). Once, here: both
    # branches' targets are final
    _near_drop(root, targets)
    if not targets:
        if near_kept:                                                   # (Faster kept EVERY miss as near: no redo runs, but the
            _ledger(slug, "redo", do="near", near=len(near_kept))       #  ledger still counts them - studio.effort report's 'redo
        #                                                                 near'; "near" is no start / end: no run, no minutes)
        print("[review] redo: no shot to redo" + ("" if rows else " (no misses in review/misses.json - run merge first, or name the ids)"))
        return []
    scarce = _scarce(root, targets)                                    # (2026-12-05, triage C6: logged only)
    _ledger(slug, "redo", do="start", shots=len(targets), near=len(near_kept) or None,
            scarce={str(i): n for i, n in scarce.items()} or None)
    if scarce:
        print(f"[review] redo: shot(s) whose earlier fetches refused {SCARCE_WINDOWS}+ downloaded windows or film takes (watched - "
              f"their footage is scarce): " + ", ".join(f"{i} ({n})" for i, n in scarce.items()))
    for fn, src in (("plan", pp), ("sources", sp)):                    # always keep a backup (once)
        dst = os.path.join(root, f"{fn}_before_redo.json")
        if os.path.exists(src) and not os.path.exists(dst):
            open(dst, "w", encoding="utf-8").write(open(src, encoding="utf-8").read())
    com = CM.for_plan(plan, slug)[0]
    words = _jload(os.path.join(root, "words.json")).get("words") or []
    S = sorted(plan["shots"], key=lambda x: x.get("start", 0))
    end = {x["id"]: (S[k + 1]["start"] if k + 1 < len(S) else x.get("start", 0) + 8.0) for k, x in enumerate(S)}
    for i in targets:
        s, r = by[i], rows.get(i) or {}
        old = list(s.get("queries", []))
        mine = [q for q in r.get("queries", []) if q]
        empty = not mine and not (reg.get(str(i)) or {}).get("file") and not com
        if empty:                                                      # an EMPTY shot: the searches a reviewer would write
            try:
                mine = _empty_searches(plan, s, words, end[i])
            except Exception as e:                                      # noqa: BLE001 - its old searches, reworded, as before
                print(f"[review] redo: shot {i}'s searches could not be written ({type(e).__name__}: {str(e)[:80]}) - its old ones")
        rest = requery(s, com, bool(plan.get("archive")))              # (also counts the round: s["tried"])
        if empty and mine and not plan.get("archive"):
            # footage round 3, gap 17: the old searches found nothing clean already - their " b-roll" / " drone footage" / " stock
            # footage 4k" rewordings took 2 of the 4 search turns (1 shot fixed in 8, QA): every try goes to the new searches. An
            # archive video keeps its period rewordings (" newsreel" ...); a shot that names nothing (no new search) its old ones
            rest = []
        s["queries"] = list(dict.fromkeys(mine + [q for q in rest if q not in mine]))[:6] or old
        # --hard: the console named talking heads / text / slides / black frames (the make-video skill's process step 4) - a clean library clip or a weak
        # clip may replace those; else the agent's severity (a shot named by hand without a row: soft - its old clip beats stock)
        s["miss"] = "hard" if (hard and ids) else (r.get("severity") or "soft")
        _verdict(plan, s, r, reg.get(str(i)), root, com)               # (member report 2026-11-10: the verdict goes with the shot)
        # (footage round 3, gap 21: after the verdict - a subject film's take refused for one take's presenter / captions / another
        # animal is avoided as that take, every other clip as its whole video)
        if not _unread(r):                                              # (War Tech review: a cut-off FILE is no wrong picture - never
            avoid_old(s, reg.get(str(i)), root)                         #  avoided, never a library row's "wrong")
            _lib_refused(slug, s, reg.get(str(i)), r.get("problem") or "the review's miss")   # (Smart finder: its row learns it)
    n_bad, n_ch = _seed_avoid(root, plan, targets)
    _write_json(pp, plan)
    run = {"v": 1, "started": round(time.time(), 1), "targets": list(targets), "phase": "keep", "hard": bool(hard and ids),
           "ids": list(ids) if ids else None, "before": {str(i): copy.deepcopy(reg.get(str(i)) or {}) for i in targets}}
    if fetch:                                                          # (the journal at once: from here on a stop never rephrases
        _run_put(root, run)                                            # these searches again - _redo_resume)
    # (2026-12-05: the 1st round's rows are kept - a redo after the 2nd look's merge copied ITS rows over them, and a shot named then
    # lost its round-1 verdict and the reviewer's searches; _rows_before reads them. Its review: _copy_due copies only while
    # misses.json holds this round's verdicts and no 2nd look's: never a 2nd look's rows (empty or not), nor the round before's
    # file while a new full look is out; but the full look's merge after an Editor note's redo, or merged again after a NOT DONE
    # batch, is, and so is a look by ids dealt before the round's first redo, merged before a redo of the round or after one
    # (2026-12-07, round 5, its read: this version's deal - split.json "after_redo"): the full look's rows of shots that look
    # did not cover (or left NOT DONE) stay listed until the first redo WITH A TARGET after its merge copies that look's
    # misses.json over them, as main does at every redo (a look an older version dealt, merged after the round's first redo:
    # until the next full look - 2026-12-07, round 5, repair 3; the rows of the shots that look PASSED leave at its merge,
    # whatever the rows file's marker - repair 4b; main forgets them at its
    # next redo). A 2nd look's verdicts are folded in instead: at its merge or at this redo's start -
    # _fold_look2; "split.json at >= redone.json at" forgot that look at the next redo. Its re-review: the copy's marker right
    # after it - _copy_misses; a full look's merge made the same copy already. 2026-12-07, round 5: where nothing proves the
    # round and no deal is open (_copy_unproven) the copy is main's - its marker removed first, so _rows_before reads no row
    # from it; a marker another program holds: one line, no copy, the redo goes on)
    if os.path.exists(mp) and _copy_due(rv):
        _copy_misses(rv, mp, "copy")
    elif os.path.exists(mp) and _copy_unproven(rv):
        try:
            os.remove(os.path.join(rv, BEFORE_AT))
            hold = None
        except FileNotFoundError:
            hold = None
        except OSError as e:
            hold = e
        if hold is None:                                               # (a plain write, as main's copy - no marker after it)
            open(os.path.join(rv, "misses_before_redo.json"), "w", encoding="utf-8").write(open(mp, encoding="utf-8").read())
        else:
            print(f"[review] redo: review/{BEFORE_AT} could not be removed ({type(hold).__name__}: {str(hold)[:80]}) - another "
                  f"program holds it; the marker is held, so misses.json was not copied over review/misses_before_redo.json - "
                  f"this redo goes on")
    print(f"[review] redo: {len(targets)} shot(s) get new search words, their old video avoided for good:")
    for i in targets:
        print(f"  {i:>4}  {by[i]['miss'].upper():4}  " + " | ".join(by[i]["queries"][:3]))
    if n_bad or n_ch:
        print(f"[review] redo: avoided before any try - " + ", ".join(x for x in (
            f"{len(n_bad)} video(s) an earlier fetch refused for a burnt-in mark / a slide / a still" if n_bad else "",
            f"{len(n_ch)} upload(s) of the channel(s) the review refused for a burnt-in mark ({', '.join(plan.get('avoid_channels') or [])}"
            f" - on the shot it refused them on; on every shot after {MARK_SHOTS} shots)"
            if n_ch else "") if x))
    ids_s = ",".join(map(str, targets))
    if not fetch:
        print(f"  plan only - now: python -m studio.fetch {slug} {ids_s}")
        return targets
    _keep_old(root, run["before"])                                     # (redo_before: each clip kept aside, then the fetch)
    _run_put(root, run, phase="fetch")
    print(f"[review] redo: fetching shots {ids_s} (a shot where nothing better comes keeps its old clip)", flush=True)
    return _redo_close(slug, run, _fetch(slug, targets))


def _verdict(plan, s, r, e, root, com=False):
    """the review's verdict on the plan shot (member report 2026-11-10): "miss_why" = {kinds, problem, fix, channel, title} of the
    clip it refused (the redo's own check reads it: _redo_check); the refused clip's channel into the shot's "avoid_channels" (and
    plan.json's list of them) when the problem is a burnt-in mark - its other uploads carry it too (a member's redo brought the Fox
    Business ticker back): banned for THIS shot, for every shot once MARK_SHOTS shots refused it so (_mark_chans), a refused
    picture into the shot's "avoid_photos" (url, title without its site's dress, md5) - a photo is never "avoided" by its video id.
    A subject film's take on this PC refused for that take's presenter / captions / another animal (fetch.take_ban): miss_why
    "take" = [a, b], counted toward the film's FILM_REFUSE when hard, no channel ban (gap 21). com = a commentary video: no channel
    ban for an official channel (it carries its own logo on every upload) - a RE-UPLOAD's channel is banned as any other
    (2026-11-18 review: miss_why "reupload": its next upload with the same logo came back on the redo)"""
    e, r = e or {}, r or {}
    kinds = _miss_kinds(r.get("problem"))
    mw = {"kinds": kinds, "problem": " ".join(str(r.get("problem") or "").split())[:300],
          "fix": " ".join(str(r.get("fix") or "").split())[:200],
          "channel": e.get("channel") if e.get("platform") == "youtube" else None, "title": str(e.get("title") or "")[:120]}
    if com and e.get("reupload"):
        mw["reupload"] = True                                           # (a commentary video's re-upload: _mark_chans bans it)
    mw = {k: v for k, v in mw.items() if v}
    if mw.get("problem") or mw.get("fix"):
        s["miss_why"] = mw
    else:
        s.pop("miss_why", None)                                         # (a shot named by hand: no verdict to check against)
    # footage round 3, gap 22: a subject film's take refused for a MARK (another channel's logo / watermark / ticker / emblem - on
    # every take of it) or as another creator's essay / explainer: the film is retired for the whole video (pool/subject_films.json,
    # fetch.FILM_RETIRE / film_note) - avoid_old bans it on this shot only, and the geography sample's shot 9 got another take of
    # the film refused on shot 3. Its captions / a face / another animal: one take's (gap 21, below) - never retired by one verdict
    tb = None
    if e.get("film") and e.get("platform") == "youtube" and e.get("id") and not com:
        from studio import fetch as F
        if F.FILM_RETIRE.search(mw.get("problem") or ""):
            bad = F.film_note(root, e["id"], f"the review refused shot {s.get('id')}: {mw['problem'][:120]}", by="review")
            if bad:
                print(f"[review] redo: subject film '{str(e.get('title') or e['id'])[:50]}' is left out for the whole video - "
                      f"{bad[:100]} (pool/subject_films.json)")
        elif s.get("miss_why") is mw:
            # footage round 3, gap 21: a verdict on ONE TAKE of a film on this PC (a presenter, captions, another animal -
            # fetch.take_ban) bans that take (avoid_old) - marked "take" here, so _mark_chans never derives a channel ban from it
            # (critic A: through _seed_avoid / fetch._chan_bans the whole film went again) - and counts toward the film's
            # FILM_REFUSE (gap 14(d): two such refusals of its takes - the fetch's or the review's - retire it)
            tb = F.take_ban(s, e, root)
            if tb:
                mw["take"] = tb["take"]
                kind = "face" if "presenter" in kinds else "species" if "species" in kinds else "caption"
                # (a 2nd `redo` of the same verdict counts it once; only a HARD verdict - s["miss"], set just before, --hard too -
                # counts toward FILM_REFUSE: two soft "a generic view" verdicts on its takes retired the film for the whole video.
                # A soft one still bans its take. Footage round 3, batch 13 - the code review of batch 12: another animal is ONE
                # LINE's verdict - the great white film's take is right on a great-white line: two hard "species" verdicts on the
                # tiger and hammerhead lines retired the film that won shark 5. Its take is banned on that shot only, never counted)
                bad = (None if tb in (s.get("avoid_takes") or []) or s.get("miss") != "hard" or kind == "species" else
                       F.film_note(root, e["id"], f"the review refused shot {s.get('id')}: {mw['problem'][:120]}", kind, by="review",
                                   take=tb["take"]))            # (batch 12: that take banned, the film retired on 2 DIFFERENT takes)
                if bad:
                    print(f"[review] redo: subject film '{str(e.get('title') or e['id'])[:50]}' is left out for the whole video - "
                          f"{bad[:100]} (pool/subject_films.json)")
    ch = mw.get("channel")
    if "overlay" in kinds and (not com or e.get("reupload")) and _chan(ch) and not tb:   # (gap 21: one take's captions never)
        for d in (s, plan):                                             # (the shot's ban; plan.json's list = the console's)
            if _chan(ch) not in {_chan(c) for c in d.get("avoid_channels") or []}:
                d.setdefault("avoid_channels", []).append(ch)
    if r.get("problem") and e.get("kind") == "image" and e.get("file") and not _unread(r):   # (an UNREAD file: its picture is
        pic = _pic_id(e, os.path.join(root, e["file"]))               #  not refused - fetched whole it is the right one)
        if pic not in s.get("avoid_photos", []):
            s.setdefault("avoid_photos", []).append(pic)


def redo_before(slug, targets):
    """the redo shots' sources.json entries before their fetch (redo_after compares with them) - and each one's clip kept aside in
    review/redo_keep/ (_keep_old: the redo's own check puts it back when the new clip repeats the refused problem)"""
    root = os.path.join("projects", slug)
    reg = _jload(os.path.join(root, "sources.json"))
    before = {str(i): copy.deepcopy(reg.get(str(i)) or {}) for i in targets}
    _keep_old(root, before)
    return before


def redo_done(slug, before):
    """the redo shots whose fetch is over (their entry changed: a new clip, a card, or "kept" stamped) - the assembly line watches
    the running fetch with it; an "unchanged" one shows only when the fetch ends"""
    reg = _jload(os.path.join("projects", slug, "sources.json"))
    bare = lambda e: {k: v for k, v in (e or {}).items() if k not in ("file", "redo_at")}
    # (a FILE-only change is no end: the fetch gives a shot that shares a file its own copy at its start - test 5 closed part 3
    # on that, before its redo shots were fetched, and their new clips - a YouTuber's review among them - were never reviewed)
    # (the fetch stamps "redo_at" on each redo shot it finishes - also one where nothing new came, which looks unchanged)
    return [int(i) for i, b in before.items() if bare(reg.get(i)) != bare(b)
            or ((reg.get(i) or {}).get("redo_at") or 0) > (b.get("redo_at") or 0)]


def _redo_again(slug, ids, run=None):
    """the console's redo, once: the shots whose new clip _redo_check refused are fetched again - the refused videos and the
    refused channels' uploads avoided (_seed_avoid: rejected.jsonl holds the refusals now, searches.json the redo's searches: no
    new YouTube search for the same words) - and their new clips checked again; a 2nd refusal keeps the old clip, never a 3rd
    search -> the fetch's exit code. run = the console redo's journal: these shots go into it first (a redo that stops in this
    search carries on with it, and never searches them a 3rd time)"""
    root = os.path.join("projects", slug)
    pp = os.path.join(root, "plan.json")
    plan = json.load(open(pp, encoding="utf-8"))
    _seed_avoid(root, plan, ids)
    _write_json(pp, plan)
    b2 = redo_before(slug, ids)
    if run is not None:
        _run_put(root, run, again={"ids": list(ids), "before": b2})
    ids_s = ",".join(map(str, ids))
    print(f"[review] redo: searching shot(s) {ids_s} once more - the refused clips' videos avoided (a shot where nothing better "
          f"comes keeps its old clip)", flush=True)
    rc2 = _fetch(slug, ids)
    if rc2:
        print(f"[review] redo: that search stopped (exit {rc2}) - shot(s) {ids_s} keep their old clip; when the fetch works again: "
              f"python -m studio.review redo {slug} {ids_s}")
    _redo_check(slug, ids, b2)
    return rc2


def _refused_search(e, b):
    """a shot entry whose new clip _redo_check refused since its redo began (its "refused" record is not the one of its entry before
    - b) and that a once-more search may better: a YouTube video refused with how "search" (_put_back)"""
    rf = (e or {}).get("refused")
    return (isinstance(rf, dict) and rf != (b or {}).get("refused") and rf.get("how") == "search" and rf.get("platform") == "youtube"
            and bool(rf.get("id")))


def redo_after(slug, targets, before, rc=0, hard=False, ids=None, again=False, run=None):
    """after a redo's fetch: each new clip checked against the review's verdict first (_redo_check, member report 2026-11-10: one
    that repeats the refused problem gets its old clip back - "kept", still a miss; again=True = the console's own redo: those
    shots are searched once more, never a 3rd time), then which shots got a new clip / kept their old one / became cards; each
    redone row of misses.json marked (a 2nd `redo` never redoes them) and review/redone.json written (the 2nd look's round). The
    assembly line calls it per part. run = the console redo's journal (_redo_close): its shots searched once more already (a redo
    that stopped in that search) are never searched again."""
    root = os.path.join("projects", slug); rv = _rv(root)
    sp, mp = os.path.join(root, "sources.json"), os.path.join(rv, "misses.json")
    searched = {int(i) for i in ((run or {}).get("again") or {}).get("ids") or []}
    try:
        refused = _redo_check(slug, targets, before, again=again and not rc)
        once = {i for i, (_w, how, yt) in refused.items() if how == "search" and yt}
        if again:                                                       # (a redo stopped in this check: the refusals it made then
            reg1 = _jload(sp)                                           # are on disk only - their once-more search goes on here)
            once |= {i for i in targets if _refused_search(reg1.get(str(i)), before.get(str(i)))}
        once = [i for i in targets if i in once and i not in searched]
        if again and once and not rc:
            _redo_again(slug, once, run)
    except Exception as e:                                              # noqa: BLE001 - never loses the redo's own bookkeeping
        print(f"[review] redo: the check of the new clips stopped ({type(e).__name__}: {str(e)[:120]}) - the clips it did not "
              f"judge stay (their 2nd look sees them)")
    finally:
        _drop_keep(root, targets)
    misses = _lst(mp)
    reg2 = _jload(sp)
    now = {str(i): reg2.get(str(i)) or {} for i in targets}
    bare = lambda e: {k: v for k, v in (e or {}).items() if k not in ("file", "redo_at")}   # (a fill shot put back on its own
    #                                                                                         file: the same clip; the redo's stamp)
    # (a fetch that stopped: the shots it never reached - no stamp, the same entry - are not done, a no-footage one no "card" either)
    todo = lambda i: bool(rc) and not ((now[str(i)].get("redo_at") or 0) > (before[str(i)].get("redo_at") or 0)
                                       or bare(now[str(i)]) != bare(before[str(i)]))
    kept = [i for i in targets if now[str(i)].get("kept") and now[str(i)].get("kept") != before[str(i)].get("kept")]
    cards = [i for i in targets if now[str(i)].get("kind") == "card" and not todo(i)]
    new = [i for i in targets if i not in kept and i not in cards and bare(now[str(i)]) != bare(before[str(i)])]
    rest = [i for i in targets if i not in kept and i not in cards and i not in new]
    left = [i for i in rest if todo(i)]
    same = [i for i in rest if i not in left]
    print(f"[review] redo done: {len(new)} new clip(s)" + (f" ({','.join(map(str, new))})" if new else "")
          + (f"; {len(kept)} kept their old clip - still misses (the real subject with rushes, a real photo or a name / map card, or "
             f"the final report): {','.join(map(str, kept))}" if kept else "")
          + (f"; no footage at all (cards): {','.join(map(str, cards))}" if cards else "")
          + (f"; not done (the fetch stopped): {','.join(map(str, left))}" if left else "")
          + (f"; unchanged (the same footage came back - a rushes pick / a real photo / a card by hand): {','.join(map(str, same))}"
             if same else ""))
    mark = {**{i: "new" for i in new}, **{i: "kept" for i in kept}, **{i: "card" for i in cards}, **{i: "unchanged" for i in same}}
    if mark and misses:                                                # a 2nd `redo` never redoes them (their 2nd look decides)
        for m in misses:
            with contextlib.suppress(TypeError, ValueError):
                if int(m.get("id")) in mark:
                    m["redone"] = mark[int(m["id"])]
        # (2026-12-05 review: the marks keep misses.json's file time - it says when a look was last MERGED: the "answers never
        # merged" test of _open_deal and _fold_look2, smartlib._unjudged - and _copy_due's rule for a misses.json with no marker.
        # Every redo rewrote it: a redo while a new full look was out made the round before's file look merged in this round -
        # the next redo copied it over misses_before_redo.json - and a redo between a look's answers and its merge made them look
        # merged)
        was = os.stat(mp)                                              # (misses holds rows: the file is there)
        _write_json(mp, misses)
        with contextlib.suppress(OSError):                             # (2026-12-07, round 5: the file time kept when it can be -
            os.utime(mp, (was.st_atime, was.st_mtime))                 #  the marks are written; a hold that refuses the time never
        #                                                                 stops redo_after: redone.json and its ledger line come)
    done_ids = set(targets) - set(left)
    prd, full = _jload(os.path.join(rv, "redone.json")), _jload(os.path.join(rv, "split.json")).get("full_at") or 0
    if prd.get("at") and prd["at"] >= full:                            # this round's earlier redo (a rerun after a stopped fetch):
        done_ids |= {int(i) for i in prd.get("ids") or [] if str(i).isdigit()}   # its shots stay this round's redone shots
    _write_json(os.path.join(rv, "redone.json"), {"ids": sorted(done_ids), "at": time.time()})
    _ledger(slug, "redo", do="done", new=len(new), kept=len(kept), cards=len(cards) or None, left=len(left) or None)
    if new and _fast(slug):                                            # Faster: the same shots, ONE batch - one agent
        print(f"  2nd and last look at the new clips: python -m studio.review split {slug} {','.join(map(str, new))}"
              + (" --agents 1 -> ONE agent (Faster)" if len(new) <= 40 else " -> one agent per 40 shots, all at once (Faster: split "
                 "deals them by itself)") + f" -> python -m studio.review merge {slug}")
    elif new:
        print(f"  2nd and last look at the new clips: python -m studio.review split {slug} {','.join(map(str, new))} -> the agents -> "
              f"python -m studio.review merge {slug}")
    if again and not rc:                                               # (footage round 3, gap 24: the console only - the assembly
        _hardmiss_hint(slug, after_look=bool(new))                     # line runs hardmiss per part itself)
    if rc:
        sys.exit(f"[review] redo: the fetch stopped with an error (exit {rc}) - see its lines above; when it is fixed run `python -m "
                 f"studio.review redo {slug}" + (f" {','.join(map(str, left))}" + (" --hard" if hard and ids else "") if left else "")
                 + "` again for the shots not done (the old clips are safe; the finished ones keep their new clip)")
    return targets


# ------------------------------------------------------------------ the page's automatic check, by the member's own Claude
def _parse_rows(text):
    """a headless agent's answer -> its rows or None: the first JSON list of row objects (with an "id") anywhere in it - inside a ```
    block, after a sentence, next to a bracketed aside ("[2 sheets read]") or an example object - or a {"rows": [...]} object"""
    t = re.sub(r"```(?:json)?", "", text or "")
    dec = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", t):
        try:
            d, _end = dec.raw_decode(t, m.start())
        except ValueError:
            continue
        if isinstance(d, dict):
            d = next((d[k] for k in ("rows", "results", "shots") if isinstance(d.get(k), list)), [d] if "id" in d else None)
        if isinstance(d, list) and d and all(isinstance(r, dict) for r in d) and any("id" in r for r in d):
            return d
    return None


def agents(slug, parallel=None):
    """the page pipeline's footage check WITHOUT Gemini (app/jobs.py auto_qc, when this PC's claude is logged in): split + one
    headless Claude agent per batch (studio.headless: each LOOKS at its sheets, Read only - copies in a temp folder OUTSIDE the repo,
    or claude -p would load the console's CLAUDE.md files) + merge. A batch whose agent failed or answered no JSON list is asked
    once more. Prints the same "QCRESULT {id: why}" line studio.qc_gemini does - the misses a redo can fix (a shot with footage, not
    hand-cut) - after "QCHARD [ids]" (the clear misses) and, when batches stayed unchecked, "QCMISSING [ids]" (their shots: the page
    asks Gemini about those). No agent answered at all: no QCRESULT (the page falls back to Gemini) -> None."""
    import shutil, tempfile
    from studio import headless as H, commentary as CM
    root = os.path.join("projects", slug); rv = _rv(root)
    made = split(slug, quiet=True)
    if not made:
        print("[agents] nothing with footage to check")
        print("QCHARD []"); print("QCRESULT {}", flush=True)
        return {}
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    com = CM.for_plan(plan, slug)[0]
    jobs, gids, tmps = [], {}, []
    try:
        for name, _n in made:
            gids[name] = sorted(int(k) for k in json.load(open(os.path.join(rv, name + ".json"), encoding="utf-8")))
            tmp = tempfile.mkdtemp(prefix=f"rona_review_{name}_"); tmps.append(tmp)
            names = []
            for p in sorted(glob.glob(os.path.join(rv, f"{name}_*.jpg")), key=lambda p: int(re.search(r"_(\d+)\.jpg$", p).group(1))):
                shutil.copy(p, tmp); names.append(os.path.basename(p))
            names = [f"(in your current folder, {tmp})"] + names       # (headless Claude reads only under its folder)
            jobs.append({"name": name, "prompt": _prompt(slug, plan, name, gids[name], names, com, headless=True), "cwd": tmp,
                         "tools": "Read"})
        print(f"[agents] {len(jobs)} footage-check agents (headless claude, {parallel or H.PARALLEL} at a time)", flush=True)
        log_ = lambda m: print(m, flush=True)
        with H.counting(slug, "review", root, part=SUB or None):      # (their tokens: the review step of effort.json - the audit's S15)
            answers = H.run_many(jobs, parallel=parallel or H.PARALLEL, log=log_)
            bad_ = lambda a: isinstance(a, Exception) or _parse_rows(a) is None
            again = [j for j in jobs if bad_(answers.get(j["name"]))]
            if again:                                                  # (a usage limit, a timeout, an answer in prose: once more)
                print(f"[agents] {len(again)} batch(es) gave no usable answer ({', '.join(j['name'] for j in again)}) - asked once more", flush=True)
                answers.update(H.run_many(again, parallel=parallel or H.PARALLEL, log=log_))
    finally:
        for tmp in tmps:
            shutil.rmtree(tmp, ignore_errors=True)
    done, left = 0, []
    for name, ans in answers.items():
        rows = None if isinstance(ans, Exception) else _parse_rows(ans)
        if rows is None:
            left += gids.get(name, [])
            if not isinstance(ans, Exception):
                print(f"[agents] {name}: its answer was not the JSON list - left out")
            continue
        _write_json(os.path.join(rv, name + ".result.json"), rows)
        done += 1
    if not done:
        print("[agents] no agent answered - no result")
        return None
    bad = merge(slug, quiet=True)
    # (footage round 3, gap 32 / critic C2-32(ii): a hard miss on a line no camera filmed is routed "hardmiss" - the console's step,
    # which the page does not have: its only fix is this re-fetch, and on an extinct animal's shot fetch searches only its fossil /
    # reconstruction searches. So it stays a QCRESULT / QCHARD row as before gap 32 - never dropped without a word)
    fix = [r for r in bad if r["route"] in ("redo", "hardmiss") and r["problem"] != "no footage"]
    res = {str(r["id"]): (r["problem"] or r["fix"] or "does not show the line")[:80] for r in fix}
    print("QCHARD", json.dumps([r["id"] for r in fix if r["severity"] == "hard"]))
    if left:
        print(f"[agents] {len(left)} shot(s) of unanswered batches stay unchecked here")
        print("QCMISSING", json.dumps(sorted(left)))
    print("QCRESULT", json.dumps(res), flush=True)
    return res


SRC_CAP = 4                                                         # fill: max shots on screen from one source video
# fill lends a clip only where the picture check says it shows the line it lands on (member report 2026-11-10: the Ediacaran fill
# put the "Dickinsonia: How did it move?" fossil on "creatures so strange... sea floor", "B-roll: Ice melting" on "fossil from the
# cliffs of the White Sea", "Free Stock Video Footage" bubbles on "the first animals on Earth", a sea-floor render on "the oceans
# changed chemically" - every one of those lends scored under 0.1 for its line, every right one 0.48 or more)
FILL_MIN = 0.3
POOL_FILL_MIN = 0.5             # ...and the subject's own photos (pool_photos/) first, when one shows the line this well
_MIN_PIC_BYTES = 2048           # a file this small holds no picture the check could judge: unscored (the old rule decides)
_FILL_JUNK = re.compile(r"\b(free|videos?|cinematic|4k|hd|clips?|copyright|royalty)\b", re.I)


def _video_of(reg, sid):
    """the source video a shot's clip comes from (a reused clip: its original's), else the shot itself"""
    e = reg.get(str(sid)) or {}
    if e.get("reused_from") is not None:
        e = reg.get(str(e["reused_from"])) or e
    return e.get("id") or e.get("url") or e.get("file") or f"shot{sid}"


_PRESENTER_T = re.compile(r"\b(review|reviews|reviewed|how bad|honest|worth it|everything wrong|they knew|vlog|my\s|i\s(bought|tried|tested)|"
                          r"we\s(bought|tried|tested)|reaction|podcast|interview|q&a)\b", re.I)


def _fill_pool(slug, root, plan, reg, order):
    """the subject's own photos (projects/<slug>/pool_photos, studio.subjectpool - the fetch found them) for fill, with every one
    already on screen claimed at its shot (a fetch's pick of it, or a Commons search that took the same file: its title) -> a
    subjectpool.Pool (its rules: one photo on 2 shots at most, 4+ shots apart) or None (no pool; a top list's, a commentary
    video's, plan "pool": false / RONA_NO_POOL - fetch's own switches)"""
    from studio import subjectpool as SP, commentary as CM
    if plan.get("pool") is False or os.environ.get("RONA_NO_POOL") or plan.get("list"):
        return None
    pj = _jload(os.path.join(root, "pool_photos", "pool.json"))
    if not pj.get("photos") or (pj.get("subject") or "").strip() != (plan.get("subject") or "").strip():
        return None
    with contextlib.suppress(Exception):
        if CM.for_plan(plan, slug)[0]:
            return None
    pool = SP.Pool(slug, pj["photos"])
    if not len(pool):
        return None
    idx = {sid: k for k, sid in enumerate(order)}
    files = {p["file"] for p in pool.photos}
    by_title = {_norm_title(p.get("title")): p["file"] for p in pool.photos}
    by_pic = None                                                   # (the pool's pictures by content, made on the first need)
    for sid, e in reg.items():
        if not (isinstance(e, dict) and e.get("file") and str(sid).isdigit() and int(sid) in idx):
            continue
        f = e.get("pool") if e.get("pool") in files else by_title.get(_norm_title(e.get("title"))) if e.get("kind") == "image" else None
        if not f and e.get("kind") == "image" and e.get("platform") != "web":   # the same picture under another name / site (member
            from studio import fetch as F                                     # report 2026-11-10: Openverse's copy of a Commons
            if by_pic is None:                                                # photo the pool holds)
                by_pic = [(F.pic_hash(os.path.join(pool.dir, p["file"])), p["file"]) for p in pool.photos]
            h = F.pic_hash(os.path.join(root, e["file"]))
            f = next((pf for ph, pf in by_pic if F.same_pic(h, ph)), None)
        if f:
            pool.claim(idx[int(sid)], f)
    return pool


_NAME_W = re.compile(r"\b[A-Z][\w'-]{3,}")


def _named_photos(pool, s, subject):
    """which of the subject's photos shot s may take by the names in its first two searches (the planner writes names capitalised:
    "Charnia Ediacaran frond", "White Sea cliffs Russia"; the subject's own words and stock words left out) -> None (the searches
    name nothing: every photo, the picture check decides), else the files whose title / description names one of them - empty =
    none does: no photo. The picture check cannot tell the subject's members apart (member report 2026-11-10: on the Charnia line
    File:DickinsoniaCostata.jpg scored 0.9835, File:Charnia Spun.jpg 0.9481) - fetch's own rule for such a line, the same way"""
    drop = {w for w in re.split(r"[^\w]+", (subject or "").lower()) if w}
    names = {w.lower() for q in (s.get("queries") or [])[:2]
             for w in _NAME_W.findall(_FILL_JUNK.sub(" ", _STOCK_RE.sub(" ", str(q))))} - drop
    if not names:
        return None
    return {p["file"] for p in pool.photos
            if any(re.search(rf"\b{re.escape(n)}", f"{_norm_title(p.get('title'))} {str(p.get('desc') or '').lower()}") for n in names)}


def _pool_take(pool, si, texts, floor, files=None):
    """subjectpool.Pool.pick's own choice for shot index si - the best photo still free (MAX_USES, MIN_GAP shots apart) at `floor`
    or more, claimed - among `files` only when given -> (photo, match) or None"""
    from studio import subjectpool as SP
    if files is None:
        return pool.pick(si, texts, floor)
    for f, m in sorted(pool.score(texts).items(), key=lambda x: -x[1]):
        if m < floor:
            break
        u = pool.used.get(f, [])
        if f in files and len(u) < SP.MAX_USES and not any(abs(si - k) < SP.MIN_GAP for k in u):
            pool.claim(si, f)
            return next(p for p in pool.photos if p["file"] == f), m
    return None


def _fill_photo(root, reg, t, pool, si, plan, s, moved, changed):
    """the subject photo that best shows shot t's own words (subjectpool.shot_texts: its must_show + first search, the subject's
    name left out) at POOL_FILL_MIN or more, still free by the pool's rules - one that names the thing its searches name, when they
    name one (_named_photos) -> its sources.json entry in reg (fetch's subject-photo entry; its own media/shot_<t>.jpg - whoever
    plays that name gets its own copy first) or None. No topic guard here: fetch gave a topic explainer's photos only to lines that
    SAY the subject's word, and so a line naming one of its members (Dickinsonia) got none - at this floor the photo shows the line"""
    from studio import subjectpool as SP
    try:
        named = _named_photos(pool, s, plan.get("subject"))
        if named is not None and not named:
            return None                                             # (its searches name a thing no photo names: never a sibling's)
        from studio import vlang as VL                              # (2026-11-16: a non-English video's words in English)
        got = _pool_take(pool, si, SP.shot_texts(s, plan.get("subject"), VL.video_lang(root)), POOL_FILL_MIN, named)
    except Exception as e:                                          # noqa: BLE001 - no picture check: the clips decide
        print(f"[fill] the subject's photos could not be scored ({type(e).__name__}: {str(e)[:80]})")
        return None
    if not got:
        return None
    p, m = got
    dst = f"media/shot_{t}.jpg"
    moved.extend(_give_own(root, reg, lambda f: f == dst, keep=(t,), changed=changed))
    try:
        Image.open(os.path.join(pool.dir, p["file"])).convert("RGB").save(os.path.join(root, dst), quality=92)
    except Exception as e:                                          # noqa: BLE001 - a broken photo: given back, the clips decide
        pool.give_back(si, p["file"])
        print(f"[fill] the subject photo {p['file']} could not be copied ({type(e).__name__}) - not used")
        return None
    reg[str(t)] = {"platform": "wikimedia", "title": p.get("title"), "url": p.get("url"), "license": p.get("license", ""),
                   "author": p.get("author", ""), "file": dst, "from": 0, "to": 0, "kind": "image", "query": "subject photos",
                   "match": m, "pool": p["file"]}
    changed.add(str(t))
    return reg[str(t)]


def fill(slug, targets):
    """Replace the given shots with what already in the job shows THEIR line: the subject's own photo when one shows it well
    (POOL_FILL_MIN), else an on-topic clip (its title names the subject or the shots' words) that the picture check says shows it
    (FILL_MIN for the target's own words - the best one first; the check off: the old order). A shot nothing fits KEEPS its old
    clip (it used to become a card); a long shot is cut in two only when both halves get a clip."""
    _guard(slug, "re-plan / overwrite plan.json")
    targets = [int(t) for t in targets]                             # (renderdoctor passed "12": by[t] raised KeyError)
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    for fn in ("plan", "sources"):                                   # always keep a backup
        src = os.path.join(root, f"{fn}.json"); dst = os.path.join(root, f"{fn}_before_fill.json")
        if not os.path.exists(dst):
            open(dst, "w", encoding="utf-8").write(open(src, encoding="utf-8").read())
    _migrate_shared(root, reg)                                      # (an older fill's borrowers: their own copy, once - saved now)
    wd = json.load(open(os.path.join(root, "words.json"), encoding="utf-8")); total = wd["duration"] + 0.4
    S = plan["shots"]
    dur = {s["id"]: ((S[i + 1]["start"] if i + 1 < len(S) else total) - s["start"]) for i, s in enumerate(S)}
    st = {s["id"]: s["start"] for s in S}
    unknown = [t for t in targets if t not in dur]
    if unknown:
        print(f"[fill] shots {unknown} are not in the plan - left out")
        targets = [t for t in targets if t in dur]
    cards = [t for t in targets if next(s_ for s_ in S if s_["id"] == t).get("kind") == "card"]
    if cards:                                                       # a plan card was put there on purpose (no footage fits the line):
        print(f"[fill] shots {cards} are plan cards - left out (a card is never refilled with a reused clip)")   # the render doctor
        targets = [t for t in targets if t not in cards]            # refilled 26 of them in test 3
    if not targets:
        return
    subj = (plan.get("subject") or "").lower().split(" ")[0]
    marine = re.compile(r"(yacht|boat|trawler|ship|vessel|marina|sail)", re.I)
    words_ = {subj} if subj else set()
    for s_ in S:                                                    # on-topic = the subject + the words of the shots being filled
        if s_["id"] in targets:                                     # - never a stock word: a redo's "... b-roll" searches made
            for q in s_.get("queries", [])[:2]:                     # "B-roll: Ice melting" and "Free Stock Video Footage" on-topic
                q = _FILL_JUNK.sub(" ", _STOCK_RE.sub(" ", q.lower()))   # through "roll" / "footage" (member report 2026-11-10)
                words_ |= {w for w in re.split(r"[^a-z0-9]+", q) if len(w) > 3}
    if marine.search(plan.get("subject") or ""):                    # boat words only for boat topics (they made off-topic fills)
        words_ |= {"trawler", "yacht", "boat", "vessel", "marina", "ship", "sail"}
    words_.discard("")
    on_topic = re.compile("(" + "|".join(map(re.escape, sorted(words_))) + ")", re.I) if words_ else re.compile(r"$^")

    def length(p):
        return float(subprocess.run([os.path.join(_ff(), "ffprobe.exe" if os.name == "nt" else "ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True, errors="replace").stdout.strip() or 0)
    still = set()                                                   # shots the review still calls misses: never a filler
    for mp_ in (glob.glob(os.path.join(root, "review", "misses*.json")) +   # (the assembly line: every part's own misses)
                glob.glob(os.path.join(root, "review", "*", "misses*.json"))):
        for m in _lst(mp_):
            with contextlib.suppress(TypeError, ValueError, KeyError):
                i = int(m["id"])
                if not m.get("redone") and not mp_.endswith("_before_redo.json"):
                    still.add(i)
                elif m.get("seen") is not None and _same_clip(_seen_now(root, reg.get(str(i)) or {}), m["seen"], stats=False):
                    still.add(i)                                    # a clip a reviewer rejected, still in place (a redo that
                    #                                                 changed nothing): never reused - test 5's fill spread a
                    #                                                 YouTuber's review ("How BAD is the Mercury 600?") 3 times
    pool = []
    card_ids = {s_["id"] for s_ in S if s_.get("kind") == "card"}   # a shot made a card: its old clip was a miss - never lent out
    for sid, e in reg.items():
        p = os.path.join(root, e.get("file") or "")
        if (int(sid) not in targets and int(sid) not in still and not e.get("kept") and e.get("kind") == "video" and e.get("file")
                and int(sid) not in card_ids                         # its clip was rejected - the shot is a card now (hardmiss / cards)
                and e.get("reused_from") is None                     # a copy is not another clip: its source is in the pool already
                and os.path.exists(p) and on_topic.search(e.get("title") or "")    # ("kept": a redo's known miss - never reused)
                and not _PRESENTER_T.search(e.get("title") or "")):   # a reviewer's / vlogger's upload: one shot of it may pass,
            #                                                          a 2nd and 3rd use spread the presenter across the video
            pool.append((int(sid), length(p), e.get("title") or ""))
    # how often each clip window is on screen, by its LINEAGE (the lender's id + its window): every filled shot plays its own copy
    # (media/shot_<id>), so a file name no longer tells a borrower of an earlier fill run from another clip - counted by name, each
    # later fill run started the lender at 1 use again (4 shots showed one window: hardmiss, the render doctor, a re-run)
    lin = lambda sid, e: str(e["reused_from"]) if e.get("reused_from") is not None else str(sid)
    shown = collections.Counter((lin(sid, e), e.get("from")) for sid, e in reg.items()
                                if e.get("kind") == "video" and e.get("file") and int(sid) not in targets and int(sid) not in card_ids)
    used = {x[0]: shown[(str(x[0]), reg[str(x[0])].get("from"))] or 1 for x in pool}   # max 2 uses in ALL: copies count
    nxt, new = max(dur) + 1, []                                     # (counted from 0 per entry it showed one window 3 times)
    by = {s["id"]: s for s in S}
    vid = lambda sid: _video_of(reg, sid)
    per_video = collections.Counter(vid(sid) for sid, e in reg.items()   # how often each SOURCE video is on screen already
                                    if e.get("file") and int(sid) not in targets)

    from studio import gate as G, vlang as VL
    lang = VL.video_lang(root)                                      # (2026-11-16: a non-English video's words in English, gate.wanted)
    fits, low = {}, set()

    def fit(x, t):
        """the picture check of pool clip x for shot t's OWN words (gate.wanted: its must_show + first searches) - None when it
        cannot judge: the check is off (RONA_NO_GATE, no model) or the file holds no picture (_MIN_PIC_BYTES)"""
        if (x[0], t) not in fits:
            p = os.path.join(root, reg[str(x[0])]["file"])
            try:
                small = os.path.getsize(p) < _MIN_PIC_BYTES
            except OSError:
                small = True
            w = G.wanted(by[t], lang)
            fits[(x[0], t)] = None if small or not w else G.score(p, w)
        return fits[(x[0], t)]

    plock, locked = [None], {}

    def barred(x, t):
        """the entry lock on fill's OWN pool (the Smart finder's stage 6, round 2 - the 11-16 verifier: fill lent another entry's
        boat, run A's Turmoil line got the "Arksen 85 on technical sea trials" clip): in a top list a clip that shows another entry
        / another named thing never fills shot t (studio.smartlib.PoolLock) -> the reason, or None - since the boat re-test
        (2026-11-17: shot 17's "Sailing Florence" clip lent to a Northabout line) fill's own soft rule (smartlib._live_why - Rona:
        "1 softer", "not everyone is doing boats"): refused only a clip that names / was kept for a SPECIFIC thing of the line's
        class that is not the line's own (another entry, another named boat / car / person ..., the uploader's own thing - a
        series named after one); a generic or unknown one, scenery, a place it does not name pass - fill is the last step before
        a card. Its module gone: a top list lends only within one entry"""
        if not plan.get("list"):
            return None                                             # (any other video: fill's pool exactly as before)
        if plock[0] is None:
            try:
                from studio import smartlib
                plock[0] = smartlib.PoolLock(slug, root, plan, reg)
            except Exception as e:                                  # noqa: BLE001 - never what stops fill
                print(f"[fill] the entry lock could not start ({type(e).__name__}: {str(e)[:80]}) - in a top list only clips of "
                      f"the shot's own entry")
                plock[0] = False
        if plock[0] is False:
            w = (plan.get("list") and (by.get(x[0]) or {}).get("entry") != (by.get(t) or {}).get("entry")
                 and f"another entry's clip (shot {x[0]})") or None
        else:
            w = plock[0].why(x[0], t)
        if w:
            locked.setdefault(t, (x[0], w))
        return w

    def pick(need, at, avoid, t):
        # max 2 uses per clip, max SRC_CAP shots per source video (test 6: one yacht tour was on screen 30 times - its windows
        # are different clips, the same saloon all the same) and never the clip just before: when the pool runs out the shot
        # keeps its old clip instead of looping the same few clips (that looped the end of members' videos); a clip of another
        # entry / another named subject never (barred: the entry lock)
        ok = lambda x: used.get(x[0], 0) < 2 and x[0] != avoid and per_video[vid(x[0])] < SRC_CAP and not barred(x, t)
        c = [x for x in pool if x[1] >= need and ok(x)] or \
            [x for x in pool if x[1] >= need * 0.8 and ok(x)]     # hf_build slows a short one (no freeze)
        # only a clip that shows THIS line (FILL_MIN), the best first - a word of its title alone lent a fossil to "the oceans
        # changed chemically" (member report 2026-11-10); a clip the check cannot judge goes by the old order, after the scored
        sc = {x[0]: fit(x, t) for x in c}
        low.update((t, x[0]) for x in c if sc[x[0]] is not None and sc[x[0]] < FILL_MIN)
        c = [x for x in c if sc[x[0]] is None or sc[x[0]] >= FILL_MIN]
        return min(c, key=lambda x: (sc[x[0]] is None, -(sc[x[0]] or 0.0), per_video[vid(x[0])], used.get(x[0], 0),
                                     -abs(st[x[0]] - at))) if c else None

    own_moved = []

    def take(c, t):
        """pool clip c for shot t: a copy of its entry ("reused_from") that plays t's OWN copy of the file, media/shot_<t>.<ext> -
        never the lender's file (2026-11-08: a later `rushes place` made the lender, shot 255, a still - its shot_255.mp4 went
        and the borrower's build crashed with FileNotFoundError). Whoever plays that name already (an older fill's borrower,
        the lender itself) gets its own copy first, so no other shot's picture changes"""
        used[c[0]] = used.get(c[0], 0) + 1
        per_video[vid(c[0])] += 1
        dst = f"media/shot_{t}{os.path.splitext(reg[str(c[0])].get('file') or '')[1] or '.mp4'}"
        own_moved.extend(_give_own(root, reg, lambda f: f == dst, keep=(t,), changed=changed_ids))
        e = copy.deepcopy(reg[str(c[0])]); e["reused_from"] = c[0]
        e.pop("kept", None)
        shutil.copy(os.path.join(root, e["file"]), os.path.join(root, dst))   # (a fresh time: a new clip for this shot - its
        e["file"] = dst                                                       # line-check frames and score are made again)
        return e
    order = [s["id"] for s in sorted(S, key=lambda x: x["start"])]
    src = lambda sid: (reg.get(str(sid)) or {}).get("reused_from", sid)
    left, changed_ids, photos, rest = [], set(), [], []
    pp_ = _fill_pool(slug, root, plan, reg, order)
    for t in targets:
        s = by[t]
        if pp_ is not None:                                         # the subject's own photo of the line first: a scarce subject
            got = _fill_photo(root, reg, t, pp_, order.index(t), plan, s, own_moved, changed_ids)   # (Ediacaran shot 9: nothing
            if got:                                                 # found, while the pool held "DickinsoniaCostata.jpg" at 0.993)
                s["kind"] = "image"; photos.append(t)
                continue
        rest.append(t)

    lib, from_lib = [None], []

    def lib_pick(t, s, d, i):
        """Smart finder (stage 3.5): target t's clip from the member's own library (studio.smartlib.Fill: its filters, FLOOR, the
        first fetch's checks with t's words, one use per row per video, its source video under SRC_CAP, never the clip of the shot
        before) -> True when placed. Off while smartlib.reuse_ok says no (the release switch, the niche lock - none while the
        open library's switch is on: smartlib.open_lib)"""
        if lib[0] is None:
            try:
                from studio import smartlib
                lib[0] = smartlib.Fill(slug, root, plan, reg)
            except Exception as e:                                  # noqa: BLE001 - never what stops fill
                print(f"[fill] your library: skipped ({type(e).__name__}: {str(e)[:80]})")
                lib[0] = False
        if not lib[0] or not lib[0].ok:
            return False
        got = lib[0].pick(s, d, reg.get(str(order[i - 1])) if i else None, cap=lambda k: per_video[k] < SRC_CAP,
                          prepare=lambda rel: own_moved.extend(_give_own(root, reg, lambda f: f == rel, keep=(t,),
                                                                        changed=changed_ids)))
        if not got:
            return False
        ent, key = got
        reg[str(t)] = ent
        changed_ids.add(str(t))
        per_video[key] += 1
        from_lib.append(t)
        return True

    def first(t):
        """the score of the best single cut target t could get now (None: nothing the picture check judged)"""
        i = order.index(t)
        c = pick(dur[t] + 0.9, by[t]["start"], src(order[i - 1]) if i else None, t)
        return fits.get((c[0], t)) if c else None
    while rest:
        # the best pairs first (member report 2026-11-10): the Stargate-campus aerial went to "This is Abilene" at 0.478 while the
        # line it shows, "eight colossal structures now rise", scores it 0.988 - the target whose best clip scores highest goes
        # first; nothing judged (the check off) = the targets in their own order, as before
        sc_ = {t_: first(t_) for t_ in rest}
        t = max(rest, key=lambda t_: (sc_[t_] is not None, sc_[t_] or 0.0))
        rest.remove(t)
        s = by[t]; d = dur[t]
        i = order.index(t); avoid = src(order[i - 1]) if i else None
        parts = []
        # (2026-11-26) never the GTA UI end screen's shot: plan_gemini.end_screen gives it the video's last 6-20 s and hf_build
        # draws it on the video's last shot only - cut in two, a shot came after it and the video ended without one (said only in
        # the build log). The whole shot gets one new clip and keeps its end screen
        es_ = isinstance(s.get("template"), dict) and s["template"].get("type") == "gta_ui_endscreen"
        if d > 6.8 and not es_:                                     # a long shot: two cuts - only when BOTH halves get a clip
            c1 = pick(d / 2 + 0.9, s["start"], avoid, t)           # (+ transition overlap + 0.3 s media offset)
            if c1:
                used[c1[0]] = used.get(c1[0], 0) + 1; per_video[vid(c1[0])] += 1
                c2 = pick(d / 2 + 0.9, s["start"] + d / 2, c1[0], t)
                used[c1[0]] -= 1; per_video[vid(c1[0])] -= 1
                if c2:
                    parts = [c1, c2]
        if not parts:                                               # one cut over the whole shot
            c = pick(d + 0.9, s["start"], avoid, t)
            parts = [c] if c else []
        if not parts and lib_pick(t, s, d, i):                      # Smart finder (stage 3.5): the member's own library after the
            continue                                                # job's clips, before the old clip / a card
        if not parts:                                               # the pool has nothing for it: it KEEPS its old clip (a card
            left.append(t)                                          # only where it had none) - a working clip never turns into a card
            continue
        reg[str(t)] = take(parts[0], t); s["kind"] = "video"; changed_ids.add(str(t))
        if len(parts) == 2:                                         # (the split a two-take uses too: studio/twotake.py split_shot -
            from studio import twotake as _TT                       #  the 2nd half keeps the line's searches and its overlays)
            new.append(_TT.split_shot(s, d / 2, nxt))
            reg[str(nxt)] = take(parts[1], nxt); changed_ids.add(str(nxt))
            nxt += 1
    plan["shots"] = sorted(S + new, key=lambda x: x["start"])
    from studio import srcjson as SJ                                # only the shots fill changed, merged: a fetch running beside
    SJ.merge(os.path.join(root, "sources.json"), {k: v for k, v in reg.items() if k in changed_ids},   # (the assembly line) keeps
             [str(s["id"]) for s in plan["shots"]])                                                  # every shot it saves
    _write_json(os.path.join(root, "plan.json"), plan)
    print(f"[fill] {len(targets)} shots -> {len(targets) + len(new)} cuts from a pool of {len(pool)} on-topic clips; at most "
          f"{max(used.values()) if used else 0} uses of one clip" + ("; each filled shot plays its own copy (media/shot_<id>)"
                                                                       if len(targets) > len(left) else ""))
    if photos:
        print(f"[fill] the subject's own photo for shot(s) {','.join(map(str, photos))} (pool_photos: it shows their line - "
              + ", ".join(f"{t} {reg[str(t)].get('match', 0):.2f}" for t in photos) + ")")
    if from_lib:
        print(f"[fill] shot(s) {','.join(map(str, from_lib))} from your library (Smart finder: a clip an earlier video's review kept "
              f"that shows their line - " + ", ".join(f"{t} {float(reg[str(t)].get('match') or 0):.2f}" for t in from_lib) + ")")
    if locked:
        print(f"[fill] the entry lock: {len(locked)} shot(s) never got a clip of another entry / another named thing - "
              + "; ".join(f"{t} (not shot {lx}'s: {str(w)[:90]})" for t, (lx, w) in sorted(locked.items())[:6])
              + (" ..." if len(locked) > 6 else ""))
    nofit = sorted({t for t, _x in low} & set(left))
    if nofit:
        print(f"[fill] shot(s) {','.join(map(str, nofit))}: on-topic clips by their titles, but none shows the line (picture check "
              f"under {FILL_MIN} for its words) - never lent")
    if own_moved:
        print(f"[fill] shot(s) {','.join(dict.fromkeys(own_moved))} played a file fill writes now: each has its own copy (same clip)")
    if left:
        keep = [t for t in sorted(set(left)) if (reg.get(str(t)) or {}).get("file")]
        none = [t for t in sorted(set(left)) if t not in keep]
        print(f"[fill] pool used up - " + ", ".join(x for x in (
            f"shots {keep} keep their old clip (still misses)" if keep else "", f"shots {none} had no clip: cards" if none else "") if x)
              + ": put a still / photo / map of the same subject there")


# ------------------------------------------------------------------ every shot plays its OWN media file (studio.srcjson: rushes
# place and gta6 place give other shots their own copy the same way before they delete media/shot_<id>.*)
def _free_media(reg, sid, ext, avoid=()):
    """a media name for shot sid that no sources.json entry plays (studio.srcjson.free_media)"""
    from studio import srcjson as SJ
    return SJ.free_media(reg, sid, ext, avoid)


def _give_own(root, reg, plays, keep=(), changed=None):
    """every shot but those in keep whose sources.json entry plays a file plays(file) is true for gets its OWN copy of it first
    (studio.srcjson.give_own) -> their ids. Run before a step writes or deletes a file another shot may play: an older fill's
    borrower played the lender's file, and `rushes place` deletes media/shot_<id>.* of every shot it cuts again (2026-11-08: the
    lender, shot 255, became a still, its shot_255.mp4 went and the borrower's build crashed with FileNotFoundError)"""
    from studio import srcjson as SJ
    return SJ.give_own(root, reg, plays, keep, changed)


def _own_copies_once(root, reg, changed):
    """an older fill's borrowers that still play their lender's own file (projects filled before 2026-11-08: the Learjet video had
    18) get their own copy now, once - whatever step deletes the lender's file later (a direct `rushes place` re-place, a still)
    never breaks them -> the ids moved"""
    from studio import srcjson as SJ
    moved = []
    for lender, files in SJ.shared_media(reg).items():
        moved += _give_own(root, reg, lambda f, fs=files: f in fs, keep=(lender,), changed=changed)
    return moved


def _migrate_shared(root, reg=None):
    """_own_copies_once on the project's sources.json (reg: changed in place too), the moved entries merged into the file at once
    (studio.srcjson: a fetch running beside keeps its shots) -> reg"""
    from studio import srcjson as SJ
    sp = os.path.join(root, "sources.json")
    reg = SJ.read(sp) if reg is None else reg
    ch = set()
    moved = _own_copies_once(root, reg, ch)
    if moved:
        SJ.merge(sp, {k: reg[k] for k in ch})
        print(f"[fill] {len(moved)} shot(s) of an older fill played their lender's own file ({','.join(moved)}): each has its own "
              f"copy now (the same clip) - deleting the lender's file never breaks them")
    return reg


# ------------------------------------------------------------------ hard misses: on-topic clips first, then a real moment of the
# video's films, a full-screen device of its style, and only as the very last resort a plain text card.
# The owner, 2026-11-08 ("I hate these text cards"): a 24-min video ended with 72 text cards (a centred statement / list / stat on a
# dark background) and was rejected. His own fix that night: real moments of the video's films (pool/) with the style's devices -
# so the card agent is asked for (1) a pick of a real moment (a still or a clip: studio.rushes place cuts it), (2) a device of the
# request's style that draws its own page (a map, a chart, a timeline / time jump, a document page, a quote) with the words of that
# shot, checked like the graphics merge checks a template, (3) a text card, at most card_cap() per video - a row over the cap is
# refused and its shot keeps its clip.
CARD_SHARE, CARD_MIN = 0.03, 3


def card_cap(n_shots):
    """the plain text cards one video may hold: max(CARD_MIN, CARD_SHARE of its shots) - 7 for a 24-min video of 265 shots"""
    return max(CARD_MIN, int(n_shots * CARD_SHARE))


def _text_cards(shots, skip=(), reg=None):
    """the plan's plain text cards: card shots with no style device on them (skip: these ids left out). 2026-11-23 (the owner's
    yacht video): a shot whose entry has no file is no text card any more - hf_build holds the picture next to it, never a card of
    its plan words (reg: kept for older callers, unused)"""
    return [s.get("id") for s in shots if s.get("id") not in skip and not s.get("template") and s.get("kind") == "card"]


def _has_file(reg, i):
    """the shot's sources.json entry names a file (hf_build holds the picture next to a shot without one - 2026-11-23)"""
    return bool((reg.get(str(i)) or {}).get("file"))


def _no_footage_ids(shots, reg, ids):
    """those of `ids` that are footage shots with no file at all (the prompt marks them [NO FOOTAGE AT ALL])"""
    by = {s.get("id"): s for s in shots}
    return [i for i in ids if i in by and by[i].get("kind") != "card" and not _has_file(reg, i)]


def _card_room(shots, reg, ids, cap):
    """the text-card cap for the shots `ids` (the hard misses the agent answers) -> (the text cards outside them, the text-card rows
    that may still go on them). 2026-11-23: a shot with no footage at all counts like any other - a text card on it is one more card
    (the renderer holds the picture next to it when nothing fits, never a card of its words: no free card)"""
    used = len(_text_cards(shots, skip=set(ids)))
    return used, max(0, cap - used)


def _lst(path):
    """a JSON list file -> its list ([] when missing / broken / not a list)"""
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return d if isinstance(d, list) else []


def _lst_strict(path):
    """(2026-12-07, round 5, repair 3) a JSON list file -> its list, as _lst but for ONE thing: an OSError other than
    FileNotFoundError goes up - the file is there and cannot be opened or read (Windows: another program holds it with no read
    sharing) -, so a rows file another program holds is never taken for an empty one before a rewrite. No file, one that is
    not JSON, one that holds no list: [] as _lst. _fold_look2 reads misses.json and misses_before_redo.json by it, before any
    write"""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (FileNotFoundError, ValueError):
        return []
    return d if isinstance(d, list) else []


def hard_misses(slug, only=None):
    """the shots still clearly wrong after the review: the hard rows of review/misses.json (the 2nd look's - or the round's while no
    2nd look ran - except a redo's new clip, its 2nd look decides), the 1st round's hard misses a redo left with their old clip
    (sources.json "kept", misses_before_redo.json) and the shots that still have no footage at all. A plan card, or a shot whose clip
    changed since it was judged (fixed by hand), is never one"""
    root = os.path.join("projects", slug); rv = _rv(root)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = _jload(os.path.join(root, "sources.json"))
    by = {s["id"]: s for s in plan["shots"]}
    ids = []
    judged = {int(m["id"]) for m in _lst(os.path.join(rv, "misses.json")) if str(m.get("id", "")).lstrip("#").isdigit()}
    # (2026-12-05, and its review: misses_before_redo.json keeps the round's rows - a full look's COMPLETE merge replaces the
    # round before's file with this round's (2026-12-07, round 5, repairs 4 and 4b: until then - its deal, a merge with a batch
    # NOT DONE or none dealt - that file and its rows stay, listed as on main), and a look by ids before the round's redo takes
    # out the shots it passed, whatever the file's marker (4b), its re-review;
    # the full look's rows of shots that look did not cover, or left NOT DONE, stay listed until the first redo WITH A TARGET
    # after that look's merge copies its misses.json over them, as main does at every redo (a look an older version dealt,
    # merged after the round's first redo: until the next full look; the rows of the shots it PASSED leave at its merge, also
    # from an older version's copy with no marker - repair 4b) - 2026-12-07, round 5 -,
    # and each 2nd look's merge folds its verdicts in - _fold_look2: a
    # shot it passed has no row left, also one its redo kept; one it refused holds that look's row, still a hard
    # miss after a later look's misses.json - in a new file when no redo copied one; one it was asked about and gave no row for -
    # merge: NOT DONE - stays the hard miss it was. looked2 reads a 2nd look merged before this update until a redo or a look by
    # ids folds it - a "kept" stamp beats its pass until then)
    looked2 = judged | _look2_passed(rv)
    for name, kept_only in (("misses.json", False), ("misses_before_redo.json", True)):
        for m in _lst(os.path.join(rv, name)):
            r = _row(m)
            if not r or r["ok"] or r["id"] not in by or by[r["id"]].get("kind") == "card":
                continue
            if (m.get("severity") or r["severity"]) != "hard" or m.get("redone") == "new":
                continue
            cur = reg.get(str(r["id"])) or {}
            same = m.get("seen") is not None and _same_clip(_seen_now(root, cur), m["seen"], stats=False)
            if kept_only and not cur.get("kept") and (not same or r["id"] in looked2):  # (a redo that brought the SAME clip back
                continue                       # - "unchanged" - is still that hard miss unless the 2nd look judged it again: test 5
            #                                    kept a presenter that way)
            if cur.get("file") and m.get("seen") is not None and not _same_clip(_seen_now(root, cur), m["seen"], stats=False):
                continue
            ids.append(r["id"])
    for s in plan["shots"]:                            # the shots the fetch found nothing for: fetch's own card showed the search
        e = reg.get(str(s["id"])) or {}               # words ("Navy sailors arriving to assist", test 4) - a designed card instead
        if s.get("kind") != "card" and (e.get("kind") == "card" or e.get("platform") == "none") and not e.get("file"):
            ids.append(s["id"])
    if only is not None:                               # (the assembly line: one part's shots)
        ids = [i for i in ids if i in only]
    return list(dict.fromkeys(ids))


def _hardmiss_hint(slug, after_look=False):
    """the console's next step once the looks are over (footage round 3, gap 24: a kept hard miss shipped - no console line named
    `review hardmiss` after the redo or the 2nd look, only the make-video skill did): its hard misses still wrong (hard_misses: the
    2nd look's hard rows, the hard misses a redo kept, the shots with no footage) -> one line; none = no line. Soft misses keep their
    clip (the final report - the soft-miss policy is Rona's call). after_look: the redo's line, before its 2nd look"""
    try:
        ids = hard_misses(slug)
    except Exception:                                  # noqa: BLE001 - a hint only
        return
    if ids:
        print(f"  {'then, after that look: ' if after_look else 'next: '}{len(ids)} hard miss(es) still wrong "
              f"({','.join(map(str, ids))}) -> python -m studio.review hardmiss {slug} (what the job holds first, then a real moment of "
              f"the video's films, a device of its style or, last, a card)")


def _films_uncatalogued(root, plan):
    """the films in pool/ the hard-miss agent cannot pick from yet (no row in pool/cat/segments.json, not scanned empty) -> (their
    names, the names to give `rushes catalog`: "" = every film in pool/, its default). A subject film (sf_<id>, a standard-licence
    upload) only in a plan that searches every licence. `rushes catalog` rewrites segments.json from the names it gets: the list
    names EVERY usable film, never only the new ones (footage round 3, gap 24) - never a subject film retired for this video (its
    mark, an essay: "bad" in pool/subject_films.json, gap 22 - critic I: catalog would draw it for the card agent again)"""
    pool = os.path.join(root, "pool")
    try:
        have = sorted(f[:-4] for f in os.listdir(pool) if f.endswith(".mp4"))
    except OSError:
        return [], ""
    gone = _films_gone(root)
    use = [n for n in have if (plan.get("any_license") or not n.startswith("sf_")) and n not in gone]
    done = {s.get("film") for s in _lst(os.path.join(pool, "cat", "segments.json")) if isinstance(s, dict)}
    # (a film whose scan found no take of min_len - a fast-cut montage - never gets a segments.json row: catalog has nothing to draw
    # of it, so it is never named again - else the hint loops between catalog and hardmiss; a missing / broken takes file: named)
    done |= {n for n in use if _jload(os.path.join(pool, "cat", f"takes_{n}.json")).get("takes") == []}
    return [n for n in use if n not in done], ("" if use == have else " " + " ".join(use))


def _said(words, a, b):
    """what the narrator says over [a, b) (the words that start inside it)"""
    return " ".join(w["w"] for w in words if a - 0.01 <= w["s"] < b)


def _moment(e):
    """a shot's current clip in a few words for the agent ("lj60_flight 247.2-253.1 s", "a still of witness at 30.0 s")"""
    e = e or {}
    if e.get("pool_src"):
        try:
            a, b = float(e.get("from") or 0), float(e.get("to") or 0)
        except (TypeError, ValueError):
            a = b = 0.0
        return f"a still of {e['pool_src']} at {a:.1f} s" if e.get("kind") == "image" else f"{e['pool_src']} {a:.1f}-{b:.1f} s"
    return " ".join(str(e.get("title") or "").split())[:50]


def _gta_tier(slug, root, ids):
    """a GTA 6 video's hard misses (2026-11-15 - a member's video showed "Most GTA 6 videos exaggerate from here on" as a full-screen
    text card where footage should be): the official moment of each line FIRST, before fill and the card agent - the pack's / the
    member's own gameplay's (studio.gta6 place only=ids: never the moment the review refused); a shot with no footage at all also
    the closest official still (gaps). -> {shot id} placed (said, with the look command); set() for any other video, with no pack /
    gameplay on this PC, or from another projects folder than studio.gta6's. The assembly line (BESIDE_FETCH, 2026-11-15 review): it
    runs beside the line's own fetch - the project lock refused place there, and the part rendered the text card (place's writes
    are merges of its shots, one place of a video at a time)"""
    try:
        from studio import gta6 as G6
        pd = os.path.join(G6.ROOT, "projects", slug)
        if not (os.path.isdir(pd) and os.path.samefile(pd, root)) or not G6.wants(slug):
            return set()
        said = []
        got = G6.place(slug, only=ids, gaps=True, say=lambda *a, **k: said.append(" ".join(map(str, a))),
                       allow=(FETCH_WHAT,) if BESIDE_FETCH else ())
    except (Exception, SystemExit) as e:                            # noqa: BLE001 - the tiers below still run
        print(f"[hardmiss] GTA 6: the official-moment tier could not run ({str(e)[:140]}) - by hand: python -m studio.gta6 place "
              f"{slug} --gaps", flush=True)
        return set()
    placed = sorted(int(k) for k in got if str(k).isdigit())
    if placed:
        print(f"[hardmiss] GTA 6: {len(placed)} hard miss(es) got the official moment of their line (the pack / your gameplay - "
              f"never a text card in a GTA 6 video): {','.join(map(str, placed))} - LOOK at them (review lines {slug} "
              f"{','.join(map(str, placed))}) before the render", flush=True)
    return set(placed)


def hardmiss(slug, ids=None, only=None):
    """the hard misses still wrong after the review (hard_misses, or these ids): on-topic clips already in the job first (fill), then
    for every shot fill could not place ONE agent writes the best row it can - a real moment of the video's films, a device of its
    style, a text card as the last resort (cards.prompt.md) - applied by `review cards <slug>` (test 3 did it by hand: fill placed
    17 of 44 hard misses, two card agents wrote the other 26). A GTA 6 video (2026-11-15): the official moment of each line before
    all of that (_gta_tier), and no text card at all (cap 0: a card only on a real title / chapter line by design)"""
    root = os.path.join("projects", slug); rv = _rv(root)
    ids = [int(i) for i in ids] if ids else hard_misses(slug, only)
    if not ids:
        print("[hardmiss] no hard miss left - nothing to fill, pick or design")
        return []
    _guard(slug, "re-plan / overwrite plan.json")
    _migrate_shared(root)                                           # (an older fill's borrowers: their own copy first, once)
    g6 = _gta_tier(slug, root, ids)                                 # (2026-11-15) a GTA 6 video: the official moment of the line first
    ids = [i for i in ids if i not in g6]
    if not ids:
        return []
    try:                                                            # (the open library: no niche lock - smartlib.reuse_from)
        from studio import smartlib as _SL
        sfw = _SL.reuse_from()
    except Exception:                                               # noqa: BLE001 - only a line's words
        sfw = "not readable on this PC"                             # (no smartlib: no reuse at all - never a lock's words)
    bare = lambda e: json.dumps({k: v for k, v in (e or {}).items() if k != "file"} if isinstance(e, dict) else e, sort_keys=True)
    before = {str(i): bare(_jload(os.path.join(root, "sources.json")).get(str(i))) for i in ids}   # (a shot fill only gave its
    print(f"[hardmiss] {len(ids)} hard miss(es): {','.join(map(str, ids))} - first what the job holds that shows their line (fill: "
          f"the subject's own photos, clips that score for it), then your library (Smart finder, {sfw})", flush=True)
    fill(slug, ids)                                                 # own copy of the same clip is not placed)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = _jload(os.path.join(root, "sources.json"))
    by = {s["id"]: s for s in plan["shots"]}
    left = [i for i in ids if i in by and by[i].get("kind") != "card" and bare(reg.get(str(i))) == before[str(i)]]
    placed = [i for i in ids if i not in left and i in by and by[i].get("kind") != "card"]
    if placed:
        print(f"[hardmiss] fill gave {len(placed)} shot(s) a clip / the subject's photo of the job / a clip of your library: "
              f"{','.join(map(str, placed))} - LOOK at them (review lines {slug} {','.join(map(str, placed))}) before the render")
    if not left:
        return []
    wd = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    S = sorted(plan["shots"], key=lambda s: s["start"])
    end = {s["id"]: (S[k + 1]["start"] if k + 1 < len(S) else wd["duration"] + 0.4) for k, s in enumerate(S)}
    order = [s["id"] for s in S]
    todo = []
    for i in left:
        k, tp = order.index(i), by[i].get("template")
        todo.append({"id": i, "start": round(by[i]["start"], 2), "end": round(end[i], 2), "said": _said(wd["words"], by[i]["start"], end[i]),
                     "must_show": by[i].get("must_show") or "", "overlays": [_ov_text(o) for o in by[i].get("overlays") or [] if _ov_text(o)],
                     "kind": by[i].get("kind"), "template": tp.get("type") if isinstance(tp, dict) else None,
                     **({"no_film": by[i]["nofilm"]} if by[i].get("nofilm_name") else {}),   # (gap 32: never a living animal's
                     #                                                                         moment - an extinct animal's line only)
                     "near": [_moment(reg.get(str(order[k - 1]))) if k else "",
                              _moment(reg.get(str(order[k + 1]))) if k + 1 < len(order) else ""]})
    _write_json(os.path.join(rv, "cards.todo.json"), todo)
    with contextlib.suppress(OSError):
        os.remove(os.path.join(rv, "cards.result.json"))              # (an older answer is never applied to these shots)
    ctx = _hm_ctx(slug, plan, wd["words"], reg)
    open(os.path.join(rv, "cards.prompt.md"), "w", encoding="utf-8").write(_cards_prompt(slug, todo, ctx))
    _ledger(slug, "cards", do="prompt", agents=1, shots=len(left))
    _, room = _card_room(ctx["shots"], reg, left, ctx["cap"])
    nofoot = _no_footage_ids(ctx["shots"], reg, left)
    how = ([f"a real moment of the video's own films ({len(ctx['pool']['films'])} in pool/)"] if ctx["pool"] else []) \
        + ([f"a full-screen device of its style ({', '.join(ctx['devices'])})"] if ctx["devices"] else []) \
        + [f"as the very last resort a text card (at most {room} more in this video"
           + (f"; shot(s) {','.join(map(str, nofoot))} have no footage at all: when nothing else fits the renderer holds the "
              f"picture next to it - never a card of its plan words: a real moment or a style device first, a text card counts "
              f"against the cap" if nofoot else "") + ")"]
    print(f"[hardmiss] {len(left)} shot(s) have no on-topic clip in the job: {','.join(map(str, left))} - each gets "
          + ", else ".join(how) + ".\n"
          f"  ONE agent (Agent tool, subagent_type \"{CARD_AGENT}\" - Sonnet without CLAUDE.md; a session that does not list it yet: model "
          f"\"sonnet\"): \"read projects/{slug}/{_rvrel().replace(os.sep, '/')}/cards.prompt.md and follow it\" "
          f"(or write it here) -> review/cards.result.json -> python -m studio.review cards {slug}")
    todo_f, names = _films_uncatalogued(root, plan)
    if todo_f:                                          # (footage round 3, gap 24: the subject films' pre-scan is reused - named,
        #                                                 never run here: catalog moves the page's footage bar, a fetch may run beside)
        print(f"  ({len(todo_f)} film(s) in pool/ have no catalog sheet yet ({', '.join(todo_f[:6])}{' ...' if len(todo_f) > 6 else ''}): "
              f"python -m studio.rushes catalog {slug}{names} draws them (a subject film's pre-scan is reused), then python -m "
              f"studio.review hardmiss {slug} again - the agent picks real moments, better than any card)")
    elif not ctx["pool"]:
        print(f"  (no real films catalogued for this video: `python -m studio.rushes download / catalog {slug} ...` first gives the "
              f"agent real moments to pick - better than any card)")
    return left


def _ov_text(o):
    """an overlay in a few words for the card agent ("count 100 + 'lawsuits'") - '' when it shows nothing"""
    bits = [str(o.get(k)) for k in ("value", "unit", "kicker", "text", "label") if o.get(k) not in (None, "")]
    return (str(o.get("type") or "overlay") + " " + " / ".join(bits))[:80] if bits else ""


# ------------------------------------------------------------------ what the agent may use: the video's films, its style's devices
def _pool(slug, root):
    """the video's real films for a pick (studio.rushes: pool/<film>.mp4 + its catalog pool/cat/segments.json) -> {"films": {name:
    {title, channel, url, dur, takes}}, "takes": {i: take}, "usable": {i: take}, "sheets": [cat_NN.jpg]} or None (no catalogued
    film). usable = the takes the catalog sheets show: no big face (a commentary video keeps them, as `rushes catalog` does), not
    dark, not slowed down; faced = a take left off the sheets only for a big face or for few moving frames (an official at a
    briefing, a static camera: tonight's NTSB briefings) - a pick of it is taken with a LOOK note, it can be the line's own source;
    a dark take never"""
    pool, cat = os.path.join(root, "pool"), os.path.join(root, "pool", "cat")
    segs = _lst(os.path.join(cat, "segments.json"))
    if not segs:
        return None
    big = 40
    with contextlib.suppress(Exception):
        from studio import commentary as CM
        big = 10 ** 6 if CM.for_slug(slug)[0] else 40
    meta, cuts = _jload(os.path.join(pool, "films.json")), _jload(os.path.join(cat, "cuts.json"))
    takes, usable, faced, films = {}, {}, {}, {}
    gone = _films_gone(root)                                        # (footage round 3, gap 22: a subject film retired for its mark /
    for n, s in enumerate(segs):                                    # as an essay is no card pick either)
        if (not isinstance(s, dict) or not isinstance(s.get("film"), str) or s["film"] in gone
                or not os.path.isfile(os.path.join(pool, s["film"] + ".mp4"))):
            continue
        try:
            i, a, e = int(s.get("i", n)), float(s["a"]), float(s["e"])
        except (KeyError, TypeError, ValueError):
            continue
        if e <= a:
            continue
        takes[i] = t = {"i": i, "film": s["film"], "a": round(a, 2), "e": round(e, 2)}
        try:
            seen = float(s["luma"] if s.get("luma") is not None else 99) > 25
            face, dup = float(s.get("face") or 0) >= big, float(s.get("dup") or 0) >= 0.3
        except (TypeError, ValueError):
            seen, face, dup = False, True, True
        if seen and not face and not dup:
            usable[i] = t
        elif seen:
            faced[i] = dict(t, why=" and ".join(x for x, y in (("a big face (a presenter, or the official the line quotes?)", face),
                                                                ("few moving frames (a static camera, or slowed down?)", dup)) if y))
    for t in list(usable.values()) + list(faced.values()):
        m = meta.get(t["film"]) if isinstance(meta.get(t["film"]), dict) else {}
        try:
            dur = float((cuts.get(t["film"]) or {}).get("dur") or 0) or None
        except (AttributeError, TypeError, ValueError):
            dur = None
        f = films.setdefault(t["film"], {"title": m.get("title") or "", "channel": m.get("channel") or "", "url": m.get("url") or "",
                                         "dur": dur, "takes": 0})
        f["takes"] += t["i"] in usable
    if not usable:
        return None
    return {"films": films, "takes": takes, "usable": usable, "faced": faced,
            "sheets": [os.path.abspath(p) for p in sorted(glob.glob(os.path.join(cat, "cat_*.jpg")))]}


_DEV_KINDS = (("map", r"(^|_)maps?(_|$)|map$|route|globe|atlas"),
              ("chart", r"chart|graph|gauge|schematic|diagram|cutaway|(^|_)bars?(_|$)|(^|_)range(_|$)|(^|_)plot(_|$)"),
              ("timeline", r"timeline|time_?jump|year_?scrub|(^|_)eras(_|$)"),
              ("document", r"(^|_)docs?(_|$)|paper|article|report|dossier|document|clipping|newspaper|(^|_)letter(_|$)|memo|"
                           r"(^|_)posts?(_|$)|tweet|(^|_)page(_|$)"),
              ("quote", r"quote"))
# a text card in the style's dress (a title, a statement, a big number, a question, a definition) is still a text card, and a
# device that frames the shot's own picture needs footage this shot does not have
_DEV_NOT = re.compile(r"chapter|title|intro|opener|outro|end_?card|teaser|item_card|rank|countdown|question|define|statement|bignum|"
                      r"big_?num|percent|counter|figure|label|kicker|punch|caption|lowline|lower_third|stamp|badge|arrow|zoom|pip|"
                      r"inset|split|pair|versus|polaroid|photo|cutout|nameplate|callout|transcript|legend|spot|ring|word|tag", re.I)
_DEV_FULL = re.compile(r"full[- ]?screen|full[- ]frame|draws? its own (page|stage)|its own (page|stage)", re.I)
_DEV_STAGE = re.compile(r"\b(stage|page|blueprint|letterboxed|world map|globe|desk|from space)\b|\b(black|dark|navy|warped|night|topo) "
                        r"(grid|stage)\b|\bon (black|navy|a dark|a black)\b", re.I)
_DEV_ALL = re.compile(r"every shot is a (stage|full[- ]?screen) template", re.I)
_DEV_ONFOOT = re.compile(r"\b(on|over) the (moving |shot'?s |shot'?s own )?(footage|picture|clip)\b|\bon footage\b|\blower third\b", re.I)
_DEV_OWNPIC = re.compile(r"shot'?s own|the person'?s picture|own (photo|picture|footage|clip)", re.I)


def _planner_lines(text):
    """a style's planner text -> {template name: (its line with the lines that continue it, the "- ..." header it sits under)}"""
    out, head, cur = {}, "", None
    for ln in (text or "").splitlines():
        s = ln.strip()
        names = re.findall(r'"type"\s*:\s*"([a-z][a-z0-9_]{2,60})"', ln)
        if s.startswith("- ") and not names:
            head, cur = s, None
            continue
        if names:
            cur = names[0]
            for n in names:
                out.setdefault(n, [s, head])
        elif cur and s:
            out[cur][0] += " " + s
    return {k: (v[0], v[1]) for k, v in out.items()}


def _devices(st, utpl=()):
    """the request's style's full-screen devices for a shot with no usable footage -> {name: {"kind", "sig", "doc", "line"}} in its
    planner's order. Read through studio.styles (its planner text: the templates it names with their JSON) and studio.motion /
    studio.user_styles (the functions): a template of the kinds map / chart / timeline / document / quote (by its name) that draws
    its own page (the planner or the template's notes say full screen / its own page / a stage, or every shot of the style is one),
    needs no picture of the shot and is never said to draw on the footage. A title / statement / big number / question in the
    style's dress is no device (it is a text card)"""
    import inspect
    from studio import motion as M, plan_gemini as PG
    if not st:
        return {}
    pl = st.get("planner") or ""
    lines = _planner_lines(pl)
    pre = [p + "_" for p in dict.fromkeys((st.get("id"), st.get("theme"))) if p]
    named = list(dict.fromkeys(list(lines) + [n for n in re.findall(r"\b[a-z][a-z0-9_]{2,60}\b", pl)
                                              if n in utpl and any(n.startswith(p) for p in pre)]))
    pics_all, out = set(PG._PICS) | set(PG._FOOT) | {"cutout"}, {}
    for n in named:
        if not (n in utpl or PG._style_tpl(st, n) or n in PG.BUILTIN_TPL):
            continue
        fn = getattr(M, n, None)
        try:
            ps = list(inspect.signature(fn).parameters.items())
        except (TypeError, ValueError):
            continue
        if [k for k, _ in ps[:3]] != ["ctx", "t0", "dur"]:
            continue
        short = next((n[len(p):] for p in pre if n.startswith(p)), n)
        kind = next((k for k, rx in _DEV_KINDS if re.search(rx, short)), None)
        if not kind or _DEV_NOT.search(short):
            continue
        line, head = lines.get(n, ("", ""))
        doc = " ".join((fn.__doc__ or "").split())
        mod = sys.modules.get(getattr(fn, "__module__", "") or "")
        mdoc = " ".join(x.strip() for x in (getattr(mod, "__doc__", None) or "").splitlines() if re.match(rf"\s*{re.escape(n)}\b", x))
        pics = pics_all - ({"center", "nodes"} if kind == "map" else set())       # (a map's center is [lon, lat], never a picture)
        rest = ps[3:]
        req = {k for k, p in rest if p.default is p.empty and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)}
        opt = {k for k, p in rest if p.default is not p.empty}
        said = " ".join((doc, line, mdoc))
        if req & pics or (opt & pics and _DEV_OWNPIC.search(said)):
            continue                                   # it shows the shot's own picture: this shot has none worth showing
        full = _DEV_FULL.search(head + " " + line)
        if _DEV_ONFOOT.search(said) and not full:
            continue                                   # drawn on the footage (bars over a clip, a quote at the lower third)
        if not (full or _DEV_STAGE.search(doc + " " + mdoc) or _DEV_ALL.search(pl)):
            continue                                   # nothing says it draws its own page
        args = ", ".join(k + ("" if p.default is p.empty else "=" + repr(p.default)) for k, p in rest
                         if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD) and k not in PG._FOOT)
        out[n] = {"kind": kind, "sig": f"{n}({args})", "doc": doc[:420],
                  "line": line.replace("{{", "{").replace("}}", "}")[:700]}
    return out


def _hm_ctx(slug, plan=None, words=None, reg=None):
    """everything the cards prompt and `review cards` work from: the plan's shots in time order and where each ends, the words, the
    request's style + its devices (_devices), the member templates' names, the request's channel, the video's films (_pool), the
    text-card cap of the video and the member's rules - files that are missing are empty (the assembly line's own checks)"""
    root = os.path.join("projects", slug)
    plan = plan if plan is not None else _jload(os.path.join(root, "plan.json"))
    shots = sorted((s for s in plan.get("shots") or [] if isinstance(s, dict)), key=lambda s: float(s.get("start") or 0))
    wd = _jload(os.path.join(root, "words.json"))
    words = words if words is not None else (wd.get("words") or [])
    try:
        total = float(wd.get("duration") or (words[-1]["e"] if words else 0)) + 0.4
    except (KeyError, TypeError, ValueError, IndexError):
        total = 0.4
    end = {s.get("id"): (float(shots[k + 1]["start"]) if k + 1 < len(shots) else max(total, float(s.get("start") or 0) + 0.5))
           for k, s in enumerate(shots)}
    st, utpl = None, set()
    if plan.get("style"):
        try:
            from studio import styles as STY
            st = STY.get(plan["style"])
        except Exception as e:                         # noqa: BLE001 - no style: picks and cards still work
            print(f"[cards] the style {plan.get('style')!r} could not be read ({str(e)[:80]}) - no style devices")
        if st:
            with contextlib.suppress(Exception):
                from studio import user_styles as US
                utpl = set(US.template_names())
    devices = {}
    if st:
        try:
            devices = _devices(st, utpl)
        except Exception as e:                         # noqa: BLE001
            print(f"[cards] the style's devices could not be read ({type(e).__name__}: {str(e)[:80]}) - no style devices")
    job = _jload(os.path.join(root, "job.json"))
    o = job.get("options") if isinstance(job.get("options"), dict) else {}
    wm = plan.get("watermark")
    channel = o.get("channel") or (wm if isinstance(wm, str) else wm.get("text") if isinstance(wm, dict) else None) or None
    rules = ""
    with contextlib.suppress(Exception):
        from studio import plan_agents as PA
        rules = PA._rules(job) if job else ""
    gta = False                                        # (2026-11-15) a GTA 6 video (studio.gta6's own test on these lines): no text
    with contextlib.suppress(Exception):               # card where footage should be - cap 0 (a card only on a title / chapter by design)
        from studio import gta6 as G6
        gta = bool(G6._gta_project(plan, [(k, s, float(s.get("start") or 0), end[s.get("id")],
                                           _said(words, float(s.get("start") or 0), end[s.get("id")])) for k, s in enumerate(shots)]))
    return {"slug": slug, "root": root, "plan": plan, "shots": shots, "end": end, "words": words, "style": st, "utpl": utpl,
            "devices": devices, "channel": channel if isinstance(channel, str) else None, "pool": _pool(slug, root),
            "cap": 0 if gta else card_cap(len(shots)), "gta6": gta, "rules": rules,
            "reg": reg if reg is not None else _jload(os.path.join(root, "sources.json"))}


def _cards_prompt(slug, todo, ctx=None):
    """the one agent's instructions for the shots no clip of the job fits (review/cards.prompt.md): a real moment of the video's
    films first, then a device of its style, a text card only as the last resort (the cap said) - complete on its own"""
    ctx = ctx or _hm_ctx(slug)
    rvp = _rvrel().replace(os.sep, "/")
    then = ("Then stop: the assembly line applies it by itself (run nothing)." if SUB else   # (the effort test, 2026-11-13: an
            f"Then stop and run nothing: the console applies it with python -m studio.review cards {slug}")   # agent's `python`
    #                                                                was the system one - "No module named 'cryptography'" in the
    #                                                                licence check - so its card was written but never applied)
    pool, devs, st = ctx["pool"], ctx["devices"], ctx["style"] or {}
    n_shots, cap = len(ctx["shots"]), ctx["cap"]
    used, room = _card_room(ctx["shots"], ctx["reg"], [t.get("id") for t in todo], cap)
    bare = _no_footage_ids(ctx["shots"], ctx["reg"], [t.get("id") for t in todo])
    sname = st.get("name") or st.get("id") or "this video's style"
    order = []
    if pool:
        order.append("A REAL MOMENT of this video's own films (pool/): a clip or a still of the exact thing the words over the shot "
                     "name - always the best answer.")
    if devs:
        order.append(f"A STYLE DEVICE: one of {sname}'s full-screen pages ({', '.join(sorted({d['kind'] for d in devs.values()}))}) "
                     f"made of the words said over that shot.")
    gta = bool(ctx.get("gta6"))                       # (2026-11-15) a GTA 6 video: never a text card where footage should be
    if not gta:
        order.append(f"A TEXT CARD (a statement, a list or a number on a dark background) - ONLY when neither fits. At most {room} in "
                     f"this answer: a video that ended with 72 of them was rejected - it looked like a slideshow.")
    out = [f"# No usable footage - {slug}", "",
           "No clip of this job shows what these lines say: the review rejected what the shots show, or they have nothing. For EACH "
           f"shot below write ONE row into ONE JSON list in projects/{slug}/{rvp}/cards.result.json - the first of these that "
           "fits, in this order:"]
    out += [f"{k}. {x}" for k, x in enumerate(order, 1)]
    out.append("A shot none of them fits: leave it out (it keeps its clip).")
    if gta:
        out.append("This is a GTA 6 video: NO text card - Rona's rule, never a text-card fallback (a card only on a real title / "
                   "chapter line by design: the plan's own chapter / title template). The official moment of each line came first: "
                   "the tool already put the official pack's / the member's own gameplay's moment on every shot it could - these are "
                   "the shots it could not. A shot nothing here fits keeps its clip, and the console asks the member for that moment "
                   "(after launch their own recording - Record it / Paste a link / Let Claude find it on the GTA 6 Farm checklist).")
    if not pool:
        out.append("(This video has no catalogued real films in pool/ - no real-moment rows.)")
    if not devs:
        out.append("(This video's style has no full-screen device - no device rows.)")
    if pool:
        def mmss(v):
            return f"{int(v // 60)}:{int(v % 60):02d}" if v else "?"
        out += ["", "## A real moment of this video's own films (pool/)",
                "The films - each one is a whole real film of this video's subject:"]
        off = collections.Counter(t["film"] for t in pool["faced"].values())
        out += [f"- {n}: \"{f['title']}\"" + (f" ({f['channel']})" if f["channel"] else "") + f", {mmss(f['dur'])}, {f['takes']} clean "
                f"take(s) on the sheets" + (f" (+{off[n]} off them: a big face or a static camera)" if off[n] else "")
                for n, f in sorted(pool["films"].items())]
        out += ["LOOK at every catalog sheet before you write a pick (Read each one, all in the same message). Each tile is ONE clean "
                "take - no cut inside, no presenter, not dark - labelled \"<take>  <film> <start>-<end> (<length>s)\":"]
        out += [f"- {p}" for p in pool["sheets"]] or ["- (no catalog sheet drawn yet: python -m studio.rushes catalog " + slug + ")"]
        out += ["Row: {\"id\": <shot id>, \"take\": <the take's number on the sheet>, \"crop\": \"<optional>\"}",
                "  or {\"id\": <shot id>, \"film\": \"<film>\", \"from\": <second in the film>, \"crop\": \"<optional>\"}",
                "  (+ \"window\": [<start>, <end>] only to NARROW the take - to leave out a part of it that shows a logo, a "
                "subtitle or another person; never wider than the take)",
                "- Only when its frames SHOW what the words over that shot name - the named aircraft / ship / place / wreckage / "
                "person / document, not a similar one and not mood filler.",
                "- studio.rushes place cuts it inside that camera take - never past its cut into the next take: a clip when the "
                "take is at least as long as the shot, else a still of that moment with a slow push; \"from\" = where in the take "
                "it starts.",
                "- \"crop\" (optional) zooms past a TV station's logo, a news ticker / lower third or black bars - exactly this form: "
                "\"crop=iw*K:ih*K:iw*X:ih*Y,\" - K = the share kept (0.6-0.9, never above 1), X / Y = the left / top margin as "
                "a share too (at most 1-K); never pixel sizes (a film can be 720p).",
                "- Vary them: one moment at most twice in the video and never on two shots in a row - nor the moment the shot "
                "right before or after shows (each shot's line below says what its neighbours show).",
                "- A film + from off the sheets is taken only inside a catalogued take; a take the catalog left off the sheets for a "
                "big face or a static camera (a presenter - or the official the line quotes, at a briefing) only when the words "
                "quote that person."]
    if devs:
        out += ["", f"## A full-screen device of the style ({sname})",
                "The style's own full pages: each draws its own page (no footage under it). One fits when the words over the shot "
                "say what it shows - a place / a route (map), numbers compared or over time (chart), dates / a jump in time "
                "(timeline), a report / article / post (document), a quote. Every value on it comes from the words over THAT shot.",
                "Row: {\"id\": <shot id>, \"template\": {\"type\": \"<device>\", <its parameters>}}"]
        for n, d in devs.items():
            out.append(f"- {d['sig']} [{d['kind']}] {d['doc']}")
            if d["line"]:
                out.append(f"    as the style writes it: {d['line']}")
        out += ["Checked (a row that fails is refused - its shot keeps its clip): only the parameters the device takes (others are "
                "left out); EVERY number on it - in a text, a label, a year, a clock time, a chart's values - said over that shot, "
                "exactly as said (\"eight point eight million\" is 8.8 with \"M\", never 8 or 9); no \"media:<shot id>\", "
                "\"<placeholder>\" or picture path (it has no footage); it must build the way the renderer calls it. A device "
                "replaces the shot's overlays and template: their words belong ON it."]
    out += ["", ("## No text card - a GTA 6 video" if gta else f"## A text card - the last resort (at most {room} in this answer)"),
            ("Write no text-card row: a GTA 6 video never gets one (it is refused) - a shot marked [NO FOOTAGE AT ALL] neither: "
             "when no real moment or device fits it, the renderer holds the picture next to it." if gta else
             f"This video may hold at most {cap} text cards (3 % of its {n_shots} shots, at least {CARD_MIN}); {used} are in it "
             f"already, so at most {room} text-card rows are applied - the ones after are refused and their shots keep what they "
             f"have."
             if room else
             f"No text card is left for this video ({used} of its {cap} are used): write no text-card row - a shot nothing else "
             f"fits keeps what it has.")]
    if bare:
        out.append("- A shot marked [NO FOOTAGE AT ALL]: when nothing else fits the renderer holds the picture next to it - never a "
                   "card of its plan words. A real moment or a style device first; a text card counts against the cap like any other.")
    out += ["{\"id\": <shot id>, \"type\": \"statement\", \"text\": \"2-6 WORDS\\nOPTIONAL 2ND LINE\", \"kicker\": \"optional 1-3 words\"}",
            "{\"id\": <shot id>, \"type\": \"list\", \"items\": [\"2-4 words\", \"2-4 words\"], \"kicker\": \"optional\"}      (2-4 items)",
            "{\"id\": <shot id>, \"type\": \"stat\", \"value\": <a whole number said over the shot>, \"unit\": \"short or empty\", "
            "\"label\": \"2-5 words\"}",
            "- stat: only for a WHOLE number the narrator says over that shot (the renderer counts up to it and rounds - a decimal "
            "needs a statement). list: only when the line names 2-4 things. Otherwise a statement.",
            "- statement: 1-2 lines of at most 24 characters each (very big letters), no full sentence, no period at the end.",
            "- Text only: no logo, flag or brand mark. A card replaces the shot's overlays and template: its number or key words "
            "belong ON the card (a stat when the number is said whole), never lost.",
            "", "## Rules for every row",
            "- Every word, name and number on screen comes from what is said over that shot - the narrator's own words. Never a "
            "fact, name or number the line does not say.",
            "- ONE row per shot. A 2nd row for a shot is only a fallback: the best one that passes its checks is used (a real "
            "moment, then a device, then a card).",
            "- A real moment keeps the shot's overlays and template; a device or a card replaces them.",
            "- Mix them where the lines allow it: never the same device or card type three times in a row."]
    if ctx.get("rules"):
        out += ["", "## The member's rules (they beat the style)", ctx["rules"].strip()]
    out += ["", "## Shots"]
    for t in todo:
        near = [x for x in (t.get("near") or []) if x]
        nb = (t.get("near") or ["", ""]) + ["", ""]
        out.append(f"- shot {t['id']} ({float(t['start']):.1f}-{float(t['end']):.1f} s): \"{t.get('said', '')}\""
                   + (" [NO FOOTAGE AT ALL]" if t.get("id") in bare else "")
                   + (f" [NO FILM EXISTS: {t['no_film']} - a real moment only of its fossil / reconstruction / drawing, never a "
                      f"living animal; else a device or a card]" if t.get("no_film") else "")   # (footage round 3, gap 32)
                   + (f" (the plan wanted: {t['must_show']})" if t.get("must_show") else "")
                   + (f" [its overlays now: {'; '.join(t['overlays'])}]" if t.get("overlays") else "")
                   + (f" [its template now: {t['template']}]" if t.get("template") else "")
                   + (f" [the shot before shows: {nb[0] or '-'}; after: {nb[1] or '-'}]" if near else ""))
    out += ["", then, ""]
    return "\n".join(out)


# ------------------------------------------------------------------ the agent's rows, each checked
def _card(r, todo, words):
    """one text-card row -> (the card, "") or (None, why it is refused)"""
    try:
        i = int(str(r.get("id")).strip().lstrip("#"))
    except (AttributeError, TypeError, ValueError):
        return None, "no shot id"
    t = todo.get(i)
    if t is None:
        return None, f"shot {i} is not in cards.todo.json"
    typ = str(r.get("type") or "statement").strip().lower()
    kicker = " ".join(str(r.get("kicker") or "").split())[:28]
    card = dict({"type": typ}, **({"kicker": kicker} if kicker else {}))
    if typ == "statement":
        ls = [" ".join(x.split()).rstrip(".") for x in str(r.get("text") or "").replace("\\n", "\n").split("\n") if x.strip()]
        if not ls or len(ls) > 2 or any(len(x) > 24 for x in ls):
            return None, "a statement is 1-2 lines of at most 24 characters"
        card["text"] = "\n".join(ls)
    elif typ == "list":
        items = [" ".join(str(x.get("text") if isinstance(x, dict) else x).split()) for x in (r.get("items") or [])]
        items = [x for x in items if x and x != "None"]
        if not 2 <= len(items) <= 4 or any(len(x) > 28 for x in items):
            return None, "a list is 2-4 items of at most 28 characters"
        card["items"] = items
    elif typ == "stat":
        v = r.get("value")
        if isinstance(v, str) and re.fullmatch(r"\s*\d[\d,]*\s*", v):
            v = int(v.replace(",", ""))
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        if not isinstance(v, int) or isinstance(v, bool):
            return None, "a stat needs a whole number (a decimal: a statement - the count-up rounds it)"
        from studio import plan_gemini as PG
        if v not in PG.spoken_numbers(words, t["start"], t["end"], spelled=True):
            return None, f"{v} is not said over shot {i}"
        label = " ".join(str(r.get("label") or "").split())
        if not label or len(label) > 32:
            return None, "a stat needs a label of at most 32 characters"
        card.update(value=v, unit=" ".join(str(r.get("unit") or "").split())[:10], label=label)
    else:
        return None, f"unknown card type {typ!r} (statement / list / stat)"
    return card, ""


_PREF = ("pick", "device", "card")
_KNAME = {"pick": "a real moment", "device": "a style device", "card": "a text card"}
# a pick's crop: SHARES of the film's frame only - "crop=iw*K:ih*K:iw*X:ih*Y," (0 < K <= 1, X <= 1 - K): a pixel size or K > 1 made
# ffmpeg fail ("Invalid too big ... size": crop=1600:900:160:90 on a 720p news film) and stopped the whole place
_SHARE = r"(?:\d+(?:\.\d*)?|\.\d+)"
_CROP = re.compile(rf"crop=(?:iw|in_w)\*(?P<kw>{_SHARE}):(?:ih|in_h)\*(?P<kh>{_SHARE})"
                   rf"(?::(?:(?:iw|in_w)\*(?P<x>{_SHARE})|(?P<x0>0)):(?:(?:ih|in_h)\*(?P<y>{_SHARE})|(?P<y0>0)))?,?")


def _crop_ok(crop):
    """"" (fine) or why a pick's crop filter is refused (_CROP: shares of the frame that stay inside it)"""
    m = _CROP.fullmatch(crop)
    if not m:
        return (f"crop {crop!r} is no crop=iw*K:ih*K:iw*X:ih*Y filter of shares of the frame (crop=iw*0.75:ih*0.75:iw*0.125:ih*0.125,"
                f" - never pixel sizes)")
    kw, kh = float(m["kw"]), float(m["kh"])
    x, y = float(m["x"] or 0), float(m["y"] or 0)
    if not (0 < kw <= 1 and 0 < kh <= 1):
        return f"crop {crop!r} keeps {kw:g} x {kh:g} of the frame (each share above 0 and at most 1)"
    if x > 1 - kw + 1e-6 or y > 1 - kh + 1e-6:
        return f"crop {crop!r} leaves the frame (its left / top margin is at most 1 - the share kept)"
    return ""


def _rkind(r, devs):
    """what an agent row asks for: "pick" (a film / take / window / from), "device" (a template, or a device's type written
    inline), else "card" (statement / list / stat - checked by _card)"""
    if not isinstance(r, dict):
        return "card"
    if isinstance(r.get("template"), dict) or (isinstance(r.get("type"), str) and r["type"] in devs):
        return "device"
    if any(k in r for k in ("film", "take", "window")) or ("from" in r and not r.get("type")):
        return "pick"
    return "card"


def _fnum(v):
    try:
        f = float(str(v).strip())
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


def _pick_row(r, i, ctx, claimed):
    """one real-moment row -> (the pick for studio.rushes place: film, from, window - one catalog take -, crop, title, url, and a
    note) or (None, why it is refused). claimed = the moments of the rows taken so far {film: [(a, b, shot)]}: one moment at most
    twice, never on two shots in a row (as fill), nor the moment a neighbouring shot already shows"""
    pool = ctx["pool"]
    if not pool:
        return None, "this video has no catalogued real films (pool/<film>.mp4 + pool/cat/segments.json) - write a device or a card"
    t, take = None, r.get("take")
    if take not in (None, ""):
        n = _fnum(str(take).strip().lstrip("#"))
        t = pool["takes"].get(int(n)) if n is not None and n.is_integer() else None
        if t is None:
            return None, f"take {take!r} is not in the catalog (pool/cat/segments.json)"
        if r.get("film") not in (None, "", t["film"]):
            return None, f"take {t['i']} is of {t['film']}, not {r.get('film')}"
    film = t["film"] if t else " ".join(str(r.get("film") or "").split())
    if t is None and film not in pool["films"]:
        return None, f"no film {film!r} with clean takes in pool/ (films: {', '.join(sorted(pool['films']))})"
    st_ = _fnum(r.get("from")) if r.get("from") not in (None, "") else None
    if t is None:
        if st_ is None:
            return None, "a pick needs a take number, or a film + from (its second in the film)"
        inside = lambda x: x["film"] == film and x["a"] - 0.05 <= st_ < x["e"]
        t = next((x for k in ("usable", "faced", "takes") for x in pool[k].values() if inside(x)), None)
        if t is None:
            return None, (f"{film} at {st_:.1f} s lies in no clean take of the catalog (a cut may show there) - pick a take from "
                          f"the catalog sheets")
    note = f"take {t['i']}"
    if t["i"] in pool["faced"]:                        # off the sheets for a big face / a static camera: an official at a
        note += f" - LOOK at it: {pool['faced'][t['i']]['why']}"   # briefing can be the line's own source
    elif t["i"] not in pool["usable"]:
        return None, f"take {t['i']} ({film} {t['a']:.1f}-{t['e']:.1f} s) is not on the catalog sheets: too dark"
    a, b = t["a"], t["e"]
    w, narrow = r.get("window"), False
    if w not in (None, "", []):
        wa, wb = (_fnum(w[0]), _fnum(w[1])) if isinstance(w, (list, tuple)) and len(w) == 2 else (None, None)
        if wa is None or wb is None or wb <= wa:
            return None, f"window {w!r} is no [start, end] in seconds of the film"
        wa, wb = max(wa, a), min(wb, b)                # (never wider than its take: the clean start would leave the take)
        if wb - wa < 0.2:
            return None, f"window {w!r} lies outside take {t['i']} ({film} {a:.1f}-{b:.1f} s)"
        narrow = wa > a + 0.01 or wb < b - 0.01        # it leaves out a part of the take (a logo, another person)
        a, b = wa, wb
    dur = (pool["films"].get(film) or {}).get("dur")
    if dur and a >= dur:
        return None, f"{film} is only {dur:.1f} s long"
    if st_ is None or not a - 0.01 <= st_ < b:
        st_ = a
    crop = " ".join(str(r.get("crop") or "").split()).replace(" ", "")
    if crop:
        bad = _crop_ok(crop)
        if bad:
            return None, bad
        crop = crop if crop.endswith(",") else crop + ","
    ids = [s.get("id") for s in ctx["shots"]]
    k = ids.index(i) if i in ids else -1
    shot = ctx["shots"][k] if k >= 0 else {}
    play = max(0.5, float(ctx["end"].get(i) or 0) - float(shot.get("start") or 0)) + 0.45   # (what place cuts: the shot + 0.45 s)
    m0, m1 = (st_, st_ + play) if b - st_ >= play - 0.05 else (a, b)   # the moment it shows (a still: somewhere in its window)
    same = [other for fa, fb, other in claimed.get(film, []) if m0 < fb and fa < m1]   # (as fill: one moment at most twice,
    nxt = [other for other in same if other in ids and k >= 0 and abs(ids.index(other) - k) == 1]   # never twice in a row)
    if nxt or len(same) >= 2:
        return None, (f"the same moment of {film} ({m0:.1f} s) as shot {(nxt or same)[0]}'s row"
                      + (" - right next to it" if nxt else " - already twice"))
    for j, side in ((k - 1, "before"), (k + 1, "after")):
        if k < 0 or not 0 <= j < len(ids):
            continue
        e = ctx["reg"].get(str(ids[j])) or {}
        if e.get("pool_src") != film or not e.get("file"):
            continue
        ea = _fnum(e.get("from")) or 0.0
        ea, eb = (ea - 0.5, ea + 0.5) if e.get("kind") == "image" else (ea, max(ea + 0.5, _fnum(e.get("to")) or ea + 0.5))
        if m0 < eb and ea < m1:
            return None, f"shot {ids[j]} right {side} it shows that moment of {film} ({max(ea, 0):.1f} s)"
    claimed.setdefault(film, []).append((m0, m1, i))
    meta = pool["films"].get(film) or {}
    pk = {"film": film, "from": round(st_, 2)}         # no window: studio.rushes place reads the pick's camera take from the cut
    if narrow:                                         # list - its own cuts as bad times, a still at the picked moment when the
        pk["window"] = [round(a, 2), round(b, 2)]      # take is too short (a window of the whole take took the old window path:
    if crop:                                           # a clean start never checked against the take's END - into the next take)
        pk["crop"] = crop
    for k2 in ("title", "url"):
        if meta.get(k2):
            pk[k2] = meta[k2]
    return pk, note


_DEV_LOOK = {"type", "kind", "pos", "layout", "tint", "color", "colour", "stage", "side", "mode", "view", "align", "light", "dir",
             "direction", "theme", "style", "ease", "font", "anchor", "on_cut"}   # how it looks, never a fact on screen
_DEV_DATA = ("bars", "rows", "values", "data", "series")   # a chart's values


def _unsaid_device(tp, kind, spoken):
    """the numbers a style device SHOWS that are not said over its shot (spoken = the numbers said there, plan_gemini's reading:
    digits, spelled out, K / M / B, clock times, a decimal never cut down): every number written in its texts (a title, a label,
    a caption, a byline, a year, a clock) and the values of its chart data (bars / rows / values / data / series, and the points
    of a chart or a timeline). A map's coordinates and a layout's numbers (x, y, span, zoom) are no facts on screen, and a zero
    is where an axis starts ("0", "0:00": the owner's altitude chart of 2026-11-08 ran from "0:00" to "1:00+")"""
    from studio import plan_gemini as PG
    scale = {k: tp[k] for k in ("unit", "suffix", "label") if isinstance(tp.get(k), str)}
    data = _DEV_DATA + (("points",) if kind in ("chart", "timeline") else ())
    out = []

    def walk(key, v, in_data):
        if isinstance(v, dict):
            for k2, v2 in v.items():
                if k2 not in _DEV_LOOK:
                    walk(k2, v2, in_data or k2 in data)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(key, x, in_data)
        elif isinstance(v, str):
            if (re.search(r"\d", v) and not re.fullmatch(r"\s*0+(?:[.:]0+)?\s*", v)
                    and PG.unsaid_numbers(dict(scale, value=v), spoken)):
                out.append(f"{key} {v[:40]!r} is not said over this shot")
        elif in_data and isinstance(v, (int, float)) and not isinstance(v, bool) and v != 0:
            if PG.unsaid_numbers(dict(scale, value=v), spoken):
                out.append(f"{key} value {PG._plain(v)} is not said over this shot")
    for k, v in tp.items():
        if k not in _DEV_LOOK:
            walk(k, v, k in data)
    return list(dict.fromkeys(out))


def _device_row(r, i, ctx):
    """one style-device row -> (its template, notes) or (None, why it is refused). Through the graphics merge's own checks
    (plan_agents._gfx_row: plan_gemini.check_template - the keys the template takes, renders the way the renderer calls it - and
    spoken numbers only), then: one of the style's full-screen devices (_devices), only its parameters, no footage of the shot
    (a bg / img / src left out: it draws its own page), no "media:" / "<placeholder>", every number it shows said over the shot
    (_unsaid_device), and it builds on a shot WITHOUT footage - the way hf_build draws it there (plan_gemini._dry). On the cut"""
    import inspect
    from studio import motion as M, plan_agents as PA, plan_gemini as PG
    devs, st = ctx["devices"], ctx["style"]
    tpl = r.get("template") if isinstance(r.get("template"), dict) else \
        ({k: v for k, v in r.items() if k != "id"} if isinstance(r.get("type"), str) and r["type"] in devs else None)
    if not isinstance(tpl, dict) or not isinstance(tpl.get("type"), str):
        return None, "a device row is {\"id\": <shot id>, \"template\": {\"type\": \"<device>\", ...}}"
    typ = tpl["type"].strip()
    if typ not in devs:
        return None, (f"{typ!r} is not one of this style's full-screen devices"
                      + (f" ({', '.join(devs)})" if devs else " (this video's style has none)"))
    shot = next((s for s in ctx["shots"] if s.get("id") == i), None)
    if shot is None:
        return None, "not in the plan any more"
    t, end = float(shot.get("start") or 0), ctx["end"].get(i)
    spoken = lambda: PG.spoken_numbers(ctx["words"], t, end, spelled=True)
    s2, msgs = json.loads(json.dumps(shot)), []
    c = PA._gfx_row(s2, {"template": dict(tpl, type=typ)}, st, ctx["utpl"], ctx["channel"], ctx["words"], end, msgs.append)
    tp = s2.get("template")
    clean = lambda m: re.sub(r"^shot at [\d.]+ s: ", "", m)
    if c[2] or not isinstance(tp, dict) or tp.get("type") != typ:
        return None, "; ".join(clean(m) for m in msgs) or "it does not pass the template checks"
    notes = [clean(m) for m in msgs]
    tp = dict(tp)
    fn = getattr(M, typ, None)
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return None, f"{typ} is no template function here"
    gone = [k for k in tp if k != "type" and (k in PG._FOOT or k in ("imgs", "t0", "dur", "ctx")
                                              or (k not in ps and not any(p.kind == p.VAR_KEYWORD for p in ps.values())))]
    for k in gone:
        tp.pop(k)
    if gone:
        notes.append(f"{', '.join(gone)} left out (not its parameter, or the shot's footage - a device draws its own page)")
    for x in PG._vals({k: v for k, v in tp.items() if k != "type"}):
        if isinstance(x, str) and (x.strip().startswith("media:") or PA._PH.search(x)):
            return None, f"it holds {x.strip()[:40]!r} (a shot id or a placeholder - this shot has no footage to give it)"
    bad = _unsaid_device(tp, devs[typ]["kind"], spoken)
    if bad:
        return None, "; ".join(bad[:3])
    why = PG._dry(fn, (st or {}).get("theme"), {k: v for k, v in tp.items() if k != "type"}, footage=False)
    if why:
        return None, f"it would not build on a shot without footage ({why})"
    tp["on_cut"] = True                                # the device IS the shot: on the cut (studio/tplsync.py), never late
    return tp, "; ".join(notes)


def _was(s, how):
    """the shot as it was before `review cards` made it a device / a card: kept once on the shot ("no_footage"), so a later real
    moment for it gets its own template and overlays back"""
    nf = s.get("no_footage")
    if not isinstance(nf, dict):
        nf = s["no_footage"] = {"kind": s.get("kind"), "template": s.get("template"), "overlays": s.get("overlays") or []}
    nf["as"] = how


def cards(slug, path=None):
    """apply review/cards.result.json (or path): for each shot of cards.todo.json the best of its rows that passes its checks, in
    this order - a REAL MOMENT of the video's films (_pick_row -> studio.rushes place cuts it: a clip, or a still when its take is
    shorter than the shot; once cut they are recorded in pool/picks.json so a later full re-place keeps them; while a fetch of the
    project holds its lock nothing can be cut: the shot's next row is used now, a pick with no other row waits), a STYLE DEVICE
    (_device_row -> the shot becomes kind "card" with the device as its template, on the cut, its overlays gone; its sources.json
    entry no footage - the rejected clip is kept inside it as "rejected" - so the renderer never puts that clip under the device),
    a TEXT CARD (_card, as before: kind "card" + its card, overlays and template gone) while the video holds fewer than card_cap()
    text cards (2026-11-23: a shot with no file at all counts like any other - hf_build holds the picture next to it, never a card
    of its words, so a text card there is one card more; a GTA 6 video refuses it as on any shot). A device / card shot's
    old pick leaves pool/picks.json; other shots' "media:<id>" pictures of it become their own copies. plan_before_cards.json /
    sources_before_cards.json / pool/picks.before_cards.json once; every refused row printed with why - its shot keeps what it
    had -> the shots changed"""
    _guard(slug, "turn shots into cards (review cards)")
    from studio import srcjson as SJ
    root = os.path.join("projects", slug); rv = _rv(root)
    todo = {}
    for t in _lst(os.path.join(rv, "cards.todo.json")):
        with contextlib.suppress(TypeError, ValueError, KeyError):
            todo[int(t["id"])] = t
    if not todo:
        sys.exit(f"[cards] no review/cards.todo.json - run python -m studio.review hardmiss {slug} first")
    rows = _rows(path or os.path.join(rv, "cards.result.json"))
    pp, sp = os.path.join(root, "plan.json"), os.path.join(root, "sources.json")
    plan = json.load(open(pp, encoding="utf-8"))
    words = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))["words"]
    by = {s["id"]: s for s in plan["shots"]}
    reg = SJ.read(sp)
    ctx = _hm_ctx(slug, plan, words, reg)
    refused, per = [], {}
    for n, r in enumerate(rows):
        rid = r.get("id") if isinstance(r, dict) else None
        try:
            i = int(str(rid).strip().lstrip("#"))
        except (TypeError, ValueError):
            refused.append(f"{rid}: no shot id"); continue
        if i not in todo:
            refused.append(f"{i}: shot {i} is not in cards.todo.json"); continue
        if i not in by:
            refused.append(f"{i}: not in the plan any more"); continue
        per.setdefault(i, []).append((_PREF.index(_rkind(r, ctx["devices"])), n, r))
    # a real moment is chosen only when studio.rushes place can cut it NOW: beside the footage fetch (the assembly line) or from
    # another projects folder a pick waited for a command nobody ran, its device / text-card row was refused as "not needed" - and
    # the part rendered with the clip the review rejected (2026-11-08). Then the pick is checked, and the shot's next row is used
    can, why_not = _can_place(slug, root)
    picks, devices, texts, chosen, claimed, notes, later = {}, {}, [], {}, {}, {}, {}
    for i, lst in per.items():
        for pref, n, r in sorted(lst, key=lambda x: (x[0], x[1])):
            kind = _PREF[pref]
            if i in chosen:
                refused.append(f"{i}: its {kind} row is not needed - the shot gets {_KNAME[chosen[i]]}"); continue
            try:
                got, why = (_pick_row(r, i, ctx, claimed) if kind == "pick" else _device_row(r, i, ctx) if kind == "device"
                            else _card(r, todo, words))
            except Exception as e:                     # noqa: BLE001 - one bad row never stops the others
                got, why = None, f"its check raised {type(e).__name__} ({str(e)[:80]})"
            if got is None:
                refused.append(f"{i}: {why}"); continue
            if kind == "pick" and not can:             # a good real moment that cannot be cut now: the next row decides
                later.setdefault(i, got)
                continue
            chosen[i] = kind
            if why:
                notes[i] = why
            if kind == "pick":
                picks[i] = got
            elif kind == "device":
                devices[i] = got
            else:
                texts.append((n, i, got))
    cap, n_shots = ctx["cap"], len(plan["shots"])
    used = len(_text_cards(plan["shots"], skip=set(todo)))   # (2026-11-23: a shot with no file is no card - hf_build holds it)
    keeps = lambda i: ("the shot keeps its clip" if _has_file(reg, i) else
                       "the shot has no footage: the renderer holds the picture next to it, never a card of its words")
    done, extra = {}, 0
    for n, i, card in sorted(texts, key=lambda x: x[:2]):
        if used + extra < cap:                         # (2026-11-23: a shot with no footage at all counts like any other - no free card)
            done[i] = card; extra += 1
        elif ctx.get("gta6"):                          # (2026-11-15: Rona - never a text-card fallback in a GTA 6 video)
            refused.append(f"{i}: a GTA 6 video gets no text card where footage should be (a card only on a real title / chapter "
                           f"line by design) - {keeps(i)}")
        else:
            refused.append(f"{i}: over the text-card cap - this video may hold {cap} (max({CARD_MIN}, 3 % of its {n_shots} shots)), "
                           f"{used + extra} are in it - {keeps(i)}")
    n_cards = used + extra
    wait_p = {i: p for i, p in later.items() if i not in devices and i not in done}   # no other row of theirs passed: they wait
    for i in sorted(set(later) - set(wait_p)):
        notes[i] = (f"its real moment ({later[i]['film']} @ {later[i]['from']:.1f} s) cannot be cut now ({why_not}) - "
                    f"{'its style device' if i in devices else 'its text card'} is used instead")
        refused.append(f"{i}: its pick row waits - {why_not}; the shot gets {_KNAME['device' if i in devices else 'card']}")
    # ---------------------------------------------------------------- devices and text cards into the plan (+ sources.json)
    changed = {}
    if devices or done:
        dst = os.path.join(root, "plan_before_cards.json")
        if not os.path.exists(dst):
            open(dst, "w", encoding="utf-8").write(open(pp, encoding="utf-8").read())
        moved = _repoint_media(root, plan, reg, set(devices) | set(done))   # other shots' "media:<id>" pictures of these shots
        if moved:
            print(f"[cards] shot(s) {','.join(dict.fromkeys(moved))} showed a picture of a shot made a device / a card now: each has "
                  f"its own copy of that picture (media/shot_<id>_<key>)")
        for i, tp in devices.items():
            s = by[i]
            _was(s, "device")
            s["kind"], s["template"], s["overlays"] = "card", tp, []
            s.pop("card", None)
            old = reg.get(str(i)) or {}
            if old.get("device"):                      # (a 2nd run: it has no footage already)
                changed[str(i)] = dict(old, device=tp["type"], title=f"style device: {tp['type']}")
            else:
                changed[str(i)] = {"platform": "none", "kind": "card", "file": None, "from": 0, "to": 0,
                                   "title": f"style device: {tp['type']}", "device": tp["type"],
                                   "rejected": {k: old.get(k) for k in ("platform", "id", "title", "url", "file", "from", "to", "kind",
                                                                        "query", "pool_src") if old.get(k) is not None}}
        for i, card in done.items():
            s = by[i]
            _was(s, "card")
            s["kind"], s["card"] = "card", card
            s["overlays"] = []                         # (a "98+" counter drew over a card's words: the card carries them now)
            s.pop("template", None)                    # its template too: hf_build filled its background with the shot's REJECTED
            #                                            clip (GTA test 2026-11-05: the "A ROCKSTAR NORTH PRODUCTION" clip played under it)
        _write_json(pp, plan)
    if changed:
        bk = os.path.join(root, "sources_before_cards.json")
        if not os.path.exists(bk) and os.path.exists(sp):
            shutil.copy2(sp, bk)
        reg = SJ.merge(sp, changed, [str(s["id"]) for s in plan["shots"]]) or {**reg, **changed}
    if devices or done:                                # their old picks out of the project's picks file: a later full re-place
        _unpick(root, set(devices) | set(done))        # (`rushes place <slug> pool/picks.json`) never cuts the rejected pick back
    # ---------------------------------------------------------------- real moments: studio.rushes place cuts them
    placed, waiting = _place_picks(slug, root, rv, plan, picks) if picks else ({}, [])
    if wait_p:                                         # (only when none can be cut now: picks is empty then)
        waiting = _wait_picks(slug, root, rv, wait_p, why_not)
    # ---------------------------------------------------------------- what happened
    kinds = {k: sum(1 for c in done.values() if c["type"] == k) for k in ("statement", "list", "stat")}
    if picks or later:
        clips = [i for i, k in placed.items() if k == "video"]
        stills = [i for i, k in placed.items() if k == "image"]
        print(f"[cards] real-film picks: {len(placed)} placed by studio.rushes place ({len(clips)} clip(s), {len(stills)} still(s))"
              + (f": {','.join(map(str, sorted(placed)))}" if placed else "")
              + (f"; {len(waiting)} wait for it: {','.join(map(str, waiting))}" if waiting else ""))
        for i in sorted(picks):
            if "LOOK" in notes.get(i, ""):
                print(f"  pick {i}: {notes[i]}")
        for i in sorted(set(later) - set(waiting)):
            print(f"  shot {i}: {notes[i]}")
    if devices:
        ty = collections.Counter(tp["type"] for tp in devices.values())
        print(f"[cards] style devices: {len(devices)} ({', '.join(f'{t} x{k}' for t, k in ty.items())}): "
              f"{','.join(map(str, sorted(devices)))}")
        for i in sorted(devices):
            if notes.get(i):
                print(f"  device {i}: {notes[i]}")
    left = [i for i in todo if i not in done and i not in devices and i not in placed and i not in waiting]
    print(f"[cards] {len(done)} card(s) applied (" + ", ".join(f"{n} {k}" for k, n in kinds.items() if n) + f"), {len(refused)} refused"
          + "".join(f"\n  refused {x}" for x in refused)
          + (f"\n  no card yet for shot(s) {','.join(map(str, left))} - they keep their clip" if left else ""))
    print(f"[cards] summary: {len(placed) + len(waiting)} real-film picks / {len(devices)} style devices / {len(done)} text cards / "
          f"{len(refused)} refused" + (f" (text cards in this video: {n_cards} of at most {cap})" if done or texts else ""))
    if placed:
        print(f"  LOOK at the real moments before the render: python -m studio.review lines {slug} {','.join(map(str, sorted(placed)))}")
    _ledger(slug, "cards", do="apply")
    return sorted(set(done) | set(devices) | set(placed))


def _can_place(slug, root):
    """(True, "") when studio.rushes place can cut picks of this project NOW, else (False, why): a fetch / download of this project
    holds its lock (the assembly line runs a part's cards beside the main fetch), or studio.rushes works in another projects folder
    than this console"""
    from studio import joblock
    from studio import rushes as RU
    info = joblock.holder(slug)
    if info and info.get("pid") != os.getpid():
        return False, f"{info.get('what', 'a footage download')} of this project is running"
    try:
        same = os.path.samefile(os.path.abspath(root), RU.P(slug))
    except OSError:
        same = False
    return (True, "") if same else (False, "studio.rushes works in another projects folder than this console")


def _picks_merge(root, add=None, drop=()):
    """pool/picks.json (the project's picks file; pool/picks.before_cards.json once): these picks in, these shots out -> what
    changed ([ids added], [ids dropped]); a file that is no picks object is left as it is (said)"""
    main = os.path.join(root, "pool", "picks.json")
    try:
        allp = json.load(open(main, encoding="utf-8")) if os.path.exists(main) else {}
    except (OSError, ValueError):
        allp = None
    if not isinstance(allp, dict):
        print("[cards] pool/picks.json is not a picks object - left as it is")
        return [], []
    gone = [str(i) for i in drop if str(i) in allp]
    if not (add or gone):
        return [], []
    bk = os.path.join(root, "pool", "picks.before_cards.json")
    if os.path.exists(main) and not os.path.exists(bk):
        shutil.copy2(main, bk)
    for k in gone:
        allp.pop(k)
    allp.update({str(i): p for i, p in (add or {}).items()})
    _write_json(main, allp)
    return sorted(add or {}, key=int), gone


def _unpick(root, ids):
    """the shots made a device / a text card leave pool/picks.json: a later full re-place (`rushes place <slug> pool/picks.json`)
    re-cut a shot from its old (rejected) pick and made it footage again under its device / card"""
    _, gone = _picks_merge(root, drop=sorted(ids))
    if gone:
        print(f"[cards] pool/picks.json: shot(s) {','.join(gone)} are a device / a text card now - their old picks are out of it "
              f"(pool/picks.before_cards.json keeps them), so a full re-place leaves them as they are")


def _wait_picks(slug, root, rv, picks, why):
    """real moments that cannot be cut now and have no other row that passed: review/cards.picks.json + pool/picks.json (a later
    full re-place keeps them) and the command to run when the fetch is done -> the shots waiting"""
    sub = os.path.join(rv, "cards.picks.json")
    _write_json(sub, {str(i): p for i, p in sorted(picks.items())})
    _picks_merge(root, add=picks)
    print(f"[cards] {len(picks)} real-film pick(s) NOT cut yet: {why}. When it is done: python -m studio.rushes place {slug} "
          f"{os.path.relpath(sub)} (only these shots), then look at them")
    return sorted(picks)


def _repoint_media(root, plan, reg, ids):
    """templates of OTHER shots that show a "media:<id>" picture of these shots (a counter mapping's split, a hand plan): each gets
    its own copy of that picture first (studio.srcjson.own_copy: a path, as every template picture) - the shot made a device has no
    file any more (hf_build's media lookup raised TypeError and the render stopped), a later pick would swap the picture; a
    picture with no file on disk goes (the template shows the shot's own footage) -> the shot ids changed"""
    from studio import srcjson as SJ
    ids, out = {str(i) for i in ids}, []

    def fix(sid, key, v):
        ref = v[6:].strip() if isinstance(v, str) and v.startswith("media:") else None
        if ref not in ids:
            return v, False
        f = (reg.get(ref) or {}).get("file")
        if isinstance(f, str) and f and os.path.isfile(os.path.join(root, f)):
            return SJ.own_copy(root, sid, key, f), True
        return None, True
    for s in plan.get("shots") or []:
        tp, sid = s.get("template"), s.get("id")
        if not isinstance(tp, dict) or str(sid) in ids:
            continue
        hit = False
        for k in [k for k in tp if k != "type"]:
            v = tp[k]
            if isinstance(v, list):
                new, kept = [], []
                for n, x in enumerate(v):
                    y, h = fix(sid, f"{k}{n + 1}", x)
                    hit |= h
                    if y is not None:
                        new.append(y); kept.append(n)
                if len(new) != len(v) and k == "imgs" and isinstance(tp.get("captions"), list) and len(tp["captions"]) == len(v):
                    tp["captions"] = [tp["captions"][n] for n in kept]
                if new != v:
                    if new:
                        tp[k] = new
                    else:
                        tp.pop(k)
            else:
                y, h = fix(sid, k, v)
                if h:
                    hit = True
                    if y is None:
                        tp.pop(k)
                    else:
                        tp[k] = y
        if hit:
            out.append(str(sid))
    return out


def _place_picks(slug, root, rv, plan, picks):
    """the real-moment rows -> studio.rushes place, on THESE shots only (a full re-place could re-cut other shots): written to
    review/cards.picks.json; once place has cut them they are merged into pool/picks.json (the project's picks file,
    pool/picks.before_cards.json once) so a later `rushes place <slug> pool/picks.json` keeps them - a pick place could not cut
    never goes there (it made every later full re-place fail). Before the cut: a shot an earlier run made a device / a card gets
    its own template and overlays back, and every OTHER shot that plays a file place deletes (media/shot_<id>.* of these shots - an
    older fill's borrower) gets its own copy; these shots' files are kept aside while place runs and put back if it fails (place
    waits for all of its cuts before it stops; their sources.json entries still name them). A fetch of this project running, or a
    project place would not find from here: nothing is cut - the command to run after. -> ({shot: "video" | "image"}, [waiting])"""
    from studio import srcjson as SJ
    from studio import rushes as RU
    sub = os.path.join(rv, "cards.picks.json")
    can, why = _can_place(slug, root)
    if not can:                                        # (a fetch started since cards() looked)
        return {}, _wait_picks(slug, root, rv, picks, why)
    _write_json(sub, {str(i): p for i, p in sorted(picks.items())})
    cmd = f"python -m studio.rushes place {slug} {os.path.relpath(sub)}"
    pp = os.path.join(root, "plan.json")
    plan_raw = open(pp, "rb").read()
    by = {s["id"]: s for s in plan["shots"]}
    restored = []
    for i in picks:                                    # an earlier run made it a device / a card: its own graphics back
        s = by.get(i) or {}
        nf = s.pop("no_footage", None)
        if isinstance(nf, dict):
            s["template"] = nf.get("template")
            if s["template"] is None:
                s.pop("template")
            s["overlays"] = nf.get("overlays") or []
            restored.append(i)
        if s.pop("card", None) is not None and i not in restored:
            restored.append(i)                         # (an older text card: place makes it footage again)
    if restored:
        _write_json(pp, plan)
    reg = SJ.read(os.path.join(root, "sources.json"))
    ids = {str(i) for i in picks}
    moved = _give_own(root, reg, lambda f: any(os.path.basename(f).startswith(f"shot_{i}.") for i in ids), keep=ids)
    if moved:
        SJ.merge(os.path.join(root, "sources.json"), {k: reg[k] for k in moved})
        print(f"[cards] shot(s) {','.join(moved)} played a file of a shot place cuts again: each has its own copy now (same clip)")
    mine = lambda: [f for i in ids for f in glob.glob(os.path.join(root, "media", f"shot_{glob.escape(i)}.*")) if os.path.isfile(f)]
    keep, intact = tempfile.mkdtemp(prefix="cards_keep_", dir=rv), True
    try:
        for f in mine():                               # (these shots' files as they are: put back if the cut fails)
            shutil.copy2(f, os.path.join(keep, os.path.basename(f)))
        print(f"[cards] {len(picks)} real-film pick(s) -> studio.rushes place (only these shots: {','.join(map(str, sorted(picks)))})",
              flush=True)
        try:
            RU.place(slug, os.path.abspath(sub))
        except (Exception, SystemExit) as e:           # noqa: BLE001 - a failed cut must never leave a shot without its file
            bad = []                                   # (place has waited for every cut of its own: no ffmpeg still writes)
            from studio import fetch as F
            for f in mine():
                if not F._rm(f):                       # (held by another program: tried again for fetch.LOCK_WAIT_S)
                    bad.append(os.path.basename(f))
            for f in os.listdir(keep):
                try:
                    shutil.copy2(os.path.join(keep, f), os.path.join(root, "media", f))
                except OSError:
                    bad.append(f)
            if restored:                               # (the plan exactly as it was: its own bytes)
                with open(pp + f".{os.getpid()}.tmp", "wb") as fh:
                    fh.write(plan_raw)
                os.replace(pp + f".{os.getpid()}.tmp", pp)
            if bad:
                intact = False                         # never delete the originals a restore could not put back
                print(f"[cards] WARNING: could not put back {', '.join(sorted(set(bad)))} - the shots' own files are kept in {keep}: "
                      f"copy them into media/ by hand")
            print(f"[cards] studio.rushes place stopped ({type(e).__name__}: {str(e)[:160]}) - these shots keep what they had "
                  f"(pool/picks.json unchanged); when it is fixed: {cmd}")
            return {}, sorted(picks)
    finally:
        if intact:
            shutil.rmtree(keep, ignore_errors=True)
    reg = SJ.read(os.path.join(root, "sources.json"))
    out = {}
    for i, p in picks.items():
        e = reg.get(str(i)) or {}
        if e.get("pool_src") == p["film"] and (e.get("pick") or {}).get("film") == p["film"] and e.get("file"):
            out[i] = "image" if e.get("kind") == "image" else "video"
    if out:                                            # cut: now they are the project's picks (a full re-place keeps them)
        _picks_merge(root, add={i: picks[i] for i in out})
    return out, sorted(i for i in picks if i not in out)


if __name__ == "__main__":
    from studio import progress as _pg, netproxy as _np
    _np.web_guard()                            # RONA_WEB_VIA_PROXY: the redo's own web calls (photos) only through the proxies
    _pg.live_output()                          # lines at once, and an agent's "→" or emoji never crashes a cp1252 console (redo
    if len(sys.argv) < 3:                      # crashed AFTER rewriting plan.json, on every retry)
        sys.exit(__doc__)
    cmd, slug = sys.argv[1], sys.argv[2]
    ids = [int(x) for x in sys.argv[3].split(",") if x.strip()] if len(sys.argv) > 3 and re.fullmatch(r"[\d,\s]+", sys.argv[3]) else None
    if cmd not in ("sheets", "lines", "fill", "split", "merge", "redo", "agents", "hardmiss", "cards"):   # a typo used to run fill
        sys.exit(f"unknown command {cmd}: use sheets | lines | split | merge | redo | agents | fill | hardmiss | cards")
    if cmd == "hardmiss":
        hardmiss(slug, ids)
        sys.exit(0)
    if cmd == "cards":
        cards(slug, sys.argv[3] if len(sys.argv) > 3 and not ids else None)
        sys.exit(0)
    if cmd == "split":
        if split(slug, ids, int(sys.argv[sys.argv.index("--agents") + 1]) if "--agents" in sys.argv else None,
                 new_round=NEW_ROUND in sys.argv) is None:
            sys.exit(3)                            # the stop rule refused a 3rd full round (its line says why and how)
    elif cmd == "redo":
        if "--hard" in sys.argv and not ids:
            sys.exit("--hard needs the shot ids: python -m studio.review redo <slug> <id,id> --hard")
        if "--detach" in sys.argv:                 # a long redo as its own process (studio/detach.py): never a Claude background task
            _guard(slug, "start a redo (review redo)")
            _jr = _run_get(os.path.join("projects", slug))
            if _jr and _run_live(_jr):
                sys.exit(f"[review] redo: the redo of this video started {_hm(_jr.get('started'))} runs right now (pid {_jr.get('pid')}) "
                         f"- wait for it: python -m app.status check {slug}")
            from studio import detach as _dt
            _dt.relaunch(slug, "studio.review", sys.argv[1:], "redo")
            sys.exit(0)
        from studio import detach as _dt
        with _dt.ending("studio.review"):          # 2026-11-15 (bug mwfjey50): the --detach run ends right after it, whatever its
            redo(slug, ids, fetch="--plan-only" not in sys.argv, hard="--hard" in sys.argv)   # teardown does; a console redo as before
    elif cmd == "agents":
        sys.exit(0 if agents(slug) is not None else 1)
    elif cmd == "fill" and not ids:
        sys.exit("fill needs the shot ids: python -m studio.review fill <slug> <id,id>")
    else:
        {"sheets": sheets, "lines": lines, "fill": fill, "merge": merge}[cmd](slug, ids)
