# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER - BORROW (2026-11-15, the reaper style-match investigation's B4): a reaped style reuses a template the studio ALREADY
draws - a catalog style's, a style pack's (the GTA packs: the Neon Atlas map, gta_countdown_zoom, gta_guide_meter, gta_briefing_phone,
gta_guide_wanted ...), any studio/motion*.py one - RECOLOURED to the style's own palette and fonts through the Animation Builder's
runtime (studio/animbuilder_rt.py: the source's CSS scoped to it and recoloured, every call's HTML / JS recoloured the same way).
Two members' reaps of a GTA 6 channel rebuilt none of the maps, zooms, gauges, phones or wanted HUDs the studio had in
library/style_pack, filed them as one-offs and never told the member.

  find(sid, what, n=8) -> [{"key", "fn", "style", "style_name", "name", "kind", "tags", "layout", "desc", "score", "why", "frame"}]
        the catalog / pack / add-on / studio/motion*.py templates ranked for what the device does (its name, kind, tags, parameters,
        docstring; synonyms: zoom = magnifier / inset, gauge = meter / dial ...; a style of the same niche first), each with a frame
        of its style's reel (the Animation Builder's posters) - never the style's own templates, an Animation Builder style's, one
        that keeps its own name (item_card / teaser_strip)
  cli(r, argv)  python -m app.reaper borrow ... (below): --find; <key> --as <id>_<what> = the BORROWED block in theme.py (written,
        loaded to prove it, else put back) + the devices.json device ("borrowed": key) + a frame of it in this style's colours
  block (theme.py's lines between BORROW_START / BORROW_END, written by add / drop - never by hand):
        BORROWED = {"colors": "auto" | "keep" | {"accent", "accent2", "light", "dark"}, "fonts": "auto" | "keep" | "gta6",
                    "picks": [the Animation Builder's pick records (studio/animtext.pick_record) with w = <id>_<what>]}
        from studio import reapborrow as _RB
        <id>_<what> = _RB.template(ID, BORROWED, "<id>_<what>")      (one per pick: a module-level name demo() can call)
        TEMPLATES = list(TEMPLATES) + [<id>_<what>, ...]
        THEME = _RB.theme(ID, THEME, BORROWED)    its own keys + the borrowed sheets joined on first use (NOTHING may dict() it)
        STYLE = _RB.style(ID, STYLE, BORROWED)    a planner line for each borrowed template its own text does not name yet
  "auto" colours = the style's OWN palette (animbuilder_rt.palette_of on its own THEME + its UPPERCASE colours, never the borrowed
  CSS), "auto" fonts = its own display / text families (the display face a family of its own: RBD<id>, its heaviest weight); a
  borrowed template that takes map_img lays the member's "map" slot file + its credit chip (studio/reapslots.py) when there is one.
  A borrowed wrapper keeps the source's signature, docstring and hold_after / hold_max / hand_only / text_params; it is never an
  animation of its own in the Animation Builder's index (fn._reap_borrowed = its key) and never a source (fn._ab_wrapper).
Console (app.reaper): borrow <id> --find "<what>" [--n 8] | borrow <id> <key> --as <id>_<what> [--name "<device>"] [--colors ..]
  [--fonts ..] [--no-frame] | borrow <id> --list | borrow <id> --drop <id>_<what> | borrow <id> --colors .. / --fonts .. (all picks)
  (2026-11-16) while studio/reapdesign.py is unlocked (Video Reaper phase 3, ON since 2026-11-27), --find names the Diagram Designer /
  3D grid stage (python -m studio.reapdesign add ...) in one line right before its LOOK at <sheet> line (the sheet stays the last
  line) - locked, its text is the same as before and nothing of phase 3 is imported but the switch
RONA STUDIO KIT (2026-11-16, studio/reapkit.py - ON since 2026-11-27): while it is open, --find also lists its devices (kit:<device>:
  rings / brackets / spotlights that follow a subject, line + Gantt charts, paper cards, park-in-corner exits, neon figures, icon
  tiles - after the catalog's rows, above phase 3's line and the LOOK line, which stays the last line; with no catalog row: the kit's
  rows, then phase 3's line) and `borrow <id> kit:<device> --as <id>_<what>` files one in theme.py's KIT block
  (studio/reapkit.cli_add); --list / --drop cover its picks locked or not. Locked, every answer here is the one it always was.
  (2026-11-17) Per device: with only the kit's followers + park open (reapkit.FOLLOW_UNLOCKED), --find lists only those and a kit:
  key of another device gets the locked answer (reapkit.opens).
Selftest: python tools/reaper_borrow_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, inspect, json, os, re, shutil, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BORROW_START = "# ============================================================ BORROWED (python -m app.reaper borrow - studio/reapborrow.py)"
BORROW_END = "# ============================================================ END BORROWED"
SOURCES = ("catalog", "pack", "addon", "classic")       # where a borrowed template may come from (never a member's own style)
W_RX = re.compile(r"[a-z][a-z0-9_]{2,40}")              # the planners' template-name rule (plan_gemini._style_tpl)
COLOR_KEYS = ("accent", "accent2", "light", "dark")
STOP = set("with on a an the of in to and for that it its is are at by from into over under when where which what who this these those "
           "as or be one some shows show showing draws draw drawn device graphic graphics animation animations template templates "
           "something thing things like has have their them they using use used each every his her our your my".split())
SYN = [{"map", "maps", "minimap", "atlas"}, {"pin", "pins", "marker", "markers", "location", "locations"},
       {"zoom", "zooms", "magnifier", "magnify", "magnified", "loupe", "inset", "enlarge", "closeup"}, {"detail", "details", "spot"},
       {"gauge", "gauges", "meter", "meters", "dial", "needle", "speedometer"}, {"chart", "charts", "graph", "graphs", "bars", "plot"},
       {"phone", "smartphone", "app", "apps", "mobile"}, {"wanted", "police", "cops", "stars"},
       {"timeline", "timelines", "chronology", "rail"}, {"stamp", "stamps", "verdict", "seal"}, {"checklist", "checklists", "ticks", "tick"},
       {"versus", "vs", "comparison", "compare"}, {"counter", "count", "countup", "number", "numbers", "figure", "stat"},
       {"title", "titles", "headline", "heading", "chapter"}, {"callout", "callouts", "leader", "pointer", "arrow", "arrows"},
       {"route", "routes", "path", "trail"}, {"ring", "rings", "circle", "target", "radar"},
       {"document", "documents", "paper", "article", "patent", "receipt"}, {"photo", "photos", "picture", "pictures", "portrait", "image"},
       {"slider", "sliders", "toggle", "toggles", "settings", "switch"}, {"tracker", "progress", "steps"},
       {"name", "nametag", "person", "lower"}, {"flash", "bloom"}, {"subscribe", "cta"}, {"quote", "quotes", "said"}]
FIELDS = (("name", 4.0), ("fn", 3.0), ("kind", 3.0), ("tags", 2.0), ("params", 2.0), ("first", 2.0), ("doc", 1.0))
_REG = {}                                               # sid -> its HostSpec (theme() registers it, a wrapper finds it)
_CLS = {}
_LOCK = threading.RLock()


def _rt():
    from studio import animbuilder_rt as RT
    return RT


def _ac():
    from studio import animcolor as AC
    return AC


def _U():
    from studio import user_styles as U
    return U


# ================================================================================================ the style's own palette + fonts
def palette(sid, own, mod=None):
    """the colours of a style's OWN theme by role (animbuilder_rt.palette_of: its css + accent + background + its module's UPPERCASE
    colours and code - never its BORROWED block, other styles' text) -> {"accent", "accent2", "light", "dark", ...}; a pure black
    "dark" (its shadows) gives way to its most used dark colour (a stage, a card) when it has one. {} when it cannot be read."""
    RT, AC = _rt(), _ac()
    pal = RT.palette_of(own if isinstance(own, dict) else {}, mod, f"reap:{sid}", (BORROW_START, BORROW_END)) or {}
    if pal and str(pal.get("dark") or "").upper() in ("#000000", "") and not AC.norm((own or {}).get("background")):
        alt = [hx for hx, n in (pal.get("roles") or {}).get("dark") or [] if hx.upper() != "#000000" and n >= 2]
        if alt:
            pal["dark"] = alt[0]
    return pal


def _base_faces():
    """[(alias, file, weight)] every page declares (studio.motion.font_css: Bebas, Mont, Oswald, Script, Mono - 2026-11-15)"""
    try:
        css = _rt()._motion().font_css()
    except Exception:                                   # noqa: BLE001
        return []
    return [(a, f, w) for a, f, w in re.findall(r"font-family:'([^']+)';src:url\('fonts/([^']+)'\);font-weight:([\d ]+)", css)]


def _weight(v):
    v = str(v or "").strip().lower()
    return {"bold": 700, "bolder": 800, "normal": 400, "lighter": 300}.get(v) or (int(v) if re.fullmatch(r"\d{3}", v) else None)


def font_target(sid, own):
    """a style's own fonts as animbuilder_rt's font target: {"display", "text", "italic", "faces"} read off its CSS - the family its
    big heavy text uses (weight >= 700 or >= 56 px) is the display one, the family of the rest the text one (else the display one);
    the display family gets a face of its own (RBD<id>: its heaviest file at every weight, so a borrowed title set in a 400 display
    font still lands heavy). {} = nothing to map (the sources keep their faces)."""
    AC = _ac()
    th = own if isinstance(own, dict) else {}
    faces = [tuple(map(str, f[:3])) for f in th.get("faces") or [] if isinstance(f, (list, tuple)) and len(f) >= 3] + _base_faces()
    disp, text, wts = {}, {}, {}
    for head, body in AC.rules(str(th.get("css") or "")):
        if not body:
            continue
        fam = re.search(r"font-family\s*:\s*['\"]?([^'\",;}]+)", body)
        if not fam:
            continue
        f = fam.group(1).strip()
        w = _weight((re.search(r"font-weight\s*:\s*([\w]+)", body) or [None, None])[1]) or 400
        sz = re.search(r"font-size\s*:\s*([\d.]+)px", body)
        big = w >= 700 or (sz and float(sz.group(1)) >= 56)
        (disp if big else text)[f] = (disp if big else text).get(f, 0) + 1
        if big:
            wts.setdefault(f, []).append(w)
    if not disp and not text:
        disp = {"Mont": 1}                              # (no family named: the page's own Mont, M.CSS's body)
    d_fam = max(disp, key=disp.get) if disp else max(text, key=text.get)
    t_fam = max(text, key=text.get) if text else d_fam
    ital = next((a for a, f, w in faces if re.search(r"italic|-\d{3}i\.|[^a-z]i\.(ttf|otf|woff2?)$", f.lower())
                 and a in set(disp) | set(text)), None)
    out = {"display": d_fam, "text": t_fam, "italic": ital, "faces": []}
    files = [(f, _weight(str(w).split()[-1]) or 400) for a, f, w in faces if a == d_fam]
    if files:
        want = max(set(wts.get(d_fam) or [900]), key=(wts.get(d_fam) or [900]).count)
        f = min(files, key=lambda x: (abs(x[1] - want), -x[1]))[0]
        alias = "RBD" + re.sub(r"[^A-Za-z0-9]", "", str(sid))[:20]
        out["display"] = alias
        out["faces"] = [(alias, f, "100 900")]
    return out


# ================================================================================================ the runtime (theme.py's 3 calls)
def _picks(borrowed):
    b = borrowed if isinstance(borrowed, dict) else {}
    seen, out = set(), []
    for p in b.get("picks") or []:
        if isinstance(p, dict) and p.get("w") and p.get("fn") and p["w"] not in seen:
            seen.add(p["w"])
            out.append(dict(p))
    return out


def _spec_class():
    if "cls" in _CLS:
        return _CLS["cls"]
    RT = _rt()

    class HostSpec(RT.Spec):
        """the borrowed templates of a reaped style: animbuilder_rt's Spec whose target is the style's OWN palette + fonts, read off
        its own THEME the first time a render needs them (theme.py loads before every source is registered)"""

        def __init__(self, sid, picks, own, mod, colors, fonts):
            super().__init__(sid, picks, {}, None, "keep", True)
            self.own, self.mod, self.want_colors, self.want_fonts, self.resolved = own, mod, colors, fonts, False

        def resolve(self):
            if self.resolved:
                return
            with self.lock:
                if self.resolved:
                    return
                AC = _ac()
                wc, wf = self.want_colors, self.want_fonts
                if wc == "keep":
                    self.colors = {"preset": "original", "accent": None, "accent2": None, "light": None, "dark": None}
                else:
                    pal = palette(self.sid, self.own, self.mod)
                    fixed = wc if isinstance(wc, dict) else {}
                    self.colors = {"preset": "reaped", **{k: AC.norm(fixed.get(k)) or AC.norm(pal.get(k)) for k in COLOR_KEYS}}
                if wf in ("keep", "gta6"):
                    self.fonts = wf
                else:
                    tg = wf if isinstance(wf, dict) else font_target(self.sid, self.own)
                    self.fonts = tg if tg else "keep"
                if self.theme is not None and not self.identity_now():
                    for k, v in (("accent", self.colors.get("accent")), ("background", self.colors.get("dark"))):
                        if v:
                            dict.__setitem__(self.theme, k, v)
                self.resolved = True

        def identity_now(self):
            return str(self.colors.get("preset") or "") == "original"

        def dst(self):
            self.resolve()
            return super().dst()

        def identity(self):
            self.resolve()
            return super().identity()

        def joined(self):
            self.resolve()
            return super().joined()

    _CLS["cls"] = HostSpec
    return HostSpec


class Theme(dict):
    """THEME of a reaped style that borrows: its own keys as they are + the borrowed templates' sheets (scoped, recoloured) joined on
    first use - css = its own CSS first, then theirs; faces = its own, then theirs (animbuilder_rt's lazy THEME precedent: NOTHING may
    dict() / {**} it - a copy keeps only its own keys)"""

    def __init__(self, own, host):
        super().__init__({k: v for k, v in dict(own or {}).items() if k not in ("css", "faces")})
        self._own = dict(own or {})
        self._host = host
        self._spec = host                               # (animbuilder_rt._spec_for's fallback: a dropped registry entry finds it)

    def _sheet(self, k):
        lt = self._host.theme
        try:
            v = lt[k] if lt is not None else ("" if k == "css" else [])
        except Exception as e:                          # noqa: BLE001 - a render must never fail on the borrowed sheets
            print(f"[borrow] {self._host.sid}: the borrowed templates' style sheet could not be joined ({type(e).__name__}: {str(e)[:100]})")
            v = "" if k == "css" else []
        return v, (lt is not None and dict.__contains__(lt, k))

    def __missing__(self, k):
        if k == "css":
            b, done = self._sheet("css")
            v = str(self._own.get("css") or "") + str(b or "")
        elif k == "faces":
            b, done = self._sheet("faces")
            v = list(self._own.get("faces") or [])
            for f in b or []:
                if tuple(f) not in {tuple(x) for x in v}:
                    v.append(tuple(f))
        else:
            raise KeyError(k)
        if done:                                        # complete (every source joined): a real key from now on
            dict.__setitem__(self, k, v)
        return v

    def get(self, k, d=None):
        try:
            return self[k]
        except KeyError:
            return d

    def __contains__(self, k):
        return dict.__contains__(self, k) or k in ("css", "faces")


def _module(sid):
    return sys.modules.get(f"user_style_{sid}")


def _host(sid, borrowed, own=None, mod=None):
    """the registered HostSpec of a style for this BORROWED (made once per load of its theme.py; a wrapper called before theme()
    registers it from the module's own THEME)"""
    RT = _rt()
    with _LOCK:
        h = _REG.get(sid)
        if h is not None and h.borrowed_ref is borrowed and (own is None or h.own_ref is own):
            if RT._SPECS.get(sid) is not h:
                RT._SPECS[sid] = h
            return h
        mod = mod or _module(sid)
        if own is None:
            th = getattr(mod, "THEME", None) if mod is not None else None
            own = th._own if isinstance(th, Theme) else (th if isinstance(th, dict) else {})
        b = borrowed if isinstance(borrowed, dict) else {}
        h = _spec_class()(sid, _picks(b), own, mod, b.get("colors") or "auto", b.get("fonts") or "auto")
        h.borrowed_ref, h.own_ref = borrowed, own
        RT.adopt(h, hl_h=str(own.get("hl_h") or "100%"), background=str(own.get("background") or "#0A0A0A"),
                 **({"accent": own["accent"]} if isinstance(own.get("accent"), str) and own.get("accent") else {}))
        _REG[sid] = h
        return h


def theme(sid, own, borrowed):
    """theme.py: THEME = _RB.theme(ID, THEME, BORROWED) - its own THEME + the borrowed templates' sheets (lazy)"""
    if isinstance(own, Theme):                          # (a block run twice in one file: the first one's own keys)
        own = own._own
    own = own if isinstance(own, dict) else {}
    return Theme(own, _host(sid, borrowed, own, _module(sid)))


def _feeds(fn):
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return {}
    from studio import reapslots as SL
    return {k: v for k, v in SL.FEEDS.items() if k in ps}


def template(sid, borrowed, w):
    """theme.py: <id>_<what> = _RB.template(ID, BORROWED, "<id>_<what>") - the borrowed template in this style's colours + fonts
    (animbuilder_rt's wrapper: the source's signature, docstring and attributes; never raises in a render); a map_img it takes is
    the member's "map" slot file (+ its credit chip) when the call gives none"""
    RT = _rt()
    p = next((x for x in _picks(borrowed) if x["w"] == w), None)
    if p is None:                                       # (a line naming a wrapper the picks lack: a hand edit) - draws nothing
        def stub(ctx, t0, dur, **kw):
            print(f"[borrow] {w}: not in theme.py's BORROWED picks - the shot keeps its footage (python -m app.reaper borrow {sid} --list)")
        stub.__name__ = stub.__qualname__ = w
        stub.__module__ = f"user_style_{sid}"
        stub._reap_borrowed = "?"
        return stub
    base = RT._wrap(sid, p, RT.source(p))
    feeds = _feeds(base)

    def wrapper(*a, **k):
        ctx = a[0] if a else k.get("ctx")
        t0 = a[1] if len(a) > 1 else k.get("t0")
        dur = a[2] if len(a) > 2 else k.get("dur")
        _host(sid, borrowed)                            # (registered: the wrapper may run before THEME was read)
        used = None
        if "map_img" in feeds and not k.get("map_img") and len(a) <= 3:
            from studio import reapslots as SL
            e = SL.entry(sid, feeds["map_img"])
            if e:
                k = dict(k, map_img=e["path"])
                used = e
        n0 = len(getattr(ctx, "els", None) or [])
        out = base(*a, **k)
        if used and used.get("credit") and ctx is not None and len(getattr(ctx, "els", None) or []) > n0:
            try:
                from studio import reapslots as SL
                h = _REG.get(sid)
                col = h.colors if h is not None else {}
                SL.chip(ctx, float(t0 or 0), float(dur or 0), used["credit"], "bl", col.get("dark"), col.get("light"))
            except Exception as e:                      # noqa: BLE001 - the chip is never worth a failed render
                print(f"[borrow] {w}: its map's credit chip was left out ({type(e).__name__})")
        return out
    for at in ("__name__", "__qualname__", "__module__", "__doc__", "__signature__"):
        setattr(wrapper, at, getattr(base, at))
    for at, v in vars(base).items():                    # _ab_wrapper, _ab_key, hold_after / hold_max / hand_only / text_params
        if not at.startswith("__"):
            setattr(wrapper, at, v)
    wrapper._reap_borrowed = p.get("key") or f"{p.get('style')}:{p.get('fn')}"
    wrapper.__wrapped__ = base                          # (2026-11-15 review: gtakit judges the template it borrows, never this code)
    wrapper._reap_pick = p
    wrapper._reap_feeds = feeds
    return wrapper


def style(sid, st, borrowed):
    """theme.py: STYLE = _RB.style(ID, STYLE, BORROWED) - a copy with a planner line for every borrowed template its own text does not
    name yet (its own lines first and kept as they are) and the templates' names in "templates" """
    RT = _rt()
    st = dict(st or {})
    pl = str(st.get("planner") or "")
    rows = []
    for p in _picks(borrowed):
        if re.search(r"\b" + re.escape(p["w"]) + r"\b", pl):
            continue
        line = " ".join(str(p.get("line") or "").split())
        if p.get("hand") or not line or RT._MREF.search(line):
            continue                                    # (a hand-plan template: never in the planner text - animbuilder_rt.style)
        rows.append("  " + line)
    if rows:
        pl = (pl.rstrip("\n") + "\n- Borrowed studio templates, drawn in this style's own colours + fonts (python -m app.reaper borrow):\n"
              + "\n".join(rows) + "\n")
    st["planner"] = pl
    tp = [str(x) for x in st.get("templates") or []]
    for p in _picks(borrowed):
        lab = str(p.get("label") or "").strip()
        if lab and lab not in tp:
            tp.append(lab)
    st["templates"] = tp
    return st


# ================================================================================================ find
def _toks(s):
    return re.findall(r"[a-z0-9]+", str(s or "").lower())


def _stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("ches", "shes", "xes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def _syn(w):
    out = {w, _stem(w)}
    for g in SYN:
        if w in g or _stem(w) in g or any(_stem(x) == _stem(w) for x in g):
            out |= g | {_stem(x) for x in g}
    return out


def _fields(A, fn):
    doc = inspect.getdoc(fn) if fn is not None else ""
    first = re.split(r"(?<=[.!?])\s", doc or str(A.get("desc") or ""), 1)[0]
    vals = {"name": _toks(A.get("name")), "fn": _toks(str(A.get("fn") or "").replace("_", " ")), "kind": _toks(A.get("kind")),
            "tags": _toks(" ".join(A.get("tags") or [])),
            "params": _toks(" ".join(str(p.get("n") or "") for p in A.get("params") or []).replace("_", " ")),
            "first": _toks(first), "doc": _toks(doc) + _toks(A.get("desc"))}
    return {k: (set(v), {_stem(x) for x in v}, v) for k, v in vals.items()}


def _score(qt, F):
    """the query's words against an animation's fields: each word its best field (exact x1, a synonym x0.6), a little for every other
    field that says it too and for how often its family comes back in the docstring; every word found x1.3"""
    total, hit, why = 0.0, 0, []
    for w in qt:
        ex, sy = {w, _stem(w)}, _syn(w)
        vals = []
        for name, wt in FIELDS:
            words, stems, _ = F[name]
            v = wt if ex & (words | stems) else wt * 0.6 if sy & (words | stems) else 0.0
            if v:
                vals.append((v, name))
        if vals:
            vals.sort(reverse=True)
            hit += 1
            why.append(f"{w}: {vals[0][1]}")
            total += vals[0][0] + 0.25 * sum(v for v, _ in vals[1:]) / 2 + 0.15 * min(4, sum(
                1 for x in F["doc"][2] if x in sy or _stem(x) in sy))
    if qt and hit == len(qt):
        total *= 1.3
    return total, why


def candidates(sid):
    """the animations a style may borrow: the catalog / packs / approved add-ons (the Animation Builder's index, else public.json)"""
    from studio import animindex as AI
    out = []
    for k, A in AI.animations().items():
        st = str(A.get("style") or "")
        if A.get("src") not in SOURCES or A.get("ok") is False or A.get("keep_name") or not A.get("fn"):
            continue
        if st == sid or st.startswith("ab_") or k.startswith(f"{sid}:"):
            continue
        out.append(A)
    return out


_NICHES = {}


def _niches():
    if "d" not in _NICHES:
        try:
            from studio import styles as S
            _NICHES["d"] = {e["id"]: f"{e.get('niche') or ''} {e.get('name') or ''}" for e in S.available() if e.get("id")}
        except Exception:                               # noqa: BLE001
            _NICHES["d"] = {}
    return _NICHES["d"]


def find(sid, what, n=8, frames=True):
    """the templates the studio already has for what a device does, best first (see the module doc) - [] when nothing matches"""
    M = _rt()._motion()
    qt = [w for w in _toks(what) if w not in STOP]
    if not qt:
        return []
    try:
        r = _U().read(sid)
        mine = {w for w in _toks(f"{r.get('niche') or ''} {r.get('name') or ''}") if w not in STOP and (len(w) > 2 or w.isdigit())}
    except Exception:                                   # noqa: BLE001
        mine = set()
    niche = _niches()
    rows = []
    for A in candidates(sid):
        fn = getattr(M, str(A.get("fn") or ""), None)
        s, why = _score(qt, _fields(A, fn))
        if s <= 0:
            continue
        theirs = {w for w in _toks(niche.get(A.get("style"), "")) if w not in STOP}
        if mine and len(mine & theirs) >= 2:
            s *= 1.12                                   # a style of the same niche first (a tie-break, never a reason)
            why.append("same niche")
        rows.append((round(s, 2), A, why))
    rows.sort(key=lambda x: (-x[0], x[1]["key"]))
    out = []
    for s, A, why in rows[:max(1, int(n))]:
        out.append({"key": A["key"], "fn": A.get("fn"), "style": A.get("style"), "style_name": A.get("style_name"), "name": A.get("name"),
                    "kind": A.get("kind"), "tags": list(A.get("tags") or []), "layout": A.get("layout"),
                    "desc": " ".join(str(A.get("desc") or "").split())[:160], "score": s, "why": why,
                    "params": [p.get("n") for p in A.get("params") or [] if isinstance(p, dict)], "frame": _frame_of(A) if frames else None})
    return out


def _frame_of(A):
    """a still of the animation in its own style's reel (the Animation Builder's poster, made on demand) - its style's poster when
    the reel has no window for it"""
    from studio import animindex as AI
    try:
        nm = AI.poster_name(A)
        p = AI.poster(nm) if nm else None
        if p and os.path.isfile(p):
            return p
    except Exception:                                   # noqa: BLE001
        pass
    try:
        st = (AI.styles_view().get(A.get("style")) or {}).get("poster")
        p = os.path.join(ROOT, st) if st else None
        if p and os.path.isfile(p):
            return p
        return AI.poster("neutral")
    except Exception:                                   # noqa: BLE001
        return None


def sheet(rows, out, title=""):
    """one picture of every candidate's frame with its number + key (LOOK at it before borrowing)"""
    from PIL import Image, ImageDraw
    W, H, cols = 480, 270, 3
    n = max(1, len(rows))
    rws = (n + cols - 1) // cols
    img = Image.new("RGB", (cols * W + (cols + 1) * 8, rws * (H + 30) + 44), (18, 18, 22))
    dr = ImageDraw.Draw(img)
    dr.text((10, 14), f"borrow --find \"{title}\" - the studio's own templates, best first (python -m app.reaper borrow <id> <key> --as <id>_<what>)",
            fill=(255, 210, 63))
    for i, x in enumerate(rows):
        cx, cy = 8 + (i % cols) * (W + 8), 44 + (i // cols) * (H + 30)
        try:
            im = Image.open(x["frame"]).convert("RGB").resize((W, H)) if x.get("frame") else None
        except Exception:                               # noqa: BLE001
            im = None
        if im:
            img.paste(im, (cx, cy + 24))
        dr.text((cx + 2, cy + 6), f"{i + 1}. {x['key']}  ({x.get('kind')}, {x.get('layout')})", fill=(255, 255, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, quality=86)
    return out


# ================================================================================================ theme.py's block
def read_block(txt):
    """theme.py text -> (BORROWED dict | None, (start, end) of the block | None)"""
    a = txt.find(BORROW_START)
    if a < 0:
        return None, None
    b = txt.find(BORROW_END, a)
    if b < 0:
        raise ValueError("theme.py's BORROWED block has no end line - put back the line " + BORROW_END)
    b += len(BORROW_END)
    import ast
    try:
        tree = ast.parse(txt[a:b])
    except SyntaxError as e:
        raise ValueError(f"theme.py's BORROWED block does not parse ({e.msg}, its line {e.lineno})")
    node = next((n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BORROWED"
                                                                                 for t in n.targets)), None)
    try:
        val = ast.literal_eval(node) if node is not None else None
    except ValueError:
        val = None
    if not isinstance(val, dict):
        raise ValueError("theme.py's BORROWED block has no BORROWED = {...} plain dict")
    return val, (a, b)


def block_text(sid, data, has_id=True):
    from studio import animtext as AT
    picks = _picks(data)
    idv = "ID" if has_id else json.dumps(sid)
    rows = [BORROW_START,
            "# The studio's own templates this style reuses (catalog / style packs / studio/motion*.py), each drawn in THIS style's colours",
            "# + fonts by the Animation Builder runtime. Written by python -m app.reaper borrow - change it with that command (--drop,",
            "# --colors auto|keep|#acc,#acc2,#light,#dark, --fonts auto|keep), never by hand. demo() calls them with keyword arguments.",
            f"BORROWED = {AT._lit({'colors': data.get('colors') or 'auto', 'fonts': data.get('fonts') or 'auto', 'picks': picks})}",
            "from studio import reapborrow as _RB  # noqa: E402"]
    rows += [f"{p['w']} = _RB.template({idv}, BORROWED, {json.dumps(p['w'])})" for p in picks]
    if picks:
        rows.append(f"TEMPLATES = list(TEMPLATES) + [{', '.join(p['w'] for p in picks)}]")
    rows += [f"THEME = _RB.theme({idv}, THEME, BORROWED)", f"STYLE = _RB.style({idv}, STYLE, BORROWED)", BORROW_END]
    return "\n".join(rows) + "\n"


def write_block(sid, txt, data):
    """theme.py text with its BORROWED block (re)written (appended at the end the first time; removed when no pick is left)"""
    _, span = read_block(txt)
    has_id = bool(re.search(r"^ID\s*=", txt, re.M))
    blk = block_text(sid, data, has_id) if _picks(data) or data.get("keep_empty") else ""
    if span:
        a, b = span
        rest = txt[b:].lstrip("\n")
        return txt[:a].rstrip("\n") + ("\n\n\n" + blk if blk else "\n") + (("\n" + rest) if rest.strip() else "")
    return _kit().before_kit(txt, blk)                  # (2026-11-16, the phase 2 landing review: before a Reaper kit KIT block - it
    #                                                     stays last, a kit park may wrap a borrowed template; none: at the end as before)


# ================================================================================================ add / drop / list (the console)
def _style_entry(st_id):
    try:
        from studio import styles as S
        e = S.get(st_id)
        if e:
            return e
        return next((x for x in S.available() if x.get("id") == st_id), None)
    except Exception:                                   # noqa: BLE001
        return None


def _write(path, text):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _load_fresh(sid):
    U = _U()
    U._LOADED.pop(sid, None)
    return U._load(sid)


def _own_defs(txt):
    return set(re.findall(r"^def ([A-Za-z_]\w*)\s*\(", txt, re.M))


def _devices_add(sid, w, key, name):
    """research/devices.json: the device of this template - an existing device of that name (or template) takes it, a one-off of that
    name becomes it (its sightings kept), else a new device (its ref / seen / ours / dur for the reap to fill)"""
    from app.reaper import _nm, _entry
    U = _U()
    p = U.path(sid, "research", "devices.json")
    try:
        D = json.load(open(p, encoding="utf-8"))
        D = D if isinstance(D, dict) else {}
    except (OSError, ValueError):
        D = {}
    devs = D.setdefault("devices", [])
    k = _nm(name)
    dev = next((d for d in devs if isinstance(d, dict) and k and _nm(d.get("name")) == k), None) \
        or next((d for d in devs if isinstance(d, dict) and d.get("template") == w), None)
    how = "updated"
    if dev is None:
        oo = D.get("one_offs") or []
        hit = next((i for i, o in enumerate(oo) if k and _nm(_entry(o)[0]) == k), None)
        if hit is not None:
            o = oo.pop(hit)
            seen = [str(x) for x in (o.get("seen") or [])] if isinstance(o, dict) else []
            dev = {"name": _entry(o)[0], "template": w, "borrowed": key, "ref": seen[0] if seen else "", "seen": seen, "ours": None,
                   "dur": None}
            devs.append(dev)
            how = "the one-off became this device (its sighting kept)"
        else:
            dev = {"name": name, "template": w, "borrowed": key, "ref": "", "seen": [], "ours": None, "dur": None}
            devs.append(dev)
            how = "added"
    dev["template"], dev["borrowed"] = w, key
    for d in devs:                                       # (another device that named this template before)
        if d is not dev and isinstance(d, dict) and d.get("template") == w:
            d["template"] = ""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    _write(p, json.dumps(D, indent=1, ensure_ascii=False))
    return dev, how


def hf_cmd():
    """the HyperFrames CLI (studio/shorts.hf_cmd: node + the repo's own copy when it is installed, else npx)"""
    js = os.path.join(ROOT, "node_modules", "hyperframes", "bin", "hyperframes.mjs")
    if os.path.exists(js) and shutil.which("node"):
        return ["node", js]
    return ["npx.cmd" if os.name == "nt" else "npx", "hyperframes"]


def render_frame(sid, w, out):
    """a REAL frame of the borrowed template in this style's colours on the Animation Builder's sample footage (its sample values):
    animbuilder_rt.demo -> a HyperFrames snapshot -> out (PNG) | None"""
    RT = _rt()
    from studio import motion as M, vendor
    mod = _U()._load(sid)
    M.THEMES[sid] = mod.THEME
    for f in getattr(mod, "TEMPLATES", []) or []:
        if f.__name__ != "reaper_scene":               # (the scenes' one interpreter is never a member's - RI3 SC1 review)
            setattr(M, f.__name__, f)
    getattr(mod, "THEME", {}).get("css")               # (registers + joins: the wrappers find their Spec)
    hf = tempfile.mkdtemp(prefix="reapborrow_")
    try:
        with open(os.devnull, "w") as dn, _quiet(dn):
            RT.demo(hf, sid, [w])
        slot = RT.SLOT["full"] if next((p for p in _picks(getattr(mod, "BORROWED", {})) if p["w"] == w), {}).get("layout") == "full" \
            else RT.SLOT["over"]
        t = round(min(slot - 0.4, 2.8), 2)
        vendor.localize(hf)
        od = os.path.join(hf, "snaps")
        subprocess.run(hf_cmd() + ["snapshot", hf, "--at", f"{t:.2f}", "--no-end", "-o", od, "--describe", "false"], cwd=ROOT,
                       capture_output=True, text=True, errors="replace", timeout=300)
        fs = sorted(glob.glob(os.path.join(od, "frame-*.png")))
        if not fs:
            return None
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(fs[0], out)
        return out
    except Exception as e:                              # noqa: BLE001 - the frame is a help, never a reason to fail the borrow
        print(f"[borrow] no frame of {w} ({type(e).__name__}: {str(e)[:120]}) - preview + compare show it")
        return None
    finally:
        shutil.rmtree(hf, ignore_errors=True)


class _quiet:
    def __init__(self, sink):
        self.sink, self.old = sink, None

    def __enter__(self):
        self.old, sys.stdout = sys.stdout, self.sink

    def __exit__(self, *a):
        sys.stdout = self.old


def _colors_arg(v):
    v = str(v or "").strip()
    if v.lower() in ("", "auto"):
        return "auto"
    if v.lower() in ("keep", "original"):
        return "keep"
    parts = [x.strip() for x in v.split(",")]
    AC = _ac()
    if len(parts) != 4 or not all(re.fullmatch(r"#[0-9A-Fa-f]{6}|", x) for x in parts):
        raise SystemExit("--colors auto | keep | #accent,#accent2,#light,#dark (an empty one = this style's own: '#FF8AE8,,,')")
    return {k: (AC.norm(x) if x else None) for k, x in zip(COLOR_KEYS, parts)}


def _fonts_arg(v):
    v = str(v or "").strip().lower()
    if v in ("", "auto"):
        return "auto"
    if v in ("keep", "gta6"):
        return v
    raise SystemExit("--fonts auto (this style's own families) | keep (the template's own) | gta6")


def _usage(sid):
    return (f"usage: python -m app.reaper borrow {sid} --find \"<what the device does>\" [--n 8]\n"
            f"       python -m app.reaper borrow {sid} <key> --as {sid}_<what> [--name \"<its device name>\"] [--colors auto|keep|#a,#b,#c,#d] "
            f"[--fonts auto|keep] [--no-frame]\n"
            f"       python -m app.reaper borrow {sid} --list | --drop {sid}_<what> | --colors ... | --fonts ...")


def _resolve_key(sid, arg):
    """a key ("<style>:<template>") as it is; a template's bare name -> the key of the one style that shows it (the style that
    defines it when several do: gta_atlas_zoom -> gta_atlas:gta_atlas_zoom); several looks of it and none its own -> refused with
    their keys (each style restyles it: pick the look)"""
    arg = str(arg or "").strip()
    if ":" in arg or not re.fullmatch(r"[a-z][a-z0-9_]{1,60}", arg):
        return arg
    hits = [A for A in candidates(sid) if A.get("fn") == arg]
    own = [A for A in hits if arg.startswith(f"{A.get('style')}_")]
    if len(own) == 1:
        return own[0]["key"]
    if len(hits) == 1:
        return hits[0]["key"]
    if hits:
        raise SystemExit(f"[borrow] {arg} is shown by {len(hits)} styles, each in its own look: {', '.join(A['key'] for A in hits[:8])} - "
                         f"borrow one of these keys (python -m app.reaper borrow {sid} --find \"<what>\" shows their frames)")
    return arg


def _ab_keys(sid):
    """the keys of sid's own animations the Animation Builder knows on this PC (its index, else public.json) - [] when none; files
    only, never raises"""
    try:
        from studio import animindex as AI
        return sorted(k for k, A in AI.animations().items() if A.get("style") == sid)
    except Exception:                                    # noqa: BLE001 - (the refusal then names the index first)
        return []


def _elsewhere(sid, want=None, hidden=False):
    """where the template goes when borrow may not write sid's theme.py: the Animation Builder (a style of the member's own from
    sid's animations + that one, ready in seconds - the animation-builder skill) or one of the member's own reaped styles; from-style
    only for what it is (2026-11-15 review 2: the refusal called it "the member's own copy" - it is a NICHE MATCH reap, 1-3 YouTube
    links of their niche, always Full effort, the whole precision protocol: hours - so a member who wanted ONE template added was
    asked for links and started a reap). want = the template asked for (a key or a bare name): the commands name its key; hidden =
    sid is kept out of the catalog (request.json "hidden": footy_crt ...).
    Every command it names works as written (2026-11-15 review 3): `list --all` - a plain `list` shows only My animations once the
    member has any (every Animation Builder save / add puts some there), so it listed none of the pack's keys; a pack whose animations
    the Animation Builder does not know yet (newer than public.json: red_protocol, teal_dossier) gets `animbuilder index` first; a
    hidden one is never indexed and from-style refuses it ("not a style of the catalog"): that one alone in its colours + look"""
    key = None
    if want:
        try:
            key = _resolve_key(sid, want)
        except (SystemExit, Exception):                  # noqa: BLE001 - (several looks of a bare name: the search finds the key)
            key = None
    key = key if key and re.fullmatch(r"[a-z0-9_]{1,40}:[a-z][a-z0-9_]{1,60}", str(key)) else None
    k = key or "<its key>"
    save = (lambda keys: f"python -m studio.animbuilder save \"<a name of theirs>\" {keys}{k} --preset like:{sid} --look {sid} (the "
            f"animation-builder skill" + ("" if key else "; python -m studio.animbuilder list --all --search \"<what it shows>\" finds "
                                          "the key") + ")")
    if _ab_keys(sid):
        ab = (f"the Animation Builder makes a style of the member's own from {sid}'s animations + that one, ready in seconds - python "
              f"-m studio.animbuilder list --all --style {sid} (its keys), then " + save("<those keys> "))
    elif not hidden:
        ab = (f"the Animation Builder makes a style of the member's own from {sid}'s animations + that one - python -m studio."
              f"animbuilder index first (this PC's index of the studio's animations - {sid}'s are not in it yet), then python -m "
              f"studio.animbuilder list --all --style {sid} (its keys), then " + save("<those keys> "))
    else:
        ab = (f"{sid} is kept out of the catalog, so the Animation Builder has none of its animations - it makes a style of the "
              f"member's own with that one in {sid}'s colours and footage look, ready in seconds: " + save(""))
    return (f"To add {key or 'a template'} to {sid}'s look: {ab}. Or borrow it into one of the member's own reaped styles: python -m "
            f"app.reaper borrow <their style id> {k} --as <their style id>_<what> (python -m app.reaper list shows them)."
            + ("" if hidden else f" Only when the member wants {sid} itself tuned to their niche: python -m app.reaper from-style {sid} "
               f"<1-3 YouTube links of their niche> - a NICHE MATCH reap (always Full effort, the whole precision protocol: hours), "
               f"never a quick way to add one template"))


def _target_ok(r, want=None):
    """refusal text when this request is no long-form style of the MEMBER'S OWN (its templates are what a plan uses; its theme.py
    is user_styles/<id>/theme.py) - None when it is. Never a built-in pack style or an installed add-on (2026-11-15 review: borrow
    rewrote the git-tracked library/style_pack/<id>/theme.py - every later update that touches it stops at the member's edit, and
    every video in the built-in style changed - and an add-on's, its author's file). want = the template asked for (_elsewhere)"""
    sid = r["id"]
    if r.get("anim_builder"):
        return f"{sid} is an Animation Builder style - add animations in its tab (python -m studio.animbuilder edit {sid})"
    fmt = r.get("format")
    if fmt in ("headcast", "short", "stickman", "doc3d", "shortstyle") or r.get("headcast"):
        return f"{sid} is a {fmt or 'Head Cast'} style - borrow takes catalog templates into a long-form style's theme.py"
    U = _U()
    tp = U.path(sid, "theme.py")
    if _under(tp, os.path.join(U.DIR, sid)):             # the member's own theme.py (or none yet: cli says scaffold first)
        return None
    try:
        adds = list((U._addon_dirs() or {}).values())
    except Exception:                                    # noqa: BLE001
        adds = []
    if r.get("pack") or _under(tp, getattr(U, "PACK", "")):
        return (f"{sid} is a built-in style of the studio (library/style_pack/{sid}, part of every update): borrow never edits it - an "
                f"edit of the tool's own files stops every update (git pull) and changes the style for every video made in it. "
                + _elsewhere(sid, want, hidden=bool(r.get("hidden"))))
    if r.get("addon") or any(_under(tp, a) for a in adds):
        return (f"{sid} is an installed add-on (library/addons/{sid}: its author's style, replaced when it updates) - borrow edits only "
                f"the member's own styles in user_styles/: borrow into one of theirs (python -m app.reaper list), or reap their own "
                f"style (the Video Reaper tab)")
    return (f"{sid}'s theme.py is not the member's own ({tp}): borrow edits only user_styles/{sid}/theme.py - a file of the tool "
            f"stops every update when edited. " + _elsewhere(sid, want, hidden=bool(r.get("hidden"))))


def _under(path, folder_):
    """path is folder_ or inside it (real paths, any case on Windows)"""
    if not path or not folder_:
        return False
    try:
        a, b = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(folder_))
        return a == b or a.startswith(b.rstrip("\\/") + os.sep)
    except (OSError, ValueError):
        return False


def cli(r, argv):
    """python -m app.reaper borrow <id> ... (see _usage) -> exit code"""
    from studio import reapslots as SL
    SL.console_utf8()                                    # (2026-11-15 review 2: a --name in any script crashed the print on a Windows
    sid = r["id"]                                        # pipe AFTER theme.py + devices.json were written - the next step never showed)
    U = _U()
    o, rest, i = {}, [], 0
    while i < len(argv):
        x = argv[i]
        if x in ("--find", "--as", "--name", "--n", "--colors", "--fonts", "--drop") and i + 1 < len(argv):
            o[x[2:]] = argv[i + 1]
            i += 2
            continue
        if x in ("--list", "--no-frame", "--replace"):
            o[x[2:]] = True
        else:
            rest.append(x)
        i += 1
    bad = _target_ok(r, rest[0] if rest else None)       # (after the arguments: the refusal names the asked template's key)
    if bad:
        raise SystemExit(bad)
    if "find" in o:
        return _cli_find(sid, o["find"], int(o.get("n") or 8))
    tp = U.path(sid, "theme.py")
    if not os.path.isfile(tp):
        raise SystemExit(f"{sid} has no theme.py yet: python -m app.reaper scaffold {sid} first (borrow adds to it)")
    txt = open(tp, encoding="utf-8").read()
    try:
        data, span = read_block(txt)
    except ValueError as e:
        raise SystemExit(f"[borrow] {e}")
    data = dict(data or {"colors": "auto", "fonts": "auto", "picks": []})
    if o.get("list"):
        return _cli_list(sid, data, txt)
    if "drop" in o:
        return _cli_drop(sid, tp, txt, data, o["drop"])
    if not rest:
        if "colors" in o or "fonts" in o:                 # the colours / fonts of every borrowed template
            if "colors" in o:
                data["colors"] = _colors_arg(o["colors"])
            if "fonts" in o:
                data["fonts"] = _fonts_arg(o["fonts"])
            return _commit(sid, tp, txt, data, None)
        raise SystemExit(_usage(sid))
    if rest[0].startswith("kit:") and _kit().opens(rest[0]):   # 2026-11-16: Rona Studio kit's devices (studio/reapkit.py, ON since
        return _kit().cli_add(r, rest[0], argv)             # 2026-11-27 - locked, a kit: key gets the answer it always got below; 2026-11-17:
        #                                                     per device - its followers + park may be open alone)
    key = _resolve_key(sid, rest[0])
    w = str(o.get("as") or "").strip()
    if not w:
        raise SystemExit(f"which name in this style? python -m app.reaper borrow {sid} {key} --as {sid}_<what>")
    if not w.startswith(sid + "_") or len(w) <= len(sid) + 1:
        raise SystemExit(f"[borrow] the name must be {sid}_<what> (every template of a style carries its id): --as {sid}_<what>")
    if not W_RX.fullmatch(w):
        raise SystemExit(f"[borrow] {w!r} is no template name a planner can write: lower-case letters, digits and _, 41 characters at "
                         f"most in all (here {len(w)}) - a shorter <what>")
    if w in _own_defs(txt):
        raise SystemExit(f"[borrow] theme.py already has its own {w} - give the borrowed one another name (or delete yours first)")
    picks = _picks(data)
    old = next((p for p in picks if p["w"] == w), None)
    if old and old.get("key") != key and not o.get("replace"):
        raise SystemExit(f"[borrow] {w} is already borrowed for {old.get('key')} - another name, or --replace (or --drop {w} first)")
    from studio import animindex as AI, animtext as AT
    from studio import motion as M
    A = AI.entry(key)
    if not A:
        raise SystemExit(f"[borrow] no animation {key!r} on this PC - python -m app.reaper borrow {sid} --find \"<what the device does>\" "
                         f"lists the keys")
    if A.get("src") not in SOURCES or str(A.get("style") or "").startswith("ab_") or A.get("style") == sid:
        raise SystemExit(f"[borrow] {key} is no catalog / style-pack template (it comes from {A.get('src') or 'a member style'}) - borrow "
                         f"takes the studio's own templates")
    if A.get("keep_name"):
        raise SystemExit(f"[borrow] {key} keeps its own name in every style (the planners' list logic knows it) - use it as it is")
    fn = getattr(M, str(A.get("fn") or ""), None)
    if not callable(fn):
        raise SystemExit(f"[borrow] {key}: its template {A.get('fn')} is not on this PC (its style is not installed)")
    taken = getattr(M, w, None)
    if taken is not None and not getattr(taken, "_reap_borrowed", None):
        raise SystemExit(f"[borrow] {w} is already a template of the studio ({getattr(taken, '__module__', '?')}) - another name")
    p = AT.pick_record(A, sid, set(), _style_entry(A.get("style")), label=o.get("name") or A.get("name"), keep=False, w=w)
    if p.get("w") != w:
        raise SystemExit(f"[borrow] {w}: the Animation Builder refused that name for {key}")
    try:                                                 # (its timing rule: a "title" / "chapter" source starts on the cut)
        if AT._on_cut()(A["fn"]) != AT._on_cut()(w):
            print(f"[borrow] note: {A['fn']} {'starts on the cut' if AT._on_cut()(A['fn']) else 'lands on its word'} but the name {w} "
                  f"{'starts on the cut' if AT._on_cut()(w) else 'lands on its word'} in a plan (studio/tplsync.py) - set its timing with "
                  f"STYLE plan \"lands\" (the video-reaper skill, step 4) or pick a name that says what it is")
    except Exception:                                    # noqa: BLE001
        pass
    if "colors" in o:
        data["colors"] = _colors_arg(o["colors"])
    if "fonts" in o:
        data["fonts"] = _fonts_arg(o["fonts"])
    data["picks"] = [x for x in picks if x["w"] != w] + [p]
    name = (o.get("name") or w[len(sid) + 1:].replace("_", " ")).strip()
    return _commit(sid, tp, txt, data, (p, key, w, name, not o.get("no-frame"), str(A.get("name") or A.get("fn"))))


def _commit(sid, tp, txt, data, new):
    """theme.py written with the new block, loaded to prove it (else put back as it was), then devices.json + the frame"""
    U = _U()
    new_txt = write_block(sid, txt, data)
    _write(tp, new_txt)
    try:
        mod = _load_fresh(sid)
        names = {f.__name__ for f in getattr(mod, "TEMPLATES", []) or []}
        miss = [p["w"] for p in _picks(data) if p["w"] not in names or not callable(getattr(mod, p["w"], None))]
        if miss:
            raise RuntimeError(f"{', '.join(miss)} not in TEMPLATES")
        th = mod.THEME
        th.get("css")                                   # (the join: a source sheet that breaks it shows here)
    except Exception as e:                              # noqa: BLE001 - never leave a theme.py that does not load
        _write(tp, txt)
        try:
            _load_fresh(sid)
        except Exception:                               # noqa: BLE001 - (it did not load before either: check says why)
            pass
        raise SystemExit(f"[borrow] theme.py did not load with it ({type(e).__name__}: {str(e)[:300]}) - theme.py is as it was")
    h = _REG.get(sid)
    if h is not None:
        h.resolve()
    col = dict(h.colors) if h is not None else {}
    fonts = h.fonts if h is not None else "keep"
    say = (f"colours {'its own (keep)' if col.get('preset') == 'original' else ', '.join(f'{k} {col.get(k)}' for k in COLOR_KEYS if col.get(k))}"
           + (f"; fonts: display {fonts.get('display')} / text {fonts.get('text')}" if isinstance(fonts, dict) else f"; fonts: {fonts}"))
    if new is None:
        print(f"[borrow] {sid}: every borrowed template now in {say}")
        return 0
    p, key, w, name, frame, what = new
    dev, how = _devices_add(sid, w, key, name)
    print(f"[borrow] {key} ({what} of {p.get('style_name')}) is now {w} in this style - {say}")
    print(f"  theme.py: its BORROWED block (TEMPLATES, STYLE's planner line); devices.json: device \"{dev.get('name')}\" "
          f"(\"borrowed\": \"{key}\") - {how}")
    sig = [f"{q[0]}" + ("" if q[1] == 0 else f"={json.dumps(q[2]) if len(q) > 2 else '...'}") for q in p.get("sig") or []
           if isinstance(q, (list, tuple)) and q and q[0] != "**"]
    print(f"  its parameters: {', '.join(sig)[:400]}")
    need = [k for k in ("ref", "seen", "ours", "dur") if not dev.get(k)]
    print(f"  next: devices.json \"{dev.get('name')}\" - {'fill its ' + ' / '.join(need) + ' (2 sightings, measured), then ' if need else ''}"
          f"call {w}(ctx, t0, dur, <keyword arguments>) once in demo(hf) at its \"ours\" time -> preview -> compare -> its MATCH.md + "
          f"AUDIT.md lines, like every device")
    if p.get("hand"):
        print(f"  NOTE: it needs pictures no planner can give ({', '.join(p['hand'])}): a hand plan's template, never in the planner text")
    feeds = getattr(getattr(_U()._load(sid), w, None), "_reap_feeds", None) or {}
    if feeds:
        print(f"  it lays the member's \"{'/'.join(sorted(set(feeds.values())))}\" slot file when there is one (python -m app.reaper "
              f"slots {sid}) - else its own")
    if frame:
        out = render_frame(sid, w, U.path(sid, "research", "borrow", f"{w}.png"))
        if out:
            print(f"  a frame of it in this style's colours (its sample values): {out} - LOOK at it")
    return 0


def _kit():
    from studio import reapkit as RK
    return RK


def _kit_rows(sid, what):
    """2026-11-16: Rona Studio kit's devices for what a device does (studio/reapkit.py) - printed after the catalog's; none while the
    kit is locked (the output is then the one it always was)"""
    rows = _kit().find(what)
    if rows:
        print(f"[borrow] Rona Studio kit draws these too, in this style's colours + fonts (a ring / bracket / spotlight follows its "
              f"subject through the shot):")
        for i, x in enumerate(rows, 1):
            print(f"  k{i}. {x['key']}  {x['what']} (matched {', '.join(x['why'])})")
        print(f"  file one: python -m app.reaper borrow {sid} <kit:device> --as {sid}_<what> --name \"<its device name in devices.json>\"")
    return rows


def _cli_find(sid, what, n):
    U = _U()
    rows = find(sid, what, n)
    if not rows:
        if _kit_rows(sid, what):                            # (2026-11-16: nothing in the catalog - the kit may draw it; then phase 3's
            _design_hint(sid)                               #  line, as after every search - 2026-11-16, the phase 2 landing)
            return 0
        print(f"[borrow] nothing in the catalog matches \"{what}\" - try other words (what it shows: map, gauge, phone, zoom, chart ...), "
              f"or build it as a device of its own")
        _design_hint(sid)
        return 0
    print(f"[borrow] the studio's own templates for \"{what}\", best first - LOOK at the frames, then borrow the one that draws the "
          f"device (in this style's colours + fonts):")
    for i, x in enumerate(rows, 1):
        print(f"  {i}. {x['key']}  {x.get('name')} - {x.get('style_name')} ({x.get('kind')}, {x.get('layout')}; matched {', '.join(x['why'])})")
        if x.get("desc"):
            print(f"     {x['desc']}")
        print(f"     frame: {x.get('frame') or '-'}")
    print(f"  borrow one: python -m app.reaper borrow {sid} <key> --as {sid}_<what> --name \"<its device name in devices.json>\"")
    slug = re.sub(r"[^a-z0-9]+", "_", what.lower()).strip("_")[:40] or "find"
    out = sheet(rows, U.path(sid, "research", "borrow", f"find_{slug}.jpg"), what)
    _kit_rows(sid, what)                                # (2026-11-16, the phase 2 landing: the kit's rows above phase 3's line - both
    _design_hint(sid)                                   #  before the LOOK line; 2026-11-16 review: the sheet stays the last line)
    print(f"  LOOK at {out}")
    return 0


def _design_hint(sid):
    """(2026-11-16, Video Reaper phase 3 - ON since 2026-11-27) the line naming the Diagram Designer / 3D grid stage
    (studio/reapdesign.py): only while they are unlocked - locked, this text is the same as before, byte for byte"""
    try:
        from studio import reapdesign as RD
        hint = RD.find_hint(sid)
    except Exception:                                   # noqa: BLE001 - a hint never fails a search
        hint = ""
    if hint:
        print(hint)


def _cli_list(sid, data, txt=""):
    RT = _rt()
    picks = _picks(data)
    if not picks:
        print(f"{sid} borrows no template yet (python -m app.reaper borrow {sid} --find \"<what>\")")
    else:
        print(f"{sid} borrows {len(picks)} template(s) - colours: {json.dumps(data.get('colors') or 'auto')}, fonts: {data.get('fonts') or 'auto'}")
        for p in picks:
            gone = RT.source(p) is None
            print(f"  {p['w']}  <- {p.get('key')} ({p.get('style_name')}'s {p.get('label')}){'  - NOT ON THIS PC: borrow it again or --drop it' if gone else ''}")
    for line in _kit().cli_list_lines(sid, txt):           # 2026-11-16: Rona Studio kit's picks (theme.py's KIT block), locked or not
        print(line)
    return 0


def _cli_drop(sid, tp, txt, data, w):
    picks = _picks(data)
    if not any(p["w"] == w for p in picks):
        got = _kit().cli_drop(sid, tp, txt, w)              # 2026-11-16: a Reaper kit pick (its KIT block) - locked or not: never lock
        if got is not None:                                 # the way out
            return got
        raise SystemExit(f"[borrow] {sid} does not borrow {w} (python -m app.reaper borrow {sid} --list)")
    data["picks"] = [p for p in picks if p["w"] != w]
    _commit(sid, tp, txt, data, None)
    print(f"[borrow] {w} dropped from theme.py - a device in devices.json that used it needs another template (or goes): "
          f"python -m app.reaper check {sid} says which")
    return 0
