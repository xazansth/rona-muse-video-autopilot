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
KEEP_SCORE = 0.2       # a film whose best frame scored under this for its shot is deleted at once (re-downloaded if wanted)
STOP = set("the and with from that this into over under about their there where which while what when footage video clip "
           "stock film shot scene view close shows showing photo image picture archival archive historical old".split())
# public domain, CC0, CC BY only (as fetch_media.py): CC BY-SA would make the whole video share-alike; NC and ND forbid a
# monetised edit
IA_LIC = re.compile(r"publicdomain|creativecommons\.org/licenses/by/", re.I)
WIKI_LIC = re.compile(r"^(public domain|pd\b|pd-|cc0|cc[ -]by[ -]?\d|cc[ -]by$)", re.I)
SK = {"tries": 2, "timeout": 40, "fail_fast_429": True}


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
        out = []
        for name, fn in SOURCES:
            k = (name, " ".join(words(q)[:5]))
            if k not in self.searched:
                try:
                    self.searched[k] = fn(q)
                except Exception as e:        # one site failing never stops the others
                    log(f"[archive] {name} search '{q[:50]}' failed: {str(e)[:120]}")
                    self.net_fail += 1
                    continue                  # (not cached: a later shot asks again)
            out += self.searched.get(k, [])
        return out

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


# ---------- the run ----------

def shot_lengths(proj, shots):
    try:
        total = float(json.loads((proj / "words.json").read_text(encoding="utf-8"))["duration"]) + 0.4
    except (OSError, ValueError, KeyError):
        total = (shots[-1]["start"] + 4.0) if shots else 0.0
    return {str(s["id"]): (shots[i + 1]["start"] if i + 1 < len(shots) else total) - s["start"] for i, s in enumerate(shots)}


def targets(misses, plan, lens, ids=None, cap=40):
    """the misses this step tries: no footage first, then hard, then soft, the longest on screen first (as redo-pick)"""
    kinds = {str(s["id"]): s.get("kind") for s in plan.get("shots") or []}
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
    todo = targets(misses, plan, lens, ids, a.max)
    stp = proj / "review" / "archive.json"
    st = json.loads(stp.read_text(encoding="utf-8")) if stp.exists() else {}
    st.setdefault("filled", {}); st.setdefault("tried", []); st.setdefault("used", [])
    from studio import srcjson as SJ
    from studio import gate
    srcp = str(proj / "sources.json")
    order = [str(s["id"]) for s in plan.get("shots") or []]
    subject = str(plan.get("subject") or "").strip()
    tmp = tempfile.mkdtemp(prefix="arch_", dir=os.environ.get("TMPDIR") or None)
    films = Films(tmp)
    log(f"[archive] {len(todo)} miss(es) to try ({sum(1 for t in todo if t[2])} with no footage) - Internet Archive, Wikimedia "
        f"Commons video, NASA; free licences only; picture check >= {a.min}")
    pool = []                                                # every film found this run: later shots score them too
    if subject:                                              # the video's subject: films of the whole event, sampled once,
        for c in films.search(subject)[:FILMS_PER_SHOT]:     # then scored for every shot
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
        want = list(dict.fromkeys([x for x in [miss.get("fix")] if x] + gate.wanted(shot)))[:4]
        qs = list(dict.fromkeys([x for x in [miss.get("fix")] + list(shot.get("queries") or [])[:2] if x]))
        found, fail0 = [], films.net_fail
        for q in qs:
            found += [c for c in films.search(q) if c["key"] not in {f["key"] for f in found}]
        found = found[:FILMS_PER_SHOT]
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
        if not found and films.net_fail - fail0 >= len(qs) * len(SOURCES):
            log(line + "every search failed on the network - not marked as tried (a rerun searches it again)")
            dead_net = dead_net + 1
            if dead_net >= 3:
                raise StepError("archive", "3 shots in a row could not reach archive.org, commons.wikimedia.org or "
                                "images-api.nasa.gov (see archive.log): nothing marked as tried - run it again once the "
                                "sites answer", retry=True)
            continue
        dead_net = 0
        if best is None or best[0] < bar:
            log(line + (f"best {best[0]:.3f} '{best[1]['title'][:50]}' - under {bar:.2f}" if best else
                        (f"none of {n_found} free film(s) could be read" if n_found else "no free film found")) + ", left for the redo")
            st["tried"].append(str(sid))
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            continue
        need = round(lens.get(str(sid), 4.0) + PAD, 2)
        dest = proj / "media" / f"shot_{sid}_ia.mp4"
        dest.parent.mkdir(parents=True, exist_ok=True)
        got, tries, seen_f = None, [], {}
        for s, f, t in sorted(cands, key=lambda x: -x[0]):  # the best moment first; when it cannot be cut or is a still,
            if s < bar or len(tries) >= TRY_CUTS:            # the next one (another film first: one film's frames look alike)
                break
            if seen_f.get(f["key"], 0) >= 2:
                continue
            seen_f[f["key"]] = seen_f.get(f["key"], 0) + 1
            got = cut(films, f, t, need, dest)
            why = None
            if got:
                try:
                    why = gate.file_reason(str(dest))
                except Exception:                            # noqa: BLE001 - the check is a help, never what fails
                    why = None
            if got and not why:
                break
            dest.unlink(missing_ok=True)
            tries.append(f"'{f['title'][:40]}' at {t:.0f}s ({s:.3f}): {why or 'could not be cut'}")
            got = None
        if not got:
            log(line + "no usable cut - " + "; ".join(tries) + ", left for the redo")
            st["tried"].append(str(sid))
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            continue
        start, ln = got
        entry = {"platform": {"archive": "archive.org", "commons": "wikimedia-video", "nasa": "nasa"}[f["src"]],
                 "id": f["key"], "title": f["title"], "channel": f["author"], "url": f["page"], "license": f["license"],
                 "file": f"media/{dest.name}", "from": round(start, 2), "to": round(start + ln, 2), "kind": "video",
                 "query": " | ".join(want)[:120], "match": s, "archive_fill": True}
        SJ.merge(srcp, {str(sid): entry}, order)
        st["filled"][str(sid)] = {"old": old, "new": entry, "score": s, "old_score": old_s}
        st["tried"].append(str(sid))
        st["used"].append([f["key"], t])
        stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
        log(line + f"{f['src']} '{f['title'][:60]}' at {start:.0f}s, match {s:.3f}"
            + (f" (old clip {old_s:.3f})" if old_s is not None else " (it had no footage)") + f", {f['license']}")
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
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
