# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The footage bed (the image engine, build-order step 2b) - ON since image engine release 2 (2026-12-08): studio/flags.py footbed()
(FOOTBED_DEFAULT True; RONA_FOOTBED=0 or RONA_FOOTDESIGN=0 turns it off on one PC). Generation 2 of design on the footage (2a): only what 2b
adds - imported ONLY from footdesign.py, and only when both switches are on (off, this module is never imported and the plan, the
pages and the exports are FOOTDESIGN's, byte for byte). It reads and writes footdesign's record only. Never in a video whose
member's rules forbid or limit graphics (footdesign.member_rules: footdesign never calls beds() for it, fix round 2026-12-08).

Under a PROOF card 2a draws on a footage clip - a number the narrator says (a count / stat line), a list whose rows land on their
words, a lower_third claim the narrator reads word for word (a "document" on a document line) - the playing clip is pushed back from
the card's landing:
  veil        a flat colour veil (one div in the page's own elements, under the overlays and the captions; no bake, V1 untouched)
  blur        only where the style's footage_text files it: the clip's own blurred copy baked by ONE FFmpeg pass at build
              (hf/media/<tid>_fdb<8 hex>.mp4, quarter size, sigma = px / 4, its alpha ramped in; the shot's own <video> src swapped:
              still one video a shot); the same veil carries its dim
While the card's sentence runs on, the card stays FIXED over up to 3 more clean footage clips cutting hard underneath (the
followers, {"u": anchor} in the record), each under the same bed. One bed every 45 s at most (2a's number spacing), never an
extra labelled shot, never on the video's first shot, never over a close face; a profile that files no bed gets the neutral veil
under claims only, in a mostly-footage video.

  slot(plan, prof, log)      the bed slot of the profile (plan["footage_text"]["bed"]: filed / style / neutral, a WARNING line for a
                             value it cannot use) -> {k, c, al, mx, r, bl, x, kinds, gap, filed, src}
  proof(s, d, words, st, se) the proof a 2a pick carries -> (figure / list / claim / document or None, why none)
  beds(picks, shots, ...)    the chooser over the WHOLE video, pixel-free: d["bed"] on the anchors, the followers -> (nobed, counts)
  on_page(bed, s, ...)       the page's own check of the followers (on this page, its own picture, a hard cut) -> (kept, why)
  under / alpha / close_face the frames as the bed shows them, the veil's depth (the ladder), a close face
  veil / bake / swap / quiet the page's veil, the baked blur, the src swap, the icon stickers in the bed's window
  finish(...)                the page's end, all at once: bakes (4 at a time), swaps, veils, stickers, the note's rows
  windows(d, t0)             Fast export's estimate of a bed pick"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import hashlib
import json
import math
import os
import re
import subprocess
import time

from studio import footdesign as F

VEIL, RUNGS, VEIL_RAMP = 0.52, (0.67, 0.70), 0.45       # the neutral veil: flat black at 52 %, 67-70 % on bright pictures, 0.45 s linear
BLUR_PX, BLUR_DIM, BLUR_RAMP = 12, 0.60, 0.35           # a filed blur: about 10-15 px, dimmed to about 40 %, 0.35 s
FOLLOW = 3                                               # the clean clips that may cut under one fixed card
HOLD = {"figure": 6.0, "claim": 8.0, "document": 8.0, "list": 10.0}   # the card's longest life over its bed (s)
LINGER, MIN_INTO, HARD = 1.0, 0.8, 0.02                  # the bed lingers to a cut within 1 s; a clip joins 0.8 s into it; a hard cut
GAP = F.NUM_GAP                                          # s between two beds: 2a's reading of "about one a minute" (its NUM_GAP, 45 s; 60 / a filed rate)
BAKE_CAP = 45.0                                          # s of baked clip per started 600 s of video
FACE_W, MOSTLY, LIFT, FILTER_V = 0.10, 0.2, F.EXIT, 1   # a close face (of the frame's width), photos under a fifth, the lift (2a's 0.25 s
#                                                          exit fade, the veil's too), the bake's filter
MAX = 0.70                                               # the ladder's cap when the slot files none
KINDS = ("veil", "blur", "none")
PROOFS = ("figure", "list", "claim")
WHY = {"figure": "a number the narrator says over its picture", "list": "a list whose rows land on their spoken words",
       "claim": "a claim the narrator reads word for word", "document": "a document line the narrator reads word for word"}


def _num(x, lo, hi):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and lo - 1e-9 <= x <= hi + 1e-9 else None


def slot(plan, prof, log=None):
    """the bed slot of the profile: plan["footage_text"]["bed"] ("veil" / "blur" / "none", or a dict: kind, colour, dim, max, blur,
    ramp, kinds, rate) over 2a's palette and stage, else the neutral. Every value records where it came from (src); a value it cannot
    use prints one WARNING line and takes the neutral's"""
    fl = plan.get("footage_text") if isinstance(plan, dict) and isinstance(plan.get("footage_text"), dict) else {}
    raw = fl.get("bed")

    def warn(key, val, use):
        F._say(log, f"[footdesign] WARNING footage_text.bed.{key} {val!r} is not usable - the neutral's {use}")
    src, filed = {}, False
    if raw is None:
        d = {}
    elif isinstance(raw, str) and raw in KINDS:
        d = {"kind": raw}
    elif isinstance(raw, dict):
        d = raw
    else:
        warn("kind", raw, "veil")
        d = {}
    if "kind" in d:
        if d["kind"] in KINDS:
            k, filed, src["k"] = d["kind"], True, "filed"
        else:
            warn("kind", d["kind"], "veil")
            k, src["k"] = "veil", "neutral"
    else:
        k, filed, src["k"] = "veil", bool(d), "neutral"
    pal, stage, frm = prof.get("palette") or {}, prof.get("stage") or {}, prof.get("from") or {}
    c0 = pal.get("dim") if isinstance(pal.get("dim"), str) else None
    c_src = frm.get("palette.dim", "neutral") if c0 else "neutral"
    c0 = c0 or "#000000"
    c = None
    if "colour" in d:
        v = d["colour"]
        if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v.strip()):
            c, src["c"] = v.strip(), "filed"
        else:
            warn("colour", v, c0)
    if c is None:
        c, src["c"] = c0, c_src
    dm = float(stage.get("dim_min") or 0.0)
    al0, al0_src = (dm, "filed") if dm > 0 else ((BLUR_DIM if k == "blur" else VEIL), "neutral")
    al, src["al"] = al0, al0_src
    if "dim" in d:
        if _num(d["dim"], 0.30, 0.85) is not None:
            al, src["al"] = float(d["dim"]), "filed"
        else:
            warn("dim", d["dim"], al0)
    mx, src["mx"] = MAX, "neutral"
    if "max" in d:
        if _num(d["max"], al, 0.85) is not None:
            mx, src["mx"] = float(d["max"]), "filed"
        else:
            warn("max", d["max"], MAX)
    r0 = BLUR_RAMP if k == "blur" else VEIL_RAMP
    r, src["r"] = r0, "neutral"
    if "ramp" in d:
        if _num(d["ramp"], 0.1, 1.0) is not None:
            r, src["r"] = float(d["ramp"]), "filed"
        else:
            warn("ramp", d["ramp"], r0)
    bl, src["bl"] = BLUR_PX, "neutral"
    if "blur" in d:
        if _num(d["blur"], 4, 30) is not None:
            bl, src["bl"] = d["blur"], "filed"
        else:
            warn("blur", d["blur"], BLUR_PX)
    kinds, src["kinds"] = None, "neutral"
    if "kinds" in d:
        v = d["kinds"]
        if isinstance(v, list) and v and all(x in PROOFS for x in v):
            kinds, src["kinds"] = [x for x in PROOFS if x in v], "filed"
        else:
            warn("kinds", v, None)
    gap, src["gap"] = GAP, "neutral"
    if "rate" in d:
        if _num(d["rate"], 0.5, 2.0) is not None:
            gap, src["gap"] = round(60.0 / float(d["rate"]), 1), "filed"
        else:
            warn("rate", d["rate"], GAP)
    x = (prof.get("tempo") or {}).get("exit")
    return {"k": k, "c": c, "al": round(al, 3), "mx": round(mx, 3), "r": round(r, 3), "bl": bl, "x": x if x in ("cut", "fade") else "cut",
            "kinds": kinds, "gap": gap, "filed": filed, "src": src}


def line(bed):
    """a slot or a bed in a few words (the log lines)"""
    if not isinstance(bed, dict) or bed.get("k") == "none":
        return "none (the profile files no bed)"
    how = "filed" if bed.get("filed", True) else "the neutral, under claims only"
    if bed.get("k") == "blur":
        return f"a {bed.get('bl')} px baked blur, {bed.get('c')} at {float(bed.get('al') or 0):.2f} ({how})"
    return f"a {bed.get('c')} veil at {float(bed.get('al') or 0):.2f} ({how})"


def claim(o, words, st, se):
    """a lower_third's text the narrator reads word for word: >= 3 words, a digit or a lower-case word (never a name or a title),
    its words said in order inside the shot, first to last within 4 s"""
    text = str((o or {}).get("text") or "").strip()
    ws = [w for w in (F._norm(x) for x in text.split()) if w]
    if len(ws) < 3:
        return False
    bare = [x.strip(F._PUNCT) for x in text.split()]
    if not (re.search(r"\d", text) or any(x[:1].islower() for x in bare if x)):
        return False
    t, first, last = st, None, None
    for w in ws:
        got = F._find(words, w, t, se)
        if got is None:
            return False
        first = got if first is None else first
        last, t = got, got + 0.02
    return last - first <= 4.0


def proof(s, d, words, st, se):
    """the proof a 2a pick d carries over its shot s [st, se) -> ("figure" / "list" / "claim" / "document", None), or (None, why)
    with a refusal the record keeps, or (None, None): a label, a tag, a spoken name - no entry"""
    ovs = s.get("overlays") or []
    ks = [k for k in d.get("ks") or [] if isinstance(k, int) and 0 <= k < len(ovs) and isinstance(ovs[k], dict)]
    o = ovs[ks[0]] if ks else {}
    if d.get("kind") == "number":
        if d.get("form") in ("corner_stat", "stat_strap"):
            return None, "a supporting number (corner / strap): no bed"
        if d.get("form") not in ("count_up", "stat_line"):
            return None, None
        said = F._find_num(words, (d.get("tx") or {}).get("v"), st, se) is not None or bool(
            o.get("at_word") and F._find(words, o.get("at_word"), st, se) is not None)
        return ("figure", None) if said else (None, "the number is not said over its picture")
    if d.get("kind") == "list":
        its = [it for it in o.get("items") or [] if isinstance(it, dict) and str(it.get("text") or "").strip()]
        if its and all(it.get("at_word") and F._find(words, it["at_word"], st, se) is not None for it in its):
            return "list", None
        return None, "its rows are not on spoken words"
    if d.get("kind") == "name" and d.get("type") == "lower_third" and claim(o, words, st, se):
        return ("document" if s.get("clip_need") == "document" else "claim"), None
    return None, None


def mostly(shots, reg, total):
    """a mostly-footage video: the photos (a source that is not a video, or a shot of kind image / screenshot) hold under a fifth of
    the picture time (cards and shots with no picture left out)"""
    pic = ph = 0.0
    shots = [s for s in shots or [] if isinstance(s, dict)]
    for i, s in enumerate(shots):
        r = reg.get(str(s.get("id"))) if isinstance(reg, dict) else None
        if s.get("kind") == "card" or not (isinstance(r, dict) and r.get("file")):
            continue
        st = float(s.get("start", 0)) if i else 0.0
        se = float(shots[i + 1]["start"]) if i + 1 < len(shots) else float(total or st + 3.0)
        ln = max(0.0, se - st)
        pic += ln
        if s.get("kind") in ("image", "screenshot") or r.get("kind", "video") != "video":
            ph += ln
    return pic > 0 and ph < MOSTLY * pic


def _cap(total):
    """the bake budget: BAKE_CAP s of baked clip per STARTED 600 s of video"""
    return BAKE_CAP * max(1, int(math.ceil(float(total or 0) / 600.0 - 1e-9)))


def _clip_s(ln):
    return 0.3 + ln + 0.1


def beds(picks, shots, reg, plan, words, prof, fixed=None, total=None, log=None):
    """the chooser over the WHOLE video (after 2a's choose; in the video's order, fixed picks counted first, deterministic, no pixels):
    d["bed"] on the anchors it keeps, {"u": anchor} on their followers -> (nobed {id: why}, counts). Never a labelled shot more, never
    a 2a pick changed but for its "bed"; a fixed pick is never picked again"""
    words = [w for w in (words or []) if isinstance(w, dict)]
    shots = [s for s in shots or [] if isinstance(s, dict)]
    reg = reg if isinstance(reg, dict) else {}
    fixed = {str(k): v for k, v in (fixed or {}).items()}
    if total is None:
        total = max([float(w.get("e", 0)) + 0.4 for w in words[-1:]] + [float(shots[-1].get("start", 0)) + 3.0 if shots else 0.0])
    sl = slot(plan, prof, log)
    st_of = {str(s.get("id")): (float(s.get("start", 0)) if i else 0.0) for i, s in enumerate(shots)}
    end_of = {str(s.get("id")): (float(shots[i + 1]["start"]) if i + 1 < len(shots) else float(total)) for i, s in enumerate(shots)}
    kept_a, used = [], 0.0                              # (the landings of the beds kept, fixed first; the baked clip seconds)
    for sid, p in fixed.items():
        d = p.get("d") if isinstance(p, dict) else None
        b = d.get("bed") if isinstance(d, dict) else None
        if isinstance(b, dict) and sid in st_of:
            kept_a.append(st_of[sid] + float(d.get("a") or 0))
            if b.get("k") == "blur":
                used += sum(_clip_s(end_of[x] - st_of[x]) for x in [sid] + [str(f) for f in b.get("f") or []] if x in st_of)
    bigs = [st_of[str(s.get("id"))] for s in shots if isinstance(s.get("photofx"), dict) and s["photofx"].get("type") == "bignum"]
    cap, mf = _cap(total), mostly(shots, reg, total)
    nobed, rows = {}, []
    for i, s in enumerate(shots):
        sid = str(s.get("id"))
        p = picks.get(sid)
        if sid in fixed or not isinstance(p, dict) or not isinstance(p.get("d"), dict):
            continue
        d = p["d"]
        st, se = st_of[sid], end_of[sid]
        pr, why = proof(s, d, words, st, se)
        if pr is None:
            if why:
                nobed[sid] = why
            continue
        a = st + float(d.get("a") or 0)
        if sl["k"] == "none":
            why = "the profile files no bed"
        elif pr in ("figure", "list") and not sl["filed"]:
            why = "a counter or a list gets a bed only where the profile files one"
        elif pr in ("claim", "document") and not sl["filed"] and not mf:
            why = "a photo-led video: no bed where the profile files none"
        elif pr in ("claim", "document") and not sl["filed"] and (prof.get("palette") or {}).get("dim") is None:
            why = "the profile files no dim"
        elif sl["kinds"] and ("claim" if pr == "document" else pr) not in sl["kinds"]:
            why = f"the profile files its bed under {', '.join(sl['kinds'])} only"
        elif i == 0:
            why = "the video's first shot: a bed comes after a sharp shot"
        elif (0 < i < len(shots) - 1 and not F.footage(shots[i - 1], reg.get(str(shots[i - 1].get("id"))))
              and not F.footage(shots[i + 1], reg.get(str(shots[i + 1].get("id"))))):
            why = "a footage insert between designed pictures: no bed"
        else:
            near = min(kept_a, key=lambda x: abs(a - x)) if kept_a else None
            big = min(bigs, key=lambda x: abs(a - x)) if bigs else None
            if near is not None and abs(a - near) < sl["gap"] - 1e-6:
                why = f"beds at least {sl['gap']:g} s apart (the last one {abs(a - near):.1f} s before)"
            elif big is not None and abs(a - big) < sl["gap"] - 1e-6:
                why = f"a photo's big number {abs(a - big):.1f} s away (one shared budget)"
        if why:
            nobed[sid] = why
            continue
        t = st + (max(float(x) for x in d["items"]) if pr == "list" and d.get("items") else float(d.get("w") or 0))
        se_ = F._sent_end(words, t)
        want = max(st + float(d.get("b") or 0), (se_ if se_ is not None else t) + F.TAIL)
        group, stop = [], None
        for j in range(i + 1, min(i + 1 + FOLLOW, len(shots))):
            s2 = shots[j]
            fid = str(s2.get("id"))
            nxt = shots[j + 1] if j + 1 < len(shots) else None
            nid = str(nxt.get("id")) if nxt else None
            if not F.footage(s2, reg.get(fid)):
                stop = f"shot {fid} is not a footage clip of its own"
            elif s2.get("overlays") or s2.get("burn") or s2.get("photofx") or picks.get(fid):   # ({}: a built part's shot, no pick)
                stop = f"shot {fid} has text or a pick of its own"
            elif fid in fixed:
                stop = f"shot {fid} is in a part already built"
            elif nxt is not None and not F.footage(nxt, reg.get(nid)):
                stop = f"a still after shot {fid}: it stays a clean insert"
            elif nxt is not None and isinstance((picks.get(nid) or {}).get("d"), dict):
                stop = f"the shot after {fid} is labelled"
            elif want - st_of[fid] < MIN_INTO - 1e-6:
                stop = f"the sentence ends before shot {fid}"
            elif st_of[fid] + MIN_INTO > a + HOLD[pr] + 1e-6:
                stop = f"the card's hold would pass {HOLD[pr]:g} s"
            if stop:
                break
            group.append(fid)
        gend = end_of[group[-1]] if group else se
        e = min(want, a + HOLD[pr], gend - 0.05)
        z = gend if gend - e <= LINGER + 1e-9 else e
        k = sl["k"] if sl["filed"] else "veil"
        kw = None
        if k == "blur":
            need = sum(_clip_s(end_of[x] - st_of[x]) for x in [sid] + group)
            if used + need > cap + 1e-6:
                k, kw = "veil", "the bake budget: a veil instead"
            else:
                used += need
        bed = {"k": k, "p": pr, "e": round(e - st, 3), "z": round(z - st, 3), "f": group, "al": sl["al"], "mx": sl["mx"], "c": sl["c"],
               "r": sl["r"], "x": sl["x"], "src": dict(sl["src"]), "why": WHY[pr]}
        if k == "blur":
            bed["bl"] = sl["bl"]
        if kw:
            bed["kw"] = kw
        if stop:
            bed["stop"] = stop
        d["bed"] = bed
        for fid in group:
            picks[fid] = {"u": sid}
        kept_a.append(a)
        rows.append(bed)
    by = {}
    for b in rows:
        by[b["p"]] = by.get(b["p"], 0) + 1
    counts = {"beds": len(rows), "beds_blur": sum(1 for b in rows if b["k"] == "blur"), "followers": sum(len(b["f"]) for b in rows),
              "baked_clip_s": round(used, 1), "by_proof": dict(sorted(by.items()))}
    return nobed, counts


def say(nobed, counts, sl):
    """the slice's log line of the beds over the video"""
    bp = counts.get("by_proof") or {}
    first = min(nobed.items(), key=lambda kv: F._idkey(kv[0])) if nobed else None
    return (f"[footdesign] the footage bed: {counts['beds']} beds ({counts['beds'] - counts['beds_blur']} veil, {counts['beds_blur']} "
            f"baked blur) under {bp.get('figure', 0)} said numbers, {bp.get('list', 0)} lists, {bp.get('claim', 0) + bp.get('document', 0)} "
            f"claims ({bp.get('document', 0)} on a document line), their cards over {counts['followers']} more clips cutting underneath; "
            f"{len(nobed)} proofs with no bed" + (f" (the first: shot {first[0]} - {first[1]})" if first else "") + f" - the bed: {line(sl)}")


# ------------------------------------------------------------------ the page
_WIN = re.compile(r'<(?:video|div)\b[^>]*class="clip (?:burn|wipe|shapewipe)\b[^"]*"[^>]*>')


def _win(tag):
    a = re.search(r'data-start="([\d.]+)"', tag)
    b = re.search(r'data-duration="([\d.]+)"', tag)
    return (float(a.group(1)), float(a.group(1)) + float(b.group(1))) if a and b else None


def _hard(s, dr, els, mels, js):
    """the cut into shot s is a clean hard cut of its own picture on this page -> "" or why not: its own <video>, the page's own
    hard cut (the cuts-only tl.set pair at its cut), no burn / wipe / shape wipe / dip over the cut, no smash / whip / dip"""
    sid = s.get("id")
    if not isinstance(dr, dict) or not dr.get("video") or dr.get("owner") != sid or not dr.get("tid"):
        return f"shot {sid} is not its own picture here"
    t = float(s.get("start", 0))
    if s.get("transition") in ("smash", "whip", "dip", "fade", "wipe", "push", "zoomthru", "tv"):
        return f"shot {sid} does not cut in hard"
    if js is not None:
        need = f'tl.set("#{dr["tid"]}",{{opacity:0}},{float(dr["cs"]):.3f});tl.set("#{dr["tid"]}",{{opacity:1}},{t:.3f});'
        if not any(need in x for x in js):
            return f"shot {sid} does not cut in hard"
    for tag in [m.group(0) for e in els for m in _WIN.finditer(e)]:
        w = _win(tag)
        if w and w[0] < t + 0.3 and w[1] > t - 0.3:
            return f"shot {sid} does not cut in hard"
    for e in mels or []:
        if "dddip" in e:
            w = _win(e)
            if w and w[0] < t + 0.3 and w[1] > t - 0.3:
                return f"shot {sid} does not cut in hard"
    return ""


def _copied(r, dr, els, mels):
    """a template on this page plays a copy of the shot's clip (ctx.media's mm<N>_<file stem>.mp4): its blur would not be baked"""
    path = (r.get("file") if isinstance(r, dict) else None) or (dr or {}).get("path")
    if not path:
        return False
    stem = os.path.splitext(os.path.basename(str(path)))[0].replace(" ", "_")
    pat = re.compile(r'src="media/mm\d+_' + re.escape(stem) + r'\.mp4"')
    return any(pat.search(e) for e in list(els or []) + list(mels or []))


def on_page(bed, s, shots, drawn, els, mels, js=None, reg=None):
    """the page's own check of a bed's followers, in the plan's order (the first that fails stops the group): on this page, its own
    picture, a hard cut (the page's own cut, no burn / wipe / dip over it), for a blur no template copy of its clip -> (kept, why):
    kept = the bed in absolute times with the followers kept ("fs": [(id, start, end)]), its ends cut to them (it lingers to the
    next cut only when that cut is a clean hard cut on this page); None when the anchor itself cannot carry it. A blur whose
    anchor's clip a template copies keeps its veil alone (kw)"""
    sid = s.get("id")
    st = float(s.get("start", 0))
    dr0 = drawn.get(sid) if isinstance(drawn, dict) else None
    if not isinstance(dr0, dict) or not dr0.get("video") or dr0.get("owner") != sid or not dr0.get("tid"):
        return None, f"shot {sid}'s clip is not its own picture here"
    page = [x for x in shots if isinstance(x, dict)]
    me = next((n for n, x in enumerate(page) if str(x.get("id")) == str(sid)), None)
    if me is None:
        return None, f"shot {sid} is not on this page"

    def end(n):
        nx = float(page[n + 1]["start"]) if n + 1 < len(page) else float(page[n].get("start", 0))
        return float(page[n].get("_own_end", page[n].get("end", nx)))
    bed = dict(bed)
    if bed.get("k") == "blur" and _copied((reg or {}).get(str(sid)), dr0, els, mels):
        bed.update(k="veil", kw="a template copies its clip: its veil alone")
        bed.pop("bl", None)
    kept, fs, why = [], [], ""
    for n_, fid in enumerate(bed.get("f") or []):
        n = me + 1 + n_
        if n >= len(page):
            why = f"shot {fid} is on the next page"
            break
        s2 = page[n]
        if str(s2.get("id")) != str(fid):
            why = f"shot {fid} is not next on this page"
            break
        dr = drawn.get(s2.get("id")) if isinstance(drawn, dict) else None
        why = _hard(s2, dr, els, mels, js)
        if not why and bed.get("k") == "blur" and _copied((reg or {}).get(str(fid)), dr, els, mels):
            why = f"a template copies shot {fid}'s clip"
        if why:
            break
        kept.append(str(fid))
        fs.append((s2.get("id"), float(s2.get("start", 0)), end(n)))
    last = me + len(kept)
    gend = end(last)
    e = min(st + float(bed["e"]), gend - 0.05)
    nxt = page[last + 1] if last + 1 < len(page) else None
    clean = nxt is not None and not _hard(nxt, drawn.get(nxt.get("id")) if isinstance(drawn, dict) else None, els, mels, js)
    z = gend if (gend - e <= LINGER + 1e-9 and clean) else e
    return dict(bed, f=kept, fs=fs, e=round(e, 3), z=round(z, 3), mid=bool(z < gend - 1e-6)), why


def stop_at(kept, n):
    """a close face on follower n (from 0): the group ends before it - that cut is a clean hard cut (on_page kept it), so the bed may
    linger to it"""
    fs = list(kept.get("fs") or [])[:n]
    gend = float(kept["fs"][n][1])
    e = min(float(kept["e"]), gend - 0.05)
    z = gend if gend - e <= LINGER + 1e-9 else e
    return dict(kept, f=[str(x[0]) for x in fs], fs=fs, e=round(e, 3), z=round(z, 3), mid=bool(z < gend - 1e-6))


def close_face(fs):
    """a close face in the samples (footdesign_draw.faces): a sure detection (photofx.FACE_SURE) at least a tenth of the frame wide"""
    from studio import footdesign_draw as D, photofx as PX
    return any(len(f) > 5 and float(f[4]) >= PX.FACE_SURE and float(f[5]) >= FACE_W * D.W for smp in fs or [] for f in smp or [])


def _blurred(rgb, px):
    """an analysis frame (half the page) blurred as the bake blurs the page's clip: at a quarter of the page, sigma = px / 4"""
    import cv2
    h, w = rgb.shape[:2]
    q = cv2.resize(rgb, (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(q, (0, 0), sigmaX=max(0.1, float(px) / 4.0))
    return cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)


def under(frs, bed, al):
    """the samples as the bed shows them: a blur blurred as the bake does it, then the veil at depth al -> [(t, rgb)]"""
    import numpy as np
    from studio import footdesign_draw as D
    over = np.array(D.rgb_of(bed.get("c"), (0, 0, 0)), dtype=np.float32)
    out = []
    for t, rgb in frs or []:
        x = _blurred(rgb, bed.get("bl") or BLUR_PX) if bed.get("k") == "blur" else rgb
        x = x.astype(np.float32) * (1.0 - float(al)) + over * float(al)
        out.append((t, np.clip(x + 0.5, 0, 255).astype(np.uint8)))
    return out


def rungs(bed):
    al, mx = float(bed.get("al") or VEIL), float(bed.get("mx") or MAX)
    return [al] + [x for x in RUNGS if al < x <= mx + 1e-9]


def alpha(frs, bed, ink):
    """the veil's depth on this page: its base, then the ladder's rungs up to its cap - the first where the ink reads over the whole
    frame (footdesign_draw.contrast >= NEED) over the samples as the bed shows them (a blur blurred); none: its top rung"""
    from studio import footdesign_draw as D
    base = [(t, _blurred(x, bed.get("bl") or BLUR_PX)) for t, x in frs] if bed.get("k") == "blur" and frs else frs
    rs = rungs(bed)
    for x in rs:
        if D.contrast(base, (0, 0, D.W, D.H), ink, bed.get("c"), x) >= D.NEED:
            return x
    return rs[-1]


def veil(eid, bed, a, z, al, tempo):
    """the veil: one div in the page's own elements from the card's landing a to the bed's end z, its ramp (linear), its lift when it
    ends mid-shot (footdesign_draw.leave: 2a's 0.25 s fade - never a pop-off inside a shot; on a cut it ends with the cut) -> (html,
    [js]); literal numbers only"""
    from studio import footdesign_draw as D
    r, g, b = D.rgb_of(bed.get("c"), (0, 0, 0))
    vid = f"{eid}bed"
    html = (f'<div id="{vid}" class="clip fdv" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="12" '
            f'style="position:absolute;left:0;top:0;width:1920px;height:1080px;background:rgba({r},{g},{b},{float(al):.2f});opacity:0;'
            f'pointer-events:none"></div>')
    js = [f'tl.fromTo("#{vid}",{{opacity:0}},{{opacity:1,duration:{float(bed.get("r") or VEIL_RAMP):.2f},ease:"none"}},{a:.3f});']
    if bed.get("mid"):                                 # (2a's exit: never a pop-off inside a shot - its 0.25 s fade, whatever the profile)
        js.append(D.leave(f"#{vid}", z, tempo or {}))
    return html, js


def _bake_name(job):
    st = os.stat(job["src"])
    key = json.dumps([FILTER_V, job["bl"], job.get("m0"), job.get("r"), job.get("m2"), job.get("L"), st.st_size, int(st.st_mtime)])
    return f"{job['tid']}_fdb{hashlib.sha1(key.encode('utf-8')).hexdigest()[:8]}.mp4"


def bake(hf, job):
    """ONE FFmpeg pass over a shot's normalised clip (hf/media/<tid>.mp4; hf_build.norm_video's encode): its blurred copy (a quarter
    of the page, sigma = px / 4) laid over it, its alpha ramped in at m0 (a follower: blurred from frame 0) and lifted at m2 (the
    bed's end mid-shot; none: to the clip's end) - the same frames and length, a keyframe every 30 frames, bt709, no dim (the veil
    is the dim). Written to <name>.tmp, then renamed; never in place (norm_video's cache would keep a blurred s<id>.mp4). A copy made
    before for the same clip and blur is reused (0 s); a new one removes the shot's older copies -> (name, FFmpeg seconds, why) -
    name None when it failed (no .tmp left)"""
    media = os.path.join(hf, "media")
    try:
        name = _bake_name(job)
    except OSError:
        return None, 0.0, "no clip to bake"
    out = os.path.join(media, name)
    if os.path.isfile(out):
        return name, 0.0, ""
    for f in os.listdir(media):
        if re.fullmatch(re.escape(job["tid"]) + r"_fdb[0-9a-f]{8}\.mp4(\.tmp)?", f):
            try:
                os.remove(os.path.join(media, f))
            except OSError:
                pass
    fx = ["scale=480:270:flags=area", f"gblur=sigma={float(job['bl']) / 4.0:g}", "scale=1920:1080:flags=bilinear", "format=yuva420p"]
    if job.get("m0") is not None:
        fx.append(f"fade=t=in:st={max(0.0, float(job['m0'])):.3f}:d={float(job.get('r') or BLUR_RAMP):.3f}:alpha=1")
    if job.get("m2") is not None:
        fx.append(f"fade=t=out:st={max(0.0, float(job['m2'])):.3f}:d={float(job.get('L') or LIFT):.3f}:alpha=1")
    graph = f"[0:v]split=2[s][b];[b]{','.join(fx)}[bl];[s][bl]overlay=eof_action=pass:format=auto,format=yuv420p[v]"
    tmp = out + ".tmp"
    t0 = time.time()
    try:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", job["src"], "-an", "-filter_complex", graph, "-map", "[v]",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-g", "30", "-keyint_min", "30", "-sc_threshold", "0", "-movflags", "+faststart", "-f", "mp4", tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=max(60.0, 15.0 * float(job.get("secs") or 4.0)))
        why = f"ffmpeg rc {r.returncode}" if r.returncode else ""
    except subprocess.TimeoutExpired:
        why = "ffmpeg timed out"
    except Exception as e:                             # noqa: BLE001 - a bake that cannot run: the veil alone
        why = f"ffmpeg could not run ({type(e).__name__})"
    secs = round(time.time() - t0, 2)
    if not why and not (os.path.isfile(tmp) and os.path.getsize(tmp) > 0):
        why = "ffmpeg wrote no file"
    if why:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return None, secs, why
    os.replace(tmp, out)
    return name, secs, ""


def swap_at(els, dr, name):
    """the shot's own <video> inside its range of the page's elements, its src the baked copy -> (index, the element) or None"""
    e0, e1 = dr.get("els") or (0, len(els))
    tid = dr["tid"]
    for i in range(max(0, int(e0)), min(int(e1), len(els))):
        m = re.search(r'<video id="' + re.escape(tid) + r'"[^>]*>', els[i])
        if m and f'src="media/{tid}.mp4"' in m.group(0):
            tag = m.group(0).replace(f'src="media/{tid}.mp4"', f'src="media/{name}"', 1)
            return i, els[i][:m.start()] + tag + els[i][m.end():]
    return None


def swap(els, dr, name):
    """the shot's own <video> plays its baked copy: its src only (start, length, media start untouched) -> True when swapped"""
    got = swap_at(els, dr, name)
    if got:
        els[got[0]] = got[1]
    return bool(got)


def quiet(fdp, group, a, z):
    """the icon stickers (hf_build.auto_icons) on the anchor and its followers whose window meets the bed's [a, z]: turned off (the
    note's "off" says "icon") -> how many"""
    n = 0
    for s in group:
        st = float(s.get("start", 0))
        for k, o in enumerate(s.get("overlays") or []):
            if isinstance(o, dict) and o.get("type") == "icon":
                t0 = st + float(o.get("at", 0) or 0)
                if t0 < z and t0 + float(o.get("dur", 2.4) or 2.4) > a:
                    fdp.turn_off(s.get("id"), k, "icon")
                    n += 1
    return n


def finish(beds_here, hf, drawn, shots, els, fdp, prof, log=None):
    """the page's beds, all at once - nothing on the page changes here (page() applies the result): every blur bed's clips baked, 4
    at a time; a bed whose bake or swap failed keeps its veil alone at its top rung (said); each bed's veil; the icon stickers in its
    window off; the note's rows -> (the veils' html, their js, [(element index, the element with its baked src)])"""
    from concurrent.futures import ThreadPoolExecutor
    by_id = {str(s.get("id")): s for s in shots if isinstance(s, dict)}
    jobs = []
    for n, (sid, kb) in enumerate(beds_here):
        if kb.get("k") != "blur":
            continue
        ids = [str(sid)] + [str(x) for x in kb.get("f") or []]
        for q, x in enumerate(ids):
            dr = drawn.get(by_id[x].get("id"))
            cs, m0 = float(dr["cs"]), float(dr.get("media0", 0.3))
            lift = q == len(ids) - 1 and bool(kb.get("mid"))
            jobs.append((n, x, dr, {"tid": dr["tid"], "src": os.path.join(hf, "media", f"{dr['tid']}.mp4"), "bl": kb.get("bl") or BLUR_PX,
                                    "m0": round(m0 + float(kb["a"]) - cs, 3) if q == 0 else None, "r": float(kb.get("r") or BLUR_RAMP),
                                    "m2": round(m0 + float(kb["z"]) - cs - LIFT, 3) if lift else None,
                                    "L": LIFT if lift else None, "secs": _clip_s(float(dr["dur"]))}))
    res = {}
    if jobs:
        with ThreadPoolExecutor(max_workers=4) as ex:
            for (n, x, dr, _job), got in zip(jobs, ex.map(lambda j: bake(hf, j[3]), jobs)):
                res[(n, x)] = (dr, got)
    html, vjs, repl = [], [], []
    for n, (sid, kb) in enumerate(beds_here):
        s = by_id[str(sid)]
        st = float(s.get("start", 0))
        al = float(kb["al"])
        if kb.get("k") == "blur":
            ids = [str(sid)] + [str(x) for x in kb.get("f") or []]
            got = [res.get((n, x)) for x in ids]
            bad = next(((g[1][2] if g else "not baked") for g in got if not g or g[1][0] is None), None)
            for x, g in zip(ids, got):
                if g and g[1][0] is not None:
                    fdp.baked.append([F._idv(x), g[1][0], g[1][1]])
                    fdp.bake_secs = round(fdp.bake_secs + g[1][1], 2)
            if not bad:
                sw = [swap_at(els, g[0], g[1][0]) for g in got]
                if any(x is None for x in sw):
                    bad = "no <video> of its own to swap"
                else:
                    repl.extend(sw)
            if bad:
                kb = dict(kb, k="veil", kw=f"the blur could not be baked ({bad}): its veil alone")
                al = rungs(kb)[-1]
                F._say(log, f"[footdesign] WARNING shot {sid}: its blur was not baked ({bad}) - its veil alone")
        h, j = veil("fd" + re.sub(r"[^A-Za-z0-9_-]", "_", str(sid)), kb, float(kb["a"]), float(kb["z"]), al, prof.get("tempo") or {})
        html.append(h)
        vjs.extend(j)
        quiet(fdp, [s] + [by_id[str(x)] for x in kb.get("f") or [] if str(x) in by_id], float(kb["a"]), float(kb["z"]))
        row = [F._idv(sid), kb["k"], kb["p"], round(al, 2), round(float(kb["a"]) - st, 3), round(float(kb["e"]) - st, 3),
               round(float(kb["z"]) - st, 3), [F._idv(x) for x in kb.get("f") or []]]
        if kb.get("kw"):
            row.append(kb["kw"])
        fdp.beds.append(row)
    return html, vjs, repl


def windows(d, t0):
    """Fast export's estimate of a bed pick (its exit at e replaces 2a's at b): the card's exit (2a's window, its 0.25 s fade), the
    veil's ramp, its lift mid-shot (the same fade) - nothing more when it ends on a cut"""
    bed = d["bed"]
    a, e, z = t0 + float(d["a"]), t0 + float(bed["e"]), t0 + float(bed["z"])
    r = float(bed.get("r") or VEIL_RAMP)
    out = [(e - F.EXIT - 0.15, e + 0.1), (a - 0.05, a + r + 0.05)]
    if abs(z - e) < 1e-6:
        out.append((z - F.EXIT - 0.15, z + 0.1))
    return out
