# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER - cutting from a recording that is still being written (V5.1, 2026-11-17).

Only segments listed in rec/index.jsonl are read: their bytes are complete and flushed (Windows lets this process and others read the
open part). A cut copies the byte ranges it needs - with the part's fMP4 init first - into temp pieces (live/tmp/), joins them with
ffmpeg's concat demuxer (each piece's "duration" = the rec clock, so the joined timeline IS the rec clock) and seeks on the decoded
output (frame exact): [t - before, t + after]. Every Twitch segment starts on a keyframe, so a piece decodes alone.

  cut(rec_dir, a, b, out, kind)   kind "v916" = 9:16 blur-fill (gaming / GTA - the background is blurred at quarter size, then scaled:
                                  the same look at a fraction of the CPU), "crop916" = centre crop (IRL / chatting), "g169" = 16:9 with
                                  no sound (GTA idea clips: the game radio is licensed music, the streamer's voice is not the member's)
  poster(clip, t, out)            one frame, 360 px high
  sheet(clip, out)                one frame a second, 6 x 5 tiles of 320 px (Claude's LOOK)
  write_srt(words, a, b, out)     the words in [a, b] (rec seconds) as captions, <= 32 characters / <= 2.5 s a line
  window_file(rec_dir, a, b, out) the part [a, b] as ONE mp4 by stream copy: whole segments from the one holding a (frame 0 = that
                                  segment's start = the returned vod_a) to the one holding b; middle parts are read in place, only the
                                  two edge parts are copied into temp pieces; a first video packet that is no keyframe -> re-encoded
  concat_all(rec_dir, out, audio_only)   the whole recording (the hand-off): podcast.mp4 by stream copy, or stream_audio.m4a
  part_db / loud_spikes           the part's loudness (8 kHz RMS, 0.1 s frames) and its spikes over the 2-minute median
Every child gets CREATE_NO_WINDOW (no popup) and runs below normal priority (Windows: its priority class; Mac / Linux:
os.setpriority right after it started - never a preexec_fn in the many-threaded watch) - a cut never starves the recording; x264 uses
2 threads. One cut at a time on this PC (projects/.live_cut.lock) and per project (live/.cut.lock); temp files go in finally."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, json, os, re, shutil, subprocess, threading, time

from studio.fslock import drop_stale, excl_open
from studio.livesrc import Clock, read_index, _rj

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0


def _flags(low=True):
    return NO_WINDOW | (BELOW_NORMAL if low else 0)


_NT = os.name == "nt"


def _lower(pid):
    """Mac / Linux: a cut's ffmpeg below normal priority - set AFTER it started (os.setpriority): a preexec_fn runs between fork and
    exec, where a process with many threads (the watch: recorder, chat, spikes, probe, cutter) can deadlock on a lock another
    thread held at the fork"""
    try:
        os.setpriority(os.PRIO_PROCESS, int(pid), 10)
    except (AttributeError, OSError, ValueError):
        pass


def _run(cmd, timeout=600, low=True):
    """a child with no window (below normal priority for cuts) -> CompletedProcess (never raises on a non-zero exit)"""
    kw = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True, "encoding": "utf-8", "errors": "replace"}
    if _NT:
        kw["creationflags"] = _flags(low)
    try:
        p = subprocess.Popen(cmd, **kw)
    except OSError as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))
    if low and not _NT:
        _lower(p.pid)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as e:
        p.kill()
        with contextlib.suppress(Exception):
            p.communicate(timeout=30)
        return subprocess.CompletedProcess(cmd, 1, "", str(e))
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def preset():
    return os.environ.get("RONA_LIVE_X264_PRESET") or "veryfast"


MP4_NAMES = {"mov", "mp4", "m4a", "3gp", "3g2", "mj2"}


def probe_dur(path, expect=None):
    """a media file's LENGTH in seconds (None: ffprobe could not read it) - container-aware (2026-11-17 live test, finding A). A
    Twitch fMP4 / CMAF part keeps the stream's own clock (its first fragment starts at the stream's uptime, e.g. 42112 s) and
    ffprobe's format "duration" of such an MP4 is its END time on that clock (start_time 42112.03 -> duration 42172.06 for a 60-s
    part: a 15:32 recording became 638,913 s) -> duration - start_time. MPEG-TS (and every other container): ffprobe's duration IS
    the length (its start_time is the clock, never subtracted). expect (the part's EXTINF sum): of an MP4's two readings the one that
    fits it - an FFmpeg that one day reports the length itself never makes a part 42112 s too short"""
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=format_name,start_time,duration", "-of", "json", path], timeout=60,
             low=False)
    try:
        f = (json.loads(r.stdout or "{}") or {}).get("format") or {}
        du = float(f["duration"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    try:
        st = float(f.get("start_time") or 0.0)
    except (TypeError, ValueError):
        st = 0.0
    if set(str(f.get("format_name") or "").split(",")) & MP4_NAMES and st > 0.5 and du - st > 0:
        if expect:
            return min((du - st, du), key=lambda x: abs(x - float(expect)))
        return du - st
    return du


def probe_wh(path):
    r = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
             timeout=60, low=False)
    try:
        w, h = (r.stdout or "").strip().splitlines()[0].split(",")[:2]
        return int(w), int(h)
    except (ValueError, IndexError):
        return None


def has_audio(path):
    r = _run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path], timeout=60,
             low=False)
    return bool((r.stdout or "").strip())


# ------------------------------------------------------------------------------------------------ locks
class _Lock:
    """an O_EXCL lock file with the holder's pid; a dead holder's file is taken over"""

    def __init__(self, path, wait=120.0):
        self.path, self.wait = path, wait

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        end = time.time() + self.wait
        while True:
            try:
                fd = excl_open(self.path)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    pid = int(open(self.path).read().strip() or 0)
                except (OSError, ValueError):
                    pid = 0
                from studio.joblock import _alive
                if not pid or not _alive(pid) or time.time() - os.path.getmtime(self.path) > 900:
                    if drop_stale(self.path):
                        continue
                if time.time() > end:
                    raise TimeoutError("another live cut runs")
                time.sleep(0.3)
            except OSError:
                if time.time() > end:
                    raise
                time.sleep(0.3)

    def __exit__(self, *a):
        try:
            os.remove(self.path)
        except OSError:
            pass


@contextlib.contextmanager
def cut_lock(proj_dir, wait=120.0):
    """one cut at a time on this PC, and per project - both taken INSIDE one with: when the project's lock cannot be had in time,
    the PC-wide one is given back at once (it stayed held before and blocked every other cut on the PC for up to 15 min)"""
    with _Lock(os.path.join(os.path.dirname(proj_dir.rstrip("\\/")), ".live_cut.lock"), wait), \
            _Lock(os.path.join(proj_dir, "live", ".cut.lock"), wait):
        yield


# ------------------------------------------------------------------------------------------------ the recording's segments
def _parts(rec_dir):
    pj = _rj(os.path.join(rec_dir, "parts.json"), {}) or {}
    by = {e["p"]: e for e in pj.get("parts") or []}
    if pj.get("open"):
        by.setdefault(pj["open"]["p"], dict(pj["open"], open=True))
    return by


def segments_for(rec_dir, a, b, clock=None):
    """the indexed segments overlapping [a, b] (rec seconds) -> [line + "rec"], in order; clock: a Clock already built (else read)"""
    clock = clock or Clock.load(rec_dir)
    gone = {p for p, e in _parts(rec_dir).items() if e.get("gone")}
    out = []
    for s in clock.segs:
        r = clock.seg_rec(s)
        if r + s["d"] > a and r < b and s["p"] not in gone:
            out.append(dict(s, rec=r))
    return out


def covered(rec_dir, t, clock=None):
    """True when the index reaches rec second t"""
    clock = clock or Clock.load(rec_dir)
    return clock.length() >= t


def _pieces(rec_dir, segs, tmp_dir, tag, whole=None):
    """segments -> [{"file", "rec0", "dur"}]: runs of one part copied into temp files (init first); whole = {part: True} parts used
    in place (every one of their segments is in segs)"""
    parts = _parts(rec_dir)
    runs = []
    for s in segs:
        if runs and runs[-1][0] == s["p"] and runs[-1][1][-1]["n"] == s["n"] - 1:
            runs[-1][1].append(s)
        else:
            runs.append((s["p"], [s]))
    out = []
    for k, (p, ss) in enumerate(runs):
        e = parts.get(p) or {}
        src = os.path.join(rec_dir, e.get("file") or f"part_{p:05d}.ts")
        ext = os.path.splitext(src)[1] or ".ts"
        if whole and whole.get(p) and not e.get("open"):
            out.append({"file": src, "rec0": ss[0]["rec"], "dur": sum(x["d"] for x in ss), "tmp": False})
            continue
        dst = os.path.join(tmp_dir, f"{tag}_{k:03d}{ext}")
        with open(src, "rb") as fi, open(dst, "wb") as fo:
            il = int(e.get("init_len") or 0)
            if il:
                fi.seek(0)
                fo.write(fi.read(il))
            for x in ss:
                fi.seek(x["o"])
                left = x["l"]
                while left > 0:
                    buf = fi.read(min(left, 1 << 20))
                    if not buf:
                        break
                    fo.write(buf)
                    left -= len(buf)
        out.append({"file": dst, "rec0": ss[0]["rec"], "dur": sum(x["d"] for x in ss), "tmp": True})
    for i in range(len(out) - 1):                         # the joined timeline = the rec clock at every piece's start
        out[i]["dur"] = max(0.05, out[i + 1]["rec0"] - out[i]["rec0"])
    return out


def _concat_list(pieces, path):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("ffconcat version 1.0\n")
        for pc in pieces:
            fh.write("file '" + pc["file"].replace("\\", "/").replace("'", "'\\''") + "'\n")
            fh.write(f"duration {pc['dur']:.3f}\n")
    return path


# ------------------------------------------------------------------------------------------------ quick cuts
VF_916 = ("[0:v]split=2[b][f];[b]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=10:2,scale=1080:1920,"
          "eq=brightness=-0.06[bg];[f]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]")
VF_CROP = "[0:v]crop=ih*9/16:ih,scale=1080:1920,fps=30,format=yuv420p[v]"


def cut(rec_dir, a, b, out, kind="v916", audio=True, tmp_dir=None):
    """[a, b] rec seconds of the recording -> out (mp4). -> (True, "") | (False, why)"""
    a = max(0.0, float(a))
    b = float(b)
    if b - a < 1.0:
        return False, "too short"
    segs = segments_for(rec_dir, a - 2.0, b + 2.0)
    if not segs:
        return False, "not recorded"
    tmp_dir = tmp_dir or os.path.join(os.path.dirname(rec_dir), "live", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    tag = f"c{os.getpid()}_{threading.get_ident() % 100000}_{int(time.time() * 1000) % 100000}"
    pieces = []
    try:
        pieces = _pieces(rec_dir, segs, tmp_dir, tag)
        lst = _concat_list(pieces, os.path.join(tmp_dir, tag + ".txt"))
        off = max(0.0, a - pieces[0]["rec0"])
        dur = min(b, segs[-1]["rec"] + segs[-1]["d"]) - max(a, pieces[0]["rec0"])
        if dur < 1.0:
            return False, "not recorded"
        tmp_out = f"{out}.{tag}.part.mp4"                 # (this run's own: never the same file as another process's ffmpeg)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{off:.3f}", "-t", f"{dur:.3f}"]
        if kind == "g169":
            wh = probe_wh(pieces[0]["file"]) or (1280, 720)
            hgt = min(1080, wh[1]) // 2 * 2                # the source's own height (720 / 1080), never blown up
            cmd += ["-map", "0:v:0", "-an", "-vf", f"scale=-2:{hgt},fps=30,format=yuv420p", "-c:v", "libx264", "-preset", preset(),
                    "-crf", "21", "-threads", "2"]
        else:
            cmd += ["-filter_complex", VF_916 if kind != "crop916" else VF_CROP, "-map", "[v]"]
            if audio:
                cmd += ["-map", "0:a:0?", "-c:a", "aac", "-b:a", "128k", "-ar", "48000"]
            cmd += ["-c:v", "libx264", "-preset", preset(), "-crf", "23", "-threads", "2"]
        cmd += ["-movflags", "+faststart", tmp_out]
        r = _run(cmd, timeout=900)
        if r.returncode or not os.path.exists(tmp_out) or os.path.getsize(tmp_out) < 1000:
            with contextlib.suppress(OSError):
                os.remove(tmp_out)
            return False, (r.stderr or "ffmpeg failed").strip()[-200:]
        os.replace(tmp_out, out)
        return True, ""
    finally:
        for pc in pieces:
            if pc.get("tmp"):
                with contextlib.suppress(OSError):
                    os.remove(pc["file"])
        with contextlib.suppress(OSError):
            os.remove(os.path.join(tmp_dir, tag + ".txt"))


def audio_window(rec_dir, a, b, out, sr=16000, tmp_dir=None):
    """[a, b] rec seconds -> a mono wav (the brain's transcription) -> True / False"""
    segs = segments_for(rec_dir, a - 1.0, b + 1.0)
    if not segs:
        return False
    tmp_dir = tmp_dir or os.path.join(os.path.dirname(rec_dir), "live", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    tag = f"a{os.getpid()}_{int(time.time() * 1000) % 100000}"
    pieces = []
    try:
        pieces = _pieces(rec_dir, segs, tmp_dir, tag)
        lst = _concat_list(pieces, os.path.join(tmp_dir, tag + ".txt"))
        off = max(0.0, a - pieces[0]["rec0"])
        r = _run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{off:.3f}", "-t", f"{b - a:.3f}",
                  "-vn", "-ac", "1", "-ar", str(sr), out], timeout=300)
        return r.returncode == 0 and os.path.exists(out)
    finally:
        for pc in pieces:
            if pc.get("tmp"):
                with contextlib.suppress(OSError):
                    os.remove(pc["file"])
        with contextlib.suppress(OSError):
            os.remove(os.path.join(tmp_dir, tag + ".txt"))


def frames(rec_dir, a, b, every=6.0, px=384, tmp_dir=None):
    """one frame every `every` s of [a, b] rec seconds -> [(rec t, PIL image)] (one ffmpeg call, image2pipe; the brain's picture
    check)"""
    from io import BytesIO
    from PIL import Image
    segs = segments_for(rec_dir, a, b)
    if not segs:
        return []
    tmp_dir = tmp_dir or os.path.join(os.path.dirname(rec_dir), "live", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    tag = f"f{os.getpid()}_{int(time.time() * 1000) % 100000}"
    pieces = []
    try:
        pieces = _pieces(rec_dir, segs, tmp_dir, tag)
        lst = _concat_list(pieces, os.path.join(tmp_dir, tag + ".txt"))
        off = max(0.0, a - pieces[0]["rec0"])
        cmd = ["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{off:.3f}", "-t", f"{b - a:.3f}", "-an",
               "-vf", f"fps=1/{every:g},scale={px}:-2", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "5", "-"]
        kw = {"stdout": subprocess.PIPE, "stderr": subprocess.DEVNULL}
        if os.name == "nt":
            kw["creationflags"] = _flags(True)
        data = subprocess.run(cmd, timeout=300, **kw).stdout or b""
        out, i = [], 0
        start = max(a, pieces[0]["rec0"])
        while True:
            s = data.find(b"\xff\xd8", i)
            e = data.find(b"\xff\xd9", s + 2) if s >= 0 else -1
            if s < 0 or e < 0:
                break
            try:
                out.append((round(start + len(out) * every, 2), Image.open(BytesIO(data[s:e + 2])).convert("RGB")))
            except Exception:                             # noqa: BLE001
                pass
            i = e + 2
        return out
    except (OSError, subprocess.TimeoutExpired):
        return []
    finally:
        for pc in pieces:
            if pc.get("tmp"):
                with contextlib.suppress(OSError):
                    os.remove(pc["file"])
        with contextlib.suppress(OSError):
            os.remove(os.path.join(tmp_dir, tag + ".txt"))


def poster(clip, t, out):
    r = _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t):.3f}", "-i", clip, "-frames:v", "1", "-vf", "scale=-2:360", "-q:v", "4",
              out], timeout=120)
    return r.returncode == 0 and os.path.exists(out)


def sheet(clip, out):
    r = _run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf", "fps=1,scale=320:-2,tile=6x5", "-frames:v", "1", "-q:v", "5", out],
             timeout=300)
    return r.returncode == 0 and os.path.exists(out)


def _ts(x):
    x = max(0.0, x)
    h, m = int(x // 3600), int(x % 3600 // 60)
    s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"


def write_srt(words, a, b, out):
    """words [{"w", "s", "e"}] (rec seconds) in [a, b] -> an .srt shifted by -a; -> number of lines"""
    ws = [w for w in words or [] if w.get("s") is not None and a <= float(w["s"]) < b and str(w.get("w") or "").strip()]
    lines, cur = [], []
    for w in ws:
        txt = " ".join(x["w"].strip() for x in cur + [w])
        if cur and (len(txt) > 32 or float(w["e"]) - float(cur[0]["s"]) > 2.5):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    with open(out, "w", encoding="utf-8") as fh:
        for i, ln in enumerate(lines, 1):
            s, e = float(ln[0]["s"]) - a, min(float(ln[-1]["e"]), b) - a
            fh.write(f"{i}\n{_ts(s)} --> {_ts(max(e, s + 0.3))}\n{' '.join(x['w'].strip() for x in ln)}\n\n")
    return len(lines)


# ------------------------------------------------------------------------------------------------ the hand-off files
def _first_key(path):
    """True when the file's first video packet is a keyframe"""
    r = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=flags", "-read_intervals", "%+#1", "-of",
              "csv=p=0", path], timeout=60, low=False)
    return "K" in (r.stdout or "").split("\n", 1)[0]


def window_file(rec_dir, a, b, out, tmp_dir=None):
    """the part [a, b] (rec seconds) as one mp4 -> (vod_a, vod_b) | None. Stream copy of whole segments: frame 0 = the start of
    the segment holding a; a first video packet that is no keyframe (a broadcaster's long keyframe interval) -> re-encoded from a"""
    clock = Clock.load(rec_dir)
    segs = segments_for(rec_dir, a, b, clock)
    if not segs:
        return None
    tmp_dir = tmp_dir or os.path.join(os.path.dirname(rec_dir), "live", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    by = {}
    for s in clock.segs:
        by.setdefault(s["p"], []).append(s)
    mine = {}
    for s in segs:
        mine.setdefault(s["p"], []).append(s)
    whole = {p: len(v) == len(by.get(p, [])) for p, v in mine.items()}
    tag = f"w{os.getpid()}_{int(time.time() * 1000) % 100000}"
    pieces = []
    try:
        pieces = _pieces(rec_dir, segs, tmp_dir, tag, whole=whole)
        lst = _concat_list(pieces, os.path.join(tmp_dir, tag + ".txt"))
        tmp_out = _tmp_name(out)
        by_p = _parts(rec_dir)
        used = [by_p[p] for p in dict.fromkeys(s["p"] for s in segs) if p in by_p]
        sizes = sizes_of(rec_dir, used) if len({e.get("q") for e in used}) > 1 else {}
        mixed = len(sizes) > 1                            # (parts of two sizes in the window: never stream-copied into one file)
        r = None
        if not mixed:
            ts = any(os.path.splitext(pc["file"])[1].lower() == ".ts" for pc in pieces)
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy"]
            cmd += (["-bsf:a", "aac_adtstoasc"] if ts else []) + ["-movflags", "+faststart", tmp_out]
            r = _run(cmd, timeout=3600, low=False)
        vod_a = segs[0]["rec"]
        if mixed or r.returncode or not os.path.exists(tmp_out) or not _first_key(tmp_out):
            with contextlib.suppress(OSError):
                os.remove(tmp_out)
            off = max(0.0, a - pieces[0]["rec0"])
            vf = ["-vf", "scale={}:{},setsar=1".format(*_main_size(sizes))] if mixed else []
            r = _run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{off:.3f}", "-t", f"{b - a:.3f}",
                      "-map", "0:v:0", "-map", "0:a:0?"] + vf + ["-c:v", "libx264", "-preset", preset(), "-crf", "20", "-threads", "2",
                      "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp_out], timeout=7200)
            vod_a = a
            if r.returncode or not os.path.exists(tmp_out):
                return None
        os.replace(tmp_out, out)
        return round(vod_a, 3), round(segs[-1]["rec"] + segs[-1]["d"], 3)
    finally:
        for pc in pieces:
            if pc.get("tmp"):
                with contextlib.suppress(OSError):
                    os.remove(pc["file"])
        with contextlib.suppress(OSError):
            os.remove(os.path.join(tmp_dir, tag + ".txt"))


def sizes_of(rec_dir, parts):
    """the picture size of every quality the parts were recorded in -> {(w, h): seconds}. EVERY part whose quality differs from the
    one before it is probed (a reconnect that fell back: 720p -> source -> 720p was missed when only the first and last part were
    probed, and stream-copied into one file of mixed sizes)"""
    out, prev_q, cur = {}, object(), None
    for e in parts:
        if e.get("q") != prev_q:
            prev_q = e.get("q")
            cur = probe_wh(os.path.join(rec_dir, e["file"])) or cur
        if cur:
            out[cur] = out.get(cur, 0.0) + float(e.get("dur") or e.get("ext") or 0)
    return out


def _main_size(sizes):
    """the size most of the recording has (the longest), even numbers"""
    w, h = max(sizes.items(), key=lambda kv: kv[1])[0] if sizes else (1280, 720)
    return w // 2 * 2, h // 2 * 2


def _tmp_name(out):
    """this process's own temp file next to `out` (a killed run's ffmpeg never writes the same file as the next hand-off); temp
    files of runs that are gone are removed first"""
    base, ext = os.path.splitext(out)
    from studio.joblock import _alive
    for f in glob.glob(glob.escape(out) + ".*.part" + ext):
        try:
            pid = int(os.path.basename(f)[len(os.path.basename(out)) + 1:].split(".", 1)[0].split("_", 1)[0])
        except ValueError:
            continue
        if pid != os.getpid() and not _alive(pid):
            with contextlib.suppress(OSError):
                os.remove(f)
    return f"{out}.{os.getpid()}_{threading.get_ident() % 100000}.part{ext}"


def concat_all(rec_dir, out, audio_only=False):
    """every closed part -> one file: podcast.mp4 (stream copy; parts of another size -> re-encoded to the main size) or
    stream_audio.m4a (the sound only). -> True / False"""
    pj = _rj(os.path.join(rec_dir, "parts.json"), {}) or {}
    parts = [e for e in pj.get("parts") or [] if os.path.exists(os.path.join(rec_dir, e["file"]))]
    if not parts:
        return False
    lst = os.path.join(rec_dir, f".concat_{os.getpid()}_{threading.get_ident() % 100000}.txt")
    _concat_list([{"file": os.path.join(rec_dir, e["file"]), "dur": float(e.get("dur") or e.get("ext") or 0)} for e in parts], lst)
    tmp_out = _tmp_name(out)
    ts = any(e["file"].lower().endswith(".ts") for e in parts)
    try:
        if audio_only:
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vn", "-map", "0:a:0", "-c:a", "copy"]
            cmd += (["-bsf:a", "aac_adtstoasc"] if ts else []) + [tmp_out]
        else:
            sizes = sizes_of(rec_dir, parts) if len({e.get("q") for e in parts}) > 1 else {}
            if len(sizes) > 1:                            # a reconnect fell back to another quality: one size for the whole file
                w, h = _main_size(sizes)
                cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-map", "0:v:0", "-map", "0:a:0?",
                       "-vf", f"scale={w}:{h},setsar=1", "-c:v", "libx264", "-preset", preset(), "-crf", "20", "-threads", "2",
                       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp_out]
            else:
                cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-map", "0:v:0", "-map", "0:a:0?",
                       "-c", "copy"] + (["-bsf:a", "aac_adtstoasc"] if ts else []) + ["-movflags", "+faststart", tmp_out]
        r = _run(cmd, timeout=6 * 3600, low=False)
        if r.returncode or not os.path.exists(tmp_out):
            with contextlib.suppress(OSError):
                os.remove(tmp_out)
            return False
        os.replace(tmp_out, out)
        return True
    finally:
        with contextlib.suppress(OSError):
            os.remove(lst)


def rec_bytes(rec_dir):
    tot = 0
    for f in os.listdir(rec_dir) if os.path.isdir(rec_dir) else []:
        if f.startswith(("part_", "init_")):
            with contextlib.suppress(OSError):
                tot += os.path.getsize(os.path.join(rec_dir, f))
    return tot


def prune_parts(rec_dir, keep_from, keep=()):
    """(GTA rolling buffer) closed parts that end before rec second keep_from and hold none of the keep spans [[a, b]] -> deleted
    (their index lines stay: the clock keeps its times). -> freed bytes"""
    pj = _rj(os.path.join(rec_dir, "parts.json"), {}) or {}
    freed = 0
    for e in pj.get("parts") or []:
        t0, t1 = float(e.get("t0") or 0), float(e.get("t0") or 0) + float(e.get("dur") or 0)
        if t1 >= keep_from or any(a < t1 and b > t0 for a, b in keep) or e.get("gone"):
            continue
        for f in (e.get("file"), e.get("init")):
            if f:
                p = os.path.join(rec_dir, f)
                with contextlib.suppress(OSError):
                    freed += os.path.getsize(p)
                    os.remove(p)
        e["gone"] = True
    return freed, pj


# ------------------------------------------------------------------------------------------------ loudness
def part_db(path, sr=8000, hop=0.1):
    """the file's audio as RMS dB frames (8 kHz mono, hop s) -> numpy array (empty when the file has no sound)"""
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    kw = {"stdout": subprocess.PIPE, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = _flags(True)
    try:
        p = subprocess.Popen(cmd, **kw)
    except OSError:
        return np.zeros(0)
    hn = int(sr * hop)
    data = p.stdout.read()
    p.wait()
    n = len(data) // 2 // hn * hn
    if not n:
        return np.zeros(0)
    x = np.frombuffer(data[:n * 2], "<i2").astype(np.float32) / 32768.0
    return 10 * np.log10(np.mean(x.reshape(-1, hn) ** 2, axis=1) + 1e-10)


def loud_spikes(db, hop=0.1, thr=5.0, k=5):
    """[(t_peak s from the array's start, over dB, loud-run seconds)]: the 0.5-s RMS >= the array's median + thr (the median floored
    as streamclips.spikes does: never below -60 dB / median - 12 on digital silence)"""
    import numpy as np
    if len(db) < k * 2:
        return []
    pw = 10 ** (db / 10)
    r5 = 10 * np.log10(np.convolve(pw, np.ones(k) / k, "same") + 1e-10)
    med = max(float(np.median(db)), -60.0)
    over = r5 - med
    out, i, n = [], 0, len(db)
    while i < n:
        if over[i] >= thr:
            j = i
            while j + 1 < n and (over[j + 1] >= thr or (j + 2 < n and over[j + 2] >= thr)):
                j += 1
            pk = i + int(np.argmax(over[i:j + 1]))
            run = (j - i + 1) * hop
            out.append((round(pk * hop, 2), round(float(over[pk]), 1), round(run, 2)))
            i = j + 1
        else:
            i += 1
    return out
