# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d LOOKS - the looks a 3D documentary is made in (3D Doc Studio, BETA): the built-in looks below + the member's reaped looks
(user_styles/<id>/theme.json {"DOC3D": {...}}, written by `python -m studio.doc3dclone scaffold <id>` and edited by eye).

doc.json names one with "theme": "<id>"; `build` applies it UNDER the doc's own keys (the doc always wins):
  name, tagline, niche, based_on, accept  (accept = one line: what every frame in this look must show - the review rule)
  look      {...}  doc.json "look" keys (preset, exposure, tonemap, grade, bloom, relight, meter, dof, drift, light, env, mirror ...),
                   merged key by key: the "preset"'s keys < the look's keys < the doc's own look keys
  casefile  the 2D layer's colours (studio/doc3d/casefile.py): "accent" (pills, stamp dot, timeline progress, highlighted nodes),
            "accent_ink" (text on the accent pill), "red", "amber", "white", "ink" (the board's text; every green-grey text shade is
            re-tinted to its hue), "board": [centre, middle, edge] (board / timeline background), "grid" (the board grid, "r,g,b"),
            "terminal" (terminal text), "stamp_bg" ("r,g,b"), "desk": [c0, c1, c2] (clipping background), "label" (lower-third /
            chapter kicker gold), "cctv" (the CCTV overlay text), "highlight" (the clipping's highlighter sweep, default yellow),
            "circle" (the clipping's hand-drawn circle, default red), "stamp": "plain" (the date stamp without its box), "sub_ink" (a
            pill's sub-line under it, over the picture - a board's pills keep the board's ink; default the light board ink in a thin
            dark outline, a dark ink gets a light halo), the tags' entrance
            for every tag without its own "anim": "pill_anim": "pop" | "type" (pills, a board's pills too), "stamp_anim": "fade" | "type",
            "type_cps": 28 (a typed tag's letters a second; a tag's own "cps" wins) - casefile.py
  fonts     the 2D layer's fonts = files in library/fonts (SIL OFL): {"mono": "SpaceMono-700.ttf" (stamps, boards, timelines,
            terminal - replaces JetBrains Mono), "head": ... (pills - replaces Inter Tight ExtraBold), "serif": ... (lower thirds /
            titles - replaces Newsreader), "news": ... (the clipping headline - replaces Playfair Display Black), "hand": ...
            (corkboard notes - replaces Caveat)}
  people    defaults for every DRESSED person (outfit / look) that does not set them: {"colors": {"jacket", "pants", "shirt",
            "tie"}, "skin", "hair", "hands"}; "looks": [preferred people.py looks] + "note" are for the planner
  sets      {"<name>": {a set spec}} = the look's set templates: a doc set {"like": "<name>", ...its own keys} starts from it
            (dicts merge key by key, the doc's keys win; "items" replace the template's, "add": [...] appends to them)
  set_types [...] the kinds of places the look shows (planner)
  camera    {"moves", "fov": [lo, hi], "dof": {...}, "drift": .01} - "dof" / "drift" fill look.dof / look.drift when the doc has none
  pacing    {"shot_s", "dissolves", "dips", "graphic_every_s", "wps", "notes"} - the planner writes the edit to these numbers
  devices   [{"type": "board" | "pill" | "stamp" | "timeline" | "clipping" | "corkboard" | "terminal" | "cctv", "how": "..."}]
  voice     {"voice": "<edge-tts name>", "rate": "-2%"} - the look's free voice ("auto" on the page)
  ref       {"title", "channel", "url"} what the look was learned from - for the member's own notes, NEVER shown in a video

Built-in looks: BUILTIN below (preview reels app/static/styles/doc3d_<id>.mp4 / .jpg). A reaped look copies the STYLE only (light,
palette, camera, pacing, graphic devices), built from our own CC0 assets - never a channel's footage, characters, logos or text.

  python -m studio.doc3d.looks                list every look on this PC (built-in + reaped)
  python -m studio.doc3d.looks show <id>      one look's keys
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import colorsys, copy, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "library", "fonts")

BUILTIN = {
    "casefile": {
        "name": "Case File", "builtin": True, "order": 1,
        "tagline": "True-crime 3D: lamp-lit night rooms, faceless people in suits, hero objects, a green case board",
        "niche": "true crime, heists, scams, spies, cold cases, corporate scandals",
        "accept": "every 3D shot lit by its practicals (lamps, windows, street lights) with deep blacks and visible haze, the hero object "
                  "or person sharp and the rest soft, people faceless and dressed for the era, one 2D case-file device about every 10 s",
        "look": {"preset": "casefile"},
        "casefile": {},
        "fonts": {},
        "people": {"looks": ["suit_m", "suit2_m", "coat_m", "skirt_f", "suit_f", "shirt_m", "casual_m", "coat_f"],
                   "note": "suits, overcoats and skirt suits for the era; one colour per role across the film"},
        "set_types": ["room: office / bank / lobby / interrogation at night (lamps, windows)", "street: wet night, rain, facades with depth",
                      "studio: one hero object in a pool of light", "room shape cabin (airliner)", "map table"],
        "camera": {"moves": "slow push-ins and drifts in almost every shot, low and level, 28-46 mm, shallow focus on the hero",
                   "fov": [24, 46]},
        "pacing": {"shot_s": 3.4, "dissolves": .27, "dips": .03, "graphic_every_s": 10, "wps": 2.5,
                   "notes": "hard cuts inside a scene, dissolves between places, a full-screen case board / clipping / timeline every "
                            "~3-4 shots"},
        "devices": [{"type": "stamp", "how": "date + place at each new scene"}, {"type": "pill", "how": "green / red tags on amounts and verdicts"},
                    {"type": "board", "how": "the case board: who -> what -> where, a travelling icon"},
                    {"type": "timeline", "how": "dated steps of the night"}, {"type": "clipping", "how": "an invented newspaper, highlighter + red circle"},
                    {"type": "corkboard", "how": "suspects = stills of the video's own sets, red string"},
                    {"type": "terminal", "how": "records / lists typing out"}],
        "voice": {"voice": "en-GB-RyanNeural", "rate": "-1%"},
        "sample": "research/doc3d/samples/dbcooper_1971", "preview": "doc3d_casefile",
    },
    "diorama": {
        "name": "Miniature History", "builtin": True, "order": 2,
        "tagline": "Tilt-shift dioramas, map tables with routes that draw, faceless figures, a calm film grade",
        "niche": "history, disasters, battles, expeditions, how-it-happened stories",
        "accept": "miniature read on every wide shot (tilt-shift band, soil strata, table edges), routes and pins on physical map tables, "
                  "one hard key light with long soft shadows, text rare and quiet",
        "look": {},
        "casefile": {},
        "fonts": {},
        "people": {"note": "the plain mannequin in dioramas (no outfit); dressed people only in close rooms"},
        "set_types": ["diorama (a floating slab of the place, terrain, water, roads, scattered trees)", "map table (routes, pins, areas)",
                      "studio (a hero object on a plinth)", "room (the old sunlit room)"],
        "camera": {"moves": "always moving, never fast: slow push-ins, 5-20 degree orbits, crane-ups to reveal scale", "fov": [26, 32]},
        "pacing": {"shot_s": 5.5, "dissolves": .3, "dips": .05, "graphic_every_s": 20, "wps": 2.4,
                   "notes": "one sentence = one shot; dissolves between places, dips to black between chapters; text = date stamps, "
                            "lower thirds, a counted number"},
        "devices": [{"type": "date", "how": "a mono date stamp"}, {"type": "lower", "how": "kicker + serif name + caption"},
                    {"type": "count", "how": "a counted number on a held frame"}, {"type": "label", "how": "pinned labels on the map"}],
        "voice": {"voice": "en-GB-RyanNeural", "rate": "-4%"},
        "sample": "research/doc3d/samples/halifax_1917", "preview": "doc3d_diorama",
    },
}

_USER = {}


def _user_file(tid):
    from studio import user_styles as U
    f = U.path(tid, "theme.json")
    return f if os.path.exists(f) else None


def load_user(tid):
    """a member's reaped 3D look (the DOC3D dict of user_styles/<id>/theme.json, then the pack / an add-on) or None"""
    if not tid or not isinstance(tid, str) or os.path.basename(tid) != tid or tid in BUILTIN:
        return None
    f = _user_file(tid)
    if not f:
        return None
    mt = os.path.getmtime(f)
    if tid in _USER and _USER[tid][0] == mt:
        return _USER[tid][1]
    try:
        d = json.load(open(f, encoding="utf-8-sig"))
    except Exception as e:
        print(f"[doc3d] WARNING the 3D look {tid} does not load ({f}): {e}")
        return None
    th = d.get("DOC3D") if isinstance(d, dict) else None
    if not isinstance(th, dict):
        return None
    th = dict(th, user=True, id=tid)
    _USER[tid] = (mt, th)
    return th


def get(tid):
    """a built-in look (with its id) or a member's reaped look; None when unknown"""
    if tid in BUILTIN:
        return dict(BUILTIN[tid], id=tid)
    return load_user(tid)


def builtin():
    return [dict(v, id=k) for k, v in sorted(BUILTIN.items(), key=lambda kv: kv[1].get("order", 9))]


def user_looks():
    """every reaped 3D look request on this PC: [(request.json, theme or None)] (Video Reaper requests with format "doc3d")"""
    from studio import user_styles as U
    out = []
    for r in U.requests():
        if r.get("format") == "doc3d" or isinstance(r.get("doc3d"), dict):
            out.append((r, load_user(r["id"]) if r.get("status") == "ready" else None))
    return out


# ------------------------------------------------------------------ applying a look to a doc (build)
def _merge(a, b):
    for k, v in b.items():
        a[k] = _merge(dict(a[k]), v) if isinstance(v, dict) and isinstance(a.get(k), dict) else copy.deepcopy(v)
    return a


def apply(d):
    """doc (a copy, times not resolved yet) + its "theme" -> (doc, extra): the look's keys go UNDER the doc's own; extra = {"css":
    the themed 2D layer CSS or None, "fonts": {family: file}} (None when the doc names no theme)"""
    tid = d.get("theme")
    if not tid:
        return d, None
    th = get(str(tid))
    if not th:
        raise SystemExit(f'doc.json "theme": "{tid}" - no such 3D look on this PC (built-in: {", ".join(BUILTIN)}; a reaped look lives in '
                         f'user_styles/{tid}/theme.json - python -m studio.doc3d.looks lists them)')
    look = _merge(copy.deepcopy(th.get("look") or {}), d.get("look") or {})
    cam = th.get("camera") or {}
    for k in ("dof", "drift"):
        if k in cam and k not in look:
            look[k] = copy.deepcopy(cam[k])
    d["look"] = look
    tmpl = th.get("sets") or {}
    for sid, s in list((d.get("sets") or {}).items()):
        like = s.get("like")
        if not like:
            continue
        if like not in tmpl:
            raise SystemExit(f'set "{sid}": "like": "{like}" - the look {tid} has no such set template ({", ".join(tmpl) or "none"})')
        base = copy.deepcopy(tmpl[like])
        own = {k: v for k, v in s.items() if k not in ("like", "add")}
        m = _merge(base, own)
        if s.get("add"):
            m["items"] = list(m.get("items") or []) + copy.deepcopy(s["add"])
        d["sets"][sid] = m
    pp = th.get("people") or {}
    if pp.get("colors") or pp.get("skin") or pp.get("hair") or pp.get("hands"):
        for s in (d.get("sets") or {}).values():
            for it in s.get("items") or []:
                if it.get("kind") != "person" or not (it.get("outfit") or it.get("look")):
                    continue
                if pp.get("colors"):
                    it["colors"] = dict(pp["colors"], **(it.get("colors") or {}))
                for k in ("skin", "hair", "hands"):
                    if pp.get(k) is not None and k not in it:
                        it[k] = pp[k]
    cf = th.get("casefile") or {}
    for x in d.get("texts") or []:                                    # the look's tag entrance + typing speed (a tag's own keys win)
        ty = x.get("type")
        for p, k in ([(x, "pill_anim")] if ty == "pill" else [(x, "stamp_anim")] if ty == "stamp" else
                     [(q, "pill_anim") for q in x.get("pills") or [] if isinstance(q, dict)] if ty == "board" else []):
            if cf.get(k):
                p.setdefault("anim", cf[k])
            if cf.get("type_cps"):
                p.setdefault("cps", cf["type_cps"])
    if not d.get("voice") and th.get("voice"):
        d["voice"] = dict(th["voice"])
    return d, {"css": None, "fonts": fonts_of(th), "palette": cf, "id": tid}


# ------------------------------------------------------------------ the 2D layer in the look's colours + fonts
def _rgb(h):
    """'#rrggbb' | '#rgb' | 'r,g,b' -> (r, g, b)"""
    if "," in str(h):
        return tuple(max(0, min(255, int(float(v)))) for v in str(h).split(",")[:3])
    h = str(h).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)


def _lum(c):
    """relative luminance (WCAG) of an (r, g, b) colour: under .18 it reads better on white than on black"""
    lin = [v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def contrast(a, b):
    """WCAG contrast ratio of two colours ('#rrggbb' | 'r,g,b'): 1 (none) .. 21 (black on white); 4.5 = readable small text"""
    la, lb = _lum(_rgb(a)), _lum(_rgb(b))
    return (max(la, lb) + .05) / (min(la, lb) + .05)


# a pill's sub-line (casefile.py .ps) sits under the pill, on the picture: by default light text in a thin dark outline; a look's dark
# "sub_ink" (a cream map / sand table) gets this light halo instead, so the label still reads where it crosses a shadow - member report
# 2026-11-11 (a dark label under a cream number card)
_PS_LIGHT_HALO = "0 0 2px rgba(255,255,255,.55),0 0 6px rgba(255,255,255,.35)"


# the CASE FILE layer's green-grey text shades (casefile.py CSS): re-tinted to the look's "ink" hue, each keeping its own lightness
_INKS = ["#dfe9e2", "#9fc3a9", "#7fa58b", "#86a892", "#b9cdbf", "#cfe0d4", "#d7e4da", "#e7efe8", "#8fb79a", "#e8e1d2", "#cfc8ba"]
_SWAP = {"accent": ["#3ee86a", "62,232,106"], "accent_ink": ["#04140a"], "red": ["#ff3b3b", "255,59,59"], "amber": ["#ffc23a", "255,194,58"],
         "white": ["#f1f3ef"], "terminal": ["#45ff7d", "69,255,125"], "label": ["#e9c27a", "233,194,122"], "cctv": ["#f2f5f0"],
         "highlight": ["255,222,40", "255,214,30"], "circle": ["#d0251c"]}
_FAMS = {"mono": "JetBrains Mono", "head": "Inter Tight ExtraBold", "serif": "Newsreader", "news": "Playfair Display Black", "hand": "Caveat"}


def fonts_of(th):
    """{css family: file} of the look's own fonts (files in library/fonts; a missing file is skipped with a warning)"""
    out = {}
    for k, f in (th.get("fonts") or {}).items():
        if k not in _FAMS or not f:
            continue
        if not os.path.exists(os.path.join(FONTS, f)):
            print(f"[doc3d] WARNING the look's {k} font {f} is not in library/fonts - the default {_FAMS[k]} is used")
            continue
        out[f"Look {k.capitalize()}"] = f
    return out


def _tint(old, hue_hex):
    """old shade -> the same lightness in the hue / saturation of hue_hex (saturation scaled like the old shade's)"""
    r, g, b = [v / 255 for v in _rgb(old)]
    h0, l0, s0 = colorsys.rgb_to_hls(r, g, b)
    hr, hg, hb = [v / 255 for v in _rgb(hue_hex)]
    h1, l1, s1 = colorsys.rgb_to_hls(hr, hg, hb)
    s = min(1.0, s0 * (s1 / .35 if s1 > .02 else 0))
    return _hex([v * 255 for v in colorsys.hls_to_rgb(h1, l0, s)])


def themed_css(css, extra):
    """the formatted 2D-layer CSS (doc3d CSS + casefile CSS) recoloured / re-fonted by the look; unchanged when the look sets nothing"""
    if not extra:
        return css
    P, out = extra.get("palette") or {}, css
    for key, olds in _SWAP.items():
        if not P.get(key):
            continue
        new = _rgb(P[key])
        for o in olds:
            out = out.replace(o, _hex(new) if o.startswith("#") else ",".join(map(str, new)))
    if P.get("ink"):
        for o in _INKS:
            out = out.replace(o, _tint(o, P["ink"]))
    if P.get("board"):
        b = list(P["board"]) + [None] * 3
        for o, n in zip(["#24392c", "#16271d", "#0a130e"], b[:3]):
            if n:
                out = out.replace(o, _hex(_rgb(n)))
        out = out.replace("#0d1a12", _hex(_rgb(b[1] or b[0])))         # the timeline's icon discs
        out = out.replace("rgba(10,24,15,.6)", "rgba(%s,.6)" % ",".join(map(str, _rgb(b[1] or b[0]))))
    if P.get("grid"):
        out = out.replace("150,255,180", str(P["grid"]).replace(" ", ""))
    if P.get("stamp_bg"):
        out = out.replace("rgba(4,10,6,", f"rgba({str(P['stamp_bg']).replace(' ', '')},").replace("rgba(3,8,5,", f"rgba({str(P['stamp_bg']).replace(' ', '')},")
    for k, n in (("110,230,140", P.get("accent")), ("140,220,160", P.get("accent")), ("220,240,225", P.get("ink"))):
        if n:                                                          # borders / dashed links / the axis: the accent / ink hue
            out = out.replace(k, ",".join(map(str, _rgb(_tint(_hex([int(x) for x in k.split(",")]), n)))))
    if P.get("desk"):
        for o, n in zip(["#3a2c20", "#1d150f", "#0b0806"], list(P["desk"]) + [None] * 3):
            if n:
                out = out.replace(o, _hex(_rgb(n)))
    for fam, f in (extra.get("fonts") or {}).items():
        key = fam.split()[-1].lower()
        old = _FAMS.get(key)
        if old:
            out = re.sub(r"'" + re.escape(old) + r"'", f"'{fam}'", out)
    if P.get("stamp") == "plain":                                      # the date / place stamp without its box: white blocky caps
        out += ("\n.sb{background:none;border:0;padding:0;text-shadow:0 2px 10px rgba(0,0,0,.7)} .sb .sd{display:none}"
                " .sb .s1{font-size:30px;letter-spacing:.1em} .sb .s2{color:inherit;font-size:25px;margin-top:6px}")
    if P.get("sub_ink"):                                               # a pill's sub-line in the look's own colour (its halo flips for a dark ink)
        c = _rgb(P["sub_ink"])                                         # only a pill over the picture: a board's pills sit on the board, in its ink
        out += "\n.tx-pill .ps{color:%s%s}" % (_hex(c), ";text-shadow:" + _PS_LIGHT_HALO if _lum(c) < .18 else "")
    return out


def summary(th):
    """one block for the request desk's BUILD (python -m app.doc3d_req show): what Claude follows when writing doc.json"""
    p, c = th.get("pacing") or {}, th.get("camera") or {}
    ls = [f"  LOOK RULES ({th.get('id')}): {th.get('accept', '')}"]
    if th.get("set_types"):
        ls.append("  SETS: " + " | ".join(th["set_types"]))
    if th.get("sets"):
        ls.append("  SET TEMPLATES (doc set {\"like\": \"<name>\", ...}): " + ", ".join(th["sets"]))
    if c:
        ls.append(f"  CAMERA: {c.get('moves', '')}" + (f" (fov {c['fov'][0]}-{c['fov'][1]})" if c.get("fov") else ""))
    if p:
        ls.append(f"  PACING: a new shot every ~{p.get('shot_s', 4)} s, {int(100 * (p.get('dissolves') or 0))} % dissolves, a 2D device every "
                  f"~{p.get('graphic_every_s', 10)} s, ~{p.get('wps', 2.5)} words/s" + (f" - {p['notes']}" if p.get("notes") else ""))
    if th.get("devices"):
        ls.append("  2D DEVICES: " + "; ".join(f"{d.get('type')} ({d.get('how', '')})" for d in th["devices"]))
    pp = th.get("people") or {}
    if pp.get("looks") or pp.get("note"):
        ls.append("  PEOPLE: " + (", ".join(pp.get("looks") or []) + " - " if pp.get("looks") else "") + str(pp.get("note") or ""))
    return "\n".join(ls)


def main(a):
    if a and a[0] == "show" and len(a) > 1:
        th = get(a[1])
        if not th:
            sys.exit(f"no 3D look {a[1]}")
        print(json.dumps(th, indent=1, ensure_ascii=False)); return
    for th in builtin():
        print(f"{th['id']:20s} built-in  {th['name']:22s} {th['niche']}")
    for r, th in user_looks():
        print(f"{r['id']:20s} {'ready' if th else r.get('status', '?'):9s} {(r.get('name') or r['id'])[:22]:22s} {r.get('niche', '')}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
