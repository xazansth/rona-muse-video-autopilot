# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GTA kit (2026-11-08) - what every GTA 6 style template shares (Game Hype + library/style_pack/gta_*), built from the study of 6
winning GTA 6 uploads (research/gta_anim_study_1108/REPORT.md on the owner's PC: the "Prerequisite" block, #3 game tag, section 3).

HOLD - an overlay that stays on through cuts (the winners keep meters / HUDs / lists / stamps up while the footage cuts underneath:
q1M leaves 0.3-0.8 s after a cut with a 0.1-0.2 s fade, 2J37's meters stay over 3-12 cuts, zFW's clue panel over 8 shots).
  A template opts in by having a `hold` parameter - when takes_hold(fn) says it is drawn for one (2026-11-15, bug mwelel3h: a member
  style's chapter card took hold=2.0 = its seconds on screen, got a Hold and `hold + 1.4` stopped every part that held one): a template
  the tool ships (studio/, library/style_pack/ - also behind a wrapper or as a member's copy of one; a wrapper is judged by what it
  wraps), one that sets fn.hold_span = True, or one that calls this module on it (K.hold(hold, t0, dur) - K a global, a local import
  or a helper's `K = _k()`). Any other `hold` reaches the template as the plan / its default
  gives it, with the old dur. For the ones that take it, hf_build resolves the plan's value (or the template's default - for a call
  that gives none, fn.hold_of(tp) when it has one: asked(), 2026-11-16) with span():
    hold "auto" / true = through every following cut into a PLAIN footage shot (no template, video / image with a file, not a framed
                         web / inset card, no overlays of its own); it stops at a card, another template, the end of the render part
                         (a part's page only has its own shots: a held overlay can never cross into another part) - the same stop
                         rule as gta_countdown_caption's run-on (run_on below, strict=False there)
    hold N             = through at most N more cuts (over at most N more shots)
    hold 0 / false / "off" / absent default = no hold: exactly the old call (the shot's length + 0.05 s)
  and calls the template with dur = until 0.4 s after the LAST cut it spans + a 0.15 s fade (never past the next cut that it may not
  cross), and hold = a Hold (falsy when it spans no cut). A Hold says: .cut = the template shot's own cut, .cuts = the cuts it stays on
  through, .foot = how long its own shot's layers last (to .cut exactly when held), .own = the old dur (its cut + 0.05 s), .out = when
  its exit fade starts, .end = t0 + dur, .ids = the shots it spans.
  The template draws its floating graphics for the whole dur, keeps everything that belongs to ITS shot (its copy of the shot's footage,
  a blurred bed, a wash / dim) to .foot / until_cut(), and exits with exit(): held = the 0.15 s fade, not held = off at its cut (as before).
  hf_build's safety net (keep_own) still stops a copy of the shot's own clip at the cut when a held template forgets it, and says so.
  hold_until() (2026-11-23, bug mwq3d8sq) is the same hold to a set moment, for ANY template: one whose items (a map's pins, a list's
  lines) land after its shot's end (studio/tplsync.py late) stays on over the next plain shot(s) until its last item has been seen.
WORDS - the voice-over's word timings (the project's / render part's words.json = page time): said() = the words spoken in a time window,
  when() = the time a word (or a row's first content words) is said, times() = one time per step in order, each on its word.
GAME TAGS - hf_build's plan "game_tags" layer (true by default in the 8 GTA styles): a small dark pill on EVERY shot whose picture is not
  GTA 6 (template gta_recap_gametag, in the host style's palette), never on top of a full-screen card. game_of() decides the game from
  sources.json; frame() lets a template say what it does to the shot's picture.

python tools/gta_hold_selftest.py tests all of it (with a real small page build)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, sys

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts")
# where the templates the tool ships are defined (takes_hold / shipped; a member's user_styles/ and an add-on's folder are not)
HOMES = tuple(os.path.normcase(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d)) + os.sep
              for d in ("studio", os.path.join("library", "style_pack")))
AFTER = 0.4        # a held overlay starts its exit this long after the last cut it spans (q1M: 0.3-0.8 s, 10+ exits measured)
FADE = 0.15        # ... and fades out in this long (q1M: 0.1-0.2 s)
MAX_N = 99


# ================================================================================================ HOLD
class Hold:
    """what hf_build resolved for a template's `hold` (falsy = it spans no cut: the old behaviour, dur = the shot's length + 0.05 s).
    Times are page times (seconds of the video / render part, the t0 the template got). room = the end of the last shot it spans
    (span() sets it; else its end): a template whose words still run when its hold ends (the GTA UI tier list's late items,
    2026-11-23) may stay on to there - never past it (the next shot is not a plain one, or another part's)"""
    __slots__ = ("t0", "cut", "cuts", "end", "fade", "ids", "room")

    def __init__(self, t0, cut, cuts=(), end=None, fade=FADE, ids=(), room=None):
        self.t0, self.cut = float(t0), float(cut)
        self.cuts = [float(c) for c in cuts]
        self.fade = float(fade)
        self.end = float(end) if (end is not None and self.cuts) else self.cut + 0.05
        self.ids = list(ids)
        self.room = max(self.end, float(room)) if (room is not None and self.cuts) else self.end

    def __bool__(self):
        return bool(self.cuts)

    @property
    def n(self):
        """how many cuts it stays on through"""
        return len(self.cuts)

    @property
    def last(self):
        """the last cut it spans (None when not held)"""
        return self.cuts[-1] if self.cuts else None

    @property
    def out(self):
        """when its exit starts: 0.4 s after the last cut it spans (held), its own cut (not held)"""
        return self.end - self.fade if self.cuts else self.cut

    @property
    def own(self):
        """the duration the template had without hold (until its own cut + 0.05 s) - for timings that must stay as they were"""
        return self.cut + 0.05 - self.t0

    @property
    def foot(self):
        """the duration of everything that belongs to the template's OWN shot (its copy of the footage, a blurred bed, a wash / dim):
        held = exactly to its cut (not one frame over the shots it spans), not held = the old dur (the template ends there anyway)"""
        return self.cut - self.t0 if self.cuts else self.own

    @property
    def dur(self):
        return self.end - self.t0

    def __repr__(self):
        return (f"Hold(t0={self.t0:.2f}, cut={self.cut:.2f}, cuts={[round(c, 2) for c in self.cuts]}, end={self.end:.2f}, ids={self.ids})"
                if self.cuts else f"Hold(not held, cut={self.cut:.2f})")

    @classmethod
    def demo(cls, t0, cuts, limit=None, after=AFTER, fade=FADE):
        """a Hold for a demo reel (no plan): the template starts at t0, its shot cuts at cuts[0], the footage cuts again at cuts[1:];
        limit = the next cut it may not cross. Pass it as hold= and dur=h.dur, the way hf_build does."""
        cuts = [float(c) for c in cuts]
        end = cuts[-1] + after + fade
        if limit is not None:
            end = min(end, float(limit))
        return cls(t0, cuts[0], cuts, end, fade, room=limit)


def hold(value, t0, dur):
    """the Hold a template works with: hf_build passes one; anything else (the default "auto", a number, a demo call) = not held -
    its own cut at t0 + dur - 0.05 (the old convention: hf_build calls templates with the shot's length + 0.05 s)"""
    if isinstance(value, Hold):
        return value
    return Hold(t0, float(t0) + float(dur) - 0.05)


def parse(value):
    """a plan's hold value -> None (no hold) | "auto" | N (cuts)"""
    if isinstance(value, Hold):
        return "auto" if value else None
    if value is True:
        return "auto"
    if value is None or value is False:
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return min(n, MAX_N) if n > 0 else None
    v = str(value).strip().lower()
    if v in ("auto", "true", "yes", "on", "all", "run"):
        return "auto"
    try:
        n = int(float(v))
    except ValueError:
        return None
    return min(n, MAX_N) if n > 0 else None


def asked(fn, tp, params):
    """the hold a plan's call of fn asks for (hf_build and stillmotion.held_text pass it to span / parse): the call's own "hold"; else
    fn.hold_of(tp) when fn has one - 2026-11-16 (the phase 2 landing review fixes 2): a Reaper kit device whose call parks it ("exit":
    "park:<corner>") stays on whatever it was filed with (studio/reapkit.py); else the template's default (None: it has none)"""
    if "hold" in tp:
        return tp["hold"]
    f = getattr(fn, "hold_of", None)
    if callable(f):
        return f(tp)
    hv = params["hold"].default
    return None if hv is params["hold"].empty else hv


def _chain(fn):
    """fn, the functions it wraps (__wrapped__: functools.wraps' - Animation Builder's recorders, Rona Studio preview's _rec - and, since
    2026-11-15, an Animation Builder / a reaped style's borrowed wrapper's link to its source) and the catalog template a member's NICHE
    MATCH copy calls (fn._catalog_fn: user_styles._link_catalog) - each once, at most 12"""
    todo, seen, out = [fn], set(), []
    while todo and len(out) < 12:
        f = todo.pop(0)
        if f is None or id(f) in seen:
            continue
        seen.add(id(f)); out.append(f)
        todo += [getattr(f, "__wrapped__", None), getattr(f, "_catalog_fn", None)]
    return out


def _wrapper(f):
    """a wrapper around another template, not one of its own: functools.wraps' (__wrapped__: Animation Builder's Save check recorder,
    Rona Studio preview's _rec), Animation Builder's (_ab_wrapper) and a reaped style's borrowed one (_reap_borrowed). Their code is in
    studio/ whatever they wrap (2026-11-15 review: an Animation Builder pick of a member's OWN chapter card counted as shipped - its
    numeric hold got a Hold, the card was skipped - and its versus card's a / b names were taken for pictures)"""
    return getattr(f, "__wrapped__", None) is not None or bool(getattr(f, "_ab_wrapper", False) or getattr(f, "_reap_borrowed", None))


def shipped(fn):
    """a template the tool ships: defined under studio/ or library/style_pack/, also behind a wrapper or as a member's copy of one
    (_chain) - never a member's own (user_styles/) or an add-on's (2026-11-15). Judged on the templates themselves, never on a
    wrapper's own code (_wrapper - 2026-11-15 review)"""
    for f in _chain(fn):
        if _wrapper(f):
            continue
        code = getattr(f, "__code__", None)
        if code is not None and code.co_filename and os.path.normcase(os.path.abspath(code.co_filename)).startswith(HOMES):
            return True
    return False


def _imports_me(names):
    """a code object's names import this module (`from studio import gtakit as K`, `import studio.gtakit`)"""
    return any(n == "gtakit" or n.endswith(".gtakit") for n in names)


def _calls_hold(f):
    """f's own code reads `hold` off this module (K.hold(hold, t0, dur)) - K a module global, imported inside it (gta_doc / gh_stamp)
    or what a helper of its module returns (every GTA pack's `K = _k()`: _k's own code imports this module). 2026-11-15 review: only
    the first counted, so a member's copy of a pack template's body (NICHE MATCH "replacing a body") lost its Hold"""
    code, g = getattr(f, "__code__", None), getattr(f, "__globals__", None)
    if code is None or "hold" not in code.co_names:
        return False
    if _imports_me(code.co_names):
        return True
    me = sys.modules.get(__name__)
    for n in code.co_names:
        v = g.get(n) if isinstance(g, dict) else None
        if v is not None and (v is me or _imports_me(getattr(getattr(v, "__code__", None), "co_names", ()))):
            return True
    return False


def takes_hold(fn):
    """does hf_build give this template a Hold for its `hold` parameter? (2026-11-15, bug mwelel3h: a member style's chapter card
    (ctx, t0, dur, num, title, bg=None, hold=2.0) - hold = its seconds on screen - got one and every part that held it stopped on
    `hold + 1.4`; a default that is a number is no sign: gh_stamp / gta_reveal_cards take hold=0 and need the Hold.)
    fn.hold_span (on it, or on what it wraps / copies) wins: True = drawn for a Hold, False = its hold is its own number. Else True
    for a template the tool ships (shipped: the 14 GTA / Teal Dossier / Game Hype ones) and for one that calls this module on it
    (_calls_hold: 'hold' read off gtakit in its code, however it reached gtakit); else False - hf_build passes its hold as the plan /
    its default gives it and calls it with the old dur (the shot's length + 0.05 s), exactly as before holds came in (a024b3b). A
    wrapper is judged by what it wraps (2026-11-15 review)."""
    chain = _chain(fn)
    for f in chain:
        v = getattr(f, "hold_span", None)
        if v is not None:
            return bool(v)
    if shipped(fn):
        return True
    return any(_calls_hold(f) for f in chain if not _wrapper(f))


def plain(shot, entry, strict=True):
    """a PLAIN footage shot a held overlay may stay on over: no template, a video / image with a file. strict (hold) also stops at a
    framed card (a web page / portrait inset: hf_build draws it as a card on a backdrop) and at a shot with overlays of its own (lower
    thirds, stats: they would sit under it); strict=False = exactly gta_countdown_caption's run-on rule"""
    e = entry or {}
    if shot.get("template") or shot.get("kind") not in ("video", "image") or not e.get("file"):
        return False
    if not strict:
        return True
    if e.get("kind") != "video" and (shot.get("layout") or ("inset" if e.get("platform") == "web" or e.get("portrait") else "full")) == "inset":
        return False
    if e.get("platform") == "web":
        return False
    return not any(isinstance(o, dict) and o.get("type") != "icon" for o in (shot.get("overlays") or []))


def span(shots, k, value, reg=None, t0=None, after=AFTER, fade=FADE, most=None):
    """hf_build's hold rule for the template of shots[k] (shots = THIS page's shots with "start" / "end" set: one render part's) ->
    a Hold. value = the plan's hold ("auto" / N / 0 ...); after / fade = the exit (a template may set fn.hold_after); most = at most
    this many seconds on screen from t0 (fn.hold_max, e.g. a like / subscribe micro-graphic)"""
    s = shots[k]
    cut = float(s["end"])
    t0 = float(s["start"]) if t0 is None else float(t0)
    mode = parse(value)
    if mode is None:
        return Hold(t0, cut)
    reg = reg or {}
    cuts, ids, j = [], [], k + 1
    while j < len(shots):
        x = shots[j]
        if mode != "auto" and len(cuts) >= mode:
            break
        if not plain(x, reg.get(str(x.get("id")))):
            break
        c = float(x["start"])
        if most is not None and c + after + fade - t0 > float(most) + 1e-6:
            break
        cuts.append(c); ids.append(x.get("id")); j += 1
    if not cuts:
        return Hold(t0, cut)
    last = shots[j - 1]                                   # (its OWN cut: hf_build's no-footage hold stretches a holder's "end" over
    e = last.get("_own_end", last.get("end"))             #  the shot it holds - a parked card ran on over that shot's title; no text
    limit = float(e if e is not None else cuts[-1] + after + fade)   # cards round 6)
    return Hold(t0, cut, cuts, min(cuts[-1] + after + fade, limit), fade, ids, room=limit)


def hold_until(shots, k, until, reg=None, t0=None, fade=FADE, most=None):
    """a Hold that keeps the template of shots[k] on screen until page time `until` - where its last item (a map's pin, a list's
    line) has been seen (2026-11-23, bug mwq3d8sq: a War Tech map's JORDAN / QATAR / KUWAIT / UAE / OMAN were said over the next
    shot and came after the map was gone): through every cut before `until` into a PLAIN footage shot (span's rule: never over a
    card, another template, a shot with overlays of its own, into another render part), its fade ending at `until` - mid-shot, or
    at the cut into the first shot it may not stay on over. most = at most this many seconds on screen from t0 (fn.hold_max).
    Falsy when its own shot reaches `until` or the shot after it is no plain one (hf_build then names what never shows)"""
    s = shots[k]
    cut = float(s["end"])
    t0 = float(s["start"]) if t0 is None else float(t0)
    until = float(until) if most is None else min(float(until), t0 + float(most))
    if until <= cut + 0.05:
        return Hold(t0, cut)
    reg = reg or {}
    cuts, ids, j = [], [], k + 1
    while j < len(shots) and float(shots[j]["start"]) < until and plain(shots[j], reg.get(str(shots[j].get("id")))):
        cuts.append(float(shots[j]["start"])); ids.append(shots[j].get("id")); j += 1
    if not cuts:
        return Hold(t0, cut)
    last = shots[j - 1]                                   # (its OWN cut - no text cards' rule, as span: War Tech round 2)
    end = last.get("_own_end", last.get("end"))
    return Hold(t0, cut, cuts, min(until, float(end)) if end is not None else until, fade, ids)


def exit(ctx, sel, h, t0, dur):
    """a template's exit: held = a 0.15 s fade ending at t0 + dur (0.4 s after the last cut it spans); not held = off at its own cut,
    exactly the old `tl.set(opacity 0)` at t0 + dur - 0.05 (nothing of it over the next shot)"""
    h = h if isinstance(h, Hold) else None
    if h:
        ctx.js.append(f'tl.to("{sel}",{{opacity:0,duration:{h.fade:.2f},ease:"power1.in"}},{t0 + dur - h.fade:.3f});'
                      f'tl.set("{sel}",{{opacity:0}},{t0 + dur - 0.01:.3f});')
    else:
        ctx.js.append(f'tl.set("{sel}",{{opacity:0}},{t0 + dur - 0.05:.3f});')


def until_cut(ctx, sel, h):
    """the template's layers that belong to ITS shot (its copy of the footage, a blurred bed, a wash / dim) end at its own cut when it
    is held, so the shots it spans show their own footage (not held: nothing to do - the template ends there anyway)"""
    if isinstance(h, Hold) and h:
        ctx.js.append(f'tl.set("{sel}",{{opacity:0}},{h.cut:.3f});')


def keep_own(els, n0, file, h):
    """hf_build's safety net after a held template: every timed copy of the template shot's own clip (ctx.media names it
    mm<N>_<file name>) in els[n0:] that still plays after its cut stops there (data-duration cut), so the shots it spans keep their own
    footage; a copy with no timing of its own but an id is hidden at the cut. A tag marked data-hold="keep" is left alone (a picture
    card that is meant to float). -> ([what was fixed], [timeline lines to add]) - hf_build prints the first (the template should keep
    its own footage to h.foot) and adds the second to the page"""
    if not file or not h:
        return [], []
    stem = os.path.splitext(os.path.basename(file))[0].replace(" ", "_")
    src = re.compile(r'src="media/mm\d+_' + re.escape(stem) + r'\.\w+"')
    fixed, extra = [], []
    for i in range(n0, len(els)):
        e = els[i]
        if "<video" not in e or not src.search(e):
            continue

        def fix(m):
            tag = m.group(0)
            if not src.search(tag) or 'data-hold="keep"' in tag:
                return tag
            ds, dd = re.search(r'data-start="([\d.]+)"', tag), re.search(r'data-duration="([\d.]+)"', tag)
            vid = re.search(r'\bid="([^"]+)"', tag)
            if ds and dd:
                a, d = float(ds.group(1)), float(dd.group(1))
                if a + d > h.cut + 0.01:
                    nd = max(0.04, h.cut - a)
                    fixed.append(f"{vid.group(1) if vid else 'a clip'} {a + d:.2f}->{a + nd:.2f}s")
                    return tag.replace(dd.group(0), f'data-duration="{nd:.3f}"', 1)
                return tag
            if vid:
                extra.append(f'tl.set("#{vid.group(1)}",{{opacity:0}},{h.cut:.3f});')
                fixed.append(f"{vid.group(1)} hidden at {h.cut:.2f}s")
            else:
                fixed.append("an untimed copy without an id (NOT stopped)")
            return tag
        els[i] = re.sub(r"<video\b[^>]*>", fix, e)
    return fixed, extra


def run_on(ctx, t0, dur):
    """gta_countdown_caption's run-on (moved here unchanged on 2026-11-08): the caption keeps running over the plain footage shots right
    after its own one that carry no template (the planner's long shots are split into pieces and only the first piece keeps its
    template) -> its duration to the end of that run. Stops at a card, a shot without footage, a shot with its own template, or a jump in
    time (another render part). It reads the plan of the project / part the page is built for."""
    root = project(ctx)
    shots = sorted((_jload(os.path.join(root, "plan.json")) or {}).get("shots") or [], key=lambda x: float(x.get("start") or 0))
    reg = _jload(os.path.join(root, "sources.json")) or {}
    if not shots:
        return dur
    starts = [0.0] + [float(x.get("start") or 0) for x in shots[1:]]
    k = next((i for i, a in enumerate(starts) if abs(a - t0) < 0.03), None)
    if k is None or (k + 1 < len(starts) and abs(starts[k + 1] - (t0 + dur - 0.05)) > 0.06):
        return dur                                        # not the shot hf_build placed it on (it passes the shot's length + 0.05)
    end = t0 + dur
    for j in range(k + 1, len(shots)):
        x = shots[j]
        if not plain(x, reg.get(str(x.get("id"))), strict=False):
            break
        if j + 1 < len(starts):
            end = starts[j + 1] + 0.05
        else:
            wd = _jload(os.path.join(root, "words.json")) or {}
            end = max(end, float(wd.get("duration") or 0) + 0.4 + 0.05)
    return end - t0


# ================================================================================================ WORDS (the voice-over's timings)
STOP = set("a an the of to and or in on at for with from by is it its it's this that these those be are was were you your we our "
           "they them their he she his her i me my so but if as just not no yes all any can will do did does have has had been get "
           "got there here than then also into out up down over very more most some one".split())     # gta_countdown's own list
NUMW = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                         "fifteen sixteen seventeen eighteen nineteen twenty".split())}
NUMW.update({w: f"{i + 1}" for i, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth".split())})
_CACHE = {}


def _jload(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def project(ctx):
    """the project / render part folder a page is built for (ctx.hf = <it>/hf)"""
    return os.path.dirname(os.path.abspath(ctx.hf))


def six_video(ctx):
    """may this page's game chips name GTA 6? studio.gta6.six_video on the page's MAIN project (a render part <slug>_pN reads
    <slug>); a demo / preview / test page with no project of its own keeps the chips as before - and a chip never fails a render"""
    main = re.sub(r"_p\d+$", "", project(ctx))
    try:
        from studio import gta6 as G
        if os.path.normcase(os.path.dirname(main)) != os.path.normcase(os.path.join(G.ROOT, "projects")) \
                or not os.path.isfile(os.path.join(main, "plan.json")):
            return True
        return G.six_video(*G._lines(os.path.basename(main)))
    except (Exception, SystemExit):                     # noqa: BLE001
        return True


def no_six(ctx, *texts):
    """texts with every one naming GTA 6 blanked ("" = no chip) when the page's video is not about GTA 6"""
    from studio import gta6 as G
    return texts if six_video(ctx) else tuple("" if G.SIX_NAME_RE.search(str(t or "")) else t for t in texts)


def norm(w):
    """a word as the matcher compares it: lower case, letters / digits / apostrophes only ("Rockstar's," -> "rockstar's")"""
    return re.sub(r"[^a-z0-9']+", "", str(w).lower().replace("’", "'"))


def words(ctx):
    """[(word, start, end)] of the whole page's voice-over (words.json of its project / part, cached); [] without one (a demo)"""
    p = os.path.join(project(ctx), "words.json")
    try:
        st = os.stat(p)
    except OSError:
        return []
    key = (st.st_mtime_ns, st.st_size)
    if _CACHE.get(p, (None,))[0] != key:
        out = []
        for w in (_jload(p) or {}).get("words") or []:
            try:
                s = float(w["s"])
            except (KeyError, TypeError, ValueError):
                continue
            if str(w.get("w", "")).strip():
                out.append((str(w["w"]).strip(), s, float(w.get("e", s + 0.3))))
        _CACHE[p] = (key, out)
    return list(_CACHE[p][1])


def said(ctx, t0, dur):
    """[(word, start, end)] the narrator says during this template (t0 - 0.06 <= start < t0 + dur - 0.12, page time = voice time);
    [] when the page has no words.json (the demo, the planner's dry run). A held template's dur includes the shots it spans."""
    return [w for w in words(ctx) if t0 - 0.06 <= w[1] < t0 + dur - 0.12]


def _keys(text):
    ks = [norm(x) for x in str(text).split()]
    return [k for k in ks if k and k not in STOP][:2] or [k for k in ks if k][:1]


def _same(a, b):
    """a said word = a wanted one: the same word, the same number (6 = six, 6th = sixth), a plural / longer form ("witnesses" for
    "witness", 5+ letters), Rockstar's = Rockstar"""
    if a == b:
        return True
    a, b = re.sub(r"'s$", "", a), re.sub(r"'s$", "", b)
    if a == b:
        return True
    na, nb = NUMW.get(a, re.sub(r"(st|nd|rd|th)$", "", a) if re.fullmatch(r"\d+(st|nd|rd|th)", a) else a), \
        NUMW.get(b, re.sub(r"(st|nd|rd|th)$", "", b) if re.fullmatch(r"\d+(st|nd|rd|th)", b) else b)
    if na == nb:
        return True
    return min(len(a), len(b)) >= 5 and (a.startswith(b) or b.startswith(a))


def first_said(ws, text, after, loose=False):
    """when the narrator says `text` in ws ([(word, start, end)], e.g. said()): the first of its first two content words said after
    `after` (+ 0.05 s); None = not said. loose=False = exactly gta_countdown's row matcher; loose=True also takes numbers written either
    way, plurals and longer forms (_same)"""
    keys = _keys(text)
    for w, s, _e in ws:
        if s > after + 0.05:
            n = norm(w)
            if n in keys or (loose and any(_same(n, k) for k in keys)):
                return s
    return None


def when(ctx, text, t0, dur, after=None, ws=None):
    """the time (page time) the narrator says `text` - a word ("camera"), a number ("6", "sixth") or a row ("change clothes": its first
    content words) - inside this template (t0 .. t0 + dur), the first time after `after`; None = not said there (use your own fallback)"""
    ws = said(ctx, t0, dur) if ws is None else ws
    return first_said(ws, text, -1e9 if after is None else after, loose=True)


def times(ctx, keys, t0, dur, first=None, last=None, gap=0.26, lead=0.0, ws=None):
    """one time per step, in order, each ON its word: keys = the words the steps land on (None / "" = no word: spread). A step whose
    word is not said between first (default t0 + 0.3) and last (default t0 + dur - 0.95, so the last one still holds) is spread
    evenly between them; never closer than `gap` to the step before; lead = start that much before the word (an entrance that peaks
    on it). gta_countdown_list's rows work this way."""
    ws = said(ctx, t0, dur) if ws is None else ws
    keys = list(keys or [])
    r0 = t0 + 0.3 if first is None else float(first)
    end = max(r0, t0 + dur - 0.95) if last is None else max(r0, float(last))
    step = min(0.62, max(0.22, (end - r0) / max(1, len(keys))))
    out, prev = [], r0 - 0.3
    for k, key in enumerate(keys):
        t = first_said(ws, key, prev, loose=True) if key else None
        t = t - lead if t is not None and r0 - 0.05 <= t - lead <= end else r0 + k * step
        t = max(t, prev + gap)
        out.append(round(t, 3)); prev = t
    return out


def even(text, t0, dur, lead=0.15, share=0.7, step_max=0.27):
    """[(word, start, end)] for a written line with no voice to read: its words spread over the first part of the template"""
    ws = str(text or "").split()
    if not ws:
        return []
    step = min(step_max, max(0.08, (dur * share - lead) / len(ws)))
    return [(w, t0 + lead + k * step, t0 + lead + (k + 1) * step) for k, w in enumerate(ws)]


# ================================================================================================ GAME TAGS
# What a template does to its shot's picture (the game tag layer reads it): CARD = a full-screen card (no tag on that shot), PICTURE =
# the shot's own picture as a card (tagged), OVER = drawn on the shot's footage (tagged), LABEL = it already names the game (no 2nd
# label). A template says it itself with frame(ctx, ...) during its call; else this table (the templates of 2026-11-08 + the ones the
# study plans), else a name guess (CARD_RX), else OVER.
CARD, PICTURE, OVER, LABEL = "card", "picture", "overlay", "label"


def _recap_credit(over):
    return lambda tp: LABEL if str(tp.get("credit") or "").strip() else over


FRAMES = {
    # Game Hype (studio/motion_gamehype.py)
    "gh_article": CARD, "gh_bars": CARD, "gh_chapter": CARD, "gh_countdown": CARD, "gh_legend": CARD, "gh_map": CARD, "gh_post": CARD,
    "gh_spot": CARD, "gh_title": CARD, "gh_pip": PICTURE, "gh_arrow": OVER, "gh_source": OVER, "gh_stamp": OVER, "gh_zoom": OVER,
    "polaroid": PICTURE,
    # Sunset Countdown
    "gta_countdown_count": CARD, "gta_countdown_entry": CARD, "gta_countdown_versus": LABEL, "gta_countdown_tracker": CARD,
    "gta_countdown_quote": CARD, "gta_countdown_caption": OVER, "gta_countdown_list": OVER,
    "gta_countdown_deck": lambda tp: OVER if str(tp.get("mode") or "deck").lower() == "line" else CARD,   # (line: over the footage)
    "gta_countdown_zoom": OVER, "gta_countdown_ring": OVER, "gta_countdown_cta": OVER,
    # Neon Atlas
    "gta_atlas_bars": CARD, "gta_atlas_callouts": CARD, "gta_atlas_card": CARD, "gta_atlas_scan": CARD, "gta_atlas_zones": CARD,
    "gta_atlas_zoom": CARD, "gta_atlas_radar": CARD, "gta_atlas_gamecard": OVER, "gta_atlas_headline": OVER, "gta_atlas_region": OVER,
    # Sunset Syllabus
    "gta_guide_chapter": CARD, "gta_guide_punch": CARD, "gta_guide_quote": CARD, "gta_guide_stat": CARD,
    "gta_guide_card": PICTURE, "gta_guide_caption": OVER, "gta_guide_road": OVER, "gta_guide_tags": OVER, "gta_guide_flow": OVER,
    "gta_guide_progress": {"kind": OVER, "corner": "tl"},                       # it sits top-right: the tag goes top-left
    # the game systems (2026-11-08) declare it themselves (frame()); the table gives the same answer: drawn on the shot's (blurred)
    # footage, so tagged - top-left when they use the top-right corner (the HUD / phone on the right, a meter chip, a gauge on top)
    "gta_guide_wanted": lambda tp: {"kind": OVER, "corner": None if str(tp.get("side") or "right").strip().lower().startswith("l") else "tl"},
    "gta_guide_phone": lambda tp: {"kind": OVER, "corner": None if str(tp.get("side") or "right").strip().lower().startswith("l") else "tl"},
    "gta_guide_meter": lambda tp: {"kind": OVER, "corner": "tl" if str(tp.get("pos") or "top").strip().lower() == "chip" or (
        str(tp.get("kind") or "scale").strip().lower() == "gauge" and str(tp.get("pos") or "top").strip().lower() == "top") else None},
    # Reveal Radar
    "gta_reveal_figure": CARD, "gta_reveal_posts": CARD, "gta_reveal_proof": CARD, "gta_reveal_source": CARD, "gta_reveal_cards": CARD,
    "gta_reveal_recreate": CARD, "gta_reveal_flash": OVER, "gta_reveal_headline": OVER, "gta_reveal_ring": OVER,
    "gta_reveal_screen": lambda tp: {"kind": PICTURE, "corner": None if (str(tp.get("device") or "tv").strip().lower() == "phone" or not (
        str(tp.get("tag", "AS AIRED") or "").strip() or str(tp.get("label") or "").strip())) else "tl"},   # its TV's "AS AIRED" tag
    #                                     sits top-right (right 304, top 52): the game tag goes top-left (a phone's tag is lower: it stays)
    # Paper Trail
    "gta_doc_bars": CARD, "gta_doc_clip": CARD, "gta_doc_date": CARD, "gta_doc_number": CARD, "gta_doc_quote": CARD,
    "gta_doc_timeline": CARD, "gta_doc_frame": PICTURE, "gta_doc_stamp": OVER, "gta_doc_year": OVER,
    # Saga Rewind (its caption / character / strip carry the game credit when they get "credit")
    "gta_recap_eras": CARD, "gta_recap_shelf": CARD, "gta_recap_split": CARD, "gta_recap_title": CARD,
    "gta_recap_source": LABEL, "gta_recap_gametag": LABEL,
    "gta_recap_caption": _recap_credit(OVER), "gta_recap_character": _recap_credit(OVER),
    "gta_recap_timeline": lambda tp: (LABEL if str(tp.get("credit") or "").strip() else
                                      {"kind": OVER, "top": 126} if str(tp.get("mode") or "full").lower() == "strip" else CARD),
    "gta_recap_coldopen": lambda tp: {"kind": OVER, "top": 160} if tp.get("bars", True) not in (False, "false", 0) else OVER,
}
CARD_RX = re.compile(r"chapter|title|intro|outro|end_?card|count|tracker|quote|stat|bars|post|article|source|shelf|eras|timeline|proof|"
                     r"split|versus|deck|cards|radar|recreate|phone|_map|map_|stage|cover|teaser|item_card|rank|entry|number|card", re.I)


def _as_frame(v):
    if isinstance(v, dict):
        return {"kind": v.get("kind", OVER), "until": v.get("until"), "corner": v.get("corner"), "top": v.get("top")}
    return {"kind": v or OVER, "until": None, "corner": None, "top": None}


def frame_of(typ, tp=None):
    """the table's answer for a template type (+ its params) -> {kind, until, corner, top}; a member's wrapped copy of a catalog
    template ("mystyle_gta_countdown_entry") finds its catalog name inside its own"""
    typ = str(typ or "")
    key = typ if typ in FRAMES else max((n for n in FRAMES if n in typ), key=len, default=None)
    if key is None:
        return _as_frame(CARD if CARD_RX.search(typ) else OVER)
    v = FRAMES[key]
    return _as_frame(v(dict(tp or {})) if callable(v) else v)


def frame(ctx, kind=OVER, until=None, corner=None, top=None):
    """called BY a template during its call: what it does to its shot's picture (the game tag layer reads it):
      frame(ctx, "card")              a full-screen card: no game tag on this shot
      frame(ctx, "card", until=t)     a card that uncovers the shot's footage at t (an entry card whose tint wipes off): the tag from t
      frame(ctx, "label")             it names the game itself (its own tag / credit): no second label
      frame(ctx, "picture")           the shot's own picture as a card: tagged
      frame(ctx, "overlay", corner="tl", top=160)   on the footage, and the tag must move (it uses the top-right itself)"""
    ctx._gk_frame = {"kind": kind, "until": until, "corner": corner, "top": top}


# where the game tag sits (gta_recap_gametag: 96 px in from the side, top 56, 40 px tall, ~300-520 px long - "GTA 5 · ROCKSTAR GAMES"
# 316, "SAN ANDREAS · 2004 · ROCKSTAR GAMES" 502) + a margin: a template that draws into that spot moves the tag (tag_corner)
TAG_W, TAG_Y1 = 520, 110
TAG_ZONES = {"tr": (1920 - 96 - TAG_W, 0, 1920, TAG_Y1), "tl": (0, 0, 96 + TAG_W, TAG_Y1)}


def rot_box(cx, cy, w, h, angle=0.0):
    """the frame box (x0, y0, x1, y1) a w x h rectangle centred on (cx, cy) and turned by `angle` degrees takes"""
    try:
        a = math.radians(abs(float(angle or 0)))
    except (TypeError, ValueError):
        a = 0.0
    hx = w / 2 * math.cos(a) + h / 2 * math.sin(a)
    hy = w / 2 * math.sin(a) + h / 2 * math.cos(a)
    return (cx - hx, cy - hy, cx + hx, cy + hy)


def _overlap(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def tag_corner(*boxes):
    """the corner the game tag takes on a shot whose template draws into these frame boxes ((x0, y0, x1, y1) px): "tl" when they
    reach the tag's top-right spot and leave the top-left one freer, else None (the tag stays where the plan puts it)"""
    bs = [b for b in boxes if b]
    tr = sum(_overlap(b, TAG_ZONES["tr"]) for b in bs)
    if tr <= 0:
        return None
    return "tl" if sum(_overlap(b, TAG_ZONES["tl"]) for b in bs) < tr else None


_TTF = {}


def text_w(text, px, face, ls=0.0):
    """the width (px) one line of `text` takes in a font file of library/fonts at `px` (letter-spacing `ls` em after every letter,
    the way Chrome draws it) - measured with PIL; 0.62 em a letter when the font cannot be read"""
    t = str(text if text is not None else "")
    try:
        px, ls = float(px), float(ls or 0)
    except (TypeError, ValueError):
        px, ls = 20.0, 0.0
    try:
        f = _TTF.get(face)
        if f is None:
            from PIL import ImageFont
            f = _TTF[face] = ImageFont.truetype(os.path.join(FONTS, face), 200)
        return f.getlength(t) * px / 200 + ls * px * len(t)
    except Exception:                                        # noqa: BLE001 - a width estimate, never a failed render
        return len(t) * px * (0.62 + ls)


def begin(ctx):
    """hf_build, before a template call: no declaration yet"""
    ctx._gk_frame = None


def declared(ctx, typ, tp=None):
    """hf_build, after a template call: what the template declared, else the table"""
    f = getattr(ctx, "_gk_frame", None)
    return _as_frame(f) if f else frame_of(typ, tp)


GAME_KEYS = {"gta5": "GTA 5", "gtav": "GTA 5", "v": "GTA 5", "5": "GTA 5", "online": "GTA ONLINE", "gtaonline": "GTA ONLINE",
             "sa": "SAN ANDREAS · 2004", "sanandreas": "SAN ANDREAS · 2004", "gtasa": "SAN ANDREAS · 2004",
             "iv": "GTA IV · 2008", "4": "GTA IV · 2008", "gta4": "GTA IV · 2008", "gtaiv": "GTA IV · 2008",
             "iii": "GTA III · 2001", "gta3": "GTA III · 2001", "gtaiii": "GTA III · 2001", "vc": "VICE CITY · 2002",
             "vicecity": "VICE CITY · 2002", "rdr2": "RDR2", "rdr": "RED DEAD REDEMPTION · 2010",
             "gta6": "GTA 6", "gtavi": "GTA 6", "vi": "GTA 6", "6": "GTA 6", "fan": "FAN PROJECT",
             "gta1": "GTA · 1997", "gta2": "GTA 2 · 1999", "london": "GTA LONDON · 1999", "gtalondon": "GTA LONDON · 1999",
             "advance": "GTA ADVANCE · 2004", "gtaadvance": "GTA ADVANCE · 2004", "trilogy": "THE TRILOGY · 2021",
             "gtatrilogy": "THE TRILOGY · 2021", "definitiveedition": "THE TRILOGY · 2021", "vcs": "VICE CITY STORIES · 2006",
             "lcs": "LIBERTY CITY STORIES · 2005", "chinatownwars": "CHINATOWN WARS · 2009", "reddeadredemption2": "RDR2",
             "reddeadredemption": "RED DEAD REDEMPTION · 2010", "reddeadonline": "RED DEAD ONLINE", "rdo": "RED DEAD ONLINE"}
GAME_LABELS = [   # (pattern, label) - the first that matches names the game (order matters: Online before V, Stories before cities)
    (r"\bgta\s*online\b|grand theft auto\s*online", "GTA ONLINE"),
    (r"\bgta\s*(?:v|5|five)\b|\bgtav\b|grand theft auto\s*:?\s*(?:v|5|five)\b|los santos|blaine county|michael de santa|"
     r"franklin clinton|trevor philips", "GTA 5"),
    # the 2021 remaster of III / Vice City / San Andreas, the 2D era and the handhelds (2026-11-08: Saga Rewind's credits come from
    # these tags - "Grand Theft Auto (1997)", "GTA London 1961", "Grand Theft Auto Advance" named no game before)
    (r"(?:\bgta\b|grand theft auto)[^\n]{0,40}?\btrilogy\b[^\n]{0,30}?definitive", "THE TRILOGY · 2021"),
    (r"(?:\bgta\b|grand theft auto)\s*[:\-–—]?\s*(?:the\s+)?trilogy\b", "GTA TRILOGY"),
    (r"(?:\bgta\b|grand theft auto)\s*[:\-–—]?\s*london\b|\blondon\s*19(?:61|69)\b", "GTA LONDON · 1999"),
    (r"(?:\bgta\b|grand theft auto)\s*[:\-–—]?\s*advance\b", "GTA ADVANCE · 2004"),
    (r"vice city stories", "VICE CITY STORIES · 2006"),
    (r"liberty city stories", "LIBERTY CITY STORIES · 2005"),
    (r"chinatown wars", "CHINATOWN WARS · 2009"),
    (r"san andreas|\bcj\b|carl johnson", "SAN ANDREAS · 2004"),
    (r"\bgta\s*(?:iv|4)\b|grand theft auto\s*:?\s*(?:iv|4)\b|niko bellic|lost and damned|ballad of gay tony", "GTA IV · 2008"),
    (r"\bgta\s*(?:iii|3)\b|grand theft auto\s*:?\s*(?:iii|3)\b", "GTA III · 2001"),
    (r"grand theft auto\s*:?\s*vice city\b|tommy vercetti", "VICE CITY · 2002"),
    (r"\bgta\s*2\b|grand theft auto\s*2\b", "GTA 2 · 1999"),
    (r"\bgta\s*1\b|grand theft auto\s*1\b|(?:\bgta\b|grand theft auto)[^\n]{0,40}?\b1997\b|\b1997\b[^\n]{0,40}?(?:\bgta\b|grand theft auto)",
     "GTA · 1997"),
    (r"red dead redemption\s*(?:2|ii)\b|\brdr\s*2\b|arthur morgan", "RDR2"),
    (r"red dead online", "RED DEAD ONLINE"),
    (r"red dead redemption", "RED DEAD REDEMPTION · 2010"),
]
HAND = ("hand-cut", "hand-picked", "template")
NEWS_RX = re.compile(r"\b(news|article|report|tweet|post|headline|interview)\b", re.I)    # gta6.place's news-line words: real-world proof
FAN_RX = re.compile(r"(?<![a-z])(mapping[- _]?project|fan[- _]?map|community[- _]?map|map[- _]?project|fan[- _]?made|fan[- _]?project)(?![a-z])",
                    re.I)   # a fan project's picture / clip (REPORT section 3: "GTA VI Mapping Project" names no fan word otherwise)


def label_of(text):
    """which game a title / query names -> None (none), "GTA 6" (GTA 6 only, studio.gta6.GTA6_RE), "BOTH" (GTA 6 and another one:
    undecided), or the other game's label ("GTA 5", "SAN ANDREAS · 2004", "RDR2" ... from GAME_LABELS; "OLDER GTA GAME" when
    studio.gta6.other_game() says it is another GTA the table cannot name)"""
    t = str(text or "")
    if not t.strip():
        return None
    from studio import gta6 as G
    six = bool(G.GTA6_RE.search(t))
    lab = next((lab for rx, lab in GAME_LABELS if re.search(rx, t, re.I)), None)   # (word-bounded: "Grand Theft Auto VI" is no V)
    if six:
        return "BOTH" if lab else "GTA 6"
    if lab:
        return lab
    return "OLDER GTA GAME" if G.other_game(t) else None      # another GTA the table cannot name ("Liberty City"): still not GTA 6


def _game_key(v):
    k = re.sub(r"[^a-z0-9]", "", str(v or "").lower())
    return GAME_KEYS.get(k) or GAME_KEYS.get(k.replace("grandtheftauto", "gta")) or (str(v).strip().upper() if str(v or "").strip() else None)


def _gameplay_game(gid):
    """the "game" a member's own recording was added with (meta.json; gta6 gameplay add --game ...) - None when it says nothing"""
    try:
        from studio import gta6 as G
        return (_jload(os.path.join(G.GP_D, gid, "meta.json")) or {}).get("game")
    except Exception:
        return None


def _rockstar(e):
    return bool(re.search(r"rockstar", str(e.get("channel") or ""), re.I) or re.search(r"rockstargames\.com", str(e.get("url") or ""), re.I))


def gameplay(entry):
    """a My-gameplay recording on this shot (the member's own capture or an opted-in creator's, cut in by gta6.place: sources.json
    "gta6": "gp_<rec>:<t>"): its HUD is the proof - hf_build shows it whole (a 1.2 % drift, never the 1.04-1.40 push: the GTA 5
    training video's push cropped the minimap + ability bar its line was about off shot 16); "hud": false on the entry = b-roll"""
    e = entry or {}
    return str(e.get("gta6") or "").startswith("gp_") and e.get("hud") is not False


PACK_RX = re.compile(r"(?!gp_)[A-Za-z0-9_-]+:\d+(\.\d+)?")


def pack_moment(entry):
    """(2026-11-16, bug mwjmxkk5) an OFFICIAL GTA 6 pack shot: sources.json "gta6": "<video>:<seconds>" (studio.gta6 place is its only
    writer; review fill copies, slice and render parts keep it) with a video that is not My gameplay / another creator's clip (gp_)"""
    return bool(PACK_RX.fullmatch(str((entry or {}).get("gta6") or "")))


def hud_whole(entry):
    """a shot whose HUD is the proof, kept whole by the renderer (the 1.2 % drift, never a push) and by the exports: My gameplay
    (gameplay()) or an official pack moment the pack tags HUD - by its OWN "hud": true on the entry (gta6.place, 2026-11-16: the
    Extended Look's minimap / money / stars), never by calling a pack moment gameplay (the member's own / a creator's recording)"""
    e = entry or {}
    return gameplay(e) or (pack_moment(e) and e.get("hud") is True)


# (2026-11-17, bug mwjmxkk5 follow-up 2) the official moment of every file pack_vf framed (its out=), in this process: {the file,
# normalised: {"gta6": "<video>:<t>"[, "hud": True]}} - app.reaper's preview copies it into its reel's sources.json, so hf_build gives a
# demo() reel's official clip / still the camera a member's video gives that moment (one push to 1.06; a HUD moment the 1.2 % drift),
# never the plain video camera's 1.40 punch-in (the first render of gta_atlas: x1.36-1.40 on its drive clip's last second)
PACK_CUTS = {}


def _cut_key(path):
    return os.path.normcase(os.path.abspath(str(path)))


def pack_cut(path):
    """(2026-11-17) the sources.json keys of the official moment pack_vf framed `path` for (out=) in this process: {"gta6":
    "<video>:<t>"} + "hud": True when the pack tags that moment HUD (gta6._pack_hud) - None for a file it never framed"""
    e = PACK_CUTS.get(_cut_key(path)) if path else None
    return dict(e) if e else None


def pack_vf(video, t, slow=1.0, still=False, blend=False, out=None):
    """(2026-11-17, bug mwjmxkk5 follow-up) the ffmpeg -vf for an official pack clip of library/gta6/pack/media/<video>.mp4 cut from
    `t` s (a shots.json time), framed exactly as studio.gta6.place frames that moment in a member's video: the shots.json moment
    holding t (gta6.moment: its lb / dark / text) -> gta6.pack_fit (the video's measured bars + PACK_INSIDE rows cut, then "hfill" =
    the whole picture full-width over its own blurred, darkened copy; "" = the 16:9 fill, which cuts nothing of a 16:9 file without
    bars; a card on black is never cut) -> rushes.entry_vf. A time no moment holds: the video's own measured bars (never a side cut
    of a letterboxed trailer). slow = played that many times slower (setpts=<slow>*PTS, BEFORE the fps / format tail; blend = its
    frames blended, studio.shorts.cut_shot's slow passes); still = a picture's filter (no fps / format, no slow-down). The 7 GTA 6
    styles' demo() reels cut every official clip with it (tools/gta6_selftest.py) - before, each cut its own: the bars by its own
    numbers, then scaled to cover 1920x1080 (Trailer 2's bench press lost its sides). out = the file this filter cuts (2026-11-17):
    its moment is recorded for the preview's camera (pack_cut) - the filter is the same"""
    from studio import gta6 as G, rushes as RU
    quiet = lambda *a, **k: None                          # noqa: E731
    ref = f"{video}:{float(t)}"
    m = G.moment(ref) or {"lb": list(G.pack_bars(video, say=quiet).get("bars") or [0, 0])[:2]}
    c = dict(m, src="pack", v=video, id=ref)
    crop, layout = G.pack_fit(c, quiet)
    if out:                                               # (2026-11-17) the moment this file shows: app.reaper's preview reads it
        PACK_CUTS[_cut_key(out)] = dict({"gta6": ref}, **({"hud": True} if G._pack_hud(c) else {}))
    vf = RU.entry_vf({"crop": crop, "layout": layout}, os.path.join(G.MEDIA_D, video + ".mp4"), still=still)
    sp = "" if still else (f",setpts={float(slow):g}*PTS" if float(slow) != 1.0 else "") + (",framerate=fps=30" if blend else "")
    if not sp:
        return vf
    return vf[:-len(RU._TAIL)] + sp + RU._TAIL if vf.endswith(RU._TAIL) else vf + sp


def game_of(shot, entry):
    """which game a shot's picture shows -> None (no tag: not game footage - a web page, stock, a card, a news clip - or unknown) or
    {"game", "credit", "what", "six", "why"}. In order: the shot's own "game_tag" (false = none, "GTA 5" / {"game", "credit", "what"} =
    that); a "fan" key on the shot / its source ({"name": "<project>", "what": "FAN MAP"}) = FAN PROJECT, "<project> · NOT ROCKSTAR"; the
    source's own "game" (a member's capture of another game) or its recording's meta "game"; a source marked "gta6" (the official pack /
    own GTA 6 gameplay) = GTA 6; else the clip's title, then its query (title first: a clip titled GTA VI is GTA 6 whatever was searched)."""
    e = entry or {}
    own_tag = shot.get("game_tag")
    if own_tag is False or (isinstance(own_tag, str) and own_tag.strip().lower() in ("", "false", "none", "off", "no")):
        return None
    if isinstance(own_tag, (str, dict)):
        d = {"game": own_tag} if isinstance(own_tag, str) else dict(own_tag)
        g = _game_key(d.get("game"))
        if g:
            return {"game": g, "credit": str(d.get("credit") or ""), "what": str(d.get("what") or ""), "six": g == "GTA 6", "why": "the shot's game_tag"}
    fan = shot.get("fan") or e.get("fan")
    if fan:
        f = fan if isinstance(fan, dict) else ({"name": fan} if isinstance(fan, str) else {})
        name = str(f.get("name") or "").strip().upper()
        return {"game": "FAN PROJECT", "credit": f"{name} · NOT ROCKSTAR" if name else "NOT ROCKSTAR", "what": str(f.get("what") or ""),
                "six": False, "why": "a fan project"}
    if e.get("file") and e.get("recreation"):            # a drawn recreation clip (a Stickman render, sources.json "recreation": true);
        return {"game": "RECREATION", "credit": "NOT REAL GAMEPLAY", "what": "", "six": False, "why": "a recreation"}   # its own chips
    #                                                      (gta_reveal_recreate: a CARD frame) cover this tag when they are drawn
    if not e.get("file") or e.get("platform") in ("web", "library", "none", "ai-image", "template") or e.get("kind") == "card":
        return None
    fm = FAN_RX.search(" ".join(str(e.get(k) or "") for k in ("title", "url", "page", "query")))
    if fm:                                                # a fan map / fan project picture that came in without its "fan" key: labelled
        return {"game": "FAN PROJECT", "credit": "NOT ROCKSTAR", "what": "FAN MAP" if "map" in fm.group(0).lower() else "",   # all the same
                "six": False, "why": "a fan project (its title / page)"}
    own = e.get("platform") == "own" or str(e.get("channel") or "").lower() == "own gameplay"
    credit = "YOUR GAMEPLAY" if own else ("ROCKSTAR GAMES" if _rockstar(e) else "")
    g = e.get("game")
    m = re.match(r"gp_([^:]+):", str(e.get("gta6") or ""))
    if not g and m:
        g = _gameplay_game(m.group(1))
    if g:
        g = _game_key(g)
        return {"game": g, "credit": credit, "what": "", "six": g == "GTA 6", "why": "its game"}
    if e.get("gta6"):
        return {"game": "GTA 6", "credit": credit, "what": "", "six": True, "why": "the GTA 6 pack" if not own else "your GTA 6 gameplay"}
    if own:                                               # a recording added before games had a value: GTA 6 captures only
        return {"game": "GTA 6", "credit": credit, "what": "", "six": True, "why": "your gameplay"}
    q = e.get("query") or ""
    if str(q).strip().lower() in HAND:                    # a hand-cut film: the shot's own searches say what it was for
        q = " ".join(shot.get("queries") or [])
    if NEWS_RX.search(str(q)):                            # a news clip / article / post = real-world proof (gh_source's job), never
        return None                                       # a game's footage
    tl, ql = label_of(e.get("title")), label_of(q)
    for lab, src in ((tl, "title"), (ql, "query")):
        if lab and lab not in ("GTA 6", "BOTH"):
            return {"game": lab, "credit": credit, "what": "", "six": False, "why": f"its {src}"}
        if lab == "GTA 6" and src == "title":
            break
    if "GTA 6" in (tl, ql):
        return {"game": "GTA 6", "credit": credit, "what": "", "six": True, "why": "its title" if tl == "GTA 6" else "its query"}
    return None


def gta_based(sid):
    """a GTA style: one of the 8 (Game Hype + library/style_pack/gta_*), or a member's copy of one tuned to their niche ("Make it
    match your niche": app.reaper from-style - its request's base_style / its theme.py's BASE_THEME is a GTA style)"""
    from studio.styles import GTA_STYLES
    if not sid or not isinstance(sid, str):
        return False
    if sid in GTA_STYLES:
        return True
    try:
        from studio import user_styles as U
        if not os.path.isfile(U.path(sid, "request.json")):
            return False
        if (U.read(sid) or {}).get("base_style") in GTA_STYLES:
            return True
        return getattr(U._load(sid), "BASE_THEME", None) in GTA_STYLES
    except Exception:                                        # noqa: BLE001 - a broken member style: not a GTA style
        return False


def tags_cfg(plan):
    """the plan's game_tags -> None (off) or {"corner": "tr" | "tl", "six": bool}. Not set = on in the 8 GTA styles (Game Hype +
    library/style_pack/gta_*) and in a member's niche copy of one (gta_based), off everywhere else"""
    v = plan.get("game_tags")
    if v is None:
        v = gta_based(plan.get("style")) or gta_based(plan.get("theme"))
    if not v or (isinstance(v, str) and v.strip().lower() in ("false", "off", "no", "0")):
        return None
    cfg = {"corner": "tr", "six": False}
    if isinstance(v, dict):
        cfg.update({"corner": str(v.get("corner") or "tr"), "six": bool(v.get("six"))})
    return cfg


def tag_for(shot, entry, fr, cfg, since=None):
    """hf_build's decision for one shot -> None or {game, credit, what, six, why, t0, dur, corner, top}: the shot's game tag from its
    first frame (or from when a card on it stops covering the picture) to its cut. fr = what its template does (declared() / None)."""
    if not cfg:
        return None
    fr = fr or {"kind": OVER}
    if fr["kind"] == LABEL or (fr["kind"] == CARD and fr.get("until") is None):
        return None
    g = game_of(shot, entry)
    if not g or (g["six"] and not cfg.get("six")):
        return None
    t0, t1 = float(shot["start"]), float(shot["end"])
    if fr["kind"] == CARD:
        t0 = max(t0, float(fr["until"]))
    if since is not None:
        t0 = max(t0, float(since))
    if t1 - t0 < 0.3:
        return None
    return dict(g, t0=round(t0, 3), dur=round(t1 - t0, 3), corner=fr.get("corner") or cfg.get("corner") or "tr", top=fr.get("top"))
