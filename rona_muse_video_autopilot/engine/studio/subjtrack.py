# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""SUBJECT TRACK (2026-11-16, Video Reaper phase 2 - Rona Studio kit, studio/reapkit.py, ON since 2026-11-17): where a face, a person
or a car is in a shot's own picture, sample by sample, measured ONCE when the page is built, so a ring, a bracket or a spotlight
follows it through the shot. The 2026-11-14 diagnosis of two members' reaps of a GTA 6 channel: "overlays cannot follow a moving
subject" (his rings sit on faces, his brackets on cars, his spotlights on whoever he names).

  track(path, start=0.0, dur=3.0, subject="face", at=None, fps=10) -> {"v", "found", "engine", "subject", "size": [w, h], "fps",
        "still", "fixed", "lost": <s> | None, "why", "looked", "lifted", "head", "samples": [[t, cx, cy, w, h], ...]}
        t = seconds after `start` in the FILE's own time; cx / cy / w / h = fractions of its frame (the subject's box); looked = what it
        looked for, in plain words (a not-found line in the build log says it); lifted = the clip was dim and brightened first; head
        (a person) = its head's centre under the top of its box, in box widths (HEAD_AT - a spotlight aims there)
  hint(at) -> (x, y) fractions | None        "left" / "right" / "center" / "top" / "bottom" (also "top left"), or [x%, y%]

A DIM clip (2026-11-17, VERSION 2 - the Glooby re-reap's room clip, a man in a game room at 12 % brightness): its first frame's mean
brightness under DIM = every frame through ONE gamma curve that lifts that mean to LIFT_TO, before any detector (no contrast trick:
CLAHE stretched a dim clip's compression noise and the people detector then lost a figure it found without it); a clip lit well
enough is used as it is.
The detectors (nothing is downloaded - a model already in the repo or one built into OpenCV):
  face     YuNet (cv2.FaceDetectorYN, library/talkfx/models/yunet.onnx through studio/talkfx/track.py's FaceFinder; OpenCV's Haar face
           when it cannot load) on every sample. The face nearest `at` (else the biggest, most central one, talkfx's speaker score)
           is the subject; each next sample takes the face nearest its last place, of a like size.
  person   the whole figure under that face (about 2.6 face widths wide, from just above the head down 7 face widths); no face at
           the start: OpenCV's HOG people detector (built in) on its first 0.4 s, then followed with KLT - its picture padded below
           with its own edge rows (2026-11-17: a figure the frame cuts - a man walking away, cut at the thighs - is whole to it), each
           window shrunk to the figure in it (from the top of its head down) and clipped to the frame. 2026-11-17 review: a person is
           one the track HOLDS - a face held under HOLD_S (one sample of a dim clip brightened) never pre-empts the people detector,
           a figure under MIN_FIG of the picture's short side is none (the detector's smallest windows: a corridor wall), and a person
           lost under HOLD_S after it is found is not found (a follower says so in the build log, never a light for a moment).
           2026-11-17 (the round-2 audit: on a clip with NOBODY in it the detector took the VICE sign's tall I on its two posts for a
           figure, and the spotlight dimmed the frame round the letter): every figure the detector finds is checked by the repo's own
           person segmenter (_person: studio/talkfx/track.py's MediaPipe selfie segmenter) - one it sees no person in (under
           PERSON_MIN) is none, so a sign's letter is never a person. 2026-11-18 (the verify of that fix: in the real render the
           spotlight left the man walking away for the man in the red cap - ONE crop of the build's own copy of the clip read him
           0.276): the segmenter now and then misreads one crop - nobody in a real person, a person in a game's round minimap - so a
           figure is read in seven crops round it, a few per cent apart (PERSON_CROPS), and the middle read counts (the median):
           one misread never decides; a sign's letter reads nobody in every crop.
  car / any other word   the region that moves AGAINST the rest of the frame - dense optical flow minus the frame's own motion -,
           so both a car crossing a still shot and the car a panning camera keeps in frame are found; or the box at `at`. Then KLT
           feature tracking from sample to sample, each point checked forward and backward.
LOST: a face not found near its last place for LOST_S (0.3 s), or a KLT box left with too few points / jumping / leaving the frame =
the track ends there ("lost" = that time, the samples stop): an overlay fades out there, never sits on the wrong spot. A face found
again later is never taken back (it may be someone else).
FIXED: a still picture, or a subject whose centre moves less than FIXED_SPREAD of the frame = one position (no jitter).
NOT FOUND: no face / person / moving region at the start (and no hint) - found False + why; never a guess.
Smoothing: a centred moving average of SMOOTH samples (no lag); short gaps (<= LOST_S) are filled in a straight line.
CACHE: <env RONA_SUBJTRACK_CACHE, else projects/.matte_cache/subjtrack>/<sha1 of the file's size + its first / last MB + the
arguments + VERSION>.json - a render part, a rebuild and a preview read it back instead of measuring again.
Every OpenCV call that takes a file path goes through studio/cvsafe.py (a tool folder with non-English letters, 2026-11-12).
Checks: python tools/reaper_kit_selftest.py (section 2 - synthetic clips: a drawn face, a textured block for a car).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = 5               # 2 (2026-11-17): a dim clip brightened first, the people detector on a padded picture (a v1 cache is not read)
#                           3 (2026-11-17 review): a person is one the track holds (HOLD_S), a figure never under MIN_FIG
#                           4 (2026-11-17, the round-2 audit's false person): a figure is one the person segmenter sees (PERSON_MIN)
#                             - a v3 cache (the VICE sign's I taken for a person) is not read
#                           5 (2026-11-18, the verify of that fix): a figure's median read of seven crops (PERSON_CROPS) - a v4 cache
#                             (the man in the dim room dropped on one crop's misread, the man in the red cap lit instead) is not read
LOST_S = 0.3              # a face missing longer than this near its last place = lost (the track ends)
DIM = 0.25                # (2026-11-17) a clip whose first frame's mean brightness (0-1) is under this is brightened before any detector
LIFT_TO = 0.42            # ... one gamma curve for every frame, that lifts that mean to this
HOG_MIN = 0.3             # (2026-11-17) the people detector's weakest window taken (its SVM's margin: a figure scores ~0.8-1.9 here)
MIN_FIG = 0.27            # (2026-11-17 review) the people detector's smallest figure taken, in its picture's short side: the 360 px
#                           pass's own smallest window (its figure = 76 % of 128 px of 360) - never the 540 px retry's smaller windows
#                           nor a sliver the frame's edge cuts, where its false hits are (slider 1's dim shooting clip: a plain corridor
#                           wall 0.21 of the frame high; a minimap; a car's wheel arch)
HOLD_S = 0.5              # (2026-11-17 review) a person is one its track holds this long: a face seen for less (one sample of a dim
#                           clip brightened - slider 3's room clip) never stands for the person, and a person lost sooner is none
PERSON_MIN = 0.3          # (2026-11-17, the round-2 audit's false person) the person segmenter's least share of a figure (_person)
#                           measured on the Glooby re-reap's clips: every person's window in a clip's first 0.4 s 0.49-1.0 (the man in
#                           each dim room clip 0.49-0.79), the VICE sign's I 0.0, synthetic bright letters on plain / grainy / wired
#                           skies under 0.03. 2026-11-18 (the verify: those were the demo's own clips - the BUILD tracks its own copy,
#                           projects/_reapprev_<id>/pool, encoded twice more, where ONE crop read that man 0.276, and 0.03 in another
#                           encode): the median of PERSON_CROPS reads the man in each room clip 0.69 or more in every window of every
#                           frame, the demo's clips and the build's copies alike (one crop: down to 0.03), the man in the red cap 0.31
#                           or more (one crop: 0.02); the VICE sign's I 0.0, the synthetic letters 0.0
PERSON_CROPS = ((1.15, 0.0, 0.0), (1.15, -0.04, 0.0), (1.15, 0.04, 0.0), (1.15, 0.0, -0.04), (1.15, 0.0, 0.04), (1.05, 0.0, 0.0),
                (1.25, 0.0, 0.0))  # (2026-11-18) the square crops round a figure the segmenter reads it in: (side in figure heights,
#                           shift right, shift down, in sides) - the 1.15 crop, moved 4 % of its side each way, a little smaller and
#                           bigger; the MEDIAN read counts. Made for selfies, the segmenter now and then misreads one crop: the dim
#                           room's man anywhere from 0.0 to 0.85 as that crop moves or grows by a few per cent; a game's round minimap
#                           a person in a crop that shows it whole. Every 0.1 s in-point of the Glooby clips: the BEST read of crops
#                           1.15 / 1.5 / 2 x the figure took the aerial clips' minimap for a person from 17 more in-points than the
#                           one crop; this median from 5 more (gta4heli 2.2 - 2.6 s) - and h_gear's landing gear from 6 fewer, and
#                           the man in the dim room from every in-point (the one crop took the red-cap man from 6 of the build's copy)
PEOPLE = ("person", "people", "man", "woman", "player", "character", "body", "figure")
HEAD_AT = {"face": 0.33, "figure": 0.19}   # (2026-11-17) a person's head centre under the top of its box, in box widths: the figure
#                                            under a face (_person_of: exact), a people-detector figure (its window's own proportions)
FIXED_SPREAD = 0.01       # a centre that moves less than this (fraction of the frame's width) all along = one fixed position
SMOOTH = 5                # samples in the centred moving average
AN_SHORT = 540            # the analysis picture's short side (YuNet), never more than the file's own (a 360p clip stays 360p)
PICS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
_DIRS = {"left": (0.25, None), "right": (0.75, None), "center": (0.5, 0.5), "centre": (0.5, 0.5), "middle": (0.5, 0.5),
         "top": (None, 0.3), "bottom": (None, 0.72), "up": (None, 0.3), "down": (None, 0.72)}


def cache_dir():
    d = os.environ.get("RONA_SUBJTRACK_CACHE") or os.path.join(ROOT, "projects", ".matte_cache", "subjtrack")
    os.makedirs(d, exist_ok=True)
    return d


def _fingerprint(path):
    """size + the first / last MB of the file (a re-encode of the same clip is another file)"""
    h = hashlib.sha1()
    sz = os.path.getsize(path)
    h.update(str(sz).encode())
    with open(path, "rb") as f:
        h.update(f.read(1 << 20))
        if sz > 2 << 20:
            f.seek(-(1 << 20), 2)
            h.update(f.read())
    return h.hexdigest()


def hint(at):
    """a planner's / the reap's hint where the subject is -> (x, y) fractions of the frame (either may be None) | None"""
    if at is None or at == "" or at is False:
        return None
    if isinstance(at, (list, tuple)) and len(at) >= 2:
        try:
            x, y = float(at[0]), float(at[1])
        except (TypeError, ValueError):
            return None
        x, y = (x / 100.0 if x > 1.0 else x), (y / 100.0 if y > 1.0 else y)
        return (min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0))
    words = re.findall(r"[a-z]+", str(at).lower())
    x = y = None
    for w in words:
        dx, dy = _DIRS.get(w, (None, None))
        x = dx if dx is not None and (x is None or w not in ("center", "centre", "middle")) else x
        y = dy if dy is not None and (y is None or w not in ("center", "centre", "middle")) else y
    return (x, y) if (x is not None or y is not None) else None


def _box_hint(at):
    """[x%, y%, w%, h%] -> (cx, cy, w, h) fractions | None"""
    if isinstance(at, (list, tuple)) and len(at) >= 4:
        try:
            v = [float(a) for a in at[:4]]
        except (TypeError, ValueError):
            return None
        v = [a / 100.0 if a > 1.0 else a for a in v]
        if v[2] > 0 and v[3] > 0:
            return (v[0], v[1], v[2], v[3])
    return None


# ================================================================================================ frames
def _is_pic(path):
    return str(path).lower().endswith(PICS)


def _frames(path, start, dur, fps):
    """[(t, rgb picture)] of the file at start + k / fps (t from start), and the file's (w, h); a picture: one frame, still=True"""
    import cv2
    from studio import cvsafe as CV
    if _is_pic(path):
        img = CV.imread(path)
        if img is None:
            return [], (0, 0), True
        return [(0.0, cv2.cvtColor(img, cv2.COLOR_BGR2RGB))], (img.shape[1], img.shape[0]), True
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return [], (0, 0), False
    try:
        sfps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        sfps = sfps if 1.0 < sfps < 240.0 else 25.0
        w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        n = max(1, int(math.floor(max(dur, 0.0) * fps + 1e-6)) + 1)
        want = [int(round((start + k / fps) * sfps)) for k in range(n)]
        first = max(0, want[0])
        if first:
            cap.set(cv2.CAP_PROP_POS_FRAMES, first)
        idx, out = first, []
        for k, fi in enumerate(want):
            frame = None
            while idx <= fi:
                okr = cap.grab()
                if not okr:
                    break
                if idx == fi:
                    okr, frame = cap.retrieve()
                    if not okr:
                        frame = None
                idx += 1
            if frame is None:
                break                                    # (the file ends: the samples stop here, it is no loss)
            out.append((k / fps, cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        return out, (w, h), False
    finally:
        cap.release()


def _resize(img, short):
    import cv2
    h, w = img.shape[:2]
    if min(w, h) <= short:
        return img, 1.0
    s = short / float(min(w, h))
    return cv2.resize(img, (int(round(w * s)), int(round(h * s))), interpolation=cv2.INTER_AREA), s


def _lift(frames):
    """2026-11-17 (the Glooby re-reap's dim room clip): a DIM clip (its first frame's mean brightness under DIM) -> its frames through
    ONE gamma curve that lifts that mean to LIFT_TO (the same curve for every frame: a track never jumps with the light), True; a clip
    lit well enough -> its frames as they are, False"""
    import cv2
    import numpy as np
    if not frames:
        return frames, False
    m = float(cv2.cvtColor(frames[0][1], cv2.COLOR_RGB2GRAY).mean()) / 255.0
    if m >= DIM:
        return frames, False
    g = max(0.35, math.log(LIFT_TO) / math.log(max(m, 0.02)))
    lut = np.array([min(255, int(((i / 255.0) ** g) * 255.0 + 0.5)) for i in range(256)], np.uint8)
    return [(t, cv2.LUT(img, lut)) for t, img in frames], True


# ================================================================================================ faces
def _faces(frames, size, at):
    """face detections per frame -> [(t, (cx, cy, w, h) fractions | None)] for ONE face, and the engine"""
    from studio.talkfx import track as TT
    if not frames:
        return [], "none"
    small, _ = _resize(frames[0][1], AN_SHORT)
    ah, aw = small.shape[:2]
    ff = TT.FaceFinder(aw, ah)
    dets = []
    for t, img in frames:
        sm, _ = _resize(img, AN_SHORT)
        if sm.shape[:2] != (ah, aw):
            import cv2
            sm = cv2.resize(sm, (aw, ah), interpolation=cv2.INTER_AREA)
        # YuNet gives (cx, cy, w, score) in analysis px; the box is about square (w x 1.15 w)
        dets.append((t, [(d[0] / aw, d[1] / ah, d[2] / aw, d[2] * 1.15 / ah, d[3]) for d in ff.detect(sm)]))
    hp = hint(at)
    start = next((k for k, (t, ds) in enumerate(dets) if ds and t <= 0.4 + 1e-6), None)
    if start is None:
        return [], ff.engine
    ds = dets[start][1]
    if hp:
        pick = min(ds, key=lambda d: math.hypot((d[0] - hp[0]) if hp[0] is not None else 0.0,
                                                (d[1] - hp[1]) if hp[1] is not None else 0.0))
    else:
        pick = max(ds, key=lambda d: d[2] * d[2] * max(d[4], 0.05) * math.exp(-((d[0] - 0.5) / 0.3) ** 2))
    out = [(dets[k][0], None) for k in range(start)] + [(dets[start][0], pick[:4])]
    last, miss_since = pick, None
    for t, ds in dets[start + 1:]:
        near = [d for d in ds if math.hypot(d[0] - last[0], (d[1] - last[1]) * size[1] / max(size[0], 1)) < max(last[2], 0.03) * 0.9
                and 0.6 < d[2] / max(last[2], 1e-6) < 1.6]
        if near:
            d = min(near, key=lambda d: math.hypot(d[0] - last[0], d[1] - last[1]))
            out.append((t, d[:4]))
            last, miss_since = d, None
        else:
            miss_since = t if miss_since is None else miss_since
            if t - miss_since > LOST_S - 1e-6:
                out.append((miss_since, "lost"))
                break
            out.append((t, None))
    return out, ff.engine


def _person_of(face, aspect):
    """the figure under a face (fractions; aspect = the frame's width / height): ~2.6 face widths wide, from just above the head
    down ~7 face widths (clipped to the frame)"""
    cx, cy, w, h = face
    top = max(0.0, cy - 0.75 * h)
    bot = min(1.0, top + 7.0 * w * aspect)
    bw = min(1.0, 2.6 * w)
    return (cx, (top + bot) / 2.0, bw, bot - top)


def _hog(img, at):
    """OpenCV's own people detector on one frame -> (cx, cy, w, h) fractions of the FIGURE | None (the person nearest the hint, else
    the biggest). 2026-11-17 (the Glooby re-reap: a man walking away through a dim game room, cut at the thighs by the frame's bottom,
    was never found - the detector sees a figure only whole in its window): the picture is padded with its own edge rows below (half
    its height) and above (a tenth), so a figure the frame cuts is whole to it - at 360 px high, then at 540 when nothing is found.
    Each window is shrunk to the figure in it (the detector's 64 x 128 window keeps a margin round the body: the figure is its middle
    55 % wide, 12 % to 88 % high - its box starts at the top of the head) and clipped to the frame; a window under HOG_MIN is none,
    and so is a figure under MIN_FIG of the picture's short side (2026-11-17 review: the 540 px retry kept a plain corridor wall 0.21
    of the frame high on slider 1's dim shooting clip), and (2026-11-17, the round-2 audit) one the person segmenter sees no person in
    (_person under PERSON_MIN: the VICE sign's tall I on its two posts) - checked before the choice, so a sign never wins over a person
    beside it"""
    import cv2
    import numpy as np
    from studio import cvsafe
    cvsafe.cpu_only()                                        # FIRST, before the detector is made (2026-11-21: OpenCL started on a
    hog = cv2.HOGDescriptor()                                #  worker thread - no exit on Windows; 2026-11-22 review: setSVMDetector
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())   # already starts it - its OpenCL copy is a UMat)
    boxes, seen = [], set()
    for short in (360, 540):
        sm, _ = _resize(img, short)
        H, W = sm.shape[:2]
        if (W, H) in seen:                                   # (a clip smaller than 540: once is enough)
            continue
        seen.add((W, H))
        top = int(round(0.1 * H))
        g = cv2.copyMakeBorder(cv2.cvtColor(sm, cv2.COLOR_RGB2GRAY), top, int(round(0.5 * H)), 0, 0, cv2.BORDER_REPLICATE)
        rects, weights = hog.detectMultiScale(g, winStride=(8, 8), padding=(8, 8), scale=1.05)
        for (x, y, w, h), v in zip(rects, np.ravel(weights) if len(rects) else []):
            y0, y1 = max(0.0, (y - top + 0.12 * h) / H), min(1.0, (y - top + 0.88 * h) / H)
            if float(v) >= HOG_MIN and (y1 - y0) * H >= MIN_FIG * min(W, H):
                boxes.append(((x + w / 2.0) / W, (y0 + y1) / 2.0, min(1.0, 0.55 * w / W), y1 - y0))
        boxes = [b for b in boxes if _person(img, b) >= PERSON_MIN]   # (2026-11-17: a figure the person segmenter sees nobody in)
        if boxes:
            break
    if not boxes:
        return None
    hp = hint(at)
    if hp:
        return min(boxes, key=lambda b: math.hypot(b[0] - (hp[0] if hp[0] is not None else b[0]), b[1] - (hp[1] if hp[1] is not None else b[1])))
    return max(boxes, key=lambda b: b[2] * b[3])


def _person(img, box):
    """(2026-11-17, the round-2 audit's NEW bug: on a clip with NOBODY in it - the VICE sign at sunset - the people detector took the
    sign's tall I on its two posts for a figure, ONE weak window, and the spotlight dimmed the frame round the letter) how much of a
    people-detector figure (cx, cy, w, h fractions of img) the repo's own person segmenter calls a person: studio/talkfx/track.py's
    MediaPipe selfie segmenter (through OpenCV, library/talkfx/models - nothing is downloaded) on a square crop round the figure (1.15
    x its height), its mask's mean down each column of the figure's rows across the detector's whole window (the figure is its middle
    55 %), and of those columns the best fifth (the 80th percentile: a person a little off the window's middle still counts) -> 0-1;
    0 when the segmenter cannot load (a figure is never taken unseen). 2026-11-18 (the verify of that fix FAILED: in the real render
    the spotlight left the man walking away through the dim room for the man in the red cap - the 1.15 crop of the BUILD's own copy
    of the clip read him 0.276, the demo's own clip 0.49): the segmenter, made for selfies, now and then misreads ONE crop - nobody in
    a real person, a person in a game's round minimap shown whole - so the figure is read in the seven crops of PERSON_CROPS (the 1.15
    crop, moved 4 % of its side each way, a little smaller and bigger) and the median read counts: one misread never decides; a
    sign's letter reads nobody in every crop"""
    import numpy as np
    from studio.talkfx import track as TT
    if TT._selfie() is None:
        return 0.0
    H, W = img.shape[:2]
    cx, cy, bw, bh = box
    ww = bw / 0.55
    reads = []
    for k, dx, dy in PERSON_CROPS:                           # (2026-11-18: one crop's misread never decides)
        side = max(16, int(round(k * max(bh * H, bw * W))))
        x0, y0 = int(round(cx * W - side / 2.0 + dx * side)), int(round(cy * H - side / 2.0 + dy * side))
        a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + side), min(H, y0 + side)
        r0, r1 = max(0, int((cy - bh / 2) * H) - y0), min(side, int((cy + bh / 2) * H) - y0)
        c0, c1 = max(0, int((cx - ww / 2) * W) - x0), min(side, int((cx + ww / 2) * W) - x0)
        if c <= a or d <= b or r1 <= r0 or c1 <= c0:
            reads.append(0.0)
            continue
        crop = np.zeros((side, side, 3), img.dtype)
        crop[b - y0:d - y0, a - x0:c - x0] = img[b:d, a:c]
        m = TT.fast_mask(crop)
        reads.append(float(np.percentile(m[r0:r1, c0:c1].mean(axis=0), 80)))
    return float(np.median(reads))


# ================================================================================================ moving regions + KLT
def _gray(img, width=None):
    import cv2
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    if width and g.shape[1] > width:
        s = width / float(g.shape[1])
        g = cv2.resize(g, (width, int(round(g.shape[0] * s))), interpolation=cv2.INTER_AREA)
    return g


KW = 480                  # the KLT / moving-region picture's width


def _lk(g0, g1, pts):
    """KLT of pts from g0 to g1, checked backward -> (p0, p1) of the points that hold (forward-backward error < 1 px)"""
    import cv2
    import numpy as np
    if pts is None or len(pts) == 0:
        return np.zeros((0, 2), np.float32), np.zeros((0, 2), np.float32)
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts, None, winSize=(21, 21), maxLevel=3)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, nxt, None, winSize=(21, 21), maxLevel=3)
    fb = np.linalg.norm((pts - back).reshape(-1, 2), axis=1)
    good = (st.reshape(-1) == 1) & (st2.reshape(-1) == 1) & (fb < 1.0)
    return pts.reshape(-1, 2)[good], nxt.reshape(-1, 2)[good]


def _frame_motion(g0, g1):
    """the frame's own motion from g0 to g1 (a pan / a shake: the median motion of corners all over the picture) -> (dx, dy) px"""
    import cv2
    import numpy as np
    pts = cv2.goodFeaturesToTrack(g0, maxCorners=300, qualityLevel=0.01, minDistance=8)
    p0, p1 = _lk(g0, g1, pts)
    if len(p0) < 8:
        return np.zeros(2, np.float32)
    return np.median(p1 - p0, axis=0)


def _moving_region(frames):
    """the region that moves AGAINST the frame's own motion over the first 0.2 s (corners whose motion differs from the frame's -
    a car crossing a still shot, or the car a panning camera keeps in frame) -> (cx, cy, w, h) fractions of frame 0 | None"""
    import cv2
    import numpy as np
    if len(frames) < 2:
        return None
    g0 = _gray(frames[0][1], KW)
    g2 = _gray(frames[min(2, len(frames) - 1)][1], KW)
    H, W = g0.shape
    pts = cv2.goodFeaturesToTrack(g0, maxCorners=500, qualityLevel=0.01, minDistance=5)
    p0, p1 = _lk(g0, g2, pts)
    if len(p0) < 10:
        return None
    v = p1 - p0
    glob = np.median(v, axis=0)
    r = np.linalg.norm(v - glob, axis=1)
    thr = max(1.5, 4.0 * float(np.median(r)))
    mv = p0[r > thr]
    if len(mv) < 6 or len(mv) > 0.6 * len(p0):
        return None
    m = np.zeros((H, W), np.uint8)
    rad = max(6, int(0.035 * W))
    for x, y in mv:
        cv2.circle(m, (int(x), int(y)), rad, 255, -1)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        return None
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    inside = np.array([lab[min(H - 1, int(y)), min(W - 1, int(x))] == i for x, y in mv])
    q = mv[inside]
    if len(q) < 5:
        return None
    x0, y0 = q.min(axis=0)
    x1, y1 = q.max(axis=0)
    w, h = max(x1 - x0, 0.04 * W) * 1.15, max(y1 - y0, 0.04 * H) * 1.15
    if w * h > 0.45 * W * H:
        return None
    return (float((x0 + x1) / 2.0 / W), float((y0 + y1) / 2.0 / H), float(w / W), float(h / H))


def _klt(frames, box):
    """KLT feature tracking of a box (fractions) from frame 0 on -> [(t, box | None | "lost")]. Each step moves the box by the
    subject's own points: those inside it whose motion differs from the frame's own (a pan carries the room, not the car) - or all
    of them when none differs (a still subject on a still shot)."""
    import cv2
    import numpy as np
    g = _gray(frames[0][1], KW)
    H, W = g.shape
    out = [(frames[0][0], box)]
    cx, cy, bw, bh = box

    def seed(gray, b, keep=None):
        m = np.zeros_like(gray)
        x0, y0 = int((b[0] - b[2] * 0.45) * W), int((b[1] - b[3] * 0.45) * H)
        x1, y1 = int((b[0] + b[2] * 0.45) * W), int((b[1] + b[3] * 0.45) * H)
        m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 255
        p = cv2.goodFeaturesToTrack(gray, maxCorners=80, qualityLevel=0.01, minDistance=4, mask=m)
        if keep is not None and len(keep):
            p = keep.reshape(-1, 1, 2).astype(np.float32) if p is None else np.vstack([keep.reshape(-1, 1, 2).astype(np.float32), p])
        return p
    pts = seed(g, box)
    if pts is None or len(pts) < 4:
        return [(frames[0][0], "lost")]
    prev = g
    for t, img in frames[1:]:
        cur = _gray(img, KW)
        p0, p1 = _lk(prev, cur, pts)
        if len(p0) < 4:
            out.append((t, "lost"))
            return out
        glob = _frame_motion(prev, cur)
        v = p1 - p0
        own = np.linalg.norm(v - glob, axis=1) > 0.8
        sel = own if own.sum() >= max(4, int(0.1 * len(v))) else np.ones(len(v), bool)
        d = np.median(v[sel], axis=0)
        sc = 1.0
        q0, q1 = p0[sel], p1[sel]
        if len(q0) >= 6:
            i = np.arange(len(q0))
            a, b = i[: len(i) // 2], i[len(i) // 2: len(i) // 2 * 2]
            d0 = np.linalg.norm(q0[a] - q0[b], axis=1)
            d1 = np.linalg.norm(q1[a] - q1[b], axis=1)
            ok_ = d0 > 3
            if ok_.sum() >= 3:
                sc = float(np.clip(np.median(d1[ok_] / d0[ok_]), 0.92, 1.08))
        if abs(d[0]) > 0.25 * W or abs(d[1]) > 0.25 * H:
            out.append((t, "lost"))                       # (a jump no subject makes in 1 / fps s)
            return out
        cx, cy = cx + float(d[0]) / W, cy + float(d[1]) / H
        bw, bh = bw * sc, bh * sc
        if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0):
            out.append((t, "lost"))                       # (it left the frame)
            return out
        out.append((t, (cx, cy, bw, bh)))
        keep = q1[(np.abs(q1[:, 0] / W - cx) < bw * 0.5) & (np.abs(q1[:, 1] / H - cy) < bh * 0.5)]
        pts = seed(cur, (cx, cy, bw, bh), keep if len(keep) >= 4 else None)
        if pts is None or len(pts) < 4:
            out.append((t + 1e-3, "lost"))
            return out
        prev = cur
    return out


# ================================================================================================ the track
def _finish(seq, fps):
    """[(t, box | None | "lost")] -> (samples, lost): gaps filled in a straight line, smoothed, cut at the loss"""
    lost = next((t for t, b in seq if b == "lost"), None)
    pts = [(t, b) for t, b in seq if b != "lost" and (lost is None or t < lost - 1e-6)]
    while pts and pts[-1][1] is None:                     # (a miss at the end before the loss: it was already gone)
        pts.pop()
    while pts and pts[0][1] is None:
        pts.pop(0)
    known = [(t, b) for t, b in pts if b is not None]
    if not known:
        return [], lost
    filled = []
    for t, b in pts:
        if b is None:
            a_ = max((x for x in known if x[0] < t), key=lambda x: x[0])
            c_ = min((x for x in known if x[0] > t), key=lambda x: x[0])
            u = (t - a_[0]) / max(c_[0] - a_[0], 1e-6)
            b = tuple(a_[1][i] + (c_[1][i] - a_[1][i]) * u for i in range(4))
        filled.append((t, b))
    half = SMOOTH // 2
    out = []
    for i, (t, _) in enumerate(filled):
        k = min(half, i, len(filled) - 1 - i)
        win = filled[i - k:i + k + 1]
        out.append([round(float(t), 4)] + [round(float(sum(w[1][j] for w in win) / len(win)), 5) for j in range(4)])
    return out, lost


def _fix(samples):
    """FIXED: one position (the median) when the centre never moves more than FIXED_SPREAD"""
    if not samples:
        return samples, False
    import statistics as S
    mx, my = S.median(s[1] for s in samples), S.median(s[2] for s in samples)
    if max(math.hypot(s[1] - mx, s[2] - my) for s in samples) >= FIXED_SPREAD:
        return samples, False
    mw, mh = S.median(s[3] for s in samples), S.median(s[4] for s in samples)
    return [[s[0], round(mx, 5), round(my, 5), round(mw, 5), round(mh, 5)] for s in samples], True


def _held(seq):
    """(2026-11-17 review) how long a track [(t, box | None | "lost")] holds its subject: from its first box to its loss, in s
    (math.inf: never lost)"""
    first = next((t for t, b in seq if b is not None and b != "lost"), None)
    lost = next((t for t, b in seq if b == "lost"), None)
    return math.inf if lost is None else max(0.0, lost - (first if first is not None else lost))


def _measure(path, start, dur, subject, at, fps):
    frames, size, still = _frames(path, start, dur, fps)
    subj = str(subject or "face").strip().lower()
    # (2026-11-17) what it looks for, in plain words: a follower that finds nobody says it in the build log (studio/reapkit.py)
    looked = ("a face" if subj in ("face", "head") else "a face, then a whole figure (OpenCV's people detector)" if subj in PEOPLE else
              f"the {subj} at its hint (at)" if hint(at) is not None or _box_hint(at) is not None else
              f"a {subj} that moves against the picture")
    base = {"v": VERSION, "subject": subject, "size": list(size), "fps": fps, "still": still, "found": False, "fixed": False,
            "lost": None, "samples": [], "engine": "none", "why": "", "looked": looked, "lifted": False, "head": None}
    if not frames:
        return dict(base, why="the file could not be read")
    frames, lifted = _lift(frames)                       # 2026-11-17: a dim clip brightened first - for every detector + KLT
    base["lifted"] = lifted
    dim = " - the clip is dim: it looked in a brightened copy" if lifted else ""
    if subj in ("face", "head"):
        seq, eng = _faces(frames, size, at)
        if not seq:
            return dict(base, engine=eng, why=f"no face at the overlay's start{dim}")
    elif subj in PEOPLE:
        seq, eng = _faces(frames, size, at)
        held = _held(seq) if seq else 0.0
        if seq and held >= HOLD_S - 1e-6:                # (2026-11-17 review: a face it HOLDS - one seen for a moment never pre-empts
            asp = size[0] / float(max(size[1], 1))       #  the people detector: slider 3's dim room clip, brightened, showed YuNet ONE
            seq = [(t, b if b is None or b == "lost" else _person_of(b, asp)) for t, b in seq]   # face in ONE sample, while the
            eng, base["head"] = f"{eng}+body", HEAD_AT["face"]                                    # detector found the man walking away)
        else:                                            # (2026-11-17: the people detector on the first 0.4 s, as the faces - not
            k = b = None                                 #  the first frame alone)
            for i, (t, img) in enumerate(frames):
                if t > 0.4 + 1e-6:
                    break
                b = _hog(img, at)
                if b is not None:
                    k = i
                    break
            if b is None:
                return dict(base, engine="hog", why=(f"no person at the overlay's start (a face only {held:.1f} s, no figure){dim}" if seq
                                                     else f"no person at the overlay's start (no face, no figure){dim}"))
            seq = [(frames[i][0], None) for i in range(k)] + (_klt(frames[k:], b) if len(frames) - k > 1 else [(frames[k][0], b)])
            eng, base["head"] = "hog+klt", HEAD_AT["figure"]
    else:
        bx = _box_hint(at)
        hp = hint(at)
        if bx is None and hp is not None:
            bx = (hp[0] if hp[0] is not None else 0.5, hp[1] if hp[1] is not None else 0.55, 0.2, 0.2)
        eng = "hint+klt"
        if bx is None:
            bx = _moving_region(frames)
            eng = "motion+klt"
        if bx is None:
            return dict(base, engine="motion", why=f"no {subj} moves against the picture and no hint (at) - nothing to follow{dim}")
        seq = _klt(frames, bx) if len(frames) > 1 else [(0.0, bx)]
    samples, lost = _finish(seq, fps)
    if not samples:
        return dict(base, engine=eng, why=f"the {subj} could not be followed from the start", lost=lost)
    if subj in PEOPLE and lost is not None and lost - samples[0][0] < HOLD_S - 1e-6:   # (2026-11-17 review: a person it cannot hold
        return dict(base, engine=eng, lost=round(lost, 4),                             #  is none - never a light for a moment that
                    why=f"the {subj} is lost {lost - samples[0][0]:.1f} s after it is found - too soon to mark{dim}")   # goes unsaid)
    if still:
        samples = [[round(k / fps, 4)] + samples[0][1:] for k in range(max(1, int(math.floor(dur * fps + 1e-6)) + 1))]
    samples, fixed = _fix(samples)
    return dict(base, engine=eng, found=True, samples=samples, lost=(round(lost, 4) if lost is not None else None), fixed=fixed or still)


def track(path, start=0.0, dur=3.0, subject="face", at=None, fps=10, cache=True):
    """the subject's box sample by sample (see the module doc) - measured once per file + arguments (the cache)"""
    try:
        start, dur, fps = max(0.0, float(start or 0.0)), max(0.0, float(dur or 0.0)), int(fps or 10)
    except (TypeError, ValueError):
        start, dur, fps = 0.0, 3.0, 10
    if not path or not os.path.isfile(str(path)):
        return {"v": VERSION, "subject": subject, "size": [0, 0], "fps": fps, "still": False, "found": False, "fixed": False,
                "lost": None, "samples": [], "engine": "none", "why": f"no file {path!r}", "looked": "", "lifted": False}
    key = None
    if cache:
        try:
            key = hashlib.sha1(json.dumps([VERSION, _fingerprint(path), round(start, 3), round(dur, 3), str(subject), at, fps],
                                          default=str).encode()).hexdigest()
            p = os.path.join(cache_dir(), key + ".json")
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as fh:
                    return json.load(fh)
        except (OSError, ValueError):
            key = None
    out = _measure(str(path), start, dur, subject, at, fps)
    if key:
        try:
            p = os.path.join(cache_dir(), key + ".json")
            tmp = f"{p}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(out, fh)
            os.replace(tmp, p)
        except OSError:
            pass
    return out
