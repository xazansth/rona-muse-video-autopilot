# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""A voice-over checked once when it ARRIVES, and every render part's voice slice checked before and after the render
(2026-11-16, bug mwj48xrg: a member's WAV voice-over said 96000 bytes a second in its header for a 48000 sound - decoding it from its
start was right, but ffmpeg's input seek trusted the header, so each render part's voice came from twice its time: the later parts
got an empty slice and failed in HyperFrames, the middle ones rendered with the wrong words and the final QC passed them).

  make_clean(path)   every arrival calls it (the page's upload, the desks' own recordings, a podcast upload, a new take, the
                     console's `python -m studio.transcribe` for a file in the video's project folder - a file anywhere else on the PC
                     is never changed -, a Viet Documentary's narration): a WAV whose header is not its sound (problem()) becomes a
                     clean WAV of the very same samples - checked, both decode to the same md5 - and the original is kept next to it as
                     <name>.orig.wav (orig=: another name, where a <name>.* glob would pick the original up) until tools/free_space.py
                     clears it from a finished video. A clean WAV, an MP3, an M4A, a video, a kept original (kept_original()): never
                     touched. The Script Reaper's and Autopilot's own voice-over uploads are decoded from their start into a new MP3
                     (a header of ffmpeg's own): nothing to make clean there.
  part_problems()    studio/slice.py right after it cuts the parts (BEFORE HyperFrames), the parts cut earlier before they render
                     again (render_parts --only, Cloud render's reused parts, the page pipeline's render and its join) and the final
                     QC (render_parts.join_and_qc): a part whose voice slice is empty, far shorter than the part, or another moment of
                     the voice-over (its loudness every 40 ms against the voice-over's own from the part's start) -> one plain sentence
                     a part. render_parts.voice_bad also checks the voice a part's RENDER played (played(): its page's copy, kept by
                     keep_played when the page is built again with another one) - a resumed assembly line renders such parts again.

  python -m studio.voicecheck <audio> ... [--fix]     what is wrong with these files' headers (--fix: make them clean)"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, struct, subprocess, sys, time

CODECS = {(1, 8): "pcm_u8", (1, 16): "pcm_s16le", (1, 24): "pcm_s24le", (1, 32): "pcm_s32le",   # (format, bits) -> ffmpeg's codec;
          (3, 32): "pcm_f32le", (3, 64): "pcm_f64le"}                                        # other codecs in a WAV: not checked
HOP, ERATE = 320, 8000                     # the loudness envelope: every 40 ms of the sound decoded at 8 kHz mono
MIN_MATCH, MIN_CONTENT = 0.6, 4.0          # a part of 4 s or more must follow the voice-over's loudness (correlation, measured
#                                            2026-11-16 on a real 215 s voice-over and its 4 real render parts: its own piece 0.98-1.00,
#                                            0.2 s off 0.66-0.73, 0.5 s off 0.24-0.30, 1-3 s off -0.18 to 0.00, a 10 s piece from twice
#                                            its time -0.15 to 0.34 - a 4-6 s one can follow by chance, up to 0.78: not caught then,
#                                            and a right piece is never refused)


class VoiceSliceError(RuntimeError):
    """a render part's voice slice is not its piece of the voice-over: nothing is rendered (studio/slice.py)"""


_ORIG = re.compile(r"^(?:original_(podcast)|(.+)\.orig)(?:-\d+)?(\.[^.]+)?$", re.I)   # make_clean's names for a kept original


def kept_original(path):
    """a file make_clean kept as the original of a voice-over it made clean: <name>.orig<ext> (<name>.orig-2<ext> ... next to an
    earlier one) or a podcast's original_podcast<ext> - never made clean itself (2026-11-17 review: `--fix` over a folder's *.wav
    rewrote voice.orig.wav and moved the real original to voice.orig.orig.wav), never a voice-over"""
    return bool(_ORIG.match(os.path.basename(str(path))))


def clean_sibling(path):
    """the clean voice-over a kept original belongs to (voice.orig-2.wav -> voice.wav, original_podcast.wav -> podcast.wav) -> its
    path next to it, or None (not a kept original's name)"""
    m = _ORIG.match(os.path.basename(str(path)))
    return os.path.join(os.path.dirname(str(path)), (m.group(1) or m.group(2)) + (m.group(3) or "")) if m else None


def is_wav(path):
    """a RIFF / RF64 / BW64 WAVE file - by its first bytes, whatever its name says"""
    try:
        with open(path, "rb") as f:
            b = f.read(12)
    except OSError:
        return False
    return len(b) == 12 and b[:4] in (b"RIFF", b"RF64", b"BW64") and b[8:12] == b"WAVE"


def header(path):
    """a WAVE file's header as written in it (nothing decoded): {kind, format, channels, rate, byte_rate, block_align, bits,
    data_at, data_size, file_size} - None for anything else (an MP3, a video, a big-endian RIFX, a WAV with no fmt / data chunk)"""
    if not is_wav(path):
        return None
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            kind = f.read(4).decode("ascii")
            h, pos, ds64 = {"kind": kind, "file_size": size}, 12, None
            for _ in range(64):                            # (fmt, LIST, bext, JUNK ... before the data)
                f.seek(pos)
                c = f.read(8)
                if len(c) < 8:
                    break
                cid, csz = c[:4], struct.unpack("<I", c[4:])[0]
                if cid == b"ds64":                         # RF64 / BW64: the real sizes
                    b = f.read(min(csz, 28))
                    ds64 = struct.unpack_from("<QQ", b) if len(b) >= 16 else None
                elif cid == b"fmt " and "format" not in h:
                    b = f.read(min(csz, 40))
                    if len(b) < 16:
                        return None
                    fmt, ch, rate, br, ba, bits = struct.unpack_from("<HHIIHH", b)
                    if fmt == 0xFFFE and len(b) >= 26:     # WAVE_FORMAT_EXTENSIBLE: its sub-format GUID starts with the format
                        fmt = struct.unpack_from("<H", b, 24)[0]
                    h.update(format=fmt, channels=ch, rate=rate, byte_rate=br, block_align=ba, bits=bits)
                elif cid == b"data":
                    h.update(data_at=pos + 8, data_size=ds64[1] if (ds64 and csz == 0xFFFFFFFF) else csz)
                    if "format" in h or csz in (0, 0xFFFFFFFF) or pos + 8 + csz > size:
                        break                              # (a fmt after the data is read only when the data has a real end)
                pos += 8 + csz + (csz & 1)
    except (OSError, struct.error, UnicodeDecodeError):
        return None
    return h if "format" in h and "data_at" in h else None


def problem(path):
    """why this file's WAV header is not its sound (one plain phrase), or None: fine, not a WAV, or a codec this does not check.
    The checks are the ones the decoders disagree on: the byte rate and the block size (an older ffmpeg's input seek takes both from
    the header), a data size that is missing, endless or longer than the file (soundfile read 0 s of one, ffmpeg the whole file)"""
    h = header(path)
    if not h or (h["format"], h["bits"]) not in CODECS or not (0 < h["channels"] <= 64 and 0 < h["rate"] <= 768000):
        return None
    frame = h["channels"] * h["bits"] // 8
    real = h["rate"] * frame
    if h["byte_rate"] != real:
        return f"its header says {h['byte_rate']} bytes a second, its sound is {real} ({h['rate']} Hz x {frame} bytes)"
    if h["block_align"] != frame:
        return f"its header says {h['block_align']} bytes a sample, its sound has {frame} ({h['channels']} channel(s) of {h['bits']} bits)"
    if h["kind"] == "RIFF":                                # (RF64 / BW64 keep their sizes in ds64)
        left = h["file_size"] - h["data_at"]
        if h["data_size"] in (0, 0xFFFFFFFF) and left >= frame:
            return "its header gives no length for its sound (a recording whose header was never finished)"
        if h["data_size"] > left + 1:
            return f"its header says {h['data_size'] / real:.1f} s of sound, the file holds {left / real:.1f} s"
    return None


def _ff(args):
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", *args], capture_output=True, text=True, errors="replace",
                          stdin=subprocess.DEVNULL)


def _md5(path, codec):
    """the md5 of a file's decoded samples, in their own format"""
    r = _ff(["-i", path, "-map", "0:a:0", "-c:a", codec, "-f", "md5", "-"])
    m = re.search(r"MD5=([0-9a-f]{32})", r.stdout or "")
    return m.group(1) if m and not r.returncode else None


def _move(a, b, tries=6):
    """os.replace, tried again a few times (Windows: an antivirus reads a file that just arrived)"""
    for i in range(tries):
        try:
            os.replace(a, b)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.2 * (i + 1))


def make_clean(path, say=print, orig=None, after="its render parts are still cut right (by decoding)"):
    """a voice-over that just ARRIVED: when its WAV header is not its sound (problem()), the file at `path` becomes a clean WAV of
    the very same samples (ffmpeg writes the header again; both files decode to the same md5, and the new header is checked) and the
    original is kept next to it as <name>.orig<ext> - or as `orig` (a file name in the same folder: app/podcast.py, whose podcast.*
    globs must never pick the original). Anything else - a kept original itself (kept_original) too - is never touched. Never raises:
    an upload never fails on this. `after` = what the caller's own use of the file does when it could not be made clean (the line
    says it: studio/slice.py cuts a WAV by decoding anyway and checks every part's slice; a desk, a podcast, a Viet Documentary pass
    their own) -> path"""
    if kept_original(path):                                # (2026-11-17 review: never its own original - `--fix` over *.wav)
        return path
    try:
        why = problem(path)
    except Exception:                                      # noqa: BLE001
        why = None
    if not why:
        return path
    h = header(path)
    codec, name = CODECS[(h["format"], h["bits"])], os.path.basename(path)
    d, (stem, ext) = os.path.dirname(os.path.abspath(path)), os.path.splitext(name)
    ostem, oext = os.path.splitext(os.path.basename(orig)) if orig else (f"{stem}.orig", ext)
    tmp, orig = os.path.join(d, f".{stem}.clean{os.getpid()}.wav"), os.path.join(d, ostem + oext)
    k = 2
    while os.path.exists(orig):                            # (an earlier original is never written over)
        orig, k = os.path.join(d, f"{ostem}-{k}{oext}"), k + 1
    try:
        r = _ff(["-y", "-i", path, "-map", "0:a:0", "-c:a", codec, "-f", "wav", tmp])
        if r.returncode or not os.path.isfile(tmp):
            raise RuntimeError(f"ffmpeg could not read it: {(r.stderr or '').strip()[-160:]}")
        if problem(tmp) or not is_wav(tmp):
            raise RuntimeError(f"its new header is not right either ({problem(tmp)})")
        a = _md5(path, codec)
        if not a or a != _md5(tmp, codec):
            raise RuntimeError("its samples came out different")
        _move(path, orig)
        try:
            _move(tmp, path)
        except OSError:
            _move(orig, path)                              # (never left without its voice-over)
            raise
    except Exception as e:                                 # noqa: BLE001 - the file stays as it came
        try:
            os.remove(tmp)
        except OSError:
            pass
        say(f"[voice] {name}: {why} - not made clean ({str(e)[:200]}); {after}")
        return path
    say(f"[voice] {name}: {why} - made a clean copy of the very same sound (every sample checked); the original is kept as "
        f"{os.path.basename(orig)}")
    return path


# ------------------------------------------------------------------ the render parts' voice slices
_ENV = {}                                  # (path, size, mtime) -> the envelope of a voice-over (decoded once per process)


def _envelope(path):
    """(the loudness of a file's sound every 40 ms in dB - floor -50: room tone an MP3 thins out reads the same -, its length in s),
    decoded from its start (ffmpeg, 8 kHz mono)"""
    import numpy as np
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "1", "-ar", str(ERATE), "-f", "s16le", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)   # (the sound slice.py cuts:
    #                                                                                                    ffmpeg's own pick of a stream)
    out, buf, n, step = [], b"", 0, 2 * HOP
    try:
        while True:
            b = p.stdout.read(1 << 20)
            if not b:
                break
            n += len(b)
            buf += b
            k = len(buf) // step
            if k:
                x = np.frombuffer(buf[:k * step], "<i2").astype(np.float32).reshape(k, HOP)
                out.append(np.sqrt((x * x).mean(axis=1)))
                buf = buf[k * step:]
    finally:
        p.stdout.close()
        p.wait()
    e = np.concatenate(out) if out else np.zeros(0, np.float32)
    return 20 * np.log10(np.maximum(e / 32768.0, 10 ** (-50 / 20))), n / 2 / ERATE


def _voice(path):
    try:
        key = (os.path.abspath(path), os.path.getsize(path), os.path.getmtime(path))
    except OSError:
        return None, 0.0
    if key not in _ENV:
        _ENV.clear()
        _ENV[key] = _envelope(path)
    return _ENV[key]


def voice_seconds(path):
    """a voice-over's length as ffmpeg decodes it from its start (s)"""
    return _voice(path)[1]


def _follows(a, ref, at, lags=3, edge=3):
    """how well loudness `a` follows `ref` from hop `at` (the best of +-3 hops: a codec's delay; the slice's first and last 120 ms
    left out: a codec's priming and padding, the cut's last partial frame) - correlation, 1.0 = the same; None: nothing to compare
    (the voice-over ends before `at`, or could not be read - the length check says that, never "another moment")"""
    import numpy as np
    if len(a) > 2 * edge + 10:
        a, at = a[edge:len(a) - edge], at + edge
    best = None
    for lag in range(-lags, lags + 1):
        j = at + lag
        if j < 0:
            continue
        m = min(len(a), len(ref) - j)
        if m < 10:
            continue
        x, y = a[:m], ref[j:j + m]
        wx, wy = (float(np.percentile(v, 95) - np.percentile(v, 5)) for v in (x, y))
        if wx < 6.0 and wy < 6.0:                          # both steady (silence, room tone, a held note): the same level is all
            #                                                one can tell (a real voice-over's loudness spans ~40 dB)
            return 1.0 if abs(float(np.median(x)) - float(np.median(y))) < 10 else 0.0
        c = float(np.corrcoef(x, y)[0, 1]) if float(x.std()) > 1e-6 and float(y.std()) > 1e-6 else -1.0   # (one flat, one not: not it)
        best = c if best is None else max(best, c)
    return best


def part_problems(voice, rows):
    """rows = [(part number, t0, t1, its voice slice)]: the parts whose slice is not the voice-over's piece from t0 to t1 -> one plain
    sentence each (none: all right). Empty, shorter than the part by more than 2 s / a quarter of it, or - a part of 4 s or more -
    loudness that does not follow the voice-over's own from t0 (another moment of it: the member's parts 2-7)"""
    ref, _total = _voice(voice)
    out = []
    for k, t0, t1, f in rows:
        need, at = t1 - t0, f"part {k} ({t0:.1f}-{t1:.1f} s)"
        if not f or not os.path.isfile(f):
            out.append(f"{at} has no voice slice")
            continue
        env, got = _envelope(f)
        if got < 0.05:
            out.append(f"{at} gets no voice at all")
        elif got < need - max(2.0, need / 4):
            out.append(f"{at} gets {got:.1f} s of voice for {need:.1f} s")
        elif ref is not None and need >= MIN_CONTENT:
            m = _follows(env, ref, int(round(t0 * ERATE / HOP)))
            if m is not None and m < MIN_MATCH:
                out.append(f"{at} holds another moment of the voice-over, not its own")
    return out


def refusal(bad, voice, words_end, done, then=""):
    """one plain message for part_problems()' sentences: which parts, why, `done` (what this step did not do) and what to do - the
    whole voice-over when its file is shorter than its words (words.json), else `then`"""
    ks = [m.group(1) for m in (re.match(r"part (\d+)", b) for b in bad) if m]
    s = (f"the voice-over does not fit render part{'s' if len(ks) > 1 else ''} {', '.join(ks)} ({done}): " + "; ".join(bad[:3])
         + ("; ..." if len(bad) > 3 else "") + ".")
    have = voice_seconds(voice)
    if have and have < words_end - 1:
        return s + (f" The voice-over file ({os.path.basename(voice)}) is only {have:.1f} s long, its words go to {words_end:.1f} s: "
                    "give the whole voice-over, or transcribe this one again.")
    return s + (" " + then if then else "")


def in_folder(path, folder):
    """`path` is inside `folder` (any depth below it)"""
    a, b = (os.path.normcase(os.path.abspath(str(x))) for x in (path, folder))
    return a.startswith(b.rstrip("\\/") + os.sep)


def same_file(a, b):
    """two files hold the same bytes"""
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as fa, open(b, "rb") as fb:
            while True:
                x, y = fa.read(1 << 20), fb.read(1 << 20)
                if x != y:
                    return False
                if not x:
                    return True
    except OSError:
        return False


# ------------------------------------------------------------------ the voice a part's RENDER played (2026-11-17 review)
# A render part's page holds its own copy of the voice slice (hf_build: hf/audio/voice.<ext>) and its render plays that copy. The
# slice can be cut again after the render (a resumed assembly line keeps its rendered parts, a Fast export or Cloud build cuts every
# part again, studio.slice by hand): a render made before the fix from a slice cut by a seek its header steered then holds another
# moment of the voice-over while the slices on disk are right - the checks compare the voice the render PLAYED, never only the slice.
PLAYED = "part.played"                     # out/part.played<ext> + out/part.played.json: kept when the page gets another voice


def _page_voice(part):
    d = os.path.join(part, "hf", "audio")
    try:
        return next((os.path.join(d, f) for f in sorted(os.listdir(d)) if f.startswith("voice.") and os.path.isfile(os.path.join(d, f))),
                    None)
    except OSError:
        return None


def keep_played(part, new):
    """studio/hf_build.py, right before it copies a part's voice slice `new` into the part's page: when the part has a render
    (out/part.mp4) made from the page's CURRENT copy (the render is newer than it) and `new` is another sound (not byte for byte the
    same), that copy is the voice the render played - kept as out/part.played<ext> with the render's size + time
    (out/part.played.json), so played() still finds it once the page holds the new slice. Never raises: a build never fails on it"""
    try:
        old, mp4 = _page_voice(part), os.path.join(part, "out", "part.mp4")
        if not old or not os.path.isfile(mp4) or os.path.getmtime(mp4) < os.path.getmtime(old) or same_file(old, new):
            return None                                    # (no render, a page built again after its render: its record stays)
        dst = os.path.join(part, "out", PLAYED + os.path.splitext(old)[1])
        shutil.copyfile(old, dst + ".tmp")
        os.replace(dst + ".tmp", dst)
        st = os.stat(mp4)
        with open(os.path.join(part, "out", PLAYED + ".json"), "w", encoding="utf-8") as f:
            json.dump({"render": [st.st_size, st.st_mtime_ns], "voice": os.path.basename(dst)}, f)
        return dst
    except Exception:                                      # noqa: BLE001
        return None


def played(part):
    """the voice the render of a part (its folder: projects/<slug>_pK) played: its kept copy (keep_played) while its record still
    names that very render (size + time of out/part.mp4: a new render makes it void), else the page's own copy (hf/audio/voice.*:
    the build the render came from) -> path, or None (no page)"""
    out = os.path.join(part, "out")
    try:
        with open(os.path.join(out, PLAYED + ".json"), encoding="utf-8") as f:
            rec = json.load(f)
        st = os.stat(os.path.join(out, "part.mp4"))
        v = os.path.join(out, os.path.basename(str(rec["voice"])))
        if list(rec["render"]) == [st.st_size, st.st_mtime_ns] and os.path.isfile(v):
            return v
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return _page_voice(part)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-17 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = [x for x in sys.argv[1:] if x != "--fix"]
    if not a:
        sys.exit(__doc__)
    for p in a:
        if kept_original(p):                               # (2026-11-17 review: a shell glob of *.wav reaches the kept originals)
            print(f"{p}: {problem(p) or 'a clean header (or not a WAV)'} - the original of a voice-over made clean: left as it is")
            continue
        if "--fix" in sys.argv:
            make_clean(p)
        print(f"{p}: {problem(p) or 'a clean header (or not a WAV)'}")
