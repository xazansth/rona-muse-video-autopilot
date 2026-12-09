# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Football / silent-visual devices for the SHORTS engine (research/football_shorts/LESSONS.md section 7 + research/visual_shorts/LESSONS.md
section 4), plus the helper CLIs they need. They register into studio.shortstyles.DEVICES, so shorts.json "devices" use them like
every other device - keys + a shorts.json example for each one are in the studio/shortstyles.py docstring.

  rankcard  full-screen "#4" number card (+ the item, held-back #1 with reveal)      replay   one clip replayed N times, slow mo, a NEW mark each pass
  trajectory  dashed ball path drawing itself along points                            tag      player name tag + ring following a path
  vtext     text styles tag (1 word) / caption (2-5 words, 1.5-3 s) / typing (20-40 letters/s) / quote
  strobe  tally  say  grid  silhouette (visual-shorts extras)      scribble harrow hlabel drawline band sticker flash_open (curio)
  tint      red / green flash (bad / good)                                            meter    live height / speed / stat number riding a subject
  choice    2-4 option board, the viewer picks (+ the pick flash)                     versus   X vs Y split with live numbers + verdict flip
  pill      chapter pill (holds until the next one)    badge  flag / emoji / drawn crest sticker    table  drawn standings table
  (emoji "in": "slam" + "path" live in shortstyles.emoji)

Every animation is on the GSAP timeline (tl.set / fromTo / one time-driven tween per counter): frame-seeking renders are exact.
Positions are OUTPUT pixels (x 0-1080, y 0-1920; read them off `python -m studio.shorts frame`). Device defaults sit inside the picture:
the 3:4 picture (y 240-1680) in the "frame34" layout, the clip box in "bars" / "window", the full frame otherwise.
Times: "t" / "at" like every device; keys ending in "_t" (pick_t, verdict_t, reveal_t) are seconds AFTER the device starts, keys
ending in "_at" are absolute seconds or a spoken word.

CLIs
  python -m studio.shortdevices track <slug> <src> <src_t0> <x> <y> [--until <src_t1>] [--box 70] [--step 0.1] [--shot N]
                       [--method auto|csrt|kcf|template] [--fit cover] [--xf 0.5] [--pre "crop=..."] [--offset DX DY] [--at T]
      x y = the subject at src_t0 in OUTPUT pixels (read off `studio.shorts frame <slug> <src> <src_t0>`). Follows it with OpenCV
      (CSRT / KCF when this OpenCV has them, else template matching) on frames framed exactly like the shot -> prints
      "path" (output times; needs a build so the shot's start is known, or --at <output t of src_t0>) and "spath" (source seconds,
      for replay marks), WEAK / LOST ranges (re-seed there) and out/track_<src>_<t0>.jpg (the tracked point every 0.25 s - LOOK at it).
      Seed on the BODY (shirt / torso, --box ~ the subject's width): a point on an edge (top of a head over the crowd) follows the
      background. Want the head top for a meter? Track the torso and add --offset 0 -<px>. Measured on our drawn clips (truth known):
      running players / a jumping header / a diving keeper stay within 1-4 px; rotations past 75 deg get flagged WEAK.
  python -m studio.shortdevices beats <slug | audio> [--snap 0.12] [--write]
      music beats (librosa beat_track; a "gen" bed = its bpm grid) + the shot cuts snapped to the nearest beat within +-snap s,
      "cuts on beat N/M"; --write bakes the snapped durations + "beat:N" times into shorts.json (backup shorts.json.bak).
      shorts.json keys it reads: "beats": "auto" | <bpm>, "snap_beats": 0.12, shot "beats": 2 (= lasts 2 beats), times "beat:12".
  python -m studio.shortdevices demo [replay|countdown|visual|extras|curio] [--workers 2] [--no-render]   the device test shorts
                       (projects/sd_up_*; NASA public domain + our drawn footage)
  python -m studio.shortdevices pitch <out.mp4> [freekick|header|run]         our own drawn football footage (+ <out>.truth.json)
  python -m studio.shortdevices snap <slug> 1.2,3.5,7                          real frames of the BUILT page (HyperFrames snapshot) ->
                       out/snaps.jpg: check device positions in ~30 s before a full render

textfx: text devices (vtext, text with "style", label, hlabel) take "anim": "ks07" (or "07" / 7 / the preset name; `python -m studio.textfx
list` = the 42 presets) -> the text is split with textfx.markup and animated by that preset; presets measure glyphs, so the page's
timeline registration waits for the fonts (a Proxy on window.__timelines, no page change). Unknown id / no module -> a note + the
device's own animation.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys
from studio import shortstyles as SS
from studio.clipper import esc, P, jl, run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
GREEN, RED, YELLOW, CYAN = "#2BFF5A", "#FF2A2A", "#FFE14A", "#4FD8FF"
FACES = [("SDNum", "Inter.ttf", "100 900"), ("SDSemi", "Montserrat-SemiBold.ttf", "600"), ("SDBold", "Montserrat-ExtraBold.ttf", "800")]
_V = 3                                                  # bump when a cached replay clip would come out different


# ================================================================ shared helpers
def area(D):
    """(x, y, w, h) of the picture devices sit on: the clip box (bars / window), the 3:4 picture (frame34) or the full frame"""
    b = getattr(D, "box", None)
    if b:
        return b["x"], b["y"], b["w"], b["h"]
    if (getattr(D, "cfg", None) or {}).get("layout") == "frame34":
        return 0, 240, W, 1440
    return 0, 0, W, H


def top_y(D, pad=None):
    """the highest comfortable y for UI text (Shorts' own top bar covers ~150 px of a full frame)"""
    ax, ay, aw, ah = area(D)
    return ay + (pad if pad is not None else (60 if ay else 170))


def _when(D, spec, default=None):
    if spec is None:
        return default
    if isinstance(spec, (int, float)):
        return float(spec)
    if str(spec).strip() == "end":
        return _total(D)
    if re.match(r"^-?[\d.]+$", str(spec).strip()):
        return float(spec)
    from studio.shorts import when
    return when(spec, getattr(D, "words", []) or [], default)


def _when_after(D, spec, t0, default=None):
    """an "until" / pass-end word: its first occurrence at / after t0 (shorts.when_after) - a word said earlier ended devices early"""
    if spec is None or isinstance(spec, (int, float)) or re.match(r"^-?[\d.]+$", str(spec).strip()) or str(spec).strip() == "end":
        return _when(D, spec, default)
    try:
        from studio.shorts import when_after
    except ImportError:
        return _when(D, spec, default)
    return when_after(spec, getattr(D, "words", []) or [], t0, default)


def _raw(D, typ, t):
    """this device's own dict from shorts.json (the build hides "until" / "cross" and fills in a default "dur")"""
    for d in (getattr(D, "cfg", None) or {}).get("devices", []) or []:
        if d.get("type") != typ:
            continue
        try:
            dt = _when(D, d.get("at", d.get("t")), 0.0)          # the same rule as the build (no at / t -> 0)
        except SystemExit:
            continue
        if dt is not None and abs(dt - t) < 2e-3:
            return d
    return {}


def _dur(D, typ, t, dur, default):
    """the device's dur, or our own default when shorts.json gave none (the build's generic default is 1.5 s)"""
    r = _raw(D, typ, t)
    if r.get("until") is not None:
        return max(0.1, _when_after(D, r["until"], t + 0.05, t + default) - t)
    return float(dur) if "dur" in r or not r else float(default)


def _total(D):
    """the short's length (facecam / clipper pass lighter builders without one: no cap)"""
    return float(getattr(D, "total", None) or 1e9)


def _cap_total(D, t, dur):
    return max(0.05, min(dur, _total(D) - t))


def _mark(D, *ts):
    """planned picture jumps (card in / out, replay passes, tints) - studio.shorts qc skips them when the build reads B.fx_marks"""
    m = D.__dict__.setdefault("fx_marks", [])
    m.extend(round(float(x), 3) for x in ts if x is not None)


def _shot_end(D, t):
    ends = [s["t"] + s["dur"] for s in (getattr(D, "shots", None) or []) if s["t"] - 1e-3 <= t < s["t"] + s["dur"]]
    return ends[0] if ends else _total(D)


def _sfx(D, t, kind, vol=0.2):
    try:
        return D.sfx(max(0.0, t), kind, vol)
    except Exception:
        return None


def _riser(D, t, vol=0.16, lead=2.2):
    """a riser whose loudest point lands ON t (same placement as the shorts opener)"""
    cfg = getattr(D, "cfg", {}) or {}
    if not cfg.get("sfx", True) or os.environ.get("RONA_NO_AUTO_SFX") or not hasattr(D, "sfx_list"):
        return
    f = SS.pick_sfx("riser", seed=f"{getattr(D, 'slug', '')}r{t:.2f}", dur=min(lead, max(t, 0.5)))
    if not f:
        return
    pk = SS.sfx_peak(f); start = t - pk; skip = max(0.0, -start)
    v = vol * SS.sfx_gain(f) * float(cfg.get("sfx_vol", 1.0))
    D.sfx_list.append((f, max(0.0, start), round(v, 3), round(skip, 3), round(pk - skip + 0.25, 3)))


def _trk(D):
    """a track index of its own for every timed element (HyperFrames: overlapping clips on one track conflict)"""
    D._sd_trk = getattr(D, "_sd_trk", 59) + 1
    return D._sd_trk


def _jslib(D):
    """small JS helpers, once per page: SDI(keys, t) = linear interpolation of [[t, v], ...]; SDP(samples, f) = point at fraction f"""
    if getattr(D, "_sd_lib", False):
        return
    D._sd_lib = True
    D.js.insert(0, "var SDI=function(K,t){if(t<=K[0][0])return K[0][1];for(var i=1;i<K.length;i++){if(t<=K[i][0]){var a=K[i-1],b=K[i],"
                   "u=(t-a[0])/Math.max(b[0]-a[0],1e-6);return a[1]+(b[1]-a[1])*u;}}return K[K.length-1][1];};"
                   "var SDP=function(S,f){if(f<=S[0][0])return [S[0][1],S[0][2],S[0][3]];for(var i=1;i<S.length;i++){if(f<=S[i][0]){var a=S[i-1],"
                   "b=S[i],u=(f-a[0])/Math.max(b[0]-a[0],1e-9);return [a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u,b[3]];}}var z=S[S.length-1];"
                   "return [z[1],z[2],z[3]];};"
                   "var SDS=function(K,t){var v=K[0][1];for(var i=0;i<K.length;i++){if(t+1e-6>=K[i][0])v=K[i][1];}return v;};")


def _driver(D, t0, dur, body):
    """one time-driven tween: `body` is JS that reads `tt` (timeline seconds). Seeking to any frame gives the same picture."""
    D.js.append(f'(function(){{var o={{p:0}};tl.to(o,{{p:1,duration:{max(dur, 0.04):.3f},ease:"none",onUpdate:function(){{'
                f'var tt={t0:.3f}+o.p*{max(dur, 0.04):.3f};{body}}}}},{t0:.3f});}})();')


def _smooth(path, k=1):
    """moving average over 2k+1 points (tracker jitter), ends kept"""
    if not path or len(path) < 2 * k + 3:
        return [list(map(float, p)) for p in path or []]
    out = [list(map(float, path[0]))]
    for i in range(1, len(path) - 1):
        lo, hi = max(0, i - k), min(len(path), i + k + 1)
        out.append([float(path[i][0]), sum(p[1] for p in path[lo:hi]) / (hi - lo), sum(p[2] for p in path[lo:hi]) / (hi - lo)])
    out.append(list(map(float, path[-1])))
    return out


def _resolve_path(D, path):
    return [[_when(D, p[0], 0.0), float(p[1]), float(p[2])] for p in path or []]


def _follow(D, sel, path, origin=None):
    """linear x / y TRANSFORM tweens along [[t, x, y], ...] relative to the element's own left / top (`origin`, default the first point;
    left / top tweens snap to whole pixels and stutter in frame-by-frame renders - HyperFrames lint gsap_non_transform_motion)"""
    if not path:
        return
    ox, oy = origin if origin is not None else (path[0][1], path[0][2])
    for (t0, x0, y0), (t1, x1, y1) in zip(path, path[1:]):
        D.js.append(f'tl.fromTo("{sel}",{{x:{x0 - ox:.1f},y:{y0 - oy:.1f}}},{{x:{x1 - ox:.1f},y:{y1 - oy:.1f},'
                    f'duration:{max(t1 - t0, 0.02):.3f},ease:"none"}},{t0:.3f});')


def _file(D, p):
    """a media path: project-relative, repo-relative or absolute"""
    if not p:
        return None
    for c in ((P(D.slug, p),) if getattr(D, "slug", None) else ()) + (os.path.join(ROOT, p), p):
        if os.path.isfile(c):
            return os.path.abspath(c)
    print(f"[shortdevices] file not found: {p}")
    return None


def _markup(text, key):
    """'*word*' / '*a few words*' -> key colour; returns [(chunk, colour or None), ...]"""
    out = []
    for k, part in enumerate(re.split(r"\*([^*]+)\*", text)):
        if part:
            out.append((part, key if k % 2 else None))
    return out


def flag_file(code):
    """ISO 3166 alpha-2 (or flagcdn's gb-eng / gb-sct ...) -> cached PNG (library/insolite/flags, shared with the Top List style)"""
    code = str(code).lower()
    d = os.path.join(ROOT, "library", "insolite", "flags"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, code + ".png")
    if not os.path.exists(p):
        try:
            try:
                import truststore; truststore.inject_into_ssl()
            except ImportError:
                pass
            import urllib.request
            with urllib.request.urlopen(f"https://flagcdn.com/w640/{code}.png", timeout=20) as r:
                open(p, "wb").write(r.read())
        except Exception as e:
            print(f"[shortdevices] flag {code}: {e}")
            return None
    return p


CREST_SHAPES = {"shield": "M50 4 L94 16 L91 66 Q86 98 50 116 Q14 98 9 66 L6 16 Z",
                "round": "M50 4 A56 56 0 1 1 49.9 4 Z",
                "badge": "M50 3 L95 22 L95 78 L50 117 L5 78 L5 22 Z"}


def crest_svg(uid, colors=("#C8102E", "#FFFFFF"), letter="", pattern="half", shape="shield", size=64):
    """our own drawn club crest (NEVER a real club logo): shield / round / badge, two colours, a pattern, an initial"""
    c1, c2 = (list(colors) + ["#FFFFFF"])[:2]
    sh = CREST_SHAPES.get(shape, CREST_SHAPES["shield"])
    pat = {"half": f'<rect x="50" y="0" width="50" height="120" fill="{c2}"/>',
           "stripes": "".join(f'<rect x="{x}" y="0" width="12" height="120" fill="{c2}"/>' for x in (14, 38, 62, 86)),
           "band": f'<rect x="0" y="44" width="100" height="26" fill="{c2}"/>',
           "diag": f'<path d="M0 0 L40 0 L100 80 L100 120 Z" fill="{c2}"/>',
           "plain": ""}.get(pattern, "")
    t = (f'<text x="50" y="80" text-anchor="middle" font-family="STxt" font-weight="900" font-size="50" fill="#fff" stroke="#000" '
         f'stroke-width="5" paint-order="stroke">{esc(letter[:2])}</text>') if letter else ""
    return (f'<svg width="{size}" height="{size * 1.2:.0f}" viewBox="0 0 100 120" style="overflow:visible;filter:drop-shadow(0 4px 6px rgba(0,0,0,.45))">'
            f'<defs><clipPath id="{uid}c"><path d="{sh}"/></clipPath></defs><g clip-path="url(#{uid}c)"><rect width="100" height="120" fill="{c1}"/>'
            f'{pat}</g><path d="{sh}" fill="none" stroke="#fff" stroke-width="5"/>{t}</svg>')


def _icon_html(D, opt, size, uid):
    """a flag / emoji / drawn crest / image as an <img> or <svg> of `size` px"""
    if opt.get("flag"):
        f = flag_file(opt["flag"])
        if f:
            return (f'<img src="{D.media(f)}" style="width:{size}px;height:{size * 0.68:.0f}px;object-fit:cover;border-radius:6px;'
                    f'box-shadow:0 0 0 2px rgba(255,255,255,.6)">')
    if opt.get("crest"):
        c = opt["crest"] if isinstance(opt["crest"], dict) else {}
        return crest_svg(uid, c.get("colors", ("#C8102E", "#FFFFFF")), c.get("letter", ""), c.get("pattern", "half"), c.get("shape", "shield"),
                         size * 0.82)
    if opt.get("emoji"):
        f = SS._twemoji(opt["emoji"])
        return (f'<img src="{D.media(f)}" style="width:{size}px;height:{size}px">' if f else
                f'<span style="font-size:{size * 0.8:.0f}px;line-height:1">{esc(opt["emoji"])}</span>')
    if opt.get("img"):
        f = _file(D, opt["img"])
        if f:
            return f'<img src="{D.media(f)}" style="width:{size}px;height:{size}px;object-fit:cover;border-radius:50%">'
    return ""


# ================================================================ textfx hook (studio/textfx.py: 42 After Effects text presets, ks01-ks42)
def textfx():
    """studio.textfx when it exists (PRESETS + js_bundle + markup + call_js), else None"""
    try:
        from studio import textfx as tf
    except Exception:
        return None
    return tf if all(hasattr(tf, k) for k in ("PRESETS", "js_bundle", "markup", "call_js", "css", "resolve")) else None


def tfx_id(D, preset):
    """"ks07" / "07" / 7 / a preset name -> "ks07", or None (+ one note) when studio/textfx.py or the preset is missing"""
    tf = textfx()
    if tf and preset not in (None, ""):
        try:
            return tf.resolve(preset)
        except KeyError:
            pass
    if not getattr(D, "_tfx_warned", False):
        print(f"[shortdevices] note: \"anim\": \"{preset}\" needs studio/textfx.py with that preset"
              + (" (module missing)" if not tf else " (`python -m studio.textfx list`: ks01-ks42)") + " - default animation used")
        D._tfx_warned = True
    return None


# HyperFrames reads window.__timelines["main"]; presets measure glyphs, so they must run after the fonts loaded (textfx docstring).
# The page registers the timeline synchronously (studio.clipper.page): this hook holds that registration in a Proxy until
# ksfxReady() fired and the queued preset calls ran, then hands the timeline over (to the original object, so any reference holds).
_TFX_HOOK = ("(function(){if(window.__sdTfx)return;window.__sdTfx=[];var T=window.__timelines||(window.__timelines={});"
             "window.__timelines=new Proxy(T,{set:function(o,k,v){if(k!=='main'){o[k]=v;return true;}"
             "ksfxReady(function(){window.__sdTfx.forEach(function(f){try{f(v);}catch(e){if(window.console)console.error('[textfx] '+e);}});o[k]=v;});"
             "return true;}});})();")


def textfx_markup(D, pid, text, eid, size, color="#FFFFFF", accent=YELLOW, font=None, align="center"):
    """the .ksfx .ln > .wd > .ch markup a preset animates (+ its CSS and JS, once per page)"""
    tf = textfx()
    if not getattr(D, "_tfx_css", False):
        D.els.append(f'<style>{tf.css("ksfx")}</style>'); D._tfx_css = True
    have = D.__dict__.setdefault("_tfx_ids", set())
    if not have:
        D.js.insert(0, _TFX_HOOK); D.js.insert(0, tf.js_bundle([pid]))
    elif pid not in have:
        D.js.insert(0, tf.js_bundle([pid]))
    have.add(pid)
    return tf.markup(text, eid, size_px=size, color=color, accent=accent, align=align, font=font)


def textfx_play(D, pid, eid, t, dur, opts=None):
    """queue the preset call: it runs on the timeline once the fonts are loaded (see _TFX_HOOK)"""
    tf = textfx()
    D.js.append("window.__sdTfx.push(function(tl){" + tf.call_js(eid, pid, t, dur, opts or {}) + "});")


def textfx_anim(D, sel, preset, t, dur, opts=None):
    """legacy entry (kept for callers that only have a selector): True when the preset can run (the caller must have used
    textfx_markup for the element); prefer tfx_id + textfx_markup + textfx_play"""
    return False


# ================================================================ 1. rank number card
def rankcard(D, t, dur=0.8, n=1, kicker=None, item=None, of=None, withheld=False, reveal_t=None, reveal_at=None, hash=True, accent=YELLOW,
             size=420, riser=None, **_):
    """full-screen near-black card: a thin numeral (#4), small kicker, the item; withheld = the held-back #1 (glow, slow push, the item
    blurred under GUESS WHO? until reveal_t / reveal_at - or never)"""
    dur = _cap_total(D, t, _dur(D, "rankcard", t, dur, 1.5 if withheld else 0.8))
    if kicker is None and _.get("sub"):                 # the keys of shorts.py's fallback card: "sub" = the kicker, "text" = the item
        kicker = _["sub"]
    if item is None and _.get("text"):
        item = _["text"]
    i = D.uid("rk"); ax, ay, aw, ah = area(D)
    cy = ay + ah * 0.47 if ay else 900
    kicker = kicker if kicker is not None else ("GUESS WHO?" if withheld else None)
    num = f'<span style="font-size:.4em;vertical-align:.92em;opacity:.5;margin-right:.03em;font-weight:300">#</span>{esc(n)}' if hash else esc(n)
    glow = f"text-shadow:0 0 40px {accent}88,0 0 90px {accent}44;" if withheld else "text-shadow:0 10px 40px rgba(0,0,0,.6);"
    rows = (f'<div class="rkn" style="font-family:SDNum;font-weight:200;font-size:{size}px;line-height:.86;color:#fff;letter-spacing:-.03em;{glow}">'
            f'{num}</div>')
    if kicker:
        rows += (f'<div class="rkk" style="margin-top:26px;font-family:SDSemi;font-weight:600;font-size:40px;letter-spacing:.32em;'
                 f'color:{accent if withheld else "rgba(255,255,255,.6)"}">{esc(str(kicker).upper())}</div>')
    it = item if item else ("? ? ?" if withheld else None)
    if it:
        fs = int(min(78, 940 / max(1.0, 0.64 * len(str(it)))))
        rows += (f'<div class="rki" style="margin-top:22px;font-family:STxt;font-weight:900;font-size:{fs}px;line-height:1.04;color:#fff;'
                 f'text-transform:uppercase;letter-spacing:.02em;padding:0 50px">{esc(it)}</div>')
    if of:
        dots = "".join(f'<span style="display:inline-block;width:16px;height:16px;border-radius:50%;margin:0 9px;background:'
                       f'{"#fff" if int(of) - k == int(n) else "rgba(255,255,255,.22)"}"></span>' for k in range(int(of)))
        rows += f'<div style="margin-top:34px">{dots}</div>'
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="inset:0;z-index:34;'
                 f'background:radial-gradient(ellipse at 50% 46%,#222 0%,#181818 58%,#151515 100%)"><div class="rkin" style="position:absolute;'
                 f'left:0;right:0;top:{cy:.0f}px;transform:translateY(-50%);text-align:center">{rows}</div></div>')
    if withheld:                                        # slow push + breathing glow: the payoff card feels different
        D.js.append(f'tl.fromTo("#{i} .rkin",{{scale:0.94}},{{scale:1.06,duration:{dur:.3f},ease:"sine.inOut"}},{t:.3f});')
        D.js.append(f'tl.fromTo("#{i} .rkn",{{opacity:0.0}},{{opacity:1,duration:0.35,ease:"power2.out"}},{t:.3f});')
    else:                                               # hard cut in; the numeral settles a touch (no bounce)
        D.js.append(f'tl.fromTo("#{i} .rkn",{{scale:1.07}},{{scale:1,duration:0.45,ease:"expo.out"}},{t:.3f});')
    if it:
        if withheld and item:
        # the name hides under a blur until the reveal (or for the whole card)
            D.js.append(f'tl.set("#{i} .rki",{{filter:"blur(22px)"}},{t:.3f});')
            rv = (t + float(reveal_t)) if reveal_t is not None else (_when(D, reveal_at) if reveal_at is not None else None)
            if rv is not None and t < rv < t + dur:
                D.js.append(f'tl.to("#{i} .rki",{{filter:"blur(0px)",duration:0.4,ease:"expo.out"}},{rv:.3f});'
                            f'tl.to("#{i} .rkk",{{opacity:0,duration:0.2}},{rv:.3f});')
                _sfx(D, rv, "ding", 0.22)
        else:
            D.js.append(f'tl.fromTo("#{i} .rki",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.32,ease:"expo.out"}},'
                        f'{t + 0.08:.3f});')
    D.hide_caps(t, t + dur)
    _mark(D, t, t + dur)
    if riser or (riser is None and withheld):
        _riser(D, t)
    _sfx(D, t - 0.1, "whoosh", 0.12)
    _sfx(D, t, "impact", 0.2)


# ================================================================ 2. replay passes
def _dims_after(src, pre, t):
    """source size after a "pre" crop (one decoded frame)"""
    from studio import shorts as S
    if not pre:
        return S._wh(src)
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{max(t, 0):.3f}", "-i", src, "-frames:v", "1", "-vf", pre.rstrip(","), "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    m = re.findall(r"Stream #0:0.*?Video:.*?(\d{2,5})x(\d{2,5})", o)
    return (int(m[-1][0]), int(m[-1][1])) if m else S._wh(src)


def _visible(fit, sw, sh, w, h, z, ox, oy, xf, yf, scale, aspect=1.0):
    """the part of the SOURCE that is visible in a zoomed pass, and where it lands in the w x h output:
    -> (sx, sy, sW, sH), (dx, dy, dW, dH), shows_bg; None = fit not handled (falls back to framing the whole frame)"""
    zw, zh = w * z, h * z
    if fit == "cover":
        k = max(zw / sw, zh / sh); fx0, fy0, fW, fH = -(sw * k - zw) * xf, -(sh * k - zh) * yf, sw * k, sh * k; bg = False
    elif fit == "blur":
        fW = int(zw * scale) // 2 * 2; k = fW / sw; fH = sh * k; fx0, fy0 = (zw - fW) / 2, (zh - fH) / 2; bg = True
    elif fit == "frame34":
        fh = int(zw * 4 / 3 * scale) // 2 * 2; k = max(zw / sw, fh / sh)
        fx0, fy0, fW, fH = -(sw * k - zw) * xf, (zh - fh) / 2 - (sh * k - fh) * yf, sw * k, sh * k; bg = True
        cy0, cy1 = (zh - fh) / 2, (zh + fh) / 2                         # frame34 crops the cover to its 3:4 window
    elif fit == "contain":
        k = min(zw / sw, zh / sh); fW, fH = sw * k, sh * k; fx0, fy0 = (zw - fW) / 2, (zh - fH) / 2; bg = True
    elif fit == "box":                                   # shorts.fit_vf "box": a focus-aware w x (w / aspect) crop, centred
        bh = min(zh, int(round(zw / max(float(aspect or 1.0), 0.3)))) // 2 * 2; k = max(zw / sw, bh / sh)
        fx0, fy0, fW, fH = -(sw * k - zw) * xf, (zh - bh) / 2 - (sh * k - bh) * yf, sw * k, sh * k; bg = True
        cy0, cy1 = (zh - bh) / 2, (zh + bh) / 2
    else:
        return None
    x0, y0 = max(fx0, ox), max(fy0, oy); x1, y1 = min(fx0 + fW, ox + w), min(fy0 + fH, oy + h)
    if fit in ("frame34", "box"):
        y0, y1 = max(y0, cy0), min(y1, cy1)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    src_r = ((x0 - fx0) / k, (y0 - fy0) / k, (x1 - x0) / k, (y1 - y0) / k)
    dst_r = (x0 - ox, y0 - oy, x1 - x0, y1 - y0)
    return src_r, dst_r, bg


def _smooth_mode(smooth, spd):
    """"auto": >= 0.7x plain, 0.45-0.7x frame blend (fast), < 0.45x motion-compensated (mci) interpolation"""
    if spd >= 0.8 or smooth in (False, "none", "off", None):
        return None
    if smooth in ("auto", True):
        return None if spd >= 0.7 else ("blend" if spd >= 0.45 else "mci")
    return smooth


def _replay_media(D, src, fr, to, spd, hold, z, off, fit, xf, yf, pre, smooth, grade, grey, w, h, fps, rewind=None, scale=1.0, aspect=1.0,
                  bg=None):
    """cut one pass (or a rewind) to media/: slow passes are frame-interpolated (mci / blend) so 0.35x stays smooth - only the part
    of the source that is VISIBLE is interpolated, at its display size (a 1080p mci pass took 25 min on a busy PC, this ~1-2 min);
    zoom = that part scaled up from the source (sharp, not an upscale of the framed picture). Cached in projects/<slug>/.cache/replay"""
    from studio import shorts as S
    st = os.stat(src)
    key = hashlib.md5(json.dumps([_V, os.path.abspath(src), st.st_size, st.st_mtime_ns, fr, to, spd, hold, z, off, fit, xf, yf, pre, smooth,
                                  grade, grey, w, h, fps, rewind, scale, aspect, bg]).encode()).hexdigest()[:16]
    cdir = P(D.slug, ".cache", "replay"); os.makedirs(cdir, exist_ok=True)
    f = os.path.join(cdir, key + ".mp4")
    if not (os.path.exists(f) and os.path.getsize(f) > 2000):
        span = to - fr
        tm = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
              if S._is_hdr(src) else "")
        pre_ = (pre or "")
        if pre_ and not pre_.endswith(","):
            pre_ += ","
        zw, zh = int(round(w * z / 2)) * 2, int(round(h * z / 2)) * 2
        try:
            fv = S.fit_vf(src, fit, xf, yf, zw, zh, scale, aspect=aspect, bg=bg)
        except TypeError:                                # an older shorts.fit_vf (no aspect / bg)
            fv = S.fit_vf(src, fit, xf, yf, zw, zh, scale)
        frame = fv + (f",crop={w}:{h}:{int(off[0])}:{int(off[1])}" if z != 1.0 else "")
        gr = f",{S.GRADES.get(grade, grade)}" if grade else ""
        if rewind:                                       # the clip backwards in `rewind` s, motion-blurred, cooler + softer
            vf = (f"[0:v]{tm}{pre_}scale=-2:'min(540,ih)',reverse,setpts=(PTS-STARTPTS)*{rewind / max(span, 0.05):.5f},tmix=frames=5,"
                  f"fps={fps},{frame},eq=saturation=0.55:contrast=1.08:brightness=0.03{gr},format=yuv420p[o]")
            need, outd = span + 0.1, rewind
        else:
            L = span / spd
            mode = _smooth_mode(smooth, spd)
            interp = {"mci": f",minterpolate=fps={fps}:mi_mode=mci:mc_mode=obmc:me_mode=bidir",
                      "blend": f",framerate=fps={fps}:interp_start=0:interp_end=255"}.get(mode, "")
            hp = f",tpad=stop_mode=clone:stop_duration={hold:.3f}" if hold > 0 else ""
            gy = f",hue=s=0:enable='gte(t,{L:.3f})'" if (grey and hold > 0) else ""
            tail = f"{gr}{hp}{gy},format=yuv420p[o]"
            sw, sh = _dims_after(src, pre_, fr)
            vis = _visible(fit, sw, sh, w, h, z, off[0], off[1], xf, yf, scale, aspect) if interp else None
            if vis:
                (sx, sy, sW, sH), (dx, dy, dW, dH), shows_bg = vis
                sx, sy = int(max(0, sx)), int(max(0, sy)); sW, sH = int(min(sW, sw - sx)) // 2 * 2, int(min(sH, sh - sy)) // 2 * 2
                dx, dy = int(round(dx)), int(round(dy)); dW, dH = int(round(dW / 2)) * 2, int(round(dH / 2)) * 2
                fg = (f"crop={sW}:{sH}:{sx}:{sy},scale={dW}:{dH}:flags=lanczos,setpts=(PTS-STARTPTS)/{spd:.5f}{interp},fps={fps}")
                if shows_bg:
                    bb = dict({"blur": 28, "brightness": -0.13, "saturation": 0.9}, **(bg or {}))
                    bgc = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur={int(bb['blur'])}:3,"
                           f"eq=brightness={bb['brightness']}:saturation={bb['saturation']},setpts=(PTS-STARTPTS)/{spd:.5f},fps={fps}")
                    vf = f"[0:v]{tm}{pre_}split[a][b];[a]{bgc}[bg];[b]{fg}[fg];[bg][fg]overlay={dx}:{dy},setsar=1{tail}"
                else:
                    vf = f"[0:v]{tm}{pre_}{fg},pad={w}:{h}:{dx}:{dy},setsar=1{tail}"
            else:
                vf = f"[0:v]{tm}{pre_}setpts=(PTS-STARTPTS)/{spd:.5f}{interp},fps={fps},{frame}{tail}"
            need, outd = span + 0.15, L + hold
            if mode:
                print(f"[shortdevices] replay pass {spd:.2f}x ({mode}): interpolating {L:.1f}s ...")
        tmp = f + ".tmp.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(fr, 0):.3f}", "-t", f"{need:.3f}", "-i", src, "-an", "-filter_complex", vf, "-map", "[o]",
             "-t", f"{outd + 0.05:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-colorspace", "bt709", "-g", str(fps), "-keyint_min", str(fps), "-sc_threshold", "0", "-movflags", "+faststart", tmp])
        os.replace(tmp, f)
    name = f"rp_{key}.mp4"
    dst = os.path.join(D.mdir, name)
    if not os.path.exists(dst):
        shutil.copy(f, dst)
    return "media/" + name


def _rp_video(D, eid, rel, t, dur, z=20):
    a_ = math.floor(t * 1000 + 1e-6) / 1000; dur = math.ceil((t + dur) * 1000 - 1e-6) / 1000 - a_; t = a_
    D.els.append(f'<div id="{eid}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="{D.box_css()};'
                 f'overflow:hidden;background:#000;z-index:{z}"><video id="{eid}v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'muted playsinline src="{rel}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>')


_MARK_PT = ("from", "via", "to", "base")


def _map_mark(m, T, fr, spd, z, ox, oy, ax, ay, end):
    """a mark of a replay pass: times are SOURCE seconds (the clip's own clock), positions are output pixels of the un-zoomed framing"""
    mt = lambda s: T + (float(s) - fr) / spd
    mp = lambda x, y: [round((float(x) - ax) * z - ox + ax, 1), round((float(y) - ay) * z - oy + ay, 1)]
    m = dict(m); typ = m.pop("type"); mk_keys = set(m)
    t = mt(m.pop("t")) if "t" in m else T + 0.15
    if "x" in m and "y" in m:
        m["x"], m["y"] = mp(m["x"], m["y"])
    for k in _MARK_PT:
        if isinstance(m.get(k), (list, tuple)) and len(m[k]) == 2:
            m[k] = mp(*m[k])
    if m.get("points"):
        m["points"] = [[mt(q[0])] + mp(q[1], q[2]) if len(q) == 3 else mp(q[0], q[1]) for q in m["points"]]
    for k in ("path", "spath"):
        if m.get(k):
            m["path"] = [[mt(q[0])] + mp(q[1], q[2]) for q in m.pop(k)]
    if m.get("keys"):
        m["keys"] = [[mt(a), v] for a, v in m["keys"]]
    for k in ("r",):
        if k in m:
            m[k] = float(m[k]) * z
    until = mt(m.pop("until")) if "until" in m else end         # source seconds inside a pass
    short = {"tint": TINTS.get(m.get("color", "red"), (0, 0.4))[1], "flash": 0.25, "punch": 0.3, "reveal": 0.3, "colorwash": 0.5,
             "strobe": 0.6}.get(typ)                    # one-shot accents keep their own length, the rest last the pass
    dur = min(float(m.pop("dur", short if short and "until" not in mk_keys else until - t)), end - t)
    m["_cross"] = True                                  # marks live with their pass, not with the shot under the replay
    return typ, t, dur, m


def replay(D, t, dur=None, **p):
    """ONE moment replayed until it is understood (R2): the same source window in N passes, each with its own speed (slow passes are
    frame-interpolated), zoom and NEW marks, a 0.35 s rewind between passes. Overlays the footage; the voice / captions keep going."""
    from studio import shorts as S
    src = S._src(D.slug, p["src"]); a0 = float(p.get("in", 0)); span = float(p.get("len", 3.0))
    passes = p.get("passes") or [{"speed": 1.0}, {"speed": 0.5}, {"speed": 0.35}]
    ax, ay, aw, ah = (D.box["x"], D.box["y"], D.box["w"], D.box["h"]) if D.box else (0, 0, W, H)
    fit = p.get("fit") or D.fit_of({"src": p["src"]}, src)
    if fit == "track":                                   # a subject-following crop has no fixed framing for the marks: plain cover
        fit = "cover"
    aspect = float(p.get("aspect") or (D.cfg.get("fit_rules") or {}).get("box_aspect") or 1.0); bgc = D.cfg.get("bg")
    pre = p.get("pre", D.cfg.get("pre", "")); grade = p.get("grade", D.cfg.get("grade")); smooth = p.get("smooth", "auto")
    rw = float(p.get("rewind_dur", 0.35)) if p.get("rewind", True) else 0.0
    i = D.uid("rp"); T = t; fps = D.fps; starts = []
    for k, ps in enumerate(passes):
        if T >= D.total - 0.15:
            print(f"[shortdevices] replay at {t:.2f}s: pass {k + 1}+ dropped (the short ends at {D.total:.2f}s)"); break
        fr = float(ps.get("from", a0)); to = float(ps.get("to", a0 + span)); spd = max(0.1, float(ps.get("speed", 1.0)))
        hold = float(ps.get("hold", 0)); z = max(1.0, float(ps.get("zoom", 1.0)))
        if ps.get("until") is not None:                  # the pass (+ its hold) ends exactly on a word / time: its speed follows
            tu = _when_after(D, ps["until"], T + 0.3) - (rw if k < len(passes) - 1 else 0.0)
            if tu <= T + hold + 0.2:
                print(f"[shortdevices] WARNING replay pass {k + 1}: \"until\": {ps['until']!r} is at {tu:.2f}s, before this pass starts "
                      f"({T:.2f}s) - a word said earlier too? use \"{ps['until']}#2\"")
            spd = round(min(1.5, max(0.2, (to - fr) / max(0.2, tu - T - hold))), 4)
            if not 0.25 <= spd <= 1.2:
                print(f"[shortdevices] replay pass {k + 1}: speed {spd} to end on {ps['until']!r} - widen / narrow its from-to window")
        fx, fy = ps.get("focus", [ax + aw / 2, ay + ah / 2])
        zw, zh = int(round(aw * z / 2)) * 2, int(round(ah * z / 2)) * 2
        ox = min(max((fx - ax) * z - aw / 2, 0), zw - aw); oy = min(max((fy - ay) * z - ah / 2, 0), zh - ah)   # focus -> the centre
        L = (to - fr) / spd
        Lt = min(L + hold, D.total - T)
        rel = _replay_media(D, src, fr, to, spd, hold, z, (int(ox), int(oy)), fit, p.get("x", 0.5), p.get("y", 0.5), pre, ps.get("smooth", smooth), grade,
                            ps.get("grey", bool(hold)), aw, ah, fps, scale=p.get("scale", 1.0), aspect=aspect, bg=bgc)
        _rp_video(D, f"{i}p{k}", rel, T, Lt)
        starts.append(T)
        if hold > 0 and L < Lt:                          # the decisive frame: shutter + a small push
            D.js.append(f'tl.fromTo("#{i}p{k} video",{{scale:1}},{{scale:1.05,duration:{Lt - L:.3f},ease:"sine.out"}},{T + L:.3f});')
            SS.flash(D, T + L, 0.16, 0.5); _sfx(D, T + L, "shutter", 0.25); _mark(D, T + L)
        if ps.get("tag"):                                # small pass label ("REPLAY 0.5x") - optional, the references show none
            _pass_tag(D, T, Lt, ps["tag"])
        end = T + Lt
        for mk in ps.get("marks") or ([ps["mark"]] if ps.get("mark") else []):
            typ, mt0, mdur, kw = _map_mark(mk, T, fr, spd, z, ox, oy, ax, ay, end)
            fn = SS.DEVICES.get(typ)
            if not fn or mdur < 0.1:
                print(f"[shortdevices] replay mark {typ!r} skipped" + ("" if fn else " (unknown device)")); continue
            fn(D, t=mt0, dur=mdur, **kw)
        T = end
        if rw and k < len(passes) - 1 and T < D.total - rw - 0.2:   # rewind into the next pass
            rr = _replay_media(D, src, fr, to, 1.0, 0, 1.0, (0, 0), fit, p.get("x", 0.5), p.get("y", 0.5), pre, smooth, grade, False, aw, ah, fps,
                               rewind=rw, scale=p.get("scale", 1.0), aspect=aspect, bg=bgc)
            _rp_video(D, f"{i}r{k}", rr, T, rw, z=21)
            D.els.append(f'<div class="clip" data-start="{T:.3f}" data-duration="{rw:.3f}" data-track-index="{_trk(D)}" style="{D.box_css()};z-index:22;'
                         f'pointer-events:none;background:repeating-linear-gradient(0deg,rgba(255,255,255,.07) 0 2px,transparent 2px 6px)">'
                         f'<svg width="96" height="60" viewBox="0 0 96 60" style="position:absolute;left:40px;top:40px;filter:drop-shadow(0 3px 6px '
                         f'rgba(0,0,0,.6))"><path d="M46 6 L6 30 L46 54 Z M90 6 L50 30 L90 54 Z" fill="#fff"/></svg></div>')
            _sfx(D, T - 0.05, "whip", 0.16); _mark(D, T)
            T += rw
    _mark(D, *starts, T)
    print(f"[shortdevices] replay {os.path.basename(src)} {a0:.2f}+{span:.2f}s at {t:.2f}s: {len(starts)} passes, ends {T:.2f}s")
    return T


def _pass_tag(D, t, dur, text):
    ax, ay, aw, ah = area(D)
    i = D.uid("pt")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{ax + 36}px;'
                 f'top:{ay + 36}px;z-index:26"><span style="display:inline-block;background:rgba(0,0,0,.72);color:#fff;font-family:SDBold;'
                 f'font-weight:800;font-size:30px;letter-spacing:.08em;padding:8px 18px;border-radius:10px">{esc(str(text).upper())}</span></div>')
    D.js.append(f'tl.fromTo("#{i}",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.25,ease:"expo.out"}},{t:.3f});')


# ================================================================ 3. trajectory (dashed curve drawn along points)
def _curve(pts, via=None, per=28):
    """[(x, y)] samples of a quadratic Bezier (2 points + via) or a Catmull-Rom spline through the points + the SVG path d +
    the sample index of every input point"""
    if via is not None and len(pts) == 2:
        (x0, y0), (x1, y1) = pts; cx, cy = via
        S = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1)
             for u in [k / 80 for k in range(81)]]
        return S, f"M{x0:.1f},{y0:.1f} Q{cx:.1f},{cy:.1f} {x1:.1f},{y1:.1f}", [0, 80]
    Q = [pts[0]] + list(pts) + [pts[-1]]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"; S = [tuple(pts[0])]; idx = [0]
    for k in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[k - 1], Q[k], Q[k + 1], Q[k + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6); c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        for j in range(1, per + 1):
            u = j / per; a, b, c, e = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
            S.append((a * p1[0] + b * c1[0] + c * c2[0] + e * p2[0], a * p1[1] + b * c1[1] + c * c2[1] + e * p2[1]))
        idx.append(len(S) - 1)
    return S, d, idx


def trajectory(D, t, dur=1.6, points=None, via=None, color="#FFFFFF", width=8, dash=(22, 14), head=True, ball=False, draw=0.6,
               glow=False, ease="sine.inOut", **p):
    """the ball / run path: a dashed curve that draws itself (from -> via -> to, or through "points"; [[t, x, y], ...] points = the tip
    reaches each point at its time, synced with the footage), arrowhead riding the tip, black 30 % shadow, soft swoosh"""
    dur = _cap_total(D, t, _dur(D, "trajectory", t, dur, 1.6))
    if p.get("from") and p.get("to"):
        pts, timed = [p["from"], p["to"]], None
    else:
        raw_pts = points or []
        if raw_pts and len(raw_pts[0]) == 3:
            timed = [_when(D, q[0], t) for q in raw_pts]; pts = [(float(q[1]), float(q[2])) for q in raw_pts]
        else:
            timed = None; pts = [(float(q[0]), float(q[1])) for q in raw_pts]
        via = None
    if len(pts) < 2:
        print("[shortdevices] trajectory needs from/to or 2+ points"); return
    S, d, idx = _curve([tuple(map(float, q)) for q in pts], via)
    cum = [0.0]
    for (x0, y0), (x1, y1) in zip(S, S[1:]):
        cum.append(cum[-1] + math.hypot(x1 - x0, y1 - y0))
    L = cum[-1] or 1.0
    samp = []
    for k, (x, y) in enumerate(S):
        k2 = min(k, len(S) - 1); k1 = max(0, k2 - 1) if k2 else 0; k3 = min(len(S) - 1, k2 + 1)
        ang = math.degrees(math.atan2(S[k3][1] - S[k1][1], S[k3][0] - S[k1][0]))
        samp.append([round(cum[k] / L, 5), round(x, 1), round(y, 1), round(ang, 1)])
    i = D.uid("tj"); _jslib(D)
    da = f'stroke-dasharray="{dash[0]} {dash[1]}"' if dash else ""
    sh = f"filter:drop-shadow(0 0 10px {color})" if glow else ""
    hd = (f'<g class="th" style="opacity:0"><path d="M6 0 L-26 -17 L-18 0 L-26 17 Z" fill="{color}" stroke="rgba(0,0,0,.45)" stroke-width="3" '
          f'stroke-linejoin="round"/></g>') if head else ""
    bl = '<circle class="tb" r="13" fill="#fff" stroke="#000" stroke-width="3" style="opacity:0"/>' if ball else ""
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;top:0;width:{W}px;'
                 f'height:{H}px;z-index:23;pointer-events:none"><svg class="tsv" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="position:absolute;'
                 f'left:0;top:0;overflow:visible;{sh}"><defs><mask id="{i}m" maskUnits="userSpaceOnUse" x="-200" y="-200" width="{W + 400}" '
                 f'height="{H + 400}"><path class="tm" d="{d}" fill="none" stroke="#fff" stroke-width="{width + 16}" pathLength="1" '
                 f'stroke-dasharray="1 3" stroke-dashoffset="1"/></mask></defs><g mask="url(#{i}m)"><path d="{d}" fill="none" stroke="rgba(0,0,0,.3)" '
                 f'stroke-width="{width + 4}" stroke-linecap="round" {da} transform="translate(3,4)"/><path d="{d}" fill="none" stroke="{color}" '
                 f'stroke-width="{width}" stroke-linecap="round" {da}/></g>{hd}{bl}</svg></div>')
    if timed:
        fk = [[round(timed[j], 3), samp[idx[j]][0]] for j in range(len(pts))]
        t0, t1 = fk[0][0], fk[-1][0]
        fexpr = f"SDI({json.dumps(fk)},tt)"
    else:
        t0, t1 = t, t + max(0.25, draw * dur)
        e = {"none": "u", "linear": "u", "sine.inOut": "(0.5-0.5*Math.cos(Math.PI*u))", "power2.out": "(1-(1-u)*(1-u))"}.get(ease, "u")
        fexpr = f"(function(u){{return {e};}})(Math.min(1,Math.max(0,(tt-{t0:.3f})/{t1 - t0:.3f})))"
    t0 = max(t0, t)
    body = (f'var f=Math.min(1,Math.max(0,{fexpr}));var r=document.querySelector("#{i}");'
            f'r.querySelector(".tm").setAttribute("stroke-dashoffset",(1-f).toFixed(5));'
            f'var q=SDP({json.dumps(samp)},f);var h=r.querySelector(".th");if(h){{h.style.opacity=f>0.02?1:0;'
            f'h.setAttribute("transform","translate("+q[0]+","+q[1]+") rotate("+q[2]+")");}}'
            f'var b=r.querySelector(".tb");if(b){{b.style.opacity=(f>0.0&&f<0.999)?1:0;b.setAttribute("cx",q[0]);b.setAttribute("cy",q[1]);}}')
    _driver(D, t0, max(0.05, min(t1, t + dur) - t0), body)
    D.js.append(f'tl.to("#{i} .tsv",{{opacity:0,duration:0.2,ease:"power2.in"}},{t + dur - 0.2:.3f});')
    _sfx(D, t0, "swoosh", 0.12)


# ================================================================ 4. player tag + ring following a path
def tag(D, t, dur=3.0, text="", x=540, y=900, path=None, color=CYAN, style="glow", pointer="down", ring=True, r=60, face=None, size=46,
        gap=22, ring_style="circle", dash=False, ring_color=None, smooth=True, **p):
    """a player's name tag (1 word) above a ring that follows him: path = [[t, x, y], ...] of the player's centre (from `track`)"""
    dur = _dur(D, "tag", t, dur, 3.0)
    if not p.get("_cross") and not _raw(D, "tag", t).get("cross"):
        dur = min(dur, _shot_end(D, t) - t)
    dur = _cap_total(D, t, dur)
    path = _resolve_path(D, path) if path else None
    if path:
        path = _smooth(path) if smooth else path
        x, y = path[0][1], path[0][2]
    i = D.uid("tg"); rc = ring_color or color
    if len(str(text).split()) > 2:
        print(f"[shortdevices] tag \"{text}\": name tags are 1 word in the references (a surname, REF.)")
    rg = ""
    if ring and ring_style != "none":
        da = 'stroke-dasharray="18 12"' if dash else ""
        if ring_style == "floor":                        # FIFA-style ellipse on the grass at the feet
            sz = 2 * r + 30
            rg = (f'<svg class="tgr" width="{sz}" height="{sz}" style="position:absolute;left:{-sz / 2}px;top:{r * 0.9 - sz / 2:.0f}px;overflow:visible">'
                  f'<ellipse cx="{sz / 2}" cy="{sz / 2}" rx="{r}" ry="{r * 0.32:.0f}" fill="{rc}33" stroke="{rc}" stroke-width="6" {da}/></svg>')
        else:
            sz = 2 * r + 30
            rg = (f'<svg class="tgr" width="{sz}" height="{sz}" style="position:absolute;left:{-sz / 2}px;top:{-sz / 2}px;overflow:visible;'
                  f'filter:drop-shadow(0 0 6px rgba(0,0,0,.6))"><circle cx="{sz / 2}" cy="{sz / 2}" r="{r}" fill="none" stroke="#000" stroke-opacity=".35" '
                  f'stroke-width="11" {da}/><circle cx="{sz / 2}" cy="{sz / 2}" r="{r}" fill="none" stroke="{rc}" stroke-width="6" {da}/></svg>')
    st = {"glow": f"color:{color};-webkit-text-stroke:2px rgba(0,0,0,.6);paint-order:stroke fill;text-shadow:0 0 10px {color}cc,0 0 26px {color}77,0 3px 6px rgba(0,0,0,.85);",
          "box": f"color:{color if color != CYAN else YELLOW};background:rgba(0,0,0,.84);padding:6px 16px 8px;border-radius:8px;",
          "plain": "color:#fff;-webkit-text-stroke:8px #000;paint-order:stroke fill;text-shadow:0 4px 10px rgba(0,0,0,.6);"}.get(style, "")
    fc = ""
    if face:
        ff = _file(D, face)
        if ff:
            fc = (f'<img src="{D.media(ff)}" style="display:block;margin:0 auto 6px;width:92px;height:92px;border-radius:50%;object-fit:cover;'
                  f'border:4px solid {color};box-shadow:0 4px 12px rgba(0,0,0,.6)">')
    pt = (f'<div style="width:0;height:0;margin:4px auto 0;border-left:13px solid transparent;border-right:13px solid transparent;'
          f'border-top:15px solid {color};filter:drop-shadow(0 2px 3px rgba(0,0,0,.7))"></div>') if pointer == "down" else ""
    lift = (r if ring and ring_style != "floor" else 0) + gap
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;width:0;'
                 f'height:0;z-index:25"><div class="tgi" style="position:absolute;left:0;top:0">{rg}<div style="position:absolute;left:0;top:{-lift}px;'
                 f'transform:translate(-50%,-100%);text-align:center;white-space:nowrap">{fc}<span style="display:inline-block;font-family:STxt;'
                 f'font-weight:900;font-size:{size}px;line-height:1;text-transform:uppercase;letter-spacing:.02em;{st}">{esc(text)}</span>{pt}</div></div></div>')
    D.js.append(f'tl.fromTo("#{i} .tgi",{{scale:1.3,opacity:0,filter:"blur(8px)"}},{{scale:1,opacity:1,filter:"blur(0px)",duration:0.2,'
                f'ease:"power2.out"}},{t:.3f});')
    if dash and ring:
        D.js.append(f'tl.fromTo("#{i} .tgr",{{rotation:0}},{{rotation:120,duration:{dur:.3f},ease:"none"}},{t:.3f});')
    if path:
        _follow(D, f"#{i}", [q for q in path if q[0] <= t + dur + 0.2])
    D.js.append(f'tl.to("#{i} .tgi",{{opacity:0,scale:0.85,duration:0.15,ease:"power2.in"}},{t + dur - 0.15:.3f});')
    _sfx(D, t, "click", 0.14)


# ================================================================ 5. text styles: tag / caption / typing / quote
VSTYLES = ("tag", "caption", "bar", "typing", "quote", "glow")


def vtext(D, t, dur=2.0, text="", style="caption", x=None, y=None, color=None, key=None, cps=None, path=None, anim=None, size=None,
          stars=False, upper=True, label=None, typed=None, **p):
    """the silent-shorts text styles: tag = 1 coloured glowing word (blurs in, may follow a path); caption = 2-5 words on a black
    strip, italic heavy caps, typed in ~0.5 s, held 1.5-3 s; typing = letters typed at 20-40 /s, centre claim with a *coloured* part;
    quote = yellow glow caps in curly quotes (+ optional small label "FANS:"). "|" = line break, *word* = key colour."""
    style = {"bar": "caption", "glow": "tag"}.get(style, style)
    dur = _cap_total(D, t, _dur(D, "vtext", t, dur, {"tag": 3.0, "caption": 2.2, "typing": 2.4, "quote": 2.0}.get(style, 2.0)))
    ax, ay, aw, ah = area(D)
    text = str(text); words = len(re.sub(r"[*|]", " ", text).split())
    if style == "tag" and words > 1:
        print(f"[shortdevices] vtext tag \"{text}\": a tag is ONE word")
    if style == "caption":
        if not 2 <= words <= 5:
            print(f"[shortdevices] vtext caption \"{text}\": captions read best at 2-5 words ({words})")
        if not 1.5 <= dur <= 3.05 and not p.get("hold"):
            print(f"[shortdevices] vtext caption \"{text}\": held {dur:.1f}s (the references hold 1.5-3 s; \"hold\": true for a suspense line)")
    i = D.uid("vt")
    if upper:
        text = text.upper()
    if style == "quote":                                # curly quotes around the whole line
        text = "“" + text + "”"
    key = key or {"tag": CYAN, "caption": YELLOW, "typing": GREEN, "quote": YELLOW}.get(style, YELLOW)
    typed = typed if typed is not None else style in ("caption", "typing")
    if style == "typing":
        cps = max(20.0, min(40.0, float(cps or 30)))
    elif style == "caption":
        n_ch = len(re.sub(r"[*|]", "", text))
        cps = float(cps) if cps else max(25.0, min(60.0, n_ch / 0.5))
    pid = tfx_id(D, anim) if anim else None
    if pid:
        typed = False
    lines = text.split("|")
    n = 0; rows = ""
    deco = ('<span style="color:#fff;opacity:.9">*</span>' if stars else "")      # decorative asterisks (*CLAIM*), 6 of 8 channels
    for li, ln in enumerate(lines):
        spans = ""
        for chunk, col in _markup(ln, key):
            c = f"color:{col};" if col else ""
            if style == "tag" and col is None:
                c = f"color:{color or key};"
            if typed:
                for wd in re.split(r"(\s+)", chunk):
                    if not wd:
                        continue
                    if wd.isspace():
                        spans += '<span class="tc" style="opacity:0"> </span>'; n += 1; continue
                    spans += f'<span style="{c}white-space:nowrap">' + "".join(f'<span class="tc" style="opacity:0">{esc(ch)}</span>' for ch in wd) + "</span>"
                    n += len(wd)
            else:
                spans += f'<span style="{c}">{esc(chunk)}</span>'
        rows += (f'<div class="vl">{deco}{spans}{deco}</div>')
    if pid:                                             # studio/textfx.py animates the words: its .ksfx markup replaces our spans
        rows = textfx_markup(D, pid, text, f"{i}x", size or {"tag": 56, "caption": 54, "quote": 76}.get(style, 74),
                             color or ("#fff" if style in ("caption", "typing") else key), key, "SCard" if style == "caption" else "STxt")
    if style == "tag":
        col = color or key
        fs = size or 56
        css = (f"font-family:STxt;font-weight:900;font-size:{fs}px;line-height:1.05;letter-spacing:.02em;color:{col};-webkit-text-stroke:2px rgba(0,0,0,.55);"
               f"paint-order:stroke fill;text-shadow:0 0 12px {col}cc,0 0 30px {col}66,0 3px 8px rgba(0,0,0,.85)")
        x = ax + aw / 2 if x is None else x; y = ay + ah * 0.3 if y is None else y
        inner = f'<div class="vti" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%);white-space:nowrap;text-align:center;{css}">{rows}</div>'
        box_css = f"left:{x}px;top:{y}px;width:0;height:0"
    elif style == "caption":
        fs = size or 54
        x = ax + aw / 2 if x is None else x; y = ay + ah * 0.8 if y is None else y
        css = (f"display:inline-block;min-width:{aw * 0.62:.0f}px;max-width:{aw * 0.9:.0f}px;background:#000;padding:12px 28px 14px;font-family:SCard;"
               f"font-weight:900;font-size:{fs}px;line-height:1.08;color:{color or '#fff'};letter-spacing:.01em;box-shadow:0 10px 30px rgba(0,0,0,.4)")
        inner = f'<div class="vti" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%);text-align:center;{css}">{rows}</div>'
        box_css = f"left:{x}px;top:{y}px;width:0;height:0"
    elif style == "quote":
        fs = size or 76
        x = ax + aw / 2 if x is None else x; y = ay + ah * 0.6 if y is None else y
        col = color or key
        lab = (f'<div style="font-family:SDBold;font-weight:800;font-size:30px;color:#fff;letter-spacing:.12em;margin-bottom:8px;'
               f'text-shadow:0 2px 6px rgba(0,0,0,.8)">{esc(str(label).upper())}</div>') if label else ""
        css = (f"font-family:STxt;font-weight:900;font-size:{fs}px;line-height:1.05;color:{col};-webkit-text-stroke:3px rgba(0,0,0,.5);paint-order:stroke fill;"
               f"text-shadow:0 0 14px {col}aa,0 0 34px {col}55,0 4px 10px rgba(0,0,0,.8)")
        inner =f'<div class="vti" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%);text-align:center;width:{aw - 80}px">{lab}<div style="{css}">{rows}</div></div>'
        box_css = f"left:{x}px;top:{y}px;width:0;height:0"
    else:                                               # typing
        fs = size or 74
        x = ax + aw / 2 if x is None else x; y = ay + ah * 0.42 if y is None else y
        css = (f"font-family:STxt;font-weight:900;font-size:{fs}px;line-height:1.1;color:{color or '#fff'};-webkit-text-stroke:10px #000;"
               f"paint-order:stroke fill;text-shadow:0 6px 16px rgba(0,0,0,.6)")
        inner = f'<div class="vti" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%);text-align:center;width:{aw - 80}px;{css}">{rows}</div>'
        box_css = f"left:{x}px;top:{y}px;width:0;height:0"
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="{box_css};z-index:27">{inner}</div>')
    if pid:
        textfx_play(D, pid, f"{i}x", t, dur)
        _sfx(D, t, "pop", 0.12)
    elif style == "tag":
        D.js.append(f'tl.fromTo("#{i} .vti",{{scale:1.3,opacity:0,filter:"blur(8px)"}},{{scale:1,opacity:1,filter:"blur(0px)",duration:0.2,ease:"power2.out"}},{t:.3f});')
        _sfx(D, t, "click", 0.12)
    elif style == "quote":
        D.js.append(f'tl.fromTo("#{i} .vti",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:0.12,ease:"power3.out"}},{t:.3f});')
        _sfx(D, t, "pop", 0.16)
    else:
        if style == "caption":
            D.js.append(f'tl.fromTo("#{i} .vti",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.18,ease:"expo.out"}},{t:.3f});')
        if typed and n:
            step = 1.0 / cps
            D.js.append(f'(function(){{var c=document.querySelectorAll("#{i} .tc");c.forEach(function(e,k){{tl.set(e,{{opacity:1}},{t + 0.05:.3f}+k*{step:.4f});}});}})();')
            _sfx(D, t, "type", 0.12)
    if path:
        _follow(D, f"#{i}", _smooth(_resolve_path(D, path)), (x, y))
    D.js.append(f'tl.to("#{i} .vti",{{opacity:0,duration:0.14,ease:"power2.in"}},{t + dur - 0.14:.3f});')


# ================================================================ 6. red / green flash
TINTS = {"red": (RED, 0.3, 0.55, "impact"), "green": (GREEN, 0.5, 0.45, "ding"), "white": ("#FFFFFF", 0.22, 0.85, "whoosh"),
         "purple": ("#9B4DFF", 0.5, 0.45, None), "blue": ("#2F7BFF", 0.45, 0.45, None), "gold": ("#FFC83D", 0.5, 0.42, "ding")}


def tint(D, t, dur=None, color="red", strength=None, sound=True, **p):
    """colour flash on the picture: red 0.3 s = mistake / fail, green 0.5 s = goal / success / chosen (white = act change);
    "sfx": "goal" | "miss" | "foul" | <any kind> = that sound instead (layered kinds: shortstyles.SFX_LAYERS)"""
    sound = p.get("sfx", sound)
    c, d0, s0, snd = TINTS.get(color, (color, 0.4, 0.5, None))
    dur = _cap_total(D, t, _dur(D, "tint", t, dur or d0, d0)); s = float(strength or s0)
    ax, ay, aw, ah = area(D); i = D.uid("tn")
    blend = "normal" if c.upper() == "#FFFFFF" else "color"
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{ax}px;top:{ay}px;'
                 f'width:{aw}px;height:{ah}px;z-index:29;pointer-events:none;opacity:0"><div style="position:absolute;inset:0;background:{c};'
                 f'mix-blend-mode:{blend}"></div><div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 35%,{c} 120%);'
                 f'mix-blend-mode:screen;opacity:.55"></div></div>')
    D.js.append(f'tl.fromTo("#{i}",{{opacity:0}},{{opacity:{s},duration:0.04,ease:"power1.out"}},{t:.3f});'
                f'tl.to("#{i}",{{opacity:0,duration:{dur * 0.6:.3f},ease:"power2.in"}},{t + dur * 0.4:.3f});')
    _mark(D, t)
    if isinstance(sound, str):                          # "sfx" kind / layered kind ("goal" = kick -> net -> crowd roar, "miss", "foul")
        SS.layered(D, t, sound, 0.22)
    elif sound and snd:
        _sfx(D, t, snd, 0.15)


# ================================================================ 7. live meter riding a subject
METER_KIND = {"height": {"unit": "M", "dec": 2, "line": True, "pill": None},
              "speed": {"unit": "KM/H", "dec": 0, "line": False, "pill": "SPEED"},
              "stat": {"unit": "", "dec": 0, "line": False, "pill": None}}


def meter(D, t, dur=2.0, kind="height", base=None, path=None, x=540, y=900, keys=None, value=None, unit=None, dec=None, color=YELLOW,
          pill=None, hud=None, step=0.25, per_px=None, final=True, size=58, prefix="", side=None, **p):
    """a measured number riding the subject: height = a line from the ground (base [x, y]) to the tracked top with the value on its top;
    speed = red SPEED pill + yellow number riding the ball; stat = number + label. Values step every `step` s (a measured reading,
    not a smooth roll): keys [[t, v], ...] (t = output seconds or a word), or per_px (value per pixel of height above base), or value"""
    kd = METER_KIND.get(kind, METER_KIND["stat"])
    unit = kd["unit"] if unit is None else unit; dec = kd["dec"] if dec is None else int(dec); pill = kd["pill"] if pill is None else pill
    dur = _dur(D, "meter", t, dur, 2.0)
    if not p.get("_cross") and not _raw(D, "meter", t).get("cross"):
        dur = min(dur, _shot_end(D, t) - t)
    dur = _cap_total(D, t, dur)
    path = _resolve_path(D, path) if path else [[t, float(x), float(y)]]
    path = _smooth(path)
    if base is None and kd["line"]:
        base = [path[0][1], max(q[2] for q in path) + 200]
    if keys:
        K = [[round(_when(D, a, t), 3), float(v)] for a, v in keys]
    elif per_px and base:
        K = [[round(q[0], 3), round((base[1] - q[2]) * float(per_px), 4)] for q in path]
    elif value is not None:
        K = [[round(t + 0.1, 3), 0.0], [round(t + max(0.4, dur * 0.6), 3), float(value)]]
    else:
        K = [[t, 0.0]]
    i = D.uid("mt"); _jslib(D)
    ax, ay, aw, ah = area(D)
    if side is None:
        side = "left" if max(q[1] for q in path) > ax + aw - 300 else "right"
    num_css = (f"font-family:STxt;font-weight:900;font-size:{size}px;line-height:1;color:{'#fff' if kind == 'height' else color};"
               f"-webkit-text-stroke:8px #000;paint-order:stroke fill;text-shadow:0 4px 12px rgba(0,0,0,.65);white-space:nowrap")
    pl = (f'<div style="display:inline-block;background:#E53935;color:#fff;font-family:SDBold;font-weight:800;font-size:{size * 0.46:.0f}px;'
          f'letter-spacing:.08em;padding:5px 14px;border-radius:8px;margin-bottom:6px">{esc(pill)}</div><br>') if pill else ""
    pos = f"left:18px" if side == "right" else "right:18px;text-align:right"
    v0 = K[0][1]
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{path[0][1]}px;'
                 f'top:{path[0][2]}px;width:0;height:0;z-index:26"><div class="mti" style="position:absolute;{pos};bottom:-{size * 0.35:.0f}px">{pl}'
                 f'<span style="{num_css}">{esc(prefix)}<span class="mv">{v0:.{dec}f}</span><span style="font-size:.56em;margin-left:.08em">{esc(unit)}</span>'
                 f'</span></div></div>')
    if kd["line"] and base:
        bx, by = float(base[0]), float(base[1])
        x0, Lm = path[0][1], max(1.0, max(by - q[2] for q in path))
        D.els.append(f'<div id="{i}l" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x0 - 3:.1f}px;'
                     f'top:{by - Lm:.1f}px;width:6px;height:{Lm:.1f}px;background:{color};z-index:25;transform-origin:50% 100%;'
                     f'transform:scaleY({max(0.0, by - path[0][2]) / Lm:.4f});box-shadow:0 0 10px {color}aa,0 0 0 1px rgba(0,0,0,.35)"></div>'
                     f'<div id="{i}b" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{bx - 34:.1f}px;'
                     f'top:{by - 3:.1f}px;width:68px;height:6px;background:{color};z-index:25;box-shadow:0 0 8px {color}aa"></div>')
        for (t0, xa, ya), (t1, xb, yb) in zip(path, path[1:]):
            D.js.append(f'tl.fromTo("#{i}l",{{x:{xa - x0:.1f},scaleY:{max(0.0, by - ya) / Lm:.4f}}},{{x:{xb - x0:.1f},scaleY:{max(0.0, by - yb) / Lm:.4f},'
                        f'duration:{max(t1 - t0, 0.02):.3f},ease:"none"}},{t0:.3f});')
        D.js.append(f'tl.fromTo("#{i}l",{{opacity:0}},{{opacity:1,duration:0.15,ease:"power2.out"}},{t:.3f});')
        D.js.append(f'tl.to(["#{i}l","#{i}b"],{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')
    if len(path) > 1:
        _follow(D, f"#{i}", path)
    _driver(D, t, dur, f'var s=Math.floor((tt-{t:.3f})/{step}+1e-6)*{step}+{t:.3f};document.querySelector("#{i} .mv").textContent='
                       f'SDI({json.dumps(K)},s).toFixed({dec});')
    D.js.append(f'tl.fromTo("#{i} .mti",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.2,ease:"expo.out"}},{t:.3f});')
    if final and len(K) > 1 and K[-1][0] < t + dur - 0.1:
        tf = K[-1][0]
        D.js.append(f'tl.to("#{i} .mti span",{{color:"{color}",duration:0.05}},{tf:.3f});'
                    f'tl.fromTo("#{i} .mti",{{scale:1.3}},{{scale:1.1,duration:0.3,ease:"back.out(2)"}},{tf:.3f});')
        _sfx(D, tf, "ding", 0.16)
    if hud:
        hi = D.uid("hd")
        D.els.append(f'<div id="{hi}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{ax + 40}px;'
                     f'top:{ay + 40 + (110 if not ay else 0)}px;z-index:26"><span style="display:inline-flex;align-items:center;gap:12px;'
                     f'background:rgba(0,0,0,.72);color:#fff;font-family:SDBold;font-weight:800;font-size:30px;letter-spacing:.08em;padding:9px 20px;'
                     f'border-radius:999px;border:2px solid {color}"><span style="width:14px;height:14px;border-radius:50%;background:{color};'
                     f'box-shadow:0 0 8px {color}"></span>{esc(str(hud).upper())}</span></div>')
        D.js.append(f'tl.fromTo("#{hi}",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.3,ease:"expo.out"}},{t:.3f});'
                    f'tl.to("#{hi}",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')
    D.js.append(f'tl.to("#{i} .mti",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')
    _sfx(D, t, "type", 0.1)


# ================================================================ 8. choice board + versus split
def _media_box(D, opt, w, h, t, dur, uid, k):
    """the picture of an option / a side: video ("src" + "in"), photo ("img"), emoji or a colour, as inner HTML of a w x h box"""
    bg = opt.get("color", "#1d2340")
    if opt.get("src"):
        rel = D.place({"src": opt["src"], "in": float(opt.get("in", 0)), "dur": dur, "lock": True, "fit": opt.get("fit", "cover"),
                       "x": opt.get("x", 0.5), "y": opt.get("y", 0.5), "pre": opt.get("pre", "")}, k, f"{uid}m{k}", w=int(w) // 2 * 2, h=int(h) // 2 * 2)
        return (f'<video id="{uid}m{k}v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" muted playsinline src="{rel}" data-volume="0" '
                f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>')
    if opt.get("img"):
        f = _file(D, opt["img"])
        if f:
            return f'<img src="{D.media(f)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:{opt.get("pos", "50% 30%")}">'
    inner = ""
    if opt.get("emoji"):
        f = SS._twemoji(opt["emoji"]); s = min(w, h) * 0.52
        inner = (f'<img src="{D.media(f)}" style="position:absolute;left:50%;top:44%;width:{s:.0f}px;height:{s:.0f}px;transform:translate(-50%,-50%);'
                 f'filter:drop-shadow(0 10px 16px rgba(0,0,0,.45))">') if f else ""
    elif opt.get("crest") or opt.get("flag"):
        inner = f'<div style="position:absolute;left:50%;top:44%;transform:translate(-50%,-50%)">{_icon_html(D, opt, min(w, h) * 0.5, f"{uid}k{k}")}</div>'
    return (f'<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 35%,{bg} 0%,#0b0d18 100%)"></div>{inner}')


def choice(D, t, dur=4.0, options=None, a=None, b=None, question=None, pick=None, pick_t=None, pick_at=None, frame="#E04AFF", y=None, h=None,
           timer=None, label_color=GREEN, hide_caps=False, **_):
    """2-4 framed option cards (+ a typed question "A *OR* B"); viewer-picks format: an optional timer bar, then the pick: the chosen
    card fills green 0.25 s and blinks twice (ding), the others dim. Options: {"label", "img" | "src"+"in" | "emoji" | "crest" | "flag", "color"}"""
    opts = list(options or [o for o in (a, b) if o])[:4]
    if len(opts) < 2:
        print("[shortdevices] choice needs 2-4 options"); return
    dur = _cap_total(D, t, _dur(D, "choice", t, dur, 4.0))
    ax, ay, aw, ah = area(D); n = len(opts); i = D.uid("ch")
    y0 = y if y is not None else ay + (40 if ay else 150)
    hh = h or min(780, ah * 0.48)
    gap = aw * 0.04
    if n == 4:
        cw, chh = aw * 0.44, (hh - gap) / 2; cells = [(aw * 0.04 + (k % 2) * (cw + gap), (k // 2) * (chh + gap)) for k in range(4)]
    else:
        cw = aw * (0.44 if n == 2 else 0.29); g = (aw - n * cw) / (n + 1); chh = hh
        cells = [(g + k * (cw + g), 0) for k in range(n)]
    lab_fs = 40 if n == 2 else 30
    cards = ""
    for k, (o, (cx, cy)) in enumerate(zip(opts, cells)):
        med = _media_box(D, o, cw - 16, chh - 16, t, dur, i, k)
        cards += (f'<div class="cc cc{k}" style="position:absolute;left:{ax + cx:.0f}px;top:{y0 + cy:.0f}px;width:{cw:.0f}px;height:{chh:.0f}px;'
                  f'border-radius:26px;border:8px solid {frame};box-shadow:0 0 22px {frame},0 0 60px {frame}88,0 18px 40px rgba(0,0,0,.5);overflow:hidden;'
                  f'background:#0b0d18">{med}<div style="position:absolute;left:0;right:0;bottom:0;padding:14px 10px 16px;background:linear-gradient(0deg,'
                  f'rgba(0,0,0,.88),rgba(0,0,0,.7));text-align:center;font-family:STxt;font-weight:900;font-size:{lab_fs}px;line-height:1.05;'
                  f'color:{label_color};text-transform:uppercase;letter-spacing:.02em">{esc(o.get("label", ""))}</div>'
                  f'<div class="cf" style="position:absolute;inset:0;background:{GREEN};opacity:0"></div></div>')
    qy = y0 + hh + 74
    qh = ""
    if question:
        spans = ""; nq = 0
        for chunk, col in _markup(str(question).upper(), GREEN):
            c = f"color:{col};" if col else ""
            spans += f'<span style="{c}">' + "".join(f'<span class="qc" style="opacity:0">{esc(ch)}</span>' for ch in chunk) + "</span>"
            nq += len(chunk)
        qh = (f'<div style="position:absolute;left:{ax + 40}px;width:{aw - 80}px;top:{qy:.0f}px;transform:translateY(-50%);text-align:center;font-family:STxt;'
              f'font-weight:900;font-size:66px;line-height:1.05;color:#fff;-webkit-text-stroke:9px #000;paint-order:stroke fill;'
              f'text-shadow:0 6px 16px rgba(0,0,0,.6)">{spans}</div>')
    tm = ""
    if timer:
        tm = (f'<div style="position:absolute;left:{ax + aw * 0.2:.0f}px;width:{aw * 0.6:.0f}px;top:{qy + 70:.0f}px;height:14px;border-radius:7px;'
              f'background:rgba(255,255,255,.25);overflow:hidden"><div class="tmb" style="position:absolute;inset:0;background:{GREEN};'
              f'transform-origin:0 50%"></div></div>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="inset:0;z-index:28;pointer-events:none">'
                 f'{cards}{qh}{tm}</div>')
    for k in range(n):
        D.js.append(f'tl.fromTo("#{i} .cc{k}",{{opacity:0,y:40,scale:0.9}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"expo.out"}},{t + 0.08 * k:.3f});')
    _sfx(D, t, "whoosh", 0.14)
    tq = t + 0.08 * n + 0.15
    if question:
        D.js.append(f'(function(){{var c=document.querySelectorAll("#{i} .qc");c.forEach(function(e,k){{tl.set(e,{{opacity:1}},{tq:.3f}+k*0.033);}});}})();')
        _sfx(D, tq, "type", 0.12)
    if timer:
        D.js.append(f'tl.fromTo("#{i} .tmb",{{scaleX:1}},{{scaleX:0,duration:{float(timer):.3f},ease:"none"}},{tq + 0.4:.3f});')
    tp = (t + float(pick_t)) if pick_t is not None else (_when(D, pick_at) if pick_at is not None else None)
    if pick is not None:
        if tp is None:
            tp = t + (float(timer) + 0.6 if timer else dur * 0.6)
        pk = pick if isinstance(pick, int) else next((k for k, o in enumerate(opts) if str(pick).lower() in (str(o.get("label", "")).lower(), "ab"[k:k + 1], str(k))), 0)
        D.js.append(f'tl.fromTo("#{i} .cc{pk} .cf",{{opacity:0}},{{opacity:0.85,duration:0.06}},{tp:.3f});'
                    f'tl.to("#{i} .cc{pk} .cf",{{opacity:0,duration:0.12}},{tp + 0.25:.3f});'
                    f'tl.to("#{i} .cc{pk}",{{borderColor:"{GREEN}",boxShadow:"0 0 26px {GREEN},0 0 70px {GREEN}88,0 18px 40px rgba(0,0,0,.5)",scale:1.04,'
                    f'duration:0.15,ease:"power2.out"}},{tp:.3f});'
                    f'tl.fromTo("#{i} .cc{pk}",{{opacity:1}},{{opacity:0.5,duration:0.125,ease:"steps(1)",yoyo:true,repeat:3}},{tp + 0.3:.3f});')
        for k in range(n):
            if k != pk:
                D.js.append(f'tl.to("#{i} .cc{k}",{{opacity:0.4,filter:"grayscale(.7)",duration:0.2}},{tp:.3f});')
        _sfx(D, tp, "ding", 0.22); _mark(D, tp)
    D.js.append(f'tl.to("#{i}",{{opacity:0,duration:0.2,ease:"power2.in"}},{t + dur - 0.2:.3f});')
    if hide_caps:
        D.hide_caps(t, t + dur)


def versus(D, t, dur=4.0, a=None, b=None, stat=None, unit="", dec=0, verdict=None, verdict_t=None, verdict_at=None, count=1.2,
           divider=GREEN, win_text="WINNER", **_):
    """X vs Y: top half = a, bottom half = b (video / photo / emoji), each with its name + a live number (keys [[t, v], ...] - so the
    lead can change hands - or value counted up), a neon divider + VS badge; the verdict flips the badge to an arrow at the winner,
    winner green + WINNER pill, loser greyed. Full-screen: captions hide while it shows."""
    a, b = dict(a or {}), dict(b or {})
    dur = _cap_total(D, t, _dur(D, "versus", t, dur, 4.0))
    ax, ay, aw, ah = area(D); hh = ah / 2; i = D.uid("vs"); _jslib(D)
    halves = ""
    for k, (s, yy) in enumerate(((a, ay), (b, ay + hh))):
        col = s.get("color", [CYAN, "#FF9A1F"][k])
        med = _media_box(D, s, aw, hh, t, dur, i, k)
        K = ([[round(_when(D, q[0], t), 3), float(q[1])] for q in s["keys"]] if s.get("keys") else
             [[round(t + 0.35 + 0.15 * k, 3), float(s.get("from", 0))], [round(t + 0.35 + 0.15 * k + count, 3), float(s.get("value", 0))]])
        s["_K"] = K
        halves += (f'<div class="vh vh{k}" style="position:absolute;left:{ax}px;top:{yy:.0f}px;width:{aw}px;height:{hh:.0f}px;overflow:hidden">{med}'
                   f'<div style="position:absolute;inset:0;background:linear-gradient({"180deg" if k == 0 else "0deg"},rgba(0,0,0,.55) 0%,transparent 45%)"></div>'
                   f'<div class="vg" style="position:absolute;inset:0;background:{GREEN};mix-blend-mode:color;opacity:0"></div>'
                   f'<div style="position:absolute;left:44px;{"top:34px" if k == 0 else "bottom:34px"};font-family:STxt;font-weight:900;font-size:72px;'
                   f'line-height:1;color:{col};text-transform:uppercase;-webkit-text-stroke:2px rgba(0,0,0,.6);paint-order:stroke fill;'
                   f'text-shadow:0 0 14px {col}aa,0 4px 10px rgba(0,0,0,.8)">{esc(s.get("name", "AB"[k]))}</div>'
                   f'<div style="position:absolute;right:44px;{"top:30px" if k == 0 else "bottom:30px"};text-align:right">'
                   + (f'<div style="font-family:SDBold;font-weight:800;font-size:28px;letter-spacing:.14em;color:rgba(255,255,255,.75);'
                      f'text-shadow:0 2px 6px rgba(0,0,0,.8)">{esc(str(stat).upper())}</div>' if stat else "")
                   + f'<div class="vn" style="font-family:STxt;font-weight:900;font-size:120px;line-height:1;color:#fff;-webkit-text-stroke:9px #000;'
                     f'paint-order:stroke fill;text-shadow:0 6px 16px rgba(0,0,0,.6)"><span class="vv">{K[0][1]:.{dec}f}</span>'
                     f'<span style="font-size:.42em;margin-left:.06em">{esc(unit)}</span></div>'
                   f'<div class="vw" style="display:inline-block;margin-top:8px;background:{GREEN};color:#000;font-family:STxt;font-weight:900;'
                   f'font-size:34px;padding:6px 18px;border-radius:999px;opacity:0">{esc(win_text)}</div></div></div>')
    dv = (f'<div style="position:absolute;left:{ax}px;width:{aw}px;top:{ay + hh - 4:.0f}px;height:8px;background:{divider};'
          f'box-shadow:0 0 16px {divider},0 0 40px {divider}88"></div>'
          f'<div class="vb" style="position:absolute;left:{ax + aw / 2 - 78:.0f}px;top:{ay + hh - 78:.0f}px;width:156px;height:156px;border-radius:50%;'
          f'background:#0b0b0b;border:6px solid #fff;box-shadow:0 0 24px rgba(0,0,0,.7);display:flex;align-items:center;justify-content:center;'
          f'font-family:SCard;font-weight:900;font-size:66px;color:#fff"><span class="vbt">VS</span><span class="vba" style="position:absolute;'
          f'opacity:0;color:{GREEN};font-family:SDNum;font-size:80px">{"&#9650;" if verdict in ("a", 0) else "&#9660;"}</span></div>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="inset:0;z-index:31;'
                 f'background:#000">{halves}{dv}</div>')
    D.js.append(f'tl.fromTo("#{i} .vh0",{{xPercent:-100}},{{xPercent:0,duration:0.4,ease:"expo.out"}},{t:.3f});'
                f'tl.fromTo("#{i} .vh1",{{xPercent:100}},{{xPercent:0,duration:0.4,ease:"expo.out"}},{t:.3f});'
                f'tl.fromTo("#{i} .vb",{{scale:0,rotation:-90}},{{scale:1,rotation:0,duration:0.35,ease:"back.out(2)"}},{t + 0.25:.3f});')
    for k, s in enumerate((a, b)):
        K = s["_K"]
        _driver(D, t, dur, f'var s=Math.floor((tt-{t:.3f})/0.08+1e-6)*0.08+{t:.3f};document.querySelector("#{i} .vh{k} .vv").textContent=SDI({json.dumps(K)},s).toFixed({dec});')
    _sfx(D, t, "whoosh", 0.16); _sfx(D, t + 0.3, "type", 0.1)
    tv = (t + float(verdict_t)) if verdict_t is not None else (_when(D, verdict_at) if verdict_at is not None else t + max(dur - 1.3, dur * 0.6))
    if verdict in ("a", "b", 0, 1):
        w = 0 if verdict in ("a", 0) else 1; l = 1 - w
        D.js.append(f'tl.to("#{i} .vb",{{rotationY:90,duration:0.12,ease:"power2.in"}},{tv:.3f});'
                    f'tl.set("#{i} .vbt",{{opacity:0}},{tv + 0.12:.3f});tl.set("#{i} .vba",{{opacity:1}},{tv + 0.12:.3f});'
                    f'tl.set("#{i} .vb",{{borderColor:"{GREEN}"}},{tv + 0.12:.3f});'
                    f'tl.to("#{i} .vb",{{rotationY:0,duration:0.18,ease:"power2.out"}},{tv + 0.12:.3f});'
                    f'tl.to("#{i} .vh{w} .vg",{{opacity:0.28,duration:0.15}},{tv:.3f});'
                    f'tl.to("#{i} .vh{w} .vn",{{color:"{GREEN}",duration:0.05}},{tv:.3f});'
                    f'tl.fromTo("#{i} .vh{w} .vn",{{scale:1.25}},{{scale:1,duration:0.35,ease:"back.out(2)"}},{tv:.3f});'
                    f'tl.fromTo("#{i} .vh{w} .vw",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.25,ease:"back.out(2.4)"}},{tv + 0.1:.3f});'
                    f'tl.to("#{i} .vh{l}",{{filter:"grayscale(1) brightness(.6)",duration:0.25}},{tv:.3f});'
                    f'tl.to("#{i} .vh{l} .vn",{{color:"#FF6B6B",duration:0.05}},{tv:.3f});')
        _sfx(D, tv, "ding", 0.22); _mark(D, tv)
    D.js.append(f'tl.to("#{i}",{{opacity:0,duration:0.2,ease:"power2.in"}},{t + dur - 0.2:.3f});')
    D.hide_caps(t, t + dur)
    _mark(D, t, t + dur)


# ================================================================ 9. chapter pill, badge, standings table
def pill(D, t, dur=None, text="", color="#E53935", fg="#FFFFFF", y=None, size=34, icon=None, **_):
    """chapter label: a rounded red pill top centre, slides down 12 px + fades in 0.2 s, HOLDS until the next pill (or until / dur)
    and crossfades into it"""
    r = _raw(D, "pill", t)
    if "dur" not in r and r.get("until") is None:
        nxt = []
        for d in ((getattr(D, "cfg", None) or {}).get("devices") or []):
            if d.get("type") == "pill":
                try:
                    tt = _when(D, d.get("at", d.get("t", 0)), 0.0)
                except SystemExit:
                    continue
                if tt > t + 0.05:
                    nxt.append(tt)
        dur = (min(nxt) + 0.15 if nxt else min(_total(D), t + 4.0)) - t
    else:
        dur = _dur(D, "pill", t, dur or 2.0, 2.0)
    dur = _cap_total(D, t, dur)
    yy = y if y is not None else top_y(D)
    i = D.uid("pl")
    ic = ""
    if icon:
        f = SS._twemoji(icon)
        ic = f'<img src="{D.media(f)}" style="width:{size * 1.1:.0f}px;height:{size * 1.1:.0f}px;margin-right:12px;vertical-align:-0.2em">' if f else ""
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;right:0;top:{yy}px;'
                 f'height:0;z-index:27;text-align:center"><span class="pli" style="display:inline-block;transform:translateY(-50%);background:{color};'
                 f'color:{fg};font-family:SDBold;font-weight:800;font-size:{size}px;line-height:1;letter-spacing:.06em;text-transform:uppercase;'
                 f'padding:10px 26px 11px;border-radius:999px;box-shadow:0 8px 22px rgba(0,0,0,.4)">{ic}{esc(text)}</span></div>')
    D.js.append(f'tl.fromTo("#{i} .pli",{{y:-12,opacity:0}},{{y:0,opacity:1,duration:0.2,ease:"power2.out"}},{t:.3f});'
                f'tl.to("#{i} .pli",{{opacity:0,duration:0.2,ease:"power1.in"}},{t + dur - 0.2:.3f});')
    _sfx(D, t, "swoosh", 0.1)


def badge(D, t, dur=None, flag=None, emoji=None, crest=None, img=None, pos="bottom", size=130, x=None, y=None, rim="#FFFFFF", **_):
    """a persistent sticker (team flag / emoji / our drawn crest - never a club logo): bottom centre above the captions band, or a
    corner (tl tr bl br), for the whole short or from / until"""
    r = _raw(D, "badge", t)
    if r.get("from") is not None and r.get("at") is None and r.get("t") is None:
        t = _when(D, r["from"], t)
    if "dur" not in r:
        dur = (_when_after(D, r["until"], t + 0.05, _total(D)) if r.get("until") is not None else min(_total(D), t + (dur or 1e9))) - t
    dur = _cap_total(D, t, dur or 2.0)
    ax, ay, aw, ah = area(D); s = size; m = 40
    px = {"bottom": ax + aw / 2, "top": ax + aw / 2, "tl": ax + m + s / 2, "bl": ax + m + s / 2, "tr": ax + aw - m - s / 2, "br": ax + aw - m - s / 2}.get(pos, ax + aw / 2)
    py = {"bottom": (ay + ah - 90) if ay else 1590, "top": top_y(D) + s / 2, "tl": top_y(D) + s / 2, "tr": top_y(D) + s / 2,
          "bl": (ay + ah - m - s / 2) if ay else 1560, "br": (ay + ah - m - s / 2) if ay else 1560}.get(pos, 1590)
    px = x if x is not None else px; py = y if y is not None else py
    i = D.uid("bg")
    if flag:
        f = flag_file(flag)
        inner = (f'<div style="width:{s}px;height:{s}px;border-radius:50%;overflow:hidden;border:5px solid {rim};box-shadow:0 8px 20px rgba(0,0,0,.5)">'
                 f'<img src="{D.media(f)}" style="width:100%;height:100%;object-fit:cover"></div>') if f else ""
    elif crest:
        c = crest if isinstance(crest, dict) else {}
        inner = crest_svg(i, c.get("colors", ("#C8102E", "#FFFFFF")), c.get("letter", ""), c.get("pattern", "half"), c.get("shape", "shield"), s * 0.85)
    else:
        inner = _icon_html(D, {"emoji": emoji} if emoji else {"img": img}, s, i)
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{px}px;top:{py}px;'
                 f'width:0;height:0;z-index:24"><div class="bgi" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%)">{inner}</div></div>')
    D.js.append(f'tl.fromTo("#{i} .bgi",{{scale:0,rotation:-20}},{{scale:1,rotation:0,duration:0.35,ease:"back.out(2.2)"}},{t:.3f});'
                f'tl.to("#{i} .bgi",{{scale:0,opacity:0,duration:0.18,ease:"power2.in"}},{t + dur - 0.18:.3f});')
    _sfx(D, t, "pop", 0.14)


def table(D, t, dur=None, rows=None, title=None, cols=("P", "GD", "PTS"), highlight=None, accent=YELLOW, y=None, w=None, **_):
    """our own drawn standings card (never a tournament's graphic): dark navy glass, rank / flag or drawn crest / team / columns, rows
    stagger in 80 ms each, highlighted rows in the accent. rows: [{"team": "Belgium", "flag": "be", "vals": [3, "+7", 9]}, ...]
    (or "crest": {"colors": [...], "letter": "B"}, or plain lists ["Belgium", 3, "+7", 9]). Typed from a checkable source."""
    rows = rows or []
    dur = _cap_total(D, t, _dur(D, "table", t, dur or 3.0, 3.0))
    ax, ay, aw, ah = area(D)
    cw = w or min(1000, aw - 40); rh = 74; head = 60; tt = 74 if title else 0
    th = tt + head + rh * len(rows) + 22
    yy = y if y is not None else ay + ah * 0.46
    top = yy - th / 2
    hl = {str(x).lower() for x in (highlight or [])}
    i = D.uid("tb"); colw = max(104, max((len(str(c)) for c in cols), default=3) * 22 + 30)
    hdr = "".join(f'<div style="width:{colw}px;text-align:right">{esc(c)}</div>' for c in cols)
    body = ""
    for k, r in enumerate(rows):
        if isinstance(r, (list, tuple)):
            r = {"team": r[0], "vals": list(r[1:])}
        team = str(r.get("team", "")); vals = r.get("vals") or [r.get(c.lower(), "") for c in cols]
        on = team.lower() in hl
        ic = _icon_html(D, r, 50, f"{i}r{k}") if (r.get("flag") or r.get("crest") or r.get("emoji")) else ""
        cells = "".join(f'<div style="width:{colw}px;text-align:right;{"font-family:STxt;font-weight:900;" if j == len(vals) - 1 else ""}">{esc(v)}</div>'
                        for j, v in enumerate(vals))
        body += (f'<div class="tr tr{k}" style="position:relative;display:flex;align-items:center;height:{rh}px;padding:0 26px;'
                 f'{"background:" + accent + "26;" if on else ""}border-top:1px solid rgba(255,255,255,.1)">'
                 + (f'<div style="position:absolute;left:0;top:0;bottom:0;width:7px;background:{accent}"></div>' if on else "")
                 + f'<div style="width:52px;color:rgba(255,255,255,.65)">{r.get("rank", k + 1)}</div><div style="width:76px;display:flex;'
                   f'align-items:center">{ic}</div><div style="flex:1;{"color:" + accent + ";" if on else ""}white-space:nowrap;overflow:hidden">'
                   f'{esc(team)}</div>{cells}</div>')
    ttl = (f'<div style="height:{tt}px;display:flex;align-items:center;padding:0 26px;font-family:SDBold;font-weight:800;font-size:34px;'
           f'letter-spacing:.12em;color:{accent}">{esc(str(title).upper())}</div>') if title else ""
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{ax + (aw - cw) / 2:.0f}px;'
                 f'top:{top:.0f}px;width:{cw}px;z-index:28"><div class="tbi" style="border-radius:20px;overflow:hidden;background:linear-gradient(180deg,'
                 f'rgba(22,40,86,.95),rgba(14,26,58,.95));border:1px solid rgba(255,255,255,.35);box-shadow:0 30px 80px rgba(0,0,0,.55);'
                 f'font-family:SDSemi;font-weight:600;font-size:38px;color:#fff;padding-bottom:22px">{ttl}<div style="display:flex;align-items:center;'
                 f'height:{head}px;padding:0 26px;font-family:SDBold;font-weight:800;font-size:24px;letter-spacing:.14em;color:rgba(255,255,255,.55)">'
                 f'<div style="width:52px">#</div><div style="width:76px"></div><div style="flex:1">TEAM</div>{hdr}</div>{body}</div></div>')
    D.js.append(f'tl.fromTo("#{i} .tbi",{{y:40,opacity:0,filter:"blur(8px)"}},{{y:0,opacity:1,filter:"blur(0px)",duration:0.5,ease:"expo.out"}},{t:.3f});')
    for k in range(len(rows)):
        D.js.append(f'tl.fromTo("#{i} .tr{k}",{{x:-30,opacity:0}},{{x:0,opacity:1,duration:0.4,ease:"expo.out"}},{t + 0.15 + 0.08 * k:.3f});')
    D.js.append(f'tl.to("#{i} .tbi",{{opacity:0,y:20,duration:0.25,ease:"power2.in"}},{t + dur - 0.25:.3f});')
    D.hide_caps(t, t + dur)
    _sfx(D, t, "whoosh", 0.14)
    if hl:
        _sfx(D, t + 0.15 + 0.08 * len(rows) + 0.1, "pop", 0.14)


# ================================================================ 11. hand-drawn devices (Zver "curio" explainers: research/commentary_formats/zver.md gap 4-7)
HAND_FONTS = {"Caveat-700": "SDHand", "caveat": "SDHand", "PermanentMarker-400": "SDMarker", "marker": "SDMarker", "Kalam-700": "SDKalam",
              "kalam": "SDKalam"}
FACES += [("SDHand", "Caveat-700.ttf", "700"), ("SDMarker", "PermanentMarker-400.ttf", "400"), ("SDKalam", "Kalam-700.ttf", "700")]


def _pd(pts):
    """smooth SVG path through points (Catmull-Rom), or 'M x y' for one point"""
    if len(pts) < 2:
        return f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    return _curve([tuple(map(float, p)) for p in pts], per=2)[1]


def _draw_on(D, sel, t, d, ease="power2.out"):
    """pathLength=1 stroke-dashoffset 1 -> 0 (the path is hidden before t)"""
    if d <= 0:
        D.js.append(f'tl.set("{sel}",{{strokeDashoffset:0}},{t:.3f});')
    else:
        D.js.append(f'tl.fromTo("{sel}",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:{d:.3f},ease:"{ease}"}},{t:.3f});')


def _until_cut(D, typ, t, dur, p):
    """hand marks end on the next cut at the latest (unless "cross": true / inside a replay pass)"""
    if not p.get("_cross") and not _raw(D, typ, t).get("cross"):
        dur = min(dur, _shot_end(D, t) - t)
    return _cap_total(D, t, dur)


def _blink(D, sel, t0, t1, blink):
    if not blink:
        return
    on, off = (blink.get("on", 0.27), blink.get("off", 0.2)) if isinstance(blink, dict) else (0.27, 0.2)
    k, tt = 0, t0
    while tt + on < t1:
        D.js.append(f'tl.set("{sel}",{{opacity:0}},{tt + on:.3f});')
        if tt + on + off < t1:
            D.js.append(f'tl.set("{sel}",{{opacity:1}},{tt + on + off:.3f});')
        tt += on + off; k += 1


def scribble(D, t, dur=1.2, x=540, y=960, rx=130, ry=95, rot=-8, color="#E8141B", width=11, draw=0.3, passes=2, overshoot=0.15, blink=False,
             seed=3, sfx=None, path=None, **p):
    """a hand-drawn ellipse around the detail: jittered loops that overshoot the start, drawn on in `draw` s, black 30 % shadow under it,
    optional blink (0.27 s on / 0.2 s off); ends on the next cut at the latest. No SFX unless "sfx": "pencil" / a kind."""
    import random as _r
    dur = _until_cut(D, "scribble", t, _dur(D, "scribble", t, dur, 1.2), p)
    rnd = _r.Random(seed); i = D.uid("sc")
    sweep = 2 * math.pi * (max(1, int(passes)) - 1 + 1 + float(overshoot)); n = int(48 * sweep / (2 * math.pi)) + 2
    a0 = rnd.uniform(-2.2, -1.6); ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for k in range(n):
        u = k / (n - 1); a = a0 + sweep * u; loop = sweep * u / (2 * math.pi)
        wob = 1 + 0.035 * math.sin(2 * a + ph[0]) + 0.025 * math.sin(3 * a + ph[1]) + 0.05 * loop
        ex, ey = rx * wob * math.cos(a), ry * (wob + 0.02 * math.sin(a + ph[2])) * math.sin(a)
        ox, oy = 4 * loop * math.cos(ph[3]), 4 * loop * math.sin(ph[3])
        pts.append((ex * cr - ey * sr + ox, ex * sr + ey * cr + oy))
    d = _pd(pts)
    pad = max(rx, ry) * 1.4 + width
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;width:0;height:0;'
                 f'z-index:24;pointer-events:none"><svg class="sci" width="{2 * pad:.0f}" height="{2 * pad:.0f}" viewBox="{-pad:.0f} {-pad:.0f} {2 * pad:.0f} '
                 f'{2 * pad:.0f}" style="position:absolute;left:{-pad:.0f}px;top:{-pad:.0f}px;overflow:visible">'
                 f'<path class="scs" d="{d}" fill="none" stroke="rgba(0,0,0,.3)" stroke-width="{width + 3}" stroke-linecap="round" stroke-linejoin="round" '
                 f'pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1" transform="translate(2,3)"/>'
                 f'<path class="scp" d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" '
                 f'pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/></svg></div>')
    for c in ("scs", "scp"):
        _draw_on(D, f"#{i} .{c}", t, float(draw), "power1.inOut")
    if path:
        _follow(D, f"#{i}", _smooth(_resolve_path(D, path)), (x, y))
    _blink(D, f"#{i} .sci", t + float(draw) + 0.15, t + dur - 0.15, blink)
    D.js.append(f'tl.to("#{i} .sci",{{opacity:0,duration:0.12}},{t + dur - 0.12:.3f});')
    if sfx:
        _sfx(D, t, "click" if sfx is True else sfx, 0.12)


def _harrow_svg(cls, tip, angle, length, bend, width, color, head=True):
    """curved tapered arrow shaft (filled outline, masked draw-on along its centre line) + an open two-stroke head; -> (svg inner, bbox)"""
    a = math.radians(angle); ux, uy = math.cos(a), math.sin(a)
    tx, ty = tip; sx, sy = tx - ux * length, ty - uy * length
    nx, ny = -uy, ux
    cx, cy = (sx + tx) / 2 + nx * bend * length, (sy + ty) / 2 + ny * bend * length
    q = lambda u: ((1 - u) ** 2 * sx + 2 * (1 - u) * u * cx + u * u * tx, (1 - u) ** 2 * sy + 2 * (1 - u) * u * cy + u * u * ty)
    N = 24; L, R = [], []
    for k in range(N + 1):
        u = k / N; X, Y = q(u)
        dx, dy = 2 * (1 - u) * (cx - sx) + 2 * u * (tx - cx), 2 * (1 - u) * (cy - sy) + 2 * u * (ty - cy)      # tangent B'(u)
        m = math.hypot(dx, dy) or 1.0
        w = width * (0.3 + 0.7 * u) / 2                                                                        # tapered: thin tail, full at the tip
        L.append((X - dy / m * w, Y + dx / m * w)); R.append((X + dy / m * w, Y - dx / m * w))
    outline = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in L + R[::-1]) + " Z"
    cen = f"M{sx:.1f},{sy:.1f} Q{cx:.1f},{cy:.1f} {tx:.1f},{ty:.1f}"
    ex, ey = q(0.96); ang = math.atan2(ty - ey, tx - ex); hl = max(26.0, length * 0.24)
    h1 = (tx - hl * math.cos(ang - 0.5), ty - hl * math.sin(ang - 0.5)); h2 = (tx - hl * math.cos(ang + 0.5), ty - hl * math.sin(ang + 0.5))
    hd = (f'<path class="{cls}h" d="M{h1[0]:.1f},{h1[1]:.1f} L{tx:.1f},{ty:.1f} L{h2[0]:.1f},{h2[1]:.1f}" fill="none" stroke="{color}" '
          f'stroke-width="{width * 0.85:.1f}" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/>') if head else ""
    xs = [x for x, _ in L + R] + [h1[0], h2[0]]; ys = [y for _, y in L + R] + [h1[1], h2[1]]
    return cen, outline, hd, (min(xs), min(ys), max(xs), max(ys))


def harrow(D, t, dur=1.3, x=610, y=960, angle=120, len=170, bend=0.35, color="#E8141B", width=12, draw=0.18, bob=8, path=None, **p):
    """hand-drawn curved arrow: tip at x / y, `angle` = the way it points (0 right, 90 down), `bend` = curvature (sign = side),
    tapered shaft drawn on in `draw` s then an open two-stroke head (draw 0 = pops in), bobs +-bob px along its axis"""
    dur = _until_cut(D, "harrow", t, _dur(D, "harrow", t, dur, 1.3), p)
    i = D.uid("ha"); L_ = float(len)
    cen, outline, hd, (x0, y0, x1, y1) = _harrow_svg("ha", (0.0, 0.0), float(angle), L_, float(bend), float(width), color)
    pad = 40
    vb = f"{x0 - pad:.0f} {y0 - pad:.0f} {x1 - x0 + 2 * pad:.0f} {y1 - y0 + 2 * pad:.0f}"
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;width:0;'
                 f'height:0;z-index:24;pointer-events:none"><div class="hai" style="position:absolute;left:0;top:0"><svg width="{x1 - x0 + 2 * pad:.0f}" '
                 f'height="{y1 - y0 + 2 * pad:.0f}" viewBox="{vb}" style="position:absolute;left:{x0 - pad:.0f}px;top:{y0 - pad:.0f}px;overflow:visible;'
                 f'filter:drop-shadow(2px 3px 0 rgba(0,0,0,.3))"><defs><mask id="{i}m" maskUnits="userSpaceOnUse" x="{x0 - pad:.0f}" y="{y0 - pad:.0f}" '
                 f'width="{x1 - x0 + 2 * pad:.0f}" height="{y1 - y0 + 2 * pad:.0f}"><path class="ham" d="{cen}" fill="none" stroke="#fff" '
                 f'stroke-width="{width * 2 + 6}" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/></mask></defs>'
                 f'<path d="{outline}" fill="{color}" mask="url(#{i}m)"/>{hd}</svg></div></div>')
    dr = float(draw)
    if dr > 0:
        _draw_on(D, f"#{i} .ham", t, dr, "power2.out"); _draw_on(D, f"#{i} .hah", t + dr * 0.85, 0.1, "power1.out")
    else:
        D.js.append(f'tl.set(["#{i} .ham","#{i} .hah"],{{strokeDashoffset:0}},{t:.3f});'
                    f'tl.fromTo("#{i} .hai",{{scale:0.6,opacity:0}},{{scale:1,opacity:1,duration:0.15,ease:"back.out(2)"}},{t:.3f});')
    if bob:
        a = math.radians(float(angle)); n = max(1, int((dur - dr - 0.3) / 0.16))
        D.js.append(f'tl.fromTo("#{i} .hai",{{x:0,y:0}},{{x:{-math.cos(a) * bob:.1f},y:{-math.sin(a) * bob:.1f},duration:0.16,ease:"sine.inOut",'
                    f'yoyo:true,repeat:{2 * n - 1}}},{t + dr + 0.1:.3f});')
    if path:
        _follow(D, f"#{i}", _smooth(_resolve_path(D, path)), (x, y))
    D.js.append(f'tl.to("#{i} .hai",{{opacity:0,duration:0.12}},{t + dur - 0.12:.3f});')


def hlabel(D, t, dur=3.5, text="", x=760, y=520, size=64, color="#FFFFFF", font="Caveat-700", arrow=None, anim="pop", rot=-3, **p):
    """handwritten label (as written, lowercase ok; 3 px dark shadow) + optional curved hand arrow to a point
    "arrow": {"to": [x, y], "bend": 0.4, "width": 6}; pops 0.8 -> 1 in 0.12 s (map labels, diagrams)"""
    dur = _cap_total(D, t, _dur(D, "hlabel", t, dur, 3.5))
    i = D.uid("hl"); fam = HAND_FONTS.get(font, "SDHand")
    hl_pid = tfx_id(D, anim) if anim not in ("pop", None) else None
    txt = textfx_markup(D, hl_pid, text, f"{i}x", size, color, YELLOW, fam) if hl_pid else esc(text)
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;top:0;width:{W}px;'
                 f'height:{H}px;z-index:25;pointer-events:none"><div class="hlt" style="position:absolute;left:{x}px;top:{y}px;transform:translate(-50%,-50%) '
                 f'rotate({rot}deg);white-space:nowrap;font-family:{fam};font-weight:700;font-size:{size}px;line-height:1;color:{color};'
                 f'text-shadow:0 3px 0 rgba(0,0,0,.55),0 0 10px rgba(0,0,0,.35)">{txt}</div></div>')
    if hl_pid:
        textfx_play(D, hl_pid, f"{i}x", t, dur)
    if not hl_pid:
        D.js.append(f'tl.fromTo("#{i} .hlt",{{scale:0.8,opacity:0}},{{scale:1,opacity:1,duration:0.12,ease:"power2.out"}},{t:.3f});')
    if arrow and arrow.get("to"):
        tx, ty = map(float, arrow["to"])
        sx, sy = float(x), float(y) + size * 0.55 * (1 if ty > y else -1)
        ln = math.hypot(tx - sx, ty - sy); ang = math.degrees(math.atan2(ty - sy, tx - sx))
        cen, outline, hd, _ = _harrow_svg("hla", (tx, ty), ang, max(40.0, ln - 12), float(arrow.get("bend", 0.4)), float(arrow.get("width", 6)), color)
        D.els[-1] = D.els[-1][:-6] + (f'<svg width="{W}" height="{H}" style="position:absolute;left:0;top:0;overflow:visible;filter:drop-shadow(0 2px 0 '
                                      f'rgba(0,0,0,.5))"><path class="hlam" d="{cen}" fill="none" stroke="{color}" stroke-width="{float(arrow.get("width", 6)):.1f}" '
                                      f'stroke-linecap="round" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/>{hd}</svg></div>')
        _draw_on(D, f"#{i} .hlam", t + 0.12, 0.3); _draw_on(D, f"#{i} .hlah", t + 0.4, 0.1)
    D.js.append(f'tl.to("#{i}",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')


def drawline(D, t, dur=4.0, points=None, color="#9B3FD1", width=14, draw=0.35, smooth=True, opacity=1.0, dash=None, **p):
    """a route / line drawn on over a map or diagram, through points [[x, y], ...]"""
    dur = _cap_total(D, t, _dur(D, "drawline", t, dur, 4.0))
    pts = [tuple(map(float, q[-2:])) for q in points or []]
    if len(pts) < 2:
        print("[shortdevices] drawline needs 2+ points"); return
    d = _pd(pts) if smooth else "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    i = D.uid("dl")
    da = f'stroke-dasharray="{dash[0]} {dash[1]}"' if dash else ""
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;top:0;width:{W}px;'
                 f'height:{H}px;z-index:23;pointer-events:none"><svg class="dls" width="{W}" height="{H}" style="position:absolute;left:0;top:0;'
                 f'overflow:visible;opacity:{opacity};filter:drop-shadow(0 3px 4px rgba(0,0,0,.4))"><defs><mask id="{i}m" maskUnits="userSpaceOnUse" x="0" '
                 f'y="0" width="{W}" height="{H}"><path class="dlm" d="{d}" fill="none" stroke="#fff" stroke-width="{width + 10}" stroke-linecap="round" '
                 f'stroke-linejoin="round" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/></mask></defs><path d="{d}" fill="none" '
                 f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {da} mask="url(#{i}m)"/></svg></div>')
    _draw_on(D, f"#{i} .dlm", t, float(draw), "power1.inOut")
    D.js.append(f'tl.to("#{i} .dls",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')


def band(D, t, dur=2.5, width=260, color="#8E2BB5", opacity=0.75, wipe=0.25, text=None, label=None, **p):
    """a translucent colour band wiping in along a line from -> to ("the road that was lost"), + an optional handwritten label"""
    dur = _cap_total(D, t, _dur(D, "band", t, dur, 2.5))
    (x0, y0), (x1, y1) = map(lambda q: tuple(map(float, q)), (p.get("from", [480, 0]), p.get("to", [700, 1920])))
    i = D.uid("bd")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;top:0;width:{W}px;'
                 f'height:{H}px;z-index:22;pointer-events:none"><svg class="bds" width="{W}" height="{H}" style="position:absolute;left:0;top:0;'
                 f'overflow:visible"><path class="bdp" d="M{x0:.1f},{y0:.1f} L{x1:.1f},{y1:.1f}" fill="none" stroke="{color}" stroke-opacity="{opacity}" '
                 f'stroke-width="{width}" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/></svg></div>')
    _draw_on(D, f"#{i} .bdp", t, float(wipe), "power2.out")
    D.js.append(f'tl.to("#{i} .bds",{{opacity:0,duration:0.18}},{t + dur - 0.18:.3f});')
    if text or label:
        lb = label if isinstance(label, dict) else {}
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        hlabel(D, t + float(wipe), dur - float(wipe), text=text or lb.get("text", ""), x=lb.get("x", mx), y=lb.get("y", my), size=lb.get("size", 64),
               color=lb.get("color", "#FFFFFF"), font=lb.get("font", "Caveat-700"), rot=lb.get("rot", -3))


def sticker(D, t, dur=1.8, src=None, x=540, y=300, w=300, outline=10, anim="unfold", shadow=True, rot=0, path=None, **p):
    """an image cut-out (PNG from `python -m studio.cutout`) with a white outline (round, SVG dilate), in the blurred margin above /
    below the box - never over the subject. anim "unfold" = scaleY 0.05 -> 1 in 0.35 s (back.out), "pop" = scale 0 -> 1"""
    dur = _cap_total(D, t, _dur(D, "sticker", t, dur, 1.8))
    f = _file(D, src or p.get("img"))
    if not f:
        return
    i = D.uid("sk")
    filt = (f'<svg width="0" height="0" style="position:absolute"><filter id="{i}f" x="-25%" y="-25%" width="150%" height="150%">'
            f'<feMorphology in="SourceAlpha" operator="dilate" radius="{outline}" result="d"/><feFlood flood-color="#fff"/><feComposite in2="d" '
            f'operator="in" result="o"/><feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter></svg>') if outline else ""
    css = (f"filter:url(#{i}f)" if outline else "") + (" drop-shadow(0 10px 16px rgba(0,0,0,.45))" if shadow else "")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;width:0;'
                 f'height:0;z-index:26">{filt}<div class="ski" style="position:absolute;left:0;top:0;transform:translate(-50%,-50%) rotate({rot}deg)">'
                 f'<img src="{D.media(f)}" style="display:block;width:{w}px;height:auto;{css}"></div></div>')
    if anim == "unfold":
        D.js.append(f'tl.fromTo("#{i} .ski",{{scaleY:0.05,opacity:0}},{{scaleY:1,opacity:1,duration:0.35,ease:"back.out(1.8)"}},{t:.3f});')
    else:
        D.js.append(f'tl.fromTo("#{i} .ski",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:"back.out(2.2)"}},{t:.3f});')
    if path:
        _follow(D, f"#{i}", _smooth(_resolve_path(D, path)), (x, y))
    D.js.append(f'tl.to("#{i} .ski",{{scale:0.8,opacity:0,duration:0.14,ease:"power2.in"}},{t + dur - 0.14:.3f});')


def flash_open(D, t=0.0, dur=None, frames=None, each=0.12, flash=True, strength=0.9, **p):
    """micro-shots before the hero shot (2-3 iconic frames of 0.07-0.17 s each, the voice runs from 0.0), then a white flash INTO the first
    shot; without "frames" it is just the white flash into shot 1 at t"""
    fr = list(frames or []); each = max(0.07, float(each)); T = t
    for k, f in enumerate(fr):
        spec = {"src": f["src"], "in": float(f.get("in", 0)), "dur": each + 0.05, "lock": True, "x": f.get("x", 0.5), "y": f.get("y", 0.5),
                "pre": f.get("pre", D.cfg.get("pre", ""))}
        if f.get("fit"):
            spec["fit"] = f["fit"]
        rel = D.place(spec, k, f"fo{k}")
        _rp_video(D, D.uid("fo"), rel, T, each, z=20)
        _mark(D, T); T += each
    if flash:
        SS.flash(D, max(0.0, T - 0.01), 0.26 if fr else 0.32, strength)
        _mark(D, T)
    return T                                             # silent: the curio style has no SFX


# ================================================================ 10. beats: detect + snap cuts
def beat_grid(slug, cfg=None, total=None):
    """beat times (s) of the short's music: a "gen" bed = its bpm grid (chords from 0, the beat from the drop); a file = librosa
    beat_track (cached next to it as <file>.beats.json). None when there is no music."""
    cfg = cfg if cfg is not None else (jl(P(slug, "shorts.json"), {}) or {})
    m = cfg.get("music")
    total = total or float(cfg.get("length") or sum(float(s.get("dur", 2.0)) for s in cfg.get("shots", [])) or 30)
    bpm_k = cfg.get("beats")
    if isinstance(bpm_k, (int, float)) and not isinstance(bpm_k, bool):
        b = 60.0 / float(bpm_k)
        return [round(k * b, 4) for k in range(int(total / b) + 2)]
    if not m:
        return None
    if m == "gen" or (m == "auto" and not _music_files()):
        b = 60.0 / float(cfg.get("bpm", 96)); drop = cfg.get("drop")
        drop = float(drop) if isinstance(drop, (int, float)) else None
        g = [round(k * b, 4) for k in range(int(total / b) + 2)]
        if drop is not None:
            g = [x for x in g if x < drop - 0.05] + [round(drop + k * b, 4) for k in range(int((total - drop) / b) + 2)]
        return g
    if m == "auto":
        from studio import shorts as S
        f = S.pick_music(cfg, slug, total, None)
    else:
        f = m if os.path.isabs(m) else (P(slug, m) if os.path.exists(P(slug, m)) else os.path.join(ROOT, m))
    return detect_beats(f)


def _music_files():
    d = os.path.join(ROOT, "library", "music")
    return [f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.lower().endswith((".mp3", ".wav"))]


def detect_beats(path):
    """librosa beat_track on an audio file -> beat times (cached in <file>.beats.json)"""
    cache = path + ".beats.json"
    st = os.stat(path)
    c = jl(cache)
    if c and c.get("size") == st.st_size and c.get("mtime") == st.st_mtime_ns:
        return c["beats"]
    import librosa
    y, sr = librosa.load(path, sr=22050, mono=True)
    tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
    beats = [round(float(x), 4) for x in bt]
    try:
        json.dump({"size": st.st_size, "mtime": st.st_mtime_ns, "bpm": float(tempo if not hasattr(tempo, "__len__") else tempo[0]), "beats": beats},
                  open(cache, "w"))
    except OSError:
        pass
    return beats


def snap(times, beats, win=0.12):
    """each time moves onto the nearest beat when one is within +-win s -> (new times, how many are on a beat)"""
    import bisect
    out, on = [], 0
    for x in times:
        j = bisect.bisect_left(beats, x)
        near = min((beats[k] for k in (j - 1, j) if 0 <= k < len(beats)), key=lambda b: abs(b - x), default=None)
        if near is not None and abs(near - x) <= win:
            out.append(round(near, 4)); on += 1
        else:
            out.append(round(x, 4))
    return out, on


def beat_plan(slug, cfg, verbose=True):
    """beat-cut planning for shots played one after another ("dur"): shot "beats": n = n beats long, every cut within +-snap_beats of
    a beat moves onto it, "beat:N" times (shots / devices) -> seconds. Returns a NEW cfg; no-op without "beats" / beat keys."""
    shots = cfg.get("shots") or []
    uses = (cfg.get("beats") is not None or cfg.get("snap_beats") or any("beats" in s for s in shots)
            or "beat:" in json.dumps(cfg.get("devices") or []) + json.dumps(shots))
    if not uses:
        return cfg
    cfg = json.loads(json.dumps(cfg)); shots = cfg.get("shots") or []
    est = sum(float(s.get("beats", 0)) * 0.8 + (0 if "beats" in s else float(s.get("dur", 2.0))) for s in shots) + 10
    grid = beat_grid(slug, cfg, total=est)
    if not grid:
        print("[beats] no music / bpm to snap to"); return cfg
    bt = lambda n: grid[min(max(int(n), 0), len(grid) - 1)]
    win = float(cfg.get("snap_beats", 0.12))
    seq = all("at" not in s and "t" not in s for s in shots)
    if seq and shots:
        cur, cuts = 0.0, []
        for s in shots:
            if "beats" in s:                                 # n beats from the beat nearest to where this shot starts
                j = min(range(len(grid)), key=lambda k: abs(grid[k] - cur))
                end = bt(j + int(s["beats"]))
                s["dur"] = round(max(0.2, end - cur), 4)
            cur += float(s.get("dur", 2.0)); cuts.append(cur)
        sn, on = snap(cuts[:-1], grid, win)
        prev = 0.0
        for s, c in zip(shots, sn + [cuts[-1]]):
            s["dur"] = round(c - prev, 4); prev = c
            s.pop("beats", None)
        if verbose:
            print(f"[beats] {len(grid)} beats, cuts on beat {on}/{len(sn)} (snap +-{win}s)")
    for d in (cfg.get("devices") or []) + shots:
        for k in ("t", "at", "until", "from"):
            v = d.get(k)
            if isinstance(v, str) and v.startswith("beat:"):
                d["t" if k == "at" else k] = bt(v.split(":", 1)[1]); d.pop("at", None) if k == "at" else None
    return cfg


def beats_cli(target, win=0.12, write=False):
    if os.path.isfile(target):
        b = detect_beats(target)
        print(f"[beats] {len(b)} beats; first: {b[:16]}"); return
    slug = target; cfg = jl(P(slug, "shorts.json"))
    if not cfg:
        sys.exit(f"no projects/{slug}/shorts.json")
    g = beat_grid(slug, cfg)
    if not g:
        sys.exit("[beats] shorts.json has no music / \"beats\": <bpm>")
    bpm = 60.0 / (sum(b - a for a, b in zip(g, g[1:])) / max(1, len(g) - 1))
    print(f"[beats] ~{bpm:.0f} bpm, {len(g)} beats: {g[:12]} ...")
    c2 = beat_plan(slug, dict(cfg, snap_beats=win if not cfg.get("snap_beats") else cfg["snap_beats"]))
    if write:
        shutil.copy(P(slug, "shorts.json"), P(slug, "shorts.json.bak"))
        json.dump(c2, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"[beats] wrote projects/{slug}/shorts.json (backup shorts.json.bak)")


# ================================================================ track: follow a subject in a source -> path in output pixels
def _framing(slug, src, t0, shot=None):
    """how this source is framed in the short: fit / x / y / scale / pre / box + the shot's output start + speed (after a build)"""
    from studio import shorts as S
    cfg0 = jl(P(slug, "shorts.json"), {}) or {}
    cfg = S.merged_cfg(cfg0) if hasattr(S, "merged_cfg") else dict(S.DEFAULTS.get(cfg0.get("format", "fact"), S.DEFAULTS["fact"]), **cfg0)
    box = S.layout_box(cfg)
    built = (jl(P(slug, "hf_short", "short.json"), {}) or {}).get("shots") or []
    base = lambda s: os.path.basename(str(s.get("src", "")))
    cands = built if built else cfg.get("shots", [])
    pick = None
    if shot is not None and shot < len(cands):
        pick = cands[shot]
    else:
        for s in cands:
            a = float(s.get("in", 0)); spd = float(s.get("speed", 1.0)); d = float(s.get("dur", 3.0))
            if base(s) == os.path.basename(src) and a - 0.05 <= t0 <= a + d * spd + 0.05:
                pick = s; break
        if pick is None:
            pick = next((s for s in cands if base(s) == os.path.basename(src)), {})
    path = S._src(slug, src)
    sw, sh = S._wh(path)
    if pick.get("fit"):
        fit = pick["fit"]
    elif box:
        fit = "contain" if (sh > sw) != (box["h"] > box["w"]) else "cover"
    elif cfg.get("layout") == "auto":                    # curio: 9:16 fills, 4:5 whole on the blur, landscape in the ~1:1 box
        fr_ = dict({"vertical_max": 0.65, "post_max": 1.2}, **(cfg.get("fit_rules") or {})); a_ = sw / max(sh, 1)
        fit = "cover" if a_ <= fr_["vertical_max"] else ("contain" if a_ <= fr_["post_max"] else "box")
    else:
        lay = cfg.get("layout", "cover")
        fit = "cover" if S._is_still(path) or sh > sw else (lay if lay in ("cover", "blur", "band", "frame34", "contain") else "cover")
    fit = "cover" if fit == "full" else fit
    if pick.get("fit_used"):
        fit = pick["fit_used"]
    if fit == "track":
        print("[track] this shot uses a subject-following crop (fit track): positions are measured on a plain cover crop at its x")
        fit = "cover"
    return {"path": path, "fit": fit, "x": pick.get("x", 0.5), "y": pick.get("y", 0.5), "scale": pick.get("scale", 1.0),
            "aspect": float(pick.get("aspect") or (cfg.get("fit_rules") or {}).get("box_aspect") or 1.0), "bg": cfg.get("bg"),
            "pre": pick.get("pre", cfg.get("pre", "")) or "", "box": box, "t": pick.get("t") if built else None,
            "in": float(pick.get("in", 0)), "speed": float(pick.get("speed", 1.0))}


def _frames(fr, a, b, half=2):
    """framed frames (BGR numpy, 1/half size) of source seconds [a, b] at the source frame rate -> (frames, fps)"""
    import numpy as np
    from studio import shorts as S
    src = fr["path"]; box = fr["box"]
    w, h = (box["w"], box["h"]) if box else (W, H)
    pre = fr["pre"]
    if pre and not pre.endswith(","):
        pre += ","
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src],
                       capture_output=True, text=True).stdout.strip()
    try:
        n_, d_ = o.split("/"); fps = float(n_) / float(d_ or 1)
    except ValueError:
        fps = 30.0
    fps = min(fps, 60.0)
    ww, hh = w // half // 2 * 2, h // half // 2 * 2
    try:
        fv = S.fit_vf(src, fr["fit"], fr["x"], fr["y"], w, h, fr["scale"], aspect=fr.get("aspect", 1.0), bg=fr.get("bg"))
    except TypeError:
        fv = S.fit_vf(src, fr["fit"], fr["x"], fr["y"], w, h, fr["scale"])
    vf = f"[0:v]{pre}{fv},scale={ww}:{hh}[o]"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(a, 0):.3f}", "-t", f"{b - a + 0.05:.3f}", "-i", src, "-an", "-filter_complex", vf,
                          "-map", "[o]", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    n = len(raw) // (ww * hh * 3)
    arr = np.frombuffer(raw[:n * ww * hh * 3], np.uint8).reshape(n, hh, ww, 3)
    return arr, fps, (box["x"], box["y"]) if box else (0, 0)


def _cv_tracker(method):
    import cv2
    mk = []
    for name in (["TrackerCSRT_create"] if method in ("auto", "csrt") else []) + (["TrackerKCF_create"] if method in ("auto", "kcf") else []):
        for mod in (cv2, getattr(cv2, "legacy", None)):
            if mod is not None and hasattr(mod, name):
                mk.append((name.replace("Tracker", "").replace("_create", ""), getattr(mod, name)))
    return mk[0] if mk else (None, None)


def track_frames(frames, x, y, box=70, method="auto", lost=0.45, weak=0.65):
    """follow the point (x, y) (frame pixels) through frames -> [(x, y, confidence)], method used. CSRT / KCF when available, else
    normalised template matching in a search window around the predicted position (velocity), template refreshed slowly, checked
    against the first template (drift guard) and its rotated copies (+-25 / 50 / 75 deg: a diving keeper, a falling player).
    confidence < weak = WEAK (shown red on the sheet), < lost = LOST (the point coasts on its last velocity)."""
    import cv2, numpy as np
    n = len(frames); hh, ww = frames[0].shape[:2]; b = max(8, int(box // 2))
    name, make = _cv_tracker(method)
    out = []
    if make:
        trk = make()
        trk.init(frames[0], (int(x - b), int(y - b), 2 * b, 2 * b))
        for k in range(n):
            ok, r = trk.update(frames[k]) if k else (True, (x - b, y - b, 2 * b, 2 * b))
            out.append((r[0] + r[2] / 2, r[1] + r[3] / 2, 1.0 if ok else 0.0))
        return out, name
    def patch(img, cx, cy):
        x0, y0 = int(round(cx - b)), int(round(cy - b))
        x0 = min(max(x0, 0), ww - 2 * b); y0 = min(max(y0, 0), hh - 2 * b)
        return img[y0:y0 + 2 * b, x0:x0 + 2 * b].astype(np.float32), x0, y0
    tpl0, _, _ = patch(frames[0], x, y)
    while float(tpl0.std()) < 14 and 2 * b * 1.4 < min(ww, hh) / 2:      # a flat patch (one-colour shirt) cannot be matched: grow it
        b = int(b * 1.4); tpl0, _, _ = patch(frames[0], x, y)
    tpl = tpl0.copy()
    rots = []
    for ang in (-25, 25, -50, 50, -75, 75):
        M = cv2.getRotationMatrix2D((b - 0.5, b - 0.5), ang, 1.0)
        rots.append(cv2.warpAffine(tpl0, M, (2 * b, 2 * b), borderMode=cv2.BORDER_REPLICATE))
    cx, cy, vx, vy = float(x), float(y), 0.0, 0.0
    out.append((cx, cy, 1.0))
    for k in range(1, n):
        img = frames[k].astype(np.float32)
        px, py = cx + vx, cy + vy
        R = int(b * 1.6 + 6 + 1.5 * math.hypot(vx, vy))
        x0, y0 = int(max(0, px - b - R)), int(max(0, py - b - R)); x1, y1 = int(min(ww, px + b + R)), int(min(hh, py + b + R))
        reg = img[y0:y1, x0:x1]
        best = None
        if reg.shape[0] > 2 * b and reg.shape[1] > 2 * b:
            def try_(tp, wgt):
                nonlocal best
                res = cv2.matchTemplate(reg, tp, cv2.TM_CCOEFF_NORMED)
                _, mv, _, ml = cv2.minMaxLoc(res)
                mv *= wgt
                if best is None or mv > best[0]:
                    best = (mv, x0 + ml[0] + b, y0 + ml[1] + b)
            try_(tpl, 1.0); try_(tpl0, 0.97)
            if best[0] < 0.75:                           # the subject turned / fell: rotated copies of the first template
                for rt in rots:
                    try_(rt, 0.95)
        if best and best[0] >= lost:
            nx, ny = best[1], best[2]
            vx, vy = 0.6 * vx + 0.4 * (nx - cx), 0.6 * vy + 0.4 * (ny - cy)
            cx, cy = nx, ny
            p2, _, _ = patch(frames[k], cx, cy)
            if best[0] > 0.6 and p2.shape == tpl.shape:
                tpl = 0.85 * tpl + 0.15 * p2
            out.append((cx, cy, round(best[0], 3)))
        else:                                            # lost: coast on the velocity
            cx, cy = px, py; vx, vy = vx * 0.8, vy * 0.8
            out.append((cx, cy, round(best[0], 3) if best else 0.0))
    return out, "template"


def track(slug, src, t0, x, y, until=None, box=70, step=0.1, shot=None, method="auto", at=None, fit=None, xf=None, pre=None, sheet=True, offset=(0, 0)):
    """follow a subject from (x, y) OUTPUT pixels at source second t0 -> {"path": output-time points, "spath": source-time points}.
    Seed on the BODY (shirt / torso, box ~ its width): an edge point (top of a head over a crowd) tracks the background.
    offset = (dx, dy) added to every output point (track the torso, write the head top: --offset 0 -120)"""
    fr = _framing(slug, src, t0, shot)
    if fit:
        fr["fit"] = fit
    if xf is not None:
        fr["x"] = xf
    if pre is not None:
        fr["pre"] = pre
    t1 = until if until is not None else t0 + 3.0
    a, b = (t0, t1) if t1 >= t0 else (t1, t0)
    half = 2 if box >= 60 else 1                         # small subjects are tracked at full output resolution
    frames, fps, (bx, by) = _frames(fr, a, b, half)
    if not len(frames):
        sys.exit("[track] no frames decoded (check src / times)")
    k0 = 0 if t1 >= t0 else len(frames) - 1
    order = list(range(k0, len(frames))) if t1 >= t0 else list(range(k0, -1, -1))
    seq = [frames[k] for k in order]
    res, used = track_frames(seq, (x - bx) / half, (y - by) / half, box / half, method)
    pts = {order[j]: (r[0] * half + bx, r[1] * half + by, r[2]) for j, r in enumerate(res)}
    ks = sorted(pts)
    stimes = [a + k / fps for k in ks]
    spath, path, lost, weak = [], [], [], []
    nxt = a; dx, dy = map(float, offset or (0, 0))
    for k, st in zip(ks, stimes):
        px, py, c = pts[k]
        if c < 0.45:
            lost.append(round(st, 2))
        elif c < 0.65:
            weak.append(round(st, 2))
        if st + 1e-6 >= nxt:
            spath.append([round(st, 3), round(px + dx, 1), round(py + dy, 1)]); nxt += step
    out_t0 = at if at is not None else (None if fr["t"] is None else fr["t"] + (a - fr["in"]) / fr["speed"])
    if out_t0 is not None:
        base = a if at is None else t0
        path = [[round(out_t0 + (st - base) / fr["speed"], 3), px, py] for st, px, py in spath]
    def ranges(vs):
        rr = []
        for v in vs:
            if rr and v - rr[-1][1] <= 0.15:
                rr[-1][1] = v
            else:
                rr.append([v, v])
        return rr
    rng, wrng = ranges(lost), ranges(weak)
    name = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(P(slug, "out"), exist_ok=True)
    res_d = {"src": src, "t0": t0, "until": t1, "method": used, "fit": fr["fit"], "path": path, "spath": spath, "lost": rng, "weak": wrng}
    jf = P(slug, "out", f"track_{name}_{t0:g}.json")
    json.dump(res_d, open(jf, "w"), indent=0)
    print(f"[track] {name} {a:.2f}-{b:.2f}s ({len(frames)} frames, {used}, framing {fr['fit']}) -> {len(spath)} points")
    if path:
        print('"path": ' + json.dumps(path))
    else:
        print("[track] output times unknown (no build yet): use \"spath\" in replay marks, or run build first / pass --at <output t of src_t0>")
    print('"spath": ' + json.dumps(spath))
    for lo, hi in rng:
        print(f"[track] LOST {lo:.2f}-{hi:.2f}s (source) - look at the sheet; re-seed: track {slug} {src} {lo:.2f} <x> <y>")
    for lo, hi in wrng:
        print(f"[track] WEAK {lo:.2f}-{hi:.2f}s (source, low match) - check those frames on the sheet (red); re-seed there if the circle drifted")
    if sheet:
        _track_sheet(slug, frames, fps, a, {k: (v[0] + dx, v[1] + dy, v[2]) for k, v in pts.items()}, half, (bx, by), P(slug, "out", f"track_{name}_{t0:g}.jpg"))
    print(jf)
    return res_d


def _track_sheet(slug, frames, fps, a, pts, half, off, out):
    """the tracked point every 0.25 s on a crop around the whole path (green = sure, red = WEAK / LOST), output pixels on the edge"""
    from PIL import Image, ImageDraw
    n = len(frames); every = max(1, int(round(fps * 0.25)))
    idx = list(range(0, n, every))[:24]
    fh, fw = frames[0].shape[:2]
    xs = [(v[0] - off[0]) / half for v in pts.values()]; ys = [(v[1] - off[1]) / half for v in pts.values()]
    m = 200 / half
    x0, x1 = max(0, min(xs) - m), min(fw, max(xs) + m); y0, y1 = max(0, min(ys) - m), min(fh, max(ys) + m)
    side = max(x1 - x0, y1 - y0, 360 / half)                  # a square crop around the path
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x0, y0 = int(max(0, min(fw - side, cx - side / 2))), int(max(0, min(fh - side, cy - side / 2)))
    side = int(min(side, fw - x0, fh - y0))
    tw = th = 300
    cols = min(8, len(idx)); rows = (len(idx) + cols - 1) // cols
    S = Image.new("RGB", (cols * tw, rows * (th + 18)), "#111"); d = ImageDraw.Draw(S)
    for j, k in enumerate(idx):
        im = Image.fromarray(frames[k][y0:y0 + side, x0:x0 + side, ::-1]).resize((tw, th))
        dd = ImageDraw.Draw(im)
        c = pts.get(k, (0, 0, 1))[2]
        if k in pts:
            px, py = pts[k][0], pts[k][1]
            sx = ((px - off[0]) / half - x0) * tw / side; sy = ((py - off[1]) / half - y0) * th / side
            col = (60, 255, 90) if c >= 0.65 else (255, 60, 60)
            dd.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], outline=col, width=3); dd.line([sx - 20, sy, sx + 20, sy], fill=col)
            dd.text((4, th - 14), f"{px:.0f},{py:.0f}", fill=col)
        x, y = (j % cols) * tw, (j // cols) * (th + 18)
        S.paste(im, (x, y + 18)); d.text((x + 4, y + 3), f"src {a + k / fps:.2f}s" + ("" if c >= 0.65 else (" WEAK" if c >= 0.45 else " LOST")), fill="yellow")
    S.save(out, quality=85); print(out)


# ================================================================ snap: real frames of the built page before rendering
def snapshot(slug, times, cols=5):
    """HyperFrames snapshots of projects/<slug>/hf_short at the given seconds -> out/snaps/*.png + out/snaps.jpg (a contact sheet with
    the times): check device positions in ~30 s instead of a full render"""
    from PIL import Image, ImageDraw
    from studio import shorts as S
    hf = P(slug, "hf_short"); od = P(slug, "out", "snaps")
    if not os.path.exists(os.path.join(hf, "index.html")):
        sys.exit("build first: python -m studio.shorts build " + slug)
    shutil.rmtree(od, ignore_errors=True); os.makedirs(od, exist_ok=True)
    ts = ",".join(f"{float(x):.3f}" for x in times)
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    r = subprocess.run(S.hf_cmd() + ["snapshot", hf, "--at", ts, "--no-end", "-o", od, "--describe", "false"], cwd=ROOT, capture_output=True,
                       text=True, errors="replace")
    fs = sorted(f for f in os.listdir(od) if f.lower().endswith(".png") and f.startswith("frame-"))
    if not fs:
        print(r.stdout[-800:], r.stderr[-800:]); sys.exit("[snap] no frames")
    tw, th = 270, 480
    rows = (len(fs) + cols - 1) // cols
    sh = Image.new("RGB", (cols * tw, rows * (th + 20)), "#111"); d = ImageDraw.Draw(sh)
    for k, f in enumerate(fs):
        im = Image.open(os.path.join(od, f)).convert("RGB").resize((tw, th))
        x, y = (k % cols) * tw, (k // cols) * (th + 20)
        sh.paste(im, (x, y + 20)); d.text((x + 4, y + 4), f"{times[k] if k < len(times) else f}", fill="yellow")
    out = P(slug, "out", "snaps.jpg"); sh.save(out, quality=88); print(out)
    return out


# ================================================================ 12. more visual-shorts devices (research/overnight_v3/SHORTS_CORE.md 6)
def strobe(D, t, dur=0.6, mode="bw", every=2, **_):
    """impact flicker on the shot under it: grayscale (or invert) on / off every `every` frames (tl.set on the shot's filter);
    max ONE per short (photosensitivity) - a 2nd one is skipped"""
    if getattr(D, "_sd_strobes", 0) >= 1:
        print(f"[shortdevices] strobe at {t:.2f}s skipped: max one strobe per short (photosensitivity)"); return
    D._sd_strobes = 1
    dur = min(float(_dur(D, "strobe", t, dur, 0.6)), 1.0)
    f = "grayscale(1) contrast(1.15)" if mode == "bw" else "invert(1)"
    step = max(1, int(every)) / float(getattr(D, "fps", 30) or 30)
    try:
        k = D.shot_at(t)
    except Exception:
        k = 0
    sel = f"#w{k}i"
    n, tt = 0, t
    while tt < t + dur - 1e-3:
        D.js.append(f'tl.set("{sel}",{{filter:"{f if n % 2 == 0 else "none"}"}},{tt:.3f});')
        tt += step; n += 1
    D.js.append(f'tl.set("{sel}",{{filter:"none"}},{t + dur:.3f});')
    _mark(D, t, t + dur)
    _sfx(D, t, "glitch", 0.14)


def tally(D, t, dur=3.0, items=None, ticks=None, x=None, y=None, color=CYAN, size=64, **_):
    """HUD tally (HD16 39 / 39 -> 40): a row per item = round face (image or emoji) + a count in a cyan pill; a tick [t, item, n]
    sets the count, bumps the pill 1.2x and flashes it white"""
    items = list(items or [])
    if not items:
        return
    dur = _cap_total(D, t, _dur(D, "tally", t, dur, 3.0))
    ax, ay, aw, ah = area(D); i = D.uid("ty"); _jslib(D)
    x = ax + 40 if x is None else x; y = top_y(D, 50 if ay else 160) if y is None else y
    rows = ""
    for k, it in enumerate(items):
        fc = it.get("face")
        face = ""
        if fc and os.path.splitext(str(fc))[1].lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            ff = _file(D, fc)
            face = f'<img src="{D.media(ff)}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:3px solid #fff">' if ff else ""
        elif fc:
            face = _icon_html(D, {"emoji": fc}, size, f"{i}e{k}")
        rows += (f'<div class="tyr" style="display:flex;align-items:center;gap:14px;margin-bottom:12px">{face}<span class="typ typ{k}" '
                 f'style="display:inline-block;min-width:{size * 1.3:.0f}px;text-align:center;background:{color};color:#00141a;font-family:STxt;'
                 f'font-weight:900;font-size:{size * 0.62:.0f}px;line-height:1;padding:8px 16px;border-radius:999px;box-shadow:0 4px 12px rgba(0,0,0,.45);'
                 f'transform-origin:30% 50%"><span class="tyv">{esc(it.get("n", 0))}</span></span></div>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;'
                 f'z-index:26"><div class="tyi">{rows}</div></div>')
    D.js.append(f'tl.fromTo("#{i} .tyr",{{x:-30,opacity:0}},{{x:0,opacity:1,duration:0.35,ease:"expo.out",stagger:0.08}},{t:.3f});')
    for k, it in enumerate(items):
        K = [[t, it.get("n", 0)]]
        for tk in ticks or []:
            if int(tk[1]) == k:
                tt = _when(D, tk[0], t); K.append([round(tt, 3), tk[2]])
                D.js.append(f'tl.fromTo("#{i} .typ{k}",{{scale:1.2,backgroundColor:"#ffffff"}},{{scale:1,backgroundColor:"{color}",duration:0.3,'
                            f'ease:"power2.out"}},{tt:.3f});')
                _sfx(D, tt, "pop", 0.14)
        K.sort(key=lambda q: q[0])
        _driver(D, t, dur, f'document.querySelector("#{i} .typ{k} .tyv").textContent=SDS({json.dumps(K)},tt);')
    D.js.append(f'tl.to("#{i} .tyi",{{opacity:0,duration:0.15,ease:"power2.in"}},{t + dur - 0.15:.3f});')


SAY_STYLES = {"yellow": (YELLOW, "#111"), "green": (GREEN, "#06210d"), "black": ("rgba(0,0,0,.86)", "#fff")}


def say(D, t, dur=1.6, text="", x=540, y=800, path=None, icon=None, style="yellow", size=40, quotes=True, **p):
    """a player's "speech" tag ("PASS ME", "WAIT FOR IT"): small rounded box with quotes + an emoji icon, tail pointing at x / y (above
    the player), pops in 0.15 s, follows `path`. Viewer-side words only - never put invented words in a real person's mouth."""
    dur = _dur(D, "say", t, dur, 1.6)
    if not p.get("_cross") and not _raw(D, "say", t).get("cross"):
        dur = min(dur, _shot_end(D, t) - t)
    dur = _cap_total(D, t, dur)
    bg, fg = SAY_STYLES.get(style, SAY_STYLES["yellow"])
    path = _smooth(_resolve_path(D, path)) if path else None
    if path:
        x, y = path[0][1], path[0][2]
    i = D.uid("sy")
    ic = _icon_html(D, {"emoji": icon}, size * 1.1, f"{i}i") if icon else ""
    txt = f"\u201c{esc(str(text).upper())}\u201d" if quotes else esc(str(text).upper())
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x}px;top:{y}px;'
                 f'width:0;height:0;z-index:26"><div class="syi" style="position:absolute;left:0;bottom:16px;transform:translateX(-50%);'
                 f'transform-origin:50% 100%;white-space:nowrap"><div style="display:flex;align-items:center;gap:10px;background:{bg};color:{fg};'
                 f'font-family:STxt;font-weight:900;font-size:{size}px;line-height:1;padding:12px 20px;border-radius:18px;box-shadow:0 6px 16px rgba(0,0,0,.45)">'
                 f'{ic}<span>{txt}</span></div><div style="position:absolute;left:50%;bottom:-14px;margin-left:-12px;width:0;height:0;'
                 f'border-left:12px solid transparent;border-right:12px solid transparent;border-top:15px solid {bg}"></div></div></div>')
    D.js.append(f'tl.fromTo("#{i} .syi",{{scale:0.4,opacity:0}},{{scale:1,opacity:1,duration:0.15,ease:"back.out(2)"}},{t:.3f});')
    if path:
        _follow(D, f"#{i}", [q for q in path if q[0] <= t + dur + 0.2])
    D.js.append(f'tl.to("#{i} .syi",{{opacity:0,scale:0.85,duration:0.12,ease:"power2.in"}},{t + dur - 0.12:.3f});')
    _sfx(D, t, "pop", 0.14)


def grid(D, t, dur=2.5, cells=None, emoji=None, labels=None, divider=GREEN, **_):
    """the "A vs B vs C" recap ending: 2-3 panels stacked over the picture (video "src"+"in" / "img" / "emoji"), a neon divider, an
    optional label + verdict emoji per cell (slams in, staggered). Full-picture: captions hide."""
    cells = list(cells or [])[:3]
    if len(cells) < 2:
        print("[shortdevices] grid needs 2-3 cells"); return
    dur = _cap_total(D, t, _dur(D, "grid", t, dur, 2.5))
    ax, ay, aw, ah = area(D); n = len(cells); ch = ah / n; i = D.uid("gd")
    em = list(emoji or []) + [None] * n; lb = list(labels or []) + [None] * n
    body = ""
    for k, c in enumerate(cells):
        med = _media_box(D, c, aw, ch, t, dur, i, k)
        lab = c.get("label") or lb[k]
        body += (f'<div class="gc gc{k}" style="position:absolute;left:{ax}px;top:{ay + k * ch:.0f}px;width:{aw}px;height:{ch:.0f}px;overflow:hidden">{med}'
                 + (f'<div style="position:absolute;left:36px;bottom:26px;font-family:STxt;font-weight:900;font-size:58px;color:#fff;text-transform:uppercase;'
                    f'-webkit-text-stroke:8px #000;paint-order:stroke fill;text-shadow:0 4px 10px rgba(0,0,0,.7)">{esc(lab)}</div>' if lab else "") + '</div>')
        if k:
            body += (f'<div style="position:absolute;left:{ax}px;width:{aw}px;top:{ay + k * ch - 4:.0f}px;height:8px;background:{divider};'
                     f'box-shadow:0 0 14px {divider},0 0 34px {divider}88"></div>')
        e = c.get("emoji_verdict") or em[k]
        if e:
            f = SS._twemoji(e)
            if f:
                body += (f'<img class="ge ge{k}" src="{D.media(f)}" style="position:absolute;left:{ax + aw - 200:.0f}px;top:{ay + k * ch + ch / 2 - 80:.0f}px;'
                         f'width:160px;height:160px;filter:drop-shadow(0 8px 12px rgba(0,0,0,.5))">')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="inset:0;z-index:31;'
                 f'background:#000">{body}</div>')
    for k in range(n):
        D.js.append(f'tl.fromTo("#{i} .gc{k}",{{xPercent:{-100 if k % 2 == 0 else 100}}},{{xPercent:0,duration:0.4,ease:"expo.out"}},{t + 0.1 * k:.3f});')
        D.js.append(f'tl.fromTo("#{i} .ge{k}",{{scale:4,opacity:0}},{{scale:1,opacity:1,duration:0.25,ease:"expo.out"}},{t + 0.45 + 0.15 * k:.3f});')
    _sfx(D, t, "whoosh", 0.14); _sfx(D, t + 0.45, "impact", 0.14)
    D.hide_caps(t, t + dur); _mark(D, t)


SILHOUETTE = ("M50 8 C62 8 70 17 70 30 C70 43 62 52 50 52 C38 52 30 43 30 30 C30 17 38 8 50 8 Z "
              "M14 118 C14 84 28 62 50 62 C72 62 86 84 86 118 Z")


def silhouette(D, t, dur=None, slots=4, fill=None, y=None, size=210, names=True, **_):
    """line-up reveal: N black person silhouettes in a row; on the word that names each player its slot flips (0.3 s) to his
    cut-out / photo ("fill": [{"slot": 1, "img": "cut/x.png", "at": "Name", "name": "X"}]) - our own cut-outs of CC photos only"""
    n = max(1, int(slots)); fill = list(fill or [])
    dur = _cap_total(D, t, _dur(D, "silhouette", t, dur or 4.0, 4.0))
    ax, ay, aw, ah = area(D); i = D.uid("sh")
    yy = y if y is not None else ay + ah * (0.65 if ay else 0.66)
    gap = (aw - n * size) / (n + 1)
    body = ""
    for k in range(n):
        cx = ax + gap + k * (size + gap)
        fl = next((f for f in fill if int(f.get("slot", 0)) == k + 1), None)
        img = ""
        if fl and fl.get("img"):
            ff = _file(D, fl["img"])
            if ff:
                img = (f'<div class="shb" style="position:absolute;inset:0;transform:scaleX(0)"><img src="{D.media(ff)}" style="width:100%;height:100%;'
                       f'object-fit:cover;object-position:50% 20%;border-radius:18px;border:4px solid #fff;box-shadow:0 10px 24px rgba(0,0,0,.5)"></div>')
        nm = (f'<div class="shn" style="position:absolute;left:-20px;right:-20px;top:{size * 1.22 + 10:.0f}px;text-align:center;font-family:STxt;'
              f'font-weight:900;font-size:34px;color:#fff;text-transform:uppercase;-webkit-text-stroke:6px #000;paint-order:stroke fill;opacity:0">'
              f'{esc(fl.get("name", ""))}</div>') if (fl and names and fl.get("name")) else ""
        body += (f'<div class="shs shs{k}" style="position:absolute;left:{cx:.0f}px;top:{yy - size * 0.6:.0f}px;width:{size}px;height:{size * 1.2:.0f}px">'
                 f'<svg class="sha" viewBox="0 0 100 120" width="{size}" height="{size * 1.2:.0f}" style="position:absolute;inset:0;overflow:visible;'
                 f'filter:drop-shadow(0 0 2px rgba(255,255,255,.7)) drop-shadow(0 10px 16px rgba(0,0,0,.6))"><path d="{SILHOUETTE}" fill="#0a0a0a"/></svg>'
                 f'{img}{nm}</div>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="inset:0;z-index:27;'
                 f'pointer-events:none">{body}</div>')
    D.js.append(f'tl.fromTo("#{i} .shs",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.4,ease:"expo.out",stagger:0.07}},{t:.3f});')
    for fl in fill:
        k = int(fl.get("slot", 1)) - 1
        if not 0 <= k < n:
            continue
        tf = _when(D, fl.get("at", fl.get("t")), t + 0.5)
        D.js.append(f'tl.to("#{i} .shs{k} .sha",{{scaleX:0,duration:0.15,ease:"power2.in"}},{tf:.3f});'
                    f'tl.fromTo("#{i} .shs{k} .shb",{{scaleX:0}},{{scaleX:1,duration:0.15,ease:"power2.out"}},{tf + 0.15:.3f});'
                    f'tl.fromTo("#{i} .shs{k} .shn",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.25,ease:"expo.out"}},{tf + 0.2:.3f});')
        _sfx(D, tf, "whoosh", 0.12)
    D.js.append(f'tl.to("#{i} .shs",{{opacity:0,duration:0.18,ease:"power2.in"}},{t + dur - 0.18:.3f});')


# ================================================================ registry
DEVICES = {"rankcard": rankcard, "replay": replay, "trajectory": trajectory, "tag": tag, "vtext": vtext, "tint": tint, "meter": meter,
           "choice": choice, "versus": versus, "pill": pill, "badge": badge, "table": table,
           "scribble": scribble, "harrow": harrow, "hlabel": hlabel, "drawline": drawline, "band": band, "sticker": sticker, "flash_open": flash_open,
           "strobe": strobe, "tally": tally, "say": say, "grid": grid, "silhouette": silhouette}
# the GTA UI devices' Shorts devices (2026-11-22, ported from the MIT library echris6/gta-components - THIRD_PARTY_NOTICES.md):
# objective, result, tier, reply - each studio/gtaui/<what>.py SHORTS, gathered from the modules studio/motion_gtaui.py loaded (a
# module that failed to load brings none), never over a device name taken already; their keys + shorts.json examples are in the
# studio/shortstyles.py docstring (reply: hand plans only - a real comment the member gives)
try:
    from studio import motion_gtaui as _gu
    for _m in _gu.MODULES:
        for _k, _v in (getattr(_m, "SHORTS", None) or {}).items():
            if callable(_v) and _k not in DEVICES and _k not in SS.DEVICES:
                DEVICES[_k] = _v
except Exception as _e:                                # noqa: BLE001 - a Short never stops for them (said)
    print(f"[shortdevices] the GTA UI devices are not loaded: {_e}")
_EXIT = re.compile(r'tl\.to\(("[^"]+"|\[[^\]]+\]),\{opacity:0[^{}]*?duration:([\d.]+)[^{}]*\},([\d.]+)\);')


def _hard_kills(fn):
    """after a device runs: every exit fade (tl.to(sel, {opacity:0, ...duration}, t)) gets a tl.set(sel, {opacity:0}, t + duration) hard kill,
    so a renderer that seeks non-linearly never lands on a stale half-faded element (HyperFrames lint gsap_exit_missing_hard_kill)"""
    def run_(D, *a, **k):
        n = len(D.js)
        r = fn(D, *a, **k)
        add = []
        for line in D.js[n:]:
            for sel, d, t in _EXIT.findall(line):
                add.append(f'tl.set({sel},{{opacity:0}},{float(t) + float(d):.3f});')
        D.js.extend(add)
        return r
    run_.__dict__.update(getattr(fn, "__dict__", None) or {})     # (its own marks too: the GTA UI reply's hand_only)
    run_.__name__ = fn.__name__; run_.__doc__ = fn.__doc__; run_._sd_wrapped = True
    return run_


DEVICES = {k: _hard_kills(v) for k, v in DEVICES.items()}
for _k, _v in list(SS.DEVICES.items()):                 # the classic devices get the same hard kills
    if not getattr(_v, "_sd_wrapped", False) and _k not in DEVICES:
        SS.DEVICES[_k] = _hard_kills(_v)
SS.DEVICES.update(DEVICES)
for _f in FACES:
    if _f not in SS.FACES:
        SS.FACES.append(_f)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m studio.shortdevices", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd")
    a = sp.add_parser("track"); a.add_argument("slug"); a.add_argument("src"); a.add_argument("t0", type=float); a.add_argument("x", type=float)
    a.add_argument("y", type=float); a.add_argument("--until", type=float, default=None); a.add_argument("--box", type=float, default=70)
    a.add_argument("--step", type=float, default=0.1); a.add_argument("--shot", type=int, default=None)
    a.add_argument("--method", default="auto", choices=["auto", "csrt", "kcf", "template"]); a.add_argument("--at", type=float, default=None)
    a.add_argument("--fit", default=None); a.add_argument("--xf", type=float, default=None); a.add_argument("--pre", default=None)
    a.add_argument("--offset", type=float, nargs=2, default=(0, 0), metavar=("DX", "DY"), help="added to every output point (torso -> head top)")
    a = sp.add_parser("beats"); a.add_argument("target"); a.add_argument("--snap", type=float, default=0.12); a.add_argument("--write", action="store_true")
    a = sp.add_parser("demo"); a.add_argument("which", nargs="?", default=None); a.add_argument("--workers", type=int, default=2)
    a.add_argument("--no-render", action="store_true")
    a = sp.add_parser("pitch"); a.add_argument("out"); a.add_argument("scene", nargs="?", default="freekick")
    a = sp.add_parser("snap"); a.add_argument("slug"); a.add_argument("times", help="comma-separated seconds, e.g. 1.2,3.5,7")
    o = ap.parse_args(argv)
    if o.cmd == "track":
        track(o.slug, o.src, o.t0, o.x, o.y, o.until, o.box, o.step, o.shot, o.method, o.at, o.fit, o.xf, o.pre, offset=o.offset)
    elif o.cmd == "beats":
        beats_cli(o.target, o.snap, o.write)
    elif o.cmd == "demo":
        from studio import shortdevices_demo as SD
        SD.demo(o.which, o.workers, not o.no_render)
    elif o.cmd == "snap":
        snapshot(o.slug, [float(x) for x in o.times.split(",") if x.strip()])
    elif o.cmd == "pitch":
        from studio import shortdevices_demo as SD
        SD.pitch(o.out, o.scene)
    else:
        ap.print_help()


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
