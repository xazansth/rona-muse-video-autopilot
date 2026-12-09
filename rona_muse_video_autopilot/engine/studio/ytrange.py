# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""YouTube video streams in SMALL byte ranges - the download speed fix (2026-10-25).

Why: YouTube slows down any request for a video stream that has no end to its byte range ("bytes=N-"), and both of fetch's cut
paths sent exactly one such request per clip (ffmpeg -ss -i <stream url>; yt-dlp download_ranges, which hands the job to ffmpeg).
Measured on the owner's PC (home IP, 20 s windows): one open request 430-500 KiB/s (about 2x the stream's bitrate), bounded
requests of <= 8-10 MiB 2,000-8,500 KiB/s; through a member's datacenter / ISP proxies the open request got 3-19 KiB/s. YouTube's
own player asks in ranges too. Not the "n" challenge, not the player client, not a PO token: the slowdown is per request.

  window(y, fmt, start, dur, path, meter)   the fragments of a DASH mp4 stream (YouTube's avc1 / m4a formats) that cover
                                            [start, start+dur] -> path (init + those fragments), in <= 8 MiB &range= requests
  get(y, fmt, a, b, ...)                     bytes a..b of a stream URL in <= 8 MiB &range= requests
  wait_available(fmt)                        sleep until a fresh stream's available_at (< 120 s away; it answers 403 before)
  index(y, fmt, span=None)                   (init bytes, [(t0, t1, byte0, byte1)]) of a fragmented MP4 (its sidx), or None;
                                             a NESTED index (reference_type 1 = the entry is another sidx box: a hierarchy or a
                                             daisy chain) is followed box by box (span: only the boxes that cover it); an index
                                             that does not add up raises BadIndex - never a guessed byte range (2026-11-22)
  fragments(y, fmt, sel)                     the bytes of index entries, run by run, each run checked to be whole movie fragments
  ffmpeg_args()                              -request_size / -multiple_requests for an ffmpeg that reads a stream URL itself -
                                             only when this ffmpeg build has them (recent builds - this PC's 9.0.2 does; older ones would refuse the
                                             option: probed once, cached per ffmpeg build in enc's cache)
  section_opts(o)                            the same for a yt-dlp download_ranges download (external_downloader_args ffmpeg_i),
                                             plus -rw_timeout (always: yt-dlp waits on its ffmpeg with no time limit, so a stream
                                             that went silent hung the slow path for good)
  Meter                                      bytes / seconds / KiB/s of one piece; raises TooSlow when the piece cannot finish in
                                             its time budget (a throttled IP is said in plain words instead of waiting minutes) -
                                             judged on every chunk that arrives (read1), the index request included
  stalled(e)                                 a network failure the retries could not get past (no data for STALL_S, a broken
                                             connection): the caller treats it as too slow - never the ffmpeg fallback / slow path

`y` is a yt_dlp.YoutubeDL built INSIDE the download lane that looked the stream up (netproxy.apply: a stream URL only plays from
the IP that found it). RONA_NO_RANGES=1 turns all of it off (the old one-request reads; ffmpeg's stall timeout stays).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, subprocess, threading, time

CHUNK = 8 << 20              # bytes per &range= request (YouTube's player and yt-dlp's DASH downloads ask in pieces this size)
FF_REQUEST = 10 << 20        # ffmpeg -request_size (measured: 10 MiB = full line speed, 1.6 s for a 20 s window vs 11.3 s open)
READ = 64 << 10              # at most this many bytes per read inside a request; read1 hands back whatever has arrived, so the
                             # meter judges a trickling IP every second or so (a plain read(64 KiB) waits for all of it: 2 min
                             # per read at 512 B/s - the 20 s judge became 132 s)
STALL_S = 15                 # no byte for this long = the connection is stuck (socket timeout here, -rw_timeout for ffmpeg)
PIECE_S = 150                # one clip's download budget (s): longer = this IP is throttled, try another video / lane
JUDGE_S = 20                 # a piece is judged after this long (TCP slow start, a slow first byte)
REFUSED = re.compile(r"HTTP Error (403|429)|\b(403|429)\b.*(forbidden|too many)|not a bot|sign in to confirm", re.I)
SIDX_MAX = 64                # index boxes one index() reads (each nested one = one small request): more = BadIndex, never a storm
SIDX_BYTES = 4 << 20         # the biggest index box read (65,535 entries = 786 KB; a 36-h YouTube stream's is 254 KB)
NEST_READ = 65536            # bytes asked for a nested box before its size is known (one request; the rest only when it is bigger)
FRAG_BOXES = (b"moof", b"mdat", b"styp", b"emsg", b"prft", b"free", b"skip", b"uuid")   # what a run of fragments may hold
_HTTP, _HLOCK = {}, threading.Lock()


def on():
    return not os.environ.get("RONA_NO_RANGES")


class TooSlow(RuntimeError):
    """the stream comes so slowly that the piece would not finish in its budget (YouTube throttles this IP)"""

    def __init__(self, msg, kibs=0.0):
        super().__init__(msg)
        self.kibs = kibs


class BadIndex(ValueError):
    """the stream's segment index (sidx) is not one this reader understands, or it does not add up: nothing is cut from it - the
    caller says why and lets ffmpeg read the window itself (studio.fetch) / takes ffmpeg sections (studio.reapchannel)"""


class Meter:
    """one piece's bytes and seconds. add(n) after every read; tell(meter) at most every `every` s (live progress); TooSlow once
    JUDGE_S have passed and the bytes still needed cannot arrive within `budget` at the speed so far."""

    def __init__(self, need=0, budget=None, judge=None, tell=None, every=5.0):
        self.need, self.tell, self.every = need, tell, every
        self.budget = PIECE_S if budget is None else budget           # read now: a caller may have changed the module's limits
        self.judge = JUDGE_S if judge is None else judge
        self.got, self.t0 = 0, time.time()
        self.last = self.t0

    @property
    def secs(self):
        return max(time.time() - self.t0, 1e-3)

    def kibs(self):
        return self.got / 1024 / self.secs

    def frac(self):
        return min(1.0, self.got / self.need) if self.need else 0.0

    def add(self, n):
        self.got += n
        now = time.time()
        if self.tell and now - self.last >= self.every:
            self.last = now
            try:
                self.tell(self)
            except Exception:
                pass
        el = now - self.t0
        if el < self.judge:
            return
        k = self.kibs()
        if self.need and self.got < self.need:
            left = (self.need - self.got) / max(self.got / el, 1.0)
            if el + left > self.budget:
                raise TooSlow(f"YouTube sends only {k:.{0 if k >= 10 else 1}f} KiB/s - this {self.need / 2 ** 20:.1f} MB piece would take "
                              f"~{(el + left) / 60:.0f} min", k)
        elif el > self.budget:                                    # past the budget whatever the piece (no size known)
            raise TooSlow(f"YouTube sends only {k:.{0 if k >= 10 else 1}f} KiB/s - no piece in {self.budget:.0f} s", k)


def refused(e):
    """a refusal (403 / 429 / bot check): never asked again, never the ffmpeg fallback (it would only send more requests into it).
    A BadIndex never is - its text carries byte counts and times ("an index box of 4030 bytes") that are no HTTP status"""
    if isinstance(e, BadIndex):
        return False
    return bool(REFUSED.search(str(e))) or getattr(e, "status", None) in (403, 429)


_STALL = re.compile(r"timed? ?out|timeout|connection (broken|reset|aborted|refused)|remote end closed|incomplete ?read|"
                    r"eof occurred|forcibly closed|network is unreachable|10054|10060", re.I)


def stalled(e):
    """a network failure the retries could not get past: no data for STALL_S, a broken / reset connection, a body cut short (the
    exception or anything it was raised from). A refusal is not a stall (refused() says those). A BadIndex is not one either: its
    text carries byte counts and times - "a nested index starts at 10060.000000 s" would match the bare WinError 10060 (2026-11-22)"""
    for _ in range(6):
        if e is None:
            break
        if isinstance(e, BadIndex):
            return False
        if isinstance(e, (TimeoutError, ConnectionError)) or _STALL.search(f"{type(e).__name__} {e}"):
            return True
        e = e.__cause__ or e.__context__
    return False


def _read(r, n):
    """up to n bytes of a response as soon as some have arrived (read1: urllib3 2 / http.client), else a plain read (an old
    urllib3) in 16 KiB pieces - so the meter is asked every second or so, at any speed"""
    fp = getattr(r, "fp", None)
    rd = getattr(fp, "read1", None)
    if rd is not None and not getattr(fp, "closed", False):
        try:
            return rd(n, decode_content=True)
        except TypeError:                                         # http.client: no decode_content
            return rd(n)
    return r.read(min(n, 16 << 10))


def wait_available(fmt, cap=120):
    """yt-dlp 2026.10: a fresh stream answers 403 until its available_at (unix s) - sleep until then when that is < cap s away
    (later: left as is, the caller meets the 403 like before). Returns the seconds slept."""
    try:
        wait = float((fmt or {}).get("available_at") or 0) - time.time()
    except (TypeError, ValueError):                           # an odd value never stops a download
        return 0.0
    if 0 < wait < cap:
        time.sleep(wait + 1)
        return wait + 1
    return 0.0


def get(y, fmt, a, b, lk=None, meter=None, stop=None):
    """bytes a..b (inclusive) of a googlevideo stream: &range= requests of <= CHUNK (like YouTube's player and yt-dlp's DASH formats).
    lk: a YtLock to touch() on long reads; meter: a Meter (TooSlow stops it); stop(e): one more kind of error never asked again."""
    from yt_dlp.networking import Request
    from yt_dlp.utils import update_url_query
    slept = wait_available(fmt)
    if slept and meter:                                       # the wait is not this IP's speed: never judged as too slow
        meter.t0 += slept
        meter.last += slept
    if slept and lk:
        lk.touch()
    out, pos = bytearray(), a
    while pos <= b:
        e = min(b, pos + CHUNK - 1)
        req = Request(update_url_query(fmt["url"], {"range": f"{pos}-{e}"}), headers=fmt.get("http_headers") or {})
        got = bytearray()
        for attempt in range(3):
            got = bytearray()
            try:
                r = y.urlopen(req)
                while True:
                    d = _read(r, READ)
                    if not d:
                        break
                    got += d
                    if meter:
                        meter.add(len(d))
                break
            except TooSlow:
                raise
            except Exception as ex:                         # a refusal (403 / 429 / "not a bot") is never asked again
                if meter and got:
                    meter.got -= len(got)                   # this range is asked again from its start
                if attempt == 2 or refused(ex) or (stop and stop(ex)):
                    raise
                if meter and meter.secs >= meter.judge and stalled(ex):
                    raise                                   # stuck again past the judge time: the caller says "too slow"
                time.sleep(3 + 3 * attempt)
        if not got:
            raise RuntimeError("empty answer for a byte range")
        out += got
        pos += len(got)
        if lk:
            lk.touch()
    return bytes(out)


def _u(b, i, n):
    return int.from_bytes(b[i:i + n], "big")


def _tname(t):
    """a box type for a message: its 4 letters, anything unprintable as '?'"""
    return "".join(chr(c) if 32 < c < 127 else "?" for c in t)


def _sidx(b):
    """the sidx box that fills b (ISO BMFF 8.16.3: version, flags, reference_ID, timescale, earliest presentation time, first
    offset, reserved, a 16-bit reference count, then per reference: type (1 bit) + size (31), duration, SAP) -> (timescale, earliest
    presentation time, first offset, [(type, size, duration)]). BadIndex when it does not add up."""
    sz, hl = _u(b, 0, 4), 8
    if sz == 1:
        sz, hl = _u(b, 8, 8), 16
    if b[4:8] != b"sidx" or sz != len(b) or sz < hl + 24:
        raise BadIndex("the stream's index box is cut off or broken")
    ver = b[hl]
    if ver > 1:
        raise BadIndex(f"the stream's index box has version {ver} (only 0 and 1 exist)")
    ts = _u(b, hl + 8, 4)
    w = 4 if ver == 0 else 8
    p = hl + 12
    ept, first = _u(b, p, w), _u(b, p + w, w)
    p += 2 * w + 2                                            # + reserved
    cnt = _u(b, p, 2)
    p += 2
    if p + 12 * cnt != sz:                                    # the count fills the box exactly: one that wrapped past 65,535 (or a
        raise BadIndex(f"the stream's index says {cnt} entries, its box holds {(sz - p) / 12:g}")   # box cut short) never does
    if not ts or not cnt:
        raise BadIndex("the stream's index has no timescale or no entries")
    refs = []
    for q in range(p, sz, 12):
        a = _u(b, q, 4)
        refs.append((a >> 31, a & 0x7FFFFFFF, _u(b, q + 4, 4)))
    return ts, ept, first, refs


def _walk(rd, pos, room, t_par, segs, span, st):
    """the sidx box at byte `pos` (`room` = the bytes its parent's entry gives it, 0 = the top box) -> its media entries appended to
    segs as (t0, t1, byte0, byte1), presentation seconds; a nested entry (type 1 = another sidx box: a hierarchy, a daisy chain) is
    read in turn - all of them without span, else only those that cover span (video seconds) and the one holding the stream's first
    fragment. t_par = (time, timescale) its parent says it starts at. Returns (its whole duration, its timescale)."""
    st["n"] += 1
    if st["n"] > SIDX_MAX:
        raise BadIndex(f"the stream's index has more than {SIDX_MAX} nested boxes")
    h = rd(pos, pos + 15 if not room else pos + min(room, NEST_READ) - 1)
    sz = _u(h, 8, 8) if _u(h, 0, 4) == 1 else _u(h, 0, 4)
    if h[4:8] != b"sidx":
        raise BadIndex(f"a nested index entry points at a '{_tname(h[4:8])}' box, not at an index box")
    if sz > SIDX_BYTES or sz < 32 or (room and sz > room):
        raise BadIndex(f"an index box of {sz} bytes" + (f" does not fit its entry ({room} bytes)" if room and sz > room else
                                                        " is not one this reader reads"))
    b = h[:sz] if len(h) >= sz else h + rd(pos + len(h), pos + sz - 1)
    ts, ept, first, refs = _sidx(b)
    if st["base"] is None:
        st["base"] = ept / ts                                 # the stream's first presentation time (video time 0)
    if t_par is not None and ept * t_par[1] != t_par[0] * ts:
        raise BadIndex(f"a nested index starts at {ept / ts:.6f} s, its parent says {t_par[0] / t_par[1]:.6f} s")
    off, t = pos + sz + first, ept                            # the anchor: the first byte after the box
    for typ, size, dur in refs:
        if not size:
            raise BadIndex("the stream's index has an entry of 0 bytes")
        if st["size"] and off + size > st["size"]:
            raise BadIndex("the stream's index points past the end of the stream")
        if typ == 0:
            if segs and off <= segs[-1][3]:
                raise BadIndex("two fragments of the stream's index overlap")
            segs.append((t / ts, (t + dur) / ts, off, off + size - 1))
        else:                                                 # (always after this box: offsets only grow - no loop is possible)
            a0, a1 = t / ts - st["base"], (t + dur) / ts - st["base"]
            if span is None or not segs or (a1 > span[0] and a0 < span[1]):
                d, ts2 = _walk(rd, off, size, (t, ts), segs, span, st)
                if d * ts != dur * ts2:
                    raise BadIndex(f"a nested index lasts {d / ts2:.6f} s, its parent says {dur / ts:.6f} s")
        off += size
        t += dur
    return t - ept, ts


def index(y, fmt, lk=None, meter=None, stop=None, span=None):
    """a fragmented MP4 (YouTube's DASH avc1 / m4a streams): (init bytes = ftyp + moov, [(t0, t1, byte0, byte1)] per fragment) or
    None (no moov + sidx at its start: not a fragmented mp4 this reads). A NESTED index is followed (reference_type 1: the entry is
    another sidx box - a hierarchy, one box per part of the video, or a daisy chain, each box ending with the next): each nested box
    is one small request; span=(a, b) (video seconds) reads only the nested boxes that cover it (+ the stream's first fragment) and
    leaves the other parts' fragments out of the list. Every box is checked - its count fills it, a nested box starts and lasts where
    its parent says, the fragments run forward, nothing points past the stream's end - else BadIndex: never a guessed byte range
    (the old reader took a nested entry for a fragment: a window got an index box, or a whole part of the video, as its "media").
    Measured 2026-11-22 on a 36-h YouTube stream (Ve2M5i_DSKI, itag 137, 47.6 GB): ONE flat sidx, 21,662 entries of ~6 s, all media,
    covering every second and every byte (a single box holds at most 65,535 entries: ~109 h at 6 s)."""
    size = fmt.get("filesize") or fmt.get("filesize_approx") or 0
    head = get(y, fmt, 0, min(65535, size - 1) if size else 65535, lk, meter, stop)
    i, moov_end, sidx = 0, None, None
    while i + 8 <= len(head):
        sz, typ, hl = _u(head, i, 4), head[i + 4:i + 8], 8
        if sz == 1:
            sz, hl = _u(head, i + 8, 8), 16
        if sz < 8:
            return None
        if typ == b"moov":
            moov_end = i + sz
        elif typ == b"sidx":
            sidx = (i, sz, hl)
            break
        elif typ in (b"moof", b"mdat"):
            break
        i += sz
    if not moov_end or not sidx:
        return None
    pieces = [(0, head)]                                      # what was read: (first byte, bytes) - asked once, never twice
    last = int(fmt.get("filesize") or 0) - 1                  # (only an exact size: an approximate one never refuses an index)

    def rd(a, b):
        b = min(b, last) if last >= 0 else b
        for s, d in pieces:
            if s <= a and b < s + len(d):
                return d[a - s:b - s + 1]
        for k, (s, d) in enumerate(pieces):                   # the rest of a piece that holds the start (a long video's index is
            if s <= a < s + len(d):                           # bigger than the first 64 KB)
                more = get(y, fmt, s + len(d), b, lk, meter, stop)
                pieces[k] = (s, d + more)
                return pieces[k][1][a - s:b - s + 1]
        d = get(y, fmt, a, b, lk, meter, stop)
        pieces.append((a, d))
        return d
    segs, st = [], {"n": 0, "size": last + 1, "base": None}
    _walk(rd, sidx[0], 0, None, segs, span, st)
    return (head[:moov_end], segs) if segs else None


def _whole(d):
    """BadIndex unless d is whole movie fragments: top-level boxes from its first byte to its last, the first one a fragment's start
    (moof, or a segment / event box before one), no index or header box inside - i.e. the index pointed exactly at fragments"""
    i, first, moof = 0, None, False
    while i < len(d):
        if i + 8 > len(d):
            raise BadIndex("the bytes the stream's index points at end inside a box")
        sz, typ = _u(d, i, 4), d[i + 4:i + 8]
        if sz == 1 and i + 16 <= len(d):
            sz = _u(d, i + 8, 8)
        if sz < 8 or typ not in FRAG_BOXES:
            raise BadIndex(f"the bytes the stream's index points at hold a '{_tname(typ)}' box, not movie fragments")
        first = typ if first is None else first
        moof = moof or typ == b"moof"
        i += sz
    if i != len(d) or not moof or first not in (b"moof", b"styp", b"emsg", b"prft"):
        raise BadIndex("the bytes the stream's index points at are not whole movie fragments")


def fragments(y, fmt, sel, lk=None, meter=None, stop=None):
    """the bytes of index() entries `sel` (consecutive ones), one ranged read per run of fragments that sit back to back in the
    stream - a nested index box between two runs is never copied - each run checked to be whole movie fragments (_whole: else
    BadIndex, nothing comes back)"""
    runs = [[sel[0]]]
    for s in sel[1:]:
        if s[2] == runs[-1][-1][3] + 1:
            runs[-1].append(s)
        else:
            runs.append([s])
    out = bytearray()
    for r in runs:
        d = get(y, fmt, r[0][2], r[-1][3], lk, meter, stop)
        if len(d) != r[-1][3] - r[0][2] + 1:
            raise BadIndex("the stream ended before the bytes its index points at")
        _whole(d)
        out += d
    return bytes(out)


def fragmented(fmt):
    """a stream window() can read: YouTube's DASH mp4 (avc1 video / m4a sound) over plain https"""
    return bool(fmt.get("url")) and fmt.get("protocol") in ("https", "http") and fmt.get("ext") in ("mp4", "m4a")


def window(y, fmt, start, dur, path, meter=None, lk=None):
    """the fragments of `fmt` that cover [start, start+dur] -> path (init + those fragments, a playable mp4: fragments start on key
    frames, nothing is re-encoded) -> (t0 = the first fragment's start in the video, t1 = the last one's end, bytes written), in
    video time (what ffmpeg -ss on the stream URL means). Cut it with `ffmpeg -ss <start - t0> -t <dur> -i path` (ffmpeg counts -ss
    from the file's own start): frame-exact against a cut of the whole stream (checked in tools/fetchfix_selftest.py).
    None = not a fragmented mp4 / the window is past its end (the caller falls back to ffmpeg). BadIndex = an index this reader
    does not understand or that does not add up (index / fragments): nothing is written - the caller says why (studio.fetch then
    lets ffmpeg read the window). A nested index: only its boxes that cover the window are read (span)."""
    if not fragmented(fmt):
        return None
    if meter is not None and not meter.need:              # judged from the first byte: the index + an estimate of the window's
        size, length = fmt.get("filesize") or fmt.get("filesize_approx") or 0, fmt.get("duration") or 0   # bytes (exact below)
        meter.need = meter.got + 65536 + (int(size * min(1.0, (dur + 10) / length)) if size and length else 0)
    idx = index(y, fmt, lk, meter, span=(start, start + dur))
    if not idx:
        return None
    init, segs = idx
    base = segs[0][0]                                         # the stream's first presentation time (B-frame delay): video
    sel = [s for s in segs if s[1] - base > start and s[0] - base < start + dur]     # time t = presentation time base + t
    if not sel:
        return None
    if meter is not None:
        meter.need = meter.got + sum(s[3] - s[2] + 1 for s in sel)
    data = fragments(y, fmt, sel, lk, meter)
    with open(path, "wb") as fh:
        fh.write(init)
        fh.write(data)
    return sel[0][0] - base, sel[-1][1] - base, len(init) + len(data)


# ------------------------------------------------------------------ ffmpeg reading a stream URL itself
def ffmpeg_http_opts():
    """the bounded-request options this ffmpeg build has ({'request_size', 'multiple_requests'} on a recent FFmpeg, nothing on older
    builds, which would exit with 'Unrecognized option'): `ffmpeg -h protocol=http` once per process, cached per ffmpeg build
    (enc's probe cache: a new ffmpeg is probed again). The ffmpeg is found like everywhere else in the studio (enc.ffmpeg_exe:
    PATH, else the WinGet folder); a probe that could not run (no ffmpeg found, it hung) returns an empty set and is NOT kept:
    tried again on the next call. An ffmpeg that ran but has no such option (an old build) is the verdict."""
    o = _http_probe()
    return set() if o is None else o


def _http_probe():
    """the set of options, or None = the probe could not run (no ffmpeg found / it hung)"""
    with _HLOCK:
        if "o" in _HTTP:
            return _HTTP["o"]
        from studio import enc
        c = enc._read_cache().get("http_opts")
        if isinstance(c, list):
            _HTTP["o"] = set(c)
            return _HTTP["o"]
        try:
            out = subprocess.run([enc.ffmpeg_exe(), "-hide_banner", "-h", "protocol=http"], capture_output=True, text=True, timeout=30,
                                 errors="replace").stdout
        except Exception:
            return None                                       # no ffmpeg / it hung: the old reads, never "your FFmpeg is too old"
        found = {o for o in ("request_size", "multiple_requests") if re.search(rf"^\s*-{o}\s", out, re.M)}
        enc._write_cache(http_opts=sorted(found))
        _HTTP["o"] = found
        return found


def ffmpeg_args():
    """input options (put them before -i) that make ffmpeg ask a stream URL in FF_REQUEST pieces on one kept-alive connection;
    [] on an ffmpeg without them (or RONA_NO_RANGES=1): the read stays as before"""
    if not on():
        return []
    o = ffmpeg_http_opts()
    if "request_size" not in o:
        return []
    return ["-request_size", str(FF_REQUEST)] + (["-multiple_requests", "1"] if "multiple_requests" in o else [])


def section_opts(o):
    """yt-dlp options with download_ranges (yt-dlp always hands those to its ffmpeg downloader, which never splits a request; its
    http_chunk_size is not used there) -> the same dict with ffmpeg's bounded requests added before every -i (not on an old ffmpeg,
    not with RONA_NO_RANGES=1) and always -rw_timeout: yt-dlp waits for its ffmpeg with no time limit, so a stream that went silent
    hung that download for good (every ffmpeg build has -rw_timeout). Returns o."""
    eda = dict(o.get("external_downloader_args") or {})
    cur = list(eda.get("ffmpeg_i") or [])
    a = ffmpeg_args()
    if a and "-request_size" not in cur:
        cur += a
    if "-rw_timeout" not in cur:
        cur += ["-rw_timeout", str(STALL_S * 1000000)]
    eda["ffmpeg_i"] = cur
    o["external_downloader_args"] = eda
    return o


def old_ffmpeg_hint():
    """'' or one plain line for preflight / a slow fetch: this ffmpeg cannot ask in pieces (only the byte-range path helps then).
    Only when the probe really ran and its help text has no -request_size (an ffmpeg it could not run says nothing here:
    preflight reports a missing FFmpeg by itself)."""
    o = _http_probe() if on() else None
    if o is None or "request_size" in o:
        return ""
    how = "brew upgrade ffmpeg" if _ys.platform == "darwin" else "winget upgrade Gyan.FFmpeg" if os.name == "nt" else "update ffmpeg"
    return (f"Your FFmpeg is too old to ask YouTube for a video in small pieces: clips that are not plain MP4 download slowly with it. Update it "
            f"({how}), then restart the studio.")
