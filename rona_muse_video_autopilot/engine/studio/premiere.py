# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Premiere Pro project export: a finished video -> a folder (and .zip) that opens in Adobe Premiere Pro with every cut, clip, voice,
music bed and sound effect on its own track at the right time, so the member can tweak the edit by hand.

  python -m studio.premiere <slug | slug:clip id | projects/<slug>/out/<video>.mp4> [--out <dir>] [--zip] [--abs] [--force]

  -> projects/<slug>/out/premiere/<slug>_<video>_premiere/   (one folder per finished video; only projects/<slug>/out/*.mp4 can be exported)
        timeline.xml      Final Cut Pro 7 XML (xmeml v4): Premiere File > Import (DaVinci Resolve: not tested)
        media/            the clips the timeline uses (+ the finished video), plain ASCII names
        audio/ audio/sfx/ voice, music bed, every sound effect used
        READ_ME.txt       how to open it (Windows + Mac), what is on each track, the honest limits
        CREDITS.txt       the project's credits (footage, music, sounds) - they travel with the export
        captions.srt      the spoken words as captions (Premiere: File > Import, drag onto the timeline)
        manifest.json     what was built from what (the page uses it to know the export is up to date)
     --zip   also writes <name>_premiere.zip next to the folder (stored, no recompression)
     --abs   full file:// paths instead of paths relative to timeline.xml (relative = the folder still links after a move / unzip)

Tracks (Premiere numbers them from the bottom): V1 footage (the real source clips at their in / out points where the project still has
them, else that shot cut from the finished video) with the engine's camera on them - push-ins, punch-ins, jump-cut zooms, pans and their
zoom centres as Scale / Center keyframes, read from the page the video was rendered from (shorts, facecam, Head Cast, podcast clips) or
from the renderer's own formula (long-form); V2 graphics (every moment the finished video shows a title / card / label / counter /
sticker / transition, from its first frame on screen to its last: pieces of the finished video - pixels, not editable text); V3 the
finished video (switched off, for reference). Every piece of the finished video comes from an editing copy of it (edit_copy: a
keyframe on the first frame of every piece and every 0.5 s - cut from the render itself, a piece could play late or stuck), and a
long-form video rendered in parts is read where each moment really is in it (lf_timemap: the parts run late). A1 voice,
A2 music, then one track per layer of sound effects (at their cue times, with their levels; the sound pass's ducking under the voice as
level keyframes), then the clip's own sound when it plays, and last the finished soundtrack (switched off, for reference). Every level
is measured on the finished video: the render's layers against the voice, the sound pass's bed and effects against its master step.
Markers: every text / number / graphic / chapter beat. Engines with no source footage (3D, stickman, 3D documentaries) put the finished
video on V1, cut at every scene cut (their captions and graphics are in that picture; a 3D documentary: at every shot of its build,
hf/doc.json - its 2D layer is in the picture, it has no word captions).

Only the Python standard library + ffmpeg / ffprobe (already needed by the studio; numpy for the level measurement, already installed).
Verified by a real import in Premiere Pro 2022 on Windows (tools/premiere_selftest.py checks the format on every engine)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, re, shutil, subprocess, sys, threading, time, unicodedata, uuid, zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote
from xml.sax.saxutils import escape
from studio.fslock import drop_stale, excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
VERSION = 4                                        # bump when the layout changes: older exports are rebuilt on the next download
#                                                    (3: graphics from an editing copy, whole windows, multi-part long-form timing;
#                                                     4: a device that stays on screen on V2 only while it moves, react cut-aways on V1,
#                                                     camera keys of clips that start on a half frame)
T_IN = 0.42                                        # hf_build.T: a long-form clip starts 0.42 s before its cut ...
M_START = 0.3                                      # ... and plays from 0.3 s into its normalised file (data-media-start)
BIG = 600 * 2**20                                  # a source bigger than this is cut to the parts the timeline uses (+ handles)
HANDLE = 2.0
PERSIST, PERSIST_S = 0.85, 20.0                    # a page element on screen this long stays (Page.persists): V2 gets only its animations
# never in an export: a competitor's reference video / sound, the private research, member style studies
BLOCK = {"ref", "refs", "reference", "references", "soundreap", "user_styles", "research", "sfx_private", "_incoming", "_rejected"}
MAX_MARKERS = 600


class ExportError(Exception):
    """a plain-words reason the export cannot be made (shown to the member as it is)"""


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError):
        return d


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ------------------------------------------------------------------ ffprobe / loudness (cached)
_PROBE, _PL = {}, threading.Lock()


def probe(path):
    """{"dur", "v": {"w", "h", "fps"} | None, "a": {"rate", "ch"} | None, "still": bool}"""
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = (os.path.abspath(path), st.st_mtime, st.st_size)
    with _PL:
        if key in _PROBE:
            return _PROBE[key]
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        j = {}
    if not j.get("streams"):
        return None
    still = os.path.splitext(path)[1].lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp")
    info = {"dur": float((j.get("format") or {}).get("duration") or 0), "v": None, "a": None, "still": still}
    for s in j["streams"]:
        if s.get("codec_type") == "video" and info["v"] is None and not (s.get("disposition") or {}).get("attached_pic"):
            fr = s.get("avg_frame_rate") if s.get("avg_frame_rate") not in (None, "0/0") else s.get("r_frame_rate") or "30/1"
            num, den = (fr.split("/") + ["1"])[:2]
            fps = float(num) / float(den) if float(den or 0) else 30.0
            info["v"] = {"w": int(s.get("width") or 0), "h": int(s.get("height") or 0), "fps": fps or 30.0,
                         "dur": float(s.get("duration") or 0)}
            if not info["dur"]:
                info["dur"] = info["v"]["dur"]
        elif s.get("codec_type") == "audio" and info["a"] is None:
            info["a"] = {"rate": int(s.get("sample_rate") or 48000), "ch": int(s.get("channels") or 2)}
    with _PL:
        _PROBE[key] = info
    return info


def probe_all(paths):
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(probe, sorted(set(p for p in paths if p))))


def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    v = float(m[-1]) if m else None
    return v if v is not None and v > -70 else None


# ------------------------------------------------------------------ which video, which project, which engine
def _rel_video(v):
    v = str(v).replace("\\", "/").strip()
    if os.path.isabs(v) or v.startswith("//") or re.match(r"^[A-Za-z]:", v):
        try:
            rel = os.path.relpath(os.path.abspath(v), PROJ).replace("\\", "/")
        except ValueError:                           # another drive / a network share: never inside projects/
            raise ExportError(f"not a video inside projects/: {v}") from None
    else:
        rel = v[len("projects/"):] if v.startswith("projects/") else v
    if rel.startswith("..") or not rel.lower().endswith(".mp4") or "/" not in rel:
        raise ExportError(f"not a video inside projects/: {v}")
    return rel


def _pick_video(slug, clip=None):
    o = os.path.join(PROJ, slug, "out")
    if clip:
        names = [f"{clip}_sd.mp4", f"{clip}.mp4"]
    else:
        names = ["short_sd.mp4", "short.mp4", "video_sd.mp4", "video.mp4", f"{slug}_sd.mp4", f"{slug}.mp4"]
    for n in names:
        if os.path.exists(os.path.join(o, n)):
            return os.path.join(o, n)
    if clip:
        return None
    outs = [os.path.join(o, f) for f in (os.listdir(o) if os.path.isdir(o) else [])
            if f.endswith(".mp4") and not re.search(r"phone|^part|^_|before|_autosfx|joined", f)]
    outs.sort(key=lambda f: (not f.endswith("_sd.mp4"), -os.path.getmtime(f)))
    return outs[0] if outs else None


class Job:
    """one finished video: the project folder, the podcast clip id (if any), the final video and the render before the sound pass"""

    def __init__(self, target):
        t = str(target).strip().replace("\\", "/")
        clip = None
        if t.lower().endswith(".mp4"):
            rel = _rel_video(t)
            self.slug = rel.split("/")[0]
            video = os.path.join(PROJ, *rel.split("/"))
            stem = re.sub(r"_sd\d*$", "", os.path.splitext(os.path.basename(video))[0])
            cl = _j(os.path.join(PROJ, self.slug, "clips.json")) or {}
            if any(s.get("id") == stem for s in cl.get("shorts") or []):
                clip = stem
        else:
            t = t[len("projects/"):] if t.startswith("projects/") else t
            self.slug, _, clip = t.strip("/").partition(":")
            clip = clip or None
            video = _pick_video(self.slug, clip)
            if not video:
                subs = sorted(d for d in os.listdir(PROJ) if d.startswith(self.slug + "_") and _pick_video(d)) if os.path.isdir(PROJ) else []
                raise ExportError(f"no finished video in projects/{self.slug}/out" + (f" - this request made several, export one of: {', '.join(subs)}"
                                                                                       if subs else ""))
        if not os.path.isdir(os.path.join(PROJ, self.slug)):
            raise ExportError(f"no project folder projects/{self.slug}")
        if not os.path.exists(video):
            raise ExportError(f"the video is not there any more: {os.path.relpath(video, ROOT)}")
        self.clip, self.video = clip, os.path.abspath(video)
        self.rel = os.path.relpath(self.video, PROJ).replace("\\", "/")
        parts = self.rel.split("/")
        # only a finished video: projects/<slug>/out/<video>.mp4 - never a competitor's reference (ref/), a source, an export's own copy
        if len(parts) != 3 or parts[1] != "out" or blocked(self.video):
            raise ExportError("only a finished video (projects/<project>/out/<video>.mp4) can be exported - not a reference, a source or "
                              f"a download: {self.rel}")
        self.sslug = f"{self.slug}:{clip}" if clip else self.slug     # studio.sounddesign's name for it
        base = re.sub(r"_sd\d*\.mp4$", ".mp4", self.video)
        self.pre = base if base != self.video and os.path.exists(base) else None
        stem = os.path.splitext(parts[2])[0]          # one export folder per VIDEO (short.mp4 and short_sd.mp4 never share one)
        self.name = re.sub(r"[^A-Za-z0-9_-]+", "-", f"{self.slug}_{stem}").strip("-")[:90]
        job = _j(self.P("job.json")) or {}
        if job.get("kind") == "reaper":
            raise ExportError("this is a Video Reaper study of someone else's video - it is not exported")
        parent = _j(os.path.join(PROJ, re.sub(r"_\d+$", "", self.slug), "job.json")) or {}
        self.title = (job.get("title") or parent.get("title") or self.slug)
        if clip:
            c = next((s for s in (_j(self.P("clips.json")) or {}).get("shorts") or [] if s.get("id") == clip), {})
            self.title = re.sub(r"[*|]", "", c.get("title") or "") or f"{self.title} - {clip}"

    def P(self, *a):
        return os.path.join(PROJ, self.slug, *a)

    def engine(self):
        if self.clip:
            return "podcast clip"
        if (_j(self.P("plan.json")) or {}).get("shots"):
            return "long-form"
        if (_j(self.P("shorts.json")) or {}).get("shots"):
            return "shorts"
        sc = _j(self.P("scene.json")) or {}
        if sc.get("beats"):
            return "stickman"
        if sc.get("cams") or sc.get("acts") or sc.get("actors"):
            return "3d"
        if (_j(self.P("doc.json")) or {}).get("shots"):           # 3D Doc Studio (BETA): studio.doc3d
            return "doc3d"
        fc = _j(self.P("facecam.json"))
        if fc is not None and fc.get("beats") is not None:
            from studio.sounddesign import HEADCAST_PRESETS
            sh = _j(self.P("hf_short", "short.json")) or {}
            return "headcast" if str(fc.get("style") or sh.get("style") or "").lower() in HEADCAST_PRESETS or sh.get("shots") else "facecam"
        return "video"


def blocked(path):
    """a file under a reference / research / private folder of the studio (only the folders BELOW the studio count: a member whose
    studio sits in e.g. D:\\research\\Rona is not blocked; outside the studio only the file's own folder counts)"""
    p = os.path.abspath(path)
    rel = os.path.relpath(p, ROOT) if os.path.splitdrive(p)[0].lower() == os.path.splitdrive(ROOT)[0].lower() else ".."
    parts = re.split(r"[\\/]+", rel)[:-1] if not rel.startswith("..") else [os.path.basename(os.path.dirname(p))]
    return bool({x.lower() for x in parts} & BLOCK)


def _ok_file(p):
    return bool(p) and os.path.isfile(p) and not blocked(p)


# ------------------------------------------------------------------ the timeline model (seconds; frames only when writing)
def vclip(src, t0, t1, a=0.0, name=None, **kw):
    return dict(src=src, t0=float(t0), t1=float(t1), a=float(a), name=name or os.path.basename(src), **kw)


def aclip(src, t0, t1, a=0.0, db=0.0, name=None, **kw):
    return dict(src=src, t0=float(t0), t1=float(t1), a=float(a), db=float(db), name=name or os.path.basename(src), **kw)


def _merge_ranges(rs, gap=0.02):
    out = []
    for a, b, lab in sorted(rs):
        if out and a <= out[-1][1] + gap:
            out[-1] = (out[-1][0], max(out[-1][1], b), out[-1][2] if lab in out[-1][2] else (out[-1][2] + " + " + lab)[:120])
        else:
            out.append((a, b, lab))
    return out


class Ctx:
    def __init__(self, job):
        self.job, self.P = job, job.P
        self.final = job.video
        info = probe(self.final)
        if not info or not info["v"]:
            raise ExportError(f"cannot read the video {job.rel} (is it still being written?)")
        self.dur = info["v"]["dur"] or info["dur"]          # the picture's length (the sound can run a few ms longer)
        self.w, self.h = info["v"]["w"], info["v"]["h"]
        self.fps = 60 if info["v"]["fps"] > 45 else 30
        self.notes = []
        self.plain = []                              # one plain line per way this export is less than the real edit (shown on the page)
        from studio import sounddesign as S
        self.S = S
        self.words = []
        try:
            self.words = S._words(job.sslug)
        except (SystemExit, Exception):           # noqa: BLE001
            pass
        self.cuts = self._cuts()
        self.fdur = self.dur                         # the finished video's own length (self.dur = the timeline's, see lf_timemap)
        self.tmap = None                             # [(timeline start, finished-video start)] per render part (lf_timemap)
        self.chrome = []                             # small static labels the timeline leaves out (a source credit, a watermark)
        self.persist = []                            # devices that stay on screen: (label, text, start, end, seconds on V2) - Page.graphics
        self.edit_copy = None                        # the finished video made for editing (edit_copy), when the timeline plays it
        self.cap_words = []                          # no voice words: the words the page's own captions show (captions.srt only)
        self.caps_v2 = False                         # the captions are V2 pictures (in a bar of a box layout) - the READ_ME says so

    def fin(self, t):
        """where the moment the timeline shows at t sits in the finished video (a long-form video rendered in parts runs late by the
        frames each part rounded up, see lf_timemap; everything else: the same time)"""
        if not self.tmap:
            return t
        s, p = next(((s, p) for s, p in reversed(self.tmap) if s <= t + 1e-6), self.tmap[0])
        return t - s + p

    def fin_pieces(self, t0, t1):
        """[(t0, t1, finished-video time of t0)]: t0..t1 split at every render part (each part has its own lateness)"""
        if not self.tmap:
            return [(t0, t1, t0)]
        cut = [s for s, _ in self.tmap if t0 + 1e-6 < s < t1 - 1e-6]
        b = [t0] + cut + [t1]
        return [(x, y, self.fin(x)) for x, y in zip(b, b[1:])]

    def _cuts(self):
        c = _j(self.S.SD(self.job.sslug, "cuts.json"))
        if not isinstance(c, list) or not c:
            try:
                c = self.S.timeline(self.job.sslug, self.final)[1]
            except (SystemExit, Exception):       # noqa: BLE001
                c = []
        return sorted({round(float(x), 3) for x in c if _num(x) and 0.05 < float(x) < self.dur - 0.05})

    def slice(self, t0, t1, name=None):
        """the finished video itself between t0 and t1 (a shot / a graphic we only have as rendered pixels)"""
        return vclip(self.final, t0, t1, t0, name=name or "finished video", rendered=True)

    def slices(self, bounds, name="shot"):
        b = sorted({0.0, self.dur} | {round(x, 3) for x in bounds if 0.05 < x < self.dur - 0.05})
        return [self.slice(x, y, f"{name} {k + 1}") for k, (x, y) in enumerate(zip(b, b[1:]))]


def _fill(clips, ctx, holes=False):
    """V1 without holes: sorted, no overlap, every gap filled with the finished video (holes=True: Fast export, there is no finished
    video - the gaps stay empty: a card / template stage is drawn by the graphics track above)"""
    out, t = [], 0.0
    for c in sorted(clips, key=lambda c: c["t0"]):
        c = dict(c)
        if c["t0"] < t:
            cut = t - c["t0"]
            c["a"] += cut * c.get("speed", 1.0); c["t0"] = t
        if c["t1"] > ctx.dur:
            c["t1"] = ctx.dur
        if not c.get("still") and not c.get("rendered"):   # a source shorter than its shot: the rest comes from the finished video
            mi = probe(c["src"]) or {}
            md = ((mi.get("v") or {}).get("dur") or mi.get("dur") or 0.0) - 1.0 / ctx.fps
            if md > c["a"]:
                c["t1"] = min(c["t1"], c["t0"] + (md - c["a"]) / c.get("speed", 1.0))
        if c["t1"] - c["t0"] < 0.5 / ctx.fps:
            continue
        if c["t0"] - t > 0.5 / ctx.fps and not holes:
            out.append(ctx.slice(t, c["t0"], "finished video"))
        out.append(c); t = c["t1"]
    if ctx.dur - t > 0.5 / ctx.fps and not holes:
        out.append(ctx.slice(t, ctx.dur, "finished video"))
    return out


def _fill_size(ctx, info):
    """Premiere scale (%) that fills the frame (our renders crop to fill)"""
    v = (info or {}).get("v")
    if not v or not v["w"] or not v["h"]:
        return 100.0
    return round(max(ctx.w / v["w"], ctx.h / v["h"]) * 100, 3)


# ------------------------------------------------------------------ the engine's built page (HyperFrames index.html): exact camera + graphics
# The shorts / facecam / Head Cast / podcast-clip engines write one page per video: every element with its time window (data-start /
# data-duration) and a GSAP timeline (tl.set / to / fromTo) that moves them. The camera (push-ins, punch-ins, zoom centres) is read from
# there exactly instead of guessed, and every other timed element (labels, arrows, cards, transitions) is a graphics window for V2.
_UNK = object()
CAM_PROPS = ("scale", "x", "y", "xPercent", "yPercent", "transformOrigin")
LOOK_PROPS = ("filter", "borderRadius", "boxShadow", "opacity", "autoAlpha", "rotation", "rotationX", "rotationY", "skewX", "skewY",
              "clipPath", "scaleX", "scaleY")
TW_SKIP = {"duration", "ease", "immediateRender", "overwrite", "delay", "onComplete", "onStart", "onUpdate", "stagger", "repeat", "yoyo",
           "lazy", "id"}


class _El:
    __slots__ = ("tag", "a", "parent", "kids", "id", "cls", "txt")

    def __init__(self, tag, a, parent):
        self.tag, self.a, self.parent, self.kids = tag, a, parent, []
        self.txt = ""                                # its own text ("" = none)
        self.id = a.get("id")
        self.cls = set((a.get("class") or "").split())

    def style(self, key):
        m = re.search(r"(?:^|;)\s*" + re.escape(key) + r"\s*:\s*([^;]+)", self.a.get("style") or "")
        return m.group(1).strip() if m else None

    def win(self):
        try:
            return float(self.a.get("data-start")), float(self.a.get("data-duration"))
        except (TypeError, ValueError):
            return None


class _Tree(HTMLParser):
    VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "param", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _El("root", {}, None)
        self.stack, self.els, self.scripts, self.buf = [self.root], [], [], None

    def handle_starttag(self, tag, attrs):
        el = _El(tag, {k: (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].kids.append(el); self.els.append(el)
        if tag == "script":
            self.buf = []
        if tag not in self.VOID:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == "script" and self.buf is not None:
            self.scripts.append("".join(self.buf)); self.buf = None
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, d):
        if self.buf is not None:
            self.buf.append(d)
        elif d.strip():
            self.stack[-1].txt = (self.stack[-1].txt + " " + " ".join(d.split())).strip()


def _ws(s, i):
    while i < len(s) and s[i] in " \t\r\n":
        i += 1
    return i


def _skip_expr(s, i):
    depth = 0
    while i < len(s):
        c = s[i]
        if c in "\"'":
            _, i = _js_lit(s, i); continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                return i
            depth -= 1
        elif c == "," and depth == 0:
            return i
        i += 1
    return i


_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_IDENT = re.compile(r"[A-Za-z_$][\w$]*")


def _js_lit(s, i):
    """one JS literal at s[i] -> (value, next index): number, string, true / false / null, an object {...}; anything else = _UNK"""
    i = _ws(s, i)
    c = s[i:i + 1]
    if c in ('"', "'"):
        j, out = i + 1, []
        while j < len(s) and s[j] != c:
            if s[j] == "\\":
                out.append(s[j + 1:j + 2]); j += 2; continue
            out.append(s[j]); j += 1
        return "".join(out), j + 1
    if c == "{":
        d, i = {}, i + 1
        while i < len(s):
            i = _ws(s, i)
            if s[i:i + 1] == "}":
                return d, i + 1
            if s[i:i + 1] in ('"', "'"):
                k, i = _js_lit(s, i)
            else:
                m = _IDENT.match(s, i)
                if not m:
                    return _UNK, _skip_expr(s, i)
                k, i = m.group(0), m.end()
            i = _ws(s, i)
            if s[i:i + 1] != ":":
                return _UNK, _skip_expr(s, i)
            v, i = _js_lit(s, i + 1)
            i = _ws(s, i)
            if s[i:i + 1] not in (",", "}"):
                v, i = _UNK, _skip_expr(s, i)
            d[k] = v
            if s[i:i + 1] == ",":
                i += 1
        return d, i
    m = _NUM.match(s, i)
    if m:
        return float(m.group(0)), m.end()
    for w, v in (("true", True), ("false", False), ("null", None)):
        if s.startswith(w, i) and not re.match(r"[\w$]", s[i + len(w):i + len(w) + 1]):
            return v, i + len(w)
    return _UNK, _skip_expr(s, i)


def _js_args(s, i):
    args = []
    while i < len(s):
        v, i = _js_lit(s, i)
        i = _ws(s, i)
        if s[i:i + 1] not in (",", ")"):
            v, i = _UNK, _ws(s, _skip_expr(s, i))
        args.append(v)
        if s[i:i + 1] == ",":
            i += 1; continue
        return args, i + 1
    return args, i


def _ease(name):
    """GSAP 3 eases (the ones our engines write; anything else: power1.out, GSAP's default) + the named eases every page registers
    (studio/stillmotion.py: "kb", "stepN_<ease>") - before 2026-11-13 a page ease the export did not know came out cubic-out"""
    n = str(name or "power1.out").replace(" ", "")
    from studio import stillmotion as _SM
    own = _SM.named_ease(n, _ease)
    if own:
        return own
    base, _, kind = n.partition(".")
    base = base.lower()
    m = re.match(r"(back|elastic)(?:\(([\d.]+)\))?", kind or "")
    k = re.sub(r"\(.*\)", "", kind or "out").lower() or "out"
    if base in ("none", "linear", "power0"):
        return lambda p: p
    pw = {"power1": 2, "quad": 2, "power2": 3, "cubic": 3, "power3": 4, "quart": 4, "power4": 5, "quint": 5, "strong": 5}.get(base)
    if pw:
        return {"in": lambda p: p ** pw, "out": lambda p: 1 - (1 - p) ** pw,
                "inout": lambda p: (2 * p) ** pw / 2 if p < 0.5 else 1 - (2 * (1 - p)) ** pw / 2}.get(k, lambda p: 1 - (1 - p) ** pw)
    if base == "sine":
        return {"in": lambda p: 1 - math.cos(p * math.pi / 2), "out": lambda p: math.sin(p * math.pi / 2),
                "inout": lambda p: -(math.cos(math.pi * p) - 1) / 2}.get(k, lambda p: math.sin(p * math.pi / 2))
    if base == "expo":                               # GSAP 3.14.2's own Expo (2^(10(p-1))·p + p^6·(1-p): exactly 0 and 1 at the ends)
        ei = lambda p: 2 ** (10 * (p - 1)) * p + p ** 6 * (1 - p)
        return {"in": ei, "out": lambda p: 1 - ei(1 - p),
                "inout": lambda p: ei(2 * p) / 2 if p < 0.5 else 1 - ei(2 * (1 - p)) / 2}.get(k, lambda p: 1 - ei(1 - p))
    if base == "circ":
        return {"in": lambda p: 1 - math.sqrt(max(0.0, 1 - p * p)), "out": lambda p: math.sqrt(max(0.0, 1 - (p - 1) ** 2)),
                "inout": lambda p: (1 - math.sqrt(max(0.0, 1 - (2 * p) ** 2))) / 2 if p < 0.5 else (math.sqrt(max(0.0, 1 - (-2 * p + 2) ** 2)) + 1) / 2
                }.get(k, lambda p: math.sqrt(max(0.0, 1 - (p - 1) ** 2)))
    if base == "back":
        c1 = float(re.search(r"\(([\d.]+)\)", n).group(1)) if re.search(r"\(([\d.]+)\)", n) else 1.70158
        c3 = c1 + 1
        return {"in": lambda p: c3 * p ** 3 - c1 * p ** 2, "out": lambda p: 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2}.get(
            k, lambda p: 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2)
    return lambda p: 1 - (1 - p) ** 3                 # elastic / bounce / custom: close enough for a camera move


def _neutral(prop, v):
    """a look property at its resting value (no visible effect)"""
    if v is None or v is _UNK or v == "":
        return True
    if prop in ("opacity", "autoAlpha", "scaleX", "scaleY"):
        return not isinstance(v, (int, float)) or abs(float(v) - 1) < 0.01
    if isinstance(v, (int, float)):
        return abs(float(v)) < 0.01
    s = str(v).strip().lower()
    if s in ("none", "0", "0px", "initial", "unset"):
        return True
    if prop == "filter":
        for fn, arg in re.findall(r"([a-z-]+)\(([^)]*)\)", s):
            x = float((_NUM.findall(arg) or ["0"])[0])
            if (fn in ("brightness", "contrast", "saturate", "opacity") and abs(x - 1) > 0.01) or (
                    fn not in ("brightness", "contrast", "saturate", "opacity") and abs(x) > 0.01):
                return False
        return True
    if prop == "boxShadow":
        if any(float(a) > 0.01 for a in re.findall(r"rgba\([^)]*,\s*([\d.]+)\s*\)", s)):
            return all(abs(float(x)) < 0.01 for x in _NUM.findall(re.sub(r"rgba?\([^)]*\)|#[0-9a-f]+", "", s)))
        return True
    return all(abs(float(x)) < 0.01 for x in _NUM.findall(s))


class _Tw:
    __slots__ = ("kind", "frm", "to", "t", "dur", "ease", "n", "rep")


# what a build page holds that is NOT a graphic for V2: the captions (captions.srt brings them back), full-frame layers (a background,
# its blur, a vignette, grain, a matte of the speaker for captions behind the head) and small static labels ("chrome": a source credit,
# a watermark - named in the READ_ME instead: on V2 they would hide V1 for the whole video)
_LAYER_ID = re.compile(r"^(caps|matte|bg|vig|grain|noise|wm|watermark)", re.I)
_LAYER_CLS = {"vig", "vig2", "grain", "noise", "bgblur", "matte", "backdrop", "wm", "watermark"}
_CAP_CLS = {"cap", "caps", "c1cap", "ghword"}
_CHROME_CLS = {"isrc", "ghsrc", "cwm"}
CHROME_WORDS = {"isrc": "the small source credit (play icon + channel name) on the clips", "ghsrc": "the small source tags on the clips",
                "cwm": "your channel name / logo in the corner (watermark)",
                "label": "a small text that stays on screen the whole video (your handle / signature)"}


_LOOK_CLS = re.compile(r"(bg|vig\d*|grain|scan|noise)$")


def _layer(e):
    """a full-frame layer that is no graphic (see above): its id / class says so, or it holds the captions, or only look layers (a
    background, scanlines, a vignette, grain)"""
    if _LAYER_ID.match(e.id or "") or e.cls & (_LAYER_CLS | _CAP_CLS):
        return True
    stack, n, look = list(e.kids), 0, False
    while stack and n < 400:
        k = stack.pop(); n += 1
        if k.cls & _CAP_CLS:
            return True
        look = look or any(_LOOK_CLS.search(c) for c in k.cls)
        stack += k.kids
    if look and not any(k.tag == "video" or k.id for k in e.kids):
        return True
    # nothing in it that could show a graphic: no id, no text, no picture - a tint, a gradient, a frame drawn by the stylesheet
    stack, n = [e], 0
    while stack and n < 400:
        k = stack.pop(); n += 1
        if k.txt or (k.id and k is not e) or k.tag in ("video", "img", "svg", "canvas", "picture"):
            return False
        stack += k.kids
    return not e.id


class Page:
    """a built HyperFrames page: its elements (tree), their windows and every GSAP tween on an element id"""

    def __init__(self, path, w, h):
        self.path, self.dir, self.W, self.H = path, os.path.dirname(path), w, h
        t = _Tree()
        t.feed(open(path, encoding="utf-8", errors="replace").read())
        t.close()
        self.els = t.els
        self.by_id = {e.id: e for e in t.els if e.id}
        self.tw, n = {}, 0
        self.tw_sub, self.tw_cls, self.tw_js = {}, {}, {}   # tweens on what is inside an element ("#id .x") / on a class (".x"), and
        for js in t.scripts:                                 # count-ups / timers the page writes from onUpdate: id -> [(start, end)]
            for m in re.finditer(r"\btl\.(set|to|fromTo|from)\(", js):
                args, end = _js_args(js, m.end())
                kind = m.group(1)
                if args and args[0] is _UNK and kind in ("to", "fromTo"):
                    self._js_tween(js, m.start(), end, args, kind)
                    continue
                if not args or not isinstance(args[0], str):
                    continue
                if kind == "fromTo":
                    frm, to, pos = (args + [None, None, None])[1:4]
                elif kind == "from":
                    frm, to, pos = (args + [None, None])[1], {}, (args + [None, None, None])[2]
                else:
                    frm, to, pos = {}, (args + [None])[1], (args + [None, None])[2]
                if not isinstance(frm, dict) or not isinstance(to, dict) or not _num(pos):
                    continue
                dur = 0.0 if kind == "set" else (to.get("duration") if kind != "from" else frm.get("duration", to.get("duration")))
                dur = 0.5 if dur is None else dur
                if not _num(dur):
                    continue
                delay = (frm if kind == "from" else to).get("delay") or 0.0
                w = _Tw()
                w.kind, w.t, w.dur, w.n = kind, float(pos) + (float(delay) if _num(delay) else 0.0), float(dur), n
                rp = (frm if kind == "from" else to).get("repeat")
                w.rep = (-1 if float(rp) < 0 else int(float(rp))) if _num(rp) else 0
                w.ease = (frm if kind == "from" else to).get("ease", "power1.out")
                w.frm = {k: v for k, v in frm.items() if k not in TW_SKIP}
                w.to = {k: v for k, v in to.items() if k not in TW_SKIP}
                n += 1
                for sel in args[0].split(","):
                    sel = sel.strip()
                    if re.fullmatch(r"#[\w-]+", sel):
                        self.tw.setdefault(sel[1:], []).append(w)
                    elif re.match(r"#[\w-]+[\s>.:\[]", sel):
                        self.tw_sub.setdefault(re.match(r"#([\w-]+)", sel).group(1), []).append(w)
                    elif re.fullmatch(r"\.[\w-]+", sel):
                        self.tw_cls.setdefault(sel[1:], []).append(w)
        for v in self.tw.values():
            v.sort(key=lambda w: (w.t, w.n))
        self._boxes, self._lay = {}, {}
        self.chrome_seen = set()
        self.persist_seen = []                       # devices that stay on screen: (label, their text, start, end) - V2 has their animations
        self.g_els = []                              # every V2 window graphics() gave, with its element: (a, b, label, element)

    _SEL_ID = re.compile(r"""(?:querySelector(?:All)?\(\s*["']#|getElementById\(\s*["'])([\w-]+)""")

    def _js_tween(self, js, at, end, args, kind):
        """tl.to(o, {v: 35000, duration: 1.2, onUpdate: ... querySelector("#nb6 .nv").textContent = ...}, 1.3): a count-up / timer the
        page writes from JS, kept as (start, end) on the ids it writes (named in the call, else in the function around it)"""
        o = args[1] if kind == "to" else (args + [None, None])[2]
        pos = (args + [None, None, None, None])[2 if kind == "to" else 3]
        if not isinstance(o, dict) or not _num(pos):
            return
        dur = o.get("duration")
        dur = 0.5 if dur is None else dur
        if not _num(dur):
            return
        ids = self._SEL_ID.findall(js[at:end])
        if not ids:
            k = js.rfind("(function(){", max(0, at - 3000), at)
            ids = self._SEL_ID.findall(js[k:at]) if k >= 0 else []
        t0 = float(pos) + (float(o["delay"]) if _num(o.get("delay")) else 0.0)
        for i in dict.fromkeys(ids):
            self.tw_js.setdefault(i, []).append((t0, t0 + float(dur)))

    @classmethod
    def load(cls, path, ctx):
        if not path or not os.path.isfile(path):
            return None
        try:
            return cls(path, ctx.w, ctx.h)
        except Exception:                            # noqa: BLE001 - an unreadable page: the export falls back to the engine data
            return None

    # ---- values over time (GSAP semantics: the last started tween wins, a "to" tween starts from the value at its start)
    def _static(self, el, prop):
        if prop == "transformOrigin":
            return el.style("transform-origin") or "50% 50%"
        if prop in ("scale", "opacity", "scaleX", "scaleY", "autoAlpha"):
            if prop == "scale":
                m = re.search(r"scale\(\s*([-\d.]+)", el.style("transform") or "")
                return float(m.group(1)) if m else 1.0
            return 1.0
        if prop in ("x", "y"):
            tr = el.style("transform") or ""
            m = re.search(r"translate%s\(\s*([-\d.]+)px" % prop.upper(), tr)
            if m:
                return float(m.group(1))
            m = re.search(r"translate\(\s*([-\d.]+)px\s*,\s*([-\d.]+)px", tr)
            return float(m.group(1 if prop == "x" else 2)) if m else 0.0
        if prop in ("xPercent", "yPercent", "rotation"):
            return 0.0
        return el.style(re.sub(r"[A-Z]", lambda m: "-" + m.group(0).lower(), prop))

    def value(self, el, prop, t, upto=None):
        v = self._static(el, prop)
        tws = self.tw.get(el.id) or []
        for k, w in enumerate(tws if upto is None else tws[:upto]):
            if w.t > t + 1e-6:
                break
            if prop not in w.frm and prop not in w.to:
                continue
            if w.kind == "set":
                v = w.to.get(prop, v); continue
            p = 1.0 if w.dur <= 0 else max(0.0, min(1.0, (t - w.t) / w.dur))
            if w.kind == "to":
                a, b = self.value(el, prop, w.t, k), w.to[prop]
            elif w.kind == "from":
                a, b = w.frm[prop], self.value(el, prop, w.t, k)
            else:
                a = w.frm[prop] if prop in w.frm else self.value(el, prop, w.t, k)
                b = w.to[prop] if prop in w.to else a
            if _num(a) and _num(b):
                v = a + (b - a) * _ease(w.ease)(p)
            else:
                v = b if p >= 1.0 else a
        return v

    def changing(self, el, prop, t):
        """a look tween between two different values is running at t"""
        for w in self.tw.get(el.id) or []:
            if w.kind != "set" and w.t - 1e-6 <= t < w.t + w.dur and prop in w.to and not _neutral(prop, w.to[prop]):
                return True
            if w.kind != "set" and w.t - 1e-6 <= t < w.t + w.dur and prop in w.frm and not _neutral(prop, w.frm[prop]):
                return True
        return False

    # ---- geometry
    def box(self, el):
        """(x, y, w, h) of an element in page pixels (left / top / width / height in px, else its parent's box)"""
        if el is None or el.tag == "root":
            return (0.0, 0.0, float(self.W), float(self.H))
        if id(el) in self._boxes:
            return self._boxes[id(el)]
        px, py, pw, ph = self.box(el.parent)

        def px_of(key, ref):
            v = el.style(key)
            if not v:
                return None
            m = re.match(r"^(-?[\d.]+)(px|%)?$", v)
            return None if not m else float(m.group(1)) * (ref / 100.0 if m.group(2) == "%" else 1.0)
        x, y, w, h = px_of("left", pw), px_of("top", ph), px_of("width", pw), px_of("height", ph)
        b = (px + (x or 0.0), py + (y or 0.0), w if w is not None else pw - (x or 0.0), h if h is not None else ph - (y or 0.0))
        self._boxes[id(el)] = b
        return b

    def chain(self, el):
        out = []
        while el is not None and el.tag != "root":
            out.append(el); el = el.parent
        return out

    def _origin(self, el, t, box):
        o = self.value(el, "transformOrigin", t)
        parts = str(o or "50% 50%").replace(",", " ").split()
        parts = (parts + ["50%"])[:2] if parts else ["50%", "50%"]
        out = []
        for v, ref in zip(parts, (box[2], box[3])):
            v = {"left": "0%", "top": "0%", "center": "50%", "right": "100%", "bottom": "100%"}.get(v, v)
            m = re.match(r"^(-?[\d.]+)(px|%)?$", v)
            out.append(0.5 * ref if not m else float(m.group(1)) * (ref / 100.0 if m.group(2) == "%" else 1.0))
        return box[0] + out[0], box[1] + out[1]

    def affine(self, el, t):
        """(s, dx, dy): where the element's untransformed layout point P ends up on the page (s * P + d), all wrappers composed"""
        S, DX, DY = 1.0, 0.0, 0.0
        for e in self.chain(el):
            if not (self.tw.get(e.id) or (e.style("transform") or "").strip() not in ("", "none")):
                continue
            b = self.box(e)
            s = self.value(e, "scale", t)
            s = float(s) if _num(s) else 1.0
            tx = self.value(e, "x", t); ty = self.value(e, "y", t)
            tx = (float(tx) if _num(tx) else 0.0) + (float(self.value(e, "xPercent", t) or 0) if _num(self.value(e, "xPercent", t)) else 0.0) * b[2] / 100
            ty = (float(ty) if _num(ty) else 0.0) + (float(self.value(e, "yPercent", t) or 0) if _num(self.value(e, "yPercent", t)) else 0.0) * b[3] / 100
            ox, oy = self._origin(e, t, b)
            dx, dy = ox * (1 - s) + tx, oy * (1 - s) + ty
            S, DX, DY = s * S, s * DX + dx, s * DY + dy
        return S, DX, DY

    def video_el(self, src, t):
        """the page's <video> that plays this file at time t (same file, else the same file name)"""
        sa = os.path.normcase(os.path.abspath(src))
        best = None
        for e in self.els:
            if e.tag != "video" or not e.a.get("src") or not e.win():
                continue
            a, d = e.win()
            if not (a - 1e-3 <= t < a + d + 1e-3):
                continue
            p = os.path.normcase(os.path.abspath(os.path.join(self.dir, e.a["src"])))
            if p == sa:
                return e
            if os.path.basename(p) == os.path.basename(sa) and best is None:
                best = e
        return best

    def cam(self, el, info):
        """t -> (k, px, py): page pixels per source pixel and where the source's centre sits (object-fit: cover in the element's box)"""
        b = self.box(el)
        v = (info or {}).get("v") or {}
        sw, sh = v.get("w") or b[2], v.get("h") or b[3]
        f = max(b[2] / sw, b[3] / sh) if sw and sh else 1.0
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2

        def at(t):
            s, dx, dy = self.affine(el, t)
            return f * s, s * cx + dx, s * cy + dy
        return at

    def clip_rect(self, el, t):
        """(x0, y0, x1, y1) in page pixels: where the element can draw at t - its own box (a <video>'s object-fit: cover ends there)
        and every wrapper that clips (overflow: hidden), each moved / scaled by its transforms. A bars / window layout's clip is
        drawn only inside its box: Premiere gets the same edges as a Crop on V1"""
        x0, y0, x1, y1 = 0.0, 0.0, float(self.W), float(self.H)
        for e in self.chain(el):
            if e is not el and "hidden" not in (e.style("overflow") or "") and not e.cls & {"vid", "win"}:
                continue
            s, dx, dy = self.affine(e, t)
            b = self.box(e)
            x0, y0 = max(x0, s * b[0] + dx), max(y0, s * b[1] + dy)
            x1, y1 = min(x1, s * (b[0] + b[2]) + dx), min(y1, s * (b[1] + b[3]) + dy)
        return x0, y0, x1, y1

    def y_extent(self, e, ts):
        """(top, bottom) in page pixels the element can cover at the times ts; +-1e9 = it may reach past that edge (unknown). A
        zero-height anchor whose content is pinned to its bottom (a title above a box) hangs above it, anything else may grow down;
        something inside it that GSAP moves or scales = unknown (it could cross the box)"""
        moving = lambda w: any(p in w.frm or p in w.to for p in ("x", "y", "xPercent", "yPercent", "scale", "scaleY", "rotation"))
        for k in self.subtree(e)[1:]:
            if any(moving(w) for w in (self.tw.get(k.id) or []) if k.id) or any(moving(w) for c in k.cls for w in self.tw_cls.get(c) or []):
                return -1e9, 1e9
        if any(moving(w) for w in self.tw_sub.get(e.id) or []) if e.id else False:
            return -1e9, 1e9
        b = self.box(e)
        lo, hi = b[1], b[1] + b[3]
        if b[3] <= 0.5:
            kids = [k for k in e.kids if k.tag not in ("script", "style")]

            def pinned(k):
                m = re.match(r"^(-?[\d.]+)(px)?$", k.style("bottom") or "")
                return m and float(m.group(1)) >= 0 and k.style("top") is None
            lo, hi = (-1e9, b[1]) if kids and all(pinned(k) for k in kids) else (b[1], 1e9)
        out_lo, out_hi = 1e9, -1e9
        for t in ts:
            s, _, dy = self.affine(e, t)
            out_lo, out_hi = min(out_lo, lo if lo <= -1e9 else s * lo + dy), max(out_hi, hi if hi >= 1e9 else s * hi + dy)
        return out_lo, out_hi

    def step_times(self, el):
        """times where a tween on the element or a wrapper can jump (set / fromTo / from starts)"""
        out = set()
        for e in self.chain(el):
            for w in self.tw.get(e.id) or []:
                if any(p in w.frm or p in w.to for p in CAM_PROPS) and w.kind in ("set", "fromTo", "from"):
                    out.add(round(w.t, 4))
        return sorted(out)

    def look_windows(self, el, t0, t1, fps):
        """[(a, b)] inside t0..t1 where the element or a wrapper shows a look the footage alone does not (blur, a card frame, a glow,
        a fade, a rotation, a squash): the finished video shows it, V1 cannot"""
        chain = [e for e in self.chain(el) if self.tw.get(e.id)]
        if not chain:
            return []
        props = {p for e in chain for w in self.tw[e.id] for p in list(w.frm) + list(w.to) if p in LOOK_PROPS}
        if not props:
            return []
        out, cur = [], None
        for f in range(int(t0 * fps), int(math.ceil(t1 * fps))):
            t = (f + 0.5) / fps
            on = any(not _neutral(p, self.value(e, p, t)) or self.changing(e, p, t) for e in chain for p in props)
            if on and cur is None:
                cur = f / fps
            elif not on and cur is not None:
                out.append((cur, f / fps)); cur = None
        if cur is not None:
            out.append((cur, t1))
        return out

    def layer(self, e, total):
        """a full-length (>= 85 % of the video) layer that is no graphic - see _layer"""
        w = e.win() if "clip" in e.cls else None
        if not w or w[1] < 0.85 * total:
            return False
        k = id(e)
        if k not in self._lay:
            self._lay[k] = _layer(e)
        return self._lay[k]

    def static_label(self, e, total):
        """a text that sits still on screen for (nearly) the whole video - a watermark / handle / signature (no id, nothing moves it)"""
        w = e.win()
        if not w or w[1] < 0.85 * total or e.id:
            return False
        stack, txt = [e], False
        while stack:
            k = stack.pop()
            if (k.id and k is not e) or (k.id and self.tw.get(k.id)) or k.tag in ("video", "img", "svg", "canvas", "picture"):
                return False
            txt = txt or k.txt
            stack += k.kids
        return txt

    def _skips(self, base_els):
        """(ids of the footage, its wrappers and everything inside it; ids of the footage's wrapper chain alone)"""
        skip, chain = set(), set()
        for el in base_els:
            ch = {id(e) for e in self.chain(el)}
            skip |= ch; chain |= ch
            stack = list(el.kids)
            while stack:
                e = stack.pop(); skip.add(id(e)); stack += e.kids
        return skip, chain

    def _ruled_out(self, e, chain, total):
        """None = a graphic; else why not: 'captions' / 'layer' (inside the captions or a full-frame layer) / 'chrome' (a small static
        label: a source credit, a watermark - noted, not on V2)"""
        if e.cls & _CHROME_CLS or any(k.cls & _CHROME_CLS for k in e.kids):
            return "chrome"
        if e.cls & _CAP_CLS or any(k.cls & _CAP_CLS for k in e.kids):
            return "captions"
        p = e.parent
        while p is not None and p.tag != "root":           # inside the captions / a background / a matte (never the footage's own
            if id(p) not in chain and (self.layer(p, total) or p.cls & _CHROME_CLS):  # wrapper: a stream's #stage holds its counter)
                return "layer"
            p = p.parent
        return None

    @staticmethod
    def subtree(e):
        """the element and everything inside it, in page order"""
        out, stack = [], [e]
        while stack:
            k = stack.pop()
            out.append(k)
            stack += reversed(k.kids)
        return out

    def text_of(self, e, n=60):
        s = " ".join(k.txt for k in self.subtree(e) if k.txt)
        return s if len(s) <= n else s[:n - 3].rstrip() + "..."

    def persists(self, d, total, whole=None):
        """an element on screen this long stays (a topic pill, a call to action, a channel tag): >= 85 % of its page and either >= 85 %
        of the whole video or 20 s (a long-form part's page is a slice of the video: a card filling a short last part is no device)"""
        return d >= PERSIST * total and d >= min(PERSIST * (whole or total), PERSIST_S)

    def anim_windows(self, e, a, b, gap=0.25):
        """[(x, y)] inside a..b where the element or anything in it moves, fades, counts or changes (its GSAP tweens, tweens on what is
        inside it, a count-up / timer written from onUpdate) - the stretches of a device that stays on screen that V2 must play"""
        iv = []
        for k in self.subtree(e):
            tws = ((self.tw.get(k.id) or []) + (self.tw_sub.get(k.id) or []) if k.id else []) + [w for c in k.cls for w in self.tw_cls.get(c) or []]
            for w in tws:
                if w.kind == "set" or w.dur <= 0:
                    continue
                iv.append((w.t, b if w.rep < 0 else w.t + w.dur * (w.rep + 1)))
            iv += self.tw_js.get(k.id) or [] if k.id else []
        out = []
        for x, y in sorted(iv):
            x, y = max(x, a), min(y, b)
            if y - x <= 1e-3:
                continue
            if out and x <= out[-1][1] + gap:
                out[-1] = (out[-1][0], max(out[-1][1], y))
            else:
                out.append((x, y))
        return out

    def _device(self, e, a, b, lab, out):
        """a device that stays on screen: V2 gets only its animations; the still rest is named in the READ_ME (self.persist_seen)"""
        wins = self.anim_windows(e, a, b)
        out += [(x, y, lab) for x, y in wins]
        self.g_els += [(x, y, lab, e) for x, y in wins]
        shown = wins[0][0] if wins and wins[0][0] - a <= 2.0 else a      # a pill that pops in 0.6 s after its window opens: from then
        self.persist_seen.append((lab, self.text_of(e), shown, b, round(sum(y - x for x, y in wins), 3)))

    def graphics(self, total, base_els, whole=None):
        """[(a, b, label)]: every timed element that is not the footage (its wrappers, what is inside it), an audio track, the captions
        or a full-frame layer (background, blur, matte, vignette, grain, watermark) - the finished video shows a graphic there, for as
        long as it is on screen. Elements next to the footage inside its own wrapper (a stream's #stage: its LIVE counter, its
        scribbles) are graphics. A device that stays on screen (persists(): a topic pill, a call to action) gives V2 only its
        animations - on V2 for its whole time it would hide V1 for the whole video; the rest is listed in self.persist_seen for the
        READ_ME. Small static labels (a source credit, a watermark) are left out and listed in self.chrome_seen. whole = the video's
        length when this page is one part of it (long-form)."""
        skip, chain = self._skips(base_els)
        out = []
        for e in self.els:
            w = e.win()
            if "clip" not in e.cls or e.tag in ("audio", "script", "style") or not w or id(e) in skip:
                continue
            a, d = w
            if d <= 0.04:
                continue
            if self.layer(e, total):
                continue
            why = self._ruled_out(e, chain, total) or ("chrome" if self.static_label(e, total) else None)
            if why == "chrome":
                self.chrome_seen.add(next((c for k in [e] + e.kids for c in k.cls & _CHROME_CLS), "label"))
            if why:
                continue
            lab = e.id or os.path.basename(e.a.get("src") or "") or e.tag
            lab = re.sub(r"\d+$", "", lab) or lab
            if self.persists(min(d, total - a), total, whole):
                self._device(e, a, min(a + d, total), lab, out)
                continue
            out.append((a, min(a + d, total), lab))
            self.g_els.append((a, min(a + d, total), lab, e))
        return out + self.untimed(total, base_els, whole)

    def untimed(self, total, base_els, whole=None):
        """[(a, b, label)]: elements with no time window of their own that GSAP still brings in (a call-to-action pill that pops in at
        0.6 s and stays): from their first tween to the tween that hides them (else the end)"""
        skip, chain = self._skips(base_els)
        out = []
        for e in self.els:
            if not e.id or e.id not in self.tw or e.tag in ("audio", "script", "style", "video") or id(e) in skip or "clip" in e.cls:
                continue
            p, inside = e.parent, False
            while p is not None and p.tag != "root":
                if p.win() or id(p) in skip:
                    inside = True; break
                p = p.parent
            if inside or self._ruled_out(e, chain, total):
                continue
            tws = self.tw[e.id]
            if not any(p_ in w.frm or p_ in w.to for w in tws for p_ in ("opacity", "autoAlpha", "scale", "x", "y", "xPercent", "yPercent")):
                continue
            a = min(w.t for w in tws)
            last = max(tws, key=lambda w: w.t + w.dur)
            hide = any(_num(last.to.get(p_)) and float(last.to[p_]) <= 0.01 for p_ in ("opacity", "autoAlpha", "scale"))
            b = last.t + last.dur if hide else total
            a, b = max(0.0, a), min(b, total)
            if b - a > 0.04 and a < total:
                lab = re.sub(r"\d+$", "", e.id) or e.id
                if self.persists(b - a, total, whole):      # it stays: V2 plays its entrance / exit / changes, the READ_ME names it
                    self._device(e, a, b, lab, out)
                else:
                    out.append((a, b, lab))
                    self.g_els.append((a, b, lab, e))
        return out


def _rdp(pts, tol):
    """Ramer-Douglas-Peucker on [(frame, (v0, v1, v2))] with a per-channel tolerance: the keyframes a linear interpolation needs"""
    if len(pts) <= 2:
        return pts
    (fa, va), (fb, vb) = pts[0], pts[-1]
    worst, wi = 0.0, 0
    for i in range(1, len(pts) - 1):
        f, v = pts[i]
        u = (f - fa) / (fb - fa) if fb != fa else 0.0
        err = max(abs(v[c] - (va[c] + (vb[c] - va[c]) * u)) / tol[c] for c in range(len(v)))
        if err > worst:
            worst, wi = err, i
    if worst <= 1.0:
        return [pts[0], pts[-1]]
    return _rdp(pts[:wi + 1], tol)[:-1] + _rdp(pts[wi:], tol)


def _camera(clips, ctx):
    """V1 clips that carry a camera ("cam": t -> (k, px, py)): split at every jump of the camera, then the Scale / Center the finished
    frame shows - one value when it holds still, keyframes (linear, as few as needed) while it moves"""
    out, fps = [], ctx.fps
    for c in clips:
        cam = c.pop("cam", None)
        steps = c.pop("cam_steps", [])
        rect = c.pop("clip_rect", None)              # t -> (x0, y0, x1, y1): the box the page draws the clip in (bars / window layout)
        if cam is None or c.get("rendered") or c.get("still") and not c.get("cam_still"):
            out.append(c); continue
        info = probe(c["src"]) or {}
        v = info.get("v") or {}
        sw, sh = v.get("w") or ctx.w, v.get("h") or ctx.h
        F0, F1 = int(round(c["t0"] * fps + 1e-6)), int(round(c["t1"] * fps + 1e-6))     # the clip's frames as XML.f counts them
        if F1 <= F0:
            out.append(c); continue

        snap = {}                                    # frame -> time to sample instead (a jump 1 frame off a cut moves onto the cut)

        def val(F):
            t = snap.get(F, F / fps + 1e-4)
            k, px, py = cam(t)
            v = (round(k * 100, 3), round((px - ctx.w / 2) / sw, 5), round((py - ctx.h / 2) / sh, 5))
            if rect is None:
                return v
            x0, y0, x1, y1 = rect(t)                 # Crop (% of the source, left / right / top / bottom): what lies outside the box
            cw, ch = max(k * sw, 1e-6), max(k * sh, 1e-6)
            cl = lambda x: round(min(100.0, max(0.0, x * 100)), 3)
            return v + (cl((x0 - (px - cw / 2)) / cw), cl(((px + cw / 2) - x1) / cw), cl((y0 - (py - ch / 2)) / ch), cl(((py + ch / 2) - y1) / ch))
        cuts = [F0]
        for ts in steps:                             # a jump inside the clip = a cut (the frame that first shows the new framing)
            F = int(math.ceil(ts * fps - 1e-6))
            if F0 < F < F1:
                a, b = cam(ts - 1e-4), cam(ts + 1e-4)
                if abs(a[0] - b[0]) / max(a[0], 1e-6) > 0.002 or abs(a[1] - b[1]) > 1 or abs(a[2] - b[2]) > 1:
                    if F - F0 <= 1:                  # the engine's jump lands one frame after the picture cut: start on the new framing
                        snap.update({x: ts + 1e-4 for x in range(F0, F)})
                    elif F1 - F <= 1:                # ... or one frame before the next cut: keep the old framing to the cut
                        snap.update({x: ts - 1e-4 for x in range(F, F1)})
                    else:
                        cuts.append(F)
        cuts = sorted(set(cuts)) + [F1]
        sp = c.get("speed", 1.0)
        for k, (fa, fb) in enumerate(zip(cuts, cuts[1:])):
            p = dict(c)
            if k:
                p["a"] = c["a"] + (fa / fps - c["t0"]) * sp
                p["t0"] = fa / fps
                p["name"] = c["name"] if len(cuts) <= 2 else f"{c['name']} ({k + 1})"
            p["t1"] = fb / fps if fb < F1 else c["t1"]
            pts = [(F, val(F)) for F in range(fa, fb)]
            first = pts[0][1]
            p["scale"], p["center"] = first[0], (first[1], first[2])
            if rect is not None and any(x > 0.01 for _, v in pts for x in v[3:]):
                p["crop"] = first[3:]
            moving = any(abs(v[0] - first[0]) > 0.05 or abs(v[1] - first[1]) > 0.0004 or abs(v[2] - first[2]) > 0.0004
                         or any(abs(x - y) > 0.05 for x, y in zip(v[3:], first[3:])) for _, v in pts)
            if moving and abs(sp - 1.0) < 1e-4:
                keys = _rdp(pts, (0.05, 0.0004, 0.0004) + (0.05,) * (len(first) - 3))
                p["skeys"] = [(F / fps, v[0]) for F, v in keys]
                p["ckeys"] = [(F / fps, (v[1], v[2])) for F, v in keys]
                if p.get("crop"):
                    p["crkeys"] = [(F / fps, v[3:]) for F, v in keys]
            out.append(p)
    return out


# ------------------------------------------------------------------ engines: the picture (V1 footage, V2 graphics)
def _find(words, term, after=0.0, before=1e9):
    """hf_build.Words.find: the first word starting with term in [after, before)"""
    term = str(term).lower().strip(".,!?'\"")
    for x in words:
        if x["s"] >= before:
            break
        if x["s"] >= after - 0.01 and x["w"].lower().strip(".,!?'\"").startswith(term):
            return x["s"]
    return None


LF_MOVES = ["zoom_in", "pan_right", "zoom_out", "pan_left", "focus", "pan_up", "pan_down"]     # hf_build.MOVES


def _old_page(pd):
    """True when this build's page was made before the still moves (2026-11-13): a page without the named eases plays every still
    on the old zoom / pan cycle, whatever the picker would pick today (no page: False - the export follows today's hf_build)"""
    p = os.path.join(pd, "hf", "index.html")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return "registerEase('kb'" not in f.read()
    except OSError:
        return False


def _pack_page(pd):
    """(2026-11-16, bug mwjmxkk5) True when this build's page plays the official GTA 6 pack camera (one push to 1.06; a pack HUD moment
    the drift): its hf/index.html marks those shots data-cam="pack" - or there is no page (a Fast export of an edit never rendered:
    today's hf_build). A page rendered before keeps the camera it played, so V1 matches the finished video (as _old_page)"""
    p = os.path.join(pd, "hf", "index.html")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return 'data-cam="pack"' in f.read()
    except OSError:
        return True


def _cam_page(pd):
    """(2026-12-06, the camera - image engine release 2) this build's page's own verdict: True when it was built with the camera on
    (its <html> carries data-camera="v1": stillmotion.camera_on at its build), False when a page exists without it (built with the
    camera off, or before it), None when there is no page (a Fast export of an edit never rendered: today's hf_build - the flag
    decides). The export follows the page it exports, as _old_page / _pack_page"""
    p = os.path.join(pd, "hf", "index.html")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return 'data-camera="v1"' in f.read(4096)   # (the marker sits on the <html> tag, the page's first line)
    except OSError:
        return None


def _cam_safe(plan, explicit=None, root=None):
    """stillmotion.camera_on that never stops an export (fix round 2026-12-08): a raise in it = today's camera, one WARNING line"""
    from studio import stillmotion as SM
    try:
        return SM.camera_on(plan, explicit, root)
    except Exception as e:                             # noqa: BLE001
        print(f"[camera] WARNING: {e.__class__.__name__}: {e} - the old camera")
        return False


def _calm_page(pd):
    """(image engine release 2: the camera meets the grey drain) the shot ids this build's page gave the drain's calm push
    (<html data-calm="3 7">: stillmotion.calm at its build) - empty for a page without one, or no page"""
    p = os.path.join(pd, "hf", "index.html")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            m = re.search(r'<html[^>]* data-calm="([^"]*)"', f.read(4096))
    except OSError:
        return set()
    return set(m.group(1).split()) if m else set()


def _lf_motion(job):
    """{shot id: (move, clip start, clip length)} exactly as hf_build placed them (per render part: each part is its own build, with its
    own cycle of picture moves and its own clock). A still's move from the picker (studio/stillmotion.py: the same call as hf_build's,
    or the "movement" slice wrote into the plan) is a dict, played over the shot as the page plays it (from its cut in a cuts-only
    style); a shot's own movement is never swapped for a repeat; a portrait picture is an inset card (no move, no cycle step) - as
    hf_build (before 2026-11-13 the export ran the cycle one step off after any portrait still) - unless its pick is a tilt over its
    whole height (stillmotion.layout_of: then it is the picture, with that move). A part whose page was built before
    the still moves (no registerEase('kb') on it: a video rendered before 2026-11-13) keeps the cycle its page plays, with that
    hf_build's own rules (a repeat swapped, also an own one). A style's own grammar (studio/stylekeys.py) as hf_build plays it: its
    footage_motion ("none" = no camera on a clip, else "video:<mode>"), a clip that starts early for a longer dissolve, a still seen
    from its cut on a hard cut"""
    from studio import stillmotion as SM
    from studio import stylekeys as SK
    plan = (_j(job.P("plan.json")) or {}).get("shots") or []
    gstart = {s.get("id"): float(s.get("start", 0)) for s in plan}
    n = (_j(job.P("parts.json")) or {}).get("parts")
    builds = ([os.path.join(PROJ, f"{job.slug}_p{k}") for k in range(1, int(n) + 1)] if n else [job.P()])
    out = {}
    for pd in builds:
        pp = _j(os.path.join(pd, "plan.json")) or {}
        ps = pp.get("shots") or []
        reg = _j(os.path.join(pd, "sources.json"), {}) or {}
        wd = _j(os.path.join(pd, "words.json")) or {}
        if not ps:
            continue
        legacy = _old_page(pd)
        pk = _pack_page(pd)                            # (2026-11-16) its page plays the official pack camera
        cam = _cam_page(pd)                            # (2026-12-06) its page's own verdict on the camera (None: no page - the flag)
        if cam is None:                                # (no page yet - a Fast export of an edit never built: hf_build's own verdict,
            cam = _cam_safe(pp, None, pd)              # the flag and the video's other pages - stillmotion.began_old)
        if not legacy:
            try:                                       # (in memory, as hf_build: a render part plays the whole video's picks of its
                SM.assign(ps, reg, pp, pd, repick=pd == job.P(), pack_cam=pk, camera=cam)   # plan.json, a single build picks as its hf_build did)
                calm = _calm_page(pd)                  # (release 2: the drains' calm push its page played - a part's plan.json holds it)
                if calm:
                    SM.calm(ps, reg, pp, pd, camera=cam, only=calm)
            except Exception:                          # noqa: BLE001 - never stops an export: those stills keep the cycle
                pass
        try:
            fm = SM.footage_cam(pp, SK.footage_motion(pp, log=None), explicit=cam)   # (the camera: none filed = the clip as filmed, as the page)
        except Exception as e:                         # noqa: BLE001 - (fix round 2026-12-08) never stops an export: the old footage camera
            print(f"[camera] WARNING: the footage camera ({e.__class__.__name__}: {e}) - the old camera")
            fm = SK.footage_motion(pp, log=None)
        cutg = SK.cut_grammar(pp, plan or ps, log=None)    # (the whole video's cuts, as hf_build reads them)
        total = float(wd.get("duration") or 0) + 0.4 if isinstance(wd, dict) and _num(wd.get("duration")) else None
        off = gstart.get(ps[0].get("id"), 0.0) if pd != job.P() else 0.0
        starts = [0.0] + [float(s.get("start", 0)) for s in ps[1:]]
        mv, prev = iter(LF_MOVES * 1000), None
        for k, s in enumerate(ps):
            r = reg.get(str(s.get("id"))) or {}
            kind = "image" if s.get("kind") == "screenshot" else s.get("kind")
            if kind != "card" and not r.get("file"):
                kind = "card"
            end = starts[k + 1] if k + 1 < len(ps) else total
            cs = max(starts[k] - SK.lead(pp, cutg, s, k), 0.0)
            move = None
            if kind in ("video", "image"):
                from studio import gtakit as GK
                hud = (GK.hud_whole(r) if pk else GK.gameplay(r)) or bool(s.get("hud"))   # hf_build's rule: a My-gameplay shot's HUD
                pack = pk and GK.pack_moment(r) and not hud    # stays whole (a 1.2 % drift); an official pack shot one push to 1.06 -
                if r.get("kind") == "video":                   # a page before that: neither (it played the video camera)
                    move = (None if fm == "none" else "hud" if hud else (f"pack:{fm}" if fm else "pack") if pack
                            else f"video:{fm}" if fm else "video")
                elif SM.layout_of(s, r) != "inset":          # (hf_build's: a portrait card - unless its pick is a tilt)
                    own = s.get("movement")
                    if (hud or pack) and SM.picked(own):
                        own = None                             # (hf_build: a pick left on a My-gameplay still - the hud drift; a pack one)
                    if legacy:                                 # the hf_build that built this page: no still moves, a repeat swapped
                        move = (own if isinstance(own, str) and not SM.is_still(own) else ("zoom_in" if own else None)) or next(mv)
                        if move == prev:
                            move = next(mv)
                        prev = move
                        if hud and not own:
                            move = "hud"
                    elif SM.is_still(own):
                        move = own
                        prev = SM.name(own)
                        if k and SK.entry(pp, cutg, s, k)[0]:
                            cs = starts[k]                     # (hf_build: a hard cut shows the still from its cut)
                        else:                                  # (a dissolve-in: the camera's "at" counts from the CUT, as hf_build plays
                            move = SM.with_cut(own, starts[k] - cs)   # it - the same object back for a move without one)
                    else:
                        move = own or next(mv)
                        if not own and move == prev:
                            move = next(mv)
                        prev = move
                        if hud and not own:
                            move = "hud"
                        elif pack and not own:
                            move = "pack"                      # (hf_build: an official pack still - the one push to 1.06)
            if move and end is not None:
                out[s.get("id")] = (move, off + cs, end - cs)
    return out


def _lf_cam(move, cs, dur, info, ctx):
    """hf_build.motion_js for one shot (transform-origin 50% 35%, the .media CSS): t -> (k, px, py), and its jump times. A still's
    move (studio/stillmotion.py) plays its resolved segments with their named eases (kb ...) around its own anchor - the same numbers
    the page's tweens have (premiere._ease knows the names)"""
    from studio import stillmotion as SM
    v = (info or {}).get("v") or {}
    sw, sh = v.get("w") or ctx.w, v.get("h") or ctx.h
    f = max(ctx.w / sw, ctx.h / sh)
    if SM.is_still(move):
        R = SM.resolve(move, cs, dur, (v.get("w"), v.get("h")) if v.get("w") and v.get("h") else None)
        ox, oy = ctx.w * R["origin"][0], ctx.h * R["origin"][1]
        cx, cy = ctx.w / 2, ctx.h / 2

        def at_still(t):
            s, xp, yp = SM.sample(R, t, _ease)
            return f * s, s * cx + ox * (1 - s) + xp / 100 * ctx.w, s * cy + oy * (1 - s) + yp / 100 * ctx.h
        return at_still, SM.steps(R)                   # (the camera's step recut: the V1 clip is split there - [] for every move of today)
    ox, oy, cx, cy = ctx.w * 0.5, ctx.h * 0.35, ctx.w / 2, ctx.h / 2
    if move == "video":                              # jump cuts inside the shot: wide 1.04 -> 1.14, punched 1.28 -> 1.40, every ~3.4 s
        n = max(1, round(dur / 3.4)); seg = dur / n
        segs = [(cs + i * seg, seg, (1.04, 1.14) if i % 2 == 0 else (1.28, 1.40), (0, 0), (0, 0)) for i in range(n)]
    elif isinstance(move, str) and move.startswith("video:"):   # the style's own footage_motion: the numbers hf_build's page plays
        from studio import stylekeys as SK
        segs = [(a, d, (s0, s1), (0, 0), (0, 0)) for a, d, s0, s1 in SK.video_segments(move[6:], cs, dur)] or \
               [(cs, dur, (1.0, 1.0), (0, 0), (0, 0))]
    elif isinstance(move, str) and (move == "pack" or move.startswith("pack:")):   # (2026-11-16, bug mwjmxkk5) an official GTA 6
        from studio import stylekeys as SK                                          # pack shot: ONE push to 1.06, as the page
        segs = [(a, d, (s0, s1), (0, 0), (0, 0)) for a, d, s0, s1 in SK.pack_segments(move[5:] or None, cs, dur)] or \
               [(cs, dur, (1.0, 1.0), (0, 0), (0, 0))]
    else:
        segs = [(cs, dur, *{"zoom_out": ((1.22, 1.04), (0, 0), (0, 0)), "pan_right": ((1.2, 1.2), (4, -4), (0, 0)),
                            "pan_left": ((1.2, 1.2), (-4, 4), (0, 0)), "pan_up": ((1.2, 1.2), (0, 0), (4, -4)),
                            "pan_down": ((1.2, 1.2), (0, 0), (-4, 4)), "focus": ((1.04, 1.24), (0, 0), (0, 0)),
                            "hud": ((1.0, 1.012), (0, 0), (0, 0))}.get(move if isinstance(move, str) else "",   # (a movement dict
                                                                       ((1.0, 1.18), (0, 0), (0, 0))))]          # it does not know: zoom_in, as the page)

    def at(t):
        a, d, (s0, s1), (x0, x1), (y0, y1) = next((sg for sg in reversed(segs) if sg[0] <= t + 1e-6), segs[0])
        p = max(0.0, min(1.0, (t - a) / d)) if d > 0 else 1.0
        s = s0 + (s1 - s0) * p
        tx, ty = (x0 + (x1 - x0) * p) / 100 * ctx.w, (y0 + (y1 - y0) * p) / 100 * ctx.h
        return f * s, s * cx + ox * (1 - s) + tx, s * cy + oy * (1 - s) + ty
    return at, [sg[0] for sg in segs[1:]]


def _nframes(path):
    """the video frames of a file (the mp4 header's count, else counted packets); None = unreadable"""
    for args in (["-show_entries", "stream=nb_frames"], ["-count_packets", "-show_entries", "stream=nb_read_packets"]):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", *args, "-of", "csv=p=0", path], capture_output=True,
                           text=True, errors="replace")
        m = re.match(r"\s*(\d+)", r.stdout or "")
        if m and int(m.group(1)) > 0:
            return int(m.group(1))
    return None


def lf_timemap(ctx):
    """A long-form video rendered in parts (studio/render_parts.py: each part is its own HyperFrames render of ceil(length x fps)
    frames, joined by stream copy) runs LATE against its plan: part k starts in the finished video at the sum of the frames of the parts
    before it, not at its plan start (measured: +0.03 s after part 2 ... +0.47 s = 14 frames after part 28 of a 23-min video). The
    timeline keeps the plan's clock (V1 clips, the camera, the voice, the effects, the captions) and every piece of the finished video
    (V2, V1 slices, V3, the finished sound) is taken from where that moment really is in it: ctx.tmap = [(plan start, finished start)]
    per part, ctx.dur = the timeline's length (the finished video minus the last part's lateness). The parts' frame counts: each
    part.mp4 when it is still there, else ceil(length x fps) - kept only when their sum is the finished video's own frame count."""
    job = ctx.job
    n = (_j(job.P("parts.json")) or {}).get("parts")
    if not n or int(n) < 2:
        return
    gstart = {s.get("id"): float(s.get("start", 0)) for s in (_j(job.P("plan.json")) or {}).get("shots") or []}
    v = (probe(ctx.final) or {}).get("v") or {}
    fps = v.get("fps") or 30.0
    rows = []
    for k in range(1, int(n) + 1):
        pd = os.path.join(PROJ, f"{job.slug}_p{k}")
        ps = (_j(os.path.join(pd, "plan.json")) or {}).get("shots") or []
        wd = _j(os.path.join(pd, "words.json")) or {}
        if not ps or not isinstance(wd, dict) or not _num(wd.get("duration")):
            return                                   # a part is gone: no way to tell where its frames are
        s = 0.0 if k == 1 else gstart.get(ps[0].get("id"))
        if s is None:
            return
        pm = os.path.join(pd, "out", "part.mp4")
        rows.append((float(s), float(wd["duration"]) + 0.4, _nframes(pm) if os.path.isfile(pm) else None))
    if any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
        return
    total = _nframes(ctx.final)
    if not total:
        return
    for name, fr in (("measured", [r[2] for r in rows]), ("ceil", [int(math.ceil(r[1] * fps - 1e-6)) for r in rows]),
                     ("exact", [int(round(r[1] * fps)) for r in rows])):
        if None not in fr and abs(sum(fr) - total) <= 1:
            break
    else:
        ctx.notes.append("this video was rendered in parts and their frames could not be lined up with the finished video: the graphics "
                         "pieces are taken at the plan's times (they may sit a few frames early) - compare them with the finished video")
        return
    tmap, p = [], 0
    for (s, _, _), f in zip(rows, fr):
        tmap.append((s, p / fps)); p += f
    late = tmap[-1][1] - tmap[-1][0]
    if max(abs(pp - s) for s, pp in tmap) < 0.5 / fps:
        return                                       # frame-exact parts: nothing to move
    ctx.tmap = tmap
    ctx.dur = max(1.0, math.floor((ctx.fdur - late) * ctx.fps + 1e-6)) / ctx.fps      # whole timeline frames, never past the video
    ctx.notes.append(f"this video was rendered in {len(tmap)} parts, and each part ran up to one frame long, so the finished video drifts up to "
                     f"{late:.2f} s late against the voice-over by its end: the timeline follows the voice-over's exact clock (it is {late:.2f} s "
                     "shorter than the finished video) and every piece of the finished video (the graphics, the shots cut from it, the "
                     "finished video and sound for reference) is taken from where that moment really is in it - part by part")


MONEY_RE = re.compile(r"[$€£]|cost|price|revenue|sales|billion|million|euro|dollar|\bsek\b|\busd\b|profit|margin", re.I)   # hf_build


def _lf_ov_windows(ov, st, en, words, motion):
    """[(a, b)]: where an overlay of a long-form shot (st..en) is on screen, exactly as hf_build draws it - its count-up, its
    entrance and its exit included (a motion theme's template: its own lead and length per type; the plain renderer's stat: + its money
    rain); [] = hf_build does not draw it"""
    t0 = _find(words, ov["at_word"], st, en) if ov.get("at_word") else None
    if t0 is None:
        t0 = st + float(ov.get("at", 0.8)) + 0.12
    t0 = max(t0 - 0.12, st + 0.2)
    d = float(ov.get("dur", 3.2)) if ov.get("span") else min(float(ov.get("dur", 3.2)), en - t0 - 0.05)
    if d < 0.8:
        return []
    typ = ov.get("type")
    if not motion:
        if typ not in ("lower_third", "stat", "list", "icon", "tag"):
            return []
        money = typ == "stat" and MONEY_RE.search(f'{ov.get("unit", "")} {ov.get("label", "")}')
        return [(t0, t0 + d)] + ([(t0, t0 + 2.8)] if money else [])
    mt = {"lower_third": "lower", "stat": "plate", "tag": "pill"}.get(typ, typ)
    if mt in ("lower", "plate", "bigstat", "pill", "list", "highlight", "typewriter", "spaced"):
        lead = {"plate": 0.6, "bigstat": 1.0, "highlight": 1.0, "typewriter": 0.5, "spaced": 0.3}.get(mt, 0.15)
        ts = max(t0 - lead, st)
        return [(ts, ts + (d + lead + 0.4 if ov.get("span") else min(d + lead + 0.4, en - ts)))]
    if mt == "point":
        a = max(t0 - 0.1, st); return [(a, a + min(d + 0.5, en - st))]
    if mt == "subject":
        a = max(t0 - 0.25, st); return [(a, a + min(d + 0.25, en - st))]
    if mt == "say":
        a = max(t0 - 0.3, st); return [(a, a + d + 0.6)]
    if mt in ("word", "price", "fact", "flag", "money", "count"):
        return [(t0, t0 + d)]
    return []


def _lf_builds(job, total):
    """[(build folder, plan-time offset, its shots with LOCAL starts, its length)]: one per render part, or the project itself"""
    gstart = {s.get("id"): float(s.get("start", 0)) for s in (_j(job.P("plan.json")) or {}).get("shots") or []}
    n = (_j(job.P("parts.json")) or {}).get("parts")
    out = []
    for k, pd in enumerate([os.path.join(PROJ, f"{job.slug}_p{k}") for k in range(1, int(n) + 1)] if n else [job.P()]):
        ps = (_j(os.path.join(pd, "plan.json")) or {}).get("shots") or []
        wd = _j(os.path.join(pd, "words.json")) or {}
        if not ps:
            continue
        off = 0.0 if not k else gstart.get(ps[0].get("id"), float(ps[0].get("start", 0)))
        ln = float(wd["duration"]) + 0.4 if isinstance(wd, dict) and _num(wd.get("duration")) else total - off
        out.append((pd, off, ps, ln))
    return out


def _shown(page, el, t0, t1, fps):
    """[(a, b)] inside t0..t1 where the element is visible at all (its opacity and its wrappers' above 1 %)"""
    chain = [e for e in page.chain(el) if page.tw.get(e.id)]
    out, cur = [], None
    for f in range(int(math.ceil(t0 * fps - 1e-6)), int(math.ceil(t1 * fps - 1e-6))):
        t = (f + 0.5) / fps
        o = 1.0
        for e in chain:
            for p in ("opacity", "autoAlpha"):
                v = page.value(e, p, t)
                o *= float(v) if _num(v) else 1.0
        if o > 0.01 and cur is None:
            cur = f / fps
        elif o <= 0.01 and cur is not None:
            out.append((cur, f / fps)); cur = None
    if cur is not None:
        out.append((cur, t1))
    return out


def _lf_extras(ctx, plan, shots, reg, clean):
    """the long-form graphics the plan does not list, part by part: from the built page when it is still there (every timed element:
    stickers, light leaks / film burns, shape wipes, money rain, smash / whip / dip, the incoming shot's fade / push / whip /
    zoom-through in the 0.42 s before its cut - a style's own dissolve as long as it is, nothing before its hard cut -, template
    layers), else the renderer's own rules (studio/hf_build.py; a style's cut grammar: studio/stylekeys.py)"""
    from studio import stylekeys as SK
    job, fps = ctx.job, ctx.fps
    out, gone = [], 0
    fxd = os.path.join(ROOT, "library", "fx")
    fx = os.listdir(fxd) if os.path.isdir(fxd) else []
    have_burn = any(re.match(r"(burn|film|glitch)-.*\.mp4$", f) for f in fx)
    have_wipe = any(re.match(r"wipe-.*\.webm$", f) for f in fx) and plan.get("wipes", 7)
    cuts_only = bool(plan.get("cuts_only"))
    cutg = SK.cut_grammar(plan, shots, log=None)
    for pd, off, ps, ln in _lf_builds(job, ctx.dur):
        page = Page.load(os.path.join(pd, "hf", "index.html"), ctx)
        starts = [0.0] + [float(s.get("start", 0)) for s in ps[1:]]
        ends = starts[1:] + [ln]
        if page is not None:
            base = []
            for k, s in enumerate(ps):
                el = page.by_id.get(f"s{s.get('id')}")
                if s.get("id") not in clean or el is None or "media" not in el.cls or "bgvid" in el.cls:
                    continue
                base.append(el)
                cs = max(starts[k] - SK.lead(plan, cutg, s, k), 0.0) if k else 0.0
                out += [(off + a, off + b, "transition") for a, b in _shown(page, el, cs, starts[k], fps)]   # seen before its cut
                out += [(off + a, off + b, "transition") for a, b in page.look_windows(el, starts[k], ends[k], fps)]  # blur, fade, ...
            out += [(off + a, off + b, lab) for a, b, lab in page.graphics(ln, base, ctx.dur)]
            ctx.chrome += sorted(page.chrome_seen)
            ctx.persist += [(lab, txt, off + a, off + b, s) for lab, txt, a, b, s in page.persist_seen]
            continue
        gone += any(s.get("id") in clean for s in ps)  # the build page is gone: the renderer's rules (noted when V1 shows clean clips there)
        pwords = [dict(w, s=w["s"] - off, e=w["e"] - off) for w in ctx.words if off - 1e-6 <= w["s"] < off + ln]
        if plan.get("icons", True) and not plan.get("motion"):
            try:
                from studio.hf_build import auto_icons
                cp = json.loads(json.dumps(ps))
                for s, e in zip(cp, ends):
                    s["end"] = e
                cp[0]["start"] = 0.0
                if auto_icons(cp, pwords, (_j(os.path.join(pd, "sources.json"), {}) or reg), plan.get("icon_gap", 12.0)):
                    for s, e in zip(cp, ends):
                        for ov in s.get("overlays") or []:
                            if ov.get("type") == "icon":
                                out += [(off + a, off + b, "sticker") for a, b in _lf_ov_windows(ov, float(s["start"]), e, pwords, False)]
            except Exception:                        # noqa: BLE001 - no stickers library here
                pass
        for k, s in enumerate(ps):
            if not k:
                if off > 1e-6 and have_burn and s.get("burn"):   # (hf_build: a shot's own "burn" on a part's first shot flashes from
                    out.append((off, off + 0.8, "light leak"))   # the part's first frame - the join is a plain cut)
                continue
            st = off + starts[k]
            r = reg.get(str(s.get("id"))) or {}
            kind = "image" if s.get("kind") == "screenshot" else s.get("kind")
            kind = kind if kind == "card" or r.get("file") else "card"
            tr = s.get("transition")
            hard_, ln_ = SK.entry(plan, cutg, s, k)        # (a hard cut: no transition before it; a style's dissolve: its length)
            if not hard_:
                out.append((st - ln_, st, "transition"))
            pr_ = ps[k - 1]
            prev_inset = pr_.get("layout") == "inset" or (reg.get(str(pr_.get("id"))) or {}).get("platform") == "web"
            we = plan.get("wipes", 7) or 0
            if have_wipe and ((we and k % we == we // 2 and kind != "card" and tr != "tv" and not prev_inset and tr is None
                               and not s.get("burn")) or tr == "wipe"):
                out.append((st - 0.8, st + 0.8, "shape wipe")); continue
            be = plan.get("burns", 3) or 0
            if have_burn and ((be and k % be == 0) or s.get("burn")):        # (a shot's own "burn": hf_build burns into it)
                half = (ln_ if not hard_ else T_IN) / 2                      # (its peak: the middle of the transition)
                out.append((st - half - 0.6, st - half + 0.6, "light leak"))
            if cuts_only and plan.get("motion") and tr in ("smash", "whip"):
                out.append((st - 0.4, st + 0.5, tr))
            if cuts_only and plan.get("motion") and (tr == "dip" or (plan.get("dip_every") and k % plan["dip_every"] == 0 and tr is None)):
                out.append((st - 0.3, st + 0.3, "dip"))
    if gone:
        if plan.get("motion") and plan.get("credit_tags"):
            ctx.chrome.append("isrc")
        if plan.get("motion") and plan.get("watermark"):
            ctx.chrome.append("cwm")
        ctx.notes.append(f"the build page{'s' if gone > 1 else ''} of {gone} render part{'s' if gone > 1 else ''} {'are' if gone > 1 else 'is'} gone: "
                         "the transitions, light leaks and stickers there are placed on V2 by the renderer's rules")
    return [(max(0.0, a), min(b, ctx.dur), lab) for a, b, lab in out if b > a]


def pic_longform(ctx):
    job = ctx.job
    plan = _j(job.P("plan.json")) or {}
    shots = plan.get("shots") or []
    reg = _j(job.P("sources.json"), {}) or {}
    words = ctx.words
    idmap = {}                                     # shot id -> (folder that rendered it, index inside that render)
    n = (_j(job.P("parts.json")) or {}).get("parts")
    for k in range(1, int(n or 0) + 1):
        pd = os.path.join(PROJ, f"{job.slug}_p{k}")
        for i, s in enumerate((_j(os.path.join(pd, "plan.json")) or {}).get("shots") or []):
            idmap[s["id"]] = (pd, i)
    fxd = set()                                    # (2026-12-03) the shots whose photo treatment a page really drew (its
    try:                                           # hf/photofx.json "drawn" - studio/hf_build.py): a graphic window on V2
        for fp in ([os.path.join(PROJ, f"{job.slug}_p{k}", "hf", "photofx.json") for k in range(1, int(n or 0) + 1)]
                   or [job.P("hf/photofx.json")]):
            fxd.update(int(x) if str(x).lstrip("-").isdigit() else x for x in ((_j(fp) or {}).get("drawn") or {}))
    except Exception:                              # noqa: BLE001 - a note only: no window, the export as before
        fxd = set()
    fdo = set()                                    # (image engine 2a) the planned overlays a page drew again on its footage or left
    for fp in ([os.path.join(PROJ, f"{job.slug}_p{k}", "hf", "footdesign.json") for k in range(1, int(n or 0) + 1)]   # out (its
               or [job.P("hf/footdesign.json")]):   # hf/footdesign.json "off" - studio/footdesign.py): no window of their own, whatever
        try:                                       # the switch says now (the page drew what its note says; its own element is a graphic)
            offs_ = (_j(fp) or {}).get("off") or []
        except Exception:                          # noqa: BLE001 - a note only, one file: its overlays' windows as before
            offs_ = []
        for x in offs_ if isinstance(offs_, list) else []:
            try:                                   # ([id, k, type] each on its own: a malformed entry never drops the others; an
                fdo.add((str(x[0]), int(x[1]), str(x[2])))   # overlay of another type at that index keeps its window)
            except (TypeError, ValueError, IndexError, KeyError):
                continue
    motion = _lf_motion(job)
    v1, v2, clean = [], [], set()
    from studio import stylekeys as SK
    from studio import stillmotion as _SM
    cutg = SK.cut_grammar(plan, shots, log=None)      # a style's own cuts (studio/stylekeys.py): its dissolves' clips start earlier
    have = {"clip": 0, "raw": 0, "image": 0, "rendered": 0}
    for i, s in enumerate(shots):
        st = float(s.get("start", 0)) if i else 0.0
        en = float(shots[i + 1]["start"]) if i + 1 < len(shots) else ctx.dur
        en = min(en, ctx.dur)
        if en - st < 0.02:
            continue
        sid = s.get("id", i + 1)
        r = reg.get(str(sid)) or {}
        kind = "image" if s.get("kind") == "screenshot" else s.get("kind")
        mv_ = (motion.get(sid) or (None,))[0]          # (hf_build: a portrait picture too is a card on its blurred copy - unless
        layout = _SM.layout_of(dict(s, movement=mv_) if _SM.is_still(mv_) else s, r)   # its pick is a tilt: then it is the picture)
        img = kind in ("video", "image") and r.get("kind", "video") != "video"      # hf_build: the SOURCE kind decides clip or picture
        graphic = bool(s.get("template")) or kind == "card" or not r.get("file") or (img and layout == "inset") or sid in fxd
        pd, k = idmap.get(sid, (job.P(), i))
        lab = (r.get("channel") or r.get("title") or s.get("must_show") or "")[:40]
        c = None
        if r.get("file") and kind in ("video", "image") and not img:
            lead = min(SK.lead(plan, cutg, s, k), st) if k else 0.0
            norm = os.path.join(pd, "hf", "media", f"s{sid}.mp4")
            raw = job.P(r["file"])
            if _ok_file(norm):
                c = vclip(norm, st, en, M_START + lead, f"shot {sid} {lab}".strip()); have["clip"] += 1
            elif _ok_file(raw) and probe(raw):
                d = probe(raw)["dur"]
                need = M_START + (en - st + lead) + 0.1
                slow = min(need / d, 2.5) if d and d < need else 1.0
                c = vclip(raw, st, en, (M_START + lead) / slow, f"shot {sid} {lab}".strip(), speed=round(1 / slow, 4)); have["raw"] += 1
        elif r.get("file") and img and layout != "inset":
            img = job.P(r["file"])
            if _ok_file(img):
                c = vclip(img, st, en, 0.0, f"shot {sid} {lab}".strip(), still=True); have["image"] += 1
        if c is None:
            c = ctx.slice(st, en, f"shot {sid}"); have["rendered"] += 1
        elif sid in motion:                           # the renderer's own push-in / jump-cut zoom / pan, as Scale / Center keyframes
            mv_, cs_, d_ = motion[sid]
            if sid in fxd and _SM.is_still(mv_) and _cam_safe(plan, _cam_page(pd)):       # (2026-12-06, the camera: the page holds a
                mv_ = {"move": "still_hold"}                                              # photo under its drawn treatment - hf_build)
            c["cam"], c["cam_steps"] = _lf_cam(mv_, cs_, d_, probe(c["src"]), ctx)
            c["cam_still"] = bool(c.get("still"))
            have["moves"] = have.get("moves", 0) + 1
        v1.append(c)
        if not c.get("rendered"):
            clean.add(sid)
        if graphic:                                   # a card / template / web card: on screen from its transition in (the cut itself in
            ty = (s.get("template") or {}).get("type") or ("card" if kind in ("card", None) or not r.get("file") else
                                                           "photo fx" if sid in fxd and not s.get("template") else "web card")
            hard_, ln_ = SK.entry(plan, cutg, s, k)   # cuts-only styles and every hard cut) to its end
            v2.append((st - (ln_ if not hard_ else 0.0), en + 0.05, f"{ty}"))
        for k_, ov in enumerate(s.get("overlays") or []):   # the overlay window exactly as hf_build places it
            if (str(sid), k_, str(ov.get("type"))) in fdo:   # (image engine 2a: drawn again on its footage or left out - footdesign.json)
                continue
            for a, b in _lf_ov_windows(ov, st, en, words, bool(plan.get("motion"))):
                v2.append((a, b, f"{ov.get('type', 'overlay')} {ctx.S._txt(ov)}".strip()))
    v2 += _lf_extras(ctx, plan, shots, reg, clean)
    ctx.notes.append(f"{len(v1)} shots: {have['clip'] + have['raw']} as the real clip" + (f", {have['image']} as the picture" if have["image"] else "")
                     + (f", {have['rendered']} cut from the finished video (the source is not on this computer any more)" if have["rendered"] else "")
                     + (" - the renderer's zooms and pans are on the clips as Scale / Center keyframes" if have.get("moves") else ""))
    if have["rendered"] and have["rendered"] >= 0.5 * len(v1):
        ctx.plain.append(f"This project's downloaded clips were cleaned up, so {have['rendered']} of the {len(v1)} shots are cut from your finished "
                         "video instead of the original clips.")
    return v1, v2


def _page_v2(ctx, page, base_els):
    """V2 from the built page: its timed graphic elements + the moments the footage layer itself looks different (a card frame, a blur)"""
    v2 = list(page.graphics(ctx.dur, base_els))
    ctx.chrome += sorted(page.chrome_seen)
    ctx.persist += page.persist_seen
    graded = [e for el in base_els for e in page.chain(el) if not _neutral("filter", e.style("filter"))]
    if graded and not any("colour grade" in n for n in ctx.notes):
        ctx.notes.append("the finished video has a colour grade on the footage (" + str(graded[0].style("filter"))[:60] + "): the clips on V1 are "
                         "ungraded - add a Lumetri Color look in Premiere if you want the same look")
    seen = set()
    for el in base_els:
        if id(el) in seen:
            continue
        seen.add(id(el))
        a, d = el.win() or (0.0, ctx.dur)
        v2 += [(x, y, "transition") for x, y in page.look_windows(el, max(0.0, a), min(ctx.dur, a + d), ctx.fps)]
    return v2


def _shorts_dev_windows(ctx):
    """the shorts.json devices as windows when the build page is gone (times on the voice words, the engine's default lengths)"""
    sj = _j(ctx.job.P("shorts.json")) or {}
    devs = list(sj.get("devices") or []) + [d for s in sj.get("shots") or [] for d in s.get("devices") or []]
    out = []
    try:
        from studio.shorts import when
    except Exception:                                # noqa: BLE001
        when = None
    W = [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in ctx.words]
    for d in devs:
        if d.get("type") in ("punch", "blurbox", None):       # a punch is a camera move (on V1), a blur box hides a logo
            continue
        t = d.get("t") if _num(d.get("t")) else None
        if t is None and when and d.get("at") is not None:
            try:
                t = when(d["at"], W)
            except (SystemExit, Exception):           # noqa: BLE001
                t = None
        if not _num(t):
            continue
        dur = d.get("dur") if _num(d.get("dur")) else {"flash": 0.25, "colorwash": 0.5, "reveal": 0.3}.get(d["type"], 1.5)
        if d.get("until") is not None and when:
            try:
                u = when(d["until"], W)
                dur = u - t if u > t else dur
            except (SystemExit, Exception):           # noqa: BLE001
                pass
        out.append((float(t), min(float(t) + float(dur), ctx.dur), str(d["type"])))
    return out


def _bar_windows(ctx, page, v2, boxes):
    """a short whose clip sits in a box (layout bars / window): the strips above and below the box are the template's (black bars
    with its titles and captions). A graphic that stays inside one strip gets a 4th item - that strip (y0, y1) in pixels: build_model
    cuts its V2 piece to the strip (Crop), so V1 shows through the box. Anything that may reach the box (a ring, a flash, a freeze, a
    look of the clip itself) stays a full-frame piece."""
    top = min(r[1] for r in boxes)
    bot = max(r[3] for r in boxes)
    strips = [s for s in ((0.0, top), (bot, float(ctx.h))) if s[1] - s[0] >= 8]
    if not strips or bot - top < 0.2 * ctx.h:
        return v2
    els = {}
    for a, b, lab, e in page.g_els:
        els.setdefault((round(a, 4), round(b, 4), lab), e)
    out, caps = [], False
    for w in v2:
        a, b, lab = w
        e = els.get((round(a, 4), round(b, 4), lab))
        if e is None:
            out.append(w); continue
        ts = sorted({a + 1e-4, (a + b) / 2, max(a, b - 1e-4)} | {x.t + 1e-4 for k in page.chain(e) for x in page.tw.get(k.id) or [] if a < x.t < b})
        lo, hi = page.y_extent(e, ts)
        s = next((s for s in strips if (lo >= s[0] - 0.5 or s[0] <= 0) and (hi <= s[1] + 0.5 or s[1] >= ctx.h)), None)  # past the frame's
        #                                                                                                       edge = not on screen
        out.append(w if s is None else (a, b, lab, (round(s[0]), round(s[1]))))
        caps = caps or (s is not None and any("sw" in k.cls for k in page.subtree(e)))
    if caps:
        ctx.caps_v2 = True                           # its captions (textcomm's speaker lines) are V2 pictures in a bar
    n = sum(1 for w in out if len(w) == 4)
    if n:
        ctx.notes.append(f"the clip sits in a box between bars: V1 is the clean clip on that box (cut to its edges); {n} graphics in the "
                         "bars are V2 pieces cut to their bar (Crop), the rest full frame")
    return out


def _page_words(page, dur):
    """the words a short's page shows as captions, with their times: textcomm's speaker lines (<span class="sw"> words, each set
    visible by tl.set("#skN .sw:nth-child(k)", {opacity: 1}, t)) - for captions.srt when the project has no words.json (the voice
    is the source clip's own sound)"""
    try:
        js = open(page.path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    at = {(m.group(1), int(m.group(2))): float(m.group(3)) for m in re.finditer(
        r"""tl\.set\(\s*["']#([\w-]+)\s+\.sw:nth-child\((\d+)\)["']\s*,\s*\{\s*opacity\s*:\s*1\s*\}\s*,\s*([\d.]+)\s*\)""", js)}
    out = []
    for e in page.els:
        w = e.win()
        if not e.id or not w:
            continue
        spans = [k for k in page.subtree(e) if "sw" in k.cls]
        if not spans:
            continue
        ts = [at.get((e.id, j + 1)) for j in range(len(spans))]
        end = min(dur, w[0] + w[1])
        for j, (k, t) in enumerate(zip(spans, ts)):
            if t is None or not k.txt:
                continue
            nxt = next((x for x in ts[j + 1:] if x is not None), end)
            out.append({"w": k.txt, "s": t, "e": max(t + 0.05, min(nxt, end))})
    return sorted(out, key=lambda x: x["s"])


def pic_shorts(ctx):
    job = ctx.job
    sh = _j(job.P("hf_short", "short.json")) or {}
    built = sh.get("shots") or []
    page = Page.load(job.P("hf_short", "index.html"), ctx) if built else None
    v1, v2, base, boxes = [], [], [], []
    if built and all(_num(b.get("t")) for b in built):
        n_framed = n_raw = n_cam = 0
        for k, b in enumerate(built):
            t0 = float(b["t"])
            t1 = float(built[k + 1]["t"]) if k + 1 < len(built) else ctx.dur
            framed = job.P("hf_short", "media", f"s{k:02d}.mp4")
            info = probe(framed) if _ok_file(framed) else None
            src = job.P(b["src"]) if b.get("src") and not os.path.isabs(b["src"]) else b.get("src")
            lab = f"shot {k + 1} {os.path.basename(str(b.get('src') or ''))}".strip()
            el = page.video_el(framed, (t0 + t1) / 2) if page and info and info["v"] else None
            boxed = (el is not None and (info["v"]["w"], info["v"]["h"]) != (ctx.w, ctx.h)          # a bars / window layout: the framed
                     and abs(page.box(el)[2] - info["v"]["w"]) <= 2 and abs(page.box(el)[3] - info["v"]["h"]) <= 2)  # clip IS its box
            if info and info["v"] and ((info["v"]["w"], info["v"]["h"]) == (ctx.w, ctx.h) or boxed):
                c = vclip(framed, t0, t1, 0.0, lab + " (framed)"); n_framed += 1
                if el is not None:                    # its push-in, punch-ins and zoom centre, read from the page the short was rendered from
                    c["cam"], c["cam_steps"] = page.cam(el, info), page.step_times(el)
                    base.append(el); n_cam += 1
                if boxed:                             # placed on its box, cut to the box's edges (a punch-in never spills into the bars)
                    c["clip_rect"] = (lambda e_: lambda t: page.clip_rect(e_, t))(el)
                    boxes += [page.clip_rect(el, x) for x in (t0 + 1e-3, (t0 + t1) / 2, max(t0, t1 - 1e-3))]
                v1.append(c)
            elif not b.get("freeze") and _ok_file(src) and probe(src) and probe(src)["v"]:
                v1.append(vclip(src, t0, t1, float(b.get("in") or 0), lab, speed=float(b.get("speed") or 1.0))); n_raw += 1
            else:
                v1.append(ctx.slice(t0, t1, lab))
        rest = len(built) - n_framed - n_raw
        ctx.notes.append(f"{len(built)} shots: {n_framed} as the framed clip of the short"
                         + (" (its push-ins, punch-ins and zoom centres as Scale / Center keyframes)" if n_cam and n_cam == n_framed else
                            f" ({n_cam} with the short's push-ins and punch-ins; the others without them - the short's build page is gone)" if n_cam else
                            " (without the short's slow push-ins and punch-ins: its build page is not on this computer any more)" if n_framed else "")
                         + (f", {n_raw} as the raw clip (scaled to fill, without the short's framing)" if n_raw else "")
                         + (f", {rest} cut from the finished video" if rest else ""))
    else:
        v1 = ctx.slices(ctx.cuts)
        ctx.notes.append("the short's build folder is not on this computer any more: every shot is cut from the finished video")
        ctx.plain.append("This short's build files were cleaned up, so the shots are cut from your finished video instead of the clips.")
    if page is not None and not ctx.words:
        ctx.cap_words = _page_words(page, ctx.dur)
    if page is not None:
        page.g_els = []
        v2 = _page_v2(ctx, page, base)
        if boxes:
            v2 = _bar_windows(ctx, page, v2, boxes)
    else:
        v2 = [(float(d["t"]), min(float(d["t"]) + float(d["dur"]), ctx.dur), str(d.get("type") or "device"))
              for d in sh.get("devices") or [] if _num(d.get("t")) and _num(d.get("dur")) and d["dur"] > 0.1] + _shorts_dev_windows(ctx)
    return v1, v2


def pic_facecam(ctx):
    job = ctx.job
    cj = _j(job.P("cut.json")) or {}
    sh = _j(job.P("hf_short", "short.json")) or {}
    fc = _j(job.P("facecam.json")) or {}
    face = job.P("face.mp4")
    joins = [float(j) for j in cj.get("joins") or [] if _num(j) and 0.05 < j < ctx.dur - 0.05]
    info = probe(face) if _ok_file(face) else None
    page = Page.load(job.P("hf_short", "index.html"), ctx)
    v1, base = [], []
    if info and info["v"] and page is not None and page.video_el(face, ctx.dur / 2) is not None:
        # the page the video was rendered from: the exact jump-cut punches, push-ins and the face centre each zoom is anchored on
        bounds = sorted({0.0, ctx.dur} | {round(x, 3) for x in joins} | {round(float(s[0]), 3) for s in sh.get("shots") or [] if _num(s[0])}
                        | {round(float(s[1]), 3) for s in sh.get("shots") or [] if _num(s[1])})
        bounds = [b for b in bounds if 0 <= b <= ctx.dur]
        for n, (x, y) in enumerate(zip(bounds, bounds[1:])):
            el = page.video_el(face, (x + y) / 2)
            c = vclip(face, x, y, x, f"face {n + 1}")
            if el is not None:
                c["cam"], c["cam_steps"] = page.cam(el, info), page.step_times(el)
                base.append(el)
            else:
                c["scale"] = _fill_size(ctx, info)
            v1.append(c)
        ctx.notes.append(f"{len(v1)} face pieces from the cut talking-head video (every punch-in / push-in as Scale / Center keyframes, "
                         "on the same face centre as the finished video)")
    elif info and info["v"]:
        scale0 = _fill_size(ctx, info)
        if sh.get("shots"):                           # Head Cast: its face shots carry their own zoom
            zs = [(float(a), float(b), float(z)) for a, b, z in sh["shots"]]
            bounds = sorted({0.0, ctx.dur} | {round(x, 3) for x in joins} | {round(a, 3) for a, _, _ in zs} | {round(b, 3) for _, b, _ in zs})
            for x, y in zip(bounds, bounds[1:]):
                z = next((zz for a, b, zz in zs if a - 0.01 <= x < b - 0.01), 1.0)
                c = vclip(face, x, y, x, "face", scale=round(scale0 * z, 3))
                if z != 1.0:
                    c["center"] = (0.0, round((z - 1) * (0.5 - 0.36), 4))
                v1.append(c)
        else:                                         # facecam: jump cuts alternate 1.0 / punch, zoomed on 50% 36%
            pz = float(fc.get("punch", 1.12))
            bounds = [0.0] + joins + [ctx.dur]
            for n, (x, y) in enumerate(zip(bounds, bounds[1:])):
                z = 1.0 if n == 0 else (pz if (n - 1) % 2 == 0 else 1.0)
                c = vclip(face, x, y, x, f"face {n + 1}", scale=round(scale0 * z, 3))
                if z != 1.0:
                    c["center"] = (0.0, round((z - 1) * (0.5 - 0.36), 4))   # zoom anchored 14 % above the centre
                v1.append(c)
        ctx.notes.append(f"{len(v1)} face pieces from the cut talking-head video (jump-cut zooms as Scale; the video's build page is not on this "
                         "computer any more, so the slow push-ins are missing and each zoom is centred on an estimate of the face)")
    else:
        v1 = ctx.slices(joins or ctx.cuts, "face")
        ctx.notes.append("the cut face video is not on this computer any more: the face pieces are cut from the finished video")
        ctx.plain.append("This project's cut face video was cleaned up, so the face shots are cut from your finished video.")
    v2 = [(float(b["t"]), min(float(b["e"]), ctx.dur), (b.get("type") or "beat") + (f" {b['label']}" if b.get("label") else ""))
          for b in sh.get("beats") or [] if _num(b.get("t")) and _num(b.get("e")) and b["e"] > b["t"]]
    if page is not None:                              # + the engine's transitions (the speaker in a card, blurs, glitches) and stickers
        v2 += _page_v2(ctx, page, base or [e for e in [page.video_el(face, ctx.dur / 2)] if e is not None])
    return v1, v2


def _reacts(page, ctx):
    """[(video element, file, start, end)]: the clip's react cut-aways (clipper react fx: media/rx<k>.mp4 in a full-frame .vid wrapper
    over the framed episode) - the footage the finished clip shows there, for V1 (on V2 a react that runs the whole clip hid V1)"""
    out = []
    for e in page.els:
        src = e.a.get("src") or ""
        w = e.win()
        if e.tag != "video" or not w or not re.fullmatch(r"media/rx\d+\.mp4", src.replace("\\", "/")) or "vid" not in e.parent.cls:
            continue
        x, y = max(0.0, w[0]), min(ctx.dur, w[0] + w[1])
        p = os.path.join(page.dir, *src.split("/"))
        bx = page.box(e)
        if y - x > 0.04 and _ok_file(p) and (probe(p) or {}).get("v") and bx[2] >= 0.98 * page.W and bx[3] >= 0.98 * page.H:
            out.append((e, p, x, y))
    return out


def _splice(v1, x, y):
    """the V1 clips with x..y cut out (a clip running across it keeps its parts before and after, the second one later in its file)"""
    out = []
    for c in v1:
        if c["t1"] <= x + 1e-6 or c["t0"] >= y - 1e-6:
            out.append(c); continue
        if c["t0"] < x - 1e-6:
            out.append(dict(c, t1=x))
        if c["t1"] > y + 1e-6:
            out.append(dict(c, t0=y, a=c["a"] + (y - c["t0"]) * c.get("speed", 1.0)))
    return out


def pic_podcast(ctx):
    job = ctx.job
    base = job.P(f"hf_{job.clip}", "media", "base.mp4")
    info = probe(base) if _ok_file(base) else None
    built = [p for p in (base, job.P(f"hf_{job.clip}", "index.html")) if os.path.isfile(p)]
    if info and built and max(os.path.getmtime(p) for p in built) > os.path.getmtime(job.video) + 120:
        info = None                                  # the clip was built again after this video was rendered: its build no longer
        ctx.notes.append("the clip's build folder was made again after this video was rendered (it no longer matches the picture): "  # matches it
                         "every piece is cut from the finished clip")
    page = Page.load(job.P(f"hf_{job.clip}", "index.html"), ctx) if info else None
    els = []
    if info and info["v"] and (info["v"]["w"], info["v"]["h"]) == (ctx.w, ctx.h):
        b = sorted({0.0, min(ctx.dur, info["dur"])} | {round(x, 3) for x in ctx.cuts if x < info["dur"] - 0.05})
        v1 = [vclip(base, x, y, x, f"speaker {k + 1}") for k, (x, y) in enumerate(zip(b, b[1:]))]
        reacts = _reacts(page, ctx) if page else []
        for k, (el, src, x, y) in enumerate(reacts):  # a listener's reaction (react fx) fills the frame: it IS the footage there
            v1 = _splice(v1, x, y) + [vclip(src, x, y, 0.0, f"reaction {k + 1}")]
            v1[-1]["cam"], v1[-1]["cam_steps"] = page.cam(el, probe(src)), page.step_times(el)
            els.append(el)
        v1.sort(key=lambda c: c["t0"])
        if reacts:                                    # the framed episode under a react that covers the whole clip is footage, never a graphic
            ba = os.path.normcase(os.path.abspath(base))
            els += [e for e in page.els if e.tag == "video" and e.a.get("src")
                    and os.path.normcase(os.path.abspath(os.path.join(page.dir, e.a["src"]))) == ba]
        for c in v1:                                  # the jump-cut punch-ins (1.0 / 1.1) exactly as the page plays them
            if c["src"] != base:
                continue
            el = page.video_el(base, (c["t0"] + c["t1"]) / 2) if page else None
            if el is not None:
                c["cam"], c["cam_steps"] = page.cam(el, info), page.step_times(el)
                els.append(el)
        if reacts and len(v1) - len(reacts) <= 1 and sum(c["t1"] - c["t0"] for c in v1 if c["src"] == base) < 0.1:
            ctx.notes.append("the clip shows a listener's reaction from start to end: V1 is that reaction clip (with its punch-in as Scale)")
        else:
            ctx.notes.append(f"{len(v1) - len(reacts)} pieces of the framed episode (every jump cut / camera cut"
                             + (", with the clip's punch-ins as Scale)" if els else "; the clip's punch-ins are not on them - its build page is gone)")
                             + (f" and {len(reacts)} listener reaction{'s' if len(reacts) > 1 else ''} as {'their' if len(reacts) > 1 else 'its'} "
                                "own clip" if reacts else ""))
    else:
        v1 = ctx.slices(ctx.cuts, "piece")
        ctx.notes.append("the clip's framed episode is not on this computer any more: the pieces are cut from the finished video")
        ctx.plain.append("This clip's build files were cleaned up, so the speaker shots are cut from your finished clip.")
    if page is not None and els:
        return v1, _page_v2(ctx, page, els)
    v2 = []
    c = next((s for s in (_j(job.P("clips.json")) or {}).get("shorts") or [] if s.get("id") == job.clip), {})
    try:
        pieces, h0 = ctx.S._clip_pieces(job.sslug)
    except (SystemExit, Exception):               # noqa: BLE001
        pieces, h0 = [], 0.0
    for f in c.get("fx") or []:
        if not (_num(f.get("a")) and pieces):
            continue
        a = ctx.S._to_out(pieces, float(f["a"]))
        e = ctx.S._to_out(pieces, float(f["b"])) if _num(f.get("b")) else None
        if a is None:
            continue
        a += h0; e = (e + h0) if e is not None else a + 1.5
        if e > a:
            v2.append((a, min(e, ctx.dur), f"{f.get('type', 'fx')} {ctx.S._txt(f)}".strip()))
    return v1, v2


def pic_rendered(ctx):
    """3D / stickman / anything else: no source footage - the finished video cut at every scene cut"""
    v1 = ctx.slices(ctx.cuts, "scene")
    ctx.notes.append(f"no source footage (everything is drawn by the engine): V1 is the finished video cut at its {len(ctx.cuts)} scene cuts")
    return v1, []


def pic_doc3d(ctx):
    """3D documentary (studio.doc3d): no source footage - the finished video cut at every shot of the build: hf/doc.json has each shot's
    start in seconds (a cut, or where a dissolve / dip begins - a dip is black exactly there). Its 2D layer (titles, dates, clippings,
    maps, the case board) is in that picture. No build page: the scene cuts of the finished video."""
    d = _j(ctx.P("hf", "doc.json")) or {}
    ts = sorted({round(float(s["t"]), 3) for s in d.get("shots") or [] if isinstance(s, dict) and _num(s.get("t"))
                 and 0.05 < float(s["t"]) < ctx.dur - 0.05})
    if ts:
        ctx.cuts = ts
    v1 = ctx.slices(ctx.cuts, "shot")
    ctx.notes.append(f"no source footage (every frame is drawn in 3D): V1 is the finished video cut at its {len(ctx.cuts)} shot changes"
                     + (" (the build's own shot times)" if ts else " (found on the video: the build page is not on this computer any more)"))
    return v1, []


PICTURE = {"long-form": pic_longform, "shorts": pic_shorts, "facecam": pic_facecam, "headcast": pic_facecam, "podcast clip": pic_podcast,
           "3d": pic_rendered, "stickman": pic_rendered, "doc3d": pic_doc3d, "video": pic_rendered}


# ------------------------------------------------------------------ engines: the sound
VOICE_RE = re.compile(r"(^|[/_-])(vo|voice[^/]*|base)\.(mp3|wav|m4a)$|voice", re.I)


def _tags(html_path, offset=0.0):
    """the <audio> clips of a HyperFrames page: (src abs, start, dur, vol, media start, kind)"""
    try:
        html = open(html_path, encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    out, d = [], os.path.dirname(html_path)
    for m in re.finditer(r"<audio\b([^>]*)>", html):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        if "data-rona-premix" in at:                                # the render's premix of these same clips (studio/ffmix.py
            continue                                               # hf_premix): the clips themselves stay, data-hidden, layer by layer
        src = at.get("src") or ""
        if not src or src.startswith(("http:", "https:", "data:")):
            continue
        p = os.path.normpath(os.path.join(d, src))
        try:
            st, du = float(at.get("data-start") or 0) + offset, float(at.get("data-duration") or 0)
            vol, ms = float(at.get("data-volume") or 1), float(at.get("data-media-start") or 0)
        except ValueError:
            continue
        name = os.path.basename(src).lower()
        kind = ("whole" if re.match(r"mix\.(m4a|mp3|wav|aac)$", name) else "voice" if (at.get("id") == "vo" or VOICE_RE.search(name))
                else "music" if re.search(r"music|bed|song", name) else "sfx")
        out.append((p, st, du, vol, ms, kind))
    return out


def _engine_tags(ctx):
    """the engine's own soundtrack, layer by layer, when its build page still says what plays when (None = unknown)"""
    job, eng = ctx.job, ctx.engine
    if eng == "long-form":
        n = (_j(job.P("parts.json")) or {}).get("parts")
        if n:
            plan = (_j(job.P("plan.json")) or {}).get("shots") or []
            start = {s["id"]: float(s.get("start", 0)) for s in plan}
            out = []
            for k in range(1, int(n) + 1):
                pd = os.path.join(PROJ, f"{job.slug}_p{k}")
                ps = (_j(os.path.join(pd, "plan.json")) or {}).get("shots") or []
                tg = _tags(os.path.join(pd, "hf", "index.html"), start.get(ps[0]["id"], 0.0) if ps else 0.0) if ps else None
                if tg is None:
                    return None
                out += [x for x in tg if x[5] != "voice"]          # each part plays its slice of the voice: the whole voice goes on A1
            return out
        return _tags(job.P("hf", "index.html"))
    if eng in ("3d", "doc3d"):
        return _tags(job.P("hf", "index.html"))
    if eng == "stickman":
        b = _j(job.P("hf", "built.json")) or {}
        aud = b.get("aud")
        if isinstance(aud, list) and aud:
            out = []
            for a in aud:
                if not isinstance(a, dict) or not a.get("src"):
                    continue
                tr = a.get("track")
                kind = "voice" if tr == 20 or VOICE_RE.search(a["src"]) else "music" if tr == 19 or re.search(r"music|bed", a["src"], re.I) else "sfx"
                out.append((os.path.normpath(job.P("hf", a["src"])), float(a.get("t", 0)), float(a.get("dur") or 0), float(a.get("vol", 1)), 0.0, kind))
            return out
        return _tags(job.P("hf", "index.html"))
    if eng == "podcast clip":
        return _tags(job.P(f"hf_{job.clip}", "index.html"))
    return None


def _voice_file(ctx):
    job = ctx.job
    cands = []
    if ctx.engine in ("facecam", "headcast"):
        cands += [job.P("voice_fx.wav"), job.P("voice.wav")]
    elif ctx.engine == "podcast clip":
        cands += [job.P(f"hf_{job.clip}", "media", "base.mp3")]
    else:
        w = _j(job.P("words.json"))
        if isinstance(w, dict) and w.get("audio"):
            a = w["audio"]
            cands.append(a if os.path.isabs(a) else os.path.join(ROOT, a))
        cands += [job.P("voice.mp3"), job.P("voice.wav"), job.P("hf", "assets", "voice.mp3"), job.P("hf", "audio", "voice.mp3")]
    for c in cands:
        if _ok_file(c) and probe(c) and probe(c)["a"]:
            return c
    return None


def _speech_spans(ctx):
    try:
        return [(float(a), float(b)) for a, b in ctx.S._speech(ctx.words)]
    except Exception:                              # noqa: BLE001
        return []


def _duck_db(ctx, key_file, ratio, band=False):
    """how far the mix's sidechain pushes a layer down while the voice speaks (threshold 0.04 = -28 dB): the voice's RMS over the
    threshold x (1 - 1/ratio), measured on the file the mix keyed on"""
    if not key_file or not ctx.words:
        return 0.0
    try:
        vdb, _ = ctx.S._voice_level(key_file, ctx.words)
    except Exception:                              # noqa: BLE001
        return 0.0
    return round(max(0.0, min(12.0, (vdb - (2.0 if band else 0.0) + 27.96) * (1 - 1 / ratio))), 1)


def _sidechain(ctx, key, band, pre=None):
    """the dip the sound pass's sidechain gave its effects, per millisecond (dB, <= 0): ffmpeg runs the SAME sidechaincompress
    (threshold 0.04, ratio 4, attack 8 ms, release 280 ms) on a constant, keyed exactly like sounddesign.apply keys it - the voice
    file, else the render's soundtrack band-passed (250 Hz - 3.5 kHz) and gated by the spoken words. None = it could not run."""
    import numpy as np
    if not key or not os.path.isfile(key):
        return None
    total = ctx.dur
    inf = probe(key) or {}
    if not inf.get("a"):
        return None
    tmpd = os.path.join(os.environ.get("TEMP") or os.path.dirname(ctx.final), f"pp_sc_{uuid.uuid4().hex[:8]}")
    os.makedirs(tmpd, exist_ok=True)
    try:
        args = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"aevalsrc=0.1|0.1:s=48000:d={total + 0.5:.3f}", "-i", key]
        if not band:
            parts = [f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{total:.3f}[key]"]
        else:
            up = "pan=stereo|c0=c0|c1=c0" if inf["a"].get("ch") == 1 else "aformat=channel_layouts=stereo"
            if ctx.words:                            # the word gate (apply's duck_gate.wav: 20 ms ramps on every spoken span)
                import soundfile as sf
                kn = np.zeros(int(total * 16000) + 1, np.float32)
                for a_, b_ in ctx.S._speech(ctx.words):
                    i, j = max(0, int(a_ * 16000)), min(len(kn), int(b_ * 16000))
                    if j > i:
                        kn[i:j] = np.minimum(1, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / 320)
                sf.write(os.path.join(tmpd, "gate.wav"), kn, 16000)
                args += ["-i", os.path.join(tmpd, "gate.wav")]
                parts = [f"[1:a]aresample=48000,{up},highpass=f=250,lowpass=f=3500[kb]",
                         f"[2:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{total:.3f}[kg]", "[kb][kg]amultiply[key]"]
            else:
                parts = [f"[1:a]aresample=48000,{up},highpass=f=250,lowpass=f=3500[key]"]
        parts.append(f"[0:a]atrim=0:{total:.3f}[c];[c][key]sidechaincompress=threshold=0.04:ratio=4:attack=8:release=280:makeup=1,"
                     "pan=mono|c0=c0,aresample=1000[o]")
        r = subprocess.run(args + ["-filter_complex", ";".join(parts), "-map", "[o]", "-f", "f32le", "-"], capture_output=True)
        g = np.frombuffer(r.stdout, np.float32)
        if r.returncode or len(g) < 10:
            return None
        return 20 * np.log10(np.clip(g / 0.1, 1e-4, 1.0))
    except Exception:                                # noqa: BLE001
        return None
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def _env_keys(t0, t1, base, env, fps):
    """(level at t0, keys) for a clip that follows the sidechain's dip (as few keyframes as needed: 0.5 dB)"""
    F0, F1 = int(round(t0 * fps)), int(round(t1 * fps))
    if env is None or F1 <= F0:
        return base, []
    at = lambda F: float(env[min(len(env) - 1, max(0, int(round(F / fps * 1000))))])
    pts = [(F, (round(base + at(F), 2),)) for F in range(F0, F1 + 1)]
    if all(abs(v[0] - pts[0][1][0]) < 0.3 for _, v in pts):
        return pts[0][1][0], []
    keys = _rdp(pts, (0.5,))
    return keys[0][1][0], [(F / fps, v[0]) for F, v in keys]


def _level_keys(t0, t1, base, duck, spans, fps, release=0.28):
    """(level at t0, keys [(t, dB)]) for a clip that dips by `duck` dB while the voice speaks"""
    if duck < 0.5:
        return base, []
    sp = [(a, b) for a, b in spans if b > t0 and a < t1]
    if not sp:
        return base, []
    if sp[0][0] <= t0 and sp[-1][1] >= t1 and len(sp) == 1:
        return round(base - duck, 2), []
    keys, one = [], 1.0 / fps
    start = base - duck if sp[0][0] <= t0 else base
    for a, b in sp:
        if a > t0:
            keys += [(a, base), (a + one, base - duck)]
        if b < t1:
            keys += [(b, base - duck), (min(b + release, t1), base)]
    return round(start, 2), [(t, round(v, 2)) for t, v in keys]


def _db(x):
    return 20 * math.log10(max(float(x), 1e-5))


def _pcm(ctx, path):
    """a file's sound as 16 kHz mono (cached per export)"""
    cache = ctx.__dict__.setdefault("_pcm", {})
    if path not in cache:
        try:
            cache[path] = ctx.S._decode(path, 16000)
        except Exception:                            # noqa: BLE001
            cache[path] = None
    return cache[path]


def _win_db(y, a, b, sr=16000):
    import numpy as np
    seg = y[max(0, int(a * sr)):max(0, int(b * sr))]
    return float(20 * np.log10(np.sqrt(np.mean(np.square(seg, dtype=np.float64))) + 1e-9)) if len(seg) > sr // 20 else None


def _match_db(ctx, clip, windows=None, floor=-45.0, plan_clock=False):
    """dB to give this clip so it sits as loud as in the finished video: the median of (finished - clip) over 0.4 s windows - by
    default the spoken ones (the voice is the same signal in both; the bed / effects add little under the words and the median
    ignores the windows they do). Measured, not guessed: an engine's own loudness step and the sound pass's master both show up.
    plan_clock: the clip follows the timeline's clock (the voice-over): the finished video is read where that moment really is in it
    (a long-form video rendered in parts runs late, see lf_timemap)."""
    import numpy as np
    yf, yc = _pcm(ctx, ctx.final), _pcm(ctx, clip["src"])
    if yf is None or yc is None or not len(yc):
        return None
    if windows is None:
        windows = []
        for a, b in (ctx.S._speech(ctx.words) if ctx.words else []):
            t = a
            while t + 0.4 <= b:
                windows.append((t, t + 0.4)); t += 0.4
    off = clip["a"] - clip["t0"]                    # timeline t -> file t + off
    diffs = []
    for a, b in windows:
        if a < clip["t0"] or b > clip["t1"]:
            continue
        fa = ctx.fin(a) if plan_clock else a
        c, f = _win_db(yc, a + off, b + off), _win_db(yf, fa, fa + (b - a))
        if c is not None and f is not None and c > floor:
            diffs.append(f - c)
    return round(float(np.median(diffs)), 1) if len(diffs) >= 5 else None


def _gaps_db(ctx, bed, busy):
    """the sound pass's music bed in the finished video where nothing else plays (no words, no effect): its master step"""
    windows, t = [], 0.0
    while t + 0.4 <= ctx.dur:
        if not any(a < t + 0.4 and b > t for a, b in busy):
            windows.append((t, t + 0.4))
        t += 0.4
    return _match_db(ctx, aclip(bed, 0.0, ctx.dur, 0.0), windows, floor=-55.0)


def sound(ctx):
    """[(lane name, [clips], enabled lane?)] + notes. Lanes: Voice, Music, SFX 1..n, Clip sound, Finished sound (reference)."""
    S, job = ctx.S, ctx.job
    cues_d = _j(S.SD(job.sslug, "cues.json")) or {}
    # every file this may look at, probed at once (one ffprobe each, 8 at a time) + the final's loudness in the background
    w = _j(job.P("words.json"))
    probe_all([job.pre, job.P("voice.mp3"), job.P("voice.wav"), job.P("voice_fx.wav"), job.P("hf", "assets", "voice.mp3"),
               job.P(f"hf_{job.clip}", "media", "base.mp3") if job.clip else None, S.SD(job.sslug, "music_bed.wav"),
               (w.get("audio") if isinstance(w, dict) and w.get("audio") and os.path.exists(str(w.get("audio"))) else None)]
              + [S.sfx_path(c.get("file", "")) for c in cues_d.get("cues") or []] + [t[0] for t in (_engine_tags(ctx) or []) if os.path.exists(t[0])])
    pool = ThreadPoolExecutor(3)
    lf_job = pool.submit(lufs, ctx.final)
    final_info = probe(ctx.final)
    pre = job.pre if job.pre and (probe(job.pre) or {}).get("a") else None
    fast = bool(getattr(ctx, "fast", False))       # Fast export (studio/fastexport.py): ctx.final = the sound pass's master (no video)
    sd = fast or job.video.endswith("_sd.mp4") or bool(re.search(r"_sd\d*\.mp4$", job.video))
    sd = sd and bool(cues_d.get("cues") or cues_d.get("music"))
    voice = _voice_file(ctx)
    layers, whole_reason = [], None                # layers: (kind, clip)
    tags = _engine_tags(ctx)
    eng = ctx.engine
    if tags and eng == "long-form":
        tags = [t for t in tags if t[5] != "voice"]                 # the whole voice-over goes on A1 once
    if fast:                                       # built with the engine sounds off: the render's soundtrack is the voice alone
        tags = [t for t in tags or [] if t[5] not in ("voice", "sfx")] or [("", 0.0, 0.0, 1.0, 0.0, "fast")]
    if tags and not any(t[5] == "whole" for t in tags):
        if eng == "long-form" and voice:
            layers.append(("voice", aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, 0.0, "voice")))
        for p, st, du, vol, ms, kind in tags:
            if kind == "fast":
                continue
            if not _ok_file(p) or not probe(p) or not probe(p)["a"]:
                if kind == "voice":
                    whole_reason = "the voice file of the build is missing"
                continue
            ln = min(du or 1e9, probe(p)["dur"] - ms, ctx.dur - st)
            if ln > 0.02:
                layers.append((kind, aclip(p, st, st + ln, ms, round(_db(vol), 2), ("voice" if kind == "voice" else None))))
        if not any(k == "voice" for k, _ in layers) and voice:
            layers.insert(0, ("voice", aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, 0.0, "voice")))
    elif eng in ("shorts", "facecam", "headcast") and sd:
        # the sound pass renders with the engines' automatic sounds off: the short's soundtrack = voice + its music bed + clip sound
        cfg = _j(job.P("shorts.json" if eng == "shorts" else "facecam.json")) or {}
        sh = _j(job.P("hf_short", "short.json")) or {}
        if voice:
            layers.append(("voice", aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, 0.0, "voice")))
        mus = sh.get("music")
        if mus and _ok_file(mus) and probe(mus) and probe(mus)["a"]:
            mdb = float(cfg.get("music_db", -20 if eng != "headcast" else -22))
            stop = sh.get("music_stop") if _num(sh.get("music_stop")) else ctx.dur
            drop = sh.get("drop") if _num(sh.get("drop")) and eng == "shorts" else None
            md, t = probe(mus)["dur"], 0.0
            while t < min(stop, ctx.dur) - 0.05 and md > 0.5:   # the engine loops a short bed
                e = min(t + md, stop, ctx.dur)
                layers.append(("music", aclip(mus, t, e, 0.0, mdb, "music bed", drop=drop, mduck=True)))
                t = e
        for b in sh.get("shots") or []:
            if not isinstance(b, dict):                   # Head Cast: its shots are [start, end, zoom] face shots - no clip sound
                continue
            if (b.get("vol") or 0) > 0 and not b.get("freeze") and b.get("src") and _num(b.get("t")) and _num(b.get("dur")):
                src = b["src"] if os.path.isabs(b["src"]) else job.P(b["src"])
                if _ok_file(src) and probe(src) and probe(src)["a"]:
                    layers.append(("clip", aclip(src, float(b["t"]), min(float(b["t"]) + float(b["dur"]), ctx.dur), float(b.get("in") or 0),
                                                 round(_db(b["vol"]), 2), f"clip sound {os.path.basename(src)}")))
        if not sh and (pre or not voice):            # the build info is gone: its music bed is unknown - the render's soundtrack in one piece
            layers = []
    elif sd and voice and tags is None and eng in ("long-form", "3d", "stickman", "doc3d", "podcast clip", "video"):
        # sound pass + engine sounds off (the sound-design skill's flow), build page gone: the render's own soundtrack was the voice
        layers.append(("voice", aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, 0.0, "voice")))
        ctx.notes.append("the build page is gone: the render's own sound is taken to be the voice alone (the sound pass renders with the "
                         "automatic sounds off) - check against the 'Finished sound' track")
    lanes = []
    G = 0.0                                          # the render's own layers (voice, engine music / sounds, clip sound)
    M = None                                         # the sound pass's master step (its music bed and effects were mixed BEFORE it)
    ref_used = False
    if sd and pre:
        M = _match_db(ctx, aclip(pre, 0.0, min(ctx.dur, probe(pre)["dur"]), 0.0))
    if layers:
        vlay = next((c for k, c in layers if k == "voice"), None)
        gv = _match_db(ctx, vlay, plan_clock=True) if vlay else None
        if gv is not None:                           # the voice exactly as loud as in the finished video, the other layers kept relative to it
            G = round(max(-15.0, min(15.0, gv - vlay["db"])), 1)
        else:
            lv, lf = (lufs(vlay["src"]) if vlay else None), lf_job.result()
            if lv is not None and lf is not None:
                G = round(max(-12.0, min(12.0, lf - lv - 0.3)), 1)
    elif sd and pre:
        if M is not None:
            G = M
        else:
            lp, lf = lufs(pre), lf_job.result()
            if lp is not None and lf is not None:
                G = round(max(-12.0, min(12.0, lf - lp - 0.3)), 1)
    spans = _speech_spans(ctx)
    # ---- voice / engine soundtrack
    if layers:
        for k, c in layers:
            c["db"] = round(c["db"] + G, 2)
            c["grp"] = "render"
        voices = [c for k, c in layers if k == "voice"]
        lanes.append(("Voice", voices, True))
        mus = [c for k, c in layers if k == "music"]
        if mus and any(c.get("mduck") for c in mus):
            key = voices[0]["src"] if voices else None
            dd = _duck_db(ctx, key, 6)
            for c in mus:
                base, keys = _level_keys(c["t0"], c["t1"], c["db"], dd, spans, ctx.fps, 0.4)
                dr = c.get("drop")
                if dr is not None and dr <= c["t0"]:
                    base, keys = base + 4.08, [(t, v + 4.08) for t, v in keys]
                elif dr is not None and dr < c["t1"]:               # the engine's x1.6 (+4 dB) from the drop on
                    lv = _level_at(base, keys, dr)
                    keys = ([k for k in keys if k[0] < dr - 1.0 / ctx.fps] + [(dr - 1.0 / ctx.fps, lv), (dr, lv + 4.08)]
                            + [(t, v + 4.08) for t, v in keys if t > dr])
                c["db"], c["keys"] = round(base, 2), keys
    elif sd and pre:
        lanes.append(("Voice + engine sound", [aclip(pre, 0.0, min(ctx.dur, probe(pre)["dur"]), 0.0, G, "voice + the render's own sound", grp="render")],
                      True))
        ctx.notes.append("A1 is the render's own soundtrack (voice + the engine's music / sounds in one piece): "
                         + ("this engine does not keep them apart" if eng not in ("shorts", "facecam", "headcast") else
                            "the short's build folder (which says where its music sits) is not on this computer any more"))
        if voice:
            gvo = _match_db(ctx, aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0), plan_clock=True)
            lanes.append(("Voice (alone, switched off)", [aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, gvo or 0.0, "voice alone",
                                                                 enabled=False)], False))
    else:
        whole_reason = whole_reason or ("the engine mixed voice, music and sounds into one track and did not keep the layers"
                                        if not sd else "the render before the sound pass is not on this computer any more")
        lanes.append(("Finished sound", [aclip(ctx.final, 0.0, ctx.dur, 0.0, 0.0, "finished sound (voice + music + effects)")], True))
        ref_used = True
        if voice:
            lanes.append(("Voice (alone, switched off)", [aclip(voice, 0.0, min(ctx.dur, probe(voice)["dur"]), 0.0, 0.0, "voice alone", enabled=False)], False))
        ctx.notes.append(f"A1 is the finished soundtrack in one piece: {whole_reason}" + (" - the clean voice is on A2, switched off" if voice else ""))
        ctx.plain.append("The voice, music and sound effects come as ONE track (the finished sound): "
                         + ("this video was made without the sound pass, so its sounds were never kept apart." if not sd else
                            "the render before the sound pass is not on this computer any more.")
                         + (" The clean voice is there too, switched off." if voice else ""))
        if eng in ("shorts", "facecam", "headcast"):
            mus = (_j(job.P("hf_short", "short.json")) or {}).get("music")
            if mus and _ok_file(mus) and (probe(mus) or {}).get("a"):
                layers.append(("music", aclip(mus, 0.0, min(ctx.dur, probe(mus)["dur"]), 0.0, -20.0, "music bed alone (switched off)", enabled=False)))
    music = [c for k, c in layers if k == "music"]
    # ---- the sound pass: its music bed + every cue
    cues_lanes = []
    ctx.missing_sfx = []
    Gs = 0.0
    if sd:
        bed = S.SD(job.sslug, "music_bed.wav")
        on = not ref_used                          # A1 = the finished sound already holds the bed and the effects: theirs stay off
        legacy = S._legacy(cues_d)
        allc = [c for c in cues_d.get("cues") or [] if isinstance(c, dict) and _num(c.get("t"))]
        cues = sorted([c for c in allc if S.sfx_path(c.get("file", ""))], key=lambda c: float(c.get("t", 0)))
        ctx.missing_sfx = sorted({str(c.get("file") or "?") for c in allc if not S.sfx_path(c.get("file", ""))})
        if M is None and cues_d.get("music") and _ok_file(bed) and probe(bed):
            busy = [(a - 0.1, b + 0.1) for a, b in spans] + [(S.cue_start(c, legacy) - 0.1, S.cue_start(c, legacy) + 2.5) for c in cues]
            M = _gaps_db(ctx, bed, busy)
        if M is not None:
            Gs = round(max(-15.0, min(15.0, M)), 1)
        elif on:
            ctx.notes.append("the music bed and sound effects of the sound pass are at the mix's levels before its final loudness step "
                             "(it could not be measured on this video): compare with the 'Finished sound' track")
        if cues_d.get("music") and _ok_file(bed) and probe(bed):
            music.append(aclip(bed, 0.0, min(ctx.dur, probe(bed)["dur"]), 0.0, Gs, "music bed (" + str(cues_d["music"].get("file", "music"))[:40] + ")",
                               enabled=on, grp="bed"))
        cuts = _j(S.SD(job.sslug, "cuts.json"))
        if not isinstance(cuts, list):
            cuts = ctx.cuts
        key = None
        if not job.clip and os.path.exists(job.P("voice.mp3")) and abs((probe(job.P("voice.mp3")) or {"dur": 0})["dur"] - ctx.dur) < 2.5:
            key = job.P("voice.mp3")
        env = _sidechain(ctx, key or pre, band=not key) if cues and (key or pre) else None
        dd = _duck_db(ctx, key or pre or voice, 4, band=not key) if cues and env is None else 0.0
        out = []
        for c in cues:
            f = S.sfx_path(c["file"])
            if blocked(f) or not probe(f) or not probe(f)["a"]:
                continue
            ref = float(c["t"])
            st = S.cue_start(c, legacy)
            skip = max(0.0, -st); st = max(0.0, st)
            if st >= ctx.dur - 0.02:
                continue
            u = c.get("until", "cut")
            end = (next((x for x in cuts if x > ref + 0.25), None) if u == "cut" else None if u == "full" else float(u))
            flen = probe(f)["dur"] - skip
            fade = None
            if end and end - st > 0.05:
                ln = end - st; fd = min(0.15, ln / 3)
                t1 = st + min(ln + fd / 2, flen)
                if ln + fd / 2 <= flen:
                    fade = (st + ln - fd / 2, t1)
            else:
                t1 = st + flen
            t1 = min(t1, ctx.dur)
            if t1 - st < 1.0 / ctx.fps:
                t1 = min(st + 1.0 / ctx.fps, ctx.dur)
            # the mix turns a mono sound into stereo at -3 dB a side (aformat); Premiere plays a mono clip on both sides at full level
            mono = -3.01 if (probe(f)["a"] or {}).get("ch") == 1 else 0.0
            base = round(_db(float(c.get("vol", 0.3)) * S._gain(f)) + Gs + mono, 2)
            if env is not None:                      # the mix's own dip under the voice, keyframe for keyframe
                lv, keys = _env_keys(st, t1, base, env, ctx.fps)
            else:
                lv, keys = _level_keys(st, t1, base, dd, spans, ctx.fps)
            if fade:
                at = fade[0]
                keys = [k for k in keys if k[0] < at] + [(at, _level_at(lv, keys, at)), (fade[1], "off")]
            out.append(aclip(f, st, t1, skip, lv, os.path.basename(f), keys=keys, why=c.get("why"), enabled=on, grp="cues"))
        if out and env is not None:
            ctx.notes.append("the sound effects dip under the voice exactly as in the mix (its ducking, written as volume keyframes)")
        elif out and dd >= 0.5:
            ctx.notes.append(f"the sound effects dip about {dd:g} dB while the voice speaks (the mix's ducking, written as volume keyframes)")
        cues_lanes = out
        if not on:
            ctx.notes.append("the sound pass's music bed and effects are on their tracks but switched off (A1 already holds them)")
        if not on:
            ctx.missing_sfx = []
        if ctx.missing_sfx:
            n = len([c for c in allc if not S.sfx_path(c.get("file", ""))])
            ctx.plain.append(f"{n} sound effect{'s' if n != 1 else ''} of your video {'are' if n != 1 else 'is'} not on this computer any more: "
                             "you hear {} only in the 'Finished sound' track.".format("them" if n != 1 else "it"))
            ctx.notes.append(f"{n} sound effect{'s' if n != 1 else ''} of the finished mix {'are' if n != 1 else 'is'} not on this computer any more "
                             f"(removed from the sound library, or the project came from another computer), so {'they are' if n != 1 else 'it is'} "
                             "missing from the effects tracks - you only hear them in the 'Finished sound' track (the last audio track: switch it on "
                             "and mute the others to compare). Missing: " + ", ".join(ctx.missing_sfx[:12]) + (" ..." if len(ctx.missing_sfx) > 12 else ""))
    eng_sfx = [c for k, c in layers if k == "sfx"]
    for c in eng_sfx:
        c["name"] = os.path.basename(c["src"])
    lanes.append(("Music", music, True))
    for n, lane in enumerate(_pack(eng_sfx + cues_lanes), 1):
        lanes.append((f"SFX {n}", lane, True))
    clipsnd = [c for k, c in layers if k == "clip"]
    if clipsnd:
        lanes.append(("Clip sound", clipsnd, True))
    if not ref_used and final_info and final_info.get("a"):
        lanes.append(("Finished sound (reference, switched off)", [aclip(ctx.final, 0.0, ctx.dur, 0.0, 0.0, "finished sound (reference)", enabled=False)], False))
    pool.shutdown(wait=False)
    ctx.gain, ctx.sfx_gain, ctx.master = G, Gs, M
    ctx.sd = sd
    return lanes


def _level_at(base, keys, t):
    lv = base
    for kt, kv in keys:
        if kt <= t and isinstance(kv, (int, float)):
            lv = kv
    return lv


def _pack(clips):
    """effects onto as few tracks as possible, never two on one track at the same time"""
    lanes = []
    for c in sorted(clips, key=lambda c: (c["t0"], c["t1"])):
        for ln in lanes:
            if ln[-1]["t1"] <= c["t0"] + 1e-6:
                ln.append(c); break
        else:
            lanes.append([c])
    return lanes


# ------------------------------------------------------------------ markers, captions, credits
def markers(ctx):
    try:
        E, _, _ = ctx.S.items(ctx.job.sslug, ctx.final)
    except (SystemExit, Exception):               # noqa: BLE001
        return []
    out = []
    for t, k, w in E:
        if not _num(t) or not 0 <= t < ctx.dur:
            continue
        if k in ("text", "number", "fx", "action", "shake") or re.search(r"CHAPTER|b-roll|template|card|FREEZE", str(w)):
            nm = re.sub(r"\s+", " ", str(w)).strip()
            out.append({"t": float(t), "name": nm[:60], "comment": f"{k}: {nm}"[:400]})
    out.sort(key=lambda m: m["t"])
    return out[:MAX_MARKERS]


def _srt_time(t):
    ms = int(round(max(t, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def caption_plan(ctx):
    """the plan whose "caption_words" cuts captions.srt (captions(plan=)): a long-form video's own plan.json - its render's
    subtitles were cut by it (studio/hf_build.py caption_groups); None for every other engine (a short, a clip: their own captions)"""
    return _j(ctx.P("plan.json")) if getattr(ctx, "engine", None) == "long-form" else None


def captions(words, dur, max_words=4, max_len=2.6, plan=None):
    """captions.srt: the spoken words in lines of up to max_words (a new line after a pause, past max_len s or after . ! ? , ; :).
    plan = the video's plan.json (caption_plan): when its "caption_words" sets the video's subtitle line (a number of words, or
    "sentence" - 2026-12-01, bug mx4dhlyn) the lines are the render's own (hf_build.caption_groups), so an edit exported to Premiere
    Pro, CapCut or Fast export shows the lines the video shows; no key, 4 or a wrong one: the lines as before"""
    how = None
    if isinstance(plan, dict) and plan.get("caption_words") is not None:
        from studio import hf_build as HB
        how = HB.caption_words(plan, say=None)        # (its build said a wrong value already)
    if how is not None:
        groups = HB.caption_groups(words, how)
    else:
        groups, cur = [], []
        for w in words:
            if cur and (len(cur) >= max_words or w["s"] - cur[0]["s"] > max_len or w["s"] - cur[-1]["e"] > 0.6):
                groups.append(cur); cur = []
            cur.append(w)
            if re.search(r"[.!?,;:]$", w["w"]):
                groups.append(cur); cur = []
        if cur:
            groups.append(cur)
    rows = []
    for n, g in enumerate(groups, 1):
        a = g[0]["s"]; b = min(max(g[-1]["e"], a + 0.4), dur)
        if n < len(groups):
            b = min(b, groups[n][0]["s"])
        if b - a < 0.05:
            continue
        rows.append(f"{len(rows) + 1}\n{_srt_time(a)} --> {_srt_time(b)}\n{' '.join(x['w'] for x in g).strip()}\n")
    return "\n".join(rows)


def _cred_json(p, label):
    d = _j(p)
    rows = []
    if isinstance(d, dict):
        for k, r in d.items():
            if isinstance(r, str):
                rows.append(f"- {k}: {r}")
            elif isinstance(r, dict):
                bits = [r.get("credit"), r.get("title"), r.get("channel") or r.get("author"), r.get("url"), r.get("license")]
                bits = [str(b) for b in bits if b]
                if bits:
                    rows.append(f"- {r.get('file') or k}: " + " | ".join(dict.fromkeys(bits)))
    return [f"\n## {label}"] + rows if rows else []


def _cred_pool(p):
    """a GTA 6 Short's pool (studio.gta6 pool: a LIST, pool/gta6_pool.json) -> its credit lines: another creator's clip with its own
    "Gameplay: <channel> (YouTube)" credit and link, the official trailers' links"""
    d = _j(p)
    rows = []
    for r in d if isinstance(d, list) else []:
        if isinstance(r, dict) and r.get("file"):
            f = str(r["file"]).replace("\\", "/")
            bits = [str(b) for b in (r.get("credit"), r.get("source") or r.get("title"), r.get("channel"), r.get("url"), r.get("license")) if b]
            if bits:
                rows.append(f"- {f if f.startswith('pool/') else 'pool/' + os.path.basename(f)}: " + " | ".join(dict.fromkeys(bits)))
    return ["\n## GTA 6 clips (pool/gta6_pool.json)"] + rows if rows else []


def credits(ctx):
    job = ctx.job
    out = [f"Credits for: {job.title}", f"(exported from projects/{job.rel})", ""]
    for name in ("CREDITS.md", "CREDITS.txt", "credits.txt", "credits.md"):
        p = job.P(name)
        if os.path.isfile(p):
            out += [f"\n## {name}", open(p, encoding="utf-8", errors="replace").read().strip()]
    for rel, label in (("sources.json", "Footage (sources.json)"), ("credits.json", "Footage / pictures"), (os.path.join("pool", "films.json"), "Films"),
                       (os.path.join("broll", "credits.json"), "B-roll"), (os.path.join("cutaways", "credits.json"), "Cut-aways")):
        out += _cred_json(job.P(rel), label)
    out += _cred_pool(job.P("pool", "gta6_pool.json"))
    cl = _j(job.P("clips.json")) or {}
    if job.clip and (cl.get("podcast") or cl.get("episode")):
        out += ["\n## The episode", f"- {cl.get('podcast', '')} - {cl.get('episode', '')}".strip(" -")]
    sc = ctx.S.SD(job.sslug, "CREDITS.txt")
    if ctx.sd and os.path.isfile(sc):
        out += ["\n## Music and sounds (put these lines in your video description)", open(sc, encoding="utf-8", errors="replace").read().strip()]
    if len(out) == 3:
        out.append("No outside footage, music or sounds that need a credit were recorded for this video.")
    return "\n".join(out).strip() + "\n"


# ------------------------------------------------------------------ media: copy into the export (hard link when possible)
def _ascii(name):
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    stem, ext = os.path.splitext(n)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.") or "file"
    return stem[:70] + ext.lower()


def _link(src, dst):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


class Media:
    """the files a timeline uses, put into an export folder: hard links (a copy where the disk cannot link). big = the size above which a
    source is cut to the stretches the timeline uses (Premiere; ... = BIG as it is when the media are collected); None = never cut, every
    file whole (CapCut: its project keeps reading the kit, so hard links cost no disk)"""

    def __init__(self, folder, big=...):
        self.folder, self.big = folder, big
        self.map, self.used, self.names = {}, {}, set()

    def want(self, c):
        src = os.path.abspath(c["src"])
        a = c["a"]; b = a + (c["t1"] - c["t0"]) * c.get("speed", 1.0)
        self.used.setdefault(src, []).append((a, b))

    def _name(self, sub, src, prefix=""):
        base = _ascii(prefix + os.path.basename(src))
        stem, ext = os.path.splitext(base)
        n, k = base, 2
        while (sub + "/" + n).lower() in self.names:
            n = f"{stem}-{k}{ext}"; k += 1
        self.names.add((sub + "/" + n).lower())
        return sub + "/" + n

    def collect(self, sub_of, progress=None):
        """every used file -> media/ audio/ audio/sfx/; a huge file -> only the stretches used (+ 2 s handles), re-encoded once"""
        items = sorted(self.used.items())
        for i, (src, rs) in enumerate(items):
            sub = sub_of(src)
            info = probe(src) or {"dur": 0}
            size = os.path.getsize(src)
            big = BIG if self.big is ... else self.big        # BIG read at run time (the selftest lowers it)
            if big is not None and size > big and info.get("v") and info["dur"] > 0:
                groups = []
                for a, b in sorted(rs):
                    a, b = max(0.0, a - HANDLE), min(info["dur"], b + HANDLE)
                    if groups and a <= groups[-1][1] + 10:
                        groups[-1][1] = max(groups[-1][1], b)
                    else:
                        groups.append([a, b])
                if sum(b - a for a, b in groups) < 0.6 * info["dur"]:
                    parts = []
                    sfps = (info.get("v") or {}).get("fps") or 30.0
                    gop = max(1, int(round(sfps / 2)))
                    for a, b in groups:
                        rel = self._name(sub, src, f"{int(a)}s-")
                        dst = os.path.join(self.folder, *rel.split("/"))
                        # a keyframe where each clip starts and every 0.5 s: an editor shows a clip's first frame at once (edit_copy)
                        ks = _kf_args([n for n in {int(round((x - a) * sfps)) for x, _ in rs if a < x < b} if n > 0])
                        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}", "-map", "0:v:0", "-map", "0:a?",
                                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                                            "-x264-params", f"keyint={gop}:min-keyint=1:scenecut=0:bframes=0:open-gop=0",
                                            *ks, "-c:a", "aac", "-b:a", "256k",
                                            "-movflags", "+faststart", dst], capture_output=True, text=True)
                        if r.returncode:
                            raise ExportError(f"could not cut {os.path.basename(src)}: {r.stderr[-300:]}")
                        parts.append((a, b, rel))
                    self.map[src] = parts
                    if progress:
                        progress(i, len(items))
                    continue
            if sub.startswith("audio") and info.get("v") and info.get("a"):    # a render used for its sound only: just the sound
                rel = self._name(sub, os.path.splitext(src)[0] + ".m4a", "sound-of-")
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-map", "0:a:0", "-c:a", "copy",
                                    os.path.join(self.folder, *rel.split("/"))], capture_output=True, text=True)
                if not r.returncode:
                    self.map[src] = [(0.0, 1e12, rel)]
                    if progress:
                        progress(i, len(items))
                    continue
            rel = self._name(sub, src)
            _link(src, os.path.join(self.folder, *rel.split("/")))
            self.map[src] = [(0.0, 1e12, rel)]
            if progress:
                progress(i, len(items))

    def place(self, c):
        """the clip pointed at its file inside the export (a cut file: its in point moved)"""
        src = os.path.abspath(c["src"])
        for a, b, rel in self.map[src]:
            if a - 1e-6 <= c["a"] and c["a"] + (c["t1"] - c["t0"]) * c.get("speed", 1.0) <= b + 1e-3:
                return dict(c, file=rel, a=c["a"] - a, orig=src)
        a, b, rel = min(self.map[src], key=lambda x: abs(x[0] - c["a"]))
        return dict(c, file=rel, a=max(0.0, c["a"] - a), orig=src)


# ------------------------------------------------------------------ the XML (Final Cut Pro 7 xmeml v4, the dialect Premiere writes itself)
def path_url(path, rel_to=None, mac=None):
    """<pathurl>: relative to timeline.xml (rel_to given: 'media/clip%201.mp4'), or a full URL Premiere accepts:
    Windows C:\\a b\\c.mp4 -> file://localhost/C:/a%20b/c.mp4 (never file:///C:/ - Premiere 2022 reads that as a network path);
    macOS /Users/me/a b.mp4 -> file://localhost/Users/me/a%20b.mp4"""
    if rel_to is not None:
        return quote(os.path.relpath(path, rel_to).replace("\\", "/"), safe="/")
    p = path.replace("\\", "/")
    m = re.match(r"^([A-Za-z]):(/.*)$", p)
    if m and mac is not True:
        return f"file://localhost/{m.group(1).upper()}:{quote(m.group(2), safe='/')}"
    if p.startswith("//"):
        host, _, rest = p[2:].partition("/")
        return f"file://{host}/{quote(rest, safe='/')}"
    return "file://localhost" + quote(p if p.startswith("/") else "/" + p, safe="/")


class XML:
    def __init__(self, ctx, folder, abs_urls=False):
        self.ctx, self.folder, self.abs = ctx, folder, abs_urls
        self.tb, self.fps = ctx.fps, float(ctx.fps)
        self.fid, self.nclip = {}, 0
        self.fmax = {}

    def f(self, t):
        return int(round(t * self.fps + 1e-6))

    def rate(self, ind, tb=None):
        return f"{ind}<rate>\n{ind}\t<timebase>{tb or self.tb}</timebase>\n{ind}\t<ntsc>FALSE</ntsc>\n{ind}</rate>\n"

    def info(self, rel):
        return probe(os.path.join(self.folder, *rel.split("/")))

    def media_frames(self, rel, still_len=None):
        i = self.info(rel)
        if i["still"]:
            return max(self.fmax.get(rel, 0), still_len or 0, 1)
        d = (i.get("v") or {}).get("dur") or i["dur"]
        return int(d * self.fps + 0.01) if i.get("v") else max(1, int(d * self.fps + 0.01))   # a click shorter than a frame keeps 1 frame

    @staticmethod
    def _rate(tb, ntsc, ind):
        return f"{ind}<rate>\n{ind}\t<timebase>{tb}</timebase>\n{ind}\t<ntsc>{'TRUE' if ntsc else 'FALSE'}</ntsc>\n{ind}</rate>\n"

    def file_el(self, rel, ind):
        if rel in self.fid:
            return f'{ind}<file id="{self.fid[rel]}"/>\n'
        fid = f"file-{len(self.fid) + 1}"; self.fid[rel] = fid
        i = self.info(rel)
        full = os.path.join(self.folder, *rel.split("/"))
        url = path_url(full) if self.abs else path_url(full, self.folder)
        v, a = i.get("v"), i.get("a")
        if v and not i["still"]:                     # a video file keeps its own frame rate (Premiere conforms it)
            vtb = int(round(v["fps"])) or self.tb
            ntsc = abs(v["fps"] - vtb * 1000 / 1001) < 0.01 and abs(v["fps"] - vtb) > 0.001
            fdur = int((v.get("dur") or i["dur"]) * (vtb * 1000 / 1001 if ntsc else vtb) + 0.01)
        else:                                        # audio / a still: counted in the sequence's rate
            vtb, ntsc, fdur = self.tb, False, self.media_frames(rel)
        s = (f'{ind}<file id="{fid}">\n{ind}\t<name>{escape(os.path.basename(rel))}</name>\n{ind}\t<pathurl>{escape(url)}</pathurl>\n'
             + self._rate(vtb, ntsc, ind + "\t") + f"{ind}\t<duration>{fdur}</duration>\n{ind}\t<media>\n")
        if v:
            s += (f"{ind}\t\t<video>\n{ind}\t\t\t<samplecharacteristics>\n" + self._rate(vtb, ntsc, ind + "\t\t\t\t")
                  + f"{ind}\t\t\t\t<width>{v['w']}</width>\n{ind}\t\t\t\t<height>{v['h']}</height>\n{ind}\t\t\t\t<anamorphic>FALSE</anamorphic>\n"
                  f"{ind}\t\t\t\t<pixelaspectratio>square</pixelaspectratio>\n{ind}\t\t\t\t<fielddominance>none</fielddominance>\n"
                  f"{ind}\t\t\t</samplecharacteristics>\n{ind}\t\t</video>\n")
        if a:
            s += (f"{ind}\t\t<audio>\n{ind}\t\t\t<samplecharacteristics>\n{ind}\t\t\t\t<depth>16</depth>\n{ind}\t\t\t\t<samplerate>{a['rate']}</samplerate>\n"
                  f"{ind}\t\t\t</samplecharacteristics>\n{ind}\t\t\t<channelcount>{min(a['ch'], 2)}</channelcount>\n{ind}\t\t</audio>\n")
        return s + f"{ind}\t</media>\n{ind}</file>\n"

    def next_id(self):
        self.nclip += 1
        return f"clipitem-{self.nclip}"

    def timing(self, c, ind):
        """(xml, start, end, in, out) in sequence frames; the out point never past the end of the media"""
        st, en = self.f(c["t0"]), self.f(c["t1"])
        sp = c.get("speed", 1.0)
        i = self.f(c["a"])
        o = i + int(round((en - st) * sp))
        mf = self.media_frames(c["file"], (en - st) if c.get("still") else None)
        if o > mf:                                   # rounding: give the last frame back rather than run past the media
            o = mf; en = st + int(round((o - i) / sp))
        return (self.rate(ind) + f"{ind}<duration>{mf}</duration>\n{ind}<start>{st}</start>\n{ind}<end>{en}</end>\n"
                f"{ind}<in>{i}</in>\n{ind}<out>{o}</out>\n"), st, en, i, o

    def span(self, c):
        """frames a clip really gets on the timeline (0 = it would start past the end of its media)"""
        st, en = self.f(c["t0"]), self.f(c["t1"])
        if c.get("still"):
            return en - st
        i, mf = self.f(c["a"]), self.media_frames(c["file"])
        return max(0, min(en - st, int((mf - i) / c.get("speed", 1.0))))

    @staticmethod
    def param(pid, name, vmin, vmax, value, ind, keys=None):
        s = (f'{ind}<parameter authoringApp="PremierePro">\n{ind}\t<parameterid>{pid}</parameterid>\n{ind}\t<name>{name}</name>\n'
             f"{ind}\t<valuemin>{vmin}</valuemin>\n{ind}\t<valuemax>{vmax}</valuemax>\n{ind}\t<value>{value}</value>\n")
        for when, val in keys or []:
            s += f"{ind}\t<keyframe>\n{ind}\t\t<when>{when}</when>\n{ind}\t\t<value>{val}</value>\n{ind}\t</keyframe>\n"
        return s + f"{ind}</parameter>\n"

    @staticmethod
    def effect(name, eid, cat, mtype, params, ind):
        return (f"{ind}<filter>\n{ind}\t<effect>\n{ind}\t\t<name>{name}</name>\n{ind}\t\t<effectid>{eid}</effectid>\n"
                f"{ind}\t\t<effectcategory>{cat}</effectcategory>\n{ind}\t\t<effecttype>{cat}</effecttype>\n"
                f"{ind}\t\t<mediatype>{mtype}</mediatype>\n{params}{ind}\t</effect>\n{ind}</filter>\n")

    def video_clip(self, c, ind):
        cid = self.next_id()
        tm, st, en, i, o = self.timing(c, ind + "\t")
        if en <= st:
            return ""
        s = (f'{ind}<clipitem id="{cid}">\n{ind}\t<name>{escape(c["name"])}</name>\n{ind}\t<enabled>{"TRUE" if c.get("enabled", True) else "FALSE"}</enabled>\n'
             + tm + f"{ind}\t<alphatype>{'straight' if c.get('alpha') else 'none'}</alphatype>\n"
             + (f"{ind}\t<compositemode>{c['blend']}</compositemode>\n" if c.get("blend") else "")      # Fast export: alpha graphics,
             + f"{ind}\t<pixelaspectratio>square</pixelaspectratio>\n{ind}\t<anamorphic>FALSE</anamorphic>\n")  # Screen light leaks
        s += self.file_el(c["file"], ind + "\t")
        e = ind + "\t"
        info = self.info(c["file"])
        scale = c.get("scale")
        if scale is None:
            scale = _fill_size(self.ctx, info)
        sk, ck = self._vkeys(c.get("skeys"), st, en, i), self._vkeys(c.get("ckeys"), st, en, i)
        center = c.get("center")
        if center and abs(center[0]) < 1e-5 and abs(center[1]) < 1e-5 and not ck:
            center = None
        if abs(scale - 100) > 0.001 or center or sk or ck:
            p = self.param("scale", "Scale", 0, 1000, scale, e + "\t\t", sk)
            if center or ck:
                hz, vt = center or (0.0, 0.0)
                p += (f'{e}\t\t<parameter authoringApp="PremierePro">\n{e}\t\t\t<parameterid>center</parameterid>\n{e}\t\t\t<name>Center</name>\n'
                      f"{e}\t\t\t<value>\n{e}\t\t\t\t<horiz>{hz}</horiz>\n{e}\t\t\t\t<vert>{vt}</vert>\n{e}\t\t\t</value>\n")
                for when, (h, v) in ck:
                    p += (f"{e}\t\t\t<keyframe>\n{e}\t\t\t\t<when>{when}</when>\n{e}\t\t\t\t<value>\n{e}\t\t\t\t\t<horiz>{h}</horiz>\n"
                          f"{e}\t\t\t\t\t<vert>{v}</vert>\n{e}\t\t\t\t</value>\n{e}\t\t\t</keyframe>\n")
                p += f"{e}\t\t</parameter>\n"
            s += self.effect("Basic Motion", "basic", "motion", "video", p, e)
        sp = c.get("speed", 1.0)
        if abs(sp - 1.0) > 1e-4:
            p = (self.param("speed", "speed", -100000, 100000, round(sp * 100, 4), e + "\t\t")
                 + f'{e}\t\t<parameter authoringApp="PremierePro">\n{e}\t\t\t<parameterid>reverse</parameterid>\n{e}\t\t\t<name>reverse</name>\n'
                 f"{e}\t\t\t<value>FALSE</value>\n{e}\t\t</parameter>\n"
                 f'{e}\t\t<parameter authoringApp="PremierePro">\n{e}\t\t\t<parameterid>frameblending</parameterid>\n{e}\t\t\t<name>frameblending</name>\n'
                 f"{e}\t\t\t<value>FALSE</value>\n{e}\t\t</parameter>\n")
            s += self.effect("Time Remap", "timeremap", "motion", "video", p, e)
        if c.get("crop"):                            # Crop (% of the source): a clip in a bars / window box, a V2 piece cut to its bar
            kk = [self._vkeys([(t, v[j]) for t, v in c.get("crkeys") or []], st, en, i) for j in range(4)]
            s += self.effect("Crop", "crop", "motion", "video", "".join(
                self.param(pid, pid, 0, 100, c["crop"][j], e + "		", kk[j]) for j, pid in enumerate(("left", "right", "top", "bottom"))), e)
        if c.get("okeys"):                           # Opacity (0-100 %) keyframes: a light leak / money rain fading in and out
            s += self.effect("Opacity", "opacity", "motion", "video",
                             self.param("opacity", "opacity", 0, 100, c["okeys"][0][1], e + "\t\t", self._vkeys(c["okeys"], st, en, i)), e)
        self.rows.append(("video", c, st, en, i, o))
        return s + f"{ind}</clipitem>\n"

    def _vkeys(self, keys, st, en, i):
        """[(sequence time, value)] -> [(when, value)]: Premiere counts clip keyframes from the start of the SOURCE (in + offset), the
        same as the audio levels; keyframes outside the clip are dropped, a key up to one frame outside lands on the clip's edge (frame
        rounding: _camera once rounded a clip start on a half frame - 136.15 s at 30 fps - half to even, one frame before its in
        point; one key was left and the clip lost its whole push-in / pan, a still picture in Premiere)"""
        out = []
        for t, v in keys or []:
            fr = i + self.f(t) - st
            if i - 1 <= fr <= i + (en - st) + 1:
                fr = min(max(fr, i), i + (en - st))
                if out and out[-1][0] == fr:
                    out[-1] = (fr, v)
                else:
                    out.append((fr, v))
        return out if len(out) >= 2 else []

    def audio_clip(self, c, cid, channel, ctype, links, ind):
        tm, st, en, i, o = self.timing(c, ind + "\t")
        s = (f'{ind}<clipitem id="{cid}" premiereChannelType="{ctype}">\n{ind}\t<name>{escape(c["name"])}</name>\n'
             f'{ind}\t<enabled>{"TRUE" if c.get("enabled", True) else "FALSE"}</enabled>\n' + tm)
        s += self.file_el(c["file"], ind + "\t")
        s += f"{ind}\t<sourcetrack>\n{ind}\t\t<mediatype>audio</mediatype>\n{ind}\t\t<trackindex>{channel}</trackindex>\n{ind}\t</sourcetrack>\n"
        base = c.get("db", 0.0)
        keys, last = [], None
        for t, v in c.get("keys") or []:            # Premiere counts keyframes from the start of the SOURCE file: in + offset
            fr = i + self.f(t) - st
            if fr < i or fr > o:
                continue
            lin = 0.0 if v == "off" else round(min(3.98109, 10 ** (float(v) / 20)), 6)
            if keys and keys[-1][0] == fr:
                keys[-1] = (fr, lin)
            else:
                keys.append((fr, lin))
        if keys and keys[0][0] > i:
            keys.insert(0, (i, round(min(3.98109, 10 ** (base / 20)), 6)))
        s += self.effect("Audio Levels", "audiolevels", "audiolevels", "audio",
                         self.param("level", "Level", 0, 3.98109, round(min(3.98109, 10 ** (base / 20)), 6), ind + "\t\t\t", keys), ind + "\t")
        for lk in links:
            s += (f"{ind}\t<link>\n{ind}\t\t<linkclipref>{lk['id']}</linkclipref>\n{ind}\t\t<mediatype>audio</mediatype>\n"
                  f"{ind}\t\t<trackindex>{lk['track']}</trackindex>\n{ind}\t\t<clipindex>{lk['clip']}</clipindex>\n"
                  f"{ind}\t\t<groupindex>1</groupindex>\n{ind}\t</link>\n")
        if channel == 1:
            self.rows.append(("audio", c, st, en, i, o))
        return s + f"{ind}</clipitem>\n"

    def marker(self, m, ind):
        return (f"{ind}<marker>\n{ind}\t<comment>{escape(m.get('comment', ''))}</comment>\n{ind}\t<name>{escape(m['name'])}</name>\n"
                f"{ind}\t<in>{self.f(m['t'])}</in>\n{ind}\t<out>-1</out>\n{ind}</marker>\n")

    def build(self, name, vtracks, alanes, marks):
        self.rows = []
        T = "\t"
        for tr in vtracks:
            tr["clips"] = [c for c in tr["clips"] if self.span(c) > 0]
        for ln in alanes:
            ln["clips"] = [c for c in ln["clips"] if self.span(c) > 0]
        for tr in vtracks:                           # a still is as long as its longest use
            for c in tr["clips"]:
                if c.get("still"):
                    self.fmax[c["file"]] = max(self.fmax.get(c["file"], 0), self.f(c["t1"]) - self.f(c["t0"]))
        # the whole frames the finished video fills: a 24 fps video (3D documentaries) can end half-way through a 30 fps sequence frame
        # (46.25 s = 1387.5) - rounded up, the sequence ran one frame past every clip (a black last frame)
        dur = min(self.f(self.ctx.dur), int(self.ctx.dur * self.fps + 0.01))
        s = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">\n'
        s += f'{T}<sequence id="sequence-1">\n{T}\t<uuid>{uuid.uuid4()}</uuid>\n{T}\t<duration>{dur}</duration>\n' + self.rate(T + "\t")
        s += f"{T}\t<name>{escape(name)}</name>\n{T}\t<media>\n{T}\t\t<video>\n{T}\t\t\t<format>\n{T}\t\t\t\t<samplecharacteristics>\n"
        s += (self.rate(T + "\t\t\t\t\t") + f"{T}\t\t\t\t\t<width>{self.ctx.w}</width>\n{T}\t\t\t\t\t<height>{self.ctx.h}</height>\n"
              f"{T}\t\t\t\t\t<anamorphic>FALSE</anamorphic>\n{T}\t\t\t\t\t<pixelaspectratio>square</pixelaspectratio>\n"
              f"{T}\t\t\t\t\t<fielddominance>none</fielddominance>\n{T}\t\t\t\t\t<colordepth>24</colordepth>\n"
              f"{T}\t\t\t\t</samplecharacteristics>\n{T}\t\t\t</format>\n")
        for tr in vtracks:
            s += f"{T}\t\t\t<track>\n" + "".join(self.video_clip(c, T + "\t\t\t\t") for c in tr["clips"])
            s += f"{T}\t\t\t\t<enabled>TRUE</enabled>\n{T}\t\t\t\t<locked>FALSE</locked>\n{T}\t\t\t</track>\n"
        s += (f"{T}\t\t</video>\n{T}\t\t<audio>\n{T}\t\t\t<numOutputChannels>2</numOutputChannels>\n{T}\t\t\t<format>\n{T}\t\t\t\t<samplecharacteristics>\n"
              f"{T}\t\t\t\t\t<depth>16</depth>\n{T}\t\t\t\t\t<samplerate>48000</samplerate>\n{T}\t\t\t\t</samplecharacteristics>\n{T}\t\t\t</format>\n")
        xml_tracks = []
        for lane in alanes:                          # a lane holding a stereo clip = 2 xml tracks (L / R), Premiere's own layout
            chans = [min(2, (self.info(c["file"]).get("a") or {"ch": 1})["ch"]) for c in lane["clips"]]
            ntr = 2 if any(ch >= 2 for ch in chans) else 1
            base_index = len(xml_tracks) + 1
            tracks = [[] for _ in range(ntr)]
            for c, ch in zip(lane["clips"], chans):
                if ntr == 2 and ch >= 2:
                    ids = [self.next_id(), self.next_id()]
                    links = [{"id": ids[k], "track": base_index + k, "clip": len(tracks[k]) + 1} for k in range(2)]
                    for k in range(2):
                        tracks[k].append(self.audio_clip(c, ids[k], k + 1, "stereo", links, T + "\t\t\t\t"))
                else:
                    tracks[0].append(self.audio_clip(c, self.next_id(), 1, "mono", [], T + "\t\t\t\t"))
            for k in range(ntr):
                xml_tracks.append((f' currentExplodedTrackIndex="{k}" totalExplodedTrackCount="{ntr}" premiereTrackType="Stereo"', tracks[k],
                                   k + 1 if ntr > 1 else 1))
        for attrs, clips, outch in xml_tracks:
            s += (f"{T}\t\t\t<track{attrs}>\n" + "".join(clips) + f"{T}\t\t\t\t<enabled>TRUE</enabled>\n{T}\t\t\t\t<locked>FALSE</locked>\n"
                  f"{T}\t\t\t\t<outputchannelindex>{outch}</outputchannelindex>\n{T}\t\t\t</track>\n")
        s += f"{T}\t\t</audio>\n{T}\t</media>\n"
        s += (f"{T}\t<timecode>\n" + self.rate(T + "\t\t") + f"{T}\t\t<string>00:00:00:00</string>\n{T}\t\t<frame>0</frame>\n"
              f"{T}\t\t<displayformat>NDF</displayformat>\n{T}\t</timecode>\n")
        s += "".join(self.marker(m, T + "\t") for m in marks)
        return s + f"{T}</sequence>\n</xmeml>\n"


# ------------------------------------------------------------------ READ_ME
def _has_captions(ctx):
    """True / False: the finished video shows captions; None = cannot tell"""
    job, eng = ctx.job, ctx.engine
    try:
        if eng in ("shorts", "facecam", "headcast"):
            pg = job.P("hf_short", "index.html")
            if os.path.isfile(pg):
                return bool(re.search(r'id="caps"|class="sw"', open(pg, encoding="utf-8", errors="replace").read()))   # sw: textcomm's speaker lines
            if eng == "shorts":
                from studio.shorts import merged_cfg
                return merged_cfg(_j(job.P("shorts.json")) or {}).get("caption") not in (None, False, "none")
            fc = _j(job.P("facecam.json")) or {}
            return fc.get("captions") not in (False, "none", "off")
        if eng == "podcast clip":
            return True
        if eng == "long-form":
            plan = _j(job.P("plan.json")) or {}
            return bool(plan.get("captions") or plan.get("word_captions"))
        if eng in ("3d", "stickman"):
            sc = _j(job.P("scene.json")) or {}
            return sc.get("captions") is not False and sc.get("caption_style") not in ("none", False)
        if eng == "doc3d":                           # a 3D documentary draws no word captions (its 2D layer is titles / dates / clippings)
            return False
    except Exception:                                # noqa: BLE001
        return None
    return None


def captions_advice(ctx, vtracks, editor="premiere"):
    """the CAPTIONS AND GRAPHICS lines of an export's READ_ME: what V1 / V2 hold and when captions.srt helps. editor "premiere" | "capcut":
    the same advice, only the steps to bring the captions in differ"""
    cc = editor == "capcut"
    v2 = bool(vtracks[1]["clips"])
    caps = _has_captions(ctx)
    srt = bool(ctx.words or getattr(ctx, "cap_words", None))
    if cc:
        none = ["Your video had no captions. captions.srt holds the spoken words if you want some: in CapCut, Text > Import captions",
                "(newer versions: Captions > Import captions) and pick captions.srt in this folder."]
    else:
        none = ["Your video had no captions. captions.srt holds the spoken words if you want some: File > Import > captions.srt, then",
                "drag it onto the timeline above the video tracks."]
    if ctx.v1_kind == "rendered" and caps is False:
        what = "titles, dates, clippings, maps" if ctx.engine == "doc3d" else "titles and graphics"
        cg = [f"V1 is cut from your finished video, so everything the video showed - {what} - is already in the picture",
              "(pixels, not editable text)."] + (none if srt else [])
    elif ctx.v1_kind == "rendered":
        cg = ["V1 is cut from your finished video, so everything the video showed - captions, titles, graphics - is already in the",
              "picture (pixels, not editable text). Do NOT add captions.srt on top: the captions would show twice."]
    else:
        cg = (["Some shots are cut from your finished video: their captions and graphics are already in the picture. The other shots",
               "are the clean clips."] if ctx.v1_kind == "mixed" else ["V1 is the clean footage: no captions and no graphics on it."])
        if not v2:
            cg += ["V2 is empty: this video shows no graphics on top of its footage."]
        elif cc:
            cg += ["V2 holds every moment your video shows a title, card, label, counter, sticker or transition - from its first frame to",
                   "its last, so every count-up and animation plays in full. They are pictures cut from the finished video (with its",
                   "captions in them), not editable text: hide or delete a V2 piece to see the clean clip under it, then add your own",
                   "title with CapCut's Text."]
        else:
            cg += ["V2 holds every moment your video shows a title, card, label, counter, sticker or transition - from its first frame to",
                   "its last, so every count-up and animation plays in full. They are pictures cut from the finished video (with its",
                   "captions in them), not editable text: switch a V2 piece off to see the clean clip under it, then add your own title",
                   "in Premiere."]
        if not srt:
            cg += ["There is no captions file: this video has no transcript."]
        elif getattr(ctx, "caps_v2", False) and cc:
            cg += ["Your video's captions sit in its bars: the graphics pieces cut to the bars show them (pictures, not editable text).",
                   "To restyle them, delete those pieces and bring the words back as captions: Text > Import captions (newer versions:",
                   "Captions > Import captions) and pick captions.srt in this folder."]
        elif getattr(ctx, "caps_v2", False):
            cg += ["Your video's captions sit in its bars: the graphics pieces cut to the bars show them (pictures, not editable text).",
                   "To restyle them, switch those pieces off and bring the words back as captions: File > Import > captions.srt, then",
                   "drag it onto the timeline above the video tracks."]
        elif caps is True and cc:
            cg += ["Your video's captions are NOT on the timeline. To bring them back: in CapCut, Text > Import captions (newer versions:",
                   "Captions > Import captions) and pick captions.srt in this folder (CapCut lets you restyle them)."]
            if v2 or ctx.v1_kind == "mixed":
                cg += ["Over the V2 pieces and the shots cut from the finished video they would show twice."]
        elif caps is True:
            cg += ["Your video's captions are NOT on the timeline. To bring them back: File > Import > captions.srt, then drag it onto the",
                   "timeline above the video tracks (Premiere lets you restyle them)" + (" - over the V2 pieces and the shots cut from the finished"
                                                                                       " video they would show twice." if v2 or ctx.v1_kind == "mixed" else ".")]
        elif caps is False:
            cg += none
        elif cc:
            cg += ["captions.srt holds the spoken words as captions: in CapCut, Text > Import captions (newer versions: Captions >",
                   "Import captions) - only if your video's captions are not already in the picture."]
        else:
            cg += ["captions.srt holds the spoken words as captions: File > Import > captions.srt, then drag it above the video tracks",
                   "(only if your video's captions are not already in the picture)."]
    return cg


def readme(ctx, vtracks, alanes, name):
    a_rows, n = [], 1
    for ln in alanes:
        off = ln["clips"] and all(not c.get("enabled", True) for c in ln["clips"]) and "switched off" not in ln["name"]
        a_rows.append(f"  A{n}  {ln['name']}" + ("  (empty)" if not ln["clips"] else " (switched off)" if off else "")); n += 1
    whole = bool(alanes) and alanes[0]["name"] == "Finished sound"
    compare = ("V3 is the finished video, switched off: turn it on to compare." if whole else
               "V3 is the finished video and the last audio track the finished sound, both switched off: turn them on to compare.")
    v_rows = [f"  V{k}  {t['name']}" + ("  (empty)" if not t["clips"] else "") for k, t in enumerate(vtracks, 1)]
    cg = captions_advice(ctx, vtracks)
    vol = ("Every volume is set to the level it has in your finished video (measured on it)" if ctx.master is not None or ctx.gain else
           "Every volume is set to the level of the mix")
    return f"""{ctx.job.title} - Premiere Pro project
{'=' * 60}

OPEN IT IN PREMIERE PRO
  Made for Premiere Pro on Windows and Mac. Tested with Premiere Pro 2022 on Windows (other versions and Mac: not tested yet).
  1. Unzip this folder anywhere you like (keep timeline.xml next to the media and audio folders).
  2. Open Premiere Pro, start a new project (or open yours).
  3. File > Import... and pick timeline.xml.  A sequence called "{name}" appears in your project: double-click it.
  4. If Premiere shows a "Link Media" window: click Locate, open the media folder of this export and pick the file it asks for.
     Premiere then finds every other file by itself ("Relink others automatically" stays ticked).

WHAT IS ON EACH TRACK
{chr(10).join(v_rows)}
{chr(10).join(a_rows)}
  Markers on the timeline: every text, number, graphic and chapter moment (hover a marker to read it).

CAPTIONS AND GRAPHICS
{chr(10).join('  ' + x for x in cg)}

GOOD TO KNOW
  - {compare}
  - {vol}. For YouTube, export with Effects > Loudness Normalization on (ITU BS.1770, -14 LUFS).
{''.join(f'  - {x}{chr(10)}' for x in ctx.notes)}
OTHER EDITORS
  DaVinci Resolve: not tested yet - it may open timeline.xml (File > Import > Timeline) but ask you to relink every file.
  Final Cut Pro cannot read this file.
  CapCut: My videos -> Open in CapCut (makes a real CapCut project on this computer).

LICENCES
  The footage, music and sounds in this folder are for YOUR videos only: do not share or sell them as files.
  CREDITS.txt lists what needs a credit in your video description.
"""


# ------------------------------------------------------------------ the export
def _folder(job, out=None):
    return os.path.abspath(out) if out else job.P("out", "premiere", f"{job.name}_premiere")


def status_of(target, out=None):
    """the export of this video when it exists and still matches the video (None = build it)"""
    try:
        job = Job(target)
    except ExportError:
        return None
    m = _j(os.path.join(_folder(job, out), "manifest.json"))
    if not m or m.get("v") != VERSION:
        return None
    st = os.stat(job.video)
    if m.get("video") != job.rel or abs(m.get("video_mtime", 0) - st.st_mtime) > 1 or m.get("video_size") != st.st_size:
        return None
    if not os.path.exists(os.path.join(_folder(job, out), "timeline.xml")):
        return None
    return m


class _Lock:
    """one build of an export folder at a time, across processes (the page and the console): <folder>.lock, kept fresh by a heartbeat;
    a second build waits for the first (then finds the export up to date) instead of overwriting it half-way"""

    def __init__(self, folder, prog, wait=1200, what="Premiere project"):
        self.path, self.prog, self.wait, self.stop = folder + ".lock", prog, wait, threading.Event()
        self.what = what

    def __enter__(self):
        t0 = time.time()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        while True:
            try:
                fd = excl_open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {time.time():.0f}".encode()); os.close(fd)
                break
            except FileExistsError:                                         # (also Windows' delete-pending lock file: held)
                try:
                    if time.time() - os.path.getmtime(self.path) > 90 and drop_stale(self.path):
                        continue                                            # its builder stopped (crash, PC off): no heartbeat any
                except FileNotFoundError:                                   # more - removed (a refused remove - Windows delete
                    continue                                                # pending - waits below); released in between: again
                except OSError:                                            # (there, its age unreadable: waited for like a held lock)
                    pass
                if time.time() - t0 > self.wait:
                    raise ExportError(f"this video's {self.what} is already being prepared (in another window or the console) - "
                                      "wait for it to finish, then click again") from None
                self.prog(2, "waiting for the other build of this video to finish")
                time.sleep(1.0)

        def beat():
            while not self.stop.wait(15):
                try:
                    os.utime(self.path)
                except OSError:
                    return
        threading.Thread(target=beat, daemon=True, name="premiere-lock").start()
        return self

    def __exit__(self, *a):
        self.stop.set()
        try:
            os.remove(self.path)
        except OSError:
            pass


def _sweep(folder, job):
    """leftovers next to this export: an interrupted build's temp folders (> 1 h old) and older exports of the SAME video (a name
    from an earlier version of the tool)"""
    parent = os.path.dirname(folder)
    if not os.path.isdir(parent):
        return
    for e in os.listdir(parent):
        p = os.path.join(parent, e)
        try:
            if (".building-" in e or ".old-" in e) and time.time() - os.path.getmtime(p) > 3600:
                shutil.rmtree(p, ignore_errors=True)
            elif os.path.isdir(p) and p != folder and e.endswith("_premiere") and (_j(os.path.join(p, "manifest.json")) or {}).get("video") == job.rel:
                shutil.rmtree(p, ignore_errors=True)
                if os.path.exists(p + ".zip"):
                    os.remove(p + ".zip")
        except OSError:
            pass


def _creator_guard(slug, video=None):
    """another creator's GTA gameplay only in a video that allows it (studio.gtacue.guard: an opt-out after place wins), and never
    from a render made while the video still held clips the member then took out (studio.gtacue.stale_render: render again first)
    -> ExportError"""
    from studio import gtacue as GC
    why = None
    try:
        why = GC.creator_problem(slug) or (GC.stale_render(slug, video) if video else None)
    except Exception:                                   # noqa: BLE001 - never a stop for any other reason
        why = None
    if why:
        raise ExportError(why)


def export(target, out=None, zip_=False, abs_urls=False, force=False, progress=None, quiet=False):
    """build the export folder (+ zip). progress(pct, words) is called along the way. Returns the manifest."""
    say = (lambda *a: None) if quiet else (lambda *a: print("[premiere]", *a, flush=True))
    prog = progress or (lambda p, w: None)
    job = Job(target)
    _creator_guard(job.slug, job.video)
    folder = _folder(job, out)
    if not force and not abs_urls:
        m = status_of(target, out)
        if m:
            say(f"up to date: {folder}")
            if zip_ and not os.path.exists(folder + ".zip"):
                make_zip(folder, folder + ".zip")
            return m
    with _Lock(folder, prog):
        if not force and not abs_urls:                # the other build may just have made it
            m = status_of(target, out)
            if m:
                say(f"up to date: {folder}")
                if zip_ and not os.path.exists(folder + ".zip"):
                    make_zip(folder, folder + ".zip")
                return m
        man = _export(job, folder, zip_, abs_urls, prog, say)
    if not out:
        _sweep(folder, job)
    return man


def _export(job, folder, zip_, abs_urls, prog, say):
    t_start = time.time()
    ctx, vtracks, alanes, marks = build_model(job, prog, say)
    # ---- media
    prog(40, "copying the media")
    tmp = f"{folder}.building-{uuid.uuid4().hex[:8]}"     # every build its own temp folder
    try:
        return _write(job, ctx, folder, tmp, vtracks, alanes, marks, zip_, abs_urls, prog, say, t_start)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def build_model(job, prog, say):
    """the edit of one finished video, editor-neutral (seconds): (ctx, vtracks [V1 footage, V2 graphics, V3 finished video], alanes
    [{name, clips}], markers). Premiere writes it as timeline.xml; studio/capcut.py as a CapCut project."""
    prog(3, "reading the project")
    ctx = Ctx(job)
    ctx.engine = job.engine()
    if ctx.engine == "long-form":
        lf_timemap(ctx)                              # a video rendered in parts runs late: where each moment really is in it
    say(f"{job.rel}: {ctx.engine}, {ctx.w}x{ctx.h} {ctx.fps} fps, {ctx.dur:.1f} s, {len(ctx.cuts)} cuts")
    prog(10, "finding every shot")
    v1, v2r = PICTURE[ctx.engine](ctx)
    v1 = _camera(_fill(v1, ctx), ctx)
    rend = [(c["t0"], c["t1"]) for c in v1 if c.get("rendered")]

    def covered(a, b):                               # V1 already IS the finished video there: a V2 copy on top would add nothing
        t = a
        for x, y in sorted(rend):
            if x <= t + 1e-3 and y > t:
                t = y
        return t >= b - 1e-3
    # every graphic window on the frame grid, never shorter (the renderer still draws an element on the frame its end falls on), and
    # windows a few frames apart merged (no 1-frame flash of the clean clip between two pieces of the finished video)
    win = [_snap_out(a, b, ctx.fps, ctx.dur) + (lab,) for a, b, lab, *_ in v2r if len(_) == 0 and b - max(0.0, a) > 0.02 and a < ctx.dur]
    full = _merge_ranges([w for w in win if w[1] > w[0]], gap=2.5 / ctx.fps)
    bars = [w for w in v2r if len(w) == 4 and w[1] - max(0.0, w[0]) > 0.02 and w[0] < ctx.dur]
    if bars:                                         # a short with its clip in a box: graphics in the bars cut to their bar (Crop)
        v2 = _bar_pieces(ctx, full, bars, covered)
    else:
        v2 = [ctx.slice(a, b, lab) for a, b, lab in full if not covered(a, b)]
    share = sum(y - x for x, y in rend) / max(ctx.dur, 1e-6)
    ctx.v1_kind = "rendered" if share > 0.95 else "clean" if share < 0.05 else "mixed"
    ctx.v1_share = round(share, 3)
    v3 = [vclip(ctx.final, 0.0, ctx.dur, 0.0, "finished video (reference)", enabled=False)]
    if ctx.chrome and ctx.v1_kind != "rendered":
        ctx.notes.append("not on the timeline (small labels that stay on screen - the finished video has them): "
                         + "; ".join(CHROME_WORDS.get(c, c) for c in dict.fromkeys(ctx.chrome)) + " - add your own in Premiere if you want them")
    if ctx.persist and ctx.v1_kind != "rendered":
        ctx.notes.append("on the timeline only while they move (they stay on screen - the finished video has them the whole time; on V2 for "
                         "their whole time they would hide V1 everywhere): " + _persist_words(ctx.persist)
                         + " - V2 plays their entrance and every change, add your own in Premiere for the rest if you want them")
    vtracks = [{"name": {"rendered": "Footage: the finished video, cut at every shot (its captions and graphics are in the picture)",
                         "clean": "Footage: every shot as the clean clip (no captions or graphics on it)",
                         "mixed": "Footage: every shot (the clean clip where the project still has it, else cut from the finished video)"}[ctx.v1_kind],
                "clips": v1},
               {"name": "Graphics: every moment the video shows a title, card, label or transition (pictures from the finished video)", "clips": v2},
               {"name": "Finished video (switched off - for reference)", "clips": v3}]
    prog(25, "placing the voice, music and sounds")
    probe_all([c["src"] for t in vtracks for c in t["clips"]])
    lanes = sound(ctx)
    alanes = [{"name": n, "clips": cl} for n, cl, _ in lanes]
    marks = markers(ctx)
    if ctx.tmap:                                     # every piece of the finished video from where its moment really is (lf_timemap)
        fin = {os.path.abspath(p) for p in (ctx.final, job.pre) if p}
        for t in vtracks:
            t["clips"] = _retime(ctx, t["clips"], fin)
        for ln in alanes:
            ln["clips"] = _retime(ctx, ln["clips"], fin)
    edit_copy(ctx, vtracks, prog, say)
    return ctx, vtracks, alanes, marks


def _bar_pieces(ctx, full, bars, covered):
    """V2 of a short whose clip sits in a box (_bar_windows): frame by frame, a full-frame piece where a graphic may reach the box
    (or both bars show something at once - one piece shows one rectangle), else a piece cut to the one bar that shows a graphic
    (Crop: top / bottom % of the frame); gaps of 1-2 frames between pieces are closed (no flash of V1), pieces never overlap"""
    fps, FULL = ctx.fps, -1
    n = int(math.ceil(ctx.dur * fps - 1e-6))
    strips = sorted({w[3] for w in bars})
    kind, labs = [0] * n, [set() for _ in range(n)]
    for a, b, lab in full:
        for f in range(max(0, int(round(a * fps))), min(n, int(round(b * fps)))):
            kind[f] = FULL; labs[f].add(lab)
    for a, b, lab, s in bars:
        a, b = _snap_out(a, b, fps, ctx.dur)
        for f in range(max(0, int(round(a * fps))), min(n, int(round(b * fps)))):
            labs[f].add(lab)
            if kind[f] != FULL:
                kind[f] |= 1 << strips.index(s)
    kind = [FULL if k == FULL or bin(k).count("1") > 1 else k for k in kind]
    runs = []
    for f, k in enumerate(kind):
        if runs and runs[-1][2] == k:
            runs[-1][1] = f + 1
        else:
            runs.append([f, f + 1, k])
    for i in range(1, len(runs) - 1):                # a 1-2 frame hole (or a 1-2 frame bar piece) between two pieces: one of them
        r = runs[i]
        if r[1] - r[0] <= 2 and runs[i - 1][2] and runs[i + 1][2] and (r[2] == 0 or FULL in (runs[i - 1][2], runs[i + 1][2])):
            r[2] = runs[i - 1][2] if runs[i - 1][2] == runs[i + 1][2] else FULL
    out = []
    for f0, f1, k in runs:
        if out and out[-1][2] == k:
            out[-1][1] = f1
        else:
            out.append([f0, f1, k])
    v2 = []
    for f0, f1, k in out:
        a, b = f0 / fps, min(ctx.dur, f1 / fps)
        if not k or b - a <= 0.5 / fps or covered(a, b):
            continue
        lab = " + ".join(sorted(set().union(*labs[f0:f1])))[:120] or "graphic"
        c = ctx.slice(a, b, lab)
        if k != FULL:
            y0, y1 = strips[k.bit_length() - 1]
            c["crop"] = (0.0, 0.0, round(100.0 * y0 / ctx.h, 4), round(100.0 * (ctx.h - y1) / ctx.h, 4))
            c["name"] = f"{lab} ({'top' if y0 <= 0 else 'bottom'} bar)"[:140]
        v2.append(c)
    return v2


def _mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def _persist_words(items):
    """the READ_ME words for the devices that stay on screen: 'the "comment SPACE for the full story" label (0:00.6-0:33.6)'"""
    by = {}
    for lab, txt, a, b, _ in items:                # a long-form video: one entry per render part - one line per device
        by.setdefault((lab, txt), []).append((a, b))
    out = []
    for (lab, txt), ws in list(by.items())[:6]:
        a, b = min(x for x, _ in ws), max(y for _, y in ws)
        out.append((f'the "{txt}" label' if txt else f"a graphic without text ({lab})") + f" ({_mmss(a)}-{_mmss(b)})")
    return "; ".join(out) + ("; ..." if len(by) > 6 else "")


def _snap_out(a, b, fps, dur):
    """(a, b) on the frame grid, never shorter: from the frame a falls in to just after the frame b falls on"""
    return max(0.0, math.floor(a * fps + 1e-6) / fps), min(dur, (math.floor(b * fps + 1e-6) + 1) / fps)


def _retime(ctx, clips, fin):
    """clips cut from the finished video (or the render before the sound pass) at their own timeline time -> split at every render
    part and taken from where that moment really is in the video (lf_timemap)"""
    out = []
    for c in clips:
        if os.path.abspath(c["src"]) in fin and abs(c["a"] - c["t0"]) < 1e-6 and abs(c.get("speed", 1.0) - 1.0) < 1e-6:
            out += [dict(c, t0=x, t1=y, a=a) for x, y, a in ctx.fin_pieces(c["t0"], c["t1"]) if y - x > 1e-6]
        else:
            out.append(c)
    return out


# ------------------------------------------------------------------ the finished video, made to play in an editor
EDIT_V = 2                                         # bump when the edit copy's encode changes: cached copies are made again


def _keyframes(path):
    """(frame numbers of the video's keyframes, frame rate, frame count) - read from the packets, no decoding; None = unreadable"""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time,r_frame_rate:packet=pts_time,flags",
                        "-of", "json", path], capture_output=True, text=True, errors="replace")
    try:
        j = json.loads(r.stdout or "{}")
        st = j["streams"][0]
        num, den = (st.get("r_frame_rate") or "30/1").split("/")
        fps = float(num) / float(den)
        t0 = float(st.get("start_time") or 0)
        pk = [p for p in j.get("packets") or [] if p.get("pts_time") not in (None, "N/A")]
        kf = sorted({int(round((float(p["pts_time"]) - t0) * fps)) for p in pk if "K" in (p.get("flags") or "")})
        return kf, fps, len(pk)
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        return None


def _gop_ok(kf, starts, fps):
    """every piece starts on a keyframe and no keyframe is more than half a second from the next one"""
    s = set(kf)
    return bool(kf) and all(n in s for n in starts) and max(b - a for a, b in zip(kf, kf[1:] + [kf[-1]])) <= max(1, round(fps / 2))


def edit_copy(ctx, vtracks, prog=lambda p, w: None, say=lambda *a: None):
    """V2's graphics, the V1 shots cut from the finished video and V3 come from a copy of the finished video made for editing. Renders
    keep a keyframe only every ~8 s (x264's default: 250 frames), so for every piece an editor has to decode up to 249 hidden frames
    before its first picture - played in real time Premiere holds the previous picture meanwhile, and the count-ups and entrances at the
    start of each graphic look stuck. The copy: a keyframe on the first frame of every piece and every 0.5 s, no B-frames, same frames,
    same timing, the sound copied as it is. Cached next to the exports (projects/<slug>/out/premiere/.edit/, rebuilt when the video
    changes or a piece no longer starts on a keyframe); the clips are pointed at it."""
    final = os.path.abspath(ctx.final)
    use = [c for t in vtracks for c in t["clips"] if os.path.abspath(c["src"]) == final]
    if not any(c.get("enabled", True) for t in vtracks[:2] for c in t["clips"] if os.path.abspath(c["src"]) == final):
        return                                       # nothing on V1 / V2 plays it: V3 (switched off) stays the original
    info = probe(final) or {}
    v = info.get("v") or {}
    nfps = v.get("fps") or float(ctx.fps)
    starts = set()
    for c in use:
        f = int(round(c["a"] * ctx.fps + 1e-6))       # the timeline's in point (XML.f) -> the video's own frame there
        starts |= {int(math.floor(f / ctx.fps * nfps + 1e-6)), int(round(c["a"] * nfps + 1e-6))}
    starts = sorted(n for n in starts if n >= 0)
    k = _keyframes(final)
    if k and _gop_ok(k[0], starts, k[1]):
        return                                       # already made for editing
    st = os.stat(final)
    d = ctx.job.P("out", "premiere", ".edit")
    dst = os.path.join(d, os.path.splitext(os.path.basename(final))[0] + "_edit.mp4")      # <video>_edit.mp4 next to <video>.mp4
    key = {"v": EDIT_V, "video": ctx.job.rel, "mtime": round(st.st_mtime, 3), "size": st.st_size}
    old = _j(dst + ".json") or {}
    kc = _keyframes(dst) if os.path.isfile(dst) and {x: old.get(x) for x in key} == key else None
    if not (kc and _gop_ok(kc[0], starts, kc[1]) and k and kc[2] == k[2]):
        os.makedirs(d, exist_ok=True)
        free = shutil.disk_usage(d).free
        if free < 1.6 * st.st_size + 500 * 2**20:
            ctx.notes.append(f"there was not enough free disk space ({free / 2**30:.1f} GB) for the copy of the finished video that plays smoothly "
                             "while you edit: the graphics play from the original file - free some space (free up disk space) and download again")
            ctx.plain.append("Not enough free disk space for the smooth-playing copy of your video: graphics may look stuck while playing in your "
                             "editor. Free some disk space and download again.")
            return
        tmp = f"{dst}.{uuid.uuid4().hex[:8]}.part.mp4"
        try:
            _encode_edit(final, tmp, starts, nfps, k[2] if k else None, prog, say)
            kc = _keyframes(tmp)
            if not (kc and kc[2] == (k[2] if k else kc[2]) and set(starts) <= set(kc[0])):
                raise ExportError("the copy did not come out frame for frame")
            os.replace(tmp, dst)
            json.dump(dict(key, frames=kc[2], keyframes=len(kc[0])), open(dst + ".json", "w"))
            for p in glob.glob(os.path.join(d, "*.part.mp4")):     # an interrupted build's leftovers (> 1 h old)
                if time.time() - os.path.getmtime(p) > 3600:
                    os.remove(p)
        except (ExportError, OSError, subprocess.SubprocessError) as e:
            for p in (tmp,):
                try:
                    os.remove(p)
                except OSError:
                    pass
            ctx.notes.append(f"the copy of the finished video made for smooth playback could not be made ({str(e)[:120]}): the graphics "
                             "play from the original file - if one looks stuck while playing, render the timeline's preview in your editor")
            return
    for t in vtracks:
        for c in t["clips"]:
            if os.path.abspath(c["src"]) == final:
                c["src"] = dst
    ctx.edit_copy = dst
    ctx.notes.append("the graphics on V2 and the shots cut from the finished video use a copy of your finished video made for editing "
                     "(a keyframe at the start of every piece and every half second): Premiere plays every graphic and count-up smoothly "
                     "from its first frame (the original file keeps a keyframe only every ~8 s, so pieces cut from it could start late or stuck)")


def _kf_args(frames):
    """ffmpeg's -force_key_frames for these frame numbers: a balanced sum of eq(n,N) (a flat chain of more than ~100 terms is refused
    by ffmpeg's expression parser); [] when there are none or too many for one command line (then the 0.5 s keyframes alone)"""
    def bal(xs):
        if len(xs) == 1:
            return xs[0]
        m = len(xs) // 2
        return f"({bal(xs[:m])})+({bal(xs[m:])})"
    xs = [f"eq(n,{n})" for n in sorted(set(frames))]
    ex = bal(xs) if xs else ""
    return ["-force_key_frames", "expr:" + ex] if ex and len(ex) < 28000 else []


def _encode_edit(src, dst, starts, fps, frames, prog, say):
    """src -> dst with a keyframe on every frame in starts and every 0.5 s (NVENC when this PC has it, else libx264), the sound copied"""
    gop = max(1, int(round(fps / 2)))
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_primaries,color_transfer,color_space,color_range,bit_rate", "-of", "json", src], capture_output=True, text=True)
    try:
        cs = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    except ValueError:
        cs = {}
    try:                                             # never much bigger than the render itself (a short GOP costs bits)
        br = int(cs.get("bit_rate") or 0)
    except ValueError:
        br = 0
    cap = ["-maxrate", str(int(br * 2)), "-bufsize", str(int(br * 4))] if br > 200000 else []
    col = []
    for opt, k in (("-color_primaries", "color_primaries"), ("-color_trc", "color_transfer"), ("-colorspace", "color_space"),
                   ("-color_range", "color_range")):
        if cs.get(k) and cs[k] not in ("unknown", "reserved"):
            col += [opt, cs[k]]
    # by frame number: a render's video can start a little after 0 (0.021 s after a stream-copy join), so times would land a frame early
    fk = _kf_args([n for n in starts if n > 0])
    x264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-x264-params", f"keyint={gop}:min-keyint=1:scenecut=0:bframes=0:open-gop=0"]
    # NVIDIA only on purpose (AMD / Intel joined the clip cuts on 2026-11-11, not this copy): an exact IDR keyframe on every piece
    # start needs NVENC's own -forced-idr / -strict_gop - an AMD AMF / Intel Quick Sync PC makes it with libx264, as before
    nv = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "22", "-b:v", "0", "-g", str(gop), "-bf", "0", "-forced-idr", "1",
          "-no-scenecut", "1", "-strict_gop", "1"]
    try:                                             # NVIDIA: decoded and encoded on the card (much faster), else the CPU
        from studio import enc
        hw = enc.hwdec()
        encs = ([(nv, hw)] if hw else []) + [(nv, [])] if enc.nvenc() else []
        encs += [(x264, hw)] if hw and not enc.nvenc() else []
    except Exception:                                # noqa: BLE001
        encs = []
    encs.append((x264, []))
    say(f"making the editing copy of the finished video ({frames or '?'} frames, a keyframe on each of {len(starts)} piece starts)")
    tb = ["-enc_time_base:v", "demux"]               # FFmpeg 6.1+; an older FFmpeg refuses it -> the same encoder again without it
    k = 0
    while k < len(encs):
        venc, hw = encs[k]
        cmd = ["ffmpeg", "-v", "error", "-y", *hw, "-i", src, "-map", "0:v:0", "-map", "0:a?", "-c:a", "copy", "-fps_mode", "passthrough",
               *tb, *venc, *cap, "-pix_fmt", "yuv420p", *col, *fk, "-movflags", "+faststart", "-progress", "pipe:1",
               "-nostats", dst]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
        err = []
        th = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
        th.start()
        last = 0.0
        for line in p.stdout:
            if line.startswith("frame=") and frames:
                n = int(line[6:].strip() or 0)
                if time.time() - last > 1.0:
                    last = time.time()
                    prog(30 + int(9 * min(1.0, n / frames)), f"making the finished video smooth to edit ({min(100, int(100 * n / frames))} %)")
        p.wait(); th.join(5)
        if p.returncode == 0:
            return
        msg = "".join(err)
        if tb and "enc_time_base" in msg:            # an FFmpeg before 6.1: keep the encoder, drop the option (the frame check stays)
            say("editing copy: this FFmpeg has no -enc_time_base - trying again without it")
            tb = []
            continue
        say(f"editing copy: {venc[1]}{' (GPU decoding)' if hw else ''} failed ({msg[-200:].strip()})"
            + (" - trying again" if k + 1 < len(encs) else ""))
        k += 1
    raise ExportError("ffmpeg could not re-encode the finished video")


def loud_copies(tmp, alanes, M, limit=11.9):
    """the editor's clip volume stops at +12 dB (Premiere; CapCut: the same bound, its real maximum is not checked): a louder cue gets a
    pre-gained copy at +6 dB and its keyframes move with it. The copy is always a .wav (24-bit PCM): an .mp3 / .m4a name cannot hold PCM
    (a member's own quiet voice-over, a clip's sound as .m4a). Returns the copies' paths (inside tmp)."""
    loud = []
    for ln in alanes:
        for k, c in enumerate(ln["clips"]):
            if c["db"] > limit:
                src = os.path.join(tmp, *c["file"].split("/"))
                rel = M._name("audio/sfx" if "/sfx/" in c["file"] else "audio", os.path.splitext(src)[0] + ".wav", "loud-")
                g = round(c["db"] - 6.0, 2)
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"volume={g}dB", "-c:a", "pcm_s24le",
                                    os.path.join(tmp, *rel.split("/"))], capture_output=True, text=True, errors="replace")
                if r.returncode:
                    raise ExportError(f"could not make a louder copy of {os.path.basename(src)}: {(r.stderr or '').strip()[-300:]}")
                ln["clips"][k] = dict(c, file=rel, db=6.0, keys=[(t, (v - g) if isinstance(v, (int, float)) else v) for t, v in c.get("keys") or []])
                loud.append(rel)
    return loud


def _write(job, ctx, folder, tmp, vtracks, alanes, marks, zip_, abs_urls, prog, say, t_start):
    for sub in ("media", "audio", os.path.join("audio", "sfx")):
        os.makedirs(os.path.join(tmp, sub), exist_ok=True)
    M = Media(tmp)
    allc = [c for t in vtracks for c in t["clips"]] + [c for ln in alanes for c in ln["clips"]]
    for c in allc:
        M.want(c)
    sfx_dirs = tuple(os.path.abspath(os.path.join(ROOT, "library", d)) + os.sep for d in ("sfx", "sfx_web", "sfx_local"))
    vids = {os.path.abspath(c["src"]) for t in vtracks for c in t["clips"]}
    fx = {os.path.abspath(c["src"]) for ln in alanes if ln["name"].startswith("SFX") for c in ln["clips"]}

    def sub_of(src):
        if src in vids:
            return "media"
        return "audio/sfx" if src.startswith(sfx_dirs) or src in fx else "audio"
    M.collect(sub_of, lambda i, n: prog(40 + int(35 * (i + 1) / max(n, 1)), "copying the media"))
    for t in vtracks:
        t["clips"] = [M.place(c) for c in t["clips"]]
    for ln in alanes:
        ln["clips"] = [M.place(c) for c in ln["clips"]]
    loud = loud_copies(tmp, alanes, M)               # Premiere's clip volume stops at +12 dB: louder cues get a pre-gained copy
    probe_all([os.path.join(tmp, *c["file"].split("/")) for t in vtracks for c in t["clips"]] +
              [os.path.join(tmp, *c["file"].split("/")) for ln in alanes for c in ln["clips"]])
    prog(80, "writing the timeline")
    X = XML(ctx, tmp, abs_urls)
    seq_name = re.sub(r"\s+", " ", job.title).strip()[:80] or job.slug
    xml = X.build(seq_name, vtracks, alanes, marks)
    open(os.path.join(tmp, "timeline.xml"), "w", encoding="utf-8", newline="\n").write(xml)
    open(os.path.join(tmp, "READ_ME.txt"), "w", encoding="utf-8", newline="\r\n").write(readme(ctx, vtracks, alanes, seq_name))
    open(os.path.join(tmp, "CREDITS.txt"), "w", encoding="utf-8", newline="\r\n").write(credits(ctx))
    if ctx.words or getattr(ctx, "cap_words", None):
        open(os.path.join(tmp, "captions.srt"), "w", encoding="utf-8-sig", newline="\r\n").write(captions(ctx.words or ctx.cap_words, ctx.dur,
                                                                                                          plan=caption_plan(ctx)))
    st = os.stat(job.video)
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(tmp) for f in fs)
    man = {"v": VERSION, "video": job.rel, "video_mtime": st.st_mtime, "video_size": st.st_size, "engine": ctx.engine, "title": job.title,
           "sequence": seq_name, "size": [ctx.w, ctx.h], "fps": ctx.fps, "duration": round(ctx.dur, 3), "built": time.strftime("%Y-%m-%d %H:%M:%S"),
           "seconds": round(time.time() - t_start, 1), "bytes": size, "abs_urls": abs_urls, "gain_db": ctx.gain, "sfx_gain_db": ctx.sfx_gain,
           "master_db": ctx.master, "sound_pass": ctx.sd, "v1": ctx.v1_kind, "v1_rendered_share": ctx.v1_share, "plain": ctx.plain,
           "timeline_duration": round(ctx.dur, 3), "parts_timemap": [[round(s, 4), round(p, 4)] for s, p in ctx.tmap or []],
           "edit_copy": bool(ctx.edit_copy),
           "persist": [{"what": txt or lab, "t0": round(a, 3), "t1": round(b, 3), "on_v2": s} for lab, txt, a, b, s in ctx.persist],
           "missing_sfx": ctx.missing_sfx,
           "mix": [{"lane": ln["name"], "grp": c.get("grp") or ("ref" if "finished sound" in c["name"] else "other"), "file": c["file"],
                    "t0": round(c["t0"], 3), "on": c.get("enabled", True)} for ln in alanes for c in ln["clips"]],
           "tracks": {"video": [{"name": t["name"], "clips": len(t["clips"])} for t in vtracks],
                      "audio": [{"name": ln["name"], "clips": len(ln["clips"])} for ln in alanes]},
           "markers": len(marks), "notes": ctx.notes, "loud_copies": loud,
           "files": sorted({c["file"] for t in vtracks for c in t["clips"]} | {c["file"] for ln in alanes for c in ln["clips"]})}
    json.dump(man, open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    old = f"{folder}.old-{uuid.uuid4().hex[:8]}"
    try:
        if os.path.exists(folder):
            os.replace(folder, old)
        os.replace(tmp, folder)
    except PermissionError:                          # Windows: Premiere (or Explorer) still has the previous export open
        if os.path.exists(old) and not os.path.exists(folder):
            os.replace(old, folder)
        shutil.rmtree(tmp, ignore_errors=True)
        raise ExportError(f"the previous Premiere project of this video is still open in another program - close it in Premiere Pro "
                          f"(or close that folder), then try again: {folder}")
    shutil.rmtree(old, ignore_errors=True)
    if os.path.exists(folder + ".zip"):
        os.remove(folder + ".zip")
    if zip_:
        prog(90, "packing the zip")
        make_zip(folder, folder + ".zip")
    man["seconds"] = round(time.time() - t_start, 1)
    prog(100, "ready")
    say(f"{folder}  ({size / 2**20:.0f} MB, {man['seconds']} s)")
    for t in man["tracks"]["video"]:
        say(f"  video  {t['clips']:4d} clips  {t['name']}")
    for t in man["tracks"]["audio"]:
        say(f"  audio  {t['clips']:4d} clips  {t['name']}")
    for x in ctx.notes:
        say("  note:", x)
    return man


def zip_entries(folder):
    root = os.path.basename(folder)
    for dp, _, fs in os.walk(folder):
        for f in sorted(fs):
            p = os.path.join(dp, f)
            yield p, root + "/" + os.path.relpath(p, folder).replace("\\", "/")


def make_zip(folder, dst):
    need = sum(os.path.getsize(p) for p, _ in zip_entries(folder))
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(dst))).free
    if free < need + 300 * 2**20:
        raise ExportError(f"not enough free disk space for the zip ({need / 2**30:.1f} GB needed, {free / 2**30:.1f} GB free) - the folder "
                          f"itself is ready: {folder} (the page's download button sends the zip without writing it to disk)")
    tmp = dst + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for p, arc in zip_entries(folder):
            z.write(p, arc)
    os.replace(tmp, dst)
    return dst


class _Pipe:
    """a write-only, non-seekable sink: zipfile writes into it, the web server sends what it collected (no zip on disk)"""

    def __init__(self):
        self.buf, self.n, self.sent = [], 0, 0

    def write(self, b):
        self.buf.append(bytes(b)); self.n += len(b)
        return len(b)

    def flush(self):
        pass

    def tell(self):
        return self.n

    def take(self):
        out = b"".join(self.buf); self.buf = []; self.sent = self.n
        return out


def stream_zip(folder, chunk=4 * 2**20):
    """yields the zip of the export folder piece by piece (stored: the media are already compressed) - nothing written to disk.
    Each file is opened shared (app/fileserve.py, 2026-12-01): the folder's media are hard links of the project's shot files, and
    a download that waits on a slow connection must never block their rename / delete on Windows (a redo of the video)"""
    from app.fileserve import open_shared
    pipe = _Pipe()
    with zipfile.ZipFile(pipe, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for p, arc in zip_entries(folder):
            zi = zipfile.ZipInfo.from_file(p, arc)
            zi.compress_type = zipfile.ZIP_STORED
            with open_shared(p) as src, z.open(zi, "w") as dst:
                while True:
                    b = src.read(chunk)
                    if not b:
                        break
                    dst.write(b)
                    if pipe.n - pipe.sent >= chunk:
                        yield pipe.take()
            yield pipe.take()
    yield pipe.take()


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import argparse
    ap = argparse.ArgumentParser(description="Export a finished video as a Premiere Pro project (timeline.xml + media).")
    ap.add_argument("target", help="<slug>, <slug>:<clip id> or projects/<slug>/out/<video>.mp4")
    ap.add_argument("--out", help="export folder (default projects/<slug>/out/premiere/<name>_premiere)")
    ap.add_argument("--zip", action="store_true", help="also write <folder>.zip")
    ap.add_argument("--abs", action="store_true", help="full file:// paths instead of relative ones")
    ap.add_argument("--force", action="store_true", help="rebuild even when the export is up to date")
    a = ap.parse_args()
    try:
        export(a.target, a.out, a.zip, a.abs, a.force)
    except ExportError as e:
        sys.exit(f"[premiere] {e}")
