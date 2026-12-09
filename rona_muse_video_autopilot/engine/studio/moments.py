# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Find the moment of a long film that shows the line (2026-11-02, test 9: Franco and Hitler).

Before, fetch tried a found video at 3 of 4 evenly spaced starts (pick_starts), blind. For a 10-min archive newsreel that is
the RIGHT film for the line (the Hendaye meeting, the Blue Division leaving Madrid) those 3 starts rarely hold the one minute the
line is about: the clip was refused, or worse kept on the wrong scene - and the redo found the same film again and cut the wrong
moment again, so 66 of 194 shots ended as cards.

Now, for a long video, fetch first reads YouTube's own storyboard of it (the preview thumbnails it shows when you hover the
progress bar: a few small mosaic JPGs, one tile every few seconds - no video bytes, from i.ytimg.com through the lane's proxy),
scores every tile against what the shot must show (SigLIP, studio.gate.score_pics) and tries the best-matching moments first
(the evenly spaced starts after them, as before). A video without a storyboard, no picture check, or a failed read = exactly
the old starts.

  best_starts(info, texts, dur, total, taken)  -> [start s, ...] best first (or [] = use pick_starts)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import io, os, threading, urllib.request

MIN_TOTAL = 150.0     # s: a video shorter than this is tried at its evenly spaced starts as before (few moments to choose from)
MAX_SHEETS = 12       # storyboard mosaics read per video at most (spread over the film when it has more)
MAX_TILES = 300       # tiles scored per video at most
MIN_SCORE = 0.02      # a tile under this matches nothing: its moment is not tried first
SKIP_SCORE = 0.003    # no tile of the whole film reaches this: the film is skipped, no download (matching tiles scored 0.02+ in
                      # the 2026-11-02 live test; the best tile of every film is logged so this can be tuned)
SEP = 1.5             # the chosen moments are at least this many shot-lengths apart (different scenes, not one scene 3x)
N = 3                 # moments tried first


def _boards(info):
    """the storyboard formats of a yt-dlp info dict, the most tiles per second first"""
    sb = [f for f in (info or {}).get("formats") or [] if str(f.get("format_id", "")).startswith("sb")
          or f.get("format_note") == "storyboard"]
    sb = [f for f in sb if f.get("fragments") and f.get("rows") and f.get("columns")]
    return sorted(sb, key=lambda f: (-(f.get("fps") or 0), -(f.get("width") or 0)))


def _get(url, timeout=20):
    from studio import netproxy
    px = netproxy.proxy()
    op = urllib.request.build_opener(*([urllib.request.ProxyHandler({"http": px, "https": px})] if px else []))
    with op.open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout) as r:
        return r.read()


_MEMO, _LOCK = {}, threading.Lock()   # video id -> its tiles (one read per video per run: several shots, several lanes)
_FLY = {}                              # video id -> an Event while one lane reads its sheets (a 2nd lane waits for that read)
MEMO_MAX = 24                          # films kept (~17 MB of tiles a film): the oldest goes first


def tiles(info, total, get=None):
    """[(t seconds, PIL tile)] of the video's storyboard, or [] (read once per video id; RONA_NO_MOMENTS=1 or a film under
    MIN_TOTAL: [] without a request). Several lanes: one reads, the others wait for that read (fetch reads the sheets outside
    its picture-check lock since 2026-11-09); the longer of two reads is kept."""
    if total < MIN_TOTAL or os.environ.get("RONA_NO_MOMENTS") == "1":
        return []
    vid = (info or {}).get("id")
    if not vid:
        return _tiles(info, total, get)
    while True:
        with _LOCK:
            if vid in _MEMO:
                return _MEMO[vid]
            ev = _FLY.get(vid)
            if ev is None:
                ev = _FLY[vid] = threading.Event()
                mine = True
            else:
                mine = False
        if not mine:
            ev.wait(300)                    # the other lane's read (12 sheets at most, 20 s each)
            with _LOCK:
                if vid in _MEMO or _FLY.get(vid) is ev:
                    return _MEMO.get(vid, [])
            continue
        try:
            out = _tiles(info, total, get)
            with _LOCK:
                old = _MEMO.get(vid)
                if old is None or len(out) > len(old):
                    while len(_MEMO) >= MEMO_MAX:
                        _MEMO.pop(next(iter(_MEMO)))
                    _MEMO[vid] = out
                return _MEMO[vid]
        finally:
            with _LOCK:
                _FLY.pop(vid, None)
            ev.set()


def _tiles(info, total, get=None):
    from PIL import Image
    get = get or _get
    for f in _boards(info):
        frags, rows, cols = f["fragments"], int(f["rows"]), int(f["columns"])
        per = rows * cols
        fps = float(f.get("fps") or 0)
        step = 1.0 / fps if fps > 0 else (float(frags[0].get("duration") or 0) / per if frags[0].get("duration") else 0)
        if step <= 0:
            continue
        idx = list(range(len(frags)))
        if len(idx) > MAX_SHEETS:                         # spread over the whole film
            idx = sorted({round(i * (len(frags) - 1) / (MAX_SHEETS - 1)) for i in range(MAX_SHEETS)})
        out = []
        for i in idx:
            fr = frags[i]
            url = fr.get("url") or ((f.get("fragment_base_url") or "") + (fr.get("path") or ""))
            try:
                im = Image.open(io.BytesIO(get(url))).convert("RGB")
            except Exception:                             # noqa: BLE001 - one missing mosaic: the others still count
                continue
            tw, th = im.width // cols, im.height // rows
            if tw < 40 or th < 24:
                break
            t0 = sum(float(frags[j].get("duration") or per * step) for j in range(i))
            for n in range(per):
                t = t0 + n * step
                if t >= total - 1:
                    break
                r_, c_ = divmod(n, cols)
                tile = im.crop((c_ * tw, r_ * th, (c_ + 1) * tw, (r_ + 1) * th))
                if tile.getextrema() and max(hi for _, hi in tile.getextrema()) < 18:   # a black tile (the end of the film)
                    continue
                out.append((t, tile))
        if out:
            if len(out) > MAX_TILES:
                k = len(out) / MAX_TILES
                out = [out[int(i * k)] for i in range(MAX_TILES)]
            return out
    return []


def pick(scored, dur, total, taken, n=N, lo=None, hi=None):
    """best-scoring starts: a tile's moment starts ~a third of a shot before it, inside [lo, hi], never in a taken window, and
    the picks at least SEP shot-lengths apart"""
    lo = 3.0 if lo is None else lo
    hi = total - dur - 2.0 if hi is None else hi
    got = []
    for t, s in sorted(scored, key=lambda x: -x[1]):
        if s < MIN_SCORE or len(got) >= n:
            break
        st = min(max(lo, t - dur / 3), hi)
        if st < lo or st > hi:
            continue
        if any(st < b + 2 and st + dur > a - 2 for a, b in taken):
            continue
        if any(abs(st - g) < SEP * dur for g in got):
            continue
        got.append(round(st, 1))
    return got


def best_starts(info, texts, dur, total, taken, get=None, score=None):
    """-> [start, ...] best first, [] when nothing better than the evenly spaced starts is known"""
    return scan(info, texts, dur, total, taken, get, score)[0]


def scan(info, texts, dur, total, taken, get=None, score=None):
    """-> (starts best first, the best tile score | None when no storyboard was scored). A film whose best tile is under
    SKIP_SCORE shows nothing the line names anywhere (test 10: a band's "Sputnik" DVD cost 3 downloads, all talking heads)."""
    if total < MIN_TOTAL or os.environ.get("RONA_NO_MOMENTS") == "1":
        return [], None
    try:
        tl = tiles(info, total, get)
        if not tl:
            return [], None
        if score is None:                                 # a film scanned again for another shot: its tiles' embeddings once
            from studio import gate as G
            vid = (info or {}).get("id")              # (keyed by the tiles' times too: a re-read after the memo let the
            key = (vid, tuple(round(t, 2) for t, _ in tl)) if vid else None   # film go is never paired with another read's)
            score = (lambda ims, texts: G.score_pics_cached(key, ims, texts)) if key else G.score_pics
        s = score([im for _, im in tl], texts)
        if not s:
            return [], None
        return pick(list(zip([t for t, _ in tl], s)), dur, total, taken), max(s)
    except Exception as e:                                # noqa: BLE001 - never stops a fetch: the old starts
        print(f"[moments] storyboard skipped: {str(e)[:100]}", flush=True)
        return [], None
