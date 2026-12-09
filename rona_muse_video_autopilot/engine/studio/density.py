# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""DENSITY GUARD: graphics are accents - the face and the literal b-roll carry the video (Rona: "good videos with b-roll, not
animation spam every second"). Used by the facecam / Head Cast build (studio/facecam.py, studio/headcast.py, `facecam auto`) and the
Podcast Reaper clip build (studio/clipper.py).

Measures, on the OUTPUT timeline: graphics % (full-screen devices + overlays on the face, union of their spans), b-roll %, face %
(no full-screen graphic / b-roll on screen), the clean gap between full-screen devices, and back-to-back graphic beats (two graphics
with less than `breath` s of face / b-roll between them).

Limits (defaults below) <- facecam.json / clips.json "density": {...} (a clips.json short may carry its own) <- the member's rules text
(projects/<slug>/rules.txt or job.json options.rules / options.instructions): "max 1 animation every 10 s" -> min_gap 10 (and the gap
then counts every graphic, start to start), "max 20% graphics" / "graphics under 20 %" -> max_graphics_pct 20, "no animation(s)" ->
max_graphics_pct 0. The member's words win.

  max_graphics_pct 25     graphics (full-screen devices + overlays) <= 25 % of the runtime
  min_gap 7               >= 7 s of face / b-roll between two full-screen devices
  breath 1.5              >= 1.5 s of face / b-roll between ANY two graphic beats (never back to back)
  min_face_broll_pct 70   face + b-roll >= 70 % of the runtime
  hook 3.0                the first graphic beat, if it starts in the first 3 s, is the hook: never trimmed
  strict false            true = trim like --strict

Build prints `[density] WARNING ...` with the offending beats; --strict (or "strict": true) drops the lowest-value graphics until the
limits hold: numbers (stat / counters / bars / digits in the text) and the hook are kept, decorative ones (stickers, emoji, slams,
type stages, tints, keyword lines) go first, b-roll is never removed. A beat with "keep": true is never trimmed.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re

DEFAULTS = {"max_graphics_pct": 25.0, "min_gap": 7.0, "breath": 1.5, "min_face_broll_pct": 70.0, "hook": 3.0, "strict": False, "gap_all": False}

NUMBER = {"stat", "glass_counter", "compare_bars", "bars", "time_roll", "rank_tiles", "big_number", "big_num", "tick_count", "glass_stat",
          "counter", "number", "money_count", "count_up"}
DECOR = {"sticker", "emoji", "slam", "type_stage", "tint_hit", "money_rain", "sparkle", "word_box", "tag_word", "select_text", "photo_flip",
         "icon_orbit", "hero_object", "spotlight", "keyword", "audience_grid", "bg_tint", "burn_tint", "police_flash", "views_pill", "arrow",
         "ring", "glow", "label", "type_word", "sticker_card", "mascot_peek", "big_pill", "x_pill", "bg_swap", "float_chip"}


# CAPTION LAYER (2026-10-21, Head Cast short presets): text layers that REPLACE the running captions or label the whole video - notebook's
# headline notes (the Ali Abdaal grammar: the note writes the spoken line at the top while the pill captions hide), essay's hook band,
# the tierlist board (on screen the whole video), techtest's price tag / badge (persistent tier labels). They are read like captions,
# not "animations", so they never count toward graphics %, the min gap or the breath rule (NEW_STYLES.md flags this conflict:
# notebook's notes are on screen ~60-80 % of the runtime by design). Every other device still counts.
CAPTION_LAYER = {"notes", "hook_band", "tier_board", "price_tag", "badge", "signature"}


# TALKFX (studio/talkfx: per-pixel effects on the speaker's own footage, beat type "talkfx"): kind camera (lean-in, slow-push) and
# grade (moody, a spotlight without text) are FOOTAGE like a punch-in - never counted; every other talkfx is a graphic overlay (graphics
# %, breath, gap_all) with the effect's own trim value (3 numbers / 2 information / 1 decorative); scene effects (gap_full: background
# replaced, frame rebuilt) also count toward min_gap like a full-screen device, while the face % is kept (the speaker stays on screen).
def _tfx(b):
    if b.get("type") != "talkfx":
        return None
    if not b.get("_tfx"):
        try:
            from studio import talkfx
            talkfx.annotate(b)
        except Exception:                                  # noqa: BLE001 - never break a build over the metadata
            b["_tfx"] = {"name": str(b.get("fx")), "kind": "graphic", "value": 1, "gap_full": False, "caps": "keep"}
    return b["_tfx"]


def _footage_fx(b):
    t = _tfx(b)
    return bool(t) and t.get("kind") in ("camera", "grade")


CAM_FX_NOTE_PCT = 30                                       # guard notes talkfx camera / grade effects over this share of the runtime


def _rules_text(slug_dir):
    """the member's rules for a project: its rules.txt / job.json options.rules + instructions. A sub-project with neither
    (Head Cast / Shorts Studio make projects/<slug>_1 ... <slug>_N and <slug>_long from projects/<slug>/job.json) reads its parent's."""
    txt = []
    f = os.path.join(slug_dir, "rules.txt")
    if os.path.exists(f):
        txt.append(open(f, encoding="utf-8", errors="ignore").read())
    j = os.path.join(slug_dir, "job.json")
    if not txt and not os.path.exists(j):                 # a sub-project: walk up <slug>_long / <slug>_2 -> <slug> (max 2 levels)
        d, name = os.path.dirname(os.path.abspath(slug_dir)), os.path.basename(os.path.abspath(slug_dir))
        for _ in range(2):
            if "_" not in name.strip("_"):
                break
            name = name.rsplit("_", 1)[0]
            pj = os.path.join(d, name, "job.json")
            if name and os.path.exists(pj):
                if os.path.exists(os.path.join(d, name, "rules.txt")):
                    txt.append(open(os.path.join(d, name, "rules.txt"), encoding="utf-8", errors="ignore").read())
                j = pj
                break
    if os.path.exists(j):
        try:
            o = (json.load(open(j, encoding="utf-8")) or {}).get("options") or {}
            for k in ("rules", "instructions"):
                if isinstance(o.get(k), str):
                    txt.append(o[k])
        except (ValueError, OSError):
            pass
    return "\n".join(txt)


_ANIM = r"(?:animations?|graphics?|effects?|devices?|motion graphics?|anims?|overlays?)"


def parse_rules(text):
    """the member's words -> limit overrides"""
    out = {}
    t = (text or "").lower()
    m = re.search(r"(?:max(?:imum)?\.?\s*|at most\s*|only\s*)?(?:1|one|une?)\s+" + _ANIM + r"\s*(?:every|per|each|a|toutes les|par|/)\s*~?\s*(\d+(?:[.,]\d+)?)\s*(?:s\b|sec|seconds?|secondes?)", t) or \
        re.search(r"(?:max(?:imum)?\.?|at most)\s+(?:1|one|une?)\s+(?:every|per|toutes les)\s*~?\s*(\d+(?:[.,]\d+)?)\s*(?:s\b|sec|seconds?|secondes?)", t)
    if m:                                                 # "1 animation / 10 s", the page default "(max one every ~8 s)"
        out["min_gap"] = float(m.group(1).replace(",", ".")); out["gap_all"] = True
    m = re.search(r"(?:max(?:imum)?\.?|at most|under|below|<=?)\s*(\d+(?:[.,]\d+)?)\s*%\s*(?:of\s+(?:the\s+)?(?:runtime|video)\s+)?" + _ANIM, t) or \
        re.search(_ANIM + r"\s*(?:under|below|at most|max(?:imum)?|<=?)\s*(\d+(?:[.,]\d+)?)\s*%", t)
    if m:
        out["max_graphics_pct"] = float(m.group(1).replace(",", "."))
    if re.search(r"\bno\s+" + _ANIM + r"\b", t) and "max_graphics_pct" not in out:
        out["max_graphics_pct"] = 0.0
    return out


def limits(slug_dir=None, *cfgs, strict=None):
    """DEFAULTS <- each cfg's "density" (file, then short) <- the member's rules text; strict=True forces trimming"""
    L = dict(DEFAULTS)
    for c in cfgs:
        if isinstance((c or {}).get("density"), dict):
            L.update(c["density"])
    r = parse_rules(_rules_text(slug_dir)) if slug_dir else {}
    L.update(r)
    L["_rules"] = r
    if strict:
        L["strict"] = True
    return L


def value(b):
    """trim priority: 3 = numbers (kept), 2 = information (lists, titles, UI, maps), 1 = decorative; the hook / keep:true = protected"""
    ty = b.get("type", "")
    if ty == "talkfx":
        return int((_tfx(b) or {}).get("value", 1))
    txt = " ".join(str(b.get(k, "")) for k in ("text", "word", "title", "value", "to", "label", "items"))
    if ty in NUMBER or (ty not in DECOR and re.search(r"\d", txt) and ty != "broll"):
        return 3
    return 1 if ty in DECOR else 2


def _union(spans):
    s = 0.0; cur = None
    for a, e in sorted(spans):
        if cur is None or a > cur[1]:
            if cur:
                s += cur[1] - cur[0]
            cur = [a, e]
        else:
            cur[1] = max(cur[1], e)
    return s + (cur[1] - cur[0] if cur else 0.0)


def _name(b):
    lab = b.get("text") or b.get("word") or b.get("title") or b.get("term") or b.get("value") or b.get("to") or b.get("emoji") or ""
    lab = str(lab)[:22]
    ty = b["type"] + (f":{b.get('fx')}" if b["type"] == "talkfx" else "")
    return f"#{b.get('k', '?')} {ty}{' ' + repr(lab) if lab else ''} {b['t']:.1f}-{b['e']:.1f}s"


def measure(beats, total, L=None):
    """beats: [{type, t, e, full, k, ...}] on the output timeline (b-roll = type "broll" / "kind": "broll")"""
    L = L or DEFAULTS
    total = max(float(total), 0.01)
    gfx = [b for b in beats if not _is_broll(b) and b.get("type") not in CAPTION_LAYER and not _footage_fx(b)]
    brl = [b for b in beats if _is_broll(b)]
    full_g = sorted([b for b in gfx if b.get("full")], key=lambda b: b["t"])
    g_pct = 100 * _union([(b["t"], b["e"]) for b in gfx]) / total
    b_pct = 100 * _union([(b["t"], b["e"]) for b in brl if b.get("full", True)]) / total
    fullcov = 100 * _union([(b["t"], b["e"]) for b in beats if b.get("full")]) / total
    face_pct = 100 - fullcov
    fg_pct = 100 * _union([(b["t"], b["e"]) for b in full_g]) / total
    probs = []
    if g_pct > L["max_graphics_pct"] + .5:
        probs.append(("pct", f"graphics {g_pct:.0f}% of the runtime > {L['max_graphics_pct']:.0f}%", gfx))
    if (100 - fg_pct) < L["min_face_broll_pct"] - .5:
        probs.append(("face", f"face + b-roll {100 - fg_pct:.0f}% < {L['min_face_broll_pct']:.0f}%", full_g))
    gaps = []
    seq = sorted(gfx, key=lambda b: b["t"]) if L.get("gap_all") else         sorted(full_g + [b for b in gfx if not b.get("full") and (_tfx(b) or {}).get("gap_full")], key=lambda b: b["t"])
    for x, y in zip(seq, seq[1:]):
        g = (y["t"] - x["t"]) if L.get("gap_all") else (y["t"] - x["e"])
        gaps.append(g)
        if g < L["min_gap"] - .05:
            probs.append(("gap", f"{_name(x)} -> {_name(y)}: {'only ' + format(g, '.1f') + ' s apart' if L.get('gap_all') else format(g, '.1f') + ' s of face between full-screen devices'} (min {L['min_gap']:g} s)", [x, y]))
    gs = sorted(gfx, key=lambda b: b["t"])
    for i, x in enumerate(gs):                                # back to back: < breath s of face / b-roll before the next graphic
        for y in gs[i + 1:]:
            if y["t"] >= x["e"] + L["breath"]:
                break
            if y["t"] >= x["t"] and y is not x:
                if not any(_is_broll(b) and b["t"] >= x["e"] - .05 and b["e"] <= y["t"] + .05 for b in brl):
                    probs.append(("b2b", f"{_name(x)} -> {_name(y)}: back to back ({max(0, y['t'] - x['e']):.1f} s of face between, min {L['breath']:g} s)", [x, y]))
    return {"total": total, "graphics_pct": round(g_pct, 1), "full_graphics_pct": round(fg_pct, 1), "broll_pct": round(b_pct, 1),
            "face_pct": round(face_pct, 1), "face_broll_pct": round(100 - fg_pct, 1), "n_graphics": len(gfx), "n_full": len(full_g),
            "n_broll": len(brl), "min_gap": round(min(gaps), 1) if gaps else None, "problems": probs}


def _is_broll(b):
    return b.get("type") == "broll" or b.get("kind") == "broll"


def _hook(beats, L):
    """the hook graphic = the FIRST graphic beat, if it starts in the first `hook` s"""
    g = sorted((b for b in beats if not _is_broll(b) and not _footage_fx(b)), key=lambda b: b["t"])
    return g[0] if g and g[0]["t"] < L["hook"] else None


def _protected(b, L, hook=None):
    return _is_broll(b) or b.get("keep") is True or b is hook or value(b) >= 3


def trim(beats, total, L):
    """drop the lowest-value graphics until the limits hold -> (kept beats, removed beats, final measure)"""
    beats = list(beats); removed = []
    hook = _hook(beats, L)
    for _ in range(200):
        m = measure(beats, total, L)
        if not m["problems"]:
            break
        cand = {}
        for kind, _msg, bs in m["problems"]:
            for b in bs:
                if _protected(b, L, hook):
                    continue
                w = 3.0 if kind in ("gap", "b2b") else 1.0
                cand[id(b)] = (cand.get(id(b), (0, b))[0] + w, b)
        if not cand:
            break
        # lowest value first; among equals the most-involved, then auto beats, then the longer one (frees more runtime)
        sc, b = min(cand.values(), key=lambda x: (value(x[1]), -x[0], 0 if x[1].get("auto") else 1, -(x[1]["e"] - x[1]["t"])))
        beats = [x for x in beats if x is not b]; removed.append(b)
    return beats, removed, measure(beats, total, L)


def summary(m):
    return (f"graphics {m['graphics_pct']:.0f}% ({m['n_graphics']} beats, {m['n_full']} full-screen = {m['full_graphics_pct']:.0f}%), "
            f"b-roll {m['broll_pct']:.0f}% ({m['n_broll']}), face {m['face_pct']:.0f}%, face + b-roll {m['face_broll_pct']:.0f}%"
            + (f", tightest gap {m['min_gap']:.1f}s" if m["min_gap"] is not None else ""))


def guard(tag, beats, total, L, out=None):
    """print the measure + WARNINGs; strict -> trim. Returns (kept beats, removed beats, before, after). out = a json path for the report"""
    m0 = measure(beats, total, L)
    lim = f"limits: graphics <= {L['max_graphics_pct']:g}%, {'every graphic' if L.get('gap_all') else 'full-screen devices'} >= {L['min_gap']:g} s apart, " \
          f"breath {L['breath']:g} s, face + b-roll >= {L['min_face_broll_pct']:g}%" + (f" (member rules: {L['_rules']})" if L.get("_rules") else "")
    print(f"[density] {tag}: {summary(m0)}")
    cam_pct = 100 * _union([(b["t"], b["e"]) for b in beats if _footage_fx(b)]) / max(float(total), 0.01)
    if cam_pct > CAM_FX_NOTE_PCT:                          # footage, not graphics (never trimmed) - but no longer an accent
        print(f"[density] note: talking-head camera moves / grades (lean-in, slow push, moody, a plain spotlight) cover {cam_pct:.0f}% of "
              f"the runtime - they count like punch-ins, not graphics, so the limits above never trim them; past ~{CAM_FX_NOTE_PCT}% they stop "
              f"reading as accents: keep them on the key lines")
    kept, removed, m1 = beats, [], m0
    if m0["problems"]:
        for _k, msg, _b in m0["problems"]:
            print(f"[density] WARNING {msg}")
        if L.get("strict"):
            kept, removed, m1 = trim(beats, total, L)
            for b in removed:
                print(f"[density] strict: removed {_name(b)} (value {value(b)})")
            print(f"[density] {tag} after --strict: {summary(m1)}")
            for _k, msg, _b in m1["problems"]:
                print(f"[density] still: {msg} (protected: numbers / the hook / keep:true - fix by hand)")
        else:
            print(f"[density] {lim} -> fix the beats, or build with --strict to trim the decorative ones")
    else:
        print(f"[density] ok ({lim})")
    if out:
        strip = lambda m: {k: v for k, v in m.items() if k != "problems"} | {"problems": [p[1] for p in m["problems"]]}
        try:
            json.dump({"limits": {k: v for k, v in L.items()}, "before": strip(m0), "after": strip(m1), "removed": [_name(b) for b in removed]},
                      open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        except OSError:
            pass
    return kept, removed, m0, m1
