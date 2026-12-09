# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""FAST EXPORT engine (studio/fastexport.py is the command): a long-form catalog video whose edit is final goes to Premiere Pro WITHOUT
the full HyperFrames render. Only the GRAPHICS layer is rendered, transparent, and only the moments that need it; the footage, the
light leaks and the sound go to the editor as they are, and the member exports there (GPU, fast).

Per render part (the parts are built exactly like a normal render - studio/render_parts.build_parts, engine sounds off):
  gfx_page(part)   hf/index.html -> hf/gfx.html + hf/gfx_map.json, the page WITHOUT the footage:
                   - the footage shots (#s<id>.media) go to V1 (clean clips + the renderer's camera, studio/premiere.py);
                   - light leaks / film burns / glitches / money rain (.burn, screen blend) go to V2 as their own files with Premiere's
                     Screen blend mode (+ opacity keyframes);
                   - every other element stays exactly as built (overlays, templates and their backgrounds, cards, web cards, stickers,
                     wipes, dips, the vignette, the watermark, captions): captured with alpha, they lie over V1 the way they lay over
                     the footage in the page;
                   - BAKED windows - where the picture depends on the footage under a graphic (a fade / push / whip / zoom-through
                     into a shot, smash / whip blur, a grade tween on a shot, a blend mode or backdrop filter over the footage): the
                     footage is copied INTO the page there (clones restricted to the window), so those frames come out whole
                     (opaque) and exact; a light leak inside such a window stays in the page too. Where nothing covers a pixel
                     there (a whip between two shots: the render shows the page's black) the capture is transparent - pieces()
                     lays every baked frame on the page's background colour, so it is always a whole frame (never V1 showing through);
                   - THE REEL: only the frames that change are captured. A stretch where nothing moves (>= HOLD_MIN frames: a
                     label that sits still, the vignette alone) is captured as 2 frames (its first and last - they must match) and
                     shown as a still. The page keeps its own timeline `tl` (part time); a master timeline R maps each reel frame to
                     its part frame (R.totalTime -> tl.totalTime(map), the exact calls the renderer makes), and every timed element's
                     data-start / data-duration (+ a video's data-media-start) is moved onto the reel. When the reel would be >= 85 %
                     of the part the page renders as it is (identity).
  render(parts)    `hyperframes render -c gfx.html --format png-sequence` per part, several parts at once (render_parts' sizing).
  pieces(part)     the reel's RGBA frames -> per part one .mov of the transparent frames (ProRes 4444 with its alpha: Premiere Pro 2022
                   shows a PNG-in-MOV's alpha as black; --png = the PNGs themselves in a QuickTime file, ~3x smaller, no encode),
                   one H.264 .mp4 of the whole (opaque) frames, one PNG per still
                   - and the V3 clip list on the plan clock. The renderer's vignette (#vig: still, on top of everything) is one PNG on
                   its own track for the whole video (vig_png), so the graphics layer is empty wherever nothing else shows.
  sound_master()   the sound pass without a video: the render's soundtrack with engine sounds off IS the parts' voice slices end to
                   end (carrier: on the plan clock, at the slices' own level - the same voice stem as the normal pass, measured) ->
                   sounddesign.apply(audio_only) -> sound/fast_master.wav (+ stems).
Check: python tools/fastexport_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import bisect, glob, hashlib, json, math, os, re, shutil, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
WIN = os.name == "nt"
FPS = 30
W, H = 1920, 1080
HOLD_MIN = 12                     # frames: a still stretch this long (0.4 s) is captured as 2 frames and shown as one picture
IDENTITY = 0.85                   # a reel this big (share of the part's frames) renders the page as it is
GAP_MERGE = 2                     # frames: baked windows this close are one window
EPS = 1e-4                        # s: a moved element starts this much before its first frame (never on the boundary itself)
VERSION = 1                       # bump when gfx.html / gfx_map.json change: older reels are made again
HF_VERSION = "0.7.111"            # the HyperFrames this was built and checked on (tools/fastexport_selftest.py: run again after an update)
TC_X = 1.7                        # a true-colour copy (true_colour: crf 12) / its clip - measured on real footage (7.24 -> 12.81 MB)
_JS_CALL = re.compile(r"\btl\.(set|to|fromTo|from)\(")
_JS_STR = re.compile(r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`")   # (RI3 SC4) a JS string literal


def _masked(js):
    """(RI3 SC4) the page's script with the inside of every string literal blanked, its length kept: a text that only LOOKS like a
    timeline call (a count-up's suffix "tl.to(") is no call - it made the whole part captured (an unreadable call)"""
    return _JS_STR.sub(lambda m: m.group(0)[0] + " " * (len(m.group(0)) - 2) + m.group(0)[-1], js)


class FastError(Exception):
    """a plain-words reason (shown to the member as it is)"""


def hf_version():
    """the installed HyperFrames version (package.json pins it; Fast export relies on its png-sequence, -c and alpha capture)"""
    return (_j(os.path.join(ROOT, "node_modules", "hyperframes", "package.json")) or {}).get("version")


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError):
        return d


def nframes(dur):
    """frames HyperFrames renders for a composition of dur seconds (ceil(dur x fps))"""
    return int(math.ceil(round(dur * FPS, 6) - 1e-9))


def first_frame(t):
    """the first frame f with f / FPS >= t (the renderer shows an element while start <= time < start + duration)"""
    f = int(math.floor(t * FPS))
    while f / FPS < t:
        f += 1
    while f > 0 and (f - 1) / FPS >= t:
        f -= 1
    return max(0, f)


# ------------------------------------------------------------------ the page: CSS facts
def _css_rules(html):
    """[(selector, declarations)] of every <style> block (flat; @font-face / @media blocks skipped)"""
    out = []
    for blk in re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I):
        blk = re.sub(r"/\*.*?\*/", "", blk, flags=re.S)
        for sel, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", blk):
            out.append((sel.strip(), body))
    return out


def _decl(body, prop):
    m = re.search(r"(?:^|;)\s*" + re.escape(prop) + r"\s*:\s*([^;]+)", body)
    return m.group(1).strip() if m else None


def _last_classes(sel):
    """the classes of the last compound of a selector ('.lt .tx' -> {'tx'}; '.hdpaper::after' -> {'hdpaper'})"""
    last = re.split(r"[\s>+~]+", sel.strip())[-1]
    last = re.sub(r"::?[\w-]+(\([^)]*\))?", "", last)
    return set(re.findall(r"\.([\w-]+)", last))


def _bg_alpha(body):
    """the alpha of a rule's own background colour (1 when solid / unknown)"""
    bg = _decl(body, "background") or _decl(body, "background-color") or ""
    m = re.search(r"rgba\([^)]*,\s*([\d.]+)\s*\)", bg)
    return float(m.group(1)) if m else (0.0 if not bg or "transparent" in bg else 1.0)


def footage_rules(html):
    """facts about the stylesheet that decide what the graphics layer can carry:
    blend: classes drawn with a blend mode (other than .burn, the light leaks) - they need the footage under them;
    backdrop: classes with a backdrop filter that shows through (a frosted-glass panel, a grey shade): they need the footage too
              (a nearly solid label - the lower third's 82 % box - is left alone);
    grade: the stylesheet grades the footage itself (a filter on .media / video) - V1 cannot carry it (refused for now);
    moving: CSS animations / transitions (motion the timeline does not know: no still stretches on such a page)"""
    blend, backdrop, grade, moving = set(), set(), [], False
    for sel, body in _css_rules(html):
        cls = _last_classes(sel)
        mb = (_decl(body, "mix-blend-mode") or "normal").lower()
        if mb not in ("normal", "") and not ({"burn"} & cls):
            blend |= cls
        bf = _decl(body, "backdrop-filter") or _decl(body, "-webkit-backdrop-filter")
        if bf and bf.lower() != "none" and _bg_alpha(body) < 0.8:
            backdrop |= cls
        flt = _decl(body, "filter")
        foot = [p.strip() for p in sel.split(",") if re.search(r"\.media\b", re.split(r"[\s>+~]+", p.strip())[-1])
                or p.strip() in ("video", "img", ".clip", "video.clip", "img.clip")]     # a rule that reaches the footage shots themselves
        if flt and foot and not re.fullmatch(r"\s*none\s*", flt):    # (a video INSIDE a template stays in the graphics: fine)
            grade.append(f"{', '.join(foot)} {{filter: {flt}}}")
        an = _decl(body, "animation") or _decl(body, "animation-name")
        tr = _decl(body, "transition")
        if (an and an.lower() not in ("none", "0")) or (tr and not re.fullmatch(r"\s*(none|all 0s.*)\s*", tr.lower())):
            moving = True
    if re.search(r"@keyframes|<animate\b|<animateTransform\b", html):
        moving = True
    return {"blend": blend, "backdrop": backdrop, "grade": grade, "moving": moving}


# ------------------------------------------------------------------ the page: its timeline calls
def _tl_calls(js):
    """every tl.set / to / fromTo / from of the page: (kind, selector | None, t0, t1, ok) - t1 includes repeats / stagger
    (conservative), ok = False when the time could not be read"""
    from studio.premiere import _js_args, _num, _UNK
    out = []
    mk = _masked(js)
    for m in _JS_CALL.finditer(js):                     # (RI3 SC4: a call only outside a string - its arguments from the script)
        args, end = _js_args(js, m.end())
        if mk[m.start():m.end()] != m.group(0):         # (inside a string - or a quote in a regex / a comment fooled the mask:
            if len(args) >= 3 and isinstance(args[1], dict) and _num(args[-1]):   # a well-formed call there is unreadable, the
                out.append((m.group(1), args[0] if isinstance(args[0], str) else None, 0.0, 0.0, False))   # whole part captured -
            continue                                    #  SC4d; a count-up's text "tl.to(" parses as no call: none)
        kind = m.group(1)
        sel = args[0] if args and isinstance(args[0], str) else None
        if kind == "fromTo":
            frm, to, pos = (args + [None, None, None, None])[1:4]
        elif kind == "from":
            frm, to, pos = (args + [None, None])[1], {}, (args + [None, None, None])[2]
        else:
            frm, to, pos = {}, (args + [None])[1], (args + [None, None])[2]
        v = frm if kind == "from" else to
        if not isinstance(v, dict) or not _num(pos):
            out.append((kind, sel, 0.0, 0.0, False)); continue
        dur = 0.0 if kind == "set" else v.get("duration", 0.5)
        if dur is _UNK or not _num(dur):
            out.append((kind, sel, float(pos), float(pos), False)); continue
        delay = v.get("delay")
        if delay not in (None, False) and not _num(delay):   # (RI3 SC4: a delay that cannot be read is no "none" - its window
            out.append((kind, sel, float(pos), float(pos), False)); continue   # unknown; false / null are none - SC4d)
        t0 = float(pos) + (float(delay) if _num(delay) else 0.0)
        rep = v.get("repeat") or 0
        rep = 1e9 if (_num(rep) and float(rep) < 0) or rep is _UNK else (float(rep) if _num(rep) else 0.0)
        span = float(dur) * (rep + 1)
        st = v.get("stagger")
        if st is not None:                                        # a stagger over an unknown number of elements: up to 4 s more
            each = float(st) if _num(st) else (float(st.get("each", 0.1)) if isinstance(st, dict) and _num(st.get("each")) else 0.1)
            span += min(each * 40, 4.0)
        out.append((kind, sel, t0, t0 + span, True))
    return out


def _sel_ids(sel):
    """the element ids a selector starts from ('#s5, #ov2 .x' -> ['s5', 'ov2']; '.cls' -> [None])"""
    out = []
    for part in (sel or "").split(","):
        m = re.match(r"\s*#([\w-]+)", part)
        out.append(m.group(1) if m else None)
    return out


# ------------------------------------------------------------------ one part's graphics page
class PartInfo:
    def __init__(self, slug, k):
        self.slug, self.k = slug, k
        self.dir = os.path.join(PROJ, f"{slug}_p{k}")
        self.hf = os.path.join(self.dir, "hf")
        wd = _j(os.path.join(self.dir, "words.json")) or {}
        self.dur = float(wd.get("duration") or 0) + 0.4
        self.nf = nframes(float(f"{self.dur:.3f}"))               # the page's root data-duration is written with 3 decimals
        self.plan = _j(os.path.join(self.dir, "plan.json")) or {}


def _win(e):
    w = e.win()
    return (float(w[0]), float(w[1])) if w else None


def analyse(part):
    """what the part's page holds: footage / burns / audio to take out, baked windows, the animated frames, the reel map"""
    from studio import premiere as PR
    src = os.path.join(part.hf, "index.html")
    html = open(src, encoding="utf-8").read()
    page = PR.Page(src, W, H)
    rules = footage_rules(html)
    js = "\n".join(re.findall(r"<script>(.*?)</script>", html, re.S))
    calls = _tl_calls(js)
    shots = part.plan.get("shots") or []
    starts = {f"s{s['id']}": (0.0 if i == 0 else float(s["start"])) for i, s in enumerate(shots)}
    ends = {}
    for i, s in enumerate(shots):
        ends[f"s{s['id']}"] = float(shots[i + 1]["start"]) if i + 1 < len(shots) else part.dur
    foot, burns, audio, blendels = [], [], [], []
    for e in page.els:
        if e.tag == "audio":
            audio.append(e); continue
        if not e.id or not _win(e):
            continue
        if e.tag in ("video", "img") and re.fullmatch(r"s\d+", e.id) and "media" in e.cls and "bgvid" not in e.cls:
            foot.append(e)
        elif e.tag == "video" and "burn" in e.cls:
            burns.append(e)
    removed = {e.id for e in foot} | {e.id for e in burns}
    # the renderer's vignette (#vig): one still picture on top of everything for the whole part - it goes to its own track (a PNG
    # over the whole video) when nothing moves it and nothing is drawn above it; the graphics layer is then empty where it shows
    # nothing else (no picture needed there at all)
    vig = page.by_id.get("vig")
    timed = [e for e in page.els if _win(e) and e.tag not in ("audio", "script", "style") and not e.a.get("data-composition-id")]
    if (vig is not None and "vig" in vig.cls and _win(vig) and _win(vig)[0] <= 1e-6 and _win(vig)[1] >= part.dur - 0.01
            and not any(sel and "vig" in sel and re.search(r"#vig\b|\.vig\b", sel) for _, sel, _, _, _ in calls)
            and timed and timed[-1] is vig):
        removed.add("vig")
    else:
        vig = None
    # elements drawn with a blend mode / a backdrop filter over the footage: inline style or a class rule
    for e in page.els:
        if e.id in removed or e.tag in ("audio", "script", "style"):
            continue
        st = (e.a.get("style") or "").lower()
        inline = (re.search(r"mix-blend-mode\s*:\s*(?!normal)[a-z-]+", st) or
                  (re.search(r"backdrop-filter\s*:\s*(?!none)", st) and _bg_alpha(st) < 0.8))
        if inline or e.cls & (rules["blend"] | rules["backdrop"]):
            p = e                                                     # its timed clip (itself or the wrapper that has the window)
            while p is not None and p.tag != "root" and not _win(p):
                p = p.parent
            if p is not None and p.tag != "root" and _win(p):
                blendels.append(p)
    fps = FPS
    baked = []
    for e in foot:
        a, d = _win(e)
        st = starts.get(e.id, a)
        baked += PR._shown(page, e, a, max(a, st), fps)              # seen before its cut: the fade / push / whip into it
        baked += page.look_windows(e, max(a, st), a + d, fps)        # blur / opacity / rotation / grade on it (smash, whip, dim)
    for e in blendels:
        a, d = _win(e)
        baked.append((a, a + d))
    # a light leak / money rain draws over everything BEFORE it in the page (later elements lie on top): over a graphic drawn
    # before it (a card, a web card's backdrop, a template stage) it cannot go to V2 - there it would lie UNDER that graphic (V3).
    # Those frames are drawn with their footage and the leak stays in the page; two leaks at once likewise (one V2 track)
    order = {id(e): i for i, e in enumerate(page.els)}
    under = [e for e in page.els if e.id not in removed and e.tag not in ("audio", "script", "style") and _win(e)
             and not e.a.get("data-composition-id")]
    for i, b in enumerate(burns):
        ba, bd = _win(b)
        for e in [x for x in under if order[id(x)] < order[id(b)]] + burns[i + 1:]:
            ea, ed = _win(e)
            x0, x1 = max(ba, ea), min(ba + bd, ea + ed)
            if x1 - x0 > 0.5 / FPS:
                baked.append((x0, x1))
    # the same for a footage shot drawn over a graphic that comes before it in the page (V1 lies under every graphic)
    for e in foot:
        a, d = _win(e)
        a = max(a, starts.get(e.id, a))
        for g in under:
            if order[id(g)] < order[id(e)]:
                ga, gd = _win(g)
                x0, x1 = max(a, ga), min(a + d, ga + gd)
                if x1 - x0 > 0.5 / FPS:
                    baked.append((x0, x1))
    # frames: baked windows (whole frames, merged when close)
    nf = part.nf
    bf = [False] * nf
    for a, b in baked:
        if b - a <= 1e-6:
            continue
        for f in range(max(0, first_frame(a) - 1), min(nf, first_frame(b) + 1)):
            bf[f] = True
    _close_gaps(bf, GAP_MERGE)
    bwins = _runs(bf)                                                # [(f0, f1)] frames, f1 exclusive
    # animated frames: every timeline call that does not only move removed elements, element edges, videos, baked windows
    af = list(bf)
    holds_ok = not rules["moving"]
    why_identity = "the page has CSS animations" if rules["moving"] else None

    def mark(t0, t1):
        f0 = max(0, first_frame(t0) - 1)
        f1 = min(nf, first_frame(t1) + 2)
        for f in range(f0, f1):
            af[f] = True
    for kind, sel, t0, t1, ok in calls:
        if not ok:
            holds_ok = False; why_identity = why_identity or "a timeline call whose time cannot be read"; continue
        ids = _sel_ids(sel) if sel else [None]
        if sel and all(i in removed for i in ids):
            continue
        mark(t0, min(t1, part.dur))
    kept = [e for e in page.els if e.id not in removed and e.tag not in ("audio", "script", "style") and _win(e)
            and not e.a.get("data-composition-id")]
    for e in kept:
        a, d = _win(e)
        mark(a, a); mark(a + d, a + d)
        if e.tag == "video" or (e.tag == "img" and str(e.a.get("src", "")).lower().endswith(".gif")):
            mark(a, a + d)
    for e in page.els:                                               # a video / gif inside a timed element: its whole window
        if e.tag in ("video", "canvas", "iframe") and e.id not in removed and not _win(e):
            p = e.parent
            while p is not None and p.tag != "root" and not _win(p):
                p = p.parent
            if p is not None and p.tag != "root":
                a, d = _win(p); mark(a, a + d)
    # frames where no graphic is on screen at all (only the footage, the light leaks and the vignette's own track): nothing to capture
    vis = list(bf)
    for e in kept:
        a, d = _win(e)
        for f in range(first_frame(a), min(nf, first_frame(a + d))):
            vis[f] = True
    # still stretches -> holds; short still runs are simply captured
    holds = []
    if holds_ok:
        f = 0
        while f < nf:
            if af[f] or not vis[f]:
                f += 1; continue
            g = f
            while g < nf and not af[g] and vis[g]:
                g += 1
            if g - f >= HOLD_MIN:
                holds.append((f, g))                                 # frames f .. g-1 show one picture
            else:
                for x in range(f, g):
                    af[x] = True
            f = g
    else:
        af = [True] * nf
    cap = [af[f] and vis[f] for f in range(nf)]
    # the reel: (part frame of each reel frame), runs and the two samples of each hold
    reel, segs = [], []
    hold_at = {h[0]: h for h in holds}
    f = 0
    while f < nf:
        if f in hold_at:
            h0, h1 = hold_at[f]
            segs.append({"kind": "hold", "f0": h0, "f1": h1, "r": len(reel), "n": 2})
            reel += [h0, h1 - 1]
            f = h1; continue
        if not cap[f]:                                               # nothing on screen: not captured
            f += 1; continue
        g = f
        while g < nf and cap[g] and g not in hold_at:
            g += 1
        segs.append({"kind": "run", "f0": f, "f1": g, "r": len(reel), "n": g - f})
        reel += list(range(f, g))
        f = g
    identity = len(reel) >= IDENTITY * nf
    if identity:
        why_identity = why_identity or (f"the reel would hold {len(reel) / max(nf, 1):.0%} of the part" if holds_ok else None)
        reel = list(range(nf)); segs = [{"kind": "run", "f0": 0, "f1": nf, "r": 0, "n": nf}]
    # light leaks: the part of each that lies in a baked window stays in the page (the footage is there); the rest goes to V2
    v2burns = []
    for e in burns:
        a, d = _win(e)
        fa, fb = first_frame(a), first_frame(a + d)
        cur = None
        for f in range(fa, fb + 1):
            outside = f < fb and not (0 <= f < nf and bf[f])
            if outside and cur is None:
                cur = f
            elif not outside and cur is not None:
                v2burns.append({"id": e.id, "f0": cur, "f1": f}); cur = None
    return {"html": html, "page": page, "rules": rules, "foot": foot, "burns": burns, "audio": audio, "removed": removed,
            "bwins": bwins, "bf": bf, "holds": holds, "segs": segs, "reel": reel, "identity": identity, "why_identity": why_identity,
            "v2burns": v2burns, "blend": [e.id for e in blendels], "vig": vig}


def media_frame(ms, start, f):
    """the source frame a <video> (data-media-start ms, data-start start) shows at frame f of its page: HyperFrames extracts the
    source from ms at the page's rate (`-ss ms -t dur -vf fps=30`: frame 0 = the first source frame at or after ms) and shows
    extracted frame floor((t - start) x fps + 1e-9). A moved copy starts on that source frame exactly (frame-aligned media start:
    a start between two frames made the extraction round its first frame away - "captured 12 of 13 frames")"""
    x = ms * FPS
    f0 = int(round(x)) if abs(x - round(x)) < 1e-6 else int(math.ceil(x - 1e-9))   # just after a frame's time = the next frame (as HF)
    return f0 + int(math.floor((f / FPS - start) * FPS + 1e-9))


def ms_attr(mf):
    """data-media-start for source frame mf: a hair BEFORE its time - HyperFrames starts on the first frame at or after the value, and
    mf / 30 written with 6 decimals can land just after the frame ("0.166667" > 5/30: it started one frame late)"""
    return f"{max(0.0, (mf - 0.001) / FPS):.6f}"


def _close_gaps(flags, gap):
    n = len(flags); f = 0
    while f < n:
        if flags[f]:
            g = f
            while g < n and flags[g]:
                g += 1
            h = g
            while h < n and not flags[h] and h - g < gap:
                h += 1
            if h < n and flags[h] and h - g <= gap:
                for x in range(g, h):
                    flags[x] = True
            f = g if g > f else f + 1
        else:
            f += 1


def _runs(flags):
    out, f, n = [], 0, len(flags)
    while f < n:
        if flags[f]:
            g = f
            while g < n and flags[g]:
                g += 1
            out.append((f, g)); f = g
        else:
            f += 1
    return out


# ------------------------------------------------------------------ writing gfx.html
_TAG = re.compile(r"<(video|img|div|audio)\b[^>]*>", re.I)


def _attr(tag, name):
    m = re.search(r'\s' + re.escape(name) + r'="([^"]*)"', tag)
    return m.group(1) if m else None


def _set_attr(tag, name, val):
    """set an attribute in the OPENING tag (`tag` may be a whole element: <video ...></video> - an attribute added to its end landed
    in the closing tag, where the browser ignores it: a light leak's copy then played from its first frame)"""
    if _attr(tag, name) is None:
        return re.sub(r"^(<[^>]*?)(\s*/?>)", lambda m: f'{m.group(1)} {name}="{val}"{m.group(2)}', tag, count=1)
    return re.sub(r'(\s' + re.escape(name) + r'=")[^"]*(")', lambda m: m.group(1) + str(val) + m.group(2), tag, count=1)


def _element_span(html, eid):
    """(start, end) of the element with this id in the page text: <video ...></video>, <img ... />, <audio ...></audio>"""
    m = re.search(r'<(video|img|audio)\b[^>]*\sid="' + re.escape(eid) + r'"[^>]*>', html)
    if not m:
        return None
    end = m.end()
    if m.group(1).lower() in ("video", "audio"):
        c = html.find(f"</{m.group(1)}>", end)
        if c >= 0 and not re.search(r"<(video|img|div|audio)\b", html[end:c]):
            end = c + len(m.group(1)) + 3
    return m.start(), end


def write_gfx(part, A):
    """hf/gfx.html + hf/gfx_map.json from the analysis"""
    html = A["html"]
    reel, nr = A["reel"], len(A["reel"])
    bwins = A["bwins"]
    clones = {}                                       # removed id -> [(f0, f1)] frames it is cloned for (inside baked windows)
    for e in A["foot"] + A["burns"]:
        a, d = _win(e)
        fa, fb = first_frame(a), first_frame(a + d)
        for w0, w1 in bwins:
            x0, x1 = max(fa, w0), min(fb, w1)
            if x1 > x0:
                clones.setdefault(e.id, []).append((x0, x1))
    # element by element: audio out, footage / burns -> a hidden placeholder + their clones
    for e in A["audio"] + A["foot"] + A["burns"] + ([A["vig"]] if A.get("vig") is not None else []):
        if e.tag == "div":                             # the vignette: a placeholder (its picture goes on its own track)
            html, n = re.subn(r'<div id="' + re.escape(e.id) + r'"[^>]*>\s*</div>', f'<div id="{e.id}" data-rona-fast="out" style="display:none"></div>',
                              html, count=1)
            if not n:
                raise FastError(f"could not find {e.id} in the page")
            continue
        sp = _element_span(html, e.id) if e.id else None
        if sp is None:
            if e.tag == "audio":                       # an audio tag without id
                continue
            raise FastError(f"could not find {e.id} in the page")
        tag = html[sp[0]:sp[1]]
        rep = ""
        if e.tag != "audio":
            rep = f'<div id="{e.id}" data-rona-fast="out" style="display:none"></div>'
            a, d = _win(e)
            ms = float(_attr(tag, "data-media-start") or 0)
            for n, (x0, x1) in enumerate(clones.get(e.id, [])):
                t0 = x0 / FPS
                ct = re.sub(r'\sid="[^"]*"', f' id="{e.id}__{n}"', tag, count=1)
                ct = re.sub(r'\sclass="([^"]*)"', lambda m: f' class="{m.group(1)} yc-{e.id}"', ct, count=1)
                # its own window: from frame x0 to x1 (whole frames), media moved on by the same amount
                ct = _set_attr(ct, "data-start", f"{t0 - EPS:.6f}")
                ct = _set_attr(ct, "data-duration", f"{(x1 - x0) / FPS:.6f}")
                if e.tag == "video":
                    ct = _set_attr(ct, "data-media-start", ms_attr(media_frame(ms, a, x0)))
                rep += ct
        html = html[:sp[0]] + rep + html[sp[1]:]
    html = re.sub(r"<audio\b[^>]*>\s*</audio>", "", html)          # any audio tag left (no id)
    # the reel: every timed element onto reel time
    ident = A["identity"]

    def remap(m):
        tag = m.group(0)
        if _attr(tag, "data-composition-id") is not None:
            return _set_attr(tag, "data-duration", f"{(nr - 0.5) / FPS:.6f}")
        s, d = _attr(tag, "data-start"), _attr(tag, "data-duration")
        if s is None or d is None or ident:
            return tag
        try:
            s, d = float(s), float(d)
        except ValueError:
            return tag
        fa, fb = first_frame(s), first_frame(s + d)
        n0, n1 = bisect.bisect_left(reel, fa), bisect.bisect_left(reel, fb)
        if n1 <= n0:                                    # never on a captured frame (cannot happen: its edges are captured)
            return _set_attr(_set_attr(tag, "data-start", f"{nr / FPS + 1:.6f}"), "data-duration", "0.001")
        f0 = reel[n0]
        out = _set_attr(tag, "data-start", f"{n0 / FPS - EPS:.6f}")
        out = _set_attr(out, "data-duration", f"{(n1 - n0) / FPS:.6f}")
        if tag.lower().startswith("<video"):           # the same media frame at every captured frame (see media_frame)
            ms = float(_attr(tag, "data-media-start") or 0)
            out = _set_attr(out, "data-media-start", ms_attr(media_frame(ms, s, f0)))
        return out
    body_at = html.find("<body")
    html = html[:body_at] + _TAG.sub(remap, html[body_at:])
    # the script: tweens on a cloned element drive its clones; the master timeline maps reel time to part time
    for eid in clones:
        html = re.sub(r"([\"'])#" + re.escape(eid) + r"(?=[\"'\s.:,>\[])", r"\1.yc-" + eid, html)
    reg = 'window.__timelines["main"] = tl;'
    if reg not in html:
        raise FastError("the page does not register its timeline the usual way")
    if not ident:
        segs = [[s["r"], s["f0"], 1] for s in A["segs"] if s["kind"] == "hold"] + \
               [[s["r"] + 1, s["f1"] - 1, 1] for s in A["segs"] if s["kind"] == "hold"] + \
               [[s["r"], s["f0"], s["n"]] for s in A["segs"] if s["kind"] == "run"]
        segs.sort()
        js = ("const __M=" + json.dumps(segs, separators=(",", ":")) + ";"
              "function __map(t){const n=Math.round(t*30);let lo=0,hi=__M.length-1;while(lo<hi){const m=(lo+hi+1)>>1;"
              "if(__M[m][0]<=n)lo=m;else hi=m-1;}const s=__M[lo];const k=Math.min(Math.max(n-s[0],0),s[2]-1);return (s[1]+k)/30;}"
              f"const R=gsap.timeline({{paused:true}});R.to({{__d:0}},{{__d:1,duration:{(nr - 0.5) / FPS:.6f},ease:\"none\"}},0);"
              "const __tt=R.totalTime.bind(R);"
              "R.totalTime=function(v,s){if(!arguments.length)return __tt();__tt(v,s);tl.totalTime(__map(v),s);return R;};"
              "R.seek=function(v,s){return R.totalTime(typeof v===\"number\"?v:0,s);};"
              "R.time=function(v,s){if(!arguments.length)return __tt();return R.totalTime(v,s);};"
              'window.__timelines["main"] = R;')
        html = html.replace(reg, js)
    if os.environ.get("RONA_FAST_TRUE_COLOUR", "1") != "0":
        html = true_colour(part.hf, html)
    open(os.path.join(part.hf, "gfx.html"), "w", encoding="utf-8").write(html)
    m = {"v": VERSION, "part": part.k, "frames": part.nf, "reel": nr, "identity": ident, "why_identity": A["why_identity"],
         "segs": A["segs"], "holds": A["holds"], "baked": A["bwins"], "v2burns": A["v2burns"], "blend": A["blend"], "vig": A.get("vig") is not None,
         "sig": hashlib.sha1(A["html"].encode("utf-8")).hexdigest()[:16]}
    json.dump(m, open(os.path.join(part.hf, "gfx_map.json"), "w", encoding="utf-8"), indent=0)
    return m


def _tc_one(src, dst):
    tmp = dst + ".tmp.mp4"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-fps_mode", "passthrough",
                        "-vf", "colormatrix=src=bt709:dst=bt601", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
                        "-x264-params", "keyint=15:min-keyint=1:scenecut=0:bframes=0:open-gop=0", "-pix_fmt", "yuv420p",
                        "-color_range", "tv", "-an", "-movflags", "+faststart", tmp], capture_output=True, text=True, errors="replace")
    if r.returncode or not os.path.isfile(tmp):
        raise FastError(f"could not prepare {os.path.basename(src)} for the graphics: {(r.stderr or '').strip()[-300:]}")
    os.replace(tmp, dst)


def true_colour(hf, html):
    """the footage the graphics page draws (a shot inside a transition, a template's background clip, a web card's backdrop, a
    light leak kept in the page) in its TRUE colours. HyperFrames reads a video's frames as JPEG pictures, which a browser decodes
    with the old SD colour matrix (BT.601), while the clips are HD (BT.709) - so a studio render shows footage a touch redder /
    greener than the clip itself. In the editor V1 plays the clip with its own (BT.709) colours: the page's footage must match it,
    or a shot would change colour for the frames of a fade into it. Each H.264 clip of hf/media/ the page plays gets a copy re-coded
    for that reading (hf/media709/, same frames, cached) and the page plays the copy."""
    from concurrent.futures import ThreadPoolExecutor
    srcs = sorted(set(re.findall(r'<video\b[^>]*\ssrc="(media/[^"/]+\.mp4)"', html)))
    out = os.path.join(hf, "media709")
    os.makedirs(out, exist_ok=True)
    todo, done = [], set()
    for s in srcs:
        src = os.path.join(hf, "media", s.split("/", 1)[1])
        dst = os.path.join(out, os.path.basename(s))
        if not os.path.isfile(src):
            continue
        done.add(s)
        if not (os.path.isfile(dst) and os.path.getmtime(dst) >= os.path.getmtime(src)):
            todo.append((src, dst))
    if todo:                                          # ~TC_X x each clip, kept until the part's pieces are made (fastexport.run frees them)
        need = TC_X * sum(os.path.getsize(a) for a, _ in todo) + 0.3 * 2**30
        free = shutil.disk_usage(out).free
        if free < need:
            raise FastError(f"not enough free disk space for the true-colour copies of the footage: about {need / 2**30:.1f} GB is needed, "
                            f"{free / 2**30:.1f} GB is free (Free up disk space, then try again)")
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda x: _tc_one(*x), todo))
    return re.sub(r'(<video\b[^>]*\ssrc=")(media/[^"/]+\.mp4)"', lambda m: m.group(1) + ("media709/" + m.group(2)[6:] if m.group(2) in done
                                                                                       else m.group(2)) + '"', html)


def vig_png(slug, k=1):
    """the renderer's vignette as one transparent picture (a 2-frame page holding only #vig, same stylesheet) ->
    projects/<slug>/out/fastx/vig.png; None when part k's page has none"""
    hf = os.path.join(PROJ, f"{slug}_p{k}", "hf")
    html = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    m = re.search(r'<div id="vig" class="clip vig"[^>]*>\s*</div>', html)
    if not m:
        return None
    head = html[:html.index("<body")]
    page = (head + '<body>\n<div id="root" data-composition-id="main" data-start="0" data-duration="0.050" data-width="1920" data-height="1080">\n'
            '<div id="vig" class="clip vig" data-start="0" data-duration="0.050" data-track-index="6"></div>\n</div>\n'
            '<script>window.__timelines = window.__timelines || {};const tl = gsap.timeline({ paused: true });tl.set({}, {}, 0.05);'
            'window.__timelines["main"] = tl;</script>\n</body></html>')
    open(os.path.join(hf, "vig.html"), "w", encoding="utf-8").write(page)
    out = os.path.join(PROJ, f"{slug}_p{k}", "out", "vig")
    shutil.rmtree(out, ignore_errors=True)
    npx = "npx.cmd" if WIN else "npx"
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    with open(os.path.join(hf, "render_vig.log"), "w", encoding="utf-8") as lg:
        r = subprocess.run([npx, "--prefix", ROOT, "hyperframes", "render", "-c", "vig.html", "--format", "png-sequence", "-o", "../out/vig",
                            "-q", "standard", "--workers", "1"], cwd=hf, stdout=lg, stderr=subprocess.STDOUT)
    fr = sorted(glob.glob(os.path.join(out, "frame_*.png")))
    if r.returncode or not fr:
        raise FastError(f"the vignette picture could not be rendered - see {os.path.join(hf, 'render_vig.log')}")
    dst = os.path.join(PROJ, slug, "out", "fastx", "vig.png")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(fr[0], dst)
    shutil.rmtree(out, ignore_errors=True)
    return dst


def gfx_page(slug, k):
    part = PartInfo(slug, k)
    A = analyse(part)
    return write_gfx(part, A), A


# ------------------------------------------------------------------ rendering the reels (several parts at once, like render_parts)
def _gfx_pct(slug, k):
    try:
        t = open(os.path.join(PROJ, f"{slug}_p{k}", "hf", "render_gfx.log"), encoding="utf-8", errors="replace").read()[-4000:]
        m = re.findall(r"(\d{1,3})%", t)
        return int(m[-1]) if m else 0
    except OSError:
        return 0


def render_part(slug, k, workers=None):
    """one part's graphics reel -> projects/<slug>_pK/out/gfx/frame_NNNNNN.png (RGBA). Returns (k, ok, seconds)."""
    hf = os.path.join(PROJ, f"{slug}_p{k}", "hf")
    out = os.path.join(PROJ, f"{slug}_p{k}", "out", "gfx")
    shutil.rmtree(out, ignore_errors=True)
    npx = "npx.cmd" if WIN else "npx"
    t0 = time.time()
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    with open(os.path.join(hf, "render_gfx.log"), "w", encoding="utf-8") as lg:
        w = ["--workers", str(workers)] if workers else []
        r = subprocess.run([npx, "--prefix", ROOT, "hyperframes", "render", "-c", "gfx.html", "--format", "png-sequence", "-o", "../out/gfx",
                            "-q", "standard", *w], cwd=hf, stdout=lg, stderr=subprocess.STDOUT)
    want = (_j(os.path.join(hf, "gfx_map.json")) or {}).get("reel") or 0
    got = len(glob.glob(os.path.join(out, "frame_*.png"))) if os.path.isdir(out) else 0
    return k, r.returncode == 0 and got == want, time.time() - t0


def render(slug, parts, todo=None, jobs=None, say=print, prog=lambda p, w: None, after=None):
    """render the reels of these parts, J at a time (render_parts' sizing: auto_jobs / _workers), one retry alone for a part that
    failed; after(k) runs as soon as part k is done (its pieces are made while the others still render). Returns the failed parts."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from studio import render_parts as RP
    todo = list(todo or range(1, parts + 1))
    jobs = jobs or RP.auto_jobs()
    live = max(1, min(jobs, len(todo)))
    done, failed, stop = set(), [], threading.Event()

    def watch():
        while not stop.wait(15):
            pc = [100 if k in done else _gfx_pct(slug, k) for k in todo]
            prog(sum(pc) / len(pc), f"{len(done)}/{len(todo)} parts done" + "".join(f", p{k} {p}%" for k, p in zip(todo, pc) if k not in done and p))
    threading.Thread(target=watch, daemon=True).start()
    try:
        with ThreadPoolExecutor(live) as ex:
            for fut in as_completed([ex.submit(render_part, slug, k, RP._workers(live)) for k in todo]):
                k, ok, sec = fut.result()
                say(f"graphics of part {k}/{parts} {'ok' if ok else 'FAILED'} in {sec / 60:.1f} min")
                if ok:
                    done.add(k)
                    if after:
                        after(k)
                else:
                    failed.append(k)
        for k in failed[:]:                                              # one retry, alone (RAM can be tight with several at once)
            k, ok, sec = render_part(slug, k, RP._workers(1))
            say(f"graphics of part {k} retry {'ok' if ok else 'FAILED'}")
            if ok:
                failed.remove(k); done.add(k)
                if after:
                    after(k)
    finally:
        stop.set()
    return failed


# ------------------------------------------------------------------ the reel -> editor pieces
def _png(path):
    import cv2
    from studio import cvsafe
    # cvsafe.imread = cv2.imread, also in a project folder with non-English letters (bug, 2026-11-12: a tool folder under
    # OneDrive\<Arabic name> - cv2.imread gave None there, every graphics frame "could not be read")
    a = cvsafe.imread(path, cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FastError(f"a graphics frame could not be read: {path}")
    return a


def page_bg(html):
    """the page's own background colour (html / body background: what a normal render shows where nothing is drawn) as BGR"""
    col = None
    for sel, body in _css_rules(html):
        if any(x.strip() in ("html", "body") for x in sel.split(",")):
            v = _decl(body, "background") or _decl(body, "background-color") or ""
            m = re.search(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", v)
            if m:
                h = m.group(1)
                h = "".join(c * 2 for c in h) if len(h) == 3 else h
                col = (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))
            elif re.search(r"\b(black)\b", v):
                col = (0, 0, 0)
    return col or (0, 0, 0)


def _flatten(path, bg):
    """a reel frame laid on the page's background (straight alpha, as the normal render composites it) -> a whole RGBA frame"""
    import numpy as np
    from studio import cvsafe
    a = _png(path)
    if a.ndim < 3 or a.shape[2] < 4:
        return
    al = a[..., 3:4].astype(np.float32) / 255.0
    rgb = a[..., :3].astype(np.float32) * al + np.array(bg, np.float32) * (1.0 - al)
    out = np.dstack([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), np.full(a.shape[:2], 255, np.uint8)])
    if not cvsafe.imwrite(path, out):                  # (= cv2.imwrite; it wrote nothing in a non-English folder - bug 2026-11-12)
        raise FastError(f"a graphics frame could not be written: {path}")


def reel_frames(m):
    """the part frame each reel frame shows (gfx_map segs: a run frame by frame, a still stretch as its first and last frame)"""
    out = [0] * int(m.get("reel") or 0)
    for sg in m.get("segs") or []:
        if sg["kind"] == "hold":
            out[sg["r"]], out[sg["r"] + 1] = sg["f0"], sg["f1"] - 1
        else:
            for i in range(sg["n"]):
                out[sg["r"] + i] = sg["f0"] + i
    return out


def _kind(path):
    """'opaque' | 'alpha' | 'empty' for one reel frame"""
    a = _png(path)
    if a.ndim < 3 or a.shape[2] < 4:
        return "opaque"
    al = a[..., 3]
    mn, mx = int(al.min()), int(al.max())
    return "opaque" if mn == 255 else "empty" if mx == 0 else "alpha"


def part_offsets(slug, parts):
    """[(part k, plan time of its local 0, its first frame on the 30 fps timeline, its frames)]"""
    plan = _j(os.path.join(PROJ, slug, "plan.json")) or {}
    gstart = {s["id"]: float(s.get("start", 0)) for s in plan.get("shots") or []}
    out = []
    for k in range(1, parts + 1):
        p = PartInfo(slug, k)
        ps = p.plan.get("shots") or []
        off = 0.0 if k == 1 or not ps else gstart.get(ps[0]["id"], 0.0)
        out.append((k, off, int(math.floor(off * FPS + 0.5)), p.nf))
    return out


def _encode(seq_dir, n, dst, kind, keys, prores=True):
    """seq_dir/%06d.png (n frames) -> dst: 'alpha' = ProRes 4444 with its alpha (or PNG-in-MOV, stream copy), 'opaque' = H.264 with a
    keyframe at every piece start and every 0.5 s (an editor starts every piece on its first frame at once)"""
    src = ["-framerate", str(FPS), "-start_number", "0", "-i", os.path.join(seq_dir, "%06d.png"), "-frames:v", str(n)]
    col = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    if kind == "alpha" and not prores:                 # the PNGs themselves, stream-copied into a .mov (lossless, no encode)
        args = src + ["-c:v", "copy"]
    elif kind == "alpha":
        args = src + ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4444",
                      "-qscale:v", "11", "-vendor", "apl0", *col]
    else:
        from studio.premiere import _kf_args
        args = src + ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                      "-x264-params", "keyint=15:min-keyint=1:scenecut=0:bframes=0:open-gop=0", *_kf_args([x for x in keys if x > 0]),
                      *col, "-movflags", "+faststart"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args, dst], capture_output=True, text=True, errors="replace")
    if r.returncode or not os.path.isfile(dst):
        raise FastError(f"could not write {os.path.basename(dst)}: {(r.stderr or '').strip()[-300:]}")


def pieces(slug, k, F0, prores=True, say=print):
    """part k's reel -> out/fastx/p<k>/: gfx.mov (the frames with transparency), full.mp4 (the whole frames), stills; returns the
    V3 rows [{t0, t1 (timeline frames), file, in (frame in file), kind}] or None when a still stretch did not hold still (the part
    is then rendered again without stills)"""
    pd = os.path.join(PROJ, f"{slug}_p{k}")
    m = _j(os.path.join(pd, "hf", "gfx_map.json")) or {}
    fdir = os.path.join(pd, "out", "gfx")
    frames = sorted(glob.glob(os.path.join(fdir, "frame_*.png")))
    if len(frames) != m.get("reel"):
        raise FastError(f"part {k}: {len(frames)} graphics frames instead of {m.get('reel')}")
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        kinds = list(ex.map(_kind, frames))
    # a baked moment is drawn WITH its footage: its frames are whole in the render. Where nothing covered a pixel (a whip's gap between
    # the two shots, a push's edge) the capture is transparent - laid on the page's background it is the render's frame, and it goes to
    # the whole-frame piece; in the .mov, V1's sharp footage would show through where the render is black
    bset = {f for a, b in m.get("baked") or [] for f in range(a, b)}
    if bset:
        pf = reel_frames(m)
        flat = [i for i, f in enumerate(pf) if f in bset and kinds[i] != "opaque"]
        if flat:
            bg = page_bg(open(os.path.join(pd, "hf", "gfx.html"), encoding="utf-8").read())
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(lambda i: _flatten(frames[i], bg), flat))
            for i in flat:
                kinds[i] = "opaque"
    out = os.path.join(PROJ, slug, "out", "fastx", f"p{k}")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    stills = os.path.join(PROJ, slug, "out", "fastx", "stills")
    os.makedirs(stills, exist_ok=True)
    rows, seqs = [], {"alpha": [], "opaque": []}
    keys = {"alpha": [], "opaque": []}
    import numpy as np
    for s in sorted(m["segs"], key=lambda s: s["r"]):
        if s["kind"] == "hold":
            a, b = _png(frames[s["r"]]), _png(frames[s["r"] + 1])
            if a.shape != b.shape or int(np.abs(a.astype(np.int16) - b.astype(np.int16)).max()) > 2:
                say(f"part {k}: frames {s['f0']}-{s['f1']} were meant to stand still but moved - rendering this part again in full")
                return None
            if kinds[s["r"]] == "empty":
                continue
            h = hashlib.sha1(open(frames[s["r"]], "rb").read()).hexdigest()[:16]
            dst = os.path.join(stills, f"{h}.png")
            if not os.path.exists(dst):
                shutil.copy2(frames[s["r"]], dst)
            rows.append({"t0": F0 + s["f0"], "t1": F0 + s["f1"], "file": dst, "in": 0, "kind": "still"})
            continue
        n = s["r"]
        while n < s["r"] + s["n"]:                                     # a run: split where the frame kind changes
            kd = kinds[n]
            e = n
            while e < s["r"] + s["n"] and kinds[e] == kd:
                e += 1
            f0 = s["f0"] + (n - s["r"])
            if kd != "empty":
                keys[kd].append(len(seqs[kd]))
                rows.append({"t0": F0 + f0, "t1": F0 + f0 + (e - n), "file": kd, "in": len(seqs[kd]), "kind": kd})
                seqs[kd] += frames[n:e]
            n = e
    for kd, lst in seqs.items():
        if not lst:
            continue
        sd = os.path.join(out, f"seq_{kd}")
        os.makedirs(sd, exist_ok=True)
        for i, f in enumerate(lst):
            d = os.path.join(sd, f"{i:06d}.png")
            try:
                os.link(f, d)
            except OSError:
                shutil.copy2(f, d)
        dst = os.path.join(out, "gfx.mov" if kd == "alpha" else "full.mp4")
        _encode(sd, len(lst), dst, kd, keys[kd], prores)
        shutil.rmtree(sd, ignore_errors=True)
        for r in rows:
            if r["file"] == kd:
                r["file"] = dst
    json.dump({"v": VERSION, "rows": rows, "F0": F0, "kinds": {x: kinds.count(x) for x in ("alpha", "opaque", "empty")}},
              open(os.path.join(out, "pieces.json"), "w", encoding="utf-8"), indent=0)
    shutil.rmtree(fdir, ignore_errors=True)                            # the PNG reel is no longer needed
    return rows


def burns_v2(slug, k, F0):
    """part k's light leaks / film burns / money rain outside the baked windows -> V2 rows (their own file, Screen, opacity keys)"""
    from studio import premiere as PR
    pd = os.path.join(PROJ, f"{slug}_p{k}")
    m = _j(os.path.join(pd, "hf", "gfx_map.json")) or {}
    if not m.get("v2burns"):
        return []
    page = PR.Page(os.path.join(pd, "hf", "index.html"), W, H)
    rows = []
    for b in m["v2burns"]:
        e = page.by_id.get(b["id"])
        if e is None or not e.a.get("src"):
            continue
        a, d = _win(e)
        ms = float(e.a.get("data-media-start") or 0)
        src = os.path.normpath(os.path.join(pd, "hf", e.a["src"]))
        okeys = []
        if page.tw.get(e.id):
            for f in range(b["f0"], b["f1"] + 1):
                v = page.value(e, "opacity", f / FPS)
                okeys.append(((F0 + f) / FPS, round(100 * (float(v) if PR._num(v) else 1.0), 2)))
            if all(abs(o - 100) < 0.5 for _, o in okeys):
                okeys = []
        rows.append({"t0": F0 + b["f0"], "t1": F0 + b["f1"], "file": src, "in": media_frame(ms, a, b["f0"]), "kind": "burn",
                     "name": os.path.basename(src), "okeys": okeys})
    return rows


# ------------------------------------------------------------------ the sound master without a video
def _up(path):
    ch = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.strip().split(",")[0]
    return "pan=stereo|c0=c0|c1=c0" if ch == "1" else "aformat=channel_layouts=stereo"   # a mono voice on both sides at full level


def carrier(slug, parts=None):
    """the render's own soundtrack when the engine sounds are off (the sound-design skill's flow), on the plan clock: what each render part plays
    - its voice slice (projects/<slug>_pK/voice_part.mp3, cut by studio.slice: re-encoded, it sits ~0.5 dB under the project's voice
    file) - laid end to end at the parts' exact plan times (a render in parts runs late; this does not), padded to the video's length
    (words.json duration + 0.4 s), 48 kHz stereo. Without built parts: the project's voice-over file itself."""
    from studio import ffmix
    wd = _j(os.path.join(PROJ, slug, "words.json")) or {}
    total = float(wd["duration"]) + 0.4
    dst = os.path.join(PROJ, slug, "sound", "fast_carrier.wav")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    from studio.sounddesign import _fresh
    _fresh(dst)
    rows = []
    if parts:
        offs = part_offsets(slug, parts)
        for i, (k, off, _, _) in enumerate(offs):
            a = (_j(os.path.join(PROJ, f"{slug}_p{k}", "words.json")) or {}).get("audio")
            if not a or not os.path.isfile(a):
                rows = []; break
            rows.append((a, (offs[i + 1][1] if i + 1 < len(offs) else total) - off))
    if rows:
        args = ["ffmpeg", "-v", "error", "-y"]
        parts_f = []
        for i, (a, ln) in enumerate(rows):
            args += ["-i", a]
            parts_f.append(f"[{i}:a]aresample=48000,{_up(a)},{ffmix.pad_to(ln)},atrim=0:{ln:.6f},asetpts=N/SR/TB[v{i}]")
        parts_f.append("".join(f"[v{i}]" for i in range(len(rows))) + f"concat=n={len(rows)}:v=0:a=1,{ffmix.pad_to(total)},atrim=0:{total:.3f}[out]")
        args += ["-filter_complex", ";".join(parts_f), "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", dst]
    else:
        audio = wd.get("audio")
        audio = audio if audio and os.path.isabs(audio) else os.path.join(ROOT, audio or "")
        if not os.path.isfile(audio):
            raise FastError("the voice-over file of this project is missing (words.json -> audio)")
        args = ["ffmpeg", "-v", "error", "-y", "-i", audio, "-af", f"aresample=48000,{_up(audio)},{ffmix.pad_to(total)},atrim=0:{total:.3f}",
                "-c:a", "pcm_s16le", "-ar", "48000", dst]
    r = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise FastError(f"could not prepare the voice for the sound pass: {r.stderr[-300:]}")
    return dst


def sound_master(slug, no_sfx=False, auto_cues=False, say=print, parts=None):
    """the sound pass on the voice alone -> (master wav, carrier). Cues: sound/cues.json (the sound-design agents), or with
    auto_cues / "Without sound effects" the rule-based draft (sounddesign auto, no video)"""
    from studio import sounddesign as S
    car = carrier(slug, parts)
    cues = os.path.join(PROJ, slug, "sound", "cues.json")
    if no_sfx or auto_cues or not os.path.isfile(cues):
        S.auto(slug, None, apply_=False, no_sfx=True if no_sfx else None)
    out = os.path.join(PROJ, slug, "sound", "fast_master.wav")
    S._fresh(out)                                     # an earlier export links its master: a new file, never that one rewritten
    S.apply(slug, car, out=out, stems=True, no_sfx=no_sfx, audio_only=True)
    return out, car
