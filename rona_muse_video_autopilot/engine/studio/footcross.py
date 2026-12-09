# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""What crosses the cut (the image engine, build-order step 2c) - ON since image engine release 2 (2026-12-08): studio/flags.py
footcross() (FOOTCROSS_DEFAULT True; RONA_FOOTCROSS=0 or RONA_FOOTDESIGN=0 turns it off). Off: this module is never imported (footdesign.py
reaches it only inside its functions, and only with the switch on) - the plan, the pages and the exports are FOOTDESIGN's (and
FOOTBED's), byte for byte.

What it does - the reference study's mechanics in the member's own skin (the profile's: type, palette, stage, edge, tempo, anchor; the
neutral only where it is silent):
  bridge   a number (count_up / stat_line / corner_stat), a name (name_role) or a tag (caps_pill / tag_pair) that design on the
           footage draws on a footage clip - or a said number it did not redraw (left out, or kept as planned: E3) only because it is
           said too near its cut (rescued), or the earlier value of a same-measure pair it split (a lead) - keeps its exact place and box over up to 3 more clean footage
           clips or plain photos while its sentence runs: born on its word near the cut, gone within 1 s of its sentence's end (1-3 s
           after its last cut), 5-9 s in all, one at a time, about 6 per 10 minutes over the whole video (or the profile's filed
           rate), 30 s apart; never a comparison, never a strap
  change   a member carrying a planner stat of the same measure, said over it: the value changes in place on its word - its
           changing digit columns roll, it counts or it swaps (the profile's number tempo; a year arrives whole and rolls only its
           changing digits, never counted from 0), the label swaps with it, the box never moves; at most 4 animated layers in one
           change (a colour step becomes a set, then the change a swap)
  band     (filed only: seen in one skin, never a default) a planner list of 3-5 steps of at most 4 words said in order over 2-5
           clips: ONE band along the bottom third (the filed height), sliding up once, each step lighting on its word and the one
           before it dimming; the captions silent under it; bands 300 s apart
The record (pixel-free, the WHOLE video, after 2a's picks and 2b's beds): picks[first]["x"] (times from the first shot's start),
members {"u": first} beside whatever 2a wrote there, rec["nocross"] {id: why}. The page (draw_groups): a group is placed ONCE over
its members' frames (each through its own camera - a photo's still move included) and drawn on the top track (track 12) through
the drawer's own html_js (footdesign_draw) plus its own changes - never a second video, never an image; a render part's join
carries it in its built state: the page holding its first shot notes its box, the next page draws it from 0 at rest where that
note put it, or it leaves on the join's cut. Seek-safe: literal times only, every strip tween immediateRender:false, no tween within
0.1 s of a cut of its group (any cut may become a part join).
The member's own rules (footdesign.member_rules, fix round 2026-12-08): rules that forbid or limit graphics = no crossing at all
(footdesign never calls groups() for such a video)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import hashlib
import json
import math
import os
import re

from studio import footdesign as F
from studio import footdesign_draw as D

BORN = 2.5                         # a hold-only bridge's word lies within 2.5 s of its cut (bridge_overlay)
MIN_INTO = 0.8                     # its sentence runs 0.8 s into a member (2b's)
FOLLOW = 3                         # members after the first shot (1-3 cuts)
BAND_FOLLOW = 4                    # a band's shots: 5 at most
LIFE_X = (5.0, 9.0)                # rule 16: a crossing lives 5-9 s
AFTER_CUT = (1.0, 3.0)             # it leaves 1-3 s after its last cut
REST = 0.1                         # no tween within 0.1 s of any cut
GAP_X = 30.0                       # s between two crossings' landings (rule 6)
ROLL_S = 1.0                       # the neutral roll (the library: "each digit column rolls for about 1 s")
SWAP_S = 0.3
MIN_CHANGE = {"roll": 0.5, "count": 0.35, "swap": 0.3}
LAYERS = 4                         # rule 27: animated layers in one change
BAND_LIFE = 16.0
BAND_STEPS = (3, 5)
BAND_WORDS = 4
BAND_GAP = 300.0
BAND_H = 0.30                      # allowed 0.22-0.36 of the frame's height
DONE = 0.55                        # a step behind the lit one
YEAR = (1000, 2199)
FACE_W = 0.10                      # a face this wide (share of W) centred in the band's third stops it
HOLD = 9.0                         # the neutral hold (s)
RATE = 6                           # the neutral rate: crossings in 10 minutes (the tables' ceiling)
CARDS = {"count_up": "number", "stat_line": "number", "corner_stat": "number", "name_role": "name", "caps_pill": "tag", "tag_pair": "tag"}
LATE = ("its number is said too late in its shot", "too short in its own shot")
SPLIT = LATE + (f"numbers on footage at least {F.NUM_GAP:g} s apart", "the shot beside it is labelled already")
NO_BAND = "the profile files no step band (a device seen in one skin is never a default)"
CHANGED = "the shots changed since the pick"
KEYS = ("bridges", "rescued", "leads", "changes", "bands", "steps", "crossed_cuts")


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _warn(log, key, val, use):
    F._say(log, f"[footdesign] WARNING footage_text.cross{'.' + key if key else ''} {val!r} is not usable - the neutral's {use}")


# ------------------------------------------------------------------ the skin: the filed slot footage_text["cross"]
def slot(plan, prof, log=None):
    """the cross slot (the profile's number tempo for the neutral change) -> {"none", "bridge", "change", "roll_s", "label",
    "second", "hold", "rate", "band", "src"}; a bad value: one WARNING line, the neutral's"""
    ft = plan.get("footage_text") if isinstance(plan, dict) and isinstance(plan.get("footage_text"), dict) else {}
    cr = ft.get("cross")
    nt = prof["tempo"]["number"]
    rec = {"none": False, "bridge": True, "change": {"roll": "roll", "count": "count", "whole": "swap"}.get(nt, "count"),
           "roll_s": ROLL_S, "label": "swap", "second": "ink", "hold": HOLD, "rate": float(RATE), "band": None,
           "src": {k: "neutral" for k in ("bridge", "change", "roll_s", "label", "second", "hold", "rate", "band")}}
    if cr is None:
        return rec
    if isinstance(cr, str) and cr.strip().lower() == "none":
        rec.update(none=True, bridge=False)
        rec["src"] = {k: "filed" for k in rec["src"]}
        return rec
    if not isinstance(cr, dict):
        _warn(log, "", cr, "crossings")
        return rec

    def take(key, ok, use, conv=lambda v: v):
        if key not in cr:
            return
        v = cr[key]
        if ok(v):
            rec[key] = conv(v)
            rec["src"][key] = "filed"
        else:
            _warn(log, key, v, use)
    num = lambda lo, hi: (lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= float(v) <= hi)
    take("bridge", lambda v: isinstance(v, bool), "true")
    take("change", lambda v: v in ("roll", "count", "swap"), rec["change"])
    take("roll_s", num(0.6, 1.6), f"{ROLL_S:.1f} s", float)
    take("label", lambda v: v in ("swap", "keep"), "swap")
    take("second", lambda v: v in ("ink", "accent"), "ink")
    take("hold", num(5.0, 9.0), f"{HOLD:.0f} s", float)
    take("rate", num(1.0, 8.0), f"{RATE} in 10 minutes", float)
    if "band" in cr:
        rec["band"] = _band(cr["band"], prof, log)
        if rec["band"] is not None:
            rec["src"]["band"] = "filed"
    return rec


def _band(bd, prof, log):
    """the filed step band -> its values (neutrals where it is silent) or None (no fill: no band)"""
    if not isinstance(bd, dict):
        _warn(log, "band", bd, "no step band")
        return None
    if not D.hex_ok(bd.get("fill")):
        _warn(log, "band.fill", bd.get("fill"), "no step band (a band needs its fill)")
        return None
    pal = prof["palette"]
    ink = pal.get("ink") or "#FFFFFF"
    acc = pal.get("accent") or ink
    out = {"fill": bd["fill"], "fill2": bd["fill"], "line": acc, "num": acc, "lit": ink, "done": DONE, "height": BAND_H, "title": True,
           "in": "slide", "in_s": 0.4}

    def take(key, ok, use, conv=lambda v: v):
        if key not in bd:
            return
        v = bd[key]
        if ok(v):
            out[key] = conv(v)
        else:
            _warn(log, f"band.{key}", v, use)
    num = lambda lo, hi: (lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= float(v) <= hi)
    take("fill2", D.hex_ok, out["fill2"])
    take("line", D.hex_ok, out["line"])
    take("num", D.hex_ok, out["num"])
    take("lit", D.hex_ok, out["lit"])
    take("done", num(0.3, 0.8), f"{DONE}", float)
    take("height", num(0.22, 0.36), f"{BAND_H}", float)
    take("title", lambda v: isinstance(v, bool), "true")
    take("in", lambda v: v in ("slide", "fade"), "slide")
    take("in_s", num(0.2, 0.8), "0.4 s", float)
    c = min(D.ratio(D.lum(out["lit"]), D.lum(out["fill"])), D.ratio(D.lum(out["lit"]), D.lum(out["fill2"])))
    if c < D.NEED:
        _warn(log, "band.lit", out["lit"], f"#FFFFFF (it reads {c:.1f}:1 on the band's fill)")
        out["lit"] = "#FFFFFF"
    return out


def line(rc):
    """the recipe's provenance in one line (the logs)"""
    if rc.get("none"):
        return "the profile files no crossing"
    s = rc["src"]
    b = rc.get("band")
    return (f"bridges {'on' if rc['bridge'] else 'off'} ({s['bridge']}), change {rc['change']} ({s['change']}), roll {rc['roll_s']:.1f} s "
            f"({s['roll_s']}), label {rc['label']} ({s['label']}), second {rc['second']} ({s['second']}), hold {rc['hold']:g} s ({s['hold']}), "
            f"rate {rc['rate']:g} in 10 min ({s['rate']}), " + (f"step band {b['fill']} {b['height']:.2f} ({s['band']})" if b else "no step band"))


# ------------------------------------------------------------------ values
def is_year(v, u=""):
    """an integer 1000-2199 with no prefix, unit or decimals"""
    if str(u or "").strip() or isinstance(v, bool):
        return False
    raw = str(v).strip()
    if not re.fullmatch(r"\d{4}", raw):
        return False
    return YEAR[0] <= int(raw) <= YEAR[1]


def shown(v, dec, yr):
    """the value as the page writes it: a year as said ("2019", never "2,019"), anything else through the drawer's fmt"""
    return str(int(round(float(v)))) if yr else D.fmt(v, dec)


def _vt(tx):
    """a planner value's parts as the page shows it -> {"pre", "s", "suf", "tight", "num", "dec", "yr", "text"} or None (no number)"""
    p = D.num_parts((tx or {}).get("v"))
    if p is None:
        return None
    unit = str((tx or {}).get("u") or "").strip()
    pre, v, dec, suf = p
    if "$" in unit and not pre:
        pre, unit = "$", unit.replace("$", "").strip()
    suf = (suf + (" " if suf and unit else "") + unit).strip() if unit else suf
    yr = is_year(tx.get("v"), tx.get("u"))
    s = shown(v, dec, yr)
    tight = suf in ("%",) or (len(suf) == 1 and suf.isalpha())
    return {"pre": pre, "s": s, "suf": suf, "tight": tight, "num": v, "dec": dec, "yr": yr,
            "text": f"{pre}{s}{suf if tight else (' ' + suf if suf else '')}"}


def strips(texts, values=None, lap=False):
    """the rolling digit columns of a value shown as texts[0], texts[1] ... (same length, same non-digit characters) -> per changing
    column {"j", "cells", "pos", "lap"}: its cells (d0 + p) mod 10 over every position p it visits (a rise forward, a fall
    backward; a roll-in lap from p = -(10 + d0)), the cell index of each value, the lap's start cell (or None)"""
    if not texts or any(len(t) != len(texts[0]) for t in texts):
        return []
    vals = list(values) if values else [_f(re.sub(r"[^\d.]", "", t)) for t in texts]
    out = []
    for j, ch in enumerate(texts[0]):
        if not ch.isdigit() or any(not t[j].isdigit() for t in texts):
            continue
        ds = [int(t[j]) for t in texts]
        ps = [0]
        for k in range(1, len(ds)):
            rise = vals[k] >= vals[k - 1]
            ps.append(ps[-1] + ((ds[k] - ds[k - 1]) % 10 if rise else -((ds[k - 1] - ds[k]) % 10)))
        lp = -(10 + ds[0]) if lap else None
        if lp is None and all(p == 0 for p in ps):
            continue                                   # (an unchanged column: plain text)
        lo, hi = min(ps + ([lp] if lp is not None else [])), max(ps)
        out.append({"j": j, "cells": [(ds[0] + p) % 10 for p in range(lo, hi + 1)], "pos": [p - lo for p in ps],
                    "lap": (lp - lo) if lp is not None else None})
    return out


def _yp(i, n):
    return -100.0 * i / max(1, n)


# ------------------------------------------------------------------ the chooser (slice: the WHOLE video, pixel-free)
def rescue(s, shots, reg, plan, words, prof, seed, total, end):
    """2a's own builder for a number said too near its cut: footdesign._cands over the shot alone with its END moved to the group's
    end (the stand-ins have no source: _cands skips them; the shot keeps its real start) -> 2a's d shape (times from the shot's
    start) or None"""
    st = _f(s.get("start"))
    cands = F._cands([{"id": "_fc0", "start": 0.0}, s, {"id": "_fc1", "start": float(end)}], reg, plan, words, prof, seed, total)[0]
    c = next((c for c in cands if c["sid"] == str(s.get("id")) and c["kind"] == "number"), None)
    if c is None:
        return None
    d = {"kind": c["kind"], "form": c["form"], "ks": c["ks"], "type": c["type"], "fp": c["fp"], "a": round(c["a"] - st, 3),
         "b": round(c["b"] - st, 3), "w": round(c["w"] - st, 3), "tx": c["tx"], "why": c["why"]}
    if c.get("c"):                                     # (as 2a's choose writes a number: its count window, or whole; a year)
        d["c"] = [round(c["c"][0] - st, 3), round(c["c"][1] - st, 3)]
    if c.get("whole"):
        d["whole"] = True
    d["year"] = bool(c.get("year"))
    return d


def steps(o, s, words, t0, t_end, where=None):
    """a band's steps: every item's word found in order - the first in its own shot at or after t0, each next 0.3 s after the one
    before and before t_end -> ([(text, word time, shot id)], why or None)"""
    its = [it for it in (o.get("items") or []) if isinstance(it, dict) and str(it.get("text") or "").strip()]
    if not BAND_STEPS[0] <= len(its) <= BAND_STEPS[1]:
        return [], "a band needs 3 to 5 steps"
    for q, it in enumerate(its, 1):
        if len(str(it["text"]).split()) > BAND_WORDS:
            return [], f"step {q} has more than 4 words"
    se1 = _f(s.get("_se"), t_end)
    out, prev = [], None
    for q, it in enumerate(its, 1):
        w = str(it.get("at_word") or str(it["text"]).split()[0])
        t = F._find(words, w, t0, se1) if prev is None else F._find(words, w, prev + 0.3, t_end)
        if t is None:
            return out, f"step {q}'s word '{w}' is not said in order"
        out.append((str(it["text"]).strip(), round(t, 3), where(t) if where else None))
        prev = t
    return out, None


def index(picks):
    """{shot id: first} for every first shot and member of a 2c group (2b's bed followers excluded: their "u" holds a bed's anchor)"""
    out = {}
    for sid, p in (picks or {}).items():
        if isinstance(p, dict) and isinstance(p.get("x"), dict):
            out[str(sid)] = str(sid)
            for m in p["x"].get("f") or []:
                out.setdefault(str(m), str(sid))
    for sid, p in (picks or {}).items():
        if isinstance(p, dict) and p.get("u") is not None and str(sid) not in out:
            tg = (picks.get(str(p["u"])) or {}) if isinstance(picks, dict) else {}
            if isinstance(tg.get("x"), dict) and str(sid) in [str(m) for m in tg["x"].get("f") or []]:
                out[str(sid)] = str(p["u"])
    return out


def fix_groups(fixed, frozen):
    """parts_pass: a group touching a frozen part is kept whole - a fixed member fixes its first shot, a fixed first shot every
    member; until nothing is added -> how many were added"""
    n = 0
    while True:
        add = {}
        for sid, p in list(fixed.items()):
            if not isinstance(p, dict):
                continue
            if p.get("u") is not None:
                u = str(p["u"])
                fp_ = frozen.get(u)
                if u not in fixed and isinstance(fp_, dict) and isinstance(fp_.get("x"), dict):
                    add[u] = fp_
            if isinstance(p.get("x"), dict):
                for m in p["x"].get("f") or []:
                    if str(m) not in fixed and str(m) not in add:
                        add[str(m)] = frozen.get(str(m)) if isinstance(frozen.get(str(m)), dict) else {"u": sid}
        add = {k: v for k, v in add.items() if k not in fixed}
        if not add:
            return n
        for k, v in add.items():
            fixed[k] = json.loads(json.dumps(v))
            n += 1


def stale(fixed, shots, base, slug, parts, todo, log=None):
    """parts_pass: a group kept whole for a part not built again, whose shot in a part built again changed since the pick - that page
    will not draw it (its check), so the frozen part would show half a crossing: the WARNING with its --only command, once per frozen
    part -> [(K, J)]"""
    part_of, built = {}, set()
    for j in range(1, int(parts) + 1):
        pj = os.path.join(str(base), f"{slug}_p{j}")
        pp = F._j(os.path.join(pj, "plan.json"))
        for s in (pp.get("shots") or []) if isinstance(pp, dict) else []:
            if isinstance(s, dict):
                part_of.setdefault(str(s.get("id")), j)
        if j not in todo and os.path.isfile(os.path.join(pj, "hf", "index.html")):
            built.add(j)
    by = {str(s.get("id")): s for s in shots or [] if isinstance(s, dict)}

    def same(sid, k, typ, fp):
        ovs = (by.get(str(sid)) or {}).get("overlays") or []
        k = int(k)
        return 0 <= k < len(ovs) and isinstance(ovs[k], dict) and ovs[k].get("type") == typ and str(F._fp(ovs[k])) == str(fp)
    out = []
    for sid, p in sorted(fixed.items(), key=lambda kv: F._idkey(kv[0])):
        x = p.get("x") if isinstance(p, dict) else None
        if not isinstance(x, dict):
            continue
        grp = [str(sid)] + [str(m) for m in x.get("f") or []]
        bad = next((str(c[0]) for c in x.get("c") or [] if isinstance(c, list) and len(c) >= 4 and not same(*c[:4])), None)
        kd, kp = keeper(x, fixed), x.get("kp")
        if bad is None and kd is not None and kp is not None:
            ovs = (by.get(str(kp)) or {}).get("overlays") or []
            ks = [int(k) for k in kd.get("ks") or []]
            if (any(not 0 <= k < len(ovs) or not isinstance(ovs[k], dict) for k in ks)
                    or "|".join(F._fp(ovs[k]) for k in ks) != str(kd.get("fp") or "")):
                bad = str(kp)
        k_ = part_of.get(bad) if bad is not None else None
        if k_ is None or k_ in built:                  # (unchanged, or changed in a frozen part: that page plays it as built)
            continue
        for j in sorted({part_of[m] for m in grp if part_of.get(m) in built}):
            lo, hi = min(k_, j), max(k_, j)
            F._say(log, f"[footdesign] WARNING part {j} shows shot {sid}'s crossing as it was built and shot {bad} changed since: "
                        f"render parts {lo} and {hi} again (python -m studio.render_parts {slug} --only {lo},{hi})")
            out.append((k_, j))
    return out


def _zero():
    return {"bridges": 0, "rescued": 0, "leads": 0, "changes": {"roll": 0, "count": 0, "swap": 0}, "bands": 0, "steps": 0, "crossed_cuts": 0}


def _tally(picks):
    c = _zero()
    for p in (picks or {}).values():
        x = p.get("x") if isinstance(p, dict) else None
        if not isinstance(x, dict):
            continue
        c["crossed_cuts"] += len(x.get("f") or [])
        if x.get("k") == "band":
            c["bands"] += 1
            c["steps"] += len(x.get("st") or [])
            continue
        c["bridges"] += 1
        if "d" in x and "kp" not in x:
            c["rescued"] += 1
        for ch in x.get("ch") or []:
            if ch[2] in c["changes"]:
                c["changes"][ch[2]] += 1
    for sid, p in (picks or {}).items():
        x = p.get("x") if isinstance(p, dict) else None
        if isinstance(x, dict) and x.get("k") == "bridge" and x.get("kp") is not None and str(x["kp"]) != str(sid):
            c["leads"] += 1
    return c


def _gfp(ids, kfp, cs, v, w, st):
    raw = json.dumps([[str(i) for i in ids], str(kfp or ""), [str(c[3]) for c in cs], v, w, st], sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def _said(words, d, st, se):
    """the card's word: a number its value (or its at_word), a label its at_word or first word found over its shot -> time or None"""
    tx = d.get("tx") or {}
    if d["kind"] == "number":
        return F._find_num(words, tx.get("v"), st, se)
    t = F._find(words, (tx.get("n") or tx.get("t") or "").split()[0] if (tx.get("n") or tx.get("t")) else "", st, se)
    return t


def _label_word(d):
    tx = d.get("tx") or {}
    if d["kind"] == "name":
        ws = re.findall(r"[^\W\d_]+", str(tx.get("n") or ""))
        return ws[-1] if ws else None
    ws = [w for w in re.findall(r"[^\W\d_]+", str(tx.get("t") or "")) if len(w) >= 4]
    return max(ws, key=len) if ws else None


def _subject(s, word):
    if not word:
        return False
    txt = " ".join(str(x) for x in [s.get("must_show"), s.get("must_show_en")] + list(s.get("queries") or []) if x)
    return re.search(r"(?<![^\W_])" + re.escape(word.casefold()) + r"(?![^\W_])", txt.casefold()) is not None


def _stat(s):
    """(k, overlay) of the ONE planner stat a member may give, or None"""
    got = [(k, o) for k, o in enumerate(s.get("overlays") or []) if isinstance(o, dict) and o.get("type") == "stat"]
    return got[0] if len(got) == 1 else None


def _designed(s):
    return s.get("kind") in ("card", "screenshot") or isinstance(s.get("card"), dict) or bool(s.get("template")) or (
        isinstance(s.get("photofx"), dict) and bool(s["photofx"].get("type")))


def groups(picks, shots, reg, plan, words, prof, counts, seed, fixed=None, total=None, log=None):
    """the crossings over the WHOLE video, pixel-free and deterministic, after 2a's choose and 2b's beds (fixed groups counted first):
    writes "x" on first shots and "u" on members, nothing else -> (nocross {id: why}, the 2c counts)"""
    from studio import gtakit as GK, stillmotion as SM
    words = [w for w in (words or []) if isinstance(w, dict)]
    shots = [s for s in shots or [] if isinstance(s, dict)]
    fixed = fixed or {}
    reg = reg if isinstance(reg, dict) else {}
    if total is None:
        total = max([_f(w.get("e")) + 0.4 for w in words[-1:]] + [_f(shots[-1].get("start")) + 3.0 if shots else 0.0])
    rc = slot(plan, prof, log)
    nocross = {}
    if prof["limits"]["limit"] == "none" or not shots:
        return nocross, _tally(picks)
    T = []
    for i, s in enumerate(shots):
        st = _f(s.get("start")) if i else 0.0
        se = _f(shots[i + 1].get("start")) if i + 1 < len(shots) else float(total)
        r = reg.get(str(s.get("id")))
        T.append({"i": i, "sid": str(s.get("id")), "s": s, "r": r, "st": st, "se": se})
    by = {t["sid"]: t for t in T}
    try:
        held = SM.held_text(shots, reg, plan)
    except Exception:                                  # noqa: BLE001 - no templates read: nothing held
        held = {}
    foot = [t for t in T if isinstance(t["r"], dict) and t["r"].get("file") and t["r"].get("kind", "video") == "video"
            and t["s"].get("kind") not in ("card", "screenshot")]
    order = {t["sid"]: n for n, t in enumerate(foot)}
    hook = {t["sid"] for t in foot if t["st"] < F.HOOK_S and t["se"] - t["st"] >= 2.6}    # (2a's own counting: choose())
    after = {t["sid"] for t in foot if t["st"] >= F.HOOK_S and t["se"] - t["st"] >= 2.6}
    dpick = lambda sid: (picks[sid]["d"] if isinstance(picks.get(sid), dict) and isinstance(picks[sid].get("d"), dict) else None)
    lab = {t["sid"] for t in foot if F._own_text(t["s"])} | {sid for sid in picks if dpick(sid) is not None}
    rate2a, c2a, n_a = prof["budget"]["rate"], (counts if isinstance(counts, dict) else {}), len(after)
    ceiling = c2a["ceiling"] if isinstance(c2a.get("ceiling"), int) else int(math.floor(n_a * F.CEIL + 1e-9))
    target = c2a["target"] if isinstance(c2a.get("target"), int) else int(math.floor(n_a * rate2a + 0.5))
    cap_h, cap_a = len(hook) // 3, min(target, ceiling)
    cap_x = ceiling                                    # (members counted too: 2a's own ceiling - one footage shot in three after the hook)
    nums = [by[sid]["st"] + _f(dpick(sid).get("w")) for sid in picks
            if sid in by and dpick(sid) is not None and dpick(sid)["kind"] == "number"]
    nums += [t["st"] for t in T if isinstance(t["s"].get("photofx"), dict) and t["s"]["photofx"].get("type") == "bignum"]
    num_form = F._form("number", prof, seed) is not None
    limit_x = max(1, int(round(rc["rate"] * float(total) / 600.0)))
    tin = _tin(prof)
    kept = []                                        # [(first, a, b, kind)] absolute
    held_lab = set()                                   # footage members and rescued / lead / band first shots counted as labelled
    added = set()                                      # the first shots 2c labels on its own (a rescued number, a lead, a band)
    for sid, p in fixed.items():                       # (the built parts' groups: as their pages play them, counted first)
        x = p.get("x") if isinstance(p, dict) else None
        if isinstance(x, dict) and str(sid) in by:
            t0 = by[str(sid)]["st"]
            kept.append((str(sid), t0 + _f(x.get("a")), t0 + _f(x.get("b")), x.get("k")))
            for m in x.get("f") or []:
                if str(m) in after:
                    held_lab.add(str(m))
            if "kp" not in x or str(x.get("kp")) != str(sid):
                held_lab.add(str(sid))
                added.add(str(sid))
            if x.get("k") == "bridge" and "d" in x and isinstance(x["d"], dict):
                nums.append(t0 + _f(x["d"].get("w")))
    taken = set(fixed)
    for t in T:                                        # (members of the fixed groups: never a first shot again)
        p = fixed.get(t["sid"])
        if isinstance(p, dict) and p.get("u") is not None:
            taken.add(t["sid"])

    def ceiling_ok(extra):
        return len({x for x in lab | held_lab | set(extra) if x in after}) <= cap_x

    def member(m, g, cur):
        """the first test member m fails (its stop words) or None; cur = the group so far"""
        s, r, sid = m["s"], m["r"], m["sid"]
        n = sid
        val = _stat(s) if g["num"] else None
        bare_s = dict(s, overlays=[o for k, o in enumerate(s.get("overlays") or []) if not (val and k == val[0])])
        is_foot = F.footage(s, r) and not F._own_text(s)
        is_photo = (isinstance(r, dict) and r.get("kind") == "image" and GK.plain(bare_s, r, strict=True)
                    and s.get("kind") not in ("card", "screenshot") and not s.get("template") and not isinstance(s.get("card"), dict))
        if not (is_foot or is_photo):
            return f"shot {n} is not a footage clip or a plain photo of its own"
        if isinstance(s.get("photofx"), dict) and s["photofx"].get("type"):
            return f"shot {n}'s photo has its own treatment (photofx): the crossing yields"
        if isinstance(s.get("drain"), dict):           # (release 2: the grey drain - its chooser runs before this one at every place -
            return f"shot {n}'s photo drains to grey on its line (the grey drain): the crossing yields"   # refuses a held text too)
        other = [o for k, o in enumerate(s.get("overlays") or []) if isinstance(o, dict) and o.get("type") != "icon" and not (val and k == val[0])]
        if other or (val and g["k"] == "band"):
            return f"shot {n} has text of its own"
        p = picks.get(sid) if isinstance(picks.get(sid), dict) else {}
        if (isinstance(p.get("d"), dict) and sid != g.get("kp")) or isinstance(p.get("x"), dict) or p.get("u") is not None:
            return f"shot {n} has a pick of its own"
        if m["i"] in held:
            return f"an earlier shot's text holds over shot {n}"
        if sid in fixed:
            return f"shot {n} is in a part already built"
        nx = T[m["i"] + 1] if m["i"] + 1 < len(T) else None
        if nx is not None and nx["sid"] not in cur["ids"]:
            if dpick(nx["sid"]) is not None:
                return f"the shot after {n} is labelled"
            if _designed(nx["s"]):
                return f"the shot after {n} is a designed picture: it stays a clean insert"
        vw = None
        if val:
            o = val[1]
            vw = F._find_num(words, o.get("value"), m["st"], m["se"])
        want = (F._sent_end(words, max(cur["lastw"], vw if vw is not None else -1.0)) or cur["lastw"]) + F.TAIL
        if want < m["st"] + MIN_INTO - 1e-9:
            return f"the sentence ends before shot {n}"
        if m["st"] + AFTER_CUT[0] > g["a"] + g["hold"] + 1e-9:
            return f"the crossing would pass {g['hold']:g} s"
        if g["k"] == "bridge" and not g["num"] and not any(_subject(s, g["lw"]) for _ in [0]):
            return f"shot {n} does not show the same subject"
        if val:
            o = val[1]
            tx = {"v": o.get("value"), "u": str(o.get("unit") or ""), "l": str(o.get("label") or "")}
            vt = _vt(tx)
            last = cur["vals"][-1]
            if (vt is None or last["vt"] is None or str(tx["u"]).strip().casefold() != str(last["tx"]["u"]).strip().casefold()
                    or vt["yr"] != last["vt"]["yr"] or abs(vt["num"] - last["vt"]["num"]) < 1e-9 or vw is None):
                return f"shot {n}'s number is another measure"
            mode = _mode(rc, last["vt"], vt)
            t1 = vw + 0.1
            dur = _dur(rc, prof, mode)
            t0 = max(m["st"] + REST, t1 - dur)
            if t1 - t0 < MIN_CHANGE[mode] - 1e-9 or t1 > m["se"] - REST + 1e-9:
                return f"shot {n}'s value is said too soon after its cut to change in place"
            if (rc["label"] == "keep" and rc["src"]["label"] == "filed" and tx["l"]
                    and tx["l"].strip().casefold() != str(cur["vals"][0]["tx"]["l"]).strip().casefold()):
                return f"shot {n}'s number has another label"
            m["_val"] = {"tx": tx, "vt": vt, "w": vw, "k": val[0], "o": o, "mode": mode, "t0": t0, "t1": t1, "cut": m["st"]}
        else:
            m["_val"] = None
        if not ceiling_ok([x["sid"] for x in cur["mem"] + [m] if x["sid"] in after and F.footage(x["s"], x["r"])]
                          + ([g["first"]] if g["kind"] != "card" else [])):
            return "the labelled ceiling (one footage shot in three)"
        m["_want"] = want
        return None

    def run(g, start_i, follow, need_kp=None):
        """members after the first shot -> (members, stop)"""
        cur = {"ids": {g["first"]}, "mem": [], "vals": [g["v0"]], "lastw": g["w0"]}
        stop = None
        j = start_i + 1
        while len(cur["mem"]) < follow and j < len(T):
            m = dict(T[j])
            if g.get("upto") is not None and m["st"] > g["upto"] + 1e-9:
                break
            why = member(m, g, cur)
            if why:
                stop = why
                break
            cur["mem"].append(m)
            cur["ids"].add(m["sid"])
            if m.get("_val"):
                cur["vals"].append({"tx": m["_val"]["tx"], "vt": m["_val"]["vt"], "w": m["_val"]["w"], "sid": m["sid"], "v": m["_val"]})
                cur["lastw"] = m["_val"]["w"]
            j += 1
        return cur, stop

    def ends(g, cur):
        """the element's end (absolute) and the members it keeps: b = min(want, a + hold, last cut + 3, group end - fade / cut);
        a bridge needs b >= its last cut + 1, else its last member is dropped"""
        while True:
            mem = cur["mem"]
            lastw = max([g["w0"]] + [m["_val"]["w"] for m in mem if m.get("_val")])
            want = (F._sent_end(words, lastw) or lastw) + F.TAIL
            gend = mem[-1]["se"] if mem else by[g["first"]]["se"]
            b = min(want, g["a"] + g["hold"], gend - (0.12 if g["ex"] == "fade" else 0.05))
            if g["ex"] == "cut" and b >= gend - 0.05 - F.ON_CUT:   # (2a's rule: it would leave just before the cut - it leaves with it)
                b = gend - 0.05
            if g["k"] == "bridge" and mem:
                b = min(b, mem[-1]["st"] + AFTER_CUT[1])
                if b < mem[-1]["st"] + AFTER_CUT[0] - 1e-9:
                    cur["dropped"] = mem[-1]["sid"]
                    mem.pop()
                    cur["vals"] = [v for v in cur["vals"] if v.get("sid") is None or v["sid"] in {m["sid"] for m in mem}]
                    continue
            return b

    def clash(a, b, k):
        for f0, ka, kb, kk in kept:
            if a < kb - 1e-9 and ka < b - 1e-9:
                return f"one crossing at a time (shot {f0}'s runs to {kb:.2f} s)"
        if k == "bridge":
            near = [ka for f0, ka, kb, kk in kept if kk == "bridge" and abs(a - ka) < GAP_X - 1e-9]
            if near:
                return f"a crossing again within 30 s (the last one {abs(a - max(near)):.1f} s before)"
            if sum(1 for x in kept if x[3] == "bridge") + 1 > limit_x:
                return f"crossings about {rc['rate']:g} in 10 minutes"
        else:
            near = [ka for f0, ka, kb, kk in kept if kk == "band" and abs(a - ka) < BAND_GAP - 1e-9]
            if near:
                return f"one step band in 5 minutes (the last one {abs(a - max(near)):.1f} s before)"
        return None

    def budget(t, w, lead=False):
        """2a's own rules for ONE more labelled footage shot (a lead: the hook cap and the ceiling only) -> why or None"""
        in_hook = t["sid"] in hook
        n_lab = len({x for x in lab | added if x in (hook if in_hook else after)})
        if in_hook and n_lab + 1 > cap_h:
            return "the hook: at most one labelled footage shot in three"
        if lead:
            return None if in_hook or ceiling_ok([t["sid"]]) else "the labelled ceiling (one footage shot in three)"
        if not in_hook and n_lab + 1 > cap_a:
            return f"the budget: about one labelled footage shot in {max(1, round(1 / rate2a))} after the hook"
        if any(abs(w - x) < F.NUM_GAP for x in nums):
            return f"numbers on footage at least {F.NUM_GAP:g} s apart"
        nxt = {T[t["i"] + 1]["sid"]} if t["i"] + 1 < len(T) else set()   # (its own members left out of 2a's neighbour rule)
        if any(abs(order.get(x, -99) - order.get(t["sid"], -9)) == 1 and x not in nxt for x in lab | added):
            return "the shot beside it is labelled already"
        return None

    for t in T:
        sid, s, r = t["sid"], t["s"], t["r"]
        if sid in taken or sid in fixed:
            continue
        p = picks.get(sid) if isinstance(picks.get(sid), dict) else {}
        d = p.get("d") if isinstance(p.get("d"), dict) else None
        if p.get("u") is not None:                     # (2b's bed follower: never a crossing)
            continue
        is_foot = F.footage(s, r) and not F._own_text(s)
        lists = [(k, o) for k, o in enumerate(s.get("overlays") or []) if isinstance(o, dict) and o.get("type") == "list"]
        left = (p.get("off") or []) + (p.get("kept") or [])   # (E3: what 2a left out AND what it kept as planned - a drawn group turns
        #                                                       its "c" overlays off, a group that falls back leaves a kept one as planned)
        if rc.get("none"):
            if (d is not None and d.get("form") in CARDS) or (is_foot and lists) or (is_foot and d is None and any(
                    isinstance(x, list) and len(x) >= 3 and x[1] == "stat" and x[2] in LATE for x in left)):
                nocross[sid] = "the profile files no crossing"
            continue
        band_wait = None
        # ---- the step band (filed only)
        if is_foot and lists:
            own_list = d is None or (d.get("kind") == "list" and [int(x) for x in d.get("ks") or []] == [int(lists[0][0])])
            if own_list and d is not None and isinstance(d.get("bed"), dict):
                nocross[sid] = "a bed holds this card (2b)"   # (a bed's card never crosses: 2b's anchor stays 2b's)
                continue
            if own_list:
                g, why = _band_try(t, lists[0], d, rc, prof, words, T, run, clash)
                if g is None:
                    if why:
                        nocross[sid] = why
                    continue
                _write(g, g["cur"], rc, prof, picks, t, shots, reg, plan, words, seed, total)
                _keep(g, g["cur"], kept, taken, held_lab, added, after)
                continue
            if rc.get("band") is not None and prof["limits"]["limit"] != "small":
                band_wait = f"shot {sid} carries its own card: the band waits"
        # ---- a bridge: a card, a lead, a rescued number
        g, why = None, None
        nx = T[t["i"] + 1] if t["i"] + 1 < len(T) else None
        offs = [x for x in left if isinstance(x, list) and len(x) >= 3 and x[1] == "stat"]
        if d is not None:
            if d.get("form") == "stat_strap":
                why = "a strap stays in its shot"
            elif d.get("form") not in CARDS:
                why = band_wait
            elif isinstance(d.get("bed"), dict):
                why = "a bed holds this card (2b)"
            else:
                w0 = _said(words, d, t["st"], t["se"])
                if w0 is None:
                    why = "its number is not said over its shot" if d["kind"] == "number" else "its label's word is not said over its shot"
                else:
                    g = {"k": "bridge", "kind": "card", "first": sid, "kp": sid, "d": d, "num": d["kind"] == "number", "w0": w0,
                         "a": t["st"] + _f(d.get("a")), "ex": _ex(prof), "hold": rc["hold"], "lw": _label_word(d),
                         "c": [[_idv(sid), int(k), str(d.get("type")), str(F._fp((s.get("overlays") or [])[int(k)]))]
                               for k in d.get("ks") or [] if 0 <= int(k) < len(s.get("overlays") or [])]}
        elif is_foot and offs and num_form:
            k0 = int(offs[0][0])
            ovs = s.get("overlays") or []
            o0 = ovs[k0] if 0 <= k0 < len(ovs) and isinstance(ovs[k0], dict) else None
            if o0 is None:
                continue
            tx0 = {"v": o0.get("value"), "u": str(o0.get("unit") or ""), "l": str(o0.get("label") or "")}
            dn = dpick(nx["sid"]) if nx is not None else None
            same = False
            if (dn is not None and dn.get("kind") == "number" and dn.get("form") in CARDS and not isinstance(dn.get("bed"), dict)
                    and offs[0][2] in SPLIT and nx["sid"] not in taken and nx["sid"] not in fixed):
                v0_, v1_ = _vt(tx0), _vt(dn.get("tx") or {})
                same = (v0_ is not None and v1_ is not None
                        and tx0["u"].strip().casefold() == str((dn.get("tx") or {}).get("u") or "").strip().casefold()
                        and v0_["yr"] == v1_["yr"] and abs(v0_["num"] - v1_["num"]) > 1e-9)
            if not same and offs[0][2] not in LATE:
                continue                               # (2a's budget left it out and no same-measure card follows: no candidate)
            w0 = F._find_num(words, o0.get("value"), t["st"], t["se"])
            if w0 is None:
                why = "its number is not said over its shot"
            elif same:
                dv = rescue(s, shots, reg, plan, words, prof, seed, total, nx["se"])
                if dv is None:
                    why = "its number is not said over its shot"
                else:
                    why = budget(t, w0, lead=True)
                    if why is None:
                        g = {"k": "bridge", "kind": "lead", "first": sid, "kp": nx["sid"], "d": dn, "dP": dv, "num": True, "w0": w0,
                             "a": t["st"] + _f(dv.get("a")), "ex": _ex(prof), "hold": rc["hold"], "lw": None,
                             "c": [[_idv(sid), k0, "stat", str(F._fp(o0))]], "tx0": tx0}
            else:
                dv = rescue(s, shots, reg, plan, words, prof, seed, total, min(float(total), T[min(t["i"] + FOLLOW, len(T) - 1)]["se"]))
                if dv is None:
                    why = "its number is not said over its shot"
                else:
                    why = budget(t, w0)
                    if why is None:
                        g = {"k": "bridge", "kind": "rescued", "first": sid, "kp": None, "d": dv, "num": True, "w0": w0,
                             "a": t["st"] + _f(dv.get("a")), "ex": _ex(prof), "hold": rc["hold"], "lw": None,
                             "c": [[_idv(sid), k0, "stat", str(F._fp(o0))]], "tx0": tx0}
        else:
            if band_wait:
                nocross[sid] = band_wait
            continue
        if g is None:
            if why:
                nocross[sid] = why
            continue
        if not rc["bridge"]:
            nocross[sid] = "the profile files no bridge"
            continue
        if g["num"] and sum(1 for o in s.get("overlays") or [] if isinstance(o, dict) and o.get("type") == "stat") > 1:
            nocross[sid] = "two numbers on its shot: a comparison stays in its shot"
            continue
        g["tx0"] = g.get("tx0") or dict((g["d"].get("tx") or {}))
        g["v0"] = {"tx": g["tx0"], "vt": _vt(g["tx0"]) if g["num"] else None, "w": g["w0"], "sid": None}
        cur, stop = run(g, t["i"], FOLLOW)
        if g["kind"] == "lead" and (not cur["mem"] or cur["mem"][0]["sid"] != g["kp"]):
            nocross[sid] = stop or f"the sentence ends before shot {g['kp']}"
            continue
        if not cur["mem"]:
            nocross[sid] = stop or f"the sentence ends before shot {nx['sid'] if nx else sid}"
            continue
        g["ar"] = None                                 # (the first value's count / lap: 2a's own window of its first device, or whole)
        fd0 = g.get("dP") or g["d"]
        if (g["num"] and g["v0"]["vt"] is not None and not g["v0"]["vt"]["yr"] and prof["tempo"]["number"] != "whole"
                and isinstance(fd0.get("c"), list) and not fd0.get("whole")):
            g["ar"] = [t["st"] + _f(fd0["c"][0]), t["st"] + _f(fd0["c"][1])]
            if prof["tempo"]["number"] != "count" and any(c[2] == "swap" for c in _ladder(rc, cur["vals"], 0.0)):
                g["ar"] = None                         # (values in a stack: a lap cannot run in it - the first one arrives whole)
        if g["num"] and g["ar"] is None:
            g["a"] = _land(prof, t["st"], g["w0"])     # (it arrives whole - a year always: on its word with 2a's lead, never counted from 0)
        b = ends(g, cur)
        if not cur["mem"]:
            nocross[sid] = f"too short to cross its cut ({max(0.0, b - g['a']):.1f} s; a crossing lives 5-9 s)"
            continue
        if cur.get("dropped"):                         # (its sentence ends under 1 s into that shot: it leaves with the cut before it)
            stop = f"the sentence ends before shot {cur['dropped']}"
        ch = [v for v in cur["vals"][1:] if v.get("sid")]
        arr_end = g["ar"][1] if g["ar"] else None
        why = None
        if not ch and t["se"] - g["w0"] > BORN + 1e-9:
            why = f"said {t['se'] - g['w0']:.1f} s before its cut (a crossing is born within 2.5 s of it)"
        elif (F._sent_end(words, g["w0"]) or g["w0"]) < cur["mem"][0]["st"] + MIN_INTO - 1e-9:
            why = f"the sentence ends before shot {cur['mem'][0]['sid']}"
        elif max(g["a"] + tin, arr_end or 0.0) > t["se"] - REST + 1e-9:
            why = "its entrance would cross its cut"
        else:
            why = clash(g["a"], b, "bridge")
            if why is None and not LIFE_X[0] - 1e-9 <= b - g["a"] <= LIFE_X[1] + 1e-9:
                why = f"too short to cross its cut ({b - g['a']:.1f} s; a crossing lives 5-9 s)"
        if why:
            nocross[sid] = why
            continue
        g["b"], g["stop"] = b, stop
        _write(g, cur, rc, prof, picks, t, shots, reg, plan, words, seed, total)
        _keep(g, cur, kept, taken, held_lab, added, after)
        if g["kind"] == "rescued":
            nums.append(g["w0"])
    xc = _tally(picks)
    if log:
        first = min(nocross.items(), key=lambda kv: F._idkey(kv[0])) if nocross else None
        nb = sum(len(p["x"].get("f") or []) for p in picks.values() if isinstance(p, dict) and isinstance(p.get("x"), dict)
                 and p["x"].get("k") == "bridge")
        F._say(log, f"[footdesign] what crosses the cut: {xc['bridges']} bridges over {nb} cuts ({xc['changes']['roll']} rolls, "
                    f"{xc['changes']['count']} counts, {xc['changes']['swap']} swaps; {xc['rescued']} from a number said too near its "
                    f"cut, {xc['leads']} leads), {xc['bands']} step bands; {len(nocross)} with no crossing"
                    + (f" (the first: shot {first[0]} - {first[1]})" if first else "") + f" - the recipe: {line(rc)}")
    return nocross, xc


def _idv(sid):
    return F._idv(sid)


def _mode(rc, a, b):
    """how a value changes into the next: a year rolls; texts of another length or other non-digit characters swap; else the
    recipe's"""
    if a["yr"] and b["yr"]:
        return "roll"
    if len(a["s"]) != len(b["s"]) or re.sub(r"\d", "#", a["s"]) != re.sub(r"\d", "#", b["s"]):
        return "swap"
    return rc["change"]


def _land(prof, st, w):
    """2a's landing (footdesign._life) of a value that arrives whole: its word with the 0.25 s lead, the cut, or a set delay"""
    la = prof["tempo"]["lands"]
    if la == "word":
        a = w - F.LEAD
    elif la == "cut":
        a = st + F.FIRST
    else:
        a = min(st + max(float(la), F.FIRST), max(w - F.LEAD, st + F.FIRST))
    return max(a, st + F.FIRST)


def _ex(prof):
    """the element's exit as the record keeps it: "cut" where the profile files a hard exit, else "fade" (2a's 0.25 s fade)"""
    return "cut" if prof["tempo"].get("exit") == "cut" else "fade"


def on_cut(x, b, cuts):
    """does a bridge leave WITH a cut (its b one frame before the group's last cut, under a filed hard exit)? 2a's leave(): then no
    fade of its own - else its 0.25 s fade"""
    return x.get("ex") == "cut" and bool(cuts) and abs(float(cuts[-1]) - 0.05 - float(b)) < 1e-3


def _tin(prof):
    """the profile's entrance length (2a's enter(): a pop 0.3 s, a wipe 0.45 s, else its pace)"""
    way = prof["tempo"]["way"]
    return 0.30 if way == "pop" else 0.45 if way == "wipe" else float(prof["tempo"]["in"])


def _dur(rc, prof, mode):
    if mode == "roll":
        return float(rc["roll_s"])
    if mode == "count":
        return float(rc["roll_s"]) if rc["src"].get("roll_s") == "filed" else float(prof["tempo"]["count"])
    return SWAP_S


# ------------------------------------------------------------------ the chooser's pieces
WHY = {"card": "its sentence runs on over the next shots", "rescued": "a number said too near its cut for a card of its own",
       "lead": "the same measure said again on the next shot (a pair 2a split)",
       "band": "a process told across several clips, each step lit on its word"}


def _band_try(t, lst, d, rc, prof, words, T, run, clash):
    """a step band from shot t's planner list (filed only) -> (group, None) or (None, why)"""
    sid, s = t["sid"], t["s"]
    k, o = lst
    bd = rc.get("band")
    if prof["limits"]["limit"] == "small":
        return None, "a step band is no caption-size text"
    if bd is None:
        return None, NO_BAND
    if d is not None and [int(x) for x in d.get("ks") or []] != [int(k)]:
        return None, f"shot {sid} carries its own card: the band waits"
    s1 = dict(s, _se=t["se"])
    t_min = t["st"] + F.FIRST + bd["in_s"] + F.LEAD
    got, why = steps(o, s1, words, t_min, float("inf"))
    if why:
        return None, why
    a = got[0][1] - F.LEAD - bd["in_s"]
    got, why = steps(o, s1, words, t_min, a + BAND_LIFE)
    if why:
        return None, why
    if a + bd["in_s"] > t["se"] - REST + 1e-9:
        return None, "its entrance would cross its cut"
    if sum(1 for _x, w, _m in got if w >= t["se"] - 1e-9) < 2:
        return None, "its steps are said inside one shot: 2a's list"
    g = {"k": "band", "kind": "band", "first": sid, "kp": None, "d": None, "num": False, "w0": got[-1][1], "a": a, "ex": bd["in"],
         "hold": BAND_LIFE, "lw": None, "upto": got[-1][1], "c": [[_idv(sid), int(k), "list", str(F._fp(o))]], "lk": [_idv(sid), int(k)],
         "ti": str(o.get("kicker") or "").strip() if bd["title"] else ""}
    g["v0"] = {"tx": {}, "vt": None, "w": g["w0"], "sid": None}
    cur, stop = run(g, t["i"], BAND_FOLLOW)
    mem = cur["mem"]
    while True:
        gend = mem[-1]["se"] if mem else t["se"]
        said = [x for x in got if x[1] < gend - 1e-9]
        if len(said) < BAND_STEPS[0]:
            return None, "a band needs 3 steps on their words inside its shots"
        want = (F._sent_end(words, said[-1][1]) or said[-1][1]) + F.TAIL
        b = min(want, a + BAND_LIFE, gend - 0.05)
        ex = bd["in"]
        cuts = [m["st"] for m in mem] + [gend]
        hit = [c for c in cuts if b - bd["in_s"] - 0.02 - REST < c < b - 0.02 + REST]
        if hit:                                        # (its exit would meet a cut: it leaves with that cut)
            b, ex = min(hit) - 0.05, "cut"
        lights = _lights({"st": [[x[0], x[1] - t["st"], ""] for x in said], "o": [m["st"] - t["st"] for m in mem]})
        lit = [x for x, q in zip(said, lights) if t["st"] + q + 0.25 <= b - 0.02 + 1e-9]
        keep = [m for m in mem if m["st"] < b - 1e-9]
        if len(keep) < len(mem):
            mem = keep
            stop = stop or "its exit meets a cut"
            continue
        if len(lit) < BAND_STEPS[0]:
            return None, "a band needs 3 steps on their words inside its shots"
        break
    if not mem:
        return None, "its steps are said inside one shot: 2a's list"
    why = clash(a, b, "band")
    if why:
        return None, why
    where = lambda w: next((m["sid"] for m in reversed(mem) if m["st"] <= w + 1e-9), sid)
    cur["mem"] = mem
    g.update(b=b, ex=ex, stop=stop, steps=[(x[0], x[1], where(x[1])) for x in lit], cur=cur)
    return g, None


def _keep(g, cur, kept, taken, held_lab, added, after):
    """a written group counts from now on: its window, its shots taken, its labelled footage"""
    kept.append((g["first"], g["a"], g["b"], g["k"]))
    taken.add(g["first"])
    for m in cur["mem"]:
        taken.add(m["sid"])
        if m["sid"] in after:
            held_lab.add(m["sid"])
    if g["kind"] != "card":
        added.add(g["first"])
        held_lab.add(g["first"])


def _labs(ls):
    """the label each value shows: its own, or the one before it when it has none"""
    out, cur = [], ""
    for i, lab in enumerate(ls):
        if i == 0 or str(lab or "").strip():
            cur = str(lab or "")
        out.append(cur)
    return out


def _layers(mode, sa, sb, la, lb, tween):
    """rule 27: the animated layers of one change"""
    n = sum(1 for p, q in zip(sa, sb) if p != q and p.isdigit() and q.isdigit()) if mode == "roll" else 1 if mode == "count" else 2
    return n + (2 if la.casefold() != lb.casefold() else 0) + (1 if tween else 0)


def _ladder(rc, vals, st):
    """the changes after the first value -> [[t0, t1, mode, member id, "ink" | "accent" | "set"]] (from the first shot's start): the
    ladder above LAYERS sets the colour at t1, then makes the change a swap; once a value swaps, every change of the group swaps
    (one stack)"""
    labs = _labs([str(v["tx"].get("l") or "") for v in vals])
    modes = []
    for i in range(1, len(vals)):
        mv = vals[i]["v"]
        m = mv["mode"]
        if _layers(m, vals[i - 1]["vt"]["s"], vals[i]["vt"]["s"], labs[i - 1], labs[i], False) > LAYERS:
            m = "swap"
        modes.append(m)
    if "swap" in modes:
        modes = ["swap"] * len(modes)
    out, col = [], "ink"
    for i in range(1, len(vals)):
        mv = vals[i]["v"]
        m = modes[i - 1]
        tw = rc["second"] == "accent" and col == "ink"
        lay = _layers(m, vals[i - 1]["vt"]["s"], vals[i]["vt"]["s"], labs[i - 1], labs[i], tw)
        c = "ink" if rc["second"] != "accent" else ("set" if tw and lay > LAYERS else "accent")
        t1 = mv["t1"]
        t0 = mv["t0"] if m == mv["mode"] else max(mv["cut"] + REST, t1 - SWAP_S)
        out.append([round(t0 - st, 3), round(t1 - st, 3), m, str(vals[i]["sid"]), c])
        if c != "ink":
            col = "accent"
    return out


def _write(g, cur, rc, prof, picks, t, shots, reg, plan, words, seed, total):
    """the group into the record: picks[first]["x"], {"u": first} on its members (2a's picks there kept byte for byte)"""
    st = t["st"]
    mem = cur["mem"]
    ids = [m["sid"] for m in mem]
    r3 = lambda v: round(float(v), 3)
    x = {"k": g["k"], "f": ids, "o": [r3(m["st"] - st) for m in mem]}
    if g["kind"] == "rescued":
        x["d"] = rescue(t["s"], shots, reg, plan, words, prof, seed, total, mem[-1]["se"] if mem else t["se"]) or g["d"]
    elif g["k"] == "bridge":
        x["kp"] = g["kp"]
    x["a"], x["b"] = r3(g["a"] - st), r3(g["b"] - st)
    cs = [list(c) for c in g["c"]]
    if g["k"] == "bridge" and g["num"]:
        vals = cur["vals"]
        x["v"] = [v["tx"].get("v") for v in vals]
        x["w"] = [r3(v["w"] - st) for v in vals]
        x["l"] = [str(v["tx"].get("l") or "") for v in vals]
        x["u"] = str(vals[0]["tx"].get("u") or "")
        x["yr"] = bool(vals[0]["vt"] and vals[0]["vt"]["yr"])
        x["ch"] = _ladder(rc, vals, st)
        if g.get("ar"):                                # (2a's count window of the first value, kept: page, share and dry read it back)
            x["ar"] = [r3(g["ar"][0] - st), r3(g["ar"][1] - st)]
        for v in vals[1:]:
            c = [_idv(v["sid"]), int(v["v"]["k"]), "stat", str(F._fp(v["v"]["o"]))]
            if c not in cs:
                cs.append(c)
    elif g["k"] == "bridge":
        tx = g["d"].get("tx") or {}
        x["v"] = [str(tx.get("n") or tx.get("t") or "")]
        x["w"] = [r3(g["w0"] - st)]
        x["l"] = [str(tx.get("r") or tx.get("t2") or "")]
        x["u"] = ""
        x["yr"] = False
        x["ch"] = []
    else:
        x["st"] = [[txt, r3(w - st), str(mid)] for txt, w, mid in g["steps"]]
        x["ti"] = g["ti"]
        x["lk"] = g["lk"]
    x["c"] = cs
    x["ex"] = g["ex"]
    x["src"] = dict(rc["src"])
    x["why"] = WHY[g["kind"]] + ("; its value changes in place on its word" if x.get("ch") else "")
    if g.get("stop"):
        x["stop"] = g["stop"]
    kfp = "" if g["k"] == "band" else str(((x.get("d") if "d" in x else g["d"]) or {}).get("fp") or "")
    x["fp"] = _gfp(ids, kfp, cs, x.get("v"), x.get("w"), x.get("st"))
    picks.setdefault(g["first"], {})["x"] = x
    for m in ids:
        picks.setdefault(m, {})["u"] = g["first"]
    return x


# ------------------------------------------------------------------ the record read back (page, share, dry, report)
def keeper(x, picks):
    """the device that gives a bridge its form and skin: the keeper's 2a d, or the rescued number's own -> d or None"""
    if x.get("k") != "bridge":
        return None
    if "kp" in x:
        p = (picks or {}).get(str(x["kp"]))
        return p.get("d") if isinstance(p, dict) and isinstance(p.get("d"), dict) else None
    return x.get("d") if isinstance(x.get("d"), dict) else None


def texts(x):
    """a number bridge's values as the page shows them -> [_vt] (None: a value that is no number)"""
    return [_vt({"v": v, "u": x.get("u") or ""}) for v in x.get("v") or []]


def display(x, prof):
    """how a number bridge shows its values: "roll" (digit strips), "count" (one counting span), "swap" (a stack) or "whole" (a
    label, or a number standing still)"""
    if x.get("k") != "bridge" or not x.get("ch") and not any(texts(x)):
        return "whole"
    ts = texts(x)
    if any(v is None for v in ts):
        return "swap" if x.get("ch") else "whole"
    modes = {c[2] for c in x.get("ch") or []}
    if "swap" in modes:
        return "swap"
    if modes:
        return "roll" if modes == {"roll"} else "count"
    if x.get("yr") or prof["tempo"]["number"] == "whole":
        return "whole"
    return "roll" if prof["tempo"]["number"] == "roll" else "count"


def arrive(x, prof):
    """how the first value arrives -> ("whole" | "lap" | "count", c0, c1) (from the first shot's start): the window the chooser kept
    in x["ar"] - 2a's own count window of the first device (footdesign._count_window: a year, a whole tempo or no room = none, it
    arrives whole by the profile's entrance) - a lap of the digit strips or a count from 0"""
    ts = texts(x) if x.get("k") == "bridge" else []
    ar = x.get("ar")
    if (x.get("k") != "bridge" or not ts or ts[0] is None or x.get("yr") or prof["tempo"]["number"] == "whole"
            or not (isinstance(ar, list) and len(ar) == 2)):
        return "whole", None, None
    dp = display(x, prof)
    if dp == "swap" and prof["tempo"]["number"] != "count":
        return "whole", None, None
    return ("lap" if dp == "roll" else "count"), round(_f(ar[0]), 3), round(_f(ar[1]), 3)


def _lights(x):
    """a band's lights (from the first shot's start): each step's word - LEAD, moved to a cut + REST when it would meet that cut"""
    cuts = [float(o) for o in x.get("o") or []]
    out = []
    for _txt, w, _m in x.get("st") or []:
        t = float(w) - F.LEAD
        for c in cuts:
            if t < c + REST - 1e-9 and t + 0.25 > c - REST + 1e-9:
                t = c + REST
        out.append(round(t, 3))
    return out


def _strips(x, prof):
    """the group's digit strips (the same on every page) and its arrival -> (strips, arrival)"""
    arr = arrive(x, prof)
    if display(x, prof) != "roll":
        return [], arr
    ts = texts(x)
    return strips([v["s"] for v in ts], [v["num"] for v in ts], lap=arr[0] == "lap"), arr


def state(x, t, prof=None):
    """the rest state at time t (seconds from the group's first shot's start: a part join is a rest moment) -> {"i": the value
    shown, "pos": {column: cell}, "lab": the label shown (its run), "col": "ink" | "accent", "lit": steps lit, "cur": the current
    step or None}"""
    ch = x.get("ch") or []
    i = sum(1 for c in ch if float(c[1]) <= t + 1e-6)
    out = {"i": i, "col": "accent" if any(c[4] != "ink" for c in ch[:i]) else "ink"}
    runs = _runs(x)
    out["lab"] = runs[i] if i < len(runs) else (runs[-1] if runs else 0)
    pos = {}
    if prof is not None and x.get("k") == "bridge":
        sts, _arr = _strips(x, prof)
        pos = {c["j"]: c["pos"][min(i, len(c["pos"]) - 1)] for c in sts}
    out["pos"] = pos
    lights = _lights(x)
    lit = sum(1 for q in lights if q + 0.25 <= t + 1e-6)
    out["lit"], out["cur"] = lit, (lit - 1 if lit else None)
    return out


def _runs(x):
    """the label run each value shows (consecutive equal labels: one run)"""
    labs = _labs(x.get("l") or [])
    out, r = [], 0
    for i, lab in enumerate(labs):
        if i and lab.casefold() != labs[i - 1].casefold():
            r += 1
        out.append(r)
    return out


def windows(x, t0, prof=None, rc=None):
    """Fast export's moving windows of one group (t0: its first shot's start): the entrance (and its count or lap), each change,
    each light, the exit - nothing for a hold"""
    a, b = t0 + float(x["a"]), t0 + float(x["b"])
    if x.get("k") == "band":
        tin = float(((rc or {}).get("band") or {}).get("in_s", 0.4))
    else:
        tin = _tin(prof) if prof else 0.4
    e1 = a + tin + 0.15
    if prof is not None:
        arr = arrive(x, prof)
        if arr[0] != "whole":
            e1 = max(e1, t0 + arr[2] + 0.1)
    out = [(a - 0.1, e1)]
    out += [(t0 + float(c[0]) - 0.05, t0 + float(c[1]) + 0.1) for c in x.get("ch") or []]
    out += [(t0 + q - 0.05, t0 + q + 0.35) for q in _lights(x)]
    out.append((b - 0.4, b + 0.1))
    return out


def quiet(fdp, shots, members, a, b):
    """the icon stickers on the group's shots whose window meets [a, b]: off (the note's "off" says "icon") -> how many"""
    ids = {str(m) for m in members}
    n = 0
    for s in shots:
        if not isinstance(s, dict) or str(s.get("id")) not in ids:
            continue
        st = _f(s.get("start"))
        for k, o in enumerate(s.get("overlays") or []):
            if isinstance(o, dict) and o.get("type") == "icon":
                t0 = st + _f(o.get("at"), 0.0)
                if t0 < b and t0 + _f(o.get("dur"), 2.4) > a:
                    fdp.turn_off(s.get("id"), k, "icon")
                    n += 1
    return n


def _sib(root, fp, pk):
    """(part number, entry) of a sibling part's note holding this group (fp AND pk) - the part with its first shot first, then the
    nearest earlier part, then the nearest later one - or (None, None)"""
    from studio import stillmotion as SM
    me = os.path.normpath(str(root or ""))
    main = os.path.normpath(SM._main_root(me))
    parent, base = os.path.dirname(main), os.path.basename(main)
    if not base:
        return None, None
    m = re.fullmatch(re.escape(base) + r"_p(\d+)", os.path.basename(me))
    k = int(m.group(1)) if m else None
    try:
        names = sorted(n for n in os.listdir(parent or ".") if re.fullmatch(re.escape(base) + r"_p\d+", n))
    except OSError:
        return None, None
    found = []
    for name in names:
        j = int(name.rsplit("_p", 1)[1])
        if j == k:
            continue
        note = F._j(os.path.join(parent, name, "hf", "footdesign.json"))
        for e in (note or {}).get("cross") or [] if isinstance(note, dict) else []:
            if isinstance(e, list) and len(e) >= 19 and str(e[2]) == str(fp) and str(e[3]) == str(pk):
                found.append((j, e))
    if not found:
        return None, None
    rank = lambda je: (0 if je[1][4] == "first" else 1, (k - je[0]) if k is not None and je[0] < k else 1000 + je[0])
    return min(found, key=rank)


def sibling(root, fp, pk):
    """a sibling part's note entry for this group (fp AND pk) or None"""
    return _sib(root, fp, pk)[1]


# ------------------------------------------------------------------ dry's TABLES CHECK
def tables(rec, shots, words, total, prof=None, rc=None):
    """the tables' 2c rules over the record -> [(rule, ok, detail)]"""
    picks = rec.get("picks") if isinstance(rec, dict) and isinstance(rec.get("picks"), dict) else {}
    shots = [s for s in shots or [] if isinstance(s, dict)]
    st_of, end_of, by = {}, {}, {}
    for i, s in enumerate(shots):
        sid = str(s.get("id"))
        st_of[sid] = _f(s.get("start")) if i else 0.0
        end_of[sid] = _f(shots[i + 1].get("start")) if i + 1 < len(shots) else float(total)
        by[sid] = s
    xs = sorted([(st_of[sid], sid, p["x"]) for sid, p in picks.items()
                 if isinstance(p, dict) and isinstance(p.get("x"), dict) and sid in st_of], key=lambda r: r[0])
    tin = _tin(prof) if prof else 0.4
    rate = float((rc or {}).get("rate") or RATE)
    in_s = float((((rc or {}).get("band")) or {}).get("in_s", 0.4))
    rows = []
    wins = sorted((t0 + _f(x["a"]), t0 + _f(x["b"]), sid, x.get("k")) for t0, sid, x in xs)
    ov = [(p[2], q[2]) for p, q in zip(wins, wins[1:]) if q[0] < p[1] - 1e-6]
    rows.append(("rule 16: one crossing at a time", not ov, f"{len(wins)} crossings, none on screen together" if not ov else
                 f"shot {ov[0][0]}'s and shot {ov[0][1]}'s overlap"))
    nb = sum(1 for w in wins if w[3] == "bridge")
    lim = max(1, int(round(rate * float(total) / 600.0)))
    rows.append((f"rules 16-17: {nb} crossings, at most {lim} here ({rate:g} in 10 minutes)", nb <= lim,
                 f"{nb} bridges and {len(wins) - nb} step bands over {float(total):.0f} s"))
    lb = [(w[1] - w[0], w[2]) for w in wins if w[3] == "bridge"]
    lband = [(w[1] - w[0], w[2]) for w in wins if w[3] == "band"]
    bad = [f"shot {s}: {v:.2f} s" for v, s in lb if not LIFE_X[0] - 1e-6 <= v <= LIFE_X[1] + 1e-6]
    bad += [f"shot {s}'s band: {v:.2f} s" for v, s in lband if v > BAND_LIFE + 1e-6]
    rows.append(("rule 16: lives 5-9 s (bands: their process, at most 16 s)", not bad,
                 (f"shortest {min(v for v, _s in lb + lband):.2f} s, longest {max(v for v, _s in lb + lband):.2f} s" if lb + lband else "none")
                 + (" - " + "; ".join(bad) if bad else "")))
    gaps, gb = [], []
    for t0, sid, x in xs:
        lw = t0 + (_f((x.get("w") or [0])[-1]) if x.get("k") == "bridge" else _f((x.get("st") or [[0, 0]])[-1][1]))
        se = F._sent_end(words, lw)
        if se is None:
            continue
        g_ = t0 + _f(x["b"]) - se
        gaps.append(g_)
        if g_ > 1.0 + 1e-6:
            gb.append(f"shot {sid}: {g_:.2f} s")
    rows.append(("rule 15: gone within 1 s of the sentence end", not gb,
                 (f"the largest gap {max(gaps):.2f} s" if gaps else "none") + (" - " + "; ".join(gb) if gb else "")))
    late = []
    for t0, sid, x in xs:
        if x.get("k") == "bridge":
            w0 = _f((x.get("w") or [x["a"]])[0])
            if _f(x["a"]) > w0 - F.LEAD + 0.10 + 1e-6:
                late.append(f"shot {sid}'s landing")
            for c, w in zip(x.get("ch") or [], (x.get("w") or [])[1:]):
                if abs(_f(c[1]) - (_f(w) + 0.1)) > 0.10 + 1e-6:
                    late.append(f"shot {sid}'s change on shot {c[3]}")
        else:
            for (txt, w, _m), q in zip(x.get("st") or [], _lights(x)):
                moved = any(abs(q - (o + REST)) < 1e-3 for o in x.get("o") or [])
                if abs(q - (_f(w) - F.LEAD)) > 0.10 + 1e-6 and not moved:
                    late.append(f"shot {sid}'s step '{txt}'")
    rows.append(("rule 15: on the word (landings, changes, lights within 0.10 s of their rule)", not late,
                 "every one on its word" if not late else "; ".join(late[:4])))
    near = []
    for t0, sid, x in xs:
        cuts = [_f(o) for o in x.get("o") or []]
        last = (x.get("f") or [sid])[-1]
        if str(last) in end_of:
            cuts.append(end_of[str(last)] - t0)
        tw = []
        a, b = _f(x["a"]), _f(x["b"])
        if x.get("k") == "bridge":
            tw.append((a, a + tin, "its entrance"))
            if prof is not None:
                arr = arrive(x, prof)
                if arr[0] != "whole":
                    tw.append((arr[1], arr[2], "its count in"))
            for c in x.get("ch") or []:
                tw.append((_f(c[0]), _f(c[1]), f"its change on shot {c[3]}"))
                tw.append((_f(c[1]) - 0.3, _f(c[1]), f"its label on shot {c[3]}"))
            if not on_cut(x, b, cuts):                 # (2a's leave(): a 0.25 s fade, none only for a hard exit on its last cut)
                tw.append((b - D.EXIT, b, "its exit"))
        else:
            tw.append((a, a + in_s, "its entrance"))
            tw += [(q, q + 0.25, "a light") for q in _lights(x)]
            if x.get("ex") != "cut":
                tw.append((b - in_s - 0.02, b - 0.02, "its exit"))
        for p, q, what in tw:
            for c in cuts:
                if p < c + REST - 1e-6 and q > c - REST + 1e-6:
                    near.append(f"shot {sid}: {what} {p:.2f}-{q:.2f} s at a cut {c:.2f} s")
    rows.append(("rest: no tween within 0.1 s of a cut", not near, "none" if not near else "; ".join(near[:3])))
    most, bad = 0, []
    for t0, sid, x in xs:
        if x.get("k") != "bridge" or not x.get("ch"):
            continue
        ts, labs = texts(x), _labs(x.get("l") or [])
        col = "ink"
        for i, c in enumerate(x["ch"], 1):
            sa = ts[i - 1]["s"] if ts[i - 1] else ""
            sb = ts[i]["s"] if i < len(ts) and ts[i] else ""
            n = _layers(c[2], sa, sb, labs[i - 1], labs[i] if i < len(labs) else labs[-1], c[4] == "accent" and col == "ink")
            col = "accent" if c[4] != "ink" else col
            most = max(most, n)
            if n > LAYERS:
                bad.append(f"shot {sid}'s change on shot {c[3]}: {n}")
    rows.append(("rule 27: at most 4 animated layers in one change, no live filter", not bad,
                 (f"the most {most} (no filter is ever drawn)" if not bad else "; ".join(bad))))
    clash = []
    seen = {}
    for t0, sid, x in xs:
        taken = {(str(c[0]), int(c[1])) for c in x.get("c") or []}
        for m in [sid] + [str(f) for f in x.get("f") or []]:
            if m in seen:
                clash.append(f"shot {m} in two crossings")
            seen[m] = sid
            s = by.get(m) or {}
            p = picks.get(m) if isinstance(picks.get(m), dict) else {}
            d = p.get("d") if isinstance(p.get("d"), dict) else None
            if m != sid and d is not None and str(x.get("kp")) != m:
                clash.append(f"shot {m} carries a card of its own")
            if isinstance(d, dict) and isinstance(d.get("bed"), dict):
                clash.append(f"shot {m} holds a bed")
            if isinstance(s.get("photofx"), dict) and s["photofx"].get("type"):
                clash.append(f"shot {m} is a treated photo")
            if isinstance(s.get("drain"), dict):
                clash.append(f"shot {m} drains to grey")
            if s.get("kind") in ("card", "screenshot") or isinstance(s.get("card"), dict) or s.get("template"):
                clash.append(f"shot {m} is a card")
            own = [k for k, o in enumerate(s.get("overlays") or []) if isinstance(o, dict) and o.get("type") != "icon" and (m, k) not in taken
                   and not (m == sid and d is not None and k in [int(q) for q in d.get("ks") or []])
                   and not (m == sid and any(int(q[0]) == k for q in p.get("off") or [] if isinstance(q, list) and q))]
            if m != sid and own:
                clash.append(f"shot {m} has text of its own")
    rows.append(("rule 17: never two footage-side devices on one shot, never over a treated photo, a card or a shot with text of its own",
                 not clash, "none" if not clash else "; ".join(clash[:4])))
    close = []
    br = [w for w in wins if w[3] == "bridge"]
    bn = [w for w in wins if w[3] == "band"]
    close += [f"shots {p[2]} and {q[2]}: {q[0] - p[0]:.1f} s" for p, q in zip(br, br[1:]) if q[0] - p[0] < GAP_X - 1e-6]
    close += [f"bands {p[2]} and {q[2]}: {q[0] - p[0]:.1f} s" for p, q in zip(bn, bn[1:]) if q[0] - p[0] < BAND_GAP - 1e-6]
    rows.append(("rule 6: crossings 30 s apart, step bands 300 s apart", not close, "none closer" if not close else "; ".join(close[:3])))
    return rows


# ------------------------------------------------------------------ the page (hf_build): one group at a time, never the whole page
def _eid(sid):
    return "fdx" + re.sub(r"[^A-Za-z0-9_-]", "_", str(sid))


def _pk(form, w, h, prof, rc):
    """the look key: the same box and look on every page of a group"""
    raw = json.dumps([form, round(float(w), 1), round(float(h), 1), F.from_line(prof), line(rc)], ensure_ascii=False)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def _part_no(root):
    m = re.search(r"_p(\d+)$", os.path.basename(os.path.normpath(str(root or ""))))
    return int(m.group(1)) if m else None


def _photo(path, cs, times, cam):
    """a plain photo as the screen shows it: cover-fit to the analysis size, then its own camera (its still move) at each time"""
    if D.SAMPLER is not None:
        return list(D.SAMPLER(path, cs, times, cam) or [])
    try:
        import cv2
        import numpy as np
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    except Exception:                                  # noqa: BLE001 - no picture read: no sample
        return []
    if img is None:
        return []
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    sc = max(D.AW / float(w), D.AH / float(h))
    rs = cv2.resize(rgb, (max(D.AW, int(round(w * sc))), max(D.AH, int(round(h * sc)))), interpolation=cv2.INTER_AREA)
    y0, x0 = (rs.shape[0] - D.AH) // 2, (rs.shape[1] - D.AW) // 2
    base = np.ascontiguousarray(rs[y0:y0 + D.AH, x0:x0 + D.AW])
    return [(t, D.warp(base, cam, t)) for t in times]


def _samples(sid, s, w0, w1, drawn, els, js, root, hf, reg, first):
    """one shot's samples under the element on this page: 2a's 3-4 over its part of the window, 0.1 s after its cut, 0.05 s after
    each punch-in -> [(t, rgb)]"""
    ms, me = _f(s.get("start")), _f(s.get("end"), _f(s.get("start")))
    m0, m1 = max(w0, ms), min(w1, me)
    if m1 - m0 < 0.05:
        return []
    dr = drawn.get(s.get("id"))
    r = reg.get(str(sid)) if isinstance(reg, dict) else None
    times = [m0 + 0.12, (m0 + m1) / 2, m1 - 0.12] if m1 - m0 <= 4.2 else [m0 + 0.12, m0 + (m1 - m0) / 3, m0 + 2 * (m1 - m0) / 3, m1 - 0.12]
    if not first and ms > w0 + 1e-6:
        times.append(ms + 0.1)
    e0, e1 = dr.get("els") or (0, 0)
    j0, j1 = dr.get("js") or (0, 0)
    cam = (F._hb().shot_cam(root, r, dr["tid"], els[e0:e1], js[j0:j1], float(dr["cs"]), float(dr["dur"]), m0)
           if isinstance(r, dict) and r.get("file") and dr.get("tid") else None)
    for sg in (cam or {}).get("segs") or []:
        tp = _f(sg[0]) + 0.05
        if m0 < tp < m1:
            times.append(tp)
    times = sorted({round(min(max(tq, m0), m1), 3) for tq in times})
    if dr.get("video"):
        return D.frames(os.path.join(hf, "media", f"{dr['tid']}.mp4"), float(dr["cs"]), times, cam)
    return _photo(dr.get("path"), float(dr.get("cs") or 0), times, cam)


def _own(sid, s, drawn, reg):
    """the shot is its own picture on this page (footage: its own clip; a photo: its own file)"""
    dr = drawn.get(s.get("id")) if isinstance(drawn, dict) else None
    if not isinstance(dr, dict) or dr.get("owner") != s.get("id") or not dr.get("tid"):
        return False
    r = reg.get(str(sid)) if isinstance(reg, dict) else None
    if isinstance(r, dict) and r.get("kind") == "image":
        return not dr.get("video") and bool(dr.get("path"))
    return bool(dr.get("video"))


def _cont_ok(pl, per, rows, prof):
    """an adopted box over this page's own samples, as 2a's place() reads one: a face under it, or a line under its need in its own
    colour (an accent or grey line that misses it: in the ink, as place() allows) -> (why or None, the inks the lines are drawn in)"""
    pal = prof["palette"]
    box = (pl["x"], pl["y"], pl["x"] + pl["w"], pl["y"] + pl["h"])
    col, al = (pl.get("colour"), float(pl.get("alpha") or 0)) if pl.get("stage") in ("dim", "plate") else (None, 0.0)
    ink = pal["plate_ink"] if pl.get("stage") == "plate" else pal["ink"]
    inks = {"ink": ink, "accent": pal.get("accent") or ink, "grey": pal.get("grey") or ink}
    for sid, (frs, fs) in per:
        for dets in fs or []:
            for dd in dets:
                if D._inter(D._pad(dd[:4]), box):
                    return f"a face under its box on shot {sid}: it leaves at the part join", inks
        if not frs:
            continue
        for r in rows:
            px = D._pixels(frs, (box[0], box[1] + r[1], box[2], box[1] + r[2]))
            if D._worst(px, inks[r[3]], col, al) + 1e-9 >= r[4]:
                continue
            if r[3] != "ink" and inks[r[3]] != ink and D._worst(px, ink, col, al) + 1e-9 >= r[4]:
                inks[r[3]] = ink                       # (place()'s lenient pass: that line in the ink)
                continue
            return f"too little contrast under its box on shot {sid}: it leaves at the part join", inks
    return None, inks


STOPPED = "it stopped before the part join on the page before (a member dropped there): it leaves at the part join"


def _stopped(e, x, t_first):
    """a first page's entry that ended before its page did (a member dropped there, or a face stopped its band): the group does not
    go on over the join"""
    if not isinstance(e, list) or len(e) < 8 or e[4] != "first":
        return False
    return _f(e[7]) - _f(e[6]) + _f(x.get("a")) < -float(t_first) - 0.03


def _band_face(per, y):
    """a face (sure, at least FACE_W of the width) centred in the band's third -> the first shot holding one, or None"""
    from studio import photofx as PX
    for sid, (_frs, fs) in per:
        for dets in fs or []:
            for dd in dets:
                cx, cy = (dd[0] + dd[2]) / 2.0, (dd[1] + dd[3]) / 2.0
                if dd[4] >= PX.FACE_SURE and dd[5] >= FACE_W * D.W and 0 <= cx <= D.W and y <= cy <= D.H:
                    return sid
    return None


def _num_html(eid, x, prof, form, dp, i0, arr, sts, role):
    """the value part: digit strips, one counting span or a stack -> (html, the measure text, the colour's target)"""
    ts = texts(x)
    face = prof["type"]["d"]
    uh = lambda sf: f'<span class="fdu" style="color:var(--fda)">{D.esc(sf)}</span>' if sf else ""   # (the place's accent ink, as 2a's)
    wid = lambda txt: D.width(txt, face, 100.0)
    v0 = ts[0]
    if dp == "swap":
        cells, alts = [], []
        for i, v in enumerate(ts):
            if v is None:
                raw_ = str((x.get("v") or [""])[i]) + (" " + str(x.get("u")) if x.get("u") else "")
                inner = D.esc(raw_)
                alts.append(raw_)
            elif i == 0 and role == "first" and arr[0] == "count":
                inner = f'{D.esc(v["pre"])}<span class="v">{D.esc(shown(0.0, v["dec"], False))}</span>{uh(v["suf"])}'
                alts.append(v["text"])
            else:
                inner = f'{D.esc(v["pre"])}{D.esc(v["s"])}{uh(v["suf"])}'
                alts.append(v["text"])
            cells.append(f'<span id="{eid}v{i}" style="grid-area:1/1{"" if i == i0 else ";opacity:0"}">{inner}</span>')
        meas = max(alts, key=wid)
        html = f'<span style="display:inline-grid">{"".join(cells)}</span>'
    elif dp == "count":
        static = shown(0.0, v0["dec"], False) if role == "first" and arr[0] == "count" else ts[i0]["s"]
        html = f'{D.esc(v0["pre"])}<span class="v">{D.esc(static)}</span>{uh(v0["suf"])}'
        meas = max((v["text"] for v in ts), key=wid)
    elif dp == "roll":
        cols = {c["j"]: c for c in sts}
        big = max("0123456789", key=lambda d: D.width(d, face, 100.0))
        parts, mt = [], []
        for j, ch in enumerate(v0["s"]):
            if j in cols:
                parts.append(f'<span class="fdro"><i id="{eid}c{j}">{"".join(f"<b>{d}</b>" for d in cols[j]["cells"])}</i></span>')
                mt.append(big)
            else:
                parts.append(D.esc(ch))
                mt.append(ch)
        html = f'{D.esc(v0["pre"])}{"".join(parts)}{uh(v0["suf"])}'
        meas = f'{v0["pre"]}{"".join(mt)}{v0["suf"] if v0["tight"] else (" " + v0["suf"] if v0["suf"] else "")}'
    else:
        if v0 is not None:
            html, meas = f'{D.esc(v0["pre"])}{D.esc(v0["s"])}{uh(v0["suf"])}', v0["text"]
        else:
            raw_ = str((x.get("v") or [""])[0])
            html, meas = D.esc(raw_) + uh(str(x.get("u") or "")), raw_ + (" " + str(x.get("u")) if x.get("u") else "")
    if form in ("count_up", "corner_stat"):
        return html, meas, f"#{eid}v"
    return f'<span id="{eid}q">{html}</span>', meas, f"#{eid}q"


def _bridge_dev(x, kd, prof, eid, form, i0, arr, sts, role):
    """the keeper's device as the crossing shows it -> (dev, the colour's target or None, the label runs)"""
    dev = dict(kd, eid=eid)
    dev["tx"] = dict(kd.get("tx") or {})
    dev["count"], dev["roll"], dev["from"] = None, None, 0.0
    if kd.get("kind") != "number":
        return dev, None, []
    html, meas, target = _num_html(eid, x, prof, form, display(x, prof), i0, arr, sts, role)
    dev.update(num_html=html, num_text=meas, num=None, dec=0)
    labs = _labs(x.get("l") or [])
    runs = _runs(x)
    lab_by_run = {}
    for i, r in enumerate(runs):
        lab_by_run.setdefault(r, labs[i])
    lr = [lab_by_run[r] for r in sorted(lab_by_run)]
    if len(lr) > 1:
        def w_of(lab):
            try:
                return D.block(form, dict(dev, tx=dict(dev["tx"], l=lab)), prof)[0]
            except D.Skip:
                return float("inf")
        dev["tx"]["l"] = max(lr, key=w_of)
        ty = prof["type"]
        how = "as-is" if form == "stat_line" else (ty.get("label_case") or ty.get("case"))
        cur = runs[min(i0, len(runs) - 1)]
        dev["lab_html"] = ('<span style="display:inline-grid">' + "".join(
            f'<span id="{eid}l{r}" style="grid-area:1/1{"" if r == cur else ";opacity:0"}">{D.esc(D.case(lab, how))}</span>'
            for r, lab in enumerate(lr)) + "</span>")
    else:
        dev["tx"]["l"] = lr[0] if lr else ""
    return dev, target, runs


def _bridge_js(x, eid, prof, sts, arr, runs, target, t_first, w1, role, i0, dp, inks=None):
    """the crossing's own literal timeline on this page: rest sets at 0, its arrival, each change on this page -> ([js], [marks])"""
    pal, tp = prof["palette"], prof["tempo"]
    ink, acc = pal["ink"], pal["accent"] or pal["ink"]
    if inks:                                           # (the inks 2a's place() drew its lines in: an accent that reads nowhere is the ink)
        ink, acc = inks.get("ink") or ink, inks.get("accent") or acc
    ts = texts(x)
    T = lambda v: t_first + float(v)
    js, marks = [], []
    lap_here = role == "first" and arr[0] == "lap"
    for c in sts:
        n = len(c["cells"])
        js.append(f'tl.set("#{eid}c{c["j"]}",{{yPercent:{_yp(c["lap"] if lap_here else c["pos"][i0], n):.4f}}},0);')
    if role == "first" and arr[0] != "whole" and ts and ts[0]:
        c0, c1 = T(arr[1]), T(arr[2])
        if arr[0] == "lap":
            for c in sts:
                n = len(c["cells"])
                js.append(f'tl.fromTo("#{eid}c{c["j"]}",{{yPercent:{_yp(c["lap"], n):.4f}}},{{yPercent:{_yp(c["pos"][0], n):.4f},'
                          f'duration:{c1 - c0:.3f},ease:"power3.out",immediateRender:false}},{c0:.3f});')
        else:
            sel = f"#{eid} .v" if dp == "count" else f"#{eid}v0 .v"
            js.append(D.count_js(eid, sel, 0.0, ts[0]["num"], ts[0]["dec"], c0, c1 - c0, tp.get("count_ease") or "power2.out"))
        marks += [(c1, "impact"), (c1, "riser")]
    col = "accent" if any(c[4] != "ink" for c in (x.get("ch") or [])[:i0]) else "ink"
    if role != "first" and col == "accent" and target:
        js.append(f'tl.set("{target}",{{color:"{acc}"}},0);')
    for i, c in enumerate(x.get("ch") or [], 1):
        t0, t1 = T(c[0]), T(c[1])
        if i <= i0 or t0 >= w1 - 1e-6:
            continue
        if c[2] == "roll":
            for s_ in sts:
                n = len(s_["cells"])
                if s_["pos"][i - 1] != s_["pos"][i]:
                    js.append(f'tl.fromTo("#{eid}c{s_["j"]}",{{yPercent:{_yp(s_["pos"][i - 1], n):.4f}}},{{yPercent:{_yp(s_["pos"][i], n):.4f},'
                              f'duration:{t1 - t0:.3f},ease:"power3.out",immediateRender:false}},{t0:.3f});')
        elif c[2] == "count":
            js.append(D.count_js(eid, f"#{eid} .v", ts[i - 1]["num"], ts[i]["num"], ts[i]["dec"], t0, t1 - t0,
                                 tp.get("count_ease") or "power2.out"))
        else:
            js.append(f'tl.fromTo("#{eid}v{i - 1}",{{opacity:1}},{{opacity:0,duration:{t1 - t0:.3f},ease:"power1.inOut",immediateRender:false}},{t0:.3f});')
            js.append(f'tl.fromTo("#{eid}v{i}",{{opacity:0}},{{opacity:1,duration:{t1 - t0:.3f},ease:"power1.inOut",immediateRender:false}},{t0:.3f});')
        if i < len(runs) and runs[i] != runs[i - 1]:
            js.append(f'tl.fromTo("#{eid}l{runs[i - 1]}",{{opacity:1}},{{opacity:0,duration:0.3,ease:"power1.inOut",immediateRender:false}},{t1 - 0.3:.3f});')
            js.append(f'tl.fromTo("#{eid}l{runs[i]}",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power1.inOut",immediateRender:false}},{t1 - 0.3:.3f});')
        if target and c[4] == "accent" and col == "ink":
            js.append(f'tl.fromTo("{target}",{{color:"{ink}"}},{{color:"{acc}",duration:0.2,ease:"power1.out",immediateRender:false}},{t1 - 0.2:.3f});')
        elif target and c[4] == "set" and col == "ink":
            js.append(f'tl.set("{target}",{{color:"{acc}"}},{t1:.3f});')
        if c[4] != "ink":
            col = "accent"
        marks.append((t1, "impact"))
    return js, marks


def _band_layout(x, rc, prof):
    """the band's sizes and rows -> (hb, y, title, [lines a step], (title, numeral, step sizes), x0, column width, faces); Skip when
    its steps do not fit (0.10 of its height, then 0.085, then two rows)"""
    bd = rc["band"]
    hb = int(round(D.H * float(bd["height"])))
    ty = prof["type"]
    fn, fd, fl = ty.get("n") or ty["l"], ty["d"], ty["l"]
    m = float(prof["limits"]["margin"])
    ti = str(x.get("ti") or "").upper()
    s_ti, s_num = 0.11 * hb, 0.15 * hb
    tw = (D.width(ti, fn, s_ti, 0.04) + m) if ti else 0.0
    x0 = m + tw
    n = max(1, len(x.get("st") or []))
    cw = (D.W - m - x0) / n
    room = cw - 24
    words_ = [str(s_[0]).upper().split() for s_ in x.get("st") or []]
    for s_step in (0.10 * hb, 0.085 * hb):
        if all(D.width(" ".join(ws), fl, s_step, 0.04) <= room for ws in words_):
            return hb, D.H - hb, ti, [[" ".join(ws)] for ws in words_], (s_ti, s_num, s_step), x0, cw, (fn, fd, fl)
    s_step = 0.085 * hb
    rows = []
    for ws in words_:
        one = " ".join(ws)
        if D.width(one, fl, s_step, 0.04) <= room:
            rows.append([one])
            continue
        best = None
        for k in range(1, len(ws)):
            a_, b_ = " ".join(ws[:k]), " ".join(ws[k:])
            wm = max(D.width(a_, fl, s_step, 0.04), D.width(b_, fl, s_step, 0.04))
            if best is None or wm < best[0]:
                best = (wm, [a_, b_])
        if best is None or best[0] > room:
            raise D.Skip("its steps do not fit the band")
        rows.append(best[1])
    return hb, D.H - hb, ti, rows, (s_ti, s_num, s_step), x0, cw, (fn, fd, fl)


def _band_el(eid, x, rc, prof, lay, t_first, w0, w1, role, st_now, exit_, b_p):
    """the step band (FC's own markup, inline styles only) -> (html, [js], [marks])"""
    bd = rc["band"]
    hb, y, ti, rows, (s_ti, s_num, s_step), x0, cw, (fn, fd, fl) = lay
    m = float(prof["limits"]["margin"])
    lights = _lights(x)
    cur = st_now["cur"] if role != "first" else None
    body = [f'<i style="position:absolute;left:0;top:0;width:{D.W}px;height:4px;background:{bd["line"]}"></i>']
    if ti:
        body.append(f'<span style="position:absolute;left:{m:.0f}px;top:4px;height:{hb - 4}px;display:flex;align-items:center;'
                    f'{D._font(fn, s_ti, 0.04, True)};color:{bd["lit"]};white-space:nowrap">{D.esc(ti)}</span>')
    for q, ln in enumerate(rows, 1):
        op = 0.0 if cur is None or q - 1 > cur else (1.0 if q - 1 == cur else float(bd["done"]))
        txt = "<br>".join(D.esc(t) for t in ln)
        body.append(f'<span id="{eid}s{q}" style="position:absolute;left:{x0 + (q - 1) * cw:.0f}px;top:{0.2 * hb:.0f}px;width:{cw - 24:.0f}px;'
                    f'opacity:{op:g}"><b style="display:block;{D._font(fd, s_num)};font-variant-numeric:tabular-nums;line-height:1;'
                    f'color:{bd["num"]}">{q:02d}</b><span style="display:block;margin-top:{0.05 * hb:.0f}px;{D._font(fl, s_step, 0.04, True)};'
                    f'line-height:1.1;white-space:nowrap;color:{bd["lit"]}">{txt}</span></span>')
    bar = (f'<div id="{eid}k" style="position:absolute;left:0;top:{y}px;width:{D.W}px;height:{hb}px;'
           f'background:linear-gradient(180deg,{bd["fill"]},{bd["fill2"]})">{"".join(body)}</div>')
    el = (f'<div id="{eid}" class="clip tpl fd" data-start="{w0:.3f}" data-duration="{w1 - w0:.3f}" data-track-index="{D.TRACK}">'
          f'{bar}</div>')
    js, marks = [], []
    in_s = float(bd["in_s"])
    if role == "first":
        if bd["in"] == "fade":
            js.append(f'tl.fromTo("#{eid}k",{{opacity:0}},{{opacity:1,duration:{in_s:.2f},ease:"power2.out"}},{w0:.3f});')
        else:
            js.append(f'tl.fromTo("#{eid}k",{{yPercent:100}},{{yPercent:0,duration:{in_s:.2f},ease:"power2.out"}},{w0:.3f});')
        marks.append((w0, "whoosh"))
    for q, t in enumerate(lights, 1):
        tp = t_first + t
        if tp < w0 - 1e-6 or tp + 0.25 > w1 + 1e-6 or (cur is not None and q - 1 <= cur):
            continue
        js.append(f'tl.fromTo("#{eid}s{q}",{{opacity:0}},{{opacity:1,duration:0.25,ease:"power1.out",immediateRender:false}},{tp:.3f});')
        if q > 1:
            js.append(f'tl.fromTo("#{eid}s{q - 1}",{{opacity:1}},{{opacity:{float(bd["done"]):g},duration:0.25,ease:"power1.out",'
                      f'immediateRender:false}},{tp:.3f});')
        marks.append((tp, "pop"))
    if exit_ and x.get("ex") != "cut":
        if bd["in"] == "fade":
            js.append(f'tl.to("#{eid}k",{{opacity:0,duration:{in_s:.2f},ease:"power2.in"}},{b_p - in_s - 0.02:.3f});')
        else:
            js.append(f'tl.to("#{eid}k",{{yPercent:100,duration:{in_s:.2f},ease:"power2.in"}},{b_p - in_s - 0.02:.3f});')
    return el, js, marks


def draw_groups(xm, picks, shots, drawn, els, js, root, hf, reg, prof, detect, furn, fdp, page_end, card, plan=None, log=print):
    """the page's crossings (one group at a time, never the whole page): xm = [(shot, pick, offs)] of every first shot and member
    on this page, deferred by 2a's loop; card = 2a's own single-shot card (the fallbacks) -> [(html, [js], caps_off, marks, faces)].
    A group not drawn here leaves els, js and mctx as they were (its words in fdp.nocross)"""
    from studio import stillmotion as SM
    xi = index(picks)
    by_sid = {str(s.get("id")): (s, p, offs) for s, p, offs in xm}
    order = []
    for s, _p, _o in xm:
        f0 = xi.get(str(s.get("id")))
        if f0 is not None and f0 not in order:
            order.append(f0)
    rc = slot(plan if isinstance(plan, dict) else {}, prof)
    is_part = SM.is_part(root)
    items, done_card = [], set()

    def fall(x, f0, role):
        """the group's fallback: 2a's own card where 2a picked one (never a second element)"""
        kp = str(x.get("kp")) if x.get("kp") is not None else None
        tg = None
        if x.get("k") == "band":
            tg = f0 if role == "first" and isinstance((picks.get(f0) or {}).get("d"), dict) else None
        elif kp is not None and kp in by_sid and (kp != f0 or role == "first"):
            tg = kp
        if tg is not None and tg not in done_card:
            done_card.add(tg)
            card(*by_sid[tg])

    for f0 in order:
        x = (picks.get(f0) or {}).get("x")
        if not isinstance(x, dict):
            continue
        grp = [f0] + [str(m) for m in x.get("f") or []]
        here = [sid for sid in grp if sid in by_sid]
        role = "first" if f0 in by_sid else "cont"
        try:
            got = _group(x, f0, grp, here, role, picks, by_sid, drawn, els, js, root, hf, reg, prof, rc, detect, furn, fdp, page_end,
                         is_part, log)
        except D.Skip as e:
            got = None
            fdp.nocross[f0] = e.plain
        except Exception as e:                         # noqa: BLE001 - one group, never the page: 2a's own card instead
            got = None
            fdp.nocross[f0] = f"{type(e).__name__}: {str(e)[:120]}"
            F._say(log, f"[footdesign] WARNING shot {f0}'s crossing not drawn ({type(e).__name__}: {str(e)[:120]}) - 2a's own card "
                        f"instead")
        for sid in here:                               # (every deferred shot's 2a "off": 2a's own decisions, always)
            s_, _p, offs = by_sid[sid]
            for k, t in offs:
                fdp.turn_off(s_.get("id"), k, t)
        if got is None:
            fall(x, f0, role)
            continue
        items.append(got)
    return items


def _group(x, f0, grp, here, role, picks, by_sid, drawn, els, js, root, hf, reg, prof, rc, detect, furn, fdp, page_end, is_part, log):
    """one group on this page -> (html, [js], caps_off, marks, faces); raises Skip(why it is not drawn here)"""
    from studio import stillmotion as SM
    # 1. CHECK: every shot its own picture, the overlays it takes and the keeper's as picked
    for sid in here:
        if not _own(sid, by_sid[sid][0], drawn, reg):
            raise D.Skip(CHANGED)
    for c in x.get("c") or []:
        if str(c[0]) in by_sid:
            ovs = by_sid[str(c[0])][0].get("overlays") or []
            k = int(c[1])
            if not 0 <= k < len(ovs) or not isinstance(ovs[k], dict) or ovs[k].get("type") != c[2] or str(F._fp(ovs[k])) != str(c[3]):
                raise D.Skip(CHANGED)
    kd = keeper(x, picks)
    kp = str(x.get("kp")) if x.get("kp") is not None else None
    if x.get("k") == "bridge":
        if kd is None:
            raise D.Skip(CHANGED)
        if kp is not None and kp in by_sid:
            ovs = by_sid[kp][0].get("overlays") or []
            ks = [int(k) for k in kd.get("ks") or []]
            if (any(not 0 <= k < len(ovs) or not isinstance(ovs[k], dict) for k in ks)
                    or "|".join(F._fp(ovs[k]) for k in ks) != str(kd.get("fp") or "")):
                raise D.Skip(CHANGED)
    # 2. TIMES (page seconds)
    st_of = {sid: _f(by_sid[sid][0].get("start")) for sid in here}
    if role == "first":
        t_first = st_of[f0]
    else:
        t_first = st_of[here[0]] - _f((x.get("o") or [0])[grp.index(here[0]) - 1])
    a_p, b_p = t_first + _f(x["a"]), t_first + _f(x["b"])
    w0 = a_p if role == "first" else 0.0
    w1 = min(b_p, float(page_end))
    exit_ = b_p <= float(page_end) - 0.05 + 1e-9
    if w1 - w0 < 0.2:
        raise D.Skip("it ends at the part join")
    under = [sid for sid in here if st_of[sid] < w1 - 1e-6 and _f(by_sid[sid][0].get("end"), st_of[sid]) > w0 + 1e-6]
    # 3. SAMPLES, per shot under it on this page
    per = []
    for sid in under:
        frs = _samples(sid, by_sid[sid][0], w0, w1, drawn, els, js, root, hf, reg, sid == f0)
        fdp.frames += len(frs)
        per.append((sid, (frs, D.faces(frs, detect) if frs and detect is not None else [])))
    eid = _eid(f0)
    st_now = state(x, -t_first if role != "first" else _f(x["a"]) - 1e-3, prof)
    i0 = st_now["i"] if role != "first" else 0
    me = _part_no(root)
    adopted, e = None, None
    if x.get("k") == "band":
        if not rc.get("band"):
            raise D.Skip(NO_BAND)
        lay = _band_layout(x, rc, prof)
        hb, y = lay[0], lay[1]
        pk = _pk("step_band", D.W, hb, prof, rc)
        if is_part:
            adopted, e = _sib(root, x["fp"], pk)
            if role != "first" and e is None:
                raise D.Skip("the page before it was not built with this crossing: it leaves at the part join")
            if role != "first" and _stopped(e, x, t_first):
                raise D.Skip(STOPPED)
        hit = _band_face(per, y) if detect is not None else None
        if hit is not None:
            if role != "first" or hit == f0:
                raise D.Skip(f"a face in the band's third on shot {hit}" + (": it leaves at the part join" if role != "first" else ""))
            cut = st_of[hit]
            lit = sum(1 for q in _lights(x) if t_first + q + 0.25 <= cut - 0.07 + 1e-9)
            if lit < BAND_STEPS[0]:
                raise D.Skip(f"a face in the band's third on shot {hit}")
            w1, exit_, b_p = cut - 0.05, False, cut - 0.05
            under = under[:under.index(hit)]
        el, jj, marks = _band_el(eid, x, rc, prof, lay, t_first, w0, w1, role, st_now, exit_, b_p)
        bd = rc["band"]
        con = min(D.ratio(D.lum(bd["lit"]), D.lum(bd["fill"])), D.ratio(D.lum(bd["lit"]), D.lum(bd["fill2"])))
        nf = max((len(d) for _s, (_frs, fs) in per for d in fs), default=0)
        entry = [F._idv(f0), "band", x["fp"], pk, role, [F._idv(s) for s in under if s != f0], round(w0, 3), round(w1, 3), "band", 0.0, float(y),
                 float(D.W), float(hb), "band", bd["fill"], 1.0, 0, round(con, 2), nf]
        used = [f_ for f_ in lay[7] if f_.get("decl")]
        caps = [(round(w0, 3), round(w1, 3))]
        kind, form = "list", "step_band"
    else:
        form = kd["form"]
        prof_d = prof
        if prof["tempo"]["way"] == "type" and form == "stat_line" and x.get("ch"):
            prof_d = dict(prof, tempo=dict(prof["tempo"], way="fade"))   # (typed letters cannot hold a value that changes)
        sts, arr = _strips(x, prof)
        dp = display(x, prof)
        dev, target, runs = _bridge_dev(x, kd, prof, eid, form, i0, arr, sts, role)
        if kd.get("t2") is not None:
            dev["t2"] = t_first + _f(kd["t2"])
        w, h, ls, rows = D.block(form, dev, prof)
        pk = _pk(form, w, h, prof, rc)
        e = None
        if is_part:
            adopted, e = _sib(root, x["fp"], pk)
            if role != "first" and _stopped(e, x, t_first):
                raise D.Skip(STOPPED)
        if e is not None:
            pl = {"zone": e[8], "x": float(e[9]), "y": float(e[10]), "w": float(e[11]), "h": float(e[12]), "stage": e[13], "colour": e[14],
                  "alpha": float(e[15]), "ext": e[16], "contrast": float(e[17]), "faces": e[18], "safe": False, "person": False,
                  "why": f"placed as part {adopted} noted it"}
            why, pl["inks"] = _cont_ok(pl, per, rows, prof)
            if why:
                if role == "first":
                    slug = os.path.basename(os.path.normpath(SM._main_root(str(root or ""))))
                    lo, hi = min(me or adopted, adopted), max(me or adopted, adopted)
                    F._say(log, f"[footdesign] WARNING part {hi} shows shot {f0}'s crossing as it was built and shot {f0} changed since: "
                                f"render parts {lo} and {hi} again (python -m studio.render_parts {slug} --only {lo},{hi})")
                raise D.Skip(why)
        elif role != "first":
            raise D.Skip("the page before it was not built with this crossing: it leaves at the part join")
        else:
            safe = not any(frs for _s, (frs, _fs) in per) or detect is None
            use, pl = list(per), None
            while pl is None:                          # (ONE place over every member here; on Skip the last member drops, then again)
                try:
                    pl = D.place(form, w, h, prof, [fr for _s, (frs, _fs) in use for fr in frs],
                                 [] if safe else [f_ for _s, (_frs, fs) in use for f_ in fs], rows, furniture=furn, safe=safe)
                except D.Skip as e_:
                    if len(use) <= 2:                  # (its first shot alone is no crossing: 2a's own card)
                        raise D.Skip(f"{e_.plain} - no member left under it") from None
                    dropped = use.pop()
                    w1, exit_, b_p = st_of[dropped[0]] - 0.05, False, st_of[dropped[0]] - 0.05
            under = [s_ for s_, _v in use]
        gend = _f(by_sid[grp[-1]][0].get("end")) if grp[-1] in by_sid else None
        oc = exit_ and gend is not None and on_cut(x, b_p, [gend])   # (it leaves WITH the group's last cut: 2a's on_cut)
        el, jj, cp = D.html_js(eid, form, dev, prof_d, pl, ls, w0, w1, on_cut=oc, tail=role != "first", exit_=exit_)
        own_js, marks = _bridge_js(x, eid, prof, sts, arr, runs, target, t_first, w1, role, i0, dp, pl.get("inks"))
        if role == "first" and arr[0] == "whole":
            marks = (F._marks(kd, dev, a_p) if kd.get("kind") != "number" else [(a_p + 0.1, "impact"), (a_p + 0.1, "riser")]) + marks
        jj = list(jj) + own_js
        caps = list(cp)
        used = [f_ for _r, _t, f_, _sz, _k, _u in ls if f_.get("decl")]
        entry = [F._idv(f0), x.get("k"), x["fp"], pk, role, [F._idv(s) for s in under if s != f0], round(w0, 3), round(w1, 3), pl["zone"],
                 pl["x"], pl["y"], pl["w"], pl["h"], pl["stage"], pl["colour"], pl["alpha"], pl.get("ext") or 0, pl["contrast"],
                 pl.get("faces") or 0]
        kind = kd.get("kind")
    if adopted is not None and e is not None:
        entry.append(adopted)                          # (the part whose note it was placed by)
    # 6. TURN OFF: a drawn group only, and only on the shots still under it (a member dropped here - a face, D.place - keeps its
    #    own overlays as planned: a plain photo's said number would otherwise show nowhere; a clip member's stat 2a already left out)
    keep = {f0} | {str(s_) for s_ in under}
    if kp is not None and kp in by_sid and kp in keep and kd is not None:
        for k in kd.get("ks") or []:
            fdp.turn_off(by_sid[kp][0].get("id"), k, kd.get("type"))
    for c in x.get("c") or []:
        if str(c[0]) in by_sid and str(c[0]) in keep:
            fdp.turn_off(by_sid[str(c[0])][0].get("id"), int(c[1]), str(c[2]))
    quiet(fdp, [by_sid[s_][0] for s_ in under], under, w0, w1)
    # 9. NOTE
    fdp.cross.append(entry)
    if role == "first":
        fdp.drawn.append([F._idv(f0), kind, form, round(w0 - t_first, 2), round(w1 - t_first, 2)])
    return el, jj, caps, marks, used
