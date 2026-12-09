# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""COUNTER MAPPING - our video tells the same story as a competitor's video: the competitor's animations appear at the same story
beats in ours, built with OUR style's templates and OUR facts. (The owner, 2026-11-08: "I thought you mapped the animation" - the
Learjet 60 counter video in Flight Probe had none of his route maps / altitude charts / time jumps at the beats he shows them; that
night it was mapped by hand - this module is that run as a tool, for any style and any competitor video.)

  python -m studio.mapping timeline <slug> <competitor video file | YouTube url> [--vtt <captions file>] [--parts 3]
      their video -> contact sheets, one frame every 2 s with its time stamped on each tile (projects/<slug>/review/comp_<k>_NN.jpg,
      30 tiles = 1 minute a sheet) + one prompt per agent (review/comp_timeline_<k>.prompt.md: its window of their video, its sheets,
      the scene cuts and their words with times - complete on its own) + review/comp.json / comp_words.json. A YouTube url is
      downloaded at 720p with studio.linkdl (the shared YouTube lock, a download lane, the disk check; the Autopilot tracker pauses)
      into projects/<slug>/ref/comp_<video id>.mp4 (a second run reuses it); its captions come from the Script Reaper's cache
      (script_lab/sources/<video id>/sub.*.vtt) or from yt-dlp's subtitles (studio.scripter.fetch, under the YouTube lock).
      Then ONE message with one Agent call per part (subagent_type mapping-part: Sonnet without CLAUDE.md; run_in_background:
      true), each "read projects/<slug>/review/comp_timeline_<k>.prompt.md and follow it" -> review/comp_timeline_<k>.md, one row
      per non-footage
      moment: 'mm:ss | ~dur | DEVICE KIND | what it shows (all text / numbers on screen) | their words then'
  python -m studio.mapping frame <slug> <mm:ss | seconds> ...   one full-size frame of their video each (review/comp_f_<s>.jpg) -
      the timeline agents read small text on screen with it
  python -m studio.mapping map <slug> [--parts 3]
      -> plan_parts/map_<k>.prompt.md for k agents (our video's parts by time): our shots (their words, current template, footage:
      CARD / WEAK / its source), the style's templates with their parameters (its planner text), their timeline rows that fall in
      that part with the likely beat in ours (shared names / numbers, and the same point of the story) -> each agent writes only
      plan_parts/map_<k>.json {"shots": [{"id", "template": {...} | null, "overlays"?: [...], "why"}]}
  python -m studio.mapping merge <slug> [--partial]
      the rows -> the graphics split's plan_parts/g<k>.json by gmeta.json's shot ids (the first pass kept as g<k>.first.json; the
      parts gmerged.json does not list are merged into plan.json first, only they and once - a part not written yet stops it: NOT
      DONE; a null template = removal; a "media:<shot id>" picture only in a member's own template and only when that shot has
      footage on disk, as this shot's own copy of that file), then studio.plan_agents graphics-merge (its checks apply, and its
      device mix per part); prints the rows, the parts and every row left out. No graphics split yet: it makes one (plan_agents
      graphics) - its prompts are not needed.

CUE STUDY (2026-11-11, the GTA 6 gameplay section - a VISUAL CUE = exactly what is on screen while the narrator says a line):
  python -m studio.mapping cues <slug> <reference video file | YouTube url> [--vtt <file>] [--stretches m:ss-m:ss,...] [--game gta5]
      (= timeline --cues) the same download / captions / sheets, but its own files (review/cue_*, cue.json, cue_words.json) and a
      CUE prompt per window: one row per spoken line, plain footage INCLUDED - 'm:ss | ~dur | LINE KIND | their words | ON SCREEN |
      framing | mode | HUD | capture | device over it' + a PATTERNS block -> review/cue_timeline_<k>.md. Windows: a video up to
      20 min whole in parts of ~4 min, a longer one in 3 stretches of 4 min (its hook, ~45 %, ~80 %), or --stretches.
      `frame <slug> <m:ss> --cues` = a full-size frame of it (review/cue_f_<s>.jpg).
  python -m studio.mapping cuegrammar <format id> <slug> [<slug> ...]
      the rows of one GTA format's reference videos -> research/gta_cues/<format>/stats.json (counts per line kind: share, median
      length, pictures a line, mode / HUD / framing / device / capture) + CUE_GRAMMAR.prompt.md for ONE agent -> cue_grammar.json
      (+ CUE_GRAMMAR.md for people)
  python -m studio.mapping cuesave <format id> <cue_grammar.json> [--also <id>,<id>]
      checks it and stores it as the catalogue key cue_grammar of library/gta6/formats/<id>.json (the script writer reads it)
Their frames, words and rows stay in projects/<slug>/ and research/ (git-ignored, never shipped); only the generalised grammar ships.

When (the make-video skill's step 2b, a counter video): the timeline right after the script (its agents work while the voice-over is made and planned),
map after the plan (its graphics pass merged), merge before render_parts. Their footage, words, names and numbers never reach our
video: their timeline only says WHERE an animation goes and WHAT KIND it is. Their frames stay in projects/<slug>/ (never shipped).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVERY = 2.0                          # s between two tiles of a contact sheet
COLS, ROWS = 6, 5                    # tiles a sheet (30 = one minute of their video)
TILE_W = 384                         # px a tile
SCENE = 0.30                         # ffmpeg scene score of a cut
MAX_PARTS = 12
MAP_AGENT = "mapping-part"           # the console's agent for every prompt here (.claude/agents/mapping-part.md, 2026-11-28 - the token
#                                      audit's S11): Sonnet without CLAUDE.md - each prompt is complete on its own
MATCH_MIN = 4.0                      # a beat hint: their moment and our shot share names / numbers worth this much (idf: one name
#                                      only 1-2 of our shots say ~5; a word half the video says ~0.7)
KINDS = (("MAP", "a route / locator / flight-track / satellite / weather or radar map, a globe, pins on a map"),
         ("CHART", "a line / altitude / bar chart, values over time, a dashboard of figures"),
         ("DIAGRAM", "a technical drawing, a cut-away, a schematic, an animated explanation of how something works"),
         ("3D RENDER", "a 3D model / reconstruction / simulation of the thing, the place or the event"),
         ("TAG / LABEL", "words or a pill placed over the footage: a name, a place, a value, an evidence tag, a title over a picture"),
         ("DOCUMENT", "a report / article / web page / form / post / record page, highlighted or not"),
         ("SPLIT SCREEN", "two or more pictures side by side or stacked, photo cards, a comparison"),
         ("NAME PLATE", "a person's name + role (a lower third, a plate next to their picture)"),
         ("BIG NUMBER", "a number shown big, or counting up / down"),
         ("TIME PLATE / TIME JUMP", "a clock time or a date plate, '6 MONTHS LATER', a jump between two dates"),
         ("TEXT ON BLACK", "a statement / quote / title alone on a plain or grid page"),
         ("CALLOUTS", "lines / arrows / rings / boxes pointing at parts of a picture"))
_STOP = set("""the a an and or of to in on at for with from by is are was were be been being this that these those it its into over
under than then just only also more most very what when where which who whom whose why how all any each every some such their there
here they them your our his her has have had not no yes but so as if about after before since until while even still again ever never
always once like much many other another same both either neither one ones first last next new old big small good great real true
says said year years time times today world could would should will shall might must can may did does doing done going went gone get
got make made know knew think thought right left back down up out off going around because through being those these into onto upon
just really actually well also okay yeah music applause laughter""".split())


def _proj(slug, *p):
    return os.path.join("projects", slug, *p)


def _read(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def fmt(t):
    """seconds -> 'm:ss' ('h:mm:ss' from an hour)"""
    t = max(0, int(float(t) + 0.05))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def fmt1(t):
    """seconds -> 'm:ss.s' ('h:mm:ss.s' from an hour) - a scene cut"""
    m, s = divmod(round(float(t), 1), 60)
    h, m = divmod(int(m), 60)
    return f"{h}:{m:02d}:{s:04.1f}" if h else f"{m}:{s:04.1f}"


def secs(v):
    """'12:34' / '1:02:03' / '754' / '754.5' -> seconds (None when it is no time)"""
    v = str(v or "").strip()
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{2})(?:\.(\d+))?", v)
    if m:
        return (int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
                + (float("0." + m.group(4)) if m.group(4) else 0.0))
    try:
        return float(v)
    except ValueError:
        return None


def _vdur(f):
    """a video's length in s (ffprobe; 0.0 when it cannot tell)"""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True,
                           text=True, timeout=60)
        return float((r.stdout or "0").strip().split("\n")[0] or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0.0


def _py():
    """the Python the agents run commands with (this one, relative to the repo when it lives there)"""
    exe = sys.executable or "python"
    try:
        rel = os.path.relpath(exe, ROOT)
        return exe if rel.startswith("..") else rel
    except ValueError:                                   # another drive (Windows)
        return exe


# ------------------------------------------------------------------ their words: a .vtt -> (time, word)
_TAG = re.compile(r"<(\d{1,2}:\d{2}:\d{2}[.,]\d{3}|\d{1,2}:\d{2}[.,]\d{3})>")


def _vtime(s):
    p = s.replace(",", ".").split(":")
    return sum(float(x) * 60 ** i for i, x in enumerate(reversed(p)))


def vtt_words(path):
    """a WebVTT / SRT file -> [(seconds, word)] in time order. YouTube's automatic captions roll (each cue repeats the line before
    and adds the new words with inline <00:00:02.960> times): only the timed words and the lines not seen just before count; a plain
    cue spreads its words over its length. [music] / [applause] go."""
    try:
        txt = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    cues, lines = [], txt.replace("\r", "").split("\n")   # line by line: YouTube's cues hold whitespace-only lines inside them
    for i, ln in enumerate(lines):
        m = re.match(r"\s*([\d:.,]+)\s*-->\s*([\d:.,]+)", ln)
        if m:
            cues.append((_vtime(m.group(1)), _vtime(m.group(2)), []))
        elif cues and ln.strip() and not re.match(r"\s*NOTE\b", ln) and not (i + 1 < len(lines) and "-->" in lines[i + 1]):
            cues[-1][2].append(ln)                       # (a line right before a "-->" line is the next cue's id / number)
    out, recent = [], []
    for a, b, cue in cues:
        new = []                                         # the cue's plain lines not seen just before, spread over it as one text
        for ln in cue:
            if _TAG.search(ln):                          # rolling auto captions: the new words, each with its own time
                parts = _TAG.split(ln)
                t = a
                for j, seg in enumerate(parts):
                    if j % 2:
                        t = _vtime(parts[j])
                        continue
                    for w in re.sub(r"<[^>]+>", " ", seg).split():
                        out.append((round(t, 2), w))
                recent.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", _TAG.sub(" ", ln))).strip())
                continue
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ln)).strip()
            if plain and plain not in recent[-3:]:       # (a rolling cue repeats the line before)
                new.append(plain)
        ws = " ".join(new).split()
        for j, w in enumerate(ws):
            out.append((round(a + (b - a) * j / max(1, len(ws)), 2), w))
        recent += new
    out = [(t, w) for t, w in out if not re.fullmatch(r"\[[^\]]*\]|\(\w+\)|>>|-", w)]
    out.sort(key=lambda x: x[0])
    return out


def word_lines(words, a, b, chunk=6.0):
    """their words from a to b s -> ['m:ss | words ...', ...], one line every ~chunk s"""
    out, cur, t0 = [], [], None
    for t, w in words:
        if t < a - 0.01 or t >= b:
            continue
        if t0 is None:
            t0 = t
        if cur and t - t0 >= chunk and re.search(r"[.?!,;]$", cur[-1]) or cur and t - t0 >= chunk * 1.6:
            out.append(f"{fmt(t0)} | {' '.join(cur)}"); cur, t0 = [], t
        cur.append(w)
    if cur:
        out.append(f"{fmt(t0)} | {' '.join(cur)}")
    return out


def words_at(words, a, b):
    return " ".join(w for t, w in words if a - 0.01 <= t < b)


# ------------------------------------------------------------------ their video: frames every 2 s + scene cuts, one ffmpeg pass
def _ffmpeg_frames(video, out_dir, every=EVERY):
    """-> ([(t, jpg)], [cut t]) - the first frame of every `every`-s slot (its exact time from showinfo) and the scene cuts"""
    flt = (f"[0:v]scale={TILE_W}:-2,split=2[a][b];[a]select='isnan(prev_selected_t)+gte(floor(t/{every:g})\\,floor(prev_selected_t/"
           f"{every:g})+1)',showinfo@tiles[o1];[b]select='gt(scene\\,{SCENE:g})',showinfo@cuts[o2]")
    base = ["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-y", "-i", video, "-filter_complex", flt, "-map", "[o1]"]
    tail = ["-q:v", "4", os.path.join(out_dir, "f_%06d.jpg"), "-map", "[o2]", "-f", "null", "-"]
    r = None
    for sync in (["-fps_mode", "vfr"], ["-vsync", "vfr"]):        # (-fps_mode: FFmpeg 5.1+; an older one knows -vsync)
        r = subprocess.run(base + sync + tail, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 or "fps_mode" not in (r.stderr or ""):
            break
    if r is None or r.returncode != 0 and "received no packets" not in (r.stderr or ""):   # (a clip with no scene cut at all:
        raise SystemExit(f"[mapping] ffmpeg could not read the video ({(r.stderr or '')[-300:] if r else 'no ffmpeg'})")   # its tiles are fine)
    tiles, cuts = [], []
    for ln in (r.stderr or "").splitlines():
        m = re.search(r"\[showinfo@(tiles|cuts) @ [^\]]+\]\s*n:\s*(\d+).*?pts_time:\s*([\d.]+)", ln)
        if m:
            (tiles if m.group(1) == "tiles" else cuts).append((int(m.group(2)), float(m.group(3))))
    try:
        st = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=start_time", "-of", "csv=p=0", video],
                                  capture_output=True, text=True, timeout=60).stdout.strip() or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        st = 0.0
    frames = []
    for n, t in sorted(tiles):
        f = os.path.join(out_dir, f"f_{n + 1:06d}.jpg")
        if os.path.exists(f):
            frames.append((max(0.0, t - st), f))
    cut = []
    for _, t in sorted(cuts, key=lambda x: x[1]):
        t = max(0.0, t - st)
        if not cut or t - cut[-1] >= 0.4:
            cut.append(round(t, 2))
    return frames, cut


def _font(size):
    from PIL import ImageFont
    for f in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "Arial.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)       # (Pillow 10.1+)
    except TypeError:
        return ImageFont.load_default()


def _sheets(frames, k, rev, pre="comp", every=EVERY):
    """one part's frames -> review/<pre>_<k>_NN.jpg (COLS x ROWS tiles, each with its time) -> [(path, first t, last t)]
    (pre "comp" = the counter mapping's timeline, "cue" = the cue study's)"""
    from PIL import Image, ImageDraw
    ft, fh, out = _font(22), _font(20), []
    per = COLS * ROWS
    for n, i in enumerate(range(0, len(frames), per), 1):
        chunk = frames[i:i + per]
        ims = []
        for t, p in chunk:
            try:
                with Image.open(p) as im0:               # (closed at once: Windows cannot delete a file PIL still holds)
                    im = im0.convert("RGB")
            except OSError:
                im = Image.new("RGB", (TILE_W, TILE_W * 9 // 16), (40, 40, 40))
            if im.width != TILE_W:
                im = im.resize((TILE_W, max(1, round(im.height * TILE_W / im.width))))
            ims.append(im)
        th = max(im.height for im in ims)
        sheet = Image.new("RGB", (COLS * TILE_W, 34 + ROWS * th), (14, 14, 16))
        d = ImageDraw.Draw(sheet)
        d.text((8, 6), f"their video, part {k} - sheet {n}: {fmt(chunk[0][0])}-{fmt(chunk[-1][0])} (a frame every {every:g} s, "
                       f"left to right, its time top-left)", fill=(235, 235, 235), font=fh)
        for j, (im, (t, _)) in enumerate(zip(ims, chunk)):
            x, y = (j % COLS) * TILE_W, 34 + (j // COLS) * th
            sheet.paste(im, (x, y))
            lab = fmt(t)
            l, tp, r, b = d.textbbox((0, 0), lab, font=ft)
            d.rectangle([x + 3, y + 3, x + 3 + (r - l) + 12, y + 3 + (b - tp) + 10], fill=(0, 0, 0))
            d.text((x + 9 - l, y + 8 - tp), lab, fill=(255, 226, 0), font=ft)
        p = os.path.join(rev, f"{pre}_{k}_{n:02d}.jpg")
        sheet.save(p, quality=84)
        out.append((p, chunk[0][0], chunk[-1][0]))
    return out


# ------------------------------------------------------------------ their video from a link (the YouTube lock) or a file
def _ytid(url):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


def _cached_vtt(vid):
    """the Script Reaper's captions of that video (script_lab/sources/<id>/sub.*.vtt, the original track first)"""
    d = os.path.join(ROOT, "script_lab", "sources", vid or "-")
    vtts = sorted(glob.glob(os.path.join(d, "*.vtt")))
    return next((f for f in vtts if "orig" in os.path.basename(f)), vtts[0] if vtts else None), _read(os.path.join(d, "meta.json"), {})


def _video(slug, src, log=print):
    """their video -> {"video", "url", "vid", "title", "channel", "duration", "vtt"}"""
    if re.match(r"https?://", str(src), re.I):
        from studio import linkdl
        url, bad = linkdl.check(src)
        if bad:
            raise SystemExit(f"[mapping] {bad}")
        yt, vid = linkdl.is_youtube(url), _ytid(url)
        out = _proj(slug, "ref", f"comp_{vid or hashlib.sha1(url.encode()).hexdigest()[:10]}.mp4")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        got = {}
        if os.path.exists(out) and _vdur(out) > 0:
            log(f"[mapping] their video is already here: {out}")
        else:
            from studio import ytlock
            last = [0.0]

            def prog(done, total, phase, note=""):
                if phase == "done" or time.time() - last[0] > 15:
                    last[0] = time.time()
                    log(f"[mapping] their video: {phase}" + (f" {done / 1e6:.0f} of ~{total / 1e6:.0f} MB" if total else
                                                             f" {done / 1e6:.0f} MB" if done else "") + (f" - {note}" if note else ""))
            with ytlock.downloading(f"the competitor video for the counter mapping ({vid or url[:40]})"):
                try:
                    got = linkdl.download(url, out, progress=prog, max_h=720, max_s=4 * 3600) or {}
                except linkdl.LinkError as e:
                    raise SystemExit(f"[mapping] their video did not download: {e}")
        vtt, meta = _cached_vtt(vid) if yt else (None, {})
        if yt and not vtt:
            from studio import scripter
            from studio.ytlock import YtLock
            log("[mapping] their captions: reading the video's subtitles (yt-dlp, the YouTube lock)")
            try:
                with YtLock():
                    scripter.fetch(url, with_channel=False)
            except (Exception, SystemExit) as e:          # noqa: BLE001 - no captions is no reason to stop
                log(f"[mapping] no captions read ({str(e)[:120]}) - the timeline works from the pictures (or pass --vtt)")
            vtt, meta = _cached_vtt(vid)
        return {"video": os.path.abspath(out), "url": url, "vid": vid, "vtt": vtt,
                "title": got.get("title") or meta.get("title") or "", "channel": got.get("uploader") or meta.get("channel") or "",
                "duration": got.get("duration") or meta.get("duration")}
    f = os.path.abspath(str(src))
    if not os.path.isfile(f):
        raise SystemExit(f"[mapping] no such file: {src} (a video file or a YouTube link)")
    stem = os.path.splitext(os.path.basename(f))[0]     # a file named by its YouTube id ("W6LrDQEdTQY.mp4", yt-dlp's "Title [id]")
    m = re.search(r"\[([A-Za-z0-9_-]{11})\]$", stem) or re.fullmatch(r"([A-Za-z0-9_-]{11})", stem)
    vid = m.group(1) if m else None
    vtt, meta = _cached_vtt(vid) if vid else (None, {})
    return {"video": f, "url": None, "vid": vid if meta else None, "vtt": vtt if meta else None,
            "title": meta.get("title") or os.path.splitext(os.path.basename(f))[0], "channel": meta.get("channel") or "",
            "duration": meta.get("duration")}


def _tprompt(slug, k, n, a, b, info, sheets, cuts, words):
    """one timeline agent's full instructions (review/comp_timeline_<k>.prompt.md)"""
    rv = f"projects/{slug}/review"
    lines = word_lines(words, a - 2, b + 2)
    cut = [c for c in cuts if a - 0.01 <= c < b]
    who = f'"{info.get("title")}"' + (f" ({info['channel']})" if info.get("channel") else "")
    out = [f"# Their timeline, part {k} of {n} - projects/{slug}",
           "STOP - everything you need is in THIS file and the sheets it names. Do NOT open, read or search any other file (no code, "
           "no style folder, no CLAUDE.md, no memory or notes). The ONE command you may run, only where a tile's text is too small to "
           f"read: {_py()} -m studio.mapping frame {slug} <m:ss> [<m:ss> ...] (it writes {rv}/comp_f_<seconds>.jpg, full size - Read "
           "it). Write the file ONCE with the Write tool, then reply with the one line.",
           f"The competitor's video {who}, {fmt(info.get('duration') or b)} long, tells the same story as a video we are making. We "
           f"map WHERE they show an animation and WHAT KIND, so our video shows its own version at the same story beats (with our "
           f"facts - nothing of theirs is copied). YOUR WINDOW: {fmt(a)}-{fmt(b)} of their video (part {k} of {n}" +
           (f"; {n - 1} other agent{'s' if n > 2 else ''} do the rest at the same time)." if n > 1 else ")."),
           "", "## What you do",
           f"1. LOOK at every sheet below, tile by tile (one frame every {EVERY:g} s, left to right, top to bottom, its time stamped "
           "top-left).",
           "2. List EVERY moment that is NOT plain footage (a film / photo with nothing drawn over it is not listed):"]
    out += [f"   - {kind}: {what}" for kind, what in KINDS]
    out += ["3. For each moment: its start (the first tile it is on - the SCENE CUTS below give the exact second it begins), about how "
            "long it stays, its DEVICE KIND (one of the kinds above + a few words: \"MAP (route, light grey)\"), what it shows - ALL "
            "the text and numbers on screen, the places, the labels, what changes (\"->\") - and THEIR WORDS at that moment (from the "
            "list below, short: 8-20 words).",
            "- One row per moment: a device that builds or changes (a map that zooms in, a counter that climbs, a chart that draws) "
            "is ONE row; the same device back after a cut is a new row. Miss nothing - a graphics-heavy video has 3-10 a minute; "
            "group nothing.",
            "", "## Your output - the only thing you write",
            f"- {rv}/comp_timeline_{k}.md: a first line \"# Their timeline {k}: {fmt(a)}-{fmt(b)}\", then one row per moment, in time "
            "order, exactly:",
            "`m:ss | ~dur | DEVICE KIND | what it shows (all text / numbers on screen) | their words then`",
            "  e.g. `2:06 | ~6 s | MAP (route, light grey) | red pin \"Lisbon\", a red arc draws to \"Funchal, Madeira\", a ship icon "
            "rides it | \"that night the ship left Lisbon for Madeira\"`",
            "  (no other columns; a \"|\" on screen is written \"/\"; a moment you cannot read: describe it and say \"text unreadable\")",
            f"- Then reply with one line: \"comp_timeline_{k}: N rows (the kinds counted)\".",
            "", f"## The sheets ({len(sheets)})"]
    out += [f"- projects/{slug}/review/{os.path.basename(p)} - {fmt(t0)}-{fmt(t1)}" for p, t0, t1 in sheets]
    out += ["", "## Scene cuts in your window (m:ss.s): " + (", ".join(fmt1(c) for c in cut) if cut else "none found")]
    out += ["", "## THEIR WORDS (their captions: m:ss | words)"] + (lines or ["(no captions for this video: work from the pictures, "
                                                                            "their words column \"-\")"])
    return "\n".join(out)


def timeline(slug, src=None, vtt=None, parts=3, log=print, quiet=False):
    """their video -> sheets + one prompt per part (module docstring) -> the comp.json it writes"""
    if not os.path.isdir(_proj(slug)):
        raise SystemExit(f"[mapping] no project {slug} (projects/{slug})")
    rev = _proj(slug, "review"); os.makedirs(rev, exist_ok=True)
    old = _read(os.path.join(rev, "comp.json"), {}) or {}
    src = src or old.get("url") or old.get("video")
    if not src:
        raise SystemExit("usage: python -m studio.mapping timeline <slug> <competitor video file | YouTube url> [--vtt <file>] [--parts 3]")
    info = _video(slug, src, log)
    if vtt:
        if not os.path.isfile(vtt):
            raise SystemExit(f"[mapping] no such captions file: {vtt}")
        info["vtt"] = os.path.abspath(vtt)
    D = _vdur(info["video"]) or float(info.get("duration") or 0)
    if D <= 0:
        raise SystemExit(f"[mapping] could not read the length of {info['video']}")
    info["duration"] = round(D, 2)
    n = max(1, min(MAX_PARTS, int(parts or 3), max(1, int(D // 20))))   # (a part is 20 s at least)
    same = (old.get("video") == info["video"] and len(old.get("parts") or []) == n)
    for f in os.listdir(rev):                          # a stale sheet / prompt of an earlier run never mixes in; the agents' rows
        if re.fullmatch(r"comp_\d+_\d+\.jpg|comp_timeline_\d+\.prompt\.md|comp_f_[\d.]+\.jpg", f) or (    # stay when it is the
                not same and re.fullmatch(r"comp_timeline_\d+\.md", f)):                                     # same video + parts
            try:
                os.remove(os.path.join(rev, f))
            except OSError as e:                       # (open in a viewer on Windows: written over below, or left - said)
                log(f"[mapping] could not remove review/{f} ({type(e).__name__}) - close the program that shows it")
    words = vtt_words(info["vtt"]) if info.get("vtt") else []
    log(f"[mapping] their video: {info['video']} ({fmt(D)}), captions: "
        + (f"{len(words)} words ({info['vtt']})" if words else "none") + f" - sheets every {EVERY:g} s, {n} parts ...")
    tmp = tempfile.mkdtemp(prefix="rona_comp_")
    try:
        frames, cuts = _ffmpeg_frames(info["video"], tmp)
        if not frames:
            raise SystemExit("[mapping] no frames came out of the video - is it a video file?")
        meta_parts = []
        for k in range(1, n + 1):
            a, b = D * (k - 1) / n, D * k / n
            mine = [x for x in frames if a - 0.01 <= x[0] < b - 0.01 or (k == n and x[0] >= b - 0.01)]
            sheets = _sheets(mine, k, rev)
            open(os.path.join(rev, f"comp_timeline_{k}.prompt.md"), "w", encoding="utf-8").write(
                _tprompt(slug, k, n, a, b, info, sheets, cuts, words))
            meta_parts.append({"k": k, "a": round(a, 2), "b": round(b, 2), "sheets": [os.path.basename(p) for p, _, _ in sheets]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _write(os.path.join(rev, "comp_words.json"), {"words": words})
    comp = {k: info.get(k) for k in ("video", "url", "vid", "title", "channel", "duration", "vtt")}
    comp.update(parts=meta_parts, cuts=cuts, every=EVERY, made=time.time())
    _write(os.path.join(rev, "comp.json"), comp)
    log(f"[mapping] {len(frames)} frames on {sum(len(p['sheets']) for p in meta_parts)} sheets, {len(cuts)} scene cuts -> "
        + ", ".join(f"part {p['k']} {fmt(p['a'])}-{fmt(p['b'])} ({len(p['sheets'])} sheets)" for p in meta_parts)
        + (f" (a part is {D / n / 60:.0f} min: --parts {math.ceil(D / 720)} gives each agent about 12 min)" if D / n > 900 else ""))
    if not quiet:
        print(f"  Claude Code: ONE message with {n} Agent calls, subagent_type \"{MAP_AGENT}\" (Sonnet without CLAUDE.md; a session "
              f"that does not list it yet: model \"sonnet\"), run_in_background: true, each prompt = \"read "
              f"projects/{slug}/review/comp_timeline_<k>.prompt.md and follow it\" (each writes only review/comp_timeline_<k>.md). "
              f"OpenCode / Codex: the same with their sub-agent / task tool. No agent tool: do the parts yourself one after another "
              f"(same files). Then, once the plan is made (and its graphics pass merged): python -m studio.mapping map {slug}")
    return comp


def frame(slug, times, log=print, cues=False):
    """full-size frames of their video at these times -> review/comp_f_<s>.jpg (cues=True: the cue study's video -> cue_f_<s>.jpg)"""
    pre = "cue" if cues else "comp"
    comp = _read(_proj(slug, "review", f"{pre}.json"), {}) or {}
    v = comp.get("video")
    if not v or not os.path.isfile(v):
        raise SystemExit(f"[mapping] no {'cue study' if cues else 'competitor'} video for {slug}: python -m studio.mapping "
                         f"{'cues' if cues else 'timeline'} {slug} <video | url> first")
    out = []
    for x in times:
        t = secs(x)
        if t is None:
            raise SystemExit(f"[mapping] not a time: {x} (m:ss or seconds)")
        f = _proj(slug, "review", f"{pre}_f_{t:g}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-q:v", "3", f], check=True)
        out.append(f)
        log(f)
    return out


# ------------------------------------------------------------------ CUE STUDY: what is on screen on EVERY line (plain footage too)
# (2026-11-11, the GTA 6 gameplay section: "train Rona Studio with GTA 5 gameplay and teach it the visual cues". The counter timeline
# above lists only non-footage moments - for a gameplay video the footage IS the cue, so this study lists every spoken line with what
# the picture shows while it is said. The rows of one format's reference videos -> its CUE GRAMMAR (line kind -> what is shown, how
# many shots, how long, which camera / HUD / device), stored as the GTA format's catalogue key cue_grammar for the script writer.)
CUE_KINDS = (("HOOK", "the opening promise / the tease before the first entry"),
             ("ENTRY", "names the next item or its number (\"number 7: ...\")"),
             ("WHAT", "says what a thing is (a place, a car, an item, a character, a feature)"),
             ("WHERE", "where it is / how to get there (a region, a landmark, a route)"),
             ("HOW", "how to do it: steps, buttons, a method, a requirement (mission, time, weather)"),
             ("PROOF", "shows it happening / the result / a test being run"),
             ("MYTH", "states a claim or a rumour to test"),
             ("VERDICT", "true / false / busted / confirmed - the answer to a test"),
             ("FACT", "a number, a stat, lore, a reason why, a dev detail"),
             ("REFERENCE", "the real world, another game, a film, a developer or a trailer"),
             ("COMPARISON", "before / after, one thing vs another, GTA 5 vs GTA 6"),
             ("OPINION", "the narrator's own take, a joke, a reaction"),
             ("TRANSITION", "a bridge between two items, a recap"),
             ("CTA", "subscribe / like / sponsor / outro / channel talk"))
CUE_MODES = ("third person", "first person", "cinematic camera", "phone", "pause map", "menu", "loading / title screen",
             "photo-mode still / screenshot", "cutscene", "real-world picture / video", "other game / trailer", "facecam / creator",
             "editor graphic only")
CUE_HUD = ("on", "minimap only", "off", "menu / map UI", "n/a")
CUE_FRAMING = ("wide / establishing", "medium", "close-up / detail", "aerial / drone", "POV", "over the shoulder", "tracking / follow",
               "static", "slow pan", "camera zoom-in", "orbit")
CUE_CAPTURE = ("live play recording", "Rockstar Editor / director mode", "replay", "screenshot", "mod / trainer (spawned, slow-mo, "
               "teleport, god mode)", "trailer / official", "web picture", "stock / real video")
CUE_STRETCH = 240.0                  # s a cue part / a long video's stretch (~30-40 spoken lines)
CUE_LONG = 1200.0                    # a video longer than this is studied in 3 stretches (its hook, its middle, late on)


def cue_stretches(D, spec=None):
    """the windows of a video to study -> [(a, b)]: spec "m:ss-m:ss,m:ss-m:ss" (clamped to the video), else a video up to CUE_LONG
    whole in parts of ~CUE_STRETCH s, a longer one in 3 stretches of CUE_STRETCH s: its hook (0 s), ~45 % and ~80 % in"""
    if spec:
        out = []
        for part in re.split(r"[,;]\s*", str(spec).strip()):
            m = re.fullmatch(r"\s*([\d:.]+)\s*-\s*([\d:.]+)\s*", part)
            a, b = (secs(m.group(1)), secs(m.group(2))) if m else (None, None)
            if a is None or b is None or b - a < 5:
                raise SystemExit(f"[mapping] not a stretch: {part!r} (m:ss-m:ss, 5 s at least, comma between stretches)")
            a, b = max(0.0, a), min(float(D), b)
            if b - a >= 5:
                out.append((round(a, 2), round(b, 2)))
        if not out:
            raise SystemExit(f"[mapping] no stretch of {spec!r} falls inside the video ({fmt(D)})")
        return sorted(out)[:MAX_PARTS]
    if D <= CUE_LONG:
        n = max(1, min(MAX_PARTS, math.ceil(D / CUE_STRETCH - 0.15)))     # (a 4:10 video is one part, not a 4:00 + a 0:10)
        return [(round(D * (k - 1) / n, 2), round(D * k / n, 2)) for k in range(1, n + 1)]
    out = []
    for a in (0.0, D * 0.45, D * 0.80):
        a = min(a, D - CUE_STRETCH)
        if not out or a >= out[-1][1]:
            out.append((round(a, 2), round(min(D, a + CUE_STRETCH), 2)))
    return out


def _cprompt(slug, k, n, a, b, info, sheets, cuts, words, game="gta5"):
    """one cue agent's full instructions (review/cue_timeline_<k>.prompt.md)"""
    rv = f"projects/{slug}/review"
    lines = word_lines(words, a - 1, b + 1, chunk=4.0)
    cut = [c for c in cuts if a - 0.01 <= c < b]
    who = f'"{info.get("title")}"' + (f" ({info['channel']})" if info.get("channel") else "")
    g = {"gta5": "GTA 5", "gta6": "GTA 6", "online": "GTA Online"}.get(str(game).lower(), str(game))
    out = [f"# Cue study, part {k} of {n} - projects/{slug}",
           "STOP - everything you need is in THIS file and the sheets it names. Do NOT open, read or search any other file (no code, "
           "no style folder, no CLAUDE.md, no memory or notes). The ONE command you may run, only where a tile is too small to tell "
           f"what it shows or to read its text: {_py()} -m studio.mapping frame {slug} <m:ss> [<m:ss> ...] --cues (it writes "
           f"{rv}/cue_f_<seconds>.jpg, full size - Read it). Write the file ONCE with the Write tool, then reply with the one line.",
           f"{who} is a {g} gameplay video, {fmt(info.get('duration') or b)} long. We are teaching our video tool the VISUAL CUE of "
           "every line: EXACTLY what is on screen while the narrator says it. From your rows (and other agents' rows of other videos) "
           "the tool learns, per kind of line, what a gameplay video shows - so for a new script it can write the cue next to every "
           "line, find that cue in gameplay footage, or tell a creator exactly what to record. Nothing of theirs is copied into any "
           f"video. YOUR WINDOW: {fmt(a)}-{fmt(b)} of their video (part {k} of {n}" +
           (f"; {n - 1} other agent{'s' if n > 2 else ''} do the rest at the same time)." if n > 1 else ")."),
           "", "## What you do",
           f"1. LOOK at every sheet below, tile by tile (one frame every {EVERY:g} s, left to right, top to bottom, its time stamped "
           "top-left). Read what the picture shows: the place, the vehicle, the character, the item, the screen (phone / map / menu), "
           "the HUD (minimap, wanted stars, money, the area / street / vehicle name bottom-right, mission text and subtitles at the "
           "bottom) and anything drawn over it.",
           "2. Split THEIR WORDS (below) into the lines they speak - one row per sentence. A sentence during which the picture cuts to a "
           "different SUBJECT is still one row: write each subject in ON SCREEN with \"->\" in order (\"wide of the pier -> close-up of "
           "the hidden plaque\"). Pictures with no words over them (a silent showcase, a music gap) are a row too, their words \"-\".",
           "3. For EVERY row, plain gameplay INCLUDED (this is the point - the gameplay IS the cue), fill every column:",
           "   - LINE KIND, one of:"]
    out += [f"       {kd}: {what}" for kd, what in CUE_KINDS]
    out += ["   - ON SCREEN: the subject, concretely and by name when the picture or the HUD names it (\"Franklin's green Buffalo at the "
            "Vinewood sign at night\", \"pause map zoomed on Mount Chiliad, a waypoint set\", \"phone open on the iFruit app\") - not "
            "\"gameplay\" or \"a car\". When the subject is the thing the narrator names, say so (\"= the X named\"); when it is NOT "
            "(filler while they talk), start with \"FILLER:\".",
            "   - framing, one or two of: " + ", ".join(CUE_FRAMING),
            "   - mode, one of: " + ", ".join(CUE_MODES),
            "   - HUD, one of: " + ", ".join(CUE_HUD),
            "   - capture (how it was most likely recorded), one of: " + ", ".join(CUE_CAPTURE),
            "   - device over it: \"none\", or what is drawn on top (a title / number card, text label, arrow, red ring, zoom punch-in, "
            "freeze frame, split screen, map pin, burnt-in subtitles, counter, check / cross stamp, emoji / meme, blur ...) with its "
            "text",
            "   - ~dur: about how long the picture(s) of this line stay, in seconds (the SCENE CUTS below give exact seconds).",
            "4. Miss no line: every line said in your window gets a row, in time order (a sponsor read / a channel plug over a facecam "
            "too: kind CTA, mode \"facecam / creator\"). Group nothing.",
            "", "## Your output - the only thing you write",
            f"- {rv}/cue_timeline_{k}.md: a first line \"# Cue timeline {k}: {fmt(a)}-{fmt(b)}\", then one row per line, in time "
            "order, exactly:",
            "`m:ss | ~dur | LINE KIND | their words | ON SCREEN | framing | mode | HUD | capture | device over it`",
            "  e.g. `3:12 | ~5 s | WHERE | \"you'll find it behind the Del Perro pier, under the boardwalk\" | wide of Del Perro pier "
            "at sunset -> walk-up under the boardwalk to a hidden ladder = the place named | wide / establishing, tracking / follow | "
            "third person | minimap only | live play recording | text label \"DEL PERRO PIER\" bottom-left`",
            "  (no other columns; a \"|\" in their words or on screen is written \"/\"; a tile you cannot tell: describe what you see "
            "and add \"(unclear)\")",
            "- Then, after the rows, a block \"## PATTERNS\" with 3-8 bullets: what recurs in your window, with counts when you can "
            "(\"every ENTRY = a number card over a wide shot of the place, then 2-3 close-ups\", \"WHERE lines show the pause map with a "
            "waypoint, then the drive-up\", \"PROOF lines run 6-10 s, HUD on\").",
            f"- Then reply with one line: \"cue_timeline_{k}: N rows (the line kinds counted)\".",
            "", f"## The sheets ({len(sheets)})"]
    out += [f"- projects/{slug}/review/{os.path.basename(p)} - {fmt(t0)}-{fmt(t1)}" for p, t0, t1 in sheets]
    out += ["", "## Scene cuts in your window (m:ss.s): " + (", ".join(fmt1(c) for c in cut) if cut else "none found")]
    out += ["", "## THEIR WORDS (their captions: m:ss | words)"] + (lines or ["(no captions for this video: work from the pictures - "
                                                                            "one row per picture change, their words \"-\")"])
    return "\n".join(out)


def cues(slug, src=None, vtt=None, stretches=None, game="gta5", log=print, quiet=False):
    """a reference video -> sheets of each window + one CUE prompt per window (review/cue_*; the module docstring) -> cue.json"""
    if not os.path.isdir(_proj(slug)):
        raise SystemExit(f"[mapping] no project {slug} (projects/{slug})")
    rev = _proj(slug, "review"); os.makedirs(rev, exist_ok=True)
    old = _read(os.path.join(rev, "cue.json"), {}) or {}
    src = src or old.get("url") or old.get("video")
    if not src:
        raise SystemExit("usage: python -m studio.mapping cues <slug> <video file | YouTube url> [--vtt <file>] "
                         "[--stretches m:ss-m:ss,...] [--game gta5]")
    info = _video(slug, src, log)
    if vtt:
        if not os.path.isfile(vtt):
            raise SystemExit(f"[mapping] no such captions file: {vtt}")
        info["vtt"] = os.path.abspath(vtt)
    D = _vdur(info["video"]) or float(info.get("duration") or 0)
    if D <= 0:
        raise SystemExit(f"[mapping] could not read the length of {info['video']}")
    info["duration"] = round(D, 2)
    wins = cue_stretches(D, stretches)
    n = len(wins)
    same = old.get("video") == info["video"] and [(p.get("a"), p.get("b")) for p in old.get("parts") or []] == list(wins)
    for f in os.listdir(rev):                          # a stale sheet / prompt never mixes in; the agents' rows stay when it is the same
        if re.fullmatch(r"cue_\d+_\d+\.jpg|cue_timeline_\d+\.prompt\.md|cue_f_[\d.]+\.jpg", f) or (       # video + the same windows
                not same and re.fullmatch(r"cue_timeline_\d+\.md", f)):
            try:
                os.remove(os.path.join(rev, f))
            except OSError as e:
                log(f"[mapping] could not remove review/{f} ({type(e).__name__}) - close the program that shows it")
    words = vtt_words(info["vtt"]) if info.get("vtt") else []
    log(f"[mapping] cue study: {info['video']} ({fmt(D)}), captions: " + (f"{len(words)} words" if words else "none")
        + f" - {n} window{'s' if n > 1 else ''}: " + ", ".join(f"{fmt(a)}-{fmt(b)}" for a, b in wins))
    tmp = tempfile.mkdtemp(prefix="rona_cue_")
    try:
        frames, cuts = _ffmpeg_frames(info["video"], tmp)
        if not frames:
            raise SystemExit("[mapping] no frames came out of the video - is it a video file?")
        meta_parts = []
        for k, (a, b) in enumerate(wins, 1):
            mine = [x for x in frames if a - 0.01 <= x[0] < b - 0.01 or (k == n and b >= D - 0.01 and x[0] >= b - 0.01)]
            sheets = _sheets(mine, k, rev, pre="cue")
            open(os.path.join(rev, f"cue_timeline_{k}.prompt.md"), "w", encoding="utf-8").write(
                _cprompt(slug, k, n, a, b, info, sheets, cuts, words, game))
            meta_parts.append({"k": k, "a": a, "b": b, "sheets": [os.path.basename(p) for p, _, _ in sheets]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _write(os.path.join(rev, "cue_words.json"), {"words": words})
    meta = {k: info.get(k) for k in ("video", "url", "vid", "title", "channel", "duration", "vtt")}
    meta.update(parts=meta_parts, cuts=cuts, every=EVERY, game=game, made=time.time())
    _write(os.path.join(rev, "cue.json"), meta)
    log(f"[mapping] cue study: {sum(len(p['sheets']) for p in meta_parts)} sheets, {len(cuts)} scene cuts -> "
        + ", ".join(f"part {p['k']} {fmt(p['a'])}-{fmt(p['b'])}" for p in meta_parts))
    if not quiet:
        print(f"  Claude Code: ONE message with {n} Agent calls, subagent_type \"{MAP_AGENT}\" (Sonnet without CLAUDE.md; a session "
              f"that does not list it yet: model \"sonnet\"), run_in_background: true, each prompt = \"read "
              f"projects/{slug}/review/cue_timeline_<k>.prompt.md and follow it\" (each writes only review/cue_timeline_<k>.md). "
              f"Then, once a format's reference videos are all done: python -m studio.mapping cuegrammar <format id> {slug} [<slug> ...]")
    return meta


def read_cues(slug):
    """review/cue_timeline_<k>.md -> rows [{"t", "dur", "kind", "words", "on", "framing", "mode", "hud", "capture", "device", "k"}] in
    time order (header / separator / PATTERNS lines out) + {"patterns": [bullet, ...]} per part as the second value"""
    rows, pats, files = [], {}, []
    for f in glob.glob(_proj(slug, "review", "cue_timeline_*.md")):
        m = re.fullmatch(r"cue_timeline_(\d+)\.md", os.path.basename(f))
        if m:
            files.append((int(m.group(1)), f))
    for k, f in sorted(files):
        in_pat = False
        for ln in open(f, encoding="utf-8", errors="replace"):
            s = ln.strip()
            if re.match(r"#+\s*PATTERNS", s, re.I):
                in_pat = True; continue
            if in_pat:
                if re.match(r"[-*•]\s+", s):
                    pats.setdefault(k, []).append(re.sub(r"^[-*•]\s+", "", s))
                continue
            s = s.strip("`")
            if s.startswith("|"):
                s = s[1:]
            c = [x.strip() for x in s.split("|")]
            if len(c) < 5:
                continue
            ts = re.findall(r"\d{1,2}(?::\d{2}){1,2}(?:\.\d+)?", c[0])
            t = secs(ts[0]) if ts and re.match(r"\s*\d", c[0]) else None
            if t is None:
                continue
            d = re.search(r"\d+(?:\.\d+)?", c[1])
            c += [""] * (10 - len(c))
            if len(c) > 10:                              # a "|" inside the last cell (the device): kept
                c = c[:9] + [" | ".join(c[9:]).rstrip("|").strip()]
            rows.append({"t": t, "dur": float(d.group(0)) if d else 3.0, "kind": c[2].upper().split()[0] if c[2] else "",
                         "words": c[3].strip('"'), "on": c[4], "framing": c[5], "mode": c[6], "hud": c[7], "capture": c[8],
                         "device": c[9].rstrip("|").strip(), "k": k})
    rows.sort(key=lambda r: r["t"])
    return rows, pats


def _norm(v, allowed):
    """a cell -> the allowed value it names (its first words, as whole words - "minimap only" is never "on"; the longest first),
    else its own first words (lower case)"""
    low = str(v or "").lower()
    for x in sorted(allowed, key=len, reverse=True):
        key = x.lower().split(" /")[0].split(" (")[0].strip()
        if key and re.search(r"(?<![a-z])" + re.escape(key) + r"(?![a-z])", low):
            return x
    return re.split(r"[,(;]", low)[0].strip()[:30] or "-"


def _top(vals, n=3):
    from collections import Counter
    c = Counter(v for v in vals if v and v != "-")
    tot = sum(c.values()) or 1
    return [f"{v} {round(100 * x / tot)}%" for v, x in c.most_common(n)]


_FILLER = re.compile(r"\bfiller\b", re.I)   # a row marked FILLER anywhere in ON SCREEN ("FILLER: ...", "... (FILLER)", "x -> FILLER y")
#                                              (2026-11-11: only "FILLER:" at the start was counted - 8 % said, 20 % in the rows)


def cue_stats(rows):
    """rows -> {kind: {"n", "share", "secs", "mode", "hud", "framing", "device", "capture", "filler"}} (the counts the grammar agent
    starts from)"""
    by, tot = {}, len(rows) or 1
    for r in rows:
        by.setdefault(r["kind"] or "?", []).append(r)
    out = {}
    for kd, rs in sorted(by.items(), key=lambda x: -len(x[1])):
        durs = sorted(r["dur"] for r in rs)
        out[kd] = {"n": len(rs), "share": round(len(rs) / tot, 3), "secs": round(durs[len(durs) // 2], 1),
                   "mode": _top([_norm(r["mode"], CUE_MODES) for r in rs]),
                   "hud": _top([_norm(r["hud"], CUE_HUD) for r in rs]),
                   "framing": _top([_norm(r["framing"], CUE_FRAMING) for r in rs]),
                   "capture": _top([_norm(r["capture"], CUE_CAPTURE) for r in rs], 2),
                   "device": _top(["none" if str(r["device"]).strip().lower().startswith("none") else
                                   re.split(r"[,(\"]", str(r["device"]).lower())[0].strip()[:28] for r in rs]),
                   "cuts": round(sum(1 + str(r["on"]).count("->") for r in rs) / len(rs), 1),
                   "filler": round(sum(1 for r in rs if _FILLER.search(str(r["on"]))) / len(rs), 2)}
    return out


GRAMMAR_KEYS = ("kind", "share", "shows", "shots", "secs", "mode", "hud", "framing", "device", "capture", "example")
GRAMMAR_FIELD_MAX = 900          # characters a grammar field / rule / capture line keeps (a sanity limit only - never a silent cut)


def cuegrammar(fmt_id, slugs, log=print, quiet=False):
    """the cue rows of one format's reference videos -> research/gta_cues/<format>/: stats.json + CUE_GRAMMAR.prompt.md for ONE
    agent, who writes CUE_GRAMMAR.md (for people) + cue_grammar.json (for the tool: python -m studio.mapping cuesave)"""
    if not re.fullmatch(r"[a-z0-9_]+", str(fmt_id or "")):
        raise SystemExit(f"[mapping] not a format id: {fmt_id!r} (lower case, e.g. secrets, tips, s_did_you_know)")
    allrows, vids, pats = [], [], []
    for s in slugs:
        rows, pt = read_cues(s)
        meta = _read(_proj(s, "review", "cue.json"), {}) or {}
        if not rows:
            raise SystemExit(f"[mapping] no cue rows in projects/{s}/review/cue_timeline_<k>.md yet - run its cue agents first")
        name = f"{meta.get('vid') or s} - {meta.get('channel') or '?'}: {meta.get('title') or s}"
        vids.append({"slug": s, "vid": meta.get("vid"), "channel": meta.get("channel"), "title": meta.get("title"),
                     "rows": len(rows), "kinds": dict(sorted(((k, sum(1 for r in rows if r['kind'] == k)) for k in {r['kind'] for r in rows}),
                                                            key=lambda x: -x[1]))})
        for r in rows:
            allrows.append(dict(r, v=meta.get("vid") or s))
        pats += [f"{name} (part {k}): {p}" for k, ps in sorted(pt.items()) for p in ps]
    st = cue_stats(allrows)
    od = os.path.join(ROOT, "research", "gta_cues", fmt_id); os.makedirs(od, exist_ok=True)
    rel = os.path.relpath(od, ROOT).replace(os.sep, "/")
    _write(os.path.join(od, "stats.json"), {"format": fmt_id, "videos": vids, "rows": len(allrows), "kinds": st, "made": time.time()})
    fm = _read(os.path.join(ROOT, "library", "gta6", "formats", f"{fmt_id}.json"), {}) or {}
    p = [f"# Cue grammar for the GTA format \"{fmt_id}\"" + (f" ({fm.get('name')})" if fm.get("name") else ""),
         "STOP - everything you need is in THIS file. Do NOT open, read or search any other file. Write the two files ONCE with the "
         "Write tool, then reply with the one line.",
         f"{len(vids)} reference gameplay video{'s' if len(vids) > 1 else ''} of this format were studied line by line: for every line "
         "the narrator says, what is on screen. Turn that into the format's CUE GRAMMAR - the rules a script writer follows to put "
         "a visual cue next to every line of a NEW script, the editor follows to pick the shot, and a creator follows to record "
         "it. Generalise: no channel's name, no exact wording of theirs; their places / items only as examples of a KIND of shot.",
         ("Format promise: " + str(fm.get("promise"))) if fm.get("promise") else "",
         ("Format structure: " + json.dumps(fm.get("structure"), ensure_ascii=False)[:900]) if fm.get("structure") else "",
         "", "## What you write",
         f"1. {rel}/cue_grammar.json, exactly this shape (JSON, UTF-8):",
         '{"format": "' + fmt_id + '", "kinds": [{"kind": "WHERE", "share": 0.18, "shows": "the place wide with the minimap, then '
         'the detail", "shots": "2", "secs": "4-6", "mode": "third person", "hud": "minimap only", "framing": "wide -> close-up", '
         '"device": "text label with the place name", "capture": "live play recording", "example": "<one short made-up example line '
         '-> its cue>"}, ...], "rules": ["5-10 hard rules: what NEVER / ALWAYS happens on screen in this format"], "capture_how": '
         '["4-8 lines: how a creator records the shots this format needs (camera mode, HUD on/off, hold length, takes, time of '
         'day)"], "filler": "what the picture shows when a line has no concrete subject (and how often that happens)"}',
         "   - one entry in kinds per LINE KIND that is at least 3 % of the lines (merge rarer kinds into the nearest one or drop "
         "them), most common first; share = its fraction of the lines (the counts below), the other fields from the rows - the "
         "TYPICAL case, then \"or ...\" for a common second way.",
         f"2. {rel}/CUE_GRAMMAR.md: the same for people - a short intro (what this format shows, in 3 lines), a table line kind | "
         "share | what is shown | shots | secs | camera / HUD | device, the rules, the capture guide, then 6-10 real rows from the "
         "videos below as examples (time, words shortened, on screen).",
         f"3. Reply with one line: \"cue grammar {fmt_id}: N kinds, M rules\".",
         "", "## The videos", *[f"- {v['vid'] or v['slug']} - {v['channel']}: {v['title']} ({v['rows']} lines: "
                                + ", ".join(f"{k} {n}" for k, n in v["kinds"].items()) + ")" for v in vids],
         "", "## Counts per line kind (all videos; secs = median, cuts = pictures a line, filler = share of lines over filler)"]
    p += [f"- {kd}: {x['n']} lines ({round(100 * x['share'])}%), {x['secs']} s, {x['cuts']} pictures a line, filler {round(100 * x['filler'])}%"
          f" | mode {', '.join(x['mode'])} | HUD {', '.join(x['hud'])} | framing {', '.join(x['framing'])} | device "
          f"{', '.join(x['device'])} | capture {', '.join(x['capture'])}" for kd, x in st.items()]
    p += ["", "## What the study agents saw recurring (their PATTERNS)"] + [f"- {x}" for x in pats] if pats else []
    p += ["", "## Every row (video | m:ss | ~dur | kind | words | on screen | framing | mode | HUD | capture | device)"]
    p += [f"{r['v']} | {fmt(r['t'])} | {r['dur']:g} s | {r['kind']} | {r['words'][:160]} | {r['on'][:220]} | {r['framing']} | "
          f"{r['mode']} | {r['hud']} | {r['capture']} | {r['device'][:120]}" for r in allrows]
    open(os.path.join(od, "CUE_GRAMMAR.prompt.md"), "w", encoding="utf-8").write("\n".join(x for x in p if x is not None))
    log(f"[mapping] cue grammar {fmt_id}: {len(allrows)} lines of {len(vids)} video{'s' if len(vids) > 1 else ''}, "
        f"{len(st)} line kinds -> {rel}/CUE_GRAMMAR.prompt.md")
    if not quiet:
        print(f"  Claude Code: ONE Agent call, subagent_type \"{MAP_AGENT}\" (Sonnet without CLAUDE.md; a session that does not list "
              f"it yet: model \"sonnet\"), prompt = \"read {rel}/CUE_GRAMMAR.prompt.md and follow it\" -> {rel}/cue_grammar.json + "
              f"CUE_GRAMMAR.md. Then: python -m studio.mapping cuesave {fmt_id} {rel}/cue_grammar.json")
    return st


def cuesave(fmt_id, path, also=(), log=print):
    """a checked cue_grammar.json -> the GTA format's catalogue key cue_grammar (library/gta6/formats/<id>.json, also into the
    formats named in also): the script writer reads the catalogue, so its lines get their cues from it"""
    g = _read(path if os.path.isabs(path) else os.path.join(ROOT, path))
    if not isinstance(g, dict) or not isinstance(g.get("kinds"), list) or not g["kinds"]:
        raise SystemExit(f"[mapping] {path}: not a cue grammar (needs \"kinds\": [...] - python -m studio.mapping cuegrammar first)")
    long_ = []

    def txt(v, where):                                  # the whole text (2026-11-11: a 240-char cut dropped rules' checkable ends and
        s = re.sub(r"\s+", " ", str(v or "")).strip()   # the console "not capturable" fallbacks) - only a runaway field is cut, at a
        if len(s) > GRAMMAR_FIELD_MAX:                  # word, and said
            long_.append(where)
            s = s[:GRAMMAR_FIELD_MAX].rsplit(" ", 1)[0] + " ..."
        return s
    kinds = []
    for x in g["kinds"]:
        if not isinstance(x, dict) or not str(x.get("kind") or "").strip() or not str(x.get("shows") or "").strip():
            raise SystemExit(f"[mapping] {path}: every kind needs \"kind\" and \"shows\" ({str(x)[:120]})")
        kinds.append({k: (round(float(x[k]), 3) if k == "share" and isinstance(x.get(k), (int, float)) else txt(x[k], f"{x['kind']}.{k}"))
                      for k in GRAMMAR_KEYS if x.get(k) not in (None, "")})
    keep = {"kinds": kinds,
            "rules": [txt(r, f"rule {i + 1}") for i, r in enumerate(g.get("rules") or []) if str(r).strip()][:12],
            "capture_how": [txt(r, f"capture_how {i + 1}") for i, r in enumerate(g.get("capture_how") or []) if str(r).strip()][:12],
            "filler": txt(g.get("filler"), "filler"),
            "studied": time.strftime("%Y-%m-%d")}
    if long_:
        log(f"[mapping] WARNING: cut at {GRAMMAR_FIELD_MAX} characters (shorten them in the grammar): " + ", ".join(long_))
    done = []
    for fid in [fmt_id, *[a for a in also if a and a != fmt_id]]:
        fp = os.path.join(ROOT, "library", "gta6", "formats", f"{fid}.json")
        cat = _read(fp)
        if not isinstance(cat, dict):
            raise SystemExit(f"[mapping] no GTA format {fid} (library/gta6/formats/{fid}.json)")
        cat["cue_grammar"] = keep
        _write(fp, cat)
        done.append(fid)
    log(f"[mapping] cue grammar saved: {len(kinds)} line kinds, {len(keep['rules'])} rules -> " +
        ", ".join(f"library/gta6/formats/{f}.json" for f in done))
    return keep


# ------------------------------------------------------------------ their rows, our shots, and where their beats fall in ours
def read_timeline(slug):
    """review/comp_timeline_<k>.md -> rows [{"t", "dur", "kind", "shows", "words", "k"}] in time order (header / separator rows,
    lines that are no row, out)"""
    rows, files = [], []
    for f in glob.glob(_proj(slug, "review", "comp_timeline_*.md")):
        m = re.fullmatch(r"comp_timeline_(\d+)\.md", os.path.basename(f))   # (never a .prompt.md)
        if m:
            files.append((int(m.group(1)), f))
    for k, f in sorted(files):
        for ln in open(f, encoding="utf-8", errors="replace"):
            ln = ln.strip().strip("`")
            if ln.startswith("|"):
                ln = ln[1:]
            c = [x.strip() for x in ln.split("|", 4)]
            if len(c) < 4:
                continue
            ts = re.findall(r"\d{1,2}(?::\d{2}){1,2}(?:\.\d+)?", c[0])   # "2:06", "1:02:03", a range "2:06-2:12"
            t = secs(ts[0]) if ts and re.match(r"\s*\d", c[0]) else None
            if t is None:
                continue
            d = re.search(r"\d+(?:\.\d+)?", c[1])
            dur = float(d.group(0)) if d else (max(0.5, secs(ts[1]) - t) if len(ts) > 1 else 3.0)
            rows.append({"t": t, "dur": dur, "kind": c[2], "shows": c[3], "words": (c[4] if len(c) > 4 else "").rstrip("|").strip(),
                         "k": k})
    rows.sort(key=lambda r: r["t"])
    return rows


def _stem(w):
    """a word -> its match key: a number of 10 and more as digits (no commas), a content word's first 6 letters; None = not one"""
    w = w.strip(".,'")
    if re.fullmatch(r"\d[\d,]*(?:\.\d+)?", w):
        v = w.replace(",", "")
        try:
            return (v.rstrip("0").rstrip(".") if "." in v else v) if float(v) >= 10 else None
        except ValueError:
            return None
    if len(w) >= 4 and w not in _STOP and not w.isdigit():
        return w[:6] if len(w) > 6 else w
    return None


def _words(text):
    return re.findall(r"[a-z0-9][a-z0-9',.]*", str(text).lower().replace("’", "'"))


def _toks(text):
    """the content words of a text (first 6 letters of long ones) + its numbers of 10 and more (digits, no commas)"""
    return {x for x in map(_stem, _words(text)) if x}


def _shown(keys, text, n=3):
    """the words of `text` behind these match keys (for the hint), most telling first"""
    out = []
    for w in _words(text):
        k = _stem(w)
        if k in keys and w.strip(".,'") not in out:
            out.append(w.strip(".,'"))
    return out[:n] or sorted(keys)[:n]


def _footage(sid, src, miss, pdir):
    """what a shot's footage is now: 'video: <title>', 'CARD - no footage', '... | WEAK: <the review's problem>', 'not fetched yet'"""
    e = src.get(str(sid))
    if e is None:
        return "not fetched yet", None
    if e.get("kind") == "card" or not e.get("file"):
        return "CARD - no footage", "card"
    title = " ".join(str(e.get("title") or e.get("query") or os.path.basename(str(e["file"]))).split())[:64]
    weak = "a redo kept a known miss" if e.get("kept") else None
    m = miss.get(int(sid)) if str(sid).isdigit() else None
    if m and not weak and m.get("redone") != "new":
        seen = m.get("seen") if isinstance(m.get("seen"), list) else None
        f = os.path.join(pdir, str(e["file"]))
        try:
            same = (seen and len(seen) >= 6 and isinstance(seen[5], list) and len(seen[5]) == 2
                    and [os.path.getsize(f), int(os.path.getmtime(f))] == [int(seen[5][0]), int(seen[5][1])])
        except OSError:
            same = False
        if same or (seen and len(seen) >= 5 and seen[4] == e.get("file") and not (len(seen) >= 6 and isinstance(seen[5], list))):
            weak = str(m.get("problem") or "the review's miss")[:80]
    return f"{e.get('kind') or '?'}: {title}" + (f" | WEAK: {weak}" if weak else ""), ("weak" if weak else "ok")


def _gnow(s):
    from studio import plan_agents as PA
    return PA._gnow(s)


def _cut(s, n):
    """a cell cut to whole words (n characters at most)"""
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " ..."


def _mprompt(slug, k, n, part, rows, before, after, st, q, theirs, likely, comp, rules, media_list, subject):
    """one mapping agent's full instructions (plan_parts/map_<k>.prompt.md); theirs = every moment of their timeline as lines
    ("*" first = a likely beat in this part), likely = how many"""
    from studio import plan_agents as PA
    t0, t1 = part["t0"], part["t1"]
    style = PA._style_block(st, subject, k, n, media=bool(media_list))
    full = (q or {}).get("full") or []
    who = f'"{comp.get("title") or "their video"}"' + (f" ({comp['channel']})" if comp.get("channel") else "")
    ex = {"shots": [{"id": "<a shot id from YOUR table>", "template": {"type": "<one of the style's templates>",
                                                                       "<its parameter>": "<OUR words / numbers of that shot>",
                                                                       "at_word": "<the word of that shot it comes on with>"},
                     "overlays": [], "why": "<their m:ss + DEVICE KIND you mapped, or WEAK FOOTAGE>"},
                    {"id": "<another shot id>", "template": None, "why": "<why it goes>"}]}
    out = [f"# Counter mapping, part {k} of {n} - projects/{slug}",
           "STOP - everything you need is in THIS file. Do NOT open, read or search any other file (no code, no style folder, no "
           "CLAUDE.md, no memory or notes, no sheets) and run no command. Work in one pass from this file, write the JSON ONCE with "
           "the Write tool, then reply with the one line.",
           f"Our faceless video tells the SAME story as the competitor's video {who}. At every story beat where they show an "
           "animation (a map, a chart, a diagram, a 3D render, a tag / label, a document page, a split screen, a name plate, a big "
           "number, a time plate / time jump, text on black, callouts), OUR video shows OUR version of it at the same beat - built "
           f"with OUR style's templates ({st.get('name') or st.get('id')}) and OUR facts. You do part {k} of {n} of our video "
           f"({t0:.1f}-{t1:.1f} s, {len(rows)} shots)" + (f"; {n - 1} other agent{'s' if n > 2 else ''} do the other parts at the "
                                                         f"same time" if n > 1 else "") +
           "; a merge checks every graphic (the graphics pass's own checks) and writes them into plan.json.",
           "", "## Your output - the only thing you do",
           f"- Write ONLY this file, plain JSON: projects/{slug}/plan_parts/map_{k}.json = {{\"shots\": [<row>, ...]}} - one row per "
           "shot you CHANGE (leave the others out), like this (no comments in the file):", json.dumps(ex, ensure_ascii=False),
           "- \"template\": the shot's whole new template (it replaces the one it has); null removes its template. \"overlays\": the "
           "shot's COMPLETE new overlay list - [] clears them (do it when your template replaces a caption overlay: one graphic a "
           "shot); leave the key out to keep them. \"why\": their m:ss + the device you mapped (or WEAK FOOTAGE).",
           "- Nothing else: a shot's start, kind, queries and footage are fixed. Edit no other file (never plan.json, words.json, "
           "sources.json, the g<k>.json files or any code).",
           f'- Then reply with one line: "map_{k}: R rows, M mapped from their timeline, F full-screen".',
           "", "## How to map",
           "- Go through THEIR TIMELINE below (every moment of theirs: a counter script tells the beats in its own order, so a beat of "
           "your part can be anywhere in their video; \"*\" = a likely one for your part). For each moment find the shot of OURS (your "
           "table) where our narration tells the SAME beat - the \"-> ours\" hints are shared names / numbers (right about half the "
           "time: check the words yourself; a hint into another part is that agent's) - and give that shot OUR template that shows "
           "the same thing: their map -> our map / route template; their "
           "chart -> our chart; their time plate / time jump -> our time plate / time jump; their document / report / article page "
           "-> our document template; their split screen -> our split; their name plate -> our name plate; their big number -> our "
           "number template; their callouts, diagram or 3D render of a part -> our callouts on the shot's picture, or the closest "
           "HONEST template of ours that shows the same thing with OUR facts (a chart for a descent, a route map for \"where\").",
           "- A beat of theirs that our narration does not tell: skip it. A shot of ours with no beat of theirs keeps what it has "
           "(the style's graphics pass placed those) - unless its footage is CARD / WEAK (next rule).",
           "- CARD (no footage) / WEAK footage: that shot gets a FULL-SCREEN template when its words carry its trigger"
           + (f" ({', '.join(full)})" if full else " (one the style's notes say draws its own page / stage)") +
           ". A shot with good footage of the exact thing named keeps its picture visible: an over-footage template there.",
           "- One template a shot - it replaces what the shot has. Never two full-screen templates on consecutive shots, unless both "
           "are CARD / WEAK. Keep the style's rhythm (its notes below): a shot that already has the right template keeps it (leave "
           "it out of your file); you may remove a weaker caption next to a mapped beat (\"template\": null) where they would crowd.",
           "- " + PA.TPL_WORD.replace("your sentence list", "THAT shot's words in the table"),   # (2026-11-15 review: a mapped
           #                                                     template came on with its shot, seconds before its word)
           "- No text cards: never a plain statement alone on a dark page (a question card, a title / statement card). A quote "
           "template only for a real quote our narration reads out.",
           "", "## Facts - the merge checks the numbers, the rest is your job",
           "- Every name, fact and number on screen is OURS: what OUR narration says in that shot (its words in the table). Their "
           "timeline only says WHERE an animation goes and WHAT KIND it is - never copy their text, names, numbers or claims.",
           "- Keep every hedge of our words on screen (\"reported\", \"about\", \"claimed\", \"not confirmed\", \"according to\"): never a "
           "cause, a guess or a rumour as a fact.",
           PA.GFX_NUM_RULE,
           "- A name plate / a person's picture only on a shot whose footage shows that person - never a stranger as them.",
           "- A map: the real coordinates of the places OUR words name, in the format the template asks; a place our words do not "
           "name is never pinned.",
           "- Never \"t0\" / \"dur\"; no \"bg\" / \"img\" / \"src\" of your own (the renderer fills them from the shot's own footage); a "
           "\"<placeholder>\" text is dropped."]
    if media_list:
        out.append("- A picture of ANOTHER shot: img_a / img_b / imgs (or src, for a template that draws one picture: callouts on a "
                   "photo) of the style's own templates may be \"media:<shot id>\" of a shot in the FOOTAGE list at the end whose "
                   "footage shows exactly that thing (never in any other key; the merge gives your shot its own copy of that "
                   "picture, and drops one whose shot has no footage) - left out, the template shows the shot's own footage.")
    out += ["", "## The member's rules (they beat the style)",
            rules.strip() if rules else "(no rules given - follow the style, its graphics included)",
            "", "## Our shots in your part (id | start-end s (length) | kind | its graphics now | footage | the words spoken over it)"]
    out += [f"{r['id']} | {r['t0']:.1f}-{r['t1']:.1f} ({r['t1'] - r['t0']:.1f} s) | {r['shot'].get('kind')} | {_gnow(r['shot'])} | "
            f"{r['foot']} | \"{r['said']}\"" for r in rows]
    if before or after:
        out += ["", "## Context only (other parts' shots - change nothing there)"]
        out += [f"{w}: {r['id']} | {r['t0']:.1f} s | {_gnow(r['shot'])} | \"{r['said']}\"" for w, rs in (("before", before), ("after", after))
                for r in rs]
    out += ["", f"## THEIR TIMELINE - all {len(theirs)} moments; the {likely} marked \"*\" are likely beats of your part, in full (* their "
                f"m:ss | ~dur | DEVICE KIND | what it shows | their words | the likely beat in ours), the others short (m:ss | KIND | what it "
                f"shows | their words | hint) - one of them can still be yours"]
    out += theirs or ["(no moment of theirs: map only the CARD / WEAK shots)"]
    if media_list:
        out += ["", "## FOOTAGE you can point a picture at (\"media:<shot id>\": id | kind | what the clip is)"] + media_list
    if style:
        out += ["", "## The style (its planner notes: follow what they say about templates - the shots, their kinds and queries are "
                    "fixed now)", style]
    return "\n".join(out)


def map_(slug, parts=3, log=print, quiet=False):
    """our plan + their timeline -> plan_parts/map_<k>.prompt.md + mapmeta.json -> [(k, n_shots, n_their_rows)]"""
    from studio import plan_agents as PA, plan_gemini as PG, styles as _styles
    pdir = _proj(slug)
    plan = _read(os.path.join(pdir, "plan.json"))
    if not plan or not plan.get("shots"):
        raise SystemExit(f"[mapping] {slug}: no plan.json yet - plan first (python -m studio.plan_gemini {slug})")
    wd = _read(os.path.join(pdir, "words.json"))
    if not wd or not wd.get("words"):
        raise SystemExit(f"[mapping] {slug}: no words.json")
    theirs = read_timeline(slug)
    if not theirs:
        raise SystemExit(f"[mapping] {slug}: no competitor timeline (review/comp_timeline_<k>.md) - python -m studio.mapping timeline "
                         f"{slug} <their video> first, and its agents")
    st = _styles.get(plan["style"]) if plan.get("style") else None
    if not st or not PA.style_templates(st):
        raise SystemExit(f"[mapping] {slug}: the plan's style ({plan.get('style')!r}) has no templates - nothing to map their animations "
                         f"onto")
    comp = _read(os.path.join(pdir, "review", "comp.json"), {}) or {}
    cw = [(float(t), w) for t, w in ((_read(os.path.join(pdir, "review", "comp_words.json"), {}) or {}).get("words") or [])]
    D = float(comp.get("duration") or max(r["t"] + r["dur"] for r in theirs))
    words = wd["words"]
    T = float(wd.get("duration") or words[-1]["e"])
    shots = sorted(plan["shots"], key=PA._start)
    if any(not isinstance(s.get("id"), int) or isinstance(s.get("id"), bool) for s in shots):
        raise SystemExit(f"[mapping] {slug}: plan.json has shots without an id - not a planned video")
    src = _read(os.path.join(pdir, "sources.json"), {}) or {}
    miss = {}
    for m in _read(os.path.join(pdir, "review", "misses.json"), []) or []:
        if isinstance(m, dict) and isinstance(m.get("id"), int) and m.get("ok") is False:
            miss[m["id"]] = m
    rows = []
    for i, s in enumerate(shots):
        end = float(shots[i + 1]["start"]) if i + 1 < len(shots) else T + 1
        foot, fk = _footage(s["id"], src, miss, pdir)
        nums = PG.spoken_numbers(words, float(s["start"]), end, spelled=True)
        said = PA._said(words, float(s["start"]), end)
        rows.append({"id": s["id"], "t0": float(s["start"]), "t1": min(end, T), "said": said, "shot": s, "foot": foot, "fk": fk,
                     "tok": _toks(said) | {str(int(x)) for x in nums if float(x).is_integer() and x >= 10}})
    n = max(1, min(int(parts or 3), MAX_PARTS, max(1, len(rows) // 5)))
    bounds = [0] + PA._gseams(shots, n, T) + [len(rows)]
    n = len(bounds) - 1
    part_of = {}
    for k in range(1, n + 1):
        for r in rows[bounds[k - 1]:bounds[k]]:
            part_of[r["id"]] = k
    df = {}
    for r in rows:
        for x in r["tok"]:
            df[x] = df.get(x, 0) + 1
    N = len(rows)
    idf = {x: math.log((N + 1) / (c + 0.5)) for x, c in df.items()}
    by_t = [r["t0"] for r in rows]
    for h in theirs:                                   # the likely beat in ours: shared names / numbers (idf), a little weight on
        their = _toks(f"{h['words']} {h['shows']} {words_at(cw, h['t'] - 1, h['t'] + h['dur'] + 1)}")   # the same point of the
        rel, sc = (h["t"] / D if D else 0.0), []                                                          # story (a counter
        for i, r in enumerate(rows):                                                                      # script reorders it)
            nxt = rows[i + 1] if i + 1 < len(rows) else None
            hit = their & (r["tok"] | (nxt["tok"] if nxt else set()))
            s_ = sum(idf.get(x, 0) for x in hit)
            if s_ >= MATCH_MIN:
                keys = set(sorted(hit, key=lambda x: -idf.get(x, 0))[:4])
                sc.append((s_ * (1 - 0.6 * min(1.0, abs(r["t0"] / T - rel) / 0.5)), i,
                           _shown(keys, r["said"] + " " + (nxt["said"] if nxt else ""))))
        h["top"] = sorted(sc, key=lambda x: -x[0])[:3]
        pos_t = rel * T
        h["pi"] = max(0, min(len(rows) - 1, next((i for i in range(len(by_t)) if by_t[i] > pos_t), len(by_t)) - 1))
        h["parts"] = {part_of[rows[i]["id"]] for _, i, _ in h["top"]} or {part_of[rows[h["pi"]]["id"]]}

    def theirs_for(k):
        """every moment of theirs (a beat can sit anywhere in a counter script): "*" = a likely beat in part k, in full; the others
        short (their kind, a little of what it shows, their words, the first hint)"""
        out = []
        for h in theirs:
            mine = k in h["parts"]
            top = h["top"] if mine else h["top"][:1]
            where = lambda i: f" [part {part_of[rows[i]['id']]}]" if part_of[rows[i]["id"]] != k else ""
            hint = ("-> ours: " + ", ".join(f"shot {rows[i]['id']}{where(i)} ({', '.join(w if mine else w[:2])})" for _, i, w in top)
                    if top else f"no shared names; same point ~shot {rows[h['pi']]['id']}{where(h['pi'])}")
            out.append(f"* {fmt(h['t'])} | ~{h['dur']:g} s | {_cut(h['kind'], 44)} | {_cut(h['shows'], 200)} | {_cut(h['words'], 130) or '-'} | "
                       f"{hint}" if mine else f"  {fmt(h['t'])} | {_cut(h['kind'], 30)} | {_cut(h['shows'], 60)} | "
                                               f"{_cut(h['words'], 80) or '-'} | {hint}")
        return out
    j = PA._job(slug)
    rules = PA._rules(j)
    q = PA.gquota(st)
    media_list = []
    if _media_tpls(st):                                # only a member's OWN template keeps a picture of another shot (the merge
        for r in rows:                                 # checks it as written; a shared style's - Signal - drops it whole)
            e = src.get(str(r["id"])) or {}
            if e.get("file") and e.get("kind") in ("video", "image") and os.path.isfile(os.path.join(pdir, str(e["file"]))):
                media_list.append(f"{r['id']} | {e.get('kind')} | " + " ".join(str(e.get("title") or e.get("query") or "").split())[:70])
    pd = os.path.join(pdir, "plan_parts"); os.makedirs(pd, exist_ok=True)
    for f in os.listdir(pd):
        if re.fullmatch(r"map_\d+\.prompt\.md|map_\d+\.json|mapmeta\.json", f):
            os.remove(os.path.join(pd, f))             # a stale part of an earlier map (other parts / an older plan) is never merged
    meta_parts, made = [], []
    for k in range(1, n + 1):
        a, b = bounds[k - 1], bounds[k]
        t0 = 0.0 if k == 1 else rows[a]["t0"]
        t1 = rows[b]["t0"] if b < len(rows) else T
        likely = sum(1 for h in theirs if k in h["parts"])
        part = {"k": k, "t0": round(t0, 3), "t1": round(t1, 3), "ids": [r["id"] for r in rows[a:b]], "shots": b - a, "likely": likely}
        txt = _mprompt(slug, k, n, part, rows[a:b], rows[max(0, a - 2):a], rows[b:b + 2], st, q, theirs_for(k), likely, comp, rules,
                       media_list, plan.get("subject") or "")
        open(os.path.join(pd, f"map_{k}.prompt.md"), "w", encoding="utf-8").write(txt)
        meta_parts.append(part)
        made.append((k, b - a, likely))
    _write(os.path.join(pd, "mapmeta.json"), {"slug": slug, "style": plan.get("style"), "made": time.time(), "rows": len(theirs),
                                              "parts": meta_parts})
    log(f"[mapping] {len(rows)} shots of ours -> {n} parts, {len(theirs)} moments of theirs (every part sees all of them): "
        + ", ".join(f"map_{p['k']} {p['t0']:.0f}-{p['t1']:.0f} s ({p['shots']} shots, {p['likely']} likely beats)" for p in meta_parts)
        + f"; CARD / WEAK shots: {sum(1 for r in rows if r['fk'] in ('card', 'weak'))}")
    if not quiet:
        print(f"  Claude Code: ONE message with {n} Agent calls, subagent_type \"{MAP_AGENT}\" (Sonnet without CLAUDE.md; a session "
              f"that does not list it yet: model \"sonnet\"), run_in_background: true, each prompt = \"read "
              f"projects/{slug}/plan_parts/map_<k>.prompt.md and follow it\" (each writes only plan_parts/map_<k>.json). OpenCode / "
              f"Codex: the same with their sub-agent / task tool. No agent tool: do the parts yourself one after another. When ALL "
              f"are done, BEFORE render_parts: python -m studio.mapping merge {slug}")
    return made


# ------------------------------------------------------------------ the rows -> the graphics split -> graphics-merge
_MEDIA_KEYS = ("img_a", "img_b", "img", "src", "bg", "map_img", "under", "into", "fg")   # picture keys (+ imgs): hf_build resolves
#              a "media:<shot id>" in ANY key since 2026-11-15 - any picture key keeps one (_pic_key: src2 / img_3 / photo too)
_PIC_STEMS = set(_MEDIA_KEYS) | {"photo", "image", "pic", "still", "cutout", "clip", "video"}
_PIC_KEYS = {"img_a", "img_b", "imgs", "src"}            # the keys a mapping row may point at another shot's footage


def _pic_key(k):
    """a picture key of a template: img / src / bg / photo ... and the same with a number (a reaped card's src2 / src3, img_3)"""
    return isinstance(k, str) and (k in _PIC_STEMS or re.sub(r"_?\d+$", "", k) in _PIC_STEMS)


def _utpl():
    """the member templates' names (user_styles.template_names()): the only templates graphics-merge keeps as written"""
    try:
        from studio import user_styles as US
        return set(US.template_names())
    except Exception:                                  # noqa: BLE001
        return set()


def _raw_params(name):
    """every parameter a template function takes (its raw signature: src / img / bg too - plan_agents._tparams leaves those out)"""
    import inspect
    from studio import motion as M
    try:
        return set(inspect.signature(getattr(M, name)).parameters)
    except (AttributeError, TypeError, ValueError):
        return set()


def _media_tpls(st):
    """the style's templates that may show a picture of ANOTHER shot ("media:<shot id>" in img_a / img_b / imgs / src): only a
    member's own template (user_styles.template_names() - graphics-merge keeps it as written) that takes one of those keys. A
    shared style's template (Signal's compare_panels) is checked by plan_gemini._shared, which drops a template holding a media
    ref whole: no media list, no media notes there"""
    if not st:
        return []
    ut = _utpl()
    from studio import plan_agents as PA
    return [t for t in PA.style_templates(st) if t in ut and _raw_params(t) & _PIC_KEYS]


def _deep_copies(v, has, copy):
    """(2026-11-25, bug mwux6b5c) a member template's deeper "media:<shot id>" (a card row's items[].i.src, a [picture, label] row)
    -> (v with each one copy(ref, n) - n counts 1, 2 ... - or None when nothing is left, the refs whose shot has no footage on disk):
    such a ref takes its list item with it (the dict / the row holding it); a null or any other value stays"""
    gone_, n_, GONE = [], [0], object()

    def walk(x, depth):
        if isinstance(x, str):
            if depth > 0 and x.startswith("media:"):
                if not has(x):
                    gone_.append(x)
                    return GONE
                n_[0] += 1
                return copy(x, n_[0])
            return x
        if depth >= 5 or not isinstance(x, (dict, list)):
            return x
        out = {} if isinstance(x, dict) else []
        for k_, y in (x.items() if isinstance(x, dict) else enumerate(x)):
            ny = walk(y, depth + 1)
            if ny is GONE:
                if isinstance(x, dict) or depth > 0:
                    return GONE
                continue
            if isinstance(x, dict):
                out[k_] = ny
            else:
                out.append(ny)
        return out

    nv = walk(v, 0)
    return (None if nv is GONE or nv == [] or nv == {} else nv), gone_


def _media_ok(tp, src, pdir, sid=None, utpl=None):
    """a template's "media:<shot id>" pictures -> (template, notes). Only a member's own template (utpl; None = read it) keeps one,
    in a picture key (_pic_key: img_a / img_b / img / src / bg ... a reaped card's src2 - 2026-11-15) or imgs, for a shot whose
    footage is on disk - as a COPY of that shot's file made now for this shot (studio.srcjson.own_copy:
    projects/<slug>/media/shot_<sid>_<key>.<ext>, a template path): a "media:" ref read the other
    shot's file at render time - a later `review cards` made it a device with no file (TypeError, the render stopped) or a re-cut
    swapped the picture. Any other template loses its media values (it stays, showing its own shot's footage; a shared style's
    check dropped the whole template), never in a text key either (it would print it)"""
    from studio import plan_gemini as PG, srcjson as SJ
    ut = _utpl() if utpl is None else utpl
    mine = tp.get("type") in ut

    def has(v):
        e = src.get(str(v)[6:].strip()) or {}
        return bool(e.get("file")) and os.path.isfile(os.path.join(pdir, str(e["file"])))

    def copy(v, key):
        e = src.get(str(v)[6:].strip()) or {}
        return SJ.own_copy(pdir, sid, key, str(e["file"])) if sid is not None else v
    out, notes = dict(tp), []
    for k, v in tp.items():
        if k == "type":
            continue
        media = [x for x in PG._vals(v) if isinstance(x, str) and x.startswith("media:")]
        if not media:
            continue
        if not mine:
            out.pop(k); notes.append(f"its {k} {', '.join(media)[:40]!r} left out (only a member's own template shows a picture of "
                                     f"another shot - it keeps its own footage)")
        elif _pic_key(k) and isinstance(v, str):
            if not has(v):
                out.pop(k); notes.append(f"its {k} {v!r} left out (that shot has no footage on disk)")
            else:
                out[k] = copy(v, k)
        elif isinstance(v, dict) or (isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v)):
            nv, gone = _deep_copies(v, has, lambda x, n, k=k: copy(x, f"{k}{n}"))   # (2026-11-25, bug mwux6b5c: a member card row's
            if gone:                                                                  #  items[].i.src - each a copy for this shot,
                notes.append(f"its {k} item(s) with {', '.join(gone)[:60]} left out (that shot has no footage on disk)")   # never
            if nv is None:                                                            #  the whole key lost)
                out.pop(k); notes.append(f"its {k} has nothing left with a picture - left out")
            else:
                out[k] = nv
        elif k == "imgs" and isinstance(v, list):
            keep = [(n, x) for n, x in enumerate(v) if not (isinstance(x, str) and x.startswith("media:")) or has(x)]
            if len(keep) != len(v):
                notes.append(f"its imgs {', '.join(str(x) for n, x in enumerate(v) if n not in {m for m, _ in keep})} left out "
                             f"(no footage on disk)")
                if isinstance(out.get("captions"), list) and len(out["captions"]) == len(v):
                    out["captions"] = [out["captions"][n] for n, _ in keep]
            new = [copy(x, f"imgs{n + 1}") if isinstance(x, str) and x.startswith("media:") else x for n, x in keep]
            if new:
                out["imgs"] = new
            else:
                out.pop("imgs")
        else:
            out.pop(k); notes.append(f"its {k} left out (a \"media:<shot id>\" picture only goes in a picture key: img / src / bg / "
                                     f"img_a / img_b / src2 ... / imgs)")
    return out, notes


def _merged_parts(pd, gm):
    """the graphics split's parts whose own rows (the first pass) are in plan.json -> {k}: gmerged.json for THIS split says which
    (a `graphics-merge --partial` lists only the parts it merged - a part whose agent finished later is not one, whatever the
    backup's time); only when there is no mark for this split (a merge made before the mark existed): every part when its merge's
    backup (plan.before_graphics.json, written only by a merge that wrote) is newer than the split, else none"""
    ks = {p["k"] for p in gm.get("parts") or []}
    mark = _read(os.path.join(pd, "gmerged.json"), {}) or {}
    if mark.get("made") == gm.get("made"):
        return set(mark.get("parts") or []) & ks
    bk = os.path.join(pd, "plan.before_graphics.json")
    return set(ks) if os.path.exists(bk) and os.path.getmtime(bk) >= float(gm.get("made") or 0) else set()


def _merge_first(slug, pd, gm, log):
    """the graphics parts whose first pass is NOT in plan.json yet -> merged now, ONCE and only them: the parts already merged get an
    empty g<k>.json for this merge (their first pass kept as g<k>.first.json; an earlier mapping run's rows in it are never applied
    a second time on top of later edits), a part whose first pass waits in g<k>.first.json (an earlier mapping merge that did not
    write) gets it back. -> the split's meta again, or None = NOT DONE (said): a part with neither a merge nor a g<k>.json (its
    graphics agent is still running - its g<k>.json would be overwritten by the map rows, then the agent's file would overwrite
    those) or the graphics merge did not write"""
    from studio import plan_agents as PA
    merged = _merged_parts(pd, gm)
    todo = [p["k"] for p in gm["parts"] if p["k"] not in merged]
    if not todo:
        return gm
    g = lambda k: os.path.join(pd, f"g{k}.json")
    first = lambda k: os.path.join(pd, f"g{k}.first.json")
    none = [k for k in todo if not os.path.exists(g(k)) and not os.path.exists(first(k))]
    if none:
        log(f"[mapping] NOT DONE: the graphics pass of part(s) {', '.join(f'g{k}' for k in none)} is neither merged nor written "
            f"(no plan_parts/g<k>.json): wait for its agent, then merge again (a part whose agent failed: run it again, or write "
            f"{{\"shots\": []}} to its g<k>.json to skip it) - nothing merged, its map rows would be lost under the agent's file")
        return None
    for k in todo:
        if os.path.exists(first(k)):                   # (its first pass waits there: an earlier mapping merge that did not write)
            shutil.copy(first(k), g(k))
    for k in sorted(merged):                           # merged already: kept as its first pass once, then nothing to apply again
        if os.path.exists(g(k)) and not os.path.exists(first(k)):
            shutil.copy(g(k), first(k))
        _write(g(k), {"shots": []})
    log(f"[mapping] the graphics pass of part(s) {', '.join(f'g{k}' for k in todo)} is not merged yet - merging only those first "
        f"(kept as g<k>.first.json, they never run twice)")
    if PA.graphics_merge(slug, partial=True, log=log) is None:
        log("[mapping] NOT DONE: the graphics pass's own merge did not write (above) - fix that first, then merge again")
        return None
    return _read(os.path.join(pd, "gmeta.json")) or gm


def merge(slug, partial=False, log=print):
    """plan_parts/map_<k>.json -> the graphics split's g<k>.json (by gmeta.json's shot ids; the first pass kept as g<k>.first.json)
    -> plan_agents.graphics_merge. None = nothing written (a part missing, NOT DONE, the merge refused)"""
    from studio import plan_agents as PA, plan_gemini as PG
    pdir = _proj(slug)
    pd = os.path.join(pdir, "plan_parts")
    mm = _read(os.path.join(pd, "mapmeta.json"))
    if not mm:
        log(f"[mapping] no map parts for {slug}: python -m studio.mapping map {slug} first"); return None
    got, missing = {}, []
    for p in mm.get("parts") or []:
        f = os.path.join(pd, f"map_{p['k']}.json")
        if not os.path.exists(f):
            missing.append(f"map_{p['k']}"); continue
        try:
            rows = PG._parse(open(f, encoding="utf-8").read())
            if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
                raise ValueError("not a list of shots")
            got[p["k"]] = rows
        except (ValueError, KeyError, TypeError, IndexError) as e:
            missing.append(f"map_{p['k']} (bad json: {str(e)[:60]})")
    if missing and not (partial and got):
        log(f"[mapping] NOT DONE: {', '.join(missing)} - nothing merged: run that agent again, then merge"
            + (" (--partial merges the parts that are done)" if got and not partial else ""))
        return None
    if missing:
        log(f"[mapping] --partial: {', '.join(missing)} left out - those shots keep the graphics they have")
    gm = _read(os.path.join(pd, "gmeta.json"))
    if not gm:
        log("[mapping] no graphics split yet - making one (plan_agents graphics): its merge checks the rows (its prompts are not "
            "needed)")
        PA.graphics(slug, log=log, quiet=True)
        gm = _read(os.path.join(pd, "gmeta.json"))
        if not gm:
            log("[mapping] NOT DONE: no graphics split could be made"); return None
    else:
        gm = _merge_first(slug, pd, gm, log)           # the parts whose first pass is not in plan.json yet: merged first, once
        if gm is None:
            return None
    owner = {i: p["k"] for p in gm["parts"] for i in p["ids"]}
    mine = {p["k"]: set(p.get("ids") or []) for p in mm.get("parts") or []}
    src = _read(os.path.join(pdir, "sources.json"), {}) or {}
    utpl = _utpl()
    by, seen, left, n = {p["k"]: [] for p in gm["parts"]}, set(), [], 0
    for k in sorted(got):
        for r in got[k]:
            n += 1
            sid = r.get("id")
            sid = int(sid) if isinstance(sid, str) and re.fullmatch(r"\d+", sid.strip(), re.ASCII) else sid
            if not isinstance(sid, int) or isinstance(sid, bool):
                left.append(f"map_{k}: a row without a usable id ({str(r.get('id'))[:20]!r})"); continue
            if sid not in owner:
                left.append(f"map_{k}: shot {sid} is not in the graphics split (a shot made after it: review fill) - its row left out")
                continue
            if mine.get(k) and sid not in mine[k]:
                left.append(f"map_{k}: shot {sid} is not one of its part's shots (that part's agent maps it)"); continue
            if sid in seen:
                left.append(f"map_{k}: shot {sid} twice - the first row kept"); continue
            if "template" not in r and "overlays" not in r:
                left.append(f"map_{k}: shot {sid} changes nothing (no template / overlays)"); continue
            tp = r.get("template")
            if "template" in r and tp is not None and not (isinstance(tp, dict) and tp.get("type")):
                left.append(f"map_{k}: shot {sid}'s template is no template object or null ({str(tp)[:30]!r})"); continue
            row = {"id": sid}
            if "template" in r:
                if isinstance(tp, dict):
                    tp, notes = _media_ok(tp, src, pdir, sid, utpl)
                    for x in notes:
                        log(f"[mapping] shot {sid}: {tp.get('type')} kept - {x}")
                row["template"] = tp
            if "overlays" in r:
                row["overlays"] = r["overlays"]
            if r.get("why"):
                row["why"] = str(r["why"])[:200]
            by[owner[sid]].append(row)
            seen.add(sid)
    for p in gm["parts"]:                              # the first pass kept once; every part gets its file (none = no rows)
        g, first = os.path.join(pd, f"g{p['k']}.json"), os.path.join(pd, f"g{p['k']}.first.json")
        if os.path.exists(g) and not os.path.exists(first):
            shutil.copy(g, first)
        _write(g, {"shots": by[p["k"]]})
    for x in left:
        log(f"[mapping] {x}")
    log(f"[mapping] {n} rows from {len(got)} map part(s) -> {sum(len(v) for v in by.values())} into {len(by)} graphics parts ("
        + ", ".join(f"g{k} {len(v)}" for k, v in by.items() if v) + f"); {len(left)} left out - now graphics-merge (its checks):")
    plan = PA.graphics_merge(slug, log=log)
    if plan is None:
        log("[mapping] the merge wrote nothing (above): fix it, then python -m studio.mapping merge " + slug + " again")
    return plan


def main(a):
    if not a or a[0] not in ("timeline", "frame", "map", "merge", "cues", "cuegrammar", "cuesave") or len(a) < 2:
        sys.exit("usage: python -m studio.mapping timeline <slug> <competitor video file | YouTube url> [--vtt <captions file>] "
                 "[--parts 3] | frame <slug> <m:ss> ... [--cues] | map <slug> [--parts 3] | merge <slug> [--partial]\n"
                 "       cues <slug> <video file | YouTube url> [--vtt <file>] [--stretches m:ss-m:ss,...] [--game gta5] "
                 "(= timeline --cues) | cuegrammar <format id> <slug> [<slug> ...] | cuesave <format id> <cue_grammar.json> "
                 "[--also <id>,<id>]")
    cmd, slug = a[0], a[1]
    opt = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    parts = int(opt("--parts")) if opt("--parts") and opt("--parts").isdigit() else 3
    vals = ("--vtt", "--parts", "--stretches", "--game", "--also")
    rest = [x for i, x in enumerate(a[2:], 2) if not x.startswith("--") and a[i - 1] not in vals]
    if cmd == "cues" or cmd == "timeline" and "--cues" in a:
        cues(slug, rest[0] if rest else None, opt("--vtt"), opt("--stretches"), opt("--game") or "gta5")
    elif cmd == "timeline":
        timeline(slug, rest[0] if rest else None, opt("--vtt"), parts)
    elif cmd == "cuegrammar":
        if not rest:
            sys.exit("usage: python -m studio.mapping cuegrammar <format id> <slug> [<slug> ...]")
        cuegrammar(slug, rest)
    elif cmd == "cuesave":
        if not rest:
            sys.exit("usage: python -m studio.mapping cuesave <format id> <cue_grammar.json> [--also <id>,<id>]")
        cuesave(slug, rest[0], [x.strip() for x in (opt("--also") or "").split(",") if x.strip()])
    elif cmd == "frame":
        times = [x for x in a[2:] if x != "--cues"]
        if not times:
            sys.exit("usage: python -m studio.mapping frame <slug> <m:ss> [<m:ss> ...] [--cues]")
        frame(slug, times, cues="--cues" in a)
    elif cmd == "map":
        map_(slug, parts)
    else:
        sys.exit(0 if merge(slug, partial="--partial" in a) else 1)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
