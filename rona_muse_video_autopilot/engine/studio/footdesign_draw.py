# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Design on the footage - the DRAWER (the image engine, build-order step 2a; studio/footdesign.py chooses, this module places and
draws). It runs at PAGE build only, on what the page itself plays; nothing here picks a device or reads a plan's say.

One element, from the chooser's pick to the page:
  frames    the page's own normalised clip (hf/media/s<id>.mp4: 1920 x 1080, closed GOP, 30 fps - media time = 0.3 + page time - the
            clip's start) read with cv2.VideoCapture at a few moments of the element's life, each turned into the SCREEN frame through
            the page's camera on that clip (hf_build.shot_cam + reapkit.cam_at: a scale around its origin, then its x / y percent -
            one affine warp), at 960 x 540
  faces     talkfx.track.FaceFinder on every screen frame (YuNet; its Haar fallback scores 0.7): every face is kept out (its box + 24
            px); a name sits beside a face only when one face is CONFIRMED (photofx.FACE_SURE) and no second face is photofx.FACE_OTHER
            as wide - two people: a plain lower label, never beside one of them
  envelope  a face's boxes over the samples joined (the camera's push moves it on screen)
  zones     the places the form's mechanic allows (a name beside the face on the side with room, a number in a third, a pill in a
            corner, a list in a side panel, a strap in the caption band...) inside the profile's margins, above its lowest line (the
            strap alone takes the caption band - the captions are silent while it is up), out of its furniture
  place     the profile's anchor for the device when it is free and at most 1.5 x as busy as its mirror, else the emptier zone (edge
            density + luminance spread over the samples) with no face in it, then legibility, repaired in the brand's order: its
            bare type (only where the profile files bare type), the free zone, a local dim band, the brand's plate - EVERY line in
            its own colour over its own row on EVERY sample: 4.5:1 under 48 px, 3:1 at 48 px and up; an accent or grey line that
            reads nowhere takes the ink
  safe rule no frame could be read or no face finder here: lower corners only, out of the central band (never x 640-1280), no
            name label from the words, no list; on the brand's plate (a dim band where it files none) whose alpha reads over pure
            white and over pure black
  html_js   one wrapper `clip tpl fd` (track 12) and its timeline: GSAP on the paused timeline at literal times only, a count through
            tl.to(object, {v, onUpdate}) to the planner's exact value, a roll through transforms, a typed entrance as letters'
            opacity, a 0.25 s fade out; no CSS animation, no live filter (a "blur" entrance is a whole + scale), no blend mode, no
            backdrop filter (Fast export captures it as any graphic)

Frames come only through cv2.VideoCapture (its FFmpeg backend opens any path); no cv2.imread / imwrite / CascadeClassifier here.
The sampler and the finder may be handed in (SAMPLER / FINDER: tools/footdesign_selftest.py draws its own frames and faces)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import html as _html
import math
import os
import re

W, H = 1920, 1080
AW, AH = 960, 540                  # the analysis frame: a screen frame at half size
K = W / AW                         # analysis px -> page px
FACE_PAD = 24                      # px kept free around every face
TRACK = 12                         # the wrapper's track (the overlays' 10-15)
NEED, NEED_BIG, BIG_PX = 4.5, 3.0, 48   # a measured contrast: 4.5:1 for text under 48 px, 3:1 at 48 px and up (and for a mark)
UNIT_PX = 26                       # (release 2) a number's unit at half its size, never under 26 px (a caption-size number's "million"
#                                    read at ~20 px) and never over the number's own size - the sheet's .fdu says the same: clamp()
EXIT = 0.25                        # its exit: opacity to 0 over its last 0.25 s
DEVICE = {"name_role": "label", "count_up": "number", "stat_line": "number", "corner_stat": "number", "stat_strap": "number",
          "caps_pill": "pill", "tag_pair": "pill", "list_panel": "list", "checklist": "list"}   # a form's device (the filed anchors)
CENTRAL = (1 / 3, 2 / 3)           # the safe rule's central band (shares of W: x 640-1280 never)
PCT = 92                           # the background's worst part: its 92nd and 8th luminance percentiles
DIMS = tuple(round(0.15 + 0.05 * i, 2) for i in range(10))      # a local dim band's alphas, tried in turn (0.15 - 0.60)
PLATES = (0.72, 0.8, 0.88, 0.94, 1.0)                            # a plate's alphas, tried in turn
SAMPLER = None                     # (tests) sampler(clip, cs, times, cam) -> [(t, rgb uint8 AH x AW x 3)]
FINDER = None                      # (tests) finder(rgb) -> [(cx, cy, w, score)] in analysis px ...
FINDER_ENGINE = None               # ... and its engine's name (None with a FINDER: "test")
_FF = {}
_HEX = re.compile(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})")
CSS = (".fd .fdw{position:absolute;white-space:nowrap;font-kerning:none;font-variant-ligatures:none}"
       ".fd .fdd{position:absolute}"
       ".fd .fdl{display:block;line-height:1.08}"
       ".fd .fdn{display:block;line-height:1;font-variant-numeric:tabular-nums}"
       ".fd .fdu{display:inline-block;margin-left:.12em;font-size:clamp(.5em,26px,1em);vertical-align:.62em}"
       ".fd .fdro{display:inline-block;height:1em;line-height:1;overflow:hidden;vertical-align:top}"
       ".fd .fdro>i{display:block;font-style:normal}"
       ".fd .fdro>i>b{display:block;height:1em;font-weight:inherit}"
       ".fd .fdp{display:block;width:max-content}"
       ".fd .fdi{display:block;line-height:1.15}"
       ".fd .fdm{display:inline-block;min-width:1.25em;text-align:left}"
       ".fd .fdx{display:inline-block;width:.9em;height:.9em;margin-right:.45em;vertical-align:-.08em;border-style:solid;"
       "border-width:2px;text-align:center;line-height:.82em;font-size:1em}"
       ".fd .fdc{display:inline-block}")
THEME = {"css": CSS, "faces": []}


class Skip(ValueError):
    """this element is not drawn here (its shot's overlays play as planned); .plain = why, one plain sentence"""

    def __init__(self, plain="the element could not be placed"):
        super().__init__(plain)
        self.plain = plain


# ------------------------------------------------------------------ colour + contrast (WCAG relative luminance)
def rgb_of(c, default=(255, 255, 255)):
    m = _HEX.fullmatch(str(c or "").strip())
    if not m:
        return default
    h = m.group(1)
    h = "".join(ch * 2 for ch in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hex_ok(c):
    return isinstance(c, str) and bool(_HEX.fullmatch(c.strip()))


def _lin(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def lum(c):
    r, g, b = rgb_of(c) if isinstance(c, str) else c
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def rgba(c, a):
    r, g, b = rgb_of(c)
    return f"rgba({r},{g},{b},{max(0.0, min(1.0, a)):.2f})"


def _lum_arr(px):
    import numpy as np
    v = px / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


def _pixels(frs, box):
    """the box's pixels on every sample (frs: [(t, rgb)]) -> [N x 3 float arrays]; frs None: pure white and pure black, each on its
    own (never a mix of the two)"""
    import numpy as np
    if frs is None:
        return [np.array([[255.0, 255.0, 255.0]]), np.array([[0.0, 0.0, 0.0]])]
    x0, y0, x1, y1 = [int(round(v / K)) for v in box]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(AW, max(x1, x0 + 1)), min(AH, max(y1, y0 + 1))
    return [np.asarray(rgb[y0:y1, x0:x1], dtype=float).reshape(-1, 3) for _t, rgb in frs]


def _worst(pxs, ink, colour=None, alpha=0.0):
    """the WORST contrast of `ink` over those pixels (each sample's 92nd and 8th luminance percentiles), under `colour` at `alpha`"""
    import numpy as np
    li, worst = lum(ink), float("inf")
    over = np.array(rgb_of(colour), dtype=float) if colour and alpha > 0 else None
    for px in pxs:
        if not len(px):
            continue
        if over is not None:
            px = px * (1.0 - alpha) + over * alpha
        lo, hi = np.percentile(_lum_arr(px), [100 - PCT, PCT])
        worst = min(worst, ratio(li, float(lo)), ratio(li, float(hi)))
    return worst if worst != float("inf") else 0.0


def contrast(frs, box, ink, colour=None, alpha=0.0):
    """the WORST measured contrast of `ink` over the box on every sample (frs: [(t, rgb)]), the box under `colour` at `alpha` (a dim
    band, a plate) - the background's 92nd and 8th luminance percentiles both count. frs None: over pure white AND pure black"""
    return _worst(_pixels(frs, box), ink, colour, alpha)


# ------------------------------------------------------------------ frames + faces
def warp(rgb, cam, t):
    """an analysis frame of the clip -> the SCREEN frame at page time t: the page's camera (reapkit.cam_at - its scale around its
    origin, then its x / y percent) as one affine warp"""
    from studio import reapkit as RK
    s, xp, yp = RK.cam_at(cam, t)
    if abs(s - 1.0) < 1e-4 and abs(xp) < 1e-4 and abs(yp) < 1e-4:
        return rgb
    import cv2
    import numpy as np
    org = (cam or {}).get("origin") or [0.5, 0.35]
    ox, oy = float(org[0]) * AW, float(org[1]) * AH
    m = np.float32([[s, 0, ox * (1 - s) + xp / 100.0 * AW], [0, s, oy * (1 - s) + yp / 100.0 * AH]])
    return cv2.warpAffine(rgb, m, (AW, AH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def frames(clip, cs, times, cam=None):
    """[(t, rgb)] - the page's normalised clip at page times `times` (media time 0.3 + t - cs), as the SCREEN shows it (warp), at
    960 x 540; a moment it cannot read is left out, [] when the file cannot be opened"""
    if SAMPLER is not None:
        return list(SAMPLER(clip, cs, times, cam) or [])
    if not clip or not os.path.isfile(clip):
        return []
    import cv2
    out = []
    cap = cv2.VideoCapture(clip)
    try:
        if not cap.isOpened():
            return []
        for t in times:
            cap.set(cv2.CAP_PROP_POS_MSEC, (0.3 + max(0.0, t - cs)) * 1000.0)
            got, fr = cap.read()
            if not got or fr is None:
                continue
            small = cv2.resize(fr, (AW, AH), interpolation=cv2.INTER_AREA)
            out.append((t, warp(cv2.cvtColor(small, cv2.COLOR_BGR2RGB), cam, t)))
    finally:
        cap.release()
    return out


def finder():
    """(detect, engine) of this PC's face finder - (None, "none") when there is none (the safe rule)"""
    if FINDER is not None:
        return FINDER, FINDER_ENGINE or "test"
    if "ff" not in _FF:
        try:
            from studio.talkfx import track as TK
            ff = TK.FaceFinder(AW, AH)
            _FF["ff"] = (ff.detect, ff.engine) if ff.engine != "none" else (None, "none")
        except Exception:                              # noqa: BLE001 - no finder on this PC: the safe rule
            _FF["ff"] = (None, "none")
    return _FF["ff"]


def faces(frs, detect):
    """per sample: [(x0, y0, x1, y1, score, width)] in page px - a head's box: its finder width, 1.52 x as tall (0.72 w above its
    centre for the hair, 0.8 w below it for the chin)"""
    out = []
    for _t, rgb in frs:
        got = []
        for d in detect(rgb) or []:
            try:
                cx, cy, w, sc = (float(v) for v in d[:4])
            except (TypeError, ValueError):
                continue
            if w > 2:
                got.append(((cx - 0.5 * w) * K, (cy - 0.72 * w) * K, (cx + 0.5 * w) * K, (cy + 0.8 * w) * K, sc, w * K))
        out.append(got)
    return out


def envelope(boxes):
    """the union of boxes (a face over the samples: the camera's push moves it) -> (x0, y0, x1, y1) or None"""
    bs = [b for b in boxes if b]
    if not bs:
        return None
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def person(fs):
    """(the envelope of the shot's ONE confirmed face, None) or (None, why): a face the finder scores photofx.FACE_SURE or more in
    at least half of the samples, and in no sample a second sure face photofx.FACE_OTHER as wide (two people: whose name?)"""
    from studio import photofx as PX
    mine = []
    for dets in fs:
        sure = [d for d in dets if d[4] >= PX.FACE_SURE]
        if not sure:
            continue
        me = max(sure, key=lambda d: d[5])
        for d in sure:
            if d is not me and d[5] >= PX.FACE_OTHER * me[5] and math.hypot((d[0] + d[2] - me[0] - me[2]) / 2,
                                                                           (d[1] + d[3] - me[1] - me[3]) / 2) > 0.5 * max(d[5], me[5]):
                return None, "two people in the picture"
        mine.append(me)
    if not mine or 2 * len(mine) < len(fs):
        return None, "no confirmed face"
    return envelope(mine), None


# ------------------------------------------------------------------ zones + place
def _inter(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _pad(b, p=FACE_PAD):
    return (b[0] - p, b[1] - p, b[2] + p, b[3] + p)


def zones(form, w, h, lim, pbox=None, strap_y=None):
    """the places a form's mechanic allows for its w x h block -> [(name, x, y, tags, pref)] (page px; pref: lower is preferred)"""
    m, low = lim["margin"], lim["lowest"]
    z = []
    ly = low - h

    def add(name, x, y, tags, pref=0.0):
        z.append((name, round(x, 1), round(y, 1), tags, pref))
    if form == "name_role":
        if pbox:
            cy = min(max((pbox[1] + pbox[3]) / 2 + 0.3 * (pbox[3] - pbox[1]) - h / 2, m), ly)
            add("beside the face, right", pbox[2] + FACE_PAD + 16, cy, {"right", "beside"}, -0.12)
            add("beside the face, left", pbox[0] - FACE_PAD - 16 - w, cy, {"left", "beside"}, -0.12)
        add("lower left", m, ly, {"lower-left", "left", "left-third"}, 0.0)
        add("lower right", W - m - w, ly, {"lower-right", "right", "right-third"}, 0.0)
    elif form == "count_up":
        cy = H * 0.42 - h / 2
        add("left third", max(m, W / 6 - w / 2), cy, {"left-third", "left"}, 0.0)
        add("right third", min(W - m - w, 5 * W / 6 - w / 2), cy, {"right-third", "right"}, 0.0)
        add("centre", W / 2 - w / 2, cy, {"centre"}, 0.02)
        add("lower left", m, ly, {"lower-left", "left"}, 0.08)
        add("lower right", W - m - w, ly, {"lower-right", "right"}, 0.08)
    elif form in ("caps_pill", "tag_pair"):
        add("lower left", m, ly, {"lower-left", "left", "left-third"}, 0.0)
        add("lower right", W - m - w, ly, {"lower-right", "right", "right-third"}, 0.0)
        add("upper left", m, m + 20, {"upper-left", "left"}, 0.06)
        add("upper right", W - m - w, m + 20, {"upper-right", "right"}, 0.06)
    elif form == "list_panel":
        cy = min(max((m + low) / 2 - h / 2, m), ly)
        add("left panel", m, cy, {"left-third", "left", "lower-left"}, 0.0)
        add("right panel", W - m - w, cy, {"right-third", "right", "lower-right"}, 0.0)
    elif form == "checklist":
        add("upper right", W - m - w, m, {"upper-right", "right", "right-third"}, 0.0)
        add("upper left", m, m, {"upper-left", "left", "left-third"}, 0.04)
    elif form == "stat_line":
        add("centre", W / 2 - w / 2, H * 0.5 - h / 2, {"centre"}, 0.0)
        add("upper band", W / 2 - w / 2, H * 0.2, {"centre", "upper"}, 0.06)
        add("lower left", m, ly, {"lower-left", "left"}, 0.06)
        add("lower right", W - m - w, ly, {"lower-right", "right"}, 0.08)
    elif form == "stat_strap":
        add("caption band", W / 2 - w / 2, (strap_y if strap_y is not None else H * 0.92) - h, {"centre", "lower"}, 0.0)
    elif form == "corner_stat":
        add("upper left", m, m, {"upper-left", "left"}, 0.0)
        add("upper right", W - m - w, m, {"upper-right", "right"}, 0.0)
        add("lower left", m, ly, {"lower-left", "left"}, 0.04)
        add("lower right", W - m - w, ly, {"lower-right", "right"}, 0.04)
    return z


def _busy(prep, box):
    """how busy the picture is under the box over the samples - its edge density and its luminance spread (0 flat - about 1)"""
    x0, y0, x1, y1 = [int(round(v / K)) for v in box]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(AW, max(x1, x0 + 1)), min(AH, max(y1, y0 + 1))
    tot = 0.0
    for g, e in prep:
        gb, eb = g[y0:y1, x0:x1], e[y0:y1, x0:x1]
        if gb.size:
            tot += 2.5 * float(eb.mean()) / 255.0 + float(gb.std()) / 96.0
    return tot / max(1, len(prep))


def _prep(frs):
    import cv2
    out = []
    for _t, rgb in frs:
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        out.append((g, cv2.Canny(g, 60, 140)))
    return out


def _mirror(side):
    """an anchor's mirror (left <-> right)"""
    return side.replace("left", "\0").replace("right", "left").replace("\0", "right")


def place(form, w, h, prof, frs, fs, rows, furniture=(), safe=False):
    """the element's place, its stage and its inks -> {"zone", "x", "y", "w", "h", "stage": bare | dim | plate, "colour" (its band's
    or its plate's), "ext", "alpha", "contrast" (the worst line's measured ratio), "fix", "inks" ({ink, accent, grey}: the colour the
    lines of each are drawn in), "safe", "person", "faces", "face_boxes", "why"} (page px). rows: block()'s [(role, y0, y1, colour,
    need)] - EVERY line in its own colour over its own row of the box, on EVERY sample (the safe rule: over pure white and over pure
    black). Its zone: the profile's anchor for the device first when it is free and at most 1.5 x as busy as its mirror, else the
    emptiest. Its stage, in the brand's order: its bare type (where the profile files bare type: each free zone in turn), a local dim
    band, its plate (a box form with no plate: a band) - every line in its own colour first; only when nothing in that order reads,
    an accent or grey line that reads nowhere takes the ink. Raises Skip when no zone is free or nothing reads"""
    lim, st, pal = prof["limits"], prof["stage"], prof["palette"]
    box_form = form in BOX_FORMS
    pbox, pwhy = (None, "the safe rule") if safe else person(fs)
    avoid = [_pad(d[:4]) for dets in (fs or []) for d in dets] + [tuple(b) for b in furniture]
    cands = []
    for name, x, y, tags, pref in zones(form, w, h, lim, pbox if form == "name_role" else None, H * 0.92):
        box = (x, y, x + w, y + h)
        low = (H - lim["margin"] * 0.5) if form == "stat_strap" else lim["lowest"]
        if x < lim["margin"] - 0.5 or x + w > W - lim["margin"] + 0.5 or y < lim["margin"] - 0.5 or y + h > low + 0.5:
            continue
        if any(_inter(box, a) for a in avoid):
            continue
        if safe and ("lower" not in name or not (x + w <= CENTRAL[0] * W or x >= CENTRAL[1] * W)):
            continue
        cands.append({"name": name, "x": x, "y": y, "box": box, "pref": pref, "tags": tags, "busy": 0.0})
    if not cands:
        raise Skip("no free place off the faces and the frame's furniture" if not safe else
                   "no lower corner is free for it (no frame or no face finder on this PC)")
    if not safe:
        prep = _prep(frs)
        for c in cands:
            c["busy"] = _busy(prep, c["box"])
    cands.sort(key=lambda c: (c["pref"] + c["busy"], c["name"]))
    anchor, kept = (lim.get("anchors") or {}).get(DEVICE.get(form)), ""
    if anchor:                                         # (its filed anchor: kept while it is free and at most 1.5 x as busy as its mirror)
        mine = next((c for c in cands if anchor in c["tags"]), None)
        mir = next((c for c in cands if _mirror(anchor) in c["tags"] and c is not mine), None)
        if mine is not None and (mir is None or mine["busy"] <= 1.5 * mir["busy"] + 0.02):
            cands.remove(mine)
            cands.insert(0, mine)
            kept = f"its anchor ({anchor})"
        else:
            kept = f"its anchor ({anchor}) " + ("is not free" if mine is None else "is too busy against its mirror") + ": the emptier side"
    pxc = {}

    def rows_worst(box, rs, ink, colour, alpha):
        """the worst ratio of these rows drawn in `ink` - None when one of them misses its need"""
        worst = float("inf")
        for r in rs:
            k = (box, r[1], r[2])
            if k not in pxc:
                pxc[k] = _pixels(None if safe else frs, (box[0], box[1] + r[1], box[2], box[1] + r[2]))
            c = _worst(pxc[k], ink, colour, alpha)
            if c + 1e-9 < r[4]:
                return None
            worst = min(worst, c)
        return worst

    def reads(box, stage, colour, alpha, lenient):
        ink = pal["plate_ink"] if stage == "plate" else pal["ink"]
        inks, worst, fixed = {"ink": ink, "accent": pal.get("accent") or ink, "grey": pal.get("grey") or ink}, float("inf"), []
        for key in ("ink", "accent", "grey"):
            rs = [r for r in rows if r[3] == key]
            if not rs:
                continue
            got = rows_worst(box, rs, inks[key], colour, alpha)
            if got is None and lenient and key != "ink" and inks[key] != ink:
                got = rows_worst(box, rs, ink, colour, alpha)
                if got is not None:
                    inks[key] = ink
                    fixed.append(key)
            if got is None:
                return None
            worst = min(worst, got)
        return worst, inks, fixed
    plate_c, dim_c = pal["plate"], pal["dim"]
    bands = [a for a in DIMS + (0.65, 0.7, 0.75) if a + 1e-6 >= max(DIMS[0], float(st.get("dim_min") or 0.0))]
    c0, steps = cands[0], []                           # (zone, stage, colour, alpha, why) in the brand's order
    if safe:
        steps += [(c0, "plate", plate_c, a, "the safe rule (no frame or no face finder): a lower corner on its plate") for a in PLATES] if plate_c else []
        steps += [(c0, "dim", dim_c, a, "the safe rule (no frame or no face finder): a lower corner on a dim band") for a in bands] if dim_c else []
    else:
        if st["bare"] and not box_form:
            steps += [(c, "bare", None, 0.0, "bare type reads here" + (" (the free zone)" if i else "")) for i, c in enumerate(cands)]
        if dim_c and not box_form:
            steps += [(c0, "dim", dim_c, a, f"a local dim band at {a:.2f}") for a in bands]
        if plate_c:
            steps += [(c0, "plate", plate_c, a, f"its plate at {a:.2f}") for a in PLATES]
        if dim_c and box_form:
            steps += [(c0, "dim", dim_c, a, f"no plate in the profile: a dim band at {a:.2f}") for a in bands]
    res = None
    for lenient in (False, True):
        for c, stage, col, a, why in steps:
            got = reads(c["box"], stage, col, a, lenient)
            if got:
                res = (c, stage, col, a, why, got)
                break
        if res:
            break
    if res is None:
        raise Skip("its type is not legible there, even on a band (its style has no box)" if not plate_c else
                   "its type is not legible there, even on its plate")
    c, stage, col, a, why, (worst, inks, fixed) = res
    name, x, y = c["name"], c["x"], c["y"]
    fix = {"bare": "bare type", "dim": f"a dim band {a:.2f}", "plate": f"its plate {a:.2f}"}[stage]
    if fixed:
        fix += "; its " + " and ".join(fixed) + " in its ink"
        why += f" - its {' and '.join(fixed)} reads nowhere in its own colour: in its ink"
    if kept:
        why += f"; {kept}"
    ext = 0
    if stage == "dim":                                 # (how far its band reaches beside the text - never over a face)
        faces_ = [d[:4] for dets in (fs or []) for d in dets]
        ext = next((e for e in (120, 60, 24, 0) if not any(_inter((x - e, y - 18, x + w + e, y + h + 18), f) for f in faces_)), 0)
    fb = []
    for dets in fs or []:
        for d in dets:
            q = [int(round(v)) for v in d[:4]]
            if q not in fb and len(fb) < 12:
                fb.append(q)
    return {"zone": name, "x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1), "stage": stage, "colour": col,
            "ext": ext, "alpha": round(a, 2), "contrast": round(worst, 2), "fix": fix, "inks": inks, "safe": bool(safe),
            "person": pbox is not None, "faces": max((len(d) for d in fs), default=0) if fs else 0, "face_boxes": fb,
            "why": why if not pwhy or form != "name_role" else f"{why}; {pwhy}"}


# ------------------------------------------------------------------ type: measured widths
_PF = {}


def _pil(file, wt):
    """the face's file (motion.FONTS) at 1000 px through PIL - a variable face at its weight wt - or None"""
    key = (str(file), int(wt))
    if key not in _PF:
        _PF[key] = None
        try:
            import io
            from PIL import ImageFont
            from studio import motion
            with open(os.path.join(motion.FONTS, os.path.basename(str(file))), "rb") as fh:
                font = ImageFont.truetype(io.BytesIO(fh.read()), 1000)
            try:
                axes = font.get_variation_axes()
            except Exception:                          # noqa: BLE001 - not a variable face
                axes = None
            if axes:
                nm = lambda ax: ax.get("name").decode("latin-1") if isinstance(ax.get("name"), bytes) else str(ax.get("name"))
                font.set_variation_by_axes([min(max(float(wt), ax["minimum"]), ax["maximum"]) if "weight" in nm(ax).lower()
                                            else ax["default"] for ax in axes])
            _PF[key] = {"font": font, "w": {}}
        except Exception:                              # noqa: BLE001 - PIL cannot open it: the wide estimate
            pass
    return _PF[key]


def width(text, face, size, track=0.0, tab=False):
    """a one-line text's width in px in its face: each character's own advance (no kerning, no ligature - the page sets both off)
    through PIL on the face's file in motion.FONTS - tab: a number set in tabular figures (.fdn), every digit as wide as the widest;
    a face it cannot open: 0.6 em a character, on the wide side"""
    try:
        f = _pil(face.get("file"), int(face.get("wt") or 400)) if face.get("file") else None
    except (TypeError, ValueError):
        f = None
    if f is None:
        return len(text) * size * (0.6 + track)
    tot = 0.0
    for ch in (text if not tab else [c for c in text if not c.isdigit()] + ["0123456789"] * sum(c.isdigit() for c in text)):
        if ch not in f["w"]:
            f["w"][ch] = max(float(f["font"].getlength(c)) for c in ch)
        tot += f["w"][ch]
    return tot / 1000.0 * size + track * size * len(text)


# ------------------------------------------------------------------ the element: HTML + its timeline
def esc(s):
    return _html.escape(str(s), quote=True)


def case(text, how):
    t = str(text or "")
    if how == "upper":
        return t.upper()
    if how == "sentence" and t[:1].islower():
        return t[:1].upper() + t[1:]
    return t


def _font(face, size, track=0.0, upper=False):
    return (f"font-family:'{face['fam']}';font-weight:{int(face['wt'])};font-size:{size:.0f}px"
            + (f";letter-spacing:{track:.3f}em" if track else "") + (";text-transform:uppercase" if upper else ""))


def _shadow(edge):
    return {"soft": ";text-shadow:0 2px 12px rgba(0,0,0,.45)", "flat": ";text-shadow:0 2px 0 rgba(0,0,0,.55)"}.get(edge.get("shadow"), "")


def _radius(edge, pill=False):
    c = edge.get("corner") or "soft"
    return 0 if c == "square" else (999 if pill else 18) if c == "round" else 8


def enter(sel, t, tempo, side="left", d=None):
    """the profile's entrance of one element at page time t -> a fromTo (its start state written out: seek-safe): rise (y 24 -> 0,
    the neutral's), pop (scale 0.85 -> 1, 0.3 s, back.out(1.6)), wipe (a clip-path inset from its side, 0.45 s, expo.out), slide (x
    40 -> 0 from its side), drop (y -24 -> 0) - at the profile's pace (0.4 s) and ease; typed: its block at once, its letters typed
    (typed()); the style's own fade / blur / scale"""
    d = tempo["in"] if d is None else d
    way, ease = tempo["way"], tempo["ease"]
    if way == "pop":
        return f'tl.fromTo("{sel}",{{opacity:0,scale:0.85}},{{opacity:1,scale:1,duration:0.30,ease:"back.out(1.6)"}},{t:.3f});'
    if way == "wipe":
        frm, to = ("inset(0 0 0 100%)", "inset(0 0 0 0%)") if side == "right" else ("inset(0 100% 0 0)", "inset(0 0% 0 0)")
        return f'tl.fromTo("{sel}",{{clipPath:"{frm}"}},{{clipPath:"{to}",duration:0.45,ease:"expo.out"}},{t:.3f});'
    if way in ("blur", "scale"):                       # (no live filter: a blur entrance is the whole element + a scale)
        return f'tl.fromTo("{sel}",{{opacity:0,scale:1.06}},{{opacity:1,scale:1,duration:{d:.2f},ease:"{ease}"}},{t:.3f});'
    if way == "slide":
        dx = 40 if side == "right" else -40
        return f'tl.fromTo("{sel}",{{opacity:0,x:{dx}}},{{opacity:1,x:0,duration:{d:.2f},ease:"{ease}"}},{t:.3f});'
    if way == "drop":
        return f'tl.fromTo("{sel}",{{opacity:0,y:-24}},{{opacity:1,y:0,duration:{d:.2f},ease:"{ease}"}},{t:.3f});'
    if way == "fade":
        return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:{d:.2f},ease:"{ease}"}},{t:.3f});'
    if way == "type":
        return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:0.12,ease:"none"}},{t:.3f});'
    return f'tl.fromTo("{sel}",{{opacity:0,y:24}},{{opacity:1,y:0,duration:{d:.2f},ease:"{ease}"}},{t:.3f});'   # rise (the neutral)


def leave(sel, b, tempo, on_cut=False):
    """its exit: opacity to 0 over its last 0.25 s - none of its own only where the profile files a hard exit ("exit": "cut") AND it
    leaves with its shot's cut (never a pop-off inside a shot)"""
    if tempo.get("exit") == "cut" and on_cut:
        return ""
    return f'tl.to("{sel}",{{opacity:0,duration:{EXIT:.2f},ease:"power1.in"}},{b - EXIT:.3f});'


def typed(eid, sel, t, n, cps=26.0):
    """a typed entrance (the profile files it): the letters' opacity, one every 1 / cps s from t (one stagger: seek-safe)"""
    return f'tl.fromTo("{sel} .fdc",{{opacity:0}},{{opacity:1,duration:0.01,stagger:{1.0 / max(float(cps), 1.0):.3f}}},{t:.3f});' if n else ""


def letters(text):
    return "".join(f'<span class="fdc">{"&nbsp;" if ch == " " else esc(ch)}</span>' for ch in text)


def num_parts(value):
    """the planner's stat value -> (prefix, number, decimals, suffix) or None (a value that is no number: it arrives whole)"""
    m = re.fullmatch(r"\s*([$\u20ac\u00a3]?)\s*(-?\d[\d,]*(?:\.\d+)?)\s*([%a-zA-Z]{0,3})\s*", str(value))
    if not m:
        return None
    raw = m.group(2).replace(",", "")
    try:
        v = float(raw)
    except ValueError:
        return None
    dec = len(raw.split(".")[1].rstrip("0")) if "." in raw else 0
    return m.group(1), v, dec, m.group(3)


def fmt(v, dec):
    try:
        from studio import vlang as VL
        return VL.num(v, dec)
    except Exception:                                  # noqa: BLE001 - English grouping
        return f"{v:,.{int(dec)}f}"


def _js_num(v):
    """a number as JavaScript reads it back exactly (1234567, never 1.23457e+06)"""
    v = float(v)
    return str(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)


def count_js(eid, sel, v0, v1, dec, t, d, ease="power2.out"):
    """a count from v0 to v1 in d s from t (ending on the spoken word): tl.to(object, {v, onUpdate}) - the page's number format, the
    planner's exact value at its end ("steps(5)": a stepped count)"""
    return (f'(function(){{const o={{v:{_js_num(v0)}}};tl.to(o,{{v:{_js_num(v1)},duration:{max(d, 0.05):.3f},ease:"{ease}",onUpdate:function(){{'
            f'var e=document.querySelector("{sel}");if(e)e.textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},'
            f'maximumFractionDigits:{dec}}});}}}},{t:.3f});}})();')


def roll_html(eid, text):
    """an odometer: every digit a column of 0-9 twice, the rest as it is -> (html, [(column id, digit)])"""
    out, cols = [], []
    for ch in text:
        if ch.isdigit():
            cid = f"{eid}c{len(cols)}"
            strip = "".join(f"<b>{k % 10}</b>" for k in range(20))
            out.append(f'<span class="fdro"><i id="{cid}">{strip}</i></span>')
            cols.append((cid, int(ch)))
        else:
            out.append(esc(ch))
    return "".join(out), cols


def roll_js(cols, t, d):
    """every column rolls a lap and stops on its digit when the word is said (transforms only)"""
    return "".join(f'tl.fromTo("#{cid}",{{yPercent:0}},{{yPercent:{-(10 + dg) * 5:.1f},duration:{d:.3f},ease:"power3.out"}},{t:.3f});'
                   for cid, dg in cols)


SIZES = {"name_role": (46, 24), "count_up": (104, 28), "caps_pill": (26, 0), "tag_pair": (26, 0), "list_panel": (36, 24),
         "checklist": (34, 26), "stat_line": (48, 0), "stat_strap": (36, 0), "corner_stat": (56, 20)}
SMALL_PX = 40                      # limits "small": every text 40 px or less
# (fix round 2026-12-08, D7 - the rendered preview: 'In the news', 'FOUNDER', 'THREE RULES', 'FOUNDED' read at 14-18 px cap height,
# hard on a phone) the second lines' floors, after the size step: a pill / pair's caps 34 px; a name's role line, a list's kicker and
# a number's label 30 px - a label never over its number's own size, as the unit's rule (UNIT_PX). Every line still goes through
# block()'s width check and the place's measured contrast pass (need: 4.5:1 under 48 px)
FLOOR = {"caps_pill": (34, 0), "tag_pair": (34, 0), "name_role": (0, 30), "list_panel": (0, 30), "checklist": (0, 30),
         "count_up": (0, 30), "corner_stat": (0, 30)}
PAD = {"name_role": (22, 14), "count_up": (26, 16), "caps_pill": (16, 9), "tag_pair": (16, 9), "list_panel": (26, 22),
       "checklist": (26, 22), "stat_line": (22, 14), "stat_strap": (18, 10), "corner_stat": (18, 14)}
BOX_FORMS = ("caps_pill", "tag_pair", "list_panel", "checklist")


def _lines(form, dev, prof, step=1.0):
    """the element's texts as the page shows them (the profile's case; limits "small": 40 px or less; step: a size step) ->
    [(role, text, face, size, track, upper)]"""
    ty, tx = prof["type"], dev.get("tx") or {}
    s1, s2 = SIZES[form]
    if prof["limits"].get("limit") == "small":
        s1, s2 = min(s1, SMALL_PX), min(s2, SMALL_PX)
    s1, s2 = round(s1 * step, 1), round(s2 * step, 1)
    f1, f2 = FLOOR.get(form, (0, 0))
    s1 = max(s1, f1)
    s2 = min(max(s2, f2), s1) if f2 else s2
    lcase, ltrack = ty.get("label_case") or ty.get("case"), float(ty.get("label_track") or 0.0)
    up_l = lcase == "upper"
    out = []
    if form == "name_role":
        out.append(("n", case(tx.get("n"), ty.get("case")), ty["n"], s1, float(ty.get("track") or 0.0), ty.get("case") == "upper"))
        if tx.get("r"):
            out.append(("r", case(tx["r"], lcase), ty["l"], s2, ltrack, up_l))
    elif form in ("count_up", "corner_stat"):
        out.append(("v", dev["num_text"], ty["d"], s1, 0.0, False))
        if tx.get("l"):
            out.append(("l", case(tx["l"], lcase), ty["l"], s2, ltrack, up_l))
    elif form in ("caps_pill", "tag_pair"):
        out.append(("t", str(tx.get("t") or "").upper(), ty["l"], s1, max(ltrack, 0.06), True))
        if form == "tag_pair" and tx.get("t2"):
            out.append(("t2", str(tx["t2"]).upper(), ty["l"], s1, max(ltrack, 0.06), True))
    elif form in ("list_panel", "checklist"):
        if tx.get("k"):
            out.append(("k", case(tx["k"], "upper" if up_l or form == "list_panel" else lcase), ty["l"], s2, max(ltrack, 0.08), True))
        for i, it in enumerate(tx.get("it") or []):
            out.append((f"i{i}", case(it, ty.get("case")), ty["t"], s1, 0.0, False))
    elif form == "stat_line":
        out.append(("s", dev["num_text"] + (" " + case(tx["l"], "as-is") if tx.get("l") else ""), ty["d"], s1, float(ty.get("track") or 0.0),
                    ty.get("case") == "upper"))
    elif form == "stat_strap":
        out.append(("s", (dev["num_text"] + (" " + str(tx.get("l") or "") if tx.get("l") else "")).upper(), ty["l"], s1, max(ltrack, 0.16), True))
    return out


def block(form, dev, prof):
    """the element's block (w, h) in px - every line measured in its own face, the plate's padding included -, its lines [(role,
    text, face, size, track, upper)] and their rows [(role, y0, y1, colour, need)]: each line's band in the block (px from its top),
    the colour it is drawn in (ink / accent / grey: its unit and a list's marks in the accent, a role and a kicker in the grey where
    the profile files one - else the accent -, a number's label in the grey or the ink) and the contrast it needs (4.5:1 under 48 px, 3:1 at 48 px and up; a square mark or a tick 3:1). Too wide for a clip
    (62 % of the frame): one 0.9 size step, then Skip"""
    pal = prof["palette"]
    acc_k = "accent" if pal.get("accent") else "ink"
    grey_k = "grey" if pal.get("grey") else "ink"
    role_k = grey_k if pal.get("grey") else acc_k      # (a role, a kicker: the profile's grey where it files one, else its accent)
    px, py = PAD[form]
    w = 0.0
    for step in (1.0, 0.9):
        ls = _lines(form, dev, prof, step)
        if not ls:
            raise Skip("it has no text")
        mark = 0.0
        if form in ("list_panel", "checklist"):
            mark = max((sz for r, _t, _f, sz, _k, _u in ls if r.startswith("i")), default=0) * 1.25
        w = max(width(t, f, sz, k, tab=r == "v") + (mark if r.startswith("i") else 0.0) for r, t, f, sz, k, _u in ls) + 2 * px
        if w <= W * 0.62:
            break
    else:
        raise Skip(f"its text is too long for its place (about {w:.0f} px)")
    need = lambda sz: NEED_BIG if sz >= BIG_PX else NEED
    rows = []
    if form == "tag_pair":
        for i, (r, _t, _f, sz, _k, _u) in enumerate(ls):
            y0 = i * (sz * 1.08 + 2 * py + 10) + py
            rows.append((r, round(y0, 1), round(y0 + sz * 1.08, 1), "ink", need(sz)))
        h = sum(sz * 1.08 + 2 * py for _r, _t, _f, sz, _k, _u in ls) + 10 * (len(ls) - 1)
    else:
        y = float(py)
        for r, _t, _f, sz, _k, _u in ls:
            lh = sz * (1.0 if r == "v" else 1.15 if r.startswith("i") else 1.08)
            rows.append((r, round(y, 1), round(y + lh, 1), {"r": role_k, "l": grey_k, "k": role_k}.get(r, "ink"), need(sz)))
            if r in ("v", "s") and form != "stat_strap" and dev.get("num_unit"):     # (its unit: half size, in the accent - 26 px
                rows.append(("u", round(y, 1), round(y + lh, 1), acc_k, need(min(sz, max(sz * 0.5, UNIT_PX)))))   # at the least)
            if r.startswith("i"):                      # (its mark: a number in the accent - text -, else a square or a tick: 3:1)
                rows.append(("m" + r[1:], round(y, 1), round(y + lh, 1), acc_k,
                             need(sz) if form == "list_panel" and prof["type"].get("marks") == "numbers" else NEED_BIG))
            y += lh + 8
        h = y - 8 + py
    return round(w, 1), round(h, 1), ls, rows


def _align(zone):
    """the block's alignment in its zone: (justify, align, text-align, side)"""
    if "beside" in zone:                               # (beside the face: toward it)
        return ("flex-start", "center", "left", "left") if zone.endswith("right") else ("flex-end", "center", "right", "right")
    if "right" in zone:
        return "flex-end", ("flex-start" if "upper" in zone else "flex-end" if "lower" in zone else "center"), "right", "right"
    if "left" in zone:
        return "flex-start", ("flex-start" if "upper" in zone else "flex-end" if "lower" in zone else "center"), "left", "left"
    return "center", ("flex-end" if "band" in zone and "caption" in zone else "center"), "center", "centre"


def _plate_css(edge, colour, alpha, acc, ink, side, px, py, pill=False):
    """a plate in the profile's shape -> its inline CSS: box (the profile's corners), pill (round ends), strip (square corners), bar
    (square, a 6 px bar in the accent on its outer side)"""
    shape = edge.get("plate") or "box"
    rad = 999 if shape == "pill" else 0 if shape in ("strip", "bar") else _radius(edge, pill=pill)
    bd = edge.get("border")
    bdr = f";border:2px solid {acc}" if bd == "accent" else f";border:1px solid {rgba(ink, 0.5)}" if bd == "hairline" else ""
    bar = f";box-shadow:inset {-6 if side == 'right' else 6}px 0 0 {acc}" if shape == "bar" else ""
    return f"background:{rgba(colour, alpha)};padding:{py}px {px}px;border-radius:{rad}px{bdr}{bar}"


def html_js(eid, form, dev, prof, pl, ls, a, b, on_cut=False, tail=False, exit_=True):
    """the element (one wrapper `clip tpl fd` from a to b on track 12) and its timeline -> (html, [js], caps_off [(a, b)]). Its
    lines in the place's inks (an accent or grey line that read nowhere in its colour: the ink), its plate in the profile's shape,
    its entrance the profile's, its number counted / stepped / rolled to the planner's exact value or shown whole (number()), its
    exit a 0.25 s fade (none of its own where the profile files a hard exit and it leaves with its shot's cut: on_cut). The strap -
    and every element where the profile keeps one caption system ("captions": "one") - silences the captions while it shows.
    Step 2c (studio/footcross.py, what crosses the cut): tail - the element stands at rest from a (a render part's continuation:
    its dim band at full opacity, no entrance, no typed letters, no role fade, no count or roll); exit_ False - no exit of its own
    (it runs on to its page's end); dev["lab_html"] - the label's markup in place of its escaped text (a label that swaps in place).
    The defaults draw exactly what they drew before"""
    pal, edge, tempo = prof["palette"], prof["edge"], prof["tempo"]
    jx, ay, tal, side = _align(pl["zone"])
    plate = pl["stage"] == "plate"
    px, py = PAD[form]
    inks = pl.get("inks") or {}
    ink = inks.get("ink") or (pal["plate_ink"] if plate else pal["ink"])
    acc = inks.get("accent") or pal["accent"] or ink
    grey = inks.get("grey") or pal["grey"] or ink
    role_c = grey if pal["grey"] else acc              # (a role, a kicker: the profile's grey where it files one, else its accent)
    shadow = "" if plate else _shadow(edge)
    pill = form in ("caps_pill", "tag_pair")
    pbg = _plate_css(edge, pl.get("colour"), pl["alpha"], acc, ink, side, px, py, pill) if plate else ""
    js, caps = [], []
    sel = f"#{eid}b"
    body = []
    t_in = a
    typed_main = tempo["way"] == "type" and form in ("name_role", "stat_line", "stat_strap")
    for r, t, f, sz, k, up in ls:
        st = _font(f, sz, k, up)
        if form == "name_role":
            colour = ink if r == "n" else role_c
            inner = letters(t) if typed_main and r == "n" else esc(t)
            body.append(f'<span id="{eid}{r}" class="fdl" style="{st};color:{colour}{shadow}{";margin-top:6px" if r == "r" else ""}">{inner}</span>')
        elif form in ("count_up", "corner_stat"):
            if r == "v":
                body.append(f'<span id="{eid}v" class="fdn" style="{st};color:{ink}{shadow}">{dev["num_html"]}</span>')
            else:
                lab = dev["lab_html"] if dev.get("lab_html") is not None else esc(t)
                body.append(f'<span id="{eid}l" class="fdl" style="{st};color:{grey if pal["grey"] else ink}{shadow};margin-top:8px">{lab}</span>')
        elif form in ("list_panel", "checklist"):
            if r == "k":
                body.append(f'<span id="{eid}k" class="fdl" style="{st};color:{role_c}{shadow};margin-bottom:6px">{esc(t)}</span>')
            else:
                i = int(r[1:])
                if form == "checklist":
                    mk = (f'<span class="fdx" style="border-color:{rgba(ink, 0.85)}"><i id="{eid}x{i}" style="display:inline-block;'
                          f'width:.26em;height:.5em;border-right:4px solid {acc};border-bottom:4px solid {acc};transform:rotate(45deg) '
                          f'translate(-.04em,-.06em);opacity:0"></i></span>')
                elif prof["type"].get("marks") == "numbers":
                    mk = f'<span class="fdm" style="color:{acc}">{i + 1}</span>'
                else:
                    mk = (f'<span class="fdm"><i style="display:inline-block;width:.3em;height:.3em;background:{acc};'
                          f'vertical-align:.2em"></i></span>')
                body.append(f'<span id="{eid}i{i}" class="fdi" style="{st};color:{ink}{shadow};margin-top:8px">{mk}{esc(t)}</span>')
        elif form == "stat_line":
            rest = t[len(dev["num_text"]):]
            lab = (" " + dev["lab_html"]) if dev.get("lab_html") is not None and rest else esc(rest)
            inner = (dev["num_html"] + lab) if not typed_main else letters(t)
            body.append(f'<span id="{eid}s" class="fdl" style="{st};color:{ink}{shadow}">{inner}</span>')
        elif form == "stat_strap":
            body.append(f'<span id="{eid}s" class="fdl" style="{st};color:{ink}{shadow}">{letters(t) if typed_main else esc(t)}</span>')
    if pill:
        pills = []
        for r, t, f, sz, k, up in ls:
            pb = _plate_css(edge, pl.get("colour"), pl["alpha"], acc, ink, side, px, py, True) if plate else f"padding:{py}px {px}px"
            pills.append(f'<span id="{eid}{r}" class="fdp fdl" style="{_font(f, sz, k, True)};color:{ink}{shadow};{pb}'
                         f'{";margin-top:10px" if r == "t2" else ""}">{esc(t)}</span>')
        inner = (f'<div id="{eid}b" style="display:flex;flex-direction:column;align-items:'
                 f'{"flex-end" if side == "right" else "flex-start"}">{"".join(pills)}</div>')
    else:
        inner = (f'<div id="{eid}b" class="fdp" style="text-align:{"left" if form in ("list_panel", "checklist") else tal};{pbg}">'
                 f'{"".join(body)}</div>')      # (a list's marks stand in one column, its words after a gap, on either side)
    x, y, w, h = pl["x"], pl["y"], pl["w"], pl["h"]
    dim = ""
    if pl["stage"] == "dim":                           # a local band: from the frame's edge when the text sits on its margin,
        dc, d0 = rgba(pl["colour"], pl["alpha"]), rgba(pl["colour"], 0.0)   # else fading out on both sides - never over a face
        m, e = prof["limits"]["margin"], float(pl.get("ext") or 0)
        le, re_ = x <= m + 1 and e >= 60, x + w >= W - m - 1 and e >= 60
        bx0 = 0.0 if le else max(0.0, x - e)
        bx1 = float(W) if re_ else min(float(W), x + w + e)
        sp = max(bx1 - bx0, 1.0)
        p0, p1 = (0.0 if le else 100 * (x - bx0) / sp), (100.0 if re_ else 100 * (x + w - bx0) / sp)
        grad = (f"linear-gradient(90deg,{dc if le else d0} 0%,{dc} {p0:.1f}%,{dc} {p1:.1f}%,{dc if re_ else d0} 100%)")
        dim = (f'<div id="{eid}d" class="fdd" style="left:{bx0:.0f}px;top:{y - 18:.0f}px;width:{bx1 - bx0:.0f}px;height:{h + 36:.0f}px;'
               f'background:{grad};opacity:{1 if tail else 0}"></div>')
        if not tail:
            js.append(f'tl.fromTo("#{eid}d",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power1.out"}},{a:.3f});')
        lv = leave(f"#{eid}d", b, tempo, on_cut) if exit_ else ""
        if lv:
            js.append(lv)
    wrap = (f'<div class="fdw" style="--fda:{acc};left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;display:flex;'
            f'justify-content:{jx};align-items:{ay}">{inner}</div>')
    el = (f'<div id="{eid}" class="clip tpl fd" data-start="{a:.3f}" data-duration="{b - a:.3f}" data-track-index="{TRACK}">'
          f'{dim}{wrap}</div>')
    # ---- the timeline: literal times only
    if tail:                                           # (step 2c: at rest from a - nothing arrives)
        pass
    elif pill:
        js.append(enter(f"#{eid}t", t_in, tempo, side))
        if form == "tag_pair" and dev.get("t2") is not None and any(r == "t2" for r, *_ in ls):
            js.append(enter(f"#{eid}t2", max(dev["t2"], t_in + 0.2), tempo, side))
    else:
        js.append(enter(sel, t_in, tempo, side))
    if typed_main and not tail:
        js.append(typed(eid, f"#{eid}{ls[0][0]}", t_in + 0.05, len(ls[0][1]), tempo.get("cps") or 26.0))
    if form == "name_role" and any(r == "r" for r, *_ in ls) and not tail:
        js.append(f'tl.fromTo("#{eid}r",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power1.out"}},{t_in + 0.3:.3f});')
    mode = dev.get("mode")
    if form in ("count_up", "corner_stat", "stat_line") and dev.get("count") and mode in ("count", "step", "roll") and not typed_main and not tail:
        c0, c1 = dev["count"]
        if mode == "roll" and dev.get("roll"):
            js.append(roll_js(dev["roll"], c0, c1 - c0))
        elif mode in ("count", "step") and dev.get("num") is not None:
            js.append(count_js(eid, f"#{eid} .v", dev.get("from", 0.0), dev["num"], dev["dec"], c0, c1 - c0,
                               "steps(5)" if mode == "step" else tempo.get("count_ease") or "power2.out"))
    if form in ("list_panel", "checklist"):
        for i, ti in enumerate(dev.get("items") or []):
            ti = min(max(ti, t_in + 0.2), b - 0.5)
            js.append(f'tl.fromTo("#{eid}i{i}",{{opacity:0,x:{16 if side == "right" else -16}}},{{opacity:1,x:0,duration:0.3,ease:"power2.out"}},{ti:.3f});')
            if form == "checklist":
                js.append(f'tl.fromTo("#{eid}x{i}",{{opacity:0,scale:0.4}},{{opacity:1,scale:1,duration:0.18,ease:"back.out(2)"}},{ti + 0.2:.3f});')
    lv = leave(sel, b, tempo, on_cut) if exit_ else ""
    if lv:
        js.append(lv)
    if form == "stat_strap" or prof["limits"].get("captions") == "one":
        caps.append((round(a, 3), round(b, 3)))
    return el, [j for j in js if j], caps


_YEAR = re.compile(r"(\d{4})(s|'s)?(?:\s*(AD|BC|BCE|CE)\.?)?", re.I)


def is_year(tx, word=None):
    """a stat whose value is a year or a decade as the planner wrote it - four digits (1000-2100, or with AD / BC / BCE / CE), no
    grouping comma, no decimals, no other unit, not said with a grouping comma ("2,019" said is a count) -> True: it shows whole and
    ungrouped ("2019", never "2,019") and never counts up from 0"""
    tx = tx if isinstance(tx, dict) else {}
    v = tx.get("v")
    if v is None or isinstance(v, bool):
        return False
    if isinstance(v, float):
        if not v.is_integer():
            return False
        v = int(v)
    m = _YEAR.fullmatch(str(v).strip())
    u = str(tx.get("u") or "").strip().rstrip(".").upper()
    if not m or (u and u not in ("AD", "BC", "BCE", "CE")):
        return False
    if word is not None and re.search(r"\d,\d", str(word)):
        return False
    return 1000 <= int(m.group(1)) <= 2100 or bool(m.group(3) or u)


def number(dev, prof):
    """the number's static text + HTML for the page and how it arrives -> fills dev["num_text"], ["num_html"], ["num"], ["dec"],
    ["roll"], ["num_unit"], ["mode"]: count / step (to the planner's exact value, ending on its word) / roll (the profile's), or
    whole - a year, a value that is no number, a strap, the profile's "whole", a pick that arrives whole or no count window on the
    page: the value itself from its first frame, never a start value held. Its unit in the accent (the place's) and smaller - hedges
    are the planner's label; a year whole and ungrouped ("2019")"""
    tx = dev.get("tx") or {}
    parts = num_parts(tx.get("v"))
    unit = str(tx.get("u") or "").strip()
    if parts is None:
        dev.update(num=None, dec=0, roll=None, num_unit="", mode="whole", num_text=str(tx.get("v")) + (unit if unit else ""))
        dev["num_html"] = esc(dev["num_text"])
        return dev
    pre, v, dec, suf = parts
    if "$" in unit and not pre:
        pre, unit = "$", unit.replace("$", "").strip()
    suf = (suf + (" " if suf and unit else "") + unit).strip() if unit else suf
    year = bool(dev["year"]) if "year" in dev else is_year(tx, dev.get("at_word"))
    shown = str(int(v)) if year else fmt(v, dec)
    mode = prof["tempo"]["number"]
    if (year and mode != "roll") or mode == "whole" or dev.get("whole") or dev.get("form") == "stat_strap" or not dev.get("count"):
        mode = "whole"
    tight = suf in ("%",) or (len(suf) == 1 and suf.isalpha())        # (35%, 2.4M, 12k: no space before it)
    dev.update(num=v, dec=dec, num_unit=suf, mode=mode, num_text=f"{pre}{shown}{suf if tight else (' ' + suf if suf else '')}")
    u_html = f'<span class="fdu" style="color:var(--fda)">{esc(suf)}</span>' if suf else ""
    if mode == "roll":
        rh, cols = roll_html(dev.get("eid", "fd"), shown)
        dev["roll"] = cols
        dev["num_html"] = f"{esc(pre)}{rh}{u_html}"
    else:
        dev["roll"] = None
        start = shown if mode == "whole" else fmt(dev.get("from", 0.0), dec)
        dev["num_html"] = f'{esc(pre)}<span class="v">{esc(start)}</span>{u_html}'
    return dev
