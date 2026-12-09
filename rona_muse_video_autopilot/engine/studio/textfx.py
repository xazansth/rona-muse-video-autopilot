# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""TEXT FX - 42 text animation presets rebuilt as our own GSAP 3 code from the decoded numbers of Kenyset's free After Effects
text pack, as ONE library for every engine.

What ships and what the runtime reads (library/textfx/ - nothing else):
  js/NN.js        one preset function each (our rebuild; no After Effects file or expression ships)
  presets.json    per preset: name, desc, unit, best_for, best, family, options + defaults, aliases ... (made by `publish`)
  meta.json       natural IN length per preset (written by `qa`)
  qa/             the headless-Chrome QA harness (ksfx_qa.js runner + qa_page.js in-page checks)
Dev notes stay on the owner's PC (research/text_presets, git-ignored): decoded data, one spec per preset (what the viewer sees,
per-unit timing, AE -> GSAP mapping, UNKNOWNS), the source JS and README. `python -m studio.textfx publish` copies the final JS
+ presets.json from there into library/textfx; on a member's PC there is no research folder and nothing needs it.

Interface of every preset (js/NN.js defines exactly one function):
    ks_NN(tl, root, t0, dur, o)
  tl   paused GSAP 3 timeline, time = seconds of the video (every tween sits at t0 + x)
  root block element holding the text split as .ln (line) > .wd (word) > .ch (character) spans   -> split_html()
  dur  how long the text stays; the IN ends by min(dur * 0.45, natural length); an OUT (none in this pack) ends at t0 + dur
  o    {color, accent, size_px, align, ...optional preset params, defaults inside the function; listed in each js header and in
       PRESETS[id]["options"]}
  Option convention (every preset): delay = seconds per unit (textIndex) of a spring stagger, amp = spring amplitude in
  PERCENT (150 = the AE value), scales in percent where they are AE scales (03 scale_x -36 / scale_y 291), selector =
  "range" | "expression" | "intersect" where a preset has both selectors. Aliases accepted everywhere: stagger = delay,
  amplitude = amp, use_range / range_mix = selector "intersect".
  Deterministic and seek-safe (frame-by-frame HyperFrames renders): no Math.random / Date / requestAnimationFrame / CSS
  transitions; every value is a pure function of the timeline time.

Python API (for engines):
  PRESETS            {"ks01": {name, desc, unit, best_for, best, in_s, in_s_reel, has_out, family, ae_selector_off,
                      selector_default, control, aliases, options, spec, js, fn}, ...}  from library/textfx/presets.json
                     (+ in_s / in_s_reel measured by `qa`, library/textfx/meta.json). Empty when library/textfx is missing.
                     unit = char | word | line | none; control = True for ks16 (no motion, skip it in pickers);
                     ae_selector_off = family-B presets whose Expression Selector is switched off in the data (they play the
                     Range Selector alone, selector_default "range"); spec = None (the specs are dev notes that stay
                     on the owner's PC; the key is kept so the API does not change); js = library/textfx/js/NN.js.
  split_html(text, cls="ksfx", eid=None, style="")
                     -> '<div class="ksfx"><span class="ln"><span class="wd"><span class="ch">T</span>...'
                     "|" or a newline = new line, *word* = accent word (class "acc", colour o.accent), emoji = one .ch
  js_bundle(ids)     the JS of the needed ks_NN functions + the helpers ksfxPlay / ksfxReady (put it in a <script> before
                     the timeline code)
  css(cls="ksfx")    the CSS the split markup needs (.ln block, .wd / .ch inline-block, will-change transform, .acc colour)
  markup(text, eid, size_px, color, accent, align, font, cls, style)   split_html + the inline style the presets read
  call_js(eid, pid, t0, dur, o)        the one timeline line:  ksfxPlay(tl, document.getElementById(eid), "ks07", t0, dur, o);
  resolve(pid)       "ks07" / "07" / 7 / "Spring slide-in by word, from the right" (any case) / a former name that points at
                     one preset today -> "ks07"; KeyError when unknown. Every name is unique.
Fonts: presets that measure glyphs (baseline anchors, tracking widths, word boxes) must run AFTER the fonts loaded: build the
timeline inside ksfxReady(function () { ...; window.__timelines["main"] = tl; }) - HyperFrames waits for a registration
made inside an async callback (it polls window.__timelines for every data-composition-id).
Or (hf_build): page_lib(ids) in a <script data-lib> first - its hook registers after the fonts, once the queue_js calls ran.

CLI:
  python -m studio.textfx list                  every preset: id, family, unit, natural IN, name, best use
  python -m studio.textfx reel [ids|--changed]  9:16 1080x1920 reel: one 2 s tile per preset (id + name label, "THIS CHANGES
                                                EVERYTHING" Montserrat ExtraBold white on #111) + 4 mixed-line tiles ("BIG
                                                *NEWS* emoji | $1,200": accent, emoji, digits) -> projects/textfx_reel/hf ->
                                                render -> out/reel.mp4. With ids (ks07, ks21-mix, mix = the mixed tiles) or
                                                --changed (tiles whose page code differs from what reel.mp4 holds): renders only
                                                those tiles (hf_patch) and splices them into out/reel.mp4. --workers N (default
                                                2), --no-render (build only), --min-free-gb 3 (RAM) / --min-disk-gb 6 (waits first)
  python -m studio.textfx sheet                 out/sheet_N.jpg: 4 frames per tile (0.1 / 0.4 / 0.8 / 1.6 s); out/fast_N.jpg:
                                                10 frames per tile from 0.05 to 0.5 s (the motion of the fast presets)
  python -m studio.textfx qa [ids]              headless-Chrome check of every preset (seeks the timeline every 1/60 s,
                                                forward AND backward): visible motion, final state readable (opacity 1, no
                                                blur, back at its layout box), IN inside min(dur*0.45, natural), no layout
                                                jump, nothing visible off-frame, seek-safe; plus the option aliases and the
                                                opt-in expression mode of the family-B presets -> projects/textfx_reel/
                                                qa_results.json + library/textfx/meta.json. On the owner's PC it publishes the
                                                dev notes first when they changed.
  python -m studio.textfx publish               (owner only) research/text_presets -> library/textfx (js + presets.json)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, html, json, os, re, shutil, subprocess, sys, time, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "library", "textfx")                 # the runtime data that ships
JS_DIR = os.path.join(LIB, "js")
PRESETS_JSON = os.path.join(LIB, "presets.json")
META = os.path.join(LIB, "meta.json")
QA_DIR = os.path.join(LIB, "qa")
DEV = os.path.join(ROOT, "research", "text_presets")          # owner's dev notes (git-ignored, never read at runtime)
FONTS = os.path.join(ROOT, "library", "fonts")
SLUG = "textfx_reel"
W, H, FPS = 1080, 1920, 30
TILE = 2.0                                     # seconds per preset in the reel
SAMPLE = "THIS CHANGES|EVERYTHING"             # the reel line (2 lines at 110 px: one line would not fit 1080 px)
SAMPLE_PX = 110
MIX_TEXT = "BIG *NEWS* \U0001F525|$1,200"      # accent word + emoji + digits (the qa "mixed" case)
MIX_IDS = ("ks21", "ks07", "ks15", "ks28")     # one letter spring, one word spring, one line sweep, one shuffled range sweep
SHEET_AT = (0.1, 0.4, 0.8, 1.6)
FAST_AT = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50)


def esc(s):
    return html.escape(str(s), quote=True)


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ================================================================ presets (library/textfx/presets.json)
KEYS = ("name", "desc", "unit", "best_for", "best", "in_s", "in_s_reel", "has_out", "family", "ae_selector_off",
        "selector_default", "control", "aliases", "options", "spec", "js", "fn")


def _load():
    doc, meta = _read_json(PRESETS_JSON, {}), _read_json(META, {})
    out = {}
    for k, p in sorted(((doc.get("presets") if isinstance(doc, dict) else None) or {}).items()):
        if not re.fullmatch(r"ks\d\d", k) or not isinstance(p, dict) or not os.path.isfile(os.path.join(JS_DIR, k[2:] + ".js")):
            continue
        mm = meta.get(k, {}) if isinstance(meta, dict) else {}
        e = {key: p.get(key) for key in KEYS}
        e.update(in_s=mm.get("in_s"), in_s_reel=mm.get("in_s_reel"), fn=p.get("fn") or f"ks_{k[2:]}",
                 aliases=list(p.get("aliases") or []), options=dict(p.get("options") or {}), best_for=list(p.get("best_for") or []),
                 control=bool(p.get("control")), ae_selector_off=bool(p.get("ae_selector_off")), has_out=bool(p.get("has_out")))
        if not (isinstance(e["spec"], str) and os.path.isfile(os.path.join(ROOT, e["spec"]))):
            e["spec"] = None                                   # never hand out a path to a file this PC does not have
        out[k] = e
    return out


def _norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def _names(presets):
    """normalised name / former name -> id (None = shared by two presets: resolve refuses it)"""
    idx = {}
    for k, p in presets.items():
        n = _norm(p["name"])
        idx[n] = k if n not in idx else None
    current = set(idx)
    for k, p in presets.items():
        for a in p["aliases"]:
            n = _norm(a)
            if n not in current:                               # a current name always wins over a former one
                idx[n] = k if idx.get(n, k) == k else None
    return idx


PRESETS = _load()
_NAMES = _names(PRESETS)


def reload():
    """re-read library/textfx (after publish / qa); keeps the PRESETS object, so references stay valid"""
    global _NAMES
    fresh = _load()
    PRESETS.clear(); PRESETS.update(fresh)
    _NAMES = _names(PRESETS)
    return PRESETS


class UnknownPreset(KeyError):
    """resolve() could not map the id / name to one preset (a KeyError, so `except KeyError` callers keep working)"""


def resolve(pid):
    """"ks07" / "07" / 7 / "7" / a preset name or former name (any case) -> "ks07" (KeyError if unknown or ambiguous)"""
    s = str(pid).strip()
    if re.fullmatch(r"(?i)ks_?\d{1,2}|\d{1,2}", s):
        k = "ks%02d" % int(re.sub(r"\D", "", s))
        if k in PRESETS:
            return k
    hit = _NAMES.get(_norm(s), False)
    if hit:
        return hit
    if hit is None:
        raise UnknownPreset(f"text preset name {pid!r} is ambiguous - use the id (python -m studio.textfx list)")
    raise UnknownPreset(f"unknown text preset {pid!r} (python -m studio.textfx list)"
                        + ("" if PRESETS else " - library/textfx is missing: update the tool"))


# ================================================================ markup
try:
    import regex as _rx                       # \X = one grapheme cluster (emoji ZWJ sequences, flags, skin tones, accents)
    def _graphemes(s):
        return _rx.findall(r"\X", s)
except ImportError:                           # fallback: join the usual combiners
    def _graphemes(s):
        out = []
        for c in s:
            o = ord(c)
            join = out and (unicodedata.combining(c) or o in (0x200D, 0xFE0E, 0xFE0F, 0x20E3) or 0x1F3FB <= o <= 0x1F3FF
                            or 0xE0020 <= o <= 0xE007F or out[-1].endswith("‍")
                            or (0x1F1E6 <= o <= 0x1F1FF and len(out[-1]) == 1 and 0x1F1E6 <= ord(out[-1]) <= 0x1F1FF))
            if join:
                out[-1] += c
            else:
                out.append(c)
        return out


def _is_emoji(g):
    o = ord(g[0])
    return (len(g) > 1 and ("‍" in g or "️" in g or 0x1F3FB <= ord(g[-1]) <= 0x1F3FF)) or 0x1F000 <= o <= 0x1FAFF \
        or 0x2600 <= o <= 0x27BF or 0x1F1E6 <= o <= 0x1F1FF


def split_html(text, cls="ksfx", eid=None, style=""):
    """text -> the .ln > .wd > .ch markup every preset expects.
    "|" or a newline starts a new .ln ("\\|" = a literal bar); words are split on spaces (runs collapse to one; the space is a
    plain text node between two .wd, never a .ch, so each preset counts it the AE way); *word* or *two words* = accent
    (class "acc" on the .wd, or on single .ch when only part of a word is marked; "\\*" = a literal star); every grapheme
    (an emoji, a flag, a letter + accent) is ONE .ch (emoji get "ch emo")."""
    text = str(text).replace("\r\n", "\n").replace("\\|", "\x00").replace("\\*", "\x01")
    lines = [l for l in re.split(r"[|\n]", text)]
    acc = False; out_lines = []
    for line in lines:
        chars = []                                     # (grapheme, accent)
        for g in _graphemes(line):
            if g == "*":
                acc = not acc; continue
            chars.append((g.replace("\x00", "|").replace("\x01", "*"), acc))
        words, cur = [], []
        for g, a in chars:
            if g.isspace():
                if cur:
                    words.append(cur); cur = []
            else:
                cur.append((g, a))
        if cur:
            words.append(cur)
        wds = []
        for wd in words:
            whole = all(a for _, a in wd)
            chs = "".join(f'<span class="ch{" emo" if _is_emoji(g) else ""}{" acc" if a and not whole else ""}">{esc(g)}</span>'
                          for g, a in wd)
            wds.append(f'<span class="wd{" acc" if whole else ""}">{chs}</span>')
        if wds:
            out_lines.append('<span class="ln">' + " ".join(wds) + "</span>")
    ida = f' id="{esc(eid)}"' if eid else ""
    sta = f' style="{esc(style)}"' if style else ""
    return f'<div class="{esc(cls)}"{ida}{sta}>' + "".join(out_lines) + "</div>"


def markup(text, eid, size_px=96, color="#FFFFFF", accent="#FFD23F", align="center", font=None, cls="ksfx", style=""):
    """split_html + the inline style the presets read (font-size = o.size_px, colour, accent var, text-align)"""
    st = f"font-size:{size_px}px;color:{color};--ks-acc:{accent};text-align:{align};" + (f"font-family:{font};" if font else "") + style
    return split_html(text, cls, eid, st)


def call_js(eid, pid, t0, dur, o=None):
    """the timeline line that plays preset pid on element #eid (o = {color, accent, size_px, align, ...})"""
    return f'ksfxPlay(tl, document.getElementById({json.dumps(eid)}), {json.dumps(resolve(pid))}, {t0:.3f}, {dur:.3f}, {json.dumps(o or {})});'


def css(cls="ksfx"):
    c = "." + cls
    return (f"{c}{{display:block;line-height:1.12;white-space:normal}}"
            f"{c} .ln{{display:block;white-space:nowrap}}"
            f"{c} .wd{{display:inline-block;white-space:nowrap}}"
            f"{c} .ch{{display:inline-block;will-change:transform}}"
            f"{c} .acc{{color:var(--ks-acc,#FFD23F)}}"
            f"{c} .ch.emo{{font-family:'Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji',sans-serif}}")


RUNTIME_JS = r"""
/* textfx runtime (studio/textfx.py) */
function ksfxPlay(tl, root, id, t0, dur, o) {
  var n = String(id).replace(/\D/g, ""); if (n.length < 2) n = "0" + n;
  var fn = window["ks_" + n];
  if (typeof fn !== "function" || !root) { if (window.console) console.error("[textfx] missing preset or root", id); return tl; }
  var oo = {}, k; o = o || {};
  for (k in o) if (Object.prototype.hasOwnProperty.call(o, k)) oo[k] = o[k];    // each call gets its own copy of o
  if (!(oo.size_px > 0)) { var fs = parseFloat(getComputedStyle(root).fontSize); if (fs > 0) oo.size_px = fs; }
  if (!oo.align) oo.align = getComputedStyle(root).textAlign || "center";
  if (!oo.color) oo.color = getComputedStyle(root).color;
  try { fn(tl, root, t0, dur, oo); } catch (e) { if (window.console) console.error("[textfx] " + id + ": " + e); }
  return tl;
}
function ksfxReady(cb) {             /* cb() once every declared @font-face is loaded (presets measure glyphs) */
  var done = false, go = function () { if (!done) { done = true; cb(); } };
  try {
    var ps = []; document.fonts.forEach(function (f) { ps.push(f.load().catch(function () {})); });
    Promise.all(ps).then(function () { return document.fonts.ready; }).then(go, go);
  } catch (e) { go(); }
}
"""


def _js_src(pid):
    with open(os.path.join(JS_DIR, pid[2:] + ".js"), encoding="utf-8") as f:
        return f.read()


def js_bundle(ids=None):
    """JS source: the ks_NN functions for ids (default all) + ksfxPlay / ksfxReady"""
    keys = [resolve(i) for i in ids] if ids else list(PRESETS)
    seen, parts = set(), [RUNTIME_JS]
    for k in keys:
        if k in seen:
            continue
        seen.add(k)
        parts.append(_js_src(k))
    return "\n".join(parts)


# ================================================================ page hook (a page that registers its timeline at once)
# A page that registers synchronously (hf_build: window.__timelines["main"] = tl; at the end of its bare <script>, the only kind
# fastx reads) loads page_lib(ids) in a <script data-lib> BEFORE that script: the hook holds the registration until ksfxReady()
# fired, runs every queued preset call (queue_js), then registers the value it was given. A queued call is a closure over the
# page's own tl and gets NO argument - unlike studio.shortdevices._TFX_HOOK, which hands each call the registered value: Fast
# export's gfx.html registers its reel map R there instead of tl (fastx.write_gfx), and a preset put on R would play in reel
# time, not as the render shows it. Fast export cannot read the tweens those calls make at load: marker_js() puts a readable,
# invisible tween over each IN (MARK_PAD past its end), so its frames are captured, never held as one still.
MARK_PAD = 2 / 30                                  # s: a marker runs this much past the IN it covers (2 frames)
_REG_LINE = 'window.__timelines["main"] = tl;'     # what fastx.write_gfx swaps for its reel map: never in the library
PAGE_HOOK = r"""
/* textfx page hook (studio/textfx.py): the timeline registers once the fonts loaded and the queued preset calls ran */
;(function () {
  if (window.__rsTfxHook) return;
  window.__rsTfxHook = true;
  window.__rsTfx = window.__rsTfx || [];
  var T = window.__timelines || (window.__timelines = {});
  window.__timelines = new Proxy(T, { set: function (o, k, v) {
    if (k !== "main") { o[k] = v; return true; }
    ksfxReady(function () {
      var q = window.__rsTfx.splice(0);            /* NO argument: each call is a closure over its own page timeline */
      q.forEach(function (f) { try { f(); } catch (e) { if (window.console) console.error("[textfx] queued call: " + e); } });
      o[k] = v;                                    /* on the original object: any reference to it holds */
      if (typeof window.__hfForceTimelineRebind === "function") window.__hfForceTimelineRebind();
    });
    return true;
  } });
})();
"""


def page_lib(ids):
    """the text of the <script data-lib> before a page's own timeline script (hf_build): js_bundle(ids) - the ks_NN functions +
    ksfxPlay / ksfxReady, once - then PAGE_HOOK; "" for no ids. ValueError when it would end its script or holds the registration"""
    if not ids:
        return ""
    s = js_bundle(ids) + "\n" + PAGE_HOOK
    if "</script" in s.lower() or _REG_LINE in s:
        raise ValueError("textfx: the page library holds '</script' or the timeline registration line")
    return s


def queue_js(eid, pid, t0, dur, o=None):
    """call_js, queued: PAGE_HOOK runs it once the fonts loaded, on the page's own tl (a closure - it never receives the registered
    timeline); on a page without the hook it is never run, and nothing throws"""
    return "(window.__rsTfx=window.__rsTfx||[]).push(function(){" + call_js(eid, pid, t0, dur, o) + "});"


def marker_js(t, d):
    """an invisible tween on a plain object from t for d seconds whose window Fast export reads (fastx._tl_calls): the frames of a
    queued preset's IN are captured, never held as a still. The 4-argument fromTo - in tl.fromTo({a:0},{a:1,duration:D},T) GSAP and
    fastx both take the number T as the toVars (unreadable: the whole part captured)"""
    return f'tl.fromTo({{a:0}},{{a:0}},{{a:1,duration:{max(0.0, d):.3f},ease:"none",immediateRender:false}},{t:.3f});'


# ================================================================ reel
def P(*a):
    return os.path.join(ROOT, "projects", SLUG, *a)


REEL_CSS = """
*{margin:0;padding:0;box-sizing:border-box}html,body{background:#111;overflow:hidden}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;background:#111}.clip{position:absolute}
.tile{position:absolute;inset:0;background:#111;display:flex;align-items:center;justify-content:center}
.lab{position:absolute;left:60px;right:60px;top:500px;text-align:center;font-family:'TfxInter',sans-serif;color:#8C9499;
  font-size:36px;font-weight:500;line-height:1.25}
.lab b{display:block;font-family:'TfxMont',sans-serif;font-weight:800;color:#FFD23F;font-size:44px;letter-spacing:.04em;margin-bottom:6px}
.lab i{font-style:normal;color:#5E676C;font-size:28px}
.tx{width:960px;font-family:'TfxMont',sans-serif;font-weight:800;color:#FFFFFF}
"""
FONT_CSS = ("@font-face{font-family:'TfxMont';src:url('fonts/Montserrat-ExtraBold.ttf');font-weight:800}"
            "@font-face{font-family:'TfxInter';src:url('fonts/Inter.ttf');font-weight:100 900}")


def _copy_fonts(hf):
    os.makedirs(os.path.join(hf, "fonts"), exist_ok=True)
    for f in ("Montserrat-ExtraBold.ttf", "Inter.ttf"):
        shutil.copy(os.path.join(FONTS, f), os.path.join(hf, "fonts", f))


def _opts():
    return {"color": "#FFFFFF", "accent": "#FFD23F", "size_px": SAMPLE_PX, "align": "center"}


def reel_tiles():
    """every tile of the full reel: one per preset (the reel line) + the mixed-line tiles"""
    tiles = [{"id": k, "pid": k, "text": SAMPLE} for k in PRESETS]
    tiles += [{"id": k + "-mix", "pid": k, "text": MIX_TEXT, "mix": True} for k in MIX_IDS if k in PRESETS]
    return tiles


def _code(src):
    """preset JS without comments (a header edit must not count as a visual change)"""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return "\n".join(l for l in (re.sub(r"(^|\s)//.*$", "", x).rstrip() for x in src.split("\n")) if l.strip())


def _tile_html(tile, n):
    p = PRESETS[tile["pid"]]; pid = tile["pid"]
    if tile.get("mix"):
        lab = (f'<div class="lab"><b>{pid.upper()} / MIXED LINE</b>{esc(p["name"])}<br>'
               f'<i>{esc("accent word, emoji and digits, by " + p["unit"])}</i></div>')
        eid = f"mx{n}"
    else:
        sub = ("control only: no motion by design (its 0.08 s delay is built into the family-B presets)" if p.get("control")
               else ("no motion by design: it only sets o.delay for the family-B presets" if p["unit"] == "none" else f"by {p['unit']}"))
        lab = f'<div class="lab"><b>{pid.upper()}</b>{esc(p["name"])}<br><i>{esc(sub)}</i></div>'
        eid = f"tx{n}"
    txt = markup(tile["text"], eid, SAMPLE_PX, "#FFFFFF", "#FFD23F", "center", cls="ksfx tx")
    return lab, txt, eid


def tile_sig(tile):
    """what a tile looks like, as a hash: label + text markup + the preset code + options + reel layout"""
    lab, txt, _ = _tile_html(tile, "00")
    h = hashlib.sha1()
    for part in (lab, txt, _code(_js_src(tile["pid"])), json.dumps(_opts(), sort_keys=True), str(TILE), REEL_CSS, FONT_CSS, css()):
        h.update(part.encode("utf-8")); h.update(b"\x00")
    return h.hexdigest()[:16]


def build_reel(tiles, hf):
    """one 2 s tile per entry of tiles -> hf/index.html; returns (tile list with t / sig, total)"""
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    _copy_fonts(hf)
    els, calls, out = [], [], []
    for k, tile in enumerate(tiles):
        t0 = round(k * TILE, 3); n = tile["pid"][2:]
        lab, txt, eid = _tile_html(tile, n)
        cls_id = ("mtile" if tile.get("mix") else "tile") + n
        els.append(f'<div id="{cls_id}" class="clip tile" data-start="{t0:.3f}" data-duration="{TILE:.3f}" data-track-index="1">{lab}{txt}</div>')
        calls.append(call_js(eid, tile["pid"], t0, TILE, _opts()))
        out.append({"id": tile["id"], "pid": tile["pid"], "t": t0, "dur": TILE, "name": PRESETS[tile["pid"]]["name"],
                    "mix": bool(tile.get("mix")), "sig": tile_sig(tile)})
    total = round(len(tiles) * TILE, 3)
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{FONT_CSS}{REEL_CSS}{css()}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(els)}
</div>
<script>
{js_bundle(sorted({t["pid"] for t in tiles}))}
</script>
<script>
window.__timelines = window.__timelines || {{}};
ksfxReady(function () {{
  var tl = gsap.timeline({{ paused: true }});
  var tiles = document.querySelectorAll(".tile"), keep = [];
  for (var i = 0; i < tiles.length; i++) {{ keep.push(tiles[i].style.display); tiles[i].style.display = "flex"; }}  /* measurable while built */
{chr(10).join("  " + c for c in calls)}
  for (var j = 0; j < tiles.length; j++) tiles[j].style.display = keep[j];
  tl.to({{}}, {{ duration: 0.001 }}, {total - 0.001:.3f});
  window.__timelines["main"] = tl;
  if (typeof window.__hfForceTimelineRebind === "function") window.__hfForceTimelineRebind();
}});
</script></body></html>"""
    with open(os.path.join(hf, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(hf, "reel.json"), "w") as f:
        json.dump({"total": total, "fps": FPS, "tiles": out}, f, indent=1)
    return out, total


def free_gb():
    """available physical memory in GB (Windows: GlobalMemoryStatusEx; else /proc/meminfo or sysconf)"""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS(); m.dwLength = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullAvailPhys / 2 ** 30
        if os.path.exists("/proc/meminfo"):
            for l in open("/proc/meminfo"):
                if l.startswith("MemAvailable"):
                    return int(l.split()[1]) / 2 ** 20
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2 ** 30
    except Exception:
        return 99.0


def free_disk_gb(path=ROOT):
    try:
        return shutil.disk_usage(path).free / 2 ** 30
    except OSError:
        return 99.0


def wait_resources(min_gb=3.0, min_disk=6.0, max_wait=3600):
    """wait (up to max_wait s) until free RAM >= min_gb and free disk >= min_disk; exits when the disk stays too full"""
    t = time.time()
    while (free_gb() < min_gb or free_disk_gb() < min_disk) and time.time() - t < max_wait:
        print(f"[textfx] free RAM {free_gb():.1f} GB (need {min_gb}), free disk {free_disk_gb():.1f} GB (need {min_disk}) - waiting",
              flush=True)
        time.sleep(30)
    if free_disk_gb() < min_disk:
        sys.exit(f"[textfx] only {free_disk_gb():.1f} GB free on disk (need {min_disk} GB): clean projects/*_p* or temp files first")


def wait_ram(min_gb=3.0, max_wait=3600):                      # kept for callers of the old name
    wait_resources(min_gb, 0.0, max_wait)


def render(hf, out, workers=2):
    from studio.shorts import hf_cmd, hf_enc_args            # the same HyperFrames command as studio.shorts / clipper1
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out[:-4] + "_raw.mp4"
    t = time.time()
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    gpu = hf_enc_args()
    r = subprocess.run(hf_cmd() + ["render", hf, "-o", tmp, "-q", "standard", "--sdr", "--workers", str(workers), "-f", str(FPS)]
                       + gpu, cwd=ROOT, capture_output=True, text=True, errors="replace")
    if not os.path.exists(tmp):
        print(r.stdout[-2000:], r.stderr[-2000:])
        if gpu:                                                # the card's encoder failed: switched off, so the next render (and
            from studio.render_parts import card_off           # the clip cuts) go to the processor (overheat Ship A, 2026-11-12)
            card_off(r.stdout + r.stderr)
        sys.exit("[textfx] render FAILED")
    from studio.render_parts import tag_colour                 # an NVENC render: the bt709 colour tags libx264's carry (2026-11-23)
    tag_colour(tmp)
    os.replace(tmp, out)
    print(f"[textfx] rendered {out} in {time.time() - t:.0f} s")
    return time.time() - t


def _dur(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    try:
        return float(o.strip())
    except ValueError:
        return 0.0


def splice(full, patch, full_tiles, patch_tiles, old_pos):
    """rebuild `full` tile by tile: tiles of `patch` from the patch render, every other tile from `full` at its OLD position
    (old_pos: tile id -> start in the current reel.mp4) -> full (re-encoded, frame exact, all tiles TILE s at FPS)"""
    pos = {t["id"]: t["t"] for t in patch_tiles}
    segs, flt = [], []
    for k, t in enumerate(full_tiles):
        src, at = (1, pos[t["id"]]) if t["id"] in pos else (0, old_pos[t["id"]])
        a, b = int(round(at * FPS)), int(round((at + TILE) * FPS))
        flt.append(f"[{src}:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[s{k}]"); segs.append(f"[s{k}]")
    fc = ";".join(flt) + ";" + "".join(segs) + f"concat=n={len(segs)}:v=1:a=0[v]"
    tmp = full[:-4] + "_splice.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", full, "-i", patch, "-filter_complex", fc, "-map", "[v]", "-r", str(FPS),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, full)


def _rendered():
    """what out/reel.mp4 holds: {tile id: {"t": start, "sig": signature or None}} (old reels: preset tiles at k * TILE)"""
    lr = _read_json(P("out", "last_render.json"), {})
    if isinstance(lr.get("tiles"), list):
        return {t["id"]: {"t": t["t"], "sig": t.get("sig")} for t in lr["tiles"]}
    return {k: {"t": round(i * TILE, 3), "sig": None} for i, k in enumerate(PRESETS)}   # before tile records existed: 42 tiles


def _pick(tiles, ids):
    """reel selection: preset ids / names, tile ids ("ks21-mix"), "mix" = every mixed tile"""
    by_id = {t["id"]: t for t in tiles}; sel = []
    for i in ids:
        if i == "mix":
            sel += [t["id"] for t in tiles if t.get("mix")]
        elif i in by_id:
            sel.append(i)
        else:
            sel.append(resolve(i))
    return [t for t in tiles if t["id"] in set(sel)]


def reel(ids=None, workers=2, do_render=True, min_gb=3.0, changed=False, min_disk=6.0):
    tiles = reel_tiles()
    if not tiles:
        sys.exit("[textfx] no presets: library/textfx is missing")
    picked = _pick(tiles, ids) if (ids and not changed) else None   # a bad id stops here, before anything is written
    hf = P("hf"); out = P("out", "reel.mp4")
    full_tiles, total = build_reel(tiles, hf)                  # hf always holds the full reel
    print(f"[textfx] reel: {len(full_tiles)} tiles ({len(PRESETS)} presets + {len(full_tiles) - len(PRESETS)} mixed), {total:.1f} s -> {hf}")
    have = _rendered() if os.path.exists(out) else {}
    if changed:
        sig = {t["id"]: t["sig"] for t in full_tiles}
        sel = [t for t in tiles if t["id"] not in have or have[t["id"]]["sig"] != sig[t["id"]]]
        if have and all(have.get(t["id"], {}).get("sig") is None for t in tiles if t["id"] in have):
            print("[textfx] note: reel.mp4 has no tile signatures yet (rendered before they existed) - every tile counts as changed;"
                  " pass the ids instead")
    else:
        sel = picked if ids else tiles
    missing = [t for t in tiles if t["id"] not in have]        # tiles the current reel.mp4 does not hold must be rendered
    sel = [t for t in tiles if t in sel or t in missing]
    if not do_render:
        print(f"[textfx] would render {len(sel)} tile(s): {' '.join(t['id'] for t in sel) or '-'}")
        return
    if not sel:
        print("[textfx] reel.mp4 is up to date (no tile changed)"); return 0
    wait_resources(min_gb, min_disk)
    if len(sel) == len(tiles) or not have:
        secs = render(hf, out, workers)
    else:
        hp = P("hf_patch"); pt, ptotal = build_reel(sel, hp)
        part = P("out", "patch.mp4")
        print(f"[textfx] re-rendering {len(sel)} tile(s): {' '.join(t['id'] for t in sel)} ({ptotal:.1f} s)")
        secs = render(hp, part, workers)
        splice(out, part, full_tiles, pt, {k: v["t"] for k, v in have.items()})
        print(f"[textfx] spliced into {out} ({_dur(out):.1f} s)")
    with open(P("out", "last_render.json"), "w") as f:
        json.dump({"rendered": time.strftime("%Y-%m-%d %H:%M"), "ids": [t["id"] for t in sel], "render_s": round(secs, 1),
                   "tiles": [{"id": t["id"], "t": t["t"], "sig": t["sig"]} for t in full_tiles]}, f, indent=1)
    return secs


def _frames(out, crop, scale, td):
    """every frame of out, cropped (y0, y1) + scaled -> td/f%05d.jpg; returns the frame count"""
    y0, y1 = crop
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"crop={W}:{y1 - y0}:0:{y0},scale={int(W * scale)}:{int((y1 - y0) * scale)}",
                    "-q:v", "3", os.path.join(td, "f%05d.jpg")], check=True)
    try:
        return len([f for f in os.listdir(td) if f.endswith(".jpg")])
    except OSError:
        return 0


def _sheets(meta, offsets, crop, scale, per, prefix, font):
    from PIL import Image, ImageDraw
    import tempfile
    td = tempfile.mkdtemp(prefix="tfxsheet_")
    try:
        nf = _frames(P("out", "reel.mp4"), crop, scale, td)
        if not nf:
            sys.exit("[textfx] no frames read from out/reel.mp4")
        cw, ch = int(W * scale), int((crop[1] - crop[0]) * scale); head = 26; pad = 6
        tiles = meta["tiles"]; paths = []
        for s in range(0, len(tiles), per):
            chunk = tiles[s:s + per]
            S = Image.new("RGB", (len(offsets) * cw + (len(offsets) + 1) * pad, len(chunk) * (ch + head + pad) + pad), "#000")
            d = ImageDraw.Draw(S)
            for r, t in enumerate(chunk):
                y = pad + r * (ch + head + pad)
                pid = t.get("pid", t["id"]); p = PRESETS.get(pid, {"name": "?", "unit": "?", "in_s": None})
                d.text((pad, y + 3), f'{t["id"]}  {p["name"]}  ({p["unit"]}, natural IN {p["in_s"] if p["in_s"] is not None else "?"} s)'
                       + ("  - mixed line" if t.get("mix") else ""), fill="#FFD23F", font=font)
                for c, off in enumerate(offsets):
                    n = int(round((t["t"] + off) * FPS))
                    f = os.path.join(td, f"f{min(n, nf - 1) + 1:05d}.jpg")
                    if os.path.exists(f):
                        S.paste(Image.open(f).convert("RGB"), (pad + c * (cw + pad), y + head))
                    d.text((pad + c * (cw + pad) + 4, y + head + 3), f"{off:.2f}s", fill="#7CFF8A", font=font)
            path = P("out", f"{prefix}_{s // per + 1}.jpg"); S.save(path, quality=88); paths.append(path)
        return paths
    finally:
        shutil.rmtree(td, ignore_errors=True)


def sheet(per=6):
    """out/sheet_N.jpg: 4 frames per tile (SHEET_AT, crop y 380-1540 = label + text), 6 tiles per sheet;
    out/fast_N.jpg: 10 frames per tile from 0.05 to 0.5 s (FAST_AT, crop y 700-1220 = the text), 8 tiles per sheet"""
    from PIL import ImageFont
    out = P("out", "reel.mp4"); meta = _read_json(P("hf", "reel.json"), None)
    if not os.path.exists(out) or not meta:
        sys.exit("render first: python -m studio.textfx reel")
    try:
        font = ImageFont.truetype(os.path.join(FONTS, "Inter.ttf"), 17)
    except Exception:
        font = ImageFont.load_default()
    for old in (os.listdir(P("out")) if os.path.isdir(P("out")) else []):
        if re.fullmatch(r"(sheet|fast)_\d+\.jpg", old):
            os.remove(P("out", old))
    paths = _sheets(meta, SHEET_AT, (380, 1540), 0.3, per, "sheet", font)
    paths += _sheets(meta, FAST_AT, (700, 1220), 0.24, 8, "fast", font)
    for p in paths:
        print(p)
    return paths


# ================================================================ publish (owner's PC only)
def _dev():
    """research/text_presets/publish.py as a module, or None (members' PCs have no dev notes)"""
    path = os.path.join(DEV, "publish.py")
    if not os.path.isfile(path):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("textfx_publish", path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def publish():
    dev = _dev()
    if not dev:
        print("[textfx] publish: no dev notes on this PC (research/text_presets) - library/textfx is already the shipped copy")
        return []
    probs = dev.publish(LIB)
    reload()
    return probs


# ================================================================ qa (headless Chrome, no render)
QA_CASES = [("reel", SAMPLE, 2.0), ("natural", SAMPLE, 10.0), ("mixed", MIX_TEXT, 1.5)]


def _qa_cases(pid):
    p = PRESETS[pid]; cases = list(QA_CASES); opts = p.get("options") or {}
    if "delay" in opts and not p.get("control"):
        cases.append(("alias", SAMPLE, 10.0, {"stagger": 0.045, "amplitude": 110}))  # the aliases must reach the preset
    if p.get("ae_selector_off"):
        cases.append(("optin", SAMPLE, 3.0, {"selector": "expression"}))          # the switched-off spring, opt-in
    return cases


def qa(ids=None):
    probs_pub = []
    dev = _dev()
    if dev and dev.stale(LIB):
        print("[textfx] dev notes changed since the last publish - publishing research/text_presets -> library/textfx")
        probs_pub = publish()
    sel = [resolve(i) for i in ids] if ids else list(PRESETS)
    if not sel:
        sys.exit("[textfx] qa: no presets (library/textfx is missing)")
    runner, page_js = os.path.join(QA_DIR, "ksfx_qa.js"), os.path.join(QA_DIR, "qa_page.js")
    if not (os.path.isfile(runner) and os.path.isfile(page_js)):
        sys.exit(f"[textfx] qa: the harness is missing ({QA_DIR})")
    d = P("qa"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    _copy_fonts(d)
    cases = []
    for pid in sel:
        for c in _qa_cases(pid):
            tag, text, dur = c[:3]; o = _opts(); o.update(c[3] if len(c) > 3 else {})
            cases.append({"id": pid, "tag": tag, "dur": dur, "o": o,
                          "html": markup(text, "qa", SAMPLE_PX, "#FFFFFF", "#FFD23F", "center", cls="ksfx tx")})
    with open(page_js, encoding="utf-8") as f:
        page_code = f.read()
    page = f"""<!doctype html><html><head><meta charset="UTF-8" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{FONT_CSS}{REEL_CSS}{css()}#stage{{position:absolute;left:0;top:0;width:1080px;height:1920px;background:#111;display:flex;
align-items:center;justify-content:center;overflow:visible}}</style></head><body><div id="stage"></div>
<script>{js_bundle(sel)}</script>
<script>{page_code}</script>
<script>window.KSFX_CASES = {json.dumps(cases)};</script></body></html>"""
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    res_path = P("qa_results.json")
    r = subprocess.run(["node", runner, d, res_path], cwd=ROOT, capture_output=True, text=True, errors="replace")
    res = _read_json(res_path, None)
    if r.returncode or not res:
        print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit("[textfx] qa FAILED")
    meta = _read_json(META, {})
    if not isinstance(meta, dict):
        meta = {}
    bad = 0
    for pid in sel:
        rows = {c["tag"]: c for c in res["cases"] if c["id"] == pid}
        nat, rl = rows.get("natural", {}), rows.get("reel", {})
        meta[pid] = {"in_s": nat.get("in_end"), "in_s_reel": rl.get("in_end"), "text": SAMPLE, "size_px": SAMPLE_PX}
        probs = []
        for tag, c in rows.items():
            probs += [f"{tag}: {p}" for p in c.get("problems", [])]
        ni, ri = nat.get("in_end"), rl.get("in_end")
        lim = round(min(TILE * 0.45, ni if ni is not None else 9), 3)
        if ri is None or (ri > lim + 2 / 60):
            probs.append(f"reel: IN ends at {ri} s, after min(dur*0.45, natural) = {lim} s")
        if not ni and PRESETS[pid]["unit"] != "none":
            probs.append("static: nothing moves")
        al = rows.get("alias")
        if al and PRESETS[pid].get("selector_default") in (None, "expression") and al.get("in_end") == ni                 and al.get("tl_duration") == nat.get("tl_duration"):
            probs.append(f"alias: stagger / amplitude changed nothing (IN {ni} s both) - the aliases do not reach the preset")
        if "optin" in rows:
            oi = rows["optin"].get("in_end")
            if not oi:
                probs.append("optin: selector 'expression' shows no motion")
            elif oi > 3.0 * 0.45 + 2 / 60:
                probs.append(f"optin: IN ends at {oi} s, after dur*0.45 = 1.35 s")
        flag = "OK " if not probs else "BAD"
        bad += bool(probs)
        print(f"{flag} {pid} {PRESETS[pid]['name'][:44]:44s} IN natural {ni} s | reel {ri} s (limit {lim}) | first visible "
              f"{rl.get('first_visible')} s | visible share {rl.get('vis')}" + ("" if not probs else "\n      " + "\n      ".join(probs)))
    meta = dict(sorted(meta.items()))
    for path in [META] + ([os.path.join(DEV, "meta.json")] if os.path.isdir(DEV) else []):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(meta, f, indent=1); f.write("\n")
    reload()
    if probs_pub:
        print(f"[textfx] publish problems ({len(probs_pub)}):\n    " + "\n    ".join(probs_pub))
    print(f"[textfx] qa: {len(sel) - bad}/{len(sel)} clean" + (f", publish: {len(probs_pub)} problem(s)" if probs_pub else "")
          + f" -> {res_path}")
    return res


def list_presets():
    for k, p in PRESETS.items():
        i = f"{p['in_s']:.2f}" if isinstance(p["in_s"], (int, float)) else "  ? "
        tag = "control only" if p.get("control") else ", ".join(p["best_for"])
        print(f"{k}  {p.get('family') or '?'}  {p['unit']:5s} IN {i}s  {p['name'][:48]:48s} {tag}")
    if not PRESETS:
        print("[textfx] no presets: library/textfx is missing")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    flags = {x for x in a if x.startswith("--")}
    def opt(name, default):
        if name in a:
            i = a.index(name)
            return a[i + 1] if i + 1 < len(a) else default
        return default
    pos = [x for i, x in enumerate(a) if not x.startswith("--")
           and (i == 0 or a[i - 1] not in ("--workers", "--min-free-gb", "--min-disk-gb"))]
    cmd, rest = (pos[0], pos[1:]) if pos else ("", [])
    try:
        if cmd == "list":
            list_presets()
        elif cmd == "reel":
            reel(rest or None, int(opt("--workers", 2)), "--no-render" not in flags, float(opt("--min-free-gb", 3)),
                 "--changed" in flags, float(opt("--min-disk-gb", 6)))
        elif cmd == "sheet":
            sheet()
        elif cmd == "qa":
            qa(rest or None)
        elif cmd == "publish":
            sys.exit(1 if publish() else 0)
        else:
            print(__doc__)
    except UnknownPreset as e:                                 # a mistyped id / name: one line, not a traceback
        sys.exit(f"[textfx] {e.args[0]}")
