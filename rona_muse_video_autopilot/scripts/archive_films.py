"""Archive films for the review's misses: free film footage from the Internet Archive (public domain / CC BY), Wikimedia
Commons video and NASA, picked by Rona's own picture check (SigLIP), cut into the shot.

  python3 archive_films.py <ID> --root <$WORK/rona> [--max 40] [--min 0.3] [--ids 3,7]
  -> {"filled": [ids], "left": [ids], "tried": N, ...}

Why: the third Muse test (a 1919 topic) left 89 of 113 shots weak. YouTube has little footage of old events that can be
downloaded, and the redo searched YouTube again for hours. Old newsreels and educational films live on archive.org, Commons
and NASA, free to reuse. This step runs after the first review, before redo-pick: the shots it fills skip the redo and go to
the 2nd look with the redo's shots, so a reviewer still judges every clip.

How a shot is filled: its reviewer's search words and its own searches go to the three sites (free licences only: public
domain, CC0, CC BY - never share-alike, non-commercial or no-derivatives, which a monetised video cannot use). Each film found
gets up to FRAMES frames sampled over the network (never the whole film). The picture check scores every frame against what
the shot must show; the best frame over all films wins if it scores at least --min (Rona's own library floor, 0.3) and beats
the shot's old clip. A piece of the film around that frame, a little longer than the shot (no clip that runs out and
freezes), is cut, its black bars cropped, filled to 1920x1080 and written as media/shot_<id>_ia.mp4; sources.json gets the
film's page, author and licence (CREDITS.md lists it). One moment of a film is used once a video.

Resumes: review/archive.json keeps every shot tried, so a run killed by a restart goes on where it stopped.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import USER_AGENT, StepError, download, http, log, main_wrap  # noqa: E402

FRAMES = 10            # frames sampled per film (a frame is one small ranged read of the film)
TRY_CUTS = 3           # the most moments cut for one shot (the best one can be a still or fail to cut)
FILMS_PER_SHOT = 4     # the most new films looked at per shot (films found for earlier shots are scored too, free)
MIN_MATCH = 0.3        # = Rona's smartlib.FLOOR / review.FILL_MIN: below it a picture rarely shows the line
BEAT_OLD = 0.05        # a shot with a clip: the film must beat the old clip by this much
PAD = 0.6              # seconds cut beyond the shot's length (the render never runs out of clip)
MIN_W = 400            # old films are often 480p or less; below this they turn to mush at 1080p
FILM_MB = 200          # the biggest film downloaded (whole: WebM cannot be read in pieces over the web, and piece-by-piece reads
                       # trip Wikimedia's rate limit - found in testing)
RUN_MB = 6000          # the most this run downloads in all
FILM_USES = 2          # the most shots one film fills in a video (V0004: 33 fills from 15 films - the same film again and again)
KEEP_SCORE = 0.2       # a film whose best frame scored under this for its shot is deleted at once (re-downloaded if wanted)
STOP = set("the and with from that this into over under about their there where which while what when footage video clip "
           "stock film shot scene view close shows showing photo image picture archival archive historical old".split())
# public domain, CC0, CC BY only (as fetch_media.py): CC BY-SA would make the whole video share-alike; NC and ND forbid a
# monetised edit
IA_LIC = re.compile(r"publicdomain|creativecommons\.org/licenses/by/", re.I)
WIKI_LIC = re.compile(r"^(public domain|pd\b|pd-|cc0|cc[ -]by[ -]?\d|cc[ -]by$)", re.I)
SK = {"tries": 2, "timeout": 40, "fail_fast_429": True}


def detail_texts(shot, miss):
    """what THIS line shows, not the video's subject: the reviewer's fix and the shot's must_show. The fourth Muse test scored
    films for the shot's searches too ("Golden Gate Bridge construction 1930s"), so any film of the bridge passed the picture
    check - and the 2nd look passed 3 of 33, wanting the net, the catwalks, the scaffold fall. Scored for the detail alone, a
    film of the bridge in general no longer wins a line about its safety net."""
    ms = shot.get("must_show_en") or shot.get("must_show")
    ms = ms if isinstance(ms, str) else " ".join(x for x in (ms or []) if isinstance(x, str))
    return list(dict.fromkeys(x.strip() for x in [miss.get("fix"), ms] if isinstance(x, str) and words(x)))[:3]


def without_subject(text, subject):
    """the detail with the subject's own words taken out: "cable spinning on the Golden Gate Bridge catwalk" scored ANY frame of
    the bridge 1.0 (a local test: the opening-day deck won a cable-spinning line); "cable spinning on the catwalk" does not.
    None when nothing but the subject is left"""
    t = str(text or "")
    for w in sorted(set(re.findall(r"[a-z0-9]+", str(subject).lower())), key=len, reverse=True):
        if len(w) >= 3 and w not in STOP:
            t = re.sub(rf"\b{re.escape(w)}\b", " ", t, flags=re.I)
    t = re.sub(r"\s+", " ", re.sub(r"\b(the|of|on|in|at|a)(\s+(the|of|on|in|at|a))+\b", r"\1", t, flags=re.I)).strip(" ,.-")
    return t if words(t) else None


DETAIL_FILLER = set("for was were are has had its his her they them who one two men man some any being been onto".split())


def detail_queries(texts, subject):
    """searches for the line's detail: the detail with the subject ("golden gate bridge safety net"), then the detail alone
    ("safety net workers") - an old film of that kind of work, any bridge, shows it better than the bridge doing nothing"""
    subj = words(subject)
    out = []
    for t in texts:
        core = [w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) >= 3 and w not in STOP and w not in subj
                and w not in DETAIL_FILLER][:4]                      # ("net" is three letters)
        if not core:
            continue
        if subj:
            out.append(" ".join(subj[:3] + core[:2]))
        out.append(" ".join(core))
    return out


def words(q):
    return [w for w in re.findall(r"[a-z0-9]+", str(q).lower()) if len(w) >= 4 and w not in STOP]


def _ua(args):
    """every web input gets the skill's own user agent: Wikimedia answers ffmpeg's default one with 429 (found in testing)"""
    out = []
    for i, x in enumerate(args):
        if x == "-i" and i + 1 < len(args) and str(args[i + 1]).startswith("http"):
            out += ["-user_agent", USER_AGENT]
        out.append(x)
    return out


def ffmpeg(args, timeout=180):
    return subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *_ua(list(args))], capture_output=True, text=True,
                          timeout=timeout, errors="replace")


def probe_dur(src):
    ua = ["-user_agent", USER_AGENT] if str(src).startswith("http") else []
    r = subprocess.run(["ffprobe", "-v", "error", *ua, "-show_entries", "format=duration", "-of", "csv=p=0", src],
                       capture_output=True, text=True, timeout=90)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _num(v):
    """archive.org's length: seconds ("63.4") or a clock ("01:03" / "1:02:03")"""
    s = str(v or "").strip()
    try:
        if ":" in s:
            t = 0.0
            for p in s.split(":"):
                t = t * 60 + float(p)
            return t
        return float(s)
    except ValueError:
        return 0.0


# ---------- sources: each returns [{key, src, title, author, page, license, url, dur, w, h}] ----------

def s_archive(q):
    key = words(q)
    if not key:
        return []
    terms = " ".join(key[:5])
    d = http("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({
        "q": f"({terms}) AND mediatype:(movies) AND (licenseurl:*publicdomain* OR licenseurl:*creativecommons*)",
        "fl[]": ["identifier", "title", "licenseurl", "creator", "year"], "rows": 30, "output": "json"}, doseq=True),
        "archive", **SK)
    res = []
    for doc in (d.get("response") or {}).get("docs", []):
        lic = str(doc.get("licenseurl") or "")
        if not IA_LIC.search(lic):
            continue
        text = f"{doc.get('title', '')}".lower()
        if not any(w in text for w in key[:3]):           # the title names at least one of the main words
            continue
        ident = doc["identifier"]
        try:
            m = http(f"https://archive.org/metadata/{urllib.parse.quote(ident)}", "archive", tries=2, timeout=40)
        except StepError:
            continue
        vids = []
        for f in m.get("files", []):
            name = str(f.get("name", ""))
            if not name.lower().endswith((".mp4", ".m4v", ".mpg", ".mpeg", ".mov", ".mkv", ".ogv", ".webm", ".avi")):
                continue                                     # (old items keep their best copy as MPEG2 .mpeg / .mpg)
            h, w = int(f.get("height") or 0), int(f.get("width") or 0)
            size = int(f.get("size") or 0)
            if size > FILM_MB * 1e6 or (w and w < MIN_W):
                continue
            vids.append((min(h, 1080), name.lower().endswith(".mp4"), -size, f))
        if not vids:
            continue
        f = max(vids, key=lambda v: v[:3])[3]
        md = m.get("metadata") or {}
        res.append({"key": f"ia:{ident}", "src": "archive", "title": str(md.get("title") or doc.get("title") or ident)[:160],
                    "author": str(md.get("creator") or doc.get("creator") or "Internet Archive")[:80],
                    "page": f"https://archive.org/details/{ident}",
                    "license": "Public Domain" if "publicdomain" in lic.lower() else "CC BY " + lic.rstrip("/").split("/")[-1],
                    "license_url": lic, "url": f"https://archive.org/download/{urllib.parse.quote(ident)}/"
                                               f"{urllib.parse.quote(f['name'])}",
                    "dur": _num(f.get("length")), "w": int(f.get("width") or 0), "h": int(f.get("height") or 0)})
        if len(res) >= 4:
            break
    return res


def s_commons(q):
    key = words(q)
    if not key:
        return []
    d = http("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": " ".join(key[:5]) + " filetype:video",
        "gsrnamespace": 6, "gsrlimit": 12, "prop": "videoinfo",
        "viprop": "url|size|mime|extmetadata|derivatives"}), "archive", **SK)
    res = []
    for p in (d.get("query") or {}).get("pages", {}).values():
        v = (p.get("videoinfo") or [{}])[0]
        md = v.get("extmetadata") or {}
        lic = re.sub("<[^>]+>", "", (md.get("LicenseShortName") or {}).get("value", "")).strip()
        if not WIKI_LIC.match(lic) or re.search(r"\bsa\b|nc|nd", lic.lower()):
            continue
        dv = [x for x in v.get("derivatives", []) if x.get("src") and MIN_W <= int(x.get("width") or 0) <= 1920
              and str(x.get("type", "")).startswith(("video/webm", "video/mp4"))]
        if not dv:
            continue
        x = max(dv, key=lambda x: int(x.get("width") or 0))
        author = re.sub("<[^>]+>", "", (md.get("Artist") or {}).get("value", "")).strip()[:80]
        res.append({"key": f"wikiv:{p['pageid']}", "src": "commons", "title": p.get("title", "")[:160],
                    "author": author or "Wikimedia Commons", "page": v.get("descriptionurl"), "license": lic,
                    "url": x["src"], "dur": float(v.get("duration") or 0), "w": int(x.get("width") or 0),
                    "h": int(x.get("height") or 0)})
        if len(res) >= 4:
            break
    return res


def s_nasa(q):
    key = words(q)
    if not key:
        return []
    d = http("https://images-api.nasa.gov/search?" + urllib.parse.urlencode(
        {"q": " ".join(key[:5]), "media_type": "video", "page_size": 10}), "archive", **SK)
    res = []
    for it in (d.get("collection") or {}).get("items", []):
        dat = (it.get("data") or [{}])[0]
        text = (dat.get("title", "") + " " + " ".join(dat.get("keywords", []) or [])).lower()
        if sum(w in text for w in key) < max(1, len(key) // 2):
            continue
        nid = dat.get("nasa_id")
        try:
            m = http(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nid)}", "archive", tries=2)
        except StepError:
            continue
        hrefs = [i.get("href", "") for i in (m.get("collection") or {}).get("items", [])]
        url = next((h for suf in ("~medium.mp4", "~orig.mp4", "~large.mp4") for h in hrefs if h.endswith(suf)), None)
        if not url:
            continue
        res.append({"key": f"nasa:{nid}", "src": "nasa", "title": dat.get("title", "")[:160], "author": "NASA",
                    "page": f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", "license": "Public Domain (NASA)",
                    "url": url.replace("http://", "https://"), "dur": 0.0, "w": 0, "h": 0})
        if len(res) >= 3:
            break
    return res


SOURCES = (("archive", s_archive), ("commons", s_commons), ("nasa", s_nasa))


# ---------- frames and the picture check ----------

class Films:
    """the films found this run: their sampled frames and SigLIP embeddings (each film sampled once, scored for every shot)"""

    def __init__(self, tmp):
        self.tmp, self.by_key, self.searched, self.dead, self.mb = Path(tmp), {}, {}, set(), 0.0
        self.net_fail = 0                     # searches that failed on the network (not "nothing found")
        from studio import gate
        self.gate = gate
        self.M = gate._load()
        if not self.M:
            raise StepError("archive", "the picture check is not available (run `rona_engine.py deps --gate on`): without "
                            "it the archive step cannot tell a fitting moment from a random one", retry=False)

    def search(self, q):
        return self.search_many([q])

    def search_many(self, qs):
        """every query on every site at the same time (V0005: one search after another, with network timeouts, let the
        40-minute find try only 11 of 40 shots); the results in the queries' order"""
        jobs = [(name, fn, q, (name, " ".join(words(q)[:5]))) for q in qs for name, fn in SOURCES]
        todo = [j for j in jobs if j[3] not in self.searched]

        def one(j):
            name, fn, q, k = j
            try:
                return k, fn(q), None
            except Exception as e:            # one site failing never stops the others
                return k, None, f"[archive] {name} search '{q[:50]}' failed: {str(e)[:120]}"
        if todo:
            with ThreadPoolExecutor(min(6, len(todo))) as ex:
                for k, res, err in ex.map(one, todo):
                    if err:
                        log(err)
                        self.net_fail += 1    # (not cached: a later shot asks again)
                    else:
                        self.searched[k] = res
        out = []
        for j in jobs:
            out += self.searched.get(j[3], [])
        return out

    def prefetch(self, cands):
        """download the films not on disk yet, 3 at a time (sampling and the picture check then run one by one)"""
        new = [c for c in cands if c["key"] not in self.by_key and c["key"] not in self.dead and not c.get("path")]
        if len(new) > 1:
            with ThreadPoolExecutor(3) as ex:
                list(ex.map(self.fetch, new))

    def fetch(self, c):
        """the film's file on disk (downloaded whole once) or None"""
        p = c.get("path")
        if p and Path(p).exists():
            return p
        if self.mb > RUN_MB:
            return None
        ext = os.path.splitext(urllib.parse.urlsplit(c["url"]).path)[1][:6] or ".mp4"
        dest = self.tmp / (re.sub(r"[^\w]", "_", c["key"])[:80] + ext)
        try:
            download(c["url"], dest, "archive", max_mb=FILM_MB, timeout=180, tries=3)
        except Exception as e:                # noqa: BLE001 - one film, never the run
            log(f"[archive] '{c['title'][:50]}' not downloaded: {str(e)[:100]}")
            return None
        self.mb += dest.stat().st_size / 1e6
        c["path"] = str(dest)
        return c["path"]

    def drop(self, c):
        """free the disk: the film's file goes (its frames' embeddings stay)"""
        p = c.get("path")
        if p:
            Path(p).unlink(missing_ok=True)
            c["path"] = None
            if c["key"] in self.by_key:
                self.by_key[c["key"]]["path"] = None

    def _grab(self, url, t, i, key):
        p = self.tmp / f"{re.sub(r'[^\w]', '_', key)[:60]}_{i}.jpg"
        r = ffmpeg(["-ss", f"{t:.2f}", "-i", url, "-frames:v", "1", "-vf", "scale=448:-2", "-q:v", "4", str(p)], timeout=60)
        if r.returncode or not p.exists() or p.stat().st_size < 2000:
            return None
        from PIL import Image, ImageStat
        im = Image.open(p).convert("RGB")
        if ImageStat.Stat(im.convert("L")).mean[0] < 22:     # black / near-black: a fade, a leader
            return None
        return (t, im)

    def sample(self, c):
        """c's frames + embeddings (cached); False when it cannot be read"""
        if c["key"] in self.by_key:
            return self.by_key[c["key"]]
        if c["key"] in self.dead:
            return False
        src = self.fetch(c)
        dur = probe_dur(src) if src else 0.0
        if dur < 4:
            self.dead.add(c["key"])
            self.drop(c)
            return False
        c["dur"] = dur
        lo, hi = dur * 0.06, dur * 0.94                      # skip the title cards and the end credits
        ts = [lo + (hi - lo) * (i + 0.5) / FRAMES for i in range(FRAMES)]
        with ThreadPoolExecutor(4) as ex:
            got = [g for g in ex.map(lambda a: self._grab(src, a[1], a[0], c["key"]), enumerate(ts)) if g]
        if len(got) < 2:
            self.dead.add(c["key"])
            self.drop(c)
            return False
        import torch
        M = self.M
        with torch.no_grad():
            e = torch.nn.functional.normalize(
                M["m"].get_image_features(**M["p"](images=[im for _, im in got], return_tensors="pt")).float(), dim=-1)
        self.by_key[c["key"]] = {**c, "ts": [t for t, _ in got], "emb": e}
        return self.by_key[c["key"]]

    def scores(self, film, texts):
        """the picture check's score of each of the film's frames for these wordings (the gate's own prompts and maths)"""
        import torch
        prompts = ["a photo of " + t.strip().lower() for t in texts if t and t.strip()]
        txt = self.gate._text_emb(self.M, prompts)
        m = self.M["m"]
        lg = film["emb"] @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())
        return [round(float(v), 4) for v in torch.sigmoid(lg).max(dim=1).values]


# ---------- the cut ----------

def cut(films, film, t, need, dest):
    """the piece of film around t, `need` seconds long, bars cropped, filled to 1920x1080 30 fps -> (start, length) or None"""
    src = films.fetch(film)
    if not src:
        return None
    dur = film["dur"]
    if dur < need:
        return None
    start = min(max(0.0, t - need / 2), dur - need - 0.1)
    raw = dest.with_suffix(".raw.mp4")
    r = ffmpeg(["-ss", f"{start:.2f}", "-i", src, "-t", f"{need:.2f}", "-an", "-c:v", "libx264", "-preset",
                "ultrafast", "-crf", "16", str(raw)], timeout=600)
    if r.returncode or not raw.exists():
        return None
    try:
        cd = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-vf", "cropdetect=24:2:0", "-f", "null", "-"],
                            capture_output=True, text=True, errors="replace", timeout=300).stderr
        crops = re.findall(r"crop=(\d+:\d+:\d+:\d+)", cd)
        crop = max(set(crops), key=crops.count) if crops else None
        vf = (f"crop={crop}," if crop else "") + ("scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
                                                  "crop=1920:1080,fps=30,setsar=1,format=yuv420p")
        r = ffmpeg(["-i", str(raw), "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-movflags", "+faststart", str(dest)], timeout=900)
    finally:
        raw.unlink(missing_ok=True)
    if r.returncode or not dest.exists() or probe_dur(str(dest)) < need - 0.25:
        dest.unlink(missing_ok=True)
        return None
    return start, need


# ---------- the worker's pick ----------

PICK_CANDS = 3         # find: the most moments cut for one shot (each from another film)


def said(words, shot, lens):
    a = float(shot.get("start") or 0)
    b = a + float(lens.get(str(shot.get("id")), 4.0))
    return " ".join(w["w"] for w in words if a - 0.01 <= float(w.get("s") or 0) < b)


def sheet(clip, proj, sid, k):
    """3 frames of a cut moment side by side (start, middle, end), 1440x270: what the worker looks at"""
    out = proj / "review" / "archive" / f"{sid}_{k}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    d = probe_dur(str(clip)) or 4.0
    r = ffmpeg(["-i", str(clip), "-vf", f"fps=3/{d:.3f},scale=480:270,tile=3x1", "-frames:v", "1", "-q:v", "4", str(out)],
               timeout=120)
    return str(out.relative_to(proj.parent.parent)).replace(os.sep, "/") if not r.returncode and out.exists() else None


def photo_sheet(photo, proj, sid, k):
    """a Commons photo as the worker sees it: the picture alone at the strips' height"""
    from PIL import Image
    out = proj / "review" / "archive" / f"{sid}_{k}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        im = Image.open(photo).convert("RGB")
        im.thumbnail((1440, 270))
        im.save(out, "JPEG", quality=85)
    except Exception:                                    # noqa: BLE001
        return None
    return str(out.relative_to(proj.parent.parent)).replace(os.sep, "/")


def write_pick_prompt(proj, slug, st):
    """the worker's prompt: per shot, what is said, the reviewer's miss and the moments' frame strips"""
    rows = []
    for sid, c in sorted(st["cands"].items(), key=lambda x: int(x[0])):
        m = c.get("miss") or {}
        rows.append(f"## Shot {sid}\nSaid over it: \"{c.get('said') or '(no words)'}\"\n"
                    f"Reviewer: {m.get('problem') or ''} - wanted: {m.get('fix') or ''}\n"
                    + "\n".join(f"- moment {k}: `{x['sheet']}` - " + ("PHOTO, " if x.get("kind") == "image" else "")
                                 + f"{x['platform']} \"{x['title'][:90]}\""
                                 for k, x in enumerate(c["list"], 1) if x.get("sheet")))
    p = proj / "review" / "archive_pick.prompt.md"
    p.write_text(f"""# Archive film pick for {slug}

Each shot below was refused by the review. Free archive films were searched for it, and up to 3 moments were cut. Each moment is
one image file: 3 frames side by side (its start, middle and end). A moment marked PHOTO is a still photograph of the subject
from Wikimedia Commons (one picture; the video pans over it). Look at every image file named below.

For each shot choose the ONE moment a viewer would accept for the words said over it, or none:
- it shows the specific thing the words name (the safety net, the catwalk, the cable being spun), not only the same place or era
- the right period: no modern cars, clothes or signs on a historical line; no historical film on a line about today
- no title card, intertitle, caption text or credits filling the frame; no unrelated event (another city, another disaster)
- nothing shocking or sensitive the words do not call for
When in doubt, choose none: a refused shot gets a new search in the redo; a wrong moment stays in the video.

Write only `projects/{slug}/review/archive_pick.json`: an object from shot id to the moment number or null, every shot below once,
e.g. {{"12": 2, "15": null}}. Run no command and change no other file.

""" + "\n\n".join(rows) + "\n", encoding="utf-8")
    return p


def apply_picks(proj, slug, st, stp, plan):
    """the worker's picks fill their shots (sources.json, archive.json "filled"); the moments not picked are deleted, and their
    shots go to the redo"""
    from studio import srcjson as SJ
    pp = proj / "review" / "archive_pick.json"
    try:
        picks = json.loads(pp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise StepError("archive", f"no readable review/archive_pick.json ({e}): run the pick worker first", retry=False)
    order = [str(s["id"]) for s in plan.get("shots") or []]
    filled, refused = [], []
    plan_changed = False
    for sid, c in sorted(st["cands"].items(), key=lambda x: int(x[0])):
        k = picks.get(sid, picks.get(int(sid)) if isinstance(picks, dict) else None)
        try:
            k = int(k) if k is not None else None
        except (TypeError, ValueError):
            k = None
        lst = c["list"]
        x = lst[k - 1] if k and 1 <= k <= len(lst) else None
        if x and (sum(1 for u in st["used"] if u[0] == x["id"]) >= FILM_USES
                  or any(u[0] == x["id"] and abs(u[1] - x["t"]) < 8 for u in st["used"])):
            x = None                                         # (that film / moment is in the video often enough already)
        for j, y in enumerate(lst, 1):
            f = proj / y["file"]
            if y is x:
                final = proj / "media" / f"shot_{sid}_ia{f.suffix}"
                f.replace(final)
            else:
                f.unlink(missing_ok=True)
        if not x:
            refused.append(int(sid))
            continue
        entry = {k_: v for k_, v in x.items() if k_ not in ("t", "sheet")}
        entry["file"] = f"media/shot_{sid}_ia{Path(x['file']).suffix}"
        if entry.get("kind") == "image":                     # a Commons photo: the shot becomes a photo shot (Rona pans it)
            for s_ in plan.get("shots") or []:
                if str(s_["id"]) == sid and s_.get("kind") == "video":
                    s_["kind"] = "image"
                    plan_changed = True
        SJ.merge(str(proj / "sources.json"), {sid: entry}, order)
        st["filled"][sid] = {"old": c.get("old"), "new": entry, "score": x.get("match"), "old_score": c.get("old_score"),
                             "picked": k}
        st["used"].append([x["id"], x["t"]])
        filled.append(int(sid))
    if plan_changed:
        from people_photos import write_plan
        pp_ = proj / "plan.json"
        write_plan(pp_, plan, pp_.read_text(encoding="utf-8"))
    st["picked"] = {**st.get("picked", {}), **{k_: v for k_, v in st["cands"].items()}}
    st["cands"] = {}
    stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
    log(f"[archive] picks applied: {len(filled)} shot(s) filled {filled}, {len(refused)} refused by the look {refused} (to the redo)")
    return {"slug": slug, "stage": "apply", "filled": sorted(int(k) for k in st["filled"]), "filled_now": filled,
            "refused": refused, "next": "rona_engine.py redo-pick (it skips the filled shots); the 2nd look takes the filled "
                                        "ids with the redo's"}


# ---------- the run ----------

def shot_lengths(proj, shots):
    try:
        total = float(json.loads((proj / "words.json").read_text(encoding="utf-8"))["duration"]) + 0.4
    except (OSError, ValueError, KeyError):
        total = (shots[-1]["start"] + 4.0) if shots else 0.0
    return {str(s["id"]): (shots[i + 1]["start"] if i + 1 < len(shots) else total) - s["start"] for i, s in enumerate(shots)}


def targets(misses, plan, lens, ids=None, cap=40, keep=()):
    """the misses this step tries: no footage first, then hard, then soft, the longest on screen first (as redo-pick); never
    a shot in keep (the people step's portraits)"""
    kinds = {str(s["id"]): s.get("kind") for s in plan.get("shots") or [] if str(s["id"]) not in keep}
    rows = []
    for m in misses if isinstance(misses, list) else []:
        sid = str(m.get("id", "")).lstrip("#")
        if m.get("ok") or not sid.isdigit() or kinds.get(sid) not in ("video", "image"):
            continue
        if ids and int(sid) not in ids:
            continue
        none = "no footage" in str(m.get("problem", "")).lower()
        rank = 0 if none else 1 if m.get("severity") == "hard" else 2
        rows.append((rank, -lens.get(sid, 0.0), int(sid), m))
    rows.sort(key=lambda r: r[:3])
    return [(r[2], r[3], r[0] == 0) for r in rows[:cap]]


def main(a):
    t0 = time.time()
    root = Path(a.root).resolve()
    os.chdir(root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    proj = root / "projects" / a.slug
    plan = json.loads((proj / "plan.json").read_text(encoding="utf-8"))
    try:
        misses = json.loads((proj / "review" / "misses.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise StepError("archive", f"no review/misses.json for {a.slug}: run the review's merge first", retry=False)
    shots = {str(s["id"]): s for s in plan.get("shots") or []}
    lens = shot_lengths(proj, plan.get("shots") or [])
    ids = {int(x) for x in a.ids.split(",") if x.strip().isdigit()} if a.ids else None
    from people_photos import person_shots
    todo = targets(misses, plan, lens, ids, a.max, person_shots(proj))
    stp = proj / "review" / "archive.json"
    st = json.loads(stp.read_text(encoding="utf-8")) if stp.exists() else {}
    st.setdefault("filled", {}); st.setdefault("tried", []); st.setdefault("used", []); st.setdefault("cands", {})
    if a.stage == "apply":
        return apply_picks(proj, a.slug, st, stp, plan)
    try:
        words_all = json.loads((proj / "words.json").read_text(encoding="utf-8")).get("words") or []
    except (OSError, ValueError):
        words_all = []
    from studio import srcjson as SJ
    from studio import gate
    srcp = str(proj / "sources.json")
    order = [str(s["id"]) for s in plan.get("shots") or []]
    subject = str(plan.get("subject") or "").strip()
    tmp = tempfile.mkdtemp(prefix="arch_", dir=os.environ.get("TMPDIR") or None)
    films = Films(tmp)
    log(f"[archive] {len(todo)} miss(es) to try ({sum(1 for t in todo if t[2])} with no footage) - Internet Archive, Wikimedia "
        f"Commons video, NASA; free licences only; picture check >= {a.min}")
    photos = None
    if subject and a.stage != "apply" and not os.environ.get("RONA_NO_COMMONS_POOL"):
        from commons_pool import Pool
        photos = Pool(subject)                               # the subject's free Commons photos, offered next to the films
    pool = []                                                # every film found this run: later shots score them too
    if subject:                                              # the video's subject: films of the whole event, sampled once,
        first = films.search(subject)[:FILMS_PER_SHOT]       # then scored for every shot
        films.prefetch(first)
        for c in first:
            if films.sample(c):
                pool.append(c)
    dead_net = 0
    for n, (sid, miss, none) in enumerate(todo, 1):
        if str(sid) in st["tried"]:
            continue
        if time.time() - t0 > a.max_min * 60:
            log(f"[archive] time limit ({a.max_min:.0f} min) reached at shot {sid} ({n}/{len(todo)}): the rest go to the redo")
            break
        shot = shots[str(sid)]
        detail = detail_texts(shot, miss)
        want = [t for t in (without_subject(t, subject) for t in detail) if t] or gate.wanted(shot)[:4]
        qs = detail_queries(detail, subject) + [x for x in list(shot.get("queries") or [])[:2] if x]
        qs = list(dict.fromkeys(q for q in qs if words(q)))[:5]
        found, fail0 = [], films.net_fail
        for c in films.search_many(qs):
            if c["key"] not in {f["key"] for f in found}:
                found.append(c)
        found = found[:FILMS_PER_SHOT]
        films.prefetch(found)
        n_found = len(found)
        for c in found:
            if c["key"] not in {f["key"] for f in pool}:
                pool.append(c)
        best, cands = None, []
        for c in found + [c for c in pool if c not in found]:
            if c not in found and c["key"] not in films.by_key:
                continue                                     # a pool film nobody sampled yet: not worth a read for this shot
            f = films.sample(c)
            if not f:
                continue
            if sum(1 for u in st["used"] if u[0] == f["key"]) >= FILM_USES:
                continue                                     # that film is in this video often enough already
            for t, s in zip(f["ts"], films.scores(f, want)):
                if any(u[0] == f["key"] and abs(u[1] - t) < 8 for u in st["used"]):
                    continue                                 # that moment is already in this video
                cands.append((s, f, t))
                if best is None or s > best[0]:
                    best = (s, f, t)
        for c in found:                                      # films that showed nothing near this shot: their file goes
            fk = films.by_key.get(c["key"])
            if fk and fk.get("path") and (best is None or best[1]["key"] != c["key"]) and \
                    max(films.scores(fk, want), default=0) < KEEP_SCORE:
                films.drop(fk)
        old_s = None
        reg = SJ.read(srcp)
        old = reg.get(str(sid)) if isinstance(reg, dict) else None
        if not none and isinstance(old, dict) and old.get("file") and old.get("kind") == "video":
            with_old = proj / old["file"]
            if with_old.exists():
                old_s = gate.score(str(with_old), want)
        bar = max(a.min, (old_s or 0) + BEAT_OLD)
        line = f"[archive] shot {sid} ({n}/{len(todo)}): "
        pics = photos.best(want, {u[0] for u in st["used"]}, k=2, floor=bar) if photos else []
        if not found and not pics and films.net_fail - fail0 >= len(qs) * len(SOURCES):
            log(line + "every search failed on the network - not marked as tried (a rerun searches it again)")
            dead_net = dead_net + 1
            if dead_net >= 3:
                raise StepError("archive", "3 shots in a row could not reach archive.org, commons.wikimedia.org or "
                                "images-api.nasa.gov (see archive.log): nothing marked as tried - run it again once the "
                                "sites answer", retry=True)
            continue
        dead_net = 0
        if (best is None or best[0] < bar) and not pics:
            log(line + (f"best {best[0]:.3f} '{best[1]['title'][:50]}' - under {bar:.2f}" if best else
                        (f"none of {n_found} free film(s) could be read" if n_found else "no free film found")) + ", left for the redo")
            st["tried"].append(str(sid))
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            continue
        need = round(lens.get(str(sid), 4.0) + PAD, 2)
        (proj / "media").mkdir(parents=True, exist_ok=True)
        many = PICK_CANDS if a.stage == "find" else 1         # find: up to 3 moments from different films, for a worker's look
        got, tries, seen_f = [], [], {}
        for s, f, t in sorted(cands, key=lambda x: -x[0]):  # the best moment first; when it cannot be cut or is a still,
            if s < bar or len(tries) >= TRY_CUTS + many - 1 or len(got) >= many:   # the next one (another film first)
                break
            if seen_f.get(f["key"], 0) >= (1 if many > 1 else 2):
                continue
            seen_f[f["key"]] = seen_f.get(f["key"], 0) + 1
            dest = proj / "media" / (f"shot_{sid}_ia{len(got) + 1}.mp4" if many > 1 else f"shot_{sid}_ia.mp4")
            c_ = cut(films, f, t, need, dest)
            why = None
            if c_:
                try:
                    why = gate.file_reason(str(dest))
                except Exception:                            # noqa: BLE001 - the check is a help, never what fails
                    why = None
            if c_ and not why:
                got.append((s, f, t, c_, dest))
                continue
            dest.unlink(missing_ok=True)
            tries.append(f"'{f['title'][:40]}' at {t:.0f}s ({s:.3f}): {why or 'could not be cut'}")
        pgot = []
        for ps, ph in pics[:max(1, many - len(got)) if many > 1 else (0 if got else 1)]:
            dest = proj / "media" / (f"shot_{sid}_ia{len(got) + len(pgot) + 1}.jpg" if many > 1 else f"shot_{sid}_ia.jpg")
            try:
                photos.save(ph, dest)
            except Exception as e:                           # noqa: BLE001 - one photo, never the shot
                tries.append(f"photo '{ph['title'][:40]}': {str(e)[:60]}")
                continue
            pgot.append((ps, ph, dest))
        if not got and not pgot:
            log(line + "no usable cut - " + "; ".join(tries) + ", left for the redo")
            st["tried"].append(str(sid))
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            continue

        def entry_of(s, f, t, c_, dest):
            start, ln = c_
            return {"platform": {"archive": "archive.org", "commons": "wikimedia-video", "nasa": "nasa"}[f["src"]],
                    "id": f["key"], "title": f["title"], "channel": f["author"], "url": f["page"], "license": f["license"],
                    "file": f"media/{dest.name}", "from": round(start, 2), "to": round(start + ln, 2), "kind": "video",
                    "query": " | ".join(want)[:120], "match": s, "archive_fill": True}
        def photo_of(ps, ph, dest):
            return {"platform": "wikimedia", "id": ph["key"], "title": ph["title"], "channel": ph["author"], "url": ph["page"],
                    "license": ph["license"], "author": ph["author"], "file": f"media/{dest.name}", "from": 0, "to": 0,
                    "kind": "image", "query": " | ".join(want)[:120], "match": ps, "archive_fill": True}
        if many > 1:                                         # find: the moments wait for the worker's pick (apply)
            lst = [dict(entry_of(*g), t=g[2], sheet=sheet(g[4], proj, sid, k + 1)) for k, g in enumerate(got)]
            lst += [dict(photo_of(*g), t=0, sheet=photo_sheet(g[2], proj, sid, len(lst) + k + 1)) for k, g in enumerate(pgot)]
            st["cands"][str(sid)] = {"old": old, "old_score": old_s, "said": said(words_all, shot, lens), "miss": miss,
                                     "list": lst}
            st["tried"].append(str(sid))
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            log(line + f"{len(got)} moment(s) and {len(pgot)} photo(s) for the pick: "
                + "; ".join([f"'{g[1]['title'][:40]}' {g[0]:.3f}" for g in got] + [f"photo '{g[1]['title'][:40]}' {g[0]:.3f}"
                                                                                for g in pgot]))
            continue
        if not got:                                          # one stage, no film: the best photo fills it
            ps, ph, dest = pgot[0]
            entry = photo_of(ps, ph, dest)
            SJ.merge(srcp, {str(sid): entry}, order)
            st["filled"][str(sid)] = {"old": old, "new": entry, "score": ps, "old_score": old_s}
            st["tried"].append(str(sid))
            st["used"].append([ph["key"], 0])
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            log(line + f"Commons photo '{ph['title'][:60]}', match {ps:.3f}, {ph['license']}")
            continue
        s, f, t, c_, dest = got[0]
        entry = entry_of(s, f, t, c_, dest)
        SJ.merge(srcp, {str(sid): entry}, order)
        st["filled"][str(sid)] = {"old": old, "new": entry, "score": s, "old_score": old_s}
        st["tried"].append(str(sid))
        st["used"].append([f["key"], t])
        stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
        log(line + f"{f['src']} '{f['title'][:60]}' at {c_[0]:.0f}s, match {s:.3f}"
            + (f" (old clip {old_s:.3f})" if old_s is not None else " (it had no footage)") + f", {f['license']}")
    if a.stage == "find":
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        n_c = len(st["cands"])
        prompt = write_pick_prompt(proj, a.slug, st) if n_c else None
        log(f"[archive] find done in {(time.time() - t0) / 60:.1f} min: {n_c} shot(s) with moments to pick from, "
            f"{len([1 for x in todo if str(x[0]) not in st['cands']])} left for the redo")
        return {"slug": a.slug, "stage": "find", "tried": len(todo), "to_pick": sorted(int(k) for k in st["cands"]),
                "prompt": prompt and str(prompt.relative_to(root)), "minutes": round((time.time() - t0) / 60, 1),
                "next": ("one worker reads the prompt and writes review/archive_pick.json; then rona_engine.py archive "
                         f"{a.slug} --stage apply") if n_c else "rona_engine.py redo-pick (nothing to pick)"}
    filled = sorted(int(k) for k in st["filled"])
    left = [sid for sid, _, _ in todo if str(sid) not in st["filled"]]
    by = {}
    for v in st["filled"].values():
        by[v["new"]["platform"]] = by.get(v["new"]["platform"], 0) + 1
    log(f"[archive] done in {(time.time() - t0) / 60:.1f} min: {len(filled)} shot(s) filled {by or ''}, {len(left)} left")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return {"slug": a.slug, "tried": len(todo), "filled": filled, "filled_count": len(filled), "by_source": by,
            "left": left, "films_scored": len(films.by_key), "minutes": round((time.time() - t0) / 60, 1),
            "next": "rona_engine.py redo-pick (it skips the filled shots); the 2nd look takes the filled ids with the redo's"}


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--root", required=True, help="Rona's root ($WORK/rona)")
    ap.add_argument("--max", type=int, default=40, help="the most misses tried")
    ap.add_argument("--min", type=float, default=MIN_MATCH, help="the least picture-check score taken")
    ap.add_argument("--ids", default="", help="only these shots (comma list)")
    ap.add_argument("--max-min", type=float, default=40, help="stop trying new shots after this many minutes")
    ap.add_argument("--stage", choices=["all", "find", "apply"], default="all",
                    help="all: the picture check alone picks and fills; find: up to 3 moments a shot are cut and wait for a "
                         "worker's pick (review/archive_pick.prompt.md); apply: the picked ones fill their shots")
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
