# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Step 4 (HyperFrames): plan.json + media -> projects/<slug>/hf/index.html  (then `npx hyperframes render`).

Everything animated is GSAP on a paused timeline, driven by the real word timings:
  shots (video / image with Ken-Burns / animated cards) + transitions (fade, push, zoom-through, whip)
  overlays on footage (lower-third, count-up stat, pop tag), accent wipe + flash on beats,
  word-by-word captions, vignette, SFX.
A style's own grammar - its STYLE "plan" keys footage_motion, cut_mix + dissolve_len, lands, sfx_map (studio/stylekeys.py) - replaces
the camera on its footage clips, the transition of each cut, the moment its templates come on and their sounds; absent = as before.
The video's own language (studio/vlang.py, 2026-11-15): the page says it (<html lang>), every counter on it writes its numbers that
way (the templates' en-US formats, a member's style's too) and the timing never anchors a template on its common words - English as
before. A list template drawn for it (one the tool ships, or its fn.line_times = True) gets `times`: one start per line, each on its
word (studio/tplsync.py times_key / line_times).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import html, json, os, re, shutil, subprocess, sys, itertools, wave
from concurrent.futures import ThreadPoolExecutor
from studio import tplsync as TS
from studio import gtakit as GK
from studio import stillmotion as SM
from studio import stylekeys as SK                       # a style's own camera / cuts / template timing / sounds (STYLE plan keys)
from studio import vlang as VL                           # the video's own language: the page's, its numbers', its common words
from studio import webcard as WC                         # where a website card's zoom ends: on the page's own text (2026-11-16)

W, H = 1920, 1080
T = 0.42  # transition length (s); the incoming clip is fully in exactly at the shot's start
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library")
SFX_DIR = os.path.join(_LIB, "sfx")
BG_DIR = os.path.join(_LIB, "bg")                 # looping backdrops (grid-dots / grid-warp / topo)
ICON_DIR = os.path.join(_LIB, "icons")             # stickers + icons.json (trigger words), see tools/import_icons.py
FX_DIR = os.path.join(_LIB, "fx")                 # burn-XX.mp4: 0.32 s film-burn / light-leak flashes (screen blend)
SFX_VOL = {"money": 0.22, "riser": 0.16, "type": 0.20, "pop": 0.32, "burn": 0.30, "film": 0.30, "glitch": 0.26, "wipe": 0.40, "tv": 0.22}
MONEY_RE = re.compile(r"[$€£]|cost|price|revenue|sales|billion|million|euro|dollar|\bsek\b|\busd\b|profit|margin", re.I)
FONT_DISPLAY = "'Montserrat','Arial Black',sans-serif"
FONT_TEXT = "'Inter','Segoe UI',Arial,sans-serif"
MOVES = ["zoom_in", "pan_right", "zoom_out", "pan_left", "focus", "pan_up", "pan_down"]
TRANS = ["fade", "push", "zoomthru", "whip", "fade", "push"]
OV_MT = {"lower_third": "lower", "stat": "plate", "tag": "pill"}   # a themed video's overlay -> the motion template drawing it
OV_LEAD = {"plate": 0.6, "bigstat": 1.0, "highlight": 1.0, "typewriter": 0.5, "spaced": 0.3}   # ... how long before it lands it
#                                                                                                 starts to appear (else 0.15 s)


def esc(s):
    return html.escape(str(s), quote=True)


class Words:
    def __init__(self, words):
        self.w = words

    def find(self, term, after=0.0, before=1e9):
        term = term.lower().strip(".,!?'\"")
        for x in self.w:
            if x["s"] >= before:
                break
            if x["s"] >= after - 0.01 and x["w"].lower().strip(".,!?'\"").startswith(term):
                return x["s"]
        return None


def auto_icons(shots, words, reg, gap=12.0):
    """Pop a sticker when the narrator says one of its trigger words (library/icons/icons.json).
    At most one every `gap` s, never on cards / screenshot cards / over another overlay, no sticker repeated within 5."""
    try:
        index = json.load(open(os.path.join(ICON_DIR, "icons.json")))
    except Exception:
        return 0
    single, phrases = {}, []
    for it in index:
        for w in it["words"]:
            (phrases.append((w.lower().split(), it["file"])) if " " in w else single.setdefault(w.lower(), it["file"]))
    def match(i):
        for ph, f in phrases:
            if [x["w"].lower().strip(".,!?'\"") for x in words[i:i + len(ph)]] == ph:
                return f
        t = words[i]["w"].lower().strip(".,!?'\"")
        if t in single:
            return single[t]
        for k, f in single.items():
            if k.endswith("*") and t.startswith(k[:-1]) and len(t) >= len(k) - 1:
                return f
        return None
    last_t, recent, n = -1e9, [], 0
    si = 0
    for i, x in enumerate(words):
        t = x["s"]
        while si + 1 < len(shots) and shots[si + 1]["start"] <= t:
            si += 1
        s = shots[si]
        if t - last_t < gap or t < 2.0 or t > float(s.get("_own_end", s["end"])) - 1.6:   # (a holder: its own cut, 2026-11-23)
            continue
        r = reg.get(str(s["id"]), {})
        if s["kind"] == "card" or not r.get("file") or r.get("platform") == "web" or s.get("layout") == "inset" or s.get("_held"):
            continue                                       # (_held: an earlier shot's overlay stays on over this one - studio/gtakit.py)
        busy = any(abs((s["start"] + o.get("at", 0.8)) - t) < o.get("dur", 3.2) + 0.5 for o in s.get("overlays", []) if o["type"] != "icon")
        if busy:
            continue
        f = match(i)
        if not f or f in recent:
            continue
        s.setdefault("overlays", []).append({"type": "icon", "file": f, "at": t - s["start"], "dur": 2.4})
        last_t = t; recent = (recent + [f])[-5:]; n += 1
    return n


STILL_HOLD = 4.5     # (Muse autopilot) a still on screen longer than this (s) is cut into details of itself, one every ~STILL_SEG s
STILL_SEG = 3.0      # (2026-12-20, the owner: "2-4 seconds max, 6 s on one picture bores the viewer" - was 6.5 / 4.2)
STILL_CROPS = ((-6, -4), (6, 3), (-5, 5), (5, -5))   # the details' places (xPercent, yPercent) at the punched-in scale


def still_n(dur):
    """how many pieces a still on screen dur s is cut into (1: none - STILL_HOLD or less)"""
    return 1 if dur <= STILL_HOLD else max(2, int(-(-dur // STILL_SEG)))


def still_cuts(sel, start, dur):
    """a still on screen dur s (over STILL_HOLD): after its own move's first ~STILL_SEG s, hard cuts to punched-in details of the same
    photo (each tween sets scale + xPercent + yPercent, so it wins over a move that runs the whole shot) -> js ("" when short)"""
    if dur <= STILL_HOLD:
        return ""
    n = still_n(dur); seg = dur / n; out = []
    for i in range(1, n):
        s0, s1 = (1.30, 1.38) if i % 2 else (1.12, 1.20)
        lim = (s0 - 1) * 50 - 1                         # (never past the photo's edge: at scale s an offset up to (s-1)/2 is safe)
        xp, yp = (max(-lim, min(lim, v)) for v in STILL_CROPS[(i - 1) % len(STILL_CROPS)])
        out.append(f'tl.fromTo("{sel}",{{scale:{s0},xPercent:{xp},yPercent:{yp}}},{{scale:{s1},xPercent:{xp},yPercent:{yp},'
                   f'duration:{seg:.3f},ease:"none"}},{start + i * seg:.3f});')
    return "".join(out)


def motion_js(sel, kind, start, dur, fm=None):
    """Visible (12-20%) motion on a media clip; transform-origin set in CSS. fm = the style's own "footage_motion" for a clip
    (studio/stylekeys.py: "push", "push:<% a second>", "punch"; "none" draws no move - the caller skips it); None = the default."""
    e = "none"
    if kind == "hud":       # the member's / an opted-in creator's gameplay (GTA's HUD ~8-15 px from the edges is the proof): a gentle
        return f'tl.fromTo("{sel}",{{scale:1.0}},{{scale:1.012,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'   # drift, never the push
    if kind == "pack":      # (2026-11-16, bug mwjmxkk5) an official GTA 6 pack shot (clip or still): ONE slow push 1.00 -> 1.06 over the
        return "".join(f'tl.fromTo("{sel}",{{scale:{s0:g}}},{{scale:{s1:g},duration:{d:.3f},ease:"{e}"}},{a:.3f});'   # whole shot -
                       for a, d, s0, s1 in SK.pack_segments(fm, start, dur))       # its whole picture stays (premiere._lf_cam: the same)
    if kind == "video" and fm and dur > STILL_HOLD:      # (Muse autopilot) a long clip under the style's own camera: that camera on its
        n = still_n(dur)                                  # first piece, then punched-in cuts every ~STILL_SEG s (one push for 6-9 s bored)
        return "".join(f'tl.fromTo("{sel}",{{scale:{s0:g}}},{{scale:{s1:g},duration:{d:.3f},ease:"{e}"}},{a:.3f});'
                       for a, d, s0, s1 in SK.video_segments(fm, start, dur / n)) + still_cuts(sel, start, dur)
    if kind == "video" and fm:                            # the style's own camera on its footage (premiere._lf_cam plays the same)
        return "".join(f'tl.fromTo("{sel}",{{scale:{s0:g}}},{{scale:{s1:g},duration:{d:.3f},ease:"{e}"}},{a:.3f});'
                       for a, d, s0, s1 in SK.video_segments(fm, start, dur))
    if kind == "video":
        # jump-cut rhythm on ONE clip: every ~3.4 s a hard cut that alternates a wide framing and a punched-in framing
        n = max(1, round(dur / STILL_SEG)); seg = dur / n; out = []
        for i in range(n):
            a = start + i * seg
            s0, s1 = (1.04, 1.14) if i % 2 == 0 else (1.28, 1.40)
            out.append(f'tl.fromTo("{sel}",{{scale:{s0}}},{{scale:{s1},duration:{seg:.3f},ease:"{e}"}},{a:.3f});')
        return "".join(out)
    if dur > STILL_HOLD and not str(kind).startswith("_"):   # (Muse autopilot, 2026-12-16, V0004 review: one photo held 8-12 s
        n = still_n(dur)                                       # with one slow push) a long still is cut like a clip: its own move
        return motion_js(sel, "_" + str(kind), start, dur / n) + still_cuts(sel, start, dur)   # first, then hard cuts between
    #                                                                                         punched-in details of the same photo
    kind = str(kind).lstrip("_")
    if kind == "zoom_out":
        return f'tl.fromTo("{sel}",{{scale:1.22}},{{scale:1.04,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    if kind == "pan_right":
        return f'tl.fromTo("{sel}",{{scale:1.2,xPercent:4}},{{scale:1.2,xPercent:-4,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    if kind == "pan_left":
        return f'tl.fromTo("{sel}",{{scale:1.2,xPercent:-4}},{{scale:1.2,xPercent:4,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    if kind == "pan_up":
        return f'tl.fromTo("{sel}",{{scale:1.2,yPercent:4}},{{scale:1.2,yPercent:-4,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    if kind == "pan_down":
        return f'tl.fromTo("{sel}",{{scale:1.2,yPercent:-4}},{{scale:1.2,yPercent:4,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    if kind == "focus":
        return f'tl.fromTo("{sel}",{{scale:1.04}},{{scale:1.24,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'
    return f'tl.fromTo("{sel}",{{scale:1.0}},{{scale:1.18,duration:{dur:.3f},ease:"{e}"}},{start:.3f});'


_CAM_TW = re.compile(r'tl\.(fromTo|set)\("#([\w-]+)",\{([^{}]*)\}(?:,\{([^{}]*)\})?,(-?[\d.]+)\);')
_CAM_KV = re.compile(r'(\w+):"?([^,"]+)"?')


def shot_cam(root, r, tid, els, js, cs, dur, t_on):
    """2026-11-16 (Rona Studio kit - studio/reapkit.py, ON since 2026-11-17): a template that follows a subject in its shot's own picture
    (fn.shot_cam - the kit's rings, brackets and spotlights) gets that picture as THIS page plays it: its file, the moment of the file
    at the template's start (a clip plays from 0.3 s at its clip start), what the page needs of it (norm_video slows a shorter clip to
    it) and its camera - every scale / xPercent / yPercent tween this page put on the shot's element (motion_js, footage_motion, a
    still's move), read back from the page itself, with the element's transform-origin. Nothing else calls it: a page without such a
    template is the same as before, byte for byte."""
    tag = next((e for e in els if f'id="{tid}"' in e), "")
    mo = re.search(r"transform-origin:\s*([\d.]+)%\s+([\d.]+)%", tag)
    segs = []
    for m in _CAM_TW.finditer("".join(js)):
        if m.group(2) != tid:
            continue
        a, b = dict(_CAM_KV.findall(m.group(3))), dict(_CAM_KV.findall(m.group(4) or ""))
        if not any(k in a or k in b for k in ("scale", "xPercent", "yPercent")):
            continue                                       # (a fade / a transition's opacity: no camera)
        b = b if m.group(1) == "fromTo" else a
        f = lambda d, k, df: float(d[k]) if k in d else df
        s0, x0, y0 = f(a, "scale", 1.0), f(a, "xPercent", 0.0), f(a, "yPercent", 0.0)
        segs.append([round(float(m.group(5)), 3), round(f(b, "duration", 0.5) if m.group(1) == "fromTo" else 0.0, 3),
                     [s0, f(b, "scale", s0)], [x0, f(b, "xPercent", x0)], [y0, f(b, "yPercent", y0)],
                     b.get("ease", "none") if m.group(1) == "fromTo" else "none"])
    video = r.get("kind") == "video"
    return {"file": os.path.join(root, r["file"]), "kind": "video" if video else "image",
            "at": round(0.3 + max(t_on - cs, 0.0), 3) if video else 0.0, "need": round(0.3 + dur + 0.1, 3), "segs": segs,
            "origin": [float(mo.group(1)) / 100.0, float(mo.group(2)) / 100.0] if mo else [0.5, 0.35],
            "inset": " imgwrap" in tag or " bgvid" in tag}


BURN_LEN = (0.30, 0.40)    # a shot's own burn: 9-12 frames (ref7: a film burn of 9-12 f into every name card)


def burn_for(flag, k, films, leaks, glitches, fxmeta):
    """the per-shot burn (the still-motion spec 3c.6): a shot's "burn" = true / "film" (an orange film burn), "leak" (a light leak) or
    "glitch" puts that flash on the cut INTO it, whatever plan "burns" says (it only burns every Nth cut) - the clip of that family
    lasting 9-12 frames (fx.json; a clip it does not list = 0.32 s, as below), turned by the cut's index. None = no flag, or no such
    clip on this PC (library/fx)"""
    if not flag:
        return None
    fam = flag.strip().lower() if isinstance(flag, str) else "film"
    pool = {"film": films, "leak": leaks, "glitch": glitches}.get(fam) or films or leaks
    if not pool:
        return None
    ln = lambda f: float((fxmeta.get(f) or {}).get("dur", 0.32))
    fit = [f for f in pool if BURN_LEN[0] - 1e-6 <= ln(f) <= BURN_LEN[1] + 1e-6] or sorted(pool, key=lambda f: (abs(ln(f) - 0.35), f))[:1]
    return sorted(fit)[k % len(fit)]


def _fit(src):
    """16:9 sources fill the frame; vertical phone clips (Shorts / TikTok / Reels) sit full-height on a blurred copy of
    themselves instead of being cropped to a zoomed-in strip."""
    from studio.rushes import is_vertical
    if is_vertical(src):
        from studio.motion_consumer import VFILL
        return VFILL.replace(",format=yuv420p", "")
    return "fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"


def _vdur(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True, errors="replace").stdout.strip() or 0)
    except ValueError:
        return 0.0


SLOW_MAX = 2.5             # norm_video slows a short clip this much at most - a held clip never plays longer (_no_empty_cards)


def _slow(d, need):
    """how much norm_video slows a clip of d s that must play need s: a shorter one up to 2.5x (never a frozen last frame), else 1"""
    return min(need / d, SLOW_MAX) if need and d and d < need else 1.0


def norm_video(src, dst, need=None):
    """Closed-GOP, 1080p30, no audio: the renderer seeks frame-exactly only with dense keyframes.
    need = seconds the shot plays from this file: a shorter clip would FREEZE on its last frame until the cut
    (members saw random frozen frames between b-rolls) - it is slowed down to fit instead (max 2.5x, never a hold).
    ffmpeg writes <dst>.tmp, renamed to dst when it is done: an encode cut off half-way (a closed console, a killed build) left a
    broken file under the real name, and a copy that is only made again when it is missing was reused, broken, on every retry."""
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src) and (not need or _vdur(dst) >= need - 0.05):
        return
    d = _vdur(src) if need else 0
    slow = _slow(d, need)
    if slow > 1:
        print(f"[hf_build] {os.path.basename(dst)}: clip {d:.2f}s < shot {need:.2f}s -> slowed {slow:.2f}x (no freeze)"
              + ("  WARNING: still short, replace this shot" if d * slow < need - 0.05 else ""))
    # HDR (HLG/PQ, BT.2020) sources make HyperFrames switch the whole part to 10-bit HDR, which then breaks the
    # stream-copy join (88 s of green in a test video). Tone-map every HDR clip to SDR BT.709 here.
    tr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                         "-of", "csv=p=0", src], capture_output=True, text=True, errors="replace").stdout.strip().strip(",")
    hdr = tr in ("arib-std-b67", "smpte2084")
    tm = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
          "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,") if hdr else ""
    tmp = dst + ".tmp"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-an",
                        "-vf", tm + (f"setpts={slow:.4f}*PTS," if slow > 1 else "") + _fit(src),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-g", "30", "-keyint_min", "30", "-sc_threshold", "0", "-movflags", "+faststart", "-f", "mp4", tmp])
    if r.returncode:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise RuntimeError(f"ffmpeg failed on {src}")
    os.replace(tmp, dst)


def _shot_copies(els, own, hf):
    """the copies templates drew of this page's shot clips (ctx.media names them mm<N>_<file name>.mp4: a blurred background, a
    crossfade, a card's video) -> normalising jobs at THAT shot clip's own need (own = {file stem: (source, need)}). A short clip is
    slowed to fit its shot (norm_video) but its copy was not: carried on to the template's word (tplsync.carry_footage) on the shot's
    slowed clock, the copy started past its own end and HyperFrames stopped the whole part ("captured 0 of expected N frames",
    2026-11-09) - or showed another frame than the shot. Slowed the same way, it is the shot's own picture."""
    jobs = {}
    for name in sorted(set(re.findall(r'src="media/(mm\d+_[^"/\\]+?)\.mp4"', "\n".join(els)))):
        hit = own.get(name.split("_", 1)[1])
        if hit:
            jobs[name] = (hit[0], os.path.join(hf, "media", name + ".mp4"), hit[1])
    return list(jobs.values())


def _guard_media_starts(els, hf):
    """the last check before the page is written: a <video> whose data-media-start is at / past the end of its own file (a style's
    crossfade from a clip that ran short, a copy no rule here foresaw): HyperFrames extracts no frame of it and stops the WHOLE part
    ("Video X captured 0 of expected N frames" - on every retry, at any part count). It plays the last stretch of its file instead,
    and the build says which clip. A <video> inside a clip without a duration of its own goes by the clip around it. -> how many
    it moved"""
    lens, n = {}, 0
    for i, e in enumerate(els):
        if "<video" not in e or "data-media-start" not in e:
            continue
        outer = re.search(r'data-duration="([\d.]+)"', e)

        def fix(m):
            nonlocal n
            tag = m.group(0)
            sv, ms = re.search(r'(?<![\w-])src="([^"]+)"', tag), re.search(r'data-media-start="([\d.]+)"', tag)
            if not sv or not ms or float(ms.group(1)) <= 0.31:       # (the shot clips play from 0.3 s: always inside)
                return tag
            f = os.path.join(hf, sv.group(1))
            if f not in lens:
                lens[f] = _vdur(f) if os.path.isfile(f) else 0.0
            ln, at = lens[f], float(ms.group(1))
            if not ln or at < ln - 1 / 30:
                return tag
            dd = re.search(r'data-duration="([\d.]+)"', tag) or outer
            new = max(0.0, ln - (float(dd.group(1)) if dd else 0.0) - 1 / 30)
            n += 1
            print(f"[hf_build] WARNING {sv.group(1)}: it starts {at:.2f} s into a {ln:.2f} s file - it plays from {new:.2f} s instead "
                  "(HyperFrames would have stopped the whole part on it)")
            return tag.replace(ms.group(0), f'data-media-start="{new:.3f}"', 1)
        els[i] = re.sub(r"<video\b[^>]*>", fix, e)
    return n


# 2026-11-18 (bug mwlagw5z, from a member's report): a picture a template draws - an <img>, a CSS url() - is never a clip. Archive
# Desk+'s ad_date draws its bg as an <img>; a plan with no bg gets the shot's own footage there (build() fills bg / src with it), an
# .mp4 on a video shot, and HyperFrames stopped every such part ("1 composition asset(s) do not match their authored media element
# type (expected: image)" - 6 of 13 parts, twice). Every template that draws a picture slot as a picture (Dispatch, Red Map, Paper
# Collage, War Tech, the item / photo / map cards ... a member's own too) gets a still frame of the clip instead (_picture_stills,
# right after its call); one that draws the clip as a <video> keeps it.
_CLIP_EXT = r"\.(?:mp4|mov|webm|m4v|mkv)"
_IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
_URL_CLIP = re.compile(r"""url\(\s*(["']|&quot;|&#39;)?(media/[^"'&)]+?""" + _CLIP_EXT + r""")(?:["']|&quot;|&#39;)?\s*\)""", re.I)


def _cut_still(clip, at, dst):
    """one frame of clip at `at` s (else its first) -> dst, a JPEG; one newer than the clip is kept (cut once) -> True when it is there"""
    if os.path.isfile(dst) and os.path.getsize(dst) and os.path.getmtime(dst) >= os.path.getmtime(clip):
        return True
    tmp = dst[:-4] + ".tmp.jpg"
    for ss in dict.fromkeys((round(at, 3), 0.0)):
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", clip, "-frames:v", "1", "-q:v", "2", tmp],
                           capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            break
        if os.path.isfile(tmp) and os.path.getsize(tmp):
            os.replace(tmp, dst)
            return True
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False


def _picture_stills(els, n0, hf, file, own, cs, t_on, memo):
    """every picture a template drew (els[n0:]: an <img> src, a CSS url()) that is a CLIP of the page's media -> a still frame of it, a
    JPEG beside it (cut once: memo = {(clip, s): its still}), so HyperFrames never stops the part on a clip in a picture element. The
    frame: on a copy of the shot's own clip (file; ctx.media names it mm<N>_<file name>), the one the shot shows when that picture
    comes on (its element's data-start, else t_on: the shot's clip plays from 0.3 s at cs, slowed as norm_video slowed it - own =
    {file stem: (source, need)}); on any other clip, the first frame a shot shows of it (0.3 s). A <video> keeps its clip. A still
    that cannot be cut: that picture is left out (its <img> goes, its url() is none) - never a stopped part. -> [what it did, for the
    build log]"""
    stem = os.path.splitext(os.path.basename(file))[0].replace(" ", "_") if file else None
    said = []

    def still(rel, start):
        p = os.path.join(hf, rel)
        name = os.path.splitext(os.path.basename(rel))[0]
        mine = bool(stem) and re.fullmatch(r"mm\d+_" + re.escape(stem), name) is not None
        at = 0.3
        if mine:
            src, need = own.get(stem, (file, None))
            at = (0.3 + max(start - cs, 0.0)) / _slow(_vdur(src) if need else 0.0, need)
        ln = _vdur(p) if os.path.isfile(p) else 0.0
        at = round(max(0.0, min(at, ln - 1 / 30)) if ln else at, 3)
        if (rel, at) not in memo:
            out = f"{name}_at{int(round(at * 1000)):06d}.jpg"
            memo[(rel, at)] = "media/" + out if os.path.isfile(p) and _cut_still(p, at, os.path.join(hf, "media", out)) else None
        new = memo[(rel, at)]
        said.append(f"{rel} -> {new} ({at:.2f} s" + (", the frame its shot shows then)" if mine else ")") if new else
                    f"{rel} left out (no still of it could be cut)")
        return new

    for i in range(n0, len(els)):
        e = els[i]
        if not re.search(_CLIP_EXT, e, re.I):
            continue
        outer = re.search(r'data-start="([\d.]+)"', e)

        def when(tag):
            ds = re.search(r'(?<![\w-])data-start="([\d.]+)"', tag) or outer
            return float(ds.group(1)) if ds else t_on

        def img(m):
            tag = m.group(0)
            sv = re.search(r'(?<![\w-])src="(media/[^"]+?' + _CLIP_EXT + ')"', tag, re.I)
            if not sv:
                return tag
            new = still(sv.group(1), when(tag))
            return tag.replace(sv.group(0), f'src="{new}"', 1) if new else ""

        def url(m):
            new = still(m.group(2), when(e))
            return f"url({new})" if new else "none"

        els[i] = _URL_CLIP.sub(url, _IMG_TAG.sub(img, e))
    return said


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve(path, root):
    """Template asset path: absolute, repo-relative ("projects/x/pool/a.jpg") or "media:<shot id>" (that shot's file) - None when
    that shot has no file now (a style device / a card made after the template was written: os.path.join(base, None) raised
    TypeError and the whole render stopped; a shot gone from sources.json raised KeyError): the caller leaves the key out."""
    if path.startswith("media:"):
        main = re.sub(r"_p\d+$", "", root)                     # parts only know their own shots
        for base in (root, main):
            try:
                reg = json.load(open(os.path.join(base, "sources.json"), encoding="utf-8"))
            except (OSError, ValueError):
                continue
            e = reg.get(path[6:].strip())
            f = e.get("file") if isinstance(e, dict) else None
            if isinstance(f, str) and f and os.path.isfile(os.path.join(base, f)):
                return os.path.join(base, f)
        return None
    if os.path.isabs(path):
        return path
    for base in (REPO, root, re.sub(r"_p\d+$", "", root)):    # repo-relative as always; else relative to the PROJECT (a reaped
        c = os.path.join(base, path)                           # style's "pool/x.mp4" - bug mwcu345z), a part finding the main one's
        if os.path.exists(c):
            return os.path.abspath(c)
    return os.path.join(REPO, path)


def _catalog_fn(fn):
    """a member's niche copy of a catalog template (app.reaper seed_theme: <id>_<name> calls the catalog's <name>) -> the catalog
    template it calls (user_styles links it: fn._catalog_fn); any other template -> itself"""
    for _ in range(5):
        nxt = getattr(fn, "_catalog_fn", None)
        if nxt is None or nxt is fn:
            break
        fn = nxt
    return fn


def borrow_theme(mctx, fn):
    """a template from ANOTHER style (a GTA video borrowing Game Hype's zoom, a Deep Dive video Top List's polaroid...): remember its
    style's THEME so _motion_css puts that style's CSS and fonts on the page too - before 2026-11-07 a borrowed template rendered
    with undefined classes (only the plan style's CSS was there). The plan style's own templates and the base ones add nothing. A
    niche copy's wrapper borrows from the catalog template it calls (2026-11-08: the copy's own THEME has only its base style's CSS -
    a device it borrowed from another GTA pack rendered unstyled); its base style's own templates add nothing (that CSS is the copy's).
    A THEME several modules share comes once (2026-11-22: the GTA UI devices, one file per template in studio/gtaui/, share
    studio/motion_gtaui.THEME - a page with two of them got that sheet twice)."""
    fn = _catalog_fn(fn)
    th = getattr(sys.modules.get(getattr(fn, "__module__", "") or ""), "THEME", None)
    if isinstance(th, dict) and th is not mctx.theme and th.get("css"):
        host = mctx.theme.get("css") if isinstance(mctx.theme, dict) else ""
        if isinstance(host, str) and host.startswith(th["css"]):
            return                                         # (the plan style is a copy of that style: its CSS is the page's already)
        if not hasattr(mctx, "borrowed"):
            mctx.borrowed = {}
        if any(t is th for t in mctx.borrowed.values()):
            return                                         # (that sheet is on the page already, under another module's name)
        mctx.borrowed.setdefault(fn.__module__, th)


GH_STAMP_RULE = re.compile(r"(?:(?<=\})|^)[^{}@]*\.ghst(?:w|amp)\b[^{}]*\{[^{}]*\}")


def _caps_off(mctx):
    """the windows the page's templates asked for no captions in: ctx.caps_off = [(start, end)] page seconds (2026-11-23: the GTA UI
    reply's comment while it is big - the captions would say it twice; a Short's device asks the same through hide_caps) -> [(a, b)]
    with b > a, both numbers; [] when none asked (or no motion page)"""
    out = []
    for x in getattr(mctx, "caps_off", None) or []:
        try:
            a, b = float(x[0]), float(x[1])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if b > a and abs(a) < 1e7 and abs(b) < 1e7:           # (never NaN / Infinity: a comparison with NaN is False)
            out.append((a, b))
    return out


def borrowed_css(module, th, accent):
    """a borrowed style's CSS for another style's page - without its restyle of Game Hype's stamp (.ghstw / .ghstamp: Sunset Countdown
    and Reveal Radar draw gh_stamp in their own type on THEIR pages): before 2026-11-08 a gh_stamp took the look of whichever pack was
    borrowed last on the page, so one video showed different stamps part by part. Game Hype's own CSS keeps it."""
    css = th["css"].replace("__A__", accent)
    return css if module == "studio.motion_gamehype" else GH_STAMP_RULE.sub("", css)


def _motion_css(mctx):
    if not mctx:
        return ""
    from studio import motion as M
    th = mctx.theme
    fdir = os.path.join(mctx.hf, "fonts"); os.makedirs(fdir, exist_ok=True)
    for f in os.listdir(M.FONTS):
        shutil.copy(os.path.join(M.FONTS, f), fdir)
    lent = list(getattr(mctx, "borrowed", {}).items())           # styles whose templates this video borrows (module, THEME)
    faces = "".join(f"@font-face{{font-family:'{f}';src:url('fonts/{p}');font-weight:{w}}}"
                    for t in [th] + [t for _m, t in lent] for f, p, w in t.get("faces", []))
    body = M.CSS[M.CSS.index(".clip{"):]         # skip the reset/body rules, keep .clip/.full/.tpl + every template style
    extra = "".join(borrowed_css(m, t, mctx.accent) for m, t in lent)   # before the plan style's own CSS: it wins a clash
    return M.font_css() + faces + body.replace("__Y__", mctx.accent) + extra + th["css"].replace("__A__", mctx.accent)


def _lib_ids(mctx):
    """(RI3 R2f-2, 2026-11-26) the page libraries its templates asked for: ctx.libs, a list only this page builder's own Ctx has (a
    template that draws Text FX - a Reaper scene's title - appends its preset id) -> the ids studio/textfx.py has, sorted and each
    once (the same presets give the same page, whatever order its scenes asked in); [] - textfx never imported - for none"""
    want = getattr(mctx, "libs", None)
    if not want or not isinstance(want, list):
        return []
    from studio import textfx as TF
    return sorted({x for x in want if isinstance(x, str) and x in TF.PRESETS})


def _lib_css(ids):
    """(RI3 R2f-2) the CSS the Text FX markup needs (textfx.css: its .ksfx lines / words / letters), last in the page's <style> -
    nothing without a library: the page as before"""
    if not ids:
        return ""
    from studio import textfx as TF
    return TF.css("ksfx")


def _lib_script(ids):
    """(RI3 R2f-2) the page library in its own <script data-lib>, right before the timeline script: textfx.page_lib - the presets,
    ksfxPlay / ksfxReady once, then its hook (the timeline registers once the fonts loaded and the queued preset calls ran). Never
    in the timeline code: VL.page_numbers rewrites that, and Fast export reads only a bare <script> (the library's own tweens read
    as unreadable there - the whole part captured). Nothing without a library: the page as before. One textfx cannot make is left
    out, said - its texts show without their preset's motion, never a failed part"""
    if not ids:
        return ""
    from studio import textfx as TF
    try:
        return "<script data-lib>\n" + TF.page_lib(ids) + "\n</script>\n"
    except (OSError, ValueError, KeyError) as e:      # (a preset file gone, an id it does not know, one that would end its script)
        print(f"[hf_build] WARNING the Text FX library was left out ({type(e).__name__}: {str(e)[:160]}) - its texts show without "
              f"their preset's motion")
        return ""


def wav_len(path):
    try:
        with wave.open(path) as w:
            return w.getnframes() / w.getframerate()
    except Exception:
        return 1.0


# a style's caption colour: #hex, rgb(...) / rgba(...) or one of CSS's named colours - nothing else (the browser drops a colour it
# does not know, and the words came out BLACK; a quote in one broke the page's timeline script)
CAP_COLOUR = re.compile(r"#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*"
                        r"(?:,\s*(?:[01](?:\.0+)?|0?\.\d+)\s*)?\)", re.I)
CSS_COLOURS = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse
chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta
darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet
deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green
greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral
lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple
mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite
navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink
plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue
slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow
yellowgreen""".split())


def caption_look(plan, da):
    """the word captions' case, pop and resting colour. QUIET SUBTITLES for a style (2026-11-10: a member's reaped documentary style
    needed the words' own case, no pop and not white - the only way was to edit this file, and that edit stopped every automatic
    update). Optional plan keys - a style sets them in its STYLE "plan" (plan_gemini.finish copies them into plan.json, render parts
    keep them): "caption_upper": false = the words as they are written (default CAPS); "caption_pop" = the spoken word's scale, 0.5-2
    (default 1.14; 1, 0 or false = no pop); "caption_rest" = the colour of the words not being said, before and after (#hex,
    rgb(...) or a CSS colour name; default white; a plan's da "rest" - the member's own key - is read too). The spoken word keeps the
    style's accent; the font, size and shadow = .cap{...} in the style's THEME css (it comes after these rules). No key = the page as
    before, byte for byte; a wrong value = a WARNING line and the usual look, never a broken page ("nan" passed float() and wrote
    scale:nan: the timeline script stopped there, a frozen render). -> {"upper": bool, "pop": "1.14", "rest": the timeline's colour,
    "css": .cap's}"""
    lk = plan.get("caption_look") if isinstance(plan, dict) else None   # (2026-12-08) "minimal" = the owner's new subtitles
    if isinstance(lk, str) and lk.strip().lower() == "minimal":         # (CAP_MINI): the words as written, no pop, white in a box
        return {"upper": False, "pop": "1", "rest": "#ffffff", "css": "#fff", "mini": True}
    if lk not in (None, "") and not (isinstance(lk, str) and lk.strip().lower() in ("pop", "bold", "classic")):
        print(f'[hf_build] WARNING plan "caption_look" {lk!r} is not "minimal" or "pop": the usual subtitles')
    up = plan.get("caption_upper")
    if isinstance(up, str):                            # "false" / "no" / "off" written as text
        up = up.strip().lower() not in ("false", "no", "off", "0", "")
    pop = plan.get("caption_pop")
    if pop is None or pop is True:
        pop = 1.14
    else:
        try:
            pop = float(pop)                           # (false = 0)
        except (TypeError, ValueError):
            pop = float("nan")
        if pop == 0:                                   # 0 / false = no pop (a scale of 0 would hide the spoken word)
            pop = 1.0
        elif not 0.5 <= pop <= 2.0:                    # (NaN fails it too)
            print(f"[hf_build] WARNING plan \"caption_pop\" {plan.get('caption_pop')!r} is not a scale from 0.5 to 2: the usual 1.14")
            pop = 1.14
    rest, key = plan.get("caption_rest"), '"caption_rest"'
    if rest in (None, ""):
        rest, key = da.get("rest"), 'da "rest"'
    if rest not in (None, ""):
        c = rest.strip() if isinstance(rest, str) else ""
        if c.lower() in CSS_COLOURS:
            c = c.lower()
        elif not CAP_COLOUR.fullmatch(c):
            print(f"[hf_build] WARNING plan {key} {rest!r} is not a colour (#hex, rgb(...) or a CSS colour name): white words")
            c = ""
        rest = c
    return {"upper": up is None or bool(up), "pop": f"{pop:g}", "rest": rest or "#ffffff", "css": rest or "#fff"}


# the subtitle LINE (2026-12-01, a member's bug report mx4dhlyn: "please let a style choose longer subtitle lines that follow the
# sentence (e.g. a 10-word sentence split 5 + 5, the period ending the second part) instead of the fixed 4 words per caption slide" -
# the 4 was written into the caption loop, and a member's own edit of this file stops every automatic update that changes it)
CAP_WORDS = 4                    # the usual line: up to 4 words, cut early at a word ending with . ? or !
CAP_LINE = 8                     # "sentence": a sentence of up to 8 words is one line, a longer one ceil(n / 8) near-even lines
CAP_PAUSE = 0.8                  # "sentence": a silence this long (s) between two words of a sentence starts a new line
CAP_NEAR = 2                     # "sentence": a cut moves up to this many words off its even point to fall after a , ; : or dash
#                                  (the lines beside such a cut may run to CAP_LINE + CAP_NEAR words: 16 words, a comma after the
#                                  9th = 9 + 7 - the even 8 + 8 left "and" hanging past the comma)
CAP_MIN_CUT = 0.5                # a key's line cut short by a card (no subtitles there): a piece on screen less than this (s) is left
#                                  out - never a flash
CAP_WRAP = ".clip.cap{white-space:normal;left:160px;right:160px;text-wrap:balance}\n"   # a long line wraps inside the frame, its
#                                  bottom where it was (it grows upward); the style's own .cap{...} still sets font, size, shadow
NAMING_OVS = ("lower_third", "fact", "tag", "word", "point")   # overlays that name what the picture shows (a person, a place, a
#                                  thing): left out on a shot that holds another shot's picture (its own search found nothing)
CAP_LIFT = ("html .lt3{bottom:215px}html .doname{bottom:200px}html .doplace{bottom:190px}html .ddbl{bottom:190px}"
            "html .rslam{bottom:210px}html .rid{bottom:210px}")   # (2026-12-16, V0004 review: "Panzergrenadier battalion commander"
#                                  drawn over the subtitle line - the straps' own bottom:60-120px is the line's place; `html .x`
#                                  outranks the templates' own .x rule whatever order the css comes in)
CAP_MINI = (".capmin{bottom:40px;font-family:Arial,'Helvetica Neue',Helvetica,sans-serif;font-weight:700;font-size:46px;"
            "line-height:52px;letter-spacing:0;color:#fff;text-shadow:none;-webkit-text-stroke:0}"
            ".capmin .cbx{display:inline-block;background:rgba(40,40,44,.8);padding:13px 9px}.capmin .w{margin:0 .14em}")
# (2026-12-08) the minimal subtitles (plan "caption_look": "minimal"), as measured on the owner's reference video at 1920x1080:
# 46 px bold white words, a square box 78 px tall, 40 px above the bottom, centred - put before the THEME's css, so a style's
# own .cap{...} still wins
# (2026-12-01 review) every page with the key: a line too big for the frame at its style's size (a THEME .cap{font-size:110px}, long
# words: 12 of them grew past the frame's top) is set smaller until its words sit 24 px inside the frame - measured in the page itself
# (any font, any THEME position), again when its fonts have loaded (HyperFrames waits for them before the first frame). Its own
# <script data-capfit> (no tl. call: the page readers - studio/premiere.py, studio/fastx.py - read only the timeline's script)
CAP_FIT = ('<script data-capfit>/* every subtitle line stays inside the frame: one too big for it at its style\'s size is set smaller */\n'
           '(function(){var M=24;function box(c){var r=null,k,w,a;for(k=0;k<c.children.length;k++){w=c.children[k];'
           'if(!w.offsetWidth&&!w.offsetHeight)continue;a=[c.offsetLeft+w.offsetLeft,c.offsetTop+w.offsetTop,'
           'c.offsetLeft+w.offsetLeft+w.offsetWidth,c.offsetTop+w.offsetTop+w.offsetHeight];'
           'r=r?[Math.min(r[0],a[0]),Math.min(r[1],a[1]),Math.max(r[2],a[2]),Math.max(r[3],a[3])]:a;}return r;}\n'
           'function fit(){var cs=document.querySelectorAll(".clip.cap"),i,c,p,b,f,n;for(i=0;i<cs.length;i++)cs[i].style.fontSize="";'
           'for(i=0;i<cs.length;i++){c=cs[i];p=c.offsetParent;if(!p)continue;f=parseFloat(getComputedStyle(c).fontSize)||78;'
           'for(n=0;n<20;n++){b=box(c);if(!b||(b[0]>=M&&b[1]>=M&&b[2]<=p.clientWidth-M&&b[3]<=p.clientHeight-M))break;'
           'f*=0.94;c.style.fontSize=f.toFixed(1)+"px";}}}\n'
           'fit();var d=document.fonts;if(d){if(d.addEventListener)d.addEventListener("loadingdone",fit);if(d.ready)d.ready.then(fit);}'
           'window.addEventListener("load",fit);})();\n</script>\n')
_CAP_CLOSE = "\"'”’»)]}"        # closing quotes / brackets after a sentence's . ? ! ('years."', 'answered.)')
_CAP_OPEN = "\"'“‘«([{¿¡"       # opening ones before an abbreviation ('"Mr.', '(Dr.')
_CAP_ABBR = frozenset(("mr", "mrs", "ms", "dr", "st", "prof", "vs", "etc"))   # never a sentence end in the new lines
_CAP_DOTS = re.compile(r"(?:[A-Za-z]\.){2,}|[A-Z]\.")                       # e.g. i.e. U.S. U.K. a.m. - and an initial: J.
_CAP_ENDS = (".", "?", "!", "…", "。", "！", "？", "؟")                       # (an ellipsis, the CJK and Arabic stops too)
_CAP_SOFT = (",", ";", ":", "-", "–", "—", "，", "、", "；", "：", "،", "؛")    # a comma / semicolon / colon / dash (theirs too)


def caption_words(plan, say=print):
    """the subtitle line's length - plan key "caption_words" (a style sets it in its STYLE "plan" like caption_look's keys:
    plan_gemini.finish copies it into plan.json, render parts keep it): missing, null or 4 = the usual line, up to 4 words cut early
    at a sentence end (the page as before, byte for byte) -> None; a whole number from 2 to 12 (or one written as text: "6") = up
    to that many words a line, cut early at a sentence end -> that number; "sentence" = the line follows the sentence
    (caption_groups) -> "sentence". Anything else ("long", 0, 1, 13, "nan", true, a list) = a WARNING line through `say` (None:
    nothing said) and the usual line - never a crash, never a broken page"""
    v = plan.get("caption_words") if isinstance(plan, dict) else None
    if v is None:
        return None
    n = None
    if isinstance(v, str):
        if v.strip().lower() in ("sentence", "sentences"):
            return "sentence"
        try:
            n = float(v.strip())
        except ValueError:
            n = None
    elif isinstance(v, (int, float)) and not isinstance(v, bool):
        n = v
    if n is not None and 2 <= n <= 12 and n == int(n):  # (NaN and infinity fail the range before int())
        return None if int(n) == CAP_WORDS else int(n)
    if say:
        say(f"[hf_build] WARNING plan \"caption_words\" {v!r} is not a number of words from 2 to 12 or \"sentence\": the usual 4 words")
    return None


def caption_wraps(how):
    """a line longer than the usual 4 words (caption_words' answer: a number over 4, or "sentence"): the page lets it wrap inside
    the frame (CAP_WRAP) - at 78 px, 10 words on one line are wider than 1920 px"""
    return how == "sentence" or (isinstance(how, int) and not isinstance(how, bool) and how > CAP_WORDS)


def _cap_end(w, nxt=None):
    """a word that ends its sentence, for the longer lines: . ? ! or an ellipsis at its end, also before a closing quote or bracket
    ('years."', 'why?)'); never a common abbreviation (Mr. Mrs. Ms. Dr. St. Prof. vs. etc.), letters with dots (e.g. i.e. U.S. U.K.
    a.m.), a single capital initial (J.) or a number cut at its decimal point ("3." + "5") - a decimal inside a word (3.5, $1.5)
    never counts: only the word's end does. (The usual 4-word line keeps its plain test: . ? ! at the very end)"""
    core = str(w or "").rstrip(_CAP_CLOSE)
    if not core.endswith(_CAP_ENDS):
        return False
    if not core.endswith(".") or core.endswith(".."):  # (? ! an ellipsis)
        return True
    bare = core.lstrip(_CAP_OPEN)
    if bare[:-1].lower() in _CAP_ABBR or _CAP_DOTS.fullmatch(bare):
        return False
    return not (nxt is not None and re.fullmatch(r"[$€£]?\d+\.", bare) and re.match(r"\d", str(nxt).lstrip(_CAP_OPEN)))


def _cap_soft(w):
    """a word a line breaks well after: it ends with a comma, a semicolon, a colon or a dash (also before a closing quote)"""
    return str(w or "").rstrip(_CAP_CLOSE).endswith(_CAP_SOFT)


def _cap_gap(a, b):
    """the silence between two words (s); 0 when their times cannot be read"""
    try:
        return float(b["s"]) - (float(a["e"]) if a.get("e") is not None else float(a["s"]) + 0.25)
    except (KeyError, TypeError, ValueError, AttributeError):
        return 0.0


def _cap_even(r, most=CAP_LINE):
    """one stretch of a sentence -> its lines: up to `most` words = one line, else ceil(n / most) near-even lines, each cut at the
    word nearest its even point (a tie: the later one - 9 words = 5 + 4), a word ending with , ; : or a dash up to CAP_NEAR words off
    it first - the two lines beside such a cut may run to most + CAP_NEAR words (2026-12-01 review: with a strict `most` a 16-word
    sentence was always 8 + 8, its comma after the 6th, 7th, 9th or 10th word never used); every line at least 2 words, and over
    `most` only next to a cut after such a word"""
    n = len(r)
    k = -(-n // most)
    if k <= 1:
        return [r]
    out, a, after_soft = [], 0, False
    for left in range(k, 1, -1):                       # the lines still to cut, this one included
        rest = n - a
        even = a + rest / left
        top = most + (CAP_NEAR if after_soft else 0)   # (the line after a soft cut may be longer too)
        lo, hi = a + max(2, rest - most * (left - 1)), a + min(top, rest - 2 * (left - 1))
        cand = list(range(lo, hi + 1)) or [min(max(a + 1, round(even)), n - left + 1)]   # (never empty for 8 words a line)
        soft = [c for c in range(a + 2, a + min(most + CAP_NEAR, rest - 2 * (left - 1)) + 1)
                if abs(c - even) <= CAP_NEAR + 1e-9 and _cap_soft(r[c - 1].get("w"))
                and n - c <= most * (left - 1) + CAP_NEAR]             # (what is left still fits its lines, the next one longer)
        c = min(soft or cand, key=lambda c_: (abs(c_ - even), -c_))
        after_soft = bool(soft)
        out.append(r[a:c]); a = c
    out.append(r[a:])
    return out


def _cap_sentence(sent):
    """one sentence -> its lines: a silence of CAP_PAUSE s+ between two of its words is a cut (never one that leaves a 1-word
    line), then each stretch near-evenly (_cap_even)"""
    runs, cur = [], []
    for i, x in enumerate(sent):
        cur.append(x)
        if len(cur) >= 2 and len(sent) - i - 1 >= 2 and _cap_gap(x, sent[i + 1]) >= CAP_PAUSE - 1e-6:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    return [ln for r in runs for ln in _cap_even(r)]


def caption_groups(words, how=None):
    """the subtitle lines of the word captions: words (words.json's, in order) -> [[word, ...], ...] - every word once, in order.
    how = caption_words(plan)'s answer (or the plan itself, checked without a word): None = the usual line - up to 4 words, cut
    early at a word ending with . ? or ! (the caption loop as it always cut, byte for byte); a number = up to that many words, cut
    early at a sentence end (_cap_end: never Mr. / U.S. / J. / a decimal); "sentence" = the line follows the sentence - a sentence
    of up to 8 words is ONE line, a longer one ceil(n / 8) near-even lines (10 words = 5 + 5, 9 = 5 + 4, 17 = 6 + 6 + 5), each cut
    at the word nearest its even point - a word ending with , ; : or a dash up to 2 words off it wins -, its period ends the last
    line; a silence of 0.8 s+ between two of its words starts a new line too; never a 1-word line unless the sentence is one word.
    A guideline, not strict maths. Pure: nothing printed, the words untouched"""
    ws = list(words or [])
    if isinstance(how, dict):
        how = caption_words(how, say=None)
    out, gi = [], 0
    if how == "sentence":
        sent = []
        for i, x in enumerate(ws):
            sent.append(x)
            if _cap_end(x.get("w"), ws[i + 1].get("w") if i + 1 < len(ws) else None) or i + 1 == len(ws):
                out += _cap_sentence(sent); sent = []
        return out
    if how is None or isinstance(how, bool) or not isinstance(how, int) or not 2 <= how <= 12 or how == CAP_WORDS:
        while gi < len(ws):                            # the usual line, cut exactly as the caption loop always cut it
            grp = ws[gi:gi + 4]
            for q, x in enumerate(grp):
                if x["w"].endswith((".", "?", "!")) and q < len(grp) - 1:
                    grp = grp[:q + 1]; break
            gi += len(grp)
            out.append(grp)
        return out
    while gi < len(ws):                                # up to `how` words, cut early at a sentence end
        grp = ws[gi:gi + how]
        for q in range(len(grp) - 1):
            if _cap_end(grp[q].get("w"), grp[q + 1].get("w")):
                grp = grp[:q + 1]; break
        gi += len(grp)
        out.append(grp)
    return out


def _cap_tail(grp):
    """where a line's words end: its last word's end, 0.25 s after its start at least"""
    return max(grp[-1]["e"], grp[-1]["s"] + 0.25)


def part_caption_lines(words, plan, t0, t1):
    """(2026-12-01 review) a render part's subtitle lines when the plan sets "caption_words": the lines are cut ONCE, over the whole
    voice-over (caption_groups of every word - the exports' captions.srt cuts the same ones), and a part gets each line that is on
    screen between t0 and t1 whole, on its own clock (as studio/slice.py writes its words: the time - t0, 2 decimals) - a line across
    the join is in both parts (the part before shows it to its end, the part after from its first frame). Cut per part, a join
    started its sentence again: "THEN" alone, a line the video and captions.srt cut differently. -> {"how": its value, "lines":
    [[{"w", "s", "e"}, ...], ...]}, or None: no key (the part cuts its own words, as always)"""
    how = caption_words(plan, say=None)
    if how is None or not words:
        return None
    gs, lines = caption_groups(words, how), []
    for k, g in enumerate(gs):
        b = _cap_tail(g) if k + 1 == len(gs) else min(_cap_tail(g), gs[k + 1][0]["s"] - 0.03)
        if g[0]["s"] < t1 - 1e-6 and b > t0 + 1e-6:
            lines.append([{"w": x["w"], "s": round(x["s"] - t0, 2), "e": round(x.get("e", x["s"] + 0.25) - t0, 2)} for x in g])
    return {"how": how, "lines": lines}


def _part_lines(wd, how):
    """a render part's lines from its words.json "caption_lines" (part_caption_lines, written by studio/slice.py) when they were
    cut for this same value; None otherwise (no key, a part cut before them, another value since: its own words are cut)"""
    cl = wd.get("caption_lines") if how is not None and isinstance(wd, dict) else None
    if not isinstance(cl, dict) or cl.get("how") != how or not isinstance(cl.get("lines"), list):
        return None
    try:
        out = [[{"w": str(x["w"]), "s": float(x["s"]), "e": float(x["e"])} for x in g] for g in cl["lines"]]
    except (KeyError, TypeError, ValueError):
        return None
    return [g for g in out if g] or None


def caption_spans(groups, hide=(), over_at=(), end=None, how=None):
    """the subtitle lines on screen: caption_groups' lines -> [(its words, start, end, lifted, enters)] in time order.
    how None (no key, or 4): the caption loop's own timing, as it always was (the page byte for byte): a line from its first word to
    its last word's end (0.25 s at least), 0.03 s before the next line, 0.2 s at least; one that starts in a stretch with no
    subtitles (hide: a card, a template that IS the words) is left out; lifted above the graphics (captions_on_cards: over_at)
    when it starts over one.
    A key (a number or "sentence": its lines last seconds - 2026-12-01 review): a stretch with no subtitles cuts a line by its WORDS
    - a word said in it has no subtitle (the card shows the words), the words said after it are a line of their own from the first
    of them (also when the line starts in it), and the piece before it ends 0.03 s before it starts; a piece of one word of a longer
    line, or one that a stretch cuts to under CAP_MIN_CUT s, is left out (never a flash); lifted when it is on screen over a
    graphic shot at all, not only when it starts there. A render part's page (end = its length; part_caption_lines): a line said
    partly in the part before shows from 0 with no entrance (it is on screen already), one that goes on in the next part stays to
    the page's end - one line on both sides of the join"""
    out = []
    if how is None:
        for gk, grp in enumerate(groups):
            g0 = grp[0]["s"]; g1 = _cap_tail(grp)
            if gk + 1 < len(groups):
                g1 = min(g1, groups[gk + 1][0]["s"] - 0.03)
            g1 = max(g1, g0 + 0.2)
            if any(a <= g0 < b for a, b in hide):
                continue
            out.append((grp, g0, g1, any(a <= g0 < b for a, b in over_at), True))
        return out
    hide = [(a, b) for a, b in hide if b > a]          # (a shot of no length hides nothing)
    pieces = []                                        # [its words, the words of its whole line]
    for grp in groups:
        cur = []
        for x in grp:
            if any(a <= x["s"] < b for a, b in hide):  # said over a card: no subtitle
                if cur:
                    pieces.append((cur, len(grp))); cur = []
                continue
            if cur and any(cur[-1]["s"] < a <= x["s"] for a, b in hide):   # a stretch between two of its words
                pieces.append((cur, len(grp))); cur = []
            cur.append(x)
        if cur:
            pieces.append((cur, len(grp)))
    for pk, (grp, n_line) in enumerate(pieces):
        if len(grp) == 1 and n_line > 1:               # (a word a card cut off its line: never a 1-word line)
            continue
        g0, tail = max(grp[0]["s"], 0.0), _cap_tail(grp)
        if tail <= 0.0 or (end is not None and g0 >= end - 1e-6):
            continue                                   # (said before / after this page: a line of the part before / after it)
        g1 = tail
        if pk + 1 < len(pieces):
            g1 = min(g1, pieces[pk + 1][0][0]["s"] - 0.03)
        cut = min([a - 0.03 for a, b in hide if g0 < a < g1] + [g1])
        if cut < g1:                                   # a stretch with no subtitles starts while it is on screen
            g1 = cut
            if g1 - g0 < CAP_MIN_CUT:
                continue
        if grp[0]["s"] < 0.0 and g1 <= g0 + 1e-6:     # (a line of the part before that ended there)
            continue
        g1 = max(g1, g0 + 0.2)
        if end is not None:
            g1 = min(g1, end)
        out.append((grp, g0, g1, any(a < g1 and g0 < b for a, b in over_at), grp[0]["s"] >= 0.0))
    return out


_MEDIA_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v", ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".png", ".jpg", ".jpeg",
              ".webp", ".gif")


def _resolve_paths(tp, root, sid, typ):
    """a template param naming a file relative to the PROJECT (a reaped style's clip / its sound: "pool\\\\x.mp4") -> its path from the
    repo root, where the page is built (os.path.exists / ctx.media looked there, missed it and the clip played SILENT, the music bed
    undimmed - bug mwcu345z, a member's true-crime style); a render part (<slug>_pN) finds the main project's pool/ too. A file
    found nowhere is said (WARNING) - never dropped without a word: a top-level one is left out before the call (the template draws
    without it, or is skipped when it needs it), one inside a list stays as written (2026-11-15: the WARNING said "it plays / shows
    without it" while the value went through and the template stopped the whole part on it). Top-level values, lists, and dicts
    inside lists."""
    main = re.sub(r"_p\d+$", "", root)
    gone = []

    def fix(k, v, top=False):
        if not isinstance(v, str) or v.startswith(("media:", "http:", "https:", "data:")):
            return v
        if not v.lower().split("?")[0].endswith(_MEDIA_EXT):
            return v
        if os.path.exists(v):
            return v
        if not os.path.isabs(v):
            for base in (root, main):
                c = os.path.join(base, v)
                if os.path.exists(c):
                    return c
        print(f"[build]   WARNING shot {sid}: {typ} {k}={v!r} - no such file (from the repo or the project folder): "
              + ("left out - it plays / shows without it (or is skipped when it needs it)" if top else
                 "passed as written - the template is skipped if it stops on it"))
        if top:
            gone.append(k)
        return v

    for k, v in list(tp.items()):
        if isinstance(v, list):
            tp[k] = [{kk: fix(kk, vv) for kk, vv in x.items()} if isinstance(x, dict) else fix(k, x) for x in v]
        else:
            tp[k] = fix(k, v, top=True)
    for k in gone:
        tp.pop(k, None)
    return tp


# 2026-11-15 (bugs mwgbt1te parts 1-2 + mwfjey50 part 1): a template's pictures, each a real file or left out. Parallax Archive's planner
# wrote 'park_still.jpg' / 'medical exam room photo' where a picture goes, a member's reaped card took src2 = "media:46" of a shot that
# later became a card: FileNotFoundError, and the whole render part stopped ("Composition failed for part 4"). Only a fixed list of
# keys was resolved before, and _resolve() gives REPO/<name> for a file found nowhere (never None), so the fallback never ran.
_PIC_PATH = ("img", "img_a", "img_b", "left", "right", "bg", "map_img", "center", "src", "a", "b", "under", "into", "fg")
#             ^ resolved when the value looks like a file (twin_boxes' left / right and a map's center stay words / coordinates)
_PIC_ONLY = ("img", "img_a", "img_b", "bg", "map_img", "src")   # a picture or nothing (a reaped style's too: "params named bg / src /
#                                                                  img default to the shot's own footage"): words there are no picture
_PIC_SHIPPED = ("a", "b", "fg", "under", "into")   # ... these too on a template the tool ships (Parallax Archive's scenes / foreground /
#                                      backdrops - ft_stat's a / b are its numbers: fn.text_params); a member's may use them for words
_PIC_OWN = ("bg", "src", "b", "into")  # no picture left -> this shot's own file
_PIC_PREV = ("a", "under")             # ... -> the file of the shot before it (the scene it comes from)
_SCENE = ("bg", "layers", "fg", "split", "title", "cont", "start", "extra")   # the keys of a scene dict (a / b of Parallax Archive)
_PIC_FILE = re.compile(r"\.(jpe?g|png|webp|gif|mp4|mov|webm|m4v)$", re.I)


def _colour(v):
    """a CSS colour (#hex, rgb(...) or a colour name): a bg / fg that is one is no picture"""
    v = str(v or "").strip()
    return bool(CAP_COLOUR.fullmatch(v)) or v.lower() in CSS_COLOURS


def _shot_before(root, shots, sid):
    """the file of the shot right before shot sid in the WHOLE video (a render part's first shot: the last one of the part before -
    the main project's sources.json has it) -> a path, or None (the video's first shot, an unknown id, a shot without a file)"""
    ids = [x.get("id") for x in SK.main_shots(root, shots)]
    i = ids.index(sid) if sid in ids else -1
    return _resolve(f"media:{ids[i - 1]}", root) if i > 0 else None


def _next_shot_id(root, shots, k):
    """the id of the shot after shots[k] on the WHOLE video's clock: the next one on this page, else (a render part's last shot) the
    first one of the part after - the main project's plan has it, as for _shot_before -> an id, or None: shots[k] is the video's
    last shot, the only one an end screen is drawn on (2026-11-26, gta_ui_endscreen: build())"""
    if k < len(shots) - 1:
        return shots[k + 1].get("id")
    ids = [x.get("id") for x in SK.main_shots(root, shots)]
    sid = shots[k].get("id")
    i = ids.index(sid) if sid in ids else -1
    return ids[i + 1] if 0 <= i < len(ids) - 1 else None


# 2026-11-15 review (bugs mwgbt1te / mwfjey50): the fill above (bg / src / b / into = the shot's own file, a / under = the shot before's)
# is not every style's grammar. Parallax Archive's transitions landed on their OWN still and the next shot hard-cut to another one (the
# fetch never gives two shots one picture), its occluder swept a copy of the shot's still instead of its stone pillar, its push-in dove
# into its own still, and a transition's a was a bare picture (its cut-out subject and its smoke jumped). A template may say where its
# pictures come from - fn.pic_fill = {key: rule} (copied to a member's copy / a builder wrapper: user_styles.CATALOG_ATTRS):
#   "own" this shot's file - "before" the shot before's - "before:<key>" the picture the shot before's template got for <key>
#   "after" the file of the shot after it (a footage shot / a scene shot; else this shot's own) - "scene_after" the same as a scene
#   "scene_before" the scene the shot before ENDS on - None: never filled (the occluder's src = its own PNG only)
# and fn.pic_scene = the keys of a title its scene carries (() = none): a SCENE shot - its picture with its cut-outs (split / layers),
# its foreground (fg) and, at its end, its camera move (cont: push, drift, its length), the scene a transition next to it runs from / to
_LANDS = ("after", "scene_after")                  # a template that lands on the shot after it (a transition's b, a push-in's into)


def _pic_rules(fn):
    r = getattr(fn, "pic_fill", None)
    return r if isinstance(r, dict) else {}


class _Near:
    """the shots around one shot in the WHOLE video (a render part's first / last shot: its neighbour is in the main project's plan
    and sources) - the pictures a template's own grammar fills (fn.pic_fill)"""

    def __init__(self, root, shots, sid):
        self.root, self.ms = root, SK.main_shots(root, shots)
        ids = [x.get("id") for x in self.ms]
        self.i = ids.index(sid) if sid in ids else -1

    def at(self, i):
        return self.ms[i] if self.i >= 0 and 0 <= i < len(self.ms) else None

    def file(self, i):
        s = self.at(i)
        return _resolve(f"media:{s.get('id')}", self.root) if s is not None and s.get("id") is not None else None

    def tpl(self, i):
        """(its template function, its plan params) - (None, {}) for none / an unknown one"""
        t = (self.at(i) or {}).get("template")
        if not isinstance(t, dict) or not isinstance(t.get("type"), str):
            return None, {}
        from studio import motion as M
        return getattr(M, t["type"], None), {k: v for k, v in t.items() if k != "type"}

    def length(self, i):
        a, b = self.at(i), self.at(i + 1)
        try:
            return round(float(b["start"]) - float(a["start"]), 3) if a and b else None
        except (KeyError, TypeError, ValueError):
            return None


def _file_of(v, root):
    """a picture value that is a file now ("media:<id>" with a file, a path found) -> its path, else None"""
    if not isinstance(v, str) or not v.strip():
        return None
    s_ = v.strip()
    if s_.startswith("media:"):
        return _resolve(s_, root)
    if not _PIC_FILE.search(s_.split("?")[0]):
        return None
    p = _resolve(s_, root)
    return p if os.path.isfile(p) else None


def _given(near, j, key, depth=0):
    """the picture shot j's template gets for key: its plan's own file, else its grammar's (fn.pic_fill), else bg / src = its file"""
    fn, tp = near.tpl(j)
    p = _file_of(tp.get(key), near.root)
    if p:
        return p
    rules = _pic_rules(fn)
    if key in rules:
        return _pic_rule(near, j, rules[key], depth + 1)
    return near.file(j) if key in ("bg", "src") else None


def _scene_of(near, j, end=False):
    """the scene shot j shows - its picture; on a scene shot (fn.pic_scene) with its cut-outs, its foreground and, at its END, its
    camera move and a title shot's title (a transition after it carries both on: no jump)"""
    import inspect
    bg = _given(near, j, "bg")
    fn, tp = near.tpl(j)
    title = getattr(fn, "pic_scene", None)
    if not bg or title is None:
        return bg
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        ps = {}
    val = lambda k: tp[k] if k in tp else (ps[k].default if k in ps and ps[k].default is not ps[k].empty else None)
    sc = {"bg": bg}
    if val("split"):
        sc["split"] = True
    lay = []
    for L in (val("layers") if isinstance(val("layers"), list) else []):
        p = _file_of(L.get("src") if isinstance(L, dict) else L, near.root)
        if p:
            lay.append(dict(L, src=p) if isinstance(L, dict) else p)
    if lay:
        sc["layers"] = lay
    fg = val("fg")
    fsrc = fg.get("src") if isinstance(fg, dict) else fg
    if isinstance(fsrc, str) and fsrc.strip():
        p = fsrc.strip().lower() if fsrc.strip().lower() in ("smoke", "debris") else _file_of(fsrc, near.root)
        if p:
            sc["fg"] = dict(fg, src=p) if isinstance(fg, dict) else p
    if end:
        if title and val(title[0]):
            sc["title"] = [val(k) for k in title]
        if val("push") is not None and val("drift") is not None:
            sc["cont"] = {"push": val("push"), "drift": val("drift"), "dur": near.length(j) or 3.5}
    return sc


def _pic_rule(near, i, rule, depth=0):
    """one rule of shot i's template (fn.pic_fill) -> a file, a scene dict or None"""
    if depth > 4 or not isinstance(rule, str) or near.at(i) is None:
        return None
    if rule == "own":
        return near.file(i)
    if rule == "before":
        return near.file(i - 1)
    if rule.startswith("before:"):
        return _given(near, i - 1, rule[7:], depth + 1) if near.at(i - 1) is not None else None
    if rule == "scene_before":                   # where the shot before ENDS: a transition / push-in -> what it lands on; a scene
        fn, _tp = near.tpl(i - 1)                #   shot -> its scene with its move; anything else -> its picture
        land = next((k for k, r in _pic_rules(fn).items() if r in _LANDS), None)
        if near.at(i - 1) is None:
            return None
        return _given(near, i - 1, land, depth + 1) if land else _scene_of(near, i - 1, end=True)
    if rule in _LANDS:                           # the shot after it STARTS on its picture (a footage / scene shot) - else its own
        fn, _tp = near.tpl(i + 1)
        if ((near.at(i + 1) or {}).get("kind") != "card" and near.file(i + 1)
                and (fn is None or getattr(fn, "pic_scene", None) is not None)):
            return _scene_of(near, i + 1) if rule == "scene_after" else _given(near, i + 1, "bg")
        return near.file(i)
    return None


_PIC_GONE = object()             # (2026-11-25, bug mwux6b5c) deep(): a deeper picture with no file now (never a null)


def _deep_media(v, depth=0):
    """(2026-11-25, bug mwux6b5c) a "media:<shot id>" inside v's lists / dicts (5 levels at most) - a member card row's items[].i.src"""
    if isinstance(v, str):
        return depth > 0 and v.strip().startswith("media:")
    if depth >= 5:
        return False
    if isinstance(v, dict):
        return any(_deep_media(x, depth + 1) for x in v.values())
    if isinstance(v, list):
        return any(_deep_media(x, depth + 1) for x in v)
    return False


def _template_pictures(tp, fn, params, root, own, prev, sid, near=None):
    """a template's pictures, in place, right before its call: "media:<shot id>" in ANY key (and in flat lists) is that shot's file; a
    value that looks like a file on a picture key (_PIC_PATH) is that file. A picture that is no file - an id with no file now, a path
    found nowhere, words or a "<placeholder>" on a picture-only key - is left out, or this shot's own file (bg / src / b / into; img on
    a photo shot or a comic card) / the shot before's (a / under: prev()) instead; a key the template needs and nothing could fill
    then skips it (the `need` check: the shot keeps what it has). An a / b / under / into the plan does not give is filled the same
    way when it is a picture of this template (Parallax Archive's transitions: its planner leaves every picture out). Parallax
    Archive's scene dicts (a / b: bg, layers[].src, fg) and a layers list the same way: a layer / fg that is no file goes ("smoke" /
    "debris" and a colour stay), a scene with no picture left is a missing one. Each change is said in the build log. own = this
    shot's file (None on a card). A template with its own grammar (fn.pic_fill, 2026-11-15 review: Parallax Archive) gets its keys'
    pictures by it instead - from the shots around it (near() = a _Near) - and a key whose rule is None is never filled. A MEMBER's
    template (never one the tool ships - gta_reveal_cards' hand-made cards are its own business): a "media:<shot id>" deeper in its
    params (a card row's items[].i.src, 2026-11-25, bug mwux6b5c) is that shot's file too; one with no file now takes its list item
    with it (the dict / the [picture, label] row holding it), said - a null stays; nothing left: the key goes."""
    text, ship = set(getattr(fn, "text_params", ()) or ()), GK.shipped(fn)
    only = (set(_PIC_ONLY) | (set(_PIC_SHIPPED) if ship else set())) - text
    name = getattr(fn, "__name__", "template")
    own_pic = bool(own) and (own.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or name.startswith("cl_"))
    rules, memo, got = _pic_rules(fn), [], {}

    def before():
        if not memo:
            memo.append(prev() if callable(prev) else prev)
        return memo[0]

    def grammar(key):
        """the picture its own grammar gives key (fn.pic_fill) - a file, a scene dict or None"""
        if key not in got:
            n_ = near() if callable(near) else near
            got[key] = (_pic_rule(n_, n_.i, rules[key]) if isinstance(n_, _Near) and n_.i >= 0 else
                        own if rules[key] == "own" else before() if rules[key] == "before" else None)
        return got[key]

    def pic(v, key):
        """-> (the value it takes, why not): a real file / the value as it is (no picture) - or (None, why) = no picture"""
        if not isinstance(v, str):
            return v, ""
        s_ = v.strip()
        if s_.startswith("media:"):
            p = _resolve(s_, root)
            return (p, "") if p and os.path.isfile(p) else (None, "no shot has that id, or that shot has no file now")
        if (key in _PIC_PATH and key not in text and _PIC_FILE.search(s_.split("?")[0])) or (key in only and s_):
            if (key in ("bg", "fg") and _colour(s_)) or (key == "fg" and s_.lower() in ("smoke", "debris")):
                return v, ""
            p = _resolve(s_, root)
            if os.path.isfile(p):
                return p, ""
            return None, ("no such file" if _PIC_FILE.search(s_.split("?")[0]) else "not a file - words where a picture goes")
        return v, ""

    def fallback(key):
        """-> (the file a missing picture of key takes, how the log says it)"""
        if key in rules:                                   # (its own grammar: the shots around it - Parallax Archive's scenes)
            v = grammar(key)
            if not v:
                return None, "left out"
            p_ = v.get("bg") if isinstance(v, dict) else v
            if own and isinstance(p_, str) and os.path.normcase(os.path.abspath(p_)) == os.path.normcase(os.path.abspath(own)):
                return v, "the shot's own footage instead"
            return v, ({"after": "the shot after's picture instead", "scene_after": "the scene of the shot after it instead",
                        "scene_before": "the scene the shot before ends on instead"}.get(rules[key])
                       if isinstance(v, dict) or rules[key] in _LANDS else "the shot before's picture instead")
        if key in _PIC_OWN or (key == "img" and own_pic):
            return own, "the shot's own footage instead"
        if key in _PIC_PREV:
            return before(), "the shot before's picture instead"
        return None, "left out"

    def lost(key, ref, why):
        fb, how = fallback(key) if key in params else (None, "left out")
        if fb:
            tp[key] = fb
        else:
            tp.pop(key, None); how = "left out"
        print(f"[build] shot {sid}: its {key} {str(ref)[:60]!r} not found - {how} ({why})")

    def layers(label, items):
        keep, gone = [], []
        for L in items:
            src = L.get("src") if isinstance(L, dict) else L
            if isinstance(src, str) and src.strip().lower() in ("smoke", "debris"):
                keep.append(L); continue
            nv, _why = pic(src, "src") if isinstance(src, str) else (None, "")
            if nv is None:
                gone.append(src); continue
            keep.append(dict(L, src=nv) if isinstance(L, dict) else nv)
        if gone:
            print(f"[build] shot {sid}: its {label} {', '.join(repr(str(x)) for x in gone)[:80]} not found - left out")
        return keep

    def fg_of(v, label):
        """a foreground (a str or {"src", ...}) -> it, or None when it is no file"""
        src = v.get("src") if isinstance(v, dict) else v
        if not isinstance(src, str) or src.strip().lower() in ("smoke", "debris"):
            return v
        nv, why = pic(src, "fg")
        if nv is None:
            print(f"[build] shot {sid}: its {label} {src[:60]!r} not found - left out ({why or 'no such file'})")
            return None
        return dict(v, src=nv) if isinstance(v, dict) else nv

    def deep(v, depth=0):
        """(bug mwux6b5c) v with each deeper "media:<shot id>" that shot's file -> (v, the refs with no file). A picture with no file
        is _PIC_GONE: a dict or a row (a list below the top) holding one is gone with it - its list item goes; the top list drops
        that element; None, numbers and words pass as they are"""
        if isinstance(v, str):
            if depth > 0 and v.strip().startswith("media:"):
                p_ = pic(v, "src")[0]
                return (p_, []) if p_ else (_PIC_GONE, [v])
            return v, []
        if depth >= 5 or not isinstance(v, (dict, list)):
            return v, []
        out, gone = ({}, []) if isinstance(v, dict) else ([], [])
        for k_, x in (v.items() if isinstance(v, dict) else enumerate(v)):
            nx, g = deep(x, depth + 1)
            gone += g
            if nx is _PIC_GONE:
                if isinstance(v, dict) or depth > 0:
                    return _PIC_GONE, gone
                continue
            if isinstance(v, dict):
                out[k_] = nx
            else:
                out.append(nx)
        return out, gone

    for key in dict.fromkeys(("a", "b", "under", "into") + tuple(rules)):   # not written (the planners leave pictures out): filled
        if key in params and (key in only or key in rules) and tp.get(key) in (None, "") and fallback(key)[0]:   # like bg / src
            tp[key] = fallback(key)[0]
    for key in list(tp):
        v = tp[key]
        if key == "imgs":                                  # (its own pass in build(): its captions stay in step)
            continue
        if isinstance(v, str):
            nv, why = pic(v, key)
            if nv is None:
                lost(key, v, why)
            elif nv is not v:
                tp[key] = nv
        elif ship and isinstance(v, dict) and key in ("a", "b") and any(x in v for x in _SCENE):   # a scene (Parallax Archive)
            d = dict(v)
            if isinstance(d.get("bg"), str):
                nb, why = pic(d["bg"], "bg")
                if nb is None:
                    fb, how = fallback(key)
                    fb = fb.get("bg") if isinstance(fb, dict) else fb      # (a scene its grammar gives: its picture)
                    print(f"[build] shot {sid}: its {key} scene's bg {d['bg'][:60]!r} not found - "
                          + (how if fb else "left out") + f" ({why})")
                    if fb:
                        d["bg"] = fb
                    else:
                        d.pop("bg")
                else:
                    d["bg"] = nb
            if isinstance(d.get("layers"), list):
                d["layers"] = layers(f"{key} scene's layers", d["layers"])
            if d.get("fg") is not None:
                f_ = fg_of(d["fg"], f"{key} scene's fg")
                if f_ is None:
                    d.pop("fg")
                else:
                    d["fg"] = f_
            if not d.get("bg") and not d.get("layers") and fallback(key)[0]:
                fb = fallback(key)[0]                      # (a scene written without its picture - "title" / "cont" only: the
                d = {**fb, **d} if isinstance(fb, dict) else dict(d, bg=fb)   # shot before's / its own, as for a plain a / b; its
            if d.get("bg") or d.get("layers"):             #  grammar's whole scene under the keys the plan wrote)
                tp[key] = d
            else:
                lost(key, "a scene with no picture left", "none of its pictures is a file")
        elif ship and key == "layers" and isinstance(v, list):
            tp[key] = layers("layers", v)
        elif ship and key == "fg" and isinstance(v, dict):
            f_ = fg_of(v, "fg")
            if f_ is None:
                tp.pop(key)
            else:
                tp[key] = f_
        elif not ship and (isinstance(v, dict) or (isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v))) \
                and _deep_media(v):                        # (2026-11-25, bug mwux6b5c: a member's card row - items[].i.src
            nv, gone = deep(v)                             #  "media:<shot id>": that shot's file; its item goes without one)
            if gone:
                print(f"[build] shot {sid}: its {key} item(s) with {', '.join(repr(str(g)) for g in gone)[:80]} - no file now: "
                      f"left out")
            if nv is _PIC_GONE or nv == [] or nv == {}:
                tp.pop(key)
                print(f"[build] shot {sid}: its {key} has nothing left with a picture - left out")
            else:
                tp[key] = nv
        elif isinstance(v, list) and any(isinstance(x, str) and x.strip().startswith("media:") for x in v):
            res = [(x, pic(x, key)[0] if isinstance(x, str) and x.strip().startswith("media:") else x) for x in v]
            gone = [x for x, y in res if y is None]
            if gone:
                print(f"[build] shot {sid}: its {key} {', '.join(map(str, gone))[:80]} have no file now - left out")
            tp[key] = [y for x, y in res if y is not None]
            if not tp[key]:
                tp.pop(key)
    return tp


def _own_footage_shot(plan, typ, memo):
    """True: typ is the style's own footage shot - one of its base footage templates (studio/plan_agents.py base_templates: Apex
    Tier's apex_tier_clip, Footy Prime's fn_footage, a reaped <id>_shot ...) that its "lands" does not put on its word. It stays on
    the cut with no "at_word" (plan_agents.timing_note, plan_gemini._timing_off), so the build log's cut note never asks it for one
    (2026-11-16: one such line per footage shot of 4 s or more buried the real notes). The style is read once a build (memo), at its
    first cut note: a build with none never loads it, and a catalog style has none"""
    if SK.lands_for(plan.get("lands"), typ, log=None) == "word":
        return False
    if "base" not in memo:
        memo["base"], sid = set(), plan.get("style")
        try:
            from studio import styles as _S
            if sid and sid not in {x["id"] for x in _S.STYLES}:
                from studio import plan_agents as _PA              # (about 1 s to load, and the style's notes are read: only here)
                memo["base"] = set(_PA.base_templates(_S.get(sid)))
        except Exception as e:                                     # noqa: BLE001 - never stops a build: its cut notes stay
            print(f"[build] the style's own footage shot was not read ({type(e).__name__}: {e}) - its cut notes stay")
    return typ in memo["base"]


def _said_at(items, n=5):
    """the build log's list of a template's items: 'JORDAN (4.25 s), QATAR (4.85 s) ...' (2026-11-23)"""
    out = ", ".join(f"{str(a)[:30]} ({b:.2f} s)" for a, b in items[:n])
    return out + (f" and {len(items) - n} more" if len(items) > n else "")


def _no_hold(shots, j, reg):
    """why a template cannot stay on over shots[j], the first shot it is not held over (gtakit.plain's rule, in words) - the build
    log's WARNING for an item that never shows (2026-11-23, bug mwq3d8sq)"""
    if j >= len(shots):
        return "its page ends there - a render part never holds into the next"
    x = shots[j]
    e = reg.get(str(x.get("id"))) or {}
    if GK.plain(x, e):
        return "it may stay on no longer (its hold_max)"
    return f"shot {x.get('id')} after it " + (
        "has a template of its own" if x.get("template") else "has no footage of its own" if not GK.plain(x, e, strict=False) else
        "has overlays of its own" if any(isinstance(o, dict) and o.get("type") != "icon" for o in x.get("overlays") or []) else
        "is a framed web / inset card")


# ------------------------------------------------------------------------------------- the grey drain
# 2026-12-07, the grey drain (the image engine's device D1, studio/drain.py): on the line where the story turns bad a plain colour
# photo loses its colour - a grey copy of the picture right above it, with a text copy of its camera calls and its opacity on the
# study's curve, from the onset to the cut. The chooser writes the shot key "drain"; build() draws it with these pieces. Every
# failure is one line and the photo in colour (hf/drain.json says why), never a failed build


def _drain_sweep(media):
    """(2026-12-07, the grey drain) an earlier build's grey copies (drain<id>.jpg, and the .tmp a stopped build left) deleted from
    the page's media folder first, whatever the switch says: this page makes the ones it draws at its end, from the photo on disk -
    never an old grey. -> how many were deleted; a file that cannot be deleted is one WARNING line, never a failed build"""
    n = 0
    for f_ in sorted(os.listdir(media)):
        if re.fullmatch(r"drain[\w-]+\.jpg(?:\.tmp)?", f_):
            try:
                os.remove(os.path.join(media, f_))
                n += 1
            except OSError as e:
                print(f"[hf_build] WARNING {f_} not deleted ({type(e).__name__})")
    return n


def _drain_pick(shots, reg, plan, root, words):
    """(2026-12-07, the grey drain) the photos that lose their colour on the line where the story turns bad (studio/drain.py: the key
    "drain" on a few plain colour photos), picked right AFTER the photo treatments - they win every shot; a render part plays the
    whole video's keys -> the drain module, or None: not picked, no grey copy, the page as before (one WARNING line)"""
    try:
        from studio import drain as DRN
        DRN.assign(shots, reg, plan, root, words=words, repick=not SM.is_part(root), log=print)
        return DRN
    except Exception as e:                            # noqa: BLE001 - never stops a build: every photo keeps its colour
        print(f"[hf_build] WARNING the grey drains were not picked ({e.__class__.__name__}: {e}) - every photo keeps its colour")
        return None


def _drain_why(DRN, s, r, kind, held, other, hard_in, gtags, fx_drawn, added, ce):
    """(2026-12-07, the grey drain) why this page draws no grey copy over shot s's photo - a code of drain.PAGE_CODES - or None: it
    may. kind = the page's kind of the shot; added = (the elements, the timeline texts) the shot appended so far: its picture and its
    camera, one each, as the still branch writes them (anything else and the copy would not know what it copies)"""
    if held or "_held" in s or "_own_end" in s:
        return "page:held"                             # (another shot's picture, template or overlay runs on over it)
    if other:
        return "page:other"
    if (not (kind == "image" and s.get("kind") == "image" and r.get("file") and r.get("kind") != "video"
             and SM.layout_of(s, r) == "full" and hard_in and not gtags) or s.get("template") or s.get("overlays")):
        return "page:not_full"                         # (the photo treatment's own test: a full-frame still of its own, hard cuts)
    if isinstance(s.get("photofx"), dict) or str(s.get("id")) in fx_drawn:
        return "page:treated"                          # (the photo engine wins every shot)
    if tuple(added) != (1, 1):
        return "page:camera"
    at = float(s["drain"]["at"])
    if not at >= DRN.AT_MIN - 1.0 / DRN.FPS:          # (a start before AT_MIN - a key written by hand, "at" under 1.0 or below 0,
        return "page:room"                             #  or not a number - would show the grey before its time, even over the shot
    #                                                    before the cut; repair 1 of 2026-12-07)
    if ce - DRN.onset(s["start"], at) < DRN.ROOM_MIN - 1.0 / DRN.FPS:
        return "page:room"
    return None


def _drain_skip(skipped, sid, why):
    """(2026-12-07, the grey drain) a grey copy the page does not draw: noted in hf/drain.json's "skipped" with one line. page:camera
    is a WARNING (it reaches job.log): the still branch wrote a picture or a camera text the copy cannot follow - a camera change to
    look at, not a rule (repair 1)"""
    skipped[str(sid)] = why
    lead = "[build] WARNING shot" if why == "page:camera" else "[build]   shot"
    print(f"{lead} {sid}: grey drain skipped - {why} (the photo keeps its colour)")


def _drain_shot(DRN, s, r, tid, kind, held, other, hard_in, gtags, fx_drawn, els, js, e0, j0, ce, root, drawn, skipped, made):
    """(2026-12-07, the grey drain) shot s's grey copy in the shot loop, right after its photo treatment: _drain_why, else DRN.page
    on the still branch's element and camera text (only READ: els[e0], js[j0]); the copy is appended right above its picture and
    noted in drawn (id -> onset) and made (what _drain_end makes again at the end of the build). A copy the page cannot draw:
    _drain_skip, the photo keeps its colour - any error is page:camera, never a failed part"""
    sid = s["id"]
    try:
        why = _drain_why(DRN, s, r, kind, held, other, hard_in, gtags, fx_drawn, (len(els) - e0, len(js) - j0), ce)
        if why is None:
            g_el, g_js, t0 = DRN.page(tid, sid, els[e0], js[j0], s["start"], ce, float(s["drain"]["at"]))
    except Exception as e:                             # noqa: BLE001 - a grey drain never fails a part: the photo keeps its colour
        why = e.code if isinstance(e, DRN.Skip) else "page:camera"
    if why is not None:
        _drain_skip(skipped, sid, why)
        return
    els.append(g_el)
    js.append(g_js)
    drawn[str(sid)] = round(t0, 3)
    made.append({"sid": sid, "tid": tid, "e0": e0, "j0": j0, "ge": len(els) - 1, "gj": len(js) - 1, "el": g_el, "js": g_js,
                 "src": os.path.join(root, r["file"]), "start": s["start"], "ce": ce, "at": float(s["drain"]["at"])})


def _entry_at(lst, i, txt):
    """(2026-12-07, the grey drain) where the page entry txt stands in lst: at i, as it was put there; else where it moved (an entry
    put in before it since - the money rain's insert); else None (it is gone)"""
    if 0 <= i < len(lst) and lst[i] == txt:
        return i
    if txt in lst:
        return lst.index(txt)
    return None


def _drain_end(DRN, made, els, js, hf, drawn, skipped):
    """(2026-12-07, the grey drain; the addendum's A6) the end of the build, after every step that may still rewrite a camera text:
    each copy the shot loop drew is made again from its photo's element and camera text AS THEY STAND NOW (the copy follows the
    camera), its two entries replaced BY INDEX, and its grey file made (hf/media/drain<id>.jpg - only now: motion.Ctx.media names
    its copies by the count of files in hf/media). A copy that cannot be made: both its entries become the empty string - never
    removed, other code holds indices into the two lists; an empty entry is an empty line of the page - the photo keeps its
    colour, the shot moves from drawn to skipped (_drain_skip). -> how many copies were made"""
    n = 0
    for m in made:
        ge, gj = _entry_at(els, m["ge"], m["el"]), _entry_at(js, m["gj"], m["js"])
        why = None
        if ge is None or gj is None:
            why = "page:camera"                        # (the copy's own entries are gone: nothing to make)
        else:
            try:
                g_el, g_js, t0 = DRN.page(m["tid"], m["sid"], els[m["e0"]], js[m["j0"]], m["start"], m["ce"], m["at"])
                DRN.grey_copy(m["src"], os.path.join(hf, "media", f"drain{m['sid']}.jpg"))
            except Exception as e:                     # noqa: BLE001 - a grey drain never fails a part: the photo keeps its colour
                why = e.code if isinstance(e, DRN.Skip) else "page:camera"
        if why is None:
            els[ge], js[gj] = g_el, g_js
            drawn[str(m["sid"])] = round(t0, 3)
            n += 1
            continue
        if ge is not None:
            els[ge] = ""
        if gj is not None:
            js[gj] = ""
        drawn.pop(str(m["sid"]), None)
        _drain_skip(skipped, m["sid"], why)
    return n


def _drain_css(DRN, drawn):
    """(2026-12-07, the grey drain) the grey copies' ONE CSS rule - only on a page that draws one; else "" (the CSS as before)"""
    if DRN is None or not drawn:
        return ""
    return DRN.CSS


def _drain_note(hf, drawn, skipped):
    """(2026-12-07, the grey drain) hf/drain.json: the grey copies this page drew (id -> onset, the page's seconds) and skipped (id ->
    why) - written when there is one, or when an earlier note is there (never stale). Its own file: hf/photofx.json is not touched
    (the exports read every id there as a treatment). A failed write is one line, never a failed build"""
    note = os.path.join(hf, "drain.json")
    if not (drawn or skipped or os.path.exists(note)):
        return
    try:
        with open(note, "w", encoding="utf-8") as fh:
            json.dump({"v": 1, "drawn": drawn, "skipped": skipped}, fh, indent=1, ensure_ascii=False)
    except Exception as e:                             # noqa: BLE001 - a note, never a failed build
        print(f"[hf_build] drain.json not written ({type(e).__name__})")


@VL.for_page                                             # (the video's language while its page is built - 2026-11-15)
def build(slug):
    from studio import gtacue as _GC                     # another creator's gameplay only in a video that allows it - an opt-out
    _GC.guard(slug)                                       # after place wins (2026-11-12); never a stop for any other video
    root = os.path.join("projects", slug)
    hf = os.path.join(root, "hf")
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    wd = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    words = Words(wd["words"])
    lang = VL.current()                                   # the video's language (studio/vlang.py, a part's = its video's; 2026-11-15,
    #                                                       bug mwdmfoyt): <html lang>, its counters' numbers, the timing's common words
    da = {"accent": "#2EC4F1", "background": "#0A1220", "text": "#FFFFFF", **plan.get("da", {})}
    shots = plan["shots"]
    total = wd["duration"] + 0.4
    shots[0]["start"] = 0.0
    for a, b in zip(shots, shots[1:]):
        a["end"] = b["start"]
    shots[-1]["end"] = total
    _cap_word_cards(shots, plan, reg, wd["words"])        # (Muse autopilot: an 8 s card of words on a long line - in memory only)

    os.makedirs(os.path.join(hf, "media"), exist_ok=True)
    os.makedirs(os.path.join(hf, "audio"), exist_ok=True)
    _drain_sweep(os.path.join(hf, "media"))           # (2026-12-07, the grey drain) an earlier build's grey copies go first
    voice_name = "voice" + os.path.splitext(wd["audio"])[1]
    from studio import voicecheck as _VC                 # (2026-11-17 review, bug mwj48xrg: a render part's render keeps the voice it
    _VC.keep_played(root, wd["audio"])                    # played when its page now gets another - the joins check that one)
    shutil.copy(wd["audio"], os.path.join(hf, "audio", voice_name))

    vjobs = []                # (source, normalised destination)
    own = {}                  # the shot clips' file stems -> (source, need): the templates' copies of them get the same (_shot_copies)
    els, js = [], []          # DOM elements in z-order, timeline statements
    sfx_marks = []            # (time, family)
    fx = sorted(os.listdir(FX_DIR)) if os.path.isdir(FX_DIR) else []
    leaks = [x for x in fx if x.startswith("burn-") and x.endswith(".mp4")]      # blue/white light leaks
    films = [x for x in fx if x.startswith("film-") and x.endswith(".mp4")]      # warm orange film burns
    rains = itertools.cycle([x for x in fx if x.startswith("rain-")] or [None])   # falling money on black (screen blend)
    last_rain = -1e9
    try:
        fxmeta = json.load(open(os.path.join(FX_DIR, "fx.json")))   # durations, paired sounds, wipe cover windows
    except Exception:
        fxmeta = {}
    glitches = [x for x in fx if x.startswith("glitch-") and x.endswith(".mp4")] if plan.get("glitch", True) else []
    gcyc = itertools.cycle(glitches) if glitches else None
    wipes = [x for x in fx if x.startswith("wipe-") and x.endswith(".webm")]
    wcyc = itertools.cycle(wipes) if wipes else None
    wipe_every = plan.get("wipes", 7)                    # a shape wipe on every Nth cut (0 disables)
    tvs = [x for x in fx if x.startswith("tv-")  and x.endswith(".mp4")]
    n_flash = 0
    style = plan.get("burn_style", "mix")                 # "mix" | "leak" | "film"
    if style == "leak" or not films:
        burns = leaks
    elif style == "film" or not leaks:
        burns = films
    else:
        burns = [x for pair in itertools.zip_longest(leaks, films) for x in pair if x]
    burn_every = plan.get("burns", 3)                 # a flash on every Nth cut; 0/false disables
    bcyc = itertools.cycle(burns) if burns else None
    burn_els = []
    allbg = sorted(x for x in os.listdir(BG_DIR) if x.endswith(".mp4")) if os.path.isdir(BG_DIR) else []
    dark = [x for x in allbg if "-color-" not in x]        # dark grid / topo loops
    color = [x for x in allbg if "-color-" in x]           # bright coloured grids
    bstyle = plan.get("backdrops", "all")                  # "all" (alternate) | "dark" | "color"
    if bstyle == "dark" or not color:
        bgs = dark or color
    elif bstyle == "color" or not dark:
        bgs = color
    else:
        bgs = [x for pair in itertools.zip_longest(dark, color) for x in pair if x]
    bgcyc = itertools.cycle(bgs) if bgs else None
    mv = itertools.cycle(MOVES); prev_move = None
    tcycle = itertools.cycle(TRANS)
    # motion-design templates (studio/motion.py, plan "theme"): full-screen template shots + overlays on footage
    mctx = None
    if plan.get("motion"):
        from studio import motion as M
        mctx = M.Ctx(hf, theme=plan.get("theme"))
        mctx.libs = []                                # (RI3 R2f-2) the page libraries its templates ask for (a Text FX title's
        #                                               preset): ONE <script data-lib> before the timeline script. Only this page
        #                                               builder opts in - motion.Ctx has none (a preview, the QA: no library)
    cuts_only = plan.get("cuts_only", False)          # clean cuts; light leaks are the only transition effect
    # a style's own grammar (studio/stylekeys.py - None = the renderer's own): its camera on every footage clip, and how each cut comes
    # in (decided once for the WHOLE video: a render part reads its main project's plan, so the same cuts dissolve wherever it is cut)
    try:
        cam_page = SM.camera_on(plan, root=root)      # (2026-12-06) the camera decides this page's stills + footage: its <html> says so,
        #                                               data-camera="v1", the exports follow the page (premiere._cam_page); a video the old
        #                                               camera began keeps it (stillmotion.began_old: one camera a video)
        if not cam_page and SM.camera_on(plan):
            if SM.video_off(root):                    # (2026-12-08) the member's own choice for this video (studio/switches.py)
                print("[camera] the camera is off for this video (the member's choice: python -m app.status engine "
                      f"{__import__('studio.switches').switches.request_of(SM._main_root(os.path.normpath(str(root))))})")
            else:
                print("[camera] this video keeps the old camera: a page of it was built before the camera (one camera a video - a fresh "
                      "build of it, its hf folders gone, takes the camera)")
    except Exception as e:                            # noqa: BLE001 - never stops a build (fix round 2026-12-08): today's camera
        print(f"[camera] WARNING: {e.__class__.__name__}: {e} - the old camera")
        cam_page = False
    try:
        fm = SM.footage_cam(plan, SK.footage_motion(plan), explicit=cam_page, log=print)   # (the camera: none filed = every clip as filmed)
    except Exception as e:                            # noqa: BLE001 - the footage camera of before the release (the style's own, else the renderer's)
        print(f"[camera] WARNING: the footage camera ({e.__class__.__name__}: {e}) - the old camera")
        cam_page, fm = False, SK.footage_motion(plan, log=lambda m: None)
    SK.photo_fx(plan)                                 # (2026-12-04) the style's photo notes: read here once, so a wrong value is said
    #                                                   even when no photo is treated (studio/photofx.py follows them)
    cutg = SK.cut_grammar(plan, SK.main_shots(root, shots))
    # the move of every full-frame still (studio/stillmotion.py, the DOC-CALM picker - photos are a first-class shot in every style):
    # picked here in memory (the picker's own earlier picks again: an edit gets a fresh one); a render part plays the whole video's
    # picks that slice / render_parts --only wrote into its plan.json (a part picking alone repeats moves at its joins); a shot's own
    # movement is kept as written; plan "still_moves": "cycle" = the old zoom / pan cycle
    mv_snap = [(s_, s_.get("movement")) for s_ in shots]
    try:
        SM.assign(shots, reg, plan, root, log=print, repick=not SM.is_part(root), words=wd["words"],
                  camera=cam_page)                 # (words: the camera's word times; camera: this page's verdict)
    except Exception as e:                            # noqa: BLE001 - never stops a build: those stills keep the old cycle
        if cam_page:                                  # (fix round 2026-12-08) the camera's chooser failed: today's camera on this page -
            print(f"[camera] WARNING: {e.__class__.__name__}: {e} - the old camera")   # no marker, the picker, the style's / renderer's
            cam_page, fm = False, SK.footage_motion(plan, log=lambda m: None)          # footage camera (the exports follow that page)
            for s_, m_ in mv_snap:                    # (the half-done camera picks undone)
                if m_ is None:
                    s_.pop("movement", None)
                else:
                    s_["movement"] = m_
            try:
                SM.assign(shots, reg, plan, root, log=print, repick=not SM.is_part(root), words=wd["words"], camera=False)
            except Exception as e2:                   # noqa: BLE001
                print(f"[hf_build] WARNING the still moves were not picked ({e2.__class__.__name__}: {e2}) - those stills keep the old zoom / pan cycle")
        else:
            print(f"[hf_build] WARNING the still moves were not picked ({e.__class__.__name__}: {e}) - those stills keep the old zoom / pan cycle")
    # (2026-12-03) the photo treatments (studio/photofx.py: a frame on a grid, a print, a two-up, a name tag, a big number on a few of
    # the plain photos - only a plan with "photofx": {"v": 1}; RONA_PHOTOFX=0 turns them off): picked beside the still moves, a render
    # part plays the whole video's picks. PFX None = off, no record or not picked: every photo is the plain photo with its move, the
    # page as before (picks left on the shots of a plan without the record are NOT drawn)
    PFX = PFD = None
    try:
        from studio import photofx as PFX, photofx_draw as PFD
        fx_rec = plan.get("photofx")                  # (no record {"v": 1} - a plan from before, "photofx": false: nothing is picked
        if PFX.on() and isinstance(fx_rec, dict) and fx_rec.get("v") == 1 and not isinstance(fx_rec.get("v"), bool):   # AND none drawn)
            PFX.assign(shots, reg, plan, root, words=wd["words"], repick=not SM.is_part(root), log=print)
        else:
            PFX = None
    except Exception as e:                            # noqa: BLE001 - never stops a build: the plain photos with their moves
        print(f"[hf_build] WARNING the photo treatments were not picked ({e.__class__.__name__}: {e}) - every photo stays plain with its move")
        PFX = None
    DRN = _drain_pick(shots, reg, plan, root, wd["words"])   # (2026-12-07, the grey drain) the photos that lose their colour on
    #                                                    their bad line, picked right AFTER the treatments; None: the page as before
    calm_ids = []                                      # (image engine release 2: the camera meets the drain) the study's calm push on
    if DRN is not None and cam_page:                   # the stills a drain asks it for (stillmotion.calm) - named on the page's <html
        try:                                           # data-calm> so the exports follow the page; camera or drain off: none
            calm_ids = SM.calm(shots, reg, plan, root, camera=cam_page, log=print)
        except Exception as e:                         # noqa: BLE001 - never stops a build: those stills keep the camera's move
            print(f"[hf_build] WARNING the grey drains' calm push was not set ({e.__class__.__name__}: {e}) - their stills keep the camera's move")
            calm_ids = []
    part_no = int((re.search(r"_p(\d+)$", slug) or [0, 0])[1]) if SM.is_part(root) else 0   # (a render part: its number)
    # the game tag on every shot whose picture is not GTA 6 (plan "game_tags": on by default in the 8 GTA styles; studio/gtakit.py)
    gtags = GK.tags_cfg(plan) if mctx else None
    card_until, n_tags = None, {}                      # (a held full-screen card of an earlier shot still covers the picture until)
    held_spot = None                                   # (a held overlay that moved the tag: the shots under it keep the tag there too)
    held_any = 0.0                                     # (until when ANY held template is still on screen - a My-gameplay shot's tag
                                                       #  never moves top-left under one: it may sit there - the 2nd review)
    hinted = set()                                     # (a member's list template told how to follow its words: once a build)
    drawn_sc = []                                      # (RI phase 3 M1a: Rona Studio scenes this page really draws - shapes only)
    base_ft = {}                                       # (the style's own footage shots - its base footage templates: read at the
    #                                                    first cut note, _own_footage_shot)
    stills = {}                                        # (2026-11-18: the still frames cut for clips a template drew as a picture -
    #                                                    _picture_stills, each cut once a build)
    # ----------------------------------------------------------------------------- shots
    wspan = None                                       # (the web cards' spans on the whole video's clock: read at the first one)

    def lead_of(k_):                                   # how long before its start shot k_'s element comes in (cs below)
        if not k_:
            return 0.0
        s_ = shots[k_]
        return SK.lead(plan, cutg, s_, k_) if (cutg and not s_.get("transition") and cutg.get(s_["id"])) else T
    # (2026-11-22, the Skool post "bug in reaper") a card with nothing to read is never drawn - and (2026-11-23, the owner's yacht
    # video, channel-test item 7) a footage shot with no footage is never a card of words: a GTA 6 video's shot gets the gap tier's
    # moment of its line, any other shot holds the picture next to it, else the card before runs on, else the style's backdrop loop
    # plays there (_no_empty_cards - in memory only; hf/holds.json says what it held)
    _no_empty_cards(slug, root, shots, reg, None, wd["words"], lead=lead_of)
    n_held = 0                                         # (the held shots so far: no picture element of their own)
    drawn = {}                                         # (2026-11-23) each picture element: its shot id -> what it plays (a held shot's
    #                                                    template gets it as its backdrop - pic below)
    carded = set()                                     # (the shots drawn as a card: no captions over them)
    tdrawn = set()                                     # (2026-11-25, bug mwu5odu3: the shots whose template was drawn)
    fx_drawn, fx_skipped, fx_pop = {}, {}, -1e9        # (2026-12-03) the photo treatments this page drew (id -> type) / skipped
    #                                                    (id -> why), and when a card's entrance last popped
    dr_drawn, dr_skipped, dr_made = {}, {}, []         # (2026-12-07, the grey drain) the copies drawn (id -> onset) / skipped (id ->
    #                                                    why), and what _drain_end makes of each at the end of the build
    for k, s in enumerate(shots):
        sid = s["id"]; r = reg.get(str(sid), {})
        held = "_hold_by" in s                         # (2026-11-22) its picture is drawn by another shot's element (it holds that
        #                                                clip: _no_empty_cards) - no picture, card or cut of its own
        frame, tagged = None, False                    # what this shot's template does to its picture / it got a game tag
        kind = "image" if s["kind"] == "screenshot" else s["kind"]
        own_end = float(s.get("_own_end", s["end"]))   # (2026-11-23) a holder's own cut: its template, its word window and its
        #                                                overlays end there - only its picture runs on over the shots it holds
        if s.get("_backdrop") and not held:
            kind = "backdrop"                          # (nothing to hold: the style's backdrop loop, no words - _no_empty_cards)
        elif kind != "card" and not r.get("file") and not held:   # (2026-11-23) a no-footage shot no hold covered: a card of its
            if isinstance(s.get("card"), dict) and not card_empty(s["card"]):   # own only - never its search, its must_show or a line
                kind = "card"
            else:
                kind = "none"
                print(f"[build] WARNING shot {sid}: no footage and nothing to hold - nothing drawn (never its search or a line as a card)")
        hud = kind in ("video", "image") and (GK.hud_whole(r) or bool(s.get("hud")))  # gameplay whose HUD must stay whole (no push-in)
        pm = kind in ("video", "image") and GK.pack_moment(r)   # (2026-11-16, bug mwjmxkk5) an official GTA 6 pack shot: marked
        pack = pm and not hud                                   # data-cam="pack" (the exports read it), one push to 1.06 - its HUD
        cam = ' data-cam="pack"' if pm else ""                  # moment the drift (its own "hud": true, gtakit.hud_whole)
        gk = cutg.get(sid) if (cutg and k and not s.get("transition")) else None   # this cut, as the style's cut grammar decided it
        hard_in = SK.entry(plan, cutg, s, k)[0]               # a hard cut into this shot (cuts only, its own "cut", the cut grammar)
        cs = max(s["start"] - ((SK.lead(plan, cutg, s, k) if gk else T) if k else 0), 0.0)   # clip start (incoming overlap; a longer
        #                                                                                      dissolve of the style's starts it earlier)
        ce = s["end"]
        dur = ce - cs
        n_held += held
        trk = (k - n_held) % 2                         # (a held shot draws no picture: the next one still alternates its track)
        tid = f"s{sid}"
        e0, j0 = len(els), len(js)                     # (2026-11-16: this shot's own picture element + camera - shot_cam)
        if held or kind == "none":
            pass                                       # (the shot it holds runs on over it - its templates and overlays still come)
        elif kind == "backdrop":                       # (2026-11-23) the style's backdrop loop, as a web card plays it - no words
            bgn = s.get("backdrop") if isinstance(s.get("backdrop"), str) and s.get("backdrop") not in ("", "blur") else None
            bgn = (bgn if bgn.endswith(".mp4") else bgn + ".mp4") if bgn else None
            if not (bgn and os.path.isfile(os.path.join(BG_DIR, bgn))):
                bgn = next(bgcyc) if bgcyc else None
            if bgn:
                m0 = (k * 3) % 12
                shutil.copy(os.path.join(BG_DIR, bgn), os.path.join(hf, "media", f"{tid}bg.mp4"))
                els.append(f'<video id="{tid}" class="clip media bgvid" data-start="{cs:.3f}" data-duration="{dur:.3f}" '
                           f'data-track-index="{trk}" data-media-start="{m0}" data-volume="0" muted playsinline src="media/{tid}bg.mp4"></video>')
                drawn[sid] = {"path": os.path.join(BG_DIR, bgn), "video": True, "cs": cs, "dur": dur, "media0": float(m0),
                              "owner": None, "tid": tid, "els": (e0, len(els)), "js": (j0, len(js))}
            else:
                kind = "none"
                print(f"[build] WARNING shot {sid}: no footage and nothing to hold - nothing drawn (no backdrop loop in library/bg; "
                      f"never its search or a line as a card)")
        elif kind in ("video", "image"):
            if r["kind"] == "video":
                vjobs.append((os.path.join(root, r["file"]), os.path.join(hf, "media", f"{tid}.mp4"), 0.3 + dur + 0.1))
                stem = os.path.splitext(os.path.basename(r["file"]))[0].replace(" ", "_")     # (ctx.media's name for a copy of it)
                own[stem] = (vjobs[-1][0], max(vjobs[-1][2], own.get(stem, ("", 0.0))[1]))
                els.append(f'<video id="{tid}" class="clip media" data-start="{cs:.3f}" data-duration="{dur:.3f}" '
                           f'data-track-index="{trk}" data-media-start="0.3" data-volume="0" muted playsinline '
                           f'src="media/{tid}.mp4"{cam}></video>')
                if fm != "none":                          # (the style's footage_motion "none": the clip as filmed, a HUD shot too)
                    js.append(motion_js(f"#{tid}", "hud" if hud else "pack" if pack else "video", cs, dur, fm=fm))
            else:
                ext = os.path.splitext(r["file"])[1]
                shutil.copy(os.path.join(root, r["file"]), os.path.join(hf, "media", f"{tid}{ext}"))
                layout = SM.layout_of(s, r)             # a comic cover / page (portrait, commentary videos) = a card on its
                # blurred copy, never cropped to a 16:9 strip - unless the picker gave it a tilt over its whole height (stillmotion)
                if layout == "inset":
                    # framed card (website screenshot / document / photo) that pops in over a backdrop
                    pos = "top" if r.get("platform") == "web" else "center"
                    t0 = cs if k else s["start"]        # pop in while the shot fades in, never a bare backdrop
                    wz = None                           # a website card's zoom ends on the page's own text - never on "80% 26%"
                    if r.get("platform") == "web":      # x1.75, which cut every line of today's Wikipedia mid-word at the left
                        wz = WC.card_zoom(os.path.join(root, r["file"]), s.get("focus"), s.get("zoom"))   # edge (2026-11-16, bug
                        if wspan is None:               # mwjmxkk5 - studio/webcard.py); too short a shot: no zoom - decided on its
                            wspan = WC.spans(root, shots, total)   # span on the WHOLE video's clock, as the line check does (never
                        sp_ = wspan.get(sid, s["end"] - s["start"])   # on its clip: a render part's first shot has no lead-in)
                        if not WC.zooms(sp_):
                            wz = dict(wz, z=1.0, why=f"a {sp_:.2f} s shot is too short to end its zoom before the cut")
                        for n_ in wz.get("notes") or []:
                            print(f"[build] shot {sid}: {n_}")
                        if wz["z"] <= 1.0:
                            print(f"[build] shot {sid}: web card not zoomed ({wz.get('why')})")
                    focus = wz["origin"] if wz else "50% 50%"
                    img_html = (f'<div id="{tid}c" class="icard"><img src="media/{tid}{ext}" '
                                f'style="object-position:50% {pos};transform-origin:{focus}" /></div>')
                    bgname = s.get("backdrop") or (next(bgcyc) if (bgs and r.get("platform") == "web") else None)
                    if bgname and bgname != "blur" and os.path.exists(os.path.join(BG_DIR, bgname if bgname.endswith(".mp4") else bgname + ".mp4")):
                        bgname = bgname if bgname.endswith(".mp4") else bgname + ".mp4"
                        shutil.copy(os.path.join(BG_DIR, bgname), os.path.join(hf, "media", f"{tid}bg.mp4"))
                        # looping grid/topo video is the main clip (so the transition applies to it); the card sits above
                        els.append(f'<video id="{tid}" class="clip media bgvid" data-start="{cs:.3f}" data-duration="{dur:.3f}" '
                                   f'data-track-index="{trk}" data-media-start="{(k * 3) % 12}" data-volume="0" muted playsinline src="media/{tid}bg.mp4"></video>')
                        els.append(f'<div id="{tid}w" class="clip imgwrap clear" data-start="{cs:.3f}" data-duration="{dur:.3f}" data-track-index="{trk + 2}">{img_html}</div>')
                    else:
                        els.append(f'<div id="{tid}" class="clip imgwrap" data-start="{cs:.3f}" data-duration="{dur:.3f}" data-track-index="{trk}">'
                                   f'<div class="bgb" style="background-image:url(media/{tid}{ext})"></div>{img_html}</div>')
                        js.append(f'tl.fromTo("#{tid} .bgb",{{scale:1.0}},{{scale:1.12,duration:{dur:.3f},ease:"none"}},{cs:.3f});')
                    js.append(f'tl.fromTo("#{tid}c",{{scale:0.80,opacity:0,y:60,rotation:-1.6}},{{scale:1,opacity:1,y:0,rotation:0,duration:0.6,ease:"back.out(1.7)"}},{t0:.3f});')
                    js.append(f'tl.to("#{tid}c",{{scale:1.07,duration:{max(dur-0.6,0.5):.3f},ease:"none"}},{t0+0.6:.3f});')
                    if wz and wz["z"] > 1.0:            # zoom onto the page's text (the article, its title + infobox, a headline)
                        js.append(f'tl.fromTo("#{tid}c img",{{scale:1.0}},{{scale:{wz["z"]:g},duration:{WC.zoom_len(dur):.3f},ease:"power2.inOut"}},{t0+0.9:.3f});')
                    sfx_marks.append((s["start"] + 0.05, "pop"))
                    if wz and wz["z"] > 1.0:
                        sfx_marks.append((t0 + 0.9, "type"))          # keyboard clicks while the camera zooms into the page
                else:
                    # (mv_own, never `own`: that name is the shot clips' stem map _shot_copies needs - 2026-11-13 review: a still
                    # before a video crashed the build or dropped the template copies' normalising)
                    mv_own = s.get("movement")
                    if (hud or pack) and SM.picked(mv_own):   # a pick left on a My-gameplay still: its HUD stays whole (the hud drift);
                        mv_own = None                         # on an official pack still: the pack push (2026-11-16)
                    if SM.is_still(mv_own):               # a still move (studio/stillmotion.py): played as planned - also a repeat
                        prev_move = SM.name(mv_own)
                        tm = s["start"] if (hard_in and k) else cs        # (a hard cut shows the still from its cut: the whole
                        R = SM.resolve(SM.with_cut(mv_own, s["start"] - tm), tm, ce - tm, SM.size_of(os.path.join(root, r["file"])))   # move
                        #                                                  is seen; with_cut: the camera's "at" counts from the cut on a dissolve-in)
                        els.append(f'<img id="{tid}" class="clip media" data-start="{cs:.3f}" data-duration="{dur:.3f}" '
                                   f'data-track-index="{trk}" src="media/{tid}{ext}" style="{SM.origin_css(R)}"{cam} />')
                        cuts_ = "" if (hud or pack or R.get("box")) else still_cuts(f"#{tid}", tm, ce - tm)
                        if cuts_:                         # (Muse autopilot, 2026-12-16) a long still: its move over the first
                            R = SM.resolve(SM.with_cut(mv_own, s["start"] - tm), tm, (ce - tm) / still_n(ce - tm),   # piece only
                                           SM.size_of(os.path.join(root, r["file"])))   # (a tween still running under the cuts
                        js.append(SM.move_js(f"#{tid}", R) + cuts_)   # wins in the page), then cuts to its own details (never a
                        #                                               tilt / pan's own bigger box: it moves already)
                    else:
                        m = mv_own or next(mv)
                        if not mv_own and m == prev_move:  # (a shot's OWN movement is never swapped for a repeat - premiere mirrors it)
                            m = next(mv)
                        prev_move = m
                        if hud and not mv_own:            # (after prev_move: the moves cycle stays in step with premiere's)
                            m = "hud"
                        elif pack and not mv_own:         # (an official pack still: the one push to 1.06, as its clips)
                            m = "pack"
                        els.append(f'<img id="{tid}" class="clip media" data-start="{cs:.3f}" data-duration="{dur:.3f}" '
                                   f'data-track-index="{trk}" src="media/{tid}{ext}"{cam} />')
                        js.append(motion_js(f"#{tid}", m, cs, dur))
            drawn[sid] = {"path": os.path.abspath(os.path.join(root, r["file"])), "video": r["kind"] == "video", "cs": cs, "dur": dur,
                          "media0": 0.3 if r["kind"] == "video" else 0.0, "owner": s.get("_took", sid), "tid": tid,
                          "els": (e0, len(els)), "js": (j0, len(js))}   # (2026-11-23: what the shots it holds show - pic below)
        else:
            els.append(card_html(tid, s, cs, dur, trk))
            js.extend(card_js(tid, s, s["start"], s["end"] - s["start"], words))
            carded.add(sid)
        # (2026-11-23) the picture under this shot's template: its own (as before); the one it holds (another shot's element draws
        # it: a held shot) - its own picture still when it is the shot whose picture comes in early; else another shot's picture,
        # the style's backdrop loop or a card (other): its template gets it only as its backdrop - never as its subject
        # (a no-footage shot nothing covers - kind "none": no picture at all - is "other" too: its template never fills its picture
        #  from the shot before or the shots around it)
        pic = ((drawn.get(s["_hold_by"]) or {"path": None, "owner": None}) if held else
               {"path": None, "owner": None, "none": True} if kind == "none" else drawn.get(sid))
        other = pic is not None and pic.get("owner") != sid
        subj = _subject_pic(getattr(M, s["template"].get("type"), None) if (mctx and other and isinstance(s.get("template"), dict)
                                                                            and isinstance(s["template"].get("type"), str)) else None,
                            s.get("template"))
        if subj:
            what = (f"shot {pic['owner']}'s picture" if pic.get("owner") is not None else
                    "the style's backdrop loop" if pic.get("path") else "no picture at all" if pic.get("none") else "a card")
            print(f"[build] shot {sid}: {s['template']['type']} skipped - its {subj} is its subject, and this shot has no footage of "
                  f"its own ({'it holds' if held else 'it plays'} {what}): never another shot's picture under its caption")
        elif (mctx and isinstance(s.get("template"), dict) and s["template"].get("type") == "gta_ui_endscreen"
              and (nx_ := _next_shot_id(root, shots, k)) is not None):
            # (2026-11-26) the end screen is drawn on the video's LAST shot only: a step after the plan (studio/review.py fill cutting
            # a long shot in two, rushes place, the counter mapping) can put a shot after it, and it went black mid-video with plain
            # footage after it - nothing of it is drawn there (a render part's last shot too, while the whole video goes on after it)
            print(f"[build] shot {sid}: gta_ui_endscreen skipped - the end screen is drawn on the video's last shot only (shot {nx_} "
                  f"comes after it: a step after the plan cut it) - {'a card' if kind == 'card' else 'its own footage'} instead")
        elif mctx and s.get("template"):
            tp = dict(s["template"]); typ = tp.pop("type"); fn = getattr(M, typ)
            import inspect
            params = inspect.signature(fn).parameters
            own_g = _pic_rules(fn)                                          # (a key its own grammar fills is left to it: 2026-11-15 review)
            if other:                                                       # (2026-11-23) another shot's picture / the backdrop loop
                if ("bg" in params and "bg" not in own_g and pic.get("path")     # under it: only its backdrop - never its img / src
                        and (not tp.get("bg") or not str(tp["bg"]).startswith(("media:", "projects", "C:", "/")))):
                    tp["bg"] = pic["path"]
            else:
                if "img" in params and "img" not in own_g and "img" not in tp and r.get("file") and r["file"].lower().endswith((".jpg", ".jpeg", ".png", ".webp")):      # e.g. item_card: the shot's own photo
                    tp["img"] = os.path.join(root, r["file"])
                elif "img" in params and "img" not in own_g and "img" not in tp and r.get("file") and fn.__name__.startswith("cl_"):   # Comic Lore cards play a
                    tp["img"] = os.path.join(root, r["file"])                  # fetched trailer clip as well as a panel
                if "src" in params and "src" not in own_g and not tp.get("src") and r.get("file"):
                    tp["src"] = os.path.join(root, r["file"])                   # film_card: the shot's own clip
                if "bg" in params and "bg" not in own_g and (not tp.get("bg") or not str(tp["bg"]).startswith(("media:", "projects", "C:", "/"))) and r.get("file"):
                    tp["bg"] = os.path.join(root, r["file"])                    # e.g. chapter_word over the shot's own footage
            if tp.get("imgs") == "items":                                  # teaser: photos of every list item
                main = re.sub(r"_p\d+$", "", root)
                mplan = json.load(open(os.path.join(main, "plan.json"), encoding="utf-8"))
                mreg = json.load(open(os.path.join(main, "sources.json"), encoding="utf-8"))
                tp["imgs"] = [os.path.join(main, mreg[str(x["id"])]["file"]) for x in mplan["shots"]
                              if (x.get("template") or {}).get("type") == "item_card" and mreg.get(str(x["id"]), {}).get("file")][:6]
            # its pictures: each a real file, the shot's own / the shot before's instead, or left out - said (2026-11-15: a picture
            # found nowhere, a description or a card shot's id stopped the whole render part; _template_pictures)
            if other:                                                       # (2026-11-23: no picture of another shot filled in)
                _template_pictures(tp, fn, params, root, None, None, s["id"], near=None)
            else:
                _template_pictures(tp, fn, params, root, os.path.join(root, r["file"]) if r.get("file") else None,
                                   lambda sid=sid: _shot_before(root, shots, sid), s["id"], near=lambda sid=sid: _Near(root, shots, sid))
            if isinstance(tp.get("imgs"), list):            # (a file found nowhere goes too, 2026-11-15 - not only a "media:" one)
                res = [_resolve(x.strip(), root) if isinstance(x, str) else x for x in tp["imgs"]]
                gone = [x for x, y in zip(tp["imgs"], res) if isinstance(x, str) and not (y and os.path.isfile(y))]
                if gone:
                    print(f"[build] shot {s['id']}: its imgs {', '.join(map(str, gone))} have no file now - left out")
                    if isinstance(tp.get("captions"), list) and len(tp["captions"]) == len(tp["imgs"]):
                        tp["captions"] = [c for x, c in zip(tp["imgs"], tp["captions"]) if x not in gone]
                tp["imgs"] = [y for x, y in zip(tp["imgs"], res) if x not in gone]
                if not tp["imgs"]:
                    tp.pop("imgs")
            if isinstance(tp.get("labels"), list):
                tp["labels"] = [tuple(x) if isinstance(x, (list, tuple)) else x for x in tp["labels"]]
            if not any(p_.kind == p_.VAR_KEYWORD for p_ in params.values()):
                for k_ in [k_ for k_ in tp if k_ not in params]:      # a key this template does not take (a planner's drift /
                    tp.pop(k_)                                         # pan on another card): dropped, never a TypeError
            _resolve_paths(tp, root, sid, typ)                      # a project-relative clip / sound path (a reaped style's) found; one
            #                                                         found nowhere left out - before `need` (2026-11-15: a needed one
            #                                                         skips the template, never a TypeError in the call)
            if r.get("ai"):                                         # an AI picture (studio/aibroll.py, bug mwmdsbce review): the frame's
                from studio import aibroll as _AB                   # source line says the AI credit - never the plan's "NASA" over it
                for k_ in _AB.frame_credit(tp, params, r):
                    print(f"[build] shot {sid}: {typ}'s {k_} is the AI picture's own - {tp[k_]!r}")
            need = [n_ for n_, p_ in list(params.items())[3:] if p_.default is p_.empty and n_ not in tp
                    and p_.kind in (p_.POSITIONAL_OR_KEYWORD, p_.KEYWORD_ONLY)]
            if need:                                                   # e.g. cl_panel with no panel: nothing was found for this
                print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} skipped - no {', '.join(need)} (nothing found for it: "   # shot
                      f"it stays {'a card' if kind == 'card' else 'its own footage'})")
            else:
                # ON the word it shows (its number / country / name), not on the shot's first frame: a 5-9 s shot put a figure
                # seconds before or after the narrator said it (studio/tplsync.py); its own footage carries on under it. A shot with
                # no footage of its own (drawn as a card above, a hand plan's template backdrop): the template IS its picture, on the
                # cut (2026-11-10: a full-screen graphic waited for its word, the bare card stage showed until then - up to 5 s)
                # 2026-11-23: a held shot's template lands on its word over the picture it holds (the backdrop loop too); a holder's
                # template stays inside its own shot (own_end) - only its picture runs on over the shots it holds
                foot = bool(pic.get("path")) if other else TS.has_footage(s, r)
                sv = dict(s, end=own_end) if own_end != float(s["end"]) else s
                if (typ == "reaper_scene" and not foot and isinstance(tp.get("form"), dict)   # (RI phase 3: a scene whose shot
                        and tp["form"].get("backdrop") == "footage"):
                    tp["form"] = dict(tp["form"], backdrop="stage")   # found no footage, nor a held picture, draws on the stage)
                t_on, why, miss = TS.place(sv, wd["words"], footage=foot,   # (miss: why the plan's own at_word was not used;
                                           lands=plan.get("lands"), lang=lang)   #  lands: the style's own timing)
                stays = TS.cut_note(sv, wd["words"], footage=foot, lands=plan.get("lands"), lang=lang)   # (2026-11-15, bug mwdmfoyt: a template
                #                         left on the cut of a long shot with nothing it shows said there - the log said nothing)
                if stays and _own_footage_shot(plan, typ, base_ft):   # 2026-11-16: never for the style's own footage shot (on the
                    stays = ""                                          # cut, no at_word): it named one on every footage shot
                n_els, n_js, n_libs = len(mctx.els), len(mctx.js), len(mctx.libs)
                borrow_theme(mctx, fn)                                  # another style's template: its CSS comes along
                d_on, h = own_end - t_on + 0.05, None                   # every template's dur: the rest of its shot + 0.05 s
                if "hold" in params and GK.takes_hold(fn):              # an overlay that may stay on through the next cuts (gtakit.span:
                    #                                                     plain footage shots of THIS page only - never into another part);
                    # 2026-11-15 (bug mwelel3h): only a template drawn for a Hold - a member's own `hold` (its seconds on screen) is
                    # passed as written, with the old dur. 2026-11-16 (the phase 2 landing review fixes 2): the plan's hold, else
                    # THIS call's (gtakit.asked: fn.hold_of - a Reaper kit device the plan parks), else the template's default
                    # (2026-11-24 review: the holder's OWN end - a held shot's stretched end made span's cut that end: the device's
                    # blurred bed (gta_guide _backdrop, h.foot) outlived it by the held stretch)
                    h = GK.span(shots[:k] + [sv] + shots[k + 1:], k, GK.asked(fn, tp, params), reg, t_on,
                                after=getattr(fn, "hold_after", GK.AFTER), most=getattr(fn, "hold_max", None))
                    tp["hold"] = h                                      # a gtakit.Hold (falsy: no cut spanned = the old call)
                    if h:
                        d_on = h.end - t_on                             # 0.4 s after the last cut it spans + its 0.15 s fade
                # 2026-11-23 (bug mwq3d8sq): a template whose items land after its end - a War Tech map's pins JORDAN / QATAR / KUWAIT /
                # UAE / OMAN said over the next shot came after the map was gone, a list's lines said there kept its own pace - stays
                # on over the next plain shot(s) until its last item has been on screen TS.SEEN s (gtakit.hold_until: span's rule,
                # never over a card, another template, into another part); an item that still never shows is named in a WARNING. Not
                # when the plan's own hold keeps it to its shot, nor for a member's own `hold` (its seconds on screen: the old dur)
                free = not h and "hold" not in (s.get("template") or {}) and "hold" not in params   # (never one with a `hold` parameter:
                #   a template drawn for a Hold that the plan did not hold fades out by itself - Rona Studio kit's lists: the War Tech
                #   review, 2026-11-24 - held past its own exit, its late points landed after it was gone)
                most = getattr(fn, "hold_max", None)
                hm = GK.hold_until(shots, k, t_on + d_on + TS.REACH, reg, t_on, most=most) if free else None   # (as far as it may stay)
                late = TS.late(fn, tp, params, wd["words"], t_on, d_on, hm.end if hm else t_on + d_on + TS.REACH, lang=lang)   # (no
                #   hold: its lines up to TS.REACH after its end are read to NAME them in the WARNING - War Tech round 2)
                end0, lost = t_on + d_on, []
                want = [x for x in late if x[1] <= (hm.end if hm else 0.0) - TS.GONE]   # (the ones a hold can show at all)
                if want:
                    h = GK.hold_until(shots, k, min(want[-1][1] + TS.SEEN, hm.end), reg, t_on, most=most)
                    if h:
                        d_on = h.end - t_on
                        print(f"[build] shot {sid}: {getattr(fn, '__name__', typ)} - {_said_at(want)} come{'s' * (len(want) == 1)} after "
                              f"its shot ends ({end0:.2f} s): it stays on until the last one has been seen")
                if late:
                    lost = [x for x in late if x[1] > t_on + d_on - TS.GONE]
                if lost:
                    print(f"[build]   WARNING shot {sid}: {getattr(fn, '__name__', typ)} - {_said_at(lost)} come{'s' * (len(lost) == 1)} "
                          f"after it leaves the screen at {t_on + d_on:.2f} s and it cannot stay on longer ("
                          + ("its own hold keeps it to that" if not free else
                             f"{TS.REACH:g} s or more after its shot ends" if lost[-1][1] > end0 + TS.REACH - TS.GONE else
                             _no_hold(shots, k + 1 + (hm.n if hm else 0), reg)) + "): never seen")   # (where the longest hold stops)
                tk, tms, unsaid = None, None, []                        # a list template drawn for it: each line on its own word, as
                if TS.fills_times(params, fn):                          # the list overlay's items (2026-11-15, bug mwdmfoyt: a stack
                    tp.pop("times", None)                               # TETE / THORAX / ABDOMEN / PATTES came in at its own pace) -
                    tk = TS.times_key(params, tp)                       # its `times` is the renderer's, never a plan's
                    if tk:
                        tms, unsaid = TS.line_times(tp, wd["words"], t_on, d_on, tk, lang=lang)
                        if tms:
                            tp["times"] = tms
                if getattr(fn, "shot_cam", False) and r.get("file"):   # 2026-11-16 (Rona Studio kit, ON since 2026-11-17): a ring /
                    if held and pic.get("tid"):                         # bracket / spotlight gets its shot's picture (2026-11-23: a
                        (pa, pb), (pc, pd_) = pic["els"], pic["js"]     # held one: as the element that draws it plays it)
                        tp["cam"] = shot_cam(root, r, pic["tid"], els[pa:pb], js[pc:pd_], pic["cs"], pic["dur"], t_on)
                    else:
                        tp["cam"] = shot_cam(root, r, tid, els[e0:], js[j0:], cs, dur, t_on)
                GK.begin(mctx)
                mctx._times_used = None                                 # (2026-11-16: what a template drew on the words - below)
                mctx._scene_drawn = None                                # (RI phase 3 M1a: a Reaper scene's shape - below)
                catch_ = (OSError, ValueError) if GK.shipped(fn) else Exception   # (2026-11-25, bug mwux6b5c: a member's
                try:                                                                 #  card row raised KeyError - any error of a
                    fn(mctx, t_on, d_on, **tp)                                       #  member template now; the tool's own: as before)
                except catch_ as e:                                     # 2026-11-15: one card never fails a part (there was no try
                    del mctx.els[n_els:]; del mctx.js[n_js:]            # around a template: a missing picture stopped "part 4")
                    del mctx.libs[n_libs:]                              # (RI3 R2f-2: the page libraries it asked for go too)
                    GK.begin(mctx)                                      # (what it drew and declared is rolled back: no half card)
                    if getattr(e, "plain", None):                       # 2026-11-17 (Rona Studio kit's followers - studio/reapkit.py
                        print(f"[build]   shot {s['id']}: {getattr(fn, '__name__', typ)} skipped - {e.plain}")   # NotFound): ONE plain
                    else:                                               # line - which shot, what it looked for, in which clip
                        print(f"[build]   WARNING shot {s['id']}: {getattr(fn, '__name__', typ)} skipped - {type(e).__name__}: "
                              f"{str(e)[:160]} (it stays {'a card' if kind == 'card' else 'its own footage'})")
                else:
                    tdrawn.add(s["id"])                                 # (2026-11-25, bug mwu5odu3: its template drawn)
                    under = held or other                               # (2026-11-23: the picture it holds / plays is drawn from
                    pics = _picture_stills(mctx.els, n_els, hf, (pic.get("path") if under else os.path.join(root, r["file"]) if r.get("file")
                                                                 else None), own, pic.get("cs", cs) if under else cs,
                                           t_on, stills)                # 2026-11-18 (bug mwlagw5z): a clip it drew as a picture -> a still
                    if pics:
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', typ)} draws a clip as a picture (an <img> / a CSS url() - "
                              f"HyperFrames stops the whole part on one): a still frame of it instead - {'; '.join(pics)}")
                    frame = GK.declared(mctx, typ, tp)                  # card / picture / overlay / label (the game tag layer reads it)
                    if typ == "reaper_scene" and isinstance(getattr(mctx, "_scene_drawn", None), str):   # (RI phase 3 M1a: what
                        from studio import scenes as _SCN                                               #  it really drew -
                        drawn_sc.append({"id": s["id"], "shape": mctx._scene_drawn,                     #  shapes + line kinds
                                         "kind": _SCN.line_kind(wd["words"], float(s["start"]), float(s["end"]), lang)})   # only)
                    if under and pic.get("video"):                      # (2026-11-23) its copy of the picture it holds plays on from
                        TS.carry_footage(mctx.els, n_els, pic["path"], pic["cs"], media0=pic["media0"])   # where that element is
                    if t_on > s["start"]:
                        if kind == "video" and not under:
                            TS.carry_footage(mctx.els, n_els, r.get("file"), cs)
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} {why}")
                    # the plan pinned it to a word it could not go on: say why - not for a template that takes at_word itself (GTA's
                    # like click): it puts its own moment on that word wherever it starts; a word not said in the shot still gets the note
                    if miss and ("at_word" not in params or "not said" in miss):
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} - {miss}")
                    if stays:
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} {stays}")
                    tu = getattr(mctx, "_times_used", None) if tms else None    # 2026-11-16 review: the times the template USED (a
                    if isinstance(tu, dict) and isinstance(tu.get("times"), list):   # diagram that leaves an item out - studio/diagram.py
                        tms, lo = tu["times"], [str(x) for x in tu.get("left") or []]   # told), never the plan's
                    else:
                        lo = []
                    if tms:
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} - its {len(tms)} {tk} each on its word "
                              f"({', '.join(f'{x:.2f}' for x in tms)} s)" + (f" - {'items' if len(lo) > 1 else 'item'} {', '.join(lo)} of "
                                                                             f"its {tu.get('of')} left out (said above)" if lo else ""))
                    elif unsaid:
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} - its {tk} keep their own pace: "
                              f"{unsaid[0]!r} is not said while it is on screen")
                    elif not TS.fills_times(params, fn) and "times" not in tp:   # a member's own list said line by line, shown at
                        lh = TS.list_hint(fn, params)                           # its own pace: how its theme.py follows the words
                        lk = next((x for x in TS.LIST_KEYS if isinstance(tp.get(x), (list, tuple)) and len(tp[x]) >= 2), None) if lh else None
                        lt = TS.line_times(tp, wd["words"], t_on, d_on, lk, lang=lang)[0] if lk else None   # (2026-11-15 review)
                        if lt and lt[-1] - lt[0] >= 1.0:
                            nm = getattr(fn, "__name__", "template")
                            print(f"[build] shot {s['id']}: {nm} keeps its own pace for its {len(lt)} {lk}, said at "
                                  f"{', '.join(f'{x:.2f}' for x in lt)} s" + ("" if nm in hinted else f" - to show each on its word, "
                                                                                                 f"its theme.py: {lh}"))
                            hinted.add(nm)
                    if h:
                        fixed, extra = GK.keep_own(mctx.els, n_els, r.get("file"), h)   # the shots it spans keep their own footage
                        mctx.js.extend(extra)
                        for j in range(k + 1, k + 1 + h.n):
                            shots[j]["_held"] = sid                      # (no auto sticker under it)
                        held_any = max(held_any, float(h.end))
                        if frame["kind"] == GK.CARD:
                            card_until = h.end                           # (no game tag on top of it on the shots it spans)
                        elif frame.get("corner") or frame.get("top") is not None:
                            held_spot = dict(frame, kind=GK.OVER, until=None, end=h.end)   # (it uses the tag's corner: theirs move too)
                        print(f"[build] shot {s['id']}: {getattr(fn, '__name__', 'template')} stays on through {h.n} cut"
                              f"{'s' if h.n > 1 else ''} (over shot{'s' if h.n > 1 else ''} {', '.join(str(x) for x in h.ids)}), out at {h.out:.2f} s")
                        if fixed:
                            print(f"[build]   WARNING shot {s['id']}: the held {getattr(fn, '__name__', 'template')} kept its own shot's footage "
                                  f"past its cut - stopped at {h.cut:.2f} s ({'; '.join(fixed)}): draw it for hold.foot (studio/gtakit.py)")
                    snd = SK.sound_for(plan, typ)               # the style's own sound on this entrance (sfx_map; None = silent)
                    if snd is SK.MISSING:
                        sfx_marks.append((t_on + 0.2, "pop"))
                    elif snd:
                        sfx_marks.append((t_on + 0.2, snd))
        # (2026-12-03) a photo treatment (studio/photofx_draw.py) over this shot's own plain photo: only a full-frame still of its own
        # between hard cuts, with no template, overlay or game tag. The <img> above keeps its move; a treatment that cannot be drawn
        # rolls back what it appended and the plain photo stays (hf/photofx.json says why)
        if (mctx and PFX and isinstance(s.get("photofx"), dict) and kind == "image" and s["kind"] == "image" and not held
                and not other and not s.get("template") and not s.get("overlays") and r.get("file") and r.get("kind") != "video"
                and SM.layout_of(s, r) == "full" and hard_in and not gtags):
            fx_t, fx_d = s["start"], own_end - s["start"] + (0.05 if s["photofx"].get("type") in PFX.CARD else 0.0)   # (a card: every
            #  template's rule, the rest of its shot + 0.05 s; a see-through type has no exit: it ends ON its cut)
            fx_n = (len(mctx.els), len(mctx.js), len(mctx.libs))
            try:
                fx_typ = PFD.draw(mctx, fx_t, fx_d, s, r, root, plan)
            except Exception as e:                                      # noqa: BLE001 - one treatment never fails a part
                del mctx.els[fx_n[0]:]; del mctx.js[fx_n[1]:]; del mctx.libs[fx_n[2]:]
                fx_why = str(getattr(e, "plain", None) or f"{type(e).__name__}: {str(e)[:120]}")
                fx_skipped[str(sid)] = fx_why
                print(f"[build]   shot {sid}: photo fx {s['photofx'].get('type')} skipped - {fx_why} (the plain photo with its move stays)")
            else:
                fx_drawn[str(sid)] = fx_typ
                if not hasattr(mctx, "borrowed"):
                    mctx.borrowed = {}
                mctx.borrowed.setdefault("studio.photofx_draw", PFD.THEME)   # (its sheet on the page, once - _motion_css)
                if fx_typ in PFX.CARD and fx_t - fx_pop >= 20.0:        # (a card's entrance pops, at most once in 20 s - the
                    sfx_marks.append((fx_t + 0.05, "pop")); fx_pop = fx_t   # inset card's sound; the see-through types are silent)
        # (2026-12-07, the grey drain) this shot's photo loses its colour on its bad line (its key "drain", studio/drain.py): a grey
        # copy of the picture right above it - a text copy of its camera calls, its opacity on the study's curve - from the onset to
        # the cut, under the next shot, the leaks, the overlays and the subtitles. The still branch is only READ here (its element
        # and its camera text, one each); the grey file and the copy's final text come at the end of the build (_drain_end)
        if DRN is not None and isinstance(s.get("drain"), dict) and DRN.on():
            _drain_shot(DRN, s, r, tid, kind, held, other, hard_in, gtags, fx_drawn, els, js, e0, j0, ce, root, dr_drawn, dr_skipped,
                        dr_made)
        if gtags and kind in ("video", "image") and not held:           # the game tag: which game is on screen + whose footage it is
            #                                                             (a held shot: the tag of the shot it holds runs on over it)
            fr = frame or (held_spot if held_spot and held_spot["end"] > s["start"] else None)
            g = GK.tag_for(s, r, fr, gtags, since=card_until if card_until and card_until > s["start"] else None)
            if g and hud and fr is None and held_any <= float(s["start"]) + 0.01:   # (no template on the shot, none held over it: one that reports no corner may
                g["corner"] = "tl"                                       # sit top-left - a stamp, a prompt zoom) GTA's money / stars
                                                                         # sit under the tag's top-right spot
            fn_gt = getattr(M, "gta_recap_gametag", None) if g else None
            if fn_gt:
                borrow_theme(mctx, fn_gt)
                fn_gt(mctx, g["t0"], g["dur"], g["game"], credit=g["credit"], what=g["what"], corner=g["corner"], six=g["six"], top=g["top"])
                tagged = True
                n_tags[g["game"]] = n_tags.get(g["game"], 0) + 1
        if not k and part_no > 1 and s.get("burn"):       # a shot's own "burn" on the first shot of a render part (the part join is a
            bf = burn_for(s.get("burn"), k, films, leaks, glitches, fxmeta)   # plain cut): its flash starts on the part's first frame -
            if bf:                                         # the part before cannot carry its first half (2026-11-13 review)
                fd = min(fxmeta.get(bf, {}).get("dur", 0.32), 1.1)
                shutil.copy(os.path.join(FX_DIR, bf), os.path.join(hf, "media", f"bn{k}.mp4"))
                burn_els.append(f'<video id="bn{k}" class="clip burn" data-start="0.000" data-duration="{fd:.3f}" data-track-index="9" '
                                f'data-volume="0" muted playsinline src="media/bn{k}.mp4"></video>')
                if fxmeta.get(bf, {}).get("sfx"):
                    sfx_marks.append((0.0, "file:" + fxmeta[bf]["sfx"]))
        # transition into this shot (a held shot has no cut: the shot it holds runs on)
        if k and not held and kind != "none":          # (2026-11-23: nothing drawn - no cut into it)
            if gk:                                         # the style's cut grammar (cut_mix): a hard cut, or its dissolve
                tr = "cut" if gk[0] == "cut" else "fade"
            else:
                tr = s.get("transition") or ("fade" if kind in ("card", "backdrop") else next(tcycle))
            dis = bool(gk) and gk[0] == "dissolve"
            tl_ = gk[1] if dis else T                       # this cut's transition length (dissolve_len)
            a = s["start"] - tl_
            prev_inset = (shots[k - 1].get("layout") == "inset" or reg.get(str(shots[k - 1]["id"]), {}).get("platform") == "web")
            use_wipe = (wcyc and wipe_every and k % wipe_every == wipe_every // 2 and kind not in ("card", "backdrop") and tr != "tv"
                        and not prev_inset and s.get("transition") is None and not s.get("burn")) or (tr == "wipe" and wcyc)
            fx_sound = None
            if use_wipe or (tr == "tv" and tvs):
                # a shape wipe / TV-bars clip covers the frame; hard-cut to this shot in the middle of the covered window
                ff = next(wcyc) if use_wipe else tvs[k % len(tvs)]
                m_ = fxmeta.get(ff, {}); fd = m_.get("dur", 1.0)
                cov = m_.get("cover") or [fd * 0.45, fd * 0.55]
                ws = s["start"] - (cov[0] + cov[1]) / 2
                ext = os.path.splitext(ff)[1]
                shutil.copy(os.path.join(FX_DIR, ff), os.path.join(hf, "media", f"sw{k}{ext}"))
                burn_els.append(f'<video id="sw{k}" class="clip shapewipe" data-start="{max(ws,0):.3f}" data-duration="{fd:.3f}" data-track-index="4" '
                                f'data-volume="0" muted playsinline src="media/sw{k}{ext}"></video>')
                js.append(f'tl.fromTo("#{tid}",{{opacity:0}},{{opacity:1,duration:0.02}},{s["start"]:.3f});')
                if m_.get("sfx"):
                    sfx_marks.append((max(ws, 0), "file:" + m_["sfx"]))
                else:
                    sfx_marks.append((a + 0.05, "whoosh"))
                continue
            own_burn = burn_for(s.get("burn"), k, films, leaks, glitches, fxmeta)   # the shot's own "burn" (a name card's film burn)
            if own_burn or (burn_every and (burns or glitches) and k % burn_every == 0):
                if own_burn:
                    bf = own_burn
                else:
                    n_flash += 1
                    bf = next(gcyc) if (gcyc and n_flash % 5 == 0) else (next(bcyc) if bcyc else next(gcyc))
                fd = min(fxmeta.get(bf, {}).get("dur", 0.32), 1.1)
                shutil.copy(os.path.join(FX_DIR, bf), os.path.join(hf, "media", f"bn{k}.mp4"))
                bs = max(a + tl_ / 2 - fd / 2, 0.0)                   # flash peak on the cut
                burn_els.append(f'<video id="bn{k}" class="clip burn" data-start="{bs:.3f}" data-duration="{fd:.3f}" data-track-index="9" '
                                f'data-volume="0" muted playsinline src="media/bn{k}.mp4"></video>')
                fx_sound = fxmeta.get(bf, {}).get("sfx")
                if fx_sound:
                    sfx_marks.append((bs, "file:" + fx_sound))
            if cuts_only:
                if dis:                                    # a cuts-only style whose cut grammar dissolves into this shot
                    js.append(f'tl.fromTo("#{tid}",{{opacity:0}},{{opacity:1,duration:{tl_},ease:"power1.inOut"}},{a:.3f});')
                else:
                    js.append(f'tl.set("#{tid}",{{opacity:0}},{cs:.3f});tl.set("#{tid}",{{opacity:1}},{s["start"]:.3f});')
                if s.get("transition") == "smash" and mctx and k:
                    M.smash(mctx, s["start"], f"#s{shots[k - 1]['id']}", f"#{tid}"); sfx_marks.append((s["start"] - 0.3, "whoosh"))
                elif s.get("transition") == "whip" and mctx and k:
                    M.whip(mctx, s["start"], f"#s{shots[k - 1]['id']}", f"#{tid}"); sfx_marks.append((s["start"] - 0.2, "whoosh"))
                elif mctx and k and (s.get("transition") == "dip" or (plan.get("dip_every") and k % plan["dip_every"] == 0 and s.get("transition") is None)):
                    from studio.motion_deepdive import dip
                    dip(mctx, s["start"])
                if plan.get("credit_tags") and mctx and r.get("channel") and not s.get("template") and not tagged:
                    M.source_tag(mctx, s["start"], s["end"] - s["start"], r["channel"])     # (a game tag already credits it)
            elif tr == "cut":                              # a hard cut in a plan with transitions: the shot's own "cut" (it fell
                js.append(f'tl.set("#{tid}",{{opacity:0}},{cs:.3f});tl.set("#{tid}",{{opacity:1}},{s["start"]:.3f});')
                #                                            through to the fade before 2026-11-14) or the style's cut grammar
            elif tr == "push":
                js.append(f'tl.fromTo("#{tid}",{{x:{W}}},{{x:0,duration:{T},ease:"power3.out"}},{a:.3f});')
            elif tr == "zoomthru":
                js.append(f'tl.fromTo("#{tid}",{{opacity:0}},{{opacity:1,duration:{T},ease:"power2.out"}},{a:.3f});')
            elif tr == "whip":
                js.append(f'tl.fromTo("#{tid}",{{x:{int(W*0.6)},opacity:0.2}},{{x:0,opacity:1,duration:{T},ease:"expo.out"}},{a:.3f});')
            else:
                js.append(f'tl.fromTo("#{tid}",{{opacity:0}},{{opacity:1,duration:{tl_},ease:"power1.inOut"}},{a:.3f});')
            tsnd = SK.sound_for(plan, "dissolve" if dis else "cut", transition=True) if (gk or tr == "cut") else SK.MISSING
            if tsnd is not SK.MISSING:                     # the style's own sound on its cuts / dissolves (sfx_map; None = silent)
                if tsnd and not fx_sound:
                    sfx_marks.append(((a + 0.05) if dis else max(s["start"] - 0.05, 0.0), tsnd))
            elif not fx_sound and not cuts_only and tr != "cut":
                sfx_marks.append((a + 0.05, "impact" if kind == "card" else "whoosh"))
            if kind == "card":  # accent wipe + flash on card entries
                els.append(f'<div id="wp{sid}" class="clip wipe" data-start="{a-0.05:.3f}" data-duration="{T+0.6:.3f}" data-track-index="8"></div>')
                js.append(f'tl.fromTo("#wp{sid}",{{xPercent:-105}},{{xPercent:0,duration:0.22,ease:"power3.in"}},{a-0.05:.3f});'
                          f'tl.to("#wp{sid}",{{xPercent:105,duration:0.3,ease:"power3.out"}},{a+0.17:.3f});')

    if fx_drawn and cam_page:                          # (2026-12-06, the camera) a photo under a DRAWN treatment holds: the layer carries the
        for fsid, ftyp in fx_drawn.items():            # motion (the grammar's rule for a designed layer on a photo); a treatment that was
            d_ = drawn.get(int(fsid) if fsid.isdigit() else fsid)   # skipped keeps the move - only fx_drawn holds (premiere.pic_longform mirrors it)
            s_ = next((x for x in shots if str(x["id"]) == fsid), None)
            r_ = reg.get(fsid, {})
            if (not d_ or d_["video"] or not s_ or not SM.is_still(s_.get("movement")) or d_["js"][1] - d_["js"][0] != 1
                    or GK.hud_whole(r_) or s_.get("hud") or GK.pack_moment(r_)):
                continue
            tm_, ce_ = float(s_["start"]), d_["cs"] + d_["dur"]      # (a treatment is drawn only after a hard cut: the still from its cut)
            js[d_["js"][0]] = SM.move_js(f"#{d_['tid']}", SM.resolve({"move": "still_hold"}, tm_, ce_ - tm_))
            print(f"[camera] shot {fsid}: hold under its photo treatment ({ftyp})")
    els.extend(burn_els)                              # above the footage, below overlays/text
    if n_tags:
        print(f"[hf_build] game tags on {sum(n_tags.values())} shots: " + ", ".join(f"{g} x{n}" for g, n in n_tags.items()))
    if mctx and own:                                  # the templates' copies of a shot clip: at that clip's own speed + length
        vjobs.extend(_shot_copies(els + mctx.els, own, hf))
    print(f"[hf_build] normalising {len(vjobs)} clips (closed GOP, 1080p30)...")
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(lambda a: norm_video(*a), vjobs))

    # ------------------------------------------------------------------------ overlays on footage
    if plan.get("icons", True):
        print(f"[hf_build] {auto_icons(shots, wd['words'], reg, plan.get('icon_gap', 12.0))} stickers placed")
    ov_i = 0
    fdp, fd_fail, fd_on = None, None, False            # (image engine 2a) design on the footage (studio/footdesign.py): the planner's
    try:                                               # name / number / tag / list overlays its picks take are drawn on their clips in
        from studio import flags as _FL                # the member's own style, the ones it leaves out are skipped below (the overlays
        fd_on = _FL.footdesign()                       # keep their numbers); off: nothing - an earlier build's hf/footdesign.json is
        if fd_on and isinstance(plan.get("footdesign"), dict):   # rewritten "switch": "off" (below)
            from studio import footdesign as _FD
            fdp = _FD.page(root, hf, plan, reg, shots, wd["words"], words, drawn, els, js, mctx, sfx_marks,
                           repick=not SM.is_part(root), log=print)
    except Exception as e:                             # noqa: BLE001 - never a failed build: the overlays as planned
        print(f"[hf_build] WARNING design on the footage not drawn ({e.__class__.__name__}: {str(e)[:160]}) - the overlays as planned")
        fdp, fd_fail = None, f"{e.__class__.__name__}: {str(e)[:160]}"

    def ov_on(o, s):                                   # when an overlay of shot s lands: just before its word in the shot (else its
        t = (words.find(o["at_word"], s["start"], float(s.get("_own_end", s["end"]))) if o.get("at_word")   # "at"), never in its
             else None)                                # first 0.2 s; a holder's: inside its OWN shot (no text cards, 2026-11-23)
        return max((t if t is not None else s["start"] + o.get("at", 0.8) + 0.12) - 0.12, s["start"] + 0.2)
    for s in shots:
        se = float(s.get("_own_end", s["end"]))         # (2026-11-23: a holder's overlays end on its own cut)
        for ov in s.get("overlays", []):
            ov_i += 1
            if fdp is not None and fdp.skip(s, ov):    # (image engine 2a) drawn again on its footage, or left out (footdesign.json "off")
                continue
            if "_hold_by" in s and ov.get("type") in NAMING_OVS:   # (Muse autopilot, 2026-12-16, V0004 review: "OFFICER JIMMY
                print(f"[build] shot {s['id']}: its {ov.get('type')} label left out - the shot holds shot "   # ROBERTS" on a hat,
                      f"{s['_hold_by']}'s picture, not what the label names")      # "NO ONE STOOD THERE" on a child's face)
                continue
            t0 = ov_on(ov, s)                             # land just before the spoken word
            d = ov.get("dur", 3.2) if ov.get("span") else min(ov.get("dur", 3.2), se - t0 - 0.05)   # span: may run across cuts
            if d < 0.8:
                continue
            oid = f"ov{ov_i}"
            typ = ov["type"]
            if mctx:
                mt = OV_MT.get(typ, typ)
                lead = OV_LEAD.get(mt, 0.15)
                ts = max(t0 - lead, s["start"]); dd = d + lead + 0.4 if ov.get("span") else min(d + lead + 0.4, se - ts)
                if mt == "lower":
                    M.lower_third(mctx, ts, dd, ov.get("kicker", ""), ov["text"]); sfx_marks.append((t0, "whoosh"))
                elif mt == "plate":
                    unit = ov.get("unit", "")
                    M.price_plate(mctx, ts, dd, None, ov["value"], ov.get("label", ""), prefix="$" if "$" in unit else "",
                                  suffix=unit.replace("$", "").strip())
                    money = MONEY_RE.search(f'{unit} {ov.get("label","")}')
                    sfx_marks.append((t0 + 0.1, "money" if money else "impact")); sfx_marks.append((t0 + 0.1, "riser"))
                elif mt == "bigstat":
                    M.big_stat_roll(mctx, ts, dd, None, ov["value"], ov.get("word", ov.get("label", "")).upper()); sfx_marks.append((t0, "impact"))
                elif mt == "pill":
                    M.pill(mctx, ts, dd, ov["text"]); sfx_marks.append((t0, "pop"))
                elif mt == "list":
                    times = [words.find(it["at_word"], ts, se) or None for it in ov["items"]] if all(it.get("at_word") for it in ov["items"]) else None
                    if times and None in times:
                        times = None
                    if times and max(times) > ts + dd - TS.SEEN:   # 2026-11-23 (bug mwq3d8sq: a FOUR JOBS box stayed empty - its items
                        #   were said after its dur and came after it was gone): it stays on until its last item has been seen, inside its
                        #   shot (a "span" one past it), gone before the next overlay of its shot comes in; one that still cannot show: named
                        nx = [ov_on(o, s) - OV_LEAD.get(OV_MT.get(o.get("type"), o.get("type")), 0.15) for o in s.get("overlays", [])
                              if o is not ov and isinstance(o, dict) and o.get("type") != "icon" and ov_on(o, s) > t0]
                        dd = max(dd, min([max(times) + TS.SEEN] + nx + ([] if ov.get("span") else [se])) - ts)   # (its OWN cut)
                        gone = [f"{it['text']} ({x:.2f} s)" for it, x in zip(ov["items"], times) if x > ts + dd - TS.GONE]
                        if gone:
                            print(f"[build]   WARNING shot {s['id']}: its list overlay {ov.get('kicker', '')!r} - {', '.join(gone)} "
                                  f"come{'s' * (len(gone) == 1)} after it leaves the screen at {ts + dd:.2f} s ("
                                  + ("the next overlay of its shot comes in then" if nx and ts + dd >= min(nx) - 0.01 else "its shot ends there")
                                  + "): never seen")
                    M.list_panel(mctx, ts, dd, ov.get("kicker", ""), [it["text"] for it in ov["items"]], times); sfx_marks.append((t0, "whoosh"))
                elif mt == "highlight":
                    M.highlight_box(mctx, ts, dd, None, ov["text"], y=ov.get("y", 430)); sfx_marks.append((t0, "pop"))
                elif mt == "typewriter":
                    M.typewriter_highlight(mctx, ts, dd, None, ov["text"], x=ov.get("x", 640), y=ov.get("y", 470), width=ov.get("width", 1100))
                    sfx_marks.append((t0, "type"))
                elif mt == "point":
                    M.point_label(mctx, max(t0 - 0.1, s["start"]), min(d + 0.5, se - s["start"]), ov.get("num", ""), ov["text"]); sfx_marks.append((t0, "pop"))
                elif mt == "word":
                    M.word_tag(mctx, t0, d, ov["text"], x=ov.get("x", 960), y=ov.get("y", 820), color=ov.get("color", M._cn.SUN)); sfx_marks.append((t0, "pop"))
                elif mt == "price":
                    M.price_pop(mctx, t0, d, ov["text"], x=ov.get("x", 1400), y=ov.get("y", 520)); sfx_marks.append((t0 + 0.1, "money"))
                elif mt == "fact":
                    M.fact_box(mctx, t0, d, ov["text"]); sfx_marks.append((t0, "type"))
                elif mt == "flag":
                    try:
                        M.flag_badge(mctx, t0, d, ov["country"]); sfx_marks.append((t0, "pop"))
                    except Exception as e:
                        print("[hf_build] flag skipped:", e)
                elif mt == "money":
                    M.money_rain(mctx, t0, d); sfx_marks.append((t0, "money"))
                elif mt == "count":
                    M.count_roll(mctx, t0, d, ov["value"], ov.get("unit", "")); sfx_marks.append((t0 + 0.1, "impact"))
                elif mt == "subject":
                    M.subject_tag(mctx, max(t0 - 0.25, s["start"]), min(d + 0.25, se - s["start"]), ov["text"]); sfx_marks.append((t0, "pop"))
                elif mt == "say":
                    ws_ = ov["text"].split(); tms = []; cur = t0 - 0.05
                    for w_ in ws_:
                        f_ = words.find(w_.strip(".,!?").lower(), cur, se) if hasattr(words, "find") else None
                        tms.append(f_ if f_ is not None else None); cur = (f_ or cur) + 0.05
                    M.karaoke(mctx, max(t0 - 0.3, s["start"]), d + 0.6, ov["text"], None if None in tms else tms)
                elif mt == "spaced":
                    M.spaced_title(mctx, ts, dd, None, ov["text"], y=ov.get("y", 260))
                continue
            if typ == "lower_third":
                els.append(f'<div id="{oid}" class="clip ovl" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="{10+ov_i%6}">'
                           f'<div id="{oid}w" class="lt"><div class="bar"></div><div class="tx"><div class="k">{esc(ov.get("kicker",""))}</div>'
                           f'<div class="t">{esc(ov["text"])}</div></div></div></div>')
                js.append(f'tl.from("#{oid} .bar",{{scaleY:0,duration:0.3,ease:"power3.out"}},{t0:.3f});'
                          f'tl.from("#{oid} .k",{{x:-40,opacity:0,duration:0.35,ease:"power3.out"}},{t0+0.08:.3f});'
                          f'tl.from("#{oid} .t",{{x:-60,opacity:0,duration:0.4,ease:"power3.out"}},{t0+0.16:.3f});'
                          f'tl.to("#{oid}w",{{opacity:0,x:-30,duration:0.3,ease:"power2.in"}},{t0+d-0.36:.3f});tl.set("#{oid}w",{{opacity:0}},{t0+d-0.05:.3f});')
                sfx_marks.append((t0, "whoosh"))
            elif typ == "stat":
                tgt = ov["value"]
                dec = len(str(tgt).split(".")[1].rstrip("0")) if "." in str(tgt) else 0     # 0.85 must not show as "1"
                els.append(f'<div id="{oid}" class="clip ovl" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="{10+ov_i%6}">'
                           f'<div id="{oid}w" class="stat"><div class="n"><span class="v">0</span><span class="u">{esc(ov.get("unit",""))}</span></div>'
                           f'<div class="l">{esc(ov["label"])}</div><div class="r"></div></div></div>')
                js.append(f'tl.from("#{oid}w",{{y:-40,opacity:0,duration:0.35,ease:"back.out(1.6)"}},{t0:.3f});'
                          f'tl.from("#{oid} .r",{{scaleX:0,duration:0.45,ease:"power3.out"}},{t0+0.1:.3f});'
                          f'(function(){{const o={{v:0}};tl.to(o,{{v:{tgt},duration:0.9,ease:"power2.out",'
                          f'onUpdate:function(){{document.querySelector("#{oid} .v").textContent=o.v.toFixed({dec});}}}},{t0+0.1:.3f});}})();'
                          f'tl.to("#{oid}w",{{opacity:0,y:-20,duration:0.3,ease:"power2.in"}},{t0+d-0.36:.3f});tl.set("#{oid}w",{{opacity:0}},{t0+d-0.05:.3f});')
                sfx_marks.append((t0 + 0.1, "money" if MONEY_RE.search(f'{ov.get("unit","")} {ov.get("label","")}') else "impact"))
                sfx_marks.append((t0 + 0.1, "riser"))                # builds up and ends on the number
                rf = next(rains)
                if rf and MONEY_RE.search(f'{ov.get("unit","")} {ov.get("label","")}') and t0 - last_rain > 60 and plan.get("money_rain", True):
                    last_rain = t0; rid = f"rain{ov_i}"
                    shutil.copy(os.path.join(FX_DIR, rf), os.path.join(hf, "media", f"{rid}.mp4"))
                    els.insert(len(els) - 1, f'<video id="{rid}" class="clip burn" data-start="{t0:.3f}" data-duration="2.8" data-track-index="5" '
                               f'data-media-start="1" data-volume="0" muted playsinline src="media/{rid}.mp4"></video>')
                    js.append(f'tl.fromTo("#{rid}",{{opacity:0}},{{opacity:0.9,duration:0.3}},{t0:.3f});tl.to("#{rid}",{{opacity:0,duration:0.5}},{t0+2.25:.3f});')
            elif typ == "list":
                items = ov["items"]
                rows = "".join(f'<div class="li"><i></i>{esc(it["text"])}</div>' for it in items)
                els.append(f'<div id="{oid}" class="clip ovl" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="{10+ov_i%6}">'
                           f'<div id="{oid}w" class="lst"><div class="lk">{esc(ov.get("kicker",""))}</div>{rows}</div></div>')
                js.append(f'tl.from("#{oid}w",{{x:-70,opacity:0,duration:0.35,ease:"power3.out"}},{t0:.3f});')
                n_it = len(items)
                for q, it in enumerate(items):
                    ti = it.get("at")
                    ti = (s["start"] + ti) if ti is not None else t0 + 0.3 + q * (d - 1.0) / max(n_it, 1)
                    ti = min(max(ti, t0 + 0.2), t0 + d - 0.5)
                    js.append(f'tl.from("#{oid} .li:nth-child({q+2})",{{x:-60,opacity:0,duration:0.34,ease:"power3.out"}},{ti:.3f});')
                js.append(f'tl.to("#{oid}w",{{opacity:0,x:-30,duration:0.3,ease:"power2.in"}},{t0+d-0.36:.3f});tl.set("#{oid}w",{{opacity:0}},{t0+d-0.05:.3f});')
                sfx_marks.append((t0, "whoosh"))
            elif typ == "icon":
                src = os.path.join(ICON_DIR, ov["file"])
                if not os.path.exists(src):
                    continue
                shutil.copy(src, os.path.join(hf, "media", f"ic_{ov['file']}"))
                side = "left" if ov_i % 3 == 2 else "right"
                els.append(f'<div id="{oid}" class="clip ovl" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="{10+ov_i%6}">'
                           f'<img id="{oid}w" class="icon {side}" src="media/ic_{esc(ov["file"])}" /></div>')
                rot = -8 if side == "right" else 8
                js.append(f'tl.fromTo("#{oid}w",{{scale:0,rotation:{rot*3}}},{{scale:1,rotation:{rot},duration:0.45,ease:"back.out(2.4)"}},{t0:.3f});'
                          f'tl.to("#{oid}w",{{y:-14,rotation:{-rot/2},duration:{max(d-0.8,0.4):.3f},ease:"sine.inOut"}},{t0+0.45:.3f});'
                          f'tl.to("#{oid}w",{{scale:0,opacity:0,duration:0.25,ease:"back.in(2)"}},{t0+d-0.3:.3f});tl.set("#{oid}w",{{opacity:0}},{t0+d-0.04:.3f});')
                sfx_marks.append((t0, "money" if any(k in ov["file"] for k in ("money", "cash", "coin")) else "pop"))
            elif typ == "tag":
                els.append(f'<div id="{oid}" class="clip ovl" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="{10+ov_i%6}">'
                           f'<div id="{oid}w" class="tag" style="left:{ov.get("x",160)}px;top:{ov.get("y",150)}px"><i></i>{esc(ov["text"])}</div></div>')
                js.append(f'tl.from("#{oid}w",{{scale:0.4,opacity:0,duration:0.38,ease:"back.out(2.2)"}},{t0:.3f});'
                          f'tl.to("#{oid}w",{{opacity:0,scale:0.9,duration:0.25,ease:"power2.in"}},{t0+d-0.32:.3f});tl.set("#{oid}w",{{opacity:0}},{t0+d-0.05:.3f});')
                sfx_marks.append((t0, "pop"))

    # -------------------------------------------------------------------------------- captions
    cap = caption_look(plan, da)                       # a style's quiet subtitles: their own case, no pop, not white (plan keys)
    seen = {k_ for k_, v_ in drawn.items() if v_.get("owner") is not None}   # (the picture elements - never the backdrop loop)

    def _no_caps(s):                                   # 2026-11-23: only a card (its span: the shots it holds too) and a shot with no
        if s["id"] in carded:                          # footage held by a card or by nothing (the backdrop, nothing drawn) - a shot
            return True                                # held by a picture keeps its captions while the narrator speaks
        if "_hold_by" in s and s["_hold_by"] in seen:
            return False
        return s["kind"] == "card" or not reg.get(str(s["id"]), {}).get("file")
    keep_caps = SK.captions_on_cards(plan)            # (2026-11-25, bug mwu5odu3: the style's subtitles stay over a shot its drawn
    over = [s for s in shots if keep_caps and s["id"] in tdrawn and _no_caps(s) and not s.get("card")]   # template IS the picture
    over_ids = {s["id"] for s in over}                 #  of - above the graphics; a shot whose plan gives its own text card keeps
    over_at = [(s["start"], s["end"]) for s in over]   #  none: it shows its own words)
    if fx_drawn:                                       # (2026-12-03) the subtitles over a drawn photo treatment: lifted above it
        over_at += [(s["start"], s["end"]) for s in shots if str(s["id"]) in fx_drawn]
    hide = [(s["start"], s["end"]) for s in shots if _no_caps(s) and s["id"] not in over_ids]
    if over:
        print(f"[build] the style keeps its subtitles over its graphic shots (captions_on_cards): {len(over)} shots, above the "
              f"graphics")
    caps_off = _caps_off(mctx)                         # (2026-11-23) a template that IS the words while it is big (the GTA UI reply's
    hide += caps_off                                   # comment) asks for no captions then - ctx.caps_off, as a Short's hide_caps
    ws = wd["words"] if plan.get("captions", True) else []; cap_i = 0
    cw = caption_words(plan) if ws or (plan.get("captions", True) and wd.get("caption_lines")) else None   # (2026-12-01, bug
    #                                                    mx4dhlyn) the style's subtitle line: None = the usual 4 words
    groups = _part_lines(wd, cw) or caption_groups(ws, cw)   # (the lines: caption_groups - a render part gets the whole video's,
    #                                                    cut once in studio/slice.py; the exports' captions.srt cut the same ones)
    for grp, g0, g1, lift, enters in caption_spans(groups, hide, over_at, total if cw is not None else None, cw):
        cap_i += 1; cid = f"cp{cap_i}"
        spans = "".join(f'<span class="w">{esc(x["w"].upper() if cap["upper"] else x["w"])}</span>' for x in grp)
        if not lift and fx_drawn:                      # (a line already on screen when a drawn photo treatment cuts in: lifted too)
            lift = any(str(s["id"]) in fx_drawn and s["start"] < g1 and g0 < s["end"] for s in shots)
        zc = ' style="z-index:100"' if lift else ""   # (bug mwu5odu3: over a graphic shot only - above its stage; every other
        if cap.get("mini"):                            # (2026-12-08) the minimal subtitles (CAP_MINI): the line in its box, on
            els.append(f'<div id="{cid}" class="clip cap capmin" data-start="{g0:.3f}" data-duration="{g1-g0:.3f}" '
                       f'data-track-index="7"{zc}><span class="cbx">{spans}</span></div>')   # and off with the voice - no
            continue                                   # entrance, no pop, no colour change (the reference video's own)
        els.append(f'<div id="{cid}" class="clip cap" data-start="{g0:.3f}" data-duration="{g1-g0:.3f}" data-track-index="7"{zc}>'
                   f'{spans}</div>')                  #  subtitle as before)
        if enters:                                     # (a part's line said partly in the part before is on screen already)
            js.append(f'tl.from("#{cid}",{{y:24,opacity:0,duration:0.14,ease:"power2.out"}},{g0:.3f});')
        for q, x in enumerate(grp):
            e = grp[q + 1]["s"] if q + 1 < len(grp) else g1
            at, rest = x["s"], max(e - 0.05, x["s"] + 0.12)
            if cw is not None:                         # (a part's line: only the words said on this page pop)
                if rest <= 0.0 or at >= total:
                    continue
                at = max(at, 0.0)
            js.append(f'tl.to("#{cid} .w:nth-child({q+1})",{{color:"{da["accent"]}",scale:{cap["pop"]},duration:0.1,ease:"back.out(3)"}},{at:.3f});'
                      f'tl.to("#{cid} .w:nth-child({q+1})",{{color:"{cap["rest"]}",scale:1,duration:0.1}},{rest:.3f});')

    # ------------------------------------------------------------------------------------ audio
    aud = [f'<audio id="vo" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="20" '
           f'src="audio/{voice_name}" data-volume="1"></audio>']
    fams = {}
    if os.path.isdir(SFX_DIR):
        for f in sorted(os.listdir(SFX_DIR)):
            fams.setdefault(f.split("-")[0], []).append(f)
    cyc = {k: itertools.cycle(v) for k, v in fams.items()}
    chosen = []                                        # (time, family); a money sound beats a nearby whoosh/impact
    layered, last_riser = [], -1e9                     # type / riser sit under the others, not deduplicated against them
    for t, fam in ([] if os.environ.get("RONA_NO_AUTO_SFX") else sorted(sfx_marks)):   # sound-design agent mode
        if fam.startswith("file:"):
            layered.append((t, fam)); continue
        if fam in ("type", "riser"):
            if fam not in cyc:
                continue
            if fam == "riser":
                f = next(cyc["riser"]); t = t - wav_len(os.path.join(SFX_DIR, f))
                if t < 1.0 or t - last_riser < 75:     # rare: at most one build-up every 75 s
                    continue
                last_riser = t
            layered.append((t, fam))
            continue
        fam = fam if fam in cyc else ("whoosh" if "whoosh" in cyc else None)
        if not fam:
            continue
        if chosen and t - chosen[-1][0] < 1.2:
            if fam == "money":
                chosen[-1] = (t, fam)
            continue
        chosen.append((t, fam))
    chosen = sorted(chosen + layered)
    for n, (t, fam) in enumerate(chosen, 1):
        if fam.startswith("file:"):
            f = fam[5:]; src_dir = FX_DIR
        else:
            f = next(cyc[fam]); src_dir = SFX_DIR
        shutil.copy(os.path.join(src_dir, f), os.path.join(hf, "audio", f))
        aud.append(f'<audio id="fx{n}" class="clip" data-start="{max(t,0):.3f}" data-duration="{wav_len(os.path.join(src_dir, f)):.2f}" data-track-index="{ 27 if fam.startswith("file:") else {"riser": 25, "type": 26}.get(fam, 21 + n % 4)}" '
                   f'src="audio/{f}" data-volume="{SFX_VOL.get(f.split("-")[0], 0.30)}"></audio>')
    n = len(chosen)

    if mctx:
        if plan.get("watermark"):                     # channel pill / logo in the corner for the whole part
            wm = plan["watermark"]
            M.watermark(mctx, total, wm if isinstance(wm, str) else wm.get("text", ""),
                        img=_resolve(wm["img"], root) if isinstance(wm, dict) and wm.get("img") else None)
        if plan.get("word_captions"):                # one-word captions over the whole part (Game Hype style) - none where a template
            M.gh_word(mctx, 0, total, [w for w in wd["words"]   # asked for no captions (ctx.caps_off: the reply's big comment)
                                       if not any(a <= float(w["s"]) < b for a, b in caps_off)])
        els.extend(mctx.els); js.extend(mctx.js)
    left = _picture_stills(els, 0, hf, None, own, 0.0, 0.0, stills)   # 2026-11-18 (bug mwlagw5z): and every other picture of the page
    if left:                                                          # (the watermark's): never a clip in a picture element
        print(f"[hf_build] a clip drawn as a picture (an <img> / a CSS url()): a still frame of it instead - {'; '.join(left)}")
    _guard_media_starts(els, hf)                      # (a clip that starts past its own file's end would stop the whole part)
    if dr_made:                                       # (2026-12-07, the grey drain) the grey copies' final text and their files,
        _drain_end(DRN, dr_made, els, js, hf, dr_drawn, dr_skipped)   # made last (the camera as it stands now)
    css = CSS.replace("__ACC__", da["accent"]).replace("__BG__", da["background"]).replace("__TX__", da["text"]) \
             .replace("__FD__", FONT_DISPLAY).replace("__FT__", FONT_TEXT).replace("__CAPC__", cap["css"])
    if caption_wraps(cw):                             # (2026-12-01) lines longer than 4 words wrap inside the frame - none: as before
        css += CAP_WRAP
    if cap.get("mini") and cap_i:                     # (2026-12-08) the minimal subtitles' look, before the THEME's css (a
        css += CAP_MINI                               # style's own .cap{...} still wins); no line drawn: nothing added
    if cap_i:                                         # (Muse autopilot, 2026-12-16) a subtitle line is drawn: the bottom-left
        css += CAP_LIFT                               # straps (name / place / kicker) sit above it, never on it
    css += _drain_css(DRN, dr_drawn)                  # (2026-12-07, the grey drain) the grey copies' one rule - none drawn: ""
    lib_ids = _lib_ids(mctx)                          # (RI3 R2f-2) the page libraries its templates asked for - none: as before
    page = f"""<!doctype html>
<html lang="{lang}"{' data-camera="v1"' if cam_page else ''}{' data-subs="minimal"' if cap.get('mini') and cap_i else ''}{(' data-calm="' + ' '.join(str(i) for i in calm_ids) + '"') if calm_ids else ''}><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{css}{_motion_css(mctx)}{_lib_css(lib_ids)}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(els)}
<div id="vig" class="clip vig" data-start="0" data-duration="{total:.3f}" data-track-index="6"></div>
{chr(10).join(aud)}
</div>
{_lib_script(lib_ids)}{CAP_FIT if cw is not None and cap_i else ""}<script>
window.__timelines = window.__timelines || {{}};
{SM.EASES_JS}
const tl = gsap.timeline({{ paused: true }});
{VL.page_numbers(chr(10).join(js), lang)}
window.__timelines["main"] = tl;
</script>
</body></html>"""
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    fx_note = os.path.join(hf, "photofx.json")         # (2026-12-03) the photo treatments this page really drew / skipped (why): the
    fx_say = plan["photofx"].get("say") if PFX is not None and isinstance(plan.get("photofx"), dict) else None   # (v4) whose say the
    fx_say = fx_say if isinstance(fx_say, list) and fx_say else None   # treatments followed: a note even when none is drawn
    if fx_drawn or fx_skipped or fx_say or os.path.exists(fx_note):   # exports read "drawn" - an earlier build's note is never left stale
        try:
            with open(fx_note, "w", encoding="utf-8") as fh:
                json.dump({"v": 1, "drawn": fx_drawn, "skipped": fx_skipped, **({"say": fx_say} if fx_say else {})}, fh, indent=1,
                          ensure_ascii=False)
        except Exception as e:                         # noqa: BLE001 - a note, never a failed build
            print(f"[hf_build] photofx.json not written ({type(e).__name__})")
    _drain_note(hf, dr_drawn, dr_skipped)             # (2026-12-07, the grey drain) the grey copies drawn / skipped (why)
    if fdp is not None or fd_fail or os.path.exists(os.path.join(hf, "footdesign.json")):   # (image engine 2a) what this page drew on
        try:                                           # its footage and turned off (the exports read "off") - an earlier build's note is
            from studio import footdesign as _FDN      # never left stale (the switch off: rewritten "switch": "off", nothing in it)
            _FDN.write_note(hf, fdp, fd_fail, fd_on)
        except Exception as e:                         # noqa: BLE001 - a note, never a failed build
            print(f"[hf_build] footdesign.json not written ({type(e).__name__})")
    if drawn_sc or os.path.exists(os.path.join(re.sub(r"_p\d+$", "", os.path.normpath(root)), "scenes_drawn.json")):
        try:                                           # (RI phase 3 M1a) what this page really drew -> the main project's note
            from studio import scenes as _SCN
            _SCN.drawn_write(root, [s["id"] for s in shots], drawn_sc, plan.get("plan_nonce"))
        except Exception as e:                         # noqa: BLE001 - a note, never a failed build
            print(f"[hf_build] scenes_drawn.json not written ({type(e).__name__})")
    print(f"[hf_build] {len(shots)} shots, {cap_i} caption groups, {ov_i} overlays, {n} sfx -> {hf}/index.html")


# ------------------------------------------------------------------------------------- cards
# 2026-11-23 (the owner: "these text cards, i have no clues why they are still an issue on V5. many users complain abt it"; channel-test
# item 7): a footage shot with no footage is never a card of words - not its search, not its must_show (written for the footage search:
# the owner's 21-minute yacht video showed "Wikipedia page for recreational trawler design", "steel hull plating" and "FLOPPER
# STOPPERS" full screen) and not the narrator's line. Nothing in this file writes such words any more (no_footage_words, line_words,
# card_words, ms_search and planned_captions are gone): the picture next to it is held, a card next to it runs on, else the style's
# backdrop loop plays there, with no words (_no_empty_cards). Only a "card" of its own - a plan's viewer copy - is drawn as a card.
#
# 2026-11-22 (two members' GTA 6 Farm videos - the Skool post "bug in reaper"): a full-frame dark warm glow, faint rings and ONE short
# accent bar in the centre, no text at all - card_html's statement card with an EMPTY text. The shot had no footage, no caption of the
# planner's (its must_show is a search) and no word said over it (a pause, a cut placed between two sentences, a words.json gap), so
# its card words came back "" - and since the card is made from the no-footage state at every build, deleting it from plan.json did
# not stick. A card with nothing to read is never drawn now (_no_empty_cards).
_FETCH_WHAT = "footage fetch (studio.fetch)"           # (studio.fetch's project-lock holder name - studio.review FETCH_WHAT)


# Muse autopilot, second account's V0001 (2026-12-12): words-only cards held a whole long line - "ROBBED TWICE THEN FORGOTTEN" and
# "NO CURSE INSCRIPTION" 8 s each, the opening typed date 5 s - about 25 s of a 129 s video with nothing to look at. A plain
# statement / stat card or a typed-date template card now stays CARD_KEEP s (a date DATE_KEEP s: its letters have typed by then);
# the rest of its line becomes a footage shot with no footage, so _no_empty_cards holds the picture next to it (the shot after's
# picture comes in early, or the shot before's runs on; between two cards the card simply runs on as before). A list card builds
# item by item over its line and keeps its whole line. In memory only, like _no_empty_cards: plan.json is never changed.
# plan "card_max": the longest such a card may be before it is cut (0 = never cut).
CARD_KEEP, DATE_KEEP, CARD_MAX = 3.5, 3.0, 4.7
CUT_ID = 100000                                        # (the in-memory shot after a cut card: its id = CUT_ID + the card's id)


def _cap_word_cards(shots, plan, reg=None, words=None):
    """cut the words-only cards longer than plan "card_max" (CARD_MAX) s down to CARD_KEEP / DATE_KEEP s, the rest of each line
    a footage shot with no footage (above). A typed date drawn over a footage shot of its own: the rest of the line shows that
    shot's own picture (reg gets the same entry under the new id - in memory). -> the ids cut"""
    try:
        cmax = float(plan.get("card_max", CARD_MAX))
    except (TypeError, ValueError):
        cmax = CARD_MAX
    if cmax <= 0:
        return []
    cut, k = [], 0
    while k < len(shots):
        s = shots[k]
        k += 1
        if not isinstance(s.get("id"), int) or s["id"] >= CUT_ID:
            continue
        t = s.get("template")
        typ = str(t.get("type") or "") if isinstance(t, dict) else ""
        own = (reg or {}).get(str(s["id"])) if isinstance(reg, dict) else None
        own = own if isinstance(own, dict) and own.get("file") else None
        if s.get("kind") != "card" and not (own and typ.endswith("_date")):
            continue
        c = s.get("card") if isinstance(s.get("card"), dict) else {}
        if typ:
            if not typ.endswith("_date"):              # (a template card that is a picture: a page, a map, a document camera)
                continue
            keep = DATE_KEEP
            if own and s.get("kind") != "card" and words:   # (over footage it lands on the date it shows: its time counts from there)
                try:
                    w_ = TS.word_at(s, words, lands=plan.get("lands"))
                except Exception:                     # noqa: BLE001 - never stops a build: from the shot's start
                    w_ = None
                if w_:
                    keep = max(DATE_KEEP, float(w_[0]) - float(s["start"]) + DATE_KEEP)
        else:
            if str(c.get("type") or "statement") not in ("statement", "stat") or card_empty(c):
                continue
            keep = CARD_KEEP
        a, b = float(s["start"]), float(s["end"])
        if b - a <= max(cmax, keep + 1.2):
            continue
        rest = {"id": CUT_ID + s["id"], "start": round(a + keep, 3), "end": b, "kind": "video", "_cut_of": s["id"]}
        if own and s.get("kind") != "card":            # (its own picture carries on, framed as it was)
            rest["kind"] = s.get("kind") or ("image" if own.get("kind") == "image" else "video")
            rest.update({key: s[key] for key in _CARRY if key in s})
            reg[str(rest["id"])] = dict(own)
        s["end"] = rest["start"]
        shots.insert(k, rest)
        k += 1
        cut.append(s["id"])
        print(f"[build] shot {s['id']}: a card of words on a {b - a:.1f} s line - on screen {keep:.1f} s, then "
              + ("its own picture" if str(rest["id"]) in (reg or {}) else "the picture next to it"))
    return cut


def card_empty(c):
    """a card with nothing on it to read: no kicker, and a statement with no text / a list with no item / a stat with no value, unit
    or label (its card_html: the bare glow, rings and accent bar)"""
    c = c if isinstance(c, dict) else {}
    if str(c.get("kicker") or "").strip():
        return False
    typ = c.get("type", "statement")
    if typ == "list":
        return not any(str((it.get("text") if isinstance(it, dict) else it) or "").strip() for it in (c.get("items") or []))
    if typ == "stat":
        return c.get("value") in (None, "") and not str(c.get("unit") or "").strip() and not str(c.get("label") or "").strip()
    return not str(c.get("text") or "").strip()


def _gta_gap(root, ids, say=print):
    """these no-footage shots of a GTA 6 video -> the gap tier's moment of each line (studio.gta6 place only=ids gaps=True - the tier
    the fetch runs on every GTA line it finds nothing for: the official moment of the line, else the closest one, else a calm one,
    official or the member's own gameplay - tools/gta6_textcard_selftest.py) -> {shot id (str): its new sources.json entry}. It works
    on the video's own project (a render part: its main project's plan, words, sources.json and media/ - the part plays the new file
    through its media junction and its own sources.json gets the same entries). {} = any other video, no pack / gameplay on this PC,
    a projects folder that is not studio.gta6's, or a place that cannot run now (another step holds the video - beside a running
    footage fetch it may: place's writes are merges, one place of a video at a time). Never stops a build"""
    if not ids:
        return {}
    main_root = SM._main_root(root) if SM.is_part(root) else root
    main = os.path.basename(os.path.normpath(main_root))
    try:
        from studio import gta6 as G6
        pd = os.path.join(G6.ROOT, "projects", main)
        if not (os.path.isdir(pd) and os.path.samefile(pd, main_root)) or not G6.wants(main):
            return {}
        got = G6.place(main, only=[str(i) for i in ids], gaps=True, say=say, allow=(_FETCH_WHAT,))
    except (Exception, SystemExit) as e:                # noqa: BLE001 - never stops a build: those shots hold a neighbour's clip
        print(f"[build] GTA 6: the official-moment tier could not run for shot(s) {', '.join(map(str, ids))} ({str(e)[:160]}) - "
              f"each holds the clip of the shot before it")
        return {}
    from studio import srcjson as SJ
    now = SJ.read(os.path.join(main_root, "sources.json"))
    out = {str(k): now[str(k)] for k in (got or {}) if isinstance(now.get(str(k)), dict) and now[str(k)].get("file")}
    if out and os.path.normcase(os.path.abspath(main_root)) != os.path.normcase(os.path.abspath(root)):
        SJ.merge(os.path.join(root, "sources.json"), out)
    return out


_CARRY = ("movement", "hud", "layout", "focus", "zoom", "backdrop")   # a shot's own keys that frame its picture: the carrier takes them
SUBJECT_PICS = ("img", "src", "a", "b", "under", "into")   # a template's picture that is its subject (a photo card's photo, a diagram's
#                                                            drawing, a film card's clip): never another shot's picture (build())


def _subject_pic(fn, tpl):
    """the picture a template cannot go without that is its SUBJECT - a required img / src (a / b / under / into on a template the
    tool ships: Parallax Archive's scenes; never one of its text params) the plan does not give: a photo card's photo, a diagram's
    drawing, a film card's clip - or "picture" for one that follows its shot's own picture (fn.shot_cam). None: it has none (it
    draws over whatever is under it: a value plate, a count, a tag), no template. 2026-11-23: on a shot with no footage of its own
    such a template is skipped - another shot's picture never appears under its caption (build())"""
    if fn is None or not isinstance(tpl, dict):
        return None
    import inspect
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return None
    text, ship = set(getattr(fn, "text_params", ()) or ()), GK.shipped(fn)
    for k_ in SUBJECT_PICS:
        p_ = ps.get(k_)
        if (p_ is not None and p_.default is p_.empty and tpl.get(k_) in (None, "") and k_ not in text
                and (k_ in ("img", "src") or ship)):
            return k_
    return "picture" if getattr(fn, "shot_cam", False) else None


def _no_empty_cards(slug, root, shots, reg, nf_card=None, words=None, say=print, lead=None):
    """no card with nothing to read is ever drawn (2026-11-22, above), and a footage shot with no footage is never drawn as a card of
    words at all (2026-11-23, above). The shots it holds: a shot of the footage kinds with no footage and no "card" of its own - with
    a template or not (its template comes over what it holds: build()) -, and a card with nothing to read (a plan card left empty by
    hand, a shot's own empty "card"). In a GTA 6 video they first get the gap tier's moment of their line (_gta_gap); the rest, run
    by run:
    1. a picture next to the run (a clip, a photo, a page - never a card): the shot before runs on over it; the shot after's picture
       comes in on a shot of the run (that shot's element plays it from there to the shot after's end). A run longer than the shot
       before's own length is shared when both draw a picture - from its middle on, the shot after's; after a card, or at the page's
       first shot, the shot after's picture comes in on the run's first shot. A clip never plays longer than norm_video can stretch
       it (SLOW_MAX x its length - 0.4 s, its lead-in counted: never a frozen last frame): the other picture takes the rest
    2. what no picture covers: the card before it runs on (a plan card, a template card or backdrop, a shot's own card); at the
       page's first shot a plan card with words after it takes the stage (fb24989); else the style's backdrop loop plays there, no
       words ("_backdrop" on the stretch's first shot: build() draws a web card's loop)
    The build log names each: "[build] WARNING shot N: no footage - held shot M (never its search or a line as a card)", "... no
    footage and no words - held shot M" for an empty card, "... nothing to hold: the style's backdrop loop there". shots / reg change
    in memory only - never written, so the next build decides again (the gap tier's moment is in sources.json): a held shot gets
    "_hold_by" (the id of the shot whose element draws it), a shot that plays another shot's picture "_took" (that shot's id), a
    shot that runs on "_own_end" (its own cut: build() ends its template, its word window and its overlays there - only its picture
    is held; never on a template card or a hand plan's template backdrop: its template IS the picture it holds - neither is a
    picture to hold, each runs on like a card). hf/holds.json says what was held (_write_holds:
    studio/cardgate.py reads it). lead(k) = how long before its start shot k's element comes in (build()'s cut lead-in; None: T).
    words = the voice-over's words (a shot with none said over it: "... no footage and no words"); nf_card: unused (older callers) -
    a no-footage shot draws only a "card" of its own. -> {held shot id: the id of the shot whose picture it shows (None: none - the
    backdrop)}"""
    n = len(shots)
    lead = lead if callable(lead) else (lambda k_: T if k_ else 0.0)
    st = lambda k_: float(shots[k_]["start"])
    en = lambda k_: float(shots[k_]["end"])
    has = lambda k_: bool((reg.get(str(shots[k_]["id"])) or {}).get("file"))

    def own_card(k_):                                   # the card shot k_ draws by itself (None: none - a picture, a template card)
        s_ = shots[k_]
        if s_.get("kind") == "card":
            return None if isinstance(s_.get("template"), dict) and s_["template"].get("type") else (
                s_["card"] if isinstance(s_.get("card"), dict) else {})
        return None if has(k_) else (s_["card"] if isinstance(s_.get("card"), dict) else None)

    def bare(k_):                                       # (item 7) a footage shot with no footage and no "card" of its own - its
        return (shots[k_].get("kind") != "card" and not isinstance(shots[k_].get("card"), dict)   # template or not
                and not has(k_))
    empty = [k_ for k_ in range(n) if bare(k_) or ((c_ := own_card(k_)) is not None and card_empty(c_))]
    held, spans = {}, []
    if not empty:
        _write_holds(root, shots, held, spans)
        return held
    ws_ = [w for w in (words or []) if isinstance(w, dict)]

    def said(k_):                                       # a word said over shot k_ (none: a pause, a cut between two sentences)
        a_, b_ = st(k_), en(k_)
        for w in ws_:
            s_, e_ = float(w.get("s") or 0), float(w.get("e") or w.get("s") or 0)
            if a_ - 0.05 <= s_ < b_ or (s_ < b_ and e_ > a_):
                return True
        return False
    nowords = {k_ for k_ in empty if not bare(k_) or not said(k_)}   # (an empty card, a shot in a pause: "no footage and no words")
    got = _gta_gap(root, [shots[k_]["id"] for k_ in empty if shots[k_].get("kind") != "card"], say)
    for k_ in list(empty):
        e = got.get(str(shots[k_]["id"]))
        if e:
            reg[str(shots[k_]["id"])] = e
            shots[k_]["kind"] = e.get("kind") or shots[k_].get("kind")
            empty.remove(k_)
            print(f"[build] shot {shots[k_]['id']}: no footage{' and no words' if k_ in nowords else ''} - a moment of GTA 6 instead "
                  f"({e.get('gta6')}, the gap tier - LOOK at it: python -m studio.review lines {slug} {shots[k_]['id']})")
    draw = list(range(n))                                # the shot whose element draws each shot's picture
    owner = [s_["id"] for s_ in shots]                   # whose picture each shot shows (None: none - the backdrop)
    gone, es, left, vd = set(), set(empty), set(), {}

    def runs_of(ids_):
        rs, k_ = [], 0
        while k_ < n:
            if k_ in ids_:
                j_ = k_
                while j_ + 1 < n and j_ + 1 in ids_:
                    j_ += 1
                rs.append((k_, j_))
                k_ = j_ + 1
            else:
                k_ += 1
        return rs

    def pictured(d):                                    # shot d's element draws a picture of its own - a clip / a photo, never a card
        return (d is not None and shots[d].get("kind") != "card" and has(d)   # (nor a hand plan's template backdrop: the stage of its
                and TS.has_footage(shots[d], reg.get(str(shots[d]["id"]))))   # own template, as tplsync reads it)

    def tpl_pic(d):                                     # shot d's template IS its picture: a template card, a hand plan's template
        t_ = shots[d].get("template")                   # backdrop (tplsync: no footage of its own under it)
        if not (isinstance(t_, dict) and t_.get("type")):
            return False
        return shots[d].get("kind") == "card" or (has(d) and not TS.has_footage(shots[d], reg.get(str(shots[d]["id"]))))

    def carded(d):                                      # ...a card: a plan card, a template card / backdrop, a shot's own card
        if d is None or shots[d].get("_backdrop"):
            return False
        c_ = shots[d].get("card")
        return (shots[d].get("kind") == "card" or tpl_pic(d)
                or (not has(d) and isinstance(c_, dict) and not card_empty(c_)))

    def room(d):                                        # how long shot d's element may play its picture: a clip at most what
        e_ = reg.get(str(shots[d]["id"])) or {}         # norm_video can stretch it to (its need = 0.3 + its span + 0.1), a still
        if e_.get("kind") != "video" or not e_.get("file"):   # any time
            return float("inf")
        f_ = os.path.join(root, e_["file"])
        if f_ not in vd:
            vd[f_] = _vdur(f_) if os.path.isfile(f_) else 0.0
        return SLOW_MAX * vd[f_] - 0.4 if vd[f_] > 0 else float("inf")

    cs = lambda k_: max(st(k_) - lead(k_), 0.0)        # (where shot k_'s element starts: build()'s clip start)

    def extend(d, x):                                   # shot d's element runs on to shot x's end; d keeps its own end (not when
        if not tpl_pic(d):                              # its template IS the picture it holds)
            shots[d].setdefault("_own_end", en(d))
        shots[d]["end"] = shots[x]["end"]

    def take(t, src):                                   # shot t's element plays src's picture from t's start to src's end (in memory)
        shots[t].setdefault("_own_end", en(t))
        shots[t]["_took"] = src["id"]
        reg[str(shots[t]["id"])] = dict(reg[str(src["id"])])
        shots[t]["kind"] = "image" if reg[str(src["id"])].get("kind") == "image" else "video"
        shots[t].pop("card", None)
        for key in _CARRY:
            if key in src:
                shots[t][key] = src[key]
            else:
                shots[t].pop(key, None)
        shots[t]["end"] = src["end"]
    for i, j in runs_of(es):                            # 1. a picture next to the run holds it
        P = draw[i - 1] if i > 0 else None              # (the element that draws the shot before)
        pP, pN = pictured(P), j + 1 < n and pictured(j + 1)
        a, b = i - 1, j + 1                             # the shot before covers the run through shot a; the shot after's picture
        if pP:                                          # comes in on shot b
            want = j
            if pN and en(j) - st(i) > max(en(i - 1) - st(i - 1), 1.0):   # (a long run between two pictures: from its middle on, the
                mid = (st(i) + en(j)) / 2                                 #  shot after's)
                want = max([x for x in range(i, j + 1) if st(x) < mid] or [i])
            a = max([i - 1] + [x for x in range(i, want + 1) if en(x) - cs(P) <= room(P) + 1e-6])
        if pN:
            rn = room(j + 1)
            b = min([x for x in range(a + 1, j + 1) if en(j + 1) - cs(x) <= rn + 1e-6] or [j + 1])
            if pP and b > a + 1:                        # (the shot after cannot reach that far: the shot before takes the rest it can)
                a = max([a] + [x for x in range(a + 1, b) if en(x) - cs(P) <= room(P) + 1e-6])
        if a >= i:
            extend(P, a)
            for x in range(i, a + 1):
                draw[x], owner[x] = P, owner[i - 1]
        if b <= j:                                      # ...shot b's element plays the shot after's picture to that shot's end
            take(b, shots[j + 1])
            for x in range(b, j + 2):
                draw[x], owner[x] = b, shots[j + 1]["id"]
            gone.add(j + 1)
        left.update(range(a + 1, b))                    # (what no picture covers: 2.)
    for i, j in runs_of(left):                          # 2. no picture covers it
        P = draw[i - 1] if i > 0 else None
        if carded(P):                                   # the card before it runs on over them
            extend(P, j)
            for x in range(i, j + 1):
                draw[x], owner[x] = P, owner[i - 1]
        elif (i == 0 and j + 1 < n and shots[j + 1].get("kind") == "card" and (c_ := own_card(j + 1)) is not None
              and not card_empty(c_)):
            extend(0, j + 1)                             # (fb24989) the page's first shot: a plan card with words after them takes the
            shots[0]["kind"], shots[0]["card"] = "card", dict(c_)   # stage from the first shot's start
            for x in range(0, j + 2):
                draw[x], owner[x] = 0, shots[j + 1]["id"]
            gone.add(j + 1)
        else:                                           # nothing to hold: the style's backdrop loop there - never words
            shots[i]["_backdrop"] = True
            if j > i:
                extend(i, j)
            for x in range(i, j + 1):
                draw[x], owner[x] = i, None
            spans.append([round(st(i), 3), round(en(j), 3), [shots[x]["id"] for x in range(i, j + 1)]])
    for x in range(n):
        sid_ = shots[x]["id"]
        if x != draw[x]:
            shots[x]["_hold_by"] = shots[draw[x]]["id"]
        if x in es:
            held[sid_] = owner[x]
            what, tail = ("no footage and no words", "") if x in nowords else ("no footage", " (never its search or a line as a card)")
            if owner[x] is not None:
                print(f"[build] WARNING shot {sid_}: {what} - held shot {owner[x]}{tail}")
            else:
                print(f"[build] WARNING shot {sid_}: {what} - nothing to hold: the style's backdrop loop there{tail}")
        elif x in gone:
            print(f"[build] shot {sid_}: its picture starts on shot {shots[draw[x]]['id']}'s cut (shot {shots[draw[x]]['id']} has no "
                  f"footage - it holds this picture)")
    _write_holds(root, shots, held, spans)
    return held


def _write_holds(root, shots, held, spans):
    """hf/holds.json - what this page holds, for the final card gate (studio/cardgate.py): {"held": {shot id: the id of the shot whose
    picture it shows, null = none (the backdrop)}, "backdrop": [[t0, t1, [shot ids]]] (the style's backdrop loop, no picture, on the
    page's clock), "t": {shot id: [its start, its own end]}}. Written at every build - an old one never outlives the page it belongs
    to. Never stops a build"""
    by = {s["id"]: s for s in shots}
    data = {"held": {str(k): v for k, v in held.items()}, "backdrop": spans,
            "t": {str(k): [round(float(by[k]["start"]), 3), round(float(by[k].get("_own_end", by[k]["end"])), 3)]
                  for k in held if k in by}}
    try:
        os.makedirs(os.path.join(root, "hf"), exist_ok=True)
        with open(os.path.join(root, "hf", "holds.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
    except OSError as e:
        print(f"[build] WARNING hf/holds.json not written ({type(e).__name__}: {e}) - the card gate checks the page itself")


def card_html(tid, s, cs, dur, trk):
    c = s.get("card", {})
    typ = c.get("type", "statement")
    k = f'<div class="kk">{esc(c["kicker"])}</div>' if c.get("kicker") else ""
    if typ == "list":
        items = "".join(f'<div class="it"><i></i>{esc(it["text"] if isinstance(it, dict) else it)}</div>' for it in c["items"])
        body = f'{k}<div class="items">{items}</div>'
    elif typ == "stat":
        body = f'{k}<div class="bn"><span class="v">0</span><span class="u">{esc(c.get("unit",""))}</span></div><div class="bl">{esc(c.get("label",""))}</div>'
    else:
        lines = "".join(f'<div class="ln">{esc(l)}</div>' for l in c.get("text", "").split("\n"))
        body = f'{k}<div class="body">{lines}</div><div class="rule"></div>'
    return (f'<div id="{tid}" class="clip card" data-start="{cs:.3f}" data-duration="{dur:.3f}" data-track-index="{trk}">'
            f'<div class="halo"></div><div class="rings"></div><div class="inner">{body}</div></div>')


def card_js(tid, s, t0, d, words):
    c = s.get("card", {}); typ = c.get("type", "statement"); out = []
    out.append(f'tl.fromTo("#{tid} .halo",{{scale:1}},{{scale:1.18,duration:{d+0.4:.2f},ease:"none"}},{t0-0.3:.3f});')
    out.append(f'tl.fromTo("#{tid} .rings",{{scale:1,opacity:0.5}},{{scale:1.12,opacity:0.9,duration:{d+0.4:.2f},ease:"none"}},{t0-0.3:.3f});')
    if c.get("kicker"):
        out.append(f'tl.from("#{tid} .kk",{{y:-20,opacity:0,duration:0.3,ease:"power2.out"}},{t0:.3f});')
    if typ == "list":
        n = len(c["items"]); times = []
        for i, it in enumerate(c["items"]):
            tt = words.find(it["at_word"], t0, t0 + d) if isinstance(it, dict) and it.get("at_word") else None
            times.append(tt if tt is not None else t0 + 0.25 + i * (d - 1.0) / max(n, 1))
        for i, tt in enumerate(times):
            out.append(f'tl.from("#{tid} .it:nth-child({i+1})",{{x:-90,opacity:0,duration:0.38,ease:"power3.out"}},{max(tt-0.1,t0):.3f});')
            out.append(f'tl.from("#{tid} .it:nth-child({i+1}) i",{{scale:0,duration:0.3,ease:"back.out(3)"}},{max(tt-0.05,t0):.3f});')
    elif typ == "stat":
        out.append(f'(function(){{const o={{v:0}};tl.to(o,{{v:{c["value"]},duration:0.9,ease:"power2.out",'
                   f'onUpdate:function(){{document.querySelector("#{tid} .v").textContent=Math.round(o.v);}}}},{t0+0.1:.3f});}})();')
        out.append(f'tl.from("#{tid} .bl",{{y:30,opacity:0,duration:0.4,ease:"power3.out"}},{t0+0.3:.3f});')
    else:
        out.append(f'tl.from("#{tid} .ln",{{yPercent:70,opacity:0,duration:0.36,ease:"power3.out",stagger:0.07}},{t0:.3f});')
        out.append(f'tl.fromTo("#{tid} .rule",{{scaleX:0}},{{scaleX:1,duration:0.45,ease:"power3.out"}},{t0+0.18:.3f});')
    return out


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#000;font-family:__FT__}
.media{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;transform-origin:50% 35%}
.shapewipe{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;pointer-events:none}
.burn{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;mix-blend-mode:screen;pointer-events:none}
.imgwrap{position:absolute;inset:0;overflow:hidden;background:#05080f}
.imgwrap.clear{background:transparent}
.bgb{position:absolute;inset:-6%;background-size:cover;background-position:center;filter:blur(38px) brightness(.30)}
.icard{position:absolute;left:50%;top:50%;width:1440px;height:810px;margin:-405px 0 0 -720px;border-radius:14px;overflow:hidden;
  box-shadow:0 34px 100px rgba(0,0,0,.75);border:2px solid rgba(255,255,255,.14);background:#fff}
.icard img{width:100%;height:100%;object-fit:cover;display:block}
.card{position:absolute;inset:0;overflow:hidden;background:__BG__}
.card .halo{position:absolute;inset:-20%;background:radial-gradient(48% 42% at 50% 42%,color-mix(in srgb,__ACC__ 24%,transparent) 0%,transparent 70%)}
.card .rings{position:absolute;inset:0;background:repeating-radial-gradient(circle at 50% 45%,transparent 0 78px,color-mix(in srgb,__TX__ 6%,transparent) 78px 80px)}
.card .inner{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;padding:0 140px;text-align:center}
.kk{font-weight:700;font-size:38px;letter-spacing:.24em;text-transform:uppercase;color:__ACC__}
.body{font-family:__FD__;font-weight:900;font-size:128px;line-height:1.06;letter-spacing:-.02em;color:__TX__}
.ln{display:block;overflow:visible}
.rule{height:8px;width:220px;background:__ACC__;transform-origin:50% 50%}
.items{display:flex;flex-direction:column;gap:30px;align-items:flex-start}
.it{display:flex;align-items:center;gap:30px;font-family:__FD__;font-size:84px;font-weight:900;color:__TX__;line-height:1.1}
.it i{display:block;width:26px;height:26px;border-radius:50%;background:__ACC__;box-shadow:0 0 28px __ACC__;flex:none}
.bn{font-family:__FD__;font-size:340px;font-weight:900;color:__ACC__;line-height:1}.bn .u{font-size:160px;margin-left:12px}
.bl{font-size:56px;font-weight:700;color:__TX__;letter-spacing:.04em}
.wipe{position:absolute;inset:0;background:__ACC__}
.vig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,transparent 55%,rgba(0,0,0,.55) 100%)}
.cap{position:absolute;left:0;right:0;bottom:92px;text-align:center;white-space:nowrap;font-family:__FD__;font-weight:900;font-size:78px;
  color:__CAPC__;text-shadow:0 4px 0 rgba(0,0,0,.65),0 0 24px rgba(0,0,0,.8);letter-spacing:.01em;
  -webkit-text-stroke:4px rgba(0,0,0,.55);paint-order:stroke fill}   /* outline under the fill: no thin lines inside letters */
.cap .w{display:inline-block;margin:0 .26em}
.ovl{position:absolute;inset:0}
.lt{position:absolute;left:110px;bottom:270px;display:flex;gap:26px;align-items:stretch}
.lt .bar{width:10px;background:__ACC__;border-radius:4px;transform-origin:50% 100%}
.lt .tx{max-width:1250px;background:rgba(8,14,26,.82);padding:18px 34px 20px 28px;border-radius:6px;backdrop-filter:blur(6px)}
.lt .k{font-weight:700;font-size:26px;letter-spacing:.22em;text-transform:uppercase;color:__ACC__}
.lt .t{font-family:__FD__;font-weight:900;font-size:50px;color:#fff;margin-top:4px}
.lst{position:absolute;left:110px;top:110px;min-width:520px;padding:24px 40px 26px;background:rgba(8,14,26,.86);border-radius:8px;border-left:10px solid __ACC__}
.lst .lk{font-weight:700;font-size:28px;letter-spacing:.22em;text-transform:uppercase;color:__ACC__;margin-bottom:12px}
.lst .li{display:flex;align-items:center;gap:20px;font-family:__FD__;font-weight:900;font-size:44px;color:#fff;margin-top:10px}
.lst .li i{display:block;width:16px;height:16px;border-radius:50%;background:__ACC__;flex:none}
.stat{position:absolute;left:110px;top:110px;padding:22px 40px 26px;background:rgba(8,14,26,.82);border-radius:8px}
.stat .n{font-family:__FD__;font-weight:900;font-size:150px;line-height:1;color:__ACC__}.stat .u{font-size:70px;margin-left:12px}
.stat .l{font-weight:700;font-size:34px;letter-spacing:.2em;text-transform:uppercase;color:#fff;margin-top:6px}
.stat .r{height:6px;background:__ACC__;margin-top:14px;transform-origin:0 50%}
.tag{position:absolute;display:flex;align-items:center;gap:16px;padding:16px 34px;border-radius:60px;background:rgba(8,14,26,.85);
  border:3px solid __ACC__;font-family:__FD__;font-weight:900;font-size:46px;color:#fff;letter-spacing:.04em;text-transform:uppercase}
.icon{position:absolute;top:120px;width:300px;height:300px;object-fit:contain;filter:drop-shadow(0 0 3px rgba(0,0,0,.85)) drop-shadow(0 0 14px rgba(0,0,0,.55)) drop-shadow(0 18px 30px rgba(0,0,0,.5))}
.icon.right{right:130px}.icon.left{left:130px}
.tag i{width:18px;height:18px;border-radius:50%;background:__ACC__;box-shadow:0 0 18px __ACC__}
"""

if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    build(sys.argv[1])
