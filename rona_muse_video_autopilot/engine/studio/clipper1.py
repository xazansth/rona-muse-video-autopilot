# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 1 - the human / talking-head motion style (research/clipper1: BRIEF.md + devices_0-110 / 110-220 / 220-327.md, a showreel
of ~12 client edits by one short-form editor). Shared rules of that editor, rebuilt with our own shapes, never their brands / logos / copy:
  * graphics fill ~65-75 % of the runtime; the speaker appears in 0.5-2 s face beats (min 25-35 % face over the video)
  * every noun / number / action becomes a ~1.5 s self-built graphic that ACTS OUT the line (a counter on the amount, a button on
    "sign up", a typing bar on "search", a list on "everything I do" ...)
  * two-tier word-by-word captions on the face (small light lead words + ONE big glowing italic accent word), chest height y 950-1200,
    never over the face, optionally BEHIND the speaker (person matte from studio.facecam)
  * ONE accent colour per video on a dark radial-glow stage (scanlines + vignette) or a white stage with a soft accent blob
  * soft transitions: accent blob wipe, motion-blur push, glitch / RGB split, diagonal neon wipe, speaker-into-card (studio.facecam)
  * music bed + whoosh / pop / type / cash SFX on every entry

Used by studio/facecam.py (FACECAM EDITOR) and registered as the Podcast Reaper clip style "clipper1" (studio/clipstyles.py).

Themes (THEMES, one per reference edit): sage (olive-black + sage, serif) · blue (navy + sky blue) · cyan (white + cyan, serif italic
accent) · neon (#0F1917 + #00C319) · mint (black-green + mint) · orange (light grey-white + orange, navy text) · electric (navy +
electric blue) · lime (white + dark green / lime) · violet (black-violet + purple).

Devices: fn(K, t, dur, **params) - K = Kit (els, js, sfx, words). Text markup in every text param: *word* = the accent word.
"head": true (default on most stages) = the spoken words of the beat type in on top (y ~250); "head": "text" = your own words;
"head": false = none. Item times ("items_at": ["word", "word#2", 12.3]) are spoken words or output seconds (the beat itself
uses "at" / "until" in studio.facecam; called directly, devices take the list as "at").
  type_stage    text, ghost (giant blurred word behind), spread (accent letters snap together), underline
  word_box      word, sub, over (on the face, chest-down)
  pill_chain    items [..], items_at [..]  - pills stack + swap with curved arrows, last one snaps straight
  ui_pop        kind button|input|chat|toggle, text, label (button: new label after the click; chat: sender name), click (time),
                results [..] (input: chips under the bar), over
  glass_counter from, to, prefix, suffix, dec, label, sub, trend ("+38%"), rain (money rain), over
  money_rain    (over the face) bills falling
  stack_list    items [str | {t, sub, val, icon}], kind notif|check|chat, items_at [..], over
  icon_orbit    center (emoji / text), icons [emoji ..], text
  rank_tiles    labels [..] (n tiles) or n, focus (1-based), focus_at
  product_card  title, price, old, tags [..], emoji | img, cta, click
  carousel      items [{title, sub, emoji | img, color}], items_at [..]  (cover-flow, one step per spoken item)
  app_screen    title, rows [{t, sub, val, icon}], focus [row index ..], items_at [..], button, done
  spotlight     center, items [..], items_at [..]  (dim + blur everything but the spoken item)
  map_pins      country, n (dots), from, to, prefix, suffix, label
  flow_nodes    steps [{t, sub, icon}], items_at [..]  (grey blurred placeholders sharpen into cards, connector draws)
  compare_bars  a {label, value, text}, b {...}, pct_from, pct_to, pct_label
  state_card    kind success|error, title, sub, button, processing
  face_card     the speaker in a rounded glowing card with a player bar, punches back to full screen (facecam only)
  hero_object   img (cut-out PNG: python -m studio.cutout) | emoji, label  (rings, float, sparkles)
  time_roll     from, to (years / numbers rolling like a slot machine), label
  tint_hit      color, word, x (red X)  (over the face: colour wash + word slam)
  step_title    num, kicker, title  (huge italic numeral, chapter step)
  audience_grid n, hits, label  (avatar grid, a reticle hops and lights the found people)
  broll         src (image / video), start, motion push|pull|pan_l|pan_r|drift, fit cover|blur, frame full|card, over lower|upper|pip,
                label  (b-roll cut-away, always moving; framed by the theme: a theme "broll" dict {frame, r, rim, glow, grade, scrim} or
                its radius / rim / grade keys - every `from studio.clipper1 import *` style inherits it; facecam beat type "broll")
Transitions (studio.facecam beat "in"/"out"): blob · push · glitch · diag · flash · blur · card · cut.
SFX: pick_sfx(kind, seed, avoid) picks from library/sfx/INDEX.json (no back-to-back repeats); "pop" -> POP_FALLBACK (None = silent).
Times: Kit.when / word_time: "word", "word#2", "word@>12.5" (first after 12.5 s), "word@end", "word+0.2". Timeline positions are
clamped to >= 0 (ft / to / st and the transitions).

  python -m studio.clipper1 reel [theme]      every device once -> projects/clipper1_reel/out/short.mp4 (+ sheet) to LOOK at
  python -m studio.clipper1 themes            list the themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio.clipper import esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920

# ================================================================ themes (one accent per video)
FACES = [("C1Inter", "Inter.ttf", "100 900"), ("C1MI", "Montserrat-Italic-VF.ttf", "100 900"), ("C1Pop", "Poppins-Bold.ttf", "700"),
         ("C1PopX", "Poppins-ExtraBold.ttf", "800"), ("C1Ser", "CormorantGaramond.ttf", "300 700"), ("C1Cin", "Cinzel.ttf", "400 900"),
         ("C1PlayI", "PlayfairDisplay-Italic-VF.ttf", "400 900"), ("C1Russo", "RussoOne-Regular.ttf", "400"),
         ("C1Mono", "JetBrainsMono.ttf", "100 800")]

_D = dict(dark=True, tx="#FFFFFF", mu="#93A2A0", lf="C1Inter", lw=600, af="C1MI", aw=800, nf="C1Inter", on="#FFFFFF", pill="#0E1712")
THEMES = {
    "sage": dict(_D, name="Sage serif (olive-black, sage, serif caps)", bg0="#2B331F", bg1="#0A0C07", ac="#B9C7A5", ac2="#E8F0D8",
                 mu="#A3AC94", lf="C1Ser", lw=600, af="C1Cin", aw=700, nf="C1Cin", pill="#1B2113", on="#10120B"),
    "blue": dict(_D, name="Navy blue (navy-black, royal / sky blue)", bg0="#0A3F7E", bg1="#03020B", ac="#19A6ED", ac2="#9ED8FF",
                 mu="#93A6C2", pill="#0B1E3A"),
    "cyan": dict(_D, name="White cyan (white + graphite, cyan, serif italic accent)", dark=False, bg0="#FFFFFF", bg1="#E3EEF3",
                 ac="#04BDF0", ac2="#A8EDFD", tx="#1E2A33", mu="#6E7E8A", af="C1PlayI", aw=800, pill="#1B4C6F"),
    "neon": dict(_D, name="Neon green (#0F1917 stage, #00C319)", bg0="#1C3625", bg1="#050B08", ac="#00C319", ac2="#7CFF8A",
                 mu="#8FA898", pill="#0E1F15"),
    "mint": dict(_D, name="Mint black (black-green, mint)", bg0="#133A25", bg1="#020703", ac="#5BD593", ac2="#C2F7D9", mu="#8DB09C",
                 lf="C1Pop", lw=700, pill="#0C1F12", on="#062012"),
    "orange": dict(_D, name="Orange light (white stage, orange, navy text)", dark=False, bg0="#FFFFFF", bg1="#E6E9F2", ac="#F3992A",
                   ac2="#FFD9A8", tx="#0B2A66", mu="#7D8597", pill="#0B2A66"),
    "electric": dict(_D, name="Electric blue (navy-black, electric blue)", bg0="#0C2260", bg1="#00030F", ac="#2F86EA", ac2="#A9D2FF",
                     mu="#8E9CC0", aw=900, pill="#0A1640"),
    "lime": dict(_D, name="White dark-green lime", dark=False, bg0="#FFFFFF", bg1="#E9F2E4", ac="#5C9E31", ac2="#E0FCB6", tx="#1F3A26",
                 mu="#6F8073", lw=700, pill="#1F3A26"),
    "violet": dict(_D, name="Black violet (black-violet, purple glow)", bg0="#2B0F48", bg1="#040306", ac="#A74EE5", ac2="#E1C2FF",
                   mu="#A397B5", lw=500, aw=900, pill="#1A0B2C"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "neon", THEMES["neon"]), id=t or "neon")


def _rgba(h, a):
    h = h.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def tvars(th):
    d = th["dark"]
    cd = (f"linear-gradient(160deg,{_rgba(th['ac'], .16)},rgba(255,255,255,.035) 55%,rgba(255,255,255,.02))" if d else "#FFFFFF")
    return (f"--ac:{th['ac']};--ac2:{th['ac2']};--acg:{_rgba(th['ac'], .6 if d else .35)};--acs:{_rgba(th['ac'], .16)};--bg0:{th['bg0']};"
            f"--bg1:{th['bg1']};--tx:{th['tx']};--mu:{th['mu']};--cd:{cd};--rm:{_rgba(th['ac2'], .32) if d else '#E3E7EE'};"
            f"--cs:{'0 30px 80px rgba(0,0,0,.5)' if d else '0 30px 70px rgba(20,30,60,.16)'};--lf:'{th['lf']}';--lw:{th['lw']};"
            f"--af:'{th['af']}';--aw:{th['aw']};--nf:'{th['nf']}';--pill:{th['pill']};--on:{th['on']};--scan:{.035 if d else 0};"
            f"--vig:{.6 if d else .05};--ink:{'#FFFFFF' if d else '#0E1726'};--soft:{'rgba(255,255,255,.07)' if d else '#F2F4F8'}")


CSS = """
.c1{position:absolute;inset:0;overflow:hidden;color:var(--tx);font-family:var(--lf);font-weight:var(--lw)}
.c1bg{position:absolute;inset:-4px;background:radial-gradient(115% 70% at 50% 46%,var(--bg0) 0%,var(--bg1) 74%)}
.c1scan{position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,var(--scan)) 0 1px,transparent 1px 3px)}
.c1vig{position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 50%,transparent 52%,rgba(0,0,0,var(--vig)) 100%)}
.c1blob{position:absolute;border-radius:50%;filter:blur(70px);background:var(--ac);opacity:.2}
.c1cam{position:absolute;inset:0;transform-origin:50% 50%}
.c1a{position:absolute}
.c1card{position:absolute;border-radius:36px;background:var(--cd);border:1.5px solid var(--rm);box-shadow:var(--cs)}
.c1acc{font-family:var(--af);font-weight:var(--aw);color:var(--ac);text-shadow:0 0 30px var(--acg)}
.c1w{display:inline-block;margin:0 .11em}
.c1num{font-family:var(--nf);font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.c1mu{color:var(--mu)}
.c1head{position:absolute;left:50px;right:50px;text-align:center;line-height:1.12}
.c1head .l{font-size:58px;color:var(--tx)}
.c1chip{position:absolute;white-space:nowrap;border-radius:999px;padding:18px 34px;font-family:'C1Inter';font-weight:700;letter-spacing:.06em;
  text-transform:uppercase;font-size:30px;background:var(--pill);color:#fff;border:1.5px solid var(--rm);box-shadow:0 12px 30px rgba(0,0,0,.25)}
.c1cap{position:absolute;left:30px;right:30px;height:0}
.c1g{position:absolute;left:0;right:0;top:0;transform:translateY(-50%);text-align:center;opacity:0}
.c1l{display:block;font-family:var(--lf);font-weight:var(--lw);font-size:58px;line-height:1.14;color:#fff;
  text-shadow:0 3px 16px rgba(0,0,0,.8),0 1px 4px rgba(0,0,0,.75),0 0 2px rgba(0,0,0,.6)}
.c1b{display:block;font-family:var(--af);font-weight:var(--aw);font-size:140px;line-height:1.02;color:var(--ac);letter-spacing:-.01em;
  text-shadow:0 0 34px var(--acg),0 8px 26px rgba(0,0,0,.5)}
"""

STOP = set("a an the and or but so of to in on at by for with from is are was were be been it its it's this that these those he she they "
           "we you i his her their our your my me him them as if then than there here what which who when where why how not no do does did "
           "can could will would should just very really all any some one two going get got gonna have has had about like into out up "
           "there's that's what's here's it's he's she's they're we're you're i'm i've we've they've you've i'll we'll they'll you'll "
           "i'd we'd they'd you'd he'd don't doesn't didn't isn't aren't wasn't can't won't wouldn't couldn't shouldn't let's".split())
# contractions joined 2026-10-20 ("THERE'S" / "THAT'S" won the accent on a podcast payoff). can't / won't stay accents when listed in emph
FILLERS = {"um", "uh", "uhm", "umm", "erm", "er", "hmm", "mm", "ah", "eh"}


def tok(w):
    return re.sub(r"[^\w$%'-]", "", w.lower()).strip("'")


def clean(w):
    return re.sub(r"^[\"'(]+|[\"'),.;:!?]+$", "", w)


def pick_accent(tokens, emph=None):
    """index of the accent word: an emph word, else a number, else the longest content word (>= 4 letters); None if nothing fits"""
    em = {tok(e) for e in (emph or [])}
    for k, x in enumerate(tokens):
        if tok(x) in em:
            return k
    for k, x in enumerate(tokens):
        if re.search(r"\d", x):
            return k
    cand = [(len(tok(x)), k) for k, x in enumerate(tokens) if tok(x) not in STOP and len(tok(x)) >= 3]
    return max(cand)[1] if cand else None


def fit(word, width=960, mx=170, k=0.6):
    return int(max(54, min(mx, width / max(1, k * len(word)))))


_WSPEC = re.compile(r"^(.+?)(?:#(\d+))?(?:@>([\d.]+))?(?:#(\d+))?(@end)?([+-][\d.]+)?$")


def word_time(spec, words):
    """time of a spoken word: "money" (1st time said) / "money#3" (3rd time) / "money@>12.5" (first time after 12.5 s; "money@>12.5#2" =
    the 2nd after it) / "money@end" (when it ends) / "money+0.2" / "money-0.1"; several words "the money" match in a row. None = not said"""
    if isinstance(spec, (int, float)):
        return float(spec)
    m = _WSPEC.match(str(spec).strip())
    if not m:
        return None
    word, nth = m.group(1), int(m.group(2) or m.group(4) or 1)
    after, end, off = float(m.group(3)) if m.group(3) else None, m.group(5), float(m.group(6) or 0)
    target = [tok(x) for x in word.split()]
    k = 0
    for i in range(len(words)):
        if after is not None and words[i]["s"] < after - 0.02:
            continue
        if [tok(w["w"]) for w in words[i:i + len(target)]] == target:
            k += 1
            if k == nth:
                return round((words[i + len(target) - 1]["e"] if end else words[i]["s"]) + off, 3)
    return None


# ================================================================ SFX: library/sfx/INDEX.json categories, no back-to-back repeats
POP_FALLBACK = None              # Rona removed the pop sounds: devices asking for "pop" stay silent; set e.g. "click" or "bubble" to give them one
SFX_ALIAS = {"money": "cash", "type": "typing", "keys": "typing", "swish": "swoosh"}
SFX_MAX_DUR = {"whoosh": 1.4, "swoosh": 1.4, "glitch": 1.2, "click": 0.8, "impact": 2.2, "cash": 2.5, "ding": 1.6, "typing": 3.5, "bubble": 1.0,
               "camera": 1.2, "swipe": 1.2}
_SFXI = {}


def sfx_index():
    """{category: [file, ...]} from library/sfx/INDEX.json (silent or over-long files from INDEX_META.json left out)"""
    if not _SFXI:
        d = os.path.join(ROOT, "library", "sfx")
        try:
            idx = json.load(open(os.path.join(d, "INDEX.json"), encoding="utf-8"))
        except Exception:
            idx = {}
        try:
            meta = json.load(open(os.path.join(d, "INDEX_META.json"), encoding="utf-8"))
        except Exception:
            meta = {}
        for cat, fs in idx.items():
            mx = SFX_MAX_DUR.get(cat, 99)
            ok = [f for f in fs if os.path.exists(os.path.join(d, f)) and (meta.get(f, {}).get("lufs") or -20) > -45
                  and (meta.get(f, {}).get("dur") or 0) <= mx]
            _SFXI[cat] = ok or [f for f in fs if os.path.exists(os.path.join(d, f))]
    return _SFXI


def pick_sfx(kind, seed=0, avoid=None):
    """a sound file of category `kind` (INDEX.json: whoosh swoosh glitch impact riser cash click ding typing bubble camera swipe;
    aliases money -> cash, type -> typing; "pop" -> POP_FALLBACK, None = silent). seed picks one; avoid = file(s) not to use
    (the last one of that kind: no back-to-back repeats). -> path or None"""
    if kind == "pop":
        kind = POP_FALLBACK
    kind = SFX_ALIAS.get(kind, kind)
    if not kind:
        return None
    d = os.path.join(ROOT, "library", "sfx")
    fs = sfx_index().get(kind)
    if not fs:
        import glob as _g
        fs = sorted(os.path.basename(f) for f in _g.glob(os.path.join(d, f"{kind}-*.wav")))
    if not fs:
        return None
    av = {os.path.basename(a) for a in ([avoid] if isinstance(avoid, str) else (avoid or ())) if a}
    cand = [f for f in fs if f not in av] or fs
    return os.path.join(d, cand[int(abs(seed)) % len(cand)])


# ================================================================ kit = what every device writes into
class Kit:
    """els / js of a HyperFrames page; sfx(t, kind, vol) collects sounds; words = output-timeline words (for "head": true and "at")"""
    def __init__(self, hf, th="neon", words=None, sfx=None, face=None, emph=None, track0=100):
        self.hf, self.th, self.words = hf, theme(th), list(words or []),
        self.els, self.js, self.n, self._sfx, self.face, self.emph = [], [], 0, sfx, face, list(emph or [])
        self.marks, self.caps_off, self._track = [], [], track0
        if hf:
            os.makedirs(os.path.join(hf, "media"), exist_ok=True)

    def uid(self, p="d"):
        self.n += 1
        return f"k{p}{self.n}"

    def track(self):
        self._track += 1
        return self._track

    def sfx(self, t, kind, vol=0.22):
        if self._sfx:
            self._sfx(max(t, 0), kind, vol)

    def media(self, src):
        self.n += 1; name = f"c1_{self.n}_{os.path.basename(src)}".replace(" ", "_")
        shutil.copy(src, os.path.join(self.hf, "media", name))
        return "media/" + name

    def mark(self, t):
        self.marks.append(round(t, 3))

    def hide_caps(self, a, b):
        self.caps_off.append((a, b))

    def punch(self, t, scale=1.12, shake=False):          # shortstyles devices call it; faces punch through facecam instead
        pass

    def when(self, spec, default=None):
        if spec is None:
            return default
        if isinstance(spec, (int, float)):
            return float(spec)
        t = word_time(spec, self.words)
        if t is None:
            print(f"[clipper1] word '{spec}' not spoken - using {default}")
            return default
        return t

    def spoken(self, t, dur):
        return [w for w in self.words if t - 0.12 <= w["s"] < t + dur - 0.12]

    def emoji(self, char, size, style=""):
        from studio.shortstyles import _twemoji
        f = _twemoji(char) if char else None
        if f:
            return f'<img src="{self.media(f)}" style="width:{size}px;height:{size}px;{style}">'
        return f'<span style="font-size:{int(size * .8)}px;line-height:1;{style}">{esc(char or "")}</span>'


def J(K, s):
    K.js.append(s)


def _p0(at):
    """GSAP timeline positions are never negative (a beat at 0.0 s with a lead-in used to break the whole timeline)"""
    return max(float(at), 0.0)


def ft(K, sel, at, frm, to):
    K.js.append(f'tl.fromTo("{sel}",{json.dumps(frm)},{json.dumps(to)},{_p0(at):.3f});')


def to(K, sel, at, props):
    K.js.append(f'tl.to("{sel}",{json.dumps(props)},{_p0(at):.3f});')


def st(K, sel, at, props):
    K.js.append(f'tl.set("{sel}",{json.dumps(props)},{_p0(at):.3f});')


def blur_in(K, sel, at, d=0.18, y=16, scale=None):
    f = {"opacity": 0, "y": y, "filter": "blur(9px)"}; tt = {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": d, "ease": "power3.out"}
    if scale is not None:
        f["scale"] = scale; tt["scale"] = 1
    ft(K, sel, at, f, tt)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True):
    th = K.th; bg = ""
    if stage:
        bg = '<div class="c1bg"></div>'
        if th["dark"]:
            bg += f'<div class="c1blob" id="{i}_bl" style="left:190px;top:520px;width:700px;height:700px;opacity:.15"></div>'
        else:
            bg += (f'<div class="c1blob" id="{i}_bl" style="left:90px;top:1180px;width:900px;height:760px;opacity:.22"></div>'
                   f'<div class="c1blob" style="left:520px;top:-260px;width:700px;height:600px;opacity:.10"></div>')
        bg += '<div class="c1scan"></div><div class="c1vig"></div>'
        ft(K, f"#{i}_bl", t, {"x": -70}, {"x": 70, "duration": max(dur, .3), "ease": "none"})
    body = f'<div class="c1cam" id="{i}_c">{inner}</div>' if cam else inner
    K.els.append(f'<div id="{i}" class="clip c1" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                 f'style="z-index:{z};{tvars(th)};{style}">{bg}{body}</div>')
    K.mark(t)
    return i


def items_times(K, t, dur, n, at=None, lead=0.15, span=0.72):
    """times for n items: the spoken words in `at`, else evenly over the first `span` of the beat"""
    out = []
    step = min(0.55, dur * span / max(n, 1))
    for k in range(n):
        dft = t + lead + k * step
        out.append(K.when(at[k], dft) if at and k < len(at) else dft)
    return out


def words_for(K, t, dur, text=None):
    """[(word, time, is_accent)]: own text (*x* = accent; times spread over the beat) or the spoken words of the beat"""
    if text:
        raw = text.split()
        acc = [k for k, x in enumerate(raw) if x.startswith("*")]
        toks = [x.strip("*") for x in raw]
        ai = acc[0] if acc else pick_accent(toks, K.emph)
        step = min(0.2, dur * 0.5 / max(len(toks), 1))
        return [(x, t + 0.06 + k * step, k == ai) for k, x in enumerate(toks)]
    ws = K.spoken(t, dur)
    toks = [clean(w["w"]) for w in ws]
    ai = pick_accent(toks, K.emph)
    return [(x, max(t + 0.02, w["s"] - 0.03), k == ai) for k, (x, w) in enumerate(zip(toks, ws))]


def head(K, i, t, dur, h, y=250, small=58, big=112):
    """headline in the top third, built word by word (spoken words or your own text), accent word on its own line"""
    if not h:
        return ""
    its = words_for(K, t, dur, h if isinstance(h, str) else None)
    if not its:
        return ""
    ai = next((k for k, x in enumerate(its) if x[2]), None)
    pre = its if ai is None else its[:ai]; post = [] if ai is None else its[ai + 1:]
    out = ""

    def line(lst, base):
        return "".join(f'<span class="c1w" id="{i}_h{base + k}">{esc(w)}</span>' for k, (w, _, _) in enumerate(lst))
    if pre:
        out += f'<div class="l">{line(pre, 0)}</div>'
    if ai is not None:
        w = its[ai][0]; fs = fit(w, 940, big)
        out += f'<div class="c1acc" style="font-size:{fs}px;line-height:1.05"><span class="c1w" id="{i}_h{ai}">{esc(w)}</span></div>'
    if post:
        out += f'<div class="l">{line(post, ai + 1)}</div>'
    for k, (w, tt, a) in enumerate(its):
        if a:
            ft(K, f"#{i}_h{k}", tt, {"opacity": 0, "scale": .6, "filter": "blur(12px)"},
               {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .28, "ease": "back.out(1.8)"})
        else:
            blur_in(K, f"#{i}_h{k}", tt)
    return f'<div class="c1head" style="top:{y}px;font-size:{small}px">{out}</div>'


CURSOR = ('<svg width="64" height="78" viewBox="0 0 32 39"><path d="M2 2 L2 31 L9.5 24.5 L14.5 36 L20 33.5 L15 22.5 L25 22.5 Z" '
          'fill="#111" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/></svg>')


def cursor_click(K, i, t_click, x, y, frm=(300, 380)):
    """a cursor glides in and clicks at (x, y) -> html; ripple + press handled by the caller"""
    cid = f"{i}_cur"
    html = f'<div class="c1a" id="{cid}" style="left:{x}px;top:{y}px;z-index:9;filter:drop-shadow(0 8px 12px rgba(0,0,0,.35))">{CURSOR}</div>'
    ft(K, f"#{cid}", t_click - .42, {"x": frm[0], "y": frm[1], "opacity": 0}, {"x": 0, "y": 0, "opacity": 1, "duration": .38, "ease": "power2.out"})
    ft(K, f"#{cid}", t_click, {"scale": 1}, {"scale": .82, "duration": .08, "yoyo": True, "repeat": 1})
    K.sfx(t_click, "pop", .24)
    return html


def ripple(K, i, t, x, y, r=90, color="var(--ac2)", n=0):
    rid = f"{i}_rp{n}"
    ft(K, f"#{rid}", t, {"scale": .2, "opacity": .9}, {"scale": 2.6, "opacity": 0, "duration": .5, "ease": "power2.out"})
    return (f'<div class="c1a" id="{rid}" style="left:{x - r}px;top:{y - r}px;width:{2 * r}px;height:{2 * r}px;border-radius:50%;'
            f'border:5px solid {color};opacity:0;z-index:8"></div>')


def rays(K, i, t, x, y, r=480):
    rid = f"{i}_ry"
    ft(K, f"#{rid}", t, {"scale": .4, "opacity": 0, "rotation": 0}, {"scale": 1.35, "opacity": .95, "rotation": 14, "duration": .22, "ease": "power2.out"})
    to(K, f"#{rid}", t + .22, {"opacity": 0, "scale": 1.6, "rotation": 22, "duration": .45, "ease": "power1.in"})
    return (f'<div class="c1a" id="{rid}" style="left:{x - r}px;top:{y - r}px;width:{2 * r}px;height:{2 * r}px;border-radius:50%;opacity:0;'
            f'background:repeating-conic-gradient(from 0deg,var(--ac2) 0deg 5deg,transparent 5deg 24deg);filter:blur(7px);'
            f'-webkit-mask-image:radial-gradient(circle,#000 18%,transparent 66%);mask-image:radial-gradient(circle,#000 18%,transparent 66%)"></div>')


# ================================================================ captions on the face: two tiers, one glowing accent word
def caption_groups(words, emph=None, breaks=(), n=4):
    groups, cur = [], []
    br = sorted(breaks)
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end = (len(cur) >= n or w["w"][-1:] in ".?!" or (w["w"][-1:] in ",;:" and len(cur) >= 2) or nxt is None
               or (nxt and nxt["s"] - w["e"] > 0.45) or (nxt and any(w["s"] < b <= nxt["s"] + 0.02 for b in br)))
        if end:
            groups.append(cur); cur = []
    return groups


def caption_box(words, g, emph=None):
    """estimated (width, height above y, height below y) of a caption group in px"""
    toks = [clean(words[i]["w"]) for i in g]; ai = pick_accent(toks, emph)
    lead = " ".join(x for k, x in enumerate(toks) if k != ai)
    wl = len(lead) * 0.52 * 58
    wa = len(toks[ai]) * 0.62 * fit(toks[ai], 1000, 140, .62) if ai is not None else 0
    hh = (66 if lead else 0) + (fit(toks[ai], 1000, 140, .62) if ai is not None else 0)
    return min(1020, max(wl, wa) + 30), hh / 2, hh / 2


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=4, cls="", place=None):
    """-> html of the caption layer (word timing in K.js). Lead words small on top, the accent word big + glowing under them.
    place(g_index, a, b, group) -> (y, layer): per-group position + layer name; then returns {layer: html}"""
    gs = caption_groups(words, emph, breaks, n)
    els = []; lay = {}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]
        ai = pick_accent(toks, emph)
        a = max(0.0, words[g[0]]["s"] - 0.04)
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg")
        lead = "".join(f'<span class="c1w" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks) if k != ai)
        inner = (f'<span class="c1l">{lead}</span>' if lead else "")
        if ai is not None:
            fs = fit(toks[ai], 1000, 140, .62)
            inner += f'<span class="c1b" style="font-size:{fs}px"><span class="c1w" id="{gid}w{ai}">{esc(toks[ai])}</span></span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c1g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c1g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            if k == ai:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "scale": .62, "filter": "blur(12px)"},
                   {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .26, "ease": "back.out(1.9)"})
            else:
                blur_in(K, f"#{gid}w{k}", tt, .15, 12)
    if place:
        return {k: f'<div class="c1cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ devices: stages
def type_stage(K, t, dur, text=None, ghost=True, spread=None, underline=True, y=960, **_):
    i = K.uid("ts"); its = words_for(K, t, dur, text) or [("...", t + .05, True)]
    ai = next((k for k, x in enumerate(its) if x[2]), len(its) - 1)
    acc = its[ai][0]; big = fit(acc, 980, 200, .6)
    spread = (4 <= len(acc) <= 12) if spread is None else spread

    def line(lst, base):
        return "".join(f'<span class="c1w" id="{i}_w{base + k}">{esc(w)}</span>' for k, (w, _, _) in enumerate(lst))
    pre, post = its[:ai], its[ai + 1:]
    if spread:
        letters = "".join(f'<span class="c1w" style="margin:0" id="{i}_L{k}">{esc(ch)}</span>' for k, ch in enumerate(acc))
        accm = f'<div class="c1acc" style="font-size:{big}px;line-height:1.04;white-space:nowrap">{letters}</div>'
    else:
        accm = f'<div class="c1acc" style="font-size:{big}px;line-height:1.04;white-space:nowrap"><span class="c1w" id="{i}_w{ai}">{esc(acc)}</span></div>'
    uw = min(940, int(big * .56 * len(acc)))
    ul = (f'<svg class="c1a" id="{i}_u" width="{uw}" height="40" style="left:{(1080 - 100 - uw) // 2}px;margin-top:-10px;position:relative;display:block;'
          f'margin-left:auto;margin-right:auto;overflow:visible"><path d="M6 26 Q {uw / 2:.0f} 4 {uw - 6} 20" fill="none" stroke="var(--ac)" stroke-width="11" '
          f'stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" style="filter:drop-shadow(0 0 10px var(--acg))"/></svg>'
          if underline else "")
    gh = (f'<div class="c1a" id="{i}_g" style="left:-600px;right:-600px;top:{y - 260}px;text-align:center;font-family:var(--lf);font-weight:300;'
          f'font-size:{min(460, fit(acc, 2200, 460, .55))}px;line-height:1;color:var(--tx);opacity:0;filter:blur(5px);white-space:nowrap">{esc(acc)}</div>'
          if ghost else "")
    inner = (gh + f'<div class="c1a" style="left:50px;right:50px;top:{y}px;transform:translateY(-50%);text-align:center">'
             + (f'<div style="font-size:68px;line-height:1.15">{line(pre, 0)}</div>' if pre else "") + accm + ul
             + (f'<div style="font-size:60px;line-height:1.15;margin-top:6px" class="c1mu">{line(post, ai + 1)}</div>' if post else "") + '</div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": 1.06, "duration": dur, "ease": "none"})
    for k, (w, tt, a) in enumerate(its):
        if k == ai:
            continue
        blur_in(K, f"#{i}_w{k}", tt)
    ta = its[ai][1]
    if spread:
        mid = (len(acc) - 1) / 2; rnd = random.Random(len(acc) * 7 + int(t * 10))
        for k in range(len(acc)):
            ft(K, f"#{i}_L{k}", ta + k * .018, {"x": (k - mid) * 70, "y": rnd.uniform(-50, 50), "opacity": 0, "filter": "blur(10px)"},
               {"x": 0, "y": 0, "opacity": 1, "filter": "blur(0px)", "duration": .5, "ease": "expo.out"})
    else:
        ft(K, f"#{i}_w{ai}", ta, {"opacity": 0, "scale": .6, "filter": "blur(12px)"},
           {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.8)"})
    if ghost:
        ft(K, f"#{i}_g", t, {"opacity": 0, "x": 120}, {"opacity": .1, "x": -120, "duration": dur, "ease": "none"})
    if underline:
        ft(K, f"#{i}_u path", ta + .25, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .3, "ease": "power2.out"})
    K.sfx(t, "whoosh", .18); K.sfx(ta, "pop", .2)
    return i


def word_box(K, t, dur, word=None, sub=None, over=False, y=None, **_):
    i = K.uid("wb")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[0][0] if its else "")
    y = y or (1180 if over else 1000); fs = fit(word, 820, 130, .62)
    inner = ((f'<div class="c1a" id="{i}_s" style="left:0;right:0;top:{y - 150}px;text-align:center;font-size:52px;'
              f'{"color:#fff;text-shadow:0 3px 14px rgba(0,0,0,.6)" if over else ""}">{esc(sub)}</div>' if sub else "")
             + f'<div class="c1a" style="left:0;right:0;top:{y}px;text-align:center;transform:translateY(-50%)">'
             f'<div id="{i}_b" style="display:inline-block;padding:20px 54px 26px;border-radius:30px;border:3px solid var(--ac2);'
             f'background:{"linear-gradient(180deg," + _rgba(K.th["ac"], .38) + "," + _rgba(K.th["ac"], .14) + ")" if K.th["dark"] or over else K.th["ac"]};box-shadow:0 0 50px var(--acg),inset 0 0 30px {_rgba(K.th["ac2"], .25)}">'
             f'<span id="{i}_w" class="c1acc" style="display:inline-block;font-size:{fs}px;line-height:1.05;color:#fff;text-shadow:0 0 26px var(--acg)">{esc(word)}</span></div></div>')
    if not over:
        inner = head(K, i, t, dur, _.get("head", False)) + inner
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
    ft(K, f"#{i}_b", t, {"scaleX": .15, "scaleY": .6, "opacity": 0}, {"scaleX": 1, "scaleY": 1, "opacity": 1, "duration": .3, "ease": "expo.out"})
    ft(K, f"#{i}_w", t + .08, {"scale": .7, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .28, "ease": "back.out(2)"})
    ft(K, f"#{i}_b", t + .4, {"boxShadow": f"0 0 24px {_rgba(K.th['ac'], .35)}"}, {"boxShadow": f"0 0 60px {_rgba(K.th['ac'], .75)}", "duration": .5, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
    if sub:
        blur_in(K, f"#{i}_s", t)
    if over:
        K.hide_caps(t, t + dur)
    K.sfx(t, "pop", .22)
    return i


def pill_chain(K, t, dur, items=(), at=None, **p):
    i = K.uid("pc"); items = list(items) or ["Step one", "Step two", "Step three"]
    ts = items_times(K, t, dur, len(items), at)
    y0 = 1020; gap = 190; inner = head(K, i, t, dur, p.get("head", False))
    for k, txt in enumerate(items):
        last = k == len(items) - 1
        arrow = ("" if k == 0 else
                 f'<svg class="c1a" style="left:50%;top:-176px;margin-left:-60px;overflow:visible" width="120" height="170">'
                 f'<path id="{i}_a{k}" d="M60 160 C 10 120, 110 60, 60 12" fill="none" stroke="var(--ac)" stroke-width="7" stroke-linecap="round" '
                 f'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/><path d="M44 30 L60 10 L76 30" fill="none" stroke="var(--ac)" '
                 f'stroke-width="7" stroke-linecap="round" stroke-linejoin="round" id="{i}_ah{k}" opacity="0"/></svg>')
        bg = "var(--ac)" if last else "var(--pill)"
        inner += (f'<div class="c1a" id="{i}_p{k}" style="left:0;right:0;top:{y0}px;text-align:center;opacity:0">{arrow}'
                  f'<span style="display:inline-block;position:relative;padding:30px 64px;border-radius:999px;background:{bg};color:{"var(--on)" if last else "#fff"};'
                  f'font-family:C1Inter;font-weight:800;font-size:{min(56, int(1500 / max(len(txt), 1)))}px;border:2px solid var(--rm);'
                  f'box-shadow:0 18px 40px rgba(0,0,0,.3){",0 0 50px var(--acg)" if last else ""}">{esc(txt)}</span></div>')
    emit(K, i, t, dur, inner)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "y": 140, "filter": "blur(12px)", "rotation": -8 if k == len(ts) - 1 else 0},
           {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .32, "ease": "power3.out"})
        if k == len(ts) - 1 and k:
            ft(K, f"#{i}_p{k}", tk + .32, {"rotation": -8}, {"rotation": 0, "duration": .22, "ease": "back.out(3)"})
        if k:
            ft(K, f"#{i}_a{k}", tk + .1, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .25})
            st(K, f"#{i}_ah{k}", tk + .32, {"opacity": 1})
        for j in range(k):
            d = k - j
            to(K, f"#{i}_p{j}", tk, {"y": -gap * d, "scale": max(.6, 1 - .14 * d), "opacity": max(0, 1 - .38 * d), "duration": .32, "ease": "power3.out"})
        K.sfx(tk, "pop", .2)
    return i


def ui_pop(K, t, dur, kind="button", text="", label=None, over=False, y=None, click=None, results=None, **p):
    i = K.uid("ui"); dark = K.th["dark"]
    y = y or (1300 if over else 1040)
    clk = K.when(click, None) or (t + max(.6, min(dur * .6, dur - .45)))
    inner = "" if over else head(K, i, t, dur, p.get("head", True))
    if kind == "button":
        txt = text or "Sign up"; wpx = max(460, int(len(txt) * 34 + 200)); cx, cy = 540, y
        lab2 = (f'<span id="{i}_l2" style="position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:center;justify-content:center;opacity:0">'
                f'{esc(label)}</span>' if label else "")
        letters = "".join(f'<span class="c1w" style="margin:0" id="{i}_k{k}">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(txt.upper()))
        inner += rays(K, i, clk, cx, cy)
        inner += (f'<div class="c1a" id="{i}_p" style="left:{cx - wpx // 2}px;top:{cy - 70}px;width:{wpx}px;height:140px;border-radius:999px;'
                  f'background:linear-gradient(180deg,{_rgba(K.th["ac"], .95)},{K.th["ac"]});border:2px solid var(--ac2);'
                  f'box-shadow:0 20px 50px {_rgba(K.th["ac"], .45)},inset 0 2px 0 rgba(255,255,255,.35);display:flex;align-items:center;justify-content:center;'
                  f'font-family:C1Inter;font-weight:800;font-size:46px;letter-spacing:.06em;color:var(--on)">'
                  f'<span id="{i}_l1" style="display:flex">{letters}<span style="margin-left:18px">&#8594;</span></span>{lab2}</div>')
        inner += ripple(K, i, clk, cx + 40, cy + 10)
        inner += cursor_click(K, i, clk, cx + 40, cy + 10)
        emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
        ft(K, f"#{i}_p", t + .05, {"scaleX": .25, "scaleY": .7, "opacity": 0}, {"scaleX": 1, "scaleY": 1, "opacity": 1, "duration": .3, "ease": "back.out(1.6)"})
        for k in range(len(txt)):
            ft(K, f"#{i}_k{k}", t + .12 + k * .015, {"x": (k - len(txt) / 2) * 16, "opacity": 0, "filter": "blur(6px)"},
               {"x": 0, "opacity": 1, "filter": "blur(0px)", "duration": .35, "ease": "expo.out"})
        ft(K, f"#{i}_p", clk, {"scale": .92}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
        if label:
            ft(K, f"#{i}_l1", clk + .08, {"rotationX": 0, "opacity": 1}, {"rotationX": 90, "opacity": 0, "duration": .14})
            ft(K, f"#{i}_l2", clk + .2, {"rotationX": -90, "opacity": 0}, {"rotationX": 0, "opacity": 1, "duration": .18})
    elif kind in ("input", "chat"):
        txt = text or "how to start"; wpx = 860 if kind == "input" else 900
        bg = "rgba(255,255,255,.08)" if dark else "#FFFFFF"
        rate = min(.055, max(.025, (clk - t - .5) / max(len(txt), 1)))
        chars = "".join(f'<span id="{i}_c{k}" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(txt))
        caret = f'<span id="{i}_car" style="display:inline-block;width:4px;height:52px;background:var(--ac);margin-left:4px;vertical-align:middle"></span>'
        send = (f'<div class="c1a" id="{i}_s" style="right:16px;top:16px;width:{108 if kind == "input" else 112}px;height:{108 if kind == "input" else 112}px;'
                f'border-radius:50%;background:var(--ac);display:flex;align-items:center;justify-content:center;box-shadow:0 0 30px var(--acg)">'
                f'<svg width="50" height="50" viewBox="0 0 24 24"><path d="{"M4 12h14M12 5l7 7-7 7" if kind == "input" else "M3 11l18-8-8 18-2-8z"}" '
                f'fill="none" stroke="var(--on)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
        if kind == "input":
            mag = ('<svg width="54" height="54" viewBox="0 0 24 24" style="flex:none;margin:0 18px 0 30px"><circle cx="10.5" cy="10.5" r="6.5" fill="none" '
                   'stroke="var(--mu)" stroke-width="2.4"/><path d="M15.5 15.5l5 5" stroke="var(--mu)" stroke-width="2.4" stroke-linecap="round"/></svg>')
            box = (f'<div class="c1a" id="{i}_bar" style="left:{540 - wpx // 2}px;top:{y - 70}px;width:{wpx}px;height:140px;border-radius:999px;background:{bg};'
                   f'border:2px solid var(--rm);box-shadow:var(--cs),0 0 40px {_rgba(K.th["ac"], .25)};display:flex;align-items:center;overflow:hidden;'
                   f'{"backdrop-filter:blur(10px);" if dark else ""}font-family:C1Inter;font-weight:500;font-size:46px;color:var(--tx);white-space:nowrap">'
                   f'{mag}<div style="overflow:hidden;max-width:{wpx - 260}px">{chars}{caret}</div>{send}</div>')
            inner += box
            for k, r in enumerate(results or []):
                inner += (f'<div class="c1chip" id="{i}_r{k}" style="left:{90 + (k % 2) * 460}px;top:{y + 130 + (k // 2) * 130}px;opacity:0;'
                          f'text-transform:none;letter-spacing:0;font-size:36px;font-weight:600;padding:22px 34px">{esc(r)}</div>')
        else:
            who = label or "New message"
            box = (f'<div class="c1card" id="{i}_bar" style="left:{540 - wpx // 2}px;top:{y - 190}px;width:{wpx}px;height:330px;padding:34px 40px">'
                   f'<div style="display:flex;align-items:center;gap:22px;font-family:C1Inter;font-weight:700;font-size:36px">'
                   f'<div style="width:76px;height:76px;border-radius:50%;background:linear-gradient(135deg,var(--ac2),var(--ac));display:flex;align-items:center;'
                   f'justify-content:center;color:var(--on);font-size:36px">{esc(who[:1].upper())}</div>{esc(who)}<span class="c1mu" style="font-weight:500;font-size:26px">now</span></div>'
                   f'<div style="position:relative;margin-top:34px;height:144px;border-radius:72px;background:var(--soft);border:1.5px solid var(--rm);'
                   f'font-family:C1Inter;font-weight:500;font-size:42px;color:var(--tx);display:flex;align-items:center;padding-left:40px;white-space:nowrap;overflow:hidden">'
                   f'<div style="overflow:hidden;max-width:{wpx - 300}px">{chars}{caret}</div>{send}</div></div>')
            inner += box
            inner += (f'<div class="c1a" id="{i}_sent" style="right:110px;top:{y - 380}px;max-width:760px;padding:28px 40px;border-radius:44px 44px 10px 44px;'
                      f'background:var(--ac);color:var(--on);font-family:C1Inter;font-weight:600;font-size:40px;opacity:0;box-shadow:0 16px 40px rgba(0,0,0,.3)">'
                      f'{esc(txt)} <span style="font-size:28px;opacity:.75">&#10003;&#10003;</span></div>')
        emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
        if kind == "input":
            ft(K, f"#{i}_bar", t + .05, {"width": 140, "x": wpx // 2 - 70, "opacity": 0}, {"width": wpx, "x": 0, "opacity": 1, "duration": .32, "ease": "power3.out"})
        else:
            ft(K, f"#{i}_bar", t + .05, {"y": 120, "opacity": 0, "rotationX": 40, "filter": "blur(10px)"},
               {"y": 0, "opacity": 1, "rotationX": 0, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
        t0 = t + .4
        for k in range(len(txt)):
            st(K, f"#{i}_c{k}", t0 + k * rate, {"display": "inline"})
        n_blink = max(1, int((dur - .4) / .25))
        ft(K, f"#{i}_car", t + .3, {"opacity": 1}, {"opacity": .1, "duration": .25, "repeat": n_blink, "yoyo": True, "ease": "steps(1)"})
        K.sfx(t0, "type", .2)
        tdone = max(clk, t0 + len(txt) * rate + .1)
        ft(K, f"#{i}_s", tdone, {"scale": .8}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
        K.sfx(tdone, "pop", .22)
        if kind == "chat":
            for k in range(len(txt)):
                st(K, f"#{i}_c{k}", tdone + .1, {"display": "none"})
            ft(K, f"#{i}_sent", tdone + .1, {"y": 140, "opacity": 0, "scale": .8}, {"y": 0, "opacity": 1, "scale": 1, "duration": .3, "ease": "back.out(1.6)"})
        for k, _r in enumerate(results or []):
            ft(K, f"#{i}_r{k}", tdone + .15 + k * .1, {"y": -40, "opacity": 0, "filter": "blur(8px)"}, {"y": 0, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    else:  # toggle
        txt = text or "Auto mode"; on = K.th["ac"]
        inner += (f'<div class="c1card" id="{i}_card" style="left:110px;top:{y - 110}px;width:860px;height:220px;display:flex;align-items:center;padding:0 50px;'
                  f'justify-content:space-between;font-family:C1Inter;font-weight:700;font-size:50px">{esc(txt)}'
                  f'<div id="{i}_tr" style="position:relative;width:190px;height:104px;border-radius:999px;background:{"rgba(255,255,255,.14)" if dark else "#D9DDE5"}">'
                  f'<div id="{i}_kn" style="position:absolute;left:8px;top:8px;width:88px;height:88px;border-radius:50%;background:#fff;'
                  f'box-shadow:0 6px 14px rgba(0,0,0,.3)"></div></div></div>')
        inner += ripple(K, i, clk, 873, y) + cursor_click(K, i, clk, 873, y)
        emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
        ft(K, f"#{i}_card", t + .05, {"y": 100, "opacity": 0, "filter": "blur(10px)"}, {"y": 0, "opacity": 1, "filter": "blur(0px)", "duration": .32, "ease": "power3.out"})
        to(K, f"#{i}_kn", clk + .04, {"x": 86, "duration": .22, "ease": "back.out(1.8)"})
        to(K, f"#{i}_tr", clk + .04, {"backgroundColor": on, "boxShadow": f"0 0 40px {_rgba(on, .7)}", "duration": .2})
    if over:
        K.hide_caps(t, t + dur)
    K.sfx(t, "pop", .2)
    return i


def _fmt_js(dec, sep):
    return (f'function(v){{var s=v.toFixed({dec});var p=s.split(".");p[0]=p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,"{sep}");'
            f'return p.join(".");}}')


def _fmt_py(v, dec, sep):
    s = f"{v:,.{dec}f}"
    return s.replace(",", "\u0001").replace("\u0001", sep)


def bills(K, i, t, dur, n=16, seed=3, z=3):
    rnd = random.Random(seed); out = ""
    for k in range(n):
        x = rnd.uniform(-40, 1000); d = rnd.uniform(1.1, 1.7); t0 = t + rnd.uniform(0, max(.2, dur - d * .6)); r0 = rnd.uniform(-60, 60)
        sc = rnd.uniform(.7, 1.25); bl = 0 if sc > .9 else 3
        bid = f"{i}_m{k}"
        out += (f'<div class="c1a" id="{bid}" style="left:{x:.0f}px;top:-200px;z-index:{z};filter:blur({bl}px) drop-shadow(0 10px 12px rgba(0,0,0,.35))">'
                f'<svg width="{150 * sc:.0f}" height="{74 * sc:.0f}" viewBox="0 0 150 74"><rect x="1" y="1" width="148" height="72" rx="8" fill="#3BB273" stroke="#1E7A45" stroke-width="3"/>'
                f'<rect x="10" y="10" width="130" height="54" rx="5" fill="none" stroke="#D9F5E3" stroke-opacity=".6" stroke-width="2"/>'
                f'<circle cx="75" cy="37" r="20" fill="#2E9A60"/><text x="75" y="49" font-family="Arial" font-weight="700" font-size="34" fill="#E8FFF1" '
                f'text-anchor="middle">$</text></svg></div>')
        ft(K, f"#{bid}", t0, {"y": 0, "rotation": r0, "x": 0}, {"y": 2250, "rotation": r0 + rnd.uniform(-200, 200), "x": rnd.uniform(-120, 120),
                                                             "duration": d, "ease": "power1.in"})
    return out


def money_rain(K, t, dur, n=18, **_):
    i = K.uid("mr")
    emit(K, i, t, dur, bills(K, i, t, dur, n), z=31, stage=False)
    K.sfx(t, "money", .25)
    return i


def glass_counter(K, t, dur, to_=None, prefix="", suffix="", label="", sub=None, trend=None, rain=False, dec=None, over=False, y=None, sep=",", **p):
    i = K.uid("gc")
    a = float(p.get("from", 0)); b = float(p.get("to", to_ if to_ is not None else 100))
    dec = dec if dec is not None else max((len(str(p.get(k, 0)).split(".")[1]) if "." in str(p.get(k, 0)) else 0) for k in ("from", "to"))
    y = y or (1330 if over else (1060 if p.get("head", True) else 960))
    final = f"{prefix}{_fmt_py(b, dec, sep)}{suffix}"
    nfs = min(150, int(1250 / max(len(final), 1) / .62))
    spark = ('<svg class="c1a" style="left:60px;bottom:40px" width="680" height="110"><path id="%s_sp" d="M0 95 C 80 90, 120 70, 190 76 S 300 40, 360 52 '
             'S 470 30, 540 22 S 640 8, 680 4" fill="none" stroke="var(--ac)" stroke-width="6" stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
             'stroke-dashoffset="100" style="filter:drop-shadow(0 0 8px var(--acg))"/></svg>' % i)
    tr = (f'<span style="display:inline-block;padding:8px 20px;border-radius:999px;background:var(--acs);color:var(--ac);font-weight:800;margin-right:16px;'
          f'border:1.5px solid {_rgba(K.th["ac"], .5)}">&#9650; {esc(trend)}</span>' if trend else "")
    card = (f'<div class="c1a" style="left:120px;top:{y - 230}px;width:840px;height:460px;perspective:1400px">'
            f'<div class="c1card" id="{i}_k" style="inset:0;{"backdrop-filter:blur(14px);" if K.th["dark"] else ""}">'
            f'<div class="c1a c1mu" style="left:60px;top:46px;font-family:C1Inter;font-weight:600;font-size:32px;letter-spacing:.14em;text-transform:uppercase">{esc(label)}</div>'
            f'<div class="c1a c1num" id="{i}_n" style="left:56px;top:96px;font-size:{nfs}px;line-height:1.1;color:var(--tx);text-shadow:0 0 30px {_rgba(K.th["ac"], .35)}">'
            f'{esc(prefix)}<span id="{i}_v">{_fmt_py(a, dec, sep)}</span>{esc(suffix)}</div>'
            f'<div class="c1a" style="left:60px;top:{110 + nfs * 1.12:.0f}px;font-family:C1Inter;font-weight:600;font-size:32px;color:var(--mu)">{tr}{esc(sub or "")}</div>'
            f'{spark}</div></div>')
    inner = ("" if over else head(K, i, t, dur, p.get("head", True))) + (bills(K, i, t + .3, dur - .3, 14, z=1) if rain else "") + card
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
    ft(K, f"#{i}_k", t, {"y": 170, "rotationX": 48, "opacity": 0, "filter": "blur(14px)"},
       {"y": 0, "rotationX": 0, "opacity": 1, "filter": "blur(0px)", "duration": .42, "ease": "power3.out"})
    run = max(.5, min(1.1, dur - .75))
    J(K, f'(function(){{var f={_fmt_js(dec, sep)};var o={{v:{a}}};tl.to(o,{{v:{b},duration:{run:.2f},ease:"power2.out",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=f(o.v);}}}},{t + .32:.3f});}})();')
    ft(K, f"#{i}_n", t + .32 + run, {"scale": 1.08}, {"scale": 1, "duration": .3, "ease": "back.out(2)"})
    ft(K, f"#{i}_sp", t + .4, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": run, "ease": "power1.inOut"})
    if over:
        K.hide_caps(t, t + dur)
    K.sfx(t, "whoosh", .16); K.sfx(t + .32 + run, "money" if (rain or prefix in "$€£" and prefix) else "pop", .24)
    return i


def stack_list(K, t, dur, items=(), kind="notif", at=None, over=False, y=None, **p):
    i = K.uid("sl"); items = [x if isinstance(x, dict) else {"t": x} for x in (items or ["Item one", "Item two", "Item three"])]
    n = len(items); ts = items_times(K, t, dur, n, at)
    rh = {"notif": 150, "check": 128, "chat": 130}[kind]; gap = 26
    total_h = n * rh + (n - 1) * gap
    hd = p.get("head", True) and not over
    yc = y or (1330 if over else (1080 if hd else 960))
    top0 = yc - total_h // 2
    inner = head(K, i, t, dur, p.get("head", True)) if hd else ""
    rows = ""
    for k, it in enumerate(items):
        ty = top0 + k * (rh + gap); rid = f"{i}_r{k}"
        if kind == "notif":
            ic = K.emoji(it.get("icon"), 60) if it.get("icon") else (
                '<svg width="54" height="54" viewBox="0 0 24 24"><path d="M5 8h14l-1.4 11.2a2 2 0 0 1-2 1.8H8.4a2 2 0 0 1-2-1.8z M9 8V6a3 3 0 0 1 6 0v2" '
                'fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>')
            rows += (f'<div class="c1card" id="{rid}" style="left:100px;top:{ty}px;width:880px;height:{rh}px;border-radius:34px;opacity:0;display:flex;align-items:center;'
                     f'padding:0 34px;gap:28px;font-family:C1Inter{";backdrop-filter:blur(12px)" if K.th["dark"] else ""}">'
                     f'<div style="flex:none;width:92px;height:92px;border-radius:24px;background:linear-gradient(135deg,var(--ac2),var(--ac));display:flex;'
                     f'align-items:center;justify-content:center">{ic}</div><div style="flex:1;min-width:0"><div style="font-weight:700;font-size:38px;'
                     f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(it["t"])}</div><div class="c1mu" style="font-weight:500;font-size:29px;'
                     f'white-space:nowrap">{esc(it.get("sub", ""))}</div></div><div style="text-align:right"><div class="c1mu" style="font-size:24px">'
                     f'{esc(it.get("when", "now"))}</div><div style="font-weight:800;font-size:38px;color:var(--ac)">{esc(it.get("val", ""))}</div></div></div>')
        elif kind == "check":
            glass = ("background:rgba(120,150,170,.28);border:1.5px solid rgba(190,215,240,.5);backdrop-filter:blur(8px);color:#fff;"
                     if over else "background:var(--cd);border:1.5px solid var(--rm);")
            rows += (f'<div class="c1a" id="{rid}" style="left:{70 if over else 110}px;top:{ty}px;width:{760 if over else 860}px;height:{rh}px;border-radius:{14 if over else 30}px;'
                     f'{glass}box-shadow:var(--cs);display:flex;align-items:center;padding:0 34px;gap:30px;opacity:0;font-family:C1Inter;font-weight:700;font-size:44px">'
                     f'<div style="flex:none;width:74px;height:74px;border-radius:20px;border:3px solid {"#fff" if over else "var(--rm)"};position:relative">'
                     f'<div id="{rid}_t" style="position:absolute;inset:-3px;border-radius:20px;background:var(--ac);display:flex;align-items:center;justify-content:center;'
                     f'box-shadow:0 0 26px var(--acg);opacity:0"><svg width="46" height="46" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" '
                     f'stroke="var(--on)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg></div></div>{esc(it["t"])}</div>')
        else:
            right = k % 2 == 1
            rows += (f'<div class="c1a" id="{rid}" style="{"right" if right else "left"}:100px;top:{ty}px;max-width:780px;padding:30px 42px;opacity:0;'
                     f'border-radius:{"46px 46px 12px 46px" if right else "46px 46px 46px 12px"};background:{"var(--ac)" if right else "var(--soft)"};'
                     f'color:{"var(--on)" if right else "var(--tx)"};border:1.5px solid var(--rm);font-family:C1Inter;font-weight:600;font-size:40px;'
                     f'box-shadow:0 14px 34px rgba(0,0,0,.25);white-space:nowrap">{esc(it["t"])}</div>')
    inner += f'<div class="c1a" id="{i}_s" style="inset:0">{rows}</div>'
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over)
    ft(K, f"#{i}_s", t, {"y": 30}, {"y": -40, "duration": dur, "ease": "none"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "y": 70, "scale": .9, "filter": "blur(12px)", "rotationX": 35},
           {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "rotationX": 0, "duration": .3, "ease": "back.out(1.4)"})
        if kind == "check":
            ft(K, f"#{i}_r{k}_t", tk + .25, {"opacity": 0, "scale": 0}, {"opacity": 1, "scale": 1, "duration": .25, "ease": "back.out(2.6)"})
        K.sfx(tk, "pop", .14)
    if over:
        K.hide_caps(t, t + dur)
    return i


def icon_orbit(K, t, dur, center="💰", icons=None, text=None, **p):
    i = K.uid("io"); icons = list(icons or ["💬", "📱", "💳", "📈", "🛒", "⭐"])
    cx, cy, R = 540, 1060, 390
    inner = head(K, i, t, dur, p.get("head", True))
    inner += (f'<div class="c1a" id="{i}_gl" style="left:{cx - 330}px;top:{cy - 330}px;width:660px;height:660px;border-radius:50%;'
              f'background:radial-gradient(circle,{_rgba(K.th["ac"], .5)},transparent 65%);filter:blur(20px)"></div>'
              f'<svg class="c1a" style="left:{cx - R - 10}px;top:{cy - R - 10}px" width="{2 * R + 20}" height="{2 * R + 20}"><circle id="{i}_ring" cx="{R + 10}" cy="{R + 10}" r="{R}" '
              f'fill="none" stroke="var(--ac2)" stroke-opacity=".35" stroke-width="2.5" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg>')
    orb = ""
    for k, e in enumerate(icons):
        ang = -90 + 360 * k / len(icons)
        x = cx + R * math.cos(math.radians(ang)); y = cy + R * math.sin(math.radians(ang))
        orb += (f'<div class="c1a" style="left:{x - 72:.0f}px;top:{y - 72:.0f}px;width:144px;height:144px"><div id="{i}_i{k}" class="c1card" '
                f'style="inset:0;border-radius:38px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 30px {_rgba(K.th["ac"], .35)},var(--cs)">'
                f'<div class="cr">{K.emoji(e, 84)}</div></div></div>')
    inner += f'<div class="c1a" id="{i}_o" style="left:0;top:0;width:1080px;height:1920px;transform-origin:{cx}px {cy}px">{orb}</div>'
    cen = K.emoji(center, 170) if not re.match(r"^[\w$€£%+.,-]+$", center or "") else f'<span class="c1num" style="font-size:120px;color:var(--on)">{esc(center)}</span>'
    inner += (f'<div class="c1a" id="{i}_c0" style="left:{cx - 160}px;top:{cy - 160}px;width:320px;height:320px;border-radius:50%;'
              f'background:radial-gradient(circle at 34% 28%,var(--ac2),var(--ac) 52%,{_rgba(K.th["bg1"], 1)} 140%);display:flex;align-items:center;justify-content:center;'
              f'box-shadow:0 0 80px var(--acg),inset 0 -14px 30px rgba(0,0,0,.25),inset 0 10px 24px rgba(255,255,255,.35)">{cen}</div>')
    if text:
        inner += (f'<div class="c1a c1acc" id="{i}_tx" style="left:40px;right:40px;top:{cy + R + 140}px;text-align:center;font-size:{fit(text, 960, 96)}px">'
                  f'{esc(text)}</div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_c0", t, {"scale": 0, "rotation": -40}, {"scale": 1, "rotation": 0, "duration": .4, "ease": "back.out(1.7)"})
    ft(K, f"#{i}_ring", t + .05, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .5, "ease": "power2.out"})
    ft(K, f"#{i}_o", t, {"rotation": -10}, {"rotation": 40, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_o .cr", t, {"rotation": 10}, {"rotation": -40, "duration": dur, "ease": "none"})
    for k in range(len(icons)):
        ft(K, f"#{i}_i{k}", t + .15 + k * .08, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2.2)"})
    ft(K, f"#{i}_gl", t, {"scale": .8, "opacity": .6}, {"scale": 1.1, "opacity": 1, "duration": .6, "yoyo": True, "repeat": max(1, int(dur / .6)), "ease": "sine.inOut"})
    if text:
        blur_in(K, f"#{i}_tx", t + .45)
    K.sfx(t, "whoosh", .18); K.sfx(t + .2, "pop", .16)
    return i


def rank_tiles(K, t, dur, labels=None, n=None, focus=None, focus_at=None, **p):
    i = K.uid("rk"); labels = list(labels or [""] * (n or 3)); n = len(labels)
    cy = 1040 if p.get("head", True) else 960
    xs = [540] if n == 1 else [540 + (k - (n - 1) / 2) * 330 for k in range(n)]
    tw_ = 420 if n == 1 else 290
    inner = head(K, i, t, dur, p.get("head", True))
    tiles = ""
    for k, lb in enumerate(labels):
        ry = 0 if n == 1 else (k - (n - 1) / 2) * -16
        tiles += (f'<div class="c1a" style="left:{xs[k] - tw_ / 2:.0f}px;top:{cy - tw_ * .62:.0f}px;width:{tw_}px;height:{tw_ * 1.24:.0f}px;perspective:1200px">'
                  f'<div id="{i}_t{k}" style="position:absolute;inset:0;border-radius:44px;transform:rotateY({ry}deg);'
                  f'background:linear-gradient(160deg,{_rgba(K.th["ac"], .22)},{_rgba(K.th["bg1"], .92)} 70%);border:2.5px solid {_rgba(K.th["ac"], .75)};'
                  f'box-shadow:0 0 40px {_rgba(K.th["ac"], .45)},inset 0 2px 0 rgba(255,255,255,.25),0 30px 60px rgba(0,0,0,.45);display:flex;flex-direction:column;'
                  f'align-items:center;justify-content:center">'
                  f'<div style="font-family:C1Russo;font-size:{tw_ * .66:.0f}px;line-height:1;color:var(--ac);text-shadow:0 0 34px var(--acg)">{k + 1}</div>'
                  f'<div style="margin-top:10px;font-family:C1Inter;font-weight:700;font-size:{26 if n > 1 else 34}px;letter-spacing:.12em;text-transform:uppercase;'
                  f'color:#fff;text-align:center;padding:0 14px">{esc(lb)}</div></div></div>')
    inner += f'<div class="c1a" id="{i}_f" style="inset:0;transform-origin:540px {cy}px">{tiles}</div>'
    emit(K, i, t, dur, inner)
    for k in range(n):
        ft(K, f"#{i}_t{k}", t + .08 + k * .12, {"z": -500, "y": 120, "opacity": 0, "filter": "blur(16px)"},
           {"z": 0, "y": 0, "opacity": 1, "filter": "blur(0px)", "duration": .42, "ease": "power3.out"})
        K.sfx(t + .08 + k * .12, "pop", .15)
    if focus and n > 1:
        tf = K.when(focus_at, t + dur * .55); k = int(focus) - 1
        to(K, f"#{i}_f", tf, {"scale": 2.0, "x": (540 - xs[k]) * 2.0, "duration": .42, "ease": "expo.inOut"})
        for j in range(n):
            if j != k:
                to(K, f"#{i}_t{j}", tf, {"filter": "blur(10px)", "opacity": .35, "duration": .35})
        K.sfx(tf, "whoosh", .18)
    return i


def product_card(K, t, dur, title="Product", price="$29", old=None, tags=(), emoji="📦", img=None, cta="Buy now", click=None, **p):
    i = K.uid("pd"); y0 = 380
    vis = (f'<img src="{K.media(img)}" style="max-width:520px;max-height:440px;filter:drop-shadow(0 24px 30px rgba(0,0,0,.35))">' if img else K.emoji(emoji, 300))
    tg = "".join(f'<span style="display:inline-block;margin:0 10px 10px 0;padding:10px 20px;border-radius:999px;background:var(--acs);color:var(--ac);'
                 f'font-weight:700;font-size:24px;letter-spacing:.06em;text-transform:uppercase">{esc(x)}</span>' for x in tags)
    clk = K.when(click, t + max(.8, dur - .55))
    inner = (f'<div class="c1a" style="left:150px;top:{y0}px;width:780px;height:1180px;perspective:1600px"><div class="c1card" id="{i}_k" '
             f'style="inset:0;overflow:hidden;font-family:C1Inter">'
             f'<div style="height:560px;background:radial-gradient(circle at 50% 45%,{_rgba(K.th["ac"], .55)},{_rgba(K.th["ac"], .08)} 70%);display:flex;'
             f'align-items:center;justify-content:center"><div id="{i}_v">{vis}</div></div>'
             f'<div style="padding:38px 46px"><div style="font-weight:800;font-size:46px;text-transform:uppercase;letter-spacing:.02em;line-height:1.1">{esc(title)}</div>'
             f'<div style="margin-top:20px">{tg}</div><div style="margin-top:14px;display:flex;align-items:baseline;gap:24px">'
             f'<span class="c1num" style="font-size:96px;color:var(--tx)">{esc(price)}</span>'
             + (f'<span class="c1mu" style="font-size:46px;text-decoration:line-through">{esc(old)}</span>' if old else "")
             + f'</div></div>'
             f'<div id="{i}_b" style="position:absolute;left:46px;right:46px;bottom:44px;height:120px;border-radius:999px;background:var(--ac);color:var(--on);'
             f'display:flex;align-items:center;justify-content:center;font-weight:800;font-size:42px;letter-spacing:.08em;text-transform:uppercase;'
             f'box-shadow:0 0 40px var(--acg)">{esc(cta)}</div></div></div>')
    inner += ripple(K, i, clk, 560, y0 + 1076) + cursor_click(K, i, clk, 560, y0 + 1076)
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"rotationY": 70, "scale": .7, "opacity": 0, "filter": "blur(24px)"},
       {"rotationY": 0, "scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})
    ft(K, f"#{i}_v", t + .2, {"y": 30, "scale": .8}, {"y": -12, "scale": 1, "duration": .5, "ease": "back.out(1.6)"})
    ft(K, f"#{i}_b", clk, {"scale": .94}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
    K.sfx(t, "whoosh", .18)
    return i


def carousel(K, t, dur, items=(), at=None, **p):
    i = K.uid("cf"); items = list(items) or [{"title": "One", "emoji": "🎮"}, {"title": "Two", "emoji": "🎧"}, {"title": "Three", "emoji": "📷"}]
    n = len(items); ts = items_times(K, t, dur, n, at, lead=.05)
    cy = 900; cw, ch = 440, 600
    inner = (f'<div class="c1a" id="{i}_h" style="left:140px;top:{cy - 420}px;width:800px;height:840px;border-radius:50%;filter:blur(90px);opacity:.55;'
             f'background:{items[0].get("color", K.th["ac"])}"></div>')
    inner += head(K, i, t, dur, p.get("head", False), y=180)
    for k, it in enumerate(items):
        col = it.get("color", K.th["ac"])
        vis = f'<img src="{K.media(it["img"])}" style="max-width:340px;max-height:320px">' if it.get("img") else K.emoji(it.get("emoji", "⭐"), 220)
        inner += (f'<div class="c1a" style="left:{540 - cw // 2}px;top:{cy - ch // 2}px;width:{cw}px;height:{ch}px;perspective:1600px"><div id="{i}_k{k}" '
                  f'style="position:absolute;inset:0;border-radius:48px;background:linear-gradient(155deg,{_rgba(col, .95)},{_rgba(col, .55)} 60%,{_rgba(K.th["bg1"], .9)});'
                  f'border:2px solid rgba(255,255,255,.35);box-shadow:0 40px 80px rgba(0,0,0,.4),inset 0 2px 0 rgba(255,255,255,.4);display:flex;flex-direction:column;'
                  f'align-items:center;justify-content:center;gap:30px;color:#fff;font-family:C1Inter;font-weight:800;font-size:44px">{vis}'
                  f'<div style="text-align:center;padding:0 20px">{esc(it.get("sub", ""))}</div></div></div>')
    inner += (f'<div class="c1a c1acc" id="{i}_lb" style="left:40px;right:40px;top:{cy + ch // 2 + 110}px;text-align:center;font-size:84px"></div>'
              f'<div class="c1a" style="left:0;right:0;top:{cy + ch // 2 + 270}px;display:flex;justify-content:center;gap:16px">'
              + "".join(f'<i id="{i}_d{k}" style="display:block;height:18px;width:18px;border-radius:9px;background:var(--mu);opacity:.5"></i>' for k in range(n)) + '</div>')
    emit(K, i, t, dur, inner)

    def layout(c, at_, first=False):
        for k in range(n):
            d = k - c
            props = {"x": d * 400, "z": -abs(d) * 260, "rotationY": -36 * max(-1, min(1, d)), "opacity": 0 if abs(d) > 2 else (1 if d == 0 else .55),
                     "filter": f"blur({0 if d == 0 else 5}px)", "duration": .38, "ease": "power3.inOut"}
            if first:
                props["duration"] = .35; ft(K, f"#{i}_k{k}", at_, {"x": d * 400 + 500, "opacity": 0, "filter": "blur(20px)", "z": -300}, props)
            else:
                ft(K, f"#{i}_k{k}", at_, {"filter": "blur(14px)"}, props)
            to(K, f"#{i}_d{k}", at_, {"width": 64 if d == 0 else 18, "opacity": 1 if d == 0 else .5,
                                         "backgroundColor": K.th["ac"] if d == 0 else K.th["mu"], "duration": .3})
        J(K, f'tl.call(function(){{var e=document.querySelector("#{i}_lb");if(e)e.textContent={json.dumps(items[c].get("title", ""))};}},null,{at_ + .05:.3f});')
        ft(K, f"#{i}_lb", at_ + .05, {"opacity": 0, "y": 30, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .25})
        to(K, f"#{i}_h", at_, {"backgroundColor": items[c].get("color", K.th["ac"]), "duration": .35})
        K.sfx(at_, "whoosh", .16)
    for k, tk in enumerate(ts):
        layout(k, tk, first=k == 0)
    return i


def app_screen(K, t, dur, title="Dashboard", rows=(), focus=None, at=None, button=None, done="Done", **p):
    i = K.uid("ap"); rows = list(rows) or [{"t": "Row", "sub": "detail", "val": "+12"}]
    top = 300; rh = 150; y_rows = top + 300
    inner = (f'<div class="c1card" id="{i}_k" style="left:70px;top:{top}px;width:940px;height:1400px;font-family:C1Inter;overflow:hidden">'
             f'<div style="display:flex;align-items:center;justify-content:space-between;padding:44px 50px 20px">'
             f'<svg width="40" height="40" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" fill="none" stroke="var(--tx)" stroke-width="2.6" stroke-linecap="round"/></svg>'
             f'<div style="font-weight:700;font-size:44px">{esc(title)}</div><div style="width:64px;height:64px;border-radius:50%;'
             f'background:linear-gradient(135deg,var(--ac2),var(--ac))"></div></div>'
             f'<div style="margin:16px 50px 0;height:86px;border-radius:43px;background:var(--soft);border:1.5px solid var(--rm)"></div></div>')
    for k, r in enumerate(rows):
        r = r if isinstance(r, dict) else {"t": r}
        ry = y_rows + k * rh
        ic = K.emoji(r["icon"], 54) if r.get("icon") else f'<span style="font-weight:800;font-size:36px;color:var(--ac)">{esc(r["t"][:1].upper())}</span>'
        val = r.get("val", "")
        inner += (f'<div class="c1a" id="{i}_r{k}" style="left:120px;top:{ry}px;width:840px;height:{rh - 20}px;display:flex;align-items:center;gap:28px;'
                  f'font-family:C1Inter;border-radius:28px;padding:0 24px;opacity:0">'
                  f'<div style="flex:none;width:96px;height:96px;border-radius:50%;background:var(--acs);display:flex;align-items:center;justify-content:center">{ic}</div>'
                  f'<div style="flex:1;min-width:0"><div style="font-weight:700;font-size:40px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(r["t"])}</div>'
                  f'<div class="c1mu" style="font-weight:500;font-size:28px">{esc(r.get("sub", ""))}</div></div>'
                  f'<div style="font-weight:800;font-size:40px;color:{"var(--ac)" if str(val).startswith("+") else "var(--tx)"}">{esc(val)}</div></div>')
    if button:
        by = top + 1400 - 170
        inner += (f'<div class="c1a" id="{i}_b" style="left:130px;top:{by}px;width:820px;height:120px;border-radius:999px;background:var(--ac);color:var(--on);'
                  f'display:flex;align-items:center;justify-content:center;font-family:C1Inter;font-weight:800;font-size:42px;box-shadow:0 0 40px var(--acg)">'
                  f'<span id="{i}_b1">{esc(button)}</span><span id="{i}_b2" style="position:absolute;opacity:0">&#10003; {esc(done)}</span></div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"y": 200, "opacity": 0, "filter": "blur(16px)", "scale": .92}, {"y": 0, "opacity": 1, "filter": "blur(0px)", "scale": 1, "duration": .4, "ease": "power3.out"})
    for k in range(len(rows)):
        ft(K, f"#{i}_r{k}", t + .22 + k * .06, {"y": 60, "opacity": 0, "filter": "blur(10px)", "scaleY": 1.3},
           {"y": 0, "opacity": 1, "filter": "blur(0px)", "scaleY": 1, "duration": .3, "ease": "power3.out"})
    fl = [int(x) for x in (focus or [])]
    if fl:
        fts = items_times(K, t + .5, dur - .9, len(fl), at, lead=.1)
        for f, tf in zip(fl, fts):
            ry = y_rows + f * rh + (rh - 20) / 2; s = 1.35
            to(K, f"#{i}_c", tf, {"scale": s, "y": (960 - ry) * s, "duration": .45, "ease": "expo.inOut"})
            for k in range(len(rows)):
                to(K, f"#{i}_r{k}", tf, {"opacity": 1 if k == f else .28, "filter": f"blur({0 if k == f else 4}px)",
                                           "backgroundColor": _rgba(K.th["ac"], .12) if k == f else "rgba(0,0,0,0)", "duration": .3})
            K.sfx(tf, "whoosh", .12)
    if button:
        clk = t + dur - .75
        if fl:
            to(K, f"#{i}_c", clk - .45, {"scale": 1, "y": 0, "duration": .35, "ease": "expo.inOut"})
            for k in range(len(rows)):
                to(K, f"#{i}_r{k}", clk - .45, {"opacity": 1, "filter": "blur(0px)", "duration": .25})
        ft(K, f"#{i}_b", clk, {"scale": .93}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
        to(K, f"#{i}_b1", clk + .1, {"opacity": 0, "duration": .1}); to(K, f"#{i}_b2", clk + .15, {"opacity": 1, "duration": .15})
        K.sfx(clk, "pop", .24)
    K.sfx(t, "whoosh", .16)
    return i


def spotlight(K, t, dur, center=None, items=(), at=None, **p):
    i = K.uid("sp"); items = list(items) or ["One", "Two", "Three"]; n = len(items)
    ts = items_times(K, t + .3, dur - .3, n, at, lead=.1)
    rnd = random.Random(n * 13 + int(t))
    pts = []
    for k in range(n):
        ang = -90 + 360 * k / n + rnd.uniform(-12, 12)
        pts.append((540 + 290 * math.cos(math.radians(ang)) + rnd.uniform(-20, 20), 1000 + 380 * math.sin(math.radians(ang)) + rnd.uniform(-20, 20)))
    inner = head(K, i, t, dur, p.get("head", False), y=230)
    if center:
        inner += f'<div class="c1a c1acc" id="{i}_c0" style="left:60px;right:60px;top:950px;text-align:center;font-size:{fit(center, 600, 96)}px;color:var(--tx)">{esc(center)}</div>'
    cl = ""
    for k, (x, y) in enumerate(pts):
        cl += (f'<div class="c1chip" id="{i}_k{k}" style="left:{x:.0f}px;top:{y:.0f}px;font-size:38px;padding:22px 40px;opacity:0">'
               f'<i style="display:inline-block;width:16px;height:16px;border-radius:50%;background:var(--ac);margin-right:14px;box-shadow:0 0 12px var(--ac);'
               f'vertical-align:middle"></i>{esc(items[k])}</div>')
    inner += f'<div class="c1a" id="{i}_cl" style="inset:0">{cl}</div>'
    emit(K, i, t, dur, inner)
    if center:
        blur_in(K, f"#{i}_c0", t + .05, .25, 0, .7)
    ft(K, f"#{i}_cl", t, {"y": -10}, {"y": 10, "duration": .9, "yoyo": True, "repeat": max(1, int(dur / .9)), "ease": "sine.inOut"})
    for k in range(n):
        ft(K, f"#{i}_k{k}", t + .1 + k * .07, {"opacity": 0, "scale": .5, "filter": "blur(10px)", "xPercent": -50, "yPercent": -50},
           {"opacity": 1, "scale": 1, "filter": "blur(0px)", "xPercent": -50, "yPercent": -50, "duration": .3, "ease": "back.out(2)"})
    for k, tk in enumerate(ts):
        for j in range(n):
            on = j == k
            to(K, f"#{i}_k{j}", tk, {"scale": 1.55 if on else .9, "opacity": 1 if on else .3, "filter": f"blur({0 if on else 4}px)", "zIndex": 5 if on else 1,
                                       "borderColor": K.th["ac"] if on else _rgba(K.th["ac2"], .32),
                                       "boxShadow": f"0 0 40px {_rgba(K.th['ac'], .6)}" if on else "0 12px 30px rgba(0,0,0,.25)", "duration": .25, "ease": "power2.out"})
        K.sfx(tk, "pop", .14)
    return i


def _country_svg(name, bw, bh, n, seed=5):
    from studio import geomap
    from PIL import Image, ImageDraw
    rings = list(geomap._rings(geomap.country_geom(name)))
    big = max(geomap._area(r) for r in rings)
    rings = [r for r in rings if geomap._area(r) > big * .06]
    lat0 = sum(y for r in rings for _, y in r) / sum(len(r) for r in rings)
    k = math.cos(math.radians(lat0))
    pts = [[(x * k, -y) for x, y in r] for r in rings]
    xs = [p[0] for r in pts for p in r]; ys = [p[1] for r in pts for p in r]
    s = min(bw / (max(xs) - min(xs)), bh / (max(ys) - min(ys)))
    ox = (bw - (max(xs) - min(xs)) * s) / 2 - min(xs) * s; oy = (bh - (max(ys) - min(ys)) * s) / 2 - min(ys) * s
    pr = [[(x * s + ox, y * s + oy) for x, y in r] for r in pts]
    d = " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in r) + " Z" for r in pr)
    m = Image.new("L", (int(bw), int(bh)), 0); dr = ImageDraw.Draw(m)
    for r in pr:
        dr.polygon(r, fill=255)
    m = m.point(lambda v: v)
    from PIL import ImageFilter
    m = m.filter(ImageFilter.MinFilter(15))
    rnd = random.Random(seed); dots = []; tries = 0
    while len(dots) < n and tries < 40000:
        tries += 1
        x, y = rnd.uniform(0, bw - 1), rnd.uniform(0, bh - 1)
        if m.getpixel((int(x), int(y))) > 128 and all((x - a) ** 2 + (y - b) ** 2 > 34 ** 2 for a, b in dots):
            dots.append((x, y))
    return d, dots


def map_pins(K, t, dur, country="United States", n=34, prefix="+", suffix="", label="", **p):
    i = K.uid("mp"); bw, bh = 940, 720; x0, y0 = 70, 1060
    a = float(p.get("from", 0)); b = float(p.get("to", 0))
    d, dots = _country_svg(country, bw, bh, n)
    fill = _rgba(K.th["ac"], .16) if K.th["dark"] else "#EEF2EF"
    ds = "".join(f'<circle id="{i}_p{k}" cx="{x:.0f}" cy="{y:.0f}" r="{9 + (k % 3) * 2}" fill="var(--ac2)" opacity="0"/>' for k, (x, y) in enumerate(dots))
    inner = head(K, i, t, dur, p.get("head", True), y=200)
    inner += (f'<div class="c1a" style="left:{x0}px;top:{y0}px;width:{bw}px;height:{bh}px;perspective:1500px"><div id="{i}_m" style="position:absolute;inset:0;'
              f'transform:rotateX(26deg)"><svg width="{bw}" height="{bh}" style="overflow:visible"><path id="{i}_sh" d="{d}" fill="{fill}" stroke="var(--ac)" '
              f'stroke-width="3.5" stroke-linejoin="round" style="filter:drop-shadow(0 0 18px {_rgba(K.th["ac"], .55)})"/>'
              f'<g style="filter:drop-shadow(0 0 8px var(--ac))">{ds}</g></svg></div></div>')
    if b:
        dec = 0
        inner += (f'<svg class="c1a" style="left:0;top:0" width="1080" height="1920"><path id="{i}_ld" d="M600 860 L 640 {y0 + bh * .45:.0f}" stroke="var(--ac2)" '
                  f'stroke-width="3" fill="none" stroke-dasharray="8 8"/></svg>'
                  f'<div class="c1card" id="{i}_bd" style="left:250px;top:680px;width:600px;height:190px;transform:rotate(-4deg);padding:26px 44px;'
                  f'{"backdrop-filter:blur(12px);" if K.th["dark"] else ""}font-family:C1Inter">'
                  f'<div class="c1num" style="font-size:84px;color:var(--ac);line-height:1">{esc(prefix)}<span id="{i}_v">{_fmt_py(a, dec, " ")}</span>{esc(suffix)}</div>'
                  f'<div style="font-weight:700;font-size:28px;letter-spacing:.14em;text-transform:uppercase;margin-top:10px">{esc(label)}</div></div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_m", t, {"opacity": 0, "scale": .85, "y": 80, "filter": "blur(12px)"}, {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .4, "ease": "power3.out"})
    order = list(range(len(dots))); random.Random(7).shuffle(order)
    span = max(.4, dur * .55)
    for j, k in enumerate(order):
        ft(K, f"#{i}_p{k}", t + .35 + span * j / max(len(order), 1), {"opacity": 0, "attr": {"r": 2}}, {"opacity": 1, "attr": {"r": 9 + (k % 3) * 2}, "duration": .2, "ease": "back.out(3)"})
    if b:
        ft(K, f"#{i}_bd", t + .25, {"opacity": 0, "y": -60, "scale": .8}, {"opacity": 1, "y": 0, "scale": 1, "duration": .35, "ease": "back.out(1.6)"})
        ft(K, f"#{i}_ld", t + .3, {"opacity": 0}, {"opacity": 1, "duration": .3})
        J(K, f'(function(){{var f={_fmt_js(0, " ")};var o={{v:{a}}};tl.to(o,{{v:{b},duration:{max(.6, dur * .6):.2f},ease:"expo.out",onUpdate:function(){{'
             f'var e=document.querySelector("#{i}_v");if(e)e.textContent=f(o.v);}}}},{t + .4:.3f});}})();')
    K.sfx(t, "whoosh", .16); K.sfx(t + .4, "riser", .12)
    return i


def flow_nodes(K, t, dur, steps=(), at=None, **p):
    i = K.uid("fn"); steps = [s if isinstance(s, dict) else {"t": s} for s in (steps or ["One", "Two", "Three"])]
    n = len(steps); ts = items_times(K, t + .2, dur - .2, n, at, lead=.1)
    gap = 215 if n <= 4 else 180; ch = 160; top = 960 - (n * gap - (gap - ch)) // 2 + (60 if p.get("head", True) else 0)
    inner = head(K, i, t, dur, p.get("head", True), y=210)
    for k in range(n - 1):
        inner += (f'<div class="c1a" id="{i}_l{k}" style="left:205px;top:{top + k * gap + ch // 2}px;width:6px;height:{gap}px;background:var(--ac);'
                  f'box-shadow:0 0 14px var(--ac);transform-origin:50% 0;transform:scaleY(0)"></div>')
    for k, s in enumerate(steps):
        y = top + k * gap
        inner += (f'<div class="c1a" id="{i}_g{k}" style="left:120px;top:{y}px;width:840px;height:{ch}px;border-radius:34px;background:{"rgba(255,255,255,.09)" if K.th["dark"] else "#E6E9EF"};'
                  f'filter:blur(6px);display:flex;align-items:center;gap:30px;padding:0 34px;opacity:0"><i style="width:100px;height:100px;border-radius:50%;'
                  f'background:{"rgba(255,255,255,.12)" if K.th["dark"] else "#D5DAE2"}"></i><div><i style="display:block;width:380px;height:28px;border-radius:14px;'
                  f'background:{"rgba(255,255,255,.14)" if K.th["dark"] else "#D5DAE2"}"></i><i style="display:block;margin-top:18px;width:240px;height:20px;border-radius:10px;'
                  f'background:{"rgba(255,255,255,.1)" if K.th["dark"] else "#DDE1E8"}"></i></div></div>'
                  f'<div class="c1card" id="{i}_c{k}" style="left:120px;top:{y}px;width:840px;height:{ch}px;border-radius:34px;border:2.5px solid var(--ac);opacity:0;'
                  f'display:flex;align-items:center;gap:30px;padding:0 34px;font-family:C1Inter;box-shadow:0 0 30px {_rgba(K.th["ac"], .3)},var(--cs)">'
                  f'<div style="flex:none;width:100px;height:100px;border-radius:50%;background:linear-gradient(135deg,var(--ac2),var(--ac));display:flex;align-items:center;'
                  f'justify-content:center">{K.emoji(s["icon"], 58) if s.get("icon") else f"<b style=font-size:44px;color:var(--on)>{k + 1}</b>"}</div>'
                  f'<div><div style="font-weight:800;font-size:44px">{esc(s["t"])}</div><div class="c1mu" style="font-weight:500;font-size:29px;margin-top:4px">'
                  f'{esc(s.get("sub", ""))}</div></div></div>')
    emit(K, i, t, dur, inner)
    for k in range(n):
        ft(K, f"#{i}_g{k}", t + .05 + k * .05, {"opacity": 0, "y": 30}, {"opacity": 1, "y": 0, "duration": .25})
    for k, tk in enumerate(ts):
        to(K, f"#{i}_g{k}", tk, {"opacity": 0, "filter": "blur(16px)", "duration": .2})
        ft(K, f"#{i}_c{k}", tk, {"opacity": 0, "scale": .94, "filter": "blur(16px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .28, "ease": "power3.out"})
        if k < n - 1:
            ft(K, f"#{i}_l{k}", tk + .15, {"scaleY": 0}, {"scaleY": 1, "duration": .3, "ease": "power2.out"})
        K.sfx(tk, "pop", .16)
    return i


def compare_bars(K, t, dur, a=None, b=None, pct_from=None, pct_to=None, pct_label="", **p):
    i = K.uid("cb"); a = a or {"label": "Before", "value": 1, "text": "1x"}; b = b or {"label": "After", "value": 3, "text": "3x"}
    mx = max(float(a["value"]), float(b["value"])) or 1; base = 1250; hmax = 560
    inner = head(K, i, t, dur, p.get("head", True), y=200)
    for k, (it, x, col) in enumerate(((a, 230, K.th["mu"]), (b, 610, K.th["ac"]))):
        hh = max(40, hmax * float(it["value"]) / mx)
        inner += (f'<div class="c1a c1num" id="{i}_t{k}" style="left:{x - 60}px;width:360px;top:{base - hh - 110:.0f}px;text-align:center;font-size:66px;'
                  f'color:{"var(--ac)" if k else "var(--tx)"}">{esc(it.get("text", ""))}</div>'
                  f'<div class="c1a" id="{i}_b{k}" style="left:{x}px;top:{base - hh:.0f}px;width:240px;height:{hh:.0f}px;border-radius:24px 24px 8px 8px;'
                  f'transform-origin:50% 100%;background:linear-gradient(90deg,{col},{_rgba(col, .65)} 55%,{col});'
                  f'box-shadow:{"0 0 50px " + _rgba(col, .6) if k else "none"},inset 0 3px 0 rgba(255,255,255,.35)"></div>'
                  f'<div class="c1a" id="{i}_n{k}" style="left:{x - 60}px;width:360px;top:{base + 26}px;text-align:center;font-family:C1Inter;font-weight:700;font-size:30px;'
                  f'letter-spacing:.12em;text-transform:uppercase;color:var(--mu)">{esc(it.get("label", ""))}</div>')
    ha = max(40, hmax * float(a["value"]) / mx); hb = max(40, hmax * float(b["value"]) / mx)
    inner += (f'<svg class="c1a" style="left:0;top:0;overflow:visible" width="1080" height="1920"><path id="{i}_ar" d="M350 {base - ha - 140:.0f} C 420 {base - hb - 330:.0f}, '
              f'600 {base - hb - 330:.0f}, 700 {base - hb - 150:.0f}" fill="none" stroke="var(--ac)" stroke-width="8" stroke-linecap="round" pathLength="100" '
              f'stroke-dasharray="100" stroke-dashoffset="100"/><path id="{i}_ah" d="M676 {base - hb - 176:.0f} L 702 {base - hb - 146:.0f} L 726 {base - hb - 182:.0f}" '
              f'fill="none" stroke="var(--ac)" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" opacity="0"/></svg>')
    if pct_to is not None:
        inner += (f'<div class="c1a c1acc" style="left:0;right:0;top:{base + 110}px;text-align:center;font-size:150px;line-height:1">+<span id="{i}_v">'
                  f'{int(pct_from or 0)}</span>%</div><div class="c1a" id="{i}_pl" style="left:0;right:0;top:{base + 280}px;text-align:center;font-family:C1Inter;'
                  f'font-weight:700;font-size:34px;letter-spacing:.14em;text-transform:uppercase;color:var(--mu)">{esc(pct_label)}</div>')
    emit(K, i, t, dur, inner)
    for k in range(2):
        ft(K, f"#{i}_b{k}", t + .1 + k * .25, {"scaleY": 0}, {"scaleY": 1, "duration": .5, "ease": "back.out(1.3)"})
        blur_in(K, f"#{i}_t{k}", t + .45 + k * .25); blur_in(K, f"#{i}_n{k}", t + .1 + k * .1)
    ft(K, f"#{i}_ar", t + .7, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .35, "ease": "power2.out"})
    st(K, f"#{i}_ah", t + 1.0, {"opacity": 1})
    if pct_to is not None:
        J(K, f'(function(){{var o={{v:{float(pct_from or 0)}}};tl.to(o,{{v:{float(pct_to)},duration:{max(.5, dur - 1.1):.2f},ease:"power2.out",onUpdate:function(){{'
             f'var e=document.querySelector("#{i}_v");if(e)e.textContent=Math.round(o.v);}}}},{t + .8:.3f});}})();')
        blur_in(K, f"#{i}_pl", t + .9)
    K.sfx(t + .1, "pop", .16); K.sfx(t + .35, "pop", .18)
    return i


def state_card(K, t, dur, kind="success", title="Payment received", sub="", button=None, processing="Processing...", **p):
    i = K.uid("sc"); ok = kind == "success"; col = "#22B35E" if ok else "#E5323B"
    t1 = t + min(.55, dur * .35)
    tint = (f'<div class="c1a" id="{i}_tn" style="inset:0;background:{"radial-gradient(circle at 50% 40%,rgba(229,50,59,.45),rgba(60,0,0,.75))" if K.th["dark"] else "rgba(247,201,207,.75)"};opacity:0"></div>'
            if not ok else "")
    icon = (f'<svg width="190" height="190" viewBox="0 0 100 100"><circle cx="50" cy="50" r="46" fill="{col}"/><path id="{i}_tk" d="{"M28 52 L44 67 L73 36" if ok else "M33 33 L67 67 M67 33 L33 67"}" '
            f'fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg>')
    inner = tint + head(K, i, t, dur, p.get("head", False), y=200)
    inner += (f'<div class="c1card" id="{i}_k" style="left:150px;top:620px;width:780px;height:{720 if button else 600}px;font-family:C1Inter;text-align:center">'
              f'<div id="{i}_spn" class="c1a" style="left:0;right:0;top:160px"><svg width="150" height="150" viewBox="0 0 50 50" id="{i}_sv"><circle cx="25" cy="25" r="20" '
              f'fill="none" stroke="var(--ac)" stroke-width="5" stroke-linecap="round" stroke-dasharray="80 200"/></svg>'
              f'<div class="c1mu" style="font-weight:600;font-size:40px;margin-top:30px">{esc(processing)}</div></div>'
              f'<div id="{i}_res" class="c1a" style="left:0;right:0;top:70px;opacity:0"><div id="{i}_ic" style="display:inline-block;filter:drop-shadow(0 0 30px {_rgba(col, .6)})">{icon}</div>'
              f'<div style="font-weight:800;font-size:62px;margin-top:26px">{esc(title)}</div><div class="c1mu" style="font-weight:500;font-size:36px;margin-top:12px">{esc(sub)}</div>'
              + (f'<div style="margin:40px auto 0;width:560px;height:110px;border-radius:999px;background:{col};color:#fff;display:flex;align-items:center;'
                 f'justify-content:center;font-weight:800;font-size:40px">{esc(button)}</div>' if button else "") + '</div></div>')
    if not ok:
        inner += (f'<div class="c1a" id="{i}_toast" style="left:140px;right:140px;top:300px;height:120px;border-radius:999px;background:{col};color:#fff;'
                  f'display:flex;align-items:center;justify-content:center;font-family:C1Inter;font-weight:800;font-size:42px;box-shadow:0 20px 50px rgba(0,0,0,.35);'
                  f'opacity:0">&#10005;&nbsp; {esc(title)}</div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"scale": .85, "opacity": 0, "filter": "blur(12px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_sv", t, {"rotation": 0}, {"rotation": 720, "duration": t1 - t, "ease": "none"})
    to(K, f"#{i}_spn", t1, {"opacity": 0, "duration": .12})
    ft(K, f"#{i}_res", t1, {"opacity": 0}, {"opacity": 1, "duration": .12})
    ft(K, f"#{i}_ic", t1, {"scale": 0}, {"scale": 1, "duration": .35, "ease": "back.out(2.4)"})
    ft(K, f"#{i}_tk", t1 + .15, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .3})
    if not ok:
        ft(K, f"#{i}_tn", t1, {"opacity": 0}, {"opacity": 1, "duration": .15})
        ft(K, f"#{i}_toast", t1 + .05, {"y": -200, "opacity": 0}, {"y": 0, "opacity": 1, "duration": .3, "ease": "back.out(1.6)"})
        ft(K, f"#{i}_k", t1, {"x": -18}, {"x": 0, "duration": .3, "ease": "elastic.out(1,.3)"})
    K.sfx(t1, "pop" if ok else "impact", .24)
    return i


def face_card(K, t, dur, bar=True, text=None, punch=True, **p):
    """the speaker inside a rounded glowing 9:16 card on the stage (player bar scrubbing), then punches back to full screen"""
    i = K.uid("fc")
    if not K.face:
        print("[clipper1] face_card needs the face video (facecam / podcast clip)"); return None
    cw, chh = 700, 1244; x0, y0 = 190, 470
    tot = p.get("length", 60.0); a = t
    tt = lambda s: f"{int(s // 60):02d}:{int(s % 60):02d}"
    inner = head(K, i, t, dur, text if text is not None else p.get("head", True), y=180, big=96)
    inner += (f'<div class="c1a" id="{i}_k" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;border-radius:52px;overflow:hidden;'
              f'border:4px solid var(--ac);box-shadow:0 0 70px var(--acg),0 40px 80px rgba(0,0,0,.5);transform-origin:50% 50%">'
              f'<video id="{i}_v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
              f'src="{K.face}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>'
              + (f'<div style="position:absolute;left:30px;right:30px;bottom:34px;font-family:C1Inter;font-weight:700;font-size:28px;color:#fff;'
                 f'text-shadow:0 2px 8px rgba(0,0,0,.6)"><span id="{i}_tc">{tt(a)}</span> / {tt(tot)}<div style="margin-top:14px;height:8px;border-radius:4px;'
                 f'background:rgba(255,255,255,.3)"><div id="{i}_pb" style="height:8px;border-radius:4px;background:var(--ac);width:20%;box-shadow:0 0 12px var(--ac)"></div>'
                 f'</div></div>' if bar else "") + '</div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"scale": .8, "opacity": 0, "filter": "blur(14px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    if bar:
        ft(K, f"#{i}_pb", t, {"width": "18%"}, {"width": "86%", "duration": dur, "ease": "power1.inOut"})
    if punch and dur > .8:
        tp = t + dur - .32
        sx = 1080 / cw
        to(K, f"#{i}_k", tp, {"scale": sx, "y": (960 - (y0 + chh / 2)) , "borderRadius": 0, "borderWidth": 0, "duration": .3, "ease": "expo.in"})
        K.sfx(tp, "whoosh", .18)
    K.sfx(t, "pop", .16)
    return i


def hero_object(K, t, dur, img=None, emoji="🚀", label=None, **p):
    i = K.uid("ho"); cy = 1020
    vis = (f'<img src="{K.media(img)}" style="max-width:640px;max-height:640px;filter:drop-shadow(0 30px 40px rgba(0,0,0,.45))">' if img
           else K.emoji(emoji, 480, "filter:drop-shadow(0 30px 40px rgba(0,0,0,.45))"))
    inner = head(K, i, t, dur, p.get("head", True), y=220)
    inner += (f'<div class="c1a" style="left:140px;top:{cy - 400}px;width:800px;height:800px;border-radius:50%;background:radial-gradient(circle,{_rgba(K.th["ac"], .55)},transparent 62%);'
              f'filter:blur(10px)"></div>')
    for k in range(3):
        inner += (f'<div class="c1a" id="{i}_rg{k}" style="left:{540 - 260}px;top:{cy - 260}px;width:520px;height:520px;border-radius:50%;border:3px solid var(--ac2);opacity:0"></div>')
    rnd = random.Random(4)
    for k in range(5):
        x, y = rnd.uniform(200, 880), rnd.uniform(cy - 420, cy + 380); s = rnd.uniform(40, 80)
        inner += (f'<svg class="c1a" id="{i}_sk{k}" style="left:{x:.0f}px;top:{y:.0f}px;opacity:0" width="{s:.0f}" height="{s:.0f}" viewBox="-10 -10 20 20">'
                  f'<path d="M0 -10 Q 1 -1 10 0 Q 1 1 0 10 Q -1 1 -10 0 Q -1 -1 0 -10Z" fill="#fff" style="filter:drop-shadow(0 0 6px var(--ac2))"/></svg>')
    inner += f'<div class="c1a" style="left:0;right:0;top:{cy - 330}px;height:660px;perspective:1600px;display:flex;align-items:center;justify-content:center"><div id="{i}_o">{vis}</div></div>'
    if label:
        inner += f'<div class="c1a c1acc" id="{i}_lb" style="left:40px;right:40px;top:{cy + 400}px;text-align:center;font-size:{fit(label, 960, 110)}px">{esc(label)}</div>'
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_o", t, {"rotationY": 75, "x": 340, "scale": .6, "opacity": 0, "filter": "blur(18px)"},
       {"rotationY": 0, "x": 0, "scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})
    ft(K, f"#{i}_o", t + .45, {"y": 0}, {"y": -22, "duration": .9, "yoyo": True, "repeat": max(1, int(dur / .9)), "ease": "sine.inOut"})
    for k in range(3):
        ft(K, f"#{i}_rg{k}", t + .2 + k * .3, {"scale": .5, "opacity": .8}, {"scale": 2.1, "opacity": 0, "duration": .9, "repeat": max(0, int(dur / .9)), "ease": "power1.out"})
    for k in range(5):
        ft(K, f"#{i}_sk{k}", t + .3 + k * .17, {"scale": 0, "opacity": 0, "rotation": 0}, {"scale": 1, "opacity": 1, "rotation": 90, "duration": .3, "yoyo": True, "repeat": 3})
    if label:
        blur_in(K, f"#{i}_lb", t + .4)
    K.sfx(t, "whoosh", .2)
    return i


def time_roll(K, t, dur, label=None, **p):
    i = K.uid("tr"); a = int(p.get("from", 2020)); b = int(p.get("to", 2026))
    vals = list(range(a, b + 1)) if abs(b - a) <= 60 else [a, b]
    if b < a:
        vals = list(range(a, b - 1, -1))
    lh = 250; cy = 980; fs = 230
    strip = ""
    for v in vals:
        s = str(v); hi = s[-2:] if len(s) >= 4 else s
        strip += (f'<div style="height:{lh}px;line-height:{lh}px">{esc(s[:-len(hi)])}<span style="color:var(--ac);text-shadow:0 0 34px var(--acg)">{esc(hi)}</span></div>')
    inner = head(K, i, t, dur, p.get("head", True), y=230)
    inner += (f'<div class="c1a" style="left:0;right:0;top:{cy - lh * 1.5:.0f}px;height:{lh * 3}px;overflow:hidden;-webkit-mask-image:linear-gradient(transparent,'
              f'rgba(0,0,0,.22) 28%,#000 42%,#000 58%,rgba(0,0,0,.22) 72%,transparent);mask-image:linear-gradient(transparent,rgba(0,0,0,.22) 28%,#000 42%,#000 58%,'
              f'rgba(0,0,0,.22) 72%,transparent)"><div id="{i}_s" style="position:absolute;left:0;right:0;top:{lh}px;text-align:center;font-family:C1MI;font-weight:900;'
              f'font-size:{fs}px;color:var(--tx)">{strip}</div></div>'
              f'<div class="c1a" id="{i}_bx" style="left:{540 - 330}px;top:{cy - lh // 2}px;width:660px;height:{lh}px;border-radius:40px;border:3px solid var(--ac);'
              f'box-shadow:0 0 40px var(--acg),inset 0 0 30px {_rgba(K.th["ac"], .2)}"></div>'
              f'<svg class="c1a" id="{i}_ff" style="left:470px;top:{cy - 360}px" width="140" height="90" viewBox="0 0 28 18"><path d="M1 1 L13 9 L1 17Z M14 1 L26 9 L14 17Z" '
              f'fill="var(--ac)" style="filter:drop-shadow(0 0 8px var(--ac))"/></svg>')
    if label:
        inner += f'<div class="c1a" id="{i}_lb" style="left:40px;right:40px;top:{cy + 260}px;text-align:center;font-size:62px">{esc(label)}</div>'
    emit(K, i, t, dur, inner)
    run = max(.5, min(1.4, dur - .5))
    ft(K, f"#{i}_s", t + .15, {"y": 0, "filter": "blur(0px)"}, {"y": -(len(vals) - 1) * lh, "duration": run, "ease": "power3.inOut"})
    ft(K, f"#{i}_s", t + .15, {"filter": "blur(0px)"}, {"filter": "blur(6px)", "duration": run / 2, "yoyo": True, "repeat": 1, "ease": "sine.inOut"})
    ft(K, f"#{i}_bx", t + .15 + run, {"scale": 1.08}, {"scale": 1, "duration": .3, "ease": "back.out(2)"})
    ft(K, f"#{i}_ff", t, {"opacity": 0, "x": -60}, {"opacity": 1, "x": 0, "duration": .3})
    if label:
        blur_in(K, f"#{i}_lb", t + .3)
    K.sfx(t, "whoosh", .16); K.sfx(t + .15 + run, "pop", .2)
    return i


def tint_hit(K, t, dur, color="#C21E2B", word=None, x=False, **_):
    i = K.uid("th")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[0][0] if its else "")
    rnd = random.Random(9)
    parts = "".join(f'<i class="c1a" id="{i}_q{k}" style="left:{540 + rnd.uniform(-60, 60):.0f}px;top:{1000 + rnd.uniform(-60, 60):.0f}px;width:{rnd.choice([10, 14, 18])}px;'
                    f'height:{rnd.choice([10, 14, 18])}px;background:{color};box-shadow:0 0 10px {color};opacity:0"></i>' for k in range(12))
    inner = (f'<div class="c1a" id="{i}_w" style="inset:0;background:{color};mix-blend-mode:multiply;opacity:0"></div>'
             f'<div class="c1a" style="inset:0;background:radial-gradient(circle at 50% 45%,transparent 30%,{_rgba(color, .7)} 100%)"></div>{parts}'
             f'<div class="c1a" id="{i}_t" style="left:20px;right:20px;top:1060px;transform:translateY(-50%);text-align:center;font-family:C1MI;font-weight:900;'
             f'font-size:{fit(word.upper(), 1000, 190, .66)}px;color:#fff;text-shadow:0 0 40px {color},0 10px 30px rgba(0,0,0,.6)">{esc(word.upper())}</div>')
    if x:
        inner += (f'<svg class="c1a" style="left:290px;top:330px" width="500" height="500"><path id="{i}_x1" d="M40 40 L460 460" stroke="{color}" stroke-width="40" '
                  f'stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" style="filter:drop-shadow(0 0 20px {color})"/>'
                  f'<path id="{i}_x2" d="M460 40 L40 460" stroke="{color}" stroke-width="40" stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
                  f'stroke-dashoffset="100" style="filter:drop-shadow(0 0 20px {color})"/></svg>')
    emit(K, i, t, dur, inner, z=31, stage=False)
    ft(K, f"#{i}_w", t, {"opacity": 0}, {"opacity": .85, "duration": .05})
    ft(K, f"#{i}_t", t, {"scale": 1.7, "opacity": 0, "filter": "blur(10px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .16, "ease": "power4.out"})
    for j, (dx, dy) in enumerate([(14, -8), (-12, 9), (9, -6), (-5, 4), (0, 0)]):
        to(K, f"#{i}_t", t + .16 + .04 * j, {"x": dx, "y": dy, "duration": .04, "ease": "none"})
    for k in range(12):
        ang = 2 * math.pi * k / 12
        ft(K, f"#{i}_q{k}", t + .02, {"opacity": 1, "x": 0, "y": 0}, {"opacity": 0, "x": 520 * math.cos(ang), "y": 520 * math.sin(ang), "duration": .6, "ease": "power2.out"})
    if x:
        ft(K, f"#{i}_x1", t + .08, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .14})
        ft(K, f"#{i}_x2", t + .2, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .14})
    K.hide_caps(t, t + dur)
    K.sfx(t, "impact", .26)
    return i


def step_title(K, t, dur, num="1", kicker="Step", title="", **p):
    i = K.uid("st"); title = title or " ".join(w for w, _, _ in words_for(K, t, dur))
    wds = title.split()
    inner = (f'<div class="c1a" id="{i}_n" style="left:{90 if len(str(num)) == 1 else 40}px;top:600px;font-family:C1MI;font-weight:900;font-size:{560 if len(str(num)) == 1 else 400}px;line-height:1;padding-right:40px;'
             f'background:linear-gradient(170deg,#FFFFFF 10%,var(--ac2) 45%,{_rgba(K.th["ac"], 1)} 100%);-webkit-background-clip:text;background-clip:text;color:transparent;'
             f'filter:drop-shadow(0 0 40px {_rgba(K.th["ac"], .45)})">{esc(num)}</div>'
             f'<div class="c1a" style="left:470px;right:40px;top:800px">'
             f'<div id="{i}_k" style="display:inline-block;padding:12px 30px;border-radius:999px;border:2.5px solid var(--ac);color:var(--ac);font-family:C1Inter;'
             f'font-weight:800;font-size:30px;letter-spacing:.18em;text-transform:uppercase;white-space:nowrap;overflow:hidden">{esc(kicker)}</div>'
             f'<div style="margin-top:26px;font-family:C1MI;font-weight:800;font-size:{110 if len(title) <= 9 else (70 if len(title) < 26 else 58)}px;line-height:1.08;text-transform:uppercase;color:var(--tx)">'
             + "".join(f'<span class="c1w" id="{i}_w{k}" style="{"color:var(--ac);text-shadow:0 0 24px var(--acg)" if k == len(wds) - 1 else ""}">{esc(w)}</span>'
                       for k, w in enumerate(wds)) + '</div></div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_c", t, {"scale": 1}, {"scale": 1.08, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_n", t, {"x": 600, "opacity": 0, "skewX": -14, "filter": "blur(30px)"}, {"x": 0, "opacity": 1, "skewX": 0, "filter": "blur(0px)", "duration": .38, "ease": "expo.out"})
    ft(K, f"#{i}_k", t + .2, {"clipPath": "inset(0 100% 0 0 round 999px)"}, {"clipPath": "inset(0 0% 0 0 round 999px)", "duration": .3, "ease": "power2.out"})
    for k in range(len(wds)):
        blur_in(K, f"#{i}_w{k}", t + .35 + k * min(.12, (dur * .5) / max(len(wds), 1)))
    K.sfx(t, "whoosh", .2)
    return i


def audience_grid(K, t, dur, n=35, hits=8, label=None, **p):
    i = K.uid("ag"); cols = 7; rows = math.ceil(n / cols); rnd = random.Random(11)
    cell = 140; x0 = 540 - cols * cell / 2 + cell / 2; y0 = 1040 - rows * cell / 2 + cell / 2
    pos = [(x0 + (k % cols) * cell + rnd.uniform(-14, 14), y0 + (k // cols) * cell + rnd.uniform(-14, 14)) for k in range(n)]
    grey = "#5A6670" if K.th["dark"] else "#BDBDBD"
    av = "".join(f'<svg class="c1a" id="{i}_a{k}" style="left:{x - 46:.0f}px;top:{y - 46:.0f}px;opacity:0" width="92" height="92" viewBox="0 0 92 92">'
                 f'<circle cx="46" cy="46" r="44" fill="{grey}" fill-opacity=".35"/><circle cx="46" cy="36" r="15" fill="{grey}"/>'
                 f'<path d="M18 78 Q 46 44 74 78" fill="{grey}"/></svg>' for k, (x, y) in enumerate(pos))
    hit = rnd.sample(range(n), min(hits, n))
    inner = head(K, i, t, dur, p.get("head", True), y=220) + av
    inner += (f'<div class="c1a" id="{i}_rt" style="left:{pos[hit[0]][0] - 80:.0f}px;top:{pos[hit[0]][1] - 80:.0f}px;width:160px;height:160px;opacity:0">'
              f'<svg width="160" height="160"><path d="M4 40 V4 H40 M120 4 H156 V40 M156 120 V156 H120 M40 156 H4 V120" fill="none" stroke="var(--ac)" stroke-width="6" '
              f'style="filter:drop-shadow(0 0 8px var(--ac))"/></svg></div>')
    if label:
        inner += f'<div class="c1a c1acc" id="{i}_lb" style="left:40px;right:40px;top:1580px;text-align:center;font-size:{fit(label, 960, 100)}px">{esc(label)}</div>'
    emit(K, i, t, dur, inner)
    for k in range(n):
        ft(K, f"#{i}_a{k}", t + .05 + rnd.uniform(0, .3), {"opacity": 0, "scale": .5}, {"opacity": 1, "scale": 1, "duration": .25, "ease": "back.out(2)"})
    step = max(.14, (dur - .7) / max(len(hit), 1))
    st(K, f"#{i}_rt", t + .35, {"opacity": 1})
    for j, k in enumerate(hit):
        tj = t + .35 + j * step
        to(K, f"#{i}_rt", tj, {"left": pos[k][0] - 80, "top": pos[k][1] - 80, "duration": step * .6, "ease": "power2.inOut"})
        to(K, f"#{i}_a{k} circle, #{i}_a{k} path", tj + step * .6, {"fill": K.th["ac"], "fillOpacity": 1, "duration": .1})
        ft(K, f"#{i}_a{k}", tj + step * .6, {"scale": 1.3}, {"scale": 1, "duration": .25, "ease": "back.out(2)"})
        K.sfx(tj + step * .6, "pop", .1)
    if label:
        blur_in(K, f"#{i}_lb", t + dur * .5)
    return i


# ================================================================ b-roll cut-away (facecam beat "broll"; every clipperN style inherits it)
BROLL_WIN = {"lower": (70, 1215, 940, 560), "upper": (160, 70, 760, 428), "pip": (590, 1235, 430, 560)}   # x, y, w, h of the window over the face
BROLL_MOTION = {   # (scale from, scale to, x from, x to, y from, y to) for video; images move twice as far (Ken Burns)
    "push": (1.0, 1.06, 0, 10, 0, -6), "pull": (1.06, 1.0, -10, 0, 6, 0), "pan_l": (1.08, 1.1, 34, -34, 0, 0),
    "pan_r": (1.08, 1.1, -34, 34, 0, 0), "drift": (1.03, 1.08, -16, 16, 8, -8)}


def broll_frame(th, over=False):
    """how a style frames b-roll: the theme's own "broll" dict {frame: full|card, r, rim, glow, grade, scrim} wins, else derived from the
    theme (radius / rim / grade keys when a style has them, the accent colour for the rim glow)"""
    b = dict(th.get("broll") or {})
    d = th.get("dark", True)
    rim = th.get("rim") or (f"3px solid {_rgba(th['ac2'], .85)}" if d else "8px solid #FFFFFF")
    glow = (f"0 0 46px {_rgba(th['ac'], .55)},0 30px 70px rgba(0,0,0,.55)" if d else "0 30px 70px rgba(20,30,60,.28),0 0 0 1px rgba(20,30,60,.08)")
    return {"frame": b.get("frame", "full"), "r": b.get("r", th.get("radius", 44)), "rim": b.get("rim", rim), "glow": b.get("glow", glow),
            "grade": b.get("grade", th.get("grade") or "saturate(1.06) contrast(1.05)"), "scrim": b.get("scrim", .36),
            "card": b.get("card", (60, 250, 960, 1420))}


def _probe_dur(p):
    import subprocess
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    try:
        return float(o.strip() or 0)
    except ValueError:
        return 0.0


def broll_window(src, start, need):
    """a start time in the video where [start, start + need] has no source cut / dissolve / black flash (studio.clean_cuts), searched
    outward from `start`; -> (start, note)"""
    sd = _probe_dur(src)
    start = min(max(0.0, float(start or 0)), max(0.0, sd - need - 0.05))
    try:
        from studio.clean_cuts import scores, bad_times, clean_window
        lo = max(0.0, start - 25); hi = min(sd, start + need + 25)
        bad = [lo + x for x in bad_times(scores(src, lo, hi - lo))]
        if not any(start - 0.05 <= x <= start + need + 0.05 for x in bad):
            return round(start, 2), ""
        ns = clean_window(bad, start, need, lo, hi - 0.05)
        if ns is None:
            return round(start, 2), f"WARNING no clean {need:.1f}s window near {start:.1f}s in {os.path.basename(src)} (cut inside)"
        return ns, f"moved {start:.2f}s -> {ns:.2f}s in {os.path.basename(src)} (source cut inside the window)"
    except Exception as e:
        return round(start, 2), f"clean-cut check skipped ({str(e)[:60]})"


def _broll_clip(K, src, start, dur, w, h, fit="cover", x=0.5, y=0.5):
    """the visible piece of a b-roll video, framed for w x h, 30 fps closed GOP, no audio -> media path"""
    import subprocess
    need = dur + 0.25
    sd = _probe_dur(src)
    speed = 1.0
    if sd and sd < need + 0.05:
        speed = max(0.5, (sd - 0.05) / need)                  # a short clip plays slightly slower instead of freezing
    start, note = broll_window(src, start, need * speed)
    if note:
        print(f"[broll] {note}")
    if fit == "blur":
        vf = (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=28:3,eq=brightness=-0.12:saturation=0.9[bg];"
              f"[b]scale={w}:-2:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")
    else:
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})*{x}:(ih-{h})*{y},setsar=1"
    if speed < 1:
        vf += f",setpts=PTS/{speed:.4f}"
    K.n += 1; name = f"br_{K.n}_{os.path.splitext(os.path.basename(src))[0][:24]}.mp4".replace(" ", "_")
    out = os.path.join(K.hf, "media", name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src, "-t", f"{need * speed:.3f}", "-an", "-vf", vf + ",fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "15", "-bf", "0", "-movflags", "+faststart",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], check=True)
    return "media/" + name, start


def broll(K, t, dur, src=None, start=0.0, motion=None, over=False, fit="cover", x=0.5, y=0.5, label=None, frame=None, cap_y=1090, **p):
    """a b-roll cut-away that SHOWS the thing just named: full frame (cover 1080x1920; "fit": "blur" = landscape on its blurred copy),
    "frame": "card" = in a rounded card on the style's own stage, or "over": lower | upper | pip = a window over the face.
    Always moving: images Ken Burns (1.0 -> 1.12 + drift), videos a slow push (1.0 -> 1.06) on top of their own motion.
    motion push | pull | pan_l | pan_r | drift; start = video start (s, moved to the nearest clean window); label = small pill."""
    if not src or not os.path.exists(src):
        print(f"[broll] missing file {src}"); return None
    i = K.uid("br"); th = K.th; fr = broll_frame(th, bool(over))
    frame = frame or ("window" if over else fr["frame"])
    if over and over not in BROLL_WIN:
        over = "lower"
    video = src.lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v"))
    if frame == "window":
        bx, by, bw, bh = BROLL_WIN[over]
    elif frame == "card":
        bx, by, bw, bh = fr["card"]
    else:
        bx, by, bw, bh = 0, 0, W, H
    mo = motion if motion in BROLL_MOTION else "push"
    s0, s1, x0, x1, y0, y1 = BROLL_MOTION[mo]
    if not video:                                                 # Ken Burns on stills: twice the travel, to 1.12
        s0, s1 = 1 + (s0 - 1) * 2, 1 + (s1 - 1) * 2
        x0, x1, y0, y1 = x0 * 2, x1 * 2, y0 * 2, y1 * 2
    k = bw / W                                                    # travel scales with the box
    tid = K.track()
    if video:
        m, _ = _broll_clip(K, src, start, dur, bw - bw % 2, bh - bh % 2, fit, x, y)
        media = (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" muted playsinline src="{m}" '
                 f'data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>')
    else:
        m = K.media(src)
        if fit == "blur":
            media = (f'<img src="{m}" style="position:absolute;inset:-40px;width:calc(100% + 80px);height:calc(100% + 80px);object-fit:cover;'
                     f'filter:blur(34px) brightness(.72) saturate(.9)"><img src="{m}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain">')
        else:
            media = (f'<img src="{m}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;'
                     f'object-position:{x * 100:.0f}% {y * 100:.0f}%">')
    lab = ""
    if label:
        lab = (f'<div id="{i}_lb" style="position:absolute;z-index:3;left:{40 if frame == "full" else 26}px;top:{150 if frame == "full" else 24}px;padding:12px 26px;'
               f'border-radius:999px;background:{_rgba(th["pill"], .82)};color:#fff;font-family:C1Inter;font-weight:700;font-size:{30 if frame == "full" else 24}px;'
               f'letter-spacing:.05em;text-transform:uppercase;border:1.5px solid {_rgba(th["ac2"], .55)};white-space:nowrap">{esc(label)}</div>')
    if frame == "full":
        scrim = (f'<div style="position:absolute;left:0;right:0;top:{cap_y - 340}px;height:680px;background:linear-gradient(transparent,'
                 f'rgba(0,0,0,{fr["scrim"]}) 32%,rgba(0,0,0,{fr["scrim"]}) 68%,transparent)"></div>' if fr["scrim"] else "")
        K.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{tid}" style="position:absolute;inset:0;'
                     f'z-index:4;overflow:hidden;background:#000"><div id="{i}_m" style="position:absolute;inset:0;transform-origin:50% 50%;'
                     f'filter:{fr["grade"]}">{media}</div>{scrim}{lab}</div>')
        K.mark(t)
    else:
        box = (f'<div id="{i}_k" style="position:absolute;left:{bx}px;top:{by}px;width:{bw}px;height:{bh}px;border-radius:{fr["r"]}px;overflow:hidden;'
               f'border:{fr["rim"]};box-shadow:{fr["glow"]};background:#000;transform-origin:50% 50%"><div id="{i}_m" style="position:absolute;inset:0;'
               f'transform-origin:50% 50%;filter:{fr["grade"]}">{media}</div>{lab}</div>')
        if frame == "card":                                       # on the style's own stage (its emit: background, glow, grain ...)
            import sys as _s
            mod = _s.modules.get(type(K).__module__)
            em = getattr(mod, "emit", None) if mod is not None and getattr(mod, "emit", None) is not emit else None
            hd = head(K, i, t, dur, p.get("head"), y=120, big=96) if p.get("head") else ""
            try:                                                  # z 4: under the caption layers (5 / 7) - captions keep running
                (em or emit)(K, i, t, dur, hd + box, z=4)
            except TypeError:
                emit(K, i, t, dur, hd + box, z=4)
        else:
            K.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{tid}" style="position:absolute;'
                         f'inset:0;z-index:6;pointer-events:none">{box}</div>')
            K.mark(t)
        ft(K, f"#{i}_k", t, {"scale": .84, "opacity": 0, "filter": "blur(12px)"},
           {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.5)"})
        if frame == "window" and dur > .6:
            to(K, f"#{i}_k", t + dur - .2, {"scale": .9, "opacity": 0, "filter": "blur(8px)", "duration": .18, "ease": "power2.in"})
    ft(K, f"#{i}_m", t, {"scale": s0, "x": x0 * k, "y": y0 * k}, {"scale": s1, "x": x1 * k, "y": y1 * k, "duration": max(dur, .3), "ease": "none"})
    if label:
        ft(K, f"#{i}_lb", t + .12, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .25, "ease": "power3.out"})
    K.sfx(t - .04, "whoosh", .16 if frame == "full" else .13)
    return i


# ================================================================ transitions (T = the cut; they sit on top of everything)
def t_blob(K, T, **_):
    i = K.uid("tb"); c = K.th["ac"]
    K.els.append(f'<div id="{i}" class="clip" data-start="{_p0(T - .2):.3f}" data-duration=".42" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<div id="{i}_b" style="position:absolute;left:-1400px;top:-200px;width:1500px;height:2300px;border-radius:50%;'
                 f'background:radial-gradient(circle at 55% 50%,{c},{_rgba(c, .92)} 45%,{_rgba(c, 0)} 72%);filter:blur(30px)"></div></div>')
    ft(K, f"#{i}_b", T - .2, {"x": 0, "scaleX": .8}, {"x": 2600, "scaleX": 1.3, "duration": .42, "ease": "power2.inOut"})
    K.sfx(T - .2, "whoosh", .22); K.mark(T - .2); K.mark(T)


def t_diag(K, T, **_):
    i = K.uid("td")
    K.els.append(f'<div id="{i}" class="clip" data-start="{_p0(T - .17):.3f}" data-duration=".36" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden">'
                 f'<div id="{i}_b" style="position:absolute;left:-900px;top:560px;width:2900px;height:900px;border-radius:120px;background:{K.th["bg1"]};'
                 f'border:5px solid {K.th["ac"]};box-shadow:0 0 60px {_rgba(K.th["ac"], .8)},inset 0 0 60px {_rgba(K.th["ac"], .25)};transform:rotate(-32deg)"></div></div>')
    ft(K, f"#{i}_b", T - .17, {"x": 1500, "y": 1300}, {"x": -1500, "y": -1300, "duration": .36, "ease": "power3.inOut"})
    K.sfx(T - .17, "whoosh", .22); K.mark(T - .17); K.mark(T)


def t_glitch(K, T, in_sel=None, **_):
    i = K.uid("tg"); rnd = random.Random(int(T * 100))
    sl = ""
    for k in range(9):
        y = rnd.uniform(0, 1880); h = rnd.uniform(18, 120); c = rnd.choice([K.th["ac"], "#00F0FF", "#FF2BD6", "#FFFFFF"])
        sl += f'<i id="{i}_s{k}" style="position:absolute;left:0;top:{y:.0f}px;width:1080px;height:{h:.0f}px;background:{c};mix-blend-mode:screen;opacity:.75"></i>'
    K.els.append(f'<div id="{i}" class="clip" data-start="{_p0(T - .07):.3f}" data-duration=".2" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden">'
                 f'<div id="{i}_f" style="position:absolute;inset:0;background:#fff;opacity:.35;mix-blend-mode:overlay"></div>{sl}</div>')
    for f in range(6):
        tf = T - .07 + f / 30
        for k in range(9):
            st(K, f"#{i}_s{k}", tf, {"x": rnd.uniform(-300, 300), "scaleY": rnd.uniform(.4, 1.6), "opacity": rnd.choice([0, .5, .8])})
    if in_sel:
        for f, (dx, flt) in enumerate([(26, "hue-rotate(90deg) contrast(1.8) brightness(1.4)"), (-18, "invert(1) contrast(1.5)"), (10, "hue-rotate(-60deg) saturate(2)"),
                                       (0, "none")]):
            st(K, in_sel, T + f / 30, {"x": dx, "filter": flt})
    K.sfx(T - .05, "impact", .14); K.sfx(T - .05, "whoosh", .14); K.mark(T - .07); K.mark(T)


def t_flash(K, T, **_):
    i = K.uid("tf")
    K.els.append(f'<div id="{i}" class="clip" data-start="{_p0(T):.3f}" data-duration=".3" data-track-index="{K.track()}" style="inset:0;z-index:90;background:#fff;opacity:0"></div>')
    ft(K, f"#{i}", T, {"opacity": .9}, {"opacity": 0, "duration": .3, "ease": "power2.out"})
    K.sfx(T - .05, "whoosh", .16); K.mark(T)


def t_push(K, T, out_sel=None, in_sel=None, dir=1, **_):
    """motion-blur push: the outgoing layer smears out, the incoming one whips in from the side"""
    if out_sel:
        to(K, out_sel, T - .14, {"x": -260 * dir, "scaleX": 1.12, "filter": "blur(22px)", "duration": .14, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"x": 0, "scaleX": 1, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"x": 520 * dir, "scaleX": 1.15, "filter": "blur(28px)"},
           {"x": 0, "scaleX": 1, "filter": "blur(0px)", "duration": .24, "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .12, "whoosh", .22); K.mark(T - .14); K.mark(T)


def t_blur(K, T, out_sel=None, in_sel=None, **_):
    if out_sel:
        to(K, out_sel, T - .16, {"filter": "blur(24px)", "scale": 1.05, "duration": .16, "ease": "power1.in"})
        st(K, out_sel, T + .01, {"filter": "blur(0px)", "scale": 1})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(30px)", "scale": 1.06}, {"filter": "blur(0px)", "scale": 1, "duration": .25, "ease": "power2.out", "immediateRender": False})
    K.sfx(T - .1, "whoosh", .15); K.mark(T)


TRANSITIONS = {"blob": t_blob, "diag": t_diag, "glitch": t_glitch, "flash": t_flash, "push": t_push, "blur": t_blur}

DEVICES = {"type_stage": type_stage, "word_box": word_box, "pill_chain": pill_chain, "ui_pop": ui_pop, "glass_counter": glass_counter,
           "money_rain": money_rain, "stack_list": stack_list, "icon_orbit": icon_orbit, "rank_tiles": rank_tiles, "product_card": product_card,
           "carousel": carousel, "app_screen": app_screen, "spotlight": spotlight, "map_pins": map_pins, "flow_nodes": flow_nodes,
           "compare_bars": compare_bars, "state_card": state_card, "face_card": face_card, "hero_object": hero_object, "time_roll": time_roll,
           "tint_hit": tint_hit, "step_title": step_title, "audience_grid": audience_grid}
OVER_ONLY = {"tint_hit", "money_rain"}                       # always on the face (never a full-screen stage)


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if kind == "glass_counter" and "to" in p:
        p["to_"] = p.pop("to"); p["to"] = p["to_"]
    return DEVICES[kind](K, t, dur, **p)


# ================================================================ Podcast Reaper clip style "clipper1" (studio/clipstyles.py)
def clip_style(th="neon"):
    """the CLIP dict for studio.clipstyles: two-tier captions + every Clipper 1 device as a clips.json fx type"""
    T = theme(th)

    def caps(words, emph, total, y):
        K = Kit(None, T, words)
        html = captions_html(K, words, emph, y=y, total=total)
        return html, K.js

    def dev(name):
        def f(hf, t, dur, **prm):
            ctx = prm.pop("_ctx", {}) or {}
            K = Kit(hf, theme(prm.pop("theme", None) or T), ctx.get("words"), sfx=ctx.get("sfx"), face="media/base.mp4", emph=ctx.get("emph"))
            K._track = 200 + int(t * 10)
            call(K, name, t, dur, dict(prm, **({"head": prm.get("head", False)} if not ctx.get("words") else {})))
            return K.els, K.js
        return f
    return {
        "name": "Clipper 1", "niche": "Talking-head shorts · business / coaching / tech / money",
        "tagline": "Graphics act out every line (counters, buttons, typing bars, lists), two-tier captions with one glowing italic word, one accent colour.",
        "layout": "full", "caption": {"mode": "group", "words": 4, "y": 1080}, "hook": "none", "punch": True, "progress": False, "flash": False,
        "music": {"bed_db": -22, "tail_db": -10, "fade_out": 1.0, "bpm": 112},
        "faces": FACES, "css": CSS, "captions_fn": caps, "devices": {k: dev(k) for k in DEVICES}, "device_ctx": True,
        "hide_captions_on": [k for k in DEVICES if k not in OVER_ONLY] + ["cards"],
    }


# ================================================================ reel: every device once (LOOK at it)
REEL = [
    ("type_stage", {"text": "This one habit made me *money*"}),
    ("word_box", {"word": "Freedom", "sub": "what you really want"}),
    ("pill_chain", {"items": ["Learn", "Build", "Launch the offer"]}),
    ("ui_pop", {"kind": "button", "text": "Join now", "label": "You're in", "head": "Click the *button*"}),
    ("ui_pop", {"kind": "input", "text": "best niche for 2026", "results": ["Fitness", "AI tools", "Finance", "Travel"], "head": "Search *this*"}),
    ("ui_pop", {"kind": "chat", "text": "Hi, is it still available?", "label": "Client", "head": "They *message* you"}),
    ("ui_pop", {"kind": "toggle", "text": "Autopilot", "head": "Turn it *on*"}),
    ("glass_counter", {"from": 1200, "to": 18450, "prefix": "$", "label": "Revenue this month", "trend": "+38%", "sub": "vs last month", "rain": True, "head": "I made *$18,450*"}),
    ("stack_list", {"kind": "notif", "items": [{"t": "New order #1055", "sub": "2 items", "val": "+$49"}, {"t": "New order #1056", "sub": "1 item", "val": "+$29"},
                                              {"t": "New order #1057", "sub": "3 items", "val": "+$87"}, {"t": "New order #1058", "sub": "1 item", "val": "+$29"}], "head": "Orders *coming in*"}),
    ("stack_list", {"kind": "check", "items": ["Cleaning", "Check-in", "Check-out"], "head": "I handle *everything*"}),
    ("icon_orbit", {"center": "🧠", "icons": ["💬", "📱", "🎥", "📈", "🛒", "⭐"], "text": "All your tools", "head": "One *system*"}),
    ("rank_tiles", {"labels": ["First", "Second", "Third"], "focus": 3, "head": "Three *products*"}),
    ("product_card", {"title": "Smart desk lamp", "price": "$39", "old": "$79", "tags": ["Best seller", "Free shipping"], "emoji": "💡", "cta": "Buy now"}),
    ("carousel", {"items": [{"title": "Console", "emoji": "🎮", "color": "#2E6BE6"}, {"title": "Headset", "emoji": "🎧", "color": "#1B9E4B"},
                            {"title": "Camera", "emoji": "📷", "color": "#D9443A"}], "head": "Pick *one*"}),
    ("app_screen", {"title": "Bookings", "rows": [{"t": "Apartment 4B", "sub": "3 nights", "val": "+$420", "icon": "🏠"}, {"t": "Loft Central", "sub": "2 nights", "val": "+$310", "icon": "🏙"},
                                                  {"t": "Sea view flat", "sub": "5 nights", "val": "+$760", "icon": "🌊"}, {"t": "Studio 12", "sub": "1 night", "val": "+$95", "icon": "🛏"}],
                    "focus": [2], "button": "Confirm all", "done": "Confirmed"}),
    ("spotlight", {"center": "Profit", "items": ["Revenue", "Ad spend", "Product cost", "Shipping", "Fees"], "head": "Know your *numbers*"}),
    ("map_pins", {"country": "Italy", "from": 480, "to": 3245, "label": "Owners reached", "head": "All over *Italy*"}),
    ("flow_nodes", {"steps": [{"t": "Find the product", "sub": "data, not guesses", "icon": "🔎"}, {"t": "Build the page", "sub": "one clear offer", "icon": "🧱"},
                              {"t": "Run the ads", "sub": "small budget first", "icon": "📣"}], "head": "The *process*"}),
    ("compare_bars", {"a": {"label": "Long rent", "value": 1200, "text": "$1,200"}, "b": {"label": "Short rent", "value": 3200, "text": "$3,200"},
                      "pct_from": 20, "pct_to": 167, "pct_label": "more income", "head": "The *difference*"}),
    ("state_card", {"kind": "error", "title": "Payment declined", "sub": "card refused", "button": "Retry"}),
    ("state_card", {"kind": "success", "title": "Payment received", "sub": "$1,200.00"}),
    ("hero_object", {"emoji": "🚀", "label": "Launch day", "head": "Then you *launch*"}),
    ("time_roll", {"from": 2019, "to": 2026, "label": "seven years later"}),
    ("step_title", {"num": "1", "kicker": "First", "title": "Test several products"}),
    ("audience_grid", {"n": 35, "hits": 8, "label": "Your real clients", "head": "Find *them*"}),
]


def reel(th="neon", seg=1.9):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper1_reel"
    hf = os.path.join(ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    last = {}

    def snd(t, kind, vol):
        if os.environ.get("RONA_NO_AUTO_SFX"):           # sound-design agent mode
            return
        f = pick_sfx(kind, len(sfx), last.get(kind))
        if f:
            last[kind] = f; sfx.append((f, t, vol))
    K = Kit(hf, th, sfx=snd)
    t = 0.0; cuts = []
    trs = ["blob", "push", "glitch", "diag", "blur", "flash"]
    for k, (kind, prm) in enumerate(REEL):
        rid = call(K, kind, t, seg, prm)
        if k:
            fn = TRANSITIONS[trs[k % len(trs)]]
            fn(K, t, out_sel=None, in_sel=f"#{rid}" if rid else None)
            cuts.append(round(t, 3))
        t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=112)
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, None, bed, -16, None, [], sfx)
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    page(hf, {"faces": FACES, "css": CSS}, W, H, total, K.els, K.js)
    json.dump({"total": total, "fps": 30, "cuts": cuts, "fx": sorted(set(K.marks))}, open(os.path.join(hf, "short.json"), "w"))
    print(f"[clipper1] reel: {len(REEL)} devices, {total:.1f}s -> render")
    shorts.render(slug); shorts.sheet(slug)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "reel":
        reel(a[1] if len(a) > 1 else "neon")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
