# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOOK DOC builder: mystery / history / science deep dives built around REAL clips (research/hookdoc/BREAKDOWN.md is the niche breakdown).

The voice-over is woven with real broadcast / podcast / interview clips that play with their OWN audio: one master audio track
(clip - narrator - clip ...), the clip videos are muted on top. Narration footage comes from whole films (studio.rushes pool),
cut on clean takes, graded cold teal, with a play-icon channel credit on every shot.

  python -m studio.hookdoc clips <slug> <ytid>:<name> ...   real clips WITH audio -> projects/<slug>/src/<name>.mp4 + transcript
  python -m studio.rushes download <slug> <ytid>:<name> ...  narration footage (whole films) -> pool/ ; then: rushes catalog <slug>
  python -m studio.hookdoc words <slug> <name> [from] [to]  a clip's transcript with times (pick each clip's exact sentence)
  (write projects/<slug>/edit.json, format below)
  python -m studio.hookdoc build <slug>                     -> projects/<slug>/hf
  python -m studio.hookdoc render <slug>                    split every 42 s, render, join, QC -> projects/<slug>/out/<slug>.mp4

edit.json:
{ "vo": "in/vo.mp3",                                       the narration (words.json of the slug = its transcript)
  "credits": {"cbs_letter": "CBS Mornings", "drone_a": "Aaron Baker"},     channel names (default: pool/films.json channel)
  "crop": {"natgeo": "crop=iw*0.88:ih*0.88:0:0,"},         optional ffmpeg crop per film (logos, letterbox)
  "exclude": ["drone_a@131"],                              optional: takes dropped from the edit (film@a second inside): a shot starting in one warns
  "edit": [["clip", "cbs_letter", 0.05, 7.45, true],        real clip: src name, from, to (clip time), captions on? (false when burned in)
           ["vo", 0.0, 14.4], ...],                         narration piece: from, to (voice-over time)
  "shots": [[0.0, "drone_a", 105.0],                        footage from VO time 0.0: film, film start (until the next shot)
            [12.0, "FRAME", ["fog_a@20", "walk@88"]],       2 or 4 panels on the deep-space stage
            [53.0, "CHAPTER", ["drone_c@372", "Inside America's most secure prison"]],   tan paper chapter card + polaroid clip
            [58.4, "TORN", ["arch_1933@17.0"]]],            torn-paper reveal
  "pills": [[16.3, 3.6, "2025"]],                          beige fact pill: VO time, duration, text (dates / numbers / places)
  "cover": [[0.0, 2.45, "drone_a", 105.0]],                 OUTPUT time: footage over a clip whose source starts on black / a bumper
  "grade": "..."}                                           optional CSS filter for narration footage
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, hashlib, json, os, re, shutil, subprocess, sys
from studio import enc as ENC  # noqa: E402  (NVENC when available)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADE = "grayscale(.8) sepia(.45) hue-rotate(165deg) saturate(1.1) contrast(1.12) brightness(.9)"   # cold teal, no purple greens
VF = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p"
PART = 42.0                                                                                         # ~40 s parts render reliably


def P(slug, *a):
    return os.path.join(ROOT, "projects", slug, *a)


# ------------------------------------------------------------------ sources
def clips(slug, specs):
    """real clips WITH their audio (480p is plenty under captions) + a WhisperX transcript each. yt-dlp rewrites its cookie file:
    each clip's download gets a temp copy of cookies.txt of its own, dropped once that clip's YoutubeDL is closed - never kept
    through the transcription that follows, and none at all on a download lane that has its own login (studio.cookiecopy -
    security report 1, M-04: the fixed rona_cookies_copy.txt every tool shared stayed in the temp folder)"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import time, yt_dlp
    from studio import cookiecopy, netproxy, ytlock
    src = P(slug, "src"); os.makedirs(src, exist_ok=True)
    reg_p = os.path.join(src, "clips.json")
    reg = json.load(open(reg_p, encoding="utf-8")) if os.path.exists(reg_p) else {}
    for spec in specs:
        vid, name = spec.split(":", 1) if ":" in spec else (spec, spec)
        out = os.path.join(src, name + ".mp4")
        if not os.path.exists(out):
            with ytlock.downloading(f'the clip download for "{slug}"'), \
                    netproxy.run_lane(f"clip download ({slug})"):     # a free download lane, only while this clip downloads (the
                # download mark: the Autopilot tracker reads no YouTube during it, nor right after it)
                if netproxy.check():             # the download proxy is down (said once, in plain words): skip, don't hang
                    continue
                o = {"quiet": True, "no_warnings": True, "noprogress": True, "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
                     "extractor_args": {"youtube": {"player_client": ["mweb", "tv_simply", "web_embedded", "web_safari"]}}, "retries": 10,
                     "fragment_retries": 20, "outtmpl": os.path.join(src, name + ".%(ext)s"), "merge_output_format": "mp4",
                     "format": "bv*[height<=720][ext=mp4]+ba[ext=m4a]/bv*[height<=720]+ba/b"}
                # this clip's own copy of cookies.txt (a lane with its own login: none - netproxy.apply hands yt-dlp that login)
                with cookiecopy.held(None if netproxy.lane_cookies() else os.path.join(ROOT, "cookies.txt"), "hookdoc") as ck:
                    if ck:
                        o["cookiefile"] = ck
                    netproxy.apply(o)            # the member's download proxy (optional)
                    try:                         # the download ONLY: what comes after it (register, title line) never makes a downloaded clip FAILED
                        with yt_dlp.YoutubeDL(o) as y:
                            i = y.extract_info("https://www.youtube.com/watch?v=" + vid)
                    except Exception as e:
                        print(name, "FAILED", netproxy.explain(e, 150), flush=True); continue
                reg[name] = {"id": vid, "title": i.get("title", ""), "channel": i.get("channel", ""), "url": "https://www.youtube.com/watch?v=" + vid}
                json.dump(reg, open(reg_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
                ce = getattr(sys.stdout, "encoding", None) or "utf-8"   # Claude's console on Windows is a cp1252 pipe: a title it cannot
                print(name, "-", (i.get("title") or "")[:70].encode(ce, "replace").decode(ce), flush=True)   # show prints with "?"
            time.sleep(8)
        if not os.path.exists(P(slug, "clipwords", name, "words.json")):
            wav = os.path.join(src, name + ".wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-ac", "1", "-ar", "16000", wav], check=True)
            cwd = os.getcwd(); os.chdir(ROOT)
            try:
                from studio.transcribe import transcribe
                transcribe(wav, f"{slug}/clipwords/{name}")
            finally:
                os.chdir(cwd); os.remove(wav)


def clip_words(slug, name):
    f = P(slug, "clipwords", name, "words.json")
    return json.load(open(f, encoding="utf-8"))["words"] if os.path.exists(f) else []


def words(slug, name, a=0.0, b=1e9):
    """print a clip's transcript as timed lines (choose the exact sentence for each clip)"""
    line, t0 = [], None
    for w in clip_words(slug, name):
        if not a <= w["s"] <= b:
            continue
        t0 = w["s"] if t0 is None else t0
        line.append(w["w"] if "w" in w else w.get("word", ""))
        if re.search(r"[.?!]$", line[-1]) or len(line) >= 16:
            print(f"{t0:7.2f}-{w['e']:7.2f}  {' '.join(line)}"); line, t0 = [], None
    if line:
        print(f"{t0:7.2f}        {' '.join(line)}")


# ------------------------------------------------------------------ project
class Project:
    def __init__(self, slug):
        self.slug = slug
        self.E = json.load(open(P(slug, "edit.json"), encoding="utf-8"))
        self.vo = P(slug, self.E.get("vo", "in/vo.mp3"))
        self.cl = P(slug, "clips"); os.makedirs(self.cl, exist_ok=True)
        seg_f = P(slug, "pool", "cat", "segments.json")
        self.seg = json.load(open(seg_f)) if os.path.exists(seg_f) else []
        reg = {}
        for f in (P(slug, "pool", "films.json"), P(slug, "src", "clips.json")):
            if os.path.exists(f):
                reg.update(json.load(open(f, encoding="utf-8")))
        self.credits = {k: v.get("channel", "") for k, v in reg.items()} | self.E.get("credits", {})
        self.crop = self.E.get("crop", {})
        self.edit = self.E["edit"]
        self.t0, t = [], 0.0
        for e in self.edit:
            self.t0.append(t); t += (e[3] - e[2]) if e[0] == "clip" else (e[2] - e[1])
        self.end = round(t, 3)
        shots = sorted(self.E.get("shots", []), key=lambda s: s[0])
        self.shots = shots
        self.vo_end = max([e[2] for e in self.edit if e[0] == "vo"] + [0])

    def out_t(self, v):
        """voice-over time -> output time (None if that part of the narration was cut). The range that PLAYS v first (a <= v < b):
        on the seam of two back-to-back ranges (["vo", 0, 11.8], clip, ["vo", 11.8, ...]) that is the later one - the first match
        with the 0.01 s tolerance put a pill (and the first shot) on such a seam at the clip's START; then the tolerance (a range's
        own end, a hair before its start)"""
        vo = [(e, o) for e, o in zip(self.edit, self.t0) if e[0] == "vo"]
        for e, o in vo:
            if e[1] <= v < e[2]:
                return o + v - e[1]
        for e, o in vo:
            if e[1] - 0.01 <= v <= e[2] + 0.01:
                return o + v - e[1]
        return None

    def _take_at(self, film, sec):
        """the ONE catalog take of `film` that holds `sec` (inside [a, e], or the nearest within 0.3 s of its edge), else None"""
        best = min(((max(x["a"] - sec, sec - x["e"], 0), x["a"], x) for x in self.seg if x["film"] == film), default=None, key=lambda z: z[:2])
        return best[2] if best and best[0] <= 0.3 else None

    def _ok_take(self, x):
        """a take the catalog sheets offered (no big face, not dark, real frame rate) and that edit.json "exclude" does not name"""
        if not hasattr(self, "_big"):
            try:
                from studio import commentary as CM
                self._big = 10 ** 6 if CM.for_slug(self.slug)[0] else 40   # same rule as rushes.catalog's sheets
            except Exception:
                self._big = 40
        if not hasattr(self, "_ex"):                             # "film@sec" -> the single take holding that second
            self._ex = []
            ex = self.E.get("exclude") or []
            if not isinstance(ex, (str, list)):
                print(f"[hookdoc] WARNING edit.json exclude {ex!r} ignored: write it as [\"film@second\", ...]", flush=True); ex = []
            ex = [ex] if isinstance(ex, str) else ex                 # a bare "film@sec" counts
            for z in ex:
                try:
                    f, s = str(z).rsplit("@", 1); tk = self._take_at(f, float(s))
                except ValueError:
                    print(f"[hookdoc] WARNING edit.json exclude {z!r} ignored: write it as \"film@second\"", flush=True); continue
                if tk is None:
                    print(f"[hookdoc] WARNING edit.json exclude {z!r} ignored: no catalogued take of {f} holds that second", flush=True)
                else:
                    self._ex.append(id(tk))
        return x.get("face", 0) < self._big and x.get("luma", 99) > 25 and x.get("dup", 0) < 0.3 and id(x) not in self._ex

    def chain(self, film, start, dur, what="", at=None):
        """the piece of `film` a shot plays: ONLY the catalog take holding `start` (studio.rushes catalog; a start in a gap snaps
        to a take within 0.3 s, else the raw range clipped at the next take). A shot NEVER borrows footage from another take:
        when its take is short the last frame holds and ONE WARNING names the shot + the fix. Excluded / unoffered take: WARNING too.
        `at` = the second the edit PICKED: a shot that starts later in its take (a cut in its narration) still stays in that take."""
        need, tag, warn, at = dur + 0.4, f"{what or film}: {film}@{start:.1f}", [], start if at is None else at
        takes = [x for x in self.seg if x["film"] == film]
        x = self._take_at(film, at) if takes else None
        if x is None:                                            # not catalogued / in a gap: raw, but never across the next cut
            nxt = min([y["a"] for y in takes if y["a"] > at] + [1e9]) - 0.3   # rushes: a take's "a" = its cut + 0.25 s
            s0 = max(min(start, nxt - 0.1), min(at, nxt - 0.1), 0); ln = max(min(need, nxt - s0), 0.04)
            where = "no clean take: raw footage" if takes else "not catalogued"
        else:
            a, e = x["a"], x["e"]; m = min(0.25, (e - a) / 4); lo, hi = a + m, e - m
            s0 = max(lo, min(start, hi - 0.1)); ln = max(min(hi - s0, need), 0.04)
            where = f"take {a:.2f}-{e:.2f}"
            if not self._ok_take(x):
                warn.append("that take is excluded / not offered by the catalog sheets (rendered anyway: the edit picked it)")
        fl = self._film_len(film)                                 # never past the film's end (ffmpeg would cut short / write an empty clip)
        if fl and s0 + ln > fl - 0.05:
            s0 = max(0.0, min(s0, fl - 0.15)); ln = max(min(ln, fl - 0.05 - s0), 0.04)
        if ln < dur - 0.05:
            warn.append(f"only {ln:.1f}s of footage for a {dur:.1f}s shot, the last frame holds {dur - ln:.1f}s "
                        f"- pick a longer take or shorten the shot")
        if warn:
            print(f"[hookdoc] WARNING {tag} ({where}): " + "; ".join(warn), flush=True)
        return [(s0, ln)]

    def _film_len(self, film):
        """the pool film's length in s (ffprobe once per film), 0 when unknown"""
        L = self.__dict__.setdefault("_fl", {})
        if film not in L:
            try:
                L[film] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                P(self.slug, "pool", film + ".mp4")], capture_output=True, text=True).stdout.strip() or 0)
            except Exception:
                L[film] = 0.0
        return L[film]

    def cut(self, film, start, dur, key, what="", at=None):
        pcs = self.chain(film, start, dur, what or key, at); src = P(self.slug, "pool", film + ".mp4"); crop = self.crop.get(film, "")
        hold = max(dur + 0.4 - sum(ln for _, ln in pcs), 0)          # the take is short: its last frame holds (never another take)
        # the file name carries WHAT is cut (film, pieces, crop): a changed shot / re-crop misses the cache instead of reusing old footage
        h = hashlib.md5(repr((film, [(round(s, 2), round(n, 2)) for s, n in pcs], crop, round(hold, 2), VF)).encode()).hexdigest()[:8]
        dst = os.path.join(self.cl, f"{key}_{h}.mp4")
        if os.path.exists(dst):
            return dst
        args, fc = [], ""
        for k, (s0, ln) in enumerate(pcs):
            args += ["-ss", f"{s0:.2f}", "-t", f"{ln:.2f}", "-i", src]
            fc += f"[{k}:v]{crop}{VF},setpts=PTS-STARTPTS[v{k}];"
        pad = f",tpad=stop_mode=clone:stop_duration={hold:.2f}" if hold > 0.05 else ""   # short take: hold, never black
        fc += "".join(f"[v{k}]" for k in range(len(pcs))) + f"concat=n={len(pcs)}:v=1:a=0{pad}[o]"
        ENC.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, "-map", "[o]", *ENC.v(), dst], check=True)
        return dst

    def master(self, dst):
        from studio import voicecheck                   # 2026-11-16 (bug mwj48xrg): the narration is cut into pieces by seeking - a WAV
        voicecheck.make_clean(self.vo, after="its pieces are cut by decoding instead (right whatever its header says)")   # whose
        dec = bool(voicecheck.problem(self.vo))         # header is not its sound is made clean first (its seeks land right); still not
        parts, fc = [], ""                              # clean (held open, no room on the disk - 2026-11-17 review): each piece is
        for i, e in enumerate(self.edit):               # decoded from the start and trimmed, never a seek its header steers
            trim = ""
            if e[0] == "clip":
                parts += ["-ss", f"{e[2]:.3f}", "-t", f"{e[3] - e[2]:.3f}", "-i", P(self.slug, "src", e[1] + ".mp4")]; d = e[3] - e[2]
            elif dec:
                parts += ["-i", self.vo]; d = e[2] - e[1]
                trim = f"atrim=start={e[1]:.3f}:end={e[2]:.3f},asetpts=PTS-STARTPTS,"
            else:
                parts += ["-ss", f"{e[1]:.3f}", "-t", f"{e[2] - e[1]:.3f}", "-i", self.vo]; d = e[2] - e[1]
            fc += (f"[{i}:a]{trim}loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.04,"
                   f"afade=t=out:st={max(d - 0.06, 0):.3f}:d=0.06[a{i}];")
        fc += "".join(f"[a{i}]" for i in range(len(self.edit))) + f"concat=n={len(self.edit)}:v=0:a=1[o]"
        from studio import ffmix as FM                         # one -i per piece (seeked, joined end to end): watched - a run that stops
        args = ["ffmpeg", "-v", "error", "-y", *parts, "-filter_complex", fc, "-map", "[o]", "-t", f"{self.end:.3f}",   # moving is run again
                "-c:a", "libmp3lame", "-b:a", "192k", dst]
        try:
            FM.watched(args, tag="[hookdoc]", n=len(self.edit))
        except FM.MixError as e:
            raise FM.failed(e, "master track join", "[hookdoc]")   # a CalledProcessError whose message says why


def _sfx(ctx, t, kind, vol=0.3):
    if os.environ.get("RONA_NO_AUTO_SFX"):               # sound-design agent mode: the designer places every sound (as hf_build / clipper)
        return
    fs = sorted(glob.glob(os.path.join(ROOT, "library", "sfx", f"{kind}-*.wav")))
    if not fs:
        return
    f = fs[int(t * 7) % len(fs)]
    os.makedirs(os.path.join(ctx.hf, "sfx"), exist_ok=True); shutil.copy(f, os.path.join(ctx.hf, "sfx", os.path.basename(f)))
    ctx.els.append(f'<audio id="{ctx.uid("sx")}" class="clip" data-start="{max(t, 0):.3f}" data-duration="1.2" data-track-index="{40 + ctx.n % 15}" '
                   f'src="sfx/{os.path.basename(f)}" data-volume="{vol}"></audio>')


def build(slug):
    from studio import motion as M
    from studio import motion_hookdoc as HD
    pj = Project(slug); E = pj.E; grade = E.get("grade", GRADE); CR = pj.credits
    hf = P(slug, "hf"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="hookdoc")
    covers = sorted(E.get("cover", []))
    # 1. the real clips (muted video; their audio is in the master track)
    for e, o in zip(pj.edit, pj.t0):
        if e[0] != "clip":
            continue
        _, s, a, b = e[:4]; cap = e[4] if len(e) > 4 else True
        ch = hashlib.md5((pj.crop.get(s, "") + VF).encode()).hexdigest()[:6]      # a re-crop misses the cache
        seg = os.path.join(pj.cl, f"clip_{s}_{a:.2f}_{b:.2f}_{ch}.mp4")
        if not os.path.exists(seg):
            ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", P(slug, "src", s + ".mp4"), "-t", f"{b - a + 0.5:.3f}", "-an",
                            "-vf", pj.crop.get(s, "") + VF, *ENC.v(), seg], check=True)
        ws = [dict(w, s=w["s"] - a, e=w["e"] - a) for w in clip_words(slug, s)]
        n_vid = len(ctx.els) + 1
        HD.hd_clip(ctx, o, b - a, seg, start=0.0, credit=CR.get(s, ""), words=ws, captions=cap, vol=0, push=1.03, y=780)
        for k, (ct, cd, film, st) in enumerate(covers):            # footage over a black / bumper start, under the clip's credit + captions
            if o - 0.01 <= ct < o + (b - a):
                src = pj.cut(film, st, cd, f"cover_{k}_{film}_{st:.0f}", f"cover {k} (out {ct:.1f}s)")
                eid = ctx.clip(f'<div class="hdfull">{HD._med(ctx, src, ct, cd, 13)}</div>', ct, cd, 13)
                ctx.els.insert(n_vid, ctx.els.pop())
                ctx.js.append(f'tl.set("#{eid}",{{filter:"{grade}"}},{ct:.3f});'
                              f'tl.fromTo("#{eid} .hdfull",{{scale:1}},{{scale:1.06,duration:{cd:.2f},ease:"none"}},{ct:.3f});')
        _sfx(ctx, o - 0.12, "whoosh", 0.16)
    # 2. narration footage: each shot runs until the next one, clipped to the kept voice-over ranges
    shots = pj.shots
    for e, o in zip(pj.edit, pj.t0):
        if e[0] != "vo":
            continue
        va, vb = e[1], e[2]
        for i, (vt, film, x) in enumerate(shots):
            ve = shots[i + 1][0] if i + 1 < len(shots) else max(pj.vo_end, vt + 0.5)
            s0, s1 = max(vt, va), min(ve, vb)
            if s1 - s0 < 0.4:
                continue
            o0, d = o + (s0 - va), s1 - s0                     # THIS range's own output start (out_t put the first shot after a
            #                                                    clip between back-to-back ranges at the clip's START: black after it)
            key = f"s{i:03d}_{s0:.0f}"; what = f"shot {i} (VO {vt:.1f}s)"   # cut() adds a hash of film / pieces / crop
            off = s0 - vt                                        # start later in the take when the kept range cuts into the shot
            if film == "FRAME":
                srcs = []
                for j, spec in enumerate(x):
                    f, st = spec.split("@"); srcs.append(pj.cut(f, float(st) + off, d, f"{key}_{j}", f"{what} panel {j + 1}", float(st)))
                HD.hd_frame(ctx, o0, d, srcs, credits=[CR.get(z.split("@")[0], "") for z in x], starts=[0.0] * len(srcs))
            elif film == "CHAPTER":
                f, st = x[0].split("@"); src = pj.cut(f, float(st) + off, d, key, what, float(st))
                HD.hd_paper(ctx, o0, d, src, x[1], credit=CR.get(f, "")); _sfx(ctx, o0, "whoosh", 0.25)
            elif film == "TORN":
                f, st = x[0].split("@"); src = pj.cut(f, float(st) + off, d, key, what, float(st))
                HD.hd_torn(ctx, o0, d, src, start=0.0, credit=CR.get(f, ""), label=x[1] if len(x) > 1 else None)
            else:
                if i + 1 < len(shots) and shots[i + 1][1] == "TORN" and s1 == ve:   # stay under the torn wipe (no black)
                    d += 0.6; key += "_t"
                src = pj.cut(film, x + off, d, key, what, x)
                b_ = ctx.bg(src, o0, d, move="none")
                ctx.js.append(f'tl.set("#{b_}",{{filter:"{grade}"}},{o0:.3f});'
                              f'tl.fromTo("#{b_}",{{scale:1}},{{scale:1.07,duration:{d:.2f},ease:"none"}},{o0:.3f});')
                HD.hd_credit(ctx, o0, d, CR.get(film, ""))
    # 3. fact pills on the narration
    for vt, d, txt in E.get("pills", []):
        ot = pj.out_t(vt)
        if ot is not None:
            HD.hd_pill(ctx, ot, d, txt); _sfx(ctx, ot, "pop", 0.18)
    os.makedirs(os.path.join(hf, "audio"), exist_ok=True)
    pj.master(os.path.join(hf, "audio", "master.mp3"))
    ctx.els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{pj.end:.3f}" data-track-index="50" src="audio/master.mp3" data-volume="1"></audio>')
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, pj.end))
    print(f"built {pj.end:.1f}s, {sum(1 for x in ctx.els if '<video' in x)} videos -> {hf}")
    return pj.end


def render(slug, parts=None):
    """split every ~42 s, render each part (or only `parts`, e.g. [1, 3]), join, QC"""
    # (2026-11-27, the renderer review) a repair of the renderer that runs is waited for first, as studio.render_parts' renders wait
    # - a Viet Documentary rendered at once and failed while the renderer was put back
    try:
        from studio import renderer as RR
        why = None if RR.status()["state"] in ("ok", "off") else RR.wait(say=lambda m: print("[hookdoc]", m, flush=True),
                                                                         why="hookdoc " + slug)
    except Exception:                                   # noqa: BLE001 - a check that cannot run never stops a render
        why = None
    if why:
        raise SystemExit("[hookdoc] render STOPPED: " + why)
    hf = P(slug, "hf"); out = P(slug, "out"); os.makedirs(out, exist_ok=True)
    html = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    end = float(re.search(r'id="root"[^>]*data-duration="([\d.]+)"', html).group(1))
    n = max(1, round(end / PART)); cuts = [round(end * k / n, 2) for k in range(1, n)]
    for d in glob.glob(hf + "_part*"):
        shutil.rmtree(d, ignore_errors=True)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "hf_split.py"), hf, *map(str, cuts)], check=True)
    npx = "npx.cmd" if os.name == "nt" else "npx"
    for k in range(1, n + 1):
        if parts and k not in parts:
            continue
        for c in glob.glob(os.path.join(os.environ.get("TEMP", "/tmp"), "hyperframes-extract-cache*")):
            shutil.rmtree(c, ignore_errors=True)
        from studio import ffmix as FM
        FM.hf_premix(f"{hf}_part{k}", tag="[hookdoc]")      # master track + sound effects -> one premixed track (studio/ffmix.py)
        dst = os.path.join(out, f"part{k}.mp4")
        from studio import vendor; vendor.localize(f"{hf}_part{k}")   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
        subprocess.run([npx, "--prefix", ROOT, "hyperframes", "render", "-o", dst, "-q", "standard", "--sdr"], cwd=f"{hf}_part{k}", check=True)
    lst = os.path.join(out, "list.txt")
    open(lst, "w").write("".join(f"file 'part{k}.mp4'\n" for k in range(1, n + 1)))
    final = os.path.join(out, f"{slug}.mp4")
    from studio.render_parts import join_parts                   # the sound sample-accurate (a stream copy drifted 20-40 ms per join)
    join_parts(lst, final)
    qc = subprocess.run(["ffmpeg", "-i", final, "-vf", "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.003:d=2.5", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    issues = re.findall(r"black_start:\S+ black_end:\S+|freeze_start: \S+", qc)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", final, "-vf", "fps=1/3,scale=384:-2,tile=6x8", "-frames:v", "1",
                    os.path.join(out, "sheet.jpg")], check=True)
    print(final); print("QC:", "clean" if not issues else "; ".join(issues)); print("LOOK at", os.path.join(out, "sheet.jpg"))


if __name__ == "__main__":
    from studio import progress as _progress
    _progress.live_output()                             # lines show at once, and a title / word the console's code page cannot show prints as "?"
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    import contextlib
    try:                                                # (video-time item 13) the real clips = this video's footage, build + render =
        from studio import timetable as _TT             # its render: their start / end in the video's time table
        _tt = (_TT.span(a[1], "footage" if a[0] == "clips" else "render", pdir=P(a[1]), what="hookdoc " + a[0])
               if a[0] in ("clips", "build", "render") and len(a) > 1 else contextlib.nullcontext())
    except Exception:                                   # noqa: BLE001 - the time table never stops a step
        _tt = contextlib.nullcontext()
    if a[0] == "clips":
        with _tt:
            clips(a[1], a[2:])
    elif a[0] == "words":
        words(a[1], a[2], *(float(x) for x in a[3:5]))
    elif a[0] == "build":
        with _tt:
            build(a[1])
    elif a[0] == "render":
        with _tt:
            render(a[1], [int(x) for x in a[2:]] or None)
    else:
        sys.exit(__doc__)
