# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components components/ + shorts/ (each studio/gtaui/<what>.py names its own source paths)
(https://github.com/echris6/gta-components, commit 81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in
THIRD_PARTY_NOTICES.md). Changes: rebuilt as our own HyperFrames templates (route A) - Python params instead of CONFIG /
data-composition-variables, our fonts and the host style's accent, each step on its spoken word, 2D / CSS / SVG instead of Three.js,
the shot's own footage under every device.

GTA UI - the home of the gta_ui_* devices (2026-11-22, the owner's GO: handoffs/2026-11-22-gta-components.md on the owner's PC): the
game's own UI moments, rewritten from the MIT library echris6/gta-components as our own templates. NO LOOK OF ITS OWN (the owner,
2026-11-22): the 8 GTA styles (studio/styles.py GTA_STYLES) borrow the devices through GTA_BORROW, hf_build.borrow_theme puts THEME's
CSS + fonts on their page and hf_build.borrowed_css paints __A__ in the host style's accent. THEME is never a page theme of its own
(it is not in studio.motion.THEMES).

  studio/gtaui/__init__.py     the kit every device shares (the header line, the honesty chip, the fonts, text fits, seeded values)
                               and the rules of a device module - read it before writing one
  studio/gtaui/<what>.py       ONE FILE PER TEMPLATE, imported here by itself in name order (_load): its gta_ui_* functions become
                               plain functions on studio.motion (motion.py imports this module next to Game Hype), its CSS and FACES
                               join THEME, its PLANNER line(s) reach the GTA planners (studio/styles.py _with_borrow, BORROW_FOR), its
                               demo(D) gets a turn in demo()
  THEME                        {"accent", "hl_h", "css", "faces"}: ONE sheet for every device - each device module's THEME is this
                               very dict, so a page that borrows two devices gets it once
  TEMPLATES, MODULES           what loaded; FAILED = {module: why it was not loaded}, WARN = [what was left out] (both empty = healthy)
  PLANNER, BORROW_FOR          [(template, its planner line)], {template: (the GTA style ids that get it)} - studio/styles.py reads them
  EVERY                        [(template, its line for EVERY style's planner)] - a device module's EVERY text (the end screen: the
                               owner's yes, 2026-11-22), studio/plan_gemini.py style_notes adds it to every style that does not name
                               it yet (the GTA styles get their PLANNER line through GTA_BORROW). Both lists are gathered whatever
                               a switch says; one forced off (its `off` mark: the end screen while studio/gtaui/endscreen.py
                               ENDSCREEN_ON is False) is offered to no planner - studio/styles.py _gta_ui, plan_gemini.house_devices
                               read the mark at every call - and plan_gemini.check_template drops it everywhere; `list` names it OFF
  demo(host="gamehype")        python -m studio.motion_gtaui [demo] [<host style>] -> projects/_motion_demo/gtaui[_<host>]/hf: every
                               device module's demo turn in ONE 16:9 reel on that GTA style's page (its accent, our sheet borrowed the
                               way hf_build borrows it), on Rockstar's official GTA 6 footage only (library/gta6/pack/media - python -m
                               studio.gta6 pack download; the packs' demo rule). The Shorts devices' 9:16 turns live with the Shorts
                               engine's own demo (studio/shortdevices_demo.py).
  python -m studio.motion_gtaui list   what loaded: the templates, their planner lines, anything not loaded or left out
python tools/gta_ui_selftest.py tests the package's auto-import, THIRD_PARTY_NOTICES.md, the LICENSE sentence and the fonts.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import ast, importlib, inspect, json, os, pkgutil, re, shutil, subprocess, sys

from studio import gtaui as U                                      # the package and its kit (it never imports this module)

W, H = 1920, 1080
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "library", "gta6", "pack", "media")       # Rockstar's official GTA 6 pack: the only footage of demo()
ACCENT = "#FF2E93"            # Game Hype's pink - a fallback only: on a page __A__ is always the host style's accent
HEAD_CSS = ("/* " + U.HEADER.format(path="components/ + shorts/ (each studio/gtaui/<what>.py names its own)",
                                    changes="CSS adapted from gta-components' CSS for the GTA UI devices (our class names, "
                                            "the host style's accent, our fonts)") + " */\n")
THEME = {"accent": ACCENT, "hl_h": "100%", "css": HEAD_CSS + U.CSS, "faces": list(U.FACES), "gtaui": True}
TEMPLATES, MODULES, PLANNER, BORROW_FOR, FAILED, WARN = [], [], [], {}, {}, []
EVERY = []                    # [(template, line)]: the devices every style's planner offers (a device module's EVERY - plan_gemini.style_notes)
LINE_RX = re.compile(r'\{\{"type":"(gta_ui_[a-z0-9_]+)"')
_NO_TOP = ("studio.motion", "studio.motion_gtaui")                  # a device module never imports these at its top (they import it)


def _m():
    from studio import motion as M
    return M


# ================================================================================================ the auto-import
def _top_imports(path):
    """the studio.motion / studio.motion_gtaui imports a module file runs when it is imported: at its top level, also inside a
    top-level if / try / with / class block - never the ones inside a function (those run when it is called: the way to do it)"""
    try:
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, ValueError):
        return []                                    # (a syntax error shows when it is imported: FAILED says it)
    bad, todo = [], list(tree.body)
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(n, ast.Import):
            bad += [a.name for a in n.names if a.name in _NO_TOP]
        elif isinstance(n, ast.ImportFrom) and not n.level:
            if n.module in _NO_TOP:
                bad.append(n.module)
            elif n.module == "studio":
                bad += ["studio." + a.name for a in n.names if "studio." + a.name in _NO_TOP]
        for part in ("body", "orelse", "finalbody", "handlers"):
            sub = getattr(n, part, None)
            if isinstance(sub, list):
                todo.extend(sub)
    return sorted(set(bad))


def _defines(mod):
    """the gta_ui_* templates a module defines itself, in its own order: functions named gta_ui_<what> taking (ctx, t0, dur, ...)"""
    out = []
    for n, f in list(vars(mod).items()):
        if not (n.startswith("gta_ui_") and inspect.isfunction(f) and f.__module__ == mod.__name__):
            continue
        try:
            first = list(inspect.signature(f).parameters)[:3]
        except (TypeError, ValueError):
            first = []
        if first != ["ctx", "t0", "dur"]:
            WARN.append(f"{mod.__name__}.{n}: not a template (its first parameters must be ctx, t0, dur) - left out")
            continue
        out.append(f)
    return out


def _lines(mod, names, attr="PLANNER"):
    """a module's PLANNER (or EVERY) text -> [(template, line)]: each line in GTA_BORROW's format ('  {{"type":"gta_ui_<what>",...}}
    ...', doubled braces) naming one of the module's own templates; anything else is left out and said (WARN)"""
    txt = getattr(mod, attr, "") or ""
    if not isinstance(txt, str):
        WARN.append(f"{mod.__name__}: {attr} is not text - left out")
        return []
    out = []
    for raw in txt.strip("\n").splitlines():
        ln = raw.strip()
        if not ln:
            continue
        m = LINE_RX.match(ln)
        if not m or m.group(1) not in names:
            WARN.append(f"{mod.__name__}: a {attr} line that does not start with one of its own templates "
                        f"('{{{{\"type\":\"gta_ui_...\"'): {ln[:70]!r} - left out")
            continue
        if re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", ln)):
            WARN.append(f"{mod.__name__}: a {attr} line with a single brace (GTA_BORROW doubles every one - the planner text goes "
                        f"through str.format()): {ln[:70]!r} - left out")
            continue
        out.append((m.group(1), "  " + ln))
    return out


def _for(mod, names):
    """a module's BORROW_FOR: (style ids) for all its templates, or {template: (style ids)} -> {template: (style ids)}"""
    bf = getattr(mod, "BORROW_FOR", None)
    ids = lambda v: isinstance(v, (list, tuple)) and v and all(isinstance(x, str) and x for x in v)     # noqa: E731
    if bf is None:
        return {}
    if ids(bf):
        return {n: tuple(bf) for n in names}
    if isinstance(bf, dict) and all(k in names and ids(v) for k, v in bf.items()):
        return {k: tuple(v) for k, v in bf.items()}
    WARN.append(f"{mod.__name__}: BORROW_FOR is not a list of GTA style ids (or {{template: [ids]}} for its own templates) - all 8 get it")
    return {}


def _faces(mod):
    out = []
    for fc in getattr(mod, "FACES", None) or ():
        if not (isinstance(fc, (list, tuple)) and len(fc) == 3 and all(isinstance(x, (str, int)) and str(x) for x in fc)
                and os.path.isfile(os.path.join(U.FONTS, str(fc[1])))):
            WARN.append(f"{mod.__name__}: FACES {fc!r} is not (family, a file of library/fonts, weight) - left out")
            continue
        out.append((str(fc[0]), str(fc[1]), str(fc[2])))
    return out


def _load():
    """import every module of studio/gtaui (name order; files starting with _ are helpers, never loaded here) and register what it
    defines. A module that fails to import, or imports studio.motion / this module at its top, is NOT loaded (FAILED says why - one
    broken device never stops the studio); a template whose name another module took, a bad PLANNER line / FACES / BORROW_FOR are left
    out (WARN). Every device module's THEME becomes THEME (hf_build.borrow_theme reads a template's module THEME)."""
    taken = {}
    parts = []
    for info in sorted(pkgutil.iter_modules(U.__path__), key=lambda m: m.name):
        name = info.name
        full = f"{U.__name__}.{name}"
        if info.ispkg or name.startswith("_") or not name.isidentifier():
            continue
        src = os.path.join(getattr(info.module_finder, "path", "") or "", name + ".py")
        bad = _top_imports(src) if os.path.isfile(src) else []
        if bad:
            FAILED[full] = (f"it imports {' and '.join(bad)} at its top (they import this package) - import it inside the template: "
                            "def _m(): from studio import motion as M; return M")
            print(f"[gtaui] {name}: not loaded - {FAILED[full]}")
            continue
        try:
            mod = importlib.import_module(full)
        except Exception as e:                       # noqa: BLE001 - one broken device never stops the studio (said; the selftest fails)
            FAILED[full] = f"{type(e).__name__}: {e}"
            print(f"[gtaui] {name}: not loaded - {FAILED[full]}")
            continue
        if getattr(getattr(mod, "__spec__", None), "_initializing", False):
            FAILED[full] = ("it was still loading when this package was read (it imports studio.motion / studio.motion_gtaui through "
                            "another module at its top) - import them inside the template")
            print(f"[gtaui] {name}: not loaded - {FAILED[full]}")
            continue
        own = vars(mod).get("THEME")
        if own is not None and not (isinstance(own, dict) and own.get("gtaui")):
            WARN.append(f"{full}: a THEME of its own is replaced by the shared sheet (no look of its own: its classes go in CSS = \"...\")")
        fns = []
        for f in _defines(mod):
            if f.__name__ in taken:
                WARN.append(f"{full}: {f.__name__} is already {taken[f.__name__]}'s - left out")
                continue
            taken[f.__name__] = full
            fns.append(f)
        names = {f.__name__ for f in fns}
        css = getattr(mod, "CSS", "") or ""
        if not isinstance(css, str):
            WARN.append(f"{full}: CSS is not text - left out")
            css = ""
        if css.strip():
            parts.append(f"\n/* studio/gtaui/{name}.py */\n{css.strip()}\n")
        for fc in _faces(mod):
            if fc not in THEME["faces"]:
                THEME["faces"].append(fc)
        PLANNER.extend(_lines(mod, names))
        EVERY.extend(_lines(mod, names, "EVERY"))
        BORROW_FOR.update(_for(mod, names))
        mod.THEME = THEME
        for f in fns:
            TEMPLATES.append(f)
            globals()[f.__name__] = f
        MODULES.append(mod)
    THEME["css"] = HEAD_CSS + U.CSS + "".join(parts)
    M = sys.modules.get("studio.motion")             # (studio.motion already loading or loaded: give it every template now too -
    if M is not None:                                #  motion.py copies TEMPLATES when it imports this module)
        for f in TEMPLATES:
            setattr(M, f.__name__, f)


# ================================================================================================ the demo reel
class Reel:
    """what a device module's demo(D) gets: ONE 16:9 reel on a GTA style's page (demo()). Footage = Rockstar's official GTA 6 pack
    only (the packs' demo rule: never GTA 5, another creator's capture or the library's sample shots).
      D.ctx                       the page's studio.motion Ctx (the host style's theme and accent)
      D.t                         the reel's time so far (foot() moves it on; after a card that draws its own picture from a take -
                                  its bg -, add the card's length to it yourself)
      D.clip(name, video, at, dur, slow=1.0) -> file    a take of library/gta6/pack/media/<video>.mp4 from `at` s (shots.json times),
                                  framed the way a member's video frames that moment (gtakit.pack_vf)
      D.still(name, video, at) -> file                  one frame of it, framed the same way
      D.foot(src, dur) -> t0      the next shot: src as full-frame footage for dur s, with the packs' slow push
      D.say(text, t0, step=0.32)  the narrator says `text` from t0, a word every `step` s - the reel's words.json, so gtakit.when /
                                  times land each step on its word as in a video
      D.call(fn, t0, dur, **kw)   draws a template (and marks it shown: demo() names any template no turn showed)"""

    def __init__(self, ctx, hf):
        self.ctx, self.hf = ctx, hf
        self.t = 0.0
        self.words = []
        self.shown = []

    def _pack(self, video):
        src = os.path.join(PACK, f"{video}.mp4")
        if not os.path.isfile(src):
            raise SystemExit(f"[gtaui] the demo shows Rockstar's official GTA 6 footage only and {src} is not on this PC: "
                             "python -m studio.gta6 pack download")
        return src

    def clip(self, name, video, at, dur, slow=1.0):
        from studio import gtakit as K
        src, out = self._pack(video), os.path.join(self.hf, "src", f"{name}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at}", "-i", src, "-t", f"{dur + 0.1}", "-an",
                        "-vf", K.pack_vf(video, at, slow=slow, blend=slow > 1.0, out=out), "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", out], check=True)
        return out

    def still(self, name, video, at):
        from studio import gtakit as K
        src, out = self._pack(video), os.path.join(self.hf, "src", f"{name}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at}", "-i", src, "-frames:v", "1",
                        "-vf", K.pack_vf(video, at, still=True, out=out), "-q:v", "2", out], check=True)
        return out

    def foot(self, src, dur, push=1.03):
        b = self.ctx.bg(src, self.t, dur, move="none")
        self.ctx.js.append(U.script(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{self.t:.3f});'))
        a = self.t
        self.t += float(dur)
        return a

    def say(self, text, t0, step=0.32):
        new = []
        for k, w in enumerate(str(text or "").split()):
            s = round(float(t0) + k * float(step), 3)
            new.append({"w": w, "s": s, "e": round(s + float(step) * 0.9, 3)})
        self.words = sorted(self.words + new, key=lambda x: x["s"])
        end = max([self.t] + [x["e"] for x in self.words])
        with open(os.path.join(os.path.dirname(os.path.abspath(self.hf)), "words.json"), "w", encoding="utf-8") as f:
            json.dump({"duration": round(end, 3), "words": self.words}, f)
        return new

    def call(self, fn, t0, dur, **kw):
        from studio import gtakit as K
        K.begin(self.ctx)
        r = fn(self.ctx, t0, dur, **kw)
        self.shown.append((fn.__name__, round(float(t0), 2)))
        return r


def demo(host="gamehype", out=None):
    """every device module's demo turn in ONE 16:9 reel on a GTA style's page (host = its theme id: gamehype or a GTA pack's), our
    sheet borrowed exactly the way hf_build borrows it (borrow_theme -> _motion_css: the host's accent, its CSS after ours) -> the hf
    folder (projects/_motion_demo/gtaui[_<host>]/hf, or out); None when no device module has a demo turn yet"""
    M = _m()
    if host not in M.THEMES:
        raise SystemExit(f"[gtaui] {host!r} is not a style theme on this PC - one of the GTA styles: gamehype, gta_countdown, gta_atlas, "
                         "gta_guide, gta_reveal, gta_doc, gta_recap, gta_briefing")
    turns = [m for m in MODULES if callable(getattr(m, "demo", None))]
    if not turns:
        print("[gtaui] no GTA UI device has a demo turn yet (studio/gtaui/ holds no device module) - nothing to show")
        return None
    hf = out or os.path.join(ROOT, "projects", "_motion_demo", "gtaui" + ("" if host == "gamehype" else "_" + host), "hf")
    shutil.rmtree(hf, ignore_errors=True)
    os.makedirs(os.path.join(hf, "src"), exist_ok=True)
    try:
        os.remove(os.path.join(os.path.dirname(os.path.abspath(hf)), "words.json"))
    except OSError:
        pass
    ctx = M.Ctx(hf, theme=host)
    D = Reel(ctx, hf)
    for m in turns:
        m.demo(D)
    from studio import hf_build as HB
    for f in TEMPLATES:
        HB.borrow_theme(ctx, f)                      # (one sheet: borrowed once, whatever the number of devices)
    # the page's reset + body rules first, as on a member's page (hf_build's own sheet starts with them): _motion_css skips
    # motion.CSS's reset, and without its box-sizing the objective's chip sat 24 px inside its panel on this reel only (2026-11-23 review)
    css = M.CSS[:M.CSS.index(".clip{")] + HB._motion_css(ctx)
    page = re.sub(r"<style>.*?</style>", lambda _m_: "<style>" + css + "</style>", M.page(ctx, D.t), count=1, flags=re.S)
    with open(os.path.join(hf, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    seen = {n for n, _t in D.shown}
    missing = [f.__name__ for f in TEMPLATES if f.__name__ not in seen]
    print(f"[gtaui] demo {D.t:.1f}s on {host}'s page, {len(D.shown)} device call(s) -> {hf}"
          + (f" - not in the reel: {', '.join(missing)}" if missing else ""))
    return hf


def report():
    print(f"[gtaui] {len(TEMPLATES)} template(s) from {len(MODULES)} device module(s) of studio/gtaui/")
    for f in TEMPLATES:
        print(f"  {f.__name__:28} {f.__module__}  <- {U.ported(f) or 'NO HEADER LINE'}")
    for n, ln in PLANNER:
        print(f"  planner {n} -> {', '.join(BORROW_FOR.get(n, ('every GTA style',)))}: {ln.strip()[:110]}")
    for n, ln in EVERY:
        print(f"  planner {n} -> every other style (plan_gemini.style_notes): {ln.strip()[:110]}")
    for f in TEMPLATES:                              # (a template switched off for now: offered to no planner, dropped from every plan)
        mark = getattr(f, "off", None)
        why = mark() if callable(mark) else None
        if why:
            print(f"  OFF {f.__name__}: {why}")
    for k, v in FAILED.items():
        print(f"  NOT LOADED {k}: {v}")
    for w in WARN:
        print(f"  LEFT OUT {w}")


def cli(argv):
    if argv[:1] == ["list"]:
        report()
    elif argv[:1] in (["-h"], ["--help"], ["help"]):
        print(__doc__)
    else:
        a = argv[1:] if argv[:1] == ["demo"] else argv
        demo(a[0] if a else "gamehype")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # (a title with an emoji prints as "?" on a cp1252 console, never a crash)
    from studio import motion_gtaui as _gu           # python -m runs this file as __main__: the CLI works on the ONE copy studio.motion
    _gu.cli(sys.argv[1:])                            # imports (never a second load of the device modules)
else:
    _load()
