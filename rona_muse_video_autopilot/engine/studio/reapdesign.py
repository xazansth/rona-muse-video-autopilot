# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER PHASE 3 - THE DIAGRAM DESIGNER + THE 3D GRID STAGE in a reaped style (2026-11-16, the reaper style-match gap's phase 3:
rona-admin status/2026-11-14-reaper-style-match-gap.md). About half of a GTA 6 channel's graphics were a NEW animated diagram per
sentence (maps with pins, gauges, phone screens, 3D street diagrams, figures, charts), plus a dark grid floor whose camera orbits
labelled objects - and no reap could rebuild either. Two studio-drawn devices now do, in any reaped style's own colours + fonts:
  diagram   studio/diagram.py    ONE generic template draws any SCENE a planner writes for a sentence (pins, zones, roads, streets,
                                 buildings, figures, arrows, labels, gauges, phones, charts, stats, cards) - each element on its word
  stage     studio/gridstage.py  a perspective grid floor with labelled objects rising on it and an orbit / dolly camera

THE ONE SWITCH - ON since 2026-11-27 (the owner's "switch everything on"; False = locked for everyone; studio/cloud.py's pattern):
  UNLOCKED below (shipped True) - or, only while it is False, a tester's RONA_REAPER_P3_UNLOCK=1 / true / yes / on, read the way
  netproxy._get reads a PC switch (.env's last line first, then the environment) by _env_value below, without importing netproxy
  (2026-11-16 review: a locked `borrow --find` imported netproxy + the two drawing modules to print nothing - studio/diagram.py and
  studio/gridstage.py now load only when a device is drawn, planned or shown). The GTA channel re-reap (the live test) turns it on
  with that line; the unlock (2026-11-27) = the commit setting UNLOCKED = True with its What's new entry and the video-reaper skill's
  lines (none while it was locked). Its checklist (2026-11-16 review), each item done in that commit:
    - tools/reaper_design_selftest.py's lock checks flip in it: 1's "UNLOCKED = False" (the shipped module) and its fresh process's
      "False False", 6's status (LOCKED) and "no What's new entry while it is locked" - they become the unlocked ones;
    - tools/reaper_borrow_selftest.py run with the switch on (also on the PC whose .env had the live test's line): `borrow --find`
      prints its one design line right BEFORE its "LOOK at <sheet>" line, which stays the last line that suite reads;
    - tools/reaper_kit_selftest.py's three Designer lock checks flip in it too: its "shipped" (reapdesign's UNLOCKED = False),
      "no skill names the Diagram Designer" and "nothing of the Designer in What's new";
    - What's new + the video-reaper skill's lines (tools/claude_md_selftest.py's size guard).
  Locked: `add` refuses (LOCKED_MSG); a DESIGNED block already in a theme.py (written while it was unlocked) draws nothing - each call
  says so in the build log - and adds no planner line, no catalog name: every video, style, reap and test exactly as before
  (tools/reaper_design_selftest.py 2: byte for byte against copies written from the code before phase 3). Nothing of phase 3 is ever
  on studio.motion unless a style's own theme.py carries the block.
  Unlocked: `add` writes the block; its templates draw; STYLE's planner gets each device's scene schema + examples; `app.reaper borrow
  <id> --find` names the commands (studio/reapborrow.py).

How a reaped style reaches them:
  the reap      a graphic the channel draws NEW for many sentences (a diagram per line) or its grid floor is ONE device of the style:
                `python -m studio.reapdesign add <id> diagram --as <id>_diagram --name "<its device name>"` (or `stage --as
                <id>_grid3d`) writes theme.py's DESIGNED block + the devices.json device ({"template": "<id>_<what>", "designed":
                "diagram"}; a one-off of that name becomes it, its sightings kept - a text one-off's '(v1_w2 63.8)' too, read as
                app.reaper check reads it, and add names them or says it named none) + a frame of it in the style's colours
                (research/design/<id>_<what>.png - LOOK at it). Then like every device: its ref / seen / ours, a call in demo(), the
                preview, compare, MATCH.md + AUDIT.md.
  the planners  STYLE = _RD.style(...) appends each device's planner lines (its scene schema + 3 examples for the diagram, 1 for the
                stage; braces doubled - plan_gemini._braces): Gemini's plan, the planner agents and the graphics agents
                (plan_agents._style_block, the catalog row of plan_gemini._style_catalog: "pure graphic") place it on a sentence with
                a scene; check_template keeps a member style's template as written. The graphics merge's "said in that shot"
                check reads the numbers its items show (wrapper._reap_shown -> diagram.shown / gridstage.shown, read by
                plan_gemini.unsaid_numbers; 2026-11-16 review) - locked it shows none: the merge as before.
  hf_build      renders it like any template of the style (getattr(studio.motion, <id>_<what>)): its wrapper passes the style's look
                (look(): reapborrow.palette + font_target) and, on a "map" backdrop, the member's map slot file + its credit
                (studio/reapslots.py); under a diagram on its stage / plain backdrop (and any device that takes own_stage) it
                first draws the style's OWN stage, on track 11 or lower: its stage template (devices.json's "helpers" names it, else
                one of its TEMPLATES), else its stage rule + the layers its CSS lays in it (nebulae, star dust) - the device stands
                on it on a clear stage (own_stage / stage_under, 2026-11-26); fn.line_times = True: each item on its own word
                (tplsync.line_times); a scene with nothing it can draw raises ValueError - hf_build rolls it back and the shot keeps
                its own picture.

The map backdrop (2026-11-26, the release fixes' Fix 6): a diagram's "map" lays the member's map slot file + its credit chip; with
none, a GTA style - its STYLE's or its request's niche / name names GTA / Grand Theft Auto / Leonida / Vice City (game_style, a
regex of its own: never studio/gta6.py) - gets the studio's own painted Leonida map (game_map = GAME_MAP: the Neon Atlas pack's
assets/leonida_color_2k.jpg, drawn from the public-domain coastline); any other style keeps the drawn map.

theme.py's block (written by add / drop - never by hand):
  # ============================================================ DESIGNED (python -m studio.reapdesign add - studio/reapdesign.py)
  DESIGNED = {'picks': [{'w': '<id>_diagram', 'device': 'diagram', 'name': '<device name>'}, ...]}
  from studio import reapdesign as _RD
  <id>_diagram = _RD.template(ID, DESIGNED, "<id>_diagram")
  TEMPLATES = list(TEMPLATES) + [<id>_diagram]
  STYLE = _RD.style(ID, STYLE, DESIGNED)
  # ============================================================ END DESIGNED
Console:
  python -m studio.reapdesign status                          LOCKED / UNLOCKED, and how a tester unlocks it
  python -m studio.reapdesign schema [diagram|stage]          the scene schemas + their examples (what the planners get)
  python -m studio.reapdesign add <id> diagram|stage --as <id>_<what> [--name "<device name>"] [--replace] [--no-frame]
  python -m studio.reapdesign list <id>  |  drop <id> <id>_<what>
  python -m studio.reapdesign sample <out folder> [--secs 4] [--style <id>]  a small synthetic render of every device + its frames,
                                                              in that reaped style's own look (compare them with the channel's
                                                              reference frames), on its own stage; without --style a made-up look
Selftest: python tools/reaper_design_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, inspect, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _dg():
    """studio/diagram.py - loaded only when a device is drawn, planned or shown (2026-11-16 review: never for the switch alone)"""
    from studio import diagram as DG
    return DG


def _gs():
    from studio import gridstage as GS
    return GS


# ------------------------------------------------------------------ the one switch (locked until tested 2026-11-16, ON 2026-11-27)
UNLOCKED = True                                     # the Diagram Designer + 3D grid stage for every reaped style - ON (2026-11-27,
#                                                     the owner's "switch everything on"); False = locked for everyone (a tester
#                                                     then unlocks it: RONA_REAPER_P3_UNLOCK=1)
ENV = "RONA_REAPER_P3_UNLOCK"                        # a tester's switch, read only while UNLOCKED is False
LOCKED_MSG = ("The Diagram Designer and the 3D grid stage are locked until tested (Video Reaper phase 3) - build that device as a "
              "template of the style's own, or borrow one the studio has (python -m app.reaper borrow <id> --find \"<what>\")")
BLOCK_START = "# ============================================================ DESIGNED (python -m studio.reapdesign add - studio/reapdesign.py)"
BLOCK_END = "# ============================================================ END DESIGNED"
DEVICES = {                                         # (fn / line / examples / shown load their module when called - _dg / _gs)
    "diagram": {"name": "Diagram designer", "fn": lambda: _dg().diagram_scene, "line": lambda w: _dg().planner_line(w),
                "examples": lambda: _dg().EXAMPLES, "shown": lambda: _dg().shown, "as": "diagram", "feeds": {"map_img": "map"}, "dur": 6.0,
                "what": "a NEW picture-explainer per sentence: map pins, zones, roads, streets, buildings, figures, arrows, labels, gauges, "
                        "phone screens, charts, counting numbers, cards - each element on its word"},
    "stage": {"name": "3D grid stage", "fn": lambda: _gs().grid_stage, "line": lambda w: _gs().planner_line(w),
              "examples": lambda: _gs().EXAMPLES, "shown": lambda: _gs().shown, "as": "grid3d", "feeds": {}, "dur": 6.0,
              "what": "a dark grid floor in perspective, labelled pins / buildings / zones / routes / figures rising on it, an orbit / "
                      "dolly camera - for where-things-are sentences"},
}
_HIDDEN = ("look", "map_img", "credit", "own_stage",
           "game_map")  # what the wrapper gives the template itself: never a planner's parameter
_LOOKS = {}
_STAGES = {}                                        # (own_stage's answers per theme.py + devices.json: names, never a function)


def _env_value(name):
    """a PC switch's value the way netproxy._get reads it - .env's LAST `name=` line (RONA_NETPROXY_ENV's file instead when a selftest
    sets one; an empty value there beats the environment), else the environment - without importing netproxy (2026-11-16 review: a
    locked borrow --find imported it for this one read). tools/reaper_design_selftest.py 7.2 holds it to netproxy._get's answers"""
    path = os.environ.get("RONA_NETPROXY_ENV") or os.path.join(ROOT, ".env")
    pat = re.compile(rb"\s*(?:export\s+)?" + re.escape(name.encode()) + rb"\s*=")
    try:
        hits = [ln for ln in open(path, "rb").read().splitlines() if pat.match(ln)]
    except OSError:
        hits = []
    if hits:
        v = hits[-1].split(b"=", 1)[1].strip().decode("utf-8", "replace")
        return v[1:].split(v[0], 1)[0].strip() if v[:1] in ("'", '"') else re.split(r"\s+#", v, 1)[0].strip()
    return os.environ.get(name, "").strip()


def _switch(name):
    """a tester's switch: 1 / true / yes / on, read NOW (.env's line first, then the environment: _env_value)"""
    try:
        v = _env_value(name)
    except Exception:                                # noqa: BLE001 - a settings read never unlocks by accident
        v = os.environ.get(name) or ""
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def unlocked():
    """THE one switch every place asks: UNLOCKED, or - while it is False - a tester's RONA_REAPER_P3_UNLOCK=1"""
    if UNLOCKED:
        return True
    return _switch(ENV)


def _U():
    from studio import user_styles as U
    return U


def _RB():
    from studio import reapborrow as RB
    return RB


def _ac():
    from studio import animcolor as AC
    return AC


# ================================================================================================ the style's look
_STAGE_NAME = re.compile(r"stage|backdrop|background|paper|page|board|canvas|scene|desk|wall|world|(?:^|[-_])bg(?:$|[-_\d])", re.I)
_NOT_STAGE = re.compile(r"flash|dim|tint|wash|haze|vig|shade|spot|glare|flare|fade|blur|mask|overlay|glass|card|panel|chip|pill|badge|"
                        r"btn|button|label|title|caption|shadow", re.I)
_STAGE_WORD = re.compile(r"(?:^|_)(?:stage|backdrop|background|bg|paper|page|board|canvas|scene|desk|wall|world)s?(?:_|$|\d)", re.I)
#   (2026-11-27, the Designer's release review: a stage TEMPLATE's <what> holds a stage word as a WHOLE word - _STAGE_NAME's search
#    took a defaulted <id>_wallet / _dashboard / _keyboard for the style's stage; CSS class names - stage_rule - keep _STAGE_NAME)
_FULL = re.compile(r"(?:^|[;{\s])inset\s*:\s*0(?:px)?\s*(?:;|$|!)|width\s*:\s*1920px", re.I)


def _full(body):
    """a rule that fills its frame: inset:0, a 1920 px width, width + height 100 %, or left / top / right / bottom all 0"""
    b = str(body or "")
    side = lambda k: re.search(r"(?:^|[;{\s])%s\s*:\s*0(?:px)?\s*(?:;|$|!)" % k, b, re.I) is not None   # noqa: E731
    return bool(_FULL.search(b) or (re.search(r"(?:^|[;{\s])width\s*:\s*100%", b, re.I) and re.search(r"(?:^|[;{\s])height\s*:\s*100%", b, re.I))
                or all(side(k) for k in ("left", "top", "right", "bottom")))
_COLOR = re.compile(r"#[0-9A-Fa-f]{8}\b|#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3,4}\b|rgba?\(\s*[\d.]+%?\s*[, ]\s*[\d.]+%?\s*[, ]\s*[\d.]+%?\s*"
                    r"(?:[,/]\s*[\d.]+%?\s*)?\)")


def _colors(body, alpha_min):
    """the (#RRGGBB, alpha) of a rule's background declarations whose alpha is alpha_min or more"""
    out = []
    for m in re.finditer(r"background(?:-color|-image)?\s*:\s*([^;]+)", body or "", re.I):
        for c in _COLOR.finditer(m.group(1)):
            s, a = c.group(0), 1.0
            if s.startswith("#") and len(s) in (5, 9):
                a = int(s[-1] * 2 if len(s) == 5 else s[-2:], 16) / 255
            elif s.lower().startswith("rgba") or "/" in s:
                parts = re.split(r"[,/\s]+", s[s.find("(") + 1:-1].strip())
                if len(parts) >= 4:
                    try:
                        a = float(parts[3].rstrip("%")) / (100 if parts[3].endswith("%") else 1)
                    except ValueError:
                        a = 1.0
            hx = _ac().norm(s if not (s.startswith("#") and len(s) == 9) else s[:7])
            if hx and a >= alpha_min:
                out.append((hx, a))
    return out


def _base(body):
    """the opaque colour a rule lays first - its background-color, else a plain colour of its background shorthand (outside any
    gradient / url()) - or '' (a ruled paper's lines in its background-image are never its page)"""
    found = {}
    for m in re.finditer(r"background(-color)?\s*:\s*([^;]+)", body or "", re.I):
        v, out, depth = m.group(2), [], 0
        for i, ch in enumerate(v):                       # (the declaration without its gradients' / url()'s insides)
            if ch == "(" and (depth or re.search(r"(?:gradient|url)$", v[:i], re.I)):
                depth += 1
                continue
            if ch == ")" and depth:
                depth -= 1
                continue
            if not depth:
                out.append(ch)
        cols = _colors("background:" + "".join(out), 0.85)
        if cols:
            found["color" if m.group(1) else "short"] = cols[-1][0]
    return found.get("color") or found.get("short") or ""


def _own_rules(own):
    """[(selector list, body)] of a style's own CSS (its THEME's "css") - None when it cannot be read"""
    try:
        return [(h, b) for h, b in _ac().rules(str((own or {}).get("css") or "")) if b]
    except Exception:                                    # noqa: BLE001
        return None


def stage_rule(own, src=""):
    """(class, body) of a style's own full-frame STAGE rule - a class named stage / backdrop / bg / paper / page / board / canvas /
    scene ..., never a flash / dim / tint / card / glass ..., with an opaque background; the one its templates use most (src: its
    theme.py's text) - or ('', '') when it has none. stage_of reads its colours, own_stage draws it (2026-11-26: split out of
    stage_of, whose answers stay as they were)"""
    css = str((own or {}).get("css") or "")
    cands = []
    for head, body in _own_rules(own) or []:
        for sel in (s.strip() for s in head.split(",")):
            m = re.fullmatch(r"\.([A-Za-z_][\w-]*)", sel)
            if not m or not _STAGE_NAME.search(m.group(1)) or _NOT_STAGE.search(m.group(1)) or not _full(body):
                continue
            if _colors(body, 0.85):
                n = max(0, str(src or "").count(m.group(1)) - css.count(m.group(1)))
                cands.append((n, -len(cands), m.group(1), body))
    return max(cands)[2:] if cands else ("", "")


def stage_of(own, src=""):
    """(stage, tone) of a style's own CSS - 2026-11-16 review: a reaped style's stage was its darkest frequent colour (a glass card's
    fill), so a plum stage with purple nebulae drew on near-black + peach and a cream page on its ink. Its full-frame STAGE rule (a
    class named stage / backdrop / bg / paper / page / board / canvas / scene ..., never a flash / dim / tint / card / glass ...)
    with an opaque background - the one its templates use most (src: its theme.py's text) - gives the stage (its base colour: its
    background-color / a plain colour, never a ruled paper's lines; else its gradient's middle colour by lightness); the most
    saturated mid-tone colour of that rule and its own children (nebulae, glows) gives its tone. ('', '') when it has none."""
    AC = _ac()
    css = str((own or {}).get("css") or "")
    try:
        rules = [(h, b) for h, b in AC.rules(css) if b]
    except Exception:                                    # noqa: BLE001
        return "", ""
    name, body = stage_rule(own, src)                    # (2026-11-26: split out - own_stage draws the same rule)
    if not name:
        return "", ""
    cols = _colors(body, 0.85)
    by_l = sorted({hx for hx, _a in cols}, key=lambda hx: AC.hls(hx)[1])
    stage = _base(body) or by_l[(len(by_l) - 1) // 2]   # (its base colour, else its gradient's middle one by lightness)
    glows = list(_colors(body, 0.35))
    for head, b2 in rules:
        if any(re.match(r"\.%s(?:[\s:.>#\[]|$)" % re.escape(name), s.strip()) and s.strip() != "." + name for s in head.split(",")):
            glows += _colors(b2, 0.35)
    best, tone = 0.0, ""
    for hx, a in glows:
        _h, l, s = AC.hls(hx)
        if 0.12 <= l <= 0.7 and s >= 0.18 and s * a > best:
            best, tone = s * a, hx
    return stage, tone


def look(sid, mod=None):
    """the colours + fonts a designed device draws in: the style's OWN palette (reapborrow.palette: accent, its second colour, light,
    dark - never a borrowed sheet's), its stage (THEME background, else its own stage rule - stage_of: light or dark -, else its
    darkest frequent colour) with its tone (the stage's own glow) and its faces (reapborrow.font_target: its big type's family as its
    display face, its small type's as its text face, + the files its text face is drawn from: diagram.py measures its texts in them)
    -> diagram.finish_look's dict. Cached per theme.py."""
    U = _U()
    try:
        key = (sid, os.path.getmtime(U.path(sid, "theme.py")))
    except OSError:
        key = (sid, None)
    if key in _LOOKS:
        return dict(_LOOKS[key])
    RB = _RB()
    if mod is None:
        mod = sys.modules.get(f"user_style_{sid}")
        if mod is None:
            try:
                mod = U._load(sid)
            except Exception:                            # noqa: BLE001 - (no style: the defaults)
                mod = None
    th = getattr(mod, "THEME", None) if mod is not None else None
    own = th._own if isinstance(th, RB.Theme) else (th if isinstance(th, dict) else {})
    try:
        pal = RB.palette(sid, own, mod) or {}
    except Exception:                                    # noqa: BLE001
        pal = {}
    try:
        ft = RB.font_target(sid, own) or {}
    except Exception:                                    # noqa: BLE001
        ft = {}
    DG = _dg()
    try:
        src = open(U.path(sid, "theme.py"), encoding="utf-8", errors="replace").read()
    except OSError:
        src = ""
    st_own, tone = stage_of(own, src)                    # (2026-11-16 review: the style's own stage rule, light or dark)
    bg = DG._hex(own.get("background"), "") or st_own
    light = pal.get("light") or next((hx for hx, _n in (pal.get("roles") or {}).get("grey") or [] if DG.lum(hx) > 0.7), None)   # (an
    #                                                       off-white the palette files as a grey - its own, never a stock white)
    try:
        faces = [tuple(map(str, f[:3])) for f in own.get("faces") or [] if isinstance(f, (list, tuple)) and len(f) >= 3] + RB._base_faces()
    except Exception:                                    # noqa: BLE001
        faces = []
    lk = DG.finish_look({"accent": pal.get("accent") or own.get("accent"), "accent2": pal.get("accent2"), "light": light,
                         "dark": pal.get("dark"), "stage": bg or pal.get("dark"), "tone": tone, "display": ft.get("display"),
                         "text": ft.get("text"), "faces": ft.get("faces"),
                         "files": [f for f in faces if f[0] == (ft.get("text") or "Mont")]})
    _LOOKS[key] = lk
    return dict(lk)


# ------------------------------------------------------------------ the style's OWN stage (2026-11-26)
# A reaped channel's graphics stand on ITS stage - the GTA channel's plum glow, its nebulae and star dust - and a designed device
# drew the studio's ground over the whole frame (its stage colour's radial + a faint grid). Its wrapper now draws the style's own
# stage first, under the device (own_stage says how, stage_under draws it), and the diagram lays a clear stage on it
# (diagram_scene's own_stage: no grid, no vignette); a map / grid / footage backdrop keeps its own ground
def _style_mod(sid, mod=None):
    """the style's loaded theme.py, as look() finds it - None when there is none"""
    if mod is None:
        mod = sys.modules.get(f"user_style_{sid}")
        if mod is None:
            try:
                mod = _U()._load(sid)
            except Exception:                            # noqa: BLE001 - (no style: no stage of its own)
                mod = None
    return mod


def _stage_tpl(sid, name, fn):
    """theme.py's <name> (fn) draws the style's own stage: its <what> part holds a stage name as a WHOLE word of it (_STAGE_WORD -
    stage, night_bg, paper; never inside another word, a wallet / dashboard / keyboard: 2026-11-27), never a _NOT_STAGE one, a call
    with (ctx, t0, dur) alone draws it (every other parameter defaulted) - never a designed / borrowed / kit wrapper (each draws a
    device of its own: a designed one would draw itself under itself)"""
    what = name[len(sid) + 1:] if name.startswith(sid + "_") else name
    if not callable(fn) or not _STAGE_WORD.search(what) or _NOT_STAGE.search(what):
        return False
    if any(getattr(fn, x, None) for x in ("_reap_designed", "_reap_borrowed", "_reap_kit")):
        return False
    try:
        inspect.signature(fn).bind(None, 0.0, 1.0)
    except (TypeError, ValueError):
        return False
    return True


def _stage_kids(own, cls):
    """the empty children a drawn stage RULE gets: one per '.<cls> .<a>[.<b>]' rule of the style's CSS that lays a background
    (its nebulae, its star layers) -> their classes ("a" / "a b"), in its sheet's order"""
    out = []
    for head, body in _own_rules(own) or []:
        if not re.search(r"background(?:-color|-image)?\s*:\s*(?!(?:none|transparent)\s*(?:;|!|$))\S", body, re.I):
            continue
        for sel in (s.strip() for s in head.split(",")):
            m = re.fullmatch(r"\.%s\s+\.([A-Za-z_][\w-]*)(?:\.([A-Za-z_][\w-]*))?" % re.escape(cls), sel)
            if m:
                out.append(" ".join(x for x in m.groups() if x))
    return list(dict.fromkeys(out))


def _find_stage(sid, mod):
    """own_stage's answer, looked for (never cached here)"""
    if mod is None:
        return None
    U = _U()
    try:
        hp = json.load(open(U.path(sid, "research", "devices.json"), encoding="utf-8")).get("helpers")
    except (OSError, ValueError, AttributeError):
        hp = None
    helpers = [str(x) for x in hp] if isinstance(hp, (dict, list)) else []
    tpls = [str(getattr(f, "__name__", "") or "") for f in getattr(mod, "TEMPLATES", None) or []]
    for how, names in (("helper", helpers), ("template", tpls)):
        for n in names:
            if not n.startswith(sid + "_") and callable(getattr(mod, f"{sid}_{n}", None)):
                n = f"{sid}_{n}"                         # (a helper written by its <what> alone)
            if n and _stage_tpl(sid, n, getattr(mod, n, None)):
                return {"how": how, "name": n}
    th = getattr(mod, "THEME", None)
    own = th._own if isinstance(th, _RB().Theme) else (th if isinstance(th, dict) else {})
    try:
        src = open(U.path(sid, "theme.py"), encoding="utf-8", errors="replace").read()
    except OSError:
        src = ""
    cls, _body = stage_rule(own, src)
    return {"how": "rule", "name": cls, "kids": _stage_kids(own, cls)} if cls else None


def own_stage(sid, mod=None):
    """how the style draws its OWN stage - its glow, its nebulae, its star dust - for a designed device to stand on:
      {"how": "helper", "name": <template>}     a template research/devices.json "helpers" names that draws it (_stage_tpl)
      {"how": "template", "name": <template>}   else such a template among its own TEMPLATES
      {"how": "rule", "name": <class>, "kids": [<class>, ...]}   else its own stage RULE (stage_rule): stage_under draws it as a
                                                full-frame div of that class + one empty child per '.<class> .<a>[.<b>]' rule
                                                that lays a background (_stage_kids)
      None                                      else: the studio's ground, as before
    Names only, never a function (a theme.py loaded again has new ones: stage_under looks it up when it draws) - cached per
    theme.py + devices.json (look()'s cache is per theme.py)"""
    U = _U()
    key = [sid]
    for p in (("theme.py",), ("research", "devices.json")):
        try:
            key.append(os.path.getmtime(U.path(sid, *p)))
        except OSError:
            key.append(None)
    key = tuple(key)
    if key not in _STAGES:
        _STAGES[key] = _find_stage(sid, _style_mod(sid, mod))
    return dict(_STAGES[key]) if _STAGES[key] else None


def _stage_wanted(device, kw):
    """the style's own stage goes under this call: always under the 3D grid stage; under a diagram on the stage (its default
    backdrop, and what an unknown one becomes - diagram.scene) or plain - never under a map / grid / footage (each lays its own)"""
    if device != "diagram":
        return True
    bd = str(kw.get("backdrop") or "stage").strip().lower()
    return bd in ("stage", "plain") or bd not in _dg().BACKDROPS


def stage_under(ctx, sid, t0, dur, w, mod=None):
    """the style's own stage (own_stage) drawn on ctx from t0 for dur, UNDER a designed device - before it, every element it adds
    on track 11 or lower (the device draws on 12: diagram.TRACK / gridstage.TRACK) -> its name. None when it has none, or when
    it raised or drew nothing: rolled back (ctx.els / ctx.js cut back) and said in the build log - the device lays the studio's
    ground then"""
    st = own_stage(sid, mod)
    if not st or getattr(ctx, "_rd_stage", False) or not isinstance(getattr(ctx, "els", None), list) \
            or not isinstance(getattr(ctx, "js", None), list):
        return None
    n0, j0, name = len(ctx.els), len(ctx.js), st["name"]
    ctx._rd_stage = True                                 # (a stage template that draws a designed device: never its stage again)
    try:
        if st["how"] == "rule":
            kids = "".join(f'<div class="{c}"></div>' for c in st.get("kids") or [])
            ctx.clip(f'<div class="{name}" style="position:absolute;inset:0">{kids}</div>', t0, dur, 10)
        else:
            fn = getattr(_style_mod(sid, mod), name, None)
            if not callable(fn):
                raise LookupError(f"theme.py has no {name} now")
            fn(ctx, t0, dur)
        if len(ctx.els) <= n0:
            raise LookupError("it drew nothing")
    except Exception as e:                               # noqa: BLE001 - its stage never fails the device: the studio's ground
        del ctx.els[n0:]
        del ctx.js[j0:]
        print(f"[design] {w}: the style's own stage {name} could not be drawn ({type(e).__name__}: {str(e)[:120]}) - the studio's "
              f"ground")
        return None
    finally:
        ctx._rd_stage = False
    for i in range(n0, len(ctx.els)):                    # (under the device, whatever track its template drew on)
        ctx.els[i] = re.sub(r'data-track-index="(\d+)"', lambda m: f'data-track-index="{min(int(m.group(1)), 11)}"', ctx.els[i])
    return name


# ------------------------------------------------------------------ the studio's painted game map (2026-11-26)
# A GTA channel's map graphics stand on its game's own map, and a designed diagram on a "map" backdrop with no map file of the
# member's drew the studio's generic blob map - further from the channel than the studio's own painted Leonida map (the 11-17
# re-reap, Fix 6). On a GTA style its wrapper now passes that painted map (game_map); any other niche keeps the drawn one.
# GAME_MAP: the Neon Atlas pack's own Leonida map, rendered from the public-domain Natural Earth coastline
# (library/style_pack/gta_atlas/theme.py) - tracked in git
GAME_MAP = os.path.join(ROOT, "library", "style_pack", "gta_atlas", "assets", "leonida_color_2k.jpg")
_GAME = re.compile(r"(?<![a-z])gta|grand\W*theft\W*auto|leonida|vice\W*city", re.I)   # (never studio/gta6.py)


def game_style(sid, mod=None):
    """the style reaps a GTA channel: its STYLE's or its request's niche or name names GTA / Grand Theft Auto / Leonida /
    Vice City (a 'GTA 6 news' reap is one, a 'history' reap is none)"""
    st = getattr(_style_mod(sid, mod), "STYLE", None)
    words = [st.get(x) for x in ("niche", "name")] if isinstance(st, dict) else []
    try:
        with open(_U().path(sid, "request.json"), encoding="utf-8") as fh:
            rq = json.load(fh)
    except (OSError, ValueError):
        rq = None
    words += [rq.get(x) for x in ("niche", "name")] if isinstance(rq, dict) else []
    return any(isinstance(x, str) and _GAME.search(x) for x in words)


# ================================================================================================ the runtime (theme.py's calls)
def _picks(designed):
    d = designed if isinstance(designed, dict) else {}
    seen, out = set(), []
    for p in d.get("picks") or []:
        if isinstance(p, dict) and isinstance(p.get("w"), str) and p.get("device") in DEVICES and p["w"] not in seen:
            seen.add(p["w"])
            out.append(dict(p))
    return out


def template(sid, designed, w):
    """theme.py: <id>_<what> = _RD.template(ID, DESIGNED, "<id>_<what>") - the device in this style's look (its signature without the
    look / map file / credit the wrapper gives it). Locked: it draws nothing and says so (the shot keeps its own picture)"""
    p = next((x for x in _picks(designed) if x["w"] == w), None)
    if p is None:                                        # (a line naming a wrapper the picks lack: a hand edit) - draws nothing
        def stub(ctx, t0, dur, **kw):
            print(f"[design] {w}: not in theme.py's DESIGNED picks - the shot keeps its own picture (python -m studio.reapdesign list {sid})")
        stub.__name__ = stub.__qualname__ = w
        stub.__module__ = f"user_style_{sid}"
        stub._reap_designed = "?"
        return stub
    dev = DEVICES[p["device"]]
    base = dev["fn"]()
    sig = inspect.signature(base)

    def wrapper(ctx, t0, dur, *a, **k):
        if not unlocked():
            print(f"[design] {w}: locked - the {dev['name']} is not unlocked on this PC (studio/reapdesign.py), it draws nothing and "
                  f"the shot keeps its own picture")
            return None
        k = {x: v for x, v in k.items() if x not in _HIDDEN}
        extra = {"look": look(sid)}
        if "map_img" in dev["feeds"] and str(k.get("backdrop") or "").strip().lower() == "map":
            try:
                from studio import reapslots as SL
                f, cr = SL.map(sid)
            except Exception:                            # noqa: BLE001 - a slot never fails a card
                f, cr = None, ""
            if f:
                extra.update(map_img=f, credit=cr)
            elif "game_map" in sig.parameters and game_style(sid):   # (2026-11-26, Fix 6: none on a GTA style - the studio's own
                extra["game_map"] = GAME_MAP                         #  painted Leonida map, never the generic drawn one)
        n0, j0 = len(getattr(ctx, "els", None) or []), len(getattr(ctx, "js", None) or [])
        if "own_stage" in sig.parameters and _stage_wanted(p["device"], k) and stage_under(ctx, sid, t0, dur, w):
            extra["own_stage"] = True                    # (2026-11-26: the device on a clear stage over the style's own, drawn first)
        try:
            return base(ctx, t0, dur, *a, **k, **extra)
        except Exception:
            if extra.get("own_stage"):                   # (its stage goes with it: a scene it cannot draw leaves nothing - hf_build
                del ctx.els[n0:]                         #  rolls the whole call back as well)
                del ctx.js[j0:]
            raise
    wrapper.__name__ = wrapper.__qualname__ = w
    wrapper.__module__ = f"user_style_{sid}"
    wrapper.__doc__ = base.__doc__
    wrapper.__signature__ = sig.replace(parameters=[x for n, x in sig.parameters.items() if n not in _HIDDEN])
    wrapper.__wrapped__ = base                           # (gtakit judges the template the tool ships, never this code)
    wrapper.line_times = bool(unlocked())                # (hf_build fills each item's time - only for a template that draws)
    wrapper._reap_designed = p["device"]
    wrapper._reap_feeds = dict(dev["feeds"])
    wrapper._reap_shown = lambda tp: dev["shown"]()(tp) if unlocked() else []   # (2026-11-16 review: the graphics merge's "said in
    #   that shot" check reads the numbers its items show - plan_gemini.unsaid_numbers; locked it draws nothing: no number shown)
    return wrapper


def style(sid, st, designed):
    """theme.py: STYLE = _RD.style(ID, STYLE, DESIGNED) - unlocked: a copy with each device's planner lines (its scene schema +
    examples) and its name on the catalog card; locked: the style's own STYLE as it is"""
    st = dict(st or {})
    if not unlocked():
        return st
    pl, rows = str(st.get("planner") or ""), []
    for p in _picks(designed):
        line = DEVICES[p["device"]]["line"](p["w"])
        if line.splitlines()[0] not in pl:
            rows.append(line)
    if rows:
        pl = (pl.rstrip("\n") + "\n- Studio-drawn devices of this style, in its own colours + fonts (python -m studio.reapdesign):\n"
              + "".join(rows))
    st["planner"] = pl
    tp = [str(x) for x in st.get("templates") or []]
    for p in _picks(designed):
        nm = DEVICES[p["device"]]["name"]
        if nm not in tp:
            tp.append(nm)
    st["templates"] = tp
    return st


# ================================================================================================ theme.py's block
def read_block(txt):
    """theme.py text -> (DESIGNED dict | None, (start, end) of the block | None)"""
    a = txt.find(BLOCK_START)
    if a < 0:
        return None, None
    b = txt.find(BLOCK_END, a)
    if b < 0:
        raise ValueError("theme.py's DESIGNED block has no end line - put back the line " + BLOCK_END)
    b += len(BLOCK_END)
    import ast
    try:
        tree = ast.parse(txt[a:b])
    except SyntaxError as e:
        raise ValueError(f"theme.py's DESIGNED block does not parse ({e.msg}, its line {e.lineno})")
    node = next((n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "DESIGNED"
                                                                                 for t in n.targets)), None)
    try:
        val = ast.literal_eval(node) if node is not None else None
    except ValueError:
        val = None
    if not isinstance(val, dict):
        raise ValueError("theme.py's DESIGNED block has no DESIGNED = {...} plain dict")
    return val, (a, b)


def block_text(sid, data, has_id=True):
    picks = [{"w": p["w"], "device": p["device"], "name": str(p.get("name") or "")} for p in _picks(data)]
    idv = "ID" if has_id else json.dumps(sid)
    rows = [BLOCK_START,
            "# The studio's Diagram Designer / 3D grid stage (Video Reaper phase 3), drawn in THIS style's own colours + fonts. Written by",
            "# python -m studio.reapdesign add / drop - change it with that command, never by hand. ON since 2026-11-27 (a future",
            "# lock: while studio/reapdesign.py is locked they draw nothing and no planner is offered them).",
            f"DESIGNED = {repr({'picks': picks})}",
            "from studio import reapdesign as _RD  # noqa: E402"]
    rows += [f"{p['w']} = _RD.template({idv}, DESIGNED, {json.dumps(p['w'])})" for p in picks]
    if picks:
        rows.append(f"TEMPLATES = list(TEMPLATES) + [{', '.join(p['w'] for p in picks)}]")
    rows += [f"STYLE = _RD.style({idv}, STYLE, DESIGNED)", BLOCK_END]
    return "\n".join(rows) + "\n"


def write_block(sid, txt, data):
    """theme.py text with its DESIGNED block (re)written (appended at the end the first time; removed when no pick is left)"""
    _, span = read_block(txt)
    has_id = bool(re.search(r"^ID\s*=", txt, re.M))
    blk = block_text(sid, data, has_id) if _picks(data) else ""
    if span:
        a, b = span
        rest = txt[b:].lstrip("\n")
        return txt[:a].rstrip("\n") + ("\n\n\n" + blk if blk else "\n") + (("\n" + rest) if rest.strip() else "")
    from studio import reapkit as _RK                    # (2026-11-16, the phase 2 landing review: before a Reaper kit KIT block - it
    return _RK.before_kit(txt, blk)                      #  stays last, a kit park may wrap a designed device; none: at the end as before)


# ================================================================================================ the console
def _target(sid):
    """(request, its theme.py) of a long-form style of the MEMBER'S OWN - or SystemExit with why not (a built-in pack, an add-on, an
    Animation Builder / Head Cast / clip / stickman / 3D look: never edited here)"""
    U, RB = _U(), _RB()
    try:
        r = U.read(sid)
    except Exception:                                    # noqa: BLE001
        raise SystemExit(f"[design] no Video Reaper style {sid!r} (python -m app.reaper list)")
    if r.get("anim_builder"):
        raise SystemExit(f"[design] {sid} is an Animation Builder style - its devices come from the Animation Builder tab")
    fmt = r.get("format")
    if fmt in ("headcast", "short", "stickman", "doc3d", "shortstyle") or r.get("headcast"):
        raise SystemExit(f"[design] {sid} is a {fmt or 'Head Cast'} style - the designed devices go into a long-form style's theme.py")
    tp = U.path(sid, "theme.py")
    if not RB._under(tp, os.path.join(U.DIR, sid)):
        raise SystemExit(f"[design] {sid}'s theme.py is not the member's own ({tp}): only user_styles/{sid}/theme.py is written - a "
                         f"built-in pack or an add-on ships with every update (an edit stops it)")
    if not os.path.isfile(tp):
        raise SystemExit(f"[design] {sid} has no theme.py yet: python -m app.reaper scaffold {sid} first")
    return r, tp


def _load_fresh(sid):
    U = _U()
    U._LOADED.pop(sid, None)
    return U._load(sid)


def _oneoff_seen(sid, o):
    """a one-off's sightings as devices.json's "<ref>@<s>" - a dict's "seen" as written; a TEXT one-off's moments ('<name> (<ref> <s>):
    <why>', the form app.reaper check reads and asks for) read the way check reads them (app.reaper._text_sightings), each under
    the name it was written with (a window's name: the device's "ref" finds that study), its seconds - [] when it names no moment.
    2026-11-16 review: a text one-off became a device with ref '' / seen [] while add said its sighting was kept"""
    if isinstance(o, dict):
        s = o.get("seen")
        return [str(x) for x in (s if isinstance(s, (list, tuple)) else [s] if s else [])]
    try:
        from app import reaper as R
        try:
            names = list(R._refmap(_U().read(sid)))     # (this request's own names: an upload's file name is read too)
        except Exception:                                # noqa: BLE001 - (the protocol's own names: vN / vN_wK / ref ...)
            names = []

        class AsWritten(dict):                           # (every name stays as written - never the whole video's key)
            def get(self, k, d=None):
                return (k, 0.0)
        pts, _bare = R._text_sightings(str(o), AsWritten((n, (n, 0.0)) for n in names))
    except Exception:                                    # noqa: BLE001 - a text it cannot read keeps no moment (add says so)
        return []
    secs = lambda t: f"{float(t):.3f}".rstrip("0").rstrip(".")   # noqa: E731 - (63.8, 768: never 1.2e+03)
    return list(dict.fromkeys(f"{k}@{secs(t)}" for k, t in pts))


def _devices_add(sid, w, device, name):
    """research/devices.json: the device of this template - one of that name (or template) takes it, a one-off of that name becomes it
    (its sightings kept: _oneoff_seen - add names them, or says it named none), else a new device (its ref / seen / ours / dur for
    the reap to fill)"""
    from app.reaper import _entry, _nm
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
            seen = _oneoff_seen(sid, o)
            dev = {"name": _entry(o)[0], "ref": seen[0] if seen else "", "seen": seen, "ours": None, "dur": None}
            how = (f"the one-off became this device (its sighting{'s' if len(seen) > 1 else ''} kept: {', '.join(seen)})" if seen else
                   "the one-off became this device - it named no moment it is seen (fill its ref / seen)")
        else:
            dev = {"name": name, "ref": "", "seen": [], "ours": None, "dur": None}
            how = "added"
        devs.append(dev)
    dev["template"], dev["designed"] = w, device
    dev.pop("borrowed", None)                            # (a designed device is never a borrowed one: check compares those)
    for d in devs:
        if d is not dev and isinstance(d, dict) and d.get("template") == w:
            d["template"] = ""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(D, indent=1, ensure_ascii=False))
    os.replace(tmp, p)
    return dev, how


def _write(path, text):
    """(as reapborrow._write: this PC's own line ends, the way borrow writes the same theme.py)"""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _snap(hf, t, out):
    """a REAL frame of a page (HyperFrames snapshot, GSAP from library/vendor) -> out | None"""
    from studio import vendor
    vendor.localize(hf)
    od = os.path.join(hf, "snaps")
    subprocess.run(_RB().hf_cmd() + ["snapshot", hf, "--at", f"{t:.2f}", "--no-end", "-o", od, "--describe", "false"], cwd=ROOT,
                   capture_output=True, text=True, errors="replace", timeout=300)
    fs = sorted(glob.glob(os.path.join(od, "frame-*.png")))
    if not fs:
        return None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(fs[0], out)
    return out


def render_frame(sid, w, out):
    """a REAL frame of the designed device in this style's colours (its first example scene, near its end) -> out | None"""
    from studio import motion as M
    mod = _load_fresh(sid)
    M.THEMES[sid] = mod.THEME
    fn = getattr(mod, w, None)
    dev = DEVICES.get(getattr(fn, "_reap_designed", None) or "")
    if fn is None or dev is None:
        return None
    hf = tempfile.mkdtemp(prefix="reapdesign_")
    try:
        ex = dev["examples"]()[0]
        ctx = M.Ctx(hf, theme=sid)
        kw = {k: v for k, v in ex.items() if k != "say"}
        fn(ctx, 0.0, dev["dur"], **kw)
        open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, dev["dur"]))
        return _snap(hf, dev["dur"] - 0.3, out)
    except Exception as e:                               # noqa: BLE001 - the frame is a help, never a reason to fail the add
        print(f"[design] no frame of {w} ({type(e).__name__}: {str(e)[:120]}) - preview + compare show it")
        return None
    finally:
        shutil.rmtree(hf, ignore_errors=True)


def _usage():
    return ("usage: python -m studio.reapdesign status | schema [diagram|stage] | list <id> | drop <id> <id>_<what>\n"
            "       python -m studio.reapdesign add <id> diagram|stage --as <id>_<what> [--name \"<device name>\"] [--replace] [--no-frame]\n"
            "       python -m studio.reapdesign sample <out folder> [--secs 4] [--style <id>]")


def _add(sid, device, o):
    r, tp = _target(sid)
    if device not in DEVICES:
        raise SystemExit(f"[design] {device!r} is no designed device - {' / '.join(DEVICES)}")
    RB = _RB()
    dev = DEVICES[device]
    w = str(o.get("as") or "").strip()
    if not w:
        raise SystemExit(f"[design] which name in this style? python -m studio.reapdesign add {sid} {device} --as {sid}_{dev['as']}")
    if not w.startswith(sid + "_") or len(w) <= len(sid) + 1:
        raise SystemExit(f"[design] the name must be {sid}_<what> (every template of a style carries its id): --as {sid}_{dev['as']}")
    if not RB.W_RX.fullmatch(w):
        raise SystemExit(f"[design] {w!r} is no template name a planner can write: lower-case letters, digits and _, 41 characters at most "
                         f"in all (here {len(w)}) - a shorter <what>")
    txt = open(tp, encoding="utf-8").read()
    if w in RB._own_defs(txt):
        raise SystemExit(f"[design] theme.py already has its own {w} - give the device another name")
    try:
        data, _ = read_block(txt)
        bor, _ = RB.read_block(txt)
    except ValueError as e:
        raise SystemExit(f"[design] {e}")
    if any(p.get("w") == w for p in (bor or {}).get("picks") or [] if isinstance(p, dict)):
        raise SystemExit(f"[design] {w} is a borrowed template of this style (python -m app.reaper borrow {sid} --list) - another name")
    from studio import motion as M
    taken = getattr(M, w, None)
    if taken is not None and not getattr(taken, "_reap_designed", None):
        raise SystemExit(f"[design] {w} is already a template of the studio ({getattr(taken, '__module__', '?')}) - another name")
    data = dict(data or {"picks": []})
    picks = _picks(data)
    old = next((p for p in picks if p["w"] == w), None)
    if old and old["device"] != device and not o.get("replace"):
        raise SystemExit(f"[design] {w} is already the {DEVICES[old['device']]['name']} - another name, or --replace (or drop {w} first)")
    name = (o.get("name") or w[len(sid) + 1:].replace("_", " ")).strip()
    data["picks"] = [p for p in picks if p["w"] != w] + [{"w": w, "device": device, "name": name}]
    _commit(sid, tp, txt, data)
    d, how = _devices_add(sid, w, device, name)
    print(f"[design] the {dev['name']} is now {w} in {sid} - {dev['what']}, in the style's own colours + fonts")
    lk = look(sid)
    print(f"  look: accent {lk['accent']}, second colour {lk['accent2']}, stage {lk['stage']} ({lk['mode']}, its tone {lk['tone']}), "
          f"light {lk['light']}; fonts: display {lk['display']} / text {lk['text']}")
    print(f"  theme.py: its DESIGNED block (TEMPLATES, STYLE's planner lines = the scene schema + examples); devices.json: device "
          f"\"{d.get('name')}\" (\"designed\": \"{device}\") - {how}")
    sig = inspect.signature(getattr(_load_fresh(sid), w))
    print(f"  its parameters: {', '.join(list(sig.parameters)[3:])} - the schema: python -m studio.reapdesign schema {device}")
    need = [k for k in ("ref", "seen", "ours", "dur") if not d.get(k)]
    print(f"  next: devices.json \"{d.get('name')}\" - {'fill its ' + ' / '.join(need) + ' (2 sightings, measured), then ' if need else ''}"
          f"call {w}(ctx, t0, dur, items=[...]) once in demo(hf) with a scene like the channel's - its \"ours\" after its "
          f"last element is in (compare takes it no earlier) -> preview -> compare -> its MATCH.md + AUDIT.md lines, like "
          f"every device")
    if "map_img" in dev["feeds"]:
        print(f"  a \"backdrop\": \"map\" lays the member's map slot file + its credit when there is one (python -m app.reaper slots {sid})")
    if not o.get("no-frame"):
        out = render_frame(sid, w, _U().path(sid, "research", "design", f"{w}.png"))
        if out:
            print(f"  a frame of it in this style's colours (its first example scene): {out} - LOOK at it")
    return 0


def _commit(sid, tp, txt, data):
    """theme.py written with the block, loaded to prove it (else put back as it was)"""
    new = write_block(sid, txt, data)
    _write(tp, new)
    try:
        mod = _load_fresh(sid)
        names = {getattr(f, "__name__", "") for f in getattr(mod, "TEMPLATES", []) or []}
        miss = [p["w"] for p in _picks(data) if p["w"] not in names]
        if miss:
            raise RuntimeError(f"{', '.join(miss)} not in TEMPLATES")
    except Exception as e:                               # noqa: BLE001 - never leave a theme.py that does not load
        _write(tp, txt)
        try:
            _load_fresh(sid)
        except Exception:                                # noqa: BLE001
            pass
        raise SystemExit(f"[design] theme.py did not load with it ({type(e).__name__}: {str(e)[:300]}) - theme.py is as it was")


def _list(sid):
    _, tp = _target(sid)
    data, _ = read_block(open(tp, encoding="utf-8").read())
    picks = _picks(data)
    if not picks:
        print(f"{sid} has no designed device (python -m studio.reapdesign add {sid} diagram|stage --as {sid}_<what>)")
        return 0
    print(f"{sid}'s designed devices ({'unlocked' if unlocked() else 'LOCKED: they draw nothing on this PC'}):")
    for p in picks:
        print(f"  {p['w']}  <- the {DEVICES[p['device']]['name']} (\"{p.get('name')}\")")
    return 0


def _drop(sid, w):
    _, tp = _target(sid)
    txt = open(tp, encoding="utf-8").read()
    data, _ = read_block(txt)
    picks = _picks(data)
    if not any(p["w"] == w for p in picks):
        raise SystemExit(f"[design] {sid} has no designed {w} (python -m studio.reapdesign list {sid})")
    _commit(sid, tp, txt, {"picks": [p for p in picks if p["w"] != w]})
    print(f"[design] {w} dropped from theme.py - a device in devices.json that used it needs another template (or goes): python -m "
          f"app.reaper check {sid} says which")
    return 0


def status_text():
    if UNLOCKED:
        return "UNLOCKED - the Diagram Designer and the 3D grid stage work in every reaped style (studio/reapdesign.py UNLOCKED = True)"
    if unlocked():
        return (f"UNLOCKED on this PC by a tester's {ENV}=1 (.env or the environment) - the shipped module stays LOCKED for members "
                f"(UNLOCKED = False)")
    return (f"LOCKED until tested - the Diagram Designer and the 3D grid stage draw nothing and `add` refuses. A tester unlocks them on "
            f"one PC with {ENV}=1 in .env (or the environment); the unlock commit sets UNLOCKED = True in studio/reapdesign.py")


def find_hint(sid):
    """borrow --find's line naming the designed devices (studio/reapborrow.py) - '' while locked"""
    if not unlocked():
        return ""
    return (f"  a NEW diagram per sentence or a 3D grid floor is no catalog template - the studio draws it as a device of this style: "
            f"python -m studio.reapdesign add {sid} diagram --as {sid}_diagram (pins, zones, roads, streets, buildings, figures, arrows, "
            f"gauges, phones, charts) | python -m studio.reapdesign add {sid} stage --as {sid}_grid3d (an orbiting grid floor) --name "
            f"\"<its device name in devices.json>\" - the scene schema: python -m studio.reapdesign schema")


SAMPLE_LOOK = {"accent": "#FF3DA8", "accent2": "#35E0F2", "stage": "#170A2B", "light": "#F5EEFF", "display": "RDSample", "text": "Mont",
               "faces": [("RDSample", "Anton-Regular.ttf", "100 900")]}


def sample(out_dir, secs=4.0, sid=None):
    """a small synthetic render of every device: each example scene for `secs` seconds (sample_<device>.mp4, 15 fps, one render
    worker) + its frames (one early, one mid, one late per scene) -> {device: {"video", "frames": [...]}} - in a reaped style's OWN
    look (sid: look(sid); 2026-11-16 review: the made-up neon look showed a match the real reap did not get - compare these frames
    with the channel's own reference frames) or, without one, a made-up neon look. With sid each example stands on the style's OWN
    stage, as its wrapper draws it (2026-11-26: stage_under - on a page carrying the style's own sheet)"""
    from studio import motion as M, vendor
    lk = look(sid) if sid else SAMPLE_LOOK
    mod = _style_mod(sid) if sid else None
    if mod is not None and isinstance(getattr(mod, "THEME", None), dict):
        M.THEMES[sid] = mod.THEME                        # (2026-11-26: its pages carry the style's own sheet - its stage as it is)
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for name, dev in DEVICES.items():
        hf = os.path.join(out_dir, f"hf_{name}")
        shutil.rmtree(hf, ignore_errors=True)
        ctx = M.Ctx(hf, theme=sid if mod is not None else None)
        t, marks = 0.0, []
        for ex in dev["examples"]():
            d = float(secs) + (1.0 if name == "stage" else 0.0)
            kw = {k: v for k, v in ex.items() if k != "say"}
            fn = dev["fn"]()
            if mod is not None and "own_stage" in inspect.signature(fn).parameters and _stage_wanted(name, kw) \
                    and stage_under(ctx, sid, t, d, f"{sid}_{dev['as']}", mod):
                kw["own_stage"] = True                   # (each example on the style's OWN stage, as its wrapper draws it)
            if mod is not None and "game_map" in inspect.signature(fn).parameters \
                    and str(kw.get("backdrop") or "").strip().lower() == "map" and game_style(sid, mod):
                kw["game_map"] = GAME_MAP                # (as its wrapper lays a GTA style's map - 2026-11-26)
            fn(ctx, t, d, look=lk, **kw)
            marks += [round(t + 0.25, 2), round(t + d * 0.5, 2), round(t + d - 0.2, 2)]
            t += d
        open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
        vendor.localize(hf)
        mp4 = os.path.join(out_dir, f"sample_{name}.mp4")
        r = subprocess.run(_RB().hf_cmd() + ["render", hf, "-o", mp4, "-f", "15", "-q", "draft", "-w", "1"], cwd=ROOT,
                           capture_output=True, text=True, errors="replace", timeout=1800)
        frames = []
        if os.path.isfile(mp4):
            for k, tm in enumerate(marks):
                fp = os.path.join(out_dir, f"sample_{name}_{k + 1:02d}_{tm:05.2f}s.png")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tm:.2f}", "-i", mp4, "-frames:v", "1", fp], capture_output=True)
                if os.path.isfile(fp):
                    frames.append(fp)
        else:
            print(f"[design] the {name} sample did not render: {(r.stdout or '')[-400:]} {(r.stderr or '')[-400:]}")
        res[name] = {"video": mp4 if os.path.isfile(mp4) else None, "frames": frames, "secs": round(t, 2)}
    return res


def cli(argv):
    """python -m studio.reapdesign ... -> exit code (see the module doc)"""
    try:
        from studio.reapslots import console_utf8
        console_utf8()
    except Exception:                                    # noqa: BLE001
        pass
    a = list(argv or [])
    cmd = a[0] if a else "status"
    o, rest, i = {}, [], 1
    while i < len(a):
        x = a[i]
        if x in ("--as", "--name", "--secs", "--style") and i + 1 < len(a):
            o[x[2:]] = a[i + 1]
            i += 2
            continue
        if x in ("--replace", "--no-frame"):
            o[x[2:]] = True
        else:
            rest.append(x)
        i += 1
    if cmd == "status":
        print(status_text())
        return 0
    if cmd == "schema":
        which = rest[0] if rest else None
        if which in (None, "diagram"):
            print("THE DIAGRAM DESIGNER (<id>_diagram) - studio/diagram.py\n" + _dg().schema_text())
        if which in (None, "stage"):
            print("THE 3D GRID STAGE (<id>_grid3d) - studio/gridstage.py\n" + _gs().schema_text())
        return 0
    if cmd == "sample":
        if not rest:
            raise SystemExit(_usage())
        if o.get("style"):
            _target(o["style"])                          # (a reaped style of the member's own - else why not)
        res = sample(rest[0], float(o.get("secs") or 4.0), o.get("style"))
        for k, v in res.items():
            print(f"{k}: {v['video']} ({v['secs']} s)")
            for f in v["frames"]:
                print(f"  {f}")
        return 0 if all(v["video"] for v in res.values()) else 1
    if cmd in ("add", "list", "drop") and not rest:
        raise SystemExit(_usage())
    if cmd == "list":
        return _list(rest[0])
    if cmd == "drop":
        if len(rest) < 2:
            raise SystemExit(_usage())
        return _drop(rest[0], rest[1])
    if cmd == "add":
        if not unlocked():
            print(f"[design] {LOCKED_MSG}")
            return 2
        if len(rest) < 2:
            raise SystemExit(_usage())
        return _add(rest[0], rest[1], o)
    raise SystemExit(_usage())


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(cli(sys.argv[1:]))
