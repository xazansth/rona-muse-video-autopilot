# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx request parsing: engine beats (facecam.json / Head Cast beats on OUTPUT times, clips.json fx on SOURCE times) -> render
jobs (render.py). The engines call these; nothing here touches HTML.

  to_beat(b, start, end, when)        one engine beat -> a render beat {"fx", "start", "end", "look", params}; time params (ticks,
                                      flip, + the effect's times=) resolved by when(word | seconds) -> video seconds
  windows(beats)                      overlapping beats -> [[t0, t1, [beats]]] (one render pass each)
  make_job(...)                       the job dict (render.py docstring)
  facecam_cam(joins, punch, total)    the facecam #fz zoom schedule (jump cuts alternate 1.0 / punch around 50 % 36 %)
  clipper_cam(pieces, h0, punch, punch_end_span)   the clipper #vw schedule (1.0 / 1.11 per piece + the punch_end push, 50 % 50 %)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

from studio import talkfx as R
from studio.talkfx.core import Refuse

ENGINE_KEYS = ("type", "fx", "at", "until", "dur", "a", "b", "t", "e", "k", "full", "in", "out", "rid", "_tfx", "auto", "keep", "caps",
               "term", "score", "label_sheet", "speaker_is_member")
TIME_KEYS = ("ticks", "flip")


def is_talkfx(b):
    return isinstance(b, dict) and b.get("type") == "talkfx"


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def to_beat(b, start, end, when):
    """b = the engine beat (dict with "fx" + params); start / end = its window on the video timeline; when(spec) -> video seconds | None
    for a spoken word ("word", "word#2", "word@end") or a number (output / source seconds - the engine's when converts)"""
    name, look = R.resolve(b.get("fx"))
    spec = R.EFFECTS[name]
    d = {k: v for k, v in b.items() if k not in ENGINE_KEYS}
    d.update(fx=name, start=round(float(start), 4), end=round(float(end), 4))
    if look and not d.get("look"):
        d["look"] = look
    for k in set(spec.times) | set(TIME_KEYS):
        if d.get(k) in (None, "", []):
            continue
        vals = d[k] if isinstance(d[k], (list, tuple)) else str(d[k]).split("|")
        out = []
        for v in vals:
            t = when(v)
            if t is None:
                raise Refuse(f"{name}: {k} {v!r} is not a spoken word / time in this clip")
            out.append(round(float(t), 3))
        d[k] = out
    return d


def windows(items):
    """items [(t, e, payload)] -> [[t0, t1, [payload, ...]]] with overlapping items merged (one render pass)"""
    out = []
    for t, e, p in sorted(items, key=lambda x: (x[0], x[1])):
        if out and t < out[-1][1] - 1e-6:
            out[-1][1] = max(out[-1][1], e); out[-1][2].append(p)
        else:
            out.append([t, e, [p]])
    return out


CAM_PAD = 0.1                                          # s: a camera entry this close to the window can reach its frames


def _clean(w):
    return "".join(ch for ch in str(w) if ch.isalnum() or ch in "'-").lower()


def window_cam(cam, t0, t1):
    """only the zoom-schedule entries that cover a frame of [t0, t1] (render.cam_at: the LAST entry covering t wins, an uncovered
    frame is 1.0 at 50 % 50 % - nothing carries over from an earlier entry), in their order: the clip and its cache key depend on
    the window alone, so a Head Cast title dropped at 40 s or a new push-in elsewhere never re-renders this effect"""
    return [list(c) for c in (cam or ()) if c[0] < t1 + CAM_PAD and c[1] > t0 - CAM_PAD]


def window_emph(emph, words):
    """only the emph words spoken in the window (core.Fx.key_word matches them against the beat's own words), lower case, sorted:
    an emph word added elsewhere in the video never changes this clip's cache key"""
    said = {_clean(w["w"]) for w in words or ()}
    return sorted({str(x).lower() for x in emph or () if str(x).lower() in said})


def make_job(video, t0, t1, beats, cam=None, accent=None, words=None, emph=None, root=None, cache=None, out=None, size=None, res=None):
    t0, t1 = float(t0), float(t1)
    wds = [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in (words or []) if w["e"] > t0 - 0.5 and w["s"] < t1 + 0.5]
    j = {"video": os.path.abspath(video), "t0": round(t0, 4), "t1": round(t1, 4), "beats": beats, "cam": window_cam(cam, t0, t1),
         "accent": accent, "words": wds, "emph": window_emph(emph, wds), "root": os.path.abspath(root) if root else None}
    if cache:
        j["cache"] = os.path.abspath(cache)
    if out:
        j["out"] = os.path.abspath(out)
    if size:
        j["size"] = list(size)
    if res:
        j["res"] = int(res)
    return j


def facecam_cam(joins, punch, total, origin=(0.5, 0.36)):
    """facecam: tl.set(#fz, scale 1) at 0, then at the n-th join scale = punch (n even) / 1.0 (n odd)"""
    cuts = [0.0] + [j for j in joins if 0 < j < total] + [total]
    out = []
    for n_ in range(len(cuts) - 1):
        s = 1.0 if n_ == 0 else (float(punch) if (n_ - 1) % 2 == 0 else 1.0)
        out.append([round(cuts[n_], 4), round(cuts[n_ + 1], 4), s, s, origin[0], origin[1], "none"])
    return out


def clipper_cam(pieces, h0, punch, total, punch_end=None):
    """clipper full layout: #vw scale 1.0 / 1.11 alternating per kept piece when the style punches, 1 after the talk; punch_end =
    (t0, t1, scale) the slow power1.inOut push on the button line (origin 50 % 50 %)"""
    out, o = [], h0
    for k, (a, b) in enumerate(pieces):
        s = (1.0 if k % 2 == 0 else 1.11) if punch else 1.0
        out.append([round(o, 4), round(o + b - a, 4), s, s, 0.5, 0.5, "none"]); o += b - a
    if punch_end:
        t0, t1, pe = punch_end
        out.append([round(t0, 4), round(t1, 4), 1.0, float(pe), 0.5, 0.5, "power1.inOut"])
    return [x for x in out if x[2] != 1.0 or x[3] != 1.0]


def headcast_cam(ops, W, H):
    """Head Cast's #fz camera (studio/headcast.face_ops, the SAME ops its page gets: ("set", t, ox_px, oy_px, scale) and
    ("creep" | "settle" | "push", t0, dur, s0, s1, ease[, why])) -> the zoom schedule. Like a GSAP timeline the LATEST-STARTED move
    wins (ties: the one added last), a tween holds its end scale until the next move, every number rounded as the page prints it"""
    ev = []
    for i, op in enumerate(ops or ()):
        if op[0] == "set":
            _, t, ox, oy, s = op[:5]
            ev.append((round(float(t), 3), i, "set", round(float(ox)), round(float(oy)), float(s), float(s), 0.0, "none"))
        else:
            _, t0, d, s0, s1, ease = op[:6]
            ev.append((round(float(t0), 3), i, "tween", None, None, round(float(s0), 4), round(float(s1), 4), round(float(d), 3), ease))
    ev.sort(key=lambda x: (x[0], x[1]))
    out, ox, oy = [], W / 2, H * 0.36
    for k, (t, i, kind, x, y, s0, s1, d, ease) in enumerate(ev):
        if kind == "set":
            ox, oy = x, y
        nxt = ev[k + 1][0] if k + 1 < len(ev) else 1e9
        if nxt <= t:                                   # a later move at the same moment wins
            continue
        o = (round(ox / W, 6), round(oy / H, 6))
        if kind == "set" or d <= 0:
            out.append([t, nxt, s1, s1, o[0], o[1], "none"])
        else:
            out.append([t, round(min(nxt, t + d), 4), s0, s1, o[0], o[1], ease, d])
            if nxt > t + d + 1e-6:
                out.append([round(t + d, 4), nxt, s1, s1, o[0], o[1], "none"])
    return out
