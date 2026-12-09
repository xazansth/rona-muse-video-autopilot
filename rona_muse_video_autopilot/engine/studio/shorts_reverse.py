# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Commentary REVERSE: a member sends a competitor's commentary short -> find the ORIGINAL clip they talked over + their story
structure, so Claude writes our own script the same way viewers understood theirs (never their words, voice or edit).

  python -m studio.shorts reverse <slug> <competitor_link | uploaded file> [--deep 6] [--q "search words" ...] [--frames]   (--q: what YOU see in
  their frames when their title misleads - teams, place, event, on-screen text; searched first)
  --frames: only download + export 3 sharp keyframes as ref/lens_1..3.jpg for a Google Lens / reverse-image search by hand (the original is
  often on TikTok / Instagram, where our search cannot look) - a minute, no candidate downloads. A NOT FOUND run exports them too.

1. Downloads the competitor short into projects/<slug>/ref/ (a PRIVATE reference: never used as footage) + transcribes their voice-over.
2. Candidate originals, best first: links / @credits in their description, then YouTube searches built from their title, hashtags
   and the concrete words they say (their own channel excluded).
3. Visual match (SigLIP image features, the model the footage gate already loads): every candidate thumbnail vs frames of the
   competitor short ranks them (cheap, but it only knows "a football pitch"), then the best few are downloaded at low resolution and
   checked EXACTLY with keypoints (ORB + RANSAC): a commentary short crops, zooms and adds text, but the same scene keeps >= 45
   keypoint inliers (130-340 measured) while another match of the same sport gets ~5-15 and text-heavy look-alikes ~35. Each of their frames is mapped to the film it comes from
   (a compilation has several originals).
4. Writes projects/<slug>/reverse.md: their timed transcript split into beats (hook / setup / turn / payoff / question), the
   ranked candidates with scores, the source command for the winner, and the rewrite rules; ref/match.jpg = their frame next to
   the matched original frame (LOOK at it before trusting a score).
5. LENGTH: the median length of the competitor channel's outlier shorts (its Shorts tab, views x the channel median; else their short's
   own length) -> printed + written to shorts.json "target_s" (Rona 2026-10-21: the length comes from the niche's outliers) - `voice`
   and `new` use it for the word target.
Then: `source <slug> c1=<matched url>` (the ORIGINAL with its own sound) -> describe -> script.txt in our words following the beat
map -> voice -> shorts.json -> make (the normal commentary flow in the shorts-engine skill).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, re, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATCH, LIKELY = 0.85, 0.72


def _P(slug, *a):
    return os.path.join(ROOT, "projects", slug, *a)


def _ydl(url, outbase, fmt="bv*+ba/b", height=1080, max_s=None, info_only=False):
    from studio.shorts import _ydl_cookies, yt_lock, _is_yt, _nolock, _ydl_get
    import yt_dlp
    o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 60,
         "retries": 5, "outtmpl": outbase + ".%(ext)s", "merge_output_format": "mp4", "format": fmt,
         "format_sort": [f"res:{height}", "vcodec:h264", "ext:mp4"], "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
         "extractor_args": {"youtube": {"player_client": ["mweb", "tv_simply", "web_embedded", "web_safari"]}}}
    if max_s:
        from yt_dlp.utils import download_range_func
        o["download_ranges"] = download_range_func(None, [(0, max_s)]); o["force_keyframes_at_cuts"] = False
        if _is_yt(url):                                             # ffmpeg asks in 10 MB pieces (YouTube paces one open request)
            from studio import ytrange
            ytrange.section_opts(o)
    from studio import netproxy                                     # the member's download proxy: YouTube links only, on a free lane
    with (yt_lock() if _is_yt(url) else _nolock()), (netproxy.light("reverse download", wait=0) if _is_yt(url) else _nolock()):
        # research/.yt.lock: one YouTube session on this PC, on one lane - _ydl_get's one retry with yt-dlp's default players (bug
        # mwtw83fo: no format from any player client) runs inside both, with the options apply() made here (the lane's proxy / login)
        o["cookiefile"] = _ydl_cookies(_is_yt(url))     # this thread's copy of cookies.txt, asked ON the lane: none on one with its
        #                                                 own login (apply hands yt-dlp that login - a copy made before the lane was
        #                                                 known stayed unused in the temp folder: security report 1, M-04)
        i = _ydl_get(netproxy.apply(o, force_direct=not _is_yt(url)), url, outbase + ".*", "[reverse]", download=not info_only)
    got = [f for f in glob.glob(outbase + ".*") if f.lower().endswith((".mp4", ".webm", ".mkv", ".mov"))]
    return i, (got[0] if got else None)


def _frames_every(path, every=2.0, size=480, cap=600):
    """one frame every `every` seconds in ONE ffmpeg pass (shows change every 1-3 s: sparse samples miss the exact moment)"""
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="revf_")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps=1/{every},scale={size}:-2", "-frames:v", str(cap),
                    os.path.join(tmp, "%05d.jpg")])
    out = []
    for k, f in enumerate(sorted(glob.glob(os.path.join(tmp, "*.jpg")))):
        out.append((k * every, Image.open(f).convert("RGB"))); os.remove(f)
    return out


def _frames(path, n=12, size=384):
    """n evenly spaced frames (PIL images) of a video"""
    from PIL import Image
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True).stdout or 0)
    out, tmp = [], tempfile.mkdtemp(prefix="rev_")
    ts = [(k, d * (k + 0.5) / n) for k in range(n)]
    def one(kt):
        k, t = kt; f = os.path.join(tmp, f"{k}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf", f"scale={size}:-2", f])
        return t, f
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:                                # 12 seeks at once instead of one after another
        for t, f in ex.map(one, ts):
            if os.path.exists(f):
                out.append((t, Image.open(f).convert("RGB")))
    return out


def _embed(images):
    """L2-normalised SigLIP image features"""
    from studio import gate as G
    M = G._load()
    if not M:
        raise SystemExit("the picture model is unavailable (RONA_NO_GATE set or no internet for the first download)")
    import torch
    with torch.no_grad():
        f = M["m"].get_image_features(**M["p"](images=images, return_tensors="pt"))
    return torch.nn.functional.normalize(f, dim=-1)


def _sim(ref_emb, imgs):
    """how well a candidate matches: for each competitor frame its best candidate frame; the mean of the top half (the other half
    can be their text cards / face cam)"""
    e = _embed(imgs); s = (ref_emb @ e.T).max(dim=1).values.sort(descending=True).values
    return float(s[:max(1, len(s) // 2)].mean()), e


def _clean(t):
    """search-safe text: no emoji / symbols (an emoji in the query made YouTube return nothing)"""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s'&.-]", " ", t or "", flags=re.UNICODE)).strip()


MIN_INL = 25                                                       # per-frame inliers (after the zoom / spread guards): same shot 30-340, others ~0-12


def _kp(im):
    """ORB keypoints of a frame (grey, 480 px wide)"""
    import cv2, numpy as np
    g = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2GRAY)
    if g.shape[1] != 480:
        g = cv2.resize(g, (480, int(480 * g.shape[0] / g.shape[1])))
    return cv2.ORB_create(1200).detectAndCompute(g, None)


def _inliers(a, b):
    """keypoints of frame a that land on frame b under ONE crop / zoom / shift (the same scene re-framed survives, another scene does not)"""
    import cv2, numpy as np
    (ka, da), (kb, db) = a, b
    if da is None or db is None or len(ka) < 8 or len(kb) < 8:
        return 0
    m = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da, db, k=2)
    good = [x[0] for x in m if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    if len(good) < 8:
        return 0
    src = np.float32([ka[g.queryIdx].pt for g in good]); dst = np.float32([kb[g.trainIdx].pt for g in good])
    A, mask = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=6)
    if A is None or mask is None:
        return 0
    n = int(mask.sum()); sc = float(np.sqrt(abs(np.linalg.det(A[:, :2]))))
    if not 0.33 <= sc <= 3.0 or n / len(good) < 0.25:                # an impossible zoom / mostly noise: a look-alike, not the same shot
        return 0
    pts = dst[mask.ravel() == 1]                                     # the matched points must cover the picture, not one logo or a line of text
    w = max(1.0, float(np.ptp(pts[:, 0]))); h = max(1.0, float(np.ptp(pts[:, 1])))
    return n if w * h >= 0.08 * 480 * 270 else 0


def _queries(info, words, lang=None):
    title = _clean(re.sub(r"#\w+|[|•]", " ", info.get("title") or ""))
    desc = info.get("description") or ""
    tags = re.findall(r"#(\w+)", (info.get("title") or "") + " " + desc)
    stop = {"shorts", "short", "fyp", "viral", "foryou", "trending", "funny", "subscribe"}
    tags = [t for t in tags if t.lower() not in stop][:4]
    said = " ".join(w["w"] for w in words) if len(words) >= 12 else ""    # 4 "words" = music mis-heard as speech: no query from it
    long_words = [w for w in dict.fromkeys(re.findall(r"[A-Za-z][A-Za-z']{5,}", said)) if w.lower() not in
                  {"because", "actually", "really", "people", "should", "would", "thought", "nobody", "everyone", "something"}][:6]
    q = [title] if title else []
    if title and len(title.split()) > 4:                              # the core subject words alone find the original more often
        q.append(" ".join(w for w in title.split() if w.lower() not in {"everyone", "this", "why", "how", "the", "is", "was", "his", "he", "she"})[:60])
    if tags:
        q.append(_clean(" ".join(tags)))
    if long_words:
        q.append(" ".join(long_words[:5]))
    return [x for x in dict.fromkeys(q) if x.strip()]


def _desc_links(desc):
    urls = re.findall(r"https?://[^\s)]+", desc or "")
    keep = [u for u in urls if re.search(r"youtu|tiktok|instagram|twitter|x\.com|reddit|facebook", u)]
    credits = re.findall(r"(?:credit|via|source|original|from|cr)[\s:./-]*@([\w.]{3,})", desc or "", re.I)
    return keep, credits


def beats(words):
    """sentences of their voice-over with times, tagged hook / setup / turn / payoff / question by position + markers"""
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    total = (words[-1]["e"] if words else 1) or 1
    out = []
    for k, s in enumerate(sents):
        txt = " ".join(w["w"] for w in s); a = s[0]["s"]
        if k == 0:
            tag = "HOOK"
        elif txt.endswith("?") and k == len(sents) - 1:
            tag = "QUESTION (comment bait)"
        elif re.match(r"(but|then|until|suddenly|except|turns out|and then)\b", txt, re.I):
            tag = "TURN"
        elif a / total > 0.7:
            tag = "PAYOFF"
        else:
            tag = "SETUP"
        out.append((a, s[-1]["e"], tag, txt))
    return out


MUSIC_VIDEO = re.compile(r"official (music )?video|official mv|official audio|lyric video|\blyrics\b|\bft\.|\bfeat\.|\(audio\)|visualizer", re.I)


def _cached(ref, url):
    """the competitor short downloaded by an earlier run of the same link"""
    try:
        i = json.load(open(os.path.join(ref, "competitor.info.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    vid = lambda u: (re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", u or "") or [None, u])[1]
    got = [f for f in glob.glob(os.path.join(ref, "competitor.*")) if f.lower().endswith((".mp4", ".webm", ".mkv", ".mov"))]
    return (i, got[0]) if got and vid(i.get("url")) == vid(url) else (None, None)


def _their_cuts(path):
    """their picture cuts (scene changes) -> times + the pace (their edit rhythm is half of the format)"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "select='gt(scene,0.35)',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [round(float(t), 1) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def lens_frames(path, ref, n=3):
    """n sharp keyframes for a manual Google Lens search (S1 method 4): one per scene - the sharpest frame away from the cut edges,
    longer scenes first -> ref/lens_1..n.jpg at the source resolution"""
    import cv2, numpy as np
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(round(fps / 6))); fr_, i = [], 0
    while True:
        if not cap.grab():
            break
        if i % step == 0:
            ok, f = cap.retrieve()
            if not ok:
                break
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); g = cv2.resize(g, (320, max(2, int(320 * g.shape[0] / g.shape[1]))))
            fr_.append((i / fps, g, float(cv2.Laplacian(g, cv2.CV_64F).var()), float(g.std())))
        i += 1
    cap.release()
    if not fr_:
        return []
    d = [0.0] + [float(np.abs(fr_[k][1].astype(float) - fr_[k - 1][1].astype(float)).mean()) for k in range(1, len(fr_))]
    med = float(np.median(d[1:])) if len(d) > 1 else 0.0
    bounds = [0] + [k for k in range(1, len(fr_)) if d[k] > max(12.0, 3 * med)] + [len(fr_)]
    scenes = []
    for a, b in zip(bounds, bounds[1:]):
        if b - a < 2:
            continue
        lo = a + (b - a) // 5; hi = max(lo + 1, b - (b - a) // 5)
        k = max(range(lo, min(hi, len(fr_))), key=lambda j: fr_[j][2] * (fr_[j][3] > 18))
        scenes.append((fr_[k][2] * min(1.0, (b - a) / 6.0), fr_[k][0]))
    picks = [t for _, t in sorted(scenes, reverse=True)[:n]]
    for _, t in sorted(((x[2], x[0]) for x in fr_), reverse=True):        # a one-scene short: the sharpest frames >= 2 s apart
        if len(picks) >= n:
            break
        if all(abs(t - q) >= 2.0 for q in picks):
            picks.append(t)
    out = []
    for j, t in enumerate(sorted(picks), 1):
        f = os.path.join(ref, f"lens_{j}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-q:v", "2", f])
        if os.path.exists(f):
            out.append((round(t, 1), f))
    return out


def niche_target(slug, info, comp_s):
    """the target length from the competitor: the median of its channel's outlier shorts (3+), else their short's own length.
    Written to projects/<slug>/shorts.json target_s. -> (seconds, source text, samples) or None"""
    import statistics
    samples = []
    ch = info.get("channel_url") or (f"https://www.youtube.com/channel/{info['channel_id']}" if info.get("channel_id") else None)
    if ch and info.get("uploader") != "(uploaded file)":
        try:
            from studio import scripter
            c = scripter.channel_short_outliers(ch)
            samples = [[float(x["s"]), x.get("views"), (x.get("title") or "")[:60]] for x in c.get("outliers") or [] if x.get("s") and x["s"] <= 180]
        except (Exception, SystemExit) as ex:
            print(f"[reverse] their channel's shorts were not read ({str(ex)[:70]}) - using their short's own length")
    if len(samples) >= 3:
        secs = [x[0] for x in samples]
        res = (int(round(statistics.median(secs))), f"the median length of {len(secs)} outlier shorts of the competitor's channel "
               f"({min(secs):.0f}-{max(secs):.0f} s)", samples)
    elif comp_s:
        res = (int(round(comp_s)), f"the competitor short's own length ({comp_s:.0f} s; their channel's outliers were not measured)",
               [[comp_s, info.get("view_count"), (info.get("title") or "")[:60]]])
    else:
        return None
    try:
        from studio.shorts import set_target
        set_target(slug, res[0], res[1], res[2])
    except Exception as ex:
        print(f"[reverse] target not written ({str(ex)[:60]})")
    return res


def reverse(slug, url, deep=6, extra=None, frames_only=False):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import yt_dlp
    from studio.shorts import _whisper_words, _fmt_n, title_lang
    ref = _P(slug, "ref"); os.makedirs(ref, exist_ok=True)
    print(f"[reverse] downloading the competitor short (private reference) ...")
    if os.path.exists(url):                                          # an uploaded file (the page / the member's PC) instead of a link
        import shutil
        comp = os.path.join(ref, "competitor" + os.path.splitext(url)[1].lower()); shutil.copy(url, comp)
        info = {"title": os.path.splitext(os.path.basename(url))[0].replace("_", " "), "uploader": "(uploaded file)", "webpage_url": url}
    else:
        info, comp = _cached(ref, url)                               # a re-run with --q: no second download / transcription
        if not comp:
            info, comp = _ydl(url, os.path.join(ref, "competitor"), height=720)
            if comp:
                keep = ("id", "title", "uploader", "channel", "channel_id", "channel_url", "uploader_id", "view_count", "like_count",
                        "webpage_url", "description", "duration")
                json.dump({k: info.get(k) for k in keep} | {"url": url}, open(os.path.join(ref, "competitor.info.json"), "w", encoding="utf-8"), indent=1)
    if not comp:
        raise SystemExit("could not download the competitor's short")
    if frames_only:
        got = lens_frames(comp, ref)
        print(f"[reverse] {len(got)} keyframes for a reverse-image search: " + ", ".join(f"ref/{os.path.basename(f)} ({t} s)" for t, f in got))
        print("[reverse] upload each one to lens.google.com (or TinEye / Yandex images) by hand; an original on TikTok / Instagram / X shows up "
              "there - then `source <slug> c1=<original link>` (only with the creator's permission or a licence; credit them)")
        return got
    wf = os.path.join(ref, "competitor.words.json")
    old = json.load(open(wf, encoding="utf-8")) if os.path.exists(wf) and os.path.getmtime(wf) >= os.path.getmtime(comp) else None
    ws = old["words"] if old is not None else _whisper_words([comp], "small", {comp: title_lang(info.get("title"))}).get(comp, {}).get("words", [])
    json.dump({"words": ws}, open(wf, "w", encoding="utf-8"), indent=0)
    voiced = len(ws) >= 12                                           # 3 "words" = WhisperX hearing lyrics / crowd: no voice-over
    me = (info.get("channel_id") or info.get("uploader_id") or "", info.get("id"))
    print(f"[reverse] {info.get('title', '')[:70]} - {info.get('uploader')} - {_fmt_n(info.get('view_count'))} views, {len(ws)} words spoken")
    rf = _frames(comp, 12); ref_emb = _embed([im for _, im in rf])
    # candidates: description links first, then searches
    links, credits = _desc_links(info.get("description"))
    cands = [{"url": u, "title": "(link in their description)", "from": "description"} for u in links]
    qs = list(extra or []) + _queries(info, ws) + [f"{c} original" for c in credits[:2]]
    seen = {me[1]}
    from studio.shorts import yt_lock; from studio import netproxy
    with yt_lock(), netproxy.light("reverse search", wait=0), \
            yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "extract_flat": True})) as y:     # a free download lane (wait=0: never waits for one under the YouTube lock)
        for q in qs:
            try:
                r = y.extract_info(f"ytsearch12:{q}", download=False)
            except Exception as ex:
                print(f"[reverse] search failed ({q[:40]}): {str(ex)[:80]}"); continue
            for e in r.get("entries") or []:
                if not e or e.get("id") in seen or (me[0] and e.get("channel_id") == me[0]):
                    continue
                if MUSIC_VIDEO.search(e.get("title") or ""):            # their soundtrack's song found by the title search, not footage
                    continue
                seen.add(e.get("id"))
                cands.append({"url": f"https://www.youtube.com/watch?v={e['id']}", "id": e["id"], "title": e.get("title") or "",
                              "channel": e.get("channel") or "", "views": e.get("view_count"), "from": f"search: {q[:40]}"})
            time.sleep(3)
    print(f"[reverse] {len(cands)} candidates from {len(qs)} searches + {len(links)} description link(s); scoring thumbnails ...")
    import urllib.request
    from PIL import Image
    import io
    def thumb(c):                                                    # cheap first pass: the thumbnail (image CDN, not yt-dlp)
        try:
            return Image.open(io.BytesIO(urllib.request.urlopen(f"https://i.ytimg.com/vi/{c['id']}/hqdefault.jpg", timeout=20).read())).convert("RGB")
        except Exception:
            return None
    from concurrent.futures import ThreadPoolExecutor
    with_id = [c for c in cands if c.get("id")]
    with ThreadPoolExecutor(8) as ex:                                # fetched 8 at a time, scored in ONE model pass (were 1 by 1)
        ims = list(ex.map(thumb, with_id))
    for c in cands:
        c["thumb"] = 1.0 if not c.get("id") else 0.0                 # description links always go to the full check
    ok = [(c, im) for c, im in zip(with_id, ims) if im is not None]
    for b0 in range(0, len(ok), 32):
        chunk = ok[b0:b0 + 32]
        S = ref_emb @ _embed([im for _, im in chunk]).T              # (their frames) x (thumbnails)
        for j, (c, _) in enumerate(chunk):
            col = S[:, j].sort(descending=True).values
            c["thumb"] = float(col[:max(1, len(col) // 2)].mean())
    cands.sort(key=lambda c: -c["thumb"])
    tmp = os.path.join(ref, "cand"); os.makedirs(tmp, exist_ok=True)
    rk = [_kp(im) for _, im in rf]                                   # exact check: keypoints of each competitor frame
    per = [(0, None, None) for _ in rf]                              # competitor frame -> (inliers, candidate index, frame)
    # downloads stay one at a time (YouTube lock: the >= 8 s gap now runs in the lock's background release instead of a sleep here);
    # the keypoint matching runs on several cores (OpenCV releases the GIL). No prefetch of the next candidate: the loop usually stops
    # at the match, and a prefetched 20-min download would be thrown away.
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(max(2, min(6, (os.cpu_count() or 4) // 2)))
    for k, c in enumerate(cands[:deep]):
        try:
            i2, f = _ydl(c["url"], os.path.join(tmp, f"k{k}"), fmt="bv*[height<=360]+ba/b[height<=480]/b", height=360, max_s=1200)
            if not f:
                continue
            fr = _frames_every(f, 2.0, 480); fk = list(pool.map(lambda x: _kp(x[1]), fr))
            def best_of(r_):
                return max(((_inliers(r_, x), j) for j, x in enumerate(fk)), default=(0, None))
            inl = []
            for i, bi in enumerate(pool.map(best_of, rk)):
                inl.append(bi[0])
                if bi[0] > per[i][0]:
                    per[i] = (bi[0], k, fr[bi[1]][1])
            top = sorted(inl, reverse=True)
            c["hits"] = sum(1 for v in inl if v >= MIN_INL)
            c["score"] = round(sum(top[:3]) / 3, 1)                   # mean inliers of its 3 best-matching frames
            c.update(title=i2.get("title") or c["title"], channel=i2.get("uploader") or c.get("channel", ""), views=i2.get("view_count"),
                     duration=i2.get("duration"), upload_date=i2.get("upload_date"))
            print(f"[reverse]   {c['score']:6.1f} inliers, {c['hits']}/{len(rk)} frames  {(c.get('channel') or '')[:20]:20s} {c['title'][:55]}")
            if c["hits"] >= max(3, len(rk) // 2):
                break                                                # most of their frames found in one film: stop downloading
        except Exception as ex:
            c["score"] = None; print(f"[reverse]   skip {c['url']}: {str(ex)[:80]}")
        if os.environ.get("RONA_NO_YT_LOCK"):
            time.sleep(8)                                            # no shared lock: keep >= 8 s between YouTube downloads ourselves
    pool.shutdown()
    ranked = sorted([c for c in cands[:deep] if c.get("score") is not None], key=lambda c: -c["score"])
    best = any(x[1] is not None for x in per)
    if best:                                                         # their frame | the best matching original frame, side by side
        rows = []
        for (t, im), (n_in, kk, fim) in list(zip(rf, per))[:8]:
            a_ = im.resize((320, int(320 * im.height / im.width)))
            row = Image.new("RGB", (650, max(a_.height, 200)), (12, 12, 12)); row.paste(a_, (0, 0))
            if fim is not None and n_in >= MIN_INL:
                b_ = fim.resize((320, int(320 * fim.height / fim.width))); row.paste(b_, (330, 0))
            rows.append(row)
        sheet = Image.new("RGB", (650, sum(r.height + 6 for r in rows)), (12, 12, 12)); y = 0
        for r in rows:
            sheet.paste(r, (0, y)); y += r.height + 6
        sheet.save(os.path.join(ref, "match.jpg"), quality=85)
    segs = [(round(t, 1), cands[kk]["url"] if kk is not None and n_in >= MIN_INL else None, n_in) for (t, _), (n_in, kk, _) in zip(rf, per)]
    for f in glob.glob(os.path.join(tmp, "*")):
        try:
            os.remove(f)
        except OSError:
            pass
    B = beats(ws) if voiced else []
    cuts = _their_cuts(comp)
    wps = len(ws) / max(1, (ws[-1]["e"] - ws[0]["s"]) if ws else 1)
    L = [f"# Reverse: {info.get('title', '')}", "",
         f"Competitor: {info.get('uploader')} - {_fmt_n(info.get('view_count'))} views - {info.get('webpage_url') or url} (PRIVATE reference: never "
         f"use their footage, voice, text or edit; ref/competitor.mp4 stays on this PC)", "",
         "## The original clip they talked over"]
    if ranked:
        top = ranked[0]
        rest = sorted(c["score"] for c in ranked[1:]) or [0.0]
        base = max(4.0, rest[len(rest) // 2])                         # what an unrelated video of the same topic scores
        verdict = ("MATCH" if top["score"] >= 25 and top["score"] >= 2.5 * base else
                   "LIKELY - confirm on ref/match.jpg" if top["score"] >= 18 and top["score"] >= 2 * base else "NOT FOUND - see below")
        top["verdict"] = verdict.split(" ")[0]
        found = not verdict.startswith("NOT")
        L += [f"**{verdict}** ({top.get('hits', 0)}/{len(rf)} of their frames found, {top['score']:.0f} keypoint inliers): {top['title']} - "
              f"{top.get('channel', '')} - {_fmt_n(top.get('views'))} views - {top['url']}", "",
              (f"Next: `python -m studio.shorts source {slug} c1={top['url']}` (its own sound), then `describe {slug}` and LOOK at the sheets."
               if found else "The best candidate above is NOT their footage (too few matching keypoints): do not source it. Read their frames "
               f"(ref/match.jpg, left column: teams, kit colours, sponsor boards, names, on-screen text) and re-run with "
               f"`python -m studio.shorts reverse {slug} <same link> --q \"<what you see>\"` (the download and transcript are reused)."), "",
              "Other candidates:"] + [f"- {c.get('hits', 0)} frames, {c['score']:.0f} inliers: {c['title'][:70]} - {c.get('channel', '')} - {c['url']}"
                                      for c in ranked[1:6]]
        L += ["", "Their frames -> where each one comes from (several originals = a compilation: source each one):"] + \
             [f"- {t:5.1f} s: " + (f"{u} ({n} inliers)" if u else "not found") for t, u, n in segs]
        if top["verdict"] == "NOT":
            L += ["", "Not found on YouTube: the original is often a TikTok / Instagram / X post. Search there with the words below, check the "
                  "competitor's pinned comment, or ask the member for the original link. Never use the competitor's re-upload as footage."]
    else:
        L += ["No candidate could be checked (searches failed): ask the member for the original link."]
    dur_c = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", comp], capture_output=True, text=True).stdout or 0)
    if not ranked or ranked[0].get("verdict") == "NOT":                  # the original is probably off YouTube: frames for a Lens search
        lf = lens_frames(comp, ref)
        if lf:
            L += ["", "Reverse-image search (by hand): upload " + ", ".join(f"ref/{os.path.basename(f)} ({t} s)" for t, f in lf) +
                  " to lens.google.com - TikTok / Instagram originals show up there."]
    NT = niche_target(slug, info, info.get("duration") or dur_c)
    if NT:
        L += ["", f"## Length (the target for OUR short)", f"**{NT[0]} s** = {NT[1]}. `voice` checks the voice-over against it; word target = "
              f"{NT[0]} s x the voice's words/s (fact ~3.1, commentary ~2.7)."] + [f"- {x[0]:.0f} s: {x[2]}" for x in NT[2][:8]]
        print(f"[reverse] LENGTH: {NT[0]} s ({NT[1]}) -> projects/{slug}/shorts.json target_s")
    L += ["", f"## Their edit rhythm ({len(cuts)} cuts in {dur_c:.0f} s = a new shot every {dur_c / (len(cuts) + 1):.1f} s)",
          "Cuts at: " + (", ".join(f"{c:.1f}" for c in cuts[:60]) or "none (one take)")]
    if not voiced:
        L += ["", "## NO VOICE-OVER", f"Their short has no narration ({len(ws)} word(s) heard = lyrics / crowd noise): the story is told by the "
              "on-screen text, labels and the cuts. LOOK at ref/match.jpg (left column) and write down every text line with its time; "
              "make ours as a `textcomm` short (text lines above the clip, the clip's own sound) or a commentary short with OUR voice telling "
              "the same beats. Their music is theirs: use the generated bed / a Kevin MacLeod bed (`sounddesign music`)."]
    L += ["", f"## Their story structure ({len(ws)} words, {wps:.1f} words/s, {ws[-1]['e'] if ws else 0:.1f} s)" + ("" if voiced else " - no voice-over, see above"),
          "Rewrite in OUR words with the same beats in the same order and the same information at each beat (that is why viewers "
          "understood it), but never their sentences, jokes or phrasing. Keep the hook mechanism (what is shown / withheld), the turn, "
          "and the closing question type.", ""]
    L += [f"- {a:5.1f}-{b:5.1f} s  **{tag}**: {txt}" for a, b, tag, txt in B]
    L += ["", "## Writing rules", ("- Same beat order and roughly the same timing per beat (their pacing worked: ~{:.1f} w/s).".format(wps) if voiced else
                                   f"- Same beat order and their shot rhythm (a new shot every ~{dur_c / (len(cuts) + 1):.1f} s); commentary voice 2.5-3.5 w/s."),
          "- Hook in <= 3 s: the situation + the payoff withheld; do not reuse their hook sentence.",
          "- Facts must be checkable from the original clip or its source - no invented details.",
          "- Credit the ORIGINAL creator in the description (sources.json \"credit\" line), never the commentary channel's work as ours."]
    open(_P(slug, "reverse.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump({"competitor": {k: info.get(k) for k in ("title", "uploader", "view_count", "webpage_url", "id")},
               "candidates": ranked, "beats": B}, open(os.path.join(ref, "reverse.json"), "w", encoding="utf-8"), indent=1, default=str)
    # format.json = the FORMAT without their words (beat tags + times + word counts, pace, cuts, length): what
    # `app.shorts_req save-style` keeps as the member's short style (it sits beside reverse.md: tools/free_space.py deletes ref/)
    json.dump({"v": 1, "voiced": bool(voiced), "duration": round(dur_c, 2), "words": len(ws), "wps": round(wps, 2), "vo_s": round(ws[-1]["e"], 2) if ws else 0,
               "cuts": len(cuts), "shot_s": round(dur_c / (len(cuts) + 1), 2), "cut_times": [round(c, 2) for c in cuts[:80]],
               "beats": [{"tag": tag.split(" ")[0], "a": round(a, 2), "b": round(b, 2), "words": len(txt.split())} for a, b, tag, txt in B],
               "target": {"seconds": NT[0], "source": NT[1]} if NT else None,
               "ref_url": info.get("webpage_url") or (url if str(url).startswith("http") else None), "channel_url": info.get("channel_url")},
              open(_P(slug, "format.json"), "w", encoding="utf-8"), indent=1)
    print(f"[reverse] -> projects/{slug}/reverse.md" + (" + ref/match.jpg (LOOK: their frame | the original)" if best else ""))
    if ranked:
        print(f"[reverse] best: {ranked[0].get('hits', 0)}/{len(rf)} frames, {ranked[0]['score']:.0f} inliers - {ranked[0]['title'][:55]} {ranked[0]['url']}")
    return ranked
