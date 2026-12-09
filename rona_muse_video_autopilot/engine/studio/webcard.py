# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Website screenshot cards: where the card's zoom ends (2026-11-16, bug mwjmxkk5 part 2 - a member's shot 38: a clean 1920x1080
Wikipedia capture zoomed toward "80% 26%" x1.75, "the infobox side", which on today's Wikipedia skin - the article at 25-75 % of a
1920 px capture - cut the start of every line at the card's left edge, mid-word, and left the right ~29 % of the card white).

hf_build draws a sources.json "platform": "web" picture as a card: .icard 1440x810 with a 2 px border (box-sizing: border-box) =
an <img> box of CARD_W x CARD_H, object-fit cover + object-position 50% top, which zooms 1.0 -> z about its transform-origin
(zoom_len). This module picks the END of that zoom from the capture's own pixels:

measure(path)   the layout of the part of the capture the card shows (a tall full-page capture: its top; a wide one: its middle;
                one 3840+ px wide is box-averaged by a whole factor - no resampler), in tiles of T px: paper (the tile's median
                grey), contrast (p97 - p3), flat (share within 10 of the paper). bg = the commonest paper of the uniform tiles,
                papers within 10 voting together (a white page + a light grey ad slot outvote a dark masthead and bar); a TEXT tile
                = contrast > 60 and flat >= 0.5 (+ a letter's tip in the next tile); a PICTURE tile = contrast > 24 and flat < 0.5;
                a BLOCK tile = flat, its paper > 24 from bg. ART = 4-connected regions (>= ART_MIN tiles) of picture / block /
                text-on-colour tiles that are pictures (>= 25 % picture tiles, or their papers vary: std > 20 with no paper on
                half of them) - a flat panel (a masthead) is no art, a full-width band of one flat colour never joins a picture
                (its box would swallow the text beside it). PROTECTED TEXT = the strokes of the text tiles outside art (the page's
                words) + the LINES DRAWN ON ART (_art_lines: 3+ near-white / near-black letters 10-160 px tall side by side, each
                standing out from what is around it - a headline over a photo, a logo on key art, its heavy letters too: only a
                solid box, its rows and columns spanning it, is no letter): those are never cut (kept whole or left out) and count
                for the rows, but are not the page's words (a big logo never outweighs the article).
                CONTENT = text + panels + pictures. Memo per process (realpath, size, mtime).
window(m, focus, zoom)   -> {"z", "origin": "x.xx% y.yy%", "win": [x0, y0, x1, y1] card fractions, "why", "notes"}:
                z = the shot's own "zoom" (1.0-3.0) or Z_DEF, raised (no own zoom, no own focus) up to Z_MAX so a narrow page's
                content fills FILL of the card or the window starts below a deep header - never past MAG_MAX card px per capture px.
                The top edge PADY px above the body (under the site's header), on no line of letters (none in the 2 rows above it
                and TOPCLEAR under it), the bottom edge across no line (no column with a letter both in the XBAND rows above and
                the XBAND rows under it - a line flush against it is whole; between two lines preferred) - both judged on the
                window's OWN columns (letters beside it, an infobox's values, never mark an edge); a bottom edge across a line moves
                the zoom by at most BOT_SNAP (never past its cap), its top kept (2026-11-16, 2nd review: the bottom edge was only a
                wish - an own zoom 3.0 ended across a whole line, an own "80% 26%" across "Michael Wiafe"); the left / right edges
                where no protected text is within PAD px (a 1-3 px rule may cross: EPS), the window holding >= MAIN of the text the
                best window of its width holds, centred on the text IT holds (never on a sidebar it leaves out); where a placement
                allows it, the window at SWEEP of the zoom's time (the ease's slow end) keeps its edges off the text too. The wanted
                top gives no clean placement (a line of text across the whole page - a ticker, a bar - or a block wider than the
                window): every zoom from the cap down to 1.05 is tried with every top that works (above / under that line), and the
                clean one closest to the wanted top and zoom wins - when no zoom has one, a top edge with a line flush under it
                (nothing cut: the last resort); a window whose top or bottom edge cuts a line, never: 1.0 = no zoom, nothing cut. A
                shot's own "focus" ("x% y%", CSS keywords read by axis) is kept as written - x, y and zoom - when its window is
                clean: its edges count letters only (not a box's border, not a 1-3 px rule) and keep PAD px clear inside, PAD_OUT
                outside - an infobox can be shown whole -, its top / bottom edges as above; else it picks the part of a page wider
                than the window (a page that fits: centred). Its notes say what was wrong with it (cut text / no text).
card_zoom(path, focus, zoom)   hf_build's call: window(measure(path)); never raises (an error = no zoom).
zoom_len(dur)   the zoom's length in a clip of dur s (it starts 0.9 s in, after the pop-in) - it ends >= 0.3 s before the clip.
zooms(span)     a card zooms at all: zoom_len(span) >= ZOOM_MIN, span = its cut to the next cut on the WHOLE video's clock (spans) -
                never its clip's length, whose lead-in differs between builds (a render part's first shot has none): the render
                and the line check decide alike (a short clip ended mid-zoom on a window nobody checked).
end_box(path, focus, zoom, span)   the capture's px box the card shows at the end of the zoom - the line check's third tile.
REV             this rule's revision: studio/cloud.inputs_sig carries it for a project with a web card (its parts are built again).
tools/web_card_selftest.py tests it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, json, math, os

REV = "2026-11-16.3"       # the rule's revision (cloud.inputs_sig): change it with the rule (.2: the review fixes, .3: the bottom
#                            edge across no line, a page with no such window not zoomed - the 2nd review)
T = 16                     # tile px
CARD_W, CARD_H = 1436, 806  # hf_build's .icard <img> box: 1440x810 inside its 2 px border (box-sizing: border-box) - tested
Z_DEF = 1.75               # the zoom's strength (as before)
Z_MAX = 2.2                # a narrow page / a deep header may zoom further (no own zoom)
Z_OWN = (1.0, 3.0)         # a shot's own zoom is used inside this range
Z_STEP = 0.05
MAG_MAX = 1.65             # ... but never past this many card px per capture px (a 1280 px capture: no raise)
FILL = 0.85                # a narrow page's content then fills this share of the card's width
PAD = 16                   # capture px: a window edge keeps this far from any protected text
PAD_OUT = 3                # a shot's own focus: glyph-free px kept outside its edge (PAD inside)
EPS = 3                    # protected text px a column may hold and still be clear (a 1-3 px rule / underline crossing it)
MAIN = 0.6                 # a window holds >= this share of what the best window of its width holds (text, else content)
MAIN_OWN = 0.0             # ... a shot's own focus: any part of the page that holds some of it (an infobox beside the article)
PADY = 16                  # px above the body's first line
SNAP = 0.03                # the top edge moves at most this share of the page height to stay off a line of text
DENSE = 0.5                # the body's top window must hold this share of the text the page's best window holds
TOPCLEAR = 8               # px under the top edge with no text (a line never starts flush against the card's top)
ART_MIN = 12               # tiles: a region this big may be a picture
FULL = 0.75                # a row this share of which is a flat coloured panel is a full-width band (a masthead)
SWEEP = (0.7, 0.85)        # the zoom's time: the window there keeps its edges off the text too, when a placement allows it
SWEEP_PAD = 2
GLYPH_H = (10, 160)        # px: a letter drawn on a picture
WIDE = 3840                # a capture this wide (or wider) is measured box-averaged by a whole factor
ZOOM_MIN = 0.5             # s: a shorter zoom is no zoom
STEP_TOP = 8               # px between the other tops tried at one zoom
TRIES_TOP = 64             # ... at most this many
XBAND = 2                  # px rows on each side of a top / bottom edge: a letter in both, in one column = a line cut across it
BOT_SNAP = 0.04            # the zoom may move by this share (never past its cap) to take its bottom edge off a line, its top kept

_memo = collections.OrderedDict()   # measure: (realpath, size, mtime_ns) -> layout (2 kept: each holds a few MB of masks)
_answers = {}                       # card_zoom: + (focus, zoom) -> its answer


def _label(mask):
    """4-connected components of a small bool grid (the tile grid: ~120 x 68) -> list of (ys, xs) index arrays"""
    import numpy as np
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, ys, xs = [(y0, x0)], [], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            ys.append(y); xs.append(x)
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        out.append((np.array(ys), np.array(xs)))
    return out


def _art_lines(sub):
    """the lines of text drawn on a picture (sub = its grey px): 3+ glyph-sized strokes side by side on one baseline, near-white or
    near-black, each standing out from what is right around it -> [(x0, y0, x1, y1, glyph mask of that box)] in sub's px"""
    import numpy as np
    try:
        import cv2
    except Exception:                                  # noqa: BLE001 - no OpenCV: the picture's text is not protected
        return []
    out = []
    H, W = sub.shape
    for mask in (sub >= 220, sub <= 35):
        n, lab, st, _c = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
        if n <= 1:
            continue
        x, y, w, h, a = (st[1:, i].astype(np.int64) for i in range(5))
        fill = a / np.maximum(w * h, 1)
        ok = ((h >= GLYPH_H[0]) & (h <= GLYPH_H[1]) & (w >= 2) & (w <= 2.5 * h) & (fill >= 0.08)
              & (x > 0) & (y > 0) & (x + w < W) & (y + h < H))
        for i in np.flatnonzero(ok & (fill > 0.9) & (w > 0.45 * h)):   # a solid box (a button, a bar) is no letter: its rows and
            c = lab[y[i]:y[i] + h[i], x[i]:x[i] + w[i]] == i + 1        # columns all span it. A heavy logo letter fills its box as
            if (c.sum(axis=1) >= 0.98 * w[i]).mean() >= 0.75 and (c.sum(axis=0) >= 0.98 * h[i]).mean() >= 0.75:   # much (the GTA
                ok[i] = False                                           # logo: 0.90-0.91) but its counters / notches break them
        idx = np.flatnonzero(ok)
        if not len(idx) or len(idx) > 3000:            # (thousands of specks: a texture, not a text)
            continue
        good = []
        for i in idx:                                  # a letter stands out from what is right around it (a bright speck of
            x0, y0, x1, y1 = max(0, x[i] - 2), max(0, y[i] - 2), min(W, x[i] + w[i] + 2), min(H, y[i] + h[i] + 2)
            inside = lab[y0:y1, x0:x1] == i + 1        # sky does not)
            ring = ~mask[y0:y1, x0:x1]
            if inside.any() and ring.any() and abs(float(sub[y0:y1, x0:x1][inside].mean()) - float(sub[y0:y1, x0:x1][ring].mean())) >= 60:
                good.append(int(i))
        if len(good) < 3:
            continue
        good.sort(key=lambda i: (x[i], y[i]))
        par = {i: i for i in good}

        def root(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        xs = np.array([x[i] for i in good])
        for j, i in enumerate(good):                   # side by side: a gap under one letter height, the same line
            lim = x[i] + w[i] + max(h[i], 8)
            for q in range(j + 1, len(good)):
                if xs[q] > lim:
                    break
                o = good[q]
                lo_, hi_ = max(y[i], y[o]), min(y[i] + h[i], y[o] + h[o])
                if hi_ - lo_ >= 0.5 * min(h[i], h[o]) and max(h[i], h[o]) <= 2.5 * min(h[i], h[o]):
                    par[root(o)] = root(i)
        groups = collections.defaultdict(list)
        for i in good:
            groups[root(i)].append(i)
        for g_ in groups.values():
            if len(g_) < 3:
                continue
            gx0, gy0 = int(min(x[i] for i in g_)), int(min(y[i] for i in g_))
            gx1, gy1 = int(max(x[i] + w[i] for i in g_)), int(max(y[i] + h[i] for i in g_))
            gm = np.isin(lab[gy0:gy1, gx0:gx1], [i + 1 for i in g_])
            out.append((gx0, gy0, gx1, gy1, gm))
    return out


def _measure(path):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        W0, H0 = im.size
        if W0 < 4 * T or H0 < 4 * T:
            return None
        k0 = max(CARD_W / W0, CARD_H / H0)             # only the part the card shows (object-fit cover, object-position 50% top):
        sw, sh = CARD_W / k0, CARD_H / k0              # a tall full-page capture -> its top, a wide one -> its middle
        x_off = (W0 - sw) / 2
        box = (int(round(x_off)), 0, int(round(x_off + sw)), int(round(sh)))
        g = np.asarray(im.convert("L").crop(box), dtype=np.int16)
    f = g.shape[1] // 1920 if g.shape[1] >= WIDE else 1
    if f > 1:                                          # (box-averaged by a whole factor: the same numbers with any Pillow)
        h_, w_ = g.shape[0] // f * f, g.shape[1] // f * f
        g = (g[:h_, :w_].astype(np.int32).reshape(h_ // f, f, w_ // f, f).sum(axis=(1, 3)) // (f * f)).astype(np.int16)
    H, W = g.shape
    if W < 4 * T or H < 4 * T:
        return None
    Hp, Wp = -(-H // T) * T, -(-W // T) * T            # (padded to whole tiles: the last rows / columns are measured too)
    gp = np.pad(g, ((0, Hp - H), (0, Wp - W)), mode="edge")
    th, tw = Hp // T, Wp // T
    tl = gp.reshape(th, T, tw, T).transpose(0, 2, 1, 3).reshape(th, tw, T * T)
    s = np.sort(tl, axis=2)
    n = T * T
    med = s[..., n // 2]
    con = s[..., int(n * 0.97)] - s[..., int(n * 0.03)]
    flat = (np.abs(tl - med[..., None]) <= 10).mean(axis=2)
    fl = med[con <= 6]                                 # (a page's background is uniform to the pixel - a smooth picture is not)
    if fl.size < max(8, 0.02 * med.size):
        fl = med[con <= 24]
    bc = np.bincount((fl if fl.size else med.ravel()).astype(np.int64).clip(0, 255), minlength=256)
    near = np.convolve(bc, np.ones(21, dtype=np.int64), mode="same")    # papers within 10 of each other vote together (a white
    c0 = int(near.argmax())                                             # page + a light grey ad slot outvote a dark masthead
    bg = max(0, c0 - 10) + int(bc[max(0, c0 - 10):c0 + 11].argmax())    # and a dark bottom bar): its commonest paper
    text_t = (con > 60) & (flat >= 0.5)
    pic_t = (con > 24) & (flat < 0.5)
    coloured = np.abs(med - bg) > 24
    blk_t = (con <= 24) & coloured
    nb = text_t.copy()                                 # (a letter's tip in the next tile - a comma, a descender - is text too)
    nb[1:] |= text_t[:-1]; nb[:-1] |= text_t[1:]; nb[:, 1:] |= nb[:, :-1].copy(); nb[:, :-1] |= nb[:, 1:].copy()
    near_t = text_t | (nb & ~pic_t & ~coloured)
    art = np.zeros((Hp, Wp), dtype=bool)               # the pictures' boxes
    art_x = np.zeros((Hp, Wp), dtype=bool)             # ... + the tile around them (the picture's own edge tiles)
    boxes = []
    cand = pic_t | blk_t | (text_t & coloured)
    panel_t = blk_t | (text_t & coloured)
    for r in np.flatnonzero(panel_t.mean(axis=1) >= FULL):   # a full-width band of one flat colour (a masthead, a bar along the
        p = med[r][panel_t[r]]                               # bottom) is never part of a picture: next to one, its box would
        if (np.abs(p - np.bincount(p.astype(np.int64).clip(0, 255)).argmax()) <= 8).mean() >= 0.7:   # swallow the text around
            cand[r] = False
    for ys, xs in _label(cand):
        if len(ys) < ART_MIN:
            continue
        p = med[ys, xs]
        top = np.bincount(np.round(p / 8).astype(np.int64), minlength=33).max() / len(p)   # its commonest paper's share
        if pic_t[ys, xs].mean() >= 0.25 or (p.std() > 20 and top < 0.5):     # a picture - not a flat panel (a masthead: 2 %
            y0, y1, x0, x1 = ys.min() * T, (ys.max() + 1) * T, xs.min() * T, (xs.max() + 1) * T   # picture tiles, 71 % of its
            art[y0:y1, x0:x1] = True                                          # papers one blue)
            art_x[max(0, y0 - T):y1 + T, max(0, x0 - T):x1 + T] = True
            boxes.append((int(x0), int(y0), int(min(x1, W)), int(min(y1, H))))

    def up(a):                                         # tile grid -> px
        return np.broadcast_to(a[:, None, :, None], (a.shape[0], T, a.shape[1], T)).reshape(a.shape[0] * T, a.shape[1] * T)
    text_px = ((np.abs(gp - up(med)) > 40) & up(near_t) & ~art_x)[:H, :W]
    panel_px = (up(blk_t | (text_t & coloured)) & ~art)[:H, :W]
    keep_px = np.zeros((H, W), dtype=bool)             # a line drawn on a picture: kept whole or left out (never cut) - its
    art_px = np.zeros((H, W), dtype=bool)              # letters count for the rows (a hero page's headline), never as the
    lines = []                                         # page's words (a logo on key art would outweigh the article)
    for x0, y0, x1, y1 in boxes:                       # (the box grown by a tile: a letter across its tile-cut edge stays whole)
        x0, y0, x1, y1 = max(0, x0 - T), max(0, y0 - T), min(W, x1 + T), min(H, y1 + T)
        for gx0, gy0, gx1, gy1, gm in _art_lines(g[y0:y1, x0:x1]):
            art_px[y0 + gy0:y0 + gy1, x0 + gx0:x0 + gx1] |= gm
            keep_px[y0 + gy0:y0 + gy1, x0 + gx0:x0 + gx1] = True
            lines.append([x0 + gx0, y0 + gy0, x0 + gx1, y0 + gy1])
    cont_px = text_px | panel_px | up(pic_t)[:H, :W] | art[:H, :W] | art_px
    rv = _in_run(text_px, 24, 0) & ~_in_run(text_px, 4, 1)   # a box's border / a 1-3 px rule: no letter (an infobox's frame, a
    rh = _in_run(text_px, 24, 1) & ~_in_run(text_px, 4, 0)   # line under a heading) - an edge may sit beside or on it
    glyph_px = text_px & ~rv & ~rh
    return {"W": W, "H": H, "f": f, "k": k0 * f, "bg": bg, "art": boxes, "art_lines": lines,   # (k: card px per measured px - exact,
            #                                                                                    never from the rounded crop)
            "text_px": text_px, "glyph_px": glyph_px, "keep_px": keep_px,         # (bool, H x W)
            "cont_px": cont_px, "art_px": art_px,                                # (art_px: the letters of the lines drawn on art)
            "rows_text": text_px.sum(axis=1).astype(np.int32),                   # per pixel row
            "rows_glyph": glyph_px.sum(axis=1).astype(np.int32),
            "rows_art": art_px.sum(axis=1).astype(np.int32),
            "rows_cont": cont_px.sum(axis=1).astype(np.int32),
            "rows_panel": panel_px.sum(axis=1).astype(np.int32)}


def measure(path):
    """the layout of the part of the capture the card shows -> dict, None when it cannot be read (memo per process: the same file,
    size and mtime = the same answer; render parts share media/ through a junction)"""
    try:
        st = os.stat(path)
        key = (os.path.realpath(path), st.st_size, st.st_mtime_ns)
    except (OSError, TypeError, ValueError):
        return None
    if key in _memo:
        _memo.move_to_end(key)
        return _memo[key]
    try:
        m = _measure(path)
    except Exception:                                  # noqa: BLE001 - not a picture this PC can read: no layout (no zoom)
        m = None
    _memo[key] = m
    while len(_memo) > 2:
        _memo.popitem(last=False)
    return m


def cover(W, H):
    """the measured (shown) part -> the card: (scale, offset x, offset y) - it fills the card exactly (measure() cut the capture to
    what the card's object-fit cover / object-position 50% top shows)"""
    k = max(CARD_W / W, CARD_H / H)
    return k, (CARD_W - W * k) / 2, 0.0


_KX = {"left": 0.0, "center": 0.5, "centre": 0.5, "right": 1.0}
_KY = {"top": 0.0, "center": 0.5, "centre": 0.5, "bottom": 1.0}


def _pct(t):
    if not t.endswith("%"):
        return None
    try:
        v = float(t[:-1]) / 100
    except ValueError:
        return None
    return v if math.isfinite(v) and 0 <= v <= 1 else None


def parse_focus(f):
    """a shot's own "focus" as CSS reads a transform-origin -> (fx, fy) fractions, else None: "x% y%" (0-100 each), keywords in
    either order ("top right" = x right, y top), one value ("center" = 50% 50%, "left" = 0% 50%, "top" = 50% 0%, "30%" = 30% 50%)"""
    if not isinstance(f, str):
        return None
    p = f.replace(",", " ").lower().split()
    if len(p) == 1:
        t = p[0]
        if t in ("center", "centre"):
            return (0.5, 0.5)
        if t in ("left", "right"):
            return (_KX[t], 0.5)
        if t in ("top", "bottom"):
            return (0.5, _KY[t])
        v = _pct(t)
        return (v, 0.5) if v is not None else None
    if len(p) != 2:
        return None
    a, b = p
    if a in ("top", "bottom") or b in ("left", "right"):   # a pair names its axes by keyword: CSS swaps it ("top right")
        a, b = b, a
    x = _KX[a] if a in _KX else _pct(a)
    y = _KY[b] if b in _KY else _pct(b)
    return (x, y) if x is not None and y is not None else None


def parse_zoom(z):
    """a shot's own "zoom": a number (or a numeric string) 1.0-3.0 -> float, else None"""
    if isinstance(z, bool):
        return None
    try:
        z = float(z)
    except (TypeError, ValueError):
        return None
    return z if math.isfinite(z) and Z_OWN[0] <= z <= Z_OWN[1] else None


def header(m):
    """(the end of the site's header, the body's first content row). The header: full-width bands (a row whose content spans
    FULL of the width, 8+ rows: a masthead, a banner) that start above 45 % of the page and end by 60 % of it, then thin bands
    (<= 75 px, followed by 16+ blank rows) that end above 15 % of the page (a logo + search row, a menu row) - up to 4"""
    H = m["H"]
    cov = m["rows_panel"] / m["W"]                     # (a flat panel's share of the row - never a picture: a full-width
    any_ = m["rows_cont"] > 0                          #  key art at the top is the page's content, not its header)
    he = 0
    full = cov >= FULL
    y = 0
    while y < H:
        if full[y]:
            e = y
            while e < H and full[e]:
                e += 1
            if e - y >= 8 and y < 0.45 * H and e <= 0.6 * H:
                he = e
            y = e
        else:
            y += 1
    for _ in range(4):
        b = he
        while b < H and not any_[b]:
            b += 1
        if b >= H:
            break
        e = b
        while e < H and any_[e]:
            e += 1
        g = e
        while g < H and not any_[g]:
            g += 1
        if e - b <= 75 and e <= 0.15 * H and g - e >= 16 and g < H:
            he = e
        else:
            break
    bt = he                                            # the body: the first run of 4+ content rows after it (a 1-3 px rule
    while bt < H:                                      # under a masthead is no body)
        if any_[bt]:
            e = bt
            while e < H and any_[e]:
                e += 1
            if e - bt >= 4:
                break
            bt = e
        else:
            bt += 1
    return he, (bt if bt < H else he)


def _in_run(mask, L, axis=0):
    """the set px of a bool mask that lie in a run of >= L set px down their column (axis 0) / along their row (axis 1): an
    erosion by an L px line anchored at its start, then a dilation anchored at its end (OpenCV - its own opening shifts an even
    line by a px), else the same with running sums"""
    import numpy as np
    try:
        import cv2
        k = np.ones((L, 1) if axis == 0 else (1, L), np.uint8)
        e = cv2.erode(mask.astype(np.uint8), k, anchor=(0, 0), borderType=cv2.BORDER_CONSTANT, borderValue=0)
        return cv2.dilate(e, k, anchor=(0, L - 1) if axis == 0 else (L - 1, 0), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    except Exception:                                  # noqa: BLE001 - no OpenCV: numpy
        pass
    a = mask if axis == 0 else np.ascontiguousarray(mask.T)
    H = a.shape[0]
    if H < L:
        return np.zeros_like(mask)
    z = np.zeros((1,) + a.shape[1:], np.int32)
    c = np.concatenate([z, np.cumsum(a, axis=0, dtype=np.int32)])
    full = (c[L:] - c[:-L]) == L                       # full[i]: rows i .. i+L-1 all set
    d = np.concatenate([z, np.cumsum(full, axis=0, dtype=np.int32)])
    r = np.arange(H)
    lo, hi = np.clip(r - L + 1, 0, H - L + 1), np.clip(r + 1, 0, H - L + 1)
    out = (d[hi] - d[lo]) > 0
    return out if axis == 0 else out.T


def _cums(m, own):
    """per column, the running count down the rows: text / content / edge px (an own focus: glyphs only) - cached on m"""
    import numpy as np
    key = "_c_own" if own else "_c"
    if key not in m:
        tx = m["text_px"]
        edge = (m["glyph_px"] if own else tx) | m["keep_px"]   # (an own focus: glyphs only - not a box's border or a 1-3 px rule:
        #                                                        an edge may sit right beside an infobox's frame)
        z = np.zeros((1, m["W"]), np.int16)
        cs = lambda a: np.concatenate([z, np.cumsum(a, axis=0, dtype=np.int16)])
        m[key] = (cs(tx), cs(m["cont_px"]), cs(edge))
    return m[key]


def _ink_cols(m):
    """per pixel row, the running count of protected letters (the page's glyphs + the lines drawn on its pictures) along its
    columns: a top / bottom edge judged on the window's OWN columns (cached on m - 2026-11-16 review: counted across the whole
    width, an infobox's value column beside the window marked every top edge "on a line")"""
    import numpy as np
    if "_ci" not in m:
        ink = m["glyph_px"] | m["art_px"]
        m["_ci"] = np.concatenate([np.zeros((m["H"], 1), np.int16), np.cumsum(ink, axis=1, dtype=np.int16)], axis=1)
    return m["_ci"]


def _ease(p):
    """GSAP power2.inOut"""
    return 2 * p * p if p < 0.5 else 1 - 2 * (1 - p) ** 2


def window(m, focus=None, zoom=None):
    """-> {"z", "origin": "x.xx% y.yy%", "win": [x0, y0, x1, y1] card fractions, "why", "notes": [...]} - the END of the card's
    zoom, every edge of it off the page's text (z 1.0: no window keeps it so); m None (unreadable): the shot's own valid focus +
    zoom, else no zoom"""
    own_f, own_z = parse_focus(focus), parse_zoom(zoom)
    notes = []
    if (focus is not None and own_f is None) or (zoom is not None and own_z is None):
        notes.append(f"its own web zoom ({json.dumps(focus)} x{zoom}) is not valid - focus \"x% y%\" (0-100), zoom 1.0-3.0: the "
                     f"page's own window instead")
    if m is None:
        if own_f and own_z:
            o = (own_f[0], own_f[1])
            return {"z": round(own_z, 3), "origin": f"{o[0] * 100:.2f}% {o[1] * 100:.2f}%", "win": window_of(o, own_z),
                    "why": "unreadable: the shot's own", "notes": notes}
        return {"z": 1.0, "origin": "50.00% 0.00%", "win": [0.0, 0.0, 1.0, 1.0], "why": "unreadable: no zoom", "notes": notes}
    import numpy as np
    W, H = m["W"], m["H"]
    k, oxi, oyi = cover(W, H)
    if m.get("k"):                                     # (the crop's own scale: a 3840 px capture measured box-averaged gets
        k, oxi = m["k"], (CARD_W - W * m["k"]) / 2      #  the 1920 one's window, not one a rounded row off)
    fx2img = lambda fx: (fx * CARD_W - oxi) / k
    fy2img = lambda fy: (fy * CARD_H - oyi) / k
    img2fy = lambda y: (y * k + oyi) / CARD_H
    Hs = min(H, int(fy2img(1.0)))                      # the capture's rows the card shows
    zt = own_z or Z_DEF
    he, bt = header(m)
    rt = m["rows_text"] + m["rows_art"]                # the rows' letters (the page's text + the lines drawn on its pictures)
    cr = np.concatenate([[0], np.cumsum(m["rows_glyph"] + m["rows_art"])])   # (a top / bottom edge: letters only - a box's side
    #                                                                          borders cross every row, a rule under a heading is no line)
    CI = _ink_cols(m)                                  # (... and only the window's own columns - cols)
    CT, CC, CE = _cums(m, bool(own_f))
    CG = _cums(m, True)[2]                             # (per column down the rows: letters only - a line cut across an edge)
    x_all = np.arange(W)

    def xcut(y, cols):
        """the columns cols[0] .. cols[1]-1 with a letter both in the XBAND rows above and in the XBAND rows under a horizontal
        edge at y: a line cut across it (a line flush against it is whole) - 0 = clean; the page's own top / bottom cut nothing"""
        y = int(round(y))
        if y <= 0 or y >= Hs - 1:
            return 0
        x0, x1 = int(max(0, min(W, cols[0]))), int(max(0, min(W, cols[1])))
        if x1 <= x0:
            return 0
        up = CG[y, x0:x1] - CG[max(0, y - XBAND), x0:x1]
        dn = CG[min(H, y + XBAND), x0:x1] - CG[y, x0:x1]
        return int(((up > 0) & (dn > 0)).sum())

    def rows_ink(a, b, cols=None):                     # protected text px on the rows a .. b-1 (cols: in columns x0 .. x1-1 only)
        a, b = int(max(0, min(Hs, a))), int(max(0, min(Hs, b)))
        if b <= a:
            return 0
        if cols is None:
            return int(cr[b] - cr[a])
        x0, x1 = int(max(0, min(W, cols[0]))), int(max(0, min(W, cols[1])))
        return int((CI[a:b, x1].astype(np.int32) - CI[a:b, x0]).sum()) if x1 > x0 else 0

    def top_ink(yp, cols=None):                        # text in the 2 px above / TOPCLEAR px under a top edge
        yp = int(round(yp))
        return rows_ink(yp - 2, yp + TOPCLEAR, cols) if yp > 0 else 0

    def bot_ink(yb, cols=None):                        # text 2 rows above / 3 under a bottom edge (none: between two lines - the
        #                                                wish; a line cut across it is xcut's, the must)
        yb = int(round(yb))
        return 0 if yb <= 0 or yb >= Hs - 1 else rows_ink(yb - 2, yb + 3, cols)

    def cols_of(z, r):                                 # a placement's own columns
        return r["x0"], r["x0"] + int(round(CARD_W / (k * z)))

    def pref_top(z, cols=None):
        """the window's top edge (capture px) at zoom z: a wanted row and a range; in it the row with no text under the top edge
        (a must when possible), the bottom edge across no line (a must when possible - 2026-11-16, 2nd review: an own "80% 26%" ended
        across "Michael Wiafe"), between two lines (the page's own window: a shot's own focus stays as written when it cuts
        nothing), then the closest to the wanted row - the letters counted in the window's own columns when they are known (cols),
        else across the whole width"""
        hp = CARD_H / (k * z)
        hpi = int(hp)
        if own_f:                                      # a shot's own focus: its own top edge, moved at most SNAP
            want = fy2img(own_f[1] * (1 - 1 / z))
            lo, hi = want - SNAP * H, want + SNAP * H
        else:
            want = bt - PADY                           # the body's top (below the site's header) ...
            lo, hi = (he + 4, bt - 8) if bt - he >= 12 else (want, want)
            if he + hpi < Hs:                          # ... unless that window holds less than DENSE of the text the best
                cs_ = np.concatenate([[0], np.cumsum(rt[he:Hs])])   # window under the header holds: the first window holding
                tx = cs_[hpi:] - cs_[:len(cs_) - hpi]               # the most (a picture page, its headline lower)
                yi = int(min(max(0, want - he), len(tx) - 1))
                if tx.max() > 0 and tx[yi] < DENSE * tx.max():
                    want = he + int(np.argmax(tx >= 0.95 * tx.max()))
                    lo, hi = max(he, want - SNAP * H), want + 0.5 * SNAP * H
        lo, hi = int(max(0, math.floor(lo))), int(max(0, min(Hs - hp, math.ceil(hi))))
        cx = cols if cols is not None else (0, W)
        best = None
        for yp in range(lo, max(lo, hi) + 1):
            key = (top_ink(yp, cols) > 0, xcut(yp + hp, cx) > 0, 0 if own_f else bot_ink(yp + hp, cols), abs(yp - want))
            if best is None or key < best[0]:
                best = (key, yp)
        yp = best[1] if best else max(0, want)
        return float(min(max(0.0, yp), max(0.0, Hs - hp)))

    def place(z, yp):
        """the left / right edges at zoom z with the top edge at yp -> {z, x0, yp, share} or None (no clean placement)"""
        hp = CARD_H / (k * z)
        ww = int(round(CARD_W / (k * z)))
        if ww >= W or z <= 1.0 + 1e-9:
            return dict(z=1.0, x0=0, yp=0.0, share=1.0)
        a = int(max(0, math.ceil(yp)))
        b = max(a + 1, int(min(Hs, math.floor(yp + hp))))
        text = (CT[b] - CT[a]).astype(np.int32)
        cont = (CC[b] - CC[a]).astype(np.int32)
        ct = np.concatenate([[0], np.cumsum(text)])
        cc = np.concatenate([[0], np.cumsum(cont)])
        if cc[-1] <= 0:
            return None
        eps = 0 if own_f else EPS                      # (an own focus counts glyphs only: its rules are out already)
        cb = np.concatenate([[0], np.cumsum((CE[b] - CE[a]) > eps)])
        p_out, p_in = (PAD_OUT, PAD) if own_f else (PAD, PAD)
        lclear = (cb[np.clip(x_all + p_in + 1, 0, W)] - cb[np.clip(x_all - p_out, 0, W)]) == 0     # a left edge at x: nothing
        rclear = (cb[np.clip(x_all + p_out + 1, 0, W)] - cb[np.clip(x_all - p_in, 0, W)]) == 0     # in [x-out, x+in]; a right one
        x0s = np.arange(0, W - ww + 1)                                                              # (its last column) [x-in, x+out]
        ok = (lclear[x0s] | (x0s == 0)) & (rclear[x0s + ww - 1] | (x0s + ww >= W))
        tsh = (ct[x0s + ww] - ct[x0s]) / max(ct[-1], 1)    # the text inside (protected text: the page's words)
        csh = (cc[x0s + ww] - cc[x0s]) / cc[-1]            # the content inside (text, pictures, panels)
        main = tsh if ct[-1] > 0 else csh
        good = x0s[ok & (main >= (MAIN_OWN if own_f else MAIN) * main.max() - 1e-9) & (main > 0)]
        if not len(good):
            return None
        if len(good) > 1 and not own_f:                # the slow end of the zoom: its edges off the text too, when it can be
            #                                            (a shot's own focus: its own clean window, as written)
            sw = np.ones(len(good), dtype=bool)
            x0f = (good * k + oxi) / CARD_W
            y0f = (yp * k + oyi) / CARD_H
            for p in SWEEP:
                s_ = 1 + (z - 1) * _ease(p)
                r = (1 - 1 / s_) / (1 - 1 / z)          # (the window at scale s_ about the same origin: its left / top edge = r x
                L = np.round((x0f * r * CARD_W - oxi) / k).astype(np.int64)                        # the end window's)
                R = np.round((x0f * r * CARD_W - oxi) / k + CARD_W / (k * s_)).astype(np.int64) - 1
                ta = int(max(0, math.ceil((y0f * r * CARD_H - oyi) / k)))
                tb = max(ta + 1, int(min(Hs, math.floor((y0f * r * CARD_H - oyi) / k + CARD_H / (k * s_)))))
                cs2 = np.concatenate([[0], np.cumsum((CE[tb] - CE[ta]) > eps)])
                clr = lambda xi: (cs2[np.clip(xi + SWEEP_PAD + 1, 0, W)] - cs2[np.clip(xi - SWEEP_PAD, 0, W)]) == 0
                sw &= ((L <= 0) | clr(L)) & ((R >= W - 1) | clr(R))
            if sw.any():
                good = good[sw]
        nz = np.flatnonzero(text if ct[-1] > 0 else cont)
        span = nz[-1] - nz[0] + 1
        fits = main[good].max() >= 1 - 1e-9 and span + 2 * PAD <= ww
        want = fx2img(own_f[0] * (1 - 1 / z)) if own_f else None
        xo = int(min(max(round(want), 0), W - ww)) if own_f else None
        if own_f and np.any(good == xo):               # a shot's own focus whose window is clean: kept as written (2026-11-16
            best = xo                                  # review: a page that fitted was centred anyway, "would cut" in the log)
        elif own_f and not fits:                       # ... else it picks the part of a page wider than the window
            best = good[np.argmin(np.abs(good - want))]
        else:                                          # the most text, then the most content, then centred on the text the
            score = np.round(main[good], 2) * 10 + np.round(csh[good], 2)      # window holds (never on text it leaves out: a
            top = good[score >= score.max() - 1e-9]                            # pinned sidebar left of the article)
            i0 = np.clip(np.searchsorted(nz, top, "left"), 0, len(nz) - 1)
            i1 = np.clip(np.searchsorted(nz, top + ww, "left") - 1, 0, len(nz) - 1)
            best = top[np.argmin(np.abs(top + ww / 2 - (nz[i0] + nz[i1]) / 2))]
        return dict(z=z, x0=int(best), yp=yp, share=float(main[best]))

    def other_tops(z, y_first):
        """at zoom z, when the wanted top gives no placement: the other tops (a line of text across the window - a ticker, a bar -
        is passed above / under it), each moved onto a clean top edge nearby; the nearest first (48 px steps), then under the
        site's header, a clean top edge, the bottom edge across no line"""
        hp = CARD_H / (k * z)
        ymax = int(max(0, math.floor(Hs - hp)))
        cand = []
        for y in range(0, ymax + 1, STEP_TOP):
            if abs(y - y_first) < STEP_TOP:
                continue
            c = [v for v in range(max(0, y - STEP_TOP // 2), min(ymax, y + STEP_TOP // 2) + 1) if top_ink(v) == 0]
            v = min(c, key=lambda q: abs(q - y)) if c else y
            cand.append((abs(y - y_first) // 48, v < he, not c, xcut(v + hp, (0, W)) > 0, abs(v - y_first), v))
        ys, seen = [], set()
        for *_r, v in sorted(cand):
            if v not in seen:
                seen.add(v)
                ys.append(v)
        return ys[:TRIES_TOP]

    def clean_near(z, yy, c):
        """the nearest top within STEP_TOP / 2 of yy whose top edge is on no line in the columns c (other_tops judged the whole
        width: a column beside the window may hold letters on every row) - None when there is none"""
        ymax = int(max(0, math.floor(Hs - CARD_H / (k * z))))
        yy = int(round(yy))
        vs = [v for v in range(max(0, yy - STEP_TOP // 2), min(ymax, yy + STEP_TOP // 2) + 1) if not top_ink(v, c)]
        return min(vs, key=lambda v: abs(v - yy)) if vs else None

    def bot_cut(r):
        """the columns where a line crosses placement r's bottom edge (its own columns; 0 = clean)"""
        return xcut(r["yp"] + CARD_H / (k * r["z"]), cols_of(r["z"], r))

    def snap(r, top_ok):
        """placement r's bottom edge crosses a line: the zoom moved by at most BOT_SNAP of itself - never past the cap (an own zoom
        is never raised), never under Z_STEP above 1.0 - so that edge lands where it crosses none (between two lines first, the
        nearest first), its top edge kept and judged again on the new placement's columns (top_ok) -> that placement, else None"""
        z, yp = r["z"], r["yp"]
        c = cols_of(z, r)
        yb0 = yp + CARD_H / (k * z)
        zlo, zhi = max(1.0 + Z_STEP, z * (1 - BOT_SNAP)), min(cap, z * (1 + BOT_SNAP))
        if zhi < zlo - 1e-9:
            return None
        ys = range(int(math.ceil(yp + CARD_H / (k * zhi))), int(math.floor(yp + CARD_H / (k * zlo))) + 1)
        tries = 0
        for _b, _d, yb in sorted((bot_ink(v, c) > 0, abs(v - yb0), v) for v in ys if not xcut(v, c)):
            z2 = round(CARD_H / (k * (yb - yp)), 3)
            if not zlo - 1e-9 <= z2 <= zhi + 1e-9:
                continue
            r2 = place(z2, yp)
            if r2 is not None and r2["z"] > 1.0 + 1e-9 and top_ok(r2["yp"], cols_of(z2, r2)) and not bot_cut(r2):
                return r2
            tries += 1
            if tries >= 6:
                break
        return None

    def settle(z):
        """step 1 at zoom z: the wanted top placed, its top edge judged on the window's OWN columns - a placement's columns decide
        the top again until it holds (2026-11-16 review: the whole width's letters - an infobox's value column - marked every top
        "on a line", so a shot's own "30% 70%" x2 ended across "Preliminary work on ..." with nothing tried after it); a bottom edge
        across a line in them: the zoom a few % off (snap - 2026-11-16, 2nd review: the bottom edge was a wish only) -> a placement
        whose top edge is on no line inside it and whose bottom edge crosses none, or None (step 2: other tops, other zooms)"""
        r = place(z, pref_top(z))
        for _ in range(4):
            if r is None:
                return None
            yp = pref_top(z, cols_of(z, r))
            if abs(yp - r["yp"]) < 0.5:
                break
            r2 = place(z, yp)
            if r2 is None:
                break
            r = r2
        if r is None or top_ink(r["yp"], cols_of(r["z"], r)):
            return None
        return snap(r, lambda y_, c_: not top_ink(y_, c_)) if bot_cut(r) else r

    def own_bad(z):
        """what is wrong with the shot's own window as written at zoom z (its notes say it): "cut" - a letter in its edge bands
        (place()'s own rule), a line under its top edge or a line across its bottom edge in its columns -, "empty" - none of the
        page's text (or content) in it -, None - clean"""
        hp = CARD_H / (k * z)
        ww = int(round(CARD_W / (k * z)))
        if ww >= W or z <= 1.0 + 1e-9:
            return None
        xo = int(min(max(round(fx2img(own_f[0] * (1 - 1 / z))), 0), W - ww))
        yo = float(min(max(0.0, fy2img(own_f[1] * (1 - 1 / z))), max(0.0, Hs - hp)))
        a = int(max(0, math.ceil(yo)))
        b = max(a + 1, int(min(Hs, math.floor(yo + hp))))
        cb = np.concatenate([[0], np.cumsum((CE[b] - CE[a]) > 0)])
        xr = xo + ww - 1
        if ((xo > 0 and cb[min(W, xo + PAD + 1)] - cb[max(0, xo - PAD_OUT)] > 0)
                or (xo + ww < W and cb[min(W, xr + PAD_OUT + 1)] - cb[max(0, xr - PAD)] > 0)
                or top_ink(yo, (xo, xo + ww)) or xcut(yo + hp, (xo, xo + ww))):
            return "cut"
        tx, cn = (CT[b] - CT[a]), (CC[b] - CC[a])
        return "empty" if not (tx[xo:xo + ww] if tx.any() else cn[xo:xo + ww]).any() else None

    zs = zt
    cap = zt if own_z else max(zt, min(Z_MAX, MAG_MAX / k))   # (an own zoom is never raised)
    if not own_z and not own_f:                        # a narrow page: zoom further (up to Z_MAX, MAG_MAX card px per capture px) -
        y1 = pref_top(zt)                              # never a shot's own focus: kept at its zoom as written when it is clean
        a, b = int(math.ceil(y1)), int(min(Hs, math.floor(y1 + CARD_H / (k * zt))))
        nzc = np.flatnonzero((CC[max(a + 1, b)] - CC[a]) > 0)
        if len(nzc):
            cw = (nzc[-1] - nzc[0] + 1) * k / CARD_W
            zs = min(cap, max(zt, FILL / max(cw, 1e-6)))
        top = bt - PADY                                # a deep header (a news site's masthead): zoom so far that the window
        if he and top > 0 and Hs - top > 0:            # starts below it
            zf = CARD_H / (k * (Hs - top))
            if zs < zf <= cap:
                zs = zf
    def levels(hi, lo):
        out, z = [], hi
        while z > lo + 1e-9:
            out.append(round(z, 3))
            z -= Z_STEP
        return out + [round(lo, 3)]

    res, why = None, "the page's text"
    for z in levels(zs, zt):                           # 1. the wanted top: the (raised) zoom down to the shot's own / 1.75, its
        res = settle(z)                                #    top edge on no line inside the window, its bottom edge across none
        if res:
            break
    if not res:                                        # 2. none there (a line of text across the page - a ticker, a bar - or
        best = None                                    #    a block wider than the window): every zoom from the cap down, each
        f_ = 4.0 if own_z else 2.0                     #    with every top that works; the CLEAN one closest to the wanted top and
        for z in [q for q in levels(cap, 1.0) if q > 1.0 + 1e-9]:   # zoom wins (2026-11-16 review: a cut top cost 1.0, less than
            zc = f_ * abs(z - zs)                                   # a quarter of an own zoom, and the first top that placed hid
            if best is not None and not best[0] and zc >= best[1] - 1e-9:   # the clean ones at its zoom). Only when no zoom has
                continue                               # one: a top edge with a line flush under it - nothing cut (tier 1); a window
            y1 = pref_top(z)                           # that cuts a line at its top or bottom edge never (2nd review): no zoom. (A
            for yy in [y1] + other_tops(z, y1):        # snap costs its own move too: never a way to buy zoom back for a top moved
                #                                        off the page's title.)
                d = abs(yy - y1) / max(1, Hs)
                if best is not None and not best[0] and d + zc >= best[1] - 1e-9:
                    continue                           # (a clean window costs less already)
                r = place(z, float(yy))
                if not r:
                    continue
                c = cols_of(z, r)
                if top_ink(yy, c):                     # (on a line in its own columns: the nearest clean top there)
                    v = clean_near(z, yy, c)
                    r2 = place(z, float(v)) if v is not None else None
                    if r2 and not top_ink(v, cols_of(z, r2)):
                        yy, r, c, d = v, r2, cols_of(z, r2), abs(v - y1) / max(1, Hs)
                tier = 0 if not top_ink(yy, c) else 1 if not xcut(yy, c) else 2
                if tier < 2 and bot_cut(r):            # (its bottom edge across a line: the zoom a few % off, its top kept)
                    r = snap(r, (lambda y_, c_: not top_ink(y_, c_)) if tier == 0 else (lambda y_, c_: not xcut(y_, c_)))
                if tier == 2 or r is None:
                    continue
                cost = (d + zc + f_ * abs(r["z"] - z)
                        + (0.2 if bot_ink(r["yp"] + CARD_H / (k * r["z"]), cols_of(r["z"], r)) else 0))
                if best is None or (tier, cost) < (best[0], best[1] - 1e-9):
                    best = (tier, cost, r, abs(yy - y1) > 0.5)
        if best:
            res, why = best[2], ("the page's text (moved up / down: a line across the page was in the way)" if best[3] else
                                 "the page's text (another zoom: none nearer keeps every edge off its text)")
            if best[0]:
                why += " - a line flush under its top edge: no zoom keeps one clear (the last resort - nothing cut)"
    if not res or res["z"] <= 1.0 + 1e-9:
        res, why = dict(z=1.0, x0=0, yp=0.0, share=1.0), ("no zoom: the shot's own \"zoom\": 1.0" if own_z and own_z <= 1.0 + 1e-9
                                                          else "no zoom: no window of the page keeps its text whole")
    z = res["z"]
    w = 1 / z
    if z > 1.0001:
        x0f = (res["x0"] * k + oxi) / CARD_W
        y0f = min(max(0.0, img2fy(res["yp"])), 1 - w)
        ox, oy = min(max(x0f / (1 - w), 0.0), 1.0), min(max(y0f / (1 - w), 0.0), 1.0)
    else:
        ox, oy = 0.5, 0.0
    out = {"z": round(z, 3), "origin": f"{ox * 100:.2f}% {oy * 100:.2f}%", "why": why,
           "win": window_of((round(ox, 4), round(oy, 4)), round(z, 3)), "share": round(res.get("share", 1.0), 3),
           "body_top": int(bt), "header_end": int(he), "bg": m["bg"], "art": len(m["art"]), "art_lines": len(m["art_lines"])}
    if own_f or own_z:
        want_z = own_z or zt
        moved = abs(out["z"] - want_z) > 1e-6 or (own_f and (abs(ox - own_f[0]) > 0.005 or abs(oy - own_f[1]) > 0.005))
        if moved:                                      # (what was wrong with it - never a cut that is not there: 2026-11-16 review)
            fo = f"{own_f[0] * 100:g}% {own_f[1] * 100:g}%" if own_f else "the page's own window"
            what = {"cut": "would cut the page's text", "empty": "would show none of the page's text"}.get(
                own_bad(want_z) if own_f else "cut")
            notes.append(f"its own web zoom ({fo} x{want_z:g}) {what} - {out['origin']} x{out['z']:g} instead" if what else
                         f"its own web zoom ({fo} x{want_z:g}): {out['origin']} x{out['z']:g} instead ({why})")
    out["notes"] = notes
    return out


def window_of(origin_xy, z):
    """the visible window (card fractions) at scale z with transform-origin (ox, oy) fractions"""
    ox, oy = origin_xy
    w = 1 / z
    return [round(ox * (1 - w), 4), round(oy * (1 - w), 4), round(ox * (1 - w) + w, 4), round(oy * (1 - w) + w, 4)]


def card_zoom(path, focus=None, zoom=None):
    """hf_build's call: the capture's file + the shot's own "focus" / "zoom" -> window(); never raises (an error = no zoom)"""
    try:
        st = os.stat(path)
        key = (os.path.realpath(path), st.st_size, st.st_mtime_ns, repr(focus), repr(zoom))
    except Exception:                                  # noqa: BLE001
        key = None
    if key is not None and key in _answers:
        return json.loads(_answers[key])
    try:
        r = window(measure(path), focus, zoom)
    except Exception as e:                             # noqa: BLE001 - a web card never stops a build: no zoom
        r = {"z": 1.0, "origin": "50.00% 0.00%", "win": [0.0, 0.0, 1.0, 1.0], "why": f"error: {e.__class__.__name__}: {e}",
             "notes": []}
    if key is not None:
        _answers[key] = json.dumps(r)
    return r


def zoom_len(dur):
    """the card's zoom in a clip of dur s: it starts 0.9 s in (after the pop-in) and runs max(dur - 1.5, 0.8) s, as before - but
    ends >= 0.3 s before the clip does (a 1.2 s clip ended its zoom at scale 1.21: a window nobody checked)"""
    return min(max(dur - 1.5, 0.8), dur - 1.2)


def zooms(span):
    """whether a web card zooms at all: zoom_len(span) >= ZOOM_MIN, span = the shot's cut to the next cut on the WHOLE video's clock
    (spans). Never its clip's length: the lead-in before its cut differs between builds - 0.42 s, a style's dissolve up to 2 s, none
    at a build's first shot (every render part's) -, so the line check's tile and the render disagreed near the threshold
    (2026-11-16 review). A clip is never shorter than its span: a card that zooms gets zoom_len(its clip) >= ZOOM_MIN"""
    try:
        return zoom_len(float(span)) >= ZOOM_MIN - 1e-9
    except (TypeError, ValueError):
        return False


def spans(root, shots, total):
    """{shot id: its span - its cut to the next cut - on the WHOLE video's clock} (the end of the last shot = total, the page's end,
    the first starts at 0 as hf_build draws it). A render part (projects/<slug>_pN) reads its main project's plan.json +
    words.json: its own clock is rounded at its joins (the last shot to a whole frame). zooms() decides on these"""
    def of(ss, t):
        st = [0.0] + [float(s.get("start") or 0.0) for s in ss[1:]]
        return {s.get("id"): (st[i + 1] if i + 1 < len(ss) else float(t)) - st[i] for i, s in enumerate(ss)}
    import re
    r = str(root or "").rstrip("/\\")
    if re.search(r"_p\d+$", r):
        mr = re.sub(r"_p\d+$", "", r)
        try:
            mp = json.load(open(os.path.join(mr, "plan.json"), encoding="utf-8"))
            mw = json.load(open(os.path.join(mr, "words.json"), encoding="utf-8"))
            if isinstance(mp.get("shots"), list) and mp["shots"]:
                return of(mp["shots"], float(mw["duration"]) + 0.4)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    return of(list(shots or []), total) if shots else {}


def end_box(path, focus=None, zoom=None, span=None):
    """the capture's px box (left, top, right, bottom) the card shows at the end of its zoom - the line check's third tile; span =
    the shot's span on the whole video's clock (spans: a shot too short to zoom - zooms - shows its start view, as the render
    does); None when the capture cannot be read"""
    try:
        from PIL import Image
        with Image.open(path) as im:
            W0, H0 = im.size
    except Exception:                                  # noqa: BLE001
        return None
    r = card_zoom(path, focus, zoom)
    win = r.get("win") or [0.0, 0.0, 1.0, 1.0]
    if r.get("z", 1.0) <= 1.0 or (span is not None and not zooms(span)):
        win = [0.0, 0.0, 1.0, 1.0]
    k0 = max(CARD_W / W0, CARD_H / H0)
    x_off = (W0 - CARD_W / k0) / 2
    b = [x_off + win[0] * CARD_W / k0, win[1] * CARD_H / k0, x_off + win[2] * CARD_W / k0, win[3] * CARD_H / k0]
    b = [int(round(min(max(v, 0), lim))) for v, lim in zip(b, (W0, H0, W0, H0))]
    return tuple(b) if b[2] > b[0] and b[3] > b[1] else None
