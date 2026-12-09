# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Autopilot thumbnail check: each upload's thumbnail scored against the niche winners' thumbnails, by the member's OWN Claude
(no paid API): text amount, a face / character, contrast, colours, one clear subject -> a score 0-10, a one-line verdict and one fix,
shown in the why-list of every upload (studio/autopilot.py why()).

Two layers:
  measured (always, no Claude): brightness, contrast (luminance spread), colourfulness, the 3 main colours and, when OpenCV is installed,
           a face - from the pixels of the 320x180 thumbnail; the winners' medians are the yardstick.
  Claude   one contact sheet per batch (row 1 = the niche winners W1.., then the member's uploads M1..) -> Claude LOOKS at it and answers
           one JSON block. Auto mode = headless `claude -p --model sonnet --tools Read` in a temp folder outside the studio that holds
           a copy of the batch's sheet (the same login the Script Reaper's auto mode uses; it can read that one image, nothing else
           runs; 2026-11-15: run in the batch folder - inside the studio - it loaded the studio's whole CLAUDE.md, ~10k tokens, with
           every check). Not logged in = the batch waits for a Claude tab:
           "check my thumbnails" -> `python -m studio.apthumbs next` (prints the prompt + the sheet to LOOK at) -> write the answer ->
           `python -m studio.apthumbs save <batch id> <answer.md>`.

  python -m studio.apthumbs status | next | save <batch id> <answer.md> | run <batch id>

Thumbnails come from i.ytimg.com (YouTube's picture server, not a page): fetched once per video (re-read after 30 days), ~1 s apart,
inside the shared YouTube lock, cached in library/autopilot/thumbs/. One batch at a time, at most one automatic batch a day.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, statistics, subprocess, sys, tempfile, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _dir():
    from studio import autopilot as AP                 # follows AP.D (RONA_AUTOPILOT_DIR in tests)
    return os.path.join(AP.D, "thumbs")


def P(*a):
    return os.path.join(_dir(), *a)


MAX_UP, MAX_WIN = 12, 6               # thumbnails per batch: the member's uploads, the niche winners
REFETCH = 30 * 86400                  # a thumbnail is re-read after 30 days (members change thumbnails)
AUTO_EVERY = 20 * 3600                # at most one automatic batch a day
CLAUDE_TIMEOUT = 600
_RUN = {"t": None}


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def _w(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + f".{os.getpid()}.{threading.get_ident()}.tmp"
    json.dump(o, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def results():
    """{"videos": {vid: {measured..., claude...}}, "winners": {...}, "last_batch": t}"""
    return _j(P("results.json"), {}) or {}


def _save_results(r):
    _w(P("results.json"), r)


# ------------------------------------------------------------------ fetch + measure
TW, TH = 400, 225                     # a tile on the sheet (big enough to read the words on a thumbnail)


def fetch(vid):
    """the thumbnail (hqdefault 480x360, its black bars cropped -> 480x270; cached) -> path or None (a private / removed video has none)"""
    if not re.fullmatch(r"[\w-]{11}", vid or ""):
        return None
    p = P("img", vid + ".jpg")
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < REFETCH:
        return p
    from studio import nichefinder as NF
    try:
        NF._check_block()
        with NF._lock(), NF._route("a thumbnail") as alt:    # (around a first proxy lane that rests after a bot check - issue #14)
            time.sleep(1.0)
            u = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            ls, kw = NF._lane_kw(u) if alt is not None else (None, {})
            r = (ls or NF._session()).get(u, timeout=20, **kw)
    except NF.YtBlocked:
        raise
    except Exception:
        return p if os.path.exists(p) else None
    if not r.ok or len(r.content) < 1500:            # 404 / YouTube's grey "no thumbnail" placeholder
        return p if os.path.exists(p) else None
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        w, h = im.size
        if abs(w / h - 4 / 3) < .05:                     # hqdefault = the 16:9 picture letterboxed into 4:3: keep the picture
            ch = round(w * 9 / 16)
            im = im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch))
        im.save(p, quality=92)
    except Exception:
        open(p, "wb").write(r.content)
    return p


def measure(path, face_check=True):
    """the pixels: brightness 0-255, contrast (luminance std), colourfulness (Hasler-Suesstrunk), 3 main colours, face (None = no OpenCV,
    or face_check=False). path may also be a PIL picture (studio/thumbnail.py scores video frames with the same numbers)"""
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        return None
    try:
        im = (path if hasattr(path, "convert") else Image.open(path)).convert("RGB").resize((320, 180))
    except Exception:
        return None
    a = np.asarray(im).astype("float32")
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    lum = .299 * R + .587 * G + .114 * B
    rg, yb = R - G, .5 * (R + G) - B
    colourful = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + .3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    q = im.quantize(colors=3, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:9]
    counts = sorted(q.getcolors() or [], reverse=True)
    main = ["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for _, i in counts[:3]]
    face = None
    if face_check:
        try:
            import cv2
            from studio import cvsafe
            # (bug, 2026-11-12: OpenCV loads its face model EMPTY from a tool folder with non-English letters - OneDrive\<Arabic
            # name> - and the '!empty()' error left face unknown.) cvsafe: a plain-letter copy, else None = face stays unknown
            casc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
            if casc is not None:
                face = bool(len(casc.detectMultiScale(lum.astype("uint8"), 1.1, 5, minSize=(24, 24))))
        except Exception:
            pass
    return {"brightness": round(float(lum.mean()), 1), "contrast": round(float(lum.std()), 1), "colourful": round(colourful, 1),
            "colours": main, "face": face}


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def winner_stats(measured):
    ms = [m for m in measured if m]
    if not ms:
        return None
    fc = [m["face"] for m in ms if m.get("face") is not None]
    return {"n": len(ms), "contrast": _med([m["contrast"] for m in ms]), "colourful": _med([m["colourful"] for m in ms]),
            "brightness": _med([m["brightness"] for m in ms]), "faces": (sum(fc), len(fc)) if fc else None}


# ------------------------------------------------------------------ batches (one contact sheet, one Claude answer)
PROMPT = """You are a YouTube thumbnail expert judging a member's thumbnails against what wins in their niche.
{look}
The sheet's FIRST ROW(S) are {nw} thumbnails of the niche's winning videos (labels W1..W{nw}); after them come the member's {nu} uploads
(labels M1..M{nu}). Titles (for context only - judge the PICTURES):
{titles}

For each member thumbnail judge, compared with the winners:
- text: how many words are written on the thumbnail (0 = none)
- face: "face" (a real human face), "character" (a drawn / 3D character or animal face), or "none"
- contrast: 1-5 (5 = the subject pops off the background like the winners')
- colours: 2-4 words (the main colours) and whether they stand out in the feed
- subject: 1-5 (5 = ONE clear subject you understand in a second at phone size; 1 = cluttered / nothing in focus)
- score: 0-10 = how well it would compete in the feed NEXT TO these winners
- verdict: one short sentence (what makes it weaker or stronger than the winners)
- fix: one concrete change for the next thumbnail (never "make it better")
Also describe the winners' shared pattern once.

Answer with ONE ```json block and nothing else, exactly this shape:
```json
{{"winners": {{"text": "...", "faces": "...", "contrast": "...", "colours": "...", "subject": "..."}},
 "uploads": [{{"n": "M1", "text": 0, "face": "none", "contrast": 3, "colours": "...", "subject": 3, "score": 5, "verdict": "...", "fix": "..."}}]}}
```
Be honest and specific; a thumbnail that matches the winners' pattern scores 7+, a weak one 0-4."""


def batches():
    out = []
    for f in sorted(os.listdir(P())) if os.path.isdir(P()) else []:
        if f.startswith("b") and f.endswith(".json"):
            b = _j(P(f))
            if b and b.get("id"):
                out.append(b)
    return sorted(out, key=lambda b: b.get("created", 0))


def _put(b):
    b["updated"] = time.time()
    _w(P(b["id"] + ".json"), b)
    return b


def get(bid):
    return _j(P(os.path.basename(bid) + ".json"))


def pending():
    return next((b for b in batches() if b.get("status") in ("waiting", "running")), None)


def sheet(winners, uploads, out):
    """winners first (W1..), then the uploads (M1..), 4 per row, labelled -> out (jpg)"""
    from PIL import Image, ImageDraw
    tiles = [(f"W{i + 1}", p) for i, p in enumerate(winners)]
    pad = (-len(tiles)) % 4                              # the member's uploads start on a new row
    tiles += [(None, None)] * pad + [(f"M{i + 1}", p) for i, p in enumerate(uploads)]
    cols, rows = 4, (len(tiles) + 3) // 4
    sh = Image.new("RGB", (cols * (TW + 4), rows * (TH + 28)), (10, 10, 14))
    d = ImageDraw.Draw(sh)
    for i, (lab, p) in enumerate(tiles):
        if not lab:
            continue
        x, y = (i % cols) * (TW + 4) + 2, (i // cols) * (TH + 28) + 2
        try:
            sh.paste(Image.open(p).convert("RGB").resize((TW, TH)), (x, y + 24))
        except Exception:
            continue
        d.rectangle([x, y, x + 60, y + 22], fill=(255, 210, 63) if lab[0] == "W" else (58, 215, 255))
        d.text((x + 8, y + 5), lab, fill=(0, 0, 0))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out, quality=88)
    return out


def new_batch(uploads, winners, force=False):
    """uploads / winners = [{"id", "title"}]: fetch + measure every thumbnail, write the sheet + the prompt -> the batch (status waiting)
    None when nothing needs a check (every upload already scored against these winners) or no thumbnail could be read"""
    res = results()
    vids = res.setdefault("videos", {})
    wins = []
    for w in winners[:MAX_WIN * 2]:
        p = fetch(w["id"])
        if p:
            wins.append((w, p))
        if len(wins) >= MAX_WIN:
            break
    if len(wins) < 2:
        return None
    wkey = sorted(w["id"] for w, _ in wins)
    todo = []
    for u in uploads:
        rec = vids.get(u["id"]) or {}
        if not force and (rec.get("claude") and rec.get("vs") == wkey):
            continue
        p = fetch(u["id"])
        if not p:
            continue
        rec.update(measured=measure(p), title=u.get("title"))
        vids[u["id"]] = rec
        todo.append((u, p))
        if len(todo) >= MAX_UP:
            break
    res["winners"] = dict(res.get("winners") or {}, ids=wkey, measured=winner_stats([measure(p) for _, p in wins]),
                          titles=[w.get("title") for w, _ in wins])
    _save_results(res)
    if not todo:
        return None
    bid = "b" + time.strftime("%Y%m%d-%H%M%S")
    folder = P(bid)
    os.makedirs(folder, exist_ok=True)
    sheet([p for _, p in wins], [p for _, p in todo], os.path.join(folder, "sheet.jpg"))
    titles = "\n".join([f"W{i + 1}: {w.get('title') or ''}" for i, (w, _) in enumerate(wins)] +
                       [f"M{i + 1}: {u.get('title') or ''}" for i, (u, _) in enumerate(todo)])
    b = {"id": bid, "status": "waiting", "created": time.time(), "uploads": [u["id"] for u, _ in todo], "winners": wkey,
         "sheet": os.path.join(folder, "sheet.jpg"), "titles": titles}
    open(os.path.join(folder, "prompt.md"), "w", encoding="utf-8").write(
        PROMPT.format(look=f"LOOK at the image {b['sheet']} (Read it).", nw=len(wins), nu=len(todo), titles=titles))
    return _put(b)


def claude_cmd():
    """the claude command of this PC (Windows: claude.cmd / claude.exe found on PATH) or None"""
    return shutil.which("claude")


def run(bid):
    """headless Claude reads the sheet (Read tool only, in a temp folder with a copy of it - outside the studio) and answers -> save()"""
    b = get(bid)
    if not b:
        raise SystemExit(f"no thumbnail batch {bid}")
    exe = claude_cmd()
    if not exe:
        raise SystemExit("Claude Code is not installed on this PC - say \"check my thumbnails\" in a Claude tab instead")
    b["status"] = "running"; _put(b)
    folder = os.path.dirname(b["sheet"])
    prompt = PROMPT.format(look="LOOK at the image file sheet.jpg in the current folder (use the Read tool on it first).",
                           nw=len(b["winners"]), nu=len(b["uploads"]), titles=b.get("titles", ""))
    # 2026-11-15: claude -p loads every CLAUDE.md from its cwd upwards - in the batch folder (library/autopilot/thumbs/<batch>, inside
    # the studio) that was the studio's whole CLAUDE.md, ~10k tokens, with every check. It runs in a temp folder now, as
    # studio/headless.py does, with a copy of the sheet next to it (headless Claude reads files under its cwd only)
    tmp = tempfile.mkdtemp(prefix="rona_apthumbs_")
    try:
        shutil.copy(b["sheet"], os.path.join(tmp, "sheet.jpg"))
        env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}   # the member's own
        p = subprocess.run([exe, "-p", "--model", "sonnet", "--tools", "Read", "--allowedTools", "Read", "--no-session-persistence"],   # Claude
                           input=prompt, capture_output=True, text=True, timeout=CLAUDE_TIMEOUT, cwd=tmp, encoding="utf-8",          # login,
                           env=env, creationflags=0x08000000 if os.name == "nt" else 0)                                          # never a paid key
        if p.returncode != 0 or not p.stdout.strip():
            raise RuntimeError(((p.stderr or p.stdout) or f"claude stopped (exit {p.returncode})").strip()[:300])
        ans = os.path.join(folder, "answer.md")
        open(ans, "w", encoding="utf-8").write(p.stdout)
        return save(bid, ans)
    except (Exception, SystemExit) as e:
        b = get(bid) or b
        b.update(status="error", error=str(e)[:300]); _put(b)
        raise RuntimeError(f"the thumbnail check failed: {str(e)[:300]}") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _answer(text):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
    if not m:                                           # e.g. "the read of sheet.jpg was denied" (claude exits 0 on that)
        raise SystemExit("no JSON block in the answer (" + " ".join(text.split())[:120] + ") - write the ```json block the prompt asks for")
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        raise SystemExit(f"the answer's JSON does not parse ({e}) - fix it and save again")


def _clamp(v, lo, hi):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return None


def save(bid, answer_path):
    """Claude's answer (a ```json block) -> results.json per upload; the batch is done"""
    b = get(bid)
    if not b:
        raise SystemExit(f"no thumbnail batch {bid}")
    d = _answer(open(answer_path, encoding="utf-8").read())
    ups = d.get("uploads") if isinstance(d, dict) else None
    if not isinstance(ups, list) or not ups:
        raise SystemExit("the answer has no \"uploads\" list")
    res = results()
    vids = res.setdefault("videos", {})
    n = 0
    for u in ups:
        m = re.fullmatch(r"M(\d+)", str(u.get("n", "")).strip().upper())
        if not m or not 1 <= int(m.group(1)) <= len(b["uploads"]):
            continue
        vid = b["uploads"][int(m.group(1)) - 1]
        face = str(u.get("face") or "").lower()
        rec = vids.setdefault(vid, {})
        rec["claude"] = {"score": _clamp(u.get("score"), 0, 10), "text": _clamp(u.get("text"), 0, 40), "contrast": _clamp(u.get("contrast"), 1, 5),
                         "subject": _clamp(u.get("subject"), 1, 5), "face": face if face in ("face", "character", "none") else None,
                         "colours": str(u.get("colours") or "")[:80], "verdict": str(u.get("verdict") or "")[:220], "fix": str(u.get("fix") or "")[:220]}
        rec.update(vs=b["winners"], at=time.time(), batch=bid)
        n += 1
    if not n:
        raise SystemExit("none of the answer's uploads matched M1..M%d" % len(b["uploads"]))
    if isinstance(d.get("winners"), dict):
        res.setdefault("winners", {})["claude"] = {k: str(v)[:160] for k, v in d["winners"].items()}
    res["last_batch"] = time.time()
    _save_results(res)
    b.update(status="done", scored=n); b.pop("error", None); _put(b)
    return n


def next_batch():
    """for a Claude tab: the oldest waiting batch -> running, its prompt path (the sheet to LOOK at is named in it)"""
    b = next((x for x in batches() if x.get("status") == "waiting"), None)
    if not b:
        return None
    b["status"] = "running"; b["by"] = "console"; _put(b)
    return b


# ------------------------------------------------------------------ the loop's part + the why-list item
def maybe(uploads, winners, auto, force=False, bg=True):
    """Autopilot's tick: one automatic batch a day (or now when forced) for uploads not yet scored against these winners.
    auto = headless Claude is available; else the batch waits for "check my thumbnails". -> a plain status line"""
    if _RUN["t"] is not None and _RUN["t"].is_alive():
        return "thumbnail check running"
    b = pending()
    if b:
        if b["status"] == "running" and time.time() - b.get("updated", 0) > CLAUDE_TIMEOUT + 300:
            b["status"] = "waiting"; _put(b)              # a run cut off by a restart: back in the queue
        if b["status"] == "waiting" and auto:
            return _start(b["id"], bg)
        return "thumbnails wait for a Claude tab: say \"check my thumbnails\"" if b["status"] == "waiting" else "thumbnail check running"
    if not force and time.time() - (results().get("last_batch") or 0) < AUTO_EVERY:
        return None
    if not uploads or len(winners) < 2:
        return None

    def go():
        nb = new_batch(uploads, winners, force=force)
        if nb and auto:
            run(nb["id"])
    if bg:
        _RUN["t"] = threading.Thread(target=lambda: _safe(go), daemon=True, name="autopilot-thumbs")
        _RUN["t"].start()
        return "thumbnail check started"
    go()
    return "thumbnail check done"


def _safe(f):
    try:
        f()
    except BaseException as e:
        res = results(); res["error"] = str(e)[:300]; res["error_at"] = time.time(); _save_results(res)


def _start(bid, bg):
    if not bg:
        run(bid); return "thumbnail check done"
    _RUN["t"] = threading.Thread(target=lambda: _safe(lambda: run(bid)), daemon=True, name="autopilot-thumbs")
    _RUN["t"].start()
    return "thumbnail check started"


def busy():
    return _RUN["t"] is not None and _RUN["t"].is_alive()


def why_item(vid, planned=None, short=False):
    """the why-list's thumbnail line for one upload"""
    if short:
        return {"k": "thumbnail", "good": None, "text": "a Short: the Shorts feed plays the video itself - its thumbnail is barely seen, not scored"}
    res = results()
    rec = (res.get("videos") or {}).get(vid) or {}
    w = res.get("winners") or {}
    c, m, wm = rec.get("claude"), rec.get("measured"), w.get("measured")
    pre = f"planned: {planned}. " if planned else ""
    if c and c.get("score") is not None:
        bits = [f"{c['score']:g}/10 next to the niche winners"]
        if c.get("text") is not None:
            bits.append(f"{int(c['text'])} words of text")
        if c.get("face"):
            bits.append({"face": "a face", "character": "a character", "none": "no face"}[c["face"]])
        if c.get("contrast") is not None:
            bits.append(f"contrast {c['contrast']:g}/5")
        if c.get("subject") is not None:
            bits.append(f"subject {c['subject']:g}/5")
        txt = pre + ", ".join(bits) + (f" - {c['verdict']}" if c.get("verdict") else "") + (f" Fix: {c['fix']}" if c.get("fix") else "")
        return {"k": "thumbnail", "good": True if c["score"] >= 7 else False if c["score"] <= 4 else None, "text": txt}
    if m and wm:
        bits, bad, good = [], 0, 0
        if wm.get("contrast"):
            r = m["contrast"] / wm["contrast"]
            bits.append(f"contrast {m['contrast']:.0f} vs the winners' {wm['contrast']:.0f}"); bad += r < .7; good += r >= 1
        if wm.get("colourful"):
            r = m["colourful"] / wm["colourful"]
            bits.append(f"colour {m['colourful']:.0f} vs {wm['colourful']:.0f}"); bad += r < .6; good += r >= 1
        if m.get("face") is not None and wm.get("faces"):
            k, n = wm["faces"]
            bits.append(f"{'a face' if m['face'] else 'no face'} ({k} of {n} winners show one)"); bad += (not m["face"]) and k * 2 > n
        return {"k": "thumbnail", "good": False if bad >= 2 else True if good >= 2 and not bad else None,
                "text": pre + "measured: " + "; ".join(bits) + " - Claude's check (text, subject, score) comes with the next thumbnail check"}
    return {"k": "thumbnail", "good": None, "text": pre + "not checked yet - the thumbnail check runs once a day (Check thumbnails now on the page)"}


def status():
    b = pending()
    res = results()
    n = sum(1 for v in (res.get("videos") or {}).values() if v.get("claude"))
    return {"scored": n, "last": res.get("last_batch"), "pending": {k: b.get(k) for k in ("id", "status", "created", "by")} if b else None,
            "error": res.get("error") if (res.get("error_at") or 0) > (res.get("last_batch") or 0) else None, "running": busy()}


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    if a[0] == "status":
        print(json.dumps(status(), indent=1))
    elif a[0] == "next":
        b = next_batch()
        if not b:
            print("no waiting thumbnail checks"); return
        print(f"batch {b['id']}: LOOK at {b['sheet']}\nprompt: {os.path.join(os.path.dirname(b['sheet']), 'prompt.md')}\n"
              f"write the answer to {os.path.join(os.path.dirname(b['sheet']), 'answer.md')} then: python -m studio.apthumbs save {b['id']} "
              f"{os.path.join(os.path.dirname(b['sheet']), 'answer.md')}")
    elif a[0] == "save" and len(a) > 2:
        try:
            print(f"{save(a[1], a[2])} thumbnails scored")
        except SystemExit as e:
            print(e)
    elif a[0] == "run" and len(a) > 1:
        print(f"{run(a[1])} thumbnails scored")
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
