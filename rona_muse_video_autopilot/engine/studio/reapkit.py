# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""RONA STUDIO KIT (Video Reaper phase 2, 2026-11-16) - ON since 2026-11-27 (the owner's "switch everything on"; built behind ONE
switch, locked until its real test: its followers + park opened 2026-11-17, the rest in the small commit that flipped UNLOCKED and added
its What's new entry and the video-reaper skill's lines). The devices the 2026-11-14 diagnosis of two members' reaps of a GTA 6 channel
found no reaped style could draw (rona-admin status 2026-11-14-reaper-style-match-gap, phase 2): rings / brackets / spotlights that
FOLLOW a face, a person or a car, line charts and Gantt bars that draw themselves, paper cards, park-in-corner exits, neon figures and
a themed icon set.

THE SWITCH: UNLOCKED below (True since 2026-11-27, the owner's "switch everything on"; False = locked for everyone), or - only while
it is False - a tester's RONA_REAPKIT_UNLOCK=1 / true / yes / on (.env first, then the environment, read NOW through
studio.netproxy._get: the way cloud.unlocked() reads RONA_CLOUD_UNLOCK). unlocked() is the one place everything asks. LOCKED (both
switches off: every member until the followers' unlock, 2026-11-17 - now a future lock's state, as the layout devices' lock is since
2026-11-27) - every existing video, style, reap and test behaves exactly as before
(tools/reaper_kit_selftest.py section 1 compares the code before the kit - rebuilt at test time from the tree's base - byte for byte;
the selftest reads a copy of the .env without the switch): `borrow --find` lists no kit
row, `borrow <id> kit:<device>` answers as before, a style's planner text gets no kit line, a kit template draws nothing (ValueError =
hf_build's skip: the shot keeps its footage, no sound) and check / done refuse a style that holds one; `borrow <id> --list` / `--drop`
always work on the kit's picks (never lock the way out). OPEN (the module flag, or a tester's switch): all of it below.
THE FOLLOWERS' OWN SWITCH (2026-11-17, the owner's "yes, fast-track" on the Glooby re-reap): FOLLOW_UNLOCKED below (True since
2026-11-17 - UNLOCKED for every member: the GTA channel's re-reap passed its audit), or - while it is False, a future lock - a tester's
RONA_REAPKIT_FOLLOW_UNLOCK (read the same way), opens the FOLLOWERS (track_ring, track_bracket, track_spot) and
PARK alone, before the rest of the kit; line_chart, gantt, paper_card, neon_figure and icon_tiles stay under the whole kit's UNLOCKED.
unlocked(<device>) is open when the whole kit is, or when the device is one of FOLLOWERS and their switch is on - and every place asks
it per device: borrow --find's kit rows (find), borrow kit:<device> (opens), --list, the planners' lines (style), hf_build's skip (the
template), check_pick / check_theme, park_js, look(). As shipped (2026-11-27) every device is open; with the whole kit locked (a future
lock) only the followers + park are - no search, planner or page shows a layout device then; both switches off = exactly as before
(tools/reaper_kit_selftest.py sections 0b, 1, 1d).
THE SKILL LINES (2026-11-17 review: none while it was locked - a member's Claude loads the video-reaper skill on every reap; the
followers' unlock added them): that skill's steps 3 + 4 say when to use the followers + park (borrow --find lists them; filing one, its
look measured on the reference and filed with --set, park's margin, a follower that finds nobody says so in the build log) and step 6 the
tool-limit line - "a Reaper kit device still OFF after the compare rounds is written `<name>: OFF - tool limit: <what the studio cannot
draw yet>` in MATCH.md, never CLOSE - `done` accepts it (never for the style's own template or a borrowed catalog one) and prints it,
and the member message then says it plainly in ONE line" (+ "or a Diagram Designer / 3D grid stage device" since the Designer's
release, 2026-11-27; the layout devices' lines - step 3's --find keys, step 4's paragraph, step 6 for any kit device - since the kit's,
the same day) - tools/reaper_kit_selftest.py section 9 checks them. app.reaper's precision / done say
it themselves where a tool is open (its _tool_of asks this lock).

THE DEVICES - each a template in the reaped style's OWN colours + fonts (look(): its THEME's palette through studio/reapborrow.palette,
the display / text families of its own CSS), with sane defaults and a planner line (DEVICES[...]["line"]):
  track_ring(src, subject="face", label="", at=None)      a glowing ring that FOLLOWS a face / a person / a car through its shot, a label
                                                           pill riding on it
  track_bracket(src, subject="car", label="", at=None, kind="brackets")   scan brackets (kind "reticle" / "x" / "target": a ROUND
                                                           mark) locked onto it
  track_spot(src, subject="person", label="", at=None)    the frame dims around a disc of light that follows it (a person's: on the head)
        THE FOLLOWERS: the subject is measured ONCE on the shot's own picture when the page is built (studio/subjtrack.py: YuNet
        faces, the figure under a face / OpenCV's people detector, a car = what moves against the frame - then KLT; a dim clip is
        brightened first). hf_build hands each one its shot's picture as the page plays it (fn.shot_cam -> hf_build.shot_cam: the
        file, its moment at the template's start, the clip's camera read back from the page - the renderer's push / punch-ins,
        footage_motion, a still's move) and the overlay rides through that camera (to_screen). A still subject = FIXED (no keyframe); a lost track = it fades out there and
        never moves after; nothing found = NotFound, a ValueError (hf_build's skip: the shot keeps its footage) whose `plain` is ONE
        plain build-log line - the shot, what it looked for, in which clip (2026-11-17: never a silent drop). at = where it is when
        several could be ("left" / "right" / [x%, y%]); subject = "face" | "person" | "car" (any other word: a moving object). Each
        ends on a hard stop (tl.set opacity 0) AT its cut, where its way out ends (2026-11-17 round 2: hf_build's tail put it 0.05 s
        late - the renderer's lint flagged it), and so does a parked card, at its clip's end - with each element of the template it
        parks that leaves, on that element's own selector (round 2 review: the lint matches the exact one).
        THEIR LOOK (2026-11-17, the Glooby re-reap: the kit's own pink, a thick ring, an oval reticle, a grey box flashing over the
        face, a light on the chest - and a reaper had to patch the kit's CSS classes): the style's own, measured on the reference by
        the reap and filed with `--set <name>=<value>` (LOOKS): color (the ring / brackets / light: "accent" = the style's,
        "accent2", "light", "dark", "white", "lilac", "cream", "red" or a hex), ring "glow" | "thin" | "double" (a thin double ring),
        kind + ring_color (the bracket's mark: every mark but the brackets is ROUND, never an oval stretched to the face box),
        label_at "side" | "right" | "left" | "under" | "above", label_bg / label_ink (colours as above), flash (the entrance flash on
        / off: the ring's pulse, a flash shaped like the bracket's mark - never a box over the face -, the light's opening white: the
        whole frame on its first frame, closing onto the subject in ~10 frames, never inside a fade-in), aim "head" | "body" |
        "centre" (a person's light: on the head by default), rim, lit (a soft light IN the disc), outside "dark" | "grey" (the frame
        greyed out round it - only outside the disc, the clip's own colours in it), size (the light's width in head widths; none:
        the kit's own - 2026-11-17 round 2).
  line_chart(points, title="", unit="", highlight=None, bg=None, times=None, exit="fade", hold=0, backdrop="auto", mode="line",
        panel=True, kicker="", curve="straight", marker=None)   a line that draws itself point by point, a dot + its value on
        each, the highlighted one counting up in a pill (spaced by their values when the labels are numbers or times: 2010 /
        2020 / 2022, 0 / 10S / 1 MIN - else evenly); mode "bars" = a column per point growing from the baseline instead
        (2026-11-26); panel false = no panel: the chart on the style's own stage, its title bigger in the style's accent
        gradient under its kicker; curve "smooth" = a monotone curve through the points (never past one); marker = [at,
        "<what happened there>"] = a dashed line + its label at a point's label (or a value on its value axis), entering as the
        line reaches it
  gantt(rows, title="", now=None, bg=None, times=None, exit="fade", hold=0, backdrop="auto", cursor="", bars="bars")
        [label, start, end] bars that grow from their start on a time axis, their years beside them (never over the names), a
        cursor sliding to `now`, labelled with its year or the word given (cursor: "NOW" / "TODAY" - only when the line says it);
        bars "pills" = no names column: each row's label inside its rounded pill on a thin rail, revealed as the pill grows
  paper_card(title, lines=None, kicker="", stamp_text="", entry="drop", img=None, bg=None, times=None, exit="fade", hold=0,
        backdrop="auto", layout="card")   a card on a paper texture that drops (or slides) in with a shadow, its lines typed on
        their words, a rubber stamp that slams on; a line is a text, a [label, value] pair, a {"label", "value"} or "LABEL: value";
        layout "portrait" (2026-11-26) = a portrait document: its header beside an ID photo (img), up to 6 fields on their words
  neon_figure(pose="stand", label="", n=1, highlight=None, prop=None, limb=None, rows=None, bg=None, times=None, exit="fade", hold=0,
        backdrop="auto", stroke="regular", label_at="under")   glowing outline figures (POSES; a row of n with one lit = "1 in n"), a
        prop (PROPS), a lit limb (ONE: "leg" / "arm" = its leg_r / arm_r, or "leg_l" / "leg_r" / "arm_l" / "arm_r"; or "legs" / "arms"
        / "head" / "body"), stat rows filling on words; its floor glow on the line of its feet, its label just under them (label_at
        "above": over its head - a row's over the row), its outline stroke "regular" / "bold" / "thin" (2026-11-26, Fix 8)
  icon_tiles(items, title="", tiles="neon", bg=None, times=None, exit="fade", hold=0, backdrop="auto", layout="row", side="left")
        the themed icon set (the studio's own line icons - studio/clipicons.py + studio/clipper13_icons.py - and the kit's own:
        icon_names()) as tiles in the style's look (tiles "neon" / "solid" / "line" - a style files its own with --set tiles=...);
        items {"icon", "label": the words said for it}; layout "list" (2026-11-26) = ONE side panel instead of the row (side
        "left" / "right"): a row per item - its icon tile + its label, each on its words -, the backdrop on the frame's other side
  park(of=<one of the style's templates>, corner="tl", box=[x, y, w, h], size=320, margin=[x, y])   the style's OWN card / panel /
        counter that, instead of leaving, shrinks into a corner and stays as a small reminder (park_js); margin = px from the corner's
        side and its top / bottom edge, measured on the reference's parked card (--margin x,y; 2026-11-17 - MARGIN 48 when none:
        the Glooby re-reap parked flush on the bottom, 65 px too far left); every kit device above takes
        exit="park[:tl|tr|bl|br]" for the same (filed with --set, or the plan's / demo()'s own: fn.hold_of, 2026-11-16). Both take a
        Hold (fn.hold_span): the parked reminder stays on through the next plain shots (studio/gtakit.py span), its own shot's
        backdrop leaving at its cut (park: what the template draws for its own shot -
        its copy of the footage, a dim, a stage - is never parked; a footage card, one that takes src, never parks).
  Their text fits its box (a smaller size, 2 rows at most, a right-to-left line from its right) and their numbers are written the
  way the video's language writes them (studio/vlang.py).
  backdrop "auto" = the style's OWN stage behind the device, in its own shot (2026-11-26) - since 2026-11-27 the one the Diagram
  Designer stands its devices on (reapdesign.own_stage's choice: a chart and a designed diagram of one video share it): its stage
  template (research/devices.json "helpers" names it, else one of its TEMPLATES - a stage word as a whole word of its name, drawn by
  (ctx, t0, dur) alone), else its stage rule (its CSS's full-frame stage class + the layers it lays in it); bg = the shot's
  own footage (hf_build fills it), dimmed + softened behind the device - only without a stage, or with backdrop "footage" ("stage":
  never the footage); neither = the kit's own dark stage. Their look settings: LAYOUT_LOOKS (--set backdrop=... / tiles=...).
  list devices (points / rows / lines / items): each item on its word - fn.line_times, hf_build fills `times` (studio/tplsync.py).

HOW A REAPED STYLE USES THEM (all through the commands the reap already uses - studio/reapborrow.py hands kit:<device> keys here):
  python -m app.reaper borrow <id> --find "<what the device does>"     also lists the kit's devices (kit:<device>) that draw it
  python -m app.reaper borrow <id> kit:<device> --as <id>_<what> [--name "<its device name>"] [--set <param>=<value> ...]
        [--of <id>_<template> --corner tl|tr|bl|br --box x,y,w,h --size 320 --margin x,y  (park)] [--replace]
        -> theme.py's KIT block (KIT_START .. KIT_END: KIT = {"picks": [...]}, `<w> = _RK.template(ID, KIT, "<w>")`, TEMPLATES,
        `STYLE = _RK.style(ID, STYLE, KIT)` - a planner line for each pick), research/devices.json's device ("kit": "<device>"; a
        one-off of that name becomes it, its sighting kept) - a device like any other: its 2 sightings, its demo() call (keyword
        arguments), its compare and its MATCH.md + AUDIT.md lines
  python -m app.reaper borrow <id> --list | --drop <id>_<what>          the kit's picks too (locked or not)
  The planners (studio/plan_gemini.py's catalog, studio/plan_agents.py's graphics pass) see each pick as a template of the style (its
  planner line + docstring); hf_build renders it like every template. A style's own template that should park: a `park` pick
  around it (--of). Every drawing entry (the devices, park_js, look) asks the lock itself (2026-11-16 review): a theme.py whose own
  code calls the kit draws none of it while it is locked, and check / done say so (check_theme).
Checks: python tools/reaper_kit_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import html, inspect, json, math, os, re, subprocess, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------ the lock switch (see THE SWITCH in the module header)
UNLOCKED = True                                     # the whole Reaper kit for every member - ON (2026-11-27, the owner's "switch
#                                                     everything on"); False = locked for everyone (a tester then opens it:
#                                                     RONA_REAPKIT_UNLOCK=1 - the followers + park keep their own FOLLOW_UNLOCKED)
SWITCH = "RONA_REAPKIT_UNLOCK"                       # a tester's switch while UNLOCKED is False (the builder's / Rona's PC only)
# 2026-11-17 (the owner's "yes, fast-track"): THE FOLLOWERS' OWN SWITCH - they and park open before the rest of the kit
FOLLOW_UNLOCKED = True                              # True = the followers + park for every member (UNLOCKED 2026-11-17: the GTA
#                                                     channel's re-reap passed); False = a future lock (locked with the rest)
FOLLOW_SWITCH = "RONA_REAPKIT_FOLLOW_UNLOCK"         # a tester's switch while FOLLOW_UNLOCKED is False
FOLLOWERS = ("track_ring", "track_bracket", "track_spot", "park")   # what FOLLOW_UNLOCKED opens (the layout devices: UNLOCKED only)
LOCKED_MSG = "Rona Studio kit is coming soon (locked until it is tested) - the shot keeps its footage"
#   (2026-11-16 review: it reaches a member's build log and check, which their Claude reads and acts on - it never names the tester's
#    switch, like cloud.LOCKED_MSG; the switch's name stays in this module's docstring and the tester's notes)

KIT_START = "# ============================================================ KIT (python -m app.reaper borrow <id> kit:<device> - studio/reapkit.py)"
KIT_END = "# ============================================================ END KIT"
W, H = 1920, 1080
DRY = "rona_tpl_"                                    # plan_gemini._dry's throwaway page folder (animbuilder_rt.DRY_PREFIX)
CORNERS = ("tl", "tr", "bl", "br")
MARGIN = 48                                         # a parked reminder's distance from the frame's edges (px)
PARK_AFTER = 60.0                                   # gtakit.span's `after` for a parking template: it stays until the end of the last
#                                                     plain shot it spans (the default 0.4 s after the last cut suits an overlay that
#                                                     leaves, not a reminder that stays)
_LOOKS, _DUR = {}, {}
_LOCK = threading.RLock()
_SAID = set()                                       # (one line per process for a repeated warning)


def _switch(name):
    """a tester's switch: 1 / true / yes / on, read NOW through netproxy._get (.env's line first, then the environment)"""
    try:
        from studio import netproxy
        v = netproxy._get(name)
    except Exception:                               # noqa: BLE001 - a settings read never unlocks by accident
        v = os.environ.get(name) or ""
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def unlocked(device=None):
    """THE switch every place asks - PER DEVICE (2026-11-17): the whole kit (UNLOCKED, or - while it is False - a tester's
    RONA_REAPKIT_UNLOCK) opens every device; one of FOLLOWERS also opens with FOLLOW_UNLOCKED (or - while it is False - a tester's
    RONA_REAPKIT_FOLLOW_UNLOCK). device None = the whole kit"""
    if UNLOCKED or _switch(SWITCH):
        return True
    return device in FOLLOWERS and (FOLLOW_UNLOCKED or _switch(FOLLOW_SWITCH))


def any_open():
    """(2026-11-17) some part of the kit is open on this PC: the whole kit, or its followers + park"""
    return unlocked() or unlocked(FOLLOWERS[0])


def is_key(arg):
    return isinstance(arg, str) and arg.startswith("kit:")


def opens(key):
    """(2026-11-17) `borrow <id> kit:<device>` goes to the kit (cli_add): that device is open here - or some part of the kit is and the
    key names no device of it (cli_add then lists the open ones); else it gets the answer a locked kit always gave"""
    dev = key[4:] if is_key(key) else ""
    return unlocked(dev) if dev in DEVICES else any_open()


def _need_open(name, device=None):
    """2026-11-16 review: EVERY public drawing entry asks the lock itself (the devices, park_js, look) - not only template()'s
    wrappers: a style's own theme.py that imported the kit and called it drew it on a locked PC. Locked = ValueError (hf_build's
    skip: the shot keeps its footage), nothing drawn. 2026-11-17: per device - `device`, else `name` when it is one (park_js asks
    for park; look() with no device: any part of the kit open)"""
    dev = device or (name if name in DEVICES else None)
    if not (unlocked(dev) if dev else any_open()):
        raise ValueError(f"{name}: {LOCKED_MSG}")


# ================================================================================================ small helpers
def _esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _say(msg):
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def _dry(ctx):
    """plan_gemini's dry run (a throwaway page in a rona_tpl_* temp folder): draw what is cheap, never measure anything"""
    hf = str(getattr(ctx, "hf", "") or "")
    return bool(hf) and os.path.basename(os.path.dirname(os.path.abspath(hf))).startswith(DRY)


def _num(v, d=None):
    try:
        if isinstance(v, bool):
            return d
        return float(str(v).replace(",", "").strip()) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        return d


def _fmt(v):
    """a number as the page writes it: thousands separators, at most 2 decimals - the way the video's own language writes them
    (studio/vlang.py num: hf_build builds the page in it; English = exactly as before). 2026-11-16 review (group 2): the kit wrote them
    the English way - a French video's line chart showed '1,500 M' beside its counter's '2 243,5 M' (the R4 bug mwdmfoyt again)"""
    f = _num(v)
    if f is None:
        return str(v)
    from studio import vlang as VL
    if abs(f - round(f)) < 1e-9:
        return VL.num(int(round(f)))
    return VL.num(f, 2).rstrip("0").rstrip(VL.seps()[1])


def _year(v):
    """a year as the page writes it: never grouped ("2025"), a fraction with the video's own decimal mark ("2025,5" in French)"""
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    from studio import vlang as VL
    return f"{v:g}".replace(".", VL.seps()[1])


def _hexn(c):
    from studio import animcolor as AC
    return AC.norm(c)


def _rgb(c):
    c = _hexn(c) or "#000000"
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _rgba(c, a):
    r, g, b = _rgb(c)
    return f"rgba({r},{g},{b},{a:.3g})"


def _lum(c):
    def ch(x):
        x /= 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(c)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _mix(a, b, t):
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    return "#%02X%02X%02X" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def _on(c, lk):
    """the style's own ink that reads on colour c (its dark on a light colour, its light on a dark one)"""
    return lk["dark"] if _lum(c) > 0.42 else lk["light"]


def _list(v):
    if isinstance(v, (list, tuple)):
        return list(v)
    if v is None or v == "":
        return []
    return [v]


def _times(times, k, dflt):
    v = times[k] if isinstance(times, (list, tuple)) and k < len(times) else None
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else dflt


# ================================================================================================ the style's own look
DEFAULT_LOOK = {"accent": "#FF3B6B", "accent2": "#3DF2C4", "light": "#F7F3EC", "dark": "#0F0B18", "display": "Mont", "dw": 800,
                "text": "Mont", "tw": 600}


def _weight(v):
    v = str(v or "").strip().lower()
    return {"bold": 700, "bolder": 800, "normal": 400, "lighter": 300}.get(v) or (int(v) if re.fullmatch(r"\d{3}", v) else None)


def _fonts(own):
    """the style's own families: the one its big / heavy text uses (display) and the rest (text) + their usual weights"""
    from studio import animcolor as AC
    disp, text, wts = {}, {}, {}
    for head, body in AC.rules(str((own or {}).get("css") or "")):
        if not body:
            continue
        fam = re.search(r"font-family\s*:\s*['\"]?([^'\",;}]+)", body)
        if not fam:
            continue
        f = fam.group(1).strip()
        w = _weight((re.search(r"font-weight\s*:\s*([\w]+)", body) or [None, None])[1]) or 400
        sz = re.search(r"font-size\s*:\s*([\d.]+)px", body)
        big = w >= 700 or bool(sz and float(sz.group(1)) >= 56)
        (disp if big else text)[f] = (disp if big else text).get(f, 0) + 1
        wts.setdefault(f, []).append(w)
    d = max(disp, key=disp.get) if disp else (max(text, key=text.get) if text else DEFAULT_LOOK["display"])
    rest = {f: n for f, n in list(text.items()) + list(disp.items()) if f != d}
    t = max(text, key=text.get) if text else (max(rest, key=rest.get) if rest else d)
    dw = max(set(wts.get(d) or [800]), key=(wts.get(d) or [800]).count)
    tw = max(set(wts.get(t) or [600]), key=(wts.get(t) or [600]).count)
    return {"display": d, "dw": dw if d in wts else DEFAULT_LOOK["dw"], "text": t, "tw": tw if t in wts else DEFAULT_LOOK["tw"]}


def look(sid, mod=None, device=None):
    """the reaped style's own colours + fonts -> {"accent", "accent2", "light", "dark", "display", "dw", "text", "tw"} (its THEME's
    accent / background first, then its palette by role - studio/reapborrow.palette, its BORROWED block left out - then the kit's
    defaults); cached per loaded THEME. dark = the first of its own background, its palette's dark, its darkest neutral colour that IS
    dark; accent2 = its palette's second hue, else its own accent made lighter (2026-11-16 review, group 2: a light style's panels
    were the kit's plum, never its own ink, and a style of one accent got the kit's mint as its second colour). device = the device
    it is for (2026-11-17: open when that device is; none = any part of the kit open); "sid" = whose look it is (2026-11-26: a layout
    device stands on that style's own stage - _backdrop)"""
    _need_open("look", device)
    mod = mod or sys.modules.get(f"user_style_{sid}")
    if mod is None:
        try:
            from studio import user_styles as U
            mod = U._load(sid)
        except Exception:                           # noqa: BLE001 - (no style: the kit's own look)
            mod = None
    th = getattr(mod, "THEME", None) if mod is not None else None
    own = getattr(th, "_own", None) if th is not None and hasattr(th, "_own") else (th if isinstance(th, dict) else {})
    key = (sid, id(th))
    with _LOCK:
        if key in _LOOKS:
            return dict(_LOOKS[key])
    pal = {}
    try:
        from studio import reapborrow as RB
        pal = RB.palette(sid, own, mod) or {}
    except Exception:                               # noqa: BLE001 - the kit's defaults then
        pal = {}
    acc = _hexn(own.get("accent")) or _hexn(pal.get("accent")) or DEFAULT_LOOK["accent"]
    roles = pal.get("roles") if isinstance(pal.get("roles"), dict) else {}
    hexes = lambda *rs: [h for h in (_hexn(x) for r in rs for x, _n in roles.get(r) or []) if h]   # noqa: E731
    acc2 = _hexn(pal.get("accent2"))
    if not acc2 or acc2 == acc:                     # (its second hue - animcolor's role is "second": "accent" never was one)
        acc2 = next((h for h in hexes("second") if h != acc), None)
    pale = sorted((h for h in hexes("light", "grey") if _lum(h) > 0.7),
                  key=lambda h: -_lum(h))                  # (a cream the palette files as grey is the style's light all the same)
    # the first candidate that passes the test (2026-11-16 review, group 2: a light background stopped the `or` chain, then the
    # luminance guard jumped to the kit's plum - a cream-paper style's panels came out purple-black, never in its own ink)
    light = next((c for c in [_hexn(pal.get("light"))] + pale + [_hexn(own.get("background"))] if c and _lum(c) >= 0.5),
                 None) or DEFAULT_LOOK["light"]
    neutral = sorted((h for h in hexes("dark", "grey") if h not in (acc, acc2)), key=_lum)   # (never its accent as the panels)
    dark = next((c for c in [_hexn(own.get("background")), _hexn(pal.get("dark"))] + neutral[:1] if c and _lum(c) <= 0.2),
                None) or DEFAULT_LOOK["dark"]
    lk = {"accent": acc, "accent2": acc2 or _mix(acc, light, 0.45), "light": light, "dark": dark}   # (one accent: its own, lighter -
    #                                                                                                 never the kit's mint)
    lk.update(_fonts(own))
    lk["sid"] = sid                                 # (2026-11-26, Fix 1: whose look - a layout device stands on its own stage)
    with _LOCK:
        _LOOKS[key] = dict(lk)
    return lk


def _ff(lk, which="display"):
    """the inline font-family of the style's display / text family (+ the page's own Mont)"""
    f = lk.get(which) or "Mont"
    return f"'{f}','Mont',sans-serif"


# ================================================================================================ text that fits its box
# 2026-11-16 review (group 2): no text was fitted - a long paper card title ran over its rule and first line, its lines were cut mid-
# word (an Arabic one lost its START: the clip cuts its right end), 8 month labels ran into each other, a Gantt row label was cut, a
# 3-word icon label ran over its neighbour's. Sizes are measured in the font files the page itself declares (studio.motion's faces +
# the page THEME's: the style's own) with PIL - as the GTA packs fit their titles (gta_countdown _fit) - with 6 % of the box kept free;
# a text still too long at the smallest size is clamped (an ellipsis), never cut silently or laid over its neighbour
_PIL, _FACES = {}, {}


def _faces(ctx):
    """{family: [(lowest weight, highest weight, file)]} the page declares: studio.motion's own faces + its THEME's"""
    th = getattr(ctx, "theme", None) or {}
    key = repr(th.get("faces"))
    if key not in _FACES:
        rows = []
        try:
            from studio import motion as M
            rows = re.findall(r"font-family:'([^']+)';src:url\('fonts/([^']+)'\);font-weight:([\d ]+)", M.font_css())
        except Exception:                           # noqa: BLE001 - (no faces: the estimate below)
            pass
        rows = list(rows) + [tuple(str(v) for v in f[:3]) for f in th.get("faces") or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
        out = {}
        for a, f, w in rows:
            ws = [int(v) for v in re.findall(r"\d{3}", w)] or [400]
            out.setdefault(a, []).append((min(ws), max(ws), f))
        _FACES[key] = out
    return _FACES[key]


def _font_file(ctx, fam, wt=400):
    """the file the browser draws family `fam` at weight `wt` with (its face of the nearest weight; a family the page does not
    declare: Mont, the page's own fallback in _ff) - None when there is none on disk"""
    fs = _faces(ctx)
    cands = fs.get(str(fam)) or fs.get("Mont") or []
    if not cands:
        return None
    wt = int(_num(wt, 400) or 400)
    f = min(cands, key=lambda c: (0 if c[0] <= wt <= c[1] else min(abs(wt - c[0]), abs(wt - c[1])), -c[1]))[2]
    p = os.path.join(ROOT, "library", "fonts", f)
    return p if os.path.isfile(p) else None


def _foreign(s):
    """letters a Latin display font has not got (Arabic, Hebrew, CJK ...): the browser draws them in another font"""
    import unicodedata
    return any(ord(c) > 0x24F and unicodedata.category(c).startswith("L") for c in str(s))


def _tw(ctx, s, size, fam, wt=400, ls=0.0):
    """the width (px) of text s in family `fam` / weight `wt` / `size` px (letter-spacing ls em) as the page draws it: its font file's
    own advances (PIL); no file, or letters it has not got: 0.62 em a letter at least"""
    s = str(s)
    est = len(s) * size * 0.62
    w, p = None, _font_file(ctx, fam, wt)
    if p:
        try:
            from PIL import ImageFont
            k = (p, int(size))
            if k not in _PIL:
                _PIL[k] = ImageFont.truetype(p, int(size))
            w = float(_PIL[k].getlength(s))
        except Exception:                           # noqa: BLE001 - (a font PIL cannot read: the estimate)
            w = None
    if w is None or _foreign(s):
        w = max(w or 0.0, est)
    return w + float(ls) * size * len(s)


def _rows(ctx, s, size, width, fam, wt=400, ls=0.0):
    """(rows, every word fits): s wrapped word by word into rows of `width` px, the way the browser wraps it"""
    words = str(s).split()
    if not words:
        return 1, True
    rows, cur, whole = 1, "", True
    for w in words:
        cand = f"{cur} {w}" if cur else w
        if cur and _tw(ctx, cand, size, fam, wt, ls) > width:
            rows, cand = rows + 1, w
        if _tw(ctx, w, size, fam, wt, ls) > width:
            whole = False
        cur = cand
    return rows, whole


def _fit(ctx, s, size, width, fam, wt=400, rows=1, lo=18, ls=0.0):
    """(the biggest size from `size` down to `lo` - 2 px steps - at which s fits in `rows` rows of `width` px with 6 % kept free,
    the rows it takes at that size, whether it fits there)"""
    size, lo = int(size), int(min(lo, size))
    while True:
        n, whole = _rows(ctx, s, size, width * 0.94, fam, wt, ls)
        if whole and n <= rows:
            return size, n, True
        if size <= lo:
            return size, n, False
        size = max(lo, size - 2)


def _clamp(rows):
    """CSS that keeps a block of text to `rows` rows - an ellipsis on the last one when it is still too long (the last resort)"""
    return f"display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:{int(rows)};overflow:hidden;overflow-wrap:anywhere"


def _rtl(s):
    """s reads right to left: its first strong letter is Arabic / Hebrew ... (the browser's dir="auto" rule)"""
    import unicodedata
    for c in str(s):
        b = unicodedata.bidirectional(c)
        if b in ("R", "AL"):
            return True
        if b == "L":
            return False
    return False


def _dir(s):
    """the dir attribute of an element that shows s: ' dir="rtl"' for a right-to-left text (its start at its right), '' otherwise"""
    return ' dir="rtl"' if _rtl(s) else ""


# ================================================================================================ the shot's camera (followers)
def cam_at(cam, t):
    """the shot picture's (scale, xPercent, yPercent) at page time t - its segments as hf_build.shot_cam read them off the page (the
    last one that has started; before the first: its start values, as GSAP renders them)"""
    segs = (cam or {}).get("segs") or []
    if not segs:
        return 1.0, 0.0, 0.0
    cur = segs[0]
    for sg in segs:
        if float(sg[0]) <= t + 1e-6:
            cur = sg
    a, d, (s0, s1), (x0, x1), (y0, y1), e = cur
    p = 1.0 if float(d) <= 0 else max(0.0, min(1.0, (t - float(a)) / float(d)))
    if 0.0 < p < 1.0:
        try:
            from studio import stillmotion as SM
            q = SM.py_ease(e)(p)
        except Exception:                           # noqa: BLE001 - an ease it cannot read: linear
            q = p
    else:
        q = p
    return s0 + (s1 - s0) * q, x0 + (x1 - x0) * q, y0 + (y1 - y0) * q


def fit(size, kind="video"):
    """(scale, offset x, offset y) of a file's frame inside the page's 1920 x 1080 picture element: cover (the renderer's
    `scale=1920:1080:force_original_aspect_ratio=increase,crop` / object-fit cover), a vertical clip full height in the middle (VFILL)"""
    w, h = (size or (0, 0))[:2] if size else (0, 0)
    if not w or not h:
        return 1.0, 0.0, 0.0
    if kind == "video" and h > w * 1.05:
        c = H / float(h)
        return c, (W - w * c) / 2.0, 0.0
    c = max(W / float(w), H / float(h))
    return c, (W - w * c) / 2.0, (H - h * c) / 2.0


def to_screen(cam, u, v, t, size=None):
    """a point of the shot's file (u, v = fractions of its frame) -> page pixels at page time t: fitted into the picture element,
    then through the element's camera (scale around its transform-origin, then its xPercent / yPercent)"""
    c, ox_, oy_ = fit(size, (cam or {}).get("kind") or "video")
    if size and size[0] and size[1]:
        px, py = ox_ + u * size[0] * c, oy_ + v * size[1] * c
    else:
        px, py = u * W, v * H
    s, xp, yp = cam_at(cam, t)
    org = (cam or {}).get("origin") or [0.5, 0.35]
    OX, OY = float(org[0]) * W, float(org[1]) * H
    return OX + (px - OX) * s + xp / 100.0 * W, OY + (py - OY) * s + yp / 100.0 * H


def _vdur(path):
    if path in _DUR:
        return _DUR[path]
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, errors="replace", timeout=60).stdout.strip()
        d = float(out or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        d = 0.0
    _DUR[path] = d
    return d


class NotFound(ValueError):
    """2026-11-17 (the Glooby re-reap, kit bug 1): a follower with nobody to follow in its shot's own picture - hf_build's skip, as
    every ValueError (the shot keeps its footage), and `plain` = ONE plain build-log line after "shot N: <template> skipped - ": what
    it looked for, in which clip (a member's video never just loses the device)"""
    def __init__(self, msg, plain):
        super().__init__(msg)
        self.plain = plain


def _track(src, subject, at, cam, dur):
    """(the track, the camera, slow) - the subject measured on the shot's own file at the moment this page plays it (hf_build's cam;
    a call without one - a demo page, a test - plays the file from its start, no camera)"""
    from studio import subjtrack as ST
    cam = dict(cam) if isinstance(cam, dict) else {}
    f = cam.get("file") or src
    if not f or not os.path.isfile(str(f)):
        raise NotFound(f"no picture to follow a {subject or 'face'} in ({f}) - the shot keeps its footage",
                       f"it has no picture of its shot to look for a {subject or 'face'} in ({os.path.basename(str(f or '')) or 'none'}) "
                       f"- left out, the shot keeps its footage")
    kind = cam.get("kind") or ("image" if str(f).lower().endswith(ST.PICS) else "video")
    cam.update(kind=kind, file=f)
    cam.setdefault("origin", [0.5, 0.35])
    cam.setdefault("segs", [])
    if cam.get("inset"):
        raise NotFound("its shot is a framed card (a web page / a portrait) - nothing to follow on it, the shot keeps its footage",
                       "its shot is a framed card (a web page / a portrait): nothing to follow on it - left out, the shot keeps its "
                       "footage")
    slow = 1.0
    if kind == "video":                              # (norm_video slows a clip shorter than the shot needs: the page plays it slower)
        d, need = _vdur(f), _num(cam.get("need"), 0.0)
        if d and need and d < need:
            slow = min(need / d, 2.5)
    tr = ST.track(f, (_num(cam.get("at"), 0.0) or 0.0) / slow, max(float(dur), 0.1) / slow, subject or "face", at)
    return tr, cam, slow


def _path(tr, cam, slow, t0, dur, step=0.1):
    """[(page t, X, Y, Wpx, Hpx)] of the subject's box on the page every `step` s from t0 (until it is lost), the loss's page time
    (or None) and whether it moves at all on the page (its own motion or the camera's)"""
    ss = tr.get("samples") or []
    size = tr.get("size") or None
    lost = (t0 + float(tr["lost"]) * slow) if tr.get("lost") is not None else None
    end = min(t0 + dur, lost) if lost is not None else t0 + dur
    last_t = ss[-1][0] if ss else 0.0
    fps = float(tr.get("fps") or 10)

    def box(tf):
        if tf <= ss[0][0]:
            return ss[0][1:]
        for a, b in zip(ss, ss[1:]):
            if a[0] <= tf <= b[0]:
                u = (tf - a[0]) / max(b[0] - a[0], 1e-6)
                return [a[i] + (b[i] - a[i]) * u for i in range(1, 5)]
        return ss[-1][1:]
    c, _ox, _oy = fit(size, cam.get("kind") or "video")
    sw, sh = ((size[0] * c, size[1] * c) if size and size[0] and size[1] else (W, H))
    pts, t = [], t0
    while t <= end + 1e-6 and ss:
        tf = (t - t0) / slow
        if tf > last_t + 1.5 / fps:                  # (the file ended before the overlay did: it holds its last place)
            break
        cx, cy, bw, bh = box(tf)
        X, Y = to_screen(cam, cx, cy, t, size)
        s, _x, _y = cam_at(cam, t)
        pts.append((round(t, 3), X, Y, bw * sw * s, bh * sh * s))
        t += step
    moves = len(pts) > 1 and any(abs(p[1] - pts[0][1]) > 0.6 or abs(p[2] - pts[0][2]) > 0.6 or abs(p[3] - pts[0][3]) > 0.6
                                 for p in pts)
    return pts, lost, moves


def _keyframes(ctx, sel, pts, boxf, moves):
    """the moving element's place: a set at its start, then (when it moves) one straight tween per sample step - fromTo, every value
    written out (any frame can be rendered first)"""
    if not pts:
        return
    v = [boxf(p) for p in pts]
    fmt = lambda b: f"x:{b[0]:.1f},y:{b[1]:.1f},width:{b[2]:.1f},height:{b[3]:.1f}"
    ctx.js.append(f'tl.set("{sel}",{{{fmt(v[0])}}},{pts[0][0]:.3f});')
    if not moves:
        return
    for (a, b), (p, q) in zip(zip(v, v[1:]), zip(pts, pts[1:])):
        ctx.js.append(f'tl.fromTo("{sel}",{{{fmt(a)}}},{{{fmt(b)},duration:{q[0] - p[0]:.3f},ease:"none"}},{p[0]:.3f});')


def _cut(t0, dur):
    """(2026-11-17 round 2) a template's own CUT: hf_build calls it with the rest of its shot + 0.05 s (gtakit.hold's convention) -
    where a follower's way out ends and its hard stop goes"""
    return _hold(None, t0, dur).cut


def _gone(ctx, sels, t, d=0.25, end=None):
    """the way out: each fades from t over d. end = its CUT (the followers - 2026-11-17, kit bug 13: the renderer's lint
    gsap_exit_missing_hard_kill, "a seek could leave one visible"): the fade ends by it, then a HARD STOP, a tl.set opacity 0 exactly
    where the fade ends. 2026-11-17 round 2 (rr3_preview3.log flagged the spotlight at its 53.30 s cut): the lint matches an exit to
    the clip start it ends on - the next shot's, AT the cut - and wants the kill within 0.05 s of that; round 1 put it at the
    element's own end, 0.05 s past the cut (hf_build's tail: 53.35)"""
    t, d = round(t, 3), round(d, 2)
    if end is not None:
        t = min(t, round(end - d, 3))               # (a subject lost just before its cut: its fade still ends by the cut)
    for sel in sels:
        ctx.js.append(f'tl.to("{sel}",{{opacity:0,duration:{d:.2f},ease:"power1.in"}},{t:.3f});')
        if end is not None:
            ctx.js.append(f'tl.set("{sel}",{{opacity:0}},{t + d:.3f});')


def _kill(ctx, sel, at):
    """(2026-11-17 round 2) a hard stop where a flash that ends hidden ends (the renderer's lint: any exit may end on a clip start)"""
    ctx.js.append(f'tl.set("{sel}",{{opacity:0}},{at:.3f});')


_OBJ = r'\{(?:[^{}"\']|"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|\{[^{}]*\})*\}'
_TWEEN = re.compile(r'tl\.(to|fromTo)\(\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')\s*,\s*(' + _OBJ + r')(?:\s*,\s*(' + _OBJ + r'))?')
_HIDDEN = re.compile(r'(?:^|[{,\s])["\']?(?:(?:opacity|autoAlpha)["\']?\s*:\s*(?:0+(?:\.0*)?|\.0+)\s*(?=[,}])|visibility["\']?\s*:\s*'
                     r'["\']hidden["\']|display["\']?\s*:\s*["\']none["\'])')


def _exit_sels(lines):
    """(2026-11-17 round 2 review) the selectors a template's own timeline lines take OUT - each to / fromTo whose end state is hidden
    (opacity / autoAlpha 0, visibility hidden, display none: the renderer's lint's exit) - each once, its string literal as written
    (the lint matches a hard kill to that exact selector)"""
    out = []
    for m in _TWEEN.finditer("\n".join(lines)):
        end = m.group(4) if m.group(1) == "fromTo" else m.group(3)
        if end and _HIDDEN.search(end) and m.group(2) not in out:
            out.append(m.group(2))
    return out


def _follow_setup(ctx, t0, dur, src, subject, at, cam, name):
    """the followers' common start: (pts, lost, moves, the track) on the page, or None in the planner's dry run; nothing found =
    NotFound (hf_build's skip, said in one plain build-log line)"""
    if _dry(ctx):
        return None
    tr, cam, slow = _track(src, subject, at, cam, dur)
    sub, clip = subject or "face", os.path.basename(str(cam.get("file") or src or ""))
    where = f"{clip} from {_num(cam.get('at'), 0.0) or 0.0:.1f} s" if cam.get("kind") == "video" else clip
    if not tr.get("found"):
        dim_ = "; the clip is dim: in a brightened copy" if tr.get("lifted") else ""
        raise NotFound(f"{name}: the {sub} is not found in the shot's picture ({tr.get('why') or 'nothing to follow'}) - "
                       f"the shot keeps its footage",
                       f"it lost the {sub} {(_num(tr.get('lost'), 0.0) or 0.0) * slow:.1f} s into its shot's own picture, too soon to mark "
                       f"({where}{dim_}) - left out, the shot keeps its footage" if tr.get("lost") is not None else    # (2026-11-17 review:
                       f"it found no {sub} in its shot's own picture - it looked for {tr.get('looked') or 'it'} at the overlay's start "
                       f"({where}{dim_}) - left out, the shot keeps its footage")          # a person it could not hold - subjtrack HOLD_S)
    pts, lost, moves = _path(tr, cam, slow, t0, dur)
    if not pts:
        raise NotFound(f"{name}: the {sub} is lost at once - the shot keeps its footage",
                       f"it lost the {sub} at once in its shot's own picture ({where}) - left out, the shot keeps its footage")
    return pts, lost, moves, tr


# ================================================================================================ the followers' look (2026-11-17)
COLORS = {"white": "#FFFFFF", "black": "#000000", "cream": "#F6DEBA", "lilac": "#C9A0FF", "red": "#FF3B3B"}   # the named colours a
#   follower's look takes, beside the style's own roles (accent, accent2, light, dark) and any hex
LOOKS = {   # 2026-11-17 (the Glooby re-reap, kit bugs 3-5 + 11): the followers' look - the style's OWN, measured on the reference by the
    #         reap (zoom / seq) and filed with --set <name>=<value>, never a CSS patch of the kit's classes (it broke with any kit change)
    "color": ("colour", 'the ring / brackets / light: "accent" (the style\'s), "accent2", "light", "dark", "white", "lilac", "cream", '
                        '"red" or a hex'),
    "ring": (("glow", "thin", "double"), '"glow" (one thick glowing ring), "thin" (one thin ring) or "double" (a thin double ring)'),
    "kind": (("brackets", "reticle", "x", "target"), '"brackets" (4 corners), "reticle" (a ring + cross ticks), "x" (an X) or "target" '
                                                     '(a thin ring + an X of 4 ticks) - every mark but the brackets is ROUND'),
    "ring_color": ("colour", "the round mark's ring (reticle / target) when it is not color - a colour as above"),
    "label_at": (("side", "right", "left", "under", "above"), '"side" (beside it, on the side with room), "right", "left", "under" '
                                                             'or "above"'),
    "label_bg": ("colour", "the label's fill - a colour as above (empty: the mark's colour; track_bracket's \"dark\" = a dark plate "
                           "with a rim)"),
    "label_ink": ("colour", 'the label\'s letters - a colour as above ("auto" = what reads on its fill; empty: the mark\'s colour)'),
    "flash": ("bool", "the entrance flash, true / false (the ring's pulse, a flash shaped like the bracket's mark, the light's opening "
                      "white: the whole frame, closing onto the subject in ~10 frames)"),
    "aim": (("head", "body", "centre"), 'on a person: "head" (the light on the head), "body" (the upper body) or "centre" (the box)'),
    "rim": ("bool", "the thin rim at the light's edge, true / false"),
    "lit": ("bool|colour", "a soft light IN the disc: true (the style's light), a colour as above, or false (the picture as it is)"),
    "outside": (("dark", "grey"), '"dark" (round the light the frame dims to the style\'s dark) or "grey" (greyed out and dimmed - only '
                                  'outside the disc: the clip\'s own colours in it)'),
    "size": ("number", "the light's width in head widths, 0.5-12 (1.6 = a light that hugs the head; a face: its own width, a person: "
                       "its head, anything else: its own width) - none: the kit's own size"),   # (2026-11-17 round 2: the audit, ours 4)
}
# 2026-11-26 (Video Reaper phase 2 fixes, Fix 1): the LAYOUT devices' look - the followers' LOOKS mechanism reused, one table per
# device ({key: (kind, doc)}, the same kinds): the reap measures it on the reference and files it with --set <name>=<value>, and
# borrow refuses a value the kit cannot draw (_look_bad reads the device's own table first); later fixes add their keys to it
_BACKDROP = (("auto", "stage", "footage"),
             '"auto" (the style\'s own stage - its stage template, else its stage rule -, else the shot\'s footage, dimmed), '
             '"stage" (the style\'s own stage, else the kit\'s dark stage - never the footage) or "footage" (the shot\'s footage, '
             'dimmed, else the kit\'s dark stage: as before)')
LAYOUT_LOOKS = {
    "line_chart": {"backdrop": _BACKDROP,           # (2026-11-26, fix 6 looks: its columns, its panel)
                   "mode": (("line", "bars"), '"line" (a line that draws itself, a dot + its value on each point) or "bars" (a '
                                              'column per point, growing from the baseline)'),
                   "panel": ("bool", "the chart on its panel, true / false (false: no panel - the chart over the frame on the "
                                     "style's own stage, its title bigger in the style's accent gradient under its kicker)"),
                   "curve": (("straight", "smooth"), '"straight" (point to point) or "smooth" (a monotone curve through '
                                                     'the points: never past them - never under the baseline)')},
    "gantt": {"backdrop": _BACKDROP,
              "bars": (("bars", "pills"), '"bars" (bars that grow beside a names column) or "pills" (no names column: '
                                          'each row\'s label inside its rounded pill, on a thin rail)')},
    "paper_card": {"backdrop": _BACKDROP,
                   "layout": (("card", "portrait"), '"card" (a landscape card, its lines typed - as before) or "portrait" (a '
                                                    'portrait document: its header beside an ID photo, up to 6 fields - [label, '
                                                    'value] - each typed on its words, above the stamp)')},
    "neon_figure": {"backdrop": _BACKDROP,          # (2026-11-26, Fix 8 - label_at: its own places, never a follower's)
                    "stroke": (("regular", "bold", "thin"), '"regular" (the kit\'s own outline), "bold" (a heavier one, the '
                                                            'reference\'s thick neon) or "thin" (a finer one)'),
                    "label_at": (("under", "above"), '"under" (just under its feet) or "above" (over its head - a row of n: over '
                                                     'the row)')},
    "icon_tiles": {"backdrop": _BACKDROP,
                   "tiles": (("neon", "solid", "line"), '"neon" (a dark tile, a glowing line icon), "solid" (a tile in the '
                                                        'style\'s colour) or "line" (the icon alone)'),
                   "layout": (("row", "list"), '"row" (the tiles in a row across the frame) or "list" (ONE side panel, a row '
                                               'per item: its icon tile + its label, the backdrop on the other side)'),
                   "side": (("left", "right"), 'the side of the frame the list stands on (layout "list"): "left" or "right"')},
}


def _col(v, lk, dflt="accent"):
    """a look setting's colour -> "#RRGGBB": the style's own role (accent / accent2 / light / dark), a named colour (COLORS) or a hex;
    none / '' / "auto" / one it cannot read -> dflt (a role or a hex)"""
    for c in (v, dflt):
        s = str(c if c is not None and not isinstance(c, bool) else "").strip().lower()
        if not s or s == "auto":
            continue
        if s in ("accent", "accent2", "light", "dark"):
            return lk[s]
        if s in COLORS:
            return COLORS[s]
        h = _hexn(s)
        if h:
            return h
    return lk["accent"]


def _flag(v, dflt=True):
    """a true / false look setting (a planner's or a reap's "false", 0, "off" ...)"""
    if isinstance(v, bool):
        return v
    s = str(v if v is not None else "").strip().lower()
    return True if s in ("1", "true", "yes", "on") else False if s in ("0", "false", "no", "off", "none") else dflt


def _look_bad(k, v, dev=None):
    """a look setting the kit cannot draw -> why (None: it can) - borrow kit:<device> --set refuses it when it is filed; dev = the
    device it is for (2026-11-26, Fix 1: a layout device's own table, LAYOUT_LOOKS, first - else the followers' LOOKS)"""
    kind, doc = (LAYOUT_LOOKS.get(dev) or {}).get(k) or LOOKS[k]
    if kind == "number":                            # (2026-11-17 round 2: track_spot's size)
        n = None if isinstance(v, bool) else _num(v)
        return None if n is not None and 0.5 <= n <= 12 else f"{k}={v!r} - {doc}"
    if kind == "bool" or (kind == "bool|colour" and isinstance(v, bool)):
        return None if isinstance(v, bool) else f"{k}={v!r} - {doc}"
    if kind in ("colour", "bool|colour"):
        s = str(v if v is not None else "").strip().lower()
        return None if (s in ("", "auto", "accent", "accent2", "light", "dark") or s in COLORS or _hexn(s)) else \
            f"{k}={v!r} is no colour it draws - {doc}"
    return None if str(v).strip().lower() in kind else f"{k}={v!r} - {doc}"


def _side(label_at, x):
    """where a follower's label goes: right / left / under / above; "side" = beside it, on the side with room (its left when the
    subject is right of 62 % of the frame)"""
    s = str(label_at or "side").strip().lower()
    return s if s in ("right", "left", "under", "above") else ("left" if x > W * 0.62 else "right")


def _pill_size(ctx, label, lk):
    """(2026-11-17 review) the follower label pill's (w, h) px as _label_html draws it: its text in the style's display font, 40 px,
    .02em apart, 20 px padding each side, 62 px high"""
    return _tw(ctx, label, 40, lk.get("display") or "Mont", lk.get("dw") or 800, 0.02) * 1.04 + 40.0, 62.0


def _in_frame(side, boxes, size, bracket=False):
    """2026-11-17 review (finding 4): the explicit places never looked at the frame - a person's ring put its name UNDER the 1080 px
    frame, a target at the right its label off the right edge. -> the place for a label of `size` (w, h) px round its mark's keyframe
    boxes [(x, y, w, h)]: `side` when the label stays inside the 1920 x 1080 frame (8 px kept free) at every box, else its opposite,
    then the other two (beside it: the side with room first); none fits: the one that leaves it least. bracket = track_bracket's
    plate (left-aligned above / under its mark, 14 px off; 18 px beside it) - else the followers' pill (centred, 16 px; 22 px)"""
    lw, lh = size

    def out(s):
        worst = -1e9
        for x, y, w, h in boxes:
            if s in ("under", "above"):
                g_ = 14 if bracket else 16
                l_, t_ = (x if bracket else x + (w - lw) / 2.0), (y + h + g_ if s == "under" else y - g_ - lh)
            else:
                g_ = 18 if bracket else 22
                l_, t_ = (x + w + g_ if s == "right" else x - g_ - lw), y + h / 2.0 - (22 if bracket else 31)
            worst = max(worst, 8 - l_, l_ + lw - (W - 8), 8 - t_, t_ + lh - (H - 8))
        return worst
    pair = {"under": "above", "above": "under", "right": "left", "left": "right"}
    room = _side("side", sum(b[0] + b[2] / 2.0 for b in boxes) / max(len(boxes), 1))
    order = [side, pair[side]] + ([room, pair[room]] if side in ("under", "above") else ["under", "above"])
    return next((s for s in order if out(s) <= 0), min(order, key=out))


def _label_html(label, lk, side, cls="rk-lab", bg=None, ink=None, lead=None):
    """a follower's label pill: beside it ("right" / "left", on a short lead line) or under / above it, centred (2026-11-17: its place
    and colours are look settings); bg / ink / lead none = the style's accent, what reads on it, the accent"""
    if not str(label or "").strip():
        return ""
    bgc = bg or lk["accent"]
    inkc = ink or _on(bgc, lk)
    led = lead or bgc
    pill = (f'white-space:nowrap;font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:40px;line-height:1;letter-spacing:.02em;'
            f'color:{inkc};background:{bgc};padding:11px 20px 11px;border-radius:10px;box-shadow:0 0 26px {_rgba(bgc, .55)},'
            f'0 8px 22px rgba(0,0,0,.35)')
    if side in ("under", "above"):
        at = "top:calc(100% + 16px)" if side == "under" else "bottom:calc(100% + 16px)"
        return (f'<div class="{cls}-at" style="position:absolute;left:0;right:0;{at};display:flex;justify-content:center">'
                f'<div class="{cls}" style="{pill}">{_esc(label)}</div></div>')
    pos = "left:calc(100% + 22px)" if side == "right" else "right:calc(100% + 22px)"
    lead_at = "left:100%" if side == "right" else "right:100%"
    return (f'<i style="position:absolute;{lead_at};top:calc(50% - 1.5px);width:22px;height:3px;background:{led};'
            f'box-shadow:0 0 10px {_rgba(led, .8)}"></i>'
            f'<div class="{cls}" style="position:absolute;{pos};top:calc(50% - 31px);{pill}">{_esc(label)}</div>')


def _lab_in(ctx, sel, side, at):
    """a follower's label coming in: from its side (beside it), a little from above / below (under / above it)"""
    if side in ("under", "above"):
        ctx.js.append(f'tl.fromTo("{sel}",{{opacity:0,y:{-10 if side == "under" else 10}}},{{opacity:1,y:0,duration:0.32,'
                      f'ease:"power3.out"}},{at:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("{sel}",{{opacity:0,x:{-24 if side == "right" else 24}}},{{opacity:1,x:0,duration:0.32,'
                      f'ease:"power3.out"}},{at:.3f});')


def _ink_of(label_ink, lk, dflt):
    """a label's letters: "auto" = what reads on its fill (None); else a colour (dflt when empty)"""
    return None if str(label_ink if label_ink is not None else "").strip().lower() == "auto" else _col(label_ink, lk, dflt)


def track_ring(ctx, t0, dur, src, subject="face", label="", at=None, cam=None, look=None, color="accent", ring="glow", label_at="side",
               label_bg="", label_ink="auto", flash=True):
    """A glowing ring that FOLLOWS a face (a person, a car) through its shot - measured on the shot's own picture when the page is
    built; it locks on with a pulse, a label pill rides on it (a name, 1-3 words). A subject that stays still = fixed, one that leaves
    = the ring fades out there. subject = "face" | "person" | "car"; at = which one when several ("left" / "right" / [x%, y%])."""
    _need_open("track_ring")
    lk = look or DEFAULT_LOOK
    got = _follow_setup(ctx, t0, dur, src, subject, at, cam, "track_ring")
    if got is None:
        return
    pts, lost, moves, _tr = got
    acc, light = _col(color, lk), lk["light"]           # (2026-11-17: its colour a look setting - the style's accent by default)
    face = str(subject or "face").lower() in ("face", "head")
    mean_x = sum(p[1] for p in pts) / len(pts)
    side = _side(label_at, mean_x)
    rid = ctx.uid("rkr")

    def boxf(p):
        if face:
            d = max(max(p[3], p[4]) * 1.35, 96.0)
            return (p[1] - d / 2, p[2] - d / 2, d, d)
        w_, h_ = max(p[3] * 1.18, 96.0), max(p[4] * 1.12, 96.0)
        return (p[1] - w_ / 2, p[2] - h_ / 2, w_, h_)
    b0 = boxf(pts[0])
    if str(label or "").strip():                        # 2026-11-17 review: never off the frame (a person's ring reaches its bottom)
        side = _in_frame(side, [boxf(p) for p in pts], _pill_size(ctx, label, lk))
    rs = str(ring or "glow").strip().lower()
    if rs == "double":                                  # 2026-11-17 (kit bug 5): a THIN DOUBLE ring (the Glooby channel's, in white)
        gap = max(7.0, 0.045 * b0[2])
        rings = (f'<i style="position:absolute;inset:0;border-radius:50%;border:3px solid {acc};box-shadow:0 0 12px {_rgba(acc, .6)}"></i>'
                 f'<i style="position:absolute;inset:{gap:.1f}px;border-radius:50%;border:2px solid {acc};box-shadow:0 0 10px '
                 f'{_rgba(acc, .5)}"></i>')
    elif rs == "thin":
        rings = f'<i style="position:absolute;inset:0;border-radius:50%;border:3px solid {acc};box-shadow:0 0 16px {_rgba(acc, .7)}"></i>'
    else:
        bw = 6 if b0[2] >= 200 else 5
        rings = (f'<i style="position:absolute;inset:0;border-radius:50%;border:{bw}px solid {acc};box-shadow:0 0 24px {_rgba(acc, .85)},'
                 f'inset 0 0 18px {_rgba(acc, .5)}"></i>')
    fl = _flag(flash)
    # 2026-11-16 review: the entrance on an inner element (.rk-in), the loss fade on the ring itself - on one element a fade that ended
    # before the entrance did let the entrance set it back up (a face lost right after the cut: the ring stayed, frozen there)
    inner = (f'<div id="{rid}" class="rk-ring" style="position:absolute;left:0;top:0;width:{b0[2]:.1f}px;height:{b0[3]:.1f}px">'
             f'<div class="rk-in" style="position:absolute;inset:0;opacity:0">' + rings
             + (f'<i class="rk-pulse" style="position:absolute;inset:0;border-radius:50%;border:3px solid {_rgba(light, .9)};opacity:0">'
                f'</i>' if fl else "")
             + _label_html(label, lk, side, bg=_col(label_bg, lk, acc), ink=_ink_of(label_ink, lk, acc), lead=acc) + '</div></div>')
    ctx.clip(inner, t0, dur, 15)
    _keyframes(ctx, f"#{rid}", pts, boxf, moves)
    a = t0 + 0.05
    ctx.js.append(f'tl.fromTo("#{rid} .rk-in",{{opacity:0,scale:1.6}},{{opacity:1,scale:1,duration:0.38,ease:"back.out(1.7)"}},{a:.3f});')
    if fl:
        ctx.js.append(f'tl.fromTo("#{rid} .rk-pulse",{{opacity:0.9,scale:1}},{{opacity:0,scale:1.5,duration:0.6,ease:"power2.out"}},'
                      f'{a + 0.3:.3f});')
        _kill(ctx, f"#{rid} .rk-pulse", round(a + 0.3, 3) + 0.6)
    if str(label or "").strip():
        _lab_in(ctx, f"#{rid} .rk-lab", side, a + 0.32)
    _gone(ctx, [f"#{rid}"], lost if lost is not None else t0 + dur - 0.3, end=_cut(t0, dur))   # (round 2: AT its cut)


def _mark(k, c, rc, cls):
    """track_bracket's mark in colour c (its ring in rc): 4 corner brackets, a reticle (a ring + cross ticks), an X, or a target (a
    thin ring + an X of 4 ticks that point at its middle) - its flash draws the same mark in light (2026-11-17)"""
    glow = f"filter:drop-shadow(0 0 7px {_rgba(c, .9)})"
    if k == "reticle":
        return (f'<i class="{cls}" style="position:absolute;inset:8%;border-radius:50%;border:4px solid {rc};'
                f'filter:drop-shadow(0 0 7px {_rgba(rc, .9)})"></i>'
                + "".join(f'<i class="{cls}" style="position:absolute;{css};background:{c};{glow}"></i>' for css in (
                    "left:calc(50% - 2px);top:0;width:4px;height:18%", "left:calc(50% - 2px);bottom:0;width:4px;height:18%",
                    "top:calc(50% - 2px);left:0;height:4px;width:18%", "top:calc(50% - 2px);right:0;height:4px;width:18%")))
    if k == "x":
        return "".join(f'<i class="{cls}" style="position:absolute;left:-10%;top:calc(50% - 3px);width:120%;height:6px;'
                       f'background:{c};transform:rotate({r}deg);{glow}"></i>' for r in (45, -45, 45, -45))
    if k == "target":
        return (f'<i class="{cls}" style="position:absolute;inset:6%;border-radius:50%;border:2px solid {rc};'
                f'filter:drop-shadow(0 0 6px {_rgba(rc, .85)})"></i>'
                + "".join(f'<i class="{cls}" style="position:absolute;left:{x}%;top:calc({y}% - 3px);width:20%;height:6px;'
                          f'border-radius:3px;background:{c};transform:rotate({r}deg);{glow}"></i>'
                          for x, y, r in ((19.5, 29.5, 45), (60.5, 29.5, -45), (19.5, 70.5, -45), (60.5, 70.5, 45))))
    return "".join(f'<i class="{cls}" style="position:absolute;{v}:0;{h}:0;width:24%;height:24%;border-{v}:5px solid {c};'
                   f'border-{h}:5px solid {c};{glow}"></i>' for v, h in (("top", "left"), ("top", "right"), ("bottom", "left"),
                                                                          ("bottom", "right")))


def track_bracket(ctx, t0, dur, src, subject="car", label="", at=None, kind="brackets", cam=None, look=None, color="accent",
                  ring_color="", label_at="above", label_bg="dark", label_ink="", flash=True):
    """Scan brackets that LOCK ONTO a car (a person, a face) and follow it through its shot - four glowing corners snapping in
    (kind "reticle" = a circle with cross ticks, "x" = an X target, "target" = a thin ring + an X of 4 ticks: every mark but the
    brackets is ROUND), a label plate above it ("SPEED 140", a name). Measured on the shot's own picture; still = fixed, lost = it
    fades out there. at = which one ("left" / "right" / [x%, y%])."""
    _need_open("track_bracket")
    lk = look or DEFAULT_LOOK
    got = _follow_setup(ctx, t0, dur, src, subject, at, cam, "track_bracket")
    if got is None:
        return
    pts, lost, moves, _tr = got
    acc, light = _col(color, lk), lk["light"]
    rc = _col(ring_color, lk, acc)
    bid = ctx.uid("rkb")
    k = str(kind or "brackets").strip().lower()
    k = k if k in ("reticle", "x", "target") else "brackets"

    def boxf(p):
        w_, h_ = max(p[3] * 1.2, 90.0), max(p[4] * 1.2, 90.0)
        if k != "brackets":                             # 2026-11-17 (kit bug 3): a ROUND mark - never an oval stretched to the face box
            w_ = h_ = max(w_, h_) if max(w_, h_) <= 1.6 * min(w_, h_) else math.sqrt(w_ * h_)
        return (p[1] - w_ / 2, p[2] - h_ / 2, w_, h_)
    b0 = boxf(pts[0])
    lab = ""
    if str(label or "").strip():                        # (2026-11-17: its place + colours look settings - a dark plate above by default)
        side = str(label_at or "above").strip().lower()
        side = _side("side", sum(p[1] for p in pts) / len(pts)) if side == "side" else (side if side in ("right", "left", "under")
                                                                                        else "above")
        plate = str(label_bg or "dark").strip().lower() == "dark"
        side = _in_frame(side, [boxf(p) for p in pts], (_tw(ctx, str(label).upper(), 30, lk.get("text") or "Mont", 800, 0.08) * 1.04
                                                        + (32.0 if plate else 44.0), 51.0 if plate else 53.0), bracket=True)   # (review)
        bgc = _col(label_bg, lk, "dark")
        inkc = _ink_of(label_ink, lk, acc) or _on(bgc, lk)
        pos = {"above": "left:0;bottom:calc(100% + 14px)", "under": "left:0;top:calc(100% + 14px)",
               "right": "left:calc(100% + 18px);top:calc(50% - 22px)", "left": "right:calc(100% + 18px);top:calc(50% - 22px)"}[side]
        lab = (f'<div class="rk-blab" style="position:absolute;{pos};white-space:nowrap;font-family:{_ff(lk, "text")};font-weight:800;'
               f'font-size:30px;line-height:1;letter-spacing:.08em;text-transform:uppercase;color:{inkc};'
               + (f'background:{_rgba(bgc, .82)};border:2px solid {_rgba(inkc, .8)};padding:9px 14px 8px;border-radius:6px' if plate else
                  f'background:{bgc};padding:12px 22px 11px;border-radius:999px;box-shadow:0 .25em .7em rgba(0,0,0,.35)')
               + f'">{_esc(label)}</div>')
    fl = _flag(flash)
    # (2026-11-16 review: the entrance on the inner .rk-in, the loss fade on the box itself - as the ring.) 2026-11-17 (kit bug 2): the
    # flash was a translucent grey RECTANGLE over the whole box - a grey box over the face for 0.3 s; it is the mark itself, in light
    inner = (f'<div id="{bid}" class="rk-brk" style="position:absolute;left:0;top:0;width:{b0[2]:.1f}px;height:{b0[3]:.1f}px">'
             f'<div class="rk-in" style="position:absolute;inset:0;opacity:0">{_mark(k, acc, rc, "rk-brk-c")}'
             + (f'<div class="rk-flash" style="position:absolute;inset:0;opacity:0">{_mark(k, light, light, "rk-brk-f")}</div>' if fl else "")
             + f'{lab}</div></div>')
    ctx.clip(inner, t0, dur, 15)
    _keyframes(ctx, f"#{bid}", pts, boxf, moves)
    a = t0 + 0.05
    ctx.js.append(f'tl.fromTo("#{bid} .rk-in",{{opacity:0,scale:1.35}},{{opacity:1,scale:1,duration:0.3,ease:"power4.out"}},{a:.3f});')
    if fl:
        ctx.js.append(f'tl.fromTo("#{bid} .rk-flash",{{opacity:0.85,scale:1}},{{opacity:0,scale:1.12,duration:0.3,ease:"power2.out"}},'
                      f'{a + 0.22:.3f});')
        _kill(ctx, f"#{bid} .rk-flash", round(a + 0.22, 3) + 0.3)
    if lab:
        ctx.js.append(f'tl.fromTo("#{bid} .rk-blab",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.28,ease:"power3.out"}},{a + 0.3:.3f});')
    _gone(ctx, [f"#{bid}"], lost if lost is not None else t0 + dur - 0.3, end=_cut(t0, dur))   # (round 2: AT its cut)


def track_spot(ctx, t0, dur, src, subject="person", label="", at=None, cam=None, look=None, color="accent", aim="head", rim=True,
               lit=False, outside="dark", label_at="side", label_bg="", label_ink="auto", flash=True, size=None):
    """A SPOTLIGHT that follows a person (a face, a car) through its shot: the frame dims around a soft disc of light on them (a
    white flash over the whole frame that closes onto them as it opens, a thin rim in the style's colour, an optional label) - a
    person's light on the HEAD. Measured on the shot's own picture; still = fixed, lost = the light comes back up there. at = which
    one ("left" / "right" / [x%, y%]); size = the light's width in head widths (none: the kit's own)."""
    _need_open("track_spot")
    lk = look or DEFAULT_LOOK
    got = _follow_setup(ctx, t0, dur, src, subject, at, cam, "track_spot")
    if got is None:
        return
    pts, lost, moves, tr = got
    acc, light = _col(color, lk), lk["light"]
    sub = str(subject or "person").lower()
    face = sub in ("face", "head")
    tall = sub in ("person", "people", "man", "woman", "player", "character", "body", "figure")
    am = str(aim or "head").strip().lower()
    sp, rim_id = ctx.uid("rks"), ctx.uid("rkm")
    sz = None if isinstance(size, bool) else _num(size)
    sz = sz if sz is not None and sz > 0 else None

    def hw(p):                                      # (2026-11-17 round 2: the subject's HEAD width on the page - a person's figure is
        return p[3] / 2.6 if tall else p[3]         #  2.6 head widths wide, subjtrack _person_of; a face / anything else: its width)
    fe = 120.0 if sz is None else min(120.0, max(16.0, sz * hw(pts[0]) / 4.0))   # the light's soft edge (px): half its radius

    def rad(p):                                     # (a person: the head and shoulders' light, never a disc the height of the body)
        if sz is not None:                          # 2026-11-17 round 2 (the audit: the light 4 heads wide, the reference's hugs the
            return max(sz * hw(p) / 2.0 - fe / 2.0, 12.0)   # head): size = the light (its clear disc + half its edge) in head widths
        return max(p[3] * 0.62 if tall else max(p[3], p[4]) * (0.85 if face else 0.62), 110.0)
    if tall and am == "body":                       # (the upper body - the light before 2026-11-17)
        pts = [(p[0], p[1], p[2] - p[4] * 0.18, p[3], p[4]) for p in pts]
    elif tall and am != "centre":                   # 2026-11-17 (kit bug 4: the light sat on the chest): on the HEAD - its centre
        hd = _num(tr.get("head"), 0.3) or 0.3       #  under the top of the person's box (subjtrack HEAD_AT, in box widths)
        pts = [(p[0], p[1], p[2] - p[4] / 2 + hd * p[3], p[3], p[4]) for p in pts]

    def boxf(p):
        r = rad(p) * 2
        return (p[1] - r / 2, p[2] - r / 2, r, r)
    p0 = pts[0]
    shade = _mix(lk["dark"], "#000000", 0.4)
    fl = _flag(flash)
    grey = str(outside or "dark").strip().lower() == "grey"
    on_ = _flag(lit, False) if isinstance(lit, bool) or str(lit or "").strip().lower() in ("", "0", "1", "true", "false", "yes", "no",
                                                                                          "on", "off", "none") else True
    lc = (light if isinstance(lit, bool) or str(lit).strip().lower() in ("1", "true", "yes", "on") else _col(lit, lk, light)) if on_ else None
    lside = _side(label_at, p0[1])
    if str(label or "").strip():                    # 2026-11-17 review: never off the frame
        lside = _in_frame(lside, [boxf(p) for p in pts], _pill_size(ctx, label, lk))
    # (2026-11-16 review: each entrance on an inner element - the dim layer .rk-dim (it reads the spot's --rkx / --rky / --rkr), the
    #  rim's .rk-in - and the loss fade on the spot / the rim themselves: a fade that ended first never lets the entrance bring it back)
    # 2026-11-17 review (finding 6): the dim layer's way out is on the dim layer ITSELF - outside="grey" is a backdrop grayscale on it,
    # and a parent under opacity 1 is the backdrop root of what it holds: fading #rks took the grey away in ONE frame while the frame
    # was still dimmed. Its entrance ends before that way out starts instead (never brought back up)
    # 2026-11-17: outside="grey" greys the frame out, lit puts a soft light IN the disc, rim and the opening flash on / off - the
    # channel's look as settings, never a CSS patch of these classes
    # 2026-11-17 round 2 (the audit of the re-reap, kit bug 4 left: colour 2 in the disc against 15.5 / 20.7 in the clip itself): the
    # grey was a backdrop grayscale over the WHOLE frame, the disc too - it is a layer of its own (.rk-dim .rk-grey, under the dim, its
    # way in and out the dim's) masked by the disc: grey (and dim) only OUTSIDE it, the clip's own colours in it
    cen = "circle at calc(var(--rkx) * 1px) calc(var(--rky) * 1px)"
    ring_, edge_ = "calc(var(--rkr) * 1px)", f"calc(var(--rkr) * 1px + {fe:g}px)"
    mask = f"radial-gradient({cen},transparent 0,transparent {ring_},#000 {edge_})"
    # 2026-11-17 round 2 (the audit: flash=true could not be seen - its burst sat INSIDE the mark's fade-in, at opacity 0 until 0.1 s in,
    # and faded from its start: +22 levels): the reference's flash (Glooby v2_w1, white at 4.6-4.7 s, closed by 5.3 s) - the WHOLE
    # frame white on its first frame, closing onto the subject in ~10 frames (its radius --rkf from the farthest corner to the disc's),
    # then fading to the settled look; on the spot itself, never in a fade-in
    R0 = max(math.hypot(p0[1] - x_, p0[2] - y_) for x_ in (0, W) for y_ in (0, H))
    dim = (f'<div id="{sp}" class="rk-spot" style="position:absolute;inset:0;--rkx:{p0[1]:.1f};--rky:{p0[2]:.1f};--rkr:{rad(p0):.1f}">'
           + (f'<i class="rk-dim rk-grey" style="position:absolute;inset:0;-webkit-backdrop-filter:grayscale(1);backdrop-filter:grayscale(1);'
              f'-webkit-mask-image:{mask};mask-image:{mask};opacity:0"></i>' if grey else "")
           + f'<i class="rk-dim" style="position:absolute;inset:0;background:radial-gradient({cen},rgba(0,0,0,0) 0,rgba(0,0,0,0) {ring_},'
           f'{_rgba(shade, .76)} {edge_});opacity:0"></i>'
           + (f'<i class="rk-burst" style="position:absolute;inset:0;--rkf:{R0:.1f};background:radial-gradient({cen},'
              f'{_rgba("#FFFFFF", .8)} 0,{_rgba("#FFFFFF", .75)} calc(var(--rkf) * 1px),{_rgba("#FFFFFF", 0)} calc(var(--rkf) * 1px + 140px));'
              f'opacity:0"></i>' if fl else "")
           + '</div>'
           f'<div id="{rim_id}" class="rk-rim" style="position:absolute;left:0;top:0;width:10px;height:10px">'
           f'<div class="rk-in" style="position:absolute;inset:0;opacity:0">'
           + (f'<i class="rk-light" style="position:absolute;inset:-12%;border-radius:50%;background:radial-gradient(circle,'
              f'{_rgba(lc, .5)} 0,{_rgba(lc, .22)} 45%,{_rgba(lc, 0)} 70%)"></i>' if lc else "")
           + (f'<i style="position:absolute;inset:0;border-radius:50%;border:2px solid {_rgba(acc, .75)};box-shadow:0 0 22px '
              f'{_rgba(acc, .45)}"></i>' if _flag(rim) else "")
           + _label_html(label, lk, lside, bg=_col(label_bg, lk, acc), ink=_ink_of(label_ink, lk, acc), lead=acc)
           + '</div></div>')
    ctx.clip(dim, t0, dur, 15)
    v = [(p[1], p[2], rad(p)) for p in pts]
    ctx.js.append(f'tl.set("#{sp}",{{"--rkx":{v[0][0]:.1f},"--rky":{v[0][1]:.1f},"--rkr":{v[0][2]:.1f}}},{pts[0][0]:.3f});')
    if moves:
        for (a, b), (p, q) in zip(zip(v, v[1:]), zip(pts, pts[1:])):
            ctx.js.append(f'tl.fromTo("#{sp}",{{"--rkx":{a[0]:.1f},"--rky":{a[1]:.1f},"--rkr":{a[2]:.1f}}},'
                          f'{{"--rkx":{b[0]:.1f},"--rky":{b[1]:.1f},"--rkr":{b[2]:.1f},duration:{q[0] - p[0]:.3f},ease:"none"}},{p[0]:.3f});')
    _keyframes(ctx, f"#{rim_id}", pts, boxf, moves)
    a = t0 + 0.05
    t_out = lost if lost is not None else t0 + dur - 0.35
    cut = _cut(t0, dur)
    c_ = round(min(0.33, max(0.05, t_out - t0)), 2)   # (round 2: the flash closes onto the subject in ~10 frames)
    a_in, d_in = (t0, c_) if fl else (a, 0.55)      # (round 2: with the flash the frame dims round the white as it closes)
    d_in = min(d_in, t_out - a_in)                  # (2026-11-17 review: the dim's entrance ends by its way out - on the same element)
    ctx.js.append((f'tl.fromTo("#{sp} .rk-dim",{{opacity:0}},{{opacity:1,duration:{d_in:.2f},ease:"power2.out"}},{a_in:.3f});'
                   if d_in >= 0.01 else "")
                  + f'tl.fromTo("#{rim_id} .rk-in",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.5,ease:"power3.out"}},{a + 0.1:.3f});')
    if fl:
        ctx.js.append(f'tl.fromTo("#{sp} .rk-burst",{{"--rkf":{R0:.1f},opacity:1}},{{"--rkf":{rad(p0):.1f},opacity:1,duration:{c_:.2f},'
                      f'ease:"power2.out"}},{t0:.3f});')
        _gone(ctx, [f"#{sp} .rk-burst"], t0 + c_, d=0.3, end=cut)
    if str(label or "").strip():
        ctx.js.append(f'tl.fromTo("#{rim_id} .rk-lab",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power2.out"}},{a + 0.4:.3f});')
    _gone(ctx, [f"#{sp} .rk-dim", f"#{rim_id}"], t_out, d=0.3, end=cut)   # (round 2: AT its cut)


# ================================================================================================ backdrop, exits, park
def _hold(hold, t0, dur):
    from studio import gtakit as GK
    return GK.hold(hold, t0, dur)


def _exit_mode(exit):
    """'fade' (default) | 'park' (top-left) | 'park:<tl|tr|bl|br>' -> (mode, corner)"""
    e = str(exit or "fade").strip().lower().replace("-", ":").replace(" ", ":")
    if e.startswith("park"):
        c = e.split(":", 1)[1] if ":" in e else "tl"
        c = {"topleft": "tl", "topright": "tr", "bottomleft": "bl", "bottomright": "br", "top:left": "tl", "top:right": "tr",
             "bottom:left": "bl", "bottom:right": "br"}.get(c, c)
        return "park", (c if c in CORNERS else "tl")
    return "fade", None


def _margin(m):
    """park's margin (2026-11-17, kit bug 10 - always 48 px: the Glooby re-reap parked flush on the bottom, 65 px too far left) -> (x,
    y): px from the corner's side edge and from its top / bottom edge, measured on the reference's parked card ([x, y], or one number
    for both); none = MARGIN both ways"""
    if isinstance(m, (list, tuple)) and len(m) >= 2 and _num(m[0]) is not None and _num(m[1]) is not None:
        return float(_num(m[0])), float(_num(m[1]))
    v = _num(m)
    return (float(v), float(v)) if v is not None else (float(MARGIN), float(MARGIN))


def park_js(ctx, sel, box, t_park, corner="tl", size=320, d=0.55, margin=None):
    """the park move of an element that fills the frame (transform-origin 0 0): its box [x, y, w, h] (px) shrinks into the corner
    and stays there - the `park` device's and every device's exit="park" (locked: ValueError, like every drawing entry - it asks
    for park). margin = [x, y] px from the corner's edges (_margin). -> (scale, x, y)"""
    _need_open("park_js", "park")
    bx, by, bw, bh = [float(v) for v in (list(box) + [0, 0, W, H])[:4]] if box else (0.0, 0.0, float(W), float(H))
    bw, bh = max(bw, 1.0), max(bh, 1.0)
    s = max(0.12, min(0.6, float(size or 320) / bw, 0.42 * H / bh))
    corner = corner if corner in CORNERS else "tl"
    mx, my = _margin(margin)
    tx = mx if corner in ("tl", "bl") else W - mx - s * bw
    ty = my if corner in ("tl", "tr") else H - my - s * bh
    x, y = tx - s * bx, ty - s * by
    ctx.js.append(f'tl.fromTo("{sel}",{{scale:1,x:0,y:0}},{{scale:{s:.4f},x:{x:.1f},y:{y:.1f},duration:{d:.3f},ease:"power3.inOut"}},'
                  f'{t_park:.3f});')
    return s, x, y


def _own_css(sid):
    """(2026-11-26, Fix 1) (the style's OWN CSS - its THEME's, never a borrowed sheet's -, its theme.py's text): what its stage RULE
    is read from (_rule_stage)"""
    mod = _module(sid) if sid else None
    th = getattr(mod, "THEME", None) if mod is not None else None
    own = (getattr(th, "_own", None) if hasattr(th, "_own") else th if isinstance(th, dict) else None) or {}
    try:
        from studio import user_styles as U
        src = open(U.path(sid, "theme.py"), encoding="utf-8", errors="replace").read()
    except OSError:
        src = ""
    return str(own.get("css") or ""), src


def _designer_stage(sid):
    """(2026-11-27, the kit's release - the stack audit: the kit and the Diagram Designer chose a style's own stage two ways, so a kit
    chart and a designed diagram of one video could stand on different stages) the style's OWN stage as studio/reapdesign.py names
    it for its designed devices - ONE choice for both (its own_stage's answer, read fresh: own_stage caches it by the files' times,
    and a borrow writes theme.py / devices.json right before the next draw): {"how": "helper" | "template", "name": <template>} (a
    template research/devices.json "helpers" names, else one of its TEMPLATES - a stage word as a whole word of its <what>
    (reapdesign._STAGE_WORD), drawn by (ctx, t0, dur) alone, never a kit / borrowed / designed wrapper), {"how": "rule", "name":
    <class>, "kids": [<class>, ...]} (its full-frame stage rule + the layers its CSS lays in it), or None. A stage TEMPLATE counts,
    as for the Designer: the stage a reap filed as a template of its own is the one the channel's graphics stand on"""
    mod = _module(sid) if sid else None
    if mod is None:
        return None
    try:
        from studio import reapdesign as RD
        return RD._find_stage(sid, mod)
    except Exception:                               # noqa: BLE001 - (a style the Designer cannot read: no stage of its own)
        return None


def _rule_stage(sid):
    """(2026-11-27) the style's own stage RULE as the Diagram Designer reads it (reapdesign.stage_rule + _stage_kids: the layers its
    CSS lays in it - its nebulae, its star dust) -> (its class, [its children's classes]); ('', []) when it has none - what a stage
    template that raises falls back to"""
    try:
        from studio import reapdesign as RD
        css, src = _own_css(sid)
        cls = RD.stage_rule({"css": css}, src)[0]
        return (cls, list(RD._stage_kids({"css": css}, cls))) if cls else ("", [])
    except Exception:                               # noqa: BLE001 - (a sheet it cannot read: no stage rule)
        return "", []


def _own_stage(ctx, t0, d_own, sid):
    """(2026-11-26, Fix 1; 2026-11-27, the kit's release: the Diagram Designer's choice) the style's OWN stage under a layout device,
    in the device's own shot (t0 .. t0 + d_own) -> its selectors, or None: the stage _designer_stage names - the one its designed
    diagrams and grid floors stand on. A stage template (its helper, else one of its TEMPLATES) is drawn as it is - '#<id>' of each
    element it added, held to that shot -; one that raises (or is gone from theme.py) is taken back whole, said in one line, and its
    stage rule comes next. Its stage rule: ONE full-frame clip of that class with an empty child per layer its CSS lays in it (its
    nebulae, its star dust) - as reapdesign.stage_under draws it. None while a stage is being drawn (ctx._rk_stage / stage_under's
    ctx._rd_stage: a stage template that draws a kit device never stands it on itself again)"""
    st = _designer_stage(sid)
    if not st or getattr(ctx, "_rk_stage", False) or getattr(ctx, "_rd_stage", False):
        return None
    if st.get("how") != "rule":
        n0, j0 = len(ctx.els), len(ctx.js)
        f = getattr(_module(sid), str(st.get("name") or ""), None)
        ctx._rk_stage = True
        try:
            if not callable(f):
                raise LookupError(f"theme.py has no {st.get('name')} now")
            f(ctx, t0, d_own)
        except Exception as e:                      # noqa: BLE001 - a broken stage never costs the device: its rule next
            del ctx.els[n0:]
            del ctx.js[j0:]
            _say(f"[reapkit] the style's stage {getattr(f, '__name__', None) or st.get('name')} did not draw ({type(e).__name__}: "
                 f"{str(e)[:120]}) - its stage rule, else the kit's own stage, instead")
        else:
            ctx.els[n0:] = [_until(e, t0 + d_own) for e in ctx.els[n0:]]   # (its own shot: never over the shots a Hold spans)
            kids = [e for e in ctx.els[n0:] if not e.lstrip().startswith("<audio")]
            sels = [f"#{i}" for i in (_attr(e[:e.find(">") + 1], "id") for e in kids) if i]
            if sels:
                return sels
        finally:
            ctx._rk_stage = False
    cls, layers = (str(st.get("name") or ""), list(st.get("kids") or [])) if st.get("how") == "rule" else _rule_stage(sid)
    if not cls:
        return None
    inner = "".join(f'<div class="{c}"></div>' for c in layers)
    eid = ctx.clip(f'<div class="{cls}" style="position:absolute;inset:0">{inner}</div>', t0, d_own, 10)
    return [f"#{eid}"]


def _backdrop(ctx, t0, d_own, bg, lk, how="auto", drew=None):
    """the device's backdrop for its OWN shot -> its selectors. how = its `backdrop` (2026-11-26, Fix 1 - a layout device stood
    on the shot's dimmed footage, never on the reaped style's own stage): "auto" = the style's OWN stage when the look is a
    reaped style's (lk["sid"]: the stage its designed diagrams stand on too - _own_stage), else the shot's footage dimmed + softened
    (bg), else the kit's dark stage in the style's colours; "stage" = the style's stage, else the kit's - never the footage;
    "footage" = the footage, else the kit's stage (as before 2026-11-26). drew (a list; 2026-11-26, the kit review's P3 nit) gets
    what it DREW - "stage" (the style's own), "footage" or "kit": a chart with no panel takes its ink from that (_stage_ink)"""
    acc, dark = lk["accent"], lk["dark"]
    how = str(how or "auto").strip().lower()
    drew = [] if drew is None else drew
    if how != "footage" and lk.get("sid"):          # (a reaped style's pick: its look carries its id)
        own = _own_stage(ctx, t0, d_own, lk["sid"])
        if own:
            drew.append("stage")
            return own
    if how != "stage" and bg and os.path.isfile(str(bg)):
        b = ctx.bg(bg, t0, d_own, move="none")
        ctx.js.append(f'tl.set("#{b}",{{filter:"brightness(.42) saturate(.85) blur(5px)",scale:1.06}},{t0:.3f});')
        sh = ctx.clip(f'<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,{_rgba(dark, .3)} 0,'
                      f'{_rgba(dark, .78)} 100%)"></div>', t0, d_own, 11)
        drew.append("footage")
        return [f"#{b}", f"#{sh}"]
    st = ctx.clip(f'<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 38%,{_mix(dark, acc, .16)} 0%,{dark} 70%)">'
                  f'</div>', t0, d_own, 10)
    drew.append("kit")
    return [f"#{st}"]


def _outro(ctx, t0, dur, hold, exit, sel, box, backdrop):
    """a kit device's way out: 'fade' - off at its end (never held big over the next shots); 'park[:corner]' - instead of leaving it
    shrinks into that corner and stays (held over the next plain shots: until the Hold's end), its backdrop leaving as it parks"""
    h = _hold(hold, t0, dur)
    mode, corner = _exit_mode(exit)
    if mode != "park":
        end = min(t0 + dur, h.cut + 0.05) if h else t0 + dur
        _gone(ctx, [sel] + list(backdrop), end - 0.32, d=0.3, end=h.cut if h else _cut(t0, dur))   # (2026-11-27: AT its
        #                                                     cut + a hard stop - the renderer's lint, as the followers)
        return
    t_park = (h.cut - 0.55) if h else t0 + max(1.0, min(dur - 1.0, 0.6 * dur))
    t_park = max(t_park, t0 + 0.6)
    for b in backdrop:
        ctx.js.append(f'tl.to("{b}",{{opacity:0,duration:0.45,ease:"power2.inOut"}},{t_park:.3f});')
    park_js(ctx, sel, box, t_park, corner)
    _gone(ctx, [sel], t0 + dur - 0.3, d=0.28, end=_cut(t0, dur))   # (2026-11-27: the parked card's last way out too)


def _own_dur(hold, t0, dur):
    """how long the device's OWN shot lasts under it (a Hold: to its cut - its backdrop never plays over the shots it spans)"""
    h = _hold(hold, t0, dur)
    return (h.cut - t0) if h else dur


def _card_frame(ctx):
    try:
        from studio import gtakit as GK
        GK.frame(ctx, "card")
    except Exception:                               # noqa: BLE001 - (the game tag layer only)
        pass


def _stage_ink(lk, drew=()):
    """(2026-11-26, fix 6 looks) the ink of a chart with no panel, what reads on what it stands on - what _backdrop DREW (drew:
    its list; the kit review's P3 nit - never what the style merely has: a stage helper that raises with no stage rule leaves
    the kit's dark stage or the footage): the style's OWN stage ("stage") is its theme's background - its dark ink on a paper
    style's light page, its light on a dark stage -; the shot's footage dimmed or the kit's dark stage: its light, as on the
    panel"""
    sid = lk.get("sid")
    if not sid or "stage" not in (drew or ()):
        return lk["light"]
    mod = _module(sid)
    th = getattr(mod, "THEME", None) if mod is not None else None
    own = (getattr(th, "_own", None) if hasattr(th, "_own") else th if isinstance(th, dict) else None) or {}
    page = _hexn(own.get("background"))
    return _on(page, lk) if page else lk["light"]


def _panel(lk, x, y, w, h, inner, bare=False):
    """a chart's panel (the line chart's, the Gantt's); bare (2026-11-26, fix 6 looks: a chart with no panel, on the style's own
    stage) = the same element - its classes rk-panel + rk-bare, its entrance - with no background, border or shadow"""
    if bare:
        return (f'<div class="rk-panel rk-bare" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
                f'{inner}</div>')
    dark, light, acc = lk["dark"], lk["light"], lk["accent"]
    return (f'<div class="rk-panel" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:26px;'
            f'background:linear-gradient(160deg,{_rgba(_mix(dark, acc, .1), .93)} 0%,{_rgba(dark, .95)} 100%);'
            f'border:2px solid {_rgba(light, .13)};box-shadow:0 30px 80px rgba(0,0,0,.5),0 0 0 1px {_rgba(acc, .12)}">{inner}</div>')


_KICK = 42                                          # (2026-11-26: a kicker's row over a chart's title - the title this much lower)


def _title_fit(lk, text, sub="", ctx=None, grad=False):
    """(size, rows) of a chart panel's title (_title) - None: no title (2026-11-26: the line chart keeps its counting pill under
    it); grad = a no-panel chart's bigger title (2026-11-26, fix 6 looks): 72 px over the frame's width in one row, else 2 rows"""
    if not str(text or "").strip() and not sub:
        return None
    (s1, lo1, s2, lo2), wd = ((72, 54, 62, 40), 1552) if grad else ((58, 42, 50, 32), 1232)
    size, rows = s1, 1
    if ctx is not None:
        full = f"{text}   {sub}" if sub else str(text)
        size, rows, fits = _fit(ctx, full, s1, wd, lk["display"], lk["dw"], rows=1, lo=lo1, ls=0.01)
        if not fits:
            size, rows, _f = _fit(ctx, full, s2, wd, lk["display"], lk["dw"], rows=2, lo=lo2, ls=0.01)
    return size, rows


def _title_bottom(lk, text, sub="", ctx=None, grad=False, kicker=""):
    """(2026-11-26, fix 6 looks) the foot (px from its panel's top) of a chart's title block as _title draws it - its kicker's row,
    its title's rows; 0: neither (the plot and the counting pill go under it)"""
    fit = _title_fit(lk, text, sub, ctx, grad)
    top = 44 + (_KICK if str(kicker or "").strip() else 0)
    return top + fit[1] * fit[0] * 1.05 if fit else (top - 12.0 if top > 44 else 0.0)


def _title(lk, text, sub="", ctx=None, grad=False, kicker=""):
    """a chart panel's title: one row at 58 px, smaller when long, 2 rows at most (2026-11-16 review, group 2) - over its chart.
    2026-11-26 (fix 6 looks): grad = a no-panel chart's title - bigger (_title_fit), its letters in the style's accent gradient
    (accent -> accent2); kicker = a line of spaced capitals over it (its text font, accent2), drawn whenever it is given. Neither:
    exactly as before"""
    fit = _title_fit(lk, text, sub, ctx, grad)
    kick = str(kicker or "").strip()
    if fit is None and not kick:
        return ""
    head, top = "", 44
    if kick:                                        # (the kicker's row; the title under it)
        wd = 1552 if grad else 1232
        ks = _fit(ctx, kick.upper(), 26, wd, lk["text"], 700, rows=1, lo=18, ls=0.24)[0] if ctx is not None else 26
        head = (f'<div class="rk-kicker"{_dir(kick)} style="position:absolute;left:64px;top:44px;right:64px;'
                f'font-family:{_ff(lk, "text")};font-weight:700;font-size:{ks}px;line-height:1.1;letter-spacing:.24em;'
                f'text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:{lk["accent2"]}">'
                f'{_esc(kick)}</div>')
        top += _KICK
    if fit is None:
        return head
    size, rows = fit
    txt = _esc(text)
    if grad:                                        # (its letters clip the gradient: it runs across the words themselves)
        txt = (f'<span style="background:linear-gradient(90deg,{lk["accent"]},{lk["accent2"]});-webkit-background-clip:text;'
               f'background-clip:text;color:transparent;-webkit-text-fill-color:transparent">{txt}</span>')
    return head + (f'<div class="rk-title"{_dir(text)} style="position:absolute;left:64px;top:{top}px;right:64px;'
                   f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{size}px;line-height:1.05;'
                   f'color:{lk["accent"] if grad else lk["light"]};letter-spacing:.01em'
                   f'{";" + _clamp(2) if rows > 1 else ""}">{txt}'
                   + (f'<span style="font-family:{_ff(lk, "text")};font-weight:700;font-size:28px;color:{lk["accent"]};'
                      f'margin-left:18px;letter-spacing:.06em">{_esc(sub)}</span>' if sub else "") + '</div>')


# ================================================================================================ charts
# 2026-11-26 (Video Reaper phase 2, fix 6 - a re-reap's line chart): its points stand where their values are when its labels are
# numbers or times (0 / 10S / 30S / 40S stood evenly - the 10 s steps as wide as the 20 s one), a word unit gets its space
# ('3 SQ MI', never '3SQ MI'), the counting pill stays inside its panel and no value sits on its own line
_TUNIT = {"s": 1.0, "sec": 1.0, "secs": 1.0, "second": 1.0, "seconds": 1.0, "min": 60.0, "mins": 60.0, "minute": 60.0,
          "minutes": 60.0, "h": 3600.0, "hr": 3600.0, "hrs": 3600.0, "hour": 3600.0, "hours": 3600.0, "d": 86400.0, "day": 86400.0,
          "days": 86400.0, "y": 31557600.0, "yr": 31557600.0, "yrs": 31557600.0, "year": 31557600.0, "years": 31557600.0}
#   (an axis label's time units, in seconds - never a bare "m": metres as likely as minutes)
_ANUM = r"[-+]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?"    # a number as a label writes it: 2019, 1,500, -3, 2.5


def _axis_val(s):
    """one axis label -> (its number, None) for a number ("2019", "1,500", "-3", "2.5"), (its number, its unit in seconds) for a time
    ("10S", "10 s", "30 sec", "2 MIN", "1H"; a clock in seconds: "1:30" = m:ss, "1:02:03" = h:mm:ss), else None (a word, an empty
    label, "10M")"""
    t = str(s if s is not None else "").strip().replace(chr(0x2212), "-").lower()
    c = re.fullmatch(r"([0-9]+):([0-5][0-9])(?::([0-5][0-9]))?", t)
    if c:
        a, b, z = int(c.group(1)), int(c.group(2)), c.group(3)
        return (a * 60.0 + b if z is None else a * 3600.0 + b * 60.0 + int(z)), 1.0
    if re.fullmatch(_ANUM, t):
        return float(t.replace(",", "")), None
    m = re.fullmatch("(" + _ANUM + ") *([a-z]+)", t)
    return (float(m.group(1).replace(",", "")), _TUNIT[m.group(2)]) if m and m.group(2) in _TUNIT else None


def _axis_vals(labels):
    """a line chart's x values when every label is a number or a time -> [float] (times in seconds: "0" / "10S" / "1 MIN" -> [0, 10,
    60]), else None - the points evenly spaced, as before: a word or an empty label, values not strictly increasing, fewer than 2. A
    bare number among labels of ONE time unit takes it ("0" with "10S"); among mixed units only a bare 0 reads"""
    got = [_axis_val(s) for s in labels]
    if len(got) < 2 or None in got:
        return None
    units = {u for _v, u in got if u is not None}
    if len(units) > 1 and any(u is None and v != 0 for v, u in got):
        return None
    one = next(iter(units)) if len(units) == 1 else 1.0
    xs = [v * (u or one) for v, u in got]
    return xs if all(b > a for a, b in zip(xs, xs[1:])) else None


def _unit(u):
    """a unit as it follows a number: a word unit after ONE space - several words ("SQ MI" -> " SQ MI"; "K TONS" stays on the number:
    its first word is one letter) or one word of 3+ letters ("MPH", "years", "players"); a symbol or 1-2 letters stay on the number
    ("M", "K", "%", "km", "bn", "x", "C"); one given with a leading space is kept as it is (" M")"""
    s = str(u if u is not None else "")
    w = s.split()
    if not w or s[0].isspace():
        return s
    if len(w) > 1:
        return s if len(w[0]) == 1 and w[0].isalpha() else " " + s
    return " " + s if len(w[0]) >= 3 and w[0].isalpha() else s


def _line_samples(xy, step=1.0):
    """(x, y) points every ~step px along the polyline through xy: the drawn line a value's box is tested against (_crossing) - a
    curve hands its own samples instead"""
    out = [tuple(xy[0])] if xy else []
    for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
        n = max(1, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step)))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
    return out


def _bar_samples(rects, step=2.0):
    """(2026-11-26, fix 6 looks) (x, y) points every ~step px round each column [left, top, width, height] of a line chart in bars
    mode - its outline: what a value's box is tested against there (_crossing), in place of a drawn line"""
    out = []
    for l_, t_, w_, h_ in rects:
        out += _line_samples([(l_, t_ + h_), (l_, t_), (l_ + w_, t_), (l_ + w_, t_ + h_), (l_, t_ + h_)], step)
    return out


def _crossing(box, samp, pad=4.0):
    """how many of a drawn line's samples fall in box [left, top, width, height] grown by pad px (the stroke's half width): 0 = the
    line never crosses it"""
    bx, by, bw, bh = box
    return sum(1 for x, y in samp if bx - pad <= x <= bx + bw + pad and by - pad <= y <= by + bh + pad)


def _boxes_over(a, b):
    """two boxes [left, top, width, height] overlap"""
    return min(a[0] + a[2], b[0] + b[2]) > max(a[0], b[0]) and min(a[1] + a[3], b[1] + b[3]) > max(a[1], b[1])


def _axis_labels(ctx, labs, xpos, lk):
    """a value axis' labels -> (the shown ones, each one's box width, their one size): each label's room up to its own neighbours'
    (min(220, gap - 12)), one size for all from 28 down to 18 px, 2 rows at most; when they cannot all fit, thinned from the last
    point backwards - the last always shown, the first kept when it fits, each shown one's room up to its nearest SHOWN neighbours'"""
    def rooms(shown):
        s, out = sorted(shown), {}
        for j, i in enumerate(s):
            near = ([xpos[i] - xpos[s[j - 1]]] if j else []) + ([xpos[s[j + 1]] - xpos[i]] if j + 1 < len(s) else [])
            out[i] = min([220.0] + [g - 12 for g in near])
        return out

    def fits(shown, size):
        r = rooms(shown)
        return all(_fit(ctx, labs[i], size, r[i], lk["text"], 600, rows=2, lo=size)[2] for i in shown)

    last = len(labs) - 1
    shown = set(range(last + 1))
    if not fits(shown, 18):
        shown = {0, last} if fits({0, last}, 18) else {last}
        for k in range(last - 1, 0, -1):
            if fits(shown | {k}, 18):
                shown.add(k)
    r = rooms(shown)
    return shown, [r.get(i, 0.0) for i in range(last + 1)], next((sz for sz in range(28, 18, -2) if fits(shown, sz)), 18)


# 2026-11-26 (Video Reaper phase 2, fix 6 extras - a re-reap's line chart): the reference drew its trend as a SMOOTH curve and
# marked the moment its narrator names on it - a dashed line + its label ("STARS LOST"); the kit: straight segments, no marker
def _smooth(xy, n=32):
    """a MONOTONE cubic through the points xy (x strictly growing) - Fritsch-Carlson tangents on x: flat at a peak, a dip and a
    flat run, the rest kept inside the circle of radius 3 - so each segment stays between its own two points (never under the
    baseline, never into the title) -> (its path d "M x0 y0 C ...", every point a segment's end; each segment's n + 1 samples
    (x, y): its length - the line's dash schedule - and what the values' crossing test reads)"""
    m = len(xy)
    h = [xy[k + 1][0] - xy[k][0] for k in range(m - 1)]
    dl = [(xy[k + 1][1] - xy[k][1]) / h[k] for k in range(m - 1)]
    tg = [dl[0]] + [(dl[k - 1] + dl[k]) / 2.0 if dl[k - 1] * dl[k] > 0 else 0.0 for k in range(1, m - 1)] + [dl[-1]]
    for k in range(m - 1):
        if dl[k] == 0:
            tg[k] = tg[k + 1] = 0.0
    for k in range(m - 1):
        r = (tg[k] / dl[k]) ** 2 + (tg[k + 1] / dl[k]) ** 2 if dl[k] else 0.0
        if r > 9.0:                                 # (outside the circle of radius 3: both shortened onto it - still monotone)
            tg[k], tg[k + 1] = tg[k] * 3.0 / math.sqrt(r), tg[k + 1] * 3.0 / math.sqrt(r)
    d, segs = f"M{xy[0][0]:.1f} {xy[0][1]:.1f}", []
    for k in range(m - 1):
        (x0, y0), (x3, y3) = xy[k], xy[k + 1]
        x1, y1, x2, y2 = x0 + h[k] / 3.0, y0 + tg[k] * h[k] / 3.0, x3 - h[k] / 3.0, y3 - tg[k + 1] * h[k] / 3.0
        d += f" C{x1:.1f} {y1:.1f} {x2:.1f} {y2:.1f} {x3:.1f} {y3:.1f}"
        segs.append([((1 - u) ** 3 * x0 + 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3 * x3,
                      (1 - u) ** 3 * y0 + 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3 * y3)
                     for u in (i / float(n) for i in range(n + 1))])
    return d, segs


def _len_to(poly, x):
    """the length along a polyline whose x only grows (a segment's two corners, or its curve's samples) from its start to x"""
    out = 0.0
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
        step = math.hypot(x1 - x0, y1 - y0)
        if x1 >= x:
            return out + (step * max(0.0, x - x0) / (x1 - x0) if x1 > x0 else 0.0)
        out += step
    return out


def _marker_of(m):
    """a line chart's marker ([at, "label"], {"at": ..., "label": ...} or a bare at) -> (at, its label), or None"""
    if isinstance(m, dict):
        at, lab = m.get("at"), m.get("label")
    elif isinstance(m, (list, tuple)):
        at, lab = (list(m) + [None, None])[:2]
    else:
        at, lab = m, None
    if at is None or isinstance(at, (bool, dict, list, tuple)) or not str(at).strip():
        return None
    return at, str(lab if lab is not None else "").strip()


def _marker_at(labs, xs, at):
    """where a line chart's marker stands -> (k, None): the point whose label it is (any case); (None, f): on a value axis
    (xs), f of the way from its first point to its last - a value read by _axis_vals' rules ("20S", 2015, "1:30", a bare number
    in the axis' own unit); (None, None): no place - a word that is no label, a value on an axis of words, one off it"""
    s = str(at).strip()
    k = next((i for i, lab in enumerate(labs) if lab.strip().lower() == s.lower()), None)
    if k is not None or not xs:
        return k, None
    got, ga = [_axis_val(lab) for lab in labs], _axis_val(s)
    if ga is None or None in got:
        return None, None
    units = {u for _v, u in got + [ga] if u is not None}
    if len(units) > 1 and any(u is None and v != 0 for v, u in got + [ga]):
        return None, None                           # (a bare number among mixed units has no unit of its own - as _axis_vals)
    one = next(iter(units)) if len(units) == 1 else 1.0
    ax, v = [a * (u or one) for a, u in got], ga[0] * (ga[1] or one)
    if not ax[0] - 1e-9 <= v <= ax[-1] + 1e-9 or ax[-1] <= ax[0]:
        return None, None
    return None, min(1.0, max(0.0, (v - ax[0]) / (ax[-1] - ax[0])))


def line_chart(ctx, t0, dur, points, title="", unit="", highlight=None, bg=None, times=None, exit="fade", hold=0, look=None,
               backdrop="auto", mode="line", panel=True, kicker="", curve="straight", marker=None):
    """A LINE CHART THAT DRAWS ITSELF: points = [["<label>", <number>], ...] (2-8, ONLY numbers the narrator says) - the line draws
    point by point (each point on its word in a video), a dot + its value pops on each, the area under it fills, the highlighted point
    (highlight = its index, default the last) counts up in a pill inside its panel. title = what it measures, unit = after the
    numbers ("M", "%"; a word unit after one space: "3 SQ MI", "140 MPH"). The points stand where their values are when the labels
    are numbers or times (2010 / 2020 / 2022; 0 / 10S / 30S / 40S, in seconds), else evenly; no value sits on the line.
    2026-11-26 (fix 6 looks): mode="bars" = a column per point instead (no line, no dots), each growing from the baseline on its
    word (a negative one down from it), its value above it, the highlighted one in accent2; panel=False = no panel: the chart over
    the whole frame on the style's own stage (backdrop), its title bigger in the style's accent gradient; kicker = 1-3 words over
    the title (drawn on a panel too).
    2026-11-26 (fix 6 extras): curve="smooth" = a monotone curve through the points (each segment between its own two points:
    never under the baseline, never into the title), drawing itself to each dot on its word as the straight line does; marker =
    [at, "label"] (or {"at", "label"}) = a dashed line + its label where the line names a moment - at = a point's label (any
    case), or on a value axis a value on it ("20S", 2015) -, rising as the line reaches it; one with no place there is left out,
    said in one line."""
    _need_open("line_chart")
    lk = look or DEFAULT_LOOK
    pts = []
    for it in _list(points):
        if isinstance(it, (list, tuple)) and len(it) >= 2 and _num(it[1]) is not None:
            pts.append((str(it[0]), _num(it[1])))
        elif isinstance(it, dict) and _num(it.get("value")) is not None:
            pts.append((str(it.get("label") or ""), _num(it.get("value"))))
        elif _num(it) is not None:
            pts.append(("", _num(it)))
    if len(pts) < 2:
        raise ValueError("line_chart needs 2 points or more ([label, number]) - the shot keeps its footage")
    pts = pts[:10]
    acc = lk["accent"]
    # 2026-11-26 (fix 6 looks): mode "bars" = a column per point in place of the line and its dots; panel false = no panel: the
    # chart over the frame on the style's own stage (_backdrop), its title bigger in the accent gradient under its kicker, in the
    # ink that reads on that stage (_stage_ink); the plot starts under its title block (an old title's foot: 149 px at most - 200)
    bars, bare = str(mode or "line").strip().lower() == "bars", not _flag(panel, True)
    # 2026-11-26 (the kit review's P3 nit): no panel = its backdrop drawn FIRST, its ink read off what was drawn (a stage
    # helper that raised, no stage rule: the kit's dark stage or the footage); a panel: its backdrop below, as before
    d_own, drew = _own_dur(hold, t0, dur), []
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop, drew=drew) if bare else None
    light = _stage_ink(lk, drew) if bare else lk["light"]
    PX, PY, PW, PH = (120, 60, 1680, 960) if bare else (280, 150, 1360, 760)
    tb = _title_bottom(lk, title, ctx=ctx, grad=bare, kicker=kicker)
    ax0, ax1, ay0, ay1 = 120, PW - 90, max(200, int(round(tb + 40))), PH - 130
    vals = [v for _, v in pts]
    lo, hi = min(0.0, min(vals)), max(vals)
    hi = hi + (hi - lo) * 0.15 if hi > lo else lo + 1.0
    xs = _axis_vals([lab for lab, _ in pts])        # (2026-11-26: numbers / times - each point where its value is on the axis)
    if xs:
        X = lambda k: ax0 + (ax1 - ax0) * ((xs[k] - xs[0]) / (xs[-1] - xs[0]))
    else:
        X = lambda k: ax0 + (ax1 - ax0) * (k / (len(pts) - 1))
    Y = lambda v: ay1 - (ay1 - ay0) * ((v - lo) / (hi - lo))
    xy = [(X(k), Y(v)) for k, (_, v) in enumerate(pts)]
    # 2026-11-26 (fix 6 extras): curve "smooth" = a MONOTONE cubic through the points (_smooth: each segment between its own two
    # points - never under the baseline, never into the title); each segment's length its cubic's (32 steps): the dash schedule
    # still brings the tip to each dot on its word, the values' crossing test reads the curve (bars: no line, no curve)
    smooth = str(curve or "straight").strip().lower() == "smooth" and not bars
    d_cur, cpts = _smooth(xy) if smooth else ("", [[p, q] for p, q in zip(xy, xy[1:])])
    seg = [sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(c_, c_[1:])) for c_ in cpts]
    L = sum(seg)
    lpts = xy[:1] + [p for c_ in cpts for p in c_[1:]]  # (the drawn line's points: its corners, or its curve's samples)
    hl = int(highlight) if isinstance(highlight, (int, float)) and not isinstance(highlight, bool) and 0 <= int(highlight) < len(pts) \
        else len(pts) - 1
    d_line = d_cur or ("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in xy))
    d_area = d_line + f" L{xy[-1][0]:.1f} {ay1} L{xy[0][0]:.1f} {ay1} Z"
    dgap = f" {L + 24:.1f}" if smooth else ""       # (a curve's gap past its whole length: nothing shows before it draws)
    gid = ctx.uid("rkg")
    grid = "".join(f'<line x1="{ax0}" x2="{ax1}" y1="{ay0 + (ay1 - ay0) * k / 4:.1f}" y2="{ay0 + (ay1 - ay0) * k / 4:.1f}" '
                   f'style="stroke:{_rgba(light, .1 if k < 4 else .28)};stroke-width:2"/>' for k in range(5))
    svg = (f'<svg width="{PW}" height="{PH}" viewBox="0 0 {PW} {PH}" style="position:absolute;left:0;top:0;overflow:visible">'
           f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{acc}" stop-opacity=".38"/>'
           f'<stop offset="1" stop-color="{acc}" stop-opacity="0"/></linearGradient></defs>{grid}'
           + ((f'<line class="rk-zero" x1="{ax0}" x2="{ax1}" y1="{Y(0.0):.1f}" y2="{Y(0.0):.1f}" '
               f'style="stroke:{_rgba(light, .5)};stroke-width:3"/>' if lo < 0 else "") if bars else
              f'<path class="rk-area" d="{d_area}" style="fill:url(#{gid});opacity:0"/>'
              f'<path class="rk-line" d="{d_line}" style="fill:none;stroke:{acc};stroke-width:7;stroke-linecap:round;'
              f'stroke-linejoin:round;stroke-dasharray:{L:.1f}{dgap};stroke-dashoffset:{L:.1f};'
              f'filter:drop-shadow(0 0 10px {_rgba(acc, .8)})"/>') + '</svg>')
    dots = "".join(f'<div class="rk-dot" style="position:absolute;left:{x - 13:.1f}px;top:{y - 13:.1f}px;width:26px;height:26px;'
                   f'border-radius:50%;background:{light};border:5px solid {acc};box-shadow:0 0 16px {_rgba(acc, .9)};opacity:0"></div>'
                   for x, y in xy)
    # 2026-11-16 review (group 2): 8 month labels 164 px apart in 220 px boxes ran into each other - each label / value gets the room
    # up to its neighbours', one size for all of them (a label 2 rows at most); still too long: every k-th label, the last one always
    n_, labs = len(pts), [str(lab) for lab, _ in pts]
    sp = (ax1 - ax0) / (n_ - 1)
    for k_ in range(1, n_ + 1):
        xbw = min(220.0, k_ * sp - 12)
        shown = {i for i in range(n_) if (n_ - 1 - i) % k_ == 0}
        got = [_fit(ctx, labs[i], 28, xbw, lk["text"], 600, rows=2, lo=18) for i in sorted(shown) if labs[i].strip()]
        if all(f for _s, _r, f in got):
            break
    xsz = min([s for s, _r, _f in got] or [28])
    xw = [xbw] * n_
    if xs:                                          # (2026-11-26: a value axis - each label's room up to its own neighbours')
        shown, xw, xsz = _axis_labels(ctx, labs, [x for x, _y in xy], lk)
    # 2026-11-26 (fix 6): a word unit after ONE space (_unit); each value's room up to its neighbours', one size for all; above its
    # point unless the drawn line crosses that box, then below it (both crossed: the side it crosses less - never down on the axis
    # labels); a box still over one placed before it takes its other side, else it stays EMPTY - its element always there, so each
    # tween's :nth-of-type(k) keeps its point. The counting pill goes first (never left out): as wide as its final value (the
    # count-up never grows it), inside its panel, under its title
    u = _unit(unit)
    vtxt = [f"{_fmt(v)}{u}" for _l, v in pts]
    gap = [min(abs(xy[k][0] - xy[j][0]) for j in (k - 1, k + 1) if 0 <= j < n_) for k in range(n_)]
    vsz = min([_fit(ctx, vtxt[k], 32, min(220.0, gap[k] - 8), lk["text"], 700, rows=1, lo=18)[0] for k in range(n_) if k != hl]
              or [32])
    vw = [float(math.ceil(_tw(ctx, s, vsz, lk["text"], 700) + 16)) for s in vtxt]
    v_hl = pts[hl][1]
    dec = 0 if abs(v_hl - round(v_hl)) < 1e-9 else min(2, len(f"{v_hl}".split(".")[1]))
    bw = float(math.ceil(max(_tw(ctx, s + u, 48, lk["display"], lk["dw"]) for s in (f"{v_hl:,.{dec}f}", _fmt(v_hl))) + 40))
    top0 = tb + 8 if tb else 24.0                   # (under its title block - a kicker's row too: _title_bottom)
    # 2026-11-26 (fix 6 looks): bars = a column per point [left, top, width, height] from the baseline Y(0) (the plot's foot when
    # no value is negative) to its value, 0.62 of its nearest neighbour's gap wide (18-120 px), 4 px high at least (a 0: a stub);
    # its value stands on its top (a negative one's on the baseline), tested against the columns' outlines in place of a line
    y0 = Y(0.0)
    rects = []
    for k in range(n_ if bars else 0):
        cw, ch = max(18.0, min(120.0, 0.62 * gap[k])), max(4.0, abs(xy[k][1] - y0))
        rects.append([xy[k][0] - cw / 2, y0 - ch if pts[k][1] >= 0 else y0, cw, ch])
    anc = [(r_[0] + r_[2] / 2, r_[1]) for r_ in rects] or xy
    samp = _bar_samples(rects) if bars else _line_samples(lpts)
    cols_html = ""
    for k, (l_, t_, cw, ch) in enumerate(rects):
        col, neg, rr = (lk["accent2"] if k == hl else acc), pts[k][1] < 0, f"{min(14.0, cw / 2):.0f}px"
        rad = f"0 0 {rr} {rr}" if neg else f"{rr} {rr} 0 0"
        cols_html += (f'<div class="rk-col" style="position:absolute;left:{l_:.1f}px;top:{t_:.1f}px;width:{cw:.1f}px;'
                      f'height:{ch:.1f}px;border-radius:{rad};'
                      f'background:linear-gradient({"0deg" if neg else "180deg"},{_mix(col, lk["light"], .25)},{col});'
                      f'box-shadow:0 0 {30 if k == hl else 16}px {_rgba(col, .6 if k == hl else .3)};'
                      f'transform-origin:50% {"0%" if neg else "100%"};transform:scaleY(0)"></div>')

    def vbox(k, below):
        x, y = anc[k]
        if k == hl:
            return [min(max(x - bw / 2, 24.0), PW - 24.0 - bw), min(max(y + 28 if below else y - 104, top0), PH - 92.0), bw, 68.0]
        return [x - vw[k] / 2, y + 28 if below else y - 62, vw[k], vsz * 1.25]

    def cost(b):                                    # (the line through it; a box down past the baseline: on the axis labels)
        return _crossing(b, samp) + (10 ** 6 if b[1] + b[3] > ay1 - 4 else 0)

    placed, vb = [], {}
    for k in [hl] + [i for i in range(n_) if i != hl]:
        below = cost(vbox(k, False)) > cost(vbox(k, True))
        b = vbox(k, below)
        if k != hl and any(_boxes_over(b, p) for p in placed):
            b = vbox(k, not below)
            if cost(b) or any(_boxes_over(b, p) for p in placed):
                b = None
        if b:
            placed.append(b)
        vb[k] = b
    vals_html = ""
    for k, (x, y) in enumerate(xy):
        b = vb[k]
        if k == hl:
            vals_html += (f'<div class="rk-val" style="position:absolute;left:{b[0]:.1f}px;width:{bw:.0f}px;top:{b[1]:.1f}px;'
                          f'text-align:center;opacity:0"><span style="display:block;font-family:{_ff(lk)};font-weight:{lk["dw"]};'
                          f'font-size:48px;line-height:1;white-space:nowrap;color:{_on(acc, lk)};background:{acc};padding:10px 20px;'
                          f'border-radius:12px;box-shadow:0 0 30px {_rgba(acc, .55)}">'
                          f'<b class="rk-cnt" style="font-weight:inherit">0</b>{_esc(u)}</span></div>')
        else:
            vals_html += (f'<div class="rk-val" style="position:absolute;left:{(b[0] if b else x):.1f}px;'
                          f'width:{(vw[k] if b else 0):.0f}px;top:{(b[1] if b else y - 62):.1f}px;text-align:center;'
                          f'font-family:{_ff(lk, "text")};font-weight:700;font-size:{vsz}px;line-height:1.25;white-space:nowrap;'
                          f'color:{light};opacity:0">{_esc(vtxt[k]) if b else ""}</div>')
    # 2026-11-26 (fix 6 extras): its MARKER - a dashed line where the line names a moment (_marker_at: a point's label, or a
    # value on its value axis), down to its baseline, its label in a pill on its top (one row, inside the panel, under the title
    # - at the line's foot when a value sits up there); one with no place on the axis is left out, said in one line
    mk_html, mk_at, m_ = "", None, _marker_of(marker)
    mk, mf = _marker_at(labs, xs, m_[0]) if m_ else (None, None)
    if m_ and mk is None and mf is None:
        _say(f"[reapkit] line_chart: its marker {str(m_[0])!r} is no point's label "
             + (f"nor a value on its axis ({labs[0]} .. {labs[-1]})" if xs else
                "(its points stand evenly: a value has no place between them)") + " - left out")
    elif m_:
        mx = xy[mk][0] if mk is not None else ax0 + (ax1 - ax0) * mf
        mk_k = min(range(n_), key=lambda i: abs(xy[i][0] - mx))
        if abs(xy[mk_k][0] - mx) < 0.5:             # (on a point: its dot's time)
            mk_at = (mk_k, None, None)
        else:                                       # (between two: where the drawn line - its corners or its curve - reaches it)
            mk_k = next(i for i in range(1, n_) if xy[i][0] > mx)
            mk_at = (mk_k, _len_to(cpts[mk_k - 1], mx) / max(seg[mk_k - 1], 1e-9),
                     (mx - xy[mk_k - 1][0]) / (xy[mk_k][0] - xy[mk_k - 1][0]))
        pill = ""
        if m_[1]:
            ms = _fit(ctx, m_[1], 26, 480, lk["text"], 700, rows=1, lo=16, ls=0.04)[0]
            pw = float(math.ceil(min(480.0, _tw(ctx, m_[1], ms, lk["text"], 700, 0.04)) + 36))
            ph = float(round(ms * 1.2 + 16))
            pl = min(max(mx - pw / 2, 24.0), PW - 24.0 - pw)
            cand = [[pl, max(ay0 - 16 - ph, top0), pw, ph], [pl, ay1 - 10 - ph, pw, ph]]
            pt = min(cand, key=lambda b: (2 * any(q and _boxes_over(b, q) for q in vb.values()) + (_crossing(b, samp) > 0),
                                          b is cand[1]))[1]
            pill = (f'<b class="rk-mlab"{_dir(m_[1])} style="position:absolute;left:{pl - mx:.1f}px;top:{pt:.1f}px;'
                    f'width:{pw:.0f}px;height:{ph:.0f}px;box-sizing:border-box;padding:0 16px;border-radius:{ph / 2:.0f}px;'
                    f'background:{light};color:{_on(light, lk)};font-family:{_ff(lk, "text")};font-weight:700;font-size:{ms}px;'
                    f'line-height:{ph:.0f}px;letter-spacing:.04em;text-align:center;white-space:nowrap;overflow:hidden;'
                    f'text-overflow:ellipsis;box-shadow:0 6px 18px rgba(0,0,0,.35)">{_esc(m_[1])}</b>')
        mk_html = (f'<div class="rk-marker" style="position:absolute;left:{mx:.1f}px;top:0;width:0;height:{ay1}px;'
                   f'transform-origin:0 100%;opacity:0"><i style="position:absolute;left:-1.5px;top:{ay0 - 10}px;width:0;'
                   f'height:{ay1 - ay0 + 10}px;border-left:3px dashed {_rgba(light, .7)}"></i>{pill}</div>')
    xl = "".join(f'<div class="rk-xl"{_dir(lab)} style="position:absolute;left:{x - xw[k] / 2:.1f}px;width:{xw[k]:.0f}px;top:{ay1 + 26}px;'
                 f'text-align:center;font-family:{_ff(lk, "text")};font-weight:600;font-size:{xsz}px;line-height:1.1;'
                 f'color:{_rgba(light, .72)};{_clamp(2)}">{_esc(lab)}</div>'
                 for k, ((lab, _), (x, _)) in enumerate(zip(pts, xy)) if k in shown)
    body = (_title(lk, title, ctx=ctx, grad=bare, kicker=kicker) + svg + mk_html
            + (f'<div class="rk-cols" style="position:absolute;inset:0">{cols_html}</div>' if bars else
               f'<div class="rk-dots" style="position:absolute;inset:0">{dots}</div>')
            + f'<div class="rk-vals" style="position:absolute;inset:0">{vals_html}</div>{xl}')
    if back is None:                                # (a panel: its backdrop here, as before - no panel: drawn first, above)
        back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(_panel(lk, PX, PY, PW, PH, body, bare=bare), t0, dur, 13, cls="rk-park", style="transform-origin:0 0")
    _card_frame(ctx)
    a = t0 + 0.12
    ctx.js.append(f'tl.fromTo("#{pid} .rk-panel",{{opacity:0,y:40,scale:0.96}},{{opacity:1,y:0,scale:1,duration:0.5,ease:"power3.out"}},{a:.3f});')
    first = a + 0.45
    starts = [max(first, _times(times, k, first + 0.32 * k)) for k in range(len(pts))]
    for k in range(1, len(starts)):
        starts[k] = max(starts[k], starts[k - 1] + 0.18)
    cum = 0.0
    for k in range(len(pts)):
        if k and not bars:                          # (bars: no line to draw)
            d = max(0.18, min(0.7, starts[k] - starts[k - 1]))
            frm, cum = L - cum, cum + seg[k - 1]
            to = L - cum
            # (2026-11-16 review: every segment after the first with immediateRender:false - GSAP writes a fromTo's start the moment
            #  it is made, so the LAST segment's start sat on the line until the first one began: drawn to its last point, then a snap)
            ctx.js.append(f'tl.fromTo("#{pid} .rk-line",{{strokeDashoffset:{frm:.1f}}},{{strokeDashoffset:{("0" if k == len(pts) - 1 else f"{to:.1f}")},'
                          f'duration:{d:.3f},ease:"none"{"" if k == 1 else ",immediateRender:false"}}},{starts[k] - d:.3f});')
        if bars:                                    # (its column grows from its foot on its word - no dot)
            ctx.js.append(f'tl.fromTo("#{pid} .rk-col:nth-of-type({k + 1})",{{scaleY:0}},{{scaleY:1,duration:0.5,ease:"power3.out"}},'
                          f'{starts[k]:.3f});')
        else:
            ctx.js.append(f'tl.fromTo("#{pid} .rk-dot:nth-of-type({k + 1})",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.3,'
                          f'ease:"back.out(2.4)"}},{starts[k]:.3f});')
        ctx.js.append(f'tl.fromTo("#{pid} .rk-val:nth-of-type({k + 1})",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.3,ease:"power3.out"}},'
                      f'{starts[k] + 0.05:.3f});')
    ctx.js.append(f'(function(){{const o={{v:0}};tl.to(o,{{v:{v_hl},duration:0.9,ease:"power2.out",onUpdate:function(){{'
                  f'document.querySelector("#{pid} .rk-cnt").textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},'
                  f'maximumFractionDigits:{dec}}});}}}},{starts[hl] + 0.05:.3f});}})();')
    if not bars:                                    # (bars: no area under a line)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-area",{{opacity:0}},{{opacity:1,duration:0.6,ease:"power2.out"}},{starts[-1]:.3f});')
    if mk_at:                                       # (2026-11-26: the marker rises as the line reaches it - bars: by x,
        mk_k, f_len, f_x = mk_at                    #  between the words of the two columns round it)
        if f_len is None:
            tm = starts[mk_k]
        elif bars:
            tm = starts[mk_k - 1] + (starts[mk_k] - starts[mk_k - 1]) * f_x
        else:
            tm = starts[mk_k] - max(0.18, min(0.7, starts[mk_k] - starts[mk_k - 1])) * (1.0 - f_len)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-marker",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:0.45,'
                      f'ease:"power3.out"}},{tm:.3f});')
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", [PX, PY, PW, PH], back)


def _ticks(lo, hi):
    span = hi - lo
    step = 1 if span <= 12 else 2 if span <= 24 else 5 if span <= 60 else 10 if span <= 120 else 25
    a = math.ceil(lo / step) * step
    out = []
    while a <= hi + 1e-9:
        out.append(a)
        a += step
    return out


def _range_box(ctx, lk, txt, x0, x1, lo_x, hi_x, ink, inside=True):
    """(2026-11-26, Fix 7a) where a Gantt bar's range label goes -> (left, width, font size, align, ink, clamped): its width
    measured (the text font, 600, 24 px - _tw, 4 px kept free), the first place it fits: AFTER the bar [x0, x1]; INSIDE it,
    right-aligned, in `ink` (what reads on the bar; inside=False: never); BEFORE it, only right of lo_x (the axis' start -
    never in the names column); else the first of them (inside first) it fits at a smaller size, 24 down to 16 px; else the
    roomiest, clamped with an ellipsis. Never left of lo_x, never past hi_x (the panel's edge less its margin)"""
    fam, dim = lk["text"], _rgba(lk["light"], .7)
    w = math.ceil(_tw(ctx, txt, 24, fam, 600)) + 4
    rooms = [(x1 + 14, hi_x - 14 - x1, "left", dim), (x0 + 14, x1 - x0 - 28 if inside else -1.0, "right", ink),
             (lo_x, x0 - 14 - lo_x, "right", dim)]                      # (after / inside / before: its left, room, side, ink)
    room, size, cut = next((r for r in rooms if w <= r[1]), None), 24, False
    if room is None:
        got = [(r, _fit(ctx, txt, 24, r[1], fam, 600, rows=1, lo=16)) for r in (rooms[1], rooms[0], rooms[2]) if r[1] > 0]
        fits = [g for g in got if g[1][2]]
        room, (size, _n, whole) = fits[0] if fits else max(got, key=lambda g: g[0][1], default=(rooms[0], (16, 1, False)))
        cut, w = not whole, max(0, min(math.ceil(_tw(ctx, txt, size, fam, 600)) + 4, int(room[1])))
    return (room[0] if room[2] == "left" else room[0] + room[1] - w), w, size, room[2], room[3], cut


def _gantt_pill(ctx, lk, lab, rtxt, x0, x1, y, h, col, size, inside, lo_x, hi_x):
    """(2026-11-26, Fix 7b) one Gantt row in the pills look -> (its pill - '<div class="rk-bar rk-pill">' holding its label -, its
    label beside it ('' when inside), where its range goes: _range_box's (left, width, size, align, ink, clamped)). The label
    INSIDE the pill at the rows' one size (inside: it fits there at 18 px or more), in the ink that reads on the pill, its range
    following it when both fit; else BESIDE the pill in the light ink - after it, else before it, never left of lo_x (none of
    them holds it: the roomier side, smaller - 14 px at least -, clamped at the last). A range that does not follow its label
    goes outside the pill and that label by the bars' own rule (_range_box, never inside)"""
    fam, light, ink, pw = lk["text"], lk["light"], _on(col, lk), x1 - x0
    named = bool(lab.strip())
    held, side, rbox, a_, b_ = "", "", None, x0, x1
    if inside or not named:
        lead = 18 + (math.ceil(_tw(ctx, lab, size, fam, 700)) + 14 if named else 0)
        rsz = min(24, size)
        rw = math.ceil(_tw(ctx, rtxt, rsz, fam, 600)) + 4
        if named:
            held = (f'<b class="rk-plab"{_dir(lab)} style="position:absolute;left:18px;right:18px;top:0;height:100%;'
                    f'line-height:{h:.1f}px;text-align:start;font-family:{_ff(lk, "text")};font-weight:700;font-size:{size}px;'
                    f'color:{ink};white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{_esc(lab)}</b>')
        if not _rtl(lab) and lead + rw <= pw - 18:  # (both fit: its range follows it in the pill)
            rbox = (x0 + lead, rw, rsz, "left", _rgba(ink, .8), False)
    else:                                           # (too long for its pill even at 18 px: beside it)
        w, sz, cut = math.ceil(_tw(ctx, lab, size, fam, 700)) + 4, size, False
        # (after it / before it: its left, its room, its side - the first that holds it at that size; neither: the roomier,
        #  smaller - 14 px at least -, clamped at the last)
        rooms = [(x1 + 14, hi_x - x1 - 14, "left"), (lo_x, x0 - 14 - lo_x, "right")]
        room = next((r for r in rooms if w <= r[1]), None)
        if room is None:
            room = max(rooms, key=lambda r: r[1])
            sz, _n, whole = _fit(ctx, lab, size, max(1.0, room[1]), fam, 700, rows=1, lo=14)
            cut, w = not whole, max(0, min(math.ceil(_tw(ctx, lab, sz, fam, 700)) + 4, int(room[1])))
        lx = min(max(lo_x, room[0] if room[2] == "left" else room[0] + room[1] - w), hi_x - w)
        side = (f'<div class="rk-pside"{_dir(lab)} style="position:absolute;left:{lx:.1f}px;width:{w}px;top:{y:.1f}px;'
                f'height:{h:.1f}px;line-height:{h:.1f}px;text-align:{room[2]};font-family:{_ff(lk, "text")};font-weight:700;'
                f'font-size:{sz}px;color:{light};opacity:0;white-space:nowrap'
                f'{";overflow:hidden;text-overflow:ellipsis" if cut else ""}">{_esc(lab)}</div>')
        a_, b_ = (x0, lx + w) if room[2] == "left" else (lx, x1)  # (its range: outside the pill and its label)
    pill = (f'<div class="rk-bar rk-pill" style="left:{x0:.1f}px;top:{y:.1f}px;width:{pw:.1f}px;height:{h:.1f}px;'
            f'position:absolute;border-radius:{h / 2:.1f}px;background:linear-gradient(90deg,{col},{_mix(col, light, .25)});'
            f'box-shadow:inset 0 0 0 2px {_rgba(light, .16)};clip-path:inset(0 100% 0 0)">{held}</div>')
    return pill, side, rbox or _range_box(ctx, lk, rtxt, a_, b_, lo_x, hi_x, ink, inside=False)


def gantt(ctx, t0, dur, rows, title="", now=None, bg=None, times=None, exit="fade", hold=0, look=None, backdrop="auto",
          cursor="", bars="bars"):
    """GANTT / TIMELINE BARS THAT DRAW THEMSELVES: rows = [["<what>", <start>, <end>], ...] (years or any numbers, 2-7 rows) - each
    bar grows from its start to its end on a time axis (each row on its word in a video), its years beside it; a cursor slides to
    `now` (a year), labelled with that year - or with `cursor`, the word the line says for that moment ("NOW", "TODAY") when it
    says it. For eras, release windows, how long each thing took. bars = its look: "bars" (beside a names column) or "pills" (no
    names column - each row's name inside its rounded pill on a thin rail, beside it when the pill is too short for it)."""
    _need_open("gantt")
    lk = look or DEFAULT_LOOK
    rs = []
    for it in _list(rows):
        if isinstance(it, (list, tuple)) and len(it) >= 3 and _num(it[1]) is not None and _num(it[2]) is not None:
            a_, b_ = _num(it[1]), _num(it[2])
            rs.append((str(it[0]), min(a_, b_), max(a_, b_)))
        elif isinstance(it, dict) and _num(it.get("start")) is not None and _num(it.get("end")) is not None:
            rs.append((str(it.get("label") or ""), _num(it["start"]), _num(it["end"])))
    if not rs:
        raise ValueError("gantt needs rows [label, start, end] - the shot keeps its footage")
    rs = rs[:8]
    acc, acc2, light = lk["accent"], lk["accent2"], lk["light"]
    PX, PY, PW, PH = 280, 150, 1360, 760
    lo = math.floor(min(r[1] for r in rs) + 1e-9)
    hi = max(r[2] for r in rs)
    nv = _num(now)
    if nv is not None:
        hi = max(hi, nv)
    hi = math.ceil(hi + 1e-9) if hi > lo else lo + 1
    if hi - lo < 2:
        hi = lo + 2
    # 2026-11-26 (Video Reaper phase 2 fixes, Fix 7b): bars "pills" (a reference's rounded pills on thin rails) - no names column,
    # the axis from x 64; each row a rail with its pill on it (0.7 x the row's height), its label inside the pill (_gantt_pill)
    pills = str(bars or "").strip().lower() == "pills"
    bx0, bx1 = (64 if pills else 400), PW - 80
    top, bot = 176 if str(title or "").strip() else 70, PH - 120
    rh = min(96.0, (bot - top) / len(rs))
    bh = rh * (0.7 if pills else 0.56)
    Xv = lambda v: bx0 + (bx1 - bx0) * ((v - lo) / (hi - lo))
    yr = _year                                      # (the video's own decimal mark: 2026-11-16 review, group 2)
    # 2026-11-16 review (group 2): a long row label was cut ('Grand Theft Auto \\') - one size for every label: one row from its old
    # size down to 18 px, else 2 rows in its row's height (an ellipsis only past 14 px)
    g0 = min(34, int(bh * 0.62))
    got = [_fit(ctx, r_[0], g0, 320, lk["text"], 700, rows=1, lo=min(18, g0)) for r_ in rs if r_[0].strip()]
    g_rows = 1 if all(f for _s, _r, f in got) else 2
    if g_rows == 2:
        got = [_fit(ctx, r_[0], min(g0, int(rh / 2.3)), 320, lk["text"], 700, rows=2, lo=14) for r_ in rs if r_[0].strip()]
    gsz = min([s for s, _r, _f in got] or [g0])
    # (pills: one size for every label in its pill - 30 px, less in a short row, down to 18 px in the pill less 36 px of padding;
    #  a label too long for it even at 18 px goes beside it - _gantt_pill)
    if pills:
        p0 = min(30, int(bh * 0.6))
        pf = [_fit(ctx, r_[0], p0, max(Xv(r_[2]), Xv(r_[1]) + bh) - Xv(r_[1]) - 36, lk["text"], 700, rows=1, lo=min(18, p0))
              for r_ in rs]
        ins = [f and bool(r_[0].strip()) for r_, (_s, _r, f) in zip(rs, pf)]
        psz = min([s for (s, _r, _f), i in zip(pf, ins) if i] or [p0])
    brs, labs, rngs, rails, psides, beside = "", "", "", "", "", []
    for k, (lab, a_, b_) in enumerate(rs):
        y = top + k * rh + (rh - bh) / 2
        # 2026-11-26 (the kit review's P6 nit): pills - a short row near the axis' end had its pill past the axis and the panel's
        # 24 px margin (to ~1347 px): it ends on the axis' end now, as wide as before
        x0 = min(Xv(a_), bx1 - bh) if pills else Xv(a_)
        x1 = max(Xv(b_), x0 + (bh if pills else 14))
        col = acc if k % 2 == 0 else acc2
        if not pills:
            brs += (f'<div class="rk-bar" style="left:{x0:.1f}px;top:{y:.1f}px;width:{x1 - x0:.1f}px;height:{bh:.1f}px;'
                    f'position:absolute;border-radius:{bh / 2:.1f}px;background:linear-gradient(90deg,{col},'
                    f'{_mix(col, light, .25)});transform-origin:0 50%;box-shadow:0 0 22px {_rgba(col, .55)};transform:scaleX(0)">'
                    f'</div>')
            labs += (f'<div class="rk-glab"{_dir(lab)} style="position:absolute;left:56px;width:320px;top:{top + k * rh:.1f}px;'
                     f'height:{rh:.1f}px;display:flex;align-items:center;font-family:{_ff(lk, "text")};font-weight:700;'
                     f'font-size:{gsz}px;line-height:1.1;color:{light}"><span style="{_clamp(g_rows)}">{_esc(lab)}</span></div>')
        # 2026-11-26 (Video Reaper phase 2 fixes, Fix 7a): a guessed width (16 px a letter) - with no room after its bar it went
        # right-aligned BEFORE the bar's start, over the names column for a bar from the axis' start. Measured now: after the
        # bar, else inside it (in the ink that reads on it), else before it - only right of bx0 (_range_box); always left + width
        rtxt = yr(a_) + ("" if abs(b_ - a_) < 1e-9 else " - " + yr(b_))
        if pills:                                   # (2026-11-26, Fix 7b: its rail, its pill - its label inside, else beside it)
            pill, side, rbox = _gantt_pill(ctx, lk, lab, rtxt, x0, x1, y, bh, col, psz, ins[k], bx0, PW - 24)
            rx, rw, rsz, ral, rink, cut = rbox
            rails += (f'<div class="rk-rail" style="position:absolute;left:{bx0}px;width:{bx1 - bx0}px;'
                      f'top:{y + bh / 2 - 1:.1f}px;height:2px;border-radius:1px;background:{_rgba(light, .14)}"></div>')
            brs += pill
            if side:
                psides += side
                beside.append(k)
        else:
            rx, rw, rsz, ral, rink, cut = _range_box(ctx, lk, rtxt, x0, x1, bx0, PW - 24, _on(col, lk))
        rngs += (f'<div class="rk-grng" style="position:absolute;left:{rx:.1f}px;width:{rw}px;top:{y:.1f}px;height:{bh:.1f}px;'
                 f'line-height:{bh:.1f}px;text-align:{ral};font-family:{_ff(lk, "text")};font-weight:600;font-size:{rsz}px;'
                 f'color:{rink};opacity:0;white-space:nowrap{";overflow:hidden;text-overflow:ellipsis" if cut else ""}">'
                 f'{_esc(rtxt)}</div>')
    axis = (f'<div style="position:absolute;left:{bx0}px;width:{bx1 - bx0}px;top:{bot + 18}px;height:2px;background:{_rgba(light, .3)}"></div>'
            + "".join(f'<div style="position:absolute;left:{Xv(v) - 60:.1f}px;width:120px;top:{bot + 30}px;text-align:center;'
                      f'font-family:{_ff(lk, "text")};font-weight:600;font-size:26px;color:{_rgba(light, .7)}">{_esc(yr(v))}</div>'
                      f'<div style="position:absolute;left:{Xv(v) - 1:.1f}px;width:2px;top:{top - 10}px;height:{bot - top + 28}px;'
                      f'background:{_rgba(light, .07)}"></div>' for v in _ticks(lo, hi)))
    nowh = ""
    if nv is not None:
        # 2026-11-26 (Fix 7a): the pill read a fixed "NOW" wherever it stopped (2014 too) - it reads the word the line says for
        # that moment (cursor), else the cursor's own year (the video's decimal mark); measured, its offset from the line set so
        # that where the cursor stops (Xv(nv)) the pill stays inside the panel
        word = " ".join(str(cursor or "").split()) or yr(nv)
        csz, _n, cfit = _fit(ctx, word, 22, 236, lk["text"], 800, rows=1, lo=14, ls=0.1)
        pw = min(260, math.ceil(_tw(ctx, word, csz, lk["text"], 800, ls=0.1)) + 24)
        off = min(max(Xv(nv) - pw / 2, 24), PW - 24 - pw) - (Xv(nv) - 2)      # (from the cursor's left edge, moving with it)
        nowh = (f'<div class="rk-now" style="position:absolute;left:{Xv(lo) - 2:.1f}px;top:{top - 22}px;width:4px;height:{bot - top + 40}px;'
                f'background:{light};box-shadow:0 0 16px {_rgba(light, .8)};opacity:0">'
                f'<b class="rk-nowlab"{_dir(word)} style="position:absolute;left:{off:.1f}px;top:-40px;width:{pw}px;'
                f'text-align:center;font-family:{_ff(lk, "text")};font-weight:800;font-size:{csz}px;letter-spacing:.1em;'
                f'color:{_on(light, lk)};background:{light};border-radius:6px;padding:5px 12px;white-space:nowrap'
                f'{"" if cfit else ";overflow:hidden;text-overflow:ellipsis"}">{_esc(word)}</b></div>')
    # (under the bars: the names column - pills: a rail a row, no names column; a label beside its pill over the ranges)
    under = (f'<div class="rk-rails" style="position:absolute;inset:0">{rails}</div>' if pills else
             f'<div class="rk-glabs" style="position:absolute;inset:0">{labs}</div>')
    body = (_title(lk, title, ctx=ctx) + axis + under + f'<div class="rk-bars" style="position:absolute;inset:0">{brs}</div>'
            f'<div class="rk-grngs" style="position:absolute;inset:0">{rngs}</div>'
            + (f'<div class="rk-psides" style="position:absolute;inset:0">{psides}</div>' if psides else "") + nowh)
    d_own = _own_dur(hold, t0, dur)
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(_panel(lk, PX, PY, PW, PH, body), t0, dur, 13, cls="rk-park", style="transform-origin:0 0")
    _card_frame(ctx)
    a = t0 + 0.12
    ctx.js.append(f'tl.fromTo("#{pid} .rk-panel",{{opacity:0,y:40,scale:0.96}},{{opacity:1,y:0,scale:1,duration:0.5,ease:"power3.out"}},{a:.3f});')
    first = a + 0.4
    starts = [max(first, _times(times, k, first + 0.38 * k)) for k in range(len(rs))]
    # (a bar grows by its scaleX, as before; a pill is revealed by its clip - the label inside it is never squashed)
    grow = ('clipPath:"inset(0 100% 0 0)"', 'clipPath:"inset(0 0% 0 0)"') if pills else ("scaleX:0", "scaleX:1")
    for k in range(len(rs)):
        ctx.js.append(f'tl.fromTo("#{pid} .rk-bar:nth-of-type({k + 1})",{{{grow[0]}}},'
                      f'{{{grow[1]},duration:0.6,ease:"power3.out"}},{starts[k]:.3f});')
        ctx.js.append(f'tl.fromTo("#{pid} .rk-grng:nth-of-type({k + 1})",{{opacity:0}},{{opacity:1,duration:0.3}},{starts[k] + 0.45:.3f});')
    for j, k in enumerate(beside):                  # (a label beside its pill: in as its pill opens)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-pside:nth-of-type({j + 1})",{{opacity:0}},{{opacity:1,duration:0.3}},'
                      f'{starts[k] + 0.3:.3f});')
    if nv is not None:
        tn = max(starts) + 0.5
        ctx.js.append(f'tl.fromTo("#{pid} .rk-now",{{opacity:0,x:0}},{{opacity:1,x:{Xv(nv) - Xv(lo):.1f},duration:0.9,ease:"power2.inOut"}},'
                      f'{tn:.3f});')
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", [PX, PY, PW, PH], back)


# ================================================================================================ paper card
_GRAIN = ("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='260' height='260'%3E%3Cfilter id='g'%3E"
          "%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix "
          "values='0 0 0 0 .36 0 0 0 0 .29 0 0 0 0 .2 0 0 0 .3 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' "
          "filter='url(%23g)'/%3E%3C/svg%3E")


def _fit_lines(ctx, lines, width, fam, wt, height, size=38, lo=24, lh=1.35):
    """(one size for every line, the rows each may take): each in 2 rows of `width` at most and all of them in `height` px, from
    `size` down to `lo`; still too long there: 2 rows each, or 1 when even those do not fit (clamped - an ellipsis)"""
    for sz in range(int(size), int(lo) - 1, -2):
        got = [_rows(ctx, x, sz, width * 0.94, fam, wt) for x in lines]
        if all(whole and n <= 2 for n, whole in got) and sum(n for n, _w in got) * sz * lh <= height:
            return sz, [2] * len(lines)
    lo = int(lo)
    got = [min(2, _rows(ctx, x, lo, width * 0.94, fam, wt)[0]) for x in lines]
    return lo, ([2] * len(lines) if sum(got) * lo * lh <= height else [1] * len(lines))


PORTRAIT = (760, 940)                               # (2026-11-26, Fix 10a) paper_card's layout "portrait": its page, w x h (px)
_FIELD_RX = re.compile(r"\s*([^\s:][^:\n]{0,31}?)\s*:\s+(\S.*)", re.S)   # "LABEL: value" (a label of 1-4 words, its first ": ")


def _txt(v):
    """a field's label / value as the page writes it ('' for none; a whole float without its '.0')"""
    return "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def _fields(lines):
    """(2026-11-26, Fix 10a) a paper card's lines, normalised -> [(label, value, text, i)]: a text ("LABEL: value", else a value
    with no label), a [label, value] pair or a {"label", "value"} dict; text = what the card layout prints (a text as it is, a pair
    / a dict "LABEL: value" - it printed a pair as a Python list), i = its place in the plan's list (its `times` entry, also after
    an empty one is left out)"""
    out = []
    for i, x in enumerate(_list(lines)):
        if isinstance(x, (dict, list, tuple)):
            if isinstance(x, dict):
                lab, val = x.get("label"), x.get("value") if x.get("value") is not None else x.get("text")
            else:
                lab, val = (x[0], " ".join(_txt(v) for v in x[1:])) if len(x) > 1 else ("", x[0] if x else "")
            lab, val = _txt(lab).strip(), _txt(val).strip()
            text = f"{lab}: {val}" if lab and val else lab or val
        else:
            text = _txt(x)
            m = _FIELD_RX.fullmatch(text)
            lab, val = (m.group(1).strip(), m.group(2).strip()) if m and len(m.group(1).split()) <= 4 else ("", text.strip())
        if text.strip():
            out.append((lab, val, text, i))
    return out


def _sheet(box, paper, inner):
    """paper_card's sheet (both layouts) at box [x, y, w, h]: its soft shadow (.rk-shadow) under the page itself (.rk-paper - the
    grain, the warm edges, its shadows), holding `inner`"""
    CX, CY, CW, CH = box
    return (f'<div class="rk-shadow" style="position:absolute;left:{CX + 30}px;top:{CY + 40}px;width:{CW - 60}px;height:{CH - 30}px;'
            f'background:rgba(0,0,0,.55);filter:blur(30px);opacity:0"></div>'
            f'<div class="rk-paper" style="position:absolute;left:{CX}px;top:{CY}px;width:{CW}px;height:{CH}px;border-radius:5px;'
            f'background-color:{paper};background-image:url(&quot;{_GRAIN}&quot;),linear-gradient(170deg,rgba(255,255,255,.35),'
            f'rgba(120,90,40,.10));box-shadow:0 34px 70px rgba(0,0,0,.42),0 10px 22px rgba(0,0,0,.28),inset 0 0 80px rgba(120,90,40,.22);'
            f'opacity:0">{inner}</div>')


def _stamp_el(stamp, ssz, lk, at):
    """paper_card's rubber stamp (.rk-stamp, both layouts: it slams on) at `at` (its right / bottom), ssz px - '' with no text"""
    acc = lk["accent"]
    return (f'<div class="rk-stamp"{_dir(stamp)} style="position:absolute;{at};font-family:{_ff(lk)};'
            f'font-weight:{lk["dw"]};font-size:{ssz}px;line-height:1;letter-spacing:.08em;text-transform:uppercase;color:{acc};'
            f'white-space:nowrap;border:7px solid {acc};border-radius:12px;padding:12px 24px 10px;opacity:0;mix-blend-mode:multiply">'
            f'{_esc(stamp)}</div>' if stamp else "")


def _card_page(ctx, lk, title, kicker, ls, stamp, pic, ink):
    """paper_card's layout "card" (as before 2026-11-26): the landscape card - its kicker, its title, a rule, its lines (ls: the
    texts it prints), the shot's picture pinned on its right (pic), the stamp -> (what its paper holds, its box [x, y, w, h])"""
    acc, light = lk["accent"], lk["light"]
    CW, CH = (1180 if pic else 1080), 640
    CX, CY = (W - CW) // 2, 210
    photo = ""
    if pic:
        rel = ctx.media(pic)
        photo = (f'<div style="position:absolute;right:56px;top:96px;width:340px;height:420px;background:#fff;padding:14px 14px 46px;'
                 f'transform:rotate(3deg);box-shadow:0 12px 30px rgba(0,0,0,.3)"><img src="{rel}" style="width:100%;height:100%;'
                 f'object-fit:cover;display:block"/><i style="position:absolute;left:110px;top:-18px;width:120px;height:38px;'
                 f'background:{_rgba(light, .55)};transform:rotate(-4deg)"></i></div>')
    textw = CW - (470 if pic else 150)
    kick = str(kicker or "").strip()
    # 2026-11-16 review (group 2): the 76 px title had no fit - 2 rows ran over its rule and first line; the lines (nowrap + overflow
    # hidden) were cut mid-word, an Arabic one lost its START. Now: the title in 2 rows at most, the rule + the lines placed under its
    # real height, the lines one size in 2 rows each at most and all inside the card, a right-to-left line laid out (and typed) from
    # its right
    t_top = 104 if kick else 70
    tsz, trows, _f = _fit(ctx, title, 76, textw, lk["display"], lk["dw"], rows=2, lo=44)
    rule_top = round(t_top + min(trows, 2) * tsz * 1.02 + 38)      # (one row at 76 px: 220 / 186, as before)
    l_top = rule_top + 26
    lsz, lrows = _fit_lines(ctx, ls, textw, lk["text"], 600, CH - l_top - 40)
    lns = "".join(f'<div class="rk-ln"{_dir(x)} style="font-family:{_ff(lk, "text")};font-weight:600;font-size:{lsz}px;line-height:1.35;'
                  f'color:{_rgba(ink, .86)};{_clamp(r)};opacity:0">{_esc(x)}</div>' for x, r in zip(ls, lrows))
    ssz = _fit(ctx, stamp.upper(), 64, 290 if pic else 400, lk["display"], lk["dw"], rows=1, lo=34, ls=0.08)[0] if stamp else 64
    body = ((f'<div{_dir(kick)} style="position:absolute;left:72px;top:58px;width:{textw}px;font-family:\'Mono\',monospace;font-weight:700;'
             f'font-size:26px;letter-spacing:.24em;text-transform:uppercase;color:{acc};white-space:nowrap;overflow:hidden;'
             f'text-overflow:ellipsis">{_esc(kicker)}</div>' if kick else "")
            + f'<div{_dir(title)} style="position:absolute;left:72px;top:{t_top}px;width:{textw}px;'
              f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{tsz}px;line-height:1.02;color:{ink};{_clamp(2)}">{_esc(title)}</div>'
            + f'<div style="position:absolute;left:72px;top:{rule_top}px;width:{textw}px;height:3px;'
              f'background:{_rgba(ink, .25)}"></div>'
            + f'<div class="rk-lns" style="position:absolute;left:72px;top:{l_top}px;width:{textw}px">'
              f'{lns}</div>' + photo + _stamp_el(stamp, ssz, lk, f"right:{(430 if pic else 70)}px;bottom:66px"))
    return body, [CX, CY, CW, CH]


def _portrait_page(ctx, lk, title, kicker, its, stamp, pic, ink):
    """(2026-11-26, Fix 10a) paper_card's layout "portrait": a PORTRAIT page (PORTRAIT px), centred - its header (the kicker in
    mono caps, the title in the display ink, 2 rows at most) narrowed beside an ID photo (pic: framed + taped like the card's
    photo), a rule, then its FIELDS (its: _fields, up to 6), each ONE <div class="rk-ln"> of .rk-lns (the typing tween's
    :nth-of-type(k) keeps its field): its label above (small caps, the ink at 55 %; a plain line has none), its value under it (one
    size for all, 2 rows at most), a thin rule under it - every field inside the page and above the stamp (tighter spacing when
    they need it) -> (what its paper holds, its box [x, y, w, h], each field's right-to-left flag)"""
    acc, light = lk["accent"], lk["light"]
    PW, PH = PORTRAIT
    PX, PY = (W - PW) // 2, (H - PH) // 2
    pad, fw = 64, PW - 128
    kick = str(kicker or "").strip()
    photo, hw = "", fw
    if pic:
        rel = ctx.media(pic)
        photo = (f'<div class="rk-idpic" style="position:absolute;right:44px;top:40px;width:184px;height:228px;background:#fff;'
                 f'padding:10px 10px 32px;transform:rotate(2.5deg);box-shadow:0 10px 24px rgba(0,0,0,.28)"><img src="{rel}" '
                 f'style="width:100%;height:100%;object-fit:cover;display:block"/><i style="position:absolute;left:47px;top:-14px;'
                 f'width:90px;height:28px;background:{_rgba(light, .55)};transform:rotate(-4deg)"></i></div>')
        hw = PW - pad - 44 - 184 - 32               # (the header beside the photo: 436 px)
    t_top = 88 if kick else 52
    tsz, trows, _f = _fit(ctx, title, 64, hw, lk["display"], lk["dw"], rows=2, lo=34)
    rule_top = round(max(t_top + min(trows, 2) * tsz * 1.04, 276 if pic else 0) + 24)   # (under the title - and the tilted photo)
    f_top = rule_top + 3 + 26
    ssz = _fit(ctx, stamp.upper(), 58, 340, lk["display"], lk["dw"], rows=1, lo=32, ls=0.08)[0] if stamp else 58
    f_bot = PH - 56
    if stamp:                                       # (the fields end above the stamp: its box, 48 px off the bottom, tilted 14 deg)
        sw, sh = _tw(ctx, stamp.upper(), ssz, lk["display"], lk["dw"], 0.08) + 62, ssz + 36
        f_bot = PH - 48 - sh / 2 - (sw * 0.242 + sh * 0.970) / 2 - 14
    labs, vals = [x[0] for x in its], [x[1] for x in its]
    for ls_, gi, pb, go in ((22, 6, 12, 18), (20, 4, 8, 11), (18, 2, 5, 6)):   # (roomy, then tighter: 6 fields always fit)
        oh = sum((round(ls_ * 1.15) + gi if lab else 0) + pb + 2 for lab in labs) + go * max(len(its) - 1, 0)
        vsz, vrows = _fit_lines(ctx, vals, fw, lk["text"], 600, f_bot - f_top - oh, size=40, lo=22, lh=1.2)
        need = oh + sum(min(r, _rows(ctx, v, vsz, fw * 0.94, lk["text"], 600)[0]) for v, r in zip(vals, vrows)) * vsz * 1.2
        if need <= f_bot - f_top:
            break
    lsz = min([_fit(ctx, x.upper(), ls_, fw, lk["text"], 700, rows=1, lo=14, ls=0.14)[0] for x in labs if x] or [ls_])
    lns = "".join(f'<div class="rk-ln"{_dir(v if v.strip() else lab)} style="margin-bottom:{go}px;padding-bottom:{pb}px;'
                  f'border-bottom:2px solid {_rgba(ink, .16)};opacity:0">'
                  + (f'<b class="rk-fk" style="display:block;margin-bottom:{gi}px;font-family:{_ff(lk, "text")};font-weight:700;'
                     f'font-size:{lsz}px;line-height:1.15;letter-spacing:.14em;text-transform:uppercase;color:{_rgba(ink, .55)};'
                     f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{_esc(lab)}</b>' if lab else "")
                  + f'<div class="rk-fv" style="min-height:{round(vsz * 1.2)}px;font-family:{_ff(lk, "text")};font-weight:600;'
                    f'font-size:{vsz}px;line-height:1.2;color:{_rgba(ink, .9)};{_clamp(r)}">{_esc(v)}</div></div>'
                  for lab, v, r in zip(labs, vals, vrows))
    body = ((f'<div class="rk-pkick"{_dir(kick)} style="position:absolute;left:{pad}px;top:44px;width:{hw}px;'
             f'font-family:\'Mono\',monospace;font-weight:700;font-size:22px;letter-spacing:.24em;text-transform:uppercase;'
             f'color:{acc};white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{_esc(kick)}</div>' if kick else "")
            + f'<div class="rk-ptitle"{_dir(title)} style="position:absolute;left:{pad}px;top:{t_top}px;width:{hw}px;'
              f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{tsz}px;line-height:1.04;color:{ink};{_clamp(2)}">'
              f'{_esc(title)}</div>'
            + f'<div style="position:absolute;left:{pad}px;top:{rule_top}px;width:{fw}px;height:3px;'
              f'background:{_rgba(ink, .25)}"></div>'
            + f'<div class="rk-lns" style="position:absolute;left:{pad}px;top:{f_top}px;width:{fw}px">{lns}</div>'
            + photo + _stamp_el(stamp, ssz, lk, "right:52px;bottom:48px"))
    return body, [PX, PY, PW, PH], [_rtl(v if v.strip() else lab) for lab, v in zip(labs, vals)]


def paper_card(ctx, t0, dur, title, lines=None, kicker="", stamp_text="", entry="drop", img=None, bg=None, times=None, exit="fade",
               hold=0, look=None, backdrop="auto", layout="card"):
    """A PAPER CARD: a document on a paper texture (grain, warm edges) that drops in from above and lands with its shadow (entry
    "drop"; "slide" = from the side), a kicker ("CASE FILE"), its title in ink, its lines typed one by one (each on its word in a
    video), a rubber stamp in the style's colour that slams on (stamp_text, 1-2 words), the shot's picture pinned on it when img is
    given. For a report, a file, a memo, a letter, a document the line quotes. Its title (2 rows at most), lines (2 rows each) and
    stamp take a smaller size when long; a right-to-left line (Arabic, Hebrew) reads and types in from its right. A line is a text,
    a [label, value] pair, a {"label", "value"} dict or "LABEL: value" (the card prints a pair / a dict "LABEL: value"). layout
    "portrait" (2026-11-26, Fix 10a): a PORTRAIT document - its kicker + title as a header (narrowed beside an ID photo when img
    is given), then up to 6 FIELDS, each its label over its value (2 rows at most) above a thin rule, typed on its words, all
    above the stamp: an ID, a profile, a record the line reads out"""
    _need_open("paper_card")
    lk = look or DEFAULT_LOOK
    light, dark = lk["light"], lk["dark"]
    paper = _mix(light, "#EFE5D0", 0.55) if _lum(light) > 0.75 else "#EFE7D6"
    ink = dark if _lum(dark) < 0.08 else "#1C1813"
    # 2026-11-26 (Fix 10a): its lines normalised (a [label, value] pair was printed as a Python list) and a second layout, "portrait":
    # a portrait document of FIELDS - both on the same paper (_sheet), with the same entrances, typing, stamp and way out below
    its = _fields(lines)
    pic = img if img and os.path.isfile(str(img)) else None
    stamp = str(stamp_text or "").strip()
    if str(layout or "card").strip().lower() == "portrait":
        its = its[:6]
        inner, box, rt = _portrait_page(ctx, lk, title, kicker, its, stamp, pic, ink)
    else:
        its = its[:5]
        inner, box = _card_page(ctx, lk, title, kicker, [x[2] for x in its], stamp, pic, ink)
        rt = [_rtl(x[2]) for x in its]
    card = _sheet(box, paper, inner)
    d_own = _own_dur(hold, t0, dur)
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(card, t0, dur, 13, cls="rk-park", style="transform-origin:0 0")
    _card_frame(ctx)
    a = t0 + 0.1
    if str(entry or "drop").lower().startswith("slide"):
        dx = 1400 if str(entry).lower().endswith("right") else -1400
        ctx.js.append(f'tl.fromTo("#{pid} .rk-paper",{{opacity:1,x:{dx},rotation:{-9 if dx < 0 else 9}}},{{opacity:1,x:0,rotation:-1.2,'
                      f'duration:0.6,ease:"power3.out"}},{a:.3f});'
                      f'tl.fromTo("#{pid} .rk-shadow",{{opacity:0}},{{opacity:0.55,duration:0.5,ease:"power2.out"}},{a + 0.2:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-paper",{{opacity:1,y:-460,scale:1.08,rotation:-6}},{{opacity:1,y:0,scale:1,rotation:-1.2,'
                      f'duration:0.62,ease:"back.out(1.15)"}},{a:.3f});'
                      f'tl.fromTo("#{pid} .rk-shadow",{{opacity:0.12,scale:1.25,y:70}},{{opacity:0.55,scale:1,y:0,duration:0.62,'
                      f'ease:"power3.out"}},{a:.3f});')
    first = a + 0.7
    starts = [max(first, _times(times, x[3], first + 0.45 * k)) for k, x in enumerate(its)]   # (x[3]: its own entry of `times`)
    for k in range(len(its)):
        frm_, to_ = ("inset(0 0 0 100%)", "inset(0 0 0 0%)") if rt[k] else ("inset(0 100% 0 0)", "inset(0 0% 0 0)")   # (from its start)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-ln:nth-of-type({k + 1})",{{opacity:0,clipPath:"{frm_}"}},'
                      f'{{opacity:1,clipPath:"{to_}",duration:0.5,ease:"power2.out"}},{starts[k]:.3f});')
    if stamp:
        ts = (starts[-1] + 0.6) if starts else first + 0.3
        ts = min(ts, t0 + max(dur - 0.9, 0.9))
        # (2026-11-16 review: the shake with immediateRender:false - made last, its start {x:0} overwrote the slide's x:-1400 and the
        #  card showed in place, tilted, before it jumped off-screen and slid in)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-stamp",{{opacity:0,scale:2.6,rotation:-14}},{{opacity:0.92,scale:1,rotation:-14,duration:0.2,'
                      f'ease:"power4.in"}},{ts:.3f});'
                      f'tl.fromTo("#{pid} .rk-paper",{{x:0}},{{x:6,duration:0.05,yoyo:true,repeat:3,ease:"none",immediateRender:false}},'
                      f'{ts + 0.2:.3f});')
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", box, back)


# ================================================================================================ neon figures
# joints of a 100 x 200 figure (y down): head centre, neck, hips; each arm (elbow, hand) and leg (knee, foot) - left then right
POSES = {
    "stand": {"head": (50, 22), "neck": (50, 38), "hips": (50, 96), "arm_l": ((40, 64), (36, 92)), "arm_r": ((60, 64), (64, 92)),
              "leg_l": ((45, 140), (43, 188)), "leg_r": ((55, 140), (57, 188))},
    "walk": {"head": (51, 22), "neck": (51, 38), "hips": (50, 96), "arm_l": ((58, 64), (66, 86)), "arm_r": ((44, 66), (38, 90)),
             "leg_l": ((58, 138), (67, 186)), "leg_r": ((46, 142), (35, 187))},
    "run": {"head": (57, 23), "neck": (55, 39), "hips": (48, 95), "arm_l": ((69, 58), (79, 42)), "arm_r": ((37, 68), (25, 58)),
            "leg_l": ((66, 126), (58, 170)), "leg_r": ((40, 140), (22, 174))},
    "point": {"head": (48, 22), "neck": (49, 38), "hips": (50, 96), "arm_l": ((41, 65), (38, 92)), "arm_r": ((72, 46), (97, 42)),
              "leg_l": ((45, 140), (42, 188)), "leg_r": ((55, 140), (58, 188))},
    "cheer": {"head": (50, 24), "neck": (50, 40), "hips": (50, 97), "arm_l": ((34, 30), (28, 6)), "arm_r": ((66, 30), (72, 6)),
              "leg_l": ((44, 140), (40, 188)), "leg_r": ((56, 140), (60, 188))},
    "phone": {"head": (50, 22), "neck": (50, 38), "hips": (50, 96), "arm_l": ((40, 64), (37, 92)), "arm_r": ((68, 56), (59, 27)),
              "leg_l": ((45, 140), (43, 188)), "leg_r": ((55, 140), (57, 188))},
    "think": {"head": (50, 22), "neck": (50, 38), "hips": (50, 96), "arm_l": ((40, 68), (60, 74)), "arm_r": ((66, 62), (55, 41)),
              "leg_l": ((45, 140), (43, 188)), "leg_r": ((55, 140), (57, 188))},
    "sit": {"head": (46, 46), "neck": (46, 62), "hips": (46, 118), "arm_l": ((54, 88), (68, 104)), "arm_r": ((40, 88), (56, 108)),
            "leg_l": ((74, 120), (76, 172)), "leg_r": ((70, 124), (70, 174))},
    "shrug": {"head": (50, 23), "neck": (50, 39), "hips": (50, 96), "arm_l": ((30, 58), (22, 40)), "arm_r": ((70, 58), (78, 40)),
              "leg_l": ((45, 140), (43, 188)), "leg_r": ((55, 140), (57, 188))},
    "hit": {"head": (38, 30), "neck": (42, 45), "hips": (54, 100), "arm_l": ((26, 50), (10, 42)), "arm_r": ((60, 34), (78, 22)),
            "leg_l": ((48, 144), (40, 188)), "leg_r": ((66, 140), (80, 182))},
}
PROPS = {   # (path in a 24 x 24 box, where it sits: "hand_r" / "hand_l")
    "phone": ('<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M10.5 18.5h3"/>', "hand_r"),
    "bag": ('<path d="M7 9h10l2.5 11.5h-15z"/><path d="M9.5 9 8 4.5h8L14.5 9M10.5 14.5h3M12 12.5v5"/>', "hand_l"),
    "case": ('<rect x="2.5" y="7.5" width="19" height="13" rx="2"/><path d="M8.5 7.5V5h7v2.5M2.5 13h19"/>', "hand_l"),
    "ball": ('<circle cx="12" cy="12" r="9"/><path d="M3.5 9.5c5 2 12 2 17 0M3.5 14.5c5-2 12-2 17 0M12 3c-3 5-3 13 0 18"/>', "hand_r"),
    "sign": ('<rect x="3" y="2" width="18" height="11" rx="1.5"/><path d="M12 13v9"/>', "hand_r"),
    "money": ('<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/><path d="M5.5 9v6M18.5 9v6"/>', "hand_l"),
}


# 2026-11-26 (Video Reaper phase 2 fixes, Fix 8): what limb= lights - "leg" lit BOTH legs and "leg_l" none (the part's name tested
# for a piece of it): ONE limb for "leg" / "arm" (its leg_r / arm_r - the pointing / phone arm of those poses), both for "legs" /
# "arms", a part by its own name (an unknown one is said and lights nothing); _STROKES = the outline's weight (--set stroke: one
# figure, a figure of a row - "regular" is the kit's own 4.2 / 5)
_LIMBS = {"leg": {"leg_r"}, "arm": {"arm_r"}, "legs": {"leg_l", "leg_r"}, "arms": {"arm_l", "arm_r"}, "leg_l": {"leg_l"},
          "leg_r": {"leg_r"}, "arm_l": {"arm_l"}, "arm_r": {"arm_r"}, "head": {"head"}, "body": {"body"}}
_STROKES = {"regular": (4.2, 5.0), "bold": (6.5, 7.5), "thin": (3.0, 3.6)}


def _meet(fw, fh):
    """(2026-11-26, Fix 8) how a figure's svg fits its -10 -10 120 220 viewBox in its fw x fh px box (the browser's "meet") ->
    (scale, x offset, y offset): its point (x, y) is at (left + ox + (x + 10) * scale, top + oy + (y + 10) * scale) on the page"""
    s = min(fw / 120.0, fh / 220.0)
    return s, (fw - 120.0 * s) / 2.0, (fh - 220.0 * s) / 2.0


def _figure_svg(pose, col, lit, lit_col, prop, sw):
    """one figure's SVG body (100 x 200 box): every limb a path with pathLength 1 (drawn on stroke by stroke); lit = the parts drawn
    in lit_col (a _LIMBS entry: a part lights only when its OWN name is in it - 2026-11-26, Fix 8)"""
    P = POSES[pose]
    hx, hy = P["head"]
    nk, hp = P["neck"], P["hips"]
    core = lambda c: _mix(c, "#FFFFFF", 0.62)
    limb = lambda name, a, pts, c: "".join(
        f'<path class="rk-limb {name}" pathLength="1" d="M{a[0]} {a[1]} ' + " ".join(f"L{x} {y}" for x, y in pts)
        + f'" style="stroke:{cc};stroke-width:{w_:.2f}"/>' for cc, w_ in ((c, sw), (core(c), sw * 0.38)))
    lit = set(lit or ())
    lc = lambda n: lit_col if n in lit else col
    out = "".join(f'<circle class="rk-limb head" pathLength="1" cx="{hx}" cy="{hy}" r="13" style="stroke:{cc};stroke-width:{w_:.2f}"/>'
                  for cc, w_ in ((lc("head"), sw), (core(lc("head")), sw * 0.38)))
    out += (limb("body", nk, [hp], lc("body"))
            + limb("arm_l", nk, P["arm_l"], lc("arm_l")) + limb("arm_r", nk, P["arm_r"], lc("arm_r"))
            + limb("leg_l", hp, P["leg_l"], lc("leg_l")) + limb("leg_r", hp, P["leg_r"], lc("leg_r")))
    if prop in PROPS:
        body, at = PROPS[prop]
        x, y = P["arm_r" if at == "hand_r" else "arm_l"][1]
        pw = min(sw, 5.0) * 1.6                     # (2026-11-26: a bold figure's prop never fills in its icon)
        out += (f'<g class="rk-prop" transform="translate({x - 9:.1f} {y - 9:.1f}) scale(0.75)" style="stroke:{lit_col};stroke-width:{pw:.2f}">'
                f'{body}</g>')
    return out


def neon_figure(ctx, t0, dur, pose="stand", label="", n=1, highlight=None, prop=None, limb=None, rows=None, bg=None, times=None,
                exit="fade", hold=0, look=None, backdrop="auto", stroke="regular", label_at="under"):
    """NEON FIGURES: glowing outline figures / pictograms drawn on stroke by stroke in the style's neon - a pose (stand, walk, run,
    point, cheer, phone, think, sit, shrug, hit), a label under it (who, 1-3 words), a prop in a hand (phone, bag, case, ball, sign,
    money), a lit limb (limb = "leg" / "arm" lights ONE - its right one -, "leg_l" / "leg_r" / "arm_l" / "arm_r" that one, "legs" /
    "arms" both, or "head" / "body"); n = a row of n figures with one lit (highlight = its index: "1 in 10");
    rows = [["<STAT>", <0-100>], ...] stat bars beside it that fill on their words. Its floor glow sits under its feet, its label just
    under them; stroke "regular" | "bold" | "thin" (its outline) and label_at "under" | "above" (over its head; a row: over the row)
    are the style's own look, filed by the reap (2026-11-26, Fix 8)."""
    _need_open("neon_figure")
    lk = look or DEFAULT_LOOK
    acc, acc2, light = lk["accent"], lk["accent2"], lk["light"]
    ps = str(pose or "stand").strip().lower()
    if ps not in POSES:
        _say(f"[reapkit] neon_figure: no pose {ps!r} ({', '.join(POSES)}) - it stands")
        ps = "stand"
    if prop and str(prop).lower() not in PROPS:
        _say(f"[reapkit] neon_figure: no prop {prop!r} ({', '.join(PROPS)}) - left out")
    prop = str(prop).lower() if prop else None
    lm = str(limb or "").strip().lower().replace("-", "_").replace(" ", "_")
    if lm and lm not in _LIMBS:                     # (2026-11-26, Fix 8: said like a pose - never lit by a piece of its name)
        _say(f"[reapkit] neon_figure: no limb {limb!r} ({', '.join(_LIMBS)}) - nothing lit")
    lights = _LIMBS.get(lm) or set()
    sk = str(stroke or "regular").strip().lower()
    if sk not in _STROKES:
        _say(f"[reapkit] neon_figure: no stroke {stroke!r} ({', '.join(_STROKES)}) - regular")
        sk = "regular"
    sw1, swn = _STROKES[sk]                         # (its outline: one figure / a figure of a row)
    la = str(label_at or "under").strip().lower()
    if la not in ("under", "above"):
        _say(f"[reapkit] neon_figure: no label place {label_at!r} (under, above) - under")
    above = la == "above"
    P = POSES[ps]                                   # (in its own 100 x 200 units: its lowest foot, and its top - its head's, a hand
    foot = max(P["leg_l"][1][1], P["leg_r"][1][1])  #  held up, the prop in that hand)
    tops = [P["head"][1] - 13] + [y for a_ in ("arm_l", "arm_r") for _x, y in P[a_]]
    if prop in PROPS:
        tops.append(P["arm_r" if PROPS[prop][1] == "hand_r" else "arm_l"][1][1] - 9)
    top_u = min(tops)
    try:
        n = max(1, min(12, int(n or 1)))
    except (TypeError, ValueError):
        n = 1
    hi_ = int(highlight) if isinstance(highlight, (int, float)) and not isinstance(highlight, bool) and 0 <= int(highlight) < n else \
        (0 if n > 1 else None)
    st = []
    for it in _list(rows):
        if isinstance(it, (list, tuple)) and len(it) >= 2 and _num(it[1]) is not None:
            st.append((str(it[0]), max(0.0, min(100.0, _num(it[1])))))
    st = st[:4]
    glow = lambda c, a=1.0: f"filter:drop-shadow(0 0 4px {_rgba(c, a)}) drop-shadow(0 0 16px {_rgba(c, .75 * a)})"
    figs = ""
    if n == 1:
        fw, fh = 300, 600
        fx = 560 if st else (W - fw) // 2
        fy = 170
        s_, _ox, oy_ = _meet(fw, fh)                # (2026-11-26, Fix 8: the floor glow on the line of its feet - it sat ~85 px under
        feet = fy + oy_ + (foot + 10) * s_          #  them -, its label just under them)
        figs = (f'<svg class="rk-fig" viewBox="-10 -10 120 220" width="{fw}" height="{fh}" style="position:absolute;left:{fx}px;top:{fy}px;'
                f'overflow:visible;fill:none;stroke-width:{sw1:g};stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;'
                f'{glow(acc)}">{_figure_svg(ps, acc, lights, acc2, prop, sw1)}</svg>'
                f'<div class="rk-floor" style="position:absolute;left:{fx - 60}px;top:{feet - 13:.0f}px;width:{fw + 120}px;height:26px;'
                f'border-radius:50%;background:radial-gradient(ellipse,{_rgba(acc, .45)} 0,{_rgba(acc, 0)} 70%)"></div>')
        lab_x, lab_w = fx - 200, fw + 400           # ("above": its bottom 24 px over its top)
        lab_y = (fy + oy_ + (top_u - sw1 / 2 + 10) * s_ - 24 - 54) if above else feet + 30
    else:
        fh = 420 if n <= 5 else 300 if n <= 8 else 230
        fw = fh // 2
        gap = max(10, min(60, (1700 - n * fw) // max(n - 1, 1)))
        tot = n * fw + (n - 1) * gap
        x0, fy = (W - tot) // 2, 300 if n <= 5 else 360
        for k in range(n):
            lit = k == hi_
            c = acc2 if lit else acc
            figs += (f'<svg class="rk-fig{" lit" if lit else ""}" viewBox="-10 -10 120 220" width="{fw}" height="{fh}" '
                     f'style="position:absolute;left:{x0 + k * (fw + gap)}px;top:{fy}px;overflow:visible;fill:none;'
                     f'stroke-width:{swn:g};stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;opacity:{1 if lit else .62};'
                     f'{glow(c, 1 if lit else .6)}">{_figure_svg(ps, c, None, c, prop if lit else None, swn)}</svg>')
        s_, _ox, oy_ = _meet(fw, fh)                # (2026-11-26: a row's label just under its feet too - "above": over its heads)
        lab_x, lab_w = 0, W
        lab_y = (fy + oy_ + (top_u - swn / 2 + 10) * s_ - 24 - 54) if above else fy + oy_ + (foot + 10) * s_ + 30
    lab = (f'<div class="rk-flab" style="position:absolute;left:{lab_x}px;width:{lab_w}px;top:{lab_y:.0f}px;text-align:center;'
           f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:54px;line-height:1;color:{light};letter-spacing:.03em;'
           f'text-shadow:0 0 22px {_rgba(acc, .6)};opacity:0">{_esc(label)}</div>' if str(label or "").strip() else "")
    stats = ""
    if st:
        stats = '<div class="rk-stats" style="position:absolute;left:960px;top:330px;width:760px">' + "".join(
            f'<div class="rk-stat" style="position:relative;height:96px;margin-bottom:26px;opacity:0">'
            f'<div style="font-family:{_ff(lk, "text")};font-weight:800;font-size:30px;letter-spacing:.12em;color:{light}">{_esc(name)}'
            f'<span style="float:right;color:{acc}">{_esc(_fmt(v))}</span></div>'
            f'<div style="position:absolute;left:0;right:0;top:50px;height:22px;border-radius:11px;background:{_rgba(light, .12)};'
            f'border:2px solid {_rgba(acc, .45)}"><i class="rk-fill" style="position:absolute;left:0;top:0;bottom:0;width:{v:.1f}%;'
            f'border-radius:11px;background:{acc};box-shadow:0 0 18px {_rgba(acc, .8)};transform-origin:0 50%;transform:scaleX(0)"></i>'
            f'</div></div>' for name, v in st) + '</div>'
    d_own = _own_dur(hold, t0, dur)
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(f'<div class="rk-crowd" style="position:absolute;inset:0">{figs}</div>{lab}{stats}', t0, dur, 13, cls="rk-park",
                   style="transform-origin:0 0")
    _card_frame(ctx)
    a = t0 + 0.12
    for k in range(n):                              # (each figure by itself: a crowd of 8 is drawn in ~1 s, not 96 strokes in a row)
        ctx.js.append(f'tl.fromTo("#{pid} .rk-fig:nth-of-type({k + 1}) .rk-limb",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.42,'
                      f'stagger:{0.05 if n == 1 else 0.02},ease:"power2.out"}},{a + k * (0.0 if n == 1 else min(0.09, 0.8 / n)):.3f});')
    if prop in PROPS:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-prop",{{opacity:0,scale:0.4}},{{opacity:1,scale:0.75,duration:0.3,ease:"back.out(2)"}},'
                      f'{a + 0.55:.3f});')
    if lab:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-flab",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.35,ease:"power3.out"}},{a + 0.45:.3f});')
    reps = max(0, int((dur - 1.4) / 1.2))
    if reps:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-crowd",{{y:0}},{{y:-8,duration:0.6,repeat:{reps},yoyo:true,ease:"sine.inOut"}},{a + 0.9:.3f});')
    first = a + 0.7
    starts = [max(first, _times(times, k, first + 0.4 * k)) for k in range(len(st))]
    for k in range(len(st)):
        ctx.js.append(f'tl.fromTo("#{pid} .rk-stat:nth-of-type({k + 1})",{{opacity:0,x:30}},{{opacity:1,x:0,duration:0.3,ease:"power3.out"}},'
                      f'{starts[k]:.3f});'
                      f'tl.fromTo("#{pid} .rk-stat:nth-of-type({k + 1}) .rk-fill",{{scaleX:0}},{{scaleX:1,duration:0.7,ease:"power3.out"}},'
                      f'{starts[k] + 0.12:.3f});')
    by = min(150, round(lab_y) - 8) if lab and n == 1 else 150   # (2026-11-26: a label over its head stays in the box it parks)
    box = [0, 120, W, 880] if n > 1 else ([fx - 40, by, (1740 - (fx - 40)) if st else fw + 80, 870 - by])
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", box, back)


# ================================================================================================ the icon set + icon tiles
KIT_ICONS = {   # the kit's own line icons (24 x 24 grid, round caps) - on top of the studio's (clipicons + clipper13_icons)
    "car": '<path d="M3.5 15.5v-3l2-5a2 2 0 0 1 1.9-1.4h9.2a2 2 0 0 1 1.9 1.4l2 5v3"/><path d="M2.5 15.5h19v3h-19z"/>'
           '<circle cx="7" cy="18.8" r="1.7"/><circle cx="17" cy="18.8" r="1.7"/><path d="M5.6 12.2h12.8"/>',
    "pin": '<path d="M12 21.5s-6.5-6.2-6.5-11.5a6.5 6.5 0 0 1 13 0c0 5.3-6.5 11.5-6.5 11.5z"/><circle cx="12" cy="10" r="2.5"/>',
    "map": '<path d="M3 6.5l6-2.5 6 2.5 6-2.5v13.5l-6 2.5-6-2.5-6 2.5z"/><path d="M9 4v13.5M15 6.5V20"/>',
    "police": '<path d="M12 2.5l7.5 3v5.5c0 4.8-3.2 8.8-7.5 10.5C7.7 19.8 4.5 15.8 4.5 11V5.5z"/>'
              '<path d="M12 8l1.3 2.6 2.9.4-2.1 2 .5 2.9L12 14.5l-2.6 1.4.5-2.9-2.1-2 2.9-.4z"/>',
    "siren": '<path d="M6 17v-5a6 6 0 0 1 12 0v5"/><path d="M4 17h16v3H4zM12 2.5V4M4.2 5.2l1.1 1.1M19.8 5.2l-1.1 1.1M2 11h1.5M20.5 11H22"/>',
    "crown": '<path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 10H5z"/><path d="M5 21h14"/>',
    "plane": '<path d="M21 15.5l-8-4.5V5a1.5 1.5 0 0 0-3 0v6l-8 4.5v2l8-2.5V19l-2.5 2v1.5L11 21.5l3.5 1V21L12 19v-4l9 2.5z"/>',
    "ship": '<path d="M3 15.5l2 5h14l2-5z"/><path d="M6 15.5V10h12v5.5M9 10V6.5h6V10M12 3v3.5"/>',
    "warning": '<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
    "cross": '<circle cx="12" cy="12" r="9"/><path d="M8.5 8.5l7 7M15.5 8.5l-7 7"/>',
    "eye": '<path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
    "key": '<circle cx="7.5" cy="14.5" r="4"/><path d="M10.5 11.5L20 2M16 6l2.5 2.5M18.5 3.5L21 6"/>',
    "gamepad": '<path d="M6.5 8h11a4 4 0 0 1 3.9 4.9l-1 4.3a2.4 2.4 0 0 1-4.1 1L14 15.5h-4l-2.3 2.7a2.4 2.4 0 0 1-4.1-1l-1-4.3A4 4 0 0 1 6.5 8z"/>'
               '<path d="M7.5 11v3M6 12.5h3"/><circle cx="16" cy="11.5" r=".6"/><circle cx="17.5" cy="13.5" r=".6"/>',
    "cart": '<path d="M2.5 3.5h3l2.4 11.5h10.6l2-8H6.8"/><circle cx="9.5" cy="19.5" r="1.5"/><circle cx="17" cy="19.5" r="1.5"/>',
    "shield": '<path d="M12 2.5l7.5 3v5.5c0 4.8-3.2 8.8-7.5 10.5C7.7 19.8 4.5 15.8 4.5 11V5.5z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "moto": '<circle cx="5.5" cy="16.5" r="3"/><circle cx="18.5" cy="16.5" r="3"/><path d="M5.5 16.5l4-6h5l4 6M9.5 10.5L8 7.5H5.5M14.5 10.5l1-3h3"/>',
}
ALIASES = {"cash": "money", "dollars": "dollar", "house": "home", "person": "person", "people": "people", "cop": "police", "cops": "police",
           "badge": "police", "location": "pin", "marker": "pin", "vehicle": "car", "boat": "ship", "airplane": "plane", "jet": "plane",
           "alert": "warning", "danger": "warning", "no": "cross", "x": "cross", "controller": "gamepad", "game": "gamepad",
           "shop": "cart", "store": "cart", "motorbike": "moto", "bike": "moto", "time": "clock", "calendar": "calendar",
           "winner": "trophy", "king": "crown", "fire": "flame", "idea": "bolt", "lock": "lock", "secure": "shield"}
_ICONS = {}


def icons():
    """the whole icon set: the studio's own line icons (studio/clipicons.py, studio/clipper13_icons.py) + the kit's (KIT_ICONS)"""
    if not _ICONS:
        try:
            from studio import clipicons as A
            _ICONS.update(A.ICONS)
        except Exception:                           # noqa: BLE001
            pass
        try:
            from studio import clipper13_icons as B
            _ICONS.update(B.ICONS)
        except Exception:                           # noqa: BLE001
            pass
        _ICONS.update(KIT_ICONS)
    return _ICONS


def icon_names():
    return sorted(icons())


def _icon(name):
    n = re.sub(r"[^a-z0-9_]", "", str(name or "").strip().lower().replace(" ", "_").replace("-", "_"))
    n = n if n in icons() else ALIASES.get(n, n)
    return n if n in icons() else None


def icon_tiles(ctx, t0, dur, items, title="", tiles="neon", bg=None, times=None, exit="fade", hold=0, look=None, backdrop="auto",
               layout="row", side="left"):
    """THE THEMED ICON SET as tiles: items = [{"icon": "<icon>", "label": "<the words the narrator says for it>"}, ...] (1-6; each pops
    on its label's words in a video - never on the icon's own name, rarely said -, its line art drawing on; ["<icon>", "<label>"] and a
    bare "<icon>" are read too) in the style's look - tiles "neon" (dark tile, glowing line icon), "solid" (a tile in the style's
    colour), "line" (the icon alone). Icons: car, pin, map, police, siren, money, dollar, phone, home, people, person, clock,
    calendar, star, trophy, crown, plane, ship, warning, cross, check, eye, key, lock, shield, gamepad, cart, chart, globe, flame,
    bolt, target, search ... (icon_names() lists them all). A long label takes a smaller size (2 rows at most), never over its
    neighbour's. layout "list" (2026-11-26): ONE side panel instead of the row - side "left" / "right" -, a row per item (its icon
    in a tile of the look + its label, on its words), the device's backdrop on the frame's other side (_icon_list)."""
    _need_open("icon_tiles")
    lk = look or DEFAULT_LOOK
    acc, light, dark = lk["accent"], lk["light"], lk["dark"]
    its = []
    for i, it in enumerate(_list(items)):
        if isinstance(it, dict):                    # (2026-11-16 review, group 2: the planner line's form - hf_build times a dict item by its
            name, lab = it.get("icon") or it.get("name"), it.get("label") or it.get("text") or ""   # label / at_word, never its icon name)
        elif isinstance(it, (list, tuple)) and it:
            name, lab = it[0], (it[1] if len(it) > 1 else "")
        else:
            name, lab = it, ""
        nm = _icon(name)
        if nm is None:
            _say(f"[reapkit] icon_tiles: no icon {name!r} in the set ({len(icons())} icons: car, pin, money, police, phone ...) - left out")
            continue
        its.append((nm, str(lab or ""), i))         # (i: its place in the plan's list - its `times` entry, also after one is left out)
    its = its[:6]
    if not its:
        raise ValueError("icon_tiles: none of its icons is in the set - the shot keeps its footage")
    look_ = str(tiles or "neon").strip().lower()
    look_ = look_ if look_ in ("neon", "solid", "line") else "neon"
    n = len(its)
    if str(layout or "row").strip().lower() == "list":  # 2026-11-26 (Fix 10b): ONE side panel, a row per item - _icon_list
        return _icon_list(ctx, t0, dur, its, title, look_, side, bg, times, exit, hold, lk, backdrop)
    ts = 260 if n <= 3 else 220 if n <= 4 else 190
    gap = 70 if n <= 4 else 50
    tot = n * ts + (n - 1) * gap
    x0, y0 = (W - tot) // 2, 400 if str(title or "").strip() else 360
    # 2026-11-16 review (group 2): a 3-word label at 40 px ran over its neighbour's - each label in the room up to the next tile's,
    # one size for all of them: one row from 40 px down to 26, else 2 rows
    lbw = min(ts + 80, ts + gap - 12)
    labs_ = [lab for _n, lab, _i in its if lab.strip()]
    got = [_fit(ctx, x, 40, lbw, lk["display"], lk["dw"], rows=1, lo=26) for x in labs_]
    lrows = 1 if all(f for _s, _r, f in got) else 2
    if lrows == 2:
        got = [_fit(ctx, x, 34, lbw, lk["display"], lk["dw"], rows=2, lo=18) for x in labs_]
    lsz = min([s for s, _r, _f in got] or [40])
    out = ""
    for k, (nm, lab, _i) in enumerate(its):
        if look_ == "solid":
            tile_css, stroke, filt = f"background:{acc};border-radius:30px;box-shadow:0 14px 40px rgba(0,0,0,.4)", _on(acc, lk), ""
        elif look_ == "line":
            tile_css, stroke, filt = "background:none", light, f"filter:drop-shadow(0 0 6px {_rgba(light, .45)})"
        else:
            tile_css = (f"background:{_rgba(dark, .86)};border:2px solid {_rgba(acc, .55)};border-radius:30px;"
                        f"box-shadow:0 0 30px {_rgba(acc, .25)},inset 0 0 24px {_rgba(acc, .12)}")
            stroke, filt = acc, f"filter:drop-shadow(0 0 5px {_rgba(acc, .95)}) drop-shadow(0 0 16px {_rgba(acc, .6)})"
        body = re.sub(r"<(path|circle|rect|ellipse|line|polyline|polygon)\b", r'<\1 pathLength="1"', icons()[nm])
        out += (f'<div class="rk-tile {look_}" style="position:absolute;left:{x0 + k * (ts + gap)}px;top:{y0}px;width:{ts}px;height:{ts}px;'
                f'{tile_css};opacity:0"><svg viewBox="0 0 24 24" width="{int(ts * 0.56)}" height="{int(ts * 0.56)}" style="position:absolute;'
                f'left:{ts * 0.22:.0f}px;top:{ts * 0.22:.0f}px;overflow:visible;fill:none;stroke:{stroke};stroke-width:1.7;'
                f'stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;{filt}">{body}</svg>'
                + (f'<b{_dir(lab)} style="position:absolute;left:{(ts - lbw) / 2:.0f}px;width:{lbw:.0f}px;top:{ts + 22}px;text-align:center;'
                   f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{lsz}px;line-height:1.05;color:{light};'
                   f'{"white-space:nowrap" if lrows == 1 else _clamp(2)}">{_esc(lab)}</b>'
                   + (f'<i style="position:absolute;left:{ts / 2 - 30:.0f}px;top:{ts + 22 + lrows * lsz * 1.05 + 12:.0f}px;width:60px;'
                      f'height:4px;background:{acc}"></i>' if look_ == "line" else "") if lab else "") + '</div>')
    head = ""
    if str(title or "").strip():                    # (one row from 72 px down to 48, else 2 rows - still above the tiles)
        hsz, hrows, fits = _fit(ctx, title, 72, W - 160, lk["display"], lk["dw"], rows=1, lo=48)
        if not fits:
            hsz, hrows, _f = _fit(ctx, title, 60, W - 160, lk["display"], lk["dw"], rows=2, lo=36)
        htop = y0 - 150 if hrows <= 1 else y0 - 70 - 2 * hsz * 1.1
        head = (f'<div class="rk-ititle"{_dir(title)} style="position:absolute;left:80px;width:{W - 160}px;top:{htop:.0f}px;text-align:center;'
                f'font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{hsz}px;{"" if hrows <= 1 else "line-height:1.1;" + _clamp(2) + ";"}'
                f'color:{light};text-shadow:0 0 24px {_rgba(acc, .5)};opacity:0">{_esc(title)}</div>')
    d_own = _own_dur(hold, t0, dur)
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(f'{head}<div class="rk-iconrow" style="position:absolute;inset:0">{out}</div>', t0, dur, 13, cls="rk-park",
                   style="transform-origin:0 0")
    _card_frame(ctx)
    a = t0 + 0.12
    if head:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-ititle",{{opacity:0,y:-20}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{a:.3f});')
    first = a + 0.2
    starts = [max(first, _times(times, i_, first + 0.22 * k)) for k, (_n, _l, i_) in enumerate(its)]
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{pid} .rk-tile:nth-of-type({k + 1})",{{opacity:0,y:40,scale:0.7}},{{opacity:1,y:0,scale:1,duration:0.45,'
                      f'ease:"back.out(1.7)"}},{starts[k]:.3f});'
                      f'tl.fromTo("#{pid} .rk-tile:nth-of-type({k + 1}) svg *",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.6,'
                      f'ease:"power2.out"}},{starts[k] + 0.12:.3f});')
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", [x0 - 40, y0 - (170 if head else 30), tot + 80, ts + (250 if head else 140)], back)


def _icon_list(ctx, t0, dur, its, title, look_, side, bg, times, exit, hold, lk, backdrop):
    """(2026-11-26, Fix 10b) icon_tiles' layout "list": ONE side panel - side "left" / "right": 760 px wide at x 80 or W - 840,
    vertically centred, as high as its rows - in the tile look (neon: the dark glass with an accent rim; solid: the style's
    colour; line: no fill, a light rule), its title at its top, then a row per item (ONE <div class="rk-irow"> each in .rk-irows,
    so .rk-irow:nth-of-type(k) is row k): its icon in a 96 px tile of the look, drawn on as the tiles' are, + its label (the
    display font, one size for all rows, 2 rows at most, a right-to-left one from its right), sliding in from the panel's side on
    its words (its = icon_tiles' kept items, each with its place in the plan's list: its `times` entry). The frame's other side
    shows the device's backdrop; it parks as the panel (its box)"""
    acc, light, dark = lk["accent"], lk["light"], lk["dark"]
    n, right = len(its), str(side or "left").strip().lower() == "right"
    pw, pad, ts, gl = 760, 40, 96, 28               # (the panel's width, its padding, an icon's tile, tile to label)
    gap, tw = (28 if n <= 4 else 18), pw - 2 * pad - ts - gl
    rw, isz, ioff = pw - 2 * pad, int(ts * 0.56), round(ts * 0.22)   # (a row's width; the icon's size and place in its tile)
    px = W - 80 - pw if right else 80
    if look_ == "solid":
        ink = _on(acc, lk)
        pan = f"background:{acc};border-radius:30px;box-shadow:0 24px 60px rgba(0,0,0,.45)"
        tile, stroke, filt = f"background:{_rgba(dark, .2)};border-radius:22px", ink, ""
    elif look_ == "line":
        ink = light
        pan = f"background:none;border-left:3px solid {_rgba(light, .5)}"
        tile, stroke, filt = "background:none", light, f"filter:drop-shadow(0 0 6px {_rgba(light, .45)})"
    else:
        ink = light
        pan = (f"background:{_rgba(dark, .88)};border:2px solid {_rgba(acc, .55)};border-radius:30px;"
               f"box-shadow:0 0 40px {_rgba(acc, .25)},inset 0 0 30px {_rgba(acc, .1)}")
        tile = (f"background:{_rgba(dark, .9)};border:2px solid {_rgba(acc, .55)};border-radius:22px;"
                f"box-shadow:0 0 22px {_rgba(acc, .25)},inset 0 0 18px {_rgba(acc, .12)}")
        stroke, filt = acc, f"filter:drop-shadow(0 0 5px {_rgba(acc, .95)}) drop-shadow(0 0 14px {_rgba(acc, .6)})"
    head, hh = "", 0
    if str(title or "").strip():                    # (at the panel's top: one row from 56 px down to 40, else 2 rows)
        hsz, hrows, fits = _fit(ctx, title, 56, rw, lk["display"], lk["dw"], rows=1, lo=40)
        if not fits:
            hsz, hrows, _f = _fit(ctx, title, 48, rw, lk["display"], lk["dw"], rows=2, lo=30)
        hh = int(math.ceil(hrows * hsz * 1.1))
        glow = "" if look_ == "solid" else f"text-shadow:0 0 24px {_rgba(acc, .5)};"
        head = (f'<div class="rk-ititle"{_dir(title)} style="position:absolute;left:{pad}px;width:{rw}px;top:{pad}px;'
                f'text-align:start;font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{hsz}px;line-height:1.1;'
                f'{"white-space:nowrap" if hrows <= 1 else _clamp(2)};color:{ink};{glow}opacity:0">{_esc(title)}</div>')
    labs_ = [lab for _n, lab, _i in its if lab.strip()]   # (one size for all rows: one row from 40 px down to 28, else 2 rows)
    got = [_fit(ctx, x, 40, tw, lk["display"], lk["dw"], rows=1, lo=28) for x in labs_]
    if not all(f for _s, _r, f in got):
        got = [_fit(ctx, x, 36, tw, lk["display"], lk["dw"], rows=2, lo=20) for x in labs_]
    lsz = min([s for s, _r, _f in got] or [40])
    y_r = pad + (hh + 26 if head else 0)            # (the first row's top in the panel)
    ph = y_r + n * ts + (n - 1) * gap + pad
    py = (H - ph) // 2
    rows = ""
    for k, (nm, lab, _i) in enumerate(its):
        body = re.sub(r"<(path|circle|rect|ellipse|line|polyline|polygon)\b", r'<\1 pathLength="1"', icons()[nm])
        rows += (f'<div class="rk-irow" style="position:absolute;left:{pad}px;top:{y_r + k * (ts + gap)}px;width:{rw}px;'
                 f'height:{ts}px;opacity:0"><div class="rk-itile {look_}" style="position:absolute;left:0;top:0;width:{ts}px;'
                 f'height:{ts}px;{tile}"><svg viewBox="0 0 24 24" width="{isz}" height="{isz}" style="position:absolute;'
                 f'left:{ioff}px;top:{ioff}px;overflow:visible;fill:none;stroke:{stroke};stroke-width:1.7;stroke-linecap:round;'
                 f'stroke-linejoin:round;stroke-dasharray:1;{filt}">{body}</svg></div>'
                 + (f'<b class="rk-ilab"{_dir(lab)} style="position:absolute;left:{ts + gl}px;width:{tw}px;top:50%;'
                    f'transform:translateY(-50%);text-align:start;font-family:{_ff(lk)};font-weight:{lk["dw"]};font-size:{lsz}px;'
                    f'line-height:1.05;color:{ink};{_clamp(2)}">{_esc(lab)}</b>' if lab.strip() else "") + '</div>')
    d_own = _own_dur(hold, t0, dur)
    back = _backdrop(ctx, t0, d_own, bg, lk, how=backdrop)
    pid = ctx.clip(f'<div class="rk-ilist {look_}" style="position:absolute;left:{px}px;top:{py}px;width:{pw}px;height:{ph}px;'
                   f'{pan};opacity:0">{head}<div class="rk-irows" style="position:absolute;inset:0">{rows}</div></div>',
                   t0, dur, 13, cls="rk-park", style="transform-origin:0 0")
    _card_frame(ctx)
    a, dx = t0 + 0.12, (40 if right else -40)       # (in from its side: the panel 60 px, each row 40 px)
    ctx.js.append(f'tl.fromTo("#{pid} .rk-ilist",{{opacity:0,x:{dx * 3 // 2}}},{{opacity:1,x:0,duration:0.45,'
                  f'ease:"power3.out"}},{a:.3f});')
    if head:
        ctx.js.append(f'tl.fromTo("#{pid} .rk-ititle",{{opacity:0,y:-16}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},'
                      f'{a + 0.12:.3f});')
    first = a + 0.2
    starts = [max(first, _times(times, i_, first + 0.22 * k)) for k, (_n, _l, i_) in enumerate(its)]
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{pid} .rk-irow:nth-of-type({k + 1})",{{opacity:0,x:{dx}}},{{opacity:1,x:0,duration:0.45,'
                      f'ease:"power3.out"}},{starts[k]:.3f});'
                      f'tl.fromTo("#{pid} .rk-irow:nth-of-type({k + 1}) svg *",{{strokeDashoffset:1}},{{strokeDashoffset:0,'
                      f'duration:0.6,ease:"power2.out"}},{starts[k] + 0.12:.3f});')
    _outro(ctx, t0, dur, hold, exit, f"#{pid}", [px, py, pw, ph], back)


# ================================================================================================ the devices (what the reap files)
DEVICES = {
    "track_ring": {"fn": track_ring, "cam": True, "hold": False, "list": None,
                   "what": "a glowing ring that follows a face / a person / a car through the shot (a label pill riding on it)",
                   "words": "ring rings circle circled halo face faces head follow follows following track tracks tracking tracked lock "
                            "locked subject person people target highlight name",
                   "line": '{{"type":"{w}","subject":"face","label":"<the person\'s name, 1-3 words>"}} a ring that follows the face of '
                           'the person the line names, on their own footage (subject "person" / "car" too)'},
    "track_bracket": {"fn": track_bracket, "cam": True, "hold": False, "list": None,
                      "what": "scan brackets (a reticle, an X target) locked onto a car / a person / a face, following it",
                      "words": "bracket brackets corner corners scan scanner reticle crosshair crosshairs target x lock locked car cars "
                               "vehicle object follow follows following track tracking box frame hud marker markers",
                      "line": '{{"type":"{w}","subject":"car","label":"<2-3 words: what it is>"}} scan brackets that lock onto the car '
                              '(person / face) the line names and follow it'},
    "track_spot": {"fn": track_spot, "cam": True, "hold": False, "list": None,
                   "what": "a spotlight: the frame dims around a disc of light that follows the subject",
                   "words": "spotlight spotlights spot light dim dims darken darkens focus vignette disc subject follow follows "
                            "following track person face highlight",
                   "line": '{{"type":"{w}","subject":"person"}} the frame dims around the person (face / car) the line points at, the '
                           'light following them'},
    "line_chart": {"fn": line_chart, "cam": False, "hold": True, "list": "points",
                   "what": "a line chart that draws itself point by point, a value on each point - or a column per point (bars)",
                   "words": "line chart charts graph graphs curve trend trends rise rises fall growth plot points data over time "
                            "draws drawing evolution numbers column columns histogram",
                   "line": '{{"type":"{w}","title":"<what it measures, 2-4 words>","points":[["<label>",<number>],["<label>",<number>]],'
                           '"unit":"<unit>","marker":["<a point\'s label>","<2-3 words: what happened there>"]}} a trend the '
                           'narrator gives in numbers (2-8 points, ONLY numbers said; the marker only when the line names that '
                           'moment)'},
    "gantt": {"fn": gantt, "cam": False, "hold": True, "list": "rows",
              "what": "Gantt / timeline bars that grow from their start on a time axis, a cursor sliding to now "
                      "(its year, or the word the line says)",
              "words": "gantt timeline timelines bars bar schedule duration durations period periods years span spans from to "
                       "roadmap history rows cursor now era eras window release",
              "line": '{{"type":"{w}","title":"<2-4 words>","rows":[["<what>",<start year>,<end year>],["<what>",<start>,<end>]],'
                      '"now":<year>,"cursor":"<the word the line says for that moment - NOW / TODAY - only when it says it>"}}'
                      ' spans of time the line gives (eras, release windows, how long each took)'},
    "paper_card": {"fn": paper_card, "cam": False, "hold": True, "list": "lines",
                   "what": "a paper card on a paper texture that drops / slides in with a shadow, its lines typed, a stamp",
                   "words": "paper card cards document documents file files report memo note page letter dossier case stamp stamped "
                            "texture sheet print evidence form record",
                   # (2026-11-16 review, group 2: "stamp_text", never "stamp" - the planners take every whole word of a style's notes
                   #  that is a template on studio.motion for one of the style's own: Movie Explainer's red `stamp` came with it)
                   "line": '{{"type":"{w}","kicker":"<1-2 words>","title":"<2-5 words>","lines":["<a fact said>","<a fact said>"],'
                           '"stamp_text":"<1 word>"}} a document, a report or a file the line quotes',
                   # (2026-11-26, Fix 10a: a pick filed with layout "portrait" - _line - shows its FIELDS instead of the card's facts)
                   "portrait": '{{"type":"{w}","kicker":"<1-2 words>","title":"<2-5 words>",'
                               '"lines":[["<FIELD>","<what the line says>"],["<FIELD>","<what it says>"]],"stamp_text":"<1 word>"}} '
                               'a document with fields the line reads out (an ID, a profile, a record: 2-6 fields, each its label and '
                               'what the line says for it)'},
    "park": {"fn": None, "cam": False, "hold": True, "list": None,
             "what": "one of the style's own cards / panels / counters that, instead of leaving, shrinks into a corner and stays",
             "words": "park parks parked parking corner corners shrink shrinks minimize minimise reminder stays stay dock docked pip "
                      "tuck small keeps top left right exit",
             "line": None},
    "neon_figure": {"fn": neon_figure, "cam": False, "hold": True, "list": "rows",
                    "what": "glowing outline figures / pictograms (poses, a row of n with one lit, a prop, stat rows)",
                    "words": "neon figure figures person people pictogram pictograms silhouette silhouettes outline outlines glow "
                             "glowing stick man woman body pose poses crowd isotype character characters",
                    "line": '{{"type":"{w}","pose":"<stand|walk|run|point|cheer|phone|think|sit|shrug|hit>","label":"<who, 1-3 words>"}}'
                            ' a person the line talks about ("n":10,"highlight":0 = 1 in 10; "rows":[["<STAT>",<0-100>]])'},
    "icon_tiles": {"fn": icon_tiles, "cam": False, "hold": True, "list": "items",
                   "what": "the themed icon set as tiles in the style's look, each on its word",
                   "words": "icon icons tile tiles symbol symbols pictogram pictograms line art neon glyph glyphs badge badges row set "
                            "outline",
                   # (2026-11-16 review, group 2: every item with the words said for it - a bare icon's name ('car', 'pin') is rarely
                   #  said, and one item not said puts the whole row on its own pace; a dict item is timed by its label only)
                   "line": '{{"type":"{w}","items":[{{"icon":"<icon>","label":"<1-3 words the narrator says for it>"}},'
                           '{{"icon":"<icon>","label":"<its words>"}}]}} 2-5 things the line lists, each on its own words (icons: car, '
                           'pin, money, police, phone, home, people, clock, trophy ...)'},
}
_SKIP_P = ("ctx", "t0", "dur", "look", "cam")       # never a planner's parameter (the renderer / the kit fill them)


def _picks(kit):
    k = kit if isinstance(kit, dict) else {}
    seen, out = set(), []
    for p in k.get("picks") or []:
        if isinstance(p, dict) and p.get("w") and p.get("device") and p["w"] not in seen:
            seen.add(p["w"])
            out.append(dict(p))
    return out


def _sig(fn, args, extra=()):
    """the wrapper's signature: (ctx, t0, dur) + the device's own parameters (its pick's args as their defaults), keyword only"""
    P = inspect.Parameter
    head = [P("ctx", P.POSITIONAL_OR_KEYWORD), P("t0", P.POSITIONAL_OR_KEYWORD), P("dur", P.POSITIONAL_OR_KEYWORD)]
    rest = []
    for q in list(inspect.signature(fn).parameters.values())[3:]:
        if q.name in _SKIP_P or q.kind in (q.VAR_POSITIONAL, q.VAR_KEYWORD):
            continue
        d = args[q.name] if q.name in args else q.default
        rest.append(P(q.name, P.KEYWORD_ONLY, default=d))
    names = {q.name for q in rest}
    rest += [q for q in extra if q.name not in names]
    return inspect.Signature(head + rest)


def _module(sid):
    m = sys.modules.get(f"user_style_{sid}")
    if m is None:
        try:
            from studio import user_styles as U
            m = U._load(sid)
        except Exception:                           # noqa: BLE001
            m = None
    return m


def _park_target(sid, p):
    mod = _module(sid)
    f = getattr(mod, str(p.get("of") or ""), None) if mod is not None else None
    return f if callable(f) and not getattr(f, "_reap_kit", None) else None


def _park_shown(sid, p, tp):
    """(2026-11-16, the phase 2 landing review) what a parked template SHOWS that may hold a number - plan_gemini.unsaid_numbers, the
    graphics merge's "said in that shot" check: its template's own _reap_shown (a designed diagram's items); [] for any other, and
    while park is locked (it draws nothing)"""
    if not unlocked("park"):
        return []
    f = getattr(_park_target(sid, p), "_reap_shown", None)
    return f(tp) if callable(f) else []


def _footage_card(fn):
    """a template whose card shows the shot's own clip (it takes `src`: hf_build fills it with the shot's file) - that footage ends at
    its cut (hf_build's keep_own), so it can never stay as a parked reminder"""
    try:
        return "src" in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


_SIZED = re.compile(r"(?:^|;)(?:width|height):")


def _full_frame(css):
    """a declaration block that covers the whole frame: inset:0 (no other size), or left / top 0 and 100 % / 1920 x 1080"""
    s = re.sub(r"\s+", "", str(css or "").lower())
    if re.search(r"(?:^|;)inset:0(?:px)?(?:;|$)", s):
        return not re.search(r"(?:^|;)width:(?!100%|1920px)", s) and not re.search(r"(?:^|;)height:(?!100%|1080px)", s)
    return all(re.search(r"(?:^|;)" + x + r"(?:;|$)", s) for x in (r"left:0(?:px)?", r"top:0(?:px)?", r"width:(?:100%|1920px)",
                                                                   r"height:(?:100%|1080px)"))


def _attr(tag, name):
    m = re.search(r"\b" + name + r'="([^"]*)"', tag)
    return m.group(1) if m else ""


def _backdrop_el(el, css):
    """one element a template drew (a ctx.els entry) is a layer of its OWN shot, never parked: its copy of the footage (ctx.bg's
    <video>, or the <img> it wraps), a sound, ctx.dim / vignette's shade, or a layer over the whole frame with no text and no picture
    of its own - a dim, a wash, a stage (its own style, or its class's rule in the page's CSS `css`, covers the frame)"""
    e = el.lstrip()
    if e.startswith(("<video", "<audio")):
        return True
    m = re.match(r"<(\w+)\b([^>]*)>", e)
    if not m:
        return False
    cls = _attr(m.group(2), "class").split()
    if "clip" in cls and "tpl" not in cls and re.search(r'<img\b[^>]*\bclass="full"', e):
        return True                                 # (ctx.bg's picture)
    if "shade" in cls or "vig2" in cls:
        return True                                 # (ctx.dim / ctx.vignette)
    if "tpl" not in cls:
        return False
    inner = e[m.end():e.rfind("</")] if e.rstrip().endswith(">") and "</" in e else e[m.end():]
    if html.unescape(re.sub(r"<[^>]*>", " ", inner)).replace("\xa0", " ").strip() or \
            re.search(r"<(?:img|svg|video|canvas|picture|iframe|object)\b", inner, re.I):
        return False                                # (words or a picture of its own: the card)
    kids = re.findall(r"<\w+\b([^>]*)>", inner)
    if not kids:                                    # (the clip itself: .tpl covers the frame unless its own style sizes it)
        st = _attr(m.group(2), "style")
        return not _SIZED.search(re.sub(r"\s+", "", st.lower())) or _full_frame(st)
    if _full_frame(_attr(kids[0], "style")):
        return True
    from studio import animcolor as AC
    names = {"." + c for c in _attr(kids[0], "class").split()}
    return bool(names) and any(_full_frame(body) for head, body in AC.rules(css) if body
                               and any(x.strip() in names for x in head.split(",")))


def _until(el, cut):
    """an element (its first tag's data-start / data-duration) that ends at `cut` at the latest"""
    m = re.match(r"\s*<[^>]*>", el)
    tag = m.group(0) if m else ""
    ds, dd = re.search(r'data-start="([\d.]+)"', tag), re.search(r'data-duration="([\d.]+)"', tag)
    if not (ds and dd) or float(ds.group(1)) + float(dd.group(1)) <= cut + 1e-6:
        return el
    return el[:m.start()] + tag.replace(dd.group(0), f'data-duration="{max(0.04, cut - float(ds.group(1))):.3f}"', 1) + el[m.end():]


def _park_call(ctx, t0, dur, sid, p, kw):
    """the `park` device: the style's own template (pick "of") drawn as it is, its CARD wrapped in one clip that - instead of leaving
    - shrinks into the corner (pick "corner", its box "box" [x, y, w, h], parked width "size") and stays; a Hold keeps it on through
    the next plain shots (it parks as its own shot cuts). Its own shot's layers (its copy of the footage - bg -, a dim, a stage) stay
    in that shot: they leave as the card parks and end at its cut (2026-11-16 review, group 2: a title over its dimmed footage parked
    the whole dimmed frame, cut off at the cut by keep_own - a WARNING on every build). A footage card (src) never parks"""
    inner = _park_target(sid, p)
    if inner is None:
        raise ValueError(f"park: {p.get('of')!r} is no template of this style any more - the shot keeps its footage")
    if _footage_card(inner):
        raise ValueError(f"park: {p.get('of')!r} shows the shot's own clip (src), which ends at its cut - it cannot stay as a reminder "
                         f"(the shot keeps its footage)")
    hold = kw.pop("hold", "auto")
    h = _hold(hold, t0, dur)
    ps = inspect.signature(inner).parameters
    from studio import gtakit as GK
    if "hold" in ps and GK.takes_hold(inner):       # 2026-11-16 (the phase 2 landing review): the Hold only for a template drawn for
        kw["hold"] = h if h else 0                  # one - a hold that is its own number (its seconds, bug mwelel3h) stays its own:
    #                                                 `dur + float(hold)` raised TypeError and hf_build skipped the whole card
    kw = {k: v for k, v in kw.items() if k in ps or any(q.kind == q.VAR_KEYWORD for q in ps.values())}
    n0, j0 = len(ctx.els), len(ctx.js)
    inner(ctx, t0, dur, **kw)
    kids = list(ctx.els[n0:])
    if not kids:
        return
    del ctx.els[n0:]
    end = h.end if h else h.cut                     # (where the park ends: its clip's end held, else its own cut)
    # 2026-11-17 round 2 review (the verifier: the renderer's lint still flagged every held park, and an unheld one at the rr_3 cut):
    # the template it parks leaves with its OWN exit (motion.exit_fade on its own clip, inside the park clip) and the lint matches a
    # hard kill to that exact selector - the park clip's never counted. Each selector it takes out gets its own hard stop where the
    # park ends (held: its own end, where its fade ends) and, drawn past that (hf_build's 0.05 s tail), at its own end too
    for sel in _exit_sels(ctx.js[j0:]):
        for at in sorted({round(end, 3), round(max(end, t0 + dur), 3)}):
            ctx.js.append(f'tl.set({sel},{{opacity:0}},{at:.3f});')
    t_park = max((h.cut - 0.55) if h else t0 + max(1.0, min(dur - 1.0, 0.6 * dur)), t0 + 0.6)
    try:
        from studio import motion as M
        css = str((getattr(ctx, "theme", None) or {}).get("css") or "") + M.CSS
    except Exception:                               # noqa: BLE001 - (the page's own CSS only)
        css = str((getattr(ctx, "theme", None) or {}).get("css") or "")
    own = [_backdrop_el(e, css) for e in kids]
    for e, mine in zip(kids, own):
        if not mine:
            continue
        ctx.els.append(_until(e, h.cut) if h else e)                 # (to its own cut: never over the shots it spans)
        bid = _attr(e[:e.find(">") + 1], "id")
        if bid and not e.lstrip().startswith("<audio"):
            ctx.js.append(f'tl.to("#{bid}",{{opacity:0,duration:0.45,ease:"power2.inOut"}},{t_park:.3f});')   # (leaving as it parks)
            _kill(ctx, f"#{bid}", round(t_park, 3) + 0.45)                  # (2026-11-17 round 2: its hard stop where it has left)
    card = [e for e, mine in zip(kids, own) if not mine]
    if not card:
        return
    pid = ctx.clip("".join(card), t0, dur, 17, cls="rk-park", style="transform-origin:0 0")
    park_js(ctx, f"#{pid}", p.get("box") or [0, 0, W, H], t_park, p.get("corner") or "tl", p.get("size") or 320,
            margin=p.get("margin"))                 # (2026-11-17: the margin the reap measured, else 48 px)
    # 2026-11-17 round 2 (the audit of the re-reap: the parked panel still showed over the next shot's first frame, 29.20 s - its clip
    # runs hf_build's 0.05 s past the cut): the parked card is hard-killed AT its clip's end - its own cut, or the end of the last shot
    # a Hold keeps it on over
    _kill(ctx, f"#{pid}", end)


def _hold_of(fn, args, own, dev=None):
    """(2026-11-16, the phase 2 landing review fixes 2) a kit device's fn.hold_of (gtakit.asked: hf_build, stillmotion.held_text) - the
    hold of a call that gives none: "auto" when THAT call parks (its "exit" - the plan's / demo()'s -, else the pick's), so the parked
    reminder stays on over the next plain shots, as the module doc says; a call that fades: its default (it leaves at its cut - a Hold
    marked the next shots held for nothing). A hold the reap filed (--set hold=...) stays; locked: the signature's default, as before
    (2026-11-17: its own device locked - dev)"""
    ps = inspect.signature(fn).parameters
    d_hold, d_exit = ps["hold"].default, ps["exit"].default

    def hold_of(tp):
        if not unlocked(dev):
            return args.get("hold", d_hold)
        if own:
            return args["hold"]
        ex = tp.get("exit", args.get("exit", d_exit)) if isinstance(tp, dict) else args.get("exit", d_exit)
        return "auto" if _exit_mode(ex)[0] == "park" else d_hold
    return hold_of


def template(sid, kit, w):
    """theme.py: <w> = _RK.template(ID, KIT, "<w>") - the kit's device in THIS style's colours + fonts (look()); locked = it draws
    nothing (ValueError: hf_build's skip); a pick theme.py's KIT does not hold / an unknown device = the same, said"""
    p = next((x for x in _picks(kit) if x["w"] == w), None)
    spec = DEVICES.get((p or {}).get("device"))
    if p is None or spec is None:
        def stub(ctx, t0, dur, **kw):
            raise ValueError(f"{w}: not a pick of theme.py's KIT (or a kit device this studio does not have) - python -m app.reaper "
                             f"borrow {sid} --list")
        stub.__name__ = stub.__qualname__ = w
        stub.__module__ = f"user_style_{sid}"
        stub._reap_kit = (p or {}).get("device") or "?"
        stub.shot_cam = False
        stub.hold_span = False
        return stub
    dev = p["device"]
    args = {k: v for k, v in (p.get("args") or {}).items() if isinstance(k, str)}

    def wrapper(*a, **k):
        head = list(a[:3])
        for n_ in ("ctx", "t0", "dur")[len(head):]:
            head.append(k.pop(n_, None))
        for n_ in ("ctx", "t0", "dur"):
            k.pop(n_, None)
        ctx, t0, dur = head
        if not unlocked(dev):                       # (2026-11-17: per device - the followers + park may be open alone)
            raise ValueError(f"{w}: {LOCKED_MSG}")
        kw = dict(args)
        kw.update({kk: vv for kk, vv in k.items() if kk not in ("look",)})
        try:
            if dev == "park":
                return _park_call(ctx, float(t0), float(dur), sid, p, kw)
            fn = spec["fn"]
            ps = inspect.signature(fn).parameters
            kw = {kk: vv for kk, vv in kw.items() if kk in ps}
            return fn(ctx, float(t0), float(dur), look=look(sid, device=dev), **kw)
        except (OSError, ValueError):
            raise
        except Exception as e:                      # noqa: BLE001 - hf_build skips a template on OSError / ValueError only: anything
            raise ValueError(f"{w}: {type(e).__name__}: {str(e)[:200]}")   # else would stop the whole render part
    wrapper.__name__ = wrapper.__qualname__ = w
    wrapper.__module__ = f"user_style_{sid}"         # (hf_build.borrow_theme: the style's own THEME is the page's - nothing to add)
    if dev == "park":
        tgt = _park_target(sid, p)
        P = inspect.Parameter
        extra = [P("hold", P.KEYWORD_ONLY, default="auto")]
        if tgt is not None:                         # its OWN hold="auto" over the template's (2026-11-16, the phase 2 landing: _sig kept
            #                                         a template's own hold default - 0 for gh_stamp / gta_reveal_cards - so hf_build's
            #                                         span got 0: no Hold, the parked reminder ended at its own cut)
            wrapper.__signature__ = _sig(tgt, {"hold": "auto"}, extra)
            wrapper.__doc__ = (f"{(inspect.getdoc(tgt) or tgt.__name__).strip()} - then, instead of leaving, it shrinks into the "
                               f"{p.get('corner') or 'tl'} corner and stays there as a small reminder over the next shots")
            # 2026-11-16 (the phase 2 landing review): judged as the template it parks (gtakit / tplsync follow __wrapped__) with what
            # hf_build and the planners read off it - a parked designed diagram came in at its own pace (line_times below) and the
            # graphics merge never read its numbers (_reap_shown below)
            wrapper.__wrapped__ = tgt
            for at in ("hand_only", "text_params", "pic_fill", "pic_scene"):
                if hasattr(tgt, at):
                    setattr(wrapper, at, getattr(tgt, at))
        else:
            wrapper.__signature__ = inspect.Signature([P("ctx", P.POSITIONAL_OR_KEYWORD), P("t0", P.POSITIONAL_OR_KEYWORD),
                                                       P("dur", P.POSITIONAL_OR_KEYWORD)] + extra)
            wrapper.__doc__ = f"(park: its template {p.get('of')!r} is not in theme.py - it draws nothing)"
            wrapper._reap_park_late = True          # (2026-11-16, the landing review: defined further down theme.py - check_pick)
    else:
        fn = spec["fn"]
        ex = []
        if spec["hold"]:
            own = "hold" in args                    # (a hold the reap filed itself: --set hold=...)
            mode, _c = _exit_mode(args.get("exit"))
            if mode == "park" and not own:
                args["hold"] = "auto"               # (a device the reap filed to park: it stays on over the next shots by itself)
            wrapper.hold_of = _hold_of(fn, args, own, dev)   # 2026-11-16 (the landing review fixes 2): THE CALL's exit decides - a plan's
            #                                             "exit": "park:tr" on a device filed plain kept its hold 0 (gone at its cut)
        wrapper.__signature__ = _sig(fn, args, ex)
        wrapper.__doc__ = inspect.getdoc(fn)
    wrapper.shot_cam = bool(spec["cam"])            # hf_build.shot_cam: its shot's picture as the page plays it
    wrapper.hold_span = bool(spec["hold"])          # studio/gtakit.py takes_hold: a parked reminder stays on through the next cuts
    if spec["hold"]:
        wrapper.hold_after = PARK_AFTER             # ... to the end of the last plain shot it spans (span(): min(cut + after, its end))
    wrapper.line_times = bool(spec["list"])         # studio/tplsync.py takes_times: each point / row / line / item on its word
    if spec["list"]:
        wrapper.text_params = ()                    # (its lists are words / numbers, never pictures)
    if dev == "park":                               # (2026-11-16, the landing review: its template's - each item on its word when that
        from studio import tplsync as TS            #  template is drawn for it - and what it shows, for the "said in that shot" check)
        wrapper.line_times = bool(tgt is not None and TS.takes_times(tgt))
        wrapper._reap_shown = lambda tp: _park_shown(sid, p, tp)
    wrapper._reap_kit = dev
    wrapper._reap_kit_pick = p
    return wrapper


def _line(sid, p, planner):
    """one pick's planner line (indented under the kit's heading) - '' for none"""
    dev = p["device"]
    w = p["w"]
    if dev == "park":
        of = str(p.get("of") or "")
        m = re.search(r'\{\{?\s*"type"\s*:\s*"' + re.escape(of) + r'"[^\n]*', planner or "")
        own = m.group(0) if m else '{{"type":"' + of + '"}}'
        own = own.replace(f'"{of}"', f'"{w}"', 1)
        return (f"{own} - the same, then instead of leaving it parks in the {p.get('corner') or 'tl'} corner and stays as a reminder "
                f"over the next shots")
    line = DEVICES[dev]["line"].replace("{w}", w)
    args = p.get("args") or {}
    if args:
        line += " (" + ", ".join(f"{k} {json.dumps(v, ensure_ascii=False)}" for k, v in args.items()) + " by default)"
    if dev == "line_chart" and not _flag(args.get("panel"), True):     # (2026-11-26, fix 6 looks: a no-panel chart's kicker
        line = line.replace('"title":', '"kicker":"<1-3 words>","title":', 1)   # over its title - a parameter, as every key)
    if dev == "paper_card" and str((p.get("args") or {}).get("layout") or "").strip().lower() == "portrait":
        # (2026-11-26, Fix 10a: a portrait document - its FIELDS, [label, what the line says], instead of the card's facts)
        line = line.replace(DEVICES[dev]["line"].replace("{w}", w), DEVICES[dev]["portrait"].replace("{w}", w), 1)
    return line


def style(sid, st, kit):
    """theme.py: STYLE = _RK.style(ID, STYLE, KIT) - a copy; while the kit is open a planner line for each pick its own text does not
    name yet (locked: as it is - no planner ever places one). 2026-11-17: per device - only the followers + park open, only their
    picks get a line (and a label): no planner ever places a layout device"""
    st = dict(st or {})
    picks = _picks(kit) if unlocked() else [p for p in _picks(kit) if unlocked(p["device"])]
    if not picks and not unlocked():
        return st
    pl = str(st.get("planner") or "")
    rows = []
    for p in picks:
        if p["device"] not in DEVICES or re.search(r"\b" + re.escape(p["w"]) + r"\b", pl):
            continue
        line = _line(sid, p, pl)
        if line:
            rows.append("  " + line)
    if rows:
        pl = (pl.rstrip("\n") + "\n- Rona Studio kit (python -m app.reaper borrow kit:<device>), in this style's own colours + fonts:\n"
              + "\n".join(rows) + "\n")
    st["planner"] = pl
    tp = [str(x) for x in st.get("templates") or []]
    for p in picks:
        lab = str(p.get("label") or "").strip()
        if lab and lab not in tp:
            tp.append(lab)
    st["templates"] = tp
    return st


def check_pick(sid, fn):
    """check / done (app.reaper): a kit template that cannot draw -> [what to do] ([] when it can)"""
    dev = getattr(fn, "_reap_kit", None)
    name = getattr(fn, "__name__", "?")
    if dev not in DEVICES:
        return [f"theme.py's {name} is a Reaper kit pick of a device this studio does not have ({dev}) - drop it: python -m app.reaper "
                f"borrow {sid} --drop {name}"]
    if not unlocked(dev):                           # (2026-11-17: per device)
        if any_open():
            return [f"theme.py uses Rona Studio kit's {dev} as {name}, and that part of the kit is locked on this PC (LOCKED UNTIL "
                    f"TESTED - only its followers and park are open; {name} draws nothing): drop it (python -m app.reaper borrow {sid} "
                    f"--drop {name}) and build that device as a template of the style's own, or wait for the kit"]
        return [f"theme.py uses Rona Studio kit's {dev} as {name}, and the kit is locked on this PC (LOCKED UNTIL TESTED - it draws "
                f"nothing): drop it (python -m app.reaper borrow {sid} --drop {name}) and build that device as a template of the style's "
                f"own, or wait for the kit"]
    if dev == "park":
        p = getattr(fn, "_reap_kit_pick", None) or {}
        tgt = _park_target(sid, p)
        if tgt is None:
            return [f"theme.py's {name} parks {p.get('of')!r}, which is no template of the style any more - borrow {sid} kit:park --as "
                    f"{name} --of <its template> --replace, or --drop {name}"]
        if _footage_card(tgt):                      # (2026-11-16 review, group 2: it draws nothing - see _park_call)
            return [f"theme.py's {name} parks {p.get('of')!r}, which shows the shot's own clip (src) - that footage ends at its cut, so "
                    f"it cannot stay as a reminder: borrow {sid} kit:park --as {name} --of <a card / panel / counter> --replace, or "
                    f"--drop {name}"]
        if getattr(fn, "_reap_park_late", False):   # 2026-11-16 (the phase 2 landing review): a theme.py whose KIT block runs before
            box = p.get("box")                      # the block that defines its template (written before write_block kept it last)
            how = (f"kit:park --as {name} --of {p.get('of')} --corner {p.get('corner') or 'tl'}"
                   + (f" --box {','.join(f'{float(v):g}' for v in box)}" if isinstance(box, list) and len(box) == 4 else "")
                   + (f" --size {p['size']}" if p.get("size") else ""))
            return [f"theme.py's {name} was made before {p.get('of')!r} is defined in it (its KIT block runs before the block that "
                    f"defines it): it has none of that template's parameters, docstring or planner line, so the renderer drops what "
                    f"the plan gives it - file it again: python -m app.reaper borrow {sid} {how} (the KIT block then goes after it)"]
    return []


def check_theme(sid, txt):
    """check / done (app.reaper, 2026-11-16 review): theme.py's OWN code that calls the kit - it imports studio.reapkit or uses the KIT
    block's _RK outside that block - while the kit is locked (those templates draw nothing: every drawing entry asks the lock) ->
    [what to do]; [] when the kit is open or when it does not"""
    if unlocked():
        return []
    try:
        _d, span = read_block(txt)
    except ValueError:
        span = None
    rest = (txt[:span[0]] + txt[span[1]:]) if span else txt
    import ast
    try:
        tree = ast.parse(rest)
    except SyntaxError:                                 # (check says it does not load)
        return []
    if any_open():                                      # 2026-11-17: only the followers + park open - asked per device
        return _check_theme_part(sid, tree, rest)
    hits = []
    for n_ in ast.walk(tree):
        if isinstance(n_, ast.Import) and any("reapkit" in a.name for a in n_.names) \
                or isinstance(n_, ast.ImportFrom) and ("reapkit" in (n_.module or "") or any(a.name == "reapkit" for a in n_.names)) \
                or isinstance(n_, ast.Name) and n_.id == "_RK" \
                or isinstance(n_, ast.Constant) and isinstance(n_.value, str) and re.fullmatch(r"studio[./\\]reapkit(\.py)?", n_.value):
            hits.append(n_.lineno)
    if not hits:
        return []
    line = rest.splitlines()[min(hits) - 1].strip()
    return [f"theme.py calls Rona Studio kit itself outside its KIT block ({line[:90]}), and the kit is locked on this PC (LOCKED UNTIL "
            f"TESTED - those templates draw nothing, the shot keeps its footage): take those calls out of theme.py and build that "
            f"device as a template of the style's own ({sid}_<what>), or wait for the kit"]


def _check_theme_part(sid, tree, rest):
    """(2026-11-17) check_theme while only the followers + park are open: theme.py's own call of theirs is fine (track_ring /
    track_bracket / track_spot, park_js, look, a helper that draws nothing); a layout device's (line_chart ...) is said - and so is
    the kit module handed on whole, where nobody can tell what it draws"""
    import ast
    names = {"_RK"}                                     # (the names theme.py gives the kit module)
    for n_ in ast.walk(tree):
        if isinstance(n_, ast.Import):
            names |= {a.asname for a in n_.names if "reapkit" in a.name and a.asname}
        elif isinstance(n_, ast.ImportFrom) and not (n_.module or "").endswith("reapkit"):
            names |= {a.asname or a.name for a in n_.names if a.name == "reapkit"}
    up = {c: n_ for n_ in ast.walk(tree) for c in ast.iter_child_nodes(n_)}
    hits = []
    for n_ in ast.walk(tree):
        if isinstance(n_, ast.Import) and any("reapkit" in a.name and not a.asname for a in n_.names):
            hits.append((n_.lineno, "module"))          # (studio.reapkit.<what> - not told apart)
        elif isinstance(n_, ast.ImportFrom) and (n_.module or "").endswith("reapkit"):
            bad = [a.name for a in n_.names if a.name == "*" or (a.name in DEVICES and not unlocked(a.name))]
            if bad:
                hits.append((n_.lineno, bad[0]))
        elif isinstance(n_, ast.Name) and n_.id in names:
            par = up.get(n_)
            if isinstance(par, ast.Attribute) and par.value is n_:
                if par.attr in DEVICES and not unlocked(par.attr):
                    hits.append((n_.lineno, par.attr))
            else:
                hits.append((n_.lineno, "module"))
        elif isinstance(n_, ast.Constant) and isinstance(n_.value, str) and re.fullmatch(r"studio[./\\]reapkit(\.py)?", n_.value):
            hits.append((n_.lineno, "module"))
    if not hits:
        return []
    ln, what = min(hits)
    line = rest.splitlines()[ln - 1].strip()
    who = "Rona Studio kit" if what == "module" else f"Rona Studio kit's {what}"
    return [f"theme.py calls {who} itself outside its KIT block ({line[:90]}), and that part of the kit is locked on this PC (LOCKED "
            f"UNTIL TESTED - only its followers and park are open: that call draws nothing, the shot keeps its footage): take it out "
            f"of theme.py and build that device as a template of the style's own ({sid}_<what>), or wait for the kit"]


# ================================================================================================ search (borrow --find)
def find(what, n=4):
    """the kit's devices for what a device does, best first -> [{"key": "kit:<device>", "device", "what", "score", "why"}] ([] when
    the kit is locked: nothing of it shows; 2026-11-17: only its open devices - the followers + park alone, never a layout device)"""
    if not any_open():
        return []
    from studio import reapborrow as RB
    qt = [w for w in RB._toks(what) if w not in RB.STOP]
    if not qt:
        return []
    rows = []
    for dev, spec in DEVICES.items():
        if not unlocked(dev):
            continue
        words = set(RB._toks(spec["words"])) | set(RB._toks(dev.replace("_", " ")))
        stems = {RB._stem(x) for x in words}
        total, hit, why = 0.0, 0, []
        for q in qt:
            ex, sy = {q, RB._stem(q)}, RB._syn(q)
            if ex & (words | stems):
                total, hit = total + 3.0, hit + 1
                why.append(q)
            elif sy & (words | stems):
                total, hit = total + 1.6, hit + 1
                why.append(f"{q}~")
        if hit and hit == len(qt):
            total *= 1.3
        if total >= 3.0:
            rows.append({"key": f"kit:{dev}", "device": dev, "what": spec["what"], "score": round(total, 2), "why": why})
    rows.sort(key=lambda r: (-r["score"], r["key"]))
    return rows[:max(1, int(n))]


# ================================================================================================ theme.py's KIT block
def read_block(txt):
    """theme.py text -> (KIT dict | None, (start, end) of the block | None)"""
    a = txt.find(KIT_START)
    if a < 0:
        return None, None
    b = txt.find(KIT_END, a)
    if b < 0:
        raise ValueError("theme.py's KIT block has no end line - put back the line " + KIT_END)
    b += len(KIT_END)
    import ast
    try:
        tree = ast.parse(txt[a:b])
    except SyntaxError as e:
        raise ValueError(f"theme.py's KIT block does not parse ({e.msg}, its line {e.lineno})")
    node = next((n_.value for n_ in tree.body if isinstance(n_, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "KIT"
                                                                                  for t in n_.targets)), None)
    try:
        val = ast.literal_eval(node) if node is not None else None
    except ValueError:
        val = None
    if not isinstance(val, dict):
        raise ValueError("theme.py's KIT block has no KIT = {...} plain dict")
    return val, (a, b)


def block_text(sid, data, has_id=True):
    picks = _picks(data)
    idv = "ID" if has_id else json.dumps(sid)
    rows = [KIT_START,
            "# Rona Studio kit's devices this style uses (studio/reapkit.py: rings / brackets / spotlights that follow a subject, line +",
            "# Gantt charts, paper cards, park-in-corner exits, neon figures, icon tiles), each drawn in THIS style's colours + fonts.",
            "# ON since 2026-11-27: they draw only where the kit is open. Written by python -m app.reaper borrow <id> kit:<device> -",
            "# change it with that command (--drop, --replace), never by hand. demo() calls them with keyword arguments.",
            f"KIT = {repr({'picks': picks})}",
            "from studio import reapkit as _RK  # noqa: E402"]
    rows += [f"{p['w']} = _RK.template({idv}, KIT, {json.dumps(p['w'])})" for p in picks]
    if picks:
        rows.append(f"TEMPLATES = list(TEMPLATES) + [{', '.join(p['w'] for p in picks)}]")
    rows += [f"STYLE = _RK.style({idv}, STYLE, KIT)", KIT_END]
    return "\n".join(rows) + "\n"


def write_block(sid, txt, data):
    """theme.py text with its KIT block (re)written (appended at the end the first time; removed when no pick is left). 2026-11-16
    (the phase 2 landing review): it stays theme.py's LAST block - a park wraps one of the style's other templates, and a KIT block
    that ran before the BORROWED / DESIGNED block defining it built the park without it ((ctx, t0, dur, *, hold), 'it draws nothing',
    a bare planner line): rewritten with code after it, it moves to the end; a new BORROWED / DESIGNED block goes in before it
    (before_kit)"""
    _, span = read_block(txt)
    has_id = bool(re.search(r"^ID\s*=", txt, re.M))
    blk = block_text(sid, data, has_id) if _picks(data) else ""
    if span:
        a, b = span
        rest = txt[b:].lstrip("\n")
        if not (blk and rest.strip()):
            return txt[:a].rstrip("\n") + ("\n\n\n" + blk if blk else "\n") + (("\n" + rest) if rest.strip() else "")
        txt = txt[:a].rstrip("\n") + "\n\n\n" + rest   # (theme.py without it - the block goes to the end below)
    return txt.rstrip("\n") + "\n\n\n" + blk


def before_kit(txt, blk):
    """theme.py text with a NEW block of the studio's (studio/reapborrow.py's BORROWED, studio/reapdesign.py's DESIGNED - their
    write_block, the first time) right before its KIT block, which stays last (write_block); none: at the end, exactly as before
    (2026-11-16, the phase 2 landing review)"""
    a = txt.find(KIT_START) if blk else -1
    if a < 0:
        return txt.rstrip("\n") + "\n\n\n" + blk
    return txt[:a].rstrip("\n") + "\n\n\n" + blk + "\n\n" + txt[a:]


# ================================================================================================ the console (via app.reaper borrow)
def _devices_add(sid, w, dev, name):
    """research/devices.json: the device of this pick - an existing device of that name (or template) takes it, a one-off of that
    name becomes it (its sightings kept), else a new device (its ref / seen / ours / dur for the reap to fill)"""
    from app.reaper import _nm, _entry
    from studio import user_styles as U
    from studio import reapborrow as RB
    p = U.path(sid, "research", "devices.json")
    try:
        D = json.load(open(p, encoding="utf-8"))
        D = D if isinstance(D, dict) else {}
    except (OSError, ValueError):
        D = {}
    devs = D.setdefault("devices", [])
    k = _nm(name)
    d = next((x for x in devs if isinstance(x, dict) and k and _nm(x.get("name")) == k), None) \
        or next((x for x in devs if isinstance(x, dict) and x.get("template") == w), None)
    how = "updated"
    if d is None:
        oo = D.get("one_offs") or []
        hit = next((i for i, o in enumerate(oo) if k and _nm(_entry(o)[0]) == k), None)
        if hit is not None:
            o = oo.pop(hit)
            seen = [str(x) for x in (o.get("seen") or [])] if isinstance(o, dict) else []
            d = {"name": _entry(o)[0], "template": w, "kit": dev, "ref": seen[0] if seen else "", "seen": seen, "ours": None, "dur": None}
            devs.append(d)
            how = "the one-off became this device (its sighting kept)"
        else:
            d = {"name": name, "template": w, "kit": dev, "ref": "", "seen": [], "ours": None, "dur": None}
            devs.append(d)
            how = "added"
    d["template"], d["kit"] = w, dev
    d.pop("borrowed", None)
    for x in devs:
        if x is not d and isinstance(x, dict) and x.get("template") == w:
            x["template"] = ""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    RB._write(p, json.dumps(D, indent=1, ensure_ascii=False))
    return d, how


def _val(v):
    try:
        return json.loads(v)
    except ValueError:
        return v


def _opts(argv):
    o, sets, rest, i = {}, {}, [], 0
    while i < len(argv):
        x = argv[i]
        if x in ("--as", "--name", "--of", "--corner", "--box", "--size", "--margin", "--set") and i + 1 < len(argv):
            if x == "--set":
                k, _, v = argv[i + 1].partition("=")
                if k.strip():
                    sets[k.strip()] = _val(v.strip())
            else:
                o[x[2:]] = argv[i + 1]
            i += 2
            continue
        if x in ("--replace", "--no-frame"):
            o[x[2:]] = True
        else:
            rest.append(x)
        i += 1
    return o, sets, rest


def cli_add(r, key, argv):
    """python -m app.reaper borrow <id> kit:<device> --as <id>_<what> ... (studio/reapborrow.py hands kit: keys here while the kit is
    open) -> exit code"""
    from studio import user_styles as U
    from studio import reapborrow as RB
    sid = r["id"]
    dev = key[4:]
    if dev not in DEVICES:                          # (2026-11-17: the devices open on this PC - the followers + park alone, or all)
        raise SystemExit(f"[borrow] Rona Studio kit has no device {dev!r} - its devices: "
                         + ", ".join(f"kit:{d}" for d in DEVICES if unlocked(d)))
    o, sets, _rest = _opts(argv)
    w = str(o.get("as") or "").strip()
    if not w:
        raise SystemExit(f"which name in this style? python -m app.reaper borrow {sid} {key} --as {sid}_<what>")
    if not w.startswith(sid + "_") or len(w) <= len(sid) + 1:
        raise SystemExit(f"[borrow] the name must be {sid}_<what> (every template of a style carries its id): --as {sid}_<what>")
    if not RB.W_RX.fullmatch(w):
        raise SystemExit(f"[borrow] {w!r} is no template name a planner can write: lower-case letters, digits and _, 41 characters at "
                         f"most in all (here {len(w)}) - a shorter <what>")
    tp = U.path(sid, "theme.py")
    if not os.path.isfile(tp):
        raise SystemExit(f"{sid} has no theme.py yet: python -m app.reaper scaffold {sid} first (borrow adds to it)")
    txt = open(tp, encoding="utf-8").read()
    try:
        data, _span = read_block(txt)
        bdata, _ = RB.read_block(txt)
    except ValueError as e:
        raise SystemExit(f"[borrow] {e}")
    if w in RB._own_defs(txt):
        raise SystemExit(f"[borrow] theme.py already has its own {w} - give the kit's another name (or delete yours first)")
    if any(p["w"] == w for p in RB._picks(bdata or {})):
        raise SystemExit(f"[borrow] {w} is already a borrowed catalog template (borrow {sid} --list) - another name, or --drop {w} first")
    # 2026-11-16 (the phase 2 landing review): a name the DESIGNED block (studio/reapdesign.py) or the style already has - two templates
    # under one name: the renderer drew the first (user_styles.register), theme.py's module, demo() and the preview the kit's
    from studio import reapdesign as RD
    try:
        ddata, _ = RD.read_block(txt)
    except ValueError as e:
        raise SystemExit(f"[borrow] {e}")
    if any(isinstance(p, dict) and p.get("w") == w for p in (ddata or {}).get("picks") or []):
        raise SystemExit(f"[borrow] {w} is already a designed device of this style (python -m studio.reapdesign list {sid}) - another "
                         f"name, or drop it first (python -m studio.reapdesign drop {sid} {w})")
    from studio import motion as M
    taken = getattr(M, w, None)
    if taken is not None and not getattr(taken, "_reap_kit", None):
        raise SystemExit(f"[borrow] {w} is already a template on this PC ({getattr(taken, '__module__', '?')}) - give the kit's another "
                         f"name")
    data = dict(data or {"picks": []})
    picks = _picks(data)
    old = next((p for p in picks if p["w"] == w), None)
    if old and old.get("device") != dev and not o.get("replace"):
        raise SystemExit(f"[borrow] {w} is already the kit's {old.get('device')} - another name, or --replace (or --drop {w} first)")
    pick = {"device": dev, "w": w, "label": (o.get("name") or w[len(sid) + 1:].replace("_", " ")).strip()}
    if dev == "park":
        of = str(o.get("of") or "").strip()
        mod = U._load(sid)
        own = {f.__name__ for f in getattr(mod, "TEMPLATES", []) or [] if not getattr(f, "_reap_kit", None)}
        if not of:
            raise SystemExit(f"[borrow] kit:park parks one of this style's own templates: --of <its name> ({', '.join(sorted(own)) or 'none'})")
        if of not in own:
            raise SystemExit(f"[borrow] {of!r} is no template of {sid} ({', '.join(sorted(own)) or 'none'}) - --of <one of them>")
        if _footage_card(getattr(mod, of, None)):   # (2026-11-16 review, group 2)
            raise SystemExit(f"[borrow] {of} shows the shot's own clip (src) - that footage ends at its cut, so it cannot stay in a corner "
                             f"as a reminder: kit:park parks a card / panel / counter of the style's own (a title, an info card, a "
                             f"number - its footage backdrop, bg, stays in its own shot)")
        c = str(o.get("corner") or "tl").strip().lower()
        if c not in CORNERS:
            raise SystemExit("[borrow] --corner tl | tr | bl | br")
        pick.update(of=of, corner=c)
        if o.get("box"):
            try:
                bx = [float(v) for v in str(o["box"]).split(",")]
                assert len(bx) == 4 and bx[2] > 0 and bx[3] > 0
            except (ValueError, AssertionError):
                raise SystemExit("[borrow] --box x,y,w,h (px of the 1920 x 1080 frame: where the card is when it is on screen)")
            pick["box"] = bx
        if o.get("size"):
            pick["size"] = max(80, min(900, int(float(o["size"]))))
        if o.get("margin"):                         # 2026-11-17 (kit bug 10): the parked card's margin, measured on the reference
            try:
                mg = [float(v) for v in str(o["margin"]).split(",")]
                mg = mg * 2 if len(mg) == 1 else mg
                assert len(mg) == 2 and all(0 <= v <= 600 for v in mg)
            except (ValueError, AssertionError):
                raise SystemExit("[borrow] --margin x,y (px, 0-600: from the corner's side edge and from its top / bottom edge - the "
                                 "reference's parked card, measured with zoom)")
            pick["margin"] = mg
    if sets:
        if dev == "park":
            raise SystemExit("[borrow] kit:park takes --of / --corner / --box / --size / --margin, no --set")
        ps = inspect.signature(DEVICES[dev]["fn"]).parameters
        bad = [k for k in sets if k not in ps or k in _SKIP_P]
        if bad:
            raise SystemExit(f"[borrow] kit:{dev} has no parameter {', '.join(bad)} - its parameters: "
                             f"{', '.join(k for k in list(ps)[3:] if k not in _SKIP_P)}")
        tbl = LAYOUT_LOOKS.get(dev, LOOKS)          # (2026-11-26, Fix 1: a layout device's keys against its own table)
        lbad = [x for x in (_look_bad(k, v, dev) for k, v in sets.items() if k in tbl) if x]
        if lbad:                                    # (2026-11-17: a look the kit cannot draw - said now, never a silent default)
            raise SystemExit(f"[borrow] kit:{dev}: " + "; ".join(lbad) + " - file it again with --set <name>=<value>")
        pick["args"] = sets
    data["picks"] = [p for p in picks if p["w"] != w] + [pick]
    new_txt = write_block(sid, txt, data)
    RB._write(tp, new_txt)
    try:
        mod = RB._load_fresh(sid)
        fn = getattr(mod, w, None)
        if not callable(fn) or w not in {f.__name__ for f in getattr(mod, "TEMPLATES", []) or []}:
            raise RuntimeError(f"{w} not in TEMPLATES")
    except Exception as e:                          # noqa: BLE001 - never leave a theme.py that does not load
        RB._write(tp, txt)
        try:
            RB._load_fresh(sid)
        except Exception:                           # noqa: BLE001
            pass
        raise SystemExit(f"[borrow] theme.py did not load with it ({type(e).__name__}: {str(e)[:300]}) - theme.py is as it was")
    d, how = _devices_add(sid, w, dev, pick["label"])
    lk = look(sid, mod, device=dev)
    _say(f"[borrow] kit:{dev} (Rona Studio kit: {DEVICES[dev]['what']}) is now {w} in this style - colours accent {lk['accent']}, "
         f"accent2 {lk['accent2']}, light {lk['light']}, dark {lk['dark']}; fonts: display {lk['display']} / text {lk['text']}")
    _say(f"  theme.py: its KIT block (TEMPLATES, STYLE's planner line); devices.json: device \"{d.get('name')}\" (\"kit\": \"{dev}\") - {how}")
    sig = inspect.signature(fn)
    _say(f"  its parameters: " + ", ".join(f"{q.name}" + ("" if q.default is q.empty else f"={q.default!r}")
                                           for q in list(sig.parameters.values())[3:])[:400])
    need = [k for k in ("ref", "seen", "ours", "dur") if not d.get(k)]
    _say(f"  next: devices.json \"{d.get('name')}\" - {'fill its ' + ' / '.join(need) + ' (2 sightings, measured), then ' if need else ''}"
         f"call {w}(ctx, t0, dur, <keyword arguments>) once in demo(hf) at its \"ours\" time -> preview -> compare -> its MATCH.md + "
         f"AUDIT.md lines, like every device")
    if DEVICES[dev]["cam"]:
        _say(f"  it follows its subject in the shot's own picture: in demo(), give it a clip that shows one (src=<that clip>: the reel "
             f"plays that clip under it - a clip demo() lays under it with ctx.bg must be that same one) - the renderer measures it "
             f"there; subject=\"face\" | \"person\" | \"car\", at=\"left\" / \"right\" / [x%, y%] when several")
        looks_ = [k for k in inspect.signature(DEVICES[dev]["fn"]).parameters if k in LOOKS]
        cur = pick.get("args") or {}                # 2026-11-17 (report fix 2): its look is the style's own - measured, never patched
        _say(f"  its LOOK is the style's own: measure it on the reference (zoom / seq) and file it with --set <name>=<value> (borrow "
             f"{sid} {key} --as {w} --replace --set ...) - never a CSS patch of the kit's classes; filed now: "
             + (", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in cur.items() if k in LOOKS) or "its defaults"))
        for k in looks_:
            _say(f"    {k}: {LOOKS[k][1]}")
    if dev in LAYOUT_LOOKS:                         # 2026-11-26 (Fix 1): a layout device's look + the stage it stands on
        lks, cur = LAYOUT_LOOKS[dev], pick.get("args") or {}
        _say(f"  its LOOK is the style's own: measure it on the reference (zoom / seq) and file it with --set <name>=<value> (borrow "
             f"{sid} {key} --as {w} --replace --set ...) - never a CSS patch of the kit's classes; filed now: "
             + (", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in cur.items() if k in lks) or "its defaults"))
        for k in lks:
            _say(f"    {k}: {lks[k][1]}")
        st_ = _designer_stage(sid)                  # (2026-11-27: the Diagram Designer's choice - one stage for both)
        if st_ and st_.get("how") == "helper":
            on_ = f"the style's own stage helper {st_['name']} (devices.json helpers)"
        elif st_ and st_.get("how") == "template":
            on_ = f"the style's own stage template {st_['name']} (one of its TEMPLATES: a stage name, drawn by (ctx, t0, dur) alone)"
        elif st_:
            on_ = f"the style's own stage rule .{st_['name']}" + (f" + its layers {', '.join(st_['kids'])}" if st_.get("kids") else "")
        else:
            on_ = ("the kit's own dark stage (over footage: the shot's footage, dimmed) - give it one: a template that draws only the "
                   "stage (<id>_stage, drawn by (ctx, t0, dur) alone - name it in devices.json helpers)")
        try:
            from studio import reapdesign as RD_
            p3_ = bool(st_) and RD_.unlocked()
        except Exception:                           # noqa: BLE001 - (no Designer here: nothing to name)
            p3_ = False
        _say('  it stands on (backdrop "auto"): ' + on_ + ("; the Diagram Designer's devices stand on the same stage" if p3_ else ""))
    if dev == "park":                               # 2026-11-17 (kit bug 10)
        mg = _margin(pick.get("margin"))
        _say(f"  where it parks is the reference's: --corner tl|tr|bl|br, --size <its parked width, px> and --margin x,y (px from the "
             f"corner's side edge and from its top / bottom edge - measure the parked card on the reference; now {mg[0]:g},{mg[1]:g})")
    return 0


def cli_list_lines(sid, txt):
    """--list: the kit's picks of theme.py (none: no line)"""
    try:
        data, span = read_block(txt)
    except ValueError as e:
        return [f"[borrow] {e}"]
    picks = _picks(data)
    if not span:
        return []
    whole, part = unlocked(), any_open()            # (2026-11-17: each pick's own state when only the followers + park are open)
    state = ("the kit is open on this PC" if whole else "only the kit's followers + park are open on this PC - the others draw nothing"
             if part else "the kit is locked on this PC - they draw nothing")
    out = [f"{sid} uses {len(picks)} Reaper kit device(s) ({state}):"]
    for p in picks:
        mg = p.get("margin")
        extra = (f" around {p.get('of')} -> {p.get('corner') or 'tl'}"
                 + (f" (margin {_margin(mg)[0]:g},{_margin(mg)[1]:g})" if mg else "")) if p["device"] == "park" else ""
        gone = "" if p["device"] in DEVICES else "  - NOT IN THIS STUDIO: --drop it"
        lock = "  - LOCKED on this PC: it draws nothing" if part and not whole and p["device"] in DEVICES and not unlocked(p["device"]) \
            else ""
        out.append(f"  {p['w']}  <- kit:{p['device']}{extra} ({p.get('label') or ''}){gone}{lock}")
    return out


def cli_drop(sid, tp, txt, w):
    """--drop <w> of the KIT block (locked or not: never lock the way out) -> exit code, or None when w is no kit pick"""
    from studio import reapborrow as RB
    try:
        data, span = read_block(txt)
    except ValueError as e:
        raise SystemExit(f"[borrow] {e}")
    picks = _picks(data)
    if not span or not any(p["w"] == w for p in picks):
        return None
    data = dict(data, picks=[p for p in picks if p["w"] != w])
    new_txt = write_block(sid, txt, data)
    RB._write(tp, new_txt)
    try:
        RB._load_fresh(sid)
    except Exception as e:                          # noqa: BLE001
        RB._write(tp, txt)
        raise SystemExit(f"[borrow] theme.py did not load without it ({type(e).__name__}: {str(e)[:200]}) - theme.py is as it was")
    _say(f"[borrow] {w} (Rona Studio kit) dropped from theme.py - a device in devices.json that used it needs another template (or "
         f"goes): python -m app.reaper check {sid} says which")
    return 0
