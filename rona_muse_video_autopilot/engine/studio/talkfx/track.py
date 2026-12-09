# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx tracking: the speaker's face (centre + width) and person matte for every frame of a range.

Faces: YuNet (cv2.FaceDetectorYN, MIT model in library/talkfx/models/yunet.onnx) on analysis frames (short side 540 px), the face
that continues the previous one wins (else the biggest x score), smoothed forward + backward (no lag; the smoothing of fx.py).
Fallbacks: OpenCV's Haar frontal face -> the top of the person matte -> a fixed "head at 33 %" guess. Raw detections are cached
per video in projects/.matte_cache/<hash>/tfx_faces2_<w>x<h>.json.

Mattes (person = 1): the SAME shared cache the facecam / Head Cast builds use (projects/.matte_cache/<face hash>/m%05d.png, rembg
u2net_human_seg masks of output frame numbers, any size - resized here). Missing frames: the MediaPipe Selfie Segmenter run by
OpenCV's TFLite reader (library/talkfx/models/selfie_segmenter.tflite, Apache 2.0, ~50 ms a frame, no mediapipe package) into
<hash>/tfx2/m%05d.png, or rembg u2net_human_seg every 2nd frame (held) when that model cannot load. Env RONA_TALKFX_MATTE =
auto (default: cache if >= 85 % of the range is cached, else fast) | fast | rembg | cache. Every matte gets fx.py's refinement:
a guided filter on the frame (hair edges), a contrast curve and a 0.65 / 0.35 blend with the previous frame (no flicker).
analyse() does all of it in ONE streamed pass (frames in, uint8 mattes + detections out: a long window never holds its frames) and
also returns the OTHER people in frame (their faces: tracks that share frames with the speaker's, >= 40 % of its width, the matte on
them; their matte: person blobs that do not hold the speaker) - render.py guards their faces, measures how much of the content put
behind the speaker they hide and warns about group shots.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib
import json
import math
import os

import cv2
import numpy as np

# every OpenCV call here that takes a file path goes through cvsafe (bug, 2026-11-12: a tool folder under OneDrive\<Arabic name>:
# OpenCV cannot open a path with non-English letters on Windows - YuNet / the selfie model raised, the Haar fallback loaded EMPTY and
# crashed with '!empty()', cached mattes read None, new ones were never written). ASCII paths: the very same OpenCV calls.
from studio import cvsafe as CV

ROOT =os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, "library", "talkfx", "models")
YUNET = os.path.join(MODELS, "yunet.onnx")
SELFIE = os.path.join(MODELS, "selfie_segmenter.tflite")
CACHE = os.path.join(ROOT, "projects", ".matte_cache")
AN = 540                                            # analysis short side (the facecam / Head Cast mask size)


def video_hash(path):
    """short content hash of a video (size + first / last 4 MB) - the SAME as studio.facecam.face_hash, so a face.mp4 shares its
    folder in projects/.matte_cache with the facecam / Head Cast person masks"""
    sz = os.path.getsize(path); h = hashlib.sha1(str(sz).encode())
    with open(path, "rb") as f:
        h.update(f.read(4 << 20))
        if sz > 8 << 20:
            f.seek(-(4 << 20), 2); h.update(f.read())
    return h.hexdigest()[:16]


def cache_dir(path):
    d = os.path.join(CACHE, video_hash(path))
    os.makedirs(d, exist_ok=True)
    return d


def analysis_size(w, h):
    if w <= h:
        return AN, int(round(AN * h / w / 2)) * 2
    return int(round(AN * w / h / 2)) * 2, AN


# ================================================================ faces
class FaceFinder:
    def __init__(self, aw, ah):
        self.aw, self.ah = aw, ah
        self.yn = None
        if os.path.exists(YUNET) and hasattr(cv2, "FaceDetectorYN"):
            try:
                self.yn = cv2.FaceDetectorYN.create(CV.model_path(YUNET), "", (aw, ah), 0.6, 0.3, 20)
            except cv2.error:
                self.yn = None
        self.haar = None
        if self.yn is None:
            p = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
            self.haar = CV.cascade(p) if os.path.exists(p) else None     # (None when it stays empty: engine "none", no crash)

    @property
    def engine(self):
        return "yunet" if self.yn is not None else ("haar" if self.haar is not None else "none")

    def detect(self, rgb):
        """-> [(cx, cy, w, score)] in analysis px"""
        if self.yn is not None:
            _, f = self.yn.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
            if f is None:
                return []
            return [(float(r[0] + r[2] / 2), float(r[1] + r[3] / 2), float(r[2]), float(r[-1])) for r in f]
        if self.haar is not None:
            g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            fs = self.haar.detectMultiScale(g, 1.15, 5, minSize=(int(self.aw * 0.06), int(self.aw * 0.06)))
            return [(x + w / 2, y + h / 2, float(w), 0.7) for x, y, w, h in fs]
        return []


def speaker_score(d, aw):
    """big x confident x near the frame's centre line (face.mp4 / base.mp4 are reframed ON the speaker, so in a wide group shot the
    speaker stays central and the people around are smaller or off-centre)"""
    return d[2] * d[2] * max(d[3], 0.05) * math.exp(-((d[0] - aw / 2) / (0.3 * aw)) ** 2)


def _near(d, prev):
    return math.hypot(d[0] - prev[0], d[1] - prev[1]) < max(prev[2], 20) * 0.8 and 0.6 < d[2] / max(prev[2], 1) < 1.6


def follow(dets_all, aw, fps, tracks_out=None):
    """one face per frame = the SPEAKER, never hopping to the person behind them: detections are linked into tracks (the same face
    from frame to frame, gaps up to 1.5 s - a talking face is often missed behind a mic), a track's strength = its mean speaker_score x
    sqrt(the share of its frames it was found in), and every frame takes the strongest track that covers it (+-1 s around its ends;
    tracks under 0.25 s only when nothing else is there). A frame where that face was missed stays a gap, interpolated by smooth().
    tracks_out (a list) receives (tracks, pick): pick[i] = the index of the speaker's track at frame i (None = no face)."""
    n = len(dets_all); gap = max(2, int(fps * 1.5)); ext = int(fps * 1.0); short = max(2, int(fps * 0.25))
    tracks = []
    for i, dets in enumerate(dets_all):
        taken = set()
        for d in sorted(dets, key=lambda d: -speaker_score(d, aw)):
            best = None
            for k, t in enumerate(tracks):
                li, ld = t["last"]
                if k not in taken and li < i and i - li <= gap and _near(d, ld):
                    if best is None or math.hypot(d[0] - ld[0], d[1] - ld[1]) < best[1]:
                        best = (k, math.hypot(d[0] - ld[0], d[1] - ld[1]))
            if best is None:
                tracks.append({"pts": {i: d}, "last": (i, d), "first": i}); taken.add(len(tracks) - 1)
            else:
                t = tracks[best[0]]; t["pts"][i] = d; t["last"] = (i, d); taken.add(best[0])
    for t in tracks:
        k = len(t["pts"]); span = t["last"][0] - t["first"] + 1
        t["score"] = sum(speaker_score(d, aw) for d in t["pts"].values()) / k * math.sqrt(k / span)
    out = [None] * n; pick = [None] * n
    for i in range(n):
        span = [k for k, t in enumerate(tracks) if t["first"] - ext <= i <= t["last"][0] + ext]
        span = [k for k in span if len(tracks[k]["pts"]) >= short] or span
        if span:
            k = max(span, key=lambda k: tracks[k]["score"]); t = tracks[k]; pick[i] = k
            if i in t["pts"]:
                out[i] = t["pts"][i][:3]
    if tracks_out is not None:
        tracks_out[:] = [tracks, pick]
    return out


def other_faces(tracks, pick, n, fps, speaker, min_ratio=0.4, min_score=0.78):
    """the OTHER people's faces per frame (analysis px): every track that is not the speaker's at that frame and was found in the
    SAME frames as the speaker's face for >= 0.25 s (a real second person; the speaker's own face after a jump cut is a new track that
    never shares a frame with the old one), sure enough (mean score >= min_score: YuNet's false faces - a chest patch, a logo, hands
    round a mic - score 0.6-0.75, real ones 0.9+), never on the speaker's own chest, inside its own first..last frame (a missed frame
    takes the track's nearest detection), at least min_ratio x the speaker's width -> [[(cx, cy, w), ...] per frame]"""
    short = max(2, int(fps * 0.25)); out = [[] for _ in range(n)]
    for k, t in enumerate(tracks):
        if len(t["pts"]) < short:
            continue
        co = sum(1 for i in t["pts"] if pick[i] is not None and pick[i] != k and i in tracks[pick[i]]["pts"])
        if co < short or np.mean([d[3] for d in t["pts"].values()]) < min_score:
            continue
        keys = sorted(t["pts"])
        for i in range(t["first"], t["last"][0] + 1):
            if pick[i] == k or speaker is None:
                continue
            j = min(keys, key=lambda q: abs(q - i)) if i not in t["pts"] else i
            d = t["pts"][j]; sx, sy, sw = (float(v) for v in speaker[i][:3])
            if d[1] > sy + sw * 0.9 and abs(d[0] - sx) < sw * 1.2:
                continue                                # "a face" on the speaker's own chest: a patch, a logo, hands round a mic
            if d[2] >= min_ratio * max(sw, 1.0):
                out[i].append((float(d[0]), float(d[1]), float(d[2])))
    return out


def matte_face(m):
    """a face guess from the top of the person matte (fx.py's fallback): (cx, cy, w) or None"""
    rows = np.where((m > 0.5).sum(1) > m.shape[1] * 0.01)[0]
    if not len(rows):
        return None
    top = rows[0]; band = m[top:top + max(4, int(m.shape[0] * 0.06))] > 0.5; xs = np.where(band.any(0))[0]
    if not len(xs):
        return None
    fw = max(8.0, (xs.max() - xs.min()) * 0.8)
    return float(xs.mean()), top + fw * 0.7, fw


def smooth(vals, fps, tau=0.18):
    """[(x, y, w) | None] -> array (n, 3): gaps interpolated, forward + backward exponential smoothing (no lag)"""
    idx = [i for i, v in enumerate(vals) if v is not None]
    if not idx:
        return None
    arr = np.array([vals[i] if vals[i] is not None else (np.nan,) * 3 for i in range(len(vals))], np.float64)
    for k in range(3):
        col = arr[:, k]; good = ~np.isnan(col)
        col[~good] = np.interp(np.where(~good)[0], np.where(good)[0], col[good]); arr[:, k] = col
    a = 1 - math.exp(-1 / (fps * tau))
    for i in range(1, len(arr)):
        arr[i] = arr[i - 1] + a * (arr[i] - arr[i - 1])
    for i in range(len(arr) - 2, -1, -1):
        arr[i] = arr[i + 1] + a * (arr[i] - arr[i + 1])
    return arr


def _prev_det(raw, i):
    for j in range(i - 1, max(-1, i - 4), -1):
        if raw[j]:
            return raw[j]
    return None


# ================================================================ mattes
def guided(I, p, r=8, eps=2e-3):
    """fast guided filter (He et al.): the coefficients are solved at half size, applied at full size (same edges, ~3x faster)"""
    h, w = I.shape[:2]
    Is = cv2.resize(I, (w // 2, h // 2), interpolation=cv2.INTER_AREA); ps = cv2.resize(p, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    rr = max(1, r // 2)
    box = lambda x: cv2.boxFilter(x, -1, (2 * rr + 1, 2 * rr + 1))
    mI, mp_ = box(Is), box(ps); a = (box(Is * ps) - mI * mp_) / (box(Is * Is) - mI * mI + eps); b = mp_ - a * mI
    A = cv2.resize(box(a), (w, h), interpolation=cv2.INTER_LINEAR); B = cv2.resize(box(b), (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip(A * I + B, 0, 1)


_NET = {}


def _selfie():
    if "selfie" not in _NET:
        net = None
        if os.path.exists(SELFIE) and hasattr(cv2.dnn, "readNetFromTFLite"):
            try:
                net = cv2.dnn.readNetFromTFLite(CV.model_path(SELFIE))
                net.setInput(np.zeros((1, 3, 256, 256), np.float32)); net.forward()
            except cv2.error:
                net = None
        _NET["selfie"] = net
    return _NET["selfie"]


def _rembg():
    if "rembg" not in _NET:
        try:
            import truststore; truststore.inject_into_ssl()
        except ImportError:
            pass
        from rembg import new_session
        try:
            _NET["rembg"] = new_session("u2net_human_seg")
        except Exception:
            _NET["rembg"] = new_session("u2netp")
    return _NET["rembg"]


def fast_mask(rgb):
    """MediaPipe Selfie Segmenter through OpenCV: person probability at the frame's size (float 0-1)"""
    net = _selfie()
    blob = cv2.dnn.blobFromImage(cv2.resize(rgb, (256, 256), interpolation=cv2.INTER_AREA), 1 / 255.0)
    net.setInput(blob)
    out = net.forward().reshape(256, 256).astype(np.float32)
    return cv2.resize(out, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)


def rembg_mask(rgb):
    from PIL import Image
    from rembg import remove
    m = remove(Image.fromarray(rgb), session=_rembg(), only_mask=True).convert("L")
    return np.asarray(m, np.float32) / 255.0


def engine_choice(n_cached, n):
    e = os.environ.get("RONA_TALKFX_MATTE", "auto").lower()
    if e == "auto":
        if n and n_cached / n >= 0.85:
            return "cache"
        return "fast" if _selfie() is not None else "rembg"
    if e == "fast" and _selfie() is None:
        return "rembg"
    return e


def _load(p, aw, ah):
    m = CV.imread(p, cv2.IMREAD_GRAYSCALE)
    if m is None:
        return None
    if m.shape[:2] != (ah, aw):
        m = cv2.resize(m, (aw, ah), interpolation=cv2.INTER_LINEAR)
    return m.astype(np.float32) / 255.0


def smooth_faces(raw, n, fps, aw, ah, mattes=None, log=print):
    """the speaker's face per frame [(cx, cy, w) | None] -> array (n, 3) in analysis px: each shot smoothed on its own (a jump cut
    moves the face at once, never a slide); no face at all -> the top of the person matte, else a centred head guess"""
    if not any(raw) and mattes is not None:          # no face detected at all: the top of the person matte (fx.py's fallback)
        raw = [matte_face(m.astype(np.float32) / 255 if m.dtype == np.uint8 else m) for m in mattes]
    sm = None
    if any(raw):
        cuts = [0] + [i for i in range(1, len(raw)) if raw[i] and _prev_det(raw, i) and
                      math.hypot(raw[i][0] - _prev_det(raw, i)[0], raw[i][1] - _prev_det(raw, i)[1]) > 0.6 * raw[i][2]] + [len(raw)]
        parts = [smooth(raw[a:b], fps) for a, b in zip(cuts, cuts[1:])]
        if all(p_ is not None for p_ in parts):
            sm = np.concatenate(parts)
        else:
            sm = smooth(raw, fps)
    if sm is None:
        log("[talkfx] no face found in the range - effects use a centred head guess")
        sm = np.tile([aw / 2, ah * 0.33, aw * 0.18], (n, 1))
    return sm


def others_matte(m8, face, others=(), min_area=0.012):
    """the OTHER people in a frame's matte (uint8 analysis size) -> uint8 matte of them, or None: every person blob that does not
    hold the speaker's face (a blob under min_area of the frame is noise), and - when people touch and the segmenter gives one blob
    for all of them - the pixels nearer another person's face than the speaker's (each face claims its head and the body below it)"""
    bw = m8 > 127
    if not bw.any():
        return None
    h, w = m8.shape; fx, fy, fw = (float(v) for v in face)
    out = np.zeros((h, w), bool)
    nl, lab, stats, _ = cv2.connectedComponentsWithStats(bw.astype(np.uint8), connectivity=8)
    if nl > 2:
        x0, x1 = int(max(0, fx - fw * 0.4)), int(min(w, fx + fw * 0.4)); y0, y1 = int(max(0, fy - fw * 0.5)), int(min(h, fy + fw * 0.5))
        box = lab[y0:y1, x0:x1]
        cnt = np.bincount(box.ravel(), minlength=nl) if box.size else np.zeros(nl, np.int64)
        cnt[0] = 0
        spk = int(cnt.argmax()) if cnt.max() > 0 else int(np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1)
        keep = np.zeros(nl, bool)
        keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area * h * w
        keep[spk] = False
        out |= keep[lab]
    if others:
        yy, xx = np.ogrid[0:h, 0:w]

        def dist(f):                                    # a face's reach: its head round it, its body hanging below it
            dx = (xx - f[0]) / max(f[2], 1.0); dy = (yy - f[1]) / max(f[2], 1.0)
            return dx * dx + np.where(dy > 0, (dy / 2.5) ** 2, dy * dy)
        ds = dist((fx, fy, fw))
        for f in others:
            out |= bw & (dist(f) < ds)
    if not out.any():
        return None
    return np.where(out, m8, 0).astype(np.uint8)


class _Mattes:
    """the person matte frame by frame (streamed: one analysis frame in, one refined uint8 matte out) from the shared cache / the
    selfie segmenter / rembg - the rules of the module docstring"""

    def __init__(self, video, f0, n, aw, ah):
        self.aw, self.ah, self.n = aw, ah, n
        cdir = cache_dir(video); tdir = os.path.join(cdir, "tfx2"); os.makedirs(tdir, exist_ok=True)   # tfx2: the frame-exact decode
        self.shared = [os.path.join(cdir, f"m{f0 + i:05d}.png") for i in range(n)]
        self.own = [os.path.join(tdir, f"m{f0 + i:05d}.png") for i in range(n)]
        have = [i for i in range(n) if os.path.exists(self.shared[i])]
        self.eng = engine_choice(len(have), n)
        if self.eng == "cache" and not have:
            raise RuntimeError("no cached masks for this range (RONA_TALKFX_MATTE=cache)")
        self.have = have; self.prev = None; self.prev_raw = None; self.todo = 0

    def raw(self, i, small):
        if self.eng == "cache":                       # gaps: the nearest cached frame
            j = i if os.path.exists(self.shared[i]) else min(self.have, key=lambda j: abs(j - i))
            return _load(self.shared[j], self.aw, self.ah)
        if self.eng == "fast" and os.path.exists(self.own[i]):
            m = _load(self.own[i], self.aw, self.ah)
            if m is not None:
                return m
        if self.eng == "rembg":
            if os.path.exists(self.shared[i]):
                m = _load(self.shared[i], self.aw, self.ah)
                if m is not None:
                    return m
            if i % 2 == 1 and self.prev_raw is not None:
                return self.prev_raw                  # u2net every 2nd frame, held between
        m = fast_mask(small) if self.eng == "fast" else rembg_mask(small)
        self.todo += 1
        CV.imwrite(self.own[i] if self.eng == "fast" else self.shared[i], (np.clip(m, 0, 1) * 255).astype(np.uint8))
        return m

    def next(self, i, small):
        """fx.py's refinement: a guided filter on the frame (hair edges), a contrast curve, a 0.65 / 0.35 blend with the previous
        frame (no flicker) -> uint8"""
        r = self.raw(i, small); self.prev_raw = r
        g = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        m = np.clip((guided(g, r) - 0.5) * 1.6 + 0.5, 0, 1)
        if self.prev is not None:
            m = 0.65 * m + 0.35 * self.prev
        self.prev = m
        return (m * 255 + 0.5).astype(np.uint8)


def analyse(video, f0, frames, n, fps, log=print, progress=None):
    """ONE streamed pass over the analysis frames (an iterable of n RGB uint8 frames at analysis_size, frames f0.. of `video`): the
    refined person matte + every face of every frame, without ever holding the frames themselves (a long window stays a few
    hundred MB, not GBs) -> dict
      mattes  [uint8 HxW] per frame (refined)          faces   (n, 3) the speaker's face (cx, cy, w), smoothed (analysis px)
      others  [[(cx, cy, w)]] the other people's faces (>= 40 % of the speaker's width, the matte on them)
      omask   [uint8 HxW | None] the other people's matte (person blobs that do not hold the speaker)
      group   {"frames": share of frames with another face, "area": mean share of the frame the other people cover}
      eng     the matte engine"""
    ms = None; dets_all = []; mts = []; ff = None; new = 0; cache = None; cfile = None; aw = ah = 0
    for i, fr in enumerate(frames):
        if i >= n:
            break
        if ms is None:
            ah, aw = fr.shape[:2]
            ms = _Mattes(video, f0, n, aw, ah)
            cfile = os.path.join(cache_dir(video), f"tfx_faces2_{aw}x{ah}.json")   # 2: frame-exact decode (v1 = one frame off)
            try:
                cache = json.load(open(cfile, encoding="utf-8"))
            except (OSError, ValueError):
                cache = {}
        mts.append(ms.next(i, fr))
        key = str(f0 + i)
        if key in cache:
            dets = [tuple(d) for d in cache[key]]
        else:
            ff = ff or FaceFinder(aw, ah)
            dets = ff.detect(fr); cache[key] = [list(map(lambda v: round(v, 2), d)) for d in dets]; new += 1
        dets_all.append(dets)
        if progress and ms.todo and ms.todo % 15 == 0:
            progress(ms.todo)
    if ms is None:
        raise RuntimeError(f"could not decode {video} at frame {f0}")
    while len(mts) < n:                               # the video ended early: hold its last frame (like the full-size decode)
        mts.append(mts[-1]); dets_all.append(dets_all[-1])
    if ms.todo:
        log(f"[talkfx] person matte: {ms.todo} new frame(s) with {'the selfie segmenter' if ms.eng == 'fast' else 'rembg u2net_human_seg'}")
    if new:
        try:
            json.dump(cache, open(cfile, "w", encoding="utf-8"))
        except OSError:
            pass
    tr = []
    raw = follow(dets_all, aw, fps, tracks_out=tr)
    sm = smooth_faces(raw, n, fps, aw, ah, mts, log)
    oth = other_faces(tr[0], tr[1], n, fps, sm) if tr else [[] for _ in range(n)]
    for i in range(n):                                # a face on a poster / screen is no person: the matte must be on it
        oth[i] = [f for f in oth[i] if mts[i][int(min(ah - 1, max(0, f[1]))), int(min(aw - 1, max(0, f[0])))] > 100]
    om = [others_matte(mts[i], sm[i], oth[i]) for i in range(n)]
    group = {"frames": sum(1 for o in oth if o) / max(n, 1),
             "area": float(np.mean([0.0 if o is None else (o > 127).mean() for o in om])) if n else 0.0}
    return {"mattes": mts, "faces": sm, "others": oth, "omask": om, "group": group, "eng": ms.eng}
