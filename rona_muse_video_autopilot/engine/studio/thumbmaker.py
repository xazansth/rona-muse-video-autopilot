# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Rona Studio's own thumbnails: up to 10 finished thumbnails made ON THIS PC from the video's own data - no AI site, no account, free.

A member's idea (Skool, 2026-11-07, "Thumbnails made by Rona Studio hit different"): the editor already holds the FULL data of the video -
every word and when it is said, every picture it shows and which line it belongs to, the details the edit points at (zoom / ring
devices), the hook and the title promise - so its thumbnails promise exactly what the video delivers (no clickbait mismatch).

  python -m studio.thumbnail make <slug> [--words "WORDS A|WORDS B"] [--big "39 IMAGES" | --no-big] [--n 10] [--only 3,7]
                                  [--hero <id>] [--tiles <id>,<id>,...] [--layout <name>] [--detail x,y[,r] | --no-detail] [--fresh]
      -> projects/<slug>/out/thumbnail/reaper/: NN_<layout>.jpg (1920x1080, under 2 MB), sheet.jpg (all of them, numbered - LOOK at it),
         feed.jpg (each one at YouTube's sizes: home 360x202, up next 168x94 - the words must still read there), pool.jpg (the best
         pictures with their ids, to pick --hero / --tiles from), spec.json (what each one is made of) and assets/ (the 4 best pictures
         at full size - for an AI version on Arena they can be attached to the prompt). --only N re-makes just those thumbnails in
         seconds (the pictures are measured once: pool.json) with the changes given; --hero / --tiles take the ids pool.jpg shows
         (s<shot id>, or f<seconds> for a frame of the finished video); --detail = the circle's spot in pixels of the hero picture
         cover-fitted to 1920x1080 (r = its radius, default 70); --layout gives an --only thumbnail another look; --fresh measures every
         picture again. Looks: split_grid, polaroids, film_strip, phone_gallery, mosaic_wall, fanned_cards, cinematic, magazine, neon,
         zoom_reveal.
  python -m studio.thumbnail use <slug> <N>
      -> thumbnail N copied to out/thumbnail/reaper_<N>.jpg: it shows under Your thumbnails on the page and joins the feed check.

How it picks (no image model makes anything): the plan's shots and their own media - the raw pictures, never a rendered frame with
captions; web-page screenshots are left out. A video with no plan media (stickman, 3D, podcast clips) uses the sharpest frames of the
finished video (thumbnail.candidates). Each picture: sharpness, contrast, colour, brightness, text on it (pages and title cards lose),
faces / the game's named characters, how well its line, description and search words match the thumbnail words and the script's
THUMBNAIL idea; near-duplicates (the same trailer moment, the same picture) count once. The best ~40 then get SigLIP's check (the
footage gate's model): a gun pointed at someone, a gunfight, blood or a body never goes on a thumbnail (YouTube limits ads on those -
the GTA 6 check7 rule); no picture model on this PC = a NOTE, LOOK yourself. The detail circle: a zoom / ring device of the edit
(gh_zoom, gta_countdown_ring - its exact spot), else the small part of a hero picture where SigLIP clearly finds the thing its line
names or the script's "circle:" detail - never a made-up spot; none found = no circle (the zoom look shows a second picture instead).
Words: the script's THUMBNAIL line / the Autopilot kit (thumbnail.make_prompt): a number phrase (14 DAYS, TOP 10, 39 IMAGES) goes big
on every one and the two wordings take turns; no number = the wording itself goes big. The video's own language. Fonts: library/fonts
(a font that lacks a letter of the words is swapped for one that has it). Pillow + FFmpeg (+ SigLIP when it is installed) only."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import functools, hashlib, io, json, math, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
FONTS = os.path.join(ROOT, "library", "fonts")
GTA_PACK = os.path.join(ROOT, "library", "gta6", "pack", "shots.json")
W, H = 1920, 1080
SUB = "reaper"
POOL_V = 1
LAYOUTS = ["split_grid", "polaroids", "film_strip", "phone_gallery", "mosaic_wall", "fanned_cards", "cinematic", "magazine", "neon",
           "zoom_reveal"]
LAYOUT_NAMES = {"split_grid": "main picture + grid", "polaroids": "polaroids", "film_strip": "film strip", "phone_gallery": "phone gallery",
                "mosaic_wall": "mosaic wall", "fanned_cards": "fanned cards", "cinematic": "cinematic", "magazine": "magazine cover",
                "neon": "neon", "zoom_reveal": "zoom on the detail"}
YELLOW, RED, WHITE, BLACK = (255, 212, 0), (232, 32, 42), (255, 255, 255), (0, 0, 0)
UNSAFE = ["a person pointing a gun at someone", "a gunfight with people shooting", "a dead body", "blood and gore"]
UNSAFE_P = 0.10                     # SigLIP sigmoid over these = never on a thumbnail (check7 calls 0.08 a hint, 0.2 graphic)
GUN_P = 0.5                         # SigLIP softmax "holding a gun" among other things held / everyday scenes (measured on the GTA 6
                                    # pack: guns 0.58-0.99, a woman at a fence 0.14 - a barbell 0.92 is the known miss; UNSAFE alone
                                    # misses a gun held low, the shot's own words catch those)
# the shot's own words (the pack's description, must_show, the search) name a weapon / blood / a body: never on a thumbnail (YouTube
# limits ads on those; a member's rule: "no guns - so no limited-ads risk")
UNSAFE_WORDS = re.compile(r"\b(guns?|gunfight|gunfire|gunpoint|pistols?|rifles?|shotguns?|smg|submachine|weapons?|firearms?|aim(s|ed|ing)?"
                          r"|shoot\w*|shot (at|dead)|firefight|blood\w*|bod(y|ies)|corpses?|dead|kill\w*|murder\w*|knife|knives|stab\w*"
                          r"|combat|hostages?|gore)\b", re.I)
PERSON = ["a close-up of a person's face", "a woman", "a man", "two people together", "a group of people"]
NOT_PERSON = ["an empty car interior", "a fence", "a road sign", "an empty street with cars", "a tall building", "a game menu or map screen",
              "a logo", "a landscape with no people", "a boat on the water", "a vehicle"]
GUN_SET = ["a person holding a gun", "a person holding a phone", "a person holding a drink", "a person with empty hands",
           "a person lifting weights", "a person driving a car", "a car", "a street", "a building", "a room", "a landscape"]
POOL_MAX = 40                       # pictures that get the SigLIP checks (the rest only the pixel numbers)
FRAMES_N = 16                       # a video without plan media: its best frames
FULL_MAX = 2560                     # full pictures are read at most this wide (a 4K screenshot is plenty at 2560 for a 1920 thumbnail)
SIDEBAR_W, HOME_W = 168, 360        # YouTube's up-next and home feed widths
MIN_BIG_PX, MIN_LINE_PX = 11, 9     # the big words >= 11 px tall at up-next size, the smaller line >= 9 px at home size
_PRIO_FONTS = ["Anton-Regular.ttf", "Montserrat-Black.ttf", "Poppins-Black.ttf", "ArchivoBlack-Regular.ttf", "Oswald-Bold.ttf", "Inter.ttf",
               "OpenSans.ttf"]
_GAME = re.compile(r"\b(gta|grand theft auto|vice city|leonida|rockstar games|gameplay)\b", re.I)
_NUM_UNIT_STOP = set("in on at of to the a an and or for by with from is are was vs".split())
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
_LOCK = threading.Lock()


class MakeError(Exception):
    """a plain-words reason (shown as it is)"""


def _th():
    from studio import thumbnail as TH
    return TH


def folder(slug):
    return os.path.join(PROJ, slug, "out", "thumbnail", SUB)


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _replace(tmp, out):
    for _ in range(20):                                 # Windows: the page / a viewer reading the old file blocks the rename briefly
        try:
            os.replace(tmp, out)
            return out
        except PermissionError:
            time.sleep(0.1)
    try:
        os.remove(tmp)
    except OSError:
        pass
    raise MakeError(f"{os.path.basename(out)} is open in another program - close it and run this again.")


def _w(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return _replace(tmp, p)


def _save_img(im, out, quality=88):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = f"{out}.{os.getpid()}.{threading.get_ident()}.tmp.jpg"
    im.convert("RGB").save(tmp, quality=quality)
    return _replace(tmp, out)


# ------------------------------------------------------------------------------------------------ the words
def _clean(s):
    TH = _th()
    return TH.caps(TH._words(s).strip(" .,;:!-–—"))


def _cap_words(s, n=4, chars=26):
    out = []
    for w in s.split():
        if len(out) >= n or (out and len(" ".join(out + [w])) > chars):
            break
        out.append(w)
    while len(out) > 1 and out[-1].lower() in _NUM_UNIT_STOP:
        out.pop()
    return " ".join(out)


def number_phrase(text):
    """the first number phrase that can go big: "14 DAYS", "TOP 10", "2 WEEKS", "39 IMAGES", "$300 MILLION", "50% OFF" - never a
    name's number ("GTA 6", "iPhone 17", "Windows 11": the word before has a capital and is no small word) or a bare small number"""
    TH = _th()
    s = TH._words(text)
    m = re.search(r"(?i)\btop\s+\d{1,3}\b", s)
    if m:
        return m.group(0).upper()
    for m in re.finditer(r"(?<![\w$€£.,])([$€£]?\d[\d.,]*(?:\s?%|[kKmMbB]\b)?)(?:\s+([^\W\d_][\w'’-]*))?", s):
        num, unit = m.group(1).strip(), m.group(2) or ""
        before = s[:m.start()].split()
        prev = before[-1].strip(".,:;!?'\"") if before else ""
        if prev and re.search(r"[A-Z]", prev) and prev.lower() not in TH._STOP and prev.lower() not in ("top", "only", "every", "all", "over",
                                                                                                        "under", "just", "these", "those"):
            continue                                    # "GTA 6", "iPhone 17": the number belongs to the name
        if unit.lower() in _NUM_UNIT_STOP:
            unit = ""
        digits = re.sub(r"\D", "", num)
        if not unit and not re.search(r"[%$€£kKmMbB]", num) and (len(digits) < 3 or re.fullmatch(r"1[5-9]\d\d|20\d\d", digits)):
            continue                                    # a bare 6, a bare year: no thumbnail number; 300, 50%, $1M are
        return (num + (" " + unit if unit else "")).upper()
    return None


def derive_words(slug, big=None, words=None, no_big=False):
    """-> (big | None, [wording A, wording B], notes). big = a number phrase from the script's THUMBNAIL words, else from the video title;
    the wordings = the THUMBNAIL title / hook (the hook split at a comma) - Claude's --big / --words win."""
    TH = _th()
    notes = []
    k = TH.make_prompt(slug)
    title, hook = _clean(k.get("title") or ""), _clean(k.get("hook") or "")
    vt = (k.get("source") or {}).get("title") or ""
    ws = [_clean(w) for w in str(words).split("|") if _clean(w)][:2] if words else []
    if big is not None:
        bg = _clean(big) or None
    elif no_big:
        bg = None
    else:
        bg = number_phrase(title) or number_phrase(vt)
        if bg and number_phrase(title) and title != bg and len(title.split()) <= 3:
            bg = title                                  # "14 DAYS LEFT": the whole kit title goes big
    if not ws:
        parts = []
        if title and title != bg and not (bg and bg in title and len(title.split()) <= len(bg.split()) + 1):
            parts.append(_cap_words(title, 5, 30))
        for p in re.split(r"\s*[,;:|/–—]\s*|\s+-\s+", hook):
            if p.strip():
                parts.append(_cap_words(p.strip()))
        if not parts and vt:
            parts.append(_cap_words(_clean(TH.short_title(vt)), 5, 30))
        ws = [p for p in parts if p][:2]
        if k.get("derived"):
            notes.append("this video has no THUMBNAIL line in its script / kit: the words come from its title (a guess) - give better "
                         "ones with --words \"A|B\"")
    ws = [_cap_words(w, 5, 30) for w in ws if w]
    if not ws:
        ws = [bg or _cap_words(_clean(TH.short_title(vt)) or "WATCH THIS", 5, 30)]
    if len(ws) == 1:
        ws.append(ws[0])
    return bg, ws[:2], notes


# ------------------------------------------------------------------------------------------------ the pictures (pool)
def _probe_dur(p):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nk=1:nw=1", p],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip() or 0)
    except (ValueError, OSError, subprocess.SubprocessError):
        return 0.0


def _frame(video, t, w=960, h=540):
    from PIL import Image
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", video, "-frames:v", "1", "-vf",
                        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, timeout=120)
    if r.returncode or not r.stdout:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")


@functools.lru_cache(maxsize=1)
def _pack():
    return (_j(GTA_PACK, {}) or {}).get("videos") or {}


def _pack_moment(ref):
    """'trailer2:96.13' -> the official pack moment it came from (description, who, violence, text) or {}"""
    try:
        v, t = str(ref).split(":", 1)
        t = float(t)
    except (ValueError, AttributeError):
        return {}
    for s in (_pack().get(v) or {}).get("shots") or []:
        if s.get("a", 0) <= t < s.get("b", 0):
            return dict(s, video=v)
    return {}


def _shot_text(words, a, b):
    return " ".join(w.get("w", "") for w in words if a - 0.05 <= float(w.get("s", -1)) < b)


def _devices(shot):
    """the spots the edit itself points at on this shot (frame pixels of the 1920x1080 shot): gh_zoom (x, y, r / zoom), ring callouts"""
    out = []
    for d in [shot.get("template")] + list(shot.get("overlays") or []):
        if not isinstance(d, dict):
            continue
        typ = str(d.get("type") or "")
        try:
            if typ.endswith("zoom") and d.get("x") is not None and d.get("y") is not None:
                z = max(1.0, float(d.get("zoom") or 2.4))
                out.append({"x": float(d["x"]), "y": float(d["y"]), "r": max(40.0, float(d.get("r") or 110) / z * 1.2),
                            "label": str(d.get("label") or ""), "how": typ})
            elif typ.endswith("ring") and d.get("rings"):
                rg = d["rings"][0]
                out.append({"x": float(rg[0]), "y": float(rg[1]), "r": max(40.0, float(rg[2] if len(rg) > 2 else 90)),
                            "label": str(rg[3]) if len(rg) > 3 else "", "how": typ})
            elif re.search(r"ring|circle|zoom", typ) and all(isinstance(d.get(k), (int, float)) for k in ("x", "y")):
                out.append({"x": float(d["x"]), "y": float(d["y"]), "r": max(40.0, float(d.get("r") or 90)),
                            "label": str(d.get("label") or ""), "how": typ})
        except (TypeError, ValueError, IndexError):
            continue
    return out


def _frame_to_src(det, sw, sh):
    """a spot in frame pixels (the picture cover-fitted to 1920x1080) -> the normalised spot on the source picture {x, y, r}"""
    s0 = max(W / sw, H / sh)
    ox, oy = (sw * s0 - W) / 2, (sh * s0 - H) / 2
    return {"x": (det["x"] + ox) / s0 / sw, "y": (det["y"] + oy) / s0 / sh, "r": det["r"] / s0 / sh, "label": det.get("label", ""),
            "how": det.get("how", "")}


def _sig(slug):
    """what the pool depends on: the plan, the sources, the words and the media folder (names, sizes, times), the finished video"""
    h = hashlib.sha1(str(POOL_V).encode())
    base = os.path.join(PROJ, slug)
    for f in ("plan.json", "sources.json", "words.json", os.path.join("out", f"{slug}.mp4")):
        p = os.path.join(base, f)
        if os.path.isfile(p):
            st = os.stat(p)
            h.update(f"{f}{st.st_size}{st.st_mtime_ns}".encode())
    md = os.path.join(base, "media")
    if os.path.isdir(md):
        names = sorted(os.listdir(md))
        h.update(f"{len(names)}".encode())
        for n in names[:4000]:
            try:
                st = os.stat(os.path.join(md, n))
                h.update(f"{n}{st.st_size}{int(st.st_mtime)}".encode())
            except OSError:
                pass
    return h.hexdigest()[:16]


def _measure(im):
    """the pixel numbers of a picture -> dict (the frame thumbnail's numbers + faces, a 64-bit dhash, the neon share)"""
    import numpy as np
    from PIL import Image
    from studio import apthumbs
    small = im.convert("RGB").resize((480, 270), Image.BILINEAR)
    g = np.asarray(small.convert("L"))
    m = apthumbs.measure(small, face_check=False) or {}
    row = {"bright": m.get("brightness", float(g.mean())), "contrast": m.get("contrast", float(g.std())), "colour": m.get("colourful", 0.0),
           "text": 0, "faces": [], "sharp": 0.0}
    try:
        import cv2
        from studio import gate
        row["sharp"] = round(float(cv2.Laplacian(g, cv2.CV_64F).var()), 1)
        row["text"] = len(gate._text_lines(np.asarray(small.convert("L").resize((448, 252)))))
        # (bug, 2026-11-12: OpenCV loaded its face model EMPTY from a tool folder with non-English letters - OneDrive\<Arabic name> -
        # and the '!empty()' error below threw away the OpenCV sharpness for the plainer one.) cvsafe: a plain-letter copy, else
        # None = no faces, the sharpness / text numbers stay OpenCV's
        from studio import cvsafe
        casc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
        fs = casc.detectMultiScale(g, 1.1, 5, minSize=(22, 22)) if casc is not None else []
        row["faces"] = [[round(x / 480, 3), round(y / 270, 3), round(w / 480, 3), round(h / 270, 3)] for x, y, w, h in fs][:4]
    except Exception:                                   # noqa: BLE001 - no OpenCV: a plainer sharpness, no text / face check
        gx, gy = np.diff(g.astype(float), axis=1), np.diff(g.astype(float), axis=0)
        row["sharp"] = round(float((gx ** 2).mean() + (gy ** 2).mean()), 1)
    hsv = np.asarray(small.convert("HSV")).astype("float32") / 255
    row["neon"] = round(float(((hsv[..., 1] > 0.55) & (hsv[..., 2] > 0.7)).mean()), 3)
    d = np.asarray(small.convert("L").resize((9, 8), Image.BILINEAR)).astype("int16")
    row["dhash"] = int("".join("1" if b else "0" for b in (d[:, 1:] > d[:, :-1]).flatten()), 2)
    return row


def _media(slug, sid, src_entry):
    base = os.path.join(PROJ, slug)
    f = (src_entry or {}).get("file")
    if f:
        p = os.path.normpath(os.path.join(base, f))
        if os.path.isfile(p) and p.startswith(os.path.normpath(base) + os.sep):
            return p
    md = os.path.join(base, "media")
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".webm", ".mkv"):
        p = os.path.join(md, f"shot_{sid}{ext}")
        if os.path.isfile(p):
            return p
    return None


def _open_src(item, small=False):
    """an item's picture: its media picture (full size up to FULL_MAX wide, or ~960 px to measure) or a frame of its clip / the video"""
    from PIL import Image, ImageOps
    p = item["path"]
    if p.lower().endswith(IMG_EXT):
        im = Image.open(p)
        if im.format == "JPEG":
            im.draft("RGB", (960, 540) if small else (FULL_MAX, FULL_MAX))
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P", "PA"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0))
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        im = im.convert("RGB")
        if small:
            im.thumbnail((960, 540), Image.BILINEAR)
        elif im.width > FULL_MAX:
            im.thumbnail((FULL_MAX, FULL_MAX), Image.LANCZOS)
        return im
    t = float(item.get("t") or 0)
    return _frame(p, t, 960, 540) if small else _frame(p, t, W, H)


_PICS, _PICS_LOCK = {False: {}, True: {}}, threading.Lock()
_PICS_MAX = {False: 12, True: 80}                       # full pictures (heroes) / ~960 px ones (tiles, checks): kept for this run


def _pic(item, small):
    k = (item["path"], item.get("t"))
    with _PICS_LOCK:
        if k in _PICS[small]:
            return _PICS[small][k]
    im = _open_src(item, small=small)
    if im is None:
        raise MakeError(f"Could not read {os.path.basename(item['path'])}.")
    with _PICS_LOCK:
        if len(_PICS[small]) >= _PICS_MAX[small]:
            _PICS[small].clear()
        _PICS[small][k] = im
    return im


def _full(item):
    """the full-size picture of an item (a hero: up to FULL_MAX wide)"""
    return _pic(item, False)


def _small(item):
    """the ~960 px picture of an item (a tile, a card, the picture checks)"""
    return _pic(item, True)


def _plan_items(slug):
    base = os.path.join(PROJ, slug)
    plan = _j(os.path.join(base, "plan.json"), {}) or {}
    shots = plan.get("shots") or []
    if not shots:
        return [], plan
    srcs = _j(os.path.join(base, "sources.json"), {}) or {}
    words = (_j(os.path.join(base, "words.json"), {}) or {}).get("words") or []
    items = []
    for i, s in enumerate(shots):
        sid = s.get("id", i + 1)
        if str(s.get("kind") or "") in ("screenshot", "page", "web"):
            continue
        se = srcs.get(str(sid)) or {}
        p = _media(slug, sid, se)
        if not p:
            continue
        a = float(s.get("start") or 0)
        b = float(shots[i + 1].get("start") or a + 4) if i + 1 < len(shots) else a + 4
        pm = _pack_moment(se.get("gta6")) if se.get("gta6") else {}
        desc = " ".join(x for x in [str(s.get("must_show") or ""), re.sub(r"^gta6 pack:\s*", "", str(se.get("query") or "")),
                                    str(pm.get("d") or ""), " ".join(s.get("queries") or [])[:300]] if x)
        it = {"id": f"s{sid}", "sid": sid, "path": p, "t": None, "kind": "image" if p.lower().endswith(IMG_EXT) else "clip",
              "a": round(a, 2), "b": round(b, 2), "line": _shot_text(words, a, b)[:400], "desc": desc[:600],
              "must": str(s.get("must_show") or "")[:200], "who": list(pm.get("who") or []), "violence": int(pm.get("violence") or 0),
              "pack": f"{pm['video']}:{pm.get('a')}" if pm else None, "dev": _devices(s)}
        if pm.get("text") or pm.get("dark"):
            it["pack_flag"] = "text" if pm.get("text") else "dark"
        items.append(it)
    return items, plan


def _frame_items(slug):
    """no plan media: the best frames of the finished video (the frame thumbnail's candidates)"""
    TH = _th()
    video, _s = TH.video_of(slug)
    best, _rows, _keep = TH.candidates(video, n=FRAMES_N)
    return [{"id": f"f{r['t']:.1f}", "sid": None, "path": video, "t": r["t"], "kind": "frame", "a": r["t"], "b": r["t"], "line": "",
             "desc": "", "must": "", "who": [], "violence": 0, "pack": None, "dev": []} for r in best]


def pool(slug, fresh=False, say=print):
    """every usable picture of the video, measured -> {items, kind, game}; kept in reaper/pool.json while nothing changed"""
    TH = _th()
    if not TH._safe_slug(slug) or not os.path.isdir(os.path.join(PROJ, slug)):
        raise MakeError(f"No project called {slug}.")
    sig = _sig(slug)
    pp = os.path.join(folder(slug), "pool.json")
    c = _j(pp)
    if c and not fresh and c.get("sig") == sig and c.get("v") == POOL_V:
        return c
    items, plan = _plan_items(slug)
    kind = "plan"
    if len(items) < 3:
        kind = "frames"
        try:
            items = _frame_items(slug)
        except TH.ThumbError as e:
            raise MakeError(str(e)) from None
    if not items:
        raise MakeError("This video has no pictures to use yet (no plan media and no finished video).")
    say(f"[thumbs] measuring {len(items)} pictures of the video ...")
    t0 = time.time()

    def one(it):
        try:
            if it["kind"] == "clip":                    # a clip: the frame in its middle
                it["t"] = round(max(0.0, _probe_dur(it["path"]) * 0.5), 2)
            im = _open_src(it, small=True)
        except Exception:                               # noqa: BLE001 - an unreadable file is left out
            im = None
        if im is None:
            return None
        it.update(_measure(im))
        if it["kind"] == "image":
            try:
                from PIL import Image
                with Image.open(it["path"]) as raw:
                    it["w"], it["h"] = raw.size
            except Exception:                           # noqa: BLE001
                it["w"], it["h"] = im.size
        else:
            it["w"], it["h"] = W, H                     # a clip / video frame is read cover-fitted to 1920x1080
        it["dev"] = [_frame_to_src(d, it["w"], it["h"]) for d in it.get("dev") or []]
        return it

    with ThreadPoolExecutor(max_workers=6) as ex:
        items = [x for x in ex.map(one, items) if x]
    say(f"[thumbs] measured {len(items)} pictures in {time.time() - t0:.0f} s")
    job = _j(os.path.join(PROJ, slug, "job.json"), {}) or {}
    title = " ".join(str(x) for x in [plan.get("subject"), job.get("title")] if x)
    game = bool(plan.get("gta6") or any(it.get("pack") for it in items) or _GAME.search(title))
    out = {"v": POOL_V, "sig": sig, "slug": slug, "kind": kind, "game": game, "items": items, "made": time.time()}
    _w(pp, out)
    return out


# ------------------------------------------------------------------------------------------------ choosing
def _toks(s):
    TH = _th()
    return {TH._stem_w(w) for w in re.findall(r"[a-z0-9']{3,}", str(s or "").lower())
            if w not in TH._STOP and w not in ("gta", "official", "trailer", "screenshot")}


def _ham(a, b):
    return bin(int(a) ^ int(b)).count("1")


def _score(items, want):
    """the frame thumbnail's pixel score + how well the picture's words match the thumbnail's + faces / named characters + a device"""
    if not items:
        return
    logs = sorted(math.log10(1 + max(0.0, it.get("sharp") or 0)) for it in items)
    med = logs[len(logs) // 2]
    for it in items:                                    # colour and contrast count up to 1 each: a vivid empty car seat is no hero
        pix = (0.9 * (math.log10(1 + max(0.0, it.get("sharp") or 0)) - med) + min(it.get("colour") or 0, 70) / 70
               + min(it.get("contrast") or 0, 75) / 75 - 0.45 * min(it.get("text") or 0, 4) - abs((it.get("bright") or 115) - 115) / 200)
        mine = _toks(" ".join([it.get("must") or "", it.get("desc") or "", it.get("line") or ""]))
        rel = sum(wgt * len(mine & toks) / max(3, len(toks)) for wgt, toks in want if toks)
        who = 0.6 if it.get("who") else 0.0
        dev = 0.5 if it.get("dev") else 0.0
        neon = min(0.3, 1.5 * (it.get("neon") or 0))
        bad = 2.0 if it.get("pack_flag") else 0.0
        it["score"] = round(pix + 1.6 * min(1.2, rel) + who + dev + neon - bad, 3)


def _sigm(v):
    return 1 / (1 + math.exp(-max(-60.0, min(60.0, v))))


def _softmax(row):
    m = max(row)
    ex = [math.exp(v - m) for v in row]
    s = sum(ex)
    return [v / s for v in ex]


def _siglip(ims, prompts):
    """SigLIP sigmoid scores [[p per prompt] per picture], or None when the picture model is not on this PC"""
    lg = _siglip_logits(ims, prompts)
    return None if lg is None else [[_sigm(v) for v in row] for row in lg]


def _siglip_logits(ims, prompts):
    """SigLIP logits [[l per prompt] per picture] (sigmoid = that prompt's own yes / no; softmax over a set = which one of the set),
    or None when the picture model is not on this PC"""
    if os.environ.get("RONA_NO_GATE") or not ims or not prompts:
        return None
    try:
        from studio.torchguard import before_torch; before_torch("the picture check")
        import torch
        from studio import gate as G
        M = G._load()
        if not M:
            return None
    except Exception:                                   # noqa: BLE001 - no torch / transformers here
        return None
    for attempt in (0, 1):
        try:
            txt = G._text_emb(M, prompts).float().cpu()
            m = M["m"]
            scale, bias = float(m.logit_scale.detach().exp()), float(m.logit_bias.detach())
            out = []
            for i in range(0, len(ims), 32):
                with torch.no_grad():
                    e = torch.nn.functional.normalize(m.get_image_features(**M["p"](images=ims[i:i + 32], return_tensors="pt")).float(),
                                                      dim=-1).cpu()
                out += (e @ txt.T * scale + bias).tolist()
            return out
        except Exception as e:                          # noqa: BLE001 - the GPU fell over: once more on the CPU, else no check
            if attempt == 0 and M.get("dev") == "cuda" and getattr(G, "_cuda_err", lambda x: False)(e):
                G._gpu_to_cpu(e)
                continue
            print("[thumbs] picture check unavailable:", str(e)[:120])
            return None


def _prefix(game):
    return "a screenshot of a video game showing " if game else "a photo of "


def _look(items, game, scene=""):
    """ONE SigLIP pass over the candidates: a gun at someone / a fight / a body / blood (sigmoid, it["unsafe"]), a gun held (softmax
    among everyday scenes, it["gun"]), a person in the picture (softmax people vs things, it["person"]) and the script's thumbnail
    scene (sigmoid, it["scene"]). False = no picture model on this PC."""
    from PIL import Image
    ims = []
    for it in items:
        try:
            ims.append(_small(it).resize((448, 252), Image.BILINEAR))
        except Exception:                               # noqa: BLE001
            ims.append(Image.new("RGB", (448, 252)))
    pre = _prefix(game)
    sets = UNSAFE + GUN_SET + PERSON + NOT_PERSON + ([scene] if scene else [])
    lg = _siglip_logits(ims, [pre + p for p in sets])
    if lg is None:
        return False
    nu, ng, npp, nn = len(UNSAFE), len(GUN_SET), len(PERSON), len(NOT_PERSON)
    for it, row in zip(items, lg):
        it["unsafe"] = round(max(_sigm(v) for v in row[:nu]), 3)
        it["gun"] = round(_softmax(row[nu:nu + ng])[0], 3)
        pp = _softmax(row[nu + ng:nu + ng + npp + nn])
        it["person"], it["closeup"] = round(sum(pp[:npp]), 3), round(pp[0], 3)
        it["scene"] = round(_sigm(row[-1]), 3) if scene else 0.0
    return True


def _words_unsafe(it):
    s = re.sub(r"(?i)red dead|dead space|dead island|walking dead|dead by daylight|dead rising", " ",
               " ".join([it.get("desc") or "", it.get("must") or ""]))
    return bool(UNSAFE_WORDS.search(s))


def scene_words(thumb):
    """the picture the script's THUMBNAIL line asks for (its 3rd part), its first two clauses - what SigLIP looks for"""
    parts = [p.strip() for p in str(thumb or "").split("|")]
    if len(parts) < 3 or not parts[2]:
        return ""
    s = re.sub(r"(?i)\bno (characters|people|faces|text|logos?)\b", " ", parts[2])
    return " ".join(", ".join(c.strip() for c in s.split(",")[:2] if c.strip()).split()[:16])


def _detail_phrase(it):
    s = re.sub(r"(?i)\b(gta ?(6|vi)|grand theft auto( vi)?|official|trailer \d|trailer|launch|screenshot|still|in-game|footage)\b", " ",
               it.get("must") or "")
    s = re.split(r"[,;(]", s)[0]
    return re.sub(r"\s+", " ", s).strip(" .-")


def _find_detail(it, phrases, game):
    """the small part of the picture where SigLIP clearly finds one of `phrases` (much more than in the whole picture) ->
    {x, y, r, label, how} normalised, or None"""
    from PIL import Image
    phrases = [p for p in phrases if p and len(p) >= 3][:2]
    if not phrases:
        return None
    try:
        im = _small(it)
    except MakeError:
        return None
    w, h = im.size
    crops, boxes = [im.resize((448, 252), Image.BILINEAR)], [None]
    for frac in (0.5, 0.34):
        side = int(h * frac)
        step = max(1, side // 2)
        for y in range(0, h - side + 1, step):
            for x in range(0, w - side + 1, step):
                boxes.append((x, y, side))
                crops.append(im.crop((x, y, x + side, y + side)).resize((224, 224), Image.BILINEAR))
    pr = _siglip(crops, [_prefix(game) + p for p in phrases])
    if not pr:
        return None
    best = None
    for k, ph in enumerate(phrases):
        whole = pr[0][k]
        for b, row in zip(boxes[1:], pr[1:]):
            p = row[k]
            if p >= 0.06 and p >= 1.8 * whole + 0.02 and (best is None or p > best[0]):
                best = (p, b, ph)
    if not best:
        return None
    p, (x, y, side), ph = best
    return {"x": (x + side / 2) / w, "y": (y + side / 2) / h, "r": side * 0.42 / h, "label": ph, "how": f"siglip {p:.2f}"}


def choose(pl, want, game, circle_phrase="", scene=""):
    """the pool ranked -> (heroes [<=5], tiles, notes): unsafe pictures out (their words, then SigLIP), near-duplicates once, people
    and the script's thumbnail scene first, the heroes' details found"""
    items = [dict(it) for it in pl["items"]]
    _score(items, want)
    items.sort(key=lambda it: -it["score"])
    kept, packs, worded = [], set(), 0
    for it in items:
        if it.get("pack_flag") or (it.get("violence") or 0) >= 2:
            continue
        if _words_unsafe(it):
            worded += 1
            continue
        if it.get("pack") and it["pack"] in packs:
            continue
        if any(_ham(it["dhash"], k["dhash"]) < 10 for k in kept):
            continue
        kept.append(it)
        if it.get("pack"):
            packs.add(it["pack"])
        if len(kept) >= POOL_MAX:
            break
    notes = []
    if worded:
        notes.append(f"{worded} picture(s) left out by their own words (the shot's description names a gun, a fight, blood or a body)")
    checked = _look(kept, game, scene)
    if checked:
        bad = [it for it in kept if (it.get("unsafe") or 0) >= UNSAFE_P or (it.get("gun") or 0) >= GUN_P]
        if bad:
            notes.append(f"{len(bad)} picture(s) left out - SigLIP sees a gun / a fight / blood / a body: "
                         + ", ".join(f"{b['id']} ({max(b['unsafe'], b['gun']):.2f})" for b in bad[:8]))
        kept = [it for it in kept if it not in bad]
        for it in kept:                                 # people and the script's own thumbnail picture first
            it["score"] = round(it["score"] + 1.3 * (it.get("person") or 0) + 0.8 * (it.get("closeup") or 0) + 1.6 * (it.get("scene") or 0), 3)
        kept.sort(key=lambda it: -it["score"])
    else:
        notes.append("no picture model on this PC: the gun / blood check did not run - LOOK at every thumbnail before using it")
    if not kept:
        raise MakeError("No usable picture in this video (every one is dark, full of text or not safe for a thumbnail).")
    heroes = kept[:5]
    dev = [it for it in kept if it.get("dev")]
    if dev and not any(h.get("dev") for h in heroes):   # a spot the edit itself zooms on is always one of the heroes (its circle)
        heroes = heroes[:4] + dev[:1]
    if checked:
        _subjects(heroes, game)
    for it in heroes:                                   # the detail circle: the edit's own zoom / ring device, else the script's
        if it.get("dev"):                               # "circle:" detail where SigLIP clearly finds it - never the main subject
            it["detail"] = dict(it["dev"][0])
        elif checked and circle_phrase:
            d = _find_detail(it, [circle_phrase], game)
            if d:
                it["detail"] = d
    hid = {h["id"] for h in heroes}
    return heroes, [it for it in kept if it["id"] not in hid], notes, checked


def _subjects(items, game):
    """where the person / the subject stands in each hero picture (SigLIP people vs things on 5 slices) -> it["subj"] = (x, y)"""
    from PIL import Image
    crops, owners = [], []
    for it in items:
        try:
            im = _small(it)
        except MakeError:
            continue
        w, h = im.size
        sw_ = int(w * 0.4)
        for k in range(5):
            x0 = int((w - sw_) * k / 4)
            crops.append(im.crop((x0, 0, x0 + sw_, h)).resize((224, 300), Image.BILINEAR))
            owners.append((it, (x0 + sw_ / 2) / w))
    pre = _prefix(game)
    lg = _siglip_logits(crops, [pre + p for p in PERSON + NOT_PERSON])
    if not lg:
        return
    best = {}
    for (it, cx), row in zip(owners, lg):
        p = sum(_softmax(row)[:len(PERSON)])
        if p > best.get(it["id"], (0.5, None))[0]:
            best[it["id"]] = (p, cx)
    for it in items:
        if it["id"] in best and best[it["id"]][1] is not None:
            it["subj"] = [round(best[it["id"]][1], 3), 0.42]


# ------------------------------------------------------------------------------------------------ drawing helpers
@functools.lru_cache(maxsize=64)
def _cmap(path):
    try:
        from fontTools.ttLib import TTFont
        return frozenset(TTFont(path, lazy=True).getBestCmap() or {})
    except Exception:                                   # noqa: BLE001 - no fontTools: assume the font has the letters
        return None


def _fontpath(name, text):
    """library/fonts/<name>, or the first house font that has every letter of `text` (accents, other alphabets)"""
    need = {ord(c) for c in text if not c.isspace()}
    for f in [name] + [x for x in _PRIO_FONTS if x != name]:
        p = os.path.join(FONTS, f)
        if os.path.isfile(p):
            cm = _cmap(p)
            if cm is None or need <= cm:
                return p
    return os.path.join(FONTS, "Anton-Regular.ttf")


@functools.lru_cache(maxsize=512)
def _font(path, size):
    from PIL import ImageFont
    return ImageFont.truetype(path, max(8, int(size)))


def _split(words, n):
    """the words in n lines, as even as possible (by characters)"""
    if n <= 1 or len(words) <= 1:
        return [" ".join(words)]
    if n == 2:
        best = min(((max(len(" ".join(words[:i])), len(" ".join(words[i:]))), i) for i in range(1, len(words))))
        return [" ".join(words[:best[1]]), " ".join(words[best[1]:])]
    third = max(1, len(words) // 3)
    return [" ".join(words[:third]), " ".join(words[third:2 * third]), " ".join(words[2 * third:])]


def fit_text(text, fontname, max_w, max_h, max_lines=2, stroke_k=0.05, lead=0.10, start=460, min_size=24):
    """the biggest size (1..max_lines lines) that fits max_w x max_h -> (lines, font path, size, stroke, line heights)"""
    path = _fontpath(fontname, text)
    words = text.split() or [text]
    best = None
    for n in range(1, min(max_lines, len(words)) + 1):
        lines = _split(words, n)
        lo, hi, ok = min_size, start, None
        while lo <= hi:
            mid = (lo + hi) // 2
            f = _font(path, mid)
            sw = max(2, round(mid * stroke_k)) if stroke_k else 0
            bbs = [f.getbbox(ln, stroke_width=sw) for ln in lines]
            hs = [b[3] - b[1] for b in bbs]
            if max(b[2] - b[0] for b in bbs) <= max_w and sum(hs) + int(mid * lead) * (len(lines) - 1) <= max_h:
                ok = (mid, sw, hs)
                lo = mid + 1
            else:
                hi = mid - 1
        if ok and (best is None or ok[0] > best[2] * 1.12):
            best = (lines, path, ok[0], ok[1], ok[2])
    if not best:
        f = _font(path, min_size)
        bb = f.getbbox(text)
        best = ([text], path, min_size, max(2, round(min_size * stroke_k)) if stroke_k else 0, [bb[3] - bb[1]])
    return best


def draw_text(cv, box, text, fontname, fill=WHITE, accent=None, stroke=BLACK, stroke_k=0.05, align="left", valign="top", shadow=0.55,
              max_lines=2, lead=0.10, glow=None, start=460):
    """the words fitted into box (x0, y0, x1, y1) on an RGBA canvas: a black outline, a soft shadow, an optional glow, the number in the
    accent colour -> {"box": the drawn box, "line_px": the smallest line height, "size": the font size, "lines"}"""
    from PIL import Image, ImageDraw, ImageFilter
    x0, y0, x1, y1 = [int(v) for v in box]
    lines, path, size, sw, hs = fit_text(text, fontname, x1 - x0, y1 - y0, max_lines, stroke_k if stroke else 0, lead, start)
    f = _font(path, size)
    gap = int(size * lead)
    total = sum(hs) + gap * (len(lines) - 1)
    y = y0 if valign == "top" else (y1 - total if valign == "bottom" else y0 + (y1 - y0 - total) // 2)
    layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    mask = Image.new("L", cv.size, 0)
    d, dm = ImageDraw.Draw(layer), ImageDraw.Draw(mask)
    drawn = [10 ** 6, 10 ** 6, 0, 0]
    space = f.getlength(" ")
    for ln, hh in zip(lines, hs):
        bb = f.getbbox(ln, stroke_width=sw)
        lw = bb[2] - bb[0]
        x = x0 if align == "left" else (x1 - lw if align == "right" else x0 + (x1 - x0 - lw) // 2)
        cx = x - bb[0]
        for wd in ln.split(" "):
            col = accent if (accent and re.search(r"\d", wd)) else fill
            d.text((cx, y - bb[1]), wd, font=f, fill=col, stroke_width=sw, stroke_fill=stroke if stroke else None)
            dm.text((cx, y - bb[1]), wd, font=f, fill=255, stroke_width=sw)
            cx += f.getlength(wd) + space
        drawn = [min(drawn[0], x), min(drawn[1], y), max(drawn[2], x + lw), max(drawn[3], y + hh)]
        y += hh + gap
    if glow:
        for rad in (max(8, size * 0.10), max(3, size * 0.035)):
            g = Image.new("RGBA", cv.size, tuple(glow) + (0,))
            g.putalpha(mask.filter(ImageFilter.GaussianBlur(rad)))
            cv.alpha_composite(g)
    if shadow:
        sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        sh.putalpha(mask.filter(ImageFilter.GaussianBlur(max(4, size * 0.05))).point(lambda v: int(v * shadow)))
        off = max(3, int(size * 0.04))
        _alpha_any(cv, sh, off, off)
    cv.alpha_composite(layer)
    return {"box": drawn, "line_px": min(hs) if hs else 0, "size": size, "lines": lines}


def cover(im, tw, th, focus=None, at=(0.5, 0.5)):
    """the picture filling tw x th (cropped, never stretched) with the focus point (normalised) placed at `at` of the target when
    possible -> (picture, (scale, ox, oy)): a point (px, py) of im lands at (px * scale - ox, py * scale - oy)"""
    from PIL import Image
    sw, sh = im.size
    s = max(tw / sw, th / sh)
    fx, fy = focus or (0.5, 0.5)
    ox = max(0.0, min(fx * sw * s - at[0] * tw, sw * s - tw))    # 0 last: sw * s - tw can round below 0 (PIL: "box offset can't be negative")
    oy = max(0.0, min(fy * sh * s - at[1] * th, sh * s - th))
    box = (ox / s, oy / s, (ox + tw) / s, (oy + th) / s)
    return im.resize((int(tw), int(th)), Image.LANCZOS, box=box), (s, ox, oy)


def _focus(it):
    """what a crop keeps in view: the detail, else where SigLIP found the person, else the biggest face, else the middle"""
    d = it.get("detail")
    if d:
        return (d["x"], d["y"])
    if it.get("subj"):
        return tuple(it["subj"])
    fs = it.get("faces") or []
    if fs:
        x, y, w, h = max(fs, key=lambda f: f[2] * f[3])
        return (x + w / 2, y + h / 2)
    return (0.5, 0.45)


def _words_side(it, tr, size):
    """the side the words go on so they never cover the subject: 'left' unless the subject sits in the left half of the canvas"""
    fx = _focus(it)[0] * size[0] * tr[0] - tr[1]
    return "right" if fx < W * 0.47 else "left"


def grade(im, sat=1.18, con=1.10, bri=1.0, sharp=True):
    from PIL import ImageEnhance, ImageFilter
    im = ImageEnhance.Contrast(ImageEnhance.Color(im.convert("RGB")).enhance(sat)).enhance(con)
    if bri != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bri)
    return im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2)) if sharp else im


def _grad(w, h, a0, a1, horizontal):
    """an L picture going from a0 to a1 (left -> right, or top -> bottom)"""
    import numpy as np
    from PIL import Image
    n = w if horizontal else h
    v = np.linspace(a0, a1, max(1, n)).astype("uint8")
    arr = np.tile(v, (h, 1)) if horizontal else np.tile(v[:, None], (1, w))
    return Image.fromarray(arr, "L")


def shade(cv, box, darkest="bottom", alpha=210, color=(0, 0, 0)):
    """a soft dark gradient over box so the words read: darkest = the side where it is darkest (top / bottom / left / right)"""
    from PIL import Image
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    hor = darkest in ("left", "right")
    g = _grad(w, h, alpha if darkest in ("top", "left") else 0, 0 if darkest in ("top", "left") else alpha, hor)
    lay = Image.new("RGBA", (w, h), tuple(color) + (0,))
    lay.putalpha(g)
    _alpha_any(cv, lay, x0, y0)


def vignette(cv, strength=0.35):
    from PIL import Image, ImageDraw, ImageFilter
    w, h = cv.size
    m = Image.new("L", (w // 8, h // 8), 0)
    ImageDraw.Draw(m).ellipse((-w // 40, -h // 40, w // 8 + w // 40, h // 8 + h // 40), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w // 70)).resize((w, h), Image.BILINEAR)
    dark = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dark.putalpha(m.point(lambda v: int((255 - v) * strength)))
    cv.alpha_composite(dark)


def rounded(im, radius, border=0, border_color=WHITE):
    """an RGBA picture with rounded corners (and a border around it)"""
    from PIL import Image, ImageDraw
    im = im.convert("RGBA")
    w, h = im.size
    if border:
        out = Image.new("RGBA", (w + 2 * border, h + 2 * border), (0, 0, 0, 0))
        m = Image.new("L", out.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, out.size[0] - 1, out.size[1] - 1), radius + border, fill=255)
        out.paste(Image.new("RGBA", out.size, tuple(border_color) + (255,)), (0, 0), m)
        out.alpha_composite(rounded(im, radius), (border, border))
        return out
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    im.putalpha(m)
    return im


def _alpha_any(cv, im, x, y):
    """alpha_composite at (x, y), also when the picture is partly outside the canvas"""
    x, y = int(round(x)), int(round(y))
    cx0, cy0 = max(0, x), max(0, y)
    cx1, cy1 = min(cv.size[0], x + im.size[0]), min(cv.size[1], y + im.size[1])
    if cx1 <= cx0 or cy1 <= cy0:
        return
    cv.alpha_composite(im.crop((cx0 - x, cy0 - y, cx1 - x, cy1 - y)), (cx0, cy0))


def paste_shadow(cv, tile, xy, angle=0.0, offset=(10, 16), blur=18, opacity=150):
    """an RGBA tile, turned by angle degrees round its centre, with a soft drop shadow; xy = its top-left before turning"""
    from PIL import Image, ImageFilter
    t = tile.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else tile
    cx, cy = xy[0] + tile.size[0] / 2, xy[1] + tile.size[1] / 2
    x, y = cx - t.size[0] / 2, cy - t.size[1] / 2
    if opacity:
        pad = blur * 2
        sh = Image.new("RGBA", (t.size[0] + 2 * pad, t.size[1] + 2 * pad), (0, 0, 0, 0))
        a = Image.new("L", sh.size, 0)
        a.paste(t.getchannel("A").point(lambda v: int(v * opacity / 255)), (pad, pad))
        sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
        _alpha_any(cv, sh, x - pad + offset[0], y - pad + offset[1])
    _alpha_any(cv, t, x, y)
    return (x, y, x + t.size[0], y + t.size[1])


def question(im, k=1.0):
    """the curiosity tile: the picture blurred and darker with a big ? on it"""
    from PIL import ImageDraw, ImageEnhance, ImageFilter
    w, h = im.size
    b = ImageEnhance.Brightness(im.convert("RGB").filter(ImageFilter.GaussianBlur(max(8, w // 22)))).enhance(0.6).convert("RGBA")
    f = _font(os.path.join(FONTS, "Anton-Regular.ttf"), int(h * 0.62 * k))
    d = ImageDraw.Draw(b)
    sw = max(3, int(h * 0.03))
    bb = d.textbbox((0, 0), "?", font=f, stroke_width=sw)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), "?", font=f, fill=WHITE, stroke_width=sw,
           stroke_fill=BLACK)
    return b


def ring(cv, cx, cy, r, color=RED, width=10):
    from PIL import ImageDraw
    d = ImageDraw.Draw(cv)
    d.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), outline=WHITE, width=width + 7)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=width)


def arrow(cv, p0, p1, color=RED, width=16):
    """a thick arrow from p0 to p1 (the head at p1) with a white edge"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(cv)
    (x0, y0), (x1, y1) = p0, p1
    ang = math.atan2(y1 - y0, x1 - x0)
    head = width * 3.2
    bx, by = x1 - head * math.cos(ang), y1 - head * math.sin(ang)
    side = lambda k: (bx + k * head * 0.62 * math.sin(ang), by - k * head * 0.62 * math.cos(ang))
    pts = [(x1, y1), side(1), side(-1)]
    cxp, cyp = sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3
    big = [(cxp + (px - cxp) * 1.22, cyp + (py - cyp) * 1.22) for px, py in pts]
    d.line((x0, y0, bx, by), fill=WHITE, width=width + 9)
    d.polygon(big, fill=WHITE)
    d.line((x0, y0, bx, by), fill=color, width=width)
    d.polygon(pts, fill=color)


def magnifier(cv, src, det, center, R, zoom_k=1.9):
    """the zoomed detail in a circle (white + red ring, shadow) at center with radius R; det = normalised {x, y, r} on src"""
    from PIL import Image, ImageDraw, ImageFilter
    sw, sh = src.size
    half = max(det["r"] * sh * zoom_k, 0.05 * sh)
    cx, cy = det["x"] * sw, det["y"] * sh
    x0 = min(max(0.0, cx - half), max(0.0, sw - 2 * half))
    y0 = min(max(0.0, cy - half), max(0.0, sh - 2 * half))
    crop = src.crop((int(x0), int(y0), int(min(sw, x0 + 2 * half)), int(min(sh, y0 + 2 * half)))).resize((2 * R, 2 * R), Image.LANCZOS)
    crop = grade(crop, 1.15, 1.08).convert("RGBA")
    m = Image.new("L", (2 * R, 2 * R), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
    crop.putalpha(m)
    X, Y = int(center[0] - R), int(center[1] - R)
    sh_ = Image.new("RGBA", (2 * R + 80, 2 * R + 80), (0, 0, 0, 0))
    ms = Image.new("L", sh_.size, 0)
    ImageDraw.Draw(ms).ellipse((40, 40, 40 + 2 * R, 40 + 2 * R), fill=170)
    sh_.putalpha(ms.filter(ImageFilter.GaussianBlur(22)))
    _alpha_any(cv, sh_, X - 30, Y - 24)
    _alpha_any(cv, crop, X, Y)
    d = ImageDraw.Draw(cv)
    d.ellipse((X - 4, Y - 4, X + 2 * R + 4, Y + 2 * R + 4), outline=WHITE, width=14)
    d.ellipse((X - 14, Y - 14, X + 2 * R + 14, Y + 2 * R + 14), outline=RED, width=9)


def _toward(p, q, dist):
    """the point `dist` from p towards q"""
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    return (p[0] + dist * math.cos(a), p[1] + dist * math.sin(a))


def _place_mag(det_xy, det_r, R, region, avoid=()):
    """a centre for the magnifier near the detail, inside region, clear of the detail ring and of the `avoid` boxes (the words)"""
    x, y = det_xy
    rx0, ry0, rx1, ry1 = region
    for dist in (R + det_r + 150, R + det_r + 260, R + det_r + 380):
        best = None
        for k in range(16):
            a = -math.pi / 2 + k * math.pi / 8
            cx, cy = x + dist * math.cos(a), y + dist * math.sin(a)
            if not (rx0 + R + 18 <= cx <= rx1 - R - 18 and ry0 + R + 18 <= cy <= ry1 - R - 18):
                continue
            if any(cx + R + 14 > ax0 and cx - R - 14 < ax1 and cy + R + 14 > ay0 and cy - R - 14 < ay1 for ax0, ay0, ax1, ay1 in avoid):
                continue
            score = abs(math.sin(a)) * 30 + (0 if cy <= y else 25)
            if best is None or score < best[0]:
                best = (score, (cx, cy))
        if best:
            return best[1]
    return None


def _detail_on(it, tr, size):
    """the hero's detail mapped onto the canvas by a cover() transform of its picture (of `size`) -> (x, y, r) or None"""
    d = it.get("detail")
    if not d:
        return None
    s, ox, oy = tr
    sw, sh = size
    return (d["x"] * sw * s - ox, d["y"] * sh * s - oy, max(46, d["r"] * sh * s))


def band(cv, box, color=RED, alpha=238, skew=0):
    from PIL import ImageDraw
    x0, y0, x1, y1 = box
    ImageDraw.Draw(cv, "RGBA").polygon([(x0 + skew, y0), (x1 + skew, y0), (x1, y1), (x0, y1)], fill=tuple(color) + (alpha,))


# ------------------------------------------------------------------------------------------------ the 10 looks
class Ctx:
    def __init__(self, hero, tiles, big, line, detail_ok=True):
        self.hero, self.tiles, self.big, self.line, self.detail_ok = hero, tiles, big, line, detail_ok
        self.read = {}

    def tile(self, k):
        return self.tiles[k % len(self.tiles)] if self.tiles else self.hero

    def texts(self):
        """(the big words, the smaller line): the number phrase big + the wording, else the wording big alone"""
        return (self.big, self.line) if self.big else (self.line, None)


def _canvas(color=(8, 10, 16)):
    from PIL import Image
    return Image.new("RGBA", (W, H), tuple(color) + (255,))


def _bigtext(cx, cv, box, font="Anton-Regular.ttf", align="left", valign="bottom", glow=None, fill=WHITE, accent=YELLOW, max_lines=2):
    big, _line = cx.texts()
    if not big:
        return None
    r = draw_text(cv, box, big, font, fill=fill, accent=accent, align=align, valign=valign, glow=glow, max_lines=max_lines, stroke_k=0.055)
    cx.read["big"] = r["line_px"]
    return r


def _linetext(cx, cv, box, font="Montserrat-Black.ttf", fill=WHITE, bandc=None, align="left", valign="bottom", pad=18, glow=None,
              stroke=BLACK, skew=0, max_lines=1):
    """the smaller wording in box: on a coloured band (bandc) sized to the words, or as outlined / glowing letters"""
    _big, line = cx.texts()
    if not line:
        return None
    x0, y0, x1, y1 = box
    if bandc:
        lines, path, size, _sw, hs = fit_text(line, font, x1 - x0 - 2 * pad - abs(skew), y1 - y0 - 2 * pad, max_lines, 0.0)
        f = _font(path, size)
        wmax = max(f.getbbox(ln)[2] - f.getbbox(ln)[0] for ln in lines)
        bw, bh = wmax + 2 * pad + abs(skew), sum(hs) + int(size * 0.10) * (len(lines) - 1) + 2 * pad
        bx0 = x0 if align == "left" else (x1 - bw if align == "right" else x0 + (x1 - x0 - bw) // 2)
        by0 = y1 - bh if valign == "bottom" else (y0 if valign == "top" else y0 + (y1 - y0 - bh) // 2)
        band(cv, (bx0, by0, bx0 + bw - abs(skew), by0 + bh), bandc, skew=skew)
        res = draw_text(cv, (bx0 + pad + max(0, skew) // 2, by0 + pad, bx0 + bw - pad, by0 + bh - pad), line, font, fill=fill, stroke=None,
                        shadow=0, max_lines=max_lines, align="center", valign="center")
    else:
        res = draw_text(cv, box, line, font, fill=fill, align=align, valign=valign, max_lines=1, glow=glow, stroke=stroke)
    cx.read["line"] = res["line_px"]
    return res


def L_split_grid(cx):
    cv = _canvas()
    hero = _full(cx.hero)
    pic, tr = cover(hero, W, H, _focus(cx.hero), at=(0.27, 0.42))
    cv.alpha_composite(grade(pic).convert("RGBA"))
    shade(cv, (880, 0, W, H), "right", 235, (6, 8, 14))
    shade(cv, (0, 520, 1040, H), "bottom", 235)
    tw, th, gap = 420, 236, 22
    x0, y0 = W - 56 - 2 * tw - gap, (H - 3 * th - 2 * gap) // 2
    for k in range(6):
        im, _ = cover(_small(cx.tile(k)), tw, th, _focus(cx.tile(k)))
        t = rounded(question(im) if k == 3 else grade(im), 14, 6)
        paste_shadow(cv, t, (x0 + (k % 2) * (tw + gap) - 6, y0 + (k // 2) * (th + gap) - 6), offset=(8, 12), blur=14)
    det = _detail_on(cx.hero, tr, hero.size) if cx.detail_ok else None
    if det and det[0] < 960 and 90 < det[1] < 440:      # only where the words and the grid leave room
        c = _place_mag((det[0], det[1]), det[2], 150, (0, 0, 980, H), avoid=[(0, 450, 980, H)])
        ring(cv, det[0], det[1], det[2])
        if c:
            magnifier(cv, hero, cx.hero["detail"], c, 150)
            arrow(cv, _toward(c, (det[0], det[1]), 150 + 20), _toward((det[0], det[1]), c, det[2] + 14), RED, 14)
    _linetext(cx, cv, (56, 470, 980, 620), bandc=RED, valign="bottom", pad=18, skew=12)
    _bigtext(cx, cv, (56, 640, 980, H - 44))
    return cv


def _polaroid(im, pw, ph):
    from PIL import Image
    pad, cap = int(pw * 0.055), int(pw * 0.2)
    fr = Image.new("RGBA", (pw + 2 * pad, ph + pad + cap), (248, 246, 240, 255))
    fr.paste(im.convert("RGB"), (pad, pad))
    return fr


def L_polaroids(cx):
    from PIL import ImageEnhance, ImageFilter
    cv = _canvas()
    hero = _full(cx.hero)
    bg, _ = cover(hero, W, H, _focus(cx.hero))
    cv.alpha_composite(ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(18))).enhance(0.48).convert("RGBA"))
    a, _ = cover(_small(cx.tile(0)), 440, 330, _focus(cx.tile(0)))
    b, _ = cover(_small(cx.tile(1)), 440, 330, _focus(cx.tile(1)))
    paste_shadow(cv, _polaroid(grade(a), 440, 330), (860, 40), angle=8, offset=(14, 20), blur=20)        # back left
    paste_shadow(cv, _polaroid(question(b), 440, 330), (1400, 24), angle=-9, offset=(14, 20), blur=20)   # back right, the ? peeks out
    m, _ = cover(hero, 740, 555, _focus(cx.hero))
    paste_shadow(cv, _polaroid(grade(m), 740, 555), (1010, 300), angle=-4, offset=(16, 24), blur=24, opacity=170)
    _linetext(cx, cv, (56, 56, 900, 230), font="PermanentMarker-400.ttf", fill=YELLOW, valign="top")
    _bigtext(cx, cv, (56, 520, 920, H - 50), font="BebasNeue-Regular.ttf")
    return cv


def L_film_strip(cx):
    from PIL import Image, ImageDraw
    cv = _canvas()
    hero = _full(cx.hero)
    pic, _ = cover(hero, W, H, _focus(cx.hero), at=(0.5, 0.38))
    cv.alpha_composite(grade(pic).convert("RGBA"))
    shade(cv, (0, 0, W, 560), "top", 225)
    sh_h, fw, fh, gap = 330, 402, 226, 26
    strip = Image.new("RGBA", (2400, sh_h), (16, 16, 18, 250))
    d = ImageDraw.Draw(strip)
    for x in range(10, 2400, 54):
        d.rounded_rectangle((x, 14, x + 28, 36), 5, fill=(235, 232, 225, 255))
        d.rounded_rectangle((x, sh_h - 36, x + 28, sh_h - 14), 5, fill=(235, 232, 225, 255))
    x = 40
    for k in range(6):
        im, _ = cover(_small(cx.tile(k)), fw, fh, _focus(cx.tile(k)))
        strip.alpha_composite((question(im) if k == 2 else grade(im).convert("RGBA")), (x, (sh_h - fh) // 2))
        x += fw + gap
    st = strip.rotate(-4, resample=Image.BICUBIC, expand=True)
    _alpha_any(cv, st, -200, H - sh_h - 140)
    _bigtext(cx, cv, (56, 36, 1300, 340), font="ArchivoBlack-Regular.ttf", valign="top")
    _linetext(cx, cv, (56, 350, 1300, 480), font="ArchivoBlack-Regular.ttf", bandc=YELLOW, fill=BLACK, valign="top", pad=16)
    return cv


def L_phone_gallery(cx):
    from PIL import Image, ImageDraw
    cv = _canvas((12, 10, 26))
    g = Image.new("RGBA", (W, H), (60, 20, 90, 0))
    g.putalpha(_grad(W, H, 0, 150, True))
    cv.alpha_composite(g)
    hero = _full(cx.hero)
    pic, _ = cover(hero, 1300, H, _focus(cx.hero), at=(0.42, 0.42))
    pic = grade(pic).convert("RGBA")
    pic.putalpha(_grad(1300, H, 255, 0, True).point(lambda v: min(255, int(v * 1.8))))
    cv.alpha_composite(pic)
    shade(cv, (0, 560, 1250, H), "bottom", 225)
    px0, py0, pw, ph = 1300, 40, 520, 1000
    body = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 74, fill=(14, 14, 16, 255), outline=(78, 78, 88, 255), width=4)
    sx0, sy0, sx1, sy1 = 18, 18, pw - 18, ph - 18
    d.rounded_rectangle((sx0, sy0, sx1, sy1), 58, fill=(246, 246, 250, 255))
    d.rounded_rectangle((pw // 2 - 70, 30, pw // 2 + 70, 62), 16, fill=(14, 14, 16, 255))
    cols, gp = 3, 8
    cw = (sx1 - sx0 - 24 - (cols - 1) * gp) // cols
    y, k = sy0 + 96, 0
    while y + cw <= sy1 - 40:
        for c in range(cols):
            im, _ = cover(_small(cx.tile(k)), cw, cw, _focus(cx.tile(k)))
            xx = sx0 + 12 + c * (cw + gp)
            body.alpha_composite(rounded(question(im, 0.8) if k == 4 else im, 10), (xx, y))
            if k == 1:
                d.rounded_rectangle((xx - 6, y - 6, xx + cw + 6, y + cw + 6), 14, outline=YELLOW + (255,), width=8)
            k += 1
        y += cw + gp
    m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), 74, fill=255)
    body.putalpha(Image.composite(body.getchannel("A"), Image.new("L", (pw, ph), 0), m))
    paste_shadow(cv, body, (px0, py0), angle=-5, offset=(18, 26), blur=26, opacity=190)
    _linetext(cx, cv, (56, 470, 1220, 620), font="Poppins-Black.ttf", bandc=RED, valign="bottom", pad=18, skew=10)
    _bigtext(cx, cv, (56, 640, 1220, H - 44), font="Poppins-Black.ttf")
    return cv


def L_mosaic_wall(cx):
    from PIL import ImageEnhance
    cv = _canvas()
    cols, rows = 6, 5
    tw, th = W // cols, H // rows + 1
    k = 0
    for r in range(rows):
        for c in range(cols):
            im, _ = cover(_small(cx.tile(k)), tw - 6, th - 6, _focus(cx.tile(k)))
            im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.75)).enhance(0.42)
            cv.alpha_composite(im.convert("RGBA"), (c * tw + 3, r * th + 3))
            k += 1
    m, _ = cover(_full(cx.hero), 1040, 585, _focus(cx.hero))
    t = rounded(grade(m), 18, 12)
    paste_shadow(cv, t, ((W - t.size[0]) // 2 + 30, 150), angle=-3, offset=(18, 26), blur=28, opacity=200)
    shade(cv, (0, 700, W, H), "bottom", 240)
    _bigtext(cx, cv, (120, 740, W - 120, H - 36), align="center")
    _linetext(cx, cv, (W // 2 - 760, 22, W // 2 + 760, 150), font="Anton-Regular.ttf", bandc=YELLOW, fill=BLACK, align="center",
              valign="top", pad=14)
    return cv


def L_fanned_cards(cx):
    from PIL import ImageEnhance, ImageFilter
    cv = _canvas()
    hero = _full(cx.hero)
    bg, _ = cover(hero, W, H, _focus(cx.hero))
    cv.alpha_composite(ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(14))).enhance(0.42).convert("RGBA"))
    cw, ch = 400, 534
    pivot, R = (W / 2, 1640), 920
    for ang, k in [(-30, 3), (30, 2), (-15, 1), (15, 0), (0, None)]:
        it = cx.hero if k is None else cx.tile(k)
        im, _ = cover(_full(it) if k is None else _small(it), cw, ch, _focus(it))
        card = rounded(question(im, 0.7) if k == 2 else grade(im), 22, 10)
        a = math.radians(ang)
        ccx, ccy = pivot[0] + R * math.sin(a), pivot[1] - R * math.cos(a)
        paste_shadow(cv, card, (ccx - card.size[0] / 2, ccy - card.size[1] / 2), angle=-ang, offset=(12, 18), blur=20, opacity=170)
    shade(cv, (0, 0, W, 450), "top", 210)
    _linetext(cx, cv, (W // 2 - 760, 24, W // 2 + 760, 150), font="Bangers-Regular.ttf", bandc=RED, align="center", valign="top", pad=12)
    _bigtext(cx, cv, (160, 158, W - 160, 440), font="Bangers-Regular.ttf", align="center", valign="center")
    return cv


def _xs(side, x0, x1):
    """a box's x range on the words' side (mirrored for the right)"""
    return (x0, x1) if side == "left" else (W - x1, W - x0)


def L_cinematic(cx):
    from PIL import Image, ImageOps
    cv = _canvas((0, 0, 0))
    hero = _full(cx.hero)
    bar = 108
    pic, tr = cover(hero, W, H - 2 * bar, _focus(cx.hero), at=(0.66, 0.45))
    side = _words_side(cx.hero, tr, hero.size)
    if side == "right":
        pic, tr = cover(hero, W, H - 2 * bar, _focus(cx.hero), at=(0.34, 0.45))
    pic = grade(pic, 1.1, 1.14)
    pic = Image.blend(pic, ImageOps.colorize(pic.convert("L"), black=(6, 24, 32), mid=(118, 128, 126), white=(255, 214, 160)), 0.32)
    cv.alpha_composite(pic.convert("RGBA"), (0, bar))
    a, b = _xs(side, 0, 1180)
    shade(cv, (a, bar, b, H - bar), side, 215)
    det = _detail_on(cx.hero, (tr[0], tr[1], tr[2] - bar), hero.size) if cx.detail_ok else None
    lo, hi = _xs(side, 0, 1150)
    if det and not (lo <= det[0] <= hi) and bar + 40 < det[1] < H - bar - 40:
        ring(cv, det[0], det[1], det[2])
    x0, x1 = _xs(side, 70, 1120)
    _linetext(cx, cv, (x0, bar + 50, x1, bar + 190), font="Oswald-Bold.ttf", valign="top", align=side)
    _bigtext(cx, cv, (x0, bar + 230, x1, H - bar - 40), font="BebasNeue-Regular.ttf", align=side)
    return cv


def L_magazine(cx):
    from PIL import ImageDraw
    cv = _canvas()
    hero = _full(cx.hero)
    pic, _ = cover(hero, W, H, _focus(cx.hero), at=(0.5, 0.58))
    cv.alpha_composite(grade(pic).convert("RGBA"))
    shade(cv, (0, 0, W, 460), "top", 215)
    shade(cv, (0, 760, W, H), "bottom", 150)
    big, line = cx.texts()
    if big and line:
        r = draw_text(cv, (60, 22, W - 60, 300), line, "AbrilFatface-400.ttf", fill=WHITE, align="center", valign="top", max_lines=1,
                      stroke_k=0.02, shadow=0.7)
        cx.read["line"] = r["line_px"]
        lines, path, size, _sw, hs = fit_text(big, "Anton-Regular.ttf", 820, 300, 2, 0.0)    # the cover's yellow sticker, sized by its words
        f = _font(path, size)
        tw = max(f.getbbox(ln)[2] - f.getbbox(ln)[0] for ln in lines)
        th = sum(hs) + int(size * 0.10) * (len(lines) - 1)
        pad = 34
        bx1, by1 = W - 60, H - 56
        bx0, by0 = bx1 - tw - 2 * pad, by1 - th - 2 * pad
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle((bx0 + 12, by0 + 16, bx1 + 12, by1 + 16), 26, fill=(0, 0, 0, 130))
        d.rounded_rectangle((bx0, by0, bx1, by1), 26, fill=YELLOW + (255,), outline=BLACK, width=8)
        r2 = draw_text(cv, (bx0 + pad, by0 + pad, bx1 - pad, by1 - pad), big, "Anton-Regular.ttf", fill=BLACK, stroke=None, shadow=0,
                       align="center", valign="center", max_lines=2)
        cx.read["big"] = r2["line_px"]
    else:
        r = draw_text(cv, (60, 22, W - 60, 380), big or line or "", "AbrilFatface-400.ttf", fill=WHITE, align="center", valign="top",
                      max_lines=2, stroke_k=0.02, shadow=0.7)
        cx.read["big"] = r["line_px"]
    return cv


def L_neon(cx):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    cv = _canvas()
    hero = _full(cx.hero)
    bg, _ = cover(hero, W, H, _focus(cx.hero), at=(0.3, 0.45))
    cv.alpha_composite(ImageEnhance.Brightness(grade(bg, 1.3, 1.1)).enhance(0.55).convert("RGBA"))
    tint = Image.new("RGBA", (W, H), (255, 0, 170, 0))
    tint.putalpha(_grad(W, H, 0, 84, True))
    cv.alpha_composite(tint)
    shade(cv, (0, 0, 1120, H), "left", 160, (10, 0, 30))
    for k, ((x, y, ang), col) in enumerate(zip([(1060, 60, 6), (1350, 390, -5), (1070, 700, 4)],
                                                [(0, 240, 255), (255, 40, 200), (255, 230, 0)])):
        im, _ = cover(_small(cx.tile(k)), 500, 281, _focus(cx.tile(k)))
        t = rounded(question(im) if k == 1 else grade(im, 1.3), 16, 8, col)
        glow = Image.new("RGBA", (t.size[0] + 120, t.size[1] + 120), tuple(col) + (0,))
        gm = Image.new("L", glow.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle((60, 60, 60 + t.size[0], 60 + t.size[1]), 22, fill=230)
        glow.putalpha(gm.filter(ImageFilter.GaussianBlur(26)))
        g2 = glow.rotate(ang, resample=Image.BICUBIC, expand=True)
        _alpha_any(cv, g2, x + t.size[0] / 2 - g2.size[0] / 2, y + t.size[1] / 2 - g2.size[1] / 2)
        paste_shadow(cv, t, (x, y), angle=ang, offset=(0, 0), blur=4, opacity=60)
    _linetext(cx, cv, (60, 90, 1040, 230), font="RussoOne-Regular.ttf", fill=WHITE, glow=(0, 230, 255), valign="top")
    _bigtext(cx, cv, (60, 470, 1040, H - 60), font="RussoOne-Regular.ttf", glow=(255, 40, 200), fill=WHITE, accent=(255, 240, 120))
    return cv


def _circle_pic(cv, im, center, R):
    """a picture in a circle with the white + red rings (the ? callout)"""
    from PIL import Image, ImageDraw
    m = Image.new("L", (2 * R, 2 * R), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
    im = im.convert("RGBA")
    im.putalpha(m)
    cx0, cy0 = center
    _alpha_any(cv, im, cx0 - R, cy0 - R)
    d = ImageDraw.Draw(cv)
    d.ellipse((cx0 - R - 4, cy0 - R - 4, cx0 + R + 4, cy0 + R + 4), outline=WHITE, width=14)
    d.ellipse((cx0 - R - 14, cy0 - R - 14, cx0 + R + 14, cy0 + R + 14), outline=RED, width=9)


def L_zoom_reveal(cx):
    cv = _canvas()
    hero = _full(cx.hero)
    det0 = cx.hero.get("detail") if cx.detail_ok else None
    pic, tr = cover(hero, W, H, _focus(cx.hero), at=(0.64, 0.5))
    side = _words_side(cx.hero, tr, hero.size)
    if side == "right":
        pic, tr = cover(hero, W, H, _focus(cx.hero), at=(0.36, 0.5))
    cv.alpha_composite(grade(pic).convert("RGBA"))
    a, b = _xs(side, 0, 1000)
    shade(cv, (a, 0, b, H), side, 200)
    x0, x1 = _xs(side, 56, 940)
    words = [(x0 - 20, 0, x1 + 20, 360), (x0 - 20, H - 270, x1 + 20, H)]
    det = _detail_on(cx.hero, tr, hero.size) if det0 else None
    if det and any(bx0 <= det[0] <= bx1 and by0 <= det[1] <= by1 for bx0, by0, bx1, by1 in words):
        det = None                                      # the detail would sit under the words: the ? callout instead
    R = 250
    c = _place_mag((det[0], det[1]), det[2], R, (0, 0, W, H), avoid=words) if det else None
    if det and c:
        ring(cv, det[0], det[1], det[2], width=12)
        magnifier(cv, hero, det0, c, R)
        arrow(cv, _toward(c, (det[0], det[1]), R + 24), _toward((det[0], det[1]), c, det[2] + 16), RED, 18)
    else:                                               # no detail to show: the next picture, blurred, in a circle with a ? (curiosity)
        r2 = 215
        im, _ = cover(_small(cx.tile(0)), 2 * r2, 2 * r2, _focus(cx.tile(0)))
        _circle_pic(cv, question(im, 0.8), ((x0 + x1) // 2, 600), r2)
    _bigtext(cx, cv, (x0, 40, x1, 340), valign="top", align=side)
    _linetext(cx, cv, (x0, H - 300, x1, H - 46), bandc=RED, valign="bottom", pad=22, skew=12, align=side, max_lines=2)
    return cv


LOOKS = {"split_grid": L_split_grid, "polaroids": L_polaroids, "film_strip": L_film_strip, "phone_gallery": L_phone_gallery,
         "mosaic_wall": L_mosaic_wall, "fanned_cards": L_fanned_cards, "cinematic": L_cinematic, "magazine": L_magazine, "neon": L_neon,
         "zoom_reveal": L_zoom_reveal}
WANTS_DETAIL = ("zoom_reveal", "split_grid", "cinematic")


# ------------------------------------------------------------------------------------------------ making them
def _by_id(items, ids):
    m = {it["id"]: it for it in items}
    out = []
    for i in ids:
        k = str(i).strip()
        k = k if re.match(r"^[sf]\d", k) else f"s{k}"
        if k not in m:
            raise MakeError(f"No picture {k} in this video's pool (pool.jpg shows the ids).")
        out.append(m[k])
    return out


def _render(spec, items_by_id):
    hero = dict(items_by_id[spec["hero"]])
    if spec.get("detail") is not None:
        hero["detail"] = spec["detail"] or None
    tiles = [items_by_id[t] for t in spec["tiles"] if t in items_by_id] or [hero]
    cx = Ctx(hero, tiles, spec.get("big"), spec.get("line"), detail_ok=spec.get("detail") is not False)
    cv = LOOKS[spec["layout"]](cx)
    vignette(cv, 0.3)
    return cv.convert("RGB"), cx.read


def _readable(read):
    """the big words at YouTube's up-next size (168 px wide) and the smaller line at the home feed size (360 px wide)"""
    big, line = read.get("big"), read.get("line")
    bpx = round(big * SIDEBAR_W / W, 1) if big else None
    lpx = round(line * HOME_W / W, 1) if line else None
    return (bpx is None or bpx >= MIN_BIG_PX) and (lpx is None or lpx >= MIN_LINE_PX), {"big_px": bpx, "line_px": lpx}


def _label_font(size):
    p = os.path.join(FONTS, "Inter.ttf")
    return _font(p, size) if os.path.isfile(p) else _font(os.path.join(FONTS, "Anton-Regular.ttf"), size)


def _sheet(slug, specs, out):
    from PIL import Image, ImageDraw
    tw, th, pad, cap = 640, 360, 14, 34
    cols = 2
    rows = max(1, math.ceil(len(specs) / cols))
    img = Image.new("RGB", (pad + cols * (tw + pad), pad + rows * (th + cap + pad)), (12, 12, 16))
    d, f = ImageDraw.Draw(img), _label_font(20)
    for i, sp in enumerate(specs):
        try:
            pic = Image.open(os.path.join(folder(slug), sp["file"])).convert("RGB")
        except Exception:                               # noqa: BLE001
            continue
        x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + cap + pad)
        img.paste(pic.resize((tw, th), Image.LANCZOS), (x, y + cap))
        flag = "" if sp.get("reads", True) else "   SMALL WORDS"
        d.text((x, y + 6), f"#{sp['n']}  {LAYOUT_NAMES.get(sp['layout'], sp['layout'])}  -  hero {sp['hero']}{flag}", font=f,
               fill=(255, 210, 63) if flag else (235, 235, 235))
    return _save_img(img, out, 86)


def _feed(slug, specs, out):
    """every thumbnail at YouTube's sizes: the home feed (360x202) and the up-next column (168x94), on a dark YouTube-like page"""
    from PIL import Image, ImageDraw
    pad, hw, hh, sw_, sh_ = 22, 360, 202, 168, 94
    cols = 5
    rows = max(1, math.ceil(len(specs) / cols))
    top = pad + rows * (hh + 74)
    up_rows = math.ceil(len(specs) / 2)
    img = Image.new("RGB", (pad + cols * (hw + pad), top + 40 + up_rows * (sh_ + 16) + pad), (15, 15, 15))
    d, f = ImageDraw.Draw(img), _label_font(15)
    corner = rounded(Image.new("RGB", (hw, hh)), 10).getchannel("A")
    for i, sp in enumerate(specs):
        try:
            pic = Image.open(os.path.join(folder(slug), sp["file"])).convert("RGB")
        except Exception:                               # noqa: BLE001
            continue
        x, y = pad + (i % cols) * (hw + pad), pad + (i // cols) * (hh + 74)
        img.paste(pic.resize((hw, hh), Image.LANCZOS), (x, y), corner)
        d.text((x, y + hh + 8), f"#{sp['n']}", font=f, fill=(255, 210, 63))
        d.rounded_rectangle((x + 34, y + hh + 10, x + hw - 40, y + hh + 24), 6, fill=(58, 58, 58))
        d.rounded_rectangle((x + 34, y + hh + 32, x + hw - 140, y + hh + 44), 6, fill=(44, 44, 44))
        ux, uy = pad + (i % 2) * (sw_ + 420), top + 40 + (i // 2) * (sh_ + 16)
        img.paste(pic.resize((sw_, sh_), Image.LANCZOS), (ux, uy))
        d.text((ux + sw_ + 12, uy + 4), f"#{sp['n']}", font=f, fill=(255, 210, 63))
        d.rounded_rectangle((ux + sw_ + 12, uy + 30, ux + sw_ + 360, uy + 42), 5, fill=(58, 58, 58))
        d.rounded_rectangle((ux + sw_ + 12, uy + 52, ux + sw_ + 280, uy + 62), 5, fill=(44, 44, 44))
    d.text((pad, top + 10), "up next / sidebar size (168 x 94)", font=f, fill=(150, 150, 150))
    return _save_img(img, out, 86)


def _pool_sheet(items, out):
    from PIL import Image, ImageDraw
    tw, th, pad, cap = 320, 180, 10, 26
    cols = 6
    items = items[:24]
    rows = max(1, math.ceil(len(items) / cols))
    img = Image.new("RGB", (pad + cols * (tw + pad), pad + rows * (th + cap + pad)), (12, 12, 16))
    d, f = ImageDraw.Draw(img), _label_font(15)
    for i, it in enumerate(items):
        try:
            pic = _small(it)
        except Exception:                               # noqa: BLE001
            pic = None
        if pic is None:
            continue
        x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + cap + pad)
        img.paste(cover(pic, tw, th)[0], (x, y + cap))
        tag = ("  face" if it.get("faces") else "") + ("  detail" if it.get("detail") else "")
        d.text((x, y + 4), f"{it['id']}  {it.get('score', 0):.2f}{tag}", font=f, fill=(255, 210, 63) if it.get("detail") else (225, 225, 225))
        dt = it.get("detail")
        if dt:                                          # where the circle goes
            cw_, ch_ = pic.size
            s = max(tw / cw_, th / ch_)
            ox, oy = (cw_ * s - tw) / 2, (ch_ * s - th) / 2
            r = max(6, dt["r"] * ch_ * s)
            px, py = x + dt["x"] * cw_ * s - ox, y + cap + dt["y"] * ch_ * s - oy
            d.ellipse((px - r, py - r, px + r, py + r), outline=(232, 32, 42), width=3)
    return _save_img(img, out, 84)


def _assets(slug, heroes):
    d = os.path.join(folder(slug), "assets")
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        try:
            os.remove(os.path.join(d, f))
        except OSError:
            pass
    out = []
    for k, it in enumerate(heroes[:4], 1):
        try:
            p = os.path.join(d, f"{k}_{it['id']}.jpg")
            _full(it).save(p, quality=92)
            out.append(p)
        except Exception:                               # noqa: BLE001
            continue
    return out


def make(slug, n=10, words=None, big=None, no_big=False, only=None, hero=None, tiles=None, layout=None, detail=None, fresh=False,
         say=print):
    """Rona Studio's thumbnails -> {dir, specs, made, sheet, feed, pool, notes, big, words, kind}"""
    TH = _th()
    if not TH._safe_slug(slug) or not os.path.isdir(os.path.join(PROJ, slug)):
        raise MakeError(f"No project called {slug}.")
    m = re.fullmatch(r"(.+)_p\d+", slug)
    if m and os.path.isdir(os.path.join(PROJ, m.group(1))):
        raise MakeError(f"{slug} is a render part - use the video's own project: {m.group(1)}")
    if TH._vertical(slug):
        raise MakeError(f"{slug} is a vertical (9:16) video: the Shorts feed shows the video itself (pick a cover frame in the YouTube app).")
    if layout and layout not in LOOKS:
        raise MakeError(f"No look called {layout} - one of: {', '.join(LAYOUTS)}.")
    with _LOCK:
        t0 = time.time()
        d = folder(slug)
        os.makedirs(d, exist_ok=True)
        spath = os.path.join(d, "spec.json")
        old = _j(spath, {}) or {}
        pl = pool(slug, fresh=fresh, say=say)
        items_by_id = {it["id"]: it for it in pl["items"]}
        notes = []
        if only:
            specs = old.get("specs") or []
            if not specs:
                raise MakeError("No thumbnails made for this video yet - run make without --only first.")
            for it in pl["items"]:                      # the scores / details the full run found
                it.update((old.get("ranked") or {}).get(it["id"]) or {})
            want_n = [int(x) for x in only]
            bad = [x for x in want_n if not 1 <= x <= len(specs)]
            if bad:
                raise MakeError(f"There is no thumbnail {bad[0]} (1-{len(specs)}).")
            bg0, ws0 = old.get("big"), old.get("words") or ["", ""]
            new_words = words is not None or big is not None or no_big
            if new_words:
                bg0, ws0, nt = derive_words(slug, big if big is not None else (None if no_big else bg0), words or "|".join(ws0), no_big)
                notes += nt
            for x in want_n:
                sp = specs[x - 1]
                if hero:
                    sp["hero"] = _by_id(pl["items"], [hero])[0]["id"]
                    sp["detail"] = None
                if tiles:
                    sp["tiles"] = [it["id"] for it in _by_id(pl["items"], tiles)]
                if layout:
                    sp["layout"] = layout
                if detail is not None:
                    sp["detail"] = detail
                if new_words:
                    sp["big"], sp["line"] = bg0, ws0[(x - 1) % 2]
            old.update(big=bg0, words=ws0)
            todo = [specs[x - 1] for x in want_n]
        else:
            bg, ws, nt = derive_words(slug, big, words, no_big)
            notes += nt
            k = TH.make_prompt(slug)
            thumb = (k.get("source") or {}).get("thumb") or ""
            cm = re.search(r"(?i)circle\s*:\s*(.+)$", thumb)
            scene = thumb.split("|")[2] if thumb.count("|") >= 2 else ""
            want = [(1.0, _toks(scene)), (0.8, _toks(" ".join(ws + [bg or ""]))), (0.5, _toks((k.get("source") or {}).get("title") or ""))]
            t1 = time.time()
            heroes, rest, nt, checked = choose(pl, want, pl.get("game"), cm.group(1).strip() if cm else "", scene_words(thumb))
            say(f"[thumbs] picked the pictures in {time.time() - t1:.0f} s (heroes {', '.join(h['id'] for h in heroes)})")
            notes += nt
            if hero:
                h0 = _by_id(pl["items"], [hero])[0]
                heroes = [h0] + [h for h in heroes if h["id"] != h0["id"]]
            if tiles:
                pick = _by_id(pl["items"], tiles)
                rest = pick + [t for t in rest if t["id"] not in {p["id"] for p in pick}]
            ranked = {it["id"]: {k2: it[k2] for k2 in ("score", "unsafe", "gun", "person", "closeup", "scene", "detail", "subj") if k2 in it}
                      for it in heroes + rest}
            for it in pl["items"]:
                it.update(ranked.get(it["id"]) or {})
            items_by_id = {it["id"]: it for it in pl["items"]}
            with_det = [h for h in heroes if h.get("detail")]
            looks = ([layout] * n) if layout else LAYOUTS[:max(1, min(n, len(LAYOUTS)))]
            hero_ids = {h["id"] for h in heroes}
            others_all = [t["id"] for t in rest if t["id"] not in hero_ids] or [h["id"] for h in heroes]
            specs = []
            for i, lk in enumerate(looks):
                h = heroes[i % len(heroes)]
                if lk in WANTS_DETAIL and with_det and not hero:
                    h = with_det[WANTS_DETAIL.index(lk) % len(with_det)]
                others = [x for x in others_all if x != h["id"]] or [h["id"]]
                off = (i * 5) % len(others)
                specs.append({"n": i + 1, "layout": lk, "hero": h["id"], "tiles": (others[off:] + others[:off])[:30], "big": bg,
                              "line": ws[i % 2], "detail": None})
            old = {"slug": slug, "big": bg, "words": ws, "specs": specs, "ranked": ranked, "game": pl.get("game"), "kind": pl.get("kind"),
                   "checked": checked}
            todo = specs
            for f in os.listdir(d):                     # the old set goes (only this maker's own files)
                if re.fullmatch(r"\d\d_[a-z_]+\.jpg", f):
                    try:
                        os.remove(os.path.join(d, f))
                    except OSError:
                        pass
            _pool_sheet(heroes + [t for t in rest if t["id"] not in hero_ids], os.path.join(d, "pool.jpg"))
            _assets(slug, heroes)
        t2 = time.time()
        for sp in todo:                                 # one after another: FreeType fonts are not shared between threads
            im, read = _render(sp, items_by_id)
            ok, px = _readable(read)
            name = f"{sp['n']:02d}_{sp['layout']}.jpg"
            for f in os.listdir(d):                     # an --only re-make with another look replaces its old file
                if f.startswith(f"{sp['n']:02d}_") and f.endswith(".jpg") and f != name:
                    try:
                        os.remove(os.path.join(d, f))
                    except OSError:
                        pass
            _p, size, _q = TH.save_jpg(im, os.path.join(d, name))
            sp.update(file=name, reads=ok, read_px=px, kb=size // 1024)
        say(f"[thumbs] drew {len(todo)} in {time.time() - t2:.0f} s")
        old["made"] = time.time()
        _w(spath, old)
        specs = old["specs"]
        sheet = _sheet(slug, specs, os.path.join(d, "sheet.jpg"))
        feed = _feed(slug, specs, os.path.join(d, "feed.jpg"))
        small = [sp["n"] for sp in specs if not sp.get("reads", True)]
        if small:
            notes.append(f"words small in YouTube's feed on #{', #'.join(str(x) for x in small)} - shorter words (--words) read bigger")
        if not only and not any((items_by_id.get(sp["hero"]) or {}).get("detail") for sp in specs):
            notes.append("no detail circle: the edit has no zoom / ring device and SigLIP found nothing that clearly stands out - LOOK at "
                         "pool.jpg and give one with --only 10 --hero <id> --detail x,y,r (pixels of that picture at 1920x1080)")
        say(f"[thumbs] {len(todo)} thumbnail(s) in {time.time() - t0:.0f} s")
        return {"dir": d, "specs": specs, "made": [sp["n"] for sp in todo], "sheet": sheet, "feed": feed, "pool": os.path.join(d, "pool.jpg"),
                "notes": notes, "big": old.get("big"), "words": old.get("words"), "kind": pl.get("kind"), "checked": old.get("checked", True)}


def use(slug, n):
    """thumbnail n -> out/thumbnail/reaper_<n>.jpg (Your thumbnails on the page + the feed check among the niche winners)"""
    TH = _th()
    sp = (_j(os.path.join(folder(slug), "spec.json"), {}) or {}).get("specs") or []
    try:
        n = int(n)
    except (TypeError, ValueError):
        raise MakeError("Give the thumbnail's number (1-10).") from None
    if not 1 <= n <= len(sp):
        raise MakeError(f"There is no thumbnail {n} - make them first (python -m studio.thumbnail make {slug}).")
    src = os.path.join(folder(slug), sp[n - 1].get("file") or "")
    if not os.path.isfile(src):
        raise MakeError(f"Thumbnail {n} is missing - make them again.")
    dst = os.path.join(TH.folder(slug), f"reaper_{n}.jpg")
    tmp = dst + f".{os.getpid()}.tmp"
    shutil.copyfile(src, tmp)
    _replace(tmp, dst)
    TH.feed_quiet(slug)
    return dst


def page_items(slug):
    """Rona Studio's thumbnails of a video for the page -> {items: [{n, layout, url, kb, reads}], sheet, feed} or None"""
    from urllib.parse import quote
    sp = (_j(os.path.join(folder(slug), "spec.json"), {}) or {}).get("specs") or []

    def url(name):
        p = os.path.join(folder(slug), name)
        return f"/media/{quote(slug)}/out/thumbnail/{SUB}/{quote(name)}?v={int(os.path.getmtime(p))}" if name and os.path.isfile(p) else None
    out = [{"n": s["n"], "layout": s["layout"], "kb": s.get("kb"), "reads": s.get("reads", True), "url": url(s.get("file"))}
           for s in sp if url(s.get("file"))]
    return {"items": out, "sheet": url("sheet.jpg"), "feed": url("feed.jpg")} if out else None


def cli(a):
    """python -m studio.thumbnail make ... (thumbnail.main hands its arguments over)"""
    TH = _th()
    words, big, only, hero, tiles, layout, det = (TH._arg(a, f) for f in ("--words", "--big", "--only", "--hero", "--tiles", "--layout",
                                                                         "--detail"))
    n = TH._arg(a, "--n", "10")
    flags = {f for f in ("--no-big", "--no-detail", "--fresh") if f in a}
    a = [x for x in a if x not in flags]
    if not a:
        raise MakeError("make needs a project slug.")
    slug = a[0]
    try:
        n = max(1, min(10, int(n)))
    except ValueError:
        n = 10
    only_l = [x for x in re.split(r"[,\s]+", only or "") if x.strip()] or None
    if only_l and not all(x.isdigit() for x in only_l):
        raise MakeError("--only takes thumbnail numbers: --only 3 or --only 3,7")
    detail = False if "--no-detail" in flags else None
    if det:
        try:
            v = [float(x) for x in det.split(",")]
            assert len(v) in (2, 3)
        except (ValueError, AssertionError):
            raise MakeError("--detail takes x,y or x,y,r (pixels of the hero picture at 1920x1080).") from None
        hero_id = hero
        if not hero_id and only_l:
            sp = (_j(os.path.join(folder(slug), "spec.json"), {}) or {}).get("specs") or []
            hero_id = sp[int(only_l[0]) - 1]["hero"] if sp and 1 <= int(only_l[0]) <= len(sp) else None
        if not hero_id:
            raise MakeError("--detail needs --hero <id> (or --only N: that thumbnail's hero).")
        it = _by_id(pool(slug)["items"], [hero_id])[0]
        detail = _frame_to_src({"x": v[0], "y": v[1], "r": v[2] if len(v) == 3 else 70.0, "how": "claude"}, it.get("w") or W, it.get("h") or H)
    r = make(slug, n=n, words=words, big=big, no_big="--no-big" in flags, only=only_l, hero=hero,
             tiles=[x for x in (tiles or "").split(",") if x.strip()] or None, layout=layout, detail=detail, fresh="--fresh" in flags)
    print(f"WORDS  big: \"{r['big'] or '-'}\"   wordings: \"{r['words'][0]}\" | \"{r['words'][1]}\"   (pictures: "
          f"{'the plan media' if r['kind'] == 'plan' else 'frames of the finished video'})")
    for sp in r["specs"]:
        rp = sp.get("read_px") or {}
        print(f" {'*' if sp['n'] in r['made'] else ' '}{sp['n']:>2}  {LAYOUT_NAMES.get(sp['layout'], sp['layout']):<20} hero {sp['hero']:<7} "
              f"\"{sp.get('line') or ''}\"  {sp.get('kb', 0)} KB  "
              + ("reads in the feed" if sp.get("reads", True) else f"SMALL in the feed (big words {rp.get('big_px')} px at up-next size, the line "
                                                         f"{rp.get('line_px')} px at home size)"))
    for x in r["notes"]:
        print(f"NOTE  {x}")
    rel = lambda p: os.path.relpath(p, ROOT).replace("\\", "/")
    print(f"folder: {rel(r['dir'])}")
    print(f"sheet:  {rel(r['sheet'])}   <- LOOK at it (all of them, numbered)")
    print(f"feed:   {rel(r['feed'])}    <- each one at YouTube's sizes: the words must still read")
    print(f"pool:   {rel(r['pool'])}    <- the best pictures with their ids (--hero / --tiles); a red circle = a detail found")
    print(f"NEXT: LOOK at the sheet and the feed; change one in seconds: python -m studio.thumbnail make {slug} --only 3 [--hero s123] "
          f"[--words \"A|B\"] [--big \"...\"] [--layout neon] [--detail x,y,r]; the member's pick: python -m studio.thumbnail use {slug} <N> "
          f"(it shows under Your thumbnails on the page).")
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    try:
        sys.exit(cli(sys.argv[1:]))
    except MakeError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
