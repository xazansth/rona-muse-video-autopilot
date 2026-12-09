# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""TALKING-HEAD EFFECTS (talkfx): per-pixel effects on the speaker's OWN footage for facecam / Head Cast shorts and the Podcast
Reaper (Clipping Farm) clip styles - a word dropping BEHIND the head, the room's lights dying while the speaker stays lit, corner
brackets locking onto the face... Graphics are ACCENTS: the face breathes, b-roll first stays the default, the density guard counts
these effects (kind camera / grade = footage, everything else = a graphic).

Ported from claude-video-effects by Vibha Ramprakash (https://github.com/Vibha-Ramprakash/claude-video-effects, commit d675cff,
MIT - notice + what was ported / adapted / skipped: studio/talkfx/LICENSES-third-party.md). Brand-free: no platform UI, logos or
names; the member's own words / numbers / images only (an effect REFUSES instead of inventing them).

HOW IT RENDERS: each talkfx beat is PRE-RENDERED (numpy / PIL / OpenCV, render.py) as an opaque full-frame H.264 clip of the
speaker with the effect burnt in, then the engine drops that clip into its HyperFrames page like a react / split / b-roll clip
(captions, devices, transitions and b-roll stay HTML on top). Overlapping talkfx beats render in one pass (camera kinds first).
The engine's own zoom schedule (jump-cut punch-ins) is baked into the clip so it matches the live face layer at its edges.
Clips are cached by content (projects/<slug>/talkfx/<key>.mp4; the key holds only what the window itself shows: its camera entries,
its words, the emph words said in it): a rebuild re-renders nothing, an edit elsewhere in the video re-renders no effect.

CONSOLE (python -m studio.talkfx ...):
  list [--batch a]                       every effect: batch, kind, aspect, value, captions, what it does
  info <fx>                              its params, inputs it needs, timing, layers + a TEMPLATE beat (required keys as
                                         <placeholders> - never the demo's data; a beat still holding a <...> is refused)
  demo <fx> [--clip f | --slug <project>] [--aspect 9:16|16:9] [--res 720] [--at 1.0] [--dur 2.4] [k=v ...]
                                         -> projects/talkfx_demo/out/<fx>.mp4 + _sheet.jpg
  still <fx> <t,t> [same options]        PNG check frames (seconds into the effect) before a render
  reel [--batch x] [--res 720] [--workers 2] [--out f.mp4]   every effect + look 2-3 s on the test clip -> projects/talkfx_reel/out/reel.mp4
                                         + reel_sheet.jpg (2 frames per effect, its name under them)
  lint <slug>                            the talkfx beats of facecam.json / clips.json: unknown fx, missing inputs, aspect, overlaps
  selftest [--batch x]                   = python tools/talkfx_selftest.py (no network, no render of real footage) - the studio's
                                         own check: where a copy has no such file, it says so
Clips: --clip <any video> or --slug <a facecam / Head Cast project> (its face.mp4). Without them: the owner's test clips
projects/talkfx_test/face.mp4 (9:16) and projects/talkfx_test169/face.mp4 (16:9) (NASA public-domain footage) - projects/ is not
shipped, so on a member's PC demo / still / reel say to pass --clip or --slug.

REQUESTS: facecam.json beats - Clipper styles AND every Head Cast preset / trained style, 16:9 + 9:16 (output times; at / until / dur):
  {"type": "talkfx", "fx": "backdrop-word", "at": "freedom", "dur": 2.4, "text": "FREEDOM"}
  {"type": "talkfx", "fx": "locked-on", "at": "crazy", "dur": 1.6, "text": "CRAZY", "zoom": 1.3}
clips.json fx (SOURCE seconds like every fx; layout "full" styles: pop, karaoke, visualpod, reactcut + the 16 Clipper styles):
  {"type": "talkfx", "fx": "backdrop-word", "a": 920.1, "b": 922.6, "text": "FREEDOM"}
Keys: fx (name | alias | look name), the effect's params (`info <fx>`), look, caps keep|off (override the caption policy),
keep true (never trimmed by --strict). Time params (ticks, flip) = spoken words or seconds on the beat's timeline. text defaults to
the beat's accent / longest spoken word where the effect allows it; images = the member's own folder / files (project-relative) or
the project's literal broll/ + cutaways/ files - never ref/; numbers are REQUIRED wherever an effect shows data.

=====================================================================================================================
THE PATTERN - how to add an effect (every batch file fx_a.py .. fx_d.py follows studio/talkfx/fx_core.py)
=====================================================================================================================
1. In YOUR batch file only (fx_a.py / fx_b.py / fx_c.py / fx_d.py), register a function with the decorator:

     from studio.talkfx import effect
     from studio.talkfx.core import *          # helpers below + Refuse, CREAM / INK / PEACH / YELLOW / WHITE

     @effect("backdrop-word", "a giant word drops in behind you",
             kind="graphic",          # camera (moves only the frame: not counted by density) | grade (light / colour only: not
                                      # counted) | graphic (counted). May be a function of the params: kind=lambda o: ...
             value=1,                 # --strict trim priority: 3 numbers (kept), 2 information, 1 decorative (trimmed first)
             caps="keep",             # keep = captions stay (in front at the chest) | off = captions hidden during the beat
             aspect="any",            # any | 9:16 (refused in 16:9 with a message)
             needs=("text",),         # params that MUST be given ("images" = the member's images, loaded into e.cards)
             dur=(1.5, 3.0),          # sensible length in seconds (lint warns outside)
             heavy=False,             # True = > 200 ms a 1080x1920 frame (rabbit-hole, glass-widgets): max one per video
             gap_full=False,          # True = the whole scene changes (background replaced / frame rebuilt): counts toward
                                      # min_gap like a full-screen device, the face % is kept
             face="guard",            # guard = layers never touch the face (selftest: < 12 % of the face pixels change) | grade = the
                                      # effect regrades the WHOLE frame, the speaker too (B/W, warm film, pop): its layers still never
                                      # cover the face (selftest: the face stays one even colour) | rebuild = the frame itself IS the
                                      # effect for a moment (halftone dots, a pixelate / glitch exit) - face checks skipped
             marks=None,              # marks(o, d) -> [seconds into the beat] = hits for the sound agent (a stamp's slam, a flip, a
                                      # post); the engine always marks the beat's start (a function attribute fn.marks works too)
             looks={"sparkle": "glitter-spotlight"},   # look -> its public name (that name then resolves to this effect + look)
             aliases=("backdrop",),   # other names that resolve here
             times=("ticks",),        # params holding times (spoken words / seconds) - the request parser resolves them
             params={"text": "the word (default: the beat's key word)", ...},   # documentation for `info`
             demo={"text": "CANADA"}) # params the reel / demo use on the NASA test clip (never invented data on real videos)
     def fx_backdrop_word(c, e):
         ...

2. The function is called ONCE PER FRAME while the beat is on screen, with:
     c = Ctx (core.py): c.W, c.H output px; c.D = design width = min(W, 0.75 H) (1080 in 9:16, 810 in 1920x1080);
         c.t video seconds, c.lt = seconds INTO the beat, c.fps; c.img HxWx3 float32 0-1 (draw into it / replace it);
         c.m person matte HxW 0-1; c.fx, c.fy face centre px, c.fw face width px; c.words, c.accent (r, g, b)
     e = Fx (core.py): e.name, e.start, e.end, e.d (length), e.o (params), e.look, e.state (per-beat cache), e.cards (images),
         e.words (the beat's words), e.text(default) (o["text"] -> key spoken word -> default -> Refuse), e.num(k, default),
         e.times(key, n) (a time param -> seconds into the beat), e.key_word()
   SIZES use c.D (never c.W: in 16:9 W is 1920 and a W-sized card fills the frame); POSITIONS use c.W / c.H and the face.
   An effect that cannot draw honestly raises Refuse("why") (no images, no real number, no text) - the beat is skipped and the
   build says why. Never invent numbers, handles, names or reels; never another creator's content; no brand names / logos / UI copy
   (Instagram, Apple, iPhone, iOS, Claude, ChatGPT ...) and none of the brand colours #0095F6 / #007AFF / iOS green / #D97757:
   use c.accent. selftest lints every string and colour in the batch files.

3. TIMING: c.lt runs 0 -> e.d. Enter with motion (ease_out / ease_back / pop(c, t0)), leave with fade(c, e) or ramp(c, e, t_in,
   t_out); clamp() everything. Build expensive layers ONCE with cached(e, "key", fn) (text images, cards, boards); per-frame work is
   placing them. Random = rand(e) (deterministic). Budget at 1080x1920: low < 60 ms, medium 60-200, high 200-400 ms a frame.

4. LAYERS (core.py; every layer is a PIL RGBA image or a float array):
     place(c, im, cx, cy, scale, rot, alpha, behind=False, guard=False)   centred; comp(c, im, x, y, alpha, behind, guard) top-left
     behind=True  -> BEHIND the speaker (hidden where the matte is): words / cards / boards on the wall above or beside the head
     guard=True   -> in FRONT but never over the face (the FACE GUARD: hidden inside the face ellipse where the matte is);
                     every front layer that can come near the face uses it (pills under the chin, stamps, cursors, buttons)
     plain        -> on top of everything (thin outlines around the face like locked-on's brackets, full-frame marker layers)
   Camera moves change the frame AND matte AND face together: camera(c, zoom, cx, cy), face_cam(c, zoom, head_at=0.40),
   shift(c, dy). Light: grade(img, kind), vignette(c, k), grid(c) for per-pixel light maps, glass(c, w, h, r, cx, cy) for frosted
   panels (a blur of the live frame). Text: text_img, fit_text / fit_size (max_w, max_h), lines_fit, tracked, rich (*accent*
   words), gradient_text; shapes: rrect, shadowed, heart, star, cursor, tick, hand_path / arrow_pts / arrow_head, glow_panel;
   member media: card, thumb_grid, np_thumb_pil, face_chip (the speaker's own face), frame_thumb; emoji(ch, size) = Twemoji PNG
   (None when offline - handle it); num_parts("12.4K") -> (12.4, "K", 1); font(kind, size) with kinds bold (Archivo Black),
   serif (Instrument Serif italic), mono (Space Mono Bold), hand (Permanent Marker), ui / uim / uib (Inter 640 / 540 / 860),
   anton, mont / monts / montb (Montserrat 700 / 600 / 800), didone / didoneb (Playfair Display 500 / 800), didonei (Playfair italic).

5. 9:16 AND 16:9: check every effect on both test clips (`still <fx> 0.4,1.2 --aspect 16:9`). 16:9 has little headroom: cap text
   heights (fit_text(max_h=...)), keep boards beside the head, size from c.D. An effect that only makes sense vertically registers
   aspect="9:16" and is refused in 16:9.

6. Add the effect to your file's SELFTEST list (name + demo params); `python -m studio.talkfx selftest --batch a` renders every
   effect of the batch on a synthetic frame (finite, in range, deterministic, the face guard holds) at 360x640 and 640x360.
   Then `demo <fx>` on both test clips at 720p and LOOK at the sheet (side by side with the reference render when there is one).
=====================================================================================================================
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import importlib
import os
import re

BATCHES = ("core", "a", "b", "c", "d")
EFFECTS = {}                       # name -> Spec
LOAD_ERRORS = {}                   # batch -> error text (a broken batch never hides the others)
# pack-level aliases (the original pack's names); effects may add their own with aliases=(...)
ALIASES = {
    "the-noise": "noise", "the-lineup": "lineup", "bill": "the-bill", "to-do": "todo", "the-todo": "todo", "the-to-do": "todo",
    "the-tap": "tap", "follow": "tap", "comment": "comment-box", "pause": "pause-point", "pause-and-point": "pause-point",
    "backdrop": "backdrop-word", "stamp": "reject-stamp", "countdown": "countdown-flip", "cover": "cover-star", "rain": "shortcut-rain",
    "glass": "glass-widgets", "widgets": "glass-widgets", "collage": "red-collage", "split": "split-headline", "pastel": "pastel-word",
    "pills": "check-pills", "auto-edit": "timeline", "headline": "headline-box", "wall": "profile-wall", "tiers": "tier-list",
    "tier": "tier-list", "broll": "broll-split", "b-roll": "broll-split", "fan": "phone-fan", "dots": "dot-reveal",
    "headlines": "headline-wall", "tasks": "checklist", "liquid-glass": "glass-graph", "liquid-glass-graph": "glass-graph",
    "carousel": "carousel-spin", "match": "match-cut", "apple-toggles": "toggles", "led": "led-sign", "push": "slow-push",
    "push-in": "slow-push", "lock": "locked-on",
}
LOOKS = {}                         # public look name -> (effect, look)   (filled by @effect(looks=...))
SKIPPED = {"swipe": "the before / after slider IS the raw-vs-edited portfolio framing - use moody for a grade",
           "reel-frame": "a posted-reel card with platform UI and invented counts - portfolio framing"}


class Spec:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def kind_of(self, o=None):
        return self.kind(o or {}) if callable(self.kind) else self.kind

    def caps_of(self, o=None):
        o = o or {}
        if o.get("caps") in ("keep", "off"):
            return o["caps"]
        return self.caps(o) if callable(self.caps) else self.caps

    def face_of(self):
        """guard | grade | rebuild (a batch may also flag a whole-frame grade with the function attribute fn.grades_face = True)"""
        if self.face == "guard" and getattr(self.fn, "grades_face", False):
            return "grade"
        return self.face

    def marks_of(self, o, d):
        """the effect's hit moments in seconds INTO the beat (0 <= t < d) for the sound agent - never fails a build"""
        fn = self.marks or getattr(self.fn, "marks", None)
        if not fn:
            return []
        try:
            return sorted({round(float(t), 3) for t in fn(o or {}, float(d)) if 0 <= float(t) < float(d)})
        except Exception:                                # noqa: BLE001
            return []

    def __repr__(self):
        return f"<talkfx {self.name} ({self.batch})>"


FACE_POLICIES = ("guard", "grade", "rebuild")
PLACEHOLDER = re.compile(r"\s*<[^<>]*>\s*")            # `info`'s template values ("<the member's REAL number>")


def effect(name, desc, kind="graphic", value=1, caps="keep", aspect="any", needs=(), dur=(1.0, 4.0), heavy=False, gap_full=False,
           face="guard", marks=None, looks=None, aliases=(), times=(), params=None, demo=None, check=None):
    """register a talkfx effect (see THE PATTERN in this docstring)"""
    def deco(fn):
        mod = fn.__module__.rsplit(".", 1)[-1]
        batch = mod[3:] if mod.startswith("fx_") else mod
        if name in EFFECTS and EFFECTS[name].fn is not fn:
            raise ValueError(f"talkfx: effect {name!r} registered twice ({EFFECTS[name].batch} and {batch})")
        if face not in FACE_POLICIES:
            raise ValueError(f"talkfx: effect {name!r} face={face!r} - one of {FACE_POLICIES}")
        EFFECTS[name] = Spec(name=name, fn=fn, desc=desc, kind=kind, value=int(value), caps=caps, aspect=aspect, needs=tuple(needs),
                             dur=tuple(dur), heavy=bool(heavy), gap_full=bool(gap_full), face=face, marks=marks, looks=dict(looks or {}),
                             aliases=tuple(aliases), times=tuple(times), params=dict(params or {}), demo=dict(demo or {}), check=check,
                             batch=batch)
        for a in aliases:
            ALIASES[a] = name
        for lk, public in (looks or {}).items():
            if public:
                LOOKS[public] = (name, lk)
        return fn
    return deco


_loaded = [False]


def load():
    """import every batch file (each in its own try: a broken batch is reported, the others still load)"""
    if _loaded[0]:
        return EFFECTS
    _loaded[0] = True
    for b in BATCHES:
        try:
            importlib.import_module(f"studio.talkfx.fx_{b}")
        except Exception as ex:                      # noqa: BLE001
            LOAD_ERRORS[b] = f"{type(ex).__name__}: {ex}"
            print(f"[talkfx] WARNING batch {b} failed to load: {LOAD_ERRORS[b]}")
    return EFFECTS


def names(batch=None):
    load()
    return [k for k, s in EFFECTS.items() if batch in (None, s.batch)]


def resolve(name):
    """name | alias | look name -> (effect name, look or None); KeyError with a hint for unknown names"""
    load()
    k = str(name or "").strip().lower().lstrip("/")
    if k in LOOKS:
        return LOOKS[k]
    k = ALIASES.get(k, k)
    if k in LOOKS:
        return LOOKS[k]
    if k not in EFFECTS:
        if k in SKIPPED:
            raise KeyError(f"talkfx '{k}' is not ported: {SKIPPED[k]}")
        raise KeyError(f"unknown talkfx '{name}' ({len(EFFECTS)} effects: python -m studio.talkfx list)")
    return k, None


def get(name):
    return EFFECTS[resolve(name)[0]]


def meta(name):
    s = get(name)
    return {k: v for k, v in s.__dict__.items() if k not in ("fn", "check", "marks")}


def check(spec, d, aspect="9:16", root=None):
    """why this beat cannot render (aspect / missing inputs / the effect's own check) or None"""
    from studio.talkfx import core as C
    if spec.aspect == "9:16" and aspect != "9:16":
        return f"{spec.name} is vertical only (9:16) - not available in {aspect}"
    for k, v in d.items():                              # a <placeholder> copied from `info` and never filled in
        if any(isinstance(x, str) and PLACEHOLDER.fullmatch(x) for x in (v if isinstance(v, (list, tuple)) else [v])):
            return (f"{spec.name}: {k!r} is still the placeholder {v!r} from `info` - put "
                    + ("the spoken word there" if k in ("at", "until") else f"the member's own {k} there (never invented)"))
    for k in spec.needs:
        if k == "images":
            try:
                if not C.image_files(d.get("images"), root):
                    return f"{spec.name} needs images: the member's own reels / screenshots or the project's broll/ files (images: \"broll/\")"
            except C.Refuse as ex:
                return str(ex)
        elif d.get(k) in (None, "", [], {}):
            return f"{spec.name} needs {k!r} (the member's own {k} - never invented)"
    if spec.check:
        try:
            r = spec.check(d)
        except C.Refuse as ex:
            r = str(ex)
        if r:
            return f"{spec.name}: {r}"
    return None


# ================================================================ density (studio/density.py reads these through annotate)
def annotate(b):
    """b = a talkfx beat (type talkfx, fx ...) -> b["_tfx"] = {kind, value, gap_full, caps, name} (unknown fx: graphic, value 1)"""
    if b.get("_tfx"):
        return b["_tfx"]
    try:
        name, look = resolve(b.get("fx"))
        s = EFFECTS[name]; o = dict(b, look=b.get("look") or look)
        info = {"name": name, "kind": s.kind_of(o), "value": s.value, "gap_full": s.gap_full, "caps": s.caps_of(o), "heavy": s.heavy}
    except KeyError:
        info = {"name": str(b.get("fx")), "kind": "graphic", "value": 1, "gap_full": False, "caps": "keep", "heavy": False}
    b["_tfx"] = info
    return info


def is_footage(b):
    """a talkfx camera move / grade counts as footage (like a punch-in), not as a graphic"""
    return b.get("type") == "talkfx" and annotate(b)["kind"] in ("camera", "grade")


# ================================================================ brand lint (selftest + lint)
BANNED_WORDS = ("instagram", "apple", "iphone", "ios", "claude", "anthropic", "chatgpt", "openai", "vibha", "tiktok", "macos")
BANNED_RGB = {(0, 149, 246), (0, 122, 255), (52, 199, 89), (217, 119, 87), (214, 41, 118)}
BANNED_HEX = ("0095f6", "007aff", "34c759", "d97757")


def brand_hits(text):
    t = str(text).lower()
    hits = [w for w in BANNED_WORDS if re.search(r"(?<![a-z])" + w + r"(?![a-z])", t)]
    hits += [h for h in BANNED_HEX if h in t]
    if re.search(r"(?<![\w.])@[a-z0-9_.]{3,}", t):
        hits.append("@handle")
    return hits
