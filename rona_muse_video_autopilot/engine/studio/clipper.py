# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""PODCAST REAPER engine: a long podcast video in -> a 30-60 s hook INTRO (16:9) and vertical SHORTS (9:16) out, in a clip style
(studio/clipstyles.py, or a member's reaped clipper style user_styles/<id>/theme.py CLIP = {...}).

Project: projects/<slug>/  podcast.<ext> (the upload) · words.json · info.json · faces.json · clips.json (written by Claude) · out/

  python -m studio.clipper ingest <slug>                 probe the video, transcribe it (WhisperX words)
  python -m studio.clipper transcript <slug> [min_a] [min_b]   numbered sentences with times, to choose the moments
  python -m studio.clipper faces <slug>                  scene cuts + face boxes every 0.5 s (for the 9:16 reframe)
  python -m studio.clipper build <slug> [ids]            cut, reframe and compose every clip in clips.json (ids: intro, c1, c2 ...)
  python -m studio.clipper render <slug> [ids] [--workers 2]   render the compositions -> projects/<slug>/out/<id>.mp4 (env RONA_WORKERS, default 4)
  python -m studio.clipper density <slug> [ids] [--strict]   the density guard (studio/density.py): graphics % / b-roll % / face %,
                                                         full-screen gaps, back-to-back graphics; build --strict trims decorative fx
  python -m studio.clipper sheet <slug>                  frame sheet of every output + one frame per cutaway / tail take (LOOK at it)
  python -m studio.clipper promises <slug> [min_a] [min_b]   sentences with promise / prediction language (news-peg candidates)
  python -m studio.clipper nouns <slug> [ids]            named things + numbers said in each short -> cutaways.todo.json (edit it)
  python -m studio.clipper short <slug> <id> [file.json]  print one short / save it into clips.json under a lock (parallel style agents:
                                                         each edits ONLY its own shorts this way; nouns / cutaways also merge under the lock)
  python -m studio.clipper cutaways <slug> [ids]         source a picture for every todo item (photos: Wikimedia / Openverse, "kind": "video":
                                                         Wikimedia Commons CC/PD video -> NASA (public domain) -> CC YouTube; item "from":
                                                         ["nasa", "commons", "youtube", "wiki"] = order), SigLIP gate score, -> fx + cutaways.jpg
  python -m studio.clipper hooks <slug> [min_a] [min_b] [--top 12]   candidate shorts scored by research/clips_viral/LESSONS.md 2a
                                                         (showable +2, turn in 5 s +2, everyday +1, name in line 1 +1, button +1, context -2,
                                                         long setup -2, abstract -1) with cut-in (on the hook word) / cut-out (button + 0.45 s)
  python -m studio.clipper punchlines <slug> [min_a] [min_b] | --from <s>   buttons with cut-out times; --from: the buttons 12-62 s after a
                                                         start + loop words (mid-phrase cuts that run into the first line) + reaction pauses
STREAM CLIPS (the Podcast Reaper "Stream" sub-tab, research/stream_clips/LESSONS.md; engine + every key in studio/streamclips.py):
  python -m studio.clipper streamhooks <slug> [--window a-b] [--top 20] [--tagger]   stream moments: loudness / crowd / laugh spikes, the
                                                         held breath, chat rate + emotes + "clip it", turns, numbers, repeats, faces /
                                                         motion; alerts, sponsor reads, BRB and music-only stretches scored down ->
                                                         cut-in / cut-out / style + moments.json (audio alone is enough)
  python -m studio.clipper ingest <slug> --stream        Demucs vocals + WhisperX small (crowd audio); transcript flags repeated-phrase loops
  python -m studio.clipper chat <slug> <file>            import a chat replay (YouTube live_chat / Twitch rechat / text) -> chat.json
  python -m studio.clipper compile <slug> <file>:<a>-<b> ...   Score Ladder: several streams' windows -> one podcast.mp4 + chapters.json
  shorts whose style has "layout": "stream" (stream_crew / stream_sitcom / stream_ladder / stream_talk, "stream_crew:onetake" ...) build
  through studio/streamclips.build_stream: per-piece frames (close / window on its own blur / full / fit / stack / cam / game), speaker-
  coloured captions + *stage directions*, "lines", zoom / dip / glitch_bw / grade / sfx / burn / counter / chat fx, 3:4 + 60 fps,
  raw stream sound + censor, end hold / verdict. Every other style builds exactly as before.

clips.json (Claude writes it after reading the transcript):
  {"style": "pop", "podcast": "Show name", "episode": "Episode title", "music": null|"gen"|"auto"|"library/music/x.mp3",
   "intro":  {"title": "Hook headline, *word* = highlighted", "bites": [[a, b], [a, b], ...], "end_title": "SHOW NAME", "end_sub": "EP 12 · GUEST"},
   "shorts": [{"id": "c1", "title": "Hook headline", "segments": [[a, b], ...], "emph": ["word", ...], "fx": [...]}, ...]}
  times are seconds in the source. Pauses longer than 0.6 s inside a segment are cut out (jump cuts).
  title markup: *x* = accent colour, **x** = bold, | = line break.
  optional short keys (all new keys are optional; old files build exactly as before):
    "style": "newsframe"        this short in another clip style than the file's
    "peg": "Artemis II launch, 2026-04-01"   the news event that pays this moment off (notes only)
    "tail": [{"src": "projects/<slug>/rushes/launch.mp4", "start": 12.0, "dur": 6.0, "fit": "cover", "x": 0.5, "vol": 0}, ...]
               outside footage AFTER the last word (the payoff), no captions, music swells; "head": same shape, before the talk
    "music": ..., "music_opts": {"bed_db": -24, "tail_db": -10, "fade_out": 1.2}, "mood": "tense"
    "loop": true                 end exactly on the last word (no tail, no fade) so it loops into the first line (build prints both ends)
    "keep_pauses": true | [[a, b], ...]   reaction pauses stay (true = auto: a gap > 1 s before what / sorry / whoa / laughs or a <= 5-word
                                 last line; a list = these source ranges); "hold" = the same list; kept pauses max 6 s
    "end_pad": 0.4               end this long after the last word (never into the next one); the style's end_pad is the default
    "punch_end": 1.12            one slow push-in over the button line
  close-up crops get lead room in front of a profile face (60/40 toward the look) and burnt-in name banners are never sliced (the crop
  slides over a banner that fits, else the banner is blurred); build prints both. [lessons] line per short: length, first word, end gap,
  words/s, b-roll / split / reaction %, visual change rate, style checks.
  fx: {"type": "broll", "a": src_s, "b": src_s, "src": "projects/<slug>/cutaways/x.jpg", "start": 0, "x": 0.5, "y": 0.5}  (x / y = crop
      focus 0-1, also in cutaways.todo.json items; a / b inside a removed pause snap to the kept edges)   (inside the window in the window
      layout), style devices, or a shorts device: {"type": "emoji"|"arrow"|"ring"|"label"|"glow", "a": .., "b": .., + studio/shortstyles keys}
      a video b-roll ("src" .mp4 + "start") holds its last frame if short and pushes 1.0 -> 1.06.
  engine fx (every style; footage, not graphics, for the density guard):
    {"type": "react", "a", "b", "from": src_s, "who": "left"|"right"|[x,y,w,h], "punch": 1.15}   the LISTENER's face over [a, b] (audio
        unchanged): footage from "from" (a close-up of the listener; omit = auto: nearest close-up of a different face, quietest mouth,
        outside the clip's own pieces); "who" picks a face in a two-shot / wide shot
    {"type": "split", "a", "b", "bottom": path | "react", "from", "who", "x", "y", "start", "label"}   50/50: the speaker top (face-centred),
        b-roll or the listener bottom, captions ON the 960 px seam
    {"type": "photo_top", "a", "b", "src", "label": "NAME", "x", "y"}   a named person's photo in the top half, the speaker below
    {"type": "subline", "a", "b", "text": "Federal Security Service"}   a small yellow explainer line under the captions (acronyms, who a
        name is) - nouns flags acronyms
    {"type": "talkfx", "fx": "backdrop-word", "a", "b", "text": "FREEDOM", + the effect's params}   a talking-head effect pre-rendered on
        the speaker (studio/talkfx: `python -m studio.talkfx list / info <fx>`); layout "full" styles, one-speaker close-ups only; a GRAPHIC
        for the density guard unless the effect is a camera move / grade; time params (ticks, flip) = source seconds or spoken words
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, re, shutil, subprocess, sys
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
FONTS = os.path.join(ROOT, "library", "fonts")
SFX = os.path.join(ROOT, "library", "sfx")


def P(slug, *a):
    return os.path.join(PROJ, slug, *a)


def jl(p, d=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d


def run(cmd):
    subprocess.run(cmd, check=True)


class Lock:
    """a cross-process lock file (projects/<slug>/.<name>.lock): parallel style agents share clips.json / cutaways.todo.json"""
    def __init__(self, path):
        self.p = path + ".lock"

    def __enter__(self):
        import time
        t0 = time.time()
        while True:
            try:
                self.fd = excl_open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); return self
            except FileExistsError:                        # (also Windows' delete-pending lock file: held, wait)
                try:
                    old = time.time() - os.path.getmtime(self.p) > 120
                except OSError:                            # released in between: try again
                    old = False
                if time.time() - t0 > 60 or old:
                    try:
                        os.remove(self.p)                  # stale (a killed process)
                    except OSError:
                        pass
                time.sleep(0.1)

    def __exit__(self, *a):
        os.close(self.fd)
        try:
            os.remove(self.p)
        except OSError:
            pass


def update_json(path, fn, default=None):
    """read-modify-write a json file under a lock (re-read inside the lock, so a parallel agent's changes survive)"""
    with Lock(path):
        d = jl(path, default if default is not None else {})
        fn(d)
        tmp = path + f".{os.getpid()}.tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.replace(tmp, path)
    return d


def short_cmd(slug, sid, src=None):
    """print one short of clips.json, or (src = a json file with the short) replace / add it under the lock - the parallel style agents
    edit ONLY their own shorts this way (several agents writing clips.json at once would drop each other's changes)"""
    if not src:
        c = next((x for x in (jl(P(slug, "clips.json"), {}) or {}).get("shorts", []) if x["id"] == sid), None)
        # 2026-11-16 (bug mwjt1kab review): ASCII JSON (\u escapes) - `short <slug> <id> > x.json` on a cp1252 console printed an
        # emoji / Russian letters as "?" (live_output) and the merge saved the "?" in clips.json; the escapes read back exactly
        print(json.dumps(c, indent=1, ensure_ascii=True) if c else f"no short {sid}"); return
    new = json.load(open(src, "rb")); new["id"] = sid      # 2026-11-16: bytes - json reads UTF-8, a BOM, UTF-16 (PowerShell's `>`)

    def put(cj):
        sh = cj.setdefault("shorts", [])
        k = next((i for i, x in enumerate(sh) if x["id"] == sid), None)
        if k is None:
            sh.append(new)
        else:
            sh[k] = new
    update_json(P(slug, "clips.json"), put); print(f"[clipper] {sid} saved in clips.json")


def source(slug):
    fs = [f for f in glob.glob(P(slug, "podcast.*")) if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    if not fs:
        sys.exit(f"no podcast.* video in projects/{slug}")
    return fs[0]


# ================================================================ ingest + transcript
def ingest(slug):
    src = source(slug)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                    "-of", "json", src], capture_output=True, text=True).stdout)
    st = pr["streams"][0]; num, den = st["r_frame_rate"].split("/")
    info = {"w": st["width"], "h": st["height"], "fps": float(num) / float(den), "duration": float(pr["format"]["duration"])}
    json.dump(info, open(P(slug, "info.json"), "w"))
    print(f"[clipper] {info['w']}x{info['h']} {info['fps']:.2f} fps, {info['duration'] / 60:.1f} min")
    if not os.path.exists(P(slug, "words.json")):
        wav = P(slug, "audio16k.wav")
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav])
        cwd = os.getcwd(); os.chdir(ROOT)
        try:
            from studio.transcribe import transcribe
            transcribe(wav, slug)
        finally:
            os.chdir(cwd)
    w = jl(P(slug, "words.json"))
    print(f"[clipper] {len(w['words'])} words transcribed")


def sentences(words):
    out, cur = [], []
    for x in words:
        cur.append(x)
        if x["w"][-1:] in ".?!" or len(cur) >= 40:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def transcript(slug, a_min=0.0, b_min=None):
    W = jl(P(slug, "words.json"))["words"]
    try:                                               # WhisperX on crowd / store audio loops a phrase: flag it (studio/streamclips.py)
        from studio.streamclips import unreliable
        bad = unreliable(W)
    except Exception:
        bad = []
    for k, s in enumerate(sentences(W)):
        if s[0]["s"] < a_min * 60 or (b_min is not None and s[0]["s"] > b_min * 60):
            continue
        t = s[0]["s"]
        hit = [g for g, a, b, n in bad if a - 0.5 <= s[-1]["e"] and b + 0.5 >= t]
        print(f"#{k:04d} [{int(t // 60):02d}:{t % 60:04.1f} {t:7.1f}-{s[-1]['e']:7.1f}] {' '.join(x['w'] for x in s)}"
              + (f"   <- UNRELIABLE (hallucination?): '{hit[0]}' repeated - re-listen, write the real words as \"lines\"" if hit else ""))
    if bad:
        print(f"[clipper] {len(bad)} repeated-phrase loops (1-3 words >= 4 times within 10 s): " +
              "; ".join(f"'{g}' x{n} at {a:.1f}-{b:.1f}" for g, a, b, n in bad[:8]))


# ================================================================ moment picking helpers (research/clips_viral/LESSONS.md 2a-2e)
SHOWABLE = set("""food pizza steak beef burger meat chicken fish sushi rice bread cake coffee tea soda coke water beer wine whiskey milk sugar salt
sauce egg eggs fruit apple banana candy chocolate snack meal dinner breakfast lunch drink drinks bottle cup plate knife gun guns rifle
bullet bomb car cars truck bike motorcycle plane planes jet helicopter boat ship train rocket rockets satellite spacecraft capsule station moon
mars earth sun star stars planet planets galaxy telescope ocean sea river lake mountain desert jungle forest island beach city street road
bridge tower building house kitchen bathroom bed office school hospital prison jail church temple pyramid pyramids castle palace
stadium gym cage arena restaurant nightclub casino store shop market mall airport factory lab laboratory farm ranch zoo
dog dogs cat cats horse cow pig bear bears lion lions tiger shark sharks snake snakes wolf bird birds monkey gorilla chimp elephant whale
spider insect bugs bee bees fight fights punch knockout ko fighter boxer boxing ufc wrestling football soccer basketball baseball golf race
phone iphone computer laptop screen tv camera robot robots drone chip chips implant brain heart blood bones skin hair teeth eye eyes hand
hands money cash dollar dollars gold diamond diamonds wristwatch shoes shoe shirt suit dress hat glasses mask helmet uniform medal trophy
fire explosion smoke storm hurricane tornado earthquake volcano snow ice rain flood wave waves tree trees flower flowers garden grass
microwave fridge oven grill stove tool tools hammer engine machine weapon weapons tank tanks army soldier soldiers police cop cops
console spacesuit spacewalk launch launches orbit astronaut astronauts cockpit runway parachute map flag statue painting video game games
book books newspaper letter""".split())
EVERYDAY = set("""food eat eating drink drinking water coffee soda sugar sleep sleeping bed shower toilet money rent job work boss kids children
parents mom dad wife husband girlfriend boyfriend dating marriage divorce friends phone texting social instagram tiktok youtube netflix
car driving traffic gym workout diet weight fat pizza burger steak beef chicken alcohol beer wine smoking weed plastic microwave height
tall short age old young school homework teacher doctor dentist hospital pain sick cold flu vitamin pills breakfast dinner lunch cook
cooking shopping clothes shoes dog cat pet vacation airport hotel""".split())
TURN = re.compile(r"\b(but|no|nope|not|never|wrong|actually|disagree|don't|doesn't|didn't|can't|won't|isn't|aren't|wasn't|terrible|horrible|"
                  r"worst|best|most|always|nobody|everybody|everyone|crazy|insane|impossible|really\?|seriously|absolutely|exactly|weak|stupid|"
                  r"dangerous|scared|afraid|lie|lied|lying|myth|truth|secret|problem)\b", re.I)
ABSOLUTE = re.compile(r"\b(never|always|every|nothing|everything|nobody|everyone|worst|best|most|only|first|last|paramount|huge|exactly|"
                      r"impossible|100 percent|hundred percent|guarantee|forever|won't work|doesn't work|that's it|the key|the point|the truth)\b", re.I)
CONTEXT_OPEN = re.compile(r"^(and|so|but|because|which|like i said|as i said|as we said|that's why|that is why|he|she|they|him|them|it|this|"
                          r"that|those|these|there|then|also|again|anyway|right|yeah|yes|no|okay|ok|well|um|uh|exactly|absolutely)\b", re.I)
FILLERS = {"so", "yeah", "and", "um", "uh", "well", "like", "okay", "ok", "right", "you", "know", "i", "mean", "but", "now", "anyway", "look",
           "listen", "basically", "honestly"}
LAUGH = re.compile(r"\b(haha+|ha|lol|laugh\w*|\[laughter\])\b", re.I)
LOOP_WORDS = {"to", "of", "about", "the", "a", "an", "is", "was", "are", "and", "with", "for", "called", "like", "into", "from", "on", "in", "at",
              "what", "that", "this", "your", "my", "his", "her", "their", "our"}


def _sents_full(W):
    """sentences with start / end / text / word list / pause after (s)"""
    ss = sentences(W); out = []
    for i, s in enumerate(ss):
        nxt = ss[i + 1][0]["s"] if i + 1 < len(ss) else s[-1]["e"] + 3
        out.append({"i": i, "s": s[0]["s"], "e": s[-1]["e"], "ws": s, "txt": " ".join(x["w"] for x in s), "pause": round(nxt - s[-1]["e"], 2)})
    return out


def _names(ws, lower):
    """capitalised words that are names: not sentence-initial (unless the episode never writes them lower-case), not common"""
    out = []
    for j, w in enumerate(ws):
        t = _norm(w["w"])
        if len(t) > 1 and t[:1].isupper() and t.lower() not in COMMON and t.lower() not in lower and (j > 0 or t.isupper()):
            out.append(t)
    return out


def punch_score(S, k):
    """how much sentence k works as a BUTTON (verdict / punchline / deadpan line): short, absolute / verdict words, a pause or a laugh
    after it, a repeat of the line before -> (score, reasons)"""
    s = S[k]; n = len(s["ws"]); why = []; sc = 0
    if n <= 10:
        sc += 1; why.append("short")
    if ABSOLUTE.search(s["txt"]):
        sc += 1; why.append("verdict")
    if s["pause"] >= 0.7:
        sc += 1; why.append(f"pause {s['pause']:.1f}s")
    if k + 1 < len(S) and LAUGH.search(S[k + 1]["txt"][:30]):
        sc += 2; why.append("laugh after")
    if k > 0 and len(set(_norm(w["w"]).lower() for w in s["ws"]) & set(_norm(w["w"]).lower() for w in S[k - 1]["ws"][-6:])) >= 3:
        sc += 1; why.append("repeat")
    if s["txt"].rstrip().endswith("?") or n < 2 or (n < 3 and not ABSOLUTE.search(s["txt"])):
        sc -= 2
    return sc, why


def hooks(slug, a_min=0.0, b_min=None, top=12):
    """candidate shorts scored by LESSONS 2a: showable description +2, conflict / turn in the first 5 s +2, everyday subject +1, a name in
    sentence 1 +1, a button 18-60 s later +1; needs context -2, long host setup -2, nothing to show and no turn -1.
    Prints cut-in (on the hook word, fillers skipped) and cut-out (button + 0.3-0.6 s, or a loop word) suggestions."""
    import bisect
    W = fixed_words(slug); S = _sents_full(W); idx = {id(w): i for i, w in enumerate(W)}; starts = [w["s"] for w in W]
    lower = {_norm(w["w"]) for w in W if _norm(w["w"])[:1].islower()}
    cands = []
    for k, s in enumerate(S):
        if s["s"] < a_min * 60 or (b_min is not None and s["s"] > b_min * 60) or len(s["ws"]) < 3:
            continue
        sc, why = 0, []
        # cut-in: skip leading fillers ("so", "yeah", "I mean") - mid-sentence starts are fine when the words already say something
        ws0 = s["ws"]; j = 0
        while j < len(ws0) - 3:
            t0, t1 = _norm(ws0[j]["w"]).lower(), _norm(ws0[j + 1]["w"]).lower()
            if (t0, t1) in {("i", "mean"), ("you", "know"), ("you", "see")}:
                j += 2
            elif t0 in {"so", "yeah", "and", "um", "uh", "well", "okay", "ok", "anyway", "but", "look", "listen", "basically", "honestly", "now"}:
                j += 1
            else:
                break
        start_w = ws0[j]
        first = " ".join(x["w"] for x in ws0[j:])
        i0 = idx[id(start_w)]
        win = W[i0:bisect.bisect_right(starts, start_w["s"] + 30)]
        five = W[i0:bisect.bisect_right(starts, start_w["s"] + 5.5)]
        show = [w["w"] for w in win if _norm(w["w"]).lower() in SHOWABLE]
        nm = _names(win, lower); nums = [w["w"] for w in win if re.search(r"\d", w["w"])]
        nshow = len(set(x.lower() for x in show)) + len(set(nm)) + min(len(nums), 2)
        if nshow >= 4:
            sc += 2; why.append(f"showable: {', '.join(sorted(set(x.lower().strip('.,?!') for x in show + nm))[:6])}")
        elif nshow >= 2:
            sc += 1; why.append(f"some showable: {', '.join(sorted(set(x.lower().strip('.,?!') for x in show + nm))[:4])}")
        t5 = " ".join(w["w"] for w in five)
        q5 = "?" in t5
        gaps5 = [five[i]["s"] - five[i - 1]["e"] for i in range(1, len(five))]
        turn = TURN.findall(t5)
        if (q5 and (turn or any(re.search(r"\d", w["w"]) for w in five))) or len(set(x.lower() for x in turn)) >= 2 or max(gaps5 or [0]) > 1.5:
            sc += 2; why.append("turn in 5 s: " + (", ".join(sorted(set(x.lower() for x in turn))[:4]) or ("pause" if max(gaps5 or [0]) > 1.5 else "q->number")))
        elif turn or q5:
            sc += 1; why.append("mild turn: " + (", ".join(sorted(set(x.lower() for x in turn))[:3]) or "question"))
        ev = sorted({_norm(w["w"]).lower() for w in win[:40] if _norm(w["w"]).lower() in EVERYDAY})
        if ev:
            sc += 1; why.append("everyday: " + ", ".join(ev[:3]))
        n1 = _names(ws0[j:], lower)
        if n1:
            sc += 1; why.append("name in line 1: " + " ".join(n1[:3]))
        # the button: best punch 18-60 s after the start
        bt = [(punch_score(S, m), m) for m in range(k, len(S)) if 18 <= S[m]["e"] - start_w["s"] <= 60]
        bt = [x for x in bt if x[0][0] >= 2]
        if bt:
            (bs, bwhy), m = max(bt, key=lambda x: (x[0][0], -abs((S[x[1]]["e"] - start_w["s"]) - 32)))
            sc += 1; why.append(f"button +{S[m]['e'] - start_w['s']:.0f}s ({', '.join(bwhy)})")
        else:
            m = None
        if CONTEXT_OPEN.match(first.lower()) or re.search(r"\b(as i said|like i said|we talked about|you mentioned|earlier|in addition|on top of that|"
                                                          r"besides that|other than that|that's what|to your point)\b", first.lower()):
            sc -= 2; why.append("needs context: '" + " ".join(first.split()[:3]) + "'")
        if len(ws0) > 28 or (q5 is False and "?" in first and s["e"] - s["s"] > 10):
            sc -= 2; why.append("long setup")
        if nshow == 0 and not turn:
            sc -= 1; why.append("abstract")
        iw = idx[id(start_w)]
        cands.append({"k": k, "score": sc, "why": why, "a": round(max(start_w["s"] - 0.05, (W[iw - 1]["e"] + 0.02) if iw else 0), 2),
                      "first": first, "m": m})
    cands.sort(key=lambda c: -c["score"])
    taken, shown = [], 0
    for c in cands:
        if shown >= top:
            break
        if c["m"] is not None:
            e = S[c["m"]]["e"]; nx = S[c["m"] + 1]["s"] if c["m"] + 1 < len(S) else e + 1
            b = round(min(e + 0.45, nx - 0.05), 2); btxt = S[c["m"]]["txt"]
        else:
            m2 = next((m for m in range(c["k"], len(S)) if S[m]["e"] - c["a"] >= 25), len(S) - 1)
            b = round(S[m2]["e"] + 0.3, 2); btxt = S[m2]["txt"] + "  (no clear button: weak)"
        if any(c["a"] < tb and b > ta for ta, tb in taken) or b - c["a"] < 15:
            continue
        taken.append((c["a"], b)); shown += 1
        L = b - c["a"]
        print(f"\n[{c['score']:+d}] #{c['k']:04d}  cut-in {c['a']:.2f}  cut-out {b:.2f}  ({L:.0f} s: {'turn / joke 18-35' if L <= 35 else 'explainer 35-60' if L <= 60 else 'TOO LONG'})")
        print(f"   hook:   {c['first'][:140]}")
        print(f"   button: {btxt[:140]}")
        print(f"   why:    {'; '.join(c['why'])}")
    print(f"\n[clipper] {shown} candidates (score >= 3 = clip-worthy per LESSONS 2a). Check each in `transcript`; `punchlines {slug} --from <cut-in>` "
          f"lists the buttons + loop words after a start.")


def punchlines(slug, a_min=0.0, b_min=None, frm=None):
    """buttons (verdicts, deadpan lines, a laugh / pause after) with a cut-out time (+0.3-0.6 s, never into the next word); with --from <s>:
    only 15-60 s after that start, + LOOP words (a mid-phrase word that flows into the first line) + reaction pauses to keep"""
    W = fixed_words(slug); S = _sents_full(W)
    if frm is not None:
        a_min, b_min = (frm + 12) / 60, (frm + 62) / 60
    n = 0
    for k, s in enumerate(S):
        if s["e"] < a_min * 60 or (b_min is not None and s["s"] > b_min * 60):
            continue
        sc, why = punch_score(S, k)
        if sc < 2:
            continue
        nx = S[k + 1]["s"] if k + 1 < len(S) else s["e"] + 1
        out = round(min(s["e"] + 0.45, nx - 0.05), 2)
        rel = f" (+{s['e'] - frm:.0f}s)" if frm is not None else ""
        print(f"#{k:04d} [{s['s']:7.1f}-{s['e']:7.1f}]{rel} score {sc}  cut-out {out:.2f}  ({', '.join(why)})  {s['txt'][:110]}"); n += 1
    if frm is not None:
        first = [w for w in W if w["s"] >= frm - 0.05][:6]
        f_txt = " ".join(w["w"] for w in first)
        print(f"\nloop words (end mid-phrase so the last word runs into: \"{f_txt}...\"; best 8, prepositions first):")
        rank = lambda t: 0 if t in {"to", "of", "about", "with", "for", "into", "from", "like", "called", "on", "at", "in"} else 1 if t in {"is", "was", "are"} else 2
        lw = [(rank(_norm(w["w"]).lower()), -w["s"], w) for w in W if frm + 18 <= w["s"] <= frm + 60
              and _norm(w["w"]).lower() in LOOP_WORDS and w["w"][-1:] not in ".,?!"]
        for _, _, w in sorted(lw, key=lambda x: (x[0], x[1]))[:8]:
            prev = [x["w"] for x in W if w["s"] - 2.5 <= x["s"] <= w["s"]][-5:]
            print(f"   cut {w['e'] + 0.03:7.2f} (+{w['e'] - frm:.0f}s)  ...{' '.join(prev)} | {f_txt}...")
        hs = auto_holds(W, frm, frm + 60)
        if hs:
            print("pauses that may BE the joke (keep with \"keep_pauses\": [[a, b]]): " + ", ".join(f"{a:.1f}-{b:.1f} ({b - a:.1f}s)" for a, b in hs))
    print(f"[clipper] {n} buttons")


# ================================================================ faces + scene cuts
def faces(slug, step=0.5, src=None):
    """src: another video than podcast.* (studio.facecam passes the member's raw recording)"""
    import cv2, numpy as np
    src = src or source(slug); info = jl(P(slug, "info.json"))
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    cuts = [float(x.split("pts_time:")[1].split()[0]) for x in p.stderr.splitlines() if "pts_time:" in x]
    # + angle changes / punch-ins on the same set (scdet ~7-10, far below a scene change): the reframe must restart there too, or the
    # crop pans from one camera's face position to the other's across the cut
    p2 = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-vf", "scale=320:-2,scdet=threshold=6", "-an", "-f", "null", "-"],
                        capture_output=True, text=True, errors="replace")
    for m in re.finditer(r"lavfi\.scd\.time: ([0-9.]+)", p2.stderr):
        c = float(m.group(1))
        if all(abs(c - x) > 0.1 for x in cuts):
            cuts.append(c)
    cuts = sorted(round(c, 4) for c in cuts)
    fw = 640; fh = int(round(info["h"] * fw / info["w"] / 2) * 2); k = info["w"] / fw
    # (bug, 2026-11-12: a tool folder under OneDrive\<Arabic name>: OpenCV loads its face models EMPTY from a path with non-English
    # letters and detectMultiScale crashes with '!empty()'.) cvsafe.cascade: a plain-letter copy, else None (one warning) = no boxes
    from studio import cvsafe
    casc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml"))
    prof = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_profileface.xml"))
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={1 / step},scale={fw}:{fh}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                            stdout=subprocess.PIPE)
    samples, n = [], 0
    while True:
        buf = proc.stdout.read(fw * fh)
        if len(buf) < fw * fh:
            break
        img = np.frombuffer(buf, np.uint8).reshape(fh, fw)
        img = cv2.equalizeHist(img)
        boxes = list(casc.detectMultiScale(img, 1.1, 5, minSize=(34, 34))) if casc is not None else []
        if not boxes and prof is not None:
            boxes = list(prof.detectMultiScale(img, 1.1, 5, minSize=(34, 34))) + \
                    [(fw - x - w, y, w, h) for x, y, w, h in prof.detectMultiScale(cv2.flip(img, 1), 1.1, 5, minSize=(34, 34))]
        samples.append([round(n * step, 2), [[int(x * k), int(y * k), int(w * k), int(h * k)] for x, y, w, h in boxes]])
        n += 1
        if n % 600 == 0:
            print(f"[clipper] faces {n * step / 60:.0f} min")
    if casc is None and prof is None:                   # no face model at all (cvsafe warned): never cached as "no face anywhere" -
        # facecam treats faces.json as done, so once the member moves the tool to a plain folder the next run measures again (every
        # reader has a default: this run goes on with no boxes and no scene cuts)
        print("[clipper] face model missing - faces.json not written")
        return
    json.dump({"step": step, "cuts": cuts, "samples": samples}, open(P(slug, "faces.json"), "w"))
    print(f"[clipper] {len(cuts)} scene cuts, {len(samples)} samples, {sum(bool(s[1]) for s in samples)} with faces")


# ================================================================ planning helpers
HOLD_MAX = 6.0                                      # a kept pause (the joke / the stare) is never longer than this


def tighten(words, a, b, gap=0.6, pad=0.12, holds=None, end_pad=None, loop=False):
    """split [a, b] where nobody speaks for more than `gap` s (jump cuts); keeps `pad` around speech.
    holds = [(a, b), ...] source ranges whose pauses STAY (a reaction / an awkward stare is the joke; > HOLD_MAX s: the middle is cut).
    loop: the clip ends exactly on the last word (+0.04 s, no tail) so it loops into the first line.
    end_pad: the last piece ends end_pad s after the last word (the button + 0.3-0.6 s), never into the next word."""
    ws = [w for w in words if w["s"] >= a - 0.05 and w["e"] <= b + 0.05]
    if not ws:
        return [(a, b)]
    held = lambda p, n: any(h0 - 0.3 <= p and n <= h1 + 0.3 for h0, h1 in holds or [])
    out, s0, prev = [], max(a, ws[0]["s"] - pad), ws[0]["e"]
    for w in ws[1:]:
        g = w["s"] - prev
        if g > gap:
            if held(prev, w["s"]):
                if g > HOLD_MAX:                     # keep 3 s after the line + 2.5 s before the answer
                    out.append((s0, prev + 3.0)); s0 = w["s"] - 2.5
            else:
                out.append((s0, prev + pad)); s0 = w["s"] - pad
        prev = w["e"]
    if loop:
        end = prev + 0.04
    elif end_pad is not None:
        nxt = next((w["s"] for w in words if w["s"] > prev + 0.01), prev + 9)
        end = max(prev + 0.1, min(prev + float(end_pad), nxt - 0.04))
    else:
        end = min(b, prev + pad + 0.1)
    out.append((s0, end))
    return [(x, y) for x, y in out if y - x > 0.25]


REACT_WORDS = set("what what? sorry wow whoa woah huh really wait seriously no damn jesus god haha hahaha laughs laughter oh okay".split())


def auto_holds(W, a, b, min_gap=1.0):
    """pauses inside [a, b] that ARE the moment: a gap > min_gap s followed by a reaction word (what / sorry / whoa / laughs ...) or by
    a short last line (<= 5 words: the deadpan button after a beat) -> [(gap_start, gap_end), ...] for tighten(holds=...)"""
    ws = [w for w in W if a - 0.05 <= w["s"] and w["e"] <= b + 0.05]
    out = []
    for i in range(1, len(ws)):
        g = ws[i]["s"] - ws[i - 1]["e"]
        if g < min_gap:
            continue
        nxt = _norm(ws[i]["w"]).lower()
        rest = ws[i:]
        tail_line = len(rest) <= 5 and ws[i - 1]["w"][-1:] in ".?!"
        if nxt in REACT_WORDS or "laugh" in nxt or tail_line:
            out.append((ws[i - 1]["e"], ws[i]["s"]))
    return out


def pieces_of(W, c, fc, st=None):
    """the kept source pieces of a short: its segments tightened (gap / "hold" / "keep_pauses" / "loop" / "end_pad") and split at the
    source's camera cuts. Every command (build, density, nouns) cuts the same way."""
    st = st or {}
    holds = [tuple(h) for h in (c.get("hold") or [])]
    kp = c.get("keep_pauses", st.get("keep_pauses", False))
    if isinstance(kp, list):
        holds += [tuple(h) for h in kp]
    segs = c["segments"]; out = []
    for i, (a, b) in enumerate(segs):
        last = i == len(segs) - 1
        hs = holds + (auto_holds(W, a, b) if kp is True else [])
        ep = c.get("end_pad", st.get("end_pad")) if last else None
        for x, y in tighten(W, a, b, gap=c.get("gap", 0.6), holds=hs, end_pad=ep, loop=bool(last and c.get("loop"))):
            out += split_cuts(fc["cuts"], x, y)
    return out


def split_cuts(cuts, a, b):
    """split a piece at the source's camera cuts; a cut within 0.3 s of an edge TRIMS the piece there (it used to leave a 2-9 frame
    flash of the other camera at the start / end of the piece)"""
    for c in cuts:
        if a < c <= a + 0.3 and b - c > 0.5:
            a = c + 0.02
        elif b - 0.3 <= c < b and c - a > 0.5:
            b = c - 0.02
    inner = [c for c in cuts if a + 0.3 < c < b - 0.3]
    pts = [a] + inner + [b]
    return [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


WIN = {"x": 42, "y": 549, "w": 996, "h": 808, "r": 36}     # the "window" layout: a 16:9-ish crop in a rounded frame on black


def win_of(st):
    w = dict(WIN); w.update(st.get("window") or {})
    return w


def framing(fc, info, a, b, layout, aspect=None):
    """crop decision for one piece: single (cx), split (two boxes) or square (cx); window: single (cx) or letter (full width)"""
    W, H = info["w"], info["h"]
    ss = [s[1] for s in fc["samples"] if a - 0.25 <= s[0] <= b + 0.25]
    big = [[f for f in fs if f[2] > W * 0.045] for fs in ss]
    big = [sorted(fs, key=lambda f: -f[2] * f[3]) for fs in big if fs]
    if not big:
        return {"type": "single", "cx": W / 2, "cy": H / 2}
    if layout == "window":                     # crop width H * w/h; two faces that do not fit in it -> the full frame
        cw = min(W, H * (aspect or WIN["w"] / WIN["h"]))
        med = lambda v: sorted(v)[len(v) // 2]
        multi = [fs for fs in big if len(fs) >= 2 and fs[1][2] > fs[0][2] * 0.5]
        if len(multi) >= len(big) * 0.5:
            spans = [(min(f[0] for f in fs[:3]), max(f[0] + f[2] for f in fs[:3])) for fs in multi]
            lo, hi = med([s[0] for s in spans]), med([s[1] for s in spans])
            if hi - lo > cw * 0.9:
                return {"type": "letter"}
            return {"type": "single", "cx": (lo + hi) / 2, "cy": H / 2}
        lg = [fs[0] for fs in big]
        return {"type": "single", "cx": med([f[0] + f[2] / 2 for f in lg]), "cy": H / 2}
    # a wide shot (several small faces, e.g. the whole table): show the full frame on a blurred fill instead of cropping one person
    wide = [fs for fs in big if len(fs) >= 2 and fs[0][2] < W * 0.085]
    if layout == "full" and len(wide) >= len(big) * 0.6:
        return {"type": "letter"}
    two = [fs for fs in big if len(fs) >= 2 and fs[1][2] > fs[0][2] * 0.55 and abs((fs[0][0] + fs[0][2] / 2) - (fs[1][0] + fs[1][2] / 2)) > W * 0.25]
    med = lambda v: sorted(v)[len(v) // 2]
    if layout == "full" and len(two) >= max(2, len(big) * 0.5):
        lft = [min(fs[:2], key=lambda f: f[0]) for fs in two]; rgt = [max(fs[:2], key=lambda f: f[0]) for fs in two]
        box = lambda L: [med([f[i] for f in L]) for i in range(4)]
        return {"type": "split", "A": box(lft), "B": box(rgt)}
    if layout == "square" and two and len(two) >= len(big) * 0.5:
        xs = [(fs[0][0] + fs[0][2] / 2 + fs[1][0] + fs[1][2] / 2) / 2 for fs in two]
        span = med([abs((fs[0][0] + fs[0][2] / 2) - (fs[1][0] + fs[1][2] / 2)) + max(fs[0][2], fs[1][2]) for fs in two])
        if span < H * 0.92:
            return {"type": "single", "cx": med(xs), "cy": H / 2}
    lg = [fs[0] for fs in big]
    return {"type": "single", "cx": med([f[0] + f[2] / 2 for f in lg]), "cy": med([f[1] + f[3] / 2 for f in lg])}


def speaker_face(src, info, fc, a, b, fps=8, maxdur=6.0):
    """the face that SPEAKS in a wide multi-person shot (a podcast table): faces.json boxes in [a, b] grouped into tracks by position,
    then the track whose MOUTH moves most (lower-face frame differences minus the head's own motion, so nodding / turning doesn't win).
    -> (box [x, y, w, h] in source pixels, confidence = best / second score) or None when no face is found"""
    import numpy as np
    W, H = info["w"], info["h"]
    boxes = [f for t, fs in fc.get("samples", []) if a - 0.25 <= t <= b + 0.25 for f in fs if f[2] > W * 0.03]
    if not boxes:
        return None
    tracks = []
    for f in sorted(boxes, key=lambda f: f[0]):
        cx = f[0] + f[2] / 2
        for tr in tracks:
            if abs(tr["cx"] - cx) < W * 0.07:
                tr["b"].append(f); tr["cx"] = sum(g[0] + g[2] / 2 for g in tr["b"]) / len(tr["b"]); break
        else:
            tracks.append({"cx": cx, "b": [f]})
    n_s = max(1, len([1 for t, fs in fc.get("samples", []) if a - 0.25 <= t <= b + 0.25]))
    tracks = [tr for tr in tracks if len(tr["b"]) >= max(1, n_s * 0.25)] or tracks
    med = lambda v: sorted(v)[len(v) // 2]
    for tr in tracks:
        tr["box"] = [med([g[i] for g in tr["b"]]) for i in range(4)]
    if len(tracks) == 1:
        return tracks[0]["box"], 9.0
    fw = 640; fh = int(round(H * fw / W / 2) * 2); k = fw / W; d = min(b - a, maxdur)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a + max(0.0, (b - a - d) / 2):.3f}", "-t", f"{d:.3f}", "-i", src, "-vf",
                          f"fps={fps},scale={fw}:{fh}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8)[: len(raw) // (fw * fh) * fw * fh].reshape(-1, fh, fw).astype(np.int16)
    if len(fr) < 3:
        return max(tracks, key=lambda tr: tr["box"][2])["box"], 1.0
    dif = np.abs(np.diff(fr, axis=0))
    for tr in tracks:
        x, y, w, h = [v * k for v in tr["box"]]
        reg = lambda y0, y1, x0=0.22, x1=0.78: dif[:, int(y + h * y0):max(int(y + h * y0) + 1, int(y + h * y1)), int(x + w * x0):max(int(x + w * x0) + 1, int(x + w * x1))]
        mouth = reg(0.62, 1.05).mean(axis=(1, 2)); eyes = reg(0.18, 0.5).mean(axis=(1, 2))
        tr["score"] = float(np.mean(np.clip(mouth - 0.8 * eyes, 0, None))) + 1e-6
    ts = sorted(tracks, key=lambda tr: -tr["score"])
    conf = round(ts[0]["score"] / ts[1]["score"], 2)
    if conf < 1.5:                      # mouths unclear (a short shot): the face of the nearest CLOSE-UP is the one talking -> match by look
        near = sorted(((abs(t - (a + b) / 2), t, max(fs, key=lambda f: f[2])) for t, fs in fc.get("samples", [])
                       if fs and abs(t - (a + b) / 2) < 10 and not (a - 0.3 <= t <= b + 0.3) and max(f[2] for f in fs) > W * 0.14))
        if near:
            import cv2
            def grab(t):
                r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                                   capture_output=True).stdout
                return np.frombuffer(r, np.uint8)[: W * H * 3].reshape(H, W, 3) if len(r) >= W * H * 3 else None

            def hist(img, f):
                x, y, w, h = [int(v) for v in f]
                c = img[max(0, y - h // 4):min(H, y + h), max(0, x):min(W, x + w)]          # hair + face
                hh = cv2.calcHist([cv2.cvtColor(c, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 8, 8], [0, 180, 0, 256, 0, 256])
                return cv2.normalize(hh, hh).flatten()
            ref_img, wide = grab(near[0][1]), grab((a + b) / 2)
            if ref_img is not None and wide is not None:
                ref = hist(ref_img, near[0][2])
                for tr in tracks:
                    tr["look"] = float(cv2.compareHist(ref, hist(wide, tr["box"]), cv2.HISTCMP_CORREL))
                best = max(tracks, key=lambda tr: tr["look"])
                print(f"[clipper]   speaker by look (close-up at {near[0][1]:.1f}s): " + " ".join(f"x{tr['cx']:.0f}={tr['look']:.2f}" for tr in tracks))
                return best["box"], conf
    return ts[0]["box"], conf


def _even(v):
    return int(round(v / 2) * 2)


# ================================================================ 9:16 crop care: lead room + burnt-in name banners
def _frames(src, info, a, b, n=6, fw=640, color=False):
    """n frames evenly over [a, b] (one ffmpeg call) -> array (n, fh, fw[, 3]) at width fw"""
    import numpy as np
    fh = int(round(info["h"] * fw / info["w"] / 2) * 2); d = max(b - a, 0.2); ch = 3 if color else 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", src, "-vf", f"fps={max(n - 0.5, 1) / d:.4f},scale={fw}:{fh}",
                          "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24" if color else "gray", "-"], capture_output=True).stdout
    k = len(raw) // (fw * fh * ch)
    arr = np.frombuffer(raw[: k * fw * fh * ch], np.uint8)
    return arr.reshape((k, fh, fw, 3) if color else (k, fh, fw)), fw / info["w"]


def main_box(fc, a, b, W):
    """median box of the biggest face in [a, b] (faces.json samples) or None"""
    bs = [max(fs, key=lambda f: f[2]) for t, fs in fc.get("samples", []) if a - 0.25 <= t <= b + 0.25 and fs]
    bs = [f for f in bs if f[2] > W * 0.045]
    if not bs:
        return None
    med = lambda v: sorted(v)[len(v) // 2]
    return [med([f[i] for f in bs]) for i in range(4)]


def look_dir(src, info, a, b, box):
    """where a face looks: -1 = toward image-left, +1 = toward image-right, 0 = camera / unsure. OpenCV's profile cascade finds faces
    turned to image-left; on the mirrored frame it finds faces turned to image-right (3/4 views count). Votes over 3 frames."""
    import cv2
    from studio import cvsafe
    prof = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_profileface.xml"))
    if prof is None:                                    # the face model did not load (non-English folder, bug 2026-11-12): unsure
        return 0
    fr, k = _frames(src, info, a + 0.1, max(b - 0.1, a + 0.3), n=3, fw=info["w"])
    x, y, w, h = box
    x0, x1 = int(max(0, x - w * 0.6)), int(min(info["w"], x + w * 1.6)); y0, y1 = int(max(0, y - h * 0.4)), int(min(info["h"], y + h * 1.4))
    votes = 0
    for im in fr:
        c = cv2.equalizeHist(im[y0:y1, x0:x1])
        ms = (int(w * 0.5), int(w * 0.5))
        L = len(prof.detectMultiScale(c, 1.1, 4, minSize=ms)); R = len(prof.detectMultiScale(cv2.flip(c, 1), 1.1, 4, minSize=ms))
        votes += (L > 0 and not R) * -1 + (R > 0 and not L) * 1
    return -1 if votes <= -2 else (1 if votes >= 2 else 0)


def lead_cx(box, d, cw, k=0.1):
    """crop centre that gives a profile face lead room: the face at 40 % of the crop width when it looks right (60 % when left), but the
    back of the head (the face box + 30 % of its width: a profile box stops at the ear) always stays inside the crop - a tight close-up
    keeps the centred crop"""
    x, y, w, h = box; fcx = x + w / 2
    if d > 0:
        return max(fcx, min(fcx + k * cw, x - 0.3 * w + cw / 2))
    if d < 0:
        return min(fcx, max(fcx - k * cw, x + 1.3 * w - cw / 2))
    return fcx


def banners(src, info, a, b):
    """burnt-in lower thirds / name banners in [a, b]: static (still over ~1.6 s), dense in edges (text), wide (> 30 % of the frame), in the
    lower 40 % -> [{"x0", "x1", "y0", "y1" (source px), "t0", "t1" (seconds from a)}]"""
    import cv2, numpy as np
    d = b - a
    if d < 1.2:
        return []
    n = int(min(24, max(3, d / 0.8 + 1)))
    fr, k = _frames(src, info, a, b, n=n)
    if len(fr) < 3:
        return []
    fh, fw = fr.shape[1:]; top = int(fh * 0.6); step = d / max(len(fr) - 1, 1)
    hits = []
    for i in range(len(fr) - 2):
        st = fr[i:i + 3].astype(np.int16)
        m = ((st.max(0) - st.min(0)) < 10) & (cv2.Canny(fr[i + 1], 80, 200) > 0)
        rows = m[top:].mean(1)
        on = np.where(rows > 0.10)[0]
        if len(on) < fh * 0.025:
            continue
        y0, y1 = on.min() + top, on.max() + top
        cols = np.convolve(m[y0:y1 + 1].mean(0), np.ones(9) / 9, "same")
        cs = np.where(cols > 0.04)[0]
        if len(cs) == 0 or cs.max() - cs.min() < fw * 0.3:
            continue
        hits.append((i * step, (i + 2) * step, y0, y1, cs.min(), cs.max()))
    if not hits:
        return []
    med = lambda v: sorted(v)[len(v) // 2]
    return [{"x0": int(max(0, min(h[4] for h in hits) / k - 8)), "x1": int(min(info["w"], max(h[5] for h in hits) / k + 8)),
             "y0": int(max(0, med([h[2] for h in hits]) / k - 6)), "y1": int(min(info["h"], med([h[3] for h in hits]) / k + 6)),
             "t0": round(max(0.0, min(h[0] for h in hits) - 1.0), 2), "t1": round(min(d, max(h[1] for h in hits) + 1.3), 2)}]   # + its animate in / out


_SHOT_CACHE = {}


def shot_of(fc, t, dur=1e9):
    cs = [0.0] + list(fc.get("cuts", [])) + [dur]
    for i in range(len(cs) - 1):
        if cs[i] <= t < cs[i + 1]:
            return cs[i], cs[i + 1]
    return cs[-2], cs[-1]


def shot_look(src, info, fc, a, b):
    """(face box, look) for the camera SHOT around [a, b] (between the source's cuts), cached: every jump-cut piece of one shot gets the
    same crop (a per-piece decision flipped lead room left / right inside one shot)"""
    s0, s1 = shot_of(fc, (a + b) / 2, info.get("duration", 1e9))
    key = (src, round(s0, 2), round(s1, 2))
    if key not in _SHOT_CACHE:
        m = (a + b) / 2; lo, hi = max(s0 + 0.1, m - 6), min(s1 - 0.1, m + 6)
        box = main_box(fc, lo, hi, info["w"])
        d = 0
        if box and box[2] > info["w"] * 0.08:
            import cv2
            from studio import cvsafe
            prof = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_profileface.xml"))
            # (no face model - a non-English folder, bug 2026-11-12: no frames, no votes, the look stays 0 = camera / unsure)
            fr, k = _frames(src, info, lo, hi, n=5, fw=info["w"]) if prof is not None else ([], 1)
            x, y, w, h = box
            x0, x1 = int(max(0, x - w * 0.6)), int(min(info["w"], x + w * 1.6)); y0, y1 = int(max(0, y - h * 0.4)), int(min(info["h"], y + h * 1.4))
            votes = 0
            for im in fr:
                c = cv2.equalizeHist(im[y0:y1, x0:x1]); ms = (int(w * 0.5), int(w * 0.5))
                L = len(prof.detectMultiScale(c, 1.1, 4, minSize=ms)); R = len(prof.detectMultiScale(cv2.flip(c, 1), 1.1, 4, minSize=ms))
                votes += (L > 0 and not R) * -1 + (R > 0 and not L) * 1
            d = -1 if votes <= -3 else (1 if votes >= 3 else 0)
        _SHOT_CACHE[key] = (box, d)
    return _SHOT_CACHE[key]


def crop_care(src, info, fc, a, b, fr, layout, aspect=None):
    """single close-up crops: lead room in front of a profile face (full 9:16 only; decided once per camera shot) and never a sliced
    name banner (move the crop so the banner fits, else blur it) -> fr with cx / look / blur"""
    if fr.get("type") != "single" or layout not in ("full", "window"):
        return fr
    W, H = info["w"], info["h"]
    cw = H * 9 / 16 if layout == "full" else min(W, H * (aspect or WIN["w"] / WIN["h"]))
    if cw >= W - 2:
        return fr
    fr = dict(fr)
    sbox, d = shot_look(src, info, fc, a, b)            # the look direction: once per camera shot
    box = main_box(fc, a, b, W) or sbox                  # the face position: per piece (follows a lean)
    if box and layout == "full" and box[2] > W * 0.08 and d:
        fr["cx"] = lead_cx(box, d, cw); fr["look"] = d
    s0, s1 = shot_of(fc, (a + b) / 2, info.get("duration", 1e9))
    CH = 16.0                                            # analysed in 16 s chunks of the camera shot, cached (a banner outlives the jump-cut
    found = []                                           # pieces; a long take is too long for one 0.8 s-step scan)
    for kk in range(int(max(0, a - s0) // CH), int(max(0, b - s0) // CH) + 1):
        c0, c1 = s0 + kk * CH, min(s1, s0 + (kk + 1) * CH + 1.6)
        key = ("bn", src, round(s0, 2), kk)
        if key not in _SHOT_CACHE:
            _SHOT_CACHE[key] = [dict(x, t0=x["t0"] + c0 + 0.05, t1=x["t1"] + c0 + 0.05) for x in banners(src, info, c0 + 0.05, c1 - 0.05)]
        found += _SHOT_CACHE[key]
    bns = [dict(x, t0=round(max(0.0, x["t0"] - a), 2), t1=round(min(b - a, x["t1"] - a), 2)) for x in found if x["t0"] < b and x["t1"] > a]
    for bn in bns:
        x0 = min(max(fr["cx"] - cw / 2, 0), W - cw)
        if bn["x0"] >= x0 - W * 0.015 and bn["x1"] <= x0 + cw + W * 0.015:
            continue                                     # fully inside the crop: it reads
        if bn["x1"] - bn["x0"] <= cw * 0.98 and box:     # fits: slide the crop over it if the face stays whole
            nx = min(max(bn["x0"] - (cw - (bn["x1"] - bn["x0"])) / 2, 0), W - cw)
            if nx <= box[0] and nx + cw >= box[0] + box[2]:
                fr["cx"] = nx + cw / 2; fr.setdefault("notes", []).append("banner fitted"); continue
        fr.setdefault("blur", []).append([bn["x0"], bn["y0"], bn["x1"], bn["y1"], bn["t0"], bn["t1"]])
    return fr


def _blur_pre(fr):
    """filtergraph head that blurs burnt-in banners (source px, piece-relative times) before the crop -> (head, tail label) or ("", "")"""
    if not fr.get("blur"):
        return ""
    g, lab = "", "[0:v]"
    for j, (x0, y0, x1, y1, t0, t1) in enumerate(fr["blur"]):
        w, h = _even(x1 - x0), _even(y1 - y0)
        r = max(1, min(22, min(w, h) // 4 - 1))         # the chroma radius must stay < half the (half-size) chroma plane: a 64 px band crashed at 22
        g += (f"{lab}split=2[bz{j}a][bz{j}b];[bz{j}b]crop={w}:{h}:{_even(x0)}:{_even(y0)},boxblur={r}:3,eq=brightness=-0.06[bz{j}c];"
              f"[bz{j}a][bz{j}c]overlay={_even(x0)}:{_even(y0)}:enable='between(t,{t0:.2f},{t1:.2f})'[bz{j}];")
        lab = f"[bz{j}]"
    return g + lab


def vf_for(fr, info, layout, win=None):
    pre = _blur_pre(fr) if fr.get("type") == "single" else ""
    vf = _vf_for(fr, info, layout, win)
    return pre + vf if pre else vf


def _vf_for(fr, info, layout, win=None):
    W, H = info["w"], info["h"]
    if layout == "window":
        ww, wh = (win or WIN)["w"], (win or WIN)["h"]
        if fr["type"] == "letter":         # two people far apart: the whole frame, full width, on a dark blurred copy (inside the window)
            return (f"[0:v]split=2[f][g];[f]scale={ww}:{wh}:force_original_aspect_ratio=increase,crop={ww}:{wh},boxblur=24:3,eq=brightness=-0.18[bg];"
                    f"[g]scale={ww}:-2[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1")
        cw, ch = H * ww / wh, H
        if cw > W:
            cw, ch = W, W * wh / ww
        x0 = min(max(fr.get("cx", W / 2) - cw / 2, 0), W - cw)
        return f"crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even((H - ch) / 2)},scale={ww}:{wh},setsar=1"
    if layout == "wide":
        return f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1"
    if layout == "square":
        side = min(W, H); x0 = min(max(fr["cx"] - side / 2, 0), W - side)
        return f"crop={_even(side)}:{_even(side)}:{_even(x0)}:{_even((H - side) / 2)},scale=1080:1080,setsar=1"
    if fr["type"] == "speaker":           # the speaking face of a wide shot, cropped 9:16 around it + a slow push-in on the face (no letterbox)
        x, y, w, h = fr["box"]; n = max(int(fr.get("dur", 3.0) * 30), 2)
        ch = min(H, max(h * 4.6, H * 0.45)); cw = ch * 9 / 16
        if cw > W:
            cw = W; ch = cw * 16 / 9
        x0 = min(max(lead_cx(fr["box"], fr.get("look", 0), cw) - cw / 2, 0), W - cw); y0 = min(max(y + h / 2 - ch * 0.34, 0), H - ch)
        fx_ = (x + w / 2 - x0) / cw; fy_ = (y + h / 2 - y0) / ch           # the face inside the crop (0-1): the push-in centres on it
        return (f"fps=30,crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,"
                f"zoompan=z='1+0.10*on/{n}':d=1:x='(iw-iw/zoom)*{fx_:.3f}':y='(ih-ih/zoom)*{fy_:.3f}':s=1080x1920:fps=30,setsar=1")
    if fr["type"] == "letter":
        return ("[0:v]split=2[f][g];[f]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.12[bg];"
                "[g]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2-120,setsar=1")
    if fr["type"] == "split":
        parts = []
        for lab, f in (("a", fr["A"]), ("b", fr["B"])):
            ch = min(H, max(f[3] * 3.4, H * 0.55)); cw = ch * 1080 / 960
            if cw > W / 2 + 40:
                cw = W / 2 + 40; ch = cw * 960 / 1080
            cx = f[0] + f[2] / 2; cy = f[1] + f[3] * 0.62
            x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
            parts.append(f"[0:v]crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale=1080:960,setsar=1[{lab}]")
        return ";".join(parts) + ";[a][b]vstack=inputs=2"
    cw = H * 9 / 16; x0 = min(max(fr["cx"] - cw / 2, 0), W - cw)
    return f"crop={_even(cw)}:{_even(H)}:{_even(x0)}:0,scale=1080:1920,setsar=1"


ENC_ARGS = ["-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
VENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]


# ================================================================ frame-exact piece joins (no caption / A-V drift)
def frame_counts(durs, fps):
    """frames of each joined part from the ROUNDED CUMULATIVE boundaries (part k = round(B[k+1] * fps) - round(B[k] * fps)): every cut of
    the joined video sits within half a frame of the planned timeline (the sum of the durations) that captions / fx / words use.
    Encoding each piece with -t (b - a) + -r gave 1-2 extra frames per piece: captions ran 0.3-0.7 s ahead of the picture by the end of
    a 9-10 piece clip (measured 2026-10-22: podtest c2 1204 frames for 39.5 s, stream_prev talk 371 for 11.89 s)."""
    out, acc, prev = [], 0.0, 0
    for d in durs:
        acc += float(d); n = max(1, int(round(acc * fps)) - prev); out.append(n); prev += n
    return out


def _has_a(src):
    try:
        return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", src],
                                   capture_output=True, text=True).stdout.strip())
    except OSError:
        return False


def audio_part(src, a, d, dst, vol=1.0):
    """exactly d s of 48 kHz stereo PCM from source second a (src None / no audio = silence) -> dst .wav (sample-exact joins)"""
    if src:
        af = f"aresample=48000,apad=whole_dur={d:.4f}" + (f",volume={vol}" if vol != 1.0 else "")
        run(["ffmpeg", "-v", "error", "-y", *(["-ss", f"{a:.3f}"] if a > 0.0005 else []), "-t", f"{d:.4f}", "-i", src, "-vn", "-map", "0:a:0", "-af", af, "-ac", "2", "-ar", "48000",
             "-t", f"{d:.4f}", "-c:a", "pcm_s16le", dst])
    else:
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{d:.4f}", "-c:a", "pcm_s16le", dst])


def video_part(src, a, d, vf, n, fps, dst):
    """exactly n frames at fps of source [a, a + d] through the filtergraph vf (a plain chain or a [0:v]... graph) -> dst (no audio).
    The last frame is cloned when the source runs out (end of file): never a short piece."""
    g = (vf + "," if vf else "") + f"fps={fps},tpad=stop_mode=clone:stop_duration=2"
    cmd = ["ffmpeg", "-v", "error", "-y", *(["-ss", f"{a:.3f}"] if a > 0.0005 else []), "-t", f"{d + 1.0:.3f}", "-i", src]   # no "-ss 0": the
    cmd += (["-filter_complex", g + "[vout]", "-map", "[vout]"] if (";" in g or g.startswith("[")) else ["-vf", g])          # timeline words.json uses
    run(cmd + ["-an", "-frames:v", str(n)] + VENC + [dst])


def exact_file(f, d, n, fps, vdst, adst):
    """an already-cut part (outside footage, the end hold) -> exactly n frames + exactly d s of PCM (its own sound, silence if none)"""
    run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"fps={fps},tpad=stop_mode=clone:stop_duration=3", "-an", "-frames:v", str(n)] + VENC + [vdst])
    audio_part(f if _has_a(f) else None, 0.0, d, adst)


def join_exact(vfiles, afiles, out, wd):
    """video-only parts (exact frame counts) + PCM parts (exact lengths) -> out (.mp4, h264 + AAC) + out .mp3 (the page's audio)"""
    lv, la, wav = os.path.join(wd, "list_v.txt"), os.path.join(wd, "list_a.txt"), os.path.join(wd, "joined.wav")
    open(lv, "w").write("".join(f"file '{os.path.abspath(f).replace(os.sep, '/')}'\n" for f in vfiles))
    open(la, "w").write("".join(f"file '{os.path.abspath(f).replace(os.sep, '/')}'\n" for f in afiles))
    vj = os.path.join(wd, "joined_v.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lv, "-c", "copy", vj])
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", la, "-c", "copy", wav])
    run(["ffmpeg", "-v", "error", "-y", "-i", vj, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-ac", "2", out])
    run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "libmp3lame", "-b:a", "192k", out[:-4] + ".mp3"])
    shutil.rmtree(wd, ignore_errors=True)                 # the parts (PCM + video pieces) are not needed any more (and would ship in hf_*)


def canvas_of(layout, win=None):
    """pixel size of the base video for a layout"""
    if layout == "window":
        return (win or WIN)["w"], (win or WIN)["h"]
    return {"wide": (1920, 1080), "square": (1080, 1080)}.get(layout, (1080, 1920))


def cut_external(src, start, dur, layout, out, win=None, fit=None, x=0.5, y=0.5, vol=0.0, size=None, fps=30):
    """footage that is NOT in the episode (payoff tail / cold-open head) -> a piece with the same size, fps and codecs as the
    episode pieces (silent audio unless vol > 0), so it joins the concat list. size / fps: the stream engine's canvas (3:4, 60 fps)"""
    from studio.shorts import fit_vf, _is_still, _has_audio
    w, h = size or canvas_of(layout, win)
    fit = fit or ("cover" if layout in ("window", "square", "wide") else "blur")
    still = _is_still(src)
    vf = fit_vf(src, fit, x, y, w, h)
    if not still:                         # letterboxed / pillarboxed takes (black bars burnt into the film): crop them away first
        o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{start:.3f}", "-t", f"{min(dur, 3):.3f}", "-i", src, "-vf", "cropdetect=24:2:0",
                            "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
        m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", o)
        if m:
            from studio.shorts import _wh
            sw, sh = _wh(src); cw_, ch_, cx_, cy_ = map(int, m[-1])
            if cw_ * ch_ < sw * sh * 0.94 and cw_ > sw * 0.3 and ch_ > sh * 0.3:
                vf = f"crop={cw_}:{ch_}:{cx_}:{cy_}," + vf
    inp = ["-loop", "1", "-t", f"{dur:.3f}", "-i", src] if still else ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", src]
    keep = vol and not still and _has_audio(src)
    aud = [] if keep else ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    afl = f";[0:a]volume={vol},afade=t=in:d=0.05,afade=t=out:st={max(dur - 0.08, 0):.3f}:d=0.08[aout]" if keep else ""
    zoom = (f",zoompan=z='min(zoom+0.0008,1.12)':d=1:s={w}x{h}:fps={fps}" if still else "")
    enc_ = ENC_ARGS if fps == 30 else [str(fps) if i and ENC_ARGS[i - 1] == "-r" else v for i, v in enumerate(ENC_ARGS)]
    run(["ffmpeg", "-v", "error", "-y", *inp, *aud, "-filter_complex", f"[0:v]{vf}{zoom},fps={fps},format=yuv420p[vout]{afl}", "-map", "[vout]",
         "-map", "[aout]" if keep else "1:a", "-t", f"{dur:.3f}", *enc_, out])
    if not still:
        try:
            from studio.shorts import dirty_times
            bad = dirty_times(out, dur)
            if bad:
                print(f"[clipper] WARNING {os.path.basename(src)} @ {start}: source cut / black at +{bad} s - pick another start")
        except Exception as e:
            print("[clipper] cut check skipped:", str(e)[:80])


def cut_pieces(slug, pieces, layout, out, win=None, head=None, tail=None, care_off=False):
    """render every (a, b) piece with its framing (+ outside footage head / tail) and join them -> out (video + audio).
    Close-ups get crop_care (lead room for profile faces, name banners never sliced) unless care_off."""
    src = source(slug); info = jl(P(slug, "info.json")); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    wd = os.path.join(os.path.dirname(out), "work_" + os.path.splitext(os.path.basename(out))[0]); shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    frames = []
    aspect = (win or WIN)["w"] / (win or WIN)["h"]
    ext = lambda items, tag: [(media_path(slug, it["src"]), float(it.get("start", 0)), float(it["dur"]), it, os.path.join(wd, f"{tag}{j:02d}.mp4"))
                              for j, it in enumerate(items or [])]
    hx, tx = ext(head, "h"), ext(tail, "t")
    N = frame_counts([d for _, _, d, _, _ in hx] + [b - a for a, b in pieces] + [d for _, _, d, _, _ in tx], 30)   # frame-exact joins
    vfiles, afiles, k = [], [], 0
    has_a = _has_a(src)

    def put_ext(s, st0, d, it, f):
        nonlocal k
        cut_external(s, st0, d, layout, f, win, it.get("fit"), it.get("x", 0.5), it.get("y", 0.5), it.get("vol", 0))
        vfiles.append(f[:-4] + "_v.mp4"); afiles.append(f[:-4] + "_a.wav"); exact_file(f, d, N[k], 30, vfiles[-1], afiles[-1]); k += 1
    for s, st0, d, it, f in hx:
        put_ext(s, st0, d, it, f)
    for i, (a, b) in enumerate(pieces):
        fr = framing(fc, info, a, b, "full" if layout == "wide" else layout, aspect) if layout != "wide" else {"type": "wide"}
        if fr["type"] == "letter" and layout == "full":     # wide table shot: crop to whoever speaks (letterbox only when no face is found)
            sp = speaker_face(src, info, fc, a, b)
            if sp:
                fr = {"type": "speaker", "box": sp[0], "conf": sp[1], "dur": b - a, "look": look_dir(src, info, a, b, sp[0])}
                print(f"[clipper]   wide shot {a:.1f}-{b:.1f}: speaker crop at x {sp[0][0] + sp[0][2] / 2:.0f} (confidence {sp[1]}x)"
                      + (f", looks {'right' if fr['look'] > 0 else 'left'}: lead room" if fr["look"] else ""))
        elif layout in ("full", "window") and not care_off:
            fr = crop_care(src, info, fc, a, b, fr, layout, aspect)
            if fr.get("look") or fr.get("blur") or fr.get("notes"):
                print(f"[clipper]   {a:.1f}-{b:.1f}: " + ", ".join(
                    ([f"looks {'right' if fr['look'] > 0 else 'left'} -> lead room (crop x {fr['cx']:.0f})"] if fr.get("look") else [])
                    + [f"name banner blurred y {bz[1]}-{bz[3]} at +{bz[4]}-{bz[5]} s" for bz in fr.get("blur", [])] + fr.get("notes", [])))
        if i == 0 and fr["type"] in ("letter", "wide") and layout == "full":
            print(f"[clipper] WARNING: the clip OPENS on a letterboxed wide shot ({a:.1f}-{b:.1f}) - frame 1 must be a face close-up or a "
                  f"strong cutaway: move the start, or put a broll fx on the first 1-2 s")
        frames.append(fr)
        vf = vf_for(fr, info, layout, win)
        f = os.path.join(wd, f"p{i:03d}")
        video_part(src, a, b - a, vf, N[k], 30, f + ".mp4"); audio_part(src if has_a else None, a, b - a, f + ".wav")
        vfiles.append(f + ".mp4"); afiles.append(f + ".wav"); k += 1
    for s, st0, d, it, f in tx:
        put_ext(s, st0, d, it, f)
    join_exact(vfiles, afiles, out, wd)
    return frames


def remap(words, pieces):
    """source word times -> output timeline of the joined pieces"""
    out, o = [], 0.0
    for a, b in pieces:
        for w in words:
            if a - 0.02 <= w["s"] < b:
                out.append({"w": w["w"], "s": round(w["s"] - a + o, 3), "e": round(min(w["e"], b) - a + o, 3)})
        o += b - a
    return out, o


def _abs(v):
    """repo-relative media paths in fx params -> absolute (any depth)"""
    if isinstance(v, dict):
        return {k: _abs(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_abs(x) for x in v]
    if isinstance(v, str) and re.search(r"\.(jpe?g|png|webp|mp4|mov|webm)$", v, re.I) and not os.path.isabs(v):
        return os.path.join(ROOT, v)
    return v


def media_path(slug, p):
    """a media path in clips.json: absolute, repo-relative or relative to the project folder"""
    if os.path.isabs(p):
        return p
    return os.path.join(ROOT, p) if os.path.exists(os.path.join(ROOT, p)) or not os.path.exists(P(slug, p)) else P(slug, p)


def to_out(pieces, t, snap=None):
    """a source time -> its time in the joined clip (None if that moment was cut out). snap "next" / "prev": a time inside a removed
    pause (between two kept pieces) snaps to the next piece's start / the previous piece's end instead of None (fx ends in a pause)"""
    o = 0.0
    if snap == "next" and pieces and pieces[0][0] - 1.5 <= t < pieces[0][0] - 0.15:
        return 0.0                                 # an fx that starts just before the clip (its trimmed lead-in / first pause): the clip's start
    for k, (a, b) in enumerate(pieces):
        if a - 0.15 <= t <= b + 0.15:
            return o + min(max(t - a, 0), b - a)
        if snap and k + 1 < len(pieces) and b < t < pieces[k + 1][0]:
            return o + (b - a)                     # the joint: end of the kept piece before = start of the one after
        o += b - a
    if snap == "prev" and pieces and pieces[-1][1] + 0.15 < t <= pieces[-1][1] + 1.5:
        return o                                   # ends just after the clip: its end
    return None


# ================================================================ composition
def _groups(words, mode, n):
    out, cur = [], []
    for w in words:
        cur.append(w)
        end = w["w"][-1:] in ".?!,;:"
        if mode == "word" or len(cur) >= n or (end and mode != "word" and len(cur) >= 2) or (end and w["w"][-1:] in ".?!"):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def captions(words, st, emph, total, y):
    cap = st["caption"]; mode = cap.get("mode", "group"); n = cap.get("words", 3); up = cap.get("upper", False)
    anim = cap.get("anim", "pop")                    # "pop" (group scale pop) | "none" (quiet: the words just appear)
    gs = _groups(words, mode, n); emset = {e.lower().strip(".,!?'\"") for e in (emph or [])}
    els, js = [], []
    for g_i, g in enumerate(gs):
        a = g[0]["s"] - 0.04
        b = (gs[g_i + 1][0]["s"] - 0.04) if g_i + 1 < len(gs) else min(total, g[-1]["e"] + 0.6)
        b = min(b, g[-1]["e"] + 1.2)
        ws = ""
        for k, w in enumerate(g):
            t = w["w"].strip()
            if up:
                t = t.upper()
            if mode in ("group", "word"):
                t = re.sub(r"[.,;:]+$", "", t)
            base = "cw em" if (w["w"].lower().strip(".,!?'\"") in emset or re.search(r"\d", w["w"])) else "cw"
            ws += f'<span class="{base} w{k}" data-b="{base}">{esc(t)}</span> '
        gid = f"g{g_i}"
        els.append(f'<div class="cg {gid}" style="opacity:0">{ws.strip()}</div>')
        js.append(f'tl.set(".{gid}",{{opacity:1}},{a:.3f});tl.set(".{gid}",{{opacity:0}},{b:.3f});')
        if mode in ("group", "word") and anim != "none":
            js.append(f'tl.fromTo(".{gid}",{{scale:.78}},{{scale:1,duration:0.13,ease:"back.out(2.4)"}},{a:.3f});')
        for k, w in enumerate(g):
            base = "cw em" if (w["w"].lower().strip(".,!?'\"") in emset or re.search(r"\d", w["w"])) else "cw"
            off = (g[k + 1]["s"] if k + 1 < len(g) else b) - 0.02
            js.append(f'tl.set(".{gid} .w{k}",{{attr:{{class:"{base} w{k} on"}}}},{w["s"]:.3f});tl.set(".{gid} .w{k}",{{attr:{{class:"{base} w{k}"}}}},{off:.3f});')
            if (st.get("id") == "pop" or cap.get("word_pop")) and anim != "none":
                js.append(f'tl.fromTo(".{gid} .w{k}",{{scale:1}},{{scale:1.14,duration:0.08,yoyo:true,repeat:1}},{w["s"]:.3f});')
    return f'<div class="cap" style="top:{y}px">{"".join(els)}</div>', js


def hook_html(title, style=""):
    """headline markup: **x** = bold, *x* = accent (<em>), | = line break"""
    if not title:
        return ""
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(title))
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    t = re.sub(r"\s*\|\s*", "<br>", t)
    sty = f' style="{style}"' if style else ""
    return f'<div class="hook"{sty}><span>{t}</span></div>'


def faces_css(st):
    out = ""
    for fam, f, w in st.get("faces", []):
        out += f"@font-face{{font-family:'{fam}';src:url('fonts/{f}');font-weight:{w}}}"
    return out


def page(hf, st, w, h, total, els, js, wide=False, fps=None):
    os.makedirs(os.path.join(hf, "fonts"), exist_ok=True)
    for fam, f, wt in st.get("faces", []):
        if os.path.exists(os.path.join(FONTS, f)):
            shutil.copy(os.path.join(FONTS, f), os.path.join(hf, "fonts", f))
        elif st.get("user"):
            from studio import user_styles as U
            for cand in glob.glob(os.path.join(U.DIR, st["id"], "**", f), recursive=True):
                shutil.copy(cand, os.path.join(hf, "fonts", f)); break
    css = ("*{margin:0;padding:0;box-sizing:border-box}body{background:#000;overflow:hidden}"
           f"#root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:#000}}.clip{{position:absolute}}"
           ".vid{position:absolute;inset:0;overflow:hidden}.vid video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}"
           ".flash{position:absolute;inset:0;background:#fff;opacity:0}"
           ".win{position:absolute;overflow:hidden;background:#000}.win video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}"
           + faces_css(st) + st["css"] + (st.get("css_wide", "") if wide else ""))
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={w}, height={h}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{css}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{w}" data-height="{h}"{f' data-fps="{int(fps)}"' if fps else ''}>
{chr(10).join(els)}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["main"] = tl;
</script></body></html>"""
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(html)


def sfx(hf, els, t, kind, vol=0.35, n=[0], mix=None):
    """a sound effect: an <audio> clip, or (mix = a list) collected for the music mix (file, t, vol)"""
    if not kind:
        return
    fs = sorted(glob.glob(os.path.join(SFX, f"{kind}-*.wav")))
    if not fs:
        return
    n[0] += 1; f = fs[n[0] % len(fs)]
    if mix is not None:
        mix.append((f, max(t, 0), vol)); return
    os.makedirs(os.path.join(hf, "sfx"), exist_ok=True); shutil.copy(f, os.path.join(hf, "sfx", os.path.basename(f)))
    els.append(f'<audio id="sx{n[0]}" class="clip" data-start="{max(t, 0):.3f}" data-duration="1.2" data-track-index="{40 + n[0] % 10}" '
               f'src="sfx/{os.path.basename(f)}" data-volume="{vol}"></audio>')


def fixed_words(slug, c=None):
    """words.json with the transcript fixes of clips.json ("fix": {"Thorough,": "orbit,", ...}, matched case-insensitively);
    a short's own "fix" applies to that short only (on top of the file's)"""
    W = jl(P(slug, "words.json"))["words"]
    fx = {k.lower(): v for k, v in (jl(P(slug, "clips.json"), {}).get("fix") or {}).items()}
    fx.update({k.lower(): v for k, v in ((c or {}).get("fix") or {}).items()})
    return [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in W] if fx else W


MUSIC_DEFAULT = {"bed_db": -24, "tail_db": -10, "fade_out": 1.2, "bpm": 92, "ramp": 0.8}


def _sfx_kind(st, key, default):
    """style sfx: {"start": "whoosh"|None, "broll": "whoosh"|None} (old key "broll_sfx" too); missing = today's whooshes"""
    if os.environ.get("RONA_NO_AUTO_SFX"):                # sound-design agent mode
        return None
    s = st.get("sfx")
    if isinstance(s, dict) and key in s:
        return s[key]
    if key == "broll" and "broll_sfx" in st:
        return st["broll_sfx"]
    return default


class _Dev:
    """the minimal Builder interface studio/shortstyles devices need (arrow, ring, label, glow, emoji, flash, colorwash)"""
    def __init__(self, hf, els, js, sfx_fn):
        self.hf, self.els, self.js, self.n, self._sfx = hf, els, js, 0, sfx_fn
        self.caps_off = []

    def uid(self, p="d"):
        self.n += 1
        return f"cx{p}{self.n}"

    def media(self, src):
        self.n += 1; name = f"dv{self.n}_{os.path.basename(src)}".replace(" ", "_")
        shutil.copy(src, os.path.join(self.hf, "media", name))
        return "media/" + name

    def sfx(self, t, kind, vol=0.25):
        self._sfx(t, kind, vol)

    def hide_caps(self, a, b):
        self.caps_off.append((a, b))

    def punch(self, t, scale=1.12, shake=False):
        self.js.append(f'tl.fromTo("#vw",{{scale:1}},{{scale:{scale},duration:0.12,ease:"power3.out"}},{t:.3f});tl.set("#vw",{{scale:1}},{t + 0.6:.3f});')


def _music_file(slug, sel, hf, total, drop, mood, bpm):
    """library/music (mood in the file name) if present, else an original generated bed (studio.shorts gen_bed)"""
    from studio.shorts import gen_bed, MUSIC
    if sel == "auto":
        fs = sorted(glob.glob(os.path.join(MUSIC, "*.mp3")) + glob.glob(os.path.join(MUSIC, "*.wav")))
        if fs:
            hit = [f for f in fs if mood and mood.lower() in os.path.basename(f).lower()]
            return (hit or fs)[sum(map(ord, slug)) % len(hit or fs)]
        sel = "gen"
    if sel == "gen":
        return gen_bed(os.path.join(hf, "media", "bed.mp3"), total + 0.5, drop, bpm=bpm)
    return media_path(slug, sel)


STRICT = False                                        # --strict: the density guard trims the lowest-value fx


def fx_full(fx, st):
    """a full-screen fx (covers the speaker): b-roll, or a style device that hides the captions (not "over": true)"""
    if fx["type"] == "broll":
        return True
    return fx["type"] in st.get("devices", {}) and fx["type"] in st.get("hide_captions_on", []) and fx["type"] != "cards" and not fx.get("over")


def fx_density(slug, c, st, pieces, h0, total, cj=None, strict=None):
    """studio/density.py on a short's fx (output times): graphics / b-roll / face %, WARNINGs; --strict (or "density": {"strict": true}
    in clips.json or the short) -> the set of fx indices to drop (numbers + the hook stay, b-roll never goes). Report out/density_<id>.json"""
    from studio import density as DG
    if strict is None:
        strict = STRICT or os.environ.get("RONA_DENSITY_STRICT") == "1"
    L = DG.limits(P(slug), cj or {}, c, strict=strict)
    beats = []
    for k, fx in enumerate(c.get("fx", [])):
        oa, ob = to_out(pieces, fx["a"], "next"), to_out(pieces, fx["b"], "prev")
        if oa is None or ob is None or ob - oa < 0.3 or fx["type"] == "subline":     # subline = a caption line, not a graphic
            continue
        foot = fx["type"] in ("react", "split", "photo_top")              # footage (the listener, a photo / b-roll half), not graphics
        beats.append(dict(fx, k=k, t=round(oa + h0, 3), e=round(ob + h0, 3), full=foot or fx_full(fx, st), **({"kind": "broll"} if foot else {})))
    os.makedirs(P(slug, "out"), exist_ok=True)
    _, removed, _, _ = DG.guard(c["id"], beats, total, L, out=P(slug, "out", f"density_{c['id']}.json"))
    return {b["k"] for b in removed}


def density(slug, ids=None):
    """the density guard alone (no cut / render) for the shorts in clips.json"""
    from studio import clipstyles
    cj = jl(P(slug, "clips.json")) or sys.exit("no clips.json")
    W = fixed_words(slug); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    for c in cj.get("shorts", []):
        if ids and c["id"] not in ids:
            continue
        st = clipstyles.get(c.get("style") or cj.get("style", "pop"))
        if st.get("layout") == "stream":                   # stream styles: their own pause cutting + graphic set (studio/streamclips.py)
            from studio import streamclips as SC
            st = SC.merge(st, (st.get("variants", {}).get(c.get("variant")) or {}).get("set")) if c.get("variant") else st
            Ws = SC.stream_words(slug, c, st)
            pieces = SC.stream_pieces(slug, Ws, c, fc, st)
            h0 = round(sum(float(x["dur"]) for x in c.get("head") or []), 3)
            hold = float(c.get("end_hold", st.get("end_hold", 0))) if c.get("end", st.get("end")) in ("hold", "verdict") else 0
            total = h0 + sum(b - a for a, b in pieces) + sum(float(x["dur"]) for x in c.get("tail") or []) + hold
            SC._density(slug, c, st, pieces, h0, total - hold, total, cj)
            continue
        Wc = fixed_words(slug, c) if c.get("fix") else W
        pieces = pieces_of(Wc, c, fc, st)
        h0 = round(sum(float(x["dur"]) for x in c.get("head") or []), 3)
        total = h0 + sum(b - a for a, b in pieces) + sum(float(x["dur"]) for x in c.get("tail") or [])
        fx_density(slug, c, st, pieces, h0, total, cj)


# ================================================================ engine fx (every style): react, split, photo_top, subline
ENGINE_FX = ("react", "split", "photo_top", "subline", "talkfx")    # talkfx = studio/talkfx (pre-rendered in build_short)


def _face_y(f, t, h=1920):
    """y (px) of the biggest face in frame t of a rendered 1080x1920 file (frontal, then profile both ways); None if none"""
    import cv2, numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=540:960", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True).stdout
    if len(raw) < 540 * 960:
        return None
    im = cv2.equalizeHist(np.frombuffer(raw[:540 * 960], np.uint8).reshape(960, 540))
    from studio import cvsafe
    for name in ("haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml"):
        cc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, name))
        if cc is None:                                  # did not load (a non-English folder, bug 2026-11-12): no face height
            continue
        bs = list(cc.detectMultiScale(im, 1.1, 5, minSize=(60, 60)))
        if not bs and "profile" in name:
            bs = list(cc.detectMultiScale(cv2.flip(im, 1), 1.1, 5, minSize=(60, 60)))
        if bs:
            x, y, w, hh = max(bs, key=lambda b: b[2])
            return (y + hh / 2) * h / 960
    return None


def _half(src_mp4, t0, d, dst, face_t=None):
    """the 1080x960 half of a 1080x1920 clip around the face (split screens): cut [t0, t0 + d], crop on the face's height"""
    fy = _face_y(src_mp4, (face_t if face_t is not None else t0 + d / 2))
    y0 = int(min(max((fy or 760) - 430, 0), 960)) // 2 * 2
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{d + 0.1:.3f}", "-i", src_mp4, "-an", "-vf",
         f"crop=1080:960:0:{y0},setsar=1,tpad=stop_mode=clone:stop_duration=0.5", "-t", f"{d + 0.1:.3f}", "-r", "30", "-c:v", "libx264", "-crf", "18",
         "-pix_fmt", "yuv420p", dst])


def _half_src(ctx, oa, d, dst):
    """the speaker's 1080x960 half for a split, cut from the SOURCE (a 9:8 crop of a 16:9 frame is twice as wide as the 9:16 one: head
    and shoulders instead of a forehead-cut face) over output [oa, oa + d] -> dst; falls back to the base crop"""
    info, fc, src, pieces = ctx["info"], ctx["fc"], ctx["src"], ctx["pieces"]
    W, H = info["w"], info["h"]
    rng, o = [], ctx.get("h0", 0.0)
    for a, b in pieces:
        lo, hi = max(oa, o), min(oa + d, o + b - a)
        if hi - lo > 0.02:
            rng.append((a + lo - o, a + hi - o))
        o += b - a
    if not rng:
        return _half(ctx["base"], oa, d, dst)
    ch = H; cw = ch * 1080 / 960
    if cw > W:
        cw, ch = W, W * 960 / 1080
    parts = []
    for j, (a, b) in enumerate(rng):
        box = main_box(fc, a, b, W)
        sp = None
        if box is None or framing(fc, info, a, b, "full")["type"] in ("letter", "split"):
            r = speaker_face(src, info, fc, a, b)
            box = r[0] if r else box
            if box is not None:                          # a wide shot: tighter around the speaker
                ch = min(H, box[3] * 3.2); cw = ch * 1080 / 960
        cx = (box[0] + box[2] / 2) if box else W / 2; cy = (box[1] + box[3] * 0.75) if box else H / 2
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        f = dst[:-4] + f"_{j}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src, "-an", "-vf",
             f"crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale=1080:960:flags=lanczos,setsar=1,fps=30", "-c:v", "libx264", "-crf", "18",
             "-pix_fmt", "yuv420p", f])
        parts.append(f)
    lst = dst[:-4] + "_list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(p).replace(os.sep, '/')}'\n" for p in parts))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "tpad=stop_mode=clone:stop_duration=0.5", "-t", f"{d + 0.1:.3f}",
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst])


def _still_or_clip(src, d, dst, w, h, fx_=0.5, fy_=0.5, start=0.0, zoom=0.0012):
    """a b-roll file (photo: Ken Burns toward the focus; video: from `start`, last frame held if short) -> w x h mp4 of d s"""
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})*{fx_}:(ih-{h})*{fy_},setsar=1"
    if src.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", f"{d + 0.2:.2f}", "-vf", vf + f",zoompan=z='min(zoom+{zoom},1.15)':d=1:"
             f"x='(iw-iw/zoom)*{fx_}':y='(ih-ih/zoom)*{fy_}':s={w}x{h}:fps=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", dst])
    else:
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start}", "-i", src, "-t", f"{d + 0.2:.2f}", "-an", "-vf", vf + ",tpad=stop_mode=clone:stop_duration=3",
             "-t", f"{d + 0.2:.2f}", "-r", "30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst])


def _shots(fc, dur):
    cs = [0.0] + list(fc.get("cuts", [])) + [dur]
    return [(cs[i], cs[i + 1]) for i in range(len(cs) - 1)]


def _hist_at(src, info, t, box):
    import cv2, numpy as np
    W, H = info["w"], info["h"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       capture_output=True).stdout
    if len(r) < W * H * 3:
        return None
    img = np.frombuffer(r[:W * H * 3], np.uint8).reshape(H, W, 3)
    x, y, w, h = [int(v) for v in box]
    c = img[max(0, y - h // 4):min(H, y + h), max(0, x):min(W, x + w)]
    hh = cv2.calcHist([cv2.cvtColor(c, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 8, 8], [0, 180, 0, 256, 0, 256])
    return cv2.normalize(hh, hh).flatten()


def _mouth(src, info, box, a, d):
    """mouth motion of one face box over [a, a + d] (lower-face frame differences minus the eyes': talking > listening)"""
    import numpy as np
    fr, k = _frames(src, info, a, a + min(d, 3.0), n=16)
    if len(fr) < 3:
        return 0.0
    dif = np.abs(np.diff(fr.astype(np.int16), axis=0))
    x, y, w, h = [v * k for v in box]
    reg = lambda y0, y1: dif[:, int(y + h * y0):max(int(y + h * y0) + 1, int(y + h * y1)), int(x + w * .22):max(int(x + w * .22) + 1, int(x + w * .78))]
    return float(np.mean(np.clip(reg(0.62, 1.05).mean(axis=(1, 2)) - 0.8 * reg(0.18, 0.5).mean(axis=(1, 2)), 0, None)))


def auto_react(slug, info, fc, pieces, a, need, src, used=None):
    """a listener reaction for source time a: the nearest close-up shots (outside the clip's own pieces, +-150 s, 4 at most, shots in
    `used` last) of a DIFFERENT face than the one on screen at a (colour look), the quietest mouth first -> (source start, box) or None"""
    W = info["w"]; used = used if used is not None else []
    spk = main_box(fc, a - 0.5, a + 0.5, W)
    ref = _hist_at(src, info, a, spk) if spk else None
    cands = []
    shots = sorted(_shots(fc, info["duration"]), key=lambda s: (any(abs(s[0] - u) < 0.5 for u in used), abs((s[0] + s[1]) / 2 - a)))
    tried = 0
    for s0, s1 in shots:
        if s1 - s0 < need + 0.6 or abs((s0 + s1) / 2 - a) > 150:
            continue
        if any(s0 < pb + 0.5 and s1 > pa - 0.5 for pa, pb in pieces):
            continue
        if tried >= 4 or (cands and any(abs(s0 - u) < 0.5 for u in used)):
            break
        smp = [fs for t, fs in fc.get("samples", []) if s0 + 0.2 <= t <= s1 - 0.2]
        big = [max(fs, key=lambda f: f[2]) for fs in smp if fs and max(f[2] for f in fs) > W * 0.14]
        if len(big) < max(1, len(smp) * 0.7):
            continue
        med = lambda v: sorted(v)[len(v) // 2]
        box = [med([f[i] for f in big]) for i in range(4)]
        t0 = s0 + 0.3
        if ref is not None:
            import cv2
            h2 = _hist_at(src, info, t0 + need / 2, box)
            if h2 is not None and float(cv2.compareHist(ref, h2, cv2.HISTCMP_CORREL)) > 0.9:
                continue                                  # the same person as the speaker: not a reaction
        tried += 1
        # the quietest window of the shot (3 evenly spread)
        span = s1 - 0.3 - need - t0
        ts = [t0] if span < 0.5 else [t0 + span * f for f in (0.0, 0.5, 1.0)]
        best = min(((_mouth(src, info, box, t, need), t) for t in ts), default=(0, t0))
        cands.append((best[0] * 4 + abs(best[1] - a) / 60 + (3 if any(abs(s0 - u) < 0.5 for u in used) else 0), best[1], box, s0))
    if not cands:
        return None
    _, t, box, s0 = min(cands)
    used.append(s0)
    return round(t, 2), box


def react_file(slug, fx, need, dst, pieces, info, fc, src, a_src, used=None):
    """the listener's face for a react / split fx -> 1080x1920 mp4 (no audio). fx "from" = source start of the reaction footage
    (else auto_react; `used` = shots already used as reactions in this clip, picked last), "who": "left" | "right" | [x, y, w, h]
    picks a face in a two-shot / wide shot"""
    frm, who = fx.get("from"), fx.get("who")
    box = None
    if frm is None:
        r = auto_react(slug, info, fc, pieces, a_src, need, src, used)
        if not r:
            print(f"[clipper]   react at {a_src:.1f}: no listener close-up found - give it \"from\" (a source time) + \"who\""); return None
        frm, box = r
        print(f"[clipper]   react at {a_src:.1f}: listener footage from {frm:.1f} s (auto; set \"from\" to choose)")
    frm = float(frm)
    bad = [c for c in fc.get("cuts", []) if frm + 0.05 < c < frm + need - 0.05]
    if bad:
        print(f"[clipper]   WARNING react from {frm:.1f}: camera cut at {bad[0]:.2f} inside the reaction - move \"from\"")
    if who in ("left", "right"):                       # a single close-up has no left / right face: the normal close-up crop (lead room) is right
        fs = [f for t, ff in fc.get("samples", []) if frm - 0.25 <= t <= frm + need + 0.25 for f in ff if f[2] > info["w"] * 0.03]
        cxs = sorted(f[0] + f[2] / 2 for f in fs)
        if fs and cxs[-1] - cxs[0] < info["w"] * 0.15:
            print(f"[clipper]   react from {frm:.1f}: one face only (a close-up) - \"who\": \"{who}\" ignored, close-up crop with lead room")
            who = None
    if isinstance(who, list):
        fr = {"type": "speaker", "box": who, "dur": need}
    elif who in ("left", "right"):
        fs = [f for t, ff in fc.get("samples", []) if frm - 0.25 <= t <= frm + need + 0.25 for f in ff if f[2] > info["w"] * 0.03]
        if not fs:
            print(f"[clipper]   react from {frm:.1f}: no face there"); return None
        f0 = (min if who == "left" else max)(fs, key=lambda f: f[0] + f[2] / 2)
        same = [f for f in fs if abs((f[0] + f[2] / 2) - (f0[0] + f0[2] / 2)) < info["w"] * 0.07]
        med = lambda v: sorted(v)[len(v) // 2]
        fr = {"type": "speaker", "box": [med([f[i] for f in same]) for i in range(4)], "dur": need}
    else:
        fr = framing(fc, info, frm, frm + need, "full")
        if fr["type"] in ("letter", "split"):
            box = box or main_box(fc, frm, frm + need, info["w"])
            fr = {"type": "speaker", "box": box, "dur": need} if box else fr
        else:
            fr = crop_care(src, info, fc, frm, frm + need, fr, "full")
    if fr["type"] == "speaker":
        fr["look"] = look_dir(src, info, frm, frm + need, fr["box"])
    vf = vf_for(fr, info, "full")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{frm:.3f}", "-t", f"{need + 0.15:.3f}", "-i", src, "-an"]
    cmd += (["-filter_complex", vf + "[vout]", "-map", "[vout]"] if ";" in vf else ["-vf", vf])
    run(cmd + ["-r", "30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst])
    return frm


def engine_fx(slug, c, st, fx, k, oa, ob, hf, els, js, ctx):
    """react / split / photo_top / subline on output times [oa, ob] -> label for the sheet (or None when skipped)"""
    d = ob - oa; t = fx["type"]; media = os.path.join(hf, "media")
    if t == "talkfx":                                  # rendered once per window by build_short (studio/talkfx/engine.py)
        if "tfx" not in ctx:                           # a build that never renders talkfx (stream clip styles): say so, never silently
            print(f"[talkfx] {c.get('id')}: fx {k} ({fx.get('fx')}) - talking-head effects are not available in this clip style "
                  f"(stream / square / window layouts) - skipped; use a full-frame podcast clip style")
            return None
        r = ctx["tfx"].get(k)
        if not r:
            return None
        els.append(r["html"])
        for a_, b_ in r["caps_off"]:
            js.append(f'tl.set(".cap",{{opacity:0}},{a_:.3f});tl.set(".cap",{{opacity:1}},{b_:.3f});')
        return r["label"]
    if t == "subline":
        txt = str(fx.get("text", "")).strip()
        if not txt:
            return None
        if not txt.startswith("("):
            txt = f"({txt})"
        y = ctx["cap_y"] + st.get("subline_dy", 150)
        if any(sa <= oa < sb for sa, sb in ctx["splits"]):
            y = st.get("seam_cap_top", 905) + st.get("subline_dy", 150)
        els.append(f'<div class="clip subl" id="sl{k}" style="top:{y}px" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="18">{esc(txt)}</div>')
        js.append(f'tl.fromTo("#sl{k}",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.2}},{oa:.3f});')
        ctx["fonts"].add("sub")
        return "subline " + txt[:20]
    if t == "react":
        dst = os.path.join(media, f"rx{k}.mp4")
        frm = react_file(slug, fx, d, dst, ctx["pieces"], ctx["info"], ctx["fc"], ctx["src"], fx["a"], ctx["react_used"])
        if frm is None:
            return None
        els.append(f'<div class="clip vid" style="z-index:8" id="rxw{k}" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="13"><video id="rx{k}" class="clip" '
                   f'data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="14" muted playsinline src="media/rx{k}.mp4" data-volume="0"></video></div>')
        pz = fx.get("punch", st.get("react_punch"))
        if pz:
            js.append(f'tl.fromTo("#rxw{k}",{{scale:1}},{{scale:{float(pz) if pz is not True else 1.15},duration:{d:.3f},ease:"power2.out"}},{oa:.3f});')
        return f"react ({frm:.1f})"
    # split / photo_top: two halves of 960 px, the captions on the seam
    top, bot = os.path.join(media, f"sp{k}_t.mp4"), os.path.join(media, f"sp{k}_b.mp4")
    spk_half = lambda dst: _half_src(ctx, oa, d, dst)
    if t == "photo_top":
        src = media_path(slug, fx["src"])
        _still_or_clip(src, d, top, 1080, 960, float(fx.get("x", 0.5)), float(fx.get("y", 0.3)), fx.get("start", 0), zoom=0.0009)
        spk_half(bot); label = "photo_top " + (fx.get("label") or os.path.basename(src))[:18]
    else:
        spk_half(top)
        other = fx.get("bottom") or fx.get("src")
        if other and other not in ("react", "listener"):
            src = media_path(slug, other)
            _still_or_clip(src, d, bot, 1080, 960, float(fx.get("x", 0.5)), float(fx.get("y", 0.5)), fx.get("start", 0))
            label = "split " + os.path.basename(src)[:18]
        else:
            full = os.path.join(media, f"sp{k}_r.mp4")
            frm = react_file(slug, fx, d, full, ctx["pieces"], ctx["info"], ctx["fc"], ctx["src"], fx["a"], ctx["react_used"])
            if frm is None:
                return None
            if fx.get("who"):                                 # a face picked in a wide shot: crop the 9:16 reaction
                _half(full, 0, d, bot)
            else:                                             # a listener close-up: head + shoulders straight from the source
                _half_src(dict(ctx, pieces=[(frm, frm + d + 0.1)], h0=0.0), 0.0, d, bot)
            label = f"split react ({frm:.1f})"
    lab = (f'<div class="spl-lab">{esc(fx["label"])}</div>' if fx.get("label") else "")
    els.append(f'<div class="clip" id="spw{k}" style="position:absolute;inset:0;z-index:9;background:#000" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="15">'
               f'<video id="spt{k}" class="clip" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="16" muted playsinline src="media/sp{k}_t.mp4" data-volume="0" '
               f'style="position:absolute;left:0;top:0;width:1080px;height:960px;object-fit:cover"></video>'
               f'<video id="spb{k}" class="clip" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="17" muted playsinline src="media/sp{k}_b.mp4" data-volume="0" '
               f'style="position:absolute;left:0;top:960px;width:1080px;height:960px;object-fit:cover"></video>'
               f'<i style="position:absolute;left:0;right:0;top:956px;height:8px;background:#000"></i>{lab}</div>')
    seam = st.get("seam_cap_top", 905)
    js.append(f'tl.set(".cap",{{top:{seam}}},{oa:.3f});tl.set(".cap",{{top:{ctx["cap_y"]}}},{ob:.3f});')
    ctx["splits"].append((oa, ob))
    ctx["snd"](oa - 0.08, _sfx_kind(st, "split", None), 0.16)
    return label


ENGINE_CSS = (".subl{position:absolute;left:90px;right:90px;text-align:center;z-index:22;font-family:'CSub';font-size:46px;line-height:1.15;color:#FFE14D;"
              "text-transform:uppercase;letter-spacing:.01em;-webkit-text-stroke:7px #000;paint-order:stroke fill;text-shadow:0 3px 10px rgba(0,0,0,.7)}"
              ".spl-lab{position:absolute;left:40px;top:860px;padding:6px 16px;background:rgba(0,0,0,.72);color:#fff;font-family:'CSub';font-size:34px;"
              "letter-spacing:.04em;text-transform:uppercase;border-radius:8px}")


def lessons_check(c, st, words, total, talk_end, fx_spans, pieces):
    """the LESSONS numbers (research/clips_viral/LESSONS.md) on a built short -> printed + list of strings for clip.json"""
    out = []
    first = words[0]["s"] if words else 0
    last = words[-1]["e"] if words else total
    n = len(words); dur = total
    kind = "turn / joke" if dur <= 35 else "explainer / story"
    out.append(f"length {dur:.1f}s ({kind}; {'OK' if 18 <= dur <= 60 else 'outside 18-60 s'})")
    out.append(f"first word at {first:.2f}s" + ("" if first <= 0.15 else " - cut in ON the hook word (<= 0.1 s)"))
    tail = talk_end - last
    if c.get("loop"):
        out.append(f"loop end: {tail:.2f}s after the last word")
    else:
        out.append(f"end {tail:.2f}s after the last word" + ("" if tail <= 0.65 or c.get("hold") or c.get("keep_pauses") else " - cut out within 0.6 s of the button"))
    out.append(f"{n / max(talk_end, 1):.1f} words/s")
    br = sum(min(b, total) - max(a, 0) for a, b, kind_ in fx_spans if kind_ == "broll")
    ov = sum(min(b, total) - max(a, 0) for a, b, kind_ in fx_spans if kind_ in ("split", "photo_top"))
    rx = sum(min(b, total) - max(a, 0) for a, b, kind_ in fx_spans if kind_ == "react")
    out.append(f"b-roll {100 * br / max(total, 1):.0f}% + split {100 * ov / max(total, 1):.0f}% + reactions {100 * rx / max(total, 1):.0f}%")
    rng = (st.get("checks") or {}).get("broll_pct")
    if rng and not (rng[0] <= 100 * (br + ov * 0.5) / max(total, 1) <= rng[1]):
        out.append(f"WARNING b-roll share outside the style's {rng[0]}-{rng[1]} % (a description moment wants 40-70 %, opinion 15-30 %)")
    fe = (st.get("checks") or {}).get("face_end")
    if fe and any(b > talk_end - fe and a < talk_end for a, b, kind_ in fx_spans if kind_ == "broll"):
        out.append(f"WARNING b-roll over the button (last {fe} s): the payoff line belongs to the face")
    if any(a < 0.6 for a, b, kind_ in fx_spans if kind_ == "broll") and not (st.get("checks") or {}).get("open_broll"):
        out.append("note: b-roll from frame 1 - fine only when it is the literal subject of the hook")
    shots = len(pieces) + sum(1 for x in fx_spans if x[2] in ("broll", "react", "split", "photo_top")) * 2
    out.append(f"visual change every {total / max(shots, 1):.1f}s (viral 1.0-3.2 s)")
    if st.get("progress"):
        out.append("WARNING progress bar on (viral clips: never)")
    print(f"[lessons] {c['id']}: " + " | ".join(out))
    return out


def build_short(slug, c, st, cj=None):
    cj = cj or {}
    W = fixed_words(slug, c); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    pieces = pieces_of(W, c, fc, st)
    layout = st["layout"] if st["layout"] in ("square", "window") else "full"
    win = win_of(st)
    head, tail = c.get("head") or [], c.get("tail") or []
    h0 = round(sum(float(x["dur"]) for x in head), 3); t1 = round(sum(float(x["dur"]) for x in tail), 3)
    hf = P(slug, "hf_" + c["id"]); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    base = os.path.join(hf, "media", "base.mp4")
    frames = cut_pieces(slug, pieces, layout, base, win=win, head=head, tail=tail)
    words, talk = remap(W, pieces)
    words = [dict(w, s=round(w["s"] + h0, 3), e=round(w["e"] + h0, 3)) for w in words] if h0 else words
    talk_end = round(h0 + talk, 3)
    total = round(h0 + talk + t1, 3)
    # ---- audio: music bed (ducked under the talk, swells over head / tail) or the episode audio as before
    if "music" in c:
        msel = c["music"]
    elif "music" in st and st["music"] is None:        # the style says no music (reactcut) - a file-wide "music" doesn't override it
        msel = None
    else:
        msel = cj.get("music", "auto" if st.get("music") else None)
    mopts = dict(MUSIC_DEFAULT); mopts.update(st.get("music") if isinstance(st.get("music"), dict) else {}); mopts.update(c.get("music_opts") or {})
    mixing = bool(msel)
    sfx_mix = [] if mixing else None
    from studio.sounddesign import sfx_on                 # the member chose "Without sound effects": no engine / device sound at all (the
    if sfx_on(slug) and not os.environ.get("RONA_NO_AUTO_SFX"):   # start + b-roll whooshes, the Clipper styles' and shorts devices'
        snd = lambda t, kind, vol: sfx(hf, els, t, kind, vol, mix=sfx_mix)   # pops / impacts) - only the voice + the style's music
    else:                                                 # RONA_NO_AUTO_SFX (sound-design agent mode): none of them either - the designer
        snd = lambda *a, **k: None                        # places every sound (a clip's author places none here: nothing intended is lost)
        print(f"[clipper] {c['id']}: " + ("Without sound effects - no whoosh / pop / impact in this clip (voice + music only)" if not sfx_on(slug)
                                          else "RONA_NO_AUTO_SFX - no engine whoosh / pop / impact: the sound designer places every sound"))
    els, js = [], []
    if layout == "square":
        els.append(f'<div class="clip bgblur" data-start="0" data-duration="{total}" data-track-index="1"><video id="bgv" class="clip" data-start="0" '
                   f'data-duration="{total}" data-track-index="2" muted playsinline src="media/base.mp4" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>')
        els.append(f'<div class="clip sq" data-start="0" data-duration="{total}" data-track-index="3"><div class="vid" id="vw"><video id="v" class="clip" data-start="0" '
                   f'data-duration="{total}" data-track-index="4" muted playsinline src="media/base.mp4" data-volume="0"></video></div></div>')
    elif layout == "window":
        box = f'left:{win["x"]}px;top:{win["y"]}px;width:{win["w"]}px;height:{win["h"]}px;border-radius:{win["r"]}px'
        els.append(f'<div class="clip win" id="vw" style="{box}" data-start="0" data-duration="{total}" data-track-index="3"><video id="v" class="clip" data-start="0" '
                   f'data-duration="{total}" data-track-index="4" muted playsinline src="media/base.mp4" data-volume="0"></video></div>')
    else:
        els.append(f'<div class="clip vid" id="vw" data-start="0" data-duration="{total}" data-track-index="3"><video id="v" class="clip" data-start="0" '
                   f'data-duration="{total}" data-track-index="4" muted playsinline src="media/base.mp4" data-volume="0"></video></div>')
    capfn = st.get("captions_fn") or (lambda w, e, t, y: captions(w, st, e, t, y))
    capel, capjs = capfn(words, c.get("emph"), total, st["caption"].get("y", 1240))
    hk = st.get("hook", "intro")
    hstyle = f"top:auto;bottom:{1920 - win['y'] + st.get('hook_gap', 20)}px" if st.get("hook_anchor") == "window" else ""
    over = capel + (hook_html(c.get("title"), hstyle) if hk != "none" else "") + ('<i class="prog"></i>' if st.get("progress") else "")
    els.append(f'<div class="clip" style="inset:0;z-index:20" data-start="0" data-duration="{total}" data-track-index="10">{over}</div>')
    js += capjs
    hd = min(float(st.get("hook_dur", 3.6)), total - 0.5)      # the title is gone by hook_dur (visualpod 2.5 s, reactcut 2.8 s)
    if st.get("hook_anim", "drop") == "snap":                    # stacked title on frame 1 (no slide), pops out
        if hk == "intro":
            js.append(f'tl.fromTo(".hook",{{scale:1.18,opacity:0}},{{scale:1,opacity:1,duration:0.16,ease:"back.out(2)"}},0);'
                      f'tl.to(".hook",{{opacity:0,scale:0.9,duration:0.18}},{hd - 0.18:.2f});')
    elif st.get("hook_anim", "drop") != "none":
        if hk == "intro":
            js.append('tl.fromTo(".hook",{opacity:0,y:-30},{opacity:1,y:0,duration:0.35,ease:"back.out(1.6)"},0.1);'
                      f'tl.to(".hook",{{opacity:0,y:-20,duration:0.3}},{hd:.2f});')
        elif hk == "always":
            js.append('tl.fromTo(".hook",{opacity:0,y:-30},{opacity:1,y:0,duration:0.35,ease:"back.out(1.6)"},0.1);')
    elif hk == "intro":
        js.append(f'tl.set(".hook",{{opacity:0}},{hd:.2f});')
    if st.get("progress"):
        js.append(f'tl.fromTo(".prog",{{scaleX:0}},{{scaleX:1,duration:{total},ease:"none"}},0);')
    if st.get("punch"):
        o, k = h0, 0
        for a, b in pieces:
            js.append(f'tl.set("#vw",{{scale:{1.0 if k % 2 == 0 else 1.11}}},{o:.3f});'); o += b - a; k += 1
        js.append(f'tl.set("#vw",{{scale:1}},{talk_end:.3f});')
    pe = c.get("punch_end", st.get("punch_end")); pe_span = None
    if pe and words:                                   # one slow push-in on the button (the last line), max ~2.5 s
        ls = next((w["s"] for w in reversed(words[:-1]) if w["w"][-1:] in ".?!"), None)
        t0 = max(talk_end - 2.5, (words[[w["s"] for w in words].index(ls) + 1]["s"] if ls is not None else talk_end - 2.0) - 0.05)
        js.append(f'tl.fromTo("#vw",{{scale:1}},{{scale:{float(pe)},duration:{max(talk_end - t0, 0.4):.3f},ease:"power1.inOut"}},{t0:.3f});'
                  f'tl.set("#vw",{{scale:1}},{talk_end:.3f});')
        pe_span = (t0, t0 + max(talk_end - t0, 0.4), float(pe))
    dev = _Dev(hf, els, js, snd)
    fx_marks, fx_spans = [], []
    trimmed = fx_density(slug, c, st, pieces, h0, total, cj)
    info = jl(P(slug, "info.json"))
    ectx = {"pieces": pieces, "info": info, "fc": fc, "src": source(slug), "base": base, "cap_y": st["caption"].get("y", 1240), "splits": [],
            "fonts": set(), "snd": snd, "react_used": [], "h0": h0}
    for fx in c.get("fx", []):                        # split windows first: a subline inside one sits under the seam captions
        if fx["type"] in ("split", "photo_top"):
            oa, ob = to_out(pieces, fx["a"], "next"), to_out(pieces, fx["b"], "prev")
            if oa is not None and ob is not None:
                ectx["splits"].append((oa + h0, ob + h0))
    pre_splits, ectx["splits"] = list(ectx["splits"]), []
    tfx_items = []                                    # talkfx (studio/talkfx): one pre-rendered clip per window, on the speaker
    for k, fx in enumerate(c.get("fx", [])):
        if fx["type"] == "talkfx" and k not in trimmed:
            oa, ob = to_out(pieces, fx["a"], "next"), to_out(pieces, fx["b"], "prev")
            if oa is not None and ob is not None and ob - oa >= 0.3:
                tfx_items.append((k, fx, oa + h0, ob + h0))
    if tfx_items:
        from studio.talkfx import engine as TFXE
        ectx["tfx"] = TFXE.clipper(slug, c, st, tfx_items, pieces, h0, total, words, base, hf, splits=pre_splits, punch_end=pe_span,
                                   layout=layout, frames=frames)
    for k, fx in enumerate(c.get("fx", [])):          # source times -> output times (fx outside the kept pieces are dropped)
        if k in trimmed:
            continue
        oa, ob = to_out(pieces, fx["a"], "next"), to_out(pieces, fx["b"], "prev")   # a / b in a removed pause snap to the kept edges
        if oa is None or ob is None or ob - oa < 0.3:
            print(f"[clipper] {c['id']}: fx {k} ({fx['type']}) is outside the clip, skipped"); continue
        oa, ob = oa + h0, ob + h0
        prm = _abs({x: y for x, y in fx.items() if x not in ("type", "a", "b", "auto", "term", "score", "fit") + (("x", "y") if fx["type"] == "broll" else ())})
        if fx["type"] in ENGINE_FX:
            if fx["type"] == "subline":
                ectx["splits"], keep = pre_splits, ectx["splits"]
                lab = engine_fx(slug, c, st, fx, k, oa, ob, hf, els, js, ectx); ectx["splits"] = keep
            else:
                lab = engine_fx(slug, c, st, fx, k, oa, ob, hf, els, js, ectx)
            if lab:
                fx_marks.append({"t": round((oa + ob) / 2, 2), "label": lab}); fx_spans.append((oa, ob, fx["type"]))
            if fx.get("label"):
                ectx["fonts"].add("sub")
            continue
        if fx["type"] == "broll":
            fx_spans.append((oa, ob, "broll"))
            src = media_path(slug, prm["src"])
            dst = os.path.join(hf, "media", f"br{k}.mp4")
            inwin = layout == "window" or fx.get("fit") == "window"
            bw, bh = (win["w"], win["h"]) if inwin else (1080, 1920)
            fxx, fxy = float(fx.get("x", 0.5)), float(fx.get("y", 0.5))      # focus of the crop (0-1): keep a small subject in frame
            vf = f"scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh}:(iw-{bw})*{fxx}:(ih-{bh})*{fxy},setsar=1"
            if src.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):     # Ken Burns push toward the focus (was: toward the top-left corner)
                run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-t", f"{ob - oa + 0.2:.2f}", "-vf", vf + f",zoompan=z='min(zoom+0.0012,1.15)':d=1:"
                     f"x='(iw-iw/zoom)*{fxx}':y='(ih-ih/zoom)*{fxy}':s={bw}x{bh}:fps=30",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", dst])
            else:                                     # video b-roll: last frame held if the take is short + a slow push 1.0 -> 1.06
                run(["ffmpeg", "-v", "error", "-y", "-ss", f"{prm.get('start', 0)}", "-i", src, "-t", f"{ob - oa + 0.2:.2f}", "-an", "-vf",
                     vf + ",tpad=stop_mode=clone:stop_duration=3", "-t", f"{ob - oa + 0.2:.2f}", "-r", "30",
                     "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst])
                js.append(f'tl.fromTo("#br{k}",{{scale:1}},{{scale:1.06,duration:{ob - oa:.3f},ease:"none"}},{oa:.3f});')
            if inwin:
                box = f'left:{win["x"]}px;top:{win["y"]}px;width:{win["w"]}px;height:{win["h"]}px;border-radius:{win["r"]}px;z-index:8'
                els.append(f'<div class="clip win" style="{box}" id="brw{k}" data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="6"><video id="br{k}" class="clip" '
                           f'data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="7" muted playsinline src="media/br{k}.mp4" data-volume="0"></video></div>')
            else:
                els.append(f'<div class="clip vid" style="z-index:8" id="brw{k}" data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="6"><video id="br{k}" class="clip" '
                           f'data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="7" muted playsinline src="media/br{k}.mp4" data-volume="0"></video></div>')
            snd(oa - 0.1, _sfx_kind(st, "broll", "whoosh"), 0.22)
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": fx.get("term") or os.path.basename(src)[:24], "score": fx.get("score")})
        elif fx["type"] in st.get("devices", {}):
            if st.get("device_ctx"):                 # styles that want the spoken words + the sfx mix (clipper1)
                prm = dict(prm, _ctx={"words": words, "sfx": snd, "emph": c.get("emph")})
            de, dj = st["devices"][fx["type"]](hf, oa, ob - oa, **prm)
            els.extend(de); js.extend(dj)
            if fx["type"] in st.get("hide_captions_on", ["cards"]):
                js.append(f'tl.set(".cap",{{opacity:0}},{oa:.3f});tl.set(".cap",{{opacity:1}},{ob:.3f});')
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": fx["type"]})
        else:
            from studio import shortstyles as SS
            fn = SS.DEVICES.get(fx["type"])
            if not fn or fx["type"] in ("split", "card", "number"):
                print(f"[clipper] unknown fx type {fx['type']}"); continue
            fn(dev, oa, ob - oa, **{x: y for x, y in prm.items()})
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": fx["type"]})
    for a, b in dev.caps_off:
        js.append(f'tl.set(".cap",{{opacity:0}},{a:.3f});tl.set(".cap",{{opacity:1}},{b:.3f});')
    if st.get("start_js"):
        js.append(st["start_js"](total))
    snd(0.0, _sfx_kind(st, "start", "whoosh"), 0.3)
    end = c.get("end", st.get("end"))
    if c.get("loop") or end == "loop":               # a loop end: hard cut on the last word, no fade
        end = None
        if words:
            l3 = " ".join(w["w"] for w in words[-4:]); f3 = " ".join(w["w"] for w in words[:4])
            print(f"[clipper] {c['id']}: loop  ...{l3} | {f3}...  (read it aloud: it must flow as one sentence)"
                  + ("  WARNING ends on a full stop - a loop cut works best mid-phrase" if words[-1]["w"][-1:] in ".!" else ""))
    fade = float(mopts["fade_out"]) if end == "fade" else 0.0
    if end == "fade":
        fd = min(0.8, total / 4)
        els.append(f'<div class="clip" id="endfade" style="inset:0;background:#000;opacity:0;z-index:60" data-start="{total - fd:.3f}" data-duration="{fd:.3f}" data-track-index="50"></div>')
        js.append(f'tl.fromTo("#endfade",{{opacity:0}},{{opacity:1,duration:{fd:.3f},ease:"none"}},{total - fd:.3f});')
    if mixing:
        from studio.shorts import mix_audio
        drop = talk_end if tail else None
        mus = _music_file(slug, msel, hf, total, drop, c.get("mood", cj.get("mood")), mopts["bpm"])
        B, T, r = 10 ** (mopts["bed_db"] / 20), 10 ** (mopts["tail_db"] / 20), mopts["ramp"]
        swell = []
        if tail:
            swell.append(f"clip((t-{talk_end - 0.3:.3f})/{r},0,1)")
        if head:
            swell.append(f"clip(({h0 + 0.1:.3f}-t)/{r},0,1)")
        gain = f"{B:.5f}+{T - B:.5f}*{'max(' + ','.join(swell) + ')' if len(swell) == 2 else (swell[0] if swell else '0')}"
        mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, base[:-4] + ".mp3", mus, 0, None, [], sfx_mix, gain=gain, end_fade=fade)
        els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{total}" data-track-index="30" src="media/mix.m4a" data-volume="1"></audio>')
    else:
        if st.get("loudnorm", True):                 # no music: the episode audio alone came out at -27 LUFS -> -16 LUFS speech (TP -1.5)
            tmp = base[:-4] + ".ln.mp3"
            run(["ffmpeg", "-v", "error", "-y", "-i", base[:-4] + ".mp3", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-b:a", "192k", tmp])
            os.replace(tmp, base[:-4] + ".mp3")
        if fade:
            tmp = base[:-4] + ".fade.mp3"
            run(["ffmpeg", "-v", "error", "-y", "-i", base[:-4] + ".mp3", "-af", f"afade=t=out:st={max(total - fade, 0):.3f}:d={fade:.3f}", "-b:a", "192k", tmp])
            os.replace(tmp, base[:-4] + ".mp3")
        els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{total}" data-track-index="30" src="media/base.mp3" data-volume="1"></audio>')
    tails = [{"t": round(talk_end + sum(float(x["dur"]) for x in tail[:j]) + float(it["dur"]) / 2, 2), "label": "tail " + os.path.basename(it["src"])[:18]}
             for j, it in enumerate(tail)]
    heads = [{"t": round(sum(float(x["dur"]) for x in head[:j]) + float(it["dur"]) / 2, 2), "label": "head " + os.path.basename(it["src"])[:18]}
             for j, it in enumerate(head)]
    les = lessons_check(c, st, words, total, talk_end, fx_spans, pieces)
    json.dump({"pieces": pieces, "frames": frames, "words": words, "total": total, "head": h0, "talk_end": talk_end, "mixed": mixing,
               # the engine's own automatic sounds in this clip (tags on the page, or mixed into media/mix.m4a where no tag shows them):
               # the sound pass's guard reads it (studio/sounddesign.engine_sfx) so a designed layer never doubles them
               "auto_sfx": (len(sfx_mix) if sfx_mix else 0) + sum(1 for e in els if re.search(r'<audio\b[^>]*\bid="sx\d+"', e or "")),
               "fx": fx_marks + heads + tails, "peg": c.get("peg"), "style": st.get("id"), "lessons": les,
               "loop": bool(c.get("loop")),
               # the talkfx fx (indices in the short's "fx") that are really in the video: a skipped one (group shot, split,
               # wide framing, refused) gets no line in the sound brief
               "talkfx": sorted({k2 for r in (ectx.get("tfx") or {}).values() if r for k2 in r.get("ks", [])})},
              open(os.path.join(hf, "clip.json"), "w"))
    if dev.n:                                         # shorts devices used: their fonts too
        from studio import shortstyles as SS
        st = dict(st, faces=list(st.get("faces", [])) + [f for f in SS.FACES if f not in st.get("faces", [])])
    st = dict(st, css=ENGINE_CSS + st["css"])         # the style's own .subl / .spl-lab rules (after) win
    if ectx["fonts"]:
        st["faces"] = list(st.get("faces", [])) + [("CSub", "Montserrat-ExtraBold.ttf", "800")]
    page(hf, st, 1080, 1920, total, els, js)
    print(f"[clipper] {c['id']}: {len(pieces)} pieces, {total:.1f}s (head {h0:.1f} + talk {talk:.1f} + tail {t1:.1f}), layouts {sorted(set(f['type'] for f in frames))}"
          + (f", music {os.path.basename(str(msel))}" if mixing else "") + (f", peg: {c['peg']}" if c.get("peg") else ""))


def build_intro(slug, it, st, show):
    from studio.sounddesign import sfx_on                 # the member chose "Without sound effects": the intro gets no whoosh / impact
    isfx = sfx_on(slug)                                   # (no sound pass exists for the 16:9 intro: it keeps its own two sounds)
    W = fixed_words(slug); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    bites = []
    for a, b in it["bites"]:
        bites.append([p for x, y in tighten(W, a, b, gap=0.5) for p in split_cuts(fc["cuts"], x, y)])
    pieces = [p for bt in bites for p in bt]
    hf = P(slug, "hf_intro"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    base = os.path.join(hf, "media", "base.mp4")
    cut_pieces(slug, pieces, "wide", base)
    words, body = remap(W, pieces)
    endd = 3.0; total = round(body + endd, 3)
    els = [f'<div class="clip vid" id="vw" data-start="0" data-duration="{body:.3f}" data-track-index="3"><video id="v" class="clip" data-start="0" '
           f'data-duration="{body:.3f}" data-track-index="4" muted playsinline src="media/base.mp4" data-volume="0"></video></div>',
           f'<audio id="vo" class="clip" data-start="0" data-duration="{body:.3f}" data-track-index="30" src="media/base.mp3" data-volume="1"></audio>']
    js = []
    capfn = st.get("captions_fn_wide") or (lambda w, e, t, y: captions(w, st, e, t, y))
    capel, capjs = capfn(words, it.get("emph"), body, st.get("caption_y_wide", 820))
    els.append(f'<div class="clip" style="inset:0" data-start="0" data-duration="{body:.3f}" data-track-index="10">{capel}{hook_html(it.get("title"))}</div>')
    js += capjs
    js.append('tl.fromTo(".hook",{opacity:0,y:-30},{opacity:1,y:0,duration:0.35,ease:"back.out(1.6)"},0.1);'
              f'tl.to(".hook",{{opacity:0,duration:0.3}},{min(3.2, body):.2f});')
    o = 0.0
    for k, bt in enumerate(bites):
        d = sum(b - a for a, b in bt)
        js.append(f'tl.set("#vw",{{scale:{1.0 if k % 2 == 0 else 1.14}}},{o:.3f});')
        if k and st.get("flash", True):
            els.append(f'<div class="clip flash" id="fl{k}" data-start="{o - 0.06:.3f}" data-duration="0.3" data-track-index="12"></div>')
            js.append(f'tl.fromTo("#fl{k}",{{opacity:0.9}},{{opacity:0,duration:0.24}},{o - 0.06:.3f});')
            if isfx:
                sfx(hf, els, o - 0.15, "whoosh", 0.25)
        o += d
    et, es = it.get("end_title") or show.get("podcast", ""), it.get("end_sub") or show.get("episode", "")
    els.append(f'<div class="clip endc" id="endc" data-start="{body:.3f}" data-duration="{endd}" data-track-index="14"><b>{esc(et)}</b><span>{esc(es)}</span></div>')
    js.append(f'tl.fromTo("#endc b",{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:"power3.out"}},{body + 0.05:.3f});'
              f'tl.fromTo("#endc span",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.4}},{body + 0.45:.3f});')
    if isfx:
        sfx(hf, els, body - 0.2, "impact", 0.4)
    page(hf, st, 1920, 1080, total, els, js, wide=True)
    print(f"[clipper] intro: {len(bites)} bites, {len(pieces)} pieces, {total:.1f}s")


def build(slug, ids=None):
    from studio import clipstyles
    cj = jl(P(slug, "clips.json"))
    if not cj:
        sys.exit("write projects/<slug>/clips.json first (see python -m studio.clipper)")
    st = clipstyles.get(cj.get("style", "pop"))
    if cj.get("intro") and (not ids or "intro" in ids):
        ist = st
        if not st.get("css_wide") and not st.get("captions_fn_wide"):   # Clipper / member styles have no 16:9 look (captions, headline, end card)
            alt = (cj["intro"].get("style") if isinstance(cj["intro"], dict) else None) or "pop"
            alt = alt if alt in clipstyles.STYLES else "pop"
            print(f"[clipper] intro: {cj.get('style')} has no 16:9 look - the intro uses {alt} (clips.json intro \"style\" picks another built-in)")
            ist = clipstyles.get(alt)
        build_intro(slug, cj["intro"], ist, cj)
    for c in cj.get("shorts", []):
        if not ids or c["id"] in ids:
            cst = clipstyles.get(c["style"]) if c.get("style") else st
            if cst.get("layout") == "stream":              # Stream styles (research/stream_clips/LESSONS.md): studio/streamclips.py
                from studio import streamclips
                streamclips.build_stream(slug, c, cst, cj)
            else:
                build_short(slug, c, cst, cj)


def render(slug, ids=None):
    os.makedirs(P(slug, "out"), exist_ok=True)
    for hf in sorted(glob.glob(P(slug, "hf_*"))):
        cid = os.path.basename(hf)[3:]
        if ids and cid not in ids:
            continue
        out = P(slug, "out", f"{cid}.mp4")
        mix = os.path.join(hf, "media", "mix.m4a"); meta = jl(os.path.join(hf, "clip.json"), {})
        dst = out[:-4] + "_raw.mp4" if os.path.exists(mix) else out
        if os.path.exists(dst):
            os.remove(dst)
        npx = "npx.cmd" if os.name == "nt" else "npx"
        from studio import ffmix as FM               # base track + sound effects -> one premixed track (studio/ffmix.py)
        FM.hf_premix(hf, tag="[clipper]")
        from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
        fpsa = ["--fps", str(int(meta["fps"]))] if meta.get("fps") and int(meta["fps"]) != 30 else []    # stream styles at 60 fps
        r = subprocess.run([npx, "--prefix", ROOT, "hyperframes", "render", "-o", dst, "-q", "standard", "--sdr",
                            "--workers", str(int(os.environ.get("RONA_WORKERS") or 4))] + fpsa, cwd=hf, capture_output=True, text=True)
        if dst != out and os.path.exists(dst):      # the music mix is loudness-mastered: mux it bit-exact (HyperFrames re-mixes audio)
            run(["ffmpeg", "-v", "error", "-y", "-i", dst, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
                 "-t", f"{meta.get('total', 9999):.3f}", "-movflags", "+faststart", out])
            os.remove(dst)
        print(f"[clipper] {cid}: {'ok' if os.path.exists(out) else 'FAILED'} {r.stdout[-160:].strip() if r.returncode else ''}")


def _grab(f, t, h=420):
    from PIL import Image
    tmp = f + f".{t:.2f}.png"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t, 0):.2f}", "-i", f, "-frames:v", "1", "-vf", f"scale=-2:{h}", tmp])
    im = Image.open(tmp).convert("RGB"); os.remove(tmp)
    return im


def sheet(slug, ids=None):
    """6 even frames per output + (when the short has cutaways / head / tail) a row with one frame per fx, labelled"""
    from PIL import Image, ImageDraw
    outs = sorted(f for f in glob.glob(P(slug, "out", "*.mp4")) if not f.endswith("_raw.mp4"))
    rows = []
    for f in outs:
        cid = os.path.splitext(os.path.basename(f))[0]
        if ids and cid not in ids:
            continue
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
        ims = [_grab(f, d * (k + 0.5) / 6) for k in range(6)]
        row = Image.new("RGB", (sum(i.width for i in ims) + 10 * 6, 450), "#111"); x = 0
        for k, i in enumerate(ims):
            row.paste(i, (x, 26)); ImageDraw.Draw(row).text((x + 4, 30), f"{d * (k + 0.5) / 6:.1f}s", fill="yellow"); x += i.width + 10
        ImageDraw.Draw(row).text((6, 4), f"{os.path.basename(f)}  {d:.1f}s", fill="yellow"); rows.append(row)
        marks = (jl(P(slug, "hf_" + cid, "clip.json"), {}) or {}).get("fx") or []
        if marks:
            ims = [(_grab(f, m["t"], 380), m) for m in marks[:14]]
            row = Image.new("RGB", (sum(i.width for i, _ in ims) + 10 * len(ims), 430), "#1b1b24"); x = 0; dr = ImageDraw.Draw(row)
            for i, m in ims:
                row.paste(i, (x, 44))
                dr.text((x + 3, 4), f"{m['t']:.1f}s {str(m.get('label'))[:30]}", fill="cyan")
                if m.get("score") is not None:
                    dr.text((x + 3, 22), f"gate {m['score']:.3f}", fill="lime" if m["score"] >= 0.01 else "red")
                x += i.width + 10
            rows.append(row)
    if not rows:
        sys.exit("nothing rendered yet")
    S = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), "#111"); y = 0
    for r in rows:
        S.paste(r, (0, y)); y += r.height
    name = "sheet.jpg" if not ids else f"sheet_{'_'.join(ids)}.jpg"
    S.save(P(slug, "out", name), quality=88); print(P(slug, "out", name))


# ================================================================ news peg: promises, named things, cutaways
PROMISE = re.compile(r"\b(will|won't|going to|gonna|guarantee\w*|promise\w*|predict\w*|bet|by the end of|next year|this year|within \w+ years?|"
                     r"someday|one day|in the future|plan(?:s|ned)? to|expect\w*|hope\w*|soon|first time|never been done|"
                     r"(?:19|20)\d\d|\d+ (?:years|months|days))\b", re.I)
STRONG = {"will", "going to", "gonna", "promise", "promised", "guarantee", "bet", "by the end of", "plan to", "plans to", "planned to"}


def promises(slug, a_min=0.0, b_min=None):
    """sentences with commitment / prediction language (candidates for a news-pegged short: promise -> doubt -> proof)"""
    W = fixed_words(slug); n = 0
    for k, s in enumerate(sentences(W)):
        t = s[0]["s"]
        if t < a_min * 60 or (b_min is not None and t > b_min * 60):
            continue
        txt = " ".join(x["w"] for x in s)
        hits = {m.group(0).lower() for m in PROMISE.finditer(txt)}
        if len(hits) >= 2 or hits & STRONG:
            n += 1
            print(f"#{k:04d} [{int(t // 60):02d}:{t % 60:04.1f} {t:7.1f}-{s[-1]['e']:7.1f}] ({', '.join(sorted(hits))}) {txt}")
    print(f"[clipper] {n} promise / prediction sentences - pair one with the news event that pays it off (\"peg\" + \"tail\")")


COMMON = set("i i'm i've i'd i'll im a an the and or but so of to in on at by for with from is are was were be been it its it's this that these those "
             "he she they we you his her their our your my me him them as if then than there here what which who when where why how not no "
             "do does did can could will would should just very really all any some one two yes yeah okay ok oh well right now like know mean "
             "think um uh hey because also maybe sure great good thank thanks today".split())
NUMWORDS = set("one two three four five six seven eight nine ten twenty thirty forty fifty hundred thousand million billion percent".split())


def _norm(w):
    return re.sub(r"[^\w'-]", "", w).strip("'-")


def named_things(slug, c, W=None):
    """(term, src_a, src_b, kind) for every named thing / number / emph word said inside a short's kept pieces"""
    W = W or fixed_words(slug); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    lower = {_norm(w["w"]) for w in W if _norm(w["w"])[:1].islower()}          # words the episode also says in lower case = common words
    pieces = pieces_of(W, c, fc)
    sid_ = str(c.get("style") or (jl(P(slug, "clips.json"), {}) or {}).get("style", "pop"))
    try:                                               # a stream style short (Neon Talk b-roll): the pieces its own build cuts
        from studio import clipstyles
        cst = clipstyles.get(sid_) if sid_.startswith("stream_") else {}
        if cst.get("layout") == "stream":
            from studio import streamclips as SC
            W = SC.stream_words(slug, c, cst); pieces = SC.stream_pieces(slug, W, c, fc, cst)
    except Exception as e:
        print(f"[clipper] nouns: {str(e)[:80]}")
    ws = [w for w in W if any(a - 0.02 <= w["s"] < b for a, b in pieces)]
    isname = lambda t: t[:1].isupper() and t.lower() not in COMMON and t.lower() not in lower
    out, i = [], 0
    while i < len(ws):
        t = _norm(ws[i]["w"])
        if isname(t):
            j = i + 1
            while j < len(ws) and ws[j - 1]["w"][-1:] not in ".?!," and (isname(_norm(ws[j]["w"])) or _norm(ws[j]["w"])[:1].isupper() and _norm(ws[j]["w"]).lower() not in COMMON):
                j += 1
            out.append((" ".join(_norm(x["w"]) for x in ws[i:j]), ws[i]["s"], ws[j - 1]["e"], "person?" if j - i == 2 else "name"))
            i = j; continue
        if re.search(r"\d", t) or t.lower() in NUMWORDS - {"one", "two"}:
            j = i + 1
            while j < len(ws) and (re.search(r"\d", ws[j]["w"]) or _norm(ws[j]["w"]).lower() in NUMWORDS):
                j += 1
            unit = _norm(ws[j]["w"]) if j < len(ws) and _norm(ws[j]["w"]).lower() not in COMMON else ""
            out.append((" ".join(_norm(x["w"]) for x in ws[i:j]) + (" " + unit if unit else ""), ws[i]["s"], ws[min(j, len(ws) - 1)]["e"], "number"))
            i = j + 1; continue
        i += 1
    emph = {e.lower() for e in c.get("emph") or []}
    for w in ws:
        t = _norm(w["w"]).lower()
        if t in emph and not any(o[1] <= w["s"] <= o[2] for o in out):
            out.append((_norm(w["w"]), w["s"], w["e"], "concept")); emph.discard(t)
    seen, res = set(), []
    for term, a, b, kind in sorted(out, key=lambda o: o[1]):
        if term.lower() not in seen:
            seen.add(term.lower()); res.append((term, a, b, kind))
    return res, pieces


def nouns(slug, ids=None):
    """named things in each short -> projects/<slug>/cutaways.todo.json (Claude edits it: queries, kind photo|video, skip, src, a/b)"""
    cj = jl(P(slug, "clips.json")); W = fixed_words(slug)
    todo = jl(P(slug, "cutaways.todo.json"), {})
    for c in cj.get("shorts", []):
        if ids and c["id"] not in ids:
            continue
        found, pieces = named_things(slug, c, W)
        old = {it["term"].lower(): it for it in todo.get(c["id"], [])}
        items = []
        print(f"== {c['id']}  {c.get('title', '')}")
        for term, a, b, kind in found:
            oa = to_out(pieces, a)
            if oa is None:
                continue
            it = old.get(term.lower()) or {"term": term, "a": round(a - 0.1, 2), "b": round(max(b + 0.4, a + 2.0), 2), "kind": "photo",
                                           "queries": [term], "skip": kind in ("number", "concept")}
            it["out"] = round(oa, 2); it["guess"] = kind; items.append(it)
            acr = re.fullmatch(r"[A-Z]{2,6}s?", term.replace(" ", "")) is not None
            print(f"  {oa:6.2f}s  src {a:8.2f}  [{kind:7s}] {term}{'   (skip)' if it.get('skip') else ''}"
                  + (f'   <- acronym: if viewers may not know it, {{"type": "subline", "a": {a:.2f}, "b": {a + 2.5:.2f}, "text": "..."}}' if acr else ""))
        todo[c["id"]] = items
    done = {k: v for k, v in todo.items() if not ids or k in ids}
    update_json(P(slug, "cutaways.todo.json"), lambda d: d.update(done))         # parallel agents: only our shorts change
    print(f"[clipper] wrote {P(slug, 'cutaways.todo.json')} - edit it (specific \"queries\", \"kind\": \"video\", \"skip\": true|false, your own \"src\"),"
          f" then: python -m studio.clipper cutaways {slug}")


def _fetch_photo(q, dest):
    """Wikimedia Commons, then Openverse; the file must really be an image (rate-limit pages come back as HTML) -> saved as JPEG"""
    from studio import fetch as F
    from PIL import Image
    import time
    for fn in (F.wiki_image, F.openverse_image):
        for attempt in range(2):
            try:
                m = fn(q, dest)
            except Exception as e:
                print("   ", fn.__name__, str(e)[:80]); m = None
            if not m:
                break
            try:
                with Image.open(dest) as im:
                    im = im.convert("RGB"); im.thumbnail((2400, 2400)); im.save(dest + ".tmp.jpg", "JPEG", quality=92)
                os.replace(dest + ".tmp.jpg", dest)
                return m
            except Exception:
                print(f"    {fn.__name__}: not an image (rate limited?) - retrying in 6 s")
                os.remove(dest); time.sleep(6)
        time.sleep(2)
    return None


def _fetch_video(q, dest, need, cc=True):
    from studio import fetch as F, gate as G
    import time
    try:
        hits = F.yt_candidates(q, need, limit=8, cc=cc)
    except Exception as e:
        print("    search failed:", str(e)[:100]); return None
    for e in hits[:3]:
        if G.title_reason(e.get("title"), q):
            continue
        total = e.get("duration") or 0
        try:
            time.sleep(8)
            F.yt_download(e["id"], dest, max(5.0, total * 0.35), need + 2, total)
        except Exception as ex:
            print("    download failed:", str(ex)[:100]); continue
        if os.path.exists(dest) and not F.has_cut(dest, need) and not F.has_talking_head(dest):
            return {"title": e.get("title"), "url": f"https://www.youtube.com/watch?v={e['id']}", "license": "CC BY (YouTube)" if cc else "any"}
    return None


def _commons_video(q, dest, need):
    """a CC / public-domain VIDEO from Wikimedia Commons (webm / ogv -> mp4 of need + 2 s from ~30 % in, no cut / talking head)"""
    import requests
    from studio import fetch as F
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", timeout=30, headers={"User-Agent": "Rona/1.0 (podcast b-roll)"},
                         params={"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{q} filetype:video", "gsrnamespace": 6,
                                 "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url|size|extmetadata"}).json()
    except Exception as e:
        print("    commons search failed:", str(e)[:80]); return None
    pages = sorted((r.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    qw = [w for w in re.split(r"\W+", q.lower()) if len(w) > 2]
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]; url = ii.get("url"); em = ii.get("extmetadata") or {}
        title = (p.get("title") or "").lower()
        if qw and sum(w in title for w in qw) < min(2, len(qw)) or re.search(r"\b360\b|vr video", title):
            continue                                    # Commons full-text search is loose: the file name must name the thing
        lic = (em.get("LicenseShortName") or {}).get("value", "")
        if not url or not re.search(r"(CC|Public domain|PD)", lic, re.I) or re.search(r"\bND\b|NonCommercial|NC", lic):
            continue
        d = float(ii.get("duration") or 0) or _probe_dur(url)
        if d < need + 1:
            continue
        for frac in (0.3, 0.1, 0.55):
            st = d * frac; have = min(need + 3, d - st - 0.1)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", url, "-t", f"{have:.2f}", "-an", "-vf", "scale=-2:'min(1080,ih)'",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dest], capture_output=True)
            if not os.path.exists(dest):
                continue
            if _probe_dur(dest) < need:
                os.remove(dest); continue
            off = F.clean_offset(dest, need, have)
            if off is None or F.has_talking_head(dest):
                os.remove(dest); continue
            return {"title": p.get("title"), "url": ii.get("descriptionurl") or url, "license": lic, "source_start": round(st, 2), "in": off,
                    "author": re.sub(r"<[^>]+>", "", (em.get("Artist") or {}).get("value", ""))[:80]}
    return None


def _probe_dur(url):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", url], capture_output=True, text=True,
                                    timeout=60).stdout.strip() or 0)
    except Exception:
        return 0.0


def _nasa_video_x(q, dest, need, used):
    """NASA public-domain video (images-api.nasa.gov) like facecam._nasa_video, but never a window already used in this project
    (used = {title: [source starts]}: the same film is fine only > 12 s away from a used start - no repeated shot)"""
    from studio import facecam as FC, fetch as F, gate as G
    for dd, href in FC._nasa_search(q, "video")[:8]:
        fs = FC._nasa_files(href)
        url = next((u for suf in ("~large.mp4", "~medium.mp4", "~orig.mp4") for u in fs if u.lower().endswith(suf)), None)
        if not url:
            continue
        d = _probe_dur(url)
        if d < need + 1.5:
            continue
        title = dd.get("title")
        for frac in (0.3, 0.55, 0.15, 0.75, 0.42, 0.65):
            st = d * frac; have = min(need + 4, d - st - 0.1)
            if any(abs(st - u) < 12 for u in used.get(title, [])):
                continue
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", url, "-t", f"{have:.2f}", "-an", "-vf", "scale=-2:'min(1080,ih)'",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dest], capture_output=True)
            if not os.path.exists(dest):
                continue
            off = F.clean_offset(dest, need, have)
            why = ("talking head" if F.has_talking_head(dest) else None) or (None if off is not None else "no clean window") or G.file_reason(dest)
            if why:
                print(f"    nasa '{(title or '')[:50]}' @{st:.0f}s: {why}"); os.remove(dest); continue
            used.setdefault(title, []).append(st)
            return dict(FC._nasa_meta(dd), source_start=round(st, 2), **{"in": off})
    return None


def _fetch_any(name, q, dest, need, video, cc=True, used=None):
    """one source by name: photos wiki (Wikimedia -> Openverse) | nasa; videos commons (Wikimedia Commons CC / PD) | nasa (public domain)
    | youtube (CC BY search). Every source is CC / public domain - never the clipped show's or another creator's footage."""
    try:
        if name == "nasa":
            from studio import facecam as FC                    # NASA images API helpers (public domain)
            return _nasa_video_x(q, dest, need, used if used is not None else {}) if video else FC._nasa_image(q, dest)
        if video:
            if name == "commons":
                return _commons_video(q, dest, need)
            if name == "youtube":
                return _fetch_video(q, dest, need, cc=cc)
            return None
        return _fetch_photo(q, dest) if name in ("wiki", "openverse") else None
    except Exception as e:
        print(f"    {name} failed:", str(e)[:100]); return None


def cutaways(slug, ids=None):
    """source a picture for every todo item (photos: Wikimedia -> Openverse; "kind": "video": CC YouTube clips; or the item's own "src"),
    score it with the SigLIP gate against the term, write broll fx ("auto": true, replaced on every run) into clips.json + out/cutaways.jpg"""
    from studio import gate as G
    from PIL import Image, ImageDraw
    cj = jl(P(slug, "clips.json")); todo = jl(P(slug, "cutaways.todo.json"))
    if not todo:
        sys.exit(f"run python -m studio.clipper nouns {slug} first")
    d = P(slug, "cutaways"); os.makedirs(d, exist_ok=True)
    credits = jl(os.path.join(d, "credits.json"), {})
    used = {}                                          # film title -> source starts already in this project (no repeated shot)
    for f, m in credits.items():
        if m.get("source_start") is not None and os.path.exists(os.path.join(d, f)):
            used.setdefault(m.get("title"), []).append(float(m["source_start"]))
    tiles, new_fx = [], {}
    for c in cj.get("shorts", []):
        if (ids and c["id"] not in ids) or c["id"] not in todo:
            continue
        fx = [f for f in c.get("fx", []) if not f.get("auto")]
        for it in todo[c["id"]]:
            if it.get("skip"):
                continue
            slugt = re.sub(r"\W+", "_", it["term"].lower()).strip("_")[:30]
            if it.get("src"):
                path = media_path(slug, it["src"])
            else:
                video = it.get("kind") == "video"
                path = os.path.join(d, f"{c['id']}_{slugt}.{'mp4' if video else 'jpg'}")
                if not os.path.exists(path):
                    meta = None
                    need = it["b"] - it["a"]
                    order = it.get("from") or (["commons", "nasa", "youtube"] if video else ["wiki"])
                    for q in it.get("queries") or [it["term"]]:
                        print(f"[clipper] {c['id']} '{it['term']}': {q}  ({'/'.join(order)})")
                        for srcn in order:
                            meta = _fetch_any(srcn, q, path, need, video, cc=not cj.get("any_license"), used=used)
                            if meta:
                                if meta.get("in") is not None:
                                    it["start"] = round(float(meta["in"]), 2)
                                break
                        if meta:
                            break
                    if not meta:
                        print(f"[clipper]   nothing found for '{it['term']}' - give it a \"src\" or better \"queries\""); continue
                    credits[os.path.basename(path)] = meta
            if not os.path.exists(path):
                print(f"[clipper]   missing {path}"); continue
            score = G.score(path, [it["term"]] + (it.get("queries") or [])[:1])
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            cin = (credits.get(os.path.basename(path)) or {}).get("in")       # a fetched clip's clean window (no cut / talking head)
            fx.append({"type": "broll", "a": it["a"], "b": it["b"], "src": rel, "auto": True, "term": it["term"], "score": score,
                       **({"start": cin} if cin is not None and "start" not in it else {}),
                       **{k: it[k] for k in ("start", "x", "y") if k in it}})
            tiles.append((c["id"], it["term"], score, path))
            print(f"[clipper]   {it['term']}: {os.path.basename(path)} gate {score}" + ("  <- LIKELY MISS" if score is not None and score < G.MIN_MATCH else ""))
        c["fx"] = sorted(fx, key=lambda f: f["a"]); new_fx[c["id"]] = c["fx"]

    def put(d2):                                   # re-read under the lock: a parallel agent may have saved its own short meanwhile
        for x in d2.get("shorts", []):
            if x["id"] in new_fx:
                x["fx"] = sorted([f for f in x.get("fx", []) if not f.get("auto")] + [f for f in new_fx[x["id"]] if f.get("auto")], key=lambda f: f["a"])
    update_json(P(slug, "clips.json"), put)
    update_json(os.path.join(d, "credits.json"), lambda d2: d2.update(credits))
    if tiles:
        cols = 5; tw, th = 384, 216 + 46
        S = Image.new("RGB", (cols * tw, math.ceil(len(tiles) / cols) * th), "#111"); dr = ImageDraw.Draw(S)
        for n, (cid, term, sc, path) in enumerate(tiles):
            x, y = (n % cols) * tw, (n // cols) * th
            try:
                im = _grab(path, 0.5, 216) if path.lower().endswith((".mp4", ".mov", ".webm")) else Image.open(path).convert("RGB")
                im.thumbnail((tw - 8, 216)); S.paste(im, (x + 4, y + 42))
            except Exception:
                pass
            dr.text((x + 4, y + 4), f"{cid}  {term}"[:44], fill="yellow")
            dr.text((x + 4, y + 22), f"gate {sc}" if sc is not None else "gate n/a", fill="lime" if (sc or 0) >= G.MIN_MATCH else "red")
        os.makedirs(P(slug, "out"), exist_ok=True); cname = "cutaways.jpg" if not ids else f"cutaways_{'_'.join(ids)}.jpg"
        S.save(P(slug, "out", cname), quality=86)
        print(f"[clipper] LOOK at {P(slug, 'out', cname)} ({len(tiles)} pictures): each must show EXACTLY the term, not a similar thing;"
              f" fix misses with \"src\" / \"queries\" in cutaways.todo.json (delete the file in cutaways/ to fetch it again)")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if "--strict" in a:
        STRICT = True; os.environ["RONA_DENSITY_STRICT"] = "1"; a = [x for x in a if x != "--strict"]
    if "--workers" in a:                                  # render workers (shared PC: --workers 2), else env RONA_WORKERS, default 4
        k = a.index("--workers"); os.environ["RONA_WORKERS"] = a[k + 1]; a = a[:k] + a[k + 2:]
    if not a:
        print(__doc__); sys.exit()
    cmd, slug = a[0], a[1]
    if cmd == "ingest" and "--stream" in a:            # stream audio: Demucs vocals + WhisperX small (studio/streamclips.py)
        from studio import streamclips
        streamclips.ingest_stream(slug)
    elif cmd == "ingest":
        ingest(slug)
    elif cmd == "transcript":
        transcript(slug, float(a[2]) if len(a) > 2 else 0.0, float(a[3]) if len(a) > 3 else None)
    elif cmd == "faces":
        faces(slug)
    elif cmd == "build":
        build(slug, a[2:] or None)
    elif cmd == "render":
        render(slug, a[2:] or None)
    elif cmd == "sheet":
        sheet(slug, a[2:] or None)
    elif cmd == "density":
        density(slug, a[2:] or None)
    elif cmd == "promises":
        promises(slug, float(a[2]) if len(a) > 2 else 0.0, float(a[3]) if len(a) > 3 else None)
    elif cmd == "nouns":
        nouns(slug, a[2:] or None)
    elif cmd == "cutaways":
        cutaways(slug, a[2:] or None)
    elif cmd == "short":
        short_cmd(slug, a[2], a[3] if len(a) > 3 else None)
    elif cmd == "hooks":
        top = 12
        if "--top" in a:
            k = a.index("--top"); top = int(a[k + 1]); a = a[:k] + a[k + 2:]
        hooks(slug, float(a[2]) if len(a) > 2 else 0.0, float(a[3]) if len(a) > 3 else None, top=top)
    elif cmd == "punchlines":
        if "--from" in a:
            punchlines(slug, frm=float(a[a.index("--from") + 1]))
        else:
            punchlines(slug, float(a[2]) if len(a) > 2 else 0.0, float(a[3]) if len(a) > 3 else None)
    elif cmd == "streamhooks":                         # stream moment picking (research/stream_clips/LESSONS.md 3)
        from studio import streamclips
        top, win = 20, None
        if "--top" in a:
            k = a.index("--top"); top = int(a[k + 1]); a = a[:k] + a[k + 2:]
        if "--window" in a:
            k = a.index("--window"); win = a[k + 1].split("-", 1); a = a[:k] + a[k + 2:]
        streamclips.streamhooks(slug, window=win, top=top, tagger="--tagger" in a)
    elif cmd == "chat":
        from studio import streamclips
        streamclips.import_chat(slug, a[2])
    elif cmd == "compile":
        from studio import streamclips
        streamclips.compile_windows(slug, a[2:])
    else:
        print(__doc__)
