# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HEAD CAST STUDIO engine: a member's talking-head recording -> edited in a famous long-form creator's grammar (presets in
studio/headcast_styles.py: gadzhi sander hormozi denzel louiskey leoduff), 16:9 long-form (default) or 9:16 shorts.

It plugs into the facecam editor (studio/facecam.py): same project folder, ingest (WhisperX + faces), cut (jump cuts, face-tracked reframe
to the chosen aspect), nouns / broll (literal b-roll), and facecam.json. When facecam.json "style" is a Head Cast preset, `facecam build /
render / sheet / qc / make` run this module instead of the Clipper 1 build.

  python -m studio.facecam new <slug> <video> --style gadzhi [--aspect 16:9|9:16]
  python -m studio.facecam ingest <slug>  ->  source <slug>  ->  (keep / drop / fix in facecam.json)  ->  cut <slug>
  python -m studio.facecam auto <slug>      style beats from the transcript (numbers, list points, key lines, short punch lines, nouns ->
                                            stickers), spaced by the preset's density rules; manual beats are kept, auto ones replaced
  python -m studio.facecam nouns / broll <slug> --insert    literal b-roll cut-aways (optional, every style)
  python -m studio.facecam make <slug>      build + render + sheet + qc -> out/short.mp4 (+ sheet.jpg, beats.jpg, cuts.jpg, face %)
  python -m studio.facecam ref <slug> <video|link>   an unknown reference -> nearest preset + notes (facecam.json style / ref_notes)

facecam.json keys (on top of the facecam ones: keep / drop / fix / gap / ums / retakes / frame / emph / music / beats):
  "style": "gadzhi", "aspect": "16:9" | "9:16", "accent": "#hex" (replaces the preset accent), "captions": {"mode": "words|keywords|off",
  "n": 3, "y": 1240, "size": 90} (overrides the preset for this aspect), "punch": [1.0, 1.3], "punch_every": 3.0, "push": 0.03,
  "grade": "css filter", "name": "Your Name" (note cards), "music": "gen" | "path.mp3" | null, "music_db": -22, "bpm": 92
Beats (times = output seconds or spoken words like facecam: "word", "word#2", "word@>12.5"; "at" + "until" | "dur"):
  title      text [, icon (emoji), sub (script line), neg]   the preset's title: gadzhi lower-third caps / hormozi yellow keyword line /
                                                              louiskey + denzel side text (lead + bold line + accent word)
  side_text  lead, text ("main line with *accent*"), side left|right (default: away from the face)
  keyword    text, neg (red)              yellow caps line at the bottom (hormozi), any style
  stat       value, from, prefix, suffix, dec, lead, tail, icon   counter beside the face (red number / black card / yellow outlined)
  note       text (default: the words spoken), name           dark card typing in beside the face (hormozi)
  side_card  label, icon, value                             black card with a white rim beside the face (gadzhi)
  progress   items [{label, emoji, pct}]                    pill bar filling segment by segment (gadzhi)
  notif      items [{title, sub, icon}]                     white notification cards stacking top-right (louiskey)
  sticker    emoji | img, pos corner|side                   object / emoji pop (leoduff / louiskey / gadzhi floating icon)
  slam       text (default: the words spoken), icons [emoji] FULL SCREEN on the style's stage (purple / topographic / light / white)
  chapter    num, of, title                                 FULL SCREEN list tracker (dial / redacted list / big numeral)
  bars       items [{label, value}], prefix, title          FULL SCREEN glowing bar chart on a dark grid (sander)
  broll      src, in, motion, over (side window) - as facecam (always moving, literal); a cover picture is cropped toward the last eye
             position (eye trace) unless "x" is given
  back_title text (default the key 2-3 words)             big caps text BEHIND the speaker (person matte), rises from behind, expo.out
  + the short-form presets' devices / caption kinds (notes, roll_number, hook_band, title_box, banner, label_arrow, draw_arrow,
    flat_card, tier_board + tier, price_tag, badge) and the premise pack (object_label, money_float, name_tag, cta_arrow, any preset):
    studio/headcast_short.py docstring
  any beat   "behind": true                              sits between the background and the matted speaker (like back_title)
  talkfx     fx, + the effect's params                   a talking-head effect pre-rendered on face.mp4 (studio/talkfx: `python -m
             studio.talkfx list / info <fx>`) with this build's own camera (shots, creeps, settle, push-ins) baked in, inside #facew
             with the preset's grade; no person matte / background separation / back_title inside it; window layouts skip it
Polish (headcast_styles "polish", facecam.json "polish": {...} overrides; build prints what it did): settle 1.12 -> 1.0 on the first frame;
  smooth push-ins (power3.inOut .45 s, +amt) on the key lines = payoff / emph words / title / stat beats (~1 per 11 s, "smooth_max": N),
  a push that meets a cut accelerates into it (power2.in, the cut on the fastest frame); slow pushes ease sine.inOut (never linear);
  "bg": background blur / dim behind the sharp matted speaker on those lines (masks cached per face video, "matte_step" 2 = a new
  mask every 2nd frame on CPU, "matte": false = off); entrances expo.out without overshoot in premium styles ("ease": "expo");
  film finish after the render (facecam.finish): grain, vignette, tmix motion blur only in the zoom windows, edge-only chromatic
  aberration on full-screen transitions (RONA_NO_FINISH=1 skips it). Checks: entrance lint (no element appears without motion or a
  sound -> a quiet click is added), eye trace (focus jump > 30 % of the frame at a cut -> printed, red on cuts.jpg), `auto` skips
  low-value titles ("A REALLY FUN TIME": no number / name / emph / strong content word).
Rules: the face stays the biggest share (build prints face %; aim >= 60 % for 16:9, the qc measures it on the render); graphics are
accents; full-screen graphics never in the first 2.5 s (hook on the face) nor on the last sentence (payoff on the face).
Density guard (studio/density.py): build / auto keep graphics <= 25 %, full-screen devices >= 7 s apart, >= 1.5 s between graphic beats,
face + b-roll >= 70 % (facecam.json "density", the member's rules.txt / job.json options.rules win); `make --strict` trims decorative beats.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, random, re, shutil, subprocess, sys
from studio.clipper import P, jl, run, esc, page
from studio import clipper1 as C1B, headcast_styles as HS, progress
from studio import facecam as FC
from studio import headcast_short as HSH
from studio.density import CAPTION_LAYER as DG_CAPTION_LAYER

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
POL = {"smooth": 0, "settle": 0, "ease": "back", "grain": 0, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .14}
FULL = {"slam", "chapter", "bars"}                # full-screen device types (+ broll without "over")
LOW = {"title_lower", "keyword", "progress"}      # bottom-area devices: running captions hide under them
ft, to, st = C1B.ft, C1B.to, C1B.st
_rgba = C1B._rgba


def _ol(px, c="#000"):
    """text outline via shadows (8 directions) + a soft drop"""
    d = [(px, 0), (-px, 0), (0, px), (0, -px), (px, px), (-px, px), (px, -px), (-px, -px)]
    return ",".join(f"{x}px {y}px 0 {c}" for x, y in d) + f",0 {px * 2}px {px * 5}px rgba(0,0,0,.55)"


def _acc(text):
    """'main line with *accent*' -> [(word, is_accent)]"""
    out = []
    for m in re.finditer(r"\*([^*]+)\*|(\S+)", text or ""):
        if m.group(1):
            out += [(w, True) for w in m.group(1).split()]
        else:
            out.append((m.group(2), False))
    return out


# ================================================================ the build context
class B:
    def __init__(self, slug, hf=True):
        self.slug = slug
        self.cfg = FC.cfg_of(slug)
        self.p = HS.preset(self.cfg.get("style"))
        if not self.p:
            sys.exit(f"[headcast] facecam.json style {self.cfg.get('style')} is not a Head Cast preset (python -m studio.headcast_styles)")
        self.c = dict(self.p["c"])
        if self.cfg.get("accent"):
            self.c["ac"] = self.cfg["accent"]
        self.W, self.H = FC.dims(self.cfg); self.wide = self.W > self.H
        self.cj = jl(P(slug, "cut.json")) or sys.exit("[headcast] run `python -m studio.facecam cut` first")
        fx = {k.lower(): v for k, v in (self.cfg.get("fix") or {}).items()}
        self.words = [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words.json"))["words"]]
        face_len = FC._dur(P(slug, "face.mp4"))
        self.total = round(min(face_len - 0.04, self.words[-1]["e"] + float(self.cfg.get("end_pad", 0.55))) * FPS) / FPS
        self.hf = P(slug, "hf_short") if hf else None
        self.sfx_list, self.last_sfx = [], {}
        self.K = C1B.Kit(self.hf, "neon", self.words, sfx=self.snd, emph=self.cfg.get("emph"))
        self.caps_hide = []
        self.pol = dict(POL, **(self.p.get("polish") or {}), **(self.cfg.get("polish") or {}))
        self.prem = self.pol.get("ease") == "expo"         # premium styles: entrances without overshoot (expo.out)
        self.FZ = "#fz"                                    # face transform targets ("#fz,#mz" when the person matte layer is on)
        self.shots, self.behind_z = [], None
        self.window = None
        if self.p.get("layout") == "window" and not self.wide:      # framed: everything inside a rounded square window on black
            self.window = dict({"x": 40, "y": 460, "w": 1000, "h": 1000, "r": 24}, **(self.p.get("window") or {}), **(self.cfg.get("window") or {}))
        self._track_faces()

    def ease_in(self, back="back.out(1.6)"):
        """entrance ease: expo.out (fast start, long soft stop, no overshoot) in premium styles, the bounce elsewhere"""
        return "expo.out" if self.prem else back

    # ---- sound
    def snd(self, t, kind, vol):
        if os.environ.get("RONA_NO_AUTO_SFX"):           # sound-design agent mode: its cues are mixed in after the render
            return
        if not kind or t > self.total - 0.05 or any(abs(t - x[1]) < 0.09 and x[3] == kind for x in self.sfx_list):
            return
        f = C1B.pick_sfx(kind, len(self.sfx_list) * 7 + int(t * 10), self.last_sfx.get(kind))
        if not f:
            return
        self.last_sfx[kind] = f
        self.sfx_list.append((f, max(t, 0), round(vol * (0.5 if t < 1.0 else 1), 3), kind))

    def sfx(self, t, role, vol=.2):
        self.snd(t, (self.p.get("sfx") or {}).get(role, role if role in ("whoosh", "typing", "impact", "cash", "ding", "click", "riser", "pop", "swoosh") else None), vol)

    # ---- the speaker's face position on the output frame
    def _track_faces(self):
        fc = jl(P(self.slug, "faces.json"), {"samples": []}); info = jl(P(self.slug, "info.json"))
        cw, ch, y0 = self.cj["crop"]; pieces = self.cj["pieces"]; xs = self.cj["x"]
        pad = self.wide and info["h"] > info["w"]
        big = lambda fs: max(fs, key=lambda f: f[2] * f[3])
        smp = [(s[0], big(s[1])) for s in fc["samples"] if s[1]]
        out, off = [], 0.0
        for k, (a, b) in enumerate(pieces):
            d = round((b - a) * FPS) / FPS; xa, xb = xs[k]
            for ts, (fx, fy, fw, fh) in smp:
                if a - .25 <= ts <= b + .25:
                    u = min(max(ts - a, 0), d)
                    if pad:
                        sc = self.H / info["h"]; ox = (self.W - info["w"] * sc) / 2
                        X, Y, S = ox + (fx + fw / 2) * sc, (fy + .42 * fh) * sc, fw * sc
                    else:
                        cx0 = xa + (xb - xa) * min(u / max(d, .01), 1); k_ = self.W / cw
                        X, Y, S = (fx + fw / 2 - cx0) * k_, (fy + .42 * fh - y0) * k_, fw * k_
                    out.append((off + u, X, Y, S))
            off += d
        self.ftrack = sorted(out)

    def face(self, a=0.0, b=None):
        """median (x, eye y, face width) in output px between a and b"""
        b = self.total if b is None else b
        sel = [f for f in self.ftrack if a - .3 <= f[0] <= b + .3] or self.ftrack
        if not sel:
            return self.W / 2, self.H * .36, self.W * (.12 if self.wide else .3)
        med = lambda i: sorted(x[i] for x in sel)[len(sel) // 2]
        return med(1), med(2), med(3)

    def scale_at(self, t):
        """(scale, origin x, origin y) of the face layer at t (the planned shot; pushes ignored)"""
        for a, b, sc, ox, oy in self.shots:
            if a - .01 <= t < b:
                return sc, ox, oy
        return 1.0, self.W / 2, self.H * .36

    def side(self, a, b, want=None):
        """'left' / 'right' column for a beside-the-face device: away from the face"""
        if want in ("left", "right"):
            return want
        x, _, _ = self.face(a, b)
        return "right" if x < self.W / 2 else "left"

    def column(self, side, w):
        """x of a column of width w beside the face (16:9) / centred (9:16)"""
        if not self.wide:
            return (self.W - w) / 2
        fx, _, fw = self.face()
        if side == "right":
            return min(self.W - w - 90, max(fx + fw * 1.25, self.W * .58))
        return max(90, min(fx - fw * 1.25 - w, self.W * .42 - w))

    def spoken(self, t, e):
        return [w for w in self.words if t - .05 <= w["s"] < e - .05]

    def clip(self, i, t, dur, z, inner, style=""):
        if self.behind_z is not None and z < 45:          # a "behind": true beat sits between the face and the matted speaker
            z = self.behind_z
        self.K.els.append(f'<div id="{i}" class="clip hc" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{self.K.track()}" '
                          f'style="position:absolute;inset:0;z-index:{z};overflow:hidden;pointer-events:none;{style}">{inner}</div>')
        self.K.mark(t)
        return i

    def font(self, role):
        return f"'{self.p[role]}'"


# ================================================================ devices (each: fn(Bd, b) -> element id; b has t, e + params)
def _fit(text, size, width, k=.6):
    return int(max(24, min(size, width / max(len(text), 1) / k)))


def _whole(sp):
    """spoken words of a beat without the stray start of the NEXT sentence ("... aka just me. And")"""
    ends = [k for k, w in enumerate(sp[:-1]) if re.search(r"[.?!]['\"]?$", w["w"])]
    return sp[:ends[-1] + 1] if ends and ends[-1] >= 2 else sp


def _exit(Bd, i, e, kind="fade"):
    if kind == "slide":
        to(Bd.K, f"#{i}", e - .22, {"opacity": 0, "y": -18, "filter": "blur(8px)", "duration": .2, "ease": "power2.in"})
    else:
        to(Bd.K, f"#{i}", e - .22, {"opacity": 0, "duration": .2, "ease": "power1.in"})


def d_title(Bd, b):
    kind = b.get("kind") or Bd.p.get("title", "lower")
    if kind == "keyword":
        return d_keyword(Bd, b)
    if kind in ("side", "card"):
        return d_side_text(Bd, b)
    if kind == "none":
        return None
    # lower-third (gadzhi): caps title on a black gradient, icon, script sub-line
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("lt")
    text = (b.get("text") or " ".join(C1B.clean(w["w"]) for w in _whole(Bd.spoken(t, e)))).upper()
    fs = _fit(text, b.get("size") or (90 if Bd.wide else 80), W * (.8 if Bd.wide else .86), .66)
    y = (H - 150) if Bd.wide else int(H * .735)
    ic = K.emoji(b["icon"], int(fs * 1.15), "vertical-align:middle;margin-right:22px;position:relative;top:-6px") if b.get("icon") else ""
    sub = (f'<div id="{i}_s" style="position:absolute;right:{max(W / 2 - min(len(text) * fs * .3, W * .36), 40):.0f}px;top:{y - fs * 2.05:.0f}px;'
           f'transform:rotate(-5deg);transform-origin:100% 50%;font-family:{Bd.font("script")};font-size:{int(fs * .9)}px;color:#FFFFFF;white-space:nowrap;'
           f'text-shadow:0 2px 10px rgba(0,0,0,.8)">{esc(b["sub"])}</div>') if b.get("sub") else ""
    inner = (f'<div id="{i}_g" style="position:absolute;left:0;right:0;bottom:0;height:{H * (.4 if Bd.wide else .34):.0f}px;'
             f'background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,.55) 45%,rgba(0,0,0,.88))"></div>'
             f'<div id="{i}_t" style="position:absolute;left:30px;right:30px;top:{y - fs:.0f}px;text-align:center;font-family:{Bd.font("head")};'
             f'font-size:{fs}px;line-height:1.05;color:#fff;letter-spacing:.02em;text-shadow:0 6px 26px rgba(0,0,0,.8)">{ic}{esc(text)}</div>{sub}')
    Bd.clip(i, t, e - t, 30, inner)
    ft(K, f"#{i}_g", t, {"opacity": 0}, {"opacity": 1, "duration": .3, "ease": "power1.out"})
    ft(K, f"#{i}_t", t + .05, {"opacity": 0, "y": 36, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .5 if Bd.prem else .38, "ease": "expo.out" if Bd.prem else "power3.out"})
    if sub:
        ft(K, f"#{i}_s", t + .35, {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0, "duration": .35, "ease": "power2.out"})
    _exit(Bd, i, e, "slide"); Bd.sfx(t, "title", .16)
    Bd.caps_hide.append((t, e))
    return i


def d_keyword(Bd, b):
    """yellow (red: neg) italic caps line at the bottom, words punching in as they are spoken"""
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("kw")
    sp = _whole(Bd.spoken(t, e))
    toks = (b["text"].split() if b.get("text") else [C1B.clean(w["w"]) for w in sp])
    times = [w["s"] for w in sp] if not b.get("text") and len(sp) == len(toks) else [t + .05 + k * .09 for k in range(len(toks))]
    text = " ".join(toks).upper()
    lines = 1 if Bd.wide or len(text) <= 16 else 2                # 9:16: up to two lines, big
    fs = _fit(text, b.get("size") or (80 if Bd.wide else 104), W * .9 * lines, .7)
    col = Bd.c["ac2"] if b.get("neg") else Bd.c["ac"]
    y = (H - 120 - fs) if Bd.wide else int(H * .70)
    spans = "".join(f'<span id="{i}_w{k}" style="display:inline-block;margin:0 .14em">{esc(x.upper())}</span>' for k, x in enumerate(toks))
    inner = (f'<div style="position:absolute;left:40px;right:40px;top:{y}px;text-align:center;font-family:{Bd.font("script") if Bd.p["id"] == "hormozi" else Bd.font("head")};'
             f'font-weight:900;font-size:{fs}px;line-height:1.08;color:{col};text-shadow:{_ol(max(3, fs // 22))}">{spans}</div>')
    Bd.clip(i, t, e - t, 32, inner)
    for k, tt in enumerate(times):
        ft(K, f"#{i}_w{k}", max(t, tt - .03), {"opacity": 0, "scale": 1.35}, {"opacity": 1, "scale": 1, "duration": .12, "ease": Bd.ease_in("back.out(2)")})
    _exit(Bd, i, e); Bd.sfx(t, "title", .14)
    Bd.caps_hide.append((t, e))
    return i


def d_side_text(Bd, b):
    """grey lead line + white bold line, accent word in the accent colour, beside the face (16:9) / above the head (9:16)"""
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("st")
    sp = _whole(Bd.spoken(t, e))
    if b.get("text"):
        main = _acc(b["text"]); lead = b.get("lead") or ""
    else:
        toks = [C1B.clean(w["w"]) for w in sp]
        ai = C1B.pick_accent([x.lower() for x in toks], Bd.cfg.get("emph"))
        cut_ = max(1, len(toks) // 3) if len(toks) > 4 else 0
        lead = " ".join(toks[:cut_]); main = [(x, k + cut_ == ai) for k, x in enumerate(toks[cut_:])]
    side = Bd.side(t, e, b.get("side"))
    cw = W * (.32 if Bd.wide else .86)
    x = Bd.column(side, cw)
    y = (H * .3) if Bd.wide else (H * .66)
    ln = len(" ".join(w for w, _ in main))
    fs = int(min(b.get("size") or (78 if Bd.wide else 80), max(44, cw * 2.6 / max(ln, 1) / .55)))
    al = "left" if (side == "right" or not Bd.wide) else "right"
    al = "center" if not Bd.wide else al
    spans = "".join(f'<span id="{i}_w{k}" style="display:inline-block;margin-right:.22em;{"color:" + Bd.c["ac"] if a else ""}">{esc(w)}</span>'
                    for k, (w, a) in enumerate(main))
    inner = (f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;text-align:{al};text-shadow:0 2px 18px rgba(0,0,0,.45)">'
             + (f'<div id="{i}_l" style="font-family:{Bd.font("script")};font-size:{int(fs * .62)}px;color:{Bd.c["mu"]};opacity:.9;margin-bottom:6px">{esc(lead)}</div>' if lead else "")
             + f'<div style="font-family:{Bd.font("head")};font-size:{fs}px;line-height:1.08;color:#fff;letter-spacing:-.01em">{spans}</div></div>')
    Bd.clip(i, t, e - t, 30, inner)
    if lead:
        ft(K, f"#{i}_l", t, {"opacity": 0, "y": 12, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power2.out"})
    offs = len(lead.split()) if lead and not b.get("text") else 0
    for k in range(len(main)):
        w = sp[offs + k] if not b.get("text") and offs + k < len(sp) else None
        tt = max(t + .12, w["s"] - .03) if w else t + .2 + k * .08
        ft(K, f"#{i}_w{k}", tt, {"opacity": 0, "y": 14, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .22, "ease": "power2.out"})
    _exit(Bd, i, e, "slide"); Bd.sfx(t, "title", .12)
    if not Bd.wide:
        Bd.caps_hide.append((t, e))
    return i


def _num_fmt(v, dec, sep):
    s = f"{v:,.{dec}f}"
    return s.replace(",", sep)


def d_stat(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("sn")
    v1 = float(b.get("value", b.get("to", 100))); v0 = float(b.get("from", 0))
    dec = int(b.get("dec", 0 if float(v1).is_integer() else 1))
    sep = b.get("sep", " " if Bd.p["id"] in ("louiskey", "leoduff", "denzel") else ",")
    if 1900 <= v1 <= 2100 and not b.get("prefix"):
        sep = ""
    pre, suf = b.get("prefix", ""), b.get("suffix", "")
    final = f"{pre}{_num_fmt(v1, dec, sep)}{suf}"
    side = Bd.side(t, e, b.get("side")); fam = Bd.p["id"]
    cw = W * (.28 if Bd.wide else .8); x = Bd.column(side, cw); y = H * (.24 if Bd.wide else .64)
    lead, tail = esc(b.get("lead", "")), esc(b.get("tail", ""))
    num = f'{esc(pre)}<span id="{i}_v">{_num_fmt(v0, dec, sep)}</span>{esc(suf)}'
    if fam in ("gadzhi", "sander"):                         # black card with a white rim
        nfs = _fit(final, 104 if Bd.wide else 120, cw * .86, .62)
        ic = K.emoji(b["icon"], int(nfs * 1.1)) if b.get("icon") else ""
        inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;padding:34px 20px 30px;border:3px solid #fff;'
                 f'border-radius:10px;background:{_rgba(Bd.c["card"], .9)};text-align:center;color:#fff;box-shadow:0 20px 60px rgba(0,0,0,.5)">'
                 f'<div style="font-family:{Bd.font("body")};font-size:{int(nfs * .38)}px;letter-spacing:.06em;text-transform:uppercase">{lead}</div>'
                 f'<div style="margin:14px 0">{ic}</div>'
                 f'<div id="{i}_n" style="font-family:{Bd.font("body")};font-size:{nfs}px;line-height:1">{num}</div>'
                 f'<div style="font-family:{Bd.font("body")};font-size:{int(nfs * .32)}px;color:{Bd.c["mu"]};margin-top:10px">{tail}</div></div>')
    elif fam == "hormozi":                                  # big yellow outlined number
        nfs = _fit(final, 190 if Bd.wide else 210, cw, .66)
        inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;text-align:center;font-family:{Bd.font("head")};'
                 f'text-transform:uppercase">'
                 f'<div style="font-size:{int(nfs * .3)}px;color:#fff;text-shadow:{_ol(3)}">{lead}</div>'
                 f'<div id="{i}_n" style="font-size:{nfs}px;line-height:1;color:{Bd.c["ac"]};text-shadow:{_ol(max(4, nfs // 26))}">{num}</div>'
                 f'<div style="font-size:{int(nfs * .3)}px;color:#fff;text-shadow:{_ol(3)}">{tail}</div></div>')
    else:                                                   # minimal: small white lead, BIG accent number, small tail
        nfs = _fit(final, 150 if Bd.wide else 170, cw, .6)
        al = "center" if not Bd.wide else ("left" if side == "right" else "right")
        inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;text-align:{al};text-shadow:0 3px 20px rgba(0,0,0,.4)">'
                 f'<div style="font-family:{Bd.font("script")};font-size:{int(nfs * .3)}px;color:#fff">{lead}</div>'
                 f'<div id="{i}_n" style="font-family:{Bd.font("head")};font-size:{nfs}px;line-height:1;color:{Bd.c["ac"]};letter-spacing:-.02em">{num}</div>'
                 f'<div style="font-family:{Bd.font("head")};font-size:{int(nfs * .3)}px;color:#fff">{tail}</div></div>')
    Bd.clip(i, t, e - t, 30, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "scale": .8 if fam == "hormozi" else 1, "y": 24, "filter": "blur(10px)"},
       {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .3 if not Bd.prem else .5, "ease": "back.out(1.6)" if fam == "hormozi" and not Bd.prem else "expo.out" if Bd.prem else "power3.out"})
    runs = max(.4, min(1.0, e - t - .6))
    C1B.J(K, f'(function(){{var f=function(v){{var s=v.toFixed({dec});var p=s.split(".");p[0]=p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,"{sep}");'
             f'return p.join(".");}};var o={{v:{v0}}};tl.to(o,{{v:{v1},duration:{runs:.2f},ease:"power2.out",onUpdate:function(){{'
             f'var e=document.querySelector("#{i}_v");if(e)e.textContent=f(o.v);}}}},{t + .2:.3f});}})();')
    ft(K, f"#{i}_n", t + .2 + runs, {"scale": 1.1 if not Bd.prem else 1.04}, {"scale": 1, "duration": .25 if not Bd.prem else .4, "ease": Bd.ease_in("back.out(2)")})
    _exit(Bd, i, e); Bd.sfx(t, "stat", .16)
    if not Bd.wide:
        Bd.caps_hide.append((t, e))
    return i


def d_note(Bd, b):
    """dark rounded card beside the face, the line typing in word by word with the voice (no platform logos)"""
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("nc")
    sp = _whole(Bd.spoken(t, e))
    toks = b["text"].split() if b.get("text") else [w["w"] for w in sp]
    times = [w["s"] for w in sp] if not b.get("text") and len(sp) == len(toks) else [t + .3 + k * .12 for k in range(len(toks))]
    side = Bd.side(t, e, b.get("side"))
    cw = W * (.29 if Bd.wide else .84); x = Bd.column(side, cw); y = H * (.08 if Bd.wide else .62)
    name = b.get("name") or Bd.cfg.get("name") or ""
    fs = int(min(44 if Bd.wide else 56, cw / 13))
    av = (f'<div style="display:flex;align-items:center;gap:16px;margin-bottom:22px"><div style="width:{fs * 1.5:.0f}px;height:{fs * 1.5:.0f}px;border-radius:50%;'
          f'background:{Bd.c["ac"]};color:#111;font-family:{Bd.font("head")};font-size:{fs * .8:.0f}px;display:flex;align-items:center;justify-content:center">'
          f'{esc((name or "N")[:1].upper())}</div><div style="font-family:{Bd.font("ui")};font-weight:700;font-size:{fs * .72:.0f}px;color:#fff">{esc(name)}</div>'
          f'<div style="margin-left:auto;color:#777;font-size:{fs * .8:.0f}px;letter-spacing:.1em">&middot;&middot;&middot;</div></div>') if name else ""
    # no "name" -> no placeholder "N" avatar, just the typed line
    spans = "".join(f'<span id="{i}_w{k}" style="opacity:0">{esc(w)} </span>' for k, w in enumerate(toks))
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;padding:34px 36px 40px;border-radius:12px;'
             f'background:rgba(24,24,26,.93);box-shadow:0 24px 60px rgba(0,0,0,.45);color:#fff;font-family:{Bd.font("ui")};font-weight:500;'
             f'font-size:{fs}px;line-height:1.36">{av}<div>{spans}</div></div>')
    Bd.clip(i, t, e - t, 30, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "y": 30, "scale": .96}, {"opacity": 1, "y": 0, "scale": 1, "duration": .45 if Bd.prem else .3, "ease": "expo.out" if Bd.prem else "power3.out"})
    for k, tt in enumerate(times):
        st(K, f"#{i}_w{k}", max(t + .2, tt), {"opacity": 1})
    _exit(Bd, i, e); Bd.sfx(t, "note", .1)
    if not Bd.wide:
        Bd.caps_hide.append((t, e))
    return i


def d_side_card(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("sc")
    side = Bd.side(t, e, b.get("side")); cw = W * (.17 if Bd.wide else .5); x = Bd.column(side, cw); y = H * (.08 if Bd.wide else .64)
    fs = int(cw / 7.5)
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;padding:{fs}px 16px;border:3px solid #fff;border-radius:6px;'
             f'background:rgba(0,0,0,.92);text-align:center;color:#fff;font-family:{Bd.font("body")};transform:rotate(-2deg)">'
             f'<div style="font-size:{fs}px;letter-spacing:.04em;text-transform:uppercase">{esc(b.get("label", ""))}</div>'
             f'<div style="margin:{fs * .5:.0f}px 0">{K.emoji(b.get("icon", "👤"), int(fs * 3))}</div>'
             f'<div style="font-size:{int(fs * 1.25)}px">{esc(b.get("value", ""))}</div></div>')
    Bd.clip(i, t, e - t, 30, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "x": -40 if side == "left" else 40, "rotation": -8}, {"opacity": 1, "x": 0, "rotation": -2, "duration": .5 if Bd.prem else .35, "ease": Bd.ease_in("back.out(1.5)")})
    _exit(Bd, i, e); Bd.sfx(t, "stat", .14)
    if not Bd.wide:
        Bd.caps_hide.append((t, e))
    return i


def d_progress(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("pg")
    items = [x if isinstance(x, dict) else {"label": x} for x in (b.get("items") or [{"label": "Start"}, {"label": "Finish"}])]
    pcts = [float(x.get("pct", 100 / len(items))) for x in items]
    bw = W * (.66 if Bd.wide else .86); bh = 54 if Bd.wide else 60; x0 = (W - bw) / 2; y0 = H * (.78 if Bd.wide else .7)
    cols = [Bd.c["ac"], Bd.c["ac2"], "#8E44FF", "#2BD67B"]
    segs, labs, acc = "", "", 0.0
    for k, (it, pc) in enumerate(zip(items, pcts)):
        segs += f'<div id="{i}_s{k}" style="position:absolute;left:{acc}%;top:0;bottom:0;width:{pc}%;background:{cols[k % 4]};transform-origin:0 50%"></div>'
        cx = x0 + bw * (acc + pc / 2) / 100
        labs += (f'<div id="{i}_l{k}" style="position:absolute;left:{cx - 200:.0f}px;width:400px;top:{y0 - 150:.0f}px;text-align:center;color:#fff;'
                 f'font-family:{Bd.font("body")};font-size:{48 if Bd.wide else 50}px;text-shadow:0 2px 12px rgba(0,0,0,.8)">'
                 f'{K.emoji(it["emoji"], 76) + "<br>" if it.get("emoji") else ""}{esc(it.get("label", ""))}</div>')
        acc += pc
    inner = (f'<div style="position:absolute;left:0;right:0;bottom:0;height:{H * .38:.0f}px;background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,.7))"></div>'
             f'<div id="{i}_b" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;width:{bw:.0f}px;height:{bh}px;border:4px solid #fff;border-radius:999px;'
             f'overflow:hidden;background:rgba(0,0,0,.35)"><div style="position:absolute;inset:4px;border-radius:999px;overflow:hidden">{segs}</div></div>{labs}')
    Bd.clip(i, t, e - t, 30, inner)
    ft(K, f"#{i}_b", t, {"opacity": 0, "scaleX": .6}, {"opacity": 1, "scaleX": 1, "duration": .3, "ease": "power3.out"})
    n = len(items); span = max(.4, (e - t - .8) / n)
    for k in range(n):
        tk = t + .35 + k * span
        ft(K, f"#{i}_s{k}", tk, {"scaleX": 0}, {"scaleX": 1, "duration": span * .8, "ease": "power2.inOut"})
        ft(K, f"#{i}_l{k}", tk, {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0, "duration": .25, "ease": Bd.ease_in("back.out(1.6)")})
        Bd.sfx(tk, "title", .1)
    _exit(Bd, i, e)
    Bd.caps_hide.append((t, e))
    return i


def d_notif(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("nf")
    items = [x if isinstance(x, dict) else {"title": x} for x in (b.get("items") or [{"title": "New message"}])]
    cw = W * (.27 if Bd.wide else .82); x = W - cw - (70 if Bd.wide else (W - cw) / 2); y = H * (.07 if Bd.wide else .06)
    fs = 32 if Bd.wide else 36; ch = fs * 3.1
    cards = ""
    for k, it in enumerate(items[:5]):
        cards += (f'<div id="{i}_c{k}" style="position:absolute;left:0;top:{k * (ch + 14):.0f}px;width:{cw:.0f}px;height:{ch:.0f}px;border-radius:16px;background:#fff;'
                  f'box-shadow:0 12px 30px rgba(0,0,0,.25);display:flex;align-items:center;gap:16px;padding:0 20px;font-family:{Bd.font("ui")};color:#111">'
                  f'<div style="width:{ch * .6:.0f}px;height:{ch * .6:.0f}px;border-radius:12px;background:{Bd.c["ac"]};display:flex;align-items:center;'
                  f'justify-content:center;flex:none">{K.emoji(it.get("icon", "💬"), int(ch * .38))}</div><div style="min-width:0">'
                  f'<div style="font-weight:700;font-size:{fs}px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(it.get("title", ""))}</div>'
                  f'<div style="font-size:{fs * .8:.0f}px;color:#666;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(it.get("sub", ""))}</div></div></div>')
    Bd.clip(i, t, e - t, 30, f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px">{cards}</div>')
    n = len(items[:5]); span = max(.25, min(.7, (e - t - .5) / max(n, 1)))
    for k in range(n):
        ft(K, f"#{i}_c{k}", t + k * span, {"opacity": 0, "x": 80, "scale": .94}, {"opacity": 1, "x": 0, "scale": 1, "duration": .4 if Bd.prem else .28, "ease": "expo.out" if Bd.prem else "power3.out"})
        Bd.sfx(t + k * span, "notif", .12)
    _exit(Bd, i, e)
    return i


def d_sticker(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("sk")
    sz = int(b.get("size") or (340 if Bd.wide else 300))
    pos = b.get("pos") or ("side" if Bd.p["id"] in ("gadzhi", "sander", "denzel") else "corner")
    if pos == "side" and Bd.wide:
        side = Bd.side(t, e, b.get("side")); fx, fy, fw = Bd.face(t, e)
        x = fx + fw * 1.4 if side == "right" else fx - fw * 1.4 - sz; y = fy - sz * .1
        x = min(max(x, 40), W - sz * (1.3 if Bd.p["id"] == "denzel" else 1) - 50)      # the denzel tile adds padding
    elif Bd.wide:
        x, y = 70, 70
    else:
        x, y = 70, 170
    media = (f'<img src="{K.media(b["img"] if os.path.isabs(b["img"]) else FC._src_path(Bd.slug, b["img"]))}" style="width:{sz}px;height:{sz}px;object-fit:contain">'
             if b.get("img") else K.emoji(b.get("emoji", "✨"), sz))
    tile = Bd.p["id"] == "denzel"
    wrap = (f'background:#fff;border-radius:{sz * .22:.0f}px;padding:{sz * .14:.0f}px;box-shadow:0 18px 40px rgba(0,0,0,.25);' if tile else
            'filter:drop-shadow(0 14px 22px rgba(0,0,0,.45));')
    inner = f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;{wrap}">{media}</div>'
    Bd.clip(i, t, e - t, 31, inner)
    ft(K, f"#{i}_k", t, {"scale": 0, "rotation": -14}, {"scale": 1, "rotation": 0, "duration": .42, "ease": "back.out(2.2)"})
    ft(K, f"#{i}_k", t + .42, {"y": 0}, {"y": -14, "duration": max(.3, e - t - .7), "ease": "sine.inOut", "immediateRender": False})
    to(K, f"#{i}_k", e - .2, {"scale": 0, "rotation": 10, "duration": .18, "ease": "back.in(1.6)"})
    Bd.sfx(t, "sticker", .12)
    return i


# ---- full-screen stages
def _topo(W, H, seed=3, color="#2A2A30"):
    """procedural topographic contour lines (SVG) - our own pattern"""
    rnd = random.Random(seed); paths = ""
    for k in range(int(H / 26)):
        y0 = k * 26 + rnd.uniform(-8, 8); amp = rnd.uniform(8, 26); fr = rnd.uniform(.004, .009); ph = rnd.uniform(0, 6.28)
        pts = " ".join(f"{x},{y0 + amp * math.sin(x * fr + ph) + 9 * math.sin(x * fr * 2.7 + ph * 1.3):.0f}" for x in range(0, W + 41, 40))
        paths += f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2"/>'
    return f'<svg style="position:absolute;inset:0" width="{W}" height="{H}">{paths}</svg>'


def stage(Bd, kind=None):
    W, H = Bd.W, Bd.H; kind = kind or Bd.p.get("full", "topo"); c = Bd.c
    if kind == "purple":
        return f'<div style="position:absolute;inset:0;background:radial-gradient(90% 80% at 50% 45%,#7A1CFF,{c["stage"]} 70%)"></div>'
    if kind == "dark":
        return (f'<div style="position:absolute;inset:0;background:radial-gradient(60% 60% at 50% 50%,#1A0B33,#050308 75%)"></div>'
                f'<div style="position:absolute;left:{W * .5 - H * .45:.0f}px;top:{H * .05:.0f}px;width:{H * .9:.0f}px;height:{H * .9:.0f}px;border-radius:50%;'
                f'background:radial-gradient(circle at 70% 50%,rgba(255,140,40,.35),rgba(120,40,255,.25) 40%,transparent 66%);filter:blur(6px)"></div>')
    if kind == "light":
        return f'<div style="position:absolute;inset:0;background:radial-gradient(85% 75% at 50% 45%,#FAFAFA,#DCDCDC)"></div>'
    if kind == "white":
        return '<div style="position:absolute;inset:0;background:#FFFFFF;box-shadow:inset 0 0 220px rgba(0,0,0,.18)"></div>'
    if kind == "grid":
        return (f'<div style="position:absolute;inset:0;background:#030303"></div><div style="position:absolute;left:-20%;right:-20%;top:{H * .45:.0f}px;'
                f'height:{H * .9:.0f}px;transform:perspective(900px) rotateX(62deg);transform-origin:50% 0;background-image:linear-gradient(#2a2a2a 2px,transparent 2px),'
                f'linear-gradient(90deg,#2a2a2a 2px,transparent 2px);background-size:120px 120px"></div>')
    return f'<div style="position:absolute;inset:0;background:{c["stage"]}"></div>' + _topo(W, H, 3, c["line"])


def _enter(Bd, i, t, e):
    """the preset's transition onto / off a full-screen beat"""
    K = Bd.K; tr = Bd.p.get("trans", "cut")
    if tr == "zoomblur":
        ft(K, f"#{i}", t, {"scale": 1.12, "filter": "blur(18px)", "opacity": 0}, {"scale": 1, "filter": "blur(0px)", "opacity": 1, "duration": .28, "ease": "power2.out"})
        to(K, f"#{i}", e - .22, {"scale": .97, "filter": "blur(12px)", "opacity": 0, "duration": .22, "ease": "power2.in"})
    elif tr == "fade":
        ft(K, f"#{i}", t, {"opacity": 0}, {"opacity": 1, "duration": .3, "ease": "power1.out"})
        to(K, f"#{i}", e - .28, {"opacity": 0, "duration": .28, "ease": "power1.in"})
    elif tr == "whip":
        ft(K, f"#{i}", t, {"x": Bd.W * .5, "filter": "blur(24px)"}, {"x": 0, "filter": "blur(0px)", "duration": .26, "ease": "expo.out"})
        to(K, f"#{i}", e - .18, {"x": -Bd.W * .5, "filter": "blur(24px)", "duration": .18, "ease": "power2.in"})
    K.mark(t); K.mark(e)
    Bd.sfx(t - .05, "full", .18)


def d_slam(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("sl"); kind = b.get("stage") or Bd.p.get("full")
    sp = _whole(Bd.spoken(t, e))
    toks = _acc(b["text"]) if b.get("text") else [(C1B.clean(w["w"]), False) for w in sp]
    if not b.get("text"):
        ai = C1B.pick_accent([x.lower() for x, _ in toks], Bd.cfg.get("emph"))
        toks = [(x, k == ai) for k, (x, _) in enumerate(toks)]
    times = [w["s"] for w in sp] if not b.get("text") and len(sp) == len(toks) else [t + .1 + k * .1 for k in range(len(toks))]
    caps = kind in ("purple", "topo", "dark")
    text = " ".join(x for x, _ in toks)
    lines = 1 if len(text) < (22 if Bd.wide else 12) else 2 if len(text) < (48 if Bd.wide else 30) else 3
    fs = int(min(170 if Bd.wide else 150, (W * .86) * lines / max(len(text), 1) / (.68 if caps else .56)))
    if kind == "purple":
        col, acol, ff, sh = Bd.c["ac"], "#FFFFFF", Bd.font("head"), "0 8px 0 rgba(0,0,0,.25)"
    elif kind == "dark":
        col, acol, ff, sh = "#FFFFFF", Bd.c["ac"], Bd.font("script"), "0 0 40px rgba(160,90,255,.45)"
    elif kind == "light":
        col, acol, ff, sh = "#111111", Bd.c["ac"], Bd.font("head"), "none"
    elif kind == "white":
        col, acol, ff, sh = Bd.c["ac"], "#111111", Bd.font("head"), "none"
    else:
        col, acol, ff, sh = "#FFFFFF", Bd.c["ac"], Bd.font("head"), "0 0 30px rgba(255,255,255,.18),0 10px 40px rgba(0,0,0,.6)"
    spans = "".join(f'<span id="{i}_w{k}" style="display:inline-block;margin:0 .13em;{"color:" + acol if a else ""}">{esc(x.upper() if caps else x)}</span>'
                    for k, (x, a) in enumerate(toks))
    icons = "".join(f'<span id="{i}_i{k}" style="display:inline-block;margin:0 {W * .03:.0f}px">{K.emoji(c_, int(H * .16))}</span>'
                    for k, c_ in enumerate(b.get("icons") or []))
    inner = (stage(Bd, kind) + f'<div style="position:absolute;left:{W * .07:.0f}px;right:{W * .07:.0f}px;top:0;bottom:0;display:flex;flex-direction:column;'
             f'align-items:center;justify-content:center;gap:{H * .05:.0f}px">'
             + (f'<div>{icons}</div>' if icons else "")
             + f'<div style="text-align:center;font-family:{ff};font-weight:900;font-size:{fs}px;line-height:1.06;color:{col};letter-spacing:{"0" if caps else "-.02em"};'
               f'text-shadow:{sh}">{spans}</div></div>')
    Bd.clip(i, t, e - t, 50, inner)
    _enter(Bd, i, t, e)
    for k, tt in enumerate(times):
        if k == 0 or tt - t < .12:
            ft(K, f"#{i}_w{k}", t, {"opacity": 0, "scale": 1.4 if caps else 1, "y": 0 if caps else 24, "filter": "blur(10px)"},
               {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .18 if caps else .26, "ease": Bd.ease_in("back.out(2)") if caps else ("expo.out" if Bd.prem else "power3.out")})
        else:                                                    # the line sits centred from the start; each word lights up when spoken
            st(K, f"#{i}_w{k}", t, {"opacity": .2})
            ft(K, f"#{i}_w{k}", max(t, tt - .04), {"opacity": .2, "scale": 1.18 if caps else 1}, {"opacity": 1, "scale": 1, "duration": .14, "ease": Bd.ease_in("back.out(2)"),
                                                                                               "immediateRender": False})
    for k in range(len(b.get("icons") or [])):
        ft(K, f"#{i}_i{k}", t + .1 + k * .18, {"opacity": 0, "y": -60, "scale": .6}, {"opacity": 1, "y": 0, "scale": 1, "duration": .3, "ease": Bd.ease_in("back.out(2)")})
    if Bd.p["id"] == "hormozi":
        Bd.snd(t + .02, "impact", .12)
    return i


def d_chapter(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("ch"); kind = b.get("stage") or Bd.p.get("full")
    num = int(b.get("num", 1)); n = int(b.get("of") or max(num, 3)); title = b.get("title", "")
    if kind in ("topo", "grid"):                                 # dial: numerals on a ring turn the current point to the top
        R = H * (.3 if Bd.wide else .2); cx, cy = W / 2, H * (.56 if Bd.wide else .5)
        nums = ""
        for k in range(n):
            a = 2 * math.pi * k / n
            nums += (f'<div style="position:absolute;left:{R * math.sin(a) - 40:.0f}px;top:{-R * math.cos(a) - 40:.0f}px;width:80px;height:80px;text-align:center;'
                     f'line-height:80px;font-family:{Bd.font("head")};font-size:{64 if k + 1 == num else 46}px;color:{"#fff" if k + 1 == num else "#8A8A92"};'
                     f'transform:rotate({math.degrees(a):.0f}deg)">{k + 1}</div>')
        ring = (f'<div id="{i}_r" style="position:absolute;left:{cx:.0f}px;top:{cy:.0f}px;width:0;height:0">'
                f'<div style="position:absolute;left:{-R - 60:.0f}px;top:{-R - 60:.0f}px;width:{2 * R + 120:.0f}px;height:{2 * R + 120:.0f}px;border-radius:50%;'
                f'border:3px solid rgba(255,255,255,.85)"></div>'
                f'<div style="position:absolute;left:{-R + 60:.0f}px;top:{-R + 60:.0f}px;width:{2 * R - 120:.0f}px;height:{2 * R - 120:.0f}px;border-radius:50%;'
                f'border:2px dashed rgba(255,255,255,.35)"></div>{nums}</div>'
                f'<div style="position:absolute;left:{cx - R * .42:.0f}px;top:{cy - R * .42:.0f}px;width:{R * .84:.0f}px;height:{R * .84:.0f}px;border-radius:50%;'
                f'background:radial-gradient(circle at 40% 35%,{_rgba(Bd.c["ac"], .95)},{_rgba(Bd.c["ac"], .55)} 60%,#000 100%);'
                f'box-shadow:0 0 80px {_rgba(Bd.c["ac"], .55)};display:flex;align-items:center;justify-content:center;font-family:{Bd.font("head")};'
                f'font-size:{R * .42:.0f}px;color:#fff">{num}</div>')
        tfs = _fit(title.upper(), 84 if Bd.wide else 80, W * .8, .66)
        inner = stage(Bd, "topo") + ring + (f'<div id="{i}_t" style="position:absolute;left:0;right:0;top:{H * (.06 if Bd.wide else .12):.0f}px;text-align:center;'
                                             f'font-family:{Bd.font("head")};font-size:{tfs}px;color:#fff;letter-spacing:.03em">{esc(title.upper())}</div>')
        Bd.clip(i, t, e - t, 50, inner)
        tgt = -360 / n * (num - 1)                               # the current numeral turns to the top
        ft(K, f"#{i}_r", t, {"rotation": tgt + 360 / n}, {"rotation": tgt, "duration": .9, "ease": "power3.out"})
        ft(K, f"#{i}_t", t + .35, {"opacity": 0, "y": 30}, {"opacity": 1, "y": 0, "duration": .35, "ease": "power3.out"})
        Bd.snd(t - .3, "riser", .1)
    elif kind == "purple":                                       # numbered list with redacted bars, the current point revealed
        rows = ""; rh = H * .8 / n; fs = min(rh * .7, 90)
        for k in range(n):
            cur = k + 1 == num
            bar = (f'<span id="{i}_t" style="font-family:{Bd.font("head")};font-size:{fs:.0f}px;color:#111">{esc(title.upper())}</span>' if cur else
                   f'<span style="display:inline-block;width:{W * random.Random(k).uniform(.32, .5):.0f}px;height:{fs * .8:.0f}px;background:#111;vertical-align:middle"></span>')
            rows += (f'<div style="height:{rh:.0f}px;display:flex;align-items:center;gap:40px"><span style="font-family:{Bd.font("head")};font-size:{fs:.0f}px;'
                     f'color:#111;width:{fs * 1.6:.0f}px">{k + 1}.</span>{bar}</div>')
        inner = ('<div style="position:absolute;inset:0;background:#E9E9E9"></div>'
                 f'<div style="position:absolute;left:{W * .14:.0f}px;top:{H * .1:.0f}px">{rows}</div>')
        Bd.clip(i, t, e - t, 50, inner)
        ft(K, f"#{i}_t", t + .25, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .2, "ease": "power2.out"})
        Bd.snd(t + .25, "impact", .1)
    else:                                                        # big numeral + title (light / white)
        col = Bd.c["ac"]; tc = "#111"
        inner = stage(Bd, kind) + (f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">'
                                   f'<div id="{i}_n" style="font-family:{Bd.font("head")};font-size:{H * .26:.0f}px;line-height:1;color:{col}">{num:02d}</div>'
                                   f'<div id="{i}_t" style="font-family:{Bd.font("head")};font-size:{_fit(title, 96, W * .8, .55)}px;color:{tc};margin-top:20px;'
                                   f'letter-spacing:-.02em">{esc(title)}</div></div>')
        Bd.clip(i, t, e - t, 50, inner)
        ft(K, f"#{i}_n", t, {"opacity": 0, "y": 40}, {"opacity": 1, "y": 0, "duration": .35, "ease": "power3.out"})
        ft(K, f"#{i}_t", t + .2, {"opacity": 0, "y": 20, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power2.out"})
    _enter(Bd, i, t, e)
    return i


def d_bars(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("bc")
    items = b.get("items") or [{"label": "A", "value": 30}, {"label": "B", "value": 70}]
    mx = max(float(x["value"]) for x in items) or 1; n = len(items)
    bw = min(W * (.5 if Bd.wide else .7) / n, 260 if Bd.wide else 200); gap = max(bw * .6, W * .5 / n - bw); x0 = (W - n * bw - (n - 1) * gap) / 2; base = H * .74; hmax = H * .5
    bars = ""
    for k, it in enumerate(items):
        h = max(hmax * .04, hmax * float(it["value"]) / mx); x = x0 + k * (bw + gap)
        bars += (f'<div id="{i}_b{k}" style="position:absolute;left:{x:.0f}px;top:{base - h:.0f}px;width:{bw:.0f}px;height:{h:.0f}px;transform-origin:50% 100%;'
                 f'background:linear-gradient(#fff,#cfcfcf);box-shadow:0 0 40px rgba(255,255,255,.55)"></div>'
                 f'<div id="{i}_v{k}" style="position:absolute;left:{x - 60:.0f}px;width:{bw + 120:.0f}px;top:{base - h - 74:.0f}px;text-align:center;color:#fff;'
                 f'font-family:{Bd.font("body")};font-size:52px">{esc(b.get("prefix", ""))}{esc(str(it.get("text", it["value"])))}</div>'
                 f'<div style="position:absolute;left:{x - 100:.0f}px;width:{bw + 200:.0f}px;top:{base + 22:.0f}px;text-align:center;color:#fff;'
                 f'font-family:{Bd.font("body")};font-style:italic;font-size:50px">{esc(it["label"])}</div>')
    tt = (f'<div style="position:absolute;left:0;right:0;top:{H * .08:.0f}px;text-align:center;color:#fff;font-family:{Bd.font("body")};font-size:64px">'
          f'{esc(b.get("title", ""))}</div>') if b.get("title") else ""
    Bd.clip(i, t, e - t, 50, stage(Bd, "grid") + bars + tt)
    for k in range(n):
        ft(K, f"#{i}_b{k}", t + .2 + k * .25, {"scaleY": 0}, {"scaleY": 1, "duration": .55, "ease": "power3.out"})
        ft(K, f"#{i}_v{k}", t + .6 + k * .25, {"opacity": 0}, {"opacity": 1, "duration": .2})
    _enter(Bd, i, t, e)
    return i


def _media_wh(src, video):
    try:
        if video:
            o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout.strip().split(",")
            return int(o[0]), int(o[1])
        from PIL import Image
        return Image.open(src).size
    except Exception:
        return None


def _eye_nudge(Bd, b, src, bw, bh, video):
    """Leo's eye-trace rule: a full-screen cut-away whose picture is wider than the frame (cover crops the sides) is cropped so its
    centre moves toward the eye position of the last face frame (at most 60 % of the slack; an explicit "x" wins). -> crop x 0-1 / None.
    The incoming focus (b["_focus"], output px) is what the eye-trace check measures."""
    fx, _, _ = Bd.face(max(0, b["t"] - .6), b["t"])
    b["_focus"] = Bd.W / 2
    if "x" in b or b.get("fit") in ("blur", "contain"):
        return None
    wh = _media_wh(src, video)
    if not wh:
        return None
    sc = max(bw / wh[0], bh / wh[1]); ov = wh[0] * sc - bw            # px of picture outside the frame (left + right)
    if ov < bw * .04:
        return None
    x = min(max(.5 - (fx - bw / 2) / ov * .6, .5 - .3), .5 + .3)      # the picture centre moves toward the eyes, never past 30 % of the slack
    b["_focus"] = bw / 2 + ov * (.5 - x)
    return round(x, 3)


def d_broll(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("br"); dur = e - t
    src = FC._src_path(Bd.slug, b.get("src"))
    if not src or not os.path.exists(src):
        print(f"[headcast] broll: missing {b.get('src')}"); return None
    over = b.get("over")
    card = not over and (b.get("frame") == "card" or Bd.p.get("broll_frame") == "card")   # a 4:3 card on pure black (archive essay)
    if over:
        side = Bd.side(t, e, over if over in ("left", "right") else None)
        bw = int(W * (.36 if Bd.wide else .84)) // 2 * 2; bh = int(bw * (9 / 16 if Bd.wide else .62)) // 2 * 2
        bx, by = Bd.column(side, bw), H * (.14 if Bd.wide else .1)
    elif card:
        bw = int(W * (.62 if Bd.wide else .86)) // 2 * 2; bh = int(bw * .75) // 2 * 2
        bx, by = (W - bw) / 2, ((H - bh) / 2 if Bd.wide else H * .42 - bh / 2)
    else:
        bw, bh, bx, by = W, H, 0, 0
    video = src.lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v"))
    mo = b.get("motion") or "push"
    s0, s1, x0, x1, y0, y1 = C1B.BROLL_MOTION.get(mo, C1B.BROLL_MOTION["push"])
    if not video:
        s0, s1, x0, x1, y0, y1 = 1 + (s0 - 1) * 2, 1 + (s1 - 1) * 2, x0 * 2, x1 * 2, y0 * 2, y1 * 2
    nx = _eye_nudge(Bd, b, src, bw, bh, video) if not over else None   # eye-trace: crop the picture toward where the eyes were
    if video:
        start = b["in"] if isinstance(b.get("in"), (int, float)) else 0.0
        m, _ = C1B._broll_clip(K, src, start, dur, bw, bh, b.get("fit", "cover"), x=nx if nx is not None else float(b.get("x", .5)),
                               y=float(b.get("y", .5)))
        media = (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" muted playsinline src="{m}" data-volume="0" '
                 f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>')
    else:
        m = K.media(src)
        fit = b.get("fit")
        if not fit:                                       # a portrait photo in a 16:9 frame (or the reverse): cover would show a sliver
            try:
                from PIL import Image
                iw, ih = Image.open(src).size
                r = (iw / ih) / (bw / bh)
                fit = "blur" if r < .72 or r > 1.6 else "cover"
            except Exception:
                fit = "cover"
        if fit == "blur":                                 # the whole picture on its own blurred, darkened copy
            media = (f'<img src="{m}" style="position:absolute;inset:-6%;width:112%;height:112%;object-fit:cover;filter:blur(38px) brightness(.55)">'
                     f'<img src="{m}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain">')
        else:
            ox_ = nx if nx is not None and fit != "contain" else float(b.get("x", .5))
            media = (f'<img src="{m}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:{"contain" if fit == "contain" else "cover"};'
                     f'object-position:{100 * ox_:.0f}% {100 * float(b.get("y", .5)):.0f}%">')
    grade = b.get("grade") or ("grayscale(1) contrast(1.15)" if b.get("bw") else Bd.cfg.get("grade") or Bd.p.get("grade", "none"))
    box = (f'<div id="{i}_k" style="position:absolute;left:{bx:.0f}px;top:{by:.0f}px;width:{bw}px;height:{bh}px;overflow:hidden;background:#000;'
           f'{"border-radius:18px;box-shadow:0 24px 60px rgba(0,0,0,.5);border:3px solid rgba(255,255,255,.9);" if over else ""}'
           f'{"border-radius:10px;box-shadow:0 0 0 2px rgba(255,255,255,.07),inset 0 0 70px rgba(0,0,0,.55);" if card else ""}">'
           f'<div id="{i}_m" style="position:absolute;inset:0;filter:{grade}{" sepia(.18) contrast(1.05)" if card else ""}">{media}</div></div>')
    if card:
        box = f'<div style="position:absolute;inset:0;background:#000">{box}</div>' 
    Bd.clip(i, t, dur, 30 if over else 45, box)
    k_ = bw / W
    ft(K, f"#{i}_m", t, {"scale": s0, "x": x0 * k_, "y": y0 * k_}, {"scale": s1, "x": x1 * k_, "y": y1 * k_, "duration": max(dur, .3), "ease": "none"})
    if over:
        ft(K, f"#{i}_k", t, {"opacity": 0, "scale": .9, "y": 30 if Bd.prem else 0}, {"opacity": 1, "scale": 1, "y": 0, "duration": .45 if Bd.prem else .28,
                                                                     "ease": Bd.ease_in("back.out(1.5)")})
        _exit(Bd, i, e)
    Bd.snd(t - .04, "whoosh", .14)
    return i


def d_back_title(Bd, b):
    """big caps text BEHIND the speaker (Ali Abdaal's "3D look"): the key phrase at head height, the matted speaker in front of its lower
    part; rises from behind (y +120 -> 0, expo.out .5), leaves faster (power2.in .25). The text moves up until the speaker covers at most
    ~32 % of it (readable); no clean place -> in front of the speaker."""
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("bt")
    sp = _whole(Bd.spoken(t, e))
    toks = [C1B.clean(w["w"]) for w in sp]
    text = (b.get("text") or _phrase(toks, C1B.pick_accent([x.lower() for x in toks], Bd.cfg.get("emph")), 3, Bd.cfg.get("emph"))).upper()
    words_ = text.split()
    lines = 1 if len(text) <= (16 if Bd.wide else 9) or len(words_) == 1 else 2
    half = math.ceil(len(words_) / 2)
    longest = max(len(" ".join(words_[:half])), len(" ".join(words_[half:]))) if lines == 2 else len(text)
    fs = int(min(b.get("size") or (240 if Bd.wide else 200), W * (.84 if Bd.wide else .9) / max(longest, 1) / .72))
    fx, fy, fw = Bd.face(t, e)
    th = fs * lines * 1.0
    y = fy - fw * .72 - th * .66                               # the top of the head (~.72 face widths above the eyes) hides the lower ~third
    sc, ox, oy = Bd.scale_at(t + .3)
    tw = min(W * .92, longest * fs * .72)
    cx = W / 2 if not Bd.wide else min(max(fx, tw / 2 + 60), W - tw / 2 - 60)
    behind = True; cv = None
    y = max(y, 30.0)
    while True:
        box = (cx - tw / 2, y, cx + tw / 2, y + th)
        bb = (ox + (box[0] - ox) / sc, oy + (box[1] - oy) / sc, ox + (box[2] - ox) / sc, oy + (box[3] - oy) / sc)
        cv = FC.coverage(Bd.slug, t, e, bb)
        top = FC.coverage(Bd.slug, t, e, (bb[0], bb[1], bb[2], bb[1] + (bb[3] - bb[1]) * (.62 if lines == 1 else .78)))
        if cv is None or (cv <= .3 and (top or 0) <= .04):    # the head only hides the BOTTOM of the letters: every word stays readable
            break
        y -= fs * .08
        if y < 20:
            behind = False; y = max(30.0, fy - fw * 1.2 - th); break
    b["_cover"] = cv
    if not behind:
        print(f"[headcast] back_title '{text}' at {t:.1f}s: the speaker covers it everywhere - in front instead")
    toks2 = text.split(); ai = C1B.pick_accent([x.lower() for x in toks2], Bd.cfg.get("emph"))
    spans = "".join(f'<span style="{"color:" + Bd.c["ac"] if k == ai and Bd.p["id"] not in ("gadzhi", "sander") else ""}">{esc(x)}</span> '
                    for k, x in enumerate(toks2))
    glow = "0 0 40px rgba(255,255,255,.18),0 8px 30px rgba(0,0,0,.35)" if Bd.p["full"] in ("topo", "dark", "purple", "grid") else "0 6px 24px rgba(0,0,0,.25)"
    inner = (f'<div id="{i}_k" style="position:absolute;left:{cx - tw / 2 - 40:.0f}px;width:{tw + 80:.0f}px;top:{y:.0f}px;text-align:center;'
             f'font-family:{Bd.font("head")};font-weight:900;font-size:{fs}px;line-height:1;letter-spacing:.01em;color:#fff;text-shadow:{glow};{"white-space:nowrap;" if lines == 1 else ""}">{spans}</div>')
    z0 = Bd.behind_z
    Bd.behind_z = 10 if behind else None
    Bd.clip(i, t, e - t, 30, inner)
    Bd.behind_z = z0
    ft(K, f"#{i}_k", t, {"opacity": 0, "y": 120, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .5, "ease": "expo.out"})
    to(K, f"#{i}_k", e - .25, {"opacity": 0, "y": -30, "duration": .25, "ease": "power2.in"})
    Bd.sfx(t, "title", .14)
    return i


# ================================================================ polish: key lines, person matte, eye trace, entrance lint
def face_ops(shots, pushes, settle, push, smooth):
    """the face layer's camera, in the order build() hands it to the page's timeline: ("set", t, ox_px, oy_px, scale) at every
    shot, ("creep", t0, dur, s0, s1, ease) slow pushes on long takes, ("settle", 0, .7, s0 x 1.1, s0, "power3.out") on the first
    frame, ("push", t0, dur, s0, s1, ease, why) smooth push-ins on the key lines. build() writes them as GSAP calls on #fz and
    studio/talkfx bakes the SAME moves into its clips (talkfx.request.headcast_cam), so an effect clip matches the face layer"""
    ops = []
    for k, (a, b, s, ox, oy) in enumerate(shots):
        # set 4 ms early: "4.667" (rounded up from 4.6667) would land AFTER the frame at 4.6667 -> one frame at the old scale (stray frame)
        ops.append(("set", max(a - .004, 0), round(ox), round(oy), s))
        has_push = any(a - .01 <= x[0] < b for x in pushes)
        p0 = .62 if (k == 0 and settle) else 0.0
        if push > 0 and b - a - p0 > .6 and not has_push:   # long takes: a slow eased creep (never linear)
            # ends 10 ms before the next shot's set: a creep still running at that set would win over it (stale scale for the whole next shot)
            ops.append(("creep", a + p0, b - a - p0 - .01, s, s * (1 + push * min(1, (b - a) / 6)), "sine.inOut" if smooth else "none"))
    if settle:                                            # the first frame MOVES: 1.12 -> 1.0, fast start, long soft stop
        ops.append(("settle", 0.0, .7, round(shots[0][2] * 1.1, 4), shots[0][2], "power3.out"))
    for t0, d, s, s2, ease, why in pushes:
        ops.append(("push", t0, d, s, s2, ease, why))
    return ops


def key_lines(Bd, beats, shots):
    """the most important lines (payoff, emph words, title / stat / keyword beats) -> [(t, why)] about one per ~11 s, >= 6 s apart,
    never in the first 2 s (the settle opens the short) - smooth push-ins and the background separation land there"""
    from studio.clipper import sentences
    em = {C1B.tok(x) for x in Bd.cfg.get("emph") or []}; seen = set(); cands = []
    for w in Bd.words:
        tk = C1B.tok(w["w"])
        if tk in em and tk not in seen:
            seen.add(tk); cands.append((w["s"], 3, f"emph '{tk}'"))
    for b in beats:
        if b["type"] in ("title", "keyword", "stat", "side_text", "back_title") and not b.get("full"):
            sp = Bd.spoken(b["t"], b["e"])
            cands.append(((sp[0]["s"] if sp else b["t"] + .04), 2, b["type"]))
    ss = [x for x in sentences(Bd.words) if x]
    if len(ss) > 1:
        cands.append((ss[-1][0]["s"], 4, "payoff"))
    n_max = int(Bd.cfg.get("smooth_max") or max(1, min(round(Bd.total / 11), 6 if Bd.wide else 3)))
    pick = []
    for t, pr, why in sorted(cands, key=lambda c: (-c[1], c[0])):
        if len(pick) >= n_max or t < 2.0 or t > Bd.total - .8 or any(abs(t - x[0]) < 6 for x in pick):
            continue
        if not any(a - .01 <= t - .15 < b for a, b, _ in shots):
            continue
        pick.append((t, why))
    return sorted(pick)


def mask_full(Bd, ranges):
    """person masks (rembg, cached per face video like facecam's) -> one full-frame VP9-alpha webm of the speaker per range ->
    [(a, dur, file)]. Masks are dilated ~3 px and feathered so the blurred background never shows a halo of the speaker."""
    import numpy as np
    from PIL import Image, ImageFilter
    from rembg import remove
    W, H = Bd.W, Bd.H; face = P(Bd.slug, "face.mp4"); outs = []
    todo = sum(int(round((b - a) * FPS)) for a, b in ranges); done = 0; prev = None
    step = int(Bd.cfg.get("matte_step", 2))                # 1 = a mask on every frame (sharper edges on fast moves, 2x slower)
    for a, b in ranges:
        f0 = int(round(a * FPS)); n = max(1, int(round((b - a) * FPS)))
        out = os.path.join(Bd.hf, "media", f"pm_{f0:05d}_{n}.webm"); outs.append((f0 / FPS, n / FPS, out)); prev = None
        rd = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f0 / FPS:.4f}", "-i", face, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                              stdout=subprocess.PIPE)
        wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "0", "-crf", "20", "-deadline", "realtime",
                               "-cpu-used", "8", "-row-mt", "1", out], stdin=subprocess.PIPE)
        for j in range(n):
            buf = rd.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            mf = FC._mask_file(Bd.slug, f0 + j)
            if os.path.exists(mf):
                m = Image.open(mf)
            elif step > 1 and (f0 + j) % step and prev is not None:  # CPU rembg ~1-3 s / frame: a new mask every `step` frames, held between
                m = prev
            else:
                m = remove(Image.fromarray(fr).resize((W // 2, H // 2)), session=FC._session(), only_mask=True).convert("L"); m.save(mf)
            prev = m
            m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
            al = np.clip((np.asarray(m.resize((W, H), Image.BILINEAR), dtype=np.float32) - 50) * 1.5, 0, 255).astype(np.uint8)
            wr.stdin.write(np.dstack([fr, al]).tobytes()); done += 1
            if done % 30 == 0:
                progress.set(Bd.slug, "build", 10 + int(25 * done / max(todo, 1)), f"person matte {done}/{todo} frames")
        rd.stdout.close(); rd.wait(); wr.stdin.close(); wr.wait()
    return outs


def eye_trace(Bd, full, joins):
    """Leo's rule: at every cut the focus of the incoming shot sits near where the eyes were (<= 30 % of the frame width). Checks
    face -> cut-away / stage, cut-away -> face and face -> face jump cuts (the eye line of the reframe). -> [(t, kind, dx)]"""
    out = []; W = Bd.W
    fpos = lambda a, b: Bd.face(a, b)[0]
    for k, b in enumerate(full):
        foc = b.get("_focus", W / 2)
        if not (k and abs(full[k - 1]["e"] - b["t"]) < .02) and b["t"] > .1:
            out.append((round(b["t"], 3), f"face -> {b['type']}", round(abs(fpos(b["t"] - .6, b["t"]) - foc) / W, 3)))
        if not (k + 1 < len(full) and abs(full[k + 1]["t"] - b["e"]) < .02) and b["e"] < Bd.total - .1:
            out.append((round(b["e"], 3), f"{b['type']} -> face", round(abs(fpos(b["e"], b["e"] + .6) - foc) / W, 3)))
    for j in joins:
        if any(f["t"] - .05 <= j <= f["e"] + .05 for f in full):
            continue
        A = [x for x in Bd.ftrack if j - .7 <= x[0] < j]; B_ = [x for x in Bd.ftrack if j <= x[0] < j + .7]
        if A and B_:
            out.append((round(j, 3), "jump cut", round(abs(A[-1][1] - B_[0][1]) / W, 3)))
    return sorted(out)


MOTION_KEYS = re.compile(r'"(x|y|scale|scaleX|scaleY|rotation|filter|clipPath|xPercent|yPercent)"\s*:')


def _js_time(ln):
    m = re.findall(r",(-?[\d.]+)\);\s*$", ln)
    return float(m[-1]) if m else 1e9


def entrance_lint(Bd, beats):
    """"nothing appears from nowhere": every device must ENTER with motion (x / y / scale / rotation / blur in its first tween) or with a
    sound within 80 ms. A silent pure cut-in gets a quiet click and is reported. Captions are never linted (no pops on words)."""
    bad = []
    for b in beats:
        rid = b.get("rid")
        if not rid or (b["type"] == "broll" and not b.get("over")):
            continue
        sel = re.compile(r'tl\.(?:fromTo|to)\("#' + re.escape(rid) + r'(?:_[A-Za-z0-9]+)?"')
        early = [ln for ln in Bd.K.js if sel.search(ln) and _js_time(ln) <= b["t"] + .35]
        moving = any(MOTION_KEYS.search(ln.split("},{")[0]) for ln in early if "fromTo" in ln)
        sound = any(b["t"] - .12 <= x[1] <= b["t"] + .08 for x in Bd.sfx_list)
        if not moving and not sound:
            Bd.snd(b["t"], "click", .04); bad.append(f"{b['type']}@{b['t']:.2f}")
    print(f"[headcast] lint: {len(bad)} element(s) appeared without motion or sound -> quiet click added: {', '.join(bad)}" if bad else
          "[headcast] lint: every element enters with motion or a sound")
    return bad


DEVICES = {**HSH.DEVICES, "title": d_title, "keyword": d_keyword, "side_text": d_side_text, "stat": d_stat, "note": d_note, "side_card": d_side_card,
           "progress": d_progress, "notif": d_notif, "sticker": d_sticker, "slam": d_slam, "chapter": d_chapter, "bars": d_bars, "broll": d_broll,
           "back_title": d_back_title}


def is_full(b):
    return b["type"] in FULL or b["type"] in HSH.FULL or (b["type"] == "broll" and not b.get("over"))


# ================================================================ captions
def captions(Bd, groups_off):
    """running word captions in the preset's look ("bold" caps + yellow active word / "clean" + accent colour / "blur")"""
    cc = dict((Bd.p.get("captions") or {}).get("16:9" if Bd.wide else "9:16") or {}, **(Bd.cfg.get("captions") or {}))
    if cc.get("mode") != "words":
        return ""
    K, W = Bd.K, Bd.W; words = Bd.words
    kind = cc.get("kind", "clean"); n = int(cc.get("n", 3)); y = int(cc.get("y", Bd.H * .8)); size = int(cc.get("size", 80))
    gs = C1B.caption_groups(words, Bd.cfg.get("emph"), groups_off, n)
    if kind in HSH.KINDS:                                  # the short-form presets' kinds (studio/headcast_short.py)
        return HSH.captions(Bd, kind, cc, gs)
    html = []
    for g_i, g in enumerate(gs):
        toks = [C1B.clean(words[k]["w"]) for k in g]
        ai = C1B.pick_accent([x.lower() for x in toks], Bd.cfg.get("emph"))
        a = max(0.0, words[g[0]]["s"] - .04)
        b = min((words[gs[g_i + 1][0]]["s"] - .04) if g_i + 1 < len(gs) else Bd.total, words[g[-1]]["e"] + .7)
        gid = K.uid("cp")
        txt = " ".join(toks)
        fs = _fit(txt.upper() if kind == "bold" else txt, size, W * .9, .64 if kind == "bold" else .55)
        spans = ""
        for k, x in enumerate(toks):
            col = Bd.c["ac"] if (k == ai and kind == "clean") else "#FFFFFF"      # "blur" (denzel): all white like the reference
            spans += f'<span id="{gid}w{k}" style="display:inline-block;margin:0 {.2 if kind == "bold" else .12}em;color:{col}">{esc(x.upper() if kind == "bold" else x)}</span>'
        if kind == "bold":
            css = f"font-family:{Bd.font('head')};font-weight:900;text-shadow:{_ol(max(4, fs // 18))}"
        elif kind == "blur":
            css = f"font-family:{Bd.font('head')};letter-spacing:-.025em;text-shadow:0 3px 18px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.6)"
        else:
            css = f"font-family:{Bd.font('body')};text-shadow:0 3px 16px rgba(0,0,0,.75),0 1px 3px rgba(0,0,0,.7)"
        html.append(f'<div id="{gid}" style="position:absolute;left:40px;right:40px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                    f'font-size:{fs}px;line-height:1.1;{css}">{spans}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        if kind == "bold":
            ft(K, f"#{gid}", a, {"scale": .86}, {"scale": 1, "duration": .1, "ease": "back.out(2)", "immediateRender": False})
        for k, wi in enumerate(g):
            tt = max(a, words[wi]["s"] - .03)
            if kind == "bold":
                st(K, f"#{gid}w{k}", tt, {"color": Bd.c["ac"], "scale": 1.08})
                if k + 1 < len(g):
                    st(K, f"#{gid}w{k}", max(tt + .05, words[g[k + 1]]["s"] - .03), {"color": "#FFFFFF", "scale": 1})
            else:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 10, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .16, "ease": "power2.out"})
    return "".join(html)


# ================================================================ build
PLACEHOLDERS = {"demo studio", "mychannel", "my channel", "@channel", "@mychannel", "your name", "yourname", "channel name", "your channel",
                "@yourchannel", "name", "lorem ipsum", "john doe", "jane doe", "placeholder", "@handle", "your brand"}


def is_placeholder(v):
    return bool(v) and re.sub(r"\s+", " ", str(v).strip().lower()) in PLACEHOLDERS


def signature(slug, cfg):
    """the signature text: facecam.json "signature", else the request's channel (job.json options.channel of this project or of the
    parent request <slug> for a sub-project <slug>_N), else none. Never a placeholder."""
    if cfg.get("signature") is False:
        return None
    v = cfg.get("signature")
    if not v:
        for d in (P(slug), P(slug.rsplit("_", 1)[0]) if "_" in slug else None):
            j = jl(os.path.join(d, "job.json"), {}) if d else {}
            v = ((j or {}).get("options") or {}).get("channel") or (j or {}).get("channel")
            if v:
                break
    return str(v).strip() if v else None


def _check_names(Bd, slug):
    """FAIL the build on placeholder names that would ship in the video (signature, note-card name, name tags, labels)"""
    bad = []
    sig = signature(slug, Bd.cfg)
    if is_placeholder(sig):
        bad.append(f'signature "{sig}"')
    if is_placeholder(Bd.cfg.get("name")):
        bad.append(f'name "{Bd.cfg.get("name")}"')
    for b in Bd.cfg.get("beats") or []:
        for k in ("name", "text", "label", "sub"):
            if is_placeholder(b.get(k)):
                bad.append(f'{b.get("type")} {k} "{b.get(k)}"')
    if bad:
        sys.exit("[headcast] FAIL: placeholder text would ship in the video: " + ", ".join(bad) +
                 " - use the member's real name / channel (facecam.json \"signature\", job.json options.channel) or remove it")


def punches(Bd, segs, joins):
    """scale changes: every jump cut + virtual camera changes every punch_every s inside long face stretches (at word starts)"""
    pe = float(Bd.cfg.get("punch_every", Bd.p.get("punch_every", 0)) or 0)
    pts = set(round(j, 3) for j in joins)
    if pe > 0:
        starts = [w["s"] - .02 for w in Bd.words]
        for a, b in segs:
            cuts = sorted([a] + [j for j in pts if a < j < b] + [b])
            for x, y in zip(cuts, cuts[1:]):
                tgt = x + pe
                while y - tgt > pe * .45:
                    c = min((s for s in starts if x + 1.0 < s < y - 1.0), key=lambda s: abs(s - tgt), default=None)
                    if c is None or abs(c - tgt) > pe * .5:
                        break
                    pts.add(round(round(c * FPS) / FPS, 3)); x = c; tgt = c + pe
    return sorted(p for p in pts if 0 < p < Bd.total)


def build(slug):
    Bd = B(slug); K, W, H, cfg, p = Bd.K, Bd.W, Bd.H, Bd.cfg, Bd.p
    hf = Bd.hf
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    progress.set(slug, "build", 5, f"composition ({p['name']})")
    shutil.copy(P(slug, "face.mp4"), os.path.join(hf, "media", "face.mp4"))
    total = Bd.total
    beats = FC.resolve_beats(K, cfg, total)              # times + overlap rules (full-screen beats never overlap)
    for b in beats:
        b["full"] = is_full(b)
    beats = FC.density_guard(slug, cfg, beats, total)     # studio/density.py: graphics are accents (--strict trims decorative ones)
    Bd.tier_times = sorted(b["t"] for b in beats if b["type"] == "tier")
    for b in beats:                                       # the ranking board appears with the first ranked item, not at 0.0
        if b["type"] == "tier_board" and Bd.tier_times and Bd.tier_times[0] - .45 > b["t"]:
            b["t"] = round(round((Bd.tier_times[0] - .45) * FPS) / FPS, 3)
    _check_names(Bd, slug)
    full = sorted([b for b in beats if b["full"]], key=lambda b: b["t"])
    for x, y in zip(full, full[1:]):
        if y["t"] < x["e"]:
            x["e"] = y["t"]
    for b in full:                                       # a word said twice resolves to its FIRST time: catch runaway spans
        if b["e"] - b["t"] > 6:
            print(f"[headcast] WARNING full-screen {b['type']} at {b['t']:.1f}s lasts {b['e'] - b['t']:.1f}s - check its at / until words "
                  f"(\"word#2\" = the 2nd time it is said); cut to 6 s")
            b["e"] = b["t"] + 6
    js_ = [j for j in Bd.cj.get("joins", []) if j < total]
    for k, b in enumerate(full):                          # a cut-away ending just before a jump cut: hold it to the cut (no 3-15 frame
        nxt = full[k + 1]["t"] if k + 1 < len(full) else total - .5       # face flash between the cut-away and the jump)
        j = next((j for j in js_ if b["e"] < j <= b["e"] + .6 and j <= nxt and j - b["t"] <= 3.2), None)
        if j and (b["type"] == "broll" or j - b["e"] < .4):    # any full-screen beat: never a < 0.4 s face flash before a jump cut
            b["e"] = j
    segs, t0 = [], 0.0
    for b in full:
        if b["t"] - t0 > .02:
            segs.append((t0, b["t"]))
        t0 = max(t0, b["e"])
    if total - t0 > .02:
        segs.append((t0, total))
    # ---- face layer: grade + zoom punches / slow push (origin = the speaker's eye line)
    grade = cfg.get("grade") or p.get("grade", "none")
    pol = Bd.pol
    joins = [j for j in Bd.cj.get("joins", []) if j < total]
    pts = punches(Bd, segs, joins)
    seq = cfg.get("punch") or p.get("punch", [1.0]); push = float(cfg.get("push", p.get("push", 0)))
    # a punch-in on an already cropped picture (9:16 from 16:9, a 720p source) upscales it: keep >= 42 % of the output width in real
    # source pixels (max ~2.4x upscale), else the close-up turns soft
    info = jl(P(slug, "info.json")) or {}
    src_w = Bd.cj["crop"][0] if not (Bd.wide and info.get("h", 0) > info.get("w", 1)) else info.get("w", W)
    smax = max(1.0, round(src_w / (W * .42), 2))
    if any(float(x) > smax for x in seq):
        print(f"[headcast] punch-ins capped at {smax}x (crop {src_w} px wide -> {W} px): a 1080p+ / 4K recording keeps the full zoom")
    bounds = sorted({0.0} | set(pts) | {round(b["t"], 3) for b in full} | {round(b["e"], 3) for b in full} | {total})
    n_ = 0; shots = []
    for a, b in zip(bounds, bounds[1:]):
        if b - a < .05 or any(f["t"] - .01 <= a < f["e"] - .01 for f in full):
            continue
        s = min(float(seq[n_ % len(seq)]), smax); n_ += 1
        fx, fy, fw = Bd.face(a, b)
        shots.append((a, b, s, min(max(fx, W * .2), W * .8), min(max(fy, H * .22), H * .6)))
    Bd.shots = shots
    # ---- smooth push-ins on the key lines (power3.inOut .45 s); a push that would run into the next cut accelerates INTO it
    # (power2.in, the cut lands on the fastest frame). Motion blur (ffmpeg tmix after the render) only inside these windows.
    pushes, mblur, bgwin = [], [], []
    keys = key_lines(Bd, beats, [(a, b, s) for a, b, s, _, _ in shots]) if pol.get("smooth") else []
    amt = float(pol.get("amt", .14))
    for t, why in keys:
        sh = next(((a, b, s) for a, b, s, _, _ in shots if a - .01 <= t - .15 < b), None)
        if not sh:
            continue
        a, b, s = sh; t0 = max(t - .15, a + .25); s2 = round(min(s * (1 + amt), max(smax, s) * 1.06, s + .25), 3)
        if s2 <= s + .02:
            continue
        if b - t0 >= .95:
            pushes.append((t0, .45, s, s2, "power3.inOut", why)); mblur.append((t0 + .1, t0 + .38))
        elif b - t0 >= .3:
            d = min(.45, b - t0 - .004); pushes.append((b - .004 - d, d, s, s2, "power2.in", why + " (into the cut)")); mblur.append((b - .22, b - .04))
        else:
            continue
        if pol.get("bg") and b - t0 >= 1.2:
            bgwin.append((round(t0, 3), round(min(b, t0 + 2.6), 3)))
    settle = bool(pol.get("settle")) and shots and shots[0][0] < .01 and shots[0][1] > .7
    ops = face_ops(shots, pushes, settle, push, pol.get("smooth"))
    # ---- talking-head effects (studio/talkfx): pre-rendered on face.mp4 with the camera above baked in, shown inside #facew above
    # #fz with the preset's grade; no person matte, background separation or text-behind-the-speaker inside their windows
    tfx = None
    if any(b["type"] == "talkfx" for b in beats):
        if Bd.window:
            print(f"[headcast] talkfx: {p['name']} shows the speaker in a window - talking-head effects need the full frame, "
                  f"{sum(b['type'] == 'talkfx' for b in beats)} skipped (use a full-frame preset or a Clipper style)")
        else:
            from studio.talkfx import engine as TFXE
            progress.set(slug, "build", 8, "talking-head effects")
            tfx = TFXE.headcast(slug, cfg, K, beats, segs, Bd.words, ops, P(slug, "face.mp4"), hf, W, H, Bd.c.get("ac"), grade)
    if tfx and tfx["wins"]:
        drop = [w for w in bgwin if TFXE.overlaps(w[0], w[1], tfx["wins"])]
        if drop:
            print(f"[headcast] talkfx: {len(drop)} background separation(s) inside a talking-head effect dropped "
                  f"({', '.join(f'{a:.1f}s' for a, _ in drop)})")
            bgwin = [w for w in bgwin if w not in drop]
        for b in beats:
            if b["type"] == "talkfx" or b["full"] or not TFXE.overlaps(b["t"], b["e"], tfx["wins"]):
                continue
            if b["type"] == "back_title":
                print(f"[headcast] talkfx: back_title {b.get('text', '')!r} at {b['t']:.1f}s overlaps a talking-head effect - dropped "
                      f"(both put a layer behind the speaker; move one of them)")
                b["type"] = "_dropped"
            elif b.get("behind"):
                print(f"[headcast] talkfx: {b['type']} at {b['t']:.1f}s sits in front of the speaker (no person matte inside a "
                      f"talking-head effect)")
                b["behind"] = False
        beats = [b for b in beats if b["type"] != "_dropped"]
        Bd.caps_hide += tfx["caps_off"]
        for t_ in tfx["marks"]:
            K.mark(t_)
    # ---- person matte layer: background separation windows + beats with "behind" (text between the background and the speaker)
    for b in beats:
        if b["type"] == "back_title":
            b["behind"] = b.get("behind", True)
    beh = [(b["t"], b["e"]) for b in beats if b.get("behind") and not b["full"]]
    m_ranges = FC.merge_ranges([(max(0, a - .05), min(total, e + .05)) for a, e in bgwin + beh], gap=.3)
    if tfx and tfx["wins"]:                               # the matted speaker over an effect clip would show the un-effected face
        from studio.talkfx.engine import minus as _tfx_minus
        m_ranges = [r for r in _tfx_minus(m_ranges, tfx["wins"]) if r[1] - r[0] > .1]
    mts = []
    if m_ranges and cfg.get("matte", True) is not False:
        progress.set(slug, "build", 10, "person matte")
        try:
            mts = mask_full(Bd, m_ranges)
        except Exception as ex:
            print("[headcast] person matte failed (", str(ex)[:100], ") - background separation / text behind the speaker off")
            bgwin = []
            for b in beats:
                b.pop("behind", None)
    if mts:
        Bd.FZ = "#fz,#mz"
    FZ = Bd.FZ
    bgf = pol.get("bg") or {}
    base_f = "blur(0px) brightness(1) saturate(1)"
    fdy = float(cfg.get("face_dy", p.get("face_dy", 0)) or 0) if not Bd.wide else 0.0   # shift the picture (window / board layouts)
    K.els.append(f'<div id="facew" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="1" style="position:absolute;inset:0;z-index:2;overflow:hidden;'
                 f'transform:translateY({fdy:.0f}px)">'
                 f'<div id="fz" style="position:absolute;inset:0;transform-origin:50% 36%"><div id="fbg" style="position:absolute;inset:0;filter:none">'
                 f'<video id="facev" class="clip" data-start="0" data-duration="{total:.3f}" '
                 f'data-track-index="2" muted playsinline src="media/face.mp4" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;'
                 f'object-fit:cover;filter:{grade}"></video></div></div>{tfx["html"] if tfx else ""}</div>')
    if mts:
        vids = "".join(f'<video class="clip" data-start="{a:.3f}" data-duration="{d:.3f}" data-track-index="{70 + k}" muted playsinline '
                       f'src="media/{os.path.basename(f)}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;filter:{grade}"></video>'
                       for k, (a, d, f) in enumerate(mts))
        K.els.append(f'<div id="mattew" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="13" style="position:absolute;inset:0;z-index:12;'
                     f'overflow:hidden"><div id="mz" style="position:absolute;inset:0;transform-origin:50% 36%">{vids}</div></div>')
        Bd.behind_z = None
    if Bd.window:                                         # the window: black everywhere else (above the face + b-roll, under captions / cards)
        w_ = Bd.window
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="4" style="position:absolute;inset:0;z-index:47;'
                     f'pointer-events:none"><div style="position:absolute;left:{w_["x"]}px;top:{w_["y"]}px;width:{w_["w"]}px;height:{w_["h"]}px;'
                     f'border-radius:{w_["r"]}px;box-shadow:0 0 0 3000px #000"></div></div>')
    sig = signature(slug, cfg)
    if sig:                                               # the member's own name / channel, script, top-right, the whole video
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="5" style="position:absolute;right:{W * .074:.0f}px;'
                     f'top:{H * .036:.0f}px;z-index:58;font-family:HSAllura;font-size:{44 if not Bd.wide else 40}px;color:rgba(255,255,255,.85);'
                     f'text-shadow:0 2px 8px rgba(0,0,0,.4)">{esc(sig)}</div>')
    if p.get("vignette"):                                 # above the matted speaker, under every device
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="3" style="position:absolute;inset:0;z-index:14;'
                     f'background:radial-gradient(120% 95% at 50% 45%,transparent 55%,rgba(0,0,0,{p["vignette"]}) 100%)"></div>')
    for op in ops:                                        # the face camera (face_ops: the talkfx clips bake in the same moves)
        if op[0] == "set":
            _, t, ox, oy, s = op
            K.js.append(f'tl.set("{FZ}",{{transformOrigin:"{ox:.0f}px {oy:.0f}px",scale:{s}}},{t:.3f});')
        elif op[0] == "creep":
            _, t0, d, s, s1, ease = op
            K.js.append(f'tl.fromTo("{FZ}",{{scale:{s}}},{{scale:{s1:.4f},duration:{d:.3f},ease:"{ease}",immediateRender:false}},{t0:.3f});')
        elif op[0] == "settle":
            _, t0, d, s, s1, ease = op
            K.js.append(f'tl.fromTo("{FZ}",{{scale:{s:.4f}}},{{scale:{s1},duration:.7,ease:"power3.out",immediateRender:false}},0);')
            mblur.append((.07, .3)); Bd.sfx(0.02, "whoosh", .1); K.mark(0.0)
        else:
            _, t0, d, s, s2, ease, why = op
            K.js.append(f'tl.fromTo("{FZ}",{{scale:{s}}},{{scale:{s2},duration:{d:.3f},ease:"{ease}",immediateRender:false}},{t0:.3f});')
            K.mark(t0); K.mark(t0 + d * .5)
            Bd.snd(t0 + d * .45, "whoosh", .05)           # a soft air whoosh, its middle on the fastest frame
    for a, b in bgwin:                                    # background blur / dim behind the sharp matted speaker
        tgt = f'blur({bgf.get("blur", 6)}px) brightness({bgf.get("dim", .85)}) saturate({bgf.get("sat", .9)})'
        # the filter exists only inside the window ("none" elsewhere: a CSS filter on a full-frame video doubles the render time)
        K.js.append(f'tl.set("#fbg",{{filter:"{base_f}"}},{max(a - .02, 0):.3f});')
        K.js.append(f'tl.fromTo("#fbg",{{filter:"{base_f}"}},{{filter:"{tgt}",duration:.4,ease:"sine.inOut",immediateRender:false}},{a:.3f});')
        K.js.append(f'tl.to("#fbg",{{filter:"{base_f}",duration:.3,ease:"power2.in"}},{max(a + .45, b - .32):.3f});')
        K.js.append(f'tl.set("#fbg",{{filter:"none"}},{max(a + .76, b - .01):.3f});'); K.mark(a); K.mark(a + .2)
    if pushes or bgwin or settle:
        print(f"[headcast] polish: {len(pushes)} smooth push-ins ({', '.join(f'{x[0]:.1f}s {x[5]}' for x in pushes) or '-'}), "
              f"{len(bgwin)} background separations, settle {'on' if settle else 'off'}, matte {sum(d for _, d, _ in mts):.1f}s")
    shots = [(a, b, s) for a, b, s, _, _ in shots]
    # ---- devices
    progress.set(slug, "build", 40, "devices")
    used = []
    for b in beats:
        fn = DEVICES.get(b["type"])
        if b["type"] == "talkfx":                          # studio/talkfx: rendered into the face layer above
            if b.get("_tfx_ok"):
                used.append("talkfx")
            continue
        if not fn:
            print(f"[headcast] unknown beat type {b['type']} (types: {', '.join(DEVICES)})"); continue
        Bd.behind_z = 10 if (b.get("behind") and mts and not b["full"]) else None
        b["rid"] = fn(Bd, b)
        Bd.behind_z = None
        if b["rid"]:
            used.append(b["type"])
    entrance_lint(Bd, beats)
    et = eye_trace(Bd, full, joins)
    far = [x for x in et if x[2] > .3]
    print(f"[headcast] eye trace: {len(et)} cuts checked, " + (f"{len(far)} jump > 30 % of the frame: " + ", ".join(f"{t:.1f}s {k} {100 * d:.0f}%" for t, k, d in far)
                                                             if far else "all within 30 % of the frame"))
    # ---- captions (hidden under full-screen graphics and bottom-area devices; they keep running over b-roll)
    off = [(b["t"], b["e"]) for b in full if b["type"] != "broll"] + Bd.caps_hide
    caps = captions(Bd, sorted({round(b["t"], 3) for b in full} | {round(b["e"], 3) for b in full}))
    if caps:
        K.els.append(f'<div id="caps" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="12" style="position:absolute;inset:0;z-index:60">{caps}</div>')
        for a, b in FC.merge_ranges(off):
            K.js.append(f'tl.set("#caps",{{opacity:0}},{max(a - .004, 0):.3f});tl.set("#caps",{{opacity:1}},{max(b - .004, 0):.3f});')
    # ---- audio
    progress.set(slug, "build", 80, "audio mix")
    from studio import shorts
    mus = p.get("music") or {}; m = cfg.get("music", "gen"); music = None
    if m == "gen" and mus.get("off"):
        music = None                                      # essay: room tone only (facecam.json "music": "<file>" brings a bed)
    elif m == "gen":
        music = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, None, bpm=cfg.get("bpm", mus.get("bpm", 90)), seed=sum(map(ord, p["id"])) % 50)
    elif m:
        music = m if os.path.isabs(m) else (P(slug, m) if os.path.exists(P(slug, m)) else os.path.join(ROOT, m))
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, FC.voice_fx(slug, cfg), music, cfg.get("music_db", mus.get("db", -22)), None, [],
                     [x[:3] for x in Bd.sfx_list])
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    css = ".hc{position:absolute}#fz{will-change:transform}"
    fams = {f[0] for f in p["faces"]}
    page(hf, {"faces": p["faces"] + [f for f in HSH.FACES if f[0] not in fams], "css": css}, W, H, total, K.els, K.js)
    # ---- meta + report
    beats = [b for b in beats if b["type"] != "talkfx" or b.get("_tfx_ok")]   # a skipped talking-head effect is not in the video:
    gfx = sum(b["e"] - b["t"] for b in full)                                   # not in short.json (sound brief, sheet, Premiere V2)
    over = sum(b["e"] - b["t"] for b in beats if not b["full"] and b["type"] not in DG_CAPTION_LAYER)   # caption layers are not overlays
    brl = sum(b["e"] - b["t"] for b in full if b["type"] == "broll")
    cuts = sorted(set(round(x, 3) for x in pts) | {round(b["t"], 3) for b in full} | {round(b["e"], 3) for b in full} - {0.0, total})
    face_pct = round(100 * (total - gfx) / total)
    json.dump({"total": total, "fps": FPS, "w": W, "h": H, "style": p["id"], "cuts": cuts, "fx": sorted(set(K.marks)),
               "beats": [{"type": b["type"], "t": b["t"], "e": b["e"], "full": b["full"],
                          "label": (f"{b.get('fx')} " if b["type"] == "talkfx" else "") + str(b.get("term") or b.get("text") or b.get("title") or ""),
                          **((b.get("_tfx_brief") or {}) if b["type"] == "talkfx" else {})}
                         for b in beats], "segments": segs, "shots": shots, "music": music, "face_pct": face_pct, "eye_trace": et,
               "finish": {"grain": pol.get("grain", 0), "vig": pol.get("vig", 0), "mblur": [list(x) for x in sorted(mblur)],
                          "ca": [[round(f["t"] - .1, 3), round(f["t"] + .14, 3)] for f in full if pol.get("ca") and f["type"] != "broll" and p.get("trans") != "cut"]
                                + [[round(f["e"] - .14, 3), round(f["e"] + .1, 3)] for f in full if pol.get("ca") and f["type"] != "broll" and p.get("trans") != "cut"
                                   and f["e"] < total - .2]}},
              open(os.path.join(hf, "short.json"), "w"), indent=1)
    lens = [b - a for a, b, _ in shots]
    print(f"[headcast] {slug}: {p['name']} ({p['id']}) {W}x{H}, {total:.1f}s - face on screen {face_pct}% "
          f"(b-roll {100 * brl / total:.0f}%, full-screen graphics {100 * (gfx - brl) / total:.0f}%, overlays on the face {100 * over / total:.0f}%), {len(beats)} beats "
          f"({', '.join(sorted(set(used))) or 'none'}), {len(shots)} face shots {min(lens or [0]):.1f}-{max(lens or [0]):.1f}s, {len(Bd.sfx_list)} sfx")
    lim = 60 if Bd.wide else 45
    if face_pct < lim:
        print(f"[headcast] note: face only {face_pct}% - give lines back to the speaker (target >= {lim}%: graphics are accents)")
    if (gfx - brl) / total > p.get("full_max", .25) + .08:
        print(f"[headcast] note: full-screen graphics {100 * (gfx - brl) / total:.0f}% > the preset's ~{100 * p.get('full_max', .25):.0f}%")
    progress.set(slug, "build", 100, f"{len(beats)} beats, face {face_pct}%")


# ================================================================ auto beats (Claude reviews / edits them)
EMOJI = {"money": "💰", "cash": "💵", "dollars": "💵", "rich": "💸", "argent": "💰", "riche": "💸", "phone": "📱", "téléphone": "📱", "time": "⏰",
         "temps": "⏰", "brain": "🧠", "cerveau": "🧠", "book": "📚", "books": "📚", "livre": "📚", "car": "🚗", "voiture": "🚗", "house": "🏠", "maison": "🏠",
         "ai": "🤖", "ia": "🤖", "robot": "🤖", "chart": "📈", "growth": "📈", "fire": "🔥", "idea": "💡", "idée": "💡", "goal": "🎯", "objectif": "🎯",
         "job": "💼", "business": "💼", "company": "🏢", "entreprise": "🏢", "school": "🎓", "école": "🎓", "gym": "💪", "food": "🍔", "love": "❤️", "world": "🌍",
         "monde": "🌍", "country": "🌍", "pays": "🌍", "war": "⚔️", "guerre": "⚔️", "employees": "👥", "team": "👥", "équipe": "👥", "people": "👥", "leader": "👑",
         "king": "👑", "email": "📧", "computer": "💻", "ordinateur": "💻", "coffee": "☕", "sleep": "😴", "dormir": "😴", "cried": "😢", "cry": "😢",
         "child": "🧒", "prodigy": "🌟", "star": "⭐", "plane": "✈️", "avion": "✈️", "chocolate": "🍫", "chocolat": "🍫", "video": "🎬", "vidéo": "🎬",
         "youtube": "▶️", "instagram": "📸", "tiktok": "🎵", "music": "🎵", "musique": "🎵", "gold": "🥇", "win": "🏆", "trophy": "🏆", "lock": "🔒", "key": "🔑",
         "clé": "🔑", "heart": "❤️", "coeur": "❤️", "cœur": "❤️", "health": "🩺", "santé": "🩺", "doctor": "🩺", "boss": "😎", "stress": "😰", "happy": "😄",
         "canapé": "🛋️", "sofa": "🛋️", "couch": "🛋️", "jeux": "🎮", "jeu": "🎮", "games": "🎮", "game": "🎮", "vidéos": "🎬", "videos": "🎬",
         "boîte": "📦", "box": "📦", "fatigue": "😴", "tired": "😴", "peur": "😨", "fear": "😨", "échec": "❌", "failure": "❌", "distraction": "📱",
         "signal": "📶", "paresse": "🦥", "lazy": "🦥", "argent": "💰", "travail": "💼", "work": "💼", "ennui": "🥱", "bored": "🥱", "boredom": "🥱",
         "applying": "📝", "apply": "📝", "contract": "📝", "contrat": "📝", "shop": "🛍️", "store": "🛍️", "boutique": "🛍️"}
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
       "premier": 1, "première": 1, "deuxième": 2, "second": 2, "troisième": 3, "quatrième": 4, "cinquième": 5, "sixième": 6, "septième": 7}
NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "un": 1, "deux": 2, "trois": 3,
        "quatre": 4, "cinq": 5, "sept": 7, "huit": 8, "neuf": 9, "dix": 10}
MULT = {"thousand": 1e3, "k": 1e3, "mille": 1e3, "million": 1e6, "millions": 1e6, "billion": 1e9, "milliard": 1e9, "milliards": 1e9}
UNITS = {"percent": "%", "pourcent": "%", "%": "%", "dollars": "$", "dollar": "$", "euros": "€", "euro": "€", "€": "€", "$": "$", "£": "£"}


def _spec(words, i):
    from studio.clipper import _norm
    tk = C1B.tok(words[i]["w"]); n = sum(1 for w in words[:i] if C1B.tok(w["w"]) == tk) + 1
    return _norm(words[i]["w"]) + (f"#{n}" if n > 1 else "")


def _numbers(words):
    """[(i0, i1, value, prefix, suffix)] numbers said in the transcript (digits, currency, %, k / million)"""
    out = []; i = 0
    while i < len(words):
        raw = words[i]["w"].strip(",.!?;:").replace(" ", "").replace("\xa0", "")
        m = re.match(r"^([$€£]?)(\d[\d,. ]*)(k|m|%|€|\$)?$", raw, re.I)
        if m:
            pre = m.group(1) or ""; suf = (m.group(3) or "")
            num = m.group(2).replace(" ", "")
            if re.match(r"^\d{1,3}(,\d{3})+$", num):
                num = num.replace(",", "")
            try:
                v = float(num.replace(",", "."))
            except ValueError:
                i += 1; continue
            j = i + 1
            while j < len(words) and re.match(r"^\d{3}[,.]?$", words[j]["w"]) and not pre:      # "5 000" said as two tokens
                v = v * 1000 + float(words[j]["w"].strip(",.")); j += 1
            if suf.lower() in ("k", "m"):
                v *= 1e3 if suf.lower() == "k" else 1e6; suf = "K" if suf.lower() == "k" else "M"
                v, suf = (v / 1e3, "K") if suf == "K" else (v / 1e6, "M")
            if j < len(words):
                nx = C1B.tok(words[j]["w"])
                if nx in MULT and MULT[nx] >= 1e6:
                    suf = suf or (" M" if MULT[nx] == 1e6 else " B"); j += 1
                elif nx in MULT:
                    v *= MULT[nx]; j += 1
                if j < len(words) and C1B.tok(words[j]["w"]) in UNITS:
                    u = UNITS[C1B.tok(words[j]["w"])]
                    if u == "%":
                        suf = "%"
                    elif not pre:
                        pre, suf = (u, suf) if u in "$£" else ("", suf + " " + u)
                    j += 1
            out.append((i, j, v, pre, suf.strip() if suf.strip() in ("%", "K", "M", "B") else suf))
            i = j; continue
        i += 1
    return out


WEAK = set("aka like just really very so basically actually literally potentially maybe probably even also still kind sort things thing stuff "
           "lot lots get got gonna wanna yeah okay ok oh hey well enough ever never always getting going doing having being making saying "
           "before after because while about".split())


GENERIC = set("time times fun good great nice cool bad big small little thing things stuff way ways day days people person guy guys "
              "year years lot lots part kind sort place point moment world life story question answer idea something anything everything "
              "nothing someone everyone today tomorrow yesterday right left back side end start beginning really pretty super whole "
              "amazing awesome incredible crazy happy sad hard easy new old young first last next other another same different "
              "temps chose choses truc trucs gens monde vie jour jours moment fois façon manière bon bonne bien super vraiment "
              "grand grande petit petite nouveau nouvelle".split())


def _low_value(ph, emph=None, line=None):
    """a title that says nothing on its own ("A REALLY FUN TIME", "THE WHOLE THING"): no word that carries the idea. A carrying word =
    a number, an emph word, a name (capitalised mid-line), or a content word of 5+ letters that is not generic. Generic / weak words
    must not be the majority either."""
    em = {C1B.tok(e) for e in (emph or [])}
    ws = [w for w in ph.split() if C1B.tok(w)]
    if not ws:
        return True
    tk = [C1B.tok(w) for w in ws]
    names = {C1B.tok(w["w"]) for k, w in enumerate(line or []) if k and w["w"][:1].isupper() and (line[k - 1]["w"][-1:] not in ".?!")}
    carry = [t for t in tk if t.isdigit() or t in em or t in names or (len(t) >= 5 and t not in GENERIC and t not in WEAK and t not in C1B.STOP)]
    filler = [t for t in tk if t in GENERIC or t in WEAK or t in C1B.STOP]
    strong = [t for t in tk if re.sub(r"[,.]", "", t).isdigit() or t in em or t in names]
    return not strong and (not carry or len(filler) > len(tk) / 2)


def _phrase(toks, ai=None, n=4, emph=None, cuts=()):
    """the strongest 2-n word window of a line: content words score by length, the accent / emph words double, stop / weak words at the
    edges are trimmed (titles = the key idea, not the start of the sentence)"""
    em = {C1B.tok(e) for e in (emph or [])}
    good = lambda w: C1B.tok(w) not in C1B.STOP and C1B.tok(w) not in WEAK and (len(C1B.tok(w)) > 2 or C1B.tok(w).isdigit())
    best, bs = None, -1
    for a in range(len(toks)):
        for b in range(a + 2, min(len(toks), a + n) + 1):
            seg = toks[a:b]
            if not good(seg[0]) or not good(seg[-1]) or any(a <= k < b - 1 for k in cuts):     # never across a comma / full stop
                continue
            sc = sum(len(C1B.tok(w)) * (2 if (C1B.tok(w) in em or a + k == ai) else 1) for k, w in enumerate(seg) if good(w)) - .5 * len(seg)
            if sc > bs:
                best, bs = seg, sc
    if best is None:
        cand = [w for w in toks if good(w)]
        best = cand[:n] if cand else toks[:n]
    return " ".join(best)


def auto(slug):
    """style beats from the transcript; the result is a starting point - Claude reads it, fixes texts / times, adds b-roll"""
    Bd = B(slug, hf=False); cfg, p, words, total = Bd.cfg, Bd.p, Bd.words, Bd.total
    from studio.clipper import sentences
    ev = p.get("every") or {}
    keep = [b for b in cfg.get("beats", []) if b.get("auto") != "style"]
    from studio import density as DG                    # the first draft respects the density guard (graphics are accents)
    L = DG.limits(P(slug), cfg)
    kept_r = FC.resolve_beats(Bd.K, dict(cfg, beats=keep), total)
    taken = [(b["t"], b["e"]) for b in kept_r]
    gfx_t = [(b["t"], b["e"]) for b in kept_r if b["type"] != "broll"]
    full_t = [(b["t"], b["e"]) for b in kept_r if is_full(b) and b["type"] != "broll"]
    full_budget = min(p.get("full_max", .2), (100 - L["min_face_broll_pct"]) / 100) * total - sum(e - a for a, e in full_t)
    g_budget = L["max_graphics_pct"] / 100 * total - sum(e - a for a, e in gfx_t)
    new, last = [], {}
    widx = {id(w): k for k, w in enumerate(words)}
    sents = [s for s in sentences(words) if s]
    last_s = sents[-1][0]["s"] if sents else total
    hook_end = max(2.5, min(sents[0][-1]["e"], 4.0)) if sents else 2.5     # no graphic over the first line (hook), 2.5-4 s

    def free(a, e, m=.3):
        return all(e + m <= x or a >= y + m for x, y in taken)

    def add(kind, a, e, beat, full=False, gap=None):
        nonlocal full_budget, g_budget
        gap = ev.get(kind, 0) if gap is None else gap
        if not gap or a - last.get(kind, -1e9) < gap or not free(a, e) or e > total - .1 or a < hook_end:
            return False                                  # the hook line stays on the face
        if e - a > g_budget or not all(e + L["breath"] <= x or a >= y + L["breath"] for x, y in gfx_t):
            return False                                  # graphics budget + never back to back
        if L.get("gap_all") and not all(abs(a - x) >= L["min_gap"] for x, _ in gfx_t):
            return False                                  # the member's "max 1 animation every N s"
        if full and (a < 2.5 or e > last_s - .1 or e - a > full_budget or not all(e + L["min_gap"] <= x or a >= y + L["min_gap"] for x, y in full_t)):
            return False
        new.append(dict(beat, auto="style")); taken.append((a, e)); gfx_t.append((a, e)); last[kind] = a
        g_budget -= e - a
        if full:
            full_budget -= e - a; full_t.append((a, e))
        return True

    def span(w0, w1, mn=1.2, mx=3.4):
        a = w0["s"]; e = min(max(w1["e"] + .25, a + mn), a + mx)
        return a, e
    # 1) list points -> chapter (full screen)
    n_ch = 0
    for s in sents:
        toks = [C1B.tok(w["w"]) for w in s[:3]]
        num = next((ORD[x] for x in toks if x in ORD), None)
        if num is None and len(toks) > 1 and toks[0] in ("number", "step", "rule", "tip", "principle", "numéro", "étape", "règle"):
            num = NUMW.get(toks[1]) or (int(toks[1]) if toks[1].isdigit() else None)
        if num and ev.get("chapter", 1) != 0:
            title = _phrase([C1B.clean(w["w"]) for w in s[1:9]], None, 4)
            a = s[0]["s"] - .05
            if add("chapter", a, a + 1.8, {"type": "chapter", "at": _spec(words, widx[id(s[0])]), "dur": 1.8, "num": num, "title": title}, True, gap=6):
                n_ch += 1
    # 2) numbers -> stat
    for i0, i1, v, pre, suf in _numbers(words):
        if v < 10 and not pre and suf != "%":
            continue
        pw = words[i0 - 1]["w"] if i0 else ""
        if pw[:1].isupper() and pw[-1:] not in ".?!," and C1B.tok(pw) not in C1B.STOP and not pre and not suf:
            continue                                      # "Expedition 36", "Apollo 11", "iPhone 15": a name, not a stat
        lead = " ".join(C1B.clean(w["w"]) for w in words[max(0, i0 - 2):i0] if w["s"] > words[i0]["s"] - 1.2)
        tw = []
        if not re.search(r"[,.?!;:]$", words[i1 - 1]["w"]):      # "..., 36, take care": the number ends the phrase, no tail
            for w in words[i1:i1 + 3]:
                if C1B.tok(w["w"]) not in C1B.STOP:
                    tw.append(C1B.clean(w["w"]))
                if re.search(r"[,.?!;:]$", w["w"]):
                    break                                  # the tail stops at the end of the phrase
        tail = " ".join(tw)[:28]
        a, e = span(words[i0], words[min(i1, len(words) - 1)], 2.0, 3.0)
        add("stat", a, e, {"type": "stat", "at": _spec(words, i0), "dur": round(e - a, 2), "value": v, "prefix": pre, "suffix": suf,
                           "lead": lead if Bd.p["id"] in ("louiskey", "leoduff", "denzel") else "", "tail": tail})
    # 3) short punch lines -> slam (full screen)
    for s in sents:
        if 2 <= len(s) <= 7 and s[-1]["e"] - s[0]["s"] < 2.6 and not C1B.clean(s[0]["w"])[:1].islower():   # not a fragment ("that I've had ...")
            a, e = s[0]["s"] - .04, s[-1]["e"] + .3
            add("slam", a, e, {"type": "slam", "at": _spec(words, widx[id(s[0])]), "until": _spec(words, widx[id(s[-1])]) + "@end", "dur": round(e - a, 2)},
                True)
    # 4) note cards (long lines typed in beside the face)
    for s in sents:
        if len(s) >= 9:
            a, e = s[0]["s"] - .1, min(s[-1]["e"] + .4, s[0]["s"] + 5.0)
            add("note", a, e, {"type": "note", "at": _spec(words, widx[id(s[0])]), "dur": round(e - a, 2)})
    # 5) key lines -> the preset's title (lower third / keyword line / side text); low-value phrases are not drafted
    low = []
    for s in sents:
        toks = [C1B.clean(w["w"]) for w in s]
        if len(toks) < 3:
            continue
        ai = C1B.pick_accent([x.lower() for x in toks], cfg.get("emph"))
        cuts = {k for k, w in enumerate(s) if re.search(r"[,.?!;:]$", w["w"])}
        kind = p.get("title")
        if kind == "lower":
            seg = s[max(0, (ai or 0) - 2):(ai or 0) + 3]
            a, e = seg[0]["s"] - .05, seg[0]["s"] + 2.8
            ph = _phrase(toks, ai, 4, cfg.get("emph"), cuts).split()
            k0 = next((k for k in range(len(toks)) if toks[k:k + len(ph)] == ph), 0); seg = s[k0:]
            a, e = seg[0]["s"] - .05, seg[0]["s"] + 2.8
            beat = {"type": "title", "at": _spec(words, widx[id(seg[0])]), "dur": 2.8, "text": " ".join(ph).upper()}
            ic = next((EMOJI[C1B.tok(w)] for w in ph if C1B.tok(w) in EMOJI), None)
            if ic:
                beat["icon"] = ic
        else:                                             # keyword / side text: the key phrase of the line, as it is spoken
            ph = _phrase(toks, ai, 5, cfg.get("emph"), cuts).split()
            k0 = next((k for k in range(len(toks)) if toks[k:k + len(ph)] == ph), None)
            seg = s[k0:k0 + len(ph)] if k0 is not None and len(ph) >= 2 else s[:6]
            a, e = span(seg[0], seg[-1], 1.2, 3.0)
            beat = {"type": "title", "at": _spec(words, widx[id(seg[0])]), "until": _spec(words, widx[id(seg[-1])]) + "@end", "dur": round(e - a, 2)}
        ph_txt = beat.get("text") or " ".join(C1B.clean(w["w"]) for w in seg[:6])
        if _low_value(ph_txt if beat.get("text") else " ".join(ph), cfg.get("emph"), s):
            low.append(" ".join(ph)); continue           # a lower-third must be the key idea, never "A REALLY FUN TIME"
        add("title", a, e, beat)
    # 5b) one big text BEHIND the speaker per ~20 s (polish "behind": Ali Abdaal's 3D look) on the strongest remaining key line
    if Bd.pol.get("behind"):
        for s in sents:
            toks = [C1B.clean(w["w"]) for w in s]
            if len(toks) < 3:
                continue
            ai = C1B.pick_accent([x.lower() for x in toks], cfg.get("emph"))
            cuts = {k for k, w in enumerate(s) if re.search(r"[,.?!;:]$", w["w"])}
            ph = _phrase(toks, ai, 3, cfg.get("emph"), cuts).split()
            if len(" ".join(ph)) > 22 or _low_value(" ".join(ph), cfg.get("emph"), s):
                continue
            k0 = next((k for k in range(len(toks)) if toks[k:k + len(ph)] == ph), None)
            if k0 is None:
                continue
            a = s[k0]["s"] - .05; e = min(max(s[min(k0 + len(ph), len(s)) - 1]["e"] + .9, a + 1.8), a + 2.6)
            add("back_title", a, e, {"type": "back_title", "at": _spec(words, widx[id(s[k0])]), "dur": round(e - a, 2), "text": " ".join(ph).upper()},
                gap=20)
    # 5c) short-form presets: their signature devices (studio/headcast_short.py), drafted from the transcript
    ax = p.get("auto_extra") or {}

    def kp(s_, n=4):
        toks = [C1B.clean(w["w"]) for w in s_]
        ai = C1B.pick_accent([x.lower() for x in toks], cfg.get("emph"))
        cuts = {k for k, w in enumerate(s_) if re.search(r"[,.?!;:]$", w["w"])}
        return _phrase(toks, ai, n, cfg.get("emph"), cuts)

    def two_lines(txt):
        ws = txt.upper().split(); h = math.ceil(len(ws) / 2)
        return " ".join(ws[:h]) + ("|" + " ".join(ws[h:]) if len(ws) > 1 else "")
    s0 = sents[0] if sents else None
    if s0 and ax.get("hook_band"):                       # the hook line in a black band across the chin, 1.5-2.6 s
        e = min(max(s0[min(len(s0), 8) - 1]["e"] + .15, s0[0]["s"] + 1.6), s0[0]["s"] + 2.6)     # <= 8 words, 1.6-2.6 s
        new.append({"type": "hook_band", "at": _spec(words, widx[id(s0[0])]), "dur": round(e - s0[0]["s"], 2), "auto": "style",
                    "text": " ".join((f"*{C1B.clean(w['w'])}*" if C1B.clean(w["w"]).lower() == kp(s0, 1).lower() else C1B.clean(w["w"]))
                                     for w in s0 if w["e"] <= e + .05)})
    if s0 and ax.get("title_box"):                       # white title box on the hook, 0-3 s
        new.append({"type": "title_box", "at": _spec(words, widx[id(s0[0])]), "dur": round(max(2.4, min(3.2, s0[-1]["e"] - s0[0]["s"] + .3)), 2),
                    "text": two_lines(" ".join(C1B.clean(w["w"]) for w in s0) if len(s0) <= 8 else kp(s0, 5)), "auto": "style"})
    if s0 and ax.get("banner"):                          # the promise banner, 0-4.5 s
        new.append({"type": "banner", "at": _spec(words, widx[id(s0[0])]), "dur": round(max(3.0, min(4.5, s0[-1]["e"] - s0[0]["s"] + .3)), 2),
                    "text": two_lines(" ".join(C1B.clean(w["w"]) for w in s0) if len(s0) <= 8 else kp(s0, 6)), "auto": "style"})
    b_title = (cfg.get("board_title") or "Ranked|from S to F")
    if s0 and ax.get("tier_board"):                      # the board on screen from 0.0 (tier items: Claude writes them from the transcript)
        new.append({"type": "tier_board", "at": 0, "dur": round(total, 2), "title": b_title, "auto": "style"})
        print("[headcast] tierlist: write one {\"type\": \"tier\", \"item\": \"...\", \"row\": \"A\", \"at\": \"word\"} beat per ranked item")
    if ax.get("notes"):                                  # notebook: a PAGE of headline notes (caption layer: never counted as graphics)
        picks = []                                       # one headline per idea: the key idea of a sentence as 3-7 spoken words
        for k, s_ in enumerate(sents):
            if len(s_) < 3:
                continue
            toks = [C1B.clean(w["w"]) for w in s_]
            ph = kp(s_, 7).split() if len(toks) > 7 else toks
            if len(ph) < 3:                              # a 2-word key phrase: widen it to the words around it (still one phrase)
                k0 = next((j for j in range(len(toks)) if toks[j:j + len(ph)] == ph), 0)
                lo = max(0, k0 - 2); ph = toks[lo:lo + max(3, min(6, len(toks)))]
            k0 = next((j for j in range(len(toks)) if toks[j:j + len(ph)] == ph), 0); seg = s_[k0:k0 + len(ph)]
            if len(seg) < 3 or (k and _low_value(" ".join(ph), cfg.get("emph"), s_)):
                continue
            a = seg[0]["s"] - .05
            if picks and a - picks[-1][0] < max(6.0, float(ev.get("notes", 6))):
                continue
            if any(b.get("type") in ("hook_band", "title_box", "banner") and abs(Bd.K.when(b["at"], 0) - a) < 1.5 for b in new):
                continue
            if any(x["type"] in ("roll_number", "stat") and x["t"] - 4 < a < x["e"] + .3 for x in kept_r):
                continue                                 # one top layer at a time: a rolling number owns the top
            ai = C1B.pick_accent([x.lower() for x in ph], cfg.get("emph"))
            line = " ".join(f"*{x}*" if j == ai else x for j, x in enumerate(ph))
            line = line[:1].upper() + line[1:]
            picks.append((a, seg, line))
        page = []
        for n_, (a, seg, line) in enumerate(picks):
            nxt = picks[n_ + 1][0] if n_ + 1 < len(picks) else None
            same = nxt is not None and nxt - a <= 12.5 and len(page) < 2   # max 3 lines per page, ideas <= 12.5 s apart
            tops = [x["t"] for x in kept_r if x["type"] in ("roll_number", "stat") and x["t"] > a]
            e = (nxt - .06) if same else min(a + max(3.2, seg[-1]["e"] - a + 2.2), (nxt - .3) if nxt else total - .1, (tops[0] - .3) if tops else 1e9)
            if e - a < 1.5:
                continue
            new.append({"type": "notes", "at": _spec(words, widx[id(seg[0])]), "dur": round(e - a, 2), "lines": [line], "page_lines": list(page),
                        "last": not same, "blob": n_ % 3 == 1, "auto": "style"})
            page = page + [line] if same else []
    if ax.get("roll"):                                   # numbers roll in gold at the top instead of a stat card
        for b in new:
            if b["type"] == "stat":
                b.update({"type": "roll_number", "label": b.pop("tail", ""), "ring": False}); b.pop("lead", None)
    if ax.get("flat_card"):                              # framed: a teal card on a key line ~every 12 s (in the window)
        last_c = 2.5
        for s_ in sents:
            a = s_[0]["s"] - .04
            if a - last_c < 12 or a > last_s - .5 or len(s_) < 4:
                continue
            ph = kp(s_, 3)
            if _low_value(ph, cfg.get("emph"), s_) or not free(a, a + 1.2):
                continue
            new.append({"type": "flat_card", "at": _spec(words, widx[id(s_[0])]), "dur": 1.2, "text": ph.upper(), "invert": len(new) % 2 == 1, "auto": "style"})
            taken.append((a, a + 1.2)); last_c = a
    # 6) notifications (louiskey) on message-like lines
    for k, w in enumerate(words):
        if C1B.tok(w["w"]) in ("message", "messages", "notification", "notifications", "email", "emails", "dm", "dms", "clients", "applying", "candidatures"):
            a = w["s"] - .05
            add("notif", a, a + 2.6, {"type": "notif", "at": _spec(words, k), "dur": 2.6,
                                      "items": [{"title": C1B.clean(w["w"]).capitalize(), "sub": "just now", "icon": "💬"}] * 3})
    # 7) stickers on concrete nouns with an emoji
    for k, w in enumerate(words):
        e_ = EMOJI.get(C1B.tok(w["w"]))
        if e_:
            a = w["s"] - .05
            add("sticker", a, a + 1.6, {"type": "sticker", "at": _spec(words, k), "dur": 1.6, "emoji": e_})
    cfg["beats"] = keep + sorted(new, key=lambda b: Bd.K.when(b["at"], 0))
    json.dump(cfg, open(P(slug, "facecam.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    rb = FC.resolve_beats(Bd.K, cfg, total)
    for b in rb:
        b["full"] = is_full(b)
    DG.guard(slug + " (auto draft)", rb, total, L)
    if low:
        print(f"[headcast] auto: {len(low)} low-value title(s) not drafted: " + "; ".join(f'"{x.upper()}"' for x in low[:8]))
    kinds = {}
    for b in new:
        kinds[b["type"]] = kinds.get(b["type"], 0) + 1
    print(f"[headcast] {slug}: {len(new)} auto beats for {p['name']} ({', '.join(f'{v} {k}' for k, v in kinds.items()) or 'none'}), {len(keep)} kept. "
          f"READ facecam.json beats: fix texts (titles = the key idea, 2-5 words), drop weak ones, add progress / side_card / bars / notif "
          f"where the script has the data, b-roll via nouns / broll --insert -> python -m studio.facecam make {slug}")


# ================================================================ reference -> nearest preset
def ref(slug, src):
    """a reference video (file or link) -> features -> nearest preset + notes in facecam.json; a contact sheet to LOOK at"""
    d = P(slug, "ref"); os.makedirs(d, exist_ok=True)
    path = src
    if re.match(r"^https?://", src):
        path = os.path.join(d, "ref.mp4")
        if not os.path.exists(path):
            import contextlib
            try:
                import truststore; truststore.inject_into_ssl()
            except ImportError:
                pass
            import yt_dlp
            o = {"quiet": True, "no_warnings": True, "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
                 "format": "bv*[height<=720]+ba/b[height<=720]", "merge_output_format": "mp4", "outtmpl": os.path.join(d, "ref.%(ext)s")}
            from studio import cookiecopy, netproxy, ytlock         # the member's download proxy: YouTube links only, on a free lane
            ck = os.path.join(ROOT, "cookies.txt")
            yt = re.search(r"(youtube\.com|youtu\.be)/", src, re.I)              # a YouTube link (with or without a proxy)
            mark = ytlock.downloading(f'the Head Cast reference download for "{slug}"') if yt else contextlib.nullcontext()
            with mark:                                          # (the Autopilot tracker reads no YouTube during it, nor right after)
                for login in (False, True):                     # no login first; then a login when YouTube asks for one:
                    tmp = None                                  # the lane's own (AdsPower download account), else cookies.txt
                    try:
                        with (netproxy.light("Head Cast reference") if netproxy.for_url(src) else contextlib.nullcontext()):
                            oo = dict(o)
                            if login:
                                own = netproxy.with_lane_login(oo) if netproxy.for_url(src) else oo
                                if own is not oo:
                                    oo = own
                                elif os.path.exists(ck):        # yt-dlp rewrites its cookie file: a copy of its own (cookiecopy),
                                    tmp = cookiecopy.copy(ck, "headcast")      # dropped below once the YoutubeDL is closed
                                    if tmp:
                                        oo["cookiefile"] = tmp
                                else:
                                    break
                            with yt_dlp.YoutubeDL(netproxy.apply(oo, force_direct=not netproxy.for_url(src))) as y:
                                y.download([src])
                        break
                    except Exception as e:
                        print("[headcast] download:", str(e)[:160])
                    finally:
                        cookiecopy.drop(tmp)                    # (security report 1, M-04: rona_cookies_ref.txt stayed in the temp folder)
        if not os.path.exists(path):
            sys.exit("[headcast] could not download the reference - download it in the browser and pass the file")
    f = HS.features(path); near = HS.nearest(f); best = near[0][1]
    notes = HS.notes_for(f, best)
    a, b = f["span"]
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", path, "-t", str(min(120, b - a)), "-vf", "fps=0.5,scale=480:-2,tile=4x4", os.path.join(d, "sheet_%02d.jpg")])
    cfgp = P(slug, "facecam.json")
    cfg = jl(cfgp, {}) or {}
    cfg["ref"] = src; cfg["ref_features"] = f; cfg["ref_nearest"] = near[:3]; cfg["ref_notes"] = notes
    if not cfg.get("beats") or not HS.is_headcast(cfg.get("style")):
        cfg["style"] = best; cfg.setdefault("aspect", "16:9")
    if os.path.exists(cfgp) or os.path.isdir(P(slug)):
        json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # (face None: OpenCV's face model did not load - a non-English tool folder, bug 2026-11-12 - not a measured 0 %)
    print(f"[headcast] reference: {f['cuts']} hard cuts/min ({f.get('shots', f['cuts'])} shot changes/min incl. punch-ins), brightness {f['bright']}, saturation {f['sat']}, face in {'? (not measured)' if f['face'] is None else str(int(f['face'] * 100)) + '%'} of frames")
    print(f"[headcast] nearest presets: {', '.join(f'{n} ({d_})' for d_, n in near[:3])} -> style {cfg['style']}")
    for n in notes:
        print("[headcast]   note:", n)
    print(f"[headcast] LOOK at {d}/sheet_*.jpg: captions? side text? full-screen stages? colours? -> adjust facecam.json (accent, captions, punch_every, grade) "
          f"and the beats; never copy the reference's footage, logos, names or music")


# ================================================================ review: sheets + qc (any aspect)
def _frames(path, w, h):
    import tempfile
    td = tempfile.mkdtemp(prefix="hcsheet_")
    run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-q:v", "4", os.path.join(td, "f%05d.jpg")])
    return td, len(os.listdir(td))


def sheet(slug):
    from PIL import Image, ImageDraw, ImageFont
    try:                                                   # a real TTF: the default PIL font shows boxes for é / è / ç
        fnt = ImageFont.truetype(os.path.join(ROOT, "library", "fonts", "Inter.ttf"), 13)
    except Exception:
        fnt = None
    out = P(slug, "out", "short.mp4"); meta = jl(P(slug, "hf_short", "short.json"))
    if not os.path.exists(out):
        sys.exit("render first")
    W, H = meta.get("w", 1080), meta.get("h", 1920)
    tw, th = (320, 180) if W > H else (216, 384)
    fps = meta["fps"]; td, n = _frames(out, tw, th)
    im = lambda i: Image.open(os.path.join(td, f"f{min(max(i, 0), n - 1) + 1:05d}.jpg"))
    ts = [round(.5 * k + .25, 2) for k in range(int(meta["total"] / .5))]
    cols = 8 if W > H else 10; rows = math.ceil(len(ts) / cols)
    S = Image.new("RGB", (cols * tw, rows * (th + 16)), "#111"); d = ImageDraw.Draw(S)
    for k, t in enumerate(ts):
        x, y = (k % cols) * tw, (k // cols) * (th + 16)
        S.paste(im(int(t * fps)), (x, y + 16)); d.text((x + 3, y + 2), f"{t:.2f}s", fill="yellow", font=fnt)
    S.save(P(slug, "out", "sheet.jpg"), quality=86)
    cuts = meta["cuts"]
    C = Image.new("RGB", (4 * tw + 8, max(1, len(cuts)) * (th + 16)), "#111"); d = ImageDraw.Draw(C)
    for r, c in enumerate(cuts):
        f0 = int(round(c * fps))
        for j, fi in enumerate((f0 - 2, f0 - 1, f0, f0 + 1)):
            C.paste(im(fi), (j * tw + (8 if j >= 2 else 0), r * (th + 16) + 16))
        ey = next((x for x in meta.get("eye_trace") or [] if abs(x[0] - c) < .05), None)   # eye trace: how far the focus jumps
        d.text((3, r * (th + 16) + 2), f"cut {r + 1} @ {c:.2f}s" + (f"   eye {ey[1]} {100 * ey[2]:.0f}%" if ey else ""),
               fill=("red" if ey and ey[2] > .3 else "yellow"), font=fnt)
    C.save(P(slug, "out", "cuts.jpg"), quality=86)
    bw, bh = (480, 270) if W > H else (270, 480)
    tiles = []
    for b in meta.get("beats", []):
        for f in (.35, .8):
            tt = b["t"] + (b["e"] - b["t"]) * f
            fr = Image.open(os.path.join(td, f"f{min(max(int(tt * fps), 0), n - 1) + 1:05d}.jpg")).resize((bw, bh))
            tiles.append((fr, f"{tt:.2f}s {b['type']} {str(b.get('label', '')).replace('*', '')[:24]}"))
    if tiles:
        cols = 4 if W > H else 8
        S = Image.new("RGB", (cols * bw, math.ceil(len(tiles) / cols) * (bh + 24)), "#111"); d = ImageDraw.Draw(S)
        for k, (fr, lab) in enumerate(tiles):
            x, y = (k % cols) * bw, (k // cols) * (bh + 24)
            S.paste(fr, (x, y + 24)); d.text((x + 4, y + 4), lab[:60], fill="yellow", font=fnt)
        S.save(P(slug, "out", "beats.jpg"), quality=86)
    shutil.rmtree(td, ignore_errors=True)
    for f in ("sheet.jpg", "cuts.jpg", "beats.jpg"):
        print(P(slug, "out", f))


def face_share(path, step=1.0):
    """share of output frames (1 / s) where a face is visible (OpenCV Haar) - the 'face on screen most of the time' check"""
    import cv2, numpy as np
    fw, fh = 480, 270
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.strip().split(",")
    pr = [x for x in pr if x.strip().isdigit()][:2]            # csv may end with a stray "," (side data on re-encoded files)
    if len(pr) == 2 and int(pr[1]) > int(pr[0]):
        fw, fh = 270, 480
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={1 / step},scale={fw}:{fh}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    # (bug, 2026-11-12: a tool folder under OneDrive\<Arabic name>: OpenCV loads its face model EMPTY from a path with non-English
    # letters and detectMultiScale crashes with '!empty()'.) cvsafe.cascade: a plain-letter copy, else None -> None = not measured
    from studio import cvsafe
    casc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml"))
    if casc is None:
        return None
    n = len(raw) // (fw * fh); hit = 0
    for i in range(n):
        g = cv2.equalizeHist(np.frombuffer(raw[i * fw * fh:(i + 1) * fw * fh], np.uint8).reshape(fh, fw))
        hit += bool(len(casc.detectMultiScale(g, 1.1, 4, minSize=(24, 24))))
    return hit / max(n, 1)


def qc(slug):
    from studio import shorts
    meta = jl(P(slug, "hf_short", "short.json")); W, H = meta.get("w", 1080), meta.get("h", 1920)
    probs = [x for x in shorts.qc(slug) if not x.startswith("format is not")]
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt,width,height", "-of", "json",
                                    P(slug, "out", "short.mp4")], capture_output=True, text=True).stdout)["streams"][0]
    if (pr["width"], pr["height"]) != (W, H) or pr["codec_name"] != "h264" or pr["pix_fmt"] != "yuv420p":
        probs.append(f"format {pr['codec_name']} {pr['pix_fmt']} {pr['width']}x{pr['height']} (want h264 yuv420p {W}x{H})")
    fs = face_share(P(slug, "out", "short.mp4"))
    if fs is None:                                      # the face model did not load (cvsafe warned): never a false "only 0 %"
        print("[qc] face share not measured (OpenCV's face finder did not load - see the [opencv] line)")
    else:
        print(f"[qc] face visible in {100 * fs:.0f}% of the seconds (planned {meta.get('face_pct')}% face beats; Haar misses profiles / big zooms)")
        if fs < (.55 if W > H else .4):
            probs.append(f"face on screen only {100 * fs:.0f}%")
    print("[headcast qc] clean" if not probs else f"[headcast qc] {len(probs)} problem(s): " + "; ".join(probs))
    return probs


if __name__ == "__main__":
    print(__doc__)
