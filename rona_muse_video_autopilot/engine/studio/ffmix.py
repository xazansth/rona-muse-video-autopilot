# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The safe ffmpeg audio mix - shared by the sound pass (studio/sounddesign.py) and every engine that adds many sounds up in ONE
ffmpeg command: shorts.mix_audio (Shorts, Facecam, Head Cast, the Clipper styles, podcast + stream clips), the 3D sound
(threed._sound: the 3D shorts AND the 3D documentaries of studio.doc3d - its length from a silent source, no apad), the long-form
stickman mix, and the HyperFrames pages (hf_premix, below).

WHY (2026-10-25/26, ffmpeg 9.0.2): since ffmpeg 7 every "-i" input runs in its own thread, and a mix of many inputs is no longer
the same mix every run:
- one -i per sound (+ amix / adelay) could hang FOREVER near the end (100 % CPU, output time stuck ~2 s before the end: the sound
  pass's own command froze in 4 runs of 4 on one PC);
- inputs read with -ss / -t (a part of a clip: Shorts / commentary / text shorts) made the output STOP at the end of the first
  clip in 2-17 runs of 20 - exit code 0, no error: an 18-s mix came out 4.75 s long (a short's last seconds silent); a -t input
  that ends also cut the last 0.045-0.14 s off a short's mix now and then;
- HyperFrames' own mixer (amix with normalize, one -i per clip) came out at other levels than the clips add up to (rms off by
  0.008-0.024 against the exact sum, AAC noise is 0.002-0.003), on some pages only in some runs.
ffmpeg 5 / 6 never showed any of it.

THE SAFE WAY (the sound pass's, now here for everyone):
- the filter graph goes to a FILE: ffmpeg 7+ "-/filter_complex <file>", ffmpeg 5 / 6 "-filter_complex_script <file>" (the other
  spelling is tried when ffmpeg refuses one) - the command line stays short (Windows refuses one over 32,767 characters);
- every SOUND (a short effect file) is opened INSIDE the graph (amovie=<file>,asetpts=PTS-STARTPTS = the timestamps an -i input
  gets) instead of one -i per sound; the voice and music beds stay normal inputs;
- a clip read with -ss / -t is decoded FIRST by its own one-input ffmpeg (the same options, a float wav: the same samples) and
  opened inside the graph like a sound (extract_seeked);
- asetpts=N/SR/TB after each sound's adelay: fed by a graph source, adelay leaves its lead-in silence without timestamps and a
  later atrim dropped it (every sound came out early);
- many sounds into one amix (normalize=0; the sound pass: always, an engine from GROUP_MIN sounds) are added up in sub-mixes of
  ~sqrt(N) sounds in a row that never sound at the same time (mix_groups), each delayed as a whole in SAMPLES (adelay_samples =
  adelay's own float math): one mix of all N pads every sound with silence from 0 s and libavfilter scans every filter for each
  padding frame (a 31-min video with 527 sounds: 20 min -> 6 min). A pure sound bus (the sound pass's effects bus) gives the
  one-mix sum sample for sample; a bus that also holds the voice / music differs by float rounding only (under -120 dB). Under
  GROUP_MIN the graph-file mix IS the one command's, sample for sample;
- a WATCHDOG: ffmpeg writes its progress to a file; a mix whose output time has not moved for STALL_S (2 min; + OPEN_S per sound
  before its first output, while ffmpeg opens them) is stopped and run once more the other way (graph file <-> one command). No
  time limit: a slow PC's long mix runs as long as its output moves; the wait counts polls, not the clock (a laptop that sleeps
  mid-mix never looks stuck). A mix that fails both ways raises MixError with a clear message.
ffmpeg 5 / 6 keep the old one command (one -i per sound, the graph inline) whenever it fits on one command line: the same sound as
before, sample for sample. WAY = "one" / "graph" forces a way (the selftests' yardsticks; no other way is tried then).

HYPERFRAMES PAGES (hf_premix): HyperFrames mixes every <audio> clip of a page itself (one -i per clip, amix with normalize - its
own code in node_modules, not ours to patch). hf_premix(hf) runs right before every render: a page with 2+ audible clips gets them
mixed here into ONE track (hf/rona_premix.wav, the safe way: the plain sum of every clip at its time and volume, which is what
HyperFrames means to make), the original clips stay in the page with data-hidden + muted (its compile step skips data-hidden, its
browser probe - which runs on pages with scripted media / volume, sub-compositions, clips without a duration - skips muted; the
Premiere export still reads them, layer by layer) and one <audio data-rona-premix> plays the premix - so HyperFrames only ever opens
one input (checked on a real render: "audioCount 1", its sound = the premix within AAC noise). The mix ends in a BOUNDED pad
(pad_to: an open-ended apad cut by atrim froze ffmpeg 9 on a Clipper page, both ways). HyperFrames decodes every track to 16-bit:
where the clips add up over full scale only those peaks are held under it (limit_peaks), every other sample stays as it was -
a page is often one ~1-min part of a long video, so a gain on the whole page would make it quieter than the parts next to it.
The premix is mixed in float and KEPT as 16-bit (ffmpeg's own conversion, so HyperFrames reads the very samples it would have made
of a float file): ~11.5 MB per minute of page instead of 23 - every page keeps its premix (re-renders reuse it).

Check: python tools/ffmix_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, math, os, re, subprocess, tempfile

RATE = 48000             # every engine mixes at 48 kHz
CMD_MAX = 30000          # Windows refuses a command line over 32,767 characters (WinError 206)
STALL_S = 120            # a mix whose output has not moved for 2 min is stuck: stopped, then tried the other way
OPEN_S = 1.0             # + this per sound before its first output: ffmpeg opens every sound first (~0.1 s a sound measured)
POLL_S = 2
GROUP_MIN = 48           # an engine's amix of this many sounds or more is added up in sub-mixes (the sound pass: always); under it
                         # the graph-file mix is the one command's, sample for sample (a sub-mix next to the voice rounds differently)
LONG_S = 30.0            # hf_premix: a clip this long or longer (voice, music, a podcast's base track) stays a normal -i input
WAY = None               # None = picked per mix (run); "one" / "graph" = forced, no other way tried (the selftests' yardsticks)
INPUT_OPTS = {"-ss", "-t", "-to", "-sseof", "-itsoffset", "-stream_loop", "-f", "-ar", "-ac", "-c:a", "-acodec", "-codec:a", "-c",
              "-loop", "-framerate", "-r", "-guess_layout_max", "-channel_layout", "-ch_layout"}
GRAPH_OPTS = ("-filter_complex", "-/filter_complex", "-filter_complex_script")


class MixError(RuntimeError):
    """the mix failed both ways (or the only way): .err = ffmpeg's last error text, .stuck = it stopped moving, .rc"""

    def __init__(self, err, stuck=False, rc=1, stall_s=None):
        self.err, self.stuck, self.rc = err or "", bool(stuck), rc
        super().__init__(f"ffmpeg got stuck (its output did not move for {stall_s or STALL_S} s)" if stuck else (err or "")[-600:])


class MixFailed(subprocess.CalledProcessError):
    """a MixError raised as the CalledProcessError an engine raised before (a caller that catches that keeps working) - but its
    message says WHY in plain words: a traceback / str(e) never shows .stderr ("Command 'ffmpeg mix' returned non-zero exit
    status 1", or "died with <Signals.SIGKILL: 9>" for a stuck mix on a Mac, said nothing)"""

    def __str__(self):
        return self.plain


def failed(e, what="ffmpeg mix", tag=""):
    """MixError -> MixFailed for the engines that raise CalledProcessError (shorts.mix_audio, hookdoc master)"""
    last = next((ln.strip() for ln in reversed(e.err.strip().splitlines()) if ln.strip()), "")
    x = MixFailed(1 if e.stuck else (e.rc or 1), what, stderr=str(e) if e.stuck else e.err[-1500:])
    x.plain = (f"{tag} {what} failed: " if tag else f"{what} failed: ") + (
        f"{e} - stopped (it was run again and got stuck again)" if e.stuck else f"exit status {e.rc}" + (f": {last[-300:]}" if last else ""))
    return x


class GraphError(ValueError):
    """the command does not have the shape the graph-file way can rebuild (a programming error in an engine's mix)"""


# ------------------------------------------------------------------ small parts (also used by the sound pass under its old names)
_MAJOR = {}


def ff_major(exe="ffmpeg"):
    """ffmpeg's major version (0 = a git build "N-..." = recent, or no ffmpeg found); asked once per PATH"""
    key = (exe, os.environ.get("PATH", ""))
    if key not in _MAJOR:
        try:
            m = re.search(r"version n?(\d+)\.", subprocess.run([exe, "-version"], capture_output=True, text=True, errors="replace").stdout)
            _MAJOR[key] = int(m.group(1)) if m else 0
        except (OSError, ValueError):
            _MAJOR[key] = 0
    return _MAJOR[key]


def graph_first(major=None):
    """ffmpeg 7+ (and git builds, version 0): every mix reads its graph from a file with every sound opened inside it"""
    m = ff_major() if major is None else major
    return m == 0 or m >= 7


def old_spelling(major=None):
    """True = ffmpeg 5 / 6's -filter_complex_script (ffmpeg 8+ dropped it), False = -/filter_complex (ffmpeg 7+)"""
    m = ff_major() if major is None else major
    return 0 < m < 7


def graph_opt(path, old=None):
    return ["-filter_complex_script", path] if (old_spelling() if old is None else old) else ["-/filter_complex", path]


def ff_file(path):
    """a file path as a filter option value INSIDE a filter graph (amovie=filename=...): ffmpeg unescapes it twice - once for the
    graph (\\ ' [ ] , ; are special) and once for the option (':' separates options; quoted = literal). Any path works: drive
    letters, spaces, apostrophes, commas, brackets, accents (the graph file is UTF-8)."""
    v = os.path.abspath(path)
    if os.sep == "\\":
        v = v.replace("\\", "/")                                   # Windows takes C:/... too (easier to read in the graph file)
    v = "'" + v.replace("'", "'\\''") + "'"                        # level 1, the option: '...' with a ' inside written '\''
    return re.sub(r"([\\'\[\],;])", r"\\\1", v)                     # level 2, the graph: every special character escaped


def adelay_samples(ms, rate=RATE):
    """the samples ffmpeg's adelay makes of "<ms>": float32 math (ms * rate / 1000, truncated) - so a sound delayed in two steps
    (sub-mix start + its offset, in samples: "<n>S") lands on exactly the same sample (checked on ffmpeg 6.1 and 9.0)"""
    import numpy as np
    f = np.float32
    return int(f(f(ms) * f(rate)) / f(1000))


def pad_to(total, rate=RATE):
    """a BOUNDED apad for the end of a mix that is cut to `total` s right after (apad,atrim=0:total): an open-ended apad there
    froze ffmpeg 9.0.2 after it had written the whole mix (a Clipper page: 9 sounds first, the voice of exactly the page's length
    LAST in the amix - 3 runs of 3, both ways; ffmpeg 6.1 exits). Padded to one sample past atrim's end: the same samples."""
    return f"apad=whole_len={int(math.ceil(total * rate)) + 1}"


def _probe_len(path):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                    capture_output=True, text=True, errors="replace").stdout.strip() or 0)
    except (OSError, ValueError):
        return 0.0


def sound_len(path):
    """a sound file's length in seconds (no cache written)"""
    try:
        import soundfile as sf
        return float(sf.info(path).duration)
    except Exception:                                              # noqa: BLE001 - a format soundfile does not read: ffprobe
        return _probe_len(path)


def mix_groups(spans, size, margin=0.25, length=None):
    """the sounds (in amix order) in runs of about `size` that never sound at the same time as any sound of another run: a run ends
    only where everything so far has stopped (+ margin) before every later sound starts - so adding up the runs gives exactly the
    one-mix sum, sample for sample (a run grows up to 4 x size when the sounds keep overlapping; past that, float rounding only).
    spans: (start s, skip s, trimmed length s | None, file) -> [[1-based indexes], ...]"""
    length = length or sound_len
    n = len(spans)
    ends = [a + max(0.0, min(length(p) - skip, lim if lim is not None else 1e9)) for a, skip, lim, p in spans]
    first = [math.inf] * (n + 1)                                   # first[i] = the earliest start of the sounds i.. (starts are not sorted:
    for i in range(n - 1, -1, -1):                                 # cues are sorted by their moment, peak alignment moves the starts)
        first[i] = min(spans[i][0], first[i + 1])
    groups, cur, end = [], [], -math.inf
    for i in range(n):
        cur.append(i + 1); end = max(end, ends[i])
        if (len(cur) >= size and end + margin <= first[i + 1]) or len(cur) >= 4 * size:
            groups.append(cur); cur, end = [], -math.inf
    return groups + ([cur] if cur else [])


def out_time(progress_file):
    """the last output time (microseconds) ffmpeg wrote to its -progress file, or None (nothing out yet)"""
    try:
        with open(progress_file, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4096))
            m = re.findall(rb"out_time_us=(\d+)", f.read())
        return int(m[-1]) if m else None
    except OSError:
        return None


def more_files(n):
    """macOS starts programs with 256 open files at most: a mix opens every sound at once (a 30-min video: 500+). Raise this
    process's soft limit (ffmpeg inherits it) - never above the hard limit; Windows (8,192) has no such limit to raise."""
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = int(n) + 256
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want if hard == resource.RLIM_INFINITY else min(want, hard), hard))
    except (ImportError, ValueError, OSError):
        pass


# ------------------------------------------------------------------ the watchdog
def run_watched(args, n=0, watch=True, stall_s=None, open_s=None, poll_s=None):
    """run one ffmpeg mix and watch it -> (return code, its error text, stuck). ffmpeg writes its progress to a file every half
    second; a mix whose output time has not moved for stall_s (STALL_S) is stuck (ffmpeg 7+ can hang near the end of a mix and
    never exit) -> stopped. No fixed time limit: a slow PC's long mix runs as long as its output moves. The wait counts polls, not
    the clock, so a laptop that sleeps in the middle of a mix never looks stuck. Before its first output ffmpeg opens every sound
    (n sounds; a 31-min video's 550 took ~55 s here): that wait gets open_s (OPEN_S) more per sound."""
    stall_s = STALL_S if stall_s is None else stall_s
    open_s = OPEN_S if open_s is None else open_s
    poll_s = POLL_S if poll_s is None else poll_s
    fd, pf = tempfile.mkstemp(prefix="rona_mix_", suffix=".progress"); os.close(fd)
    fd, ef = tempfile.mkstemp(prefix="rona_mix_", suffix=".err"); os.close(fd)
    stuck = False
    try:
        with open(ef, "wb") as err:                                # a file, not a pipe: a full pipe would stall ffmpeg itself
            p = subprocess.Popen(args[:1] + ["-nostdin", "-nostats"] + (["-progress", pf] if watch else []) + args[1:],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err)
            last, still = None, 0
            while True:
                try:
                    p.wait(timeout=poll_s)
                    break
                except subprocess.TimeoutExpired:
                    pass
                t = out_time(pf)
                last, still = (t, 0) if t != last else (last, still + 1)
                if still * poll_s >= stall_s + (open_s * n if t is None else 0):
                    stuck = True
                    p.kill()
                    p.wait()
                    break
        with open(ef, "rb") as f:
            msg = f.read().decode("utf-8", "replace")
        if p.returncode and watch and re.search(r"progress URL", msg):  # ffmpeg could not write the progress file: unwatched, as before
            return run_watched(args, n, False, stall_s, open_s, poll_s)
        return p.returncode, msg, stuck
    finally:
        for f in (pf, ef):
            try:
                os.remove(f)
            except OSError:
                pass


def run(one, graph, n=0, tag="[mix]", forced=None, cmd_max=None, runner=None, major=None, on_long=None, stall_s=None):
    """run a mix: ONE command (`one`: one -i per sound, the graph inline; None = there is none) or the GRAPH FILE (graph(old) ->
    that command; old = None: the spelling this ffmpeg takes, True / False: -filter_complex_script / -/filter_complex). The graph
    file when one command line would be too long for Windows (on_long() says so) and on ffmpeg 7+ (graph_first); one command on
    ffmpeg 5 / 6. A mix that gets stuck (run_watched) is tried once more the other way (the same way again when the other one is
    too long); a graph-file mix that fails is tried as one command when that fits (an ffmpeg without amovie); a graph-file mix
    whose option spelling ffmpeg refuses is run with the other spelling. -> ffmpeg's text of the run that worked; MixError when
    it failed (a real error of the one command stops at once, as always)."""
    runner = runner or run_watched
    cmd_max = CMD_MAX if cmd_max is None else cmd_max
    forced = forced or WAY
    fits = one is not None and len(subprocess.list2cmdline(one)) <= cmd_max
    first = forced or ("one" if fits and not graph_first(major) else "graph")
    order = [first] if forced else [first, ("one" if fits else "graph") if first == "graph" else "graph"]
    if first == "graph" and not fits and one is not None and on_long:
        on_long()
    err, stuck, rc = "", False, 1
    for k, how in enumerate(order):
        args = one if how == "one" else graph(None)
        rc, err, stuck = runner(args, n)
        if rc and not stuck and how == "graph" and re.search(r"nrecogni[sz]ed option|ption not found|nvalid argument", err[-800:]):
            args = graph("-/filter_complex" in args)               # the other spelling of the option
            rc, err, stuck = runner(args, n)
        if not rc:
            return err
        nxt = order[k + 1] if k + 1 < len(order) else None
        if not nxt or not (stuck or (how == "graph" and nxt == "one")):
            break                                                  # a real error of the one command: stop, as always
        print(f"{tag} the mix ({'one command' if how == 'one' else 'graph file'}) "
              + (f"stopped moving for {STALL_S if stall_s is None else stall_s} s (ffmpeg got stuck)" if stuck else "failed: " + err.strip()[-200:])
              + f" - mixing again ({'one command' if nxt == 'one' else 'graph file'})")
    if stuck:                                                      # the last try got stuck too: say so here (a caller may only re-raise)
        print(f"{tag} the mix ({'one command' if how == 'one' else 'graph file'}) stopped moving for "
              f"{STALL_S if stall_s is None else stall_s} s (ffmpeg got stuck)" + (" again - stopped, no more tries" if k else " - stopped"))
    raise MixError(err, stuck, rc or 1, stall_s)


# ------------------------------------------------------------------ the graph-file way of any one-command mix
_ADELAY = re.compile(r",adelay=(\d+)(\|(\d+)|:all=1)?(\[[^\]]+\])$")


def _inputs(args):
    """the -i positions of a command (input k = args[pos[k] + 1])"""
    return [i for i, a in enumerate(args[:-1]) if a == "-i"]


def _split(graph):
    return [s.strip() for s in re.split(r"(?<!\\);", graph) if s.strip()]


def input_opts(args):
    """{input k: [its input options, e.g. -ss 4.2 -t 3.1]} (the option pairs between the previous input's file and its -i)"""
    pos, out = _inputs(args), {}
    for k, p in enumerate(pos):
        j, o, lo = p, [], (pos[k - 1] + 2 if k else 1)
        while j - 2 >= lo and args[j - 2] in INPUT_OPTS:
            o = [args[j - 2], args[j - 1]] + o; j -= 2
        out[k] = o
    return out


SEEK_OPTS = {"-ss", "-t", "-to", "-sseof"}


def extract_seeked(args, tmpdir, tag="[mix]"):
    """the inputs read with -ss / -t / -to (a part of a clip), each decoded FIRST by its own one-input ffmpeg (the same input
    options, the same first audio stream, a float wav, nothing else changed) -> (the command with those inputs as plain files, their
    indexes, the temp files). Measured on ffmpeg 9.0.2 (shorts.mix_audio, a text short with 4 seeked clips + music + 5 sounds): with
    -t inputs in the mix the output STOPPED AT THE END OF THE FIRST CLIP in 2-17 runs of 20 (one command and graph file alike, exit
    code 0, no error - an 18-s mix came out 4.75 s long); with the clips decoded first: full length every run."""
    pos, io = _inputs(args), input_opts(args)
    todo = [k for k in range(len(pos)) if SEEK_OPTS & set(io[k][::2])]
    if not todo:
        return list(args), [], []
    os.makedirs(tmpdir, exist_ok=True)
    temps, swap, cut = [], {}, set()
    for k in todo:
        fd, w = tempfile.mkstemp(prefix=f"rona_clip_{k}_", suffix=".wav", dir=tmpdir); os.close(fd)   # unique: mixes may run side by side
        rc, err, stuck = run_watched(["ffmpeg", "-v", "error", "-y"] + io[k] + ["-i", args[pos[k] + 1], "-map", "0:a:0", "-c:a", "pcm_f32le", w])
        if rc:
            for t in temps + [w]:
                try:
                    os.remove(t)
                except OSError:
                    pass
            raise GraphError(f"could not read the clip {os.path.basename(args[pos[k] + 1])}: " + ("stuck" if stuck else err.strip()[-160:]))
        temps.append(w); swap[pos[k] + 1] = w
        cut |= set(range(pos[k] - len(io[k]), pos[k]))
    return [swap.get(i, a) for i, a in enumerate(args) if i not in cut], todo, temps


def to_graph(args, sounds, gpath, spans=None, group_min=None, old=None, parts=None, gp="g"):
    """the graph-file way of the one command `args` (ffmpeg ... -i ... -filter_complex <graph> | -/filter_complex <file> ...):
    the inputs in `sounds` (indexes in -i order; no input options, each used once, at the start of one statement) are opened
    INSIDE the graph (amovie=<file>,asetpts=PTS-STARTPTS + the same chain), every adelay on a sound gets asetpts=N/SR/TB after it,
    and when `spans` ({delayed label: (start s, skip s, trimmed length s | None, file)}) covers group_min+ of the sounds feeding
    one amix (normalize=0) they are added up in sub-mixes that never sound at the same time, delayed in samples (mix_groups,
    adelay_samples). The graph goes to gpath; the other inputs keep their order (renumbered), outputs and maps unchanged.
    parts = the graph's statements when the caller has them. -> the new command (GraphError when the shape is unexpected)"""
    pos = _inputs(args)
    sounds = sorted(set(sounds))
    group_min = GROUP_MIN if group_min is None else group_min
    if any(k < 0 or k >= len(pos) for k in sounds):
        raise GraphError(f"no input {sounds} in a command with {len(pos)} inputs")
    gi = next((i for i, a in enumerate(args) if a in GRAPH_OPTS), None)
    if gi is None:
        raise GraphError("the command has no filter graph")
    if parts is None:
        parts = _split(args[gi + 1] if args[gi] == "-filter_complex" else open(args[gi + 1], encoding="utf-8").read())
    parts = list(parts)
    files, iopts = {}, input_opts(args)
    for k in sounds:
        if iopts.get(k):
            raise GraphError(f"sound input {k} has input options ({' '.join(iopts[k])}) - it must stay a normal input")
        files[k] = args[pos[k] + 1]
    own = {}                                                       # statement index -> the sound it opens
    for k in sounds:
        hits = [i for i, s in enumerate(parts) if f"[{k}:a]" in s or re.search(r"\[%d\]" % k, s)]
        if len(hits) != 1 or not parts[hits[0]].startswith(f"[{k}:a]") or parts[hits[0]][len(f"[{k}:a]"):].startswith("["):
            raise GraphError(f"sound input {k} must be used once, alone, at the start of a statement: {[parts[i][:80] for i in hits]}")
        own[hits[0]] = k
    gone = set(sounds)                                             # the other inputs keep their order, renumbered (before any file
    newidx = {k: k - sum(1 for q in sounds if q < k) for k in range(len(pos)) if k not in gone}   # path goes into the text)
    parts = [s if i in own else re.sub(r"\[(\d+)(:[^\]]*)?\]", lambda m: f"[{newidx[int(m.group(1))]}{m.group(2) or ''}]"
                                       if int(m.group(1)) in newidx else m.group(0), s) for i, s in enumerate(parts)]
    made = {}                                                      # label made by a sound statement -> its sound
    for i, k in own.items():
        for lab in re.findall(r"\[([^\]]+)\]", parts[i].split("]", 1)[1]):
            made[lab] = k
    delayed = {}                                                   # delayed sound label -> (statement index, ms, style)
    for i, s in enumerate(parts):
        m = _ADELAY.search(s)
        src = re.match(r"\[([^\]]+)\]", s)
        if not m or not (i in own or (src and src.group(1) in made and not s[src.end():].startswith("["))):
            continue
        if m.group(2) and m.group(2).startswith("|") and m.group(3) != m.group(1):
            raise GraphError(f"a sound delayed differently per channel: {s[:80]}")
        delayed[m.group(4)[1:-1]] = (i, int(m.group(1)), "all" if m.group(2) == ":all=1" else "pipe" if m.group(2) else "one")
    for i, k in own.items():                                       # the sound opened inside the graph
        parts[i] = f"amovie=filename={ff_file(files[k])},asetpts=PTS-STARTPTS," + parts[i][len(f"[{k}:a]"):]
    fix = {}                                                       # statement index -> its text with the timestamp fix
    for lab, (i, ms, style) in delayed.items():
        m = _ADELAY.search(parts[i])
        fix[i] = parts[i][:m.start()] + m.group(0)[:-len(m.group(4))] + ",asetpts=N/SR/TB" + m.group(4)
    sub_at, drop = {}, set()
    labels = set(re.findall(r"\[([^\]]+)\]", "".join(parts)))
    while any(re.fullmatch(re.escape(gp) + r"\d+", x) for x in labels):
        gp += "g"                                                  # sub-mix labels never clash with the engine's own
    for j, s in enumerate(parts):
        mm = re.match(r"((?:\[[^\]]+\])+)amix=inputs=(\d+)(.*)$", s)
        if not mm or not spans or "normalize=0" not in mm.group(3):
            continue
        ins = re.findall(r"\[([^\]]+)\]", mm.group(1))
        dl = [x for x in ins if x in delayed and x in spans]
        if len(dl) < max(1, group_min):
            continue
        grp = mix_groups([spans[x] for x in dl], max(4, math.ceil(math.sqrt(max(1, len(dl))))))
        nS = {x: adelay_samples(delayed[x][1]) for x in dl}
        sub, gl = [], []
        for gj, g in enumerate(grp, 1):
            ls = [dl[q - 1] for q in g]
            base = min(nS[x] for x in ls)
            for x in ls:
                i, ms, style = delayed[x]
                m = _ADELAY.search(parts[i])
                d = nS[x] - base
                sub.append(parts[i][:m.start()] + (f",adelay={d}S:all=1" if style == "all" else f",adelay={d}S|{d}S" if style == "pipe"
                                                   else f",adelay={d}S") + f",asetpts=N/SR/TB[{x}]")
                drop.add(i)
            st = {delayed[x][2] for x in ls}
            bd = f"adelay={base}S:all=1" if st == {"all"} else f"adelay={base}S|{base}S"
            sub.append("".join(f"[{x}]" for x in ls) + f"amix=inputs={len(ls)}:normalize=0:duration=longest,{bd},asetpts=N/SR/TB[{gp}{gj}]")
            gl.append(f"[{gp}{gj}]")
        sub_at[min(delayed[x][0] for x in dl)] = sub
        first = ins.index(dl[0])
        keep = [f"[{x}]" for x in ins if x not in dl]
        new_in = keep[:sum(1 for x in ins[:first] if x not in dl)] + gl + keep[sum(1 for x in ins[:first] if x not in dl):]
        parts[j] = "".join(new_in) + f"amix=inputs={len(new_in)}" + mm.group(3)
    out = []
    for i, s in enumerate(parts):
        if i in sub_at:
            out += sub_at[i]
        if i in drop:
            continue
        out.append(fix.get(i, s))
    open(gpath, "w", encoding="utf-8").write(";\n".join(out))
    cut = set()
    for k in sounds:
        cut |= {pos[k], pos[k] + 1}
    new = []
    for i, a in enumerate(args):
        if i in cut or i == gi + 1:
            continue
        if i == gi:
            new += graph_opt(os.path.abspath(gpath), old)
            continue
        if i > 0 and args[i - 1] == "-map" and re.fullmatch(r"\d+(:.*)?", a) and int(a.split(":")[0]) in newidx:
            a = str(newidx[int(a.split(":")[0])]) + a[len(a.split(":")[0]):]
        new.append(a)
    return new


def mix(args, sounds, gpath, tag="[mix]", spans=None, group_min=None, n=None, forced=None, cmd_max=None, quiet=False, keep=False):
    """run an engine's one command `args` the safe way (run + to_graph; the graph file at gpath, removed after a mix that worked
    unless keep) -> ffmpeg's text; MixError"""
    sounds = sorted(set(sounds))
    more_files(len(sounds))

    def long_note():
        if not quiet:
            print(f"{tag} {len(sounds)} sounds: the mix reads its filter graph (every sound opened inside it) from "
                  f"{os.path.basename(gpath)} - one command line would be too long for Windows")
    ext = []                                                       # the seeked clips, decoded once for both tries

    def graph(old):
        try:
            if not ext:
                ext.append(extract_seeked(args, os.path.dirname(os.path.abspath(gpath)), tag))
            a2, clips, _ = ext[0]
            return to_graph(a2, sounds + clips, gpath, spans=spans, group_min=group_min, old=old)
        except GraphError as e:                                    # never seen on the engines' own mixes (the selftest builds each one)
            print(f"{tag} the graph-file way does not fit this mix ({e}) - mixing it as one command")
            return args
    try:
        txt = run(args, graph, len(sounds) if n is None else n, tag=tag, forced=forced, cmd_max=cmd_max, on_long=long_note)
    finally:
        for f in (ext[0][2] if ext else []):
            try:
                os.remove(f)
            except OSError:
                pass
    if not keep and os.path.exists(gpath):                         # kept when the mix failed (to look at)
        try:
            os.remove(gpath)
        except OSError:
            pass
    return txt


def watched(args, tag="[mix]", n=0):
    """a command with nothing to open inside a graph (a join, a 2-input mix), just watched: stopped when it stops moving and run
    once more -> ffmpeg's text; MixError"""
    for k in range(2):
        rc, err, stuck = run_watched(args, n)
        if not rc:
            return err
        if not stuck or k:
            break
        print(f"{tag} ffmpeg stopped moving for {STALL_S} s (it got stuck) - running it again")
    if stuck:
        print(f"{tag} ffmpeg stopped moving for {STALL_S} s again (it got stuck) - stopped, no more tries")
    raise MixError(err, stuck, rc or 1)


# ------------------------------------------------------------------ HyperFrames pages: one premixed track
PREMIX = "rona_premix.wav"
HIDDEN = ' data-hidden="rona-premix" muted'                       # what a premixed clip gets (removed again before a re-premix):
HIDDEN_RE = r'\s+data-hidden="rona-premix"(?:\s+muted\b)?'          # data-hidden = HyperFrames' compile step skips it; muted = its
                                                               # browser probe skips it too (that probe adds back every audio[data-start]
                                                               # with an id - and compile gives every tag one: a page with a script
                                                               # that sets a volume / makes media, sub-compositions or a clip without
                                                               # data-duration would play the premix AND every clip: doubled, clipped)


def _attrs(tag):
    return dict(re.findall(r'([\w:-]+)="([^"]*)"', tag))


def _num(x, default=None):
    try:
        v = float(x)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _channels(path):
    try:
        return int((subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of",
                                    "csv=p=0", path], capture_output=True, text=True, errors="replace").stdout.strip().split(",") or ["2"])[0] or 2)
    except (OSError, ValueError):
        return 2


def _page_total(html):
    m = re.search(r'<[^>]*data-composition-id="main"[^>]*>', html)
    return _num(_attrs(m.group(0)).get("data-duration")) if m else None


def premix_tracks(hf, html=None):
    """the audible <audio> clips of a page as HyperFrames reads them -> ([(tag, src abs, start, dur, media start, vol)], why not)"""
    html = html if html is not None else open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    out = []
    for m in re.finditer(r"<audio\b[^>]*>", html):
        tag = m.group(0); at = _attrs(tag)
        if "data-hidden" in at or "data-rona-premix" in at:
            continue
        src = at.get("src") or ""
        if not src:
            continue
        if re.match(r"(https?|data):", src) or any(k.startswith(("data-hf-audio", "data-automation", "data-fx", "data-volume-keyframes",
                                                                   "data-keyframes")) for k in at):
            return None, "a clip HyperFrames must handle itself (a link, automation or effects)"
        st, du, ms, vol = _num(at.get("data-start", 0)), _num(at.get("data-duration")), _num(at.get("data-media-start", 0), 0.0), _num(at.get("data-volume", 1), 1.0)
        if st is None:
            return None, f"a clip starts relative to another element ({at.get('data-start')})"
        p = os.path.normpath(os.path.join(hf, src))
        if not os.path.isfile(p):
            return None, f"a clip's file is missing ({src})"
        if du is None and _num(at.get("data-end")) is not None:
            du = _num(at.get("data-end")) - st
        if du is None or du <= 0:
            du = max(0.0, sound_len(p) - ms) or sound_len(p)
        out.append((tag, p, max(0.0, st), du, max(0.0, ms), max(0.0, min(1.0, vol))))
    return out, ""


def premix_peak(path):
    """the sample peak of a wav, read in 10-s blocks"""
    import numpy as np, soundfile as sf
    pk = 0.0
    for b in sf.blocks(path, blocksize=RATE * 10, dtype="float32", always_2d=True):
        if len(b):
            pk = max(pk, float(np.abs(b).max()))
    return pk


CEILING = 0.999          # the premix's highest sample (HyperFrames decodes every audio track to 16-bit)
HOLD_S, RAMP_S = 0.02, 0.01


def _minfilt(x, r):
    """the minimum of x over [i - r, i + r] for every i (van Herk / Gil-Werman: O(n), any r)"""
    if r <= 0:
        return x.copy()
    import numpy as np
    w, n = 2 * r + 1, len(x)
    xp = np.concatenate([np.full(r, np.inf), x, np.full(r, np.inf)])
    xb = np.concatenate([xp, np.full((-len(xp)) % w, np.inf)]).reshape(-1, w)
    g = np.minimum.accumulate(xb, axis=1).ravel()                      # min from each block's start
    h = np.minimum.accumulate(xb[:, ::-1], axis=1)[:, ::-1].ravel()    # min to each block's end
    i = np.arange(n)
    return np.minimum(h[i], g[i + w - 1])


def _boxfilt(x, a):
    """the mean of x over [i - a, i + a] (edges: the edge value repeated)"""
    import numpy as np
    xp = np.concatenate([np.full(a, x[0]), x, np.full(a, x[-1])])
    cs = np.concatenate([[0.0], np.cumsum(xp)])
    return (cs[2 * a + 1:] - cs[:-(2 * a + 1)]) / (2 * a + 1)


def _q16(x):
    """float samples -> 16-bit exactly the way ffmpeg converts them (x 32768, rounded to the nearest, clipped) = the samples
    HyperFrames' own pcm_s16le decode of a float track would give"""
    import numpy as np
    return np.clip(np.rint(np.asarray(x, np.float64) * 32768.0), -32768, 32767).astype(np.int16)


def save16(src, dst, block_s=10.0):
    """a float wav -> the same samples as a 16-bit wav (_q16, 10-s blocks): half the size, nothing HyperFrames would have kept lost"""
    import soundfile as sf
    with sf.SoundFile(src) as f, sf.SoundFile(dst, "w", f.samplerate, f.channels, subtype="PCM_16") as w:
        for b in f.blocks(blocksize=max(f.samplerate, int(block_s * f.samplerate)), dtype="float32", always_2d=True):
            w.write(_q16(b))


def limit_peaks(src, dst, ceiling=CEILING, hold_s=HOLD_S, ramp_s=RAMP_S, block_s=10.0, pcm16=False):
    """a look-ahead peak limiter (numpy, 10-s blocks): every sample stays at or under `ceiling`; the gain dips only around the
    samples that go over (held hold_s each side, smooth ramp_s ramps, both channels alike) and is EXACTLY 1 everywhere else - the
    same samples, the same loudness (a page's premix is one part of a long video: a gain on the whole part would make it quieter
    than the parts next to it). pcm16 = dst is written as 16-bit (_q16), else float. -> (samples turned down, lowest gain)
    Why it never goes over: the gain g = box(box(m)) (two moving averages of radius a = ramp) of m = the minimum over +-hold of the
    gain each sample needs; hold >= 2a, so every m that the averages at sample n read is <= the gain sample n needs."""
    import numpy as np, soundfile as sf
    with sf.SoundFile(src) as f:
        rate, n, ch = f.samplerate, f.frames, f.channels
        a = max(1, int(round(ramp_s * rate))); hold = max(2 * a, int(round(hold_s * rate)))
        ctx = hold + 2 * a + 2                                     # context each side of a block (every filter's reach)
        blk = max(rate, int(block_s * rate))
        n_lim, low = 0, 1.0
        with sf.SoundFile(dst, "w", rate, ch, subtype="PCM_16" if pcm16 else "FLOAT") as w:
            put = (lambda z: w.write(_q16(z))) if pcm16 else w.write
            for s0 in range(0, n, blk):
                s1 = min(n, s0 + blk); lo, hi = max(0, s0 - ctx), min(n, s1 + ctx)
                f.seek(lo)
                x = f.read(hi - lo, dtype="float32", always_2d=True)
                core = x[s0 - lo:s1 - lo]
                need = np.ones(s1 - s0 + 2 * ctx)                  # the gain each sample needs (1 outside the file)
                pk = np.abs(x).max(axis=1).astype(np.float64)
                need[lo - (s0 - ctx):lo - (s0 - ctx) + len(pk)] = np.minimum(1.0, ceiling / np.maximum(pk, 1e-30))
                if need.min() >= 1.0:
                    put(core)
                    continue
                m = _minfilt(need, hold)
                g = np.minimum(_boxfilt(_boxfilt(m, a), a), need)  # (the min only guards float rounding)
                g[_minfilt(m, 2 * a) >= 1.0] = 1.0                 # nothing over within reach: exactly 1
                g = g[ctx:ctx + s1 - s0]
                n_lim += int((g < 1.0).sum()); low = min(low, float(g.min()))
                put((core.astype(np.float64) * g[:, None]).astype(np.float32))
    return n_lim, low


def _sig(tracks, total):
    h = hashlib.sha1(f"{total:.4f}".encode())
    for tag, p, st, du, ms, vol in tracks:
        try:
            s = os.stat(p); h.update(f"{tag}|{s.st_size}|{int(s.st_mtime)}".encode("utf-8", "replace"))
        except OSError:
            h.update(tag.encode("utf-8", "replace"))
    return h.hexdigest()[:16]


def hf_premix(hf, tag="[render]", quiet=False):
    """before a HyperFrames render: a page with 2+ audible <audio> clips gets them premixed into ONE track (see the docstring on
    top) -> the premix path, or None (nothing to do / left to HyperFrames). Idempotent: a page premixed from the same clips is
    left as it is; a changed page is premixed again. Never stops a render: anything unexpected leaves the page to HyperFrames."""
    try:
        return _hf_premix(hf, tag, quiet)
    except Exception as e:                                         # noqa: BLE001
        if not quiet:
            print(f"{tag} sound: premix skipped ({type(e).__name__}: {str(e)[:160]}) - HyperFrames mixes the clips itself")
        return None


def _hf_premix(hf, tag, quiet):
    page = os.path.join(hf, "index.html")
    try:
        html = open(page, encoding="utf-8").read()
    except OSError:
        return None
    total = _page_total(html)
    old = re.search(r"<audio\b[^>]*data-rona-premix[^>]*>\s*</audio>\s*", html)
    if old:                                                        # premixed before: same clips -> keep it, else undo and redo
        mine = [(m.group(0)) for m in re.finditer(r"<audio\b[^>]*data-hidden=\"rona-premix\"[^>]*>", html)]
        base = re.sub(HIDDEN_RE, "", html.replace(old.group(0), ""))
        tr, why = premix_tracks(hf, base)
        if tr and mine and _attrs(old.group(0)).get("data-rona-sig") == _sig(tr, total or 0) and os.path.isfile(os.path.join(hf, PREMIX)):
            return os.path.join(hf, PREMIX)
        html = base
    tracks, why = premix_tracks(hf, html)
    if not tracks or len(tracks) < 2 or not total:
        if old:
            open(page, "w", encoding="utf-8").write(html)
        if why and not quiet:
            print(f"{tag} sound: left to HyperFrames ({why})")
        return None
    out = os.path.join(hf, PREMIX)
    tmp = out + ".mix.wav"
    args, parts, sounds, spans, labs = ["ffmpeg", "-v", "error", "-y"], [], [], {}, []
    for i, (tg, p, st, du, ms, vol) in enumerate(tracks):
        if ms > 0:                                                 # a clip from inside its file: a seeked normal input (like HyperFrames)
            args += ["-ss", f"{ms:g}", "-t", f"{du:g}", "-i", p]
        else:
            args += ["-i", p]
            if du < LONG_S and sound_len(p) < LONG_S:
                sounds.append(i)
        up = "pan=stereo|c0=c0|c1=c0" if _channels(p) == 1 else "aformat=channel_layouts=stereo"   # mono: both sides at full level
        d = int(round(st * 1000))
        parts.append(f"[{i}:a]aresample={RATE},{up},atrim=0:{du:.6f},volume={vol:g},adelay={d}|{d}[t{i}]")
        labs.append(f"[t{i}]")
        spans[f"t{i}"] = (d / 1000.0, 0.0, du, p)
    parts.append("".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=longest:dropout_transition=0,{pad_to(total)},atrim=0:{total:.6f}[out]")
    args += ["-filter_complex", ";".join(parts), "-map", "[out]", "-c:a", "pcm_f32le", tmp]
    gpath = os.path.join(hf, "rona_premix_graph.txt")
    try:
        mix(args, sounds, gpath, tag=tag, spans=spans, quiet=True)
    except MixError as e:                                          # never stop a render over this: HyperFrames mixes it as before
        for f in (tmp, gpath):                                     # no half-written premix / graph left in the page folder
            try:
                os.remove(f)
            except OSError:
                pass
        if not quiet:
            print(f"{tag} sound: premix failed ({str(e)[-160:]}) - HyperFrames mixes the clips itself")
        return None
    pk = premix_peak(tmp)
    s16 = out + ".s16.wav"                                         # the kept premix is 16-bit (what HyperFrames decodes every track to:
    try:                                                           # the same samples it would use, ~11.5 MB a minute, not 23 as float)
        if pk > CEILING:                                           # over full scale it would clip -> only those peaks held under it,
            n_lim, red = limit_peaks(tmp, s16, pcm16=True)         # the rest sample for sample
            if not quiet:
                print(f"{tag} sound: the clips add up over full scale in places - those peaks held just under it (up to "
                      f"{-20 * math.log10(max(red, 1e-9)):.1f} dB, {1000 * n_lim / RATE:.0f} ms in all), the rest unchanged (never clipped)")
        else:
            save16(tmp, s16)
        os.replace(s16, out)
    finally:
        for f in (tmp, s16):                                       # no float / half-written file left in the page folder
            try:
                os.remove(f)
            except OSError:
                pass
    tix = max([int(x) for x in re.findall(r'data-track-index="(\d+)"', html)] or [90]) + 1
    first = None
    for tg, *_ in tracks:
        new = tg[:-1].rstrip("/").rstrip() + HIDDEN + (" />" if tg.rstrip().endswith("/>") else ">")
        i = html.find(tg)
        first = i if first is None else min(first, i)
        html = html.replace(tg, new, 1)
    el = (f'<audio id="rona-premix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{tix}" src="{PREMIX}" '
          f'data-volume="1" data-rona-premix="1" data-rona-sig="{_sig(tracks, total)}"></audio>\n  ')
    html = html[:first] + el + html[first:]
    open(page, "w", encoding="utf-8").write(html)
    if not quiet:
        print(f"{tag} sound: {len(tracks)} audio clips premixed into one track ({PREMIX}) - HyperFrames opens one input")
    return out
