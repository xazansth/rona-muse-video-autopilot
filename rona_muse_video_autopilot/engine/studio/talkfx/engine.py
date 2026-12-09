# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx engine hooks: the facecam (Clipper 1 family) build and the Podcast Reaper clip build call these; each returns plain data
(HTML strings, time windows, caption ranges) so the engines stay in charge of their pages.

facecam (studio/facecam.py build, output times) and Head Cast (studio/headcast.py build, every preset, 16:9 + 9:16):
  plan = facecam(slug, cfg, K, beats, total, segs, words, joins, punch, video, hf, style_mod=C1)   -> None when the video has no
                     talkfx beat, or the style shows the speaker in a window / card (face_windowed: skipped with a message);
                     the build runs its CSS through face_css() so the clips (<video class="tfxv">) get every #facev rule (grade...)
  plan = headcast(slug, cfg, K, beats, segs, words, ops, video, hf, W, H, accent, grade)   ops = headcast.face_ops (its #fz camera)
  plan["html"]       <video> clips to put inside #facew right after #fz (they follow #facew's transitions, under captions / devices)
  plan["wins"]       [[t0, t1], ...] - the build leaves these out of the caption matte (the old matte would show the un-effected
                     speaker on top of the effect) and puts caption groups there in FRONT; plan["edges"] = caption group breaks
  plan["caps_off"]   ranges whose effect hides the captions;  plan["marks"] = effect moments for the sound agent
clipper (studio/clipper.py build_short, layout "full" only - every built-in style + the 16 Clipper styles):
  prep = clipper(slug, c, st, items, pieces, h0, total, words, base, hf, splits, punch_end)  items = [(k, fx, oa, ob)] output times
  prep[k] = {"html", "label", "caps", "oa", "ob", "ks"} for the first fx of each render window (ks = every fx index in that clip),
             None for the others (drawn in its pass) and for a skipped one
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os
import re
import shutil

from studio import talkfx as R
from studio.talkfx import request as Q
from studio.talkfx.core import Refuse


def minus(segs, wins):
    """segments [(a, b)] minus windows [(t0, t1)] -> the remaining pieces (>= 0.05 s)"""
    out = []
    for a, b in segs:
        cur = [(a, b)]
        for t0, t1 in wins:
            nxt = []
            for x, y in cur:
                if t1 <= x or t0 >= y:
                    nxt.append((x, y)); continue
                if t0 - x > 0.05:
                    nxt.append((x, t0))
                if y - t1 > 0.05:
                    nxt.append((t1, y))
            cur = nxt
        out += cur
    return out


FPS = 30                                                # the facecam / Head Cast / clip pages (and _prepare_beats' frame grid)


def clip_times(t0, t1, fps=FPS):
    """a talkfx clip's data-start / data-duration (strings) so the page shows EXACTLY the frames it was rendered for: frame
    round(t0 * fps) = the clip's frame 0 ... round(t1 * fps) - 1 = its last frame, never one frame late / past the window.
    HyperFrames shows a video from data-start to data-start + data-duration (both ends inclusive) and picks its frame
    floor((t - start) * fps): a start written as the plain window time rounded to 3 decimals ("0.967" for frame 29 = 0.96667)
    started the clip one frame late and kept it on one frame PAST its end - on a window that ends on a cut, the first frame of the
    next shot came out with the old shot's zoom (a jump frame). Half a frame early on both ends is exact under either rule."""
    f0, f1 = int(round(t0 * fps)), int(round(t1 * fps))
    f1 = max(f1, f0 + 1)
    return f"{max(f0 - 0.5, 0) / fps:.4f}", f"{(f1 - max(f0 - 0.5, 0) - 0.5) / fps:.4f}"


def inside(t, wins, pad=0.02):
    return any(t0 - pad <= t < t1 - pad for t0, t1 in wins)


def _trim_to(b, segs, tag):
    """a talkfx beat may only sit on the speaker: trim it to the face segment it starts in (b-roll / full-screen devices cover it)"""
    best = None
    for a, e in segs:
        lo, hi = max(a, b["t"]), min(e, b["e"])
        if hi - lo > 0.05 and (best is None or hi - lo > best[1] - best[0]):
            best = (lo, hi)
    if best is None:
        print(f"[talkfx] {tag}: covered by b-roll / a full-screen device everywhere - skipped"); return False
    if best[0] > b["t"] + 0.02 or best[1] < b["e"] - 0.02:
        print(f"[talkfx] {tag}: trimmed to the face {best[0]:.2f}-{best[1]:.2f}s (b-roll / a full-screen device covers the rest)")
    if best[1] - best[0] < 0.3:
        print(f"[talkfx] {tag}: only {best[1] - best[0]:.2f}s on the face - skipped"); return False
    b["t"], b["e"] = round(best[0], 3), round(best[1], 3)
    return True


def _num(v):
    return Q._num(v)


def snap_end(t, e, cuts, after=0.35, before=0.25):
    """an effect that ends just BEFORE a cut runs on to it (its end - often a camera move snapping back - hides in the cut, never
    a jump a few frames before the real one); one that spills just PAST a cut stops on it (never a few frames of it on the next shot)"""
    nxt = [c for c in cuts if e + 1e-3 < c <= e + after]
    if nxt:
        return round(min(nxt), 4)
    prv = [c for c in cuts if e - before <= c < e - 1e-3 and c - t >= 0.6]
    return round(max(prv), 4) if prv else e


def hits(spec, rb):
    """the beat's moments for the sound agent (video seconds): its start + the effect's own hits (a stamp's slam, a flip, a post)"""
    d = rb["end"] - rb["start"]
    return sorted({round(rb["start"], 3)} | {round(rb["start"] + m, 3) for m in spec.marks_of(rb, d)})


def _render(jobs, names, log=print):
    from studio.talkfx.render import hidden_fx, render_many, report
    res = render_many(jobs, log=log)
    out = []
    for nm, r in zip(names, res):
        if isinstance(r, Refuse):
            print(f"[talkfx] {nm}: refused - {r}"); out.append(None)
        elif isinstance(r, Exception):
            print(f"[talkfx] WARNING {nm}: render failed - {str(r).splitlines()[0][:300]}"); out.append(None)
        elif hidden_fx(report(r)):                   # its content sits behind OTHER people: nobody could read it, no hit marks for it
            print(f"[talkfx] WARNING {nm}: skipped - " + ", ".join(f"{100 * v:.0f} % of {k}" for k, v in hidden_fx(report(r)))
                  + " hidden by other people in frame (behind them / kept off their faces); put it on a close-up of one speaker"); out.append(None)
        else:
            out.append(r)
    return out


def _prepare_beats(items, root, aspect, when, tag):
    """[(b, t, e)] -> render beats per window; refused / unknown beats dropped with their reason"""
    ok = []
    for b, t, e in items:
        nm = f"{tag} {b.get('fx')} {t:.1f}s"
        try:
            name, look = R.resolve(b.get("fx"))
        except KeyError as ex:
            print(f"[talkfx] {nm}: {str(ex).strip(chr(39) + chr(34))} - skipped"); continue
        spec = R.EFFECTS[name]
        prob = R.check(spec, dict(b, look=b.get("look") or look), aspect=aspect, root=root)
        if prob:
            print(f"[talkfx] {nm}: {prob} - skipped"); continue
        try:
            rb = Q.to_beat(b, t, e, when)
        except Refuse as ex:
            print(f"[talkfx] {nm}: {ex} - skipped"); continue
        R.annotate(b)
        ok.append((t, e, (b, rb, spec)))
    wins = Q.windows(ok)
    for w in wins:                                   # on frame boundaries (30 fps): the clip's first frame IS data-start
        w[0], w[1] = round(w[0] * 30) / 30, max(round(w[1] * 30) / 30, round(w[0] * 30) / 30 + 1 / 30)
    return wins


# ================================================================ facecam (clipper1 family)
def facecam(slug, cfg, K, beats, total, segs, words, joins, punch, video, hf, aspect="9:16", style_mod=None):
    """the Clipper styles' facecam build: #fz alternates 1.0 / punch at the jump cuts (origin 50 % 36 % - #fz's inline style, which
    beats any style sheet rule on it). A style that shows the speaker in a window / card skips the talkfx beats (face_windowed)."""
    tf = [b for b in beats if b.get("type") == "talkfx"]
    if tf and face_windowed(cfg, K, style_mod):
        print(f"[talkfx] {slug}: this style shows the speaker in a window / card - talking-head effects need the full frame: "
              f"{len(tf)} talkfx beat(s) skipped (use the style's plain full-frame layout, or another Clipper style)")
        return None
    return _face_layer(slug, cfg, K, beats, segs, words, Q.facecam_cam(joins, punch, total), video, hf, aspect, K.th.get("ac"),
                       cuts=joins)


def headcast(slug, cfg, K, beats, segs, words, ops, video, hf, W, H, accent, grade="none"):
    """Head Cast Studio (every creator preset + the member's trained styles, 16:9 and 9:16): ops = the build's own #fz camera
    (studio/headcast.face_ops: per-shot origin + scale, slow creeps, the opening settle, smooth push-ins) baked into each clip; the
    clip gets the preset's grade filter like the face video under it"""
    cuts = [round(op[1] + .004, 3) for op in ops if op[0] == "set" and op[1] > 0]     # shot starts (each set is 4 ms early)
    return _face_layer(slug, cfg, K, beats, segs, words, Q.headcast_cam(ops, W, H), video, hf, "16:9" if W > H else "9:16", accent,
                       size=(W, H), css=f"filter:{grade}" if grade and grade != "none" else "", tag="headcast", cuts=cuts)


def face_css(css):
    """a Clipper style's CSS -> the same CSS where every rule on the face video (#facev: its grade filter, object-position, a blur)
    also applies to the talkfx clips (<video class="tfxv"> inside #facew): the speaker keeps the style's look through an effect
    instead of jumping to the ungraded footage at both of its edges"""
    def sel(m):
        parts = [p_ for p_ in m.group(1).split(",")]
        add = []
        for p_ in parts:
            if re.search(r"#facev(?![\w-])", p_):
                tail = re.search(r"#facev((?:[.:\[][^\s>+~]*)?)", p_).group(1)
                add.append("video.tfxv" + tail)
        return (m.group(1) + "".join("," + a for a in add if a not in parts)) + "{"
    return re.sub(r"([^{}@;]+)\{", lambda m: sel(m) if "#facev" in m.group(1) else m.group(0), css)


def face_windowed(cfg, K, mod=None):
    """does this Clipper style (mod = its module) show the speaker in a window / card (clipper11's card, an opt-in "showcase"
    layout, a style CSS that moves or clips #facew)? talkfx clips are full-frame renders: a window would crop them (Head Cast skips
    its window layouts too)"""
    import sys
    mod = mod or sys.modules.get(type(K).__module__)
    if getattr(mod, "WINDOW", False) or getattr(K, "showcase", False) is True:
        return True
    show = cfg.get("show") if isinstance(cfg.get("show"), dict) else {}
    if show.get("layout") == "showcase":
        return True
    css = (getattr(mod, "CSS", "") or "") + "".join(x for x in getattr(K, "els", []) if isinstance(x, str) and "<style>" in x)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sels = [x.strip() for x in m.group(1).split(",")]
        moves = re.search(r"(^|;)\s*(left|top|width|height|inset|bottom|right|clip-path)\s*:", m.group(2))
        if moves and any(re.fullmatch(r"(?:<style>)?#facew", x) for x in sels):
            return True
    return False


def _face_layer(slug, cfg, K, beats, segs, words, cam, video, hf, aspect, accent, size=None, css="", tag="facecam", cuts=()):
    from studio.clipper import P
    tf = [b for b in beats if b.get("type") == "talkfx"]
    if not tf:
        return None
    items = []
    for b in tf:
        if _trim_to(b, segs, f"beat {b.get('k')} talkfx {b.get('fx')}"):
            b["e"] = snap_end(b["t"], b["e"], list(cuts) + [x for sg in segs for x in sg])
            items.append((b, b["t"], b["e"]))

    def when(v):
        n = _num(v)
        return n if n is not None else K.when(v, None)
    wins = _prepare_beats(items, P(slug), aspect, when, "beat")
    jobs, names = [], []
    for t0, t1, grp in wins:
        jobs.append(Q.make_job(video, t0, t1, [rb for _, rb, _ in grp], cam=cam, accent=accent, words=words,
                               emph=cfg.get("emph"), root=P(slug), cache=P(slug, "talkfx"), size=size))
        names.append(" + ".join(rb["fx"] for _, rb, _ in grp))
    paths = _render(jobs, names)
    plan = {"html": "", "wins": [], "edges": set(), "caps_off": [], "marks": [], "used": []}
    for k, ((t0, t1, grp), p) in enumerate(zip(wins, paths)):
        if not p:
            continue
        name = f"tfx_{k}.mp4"
        shutil.copy(p, os.path.join(hf, "media", name))
        ds, dd = clip_times(t0, t1)                      # frame-exact (never a frame late / one past the window)
        ti = K.track() if callable(getattr(K, "track", None)) else 90 + k % 5
        plan["html"] += (f'<video class="clip tfxv" data-start="{ds}" data-duration="{dd}" data-track-index="{ti}" muted playsinline '
                         f'src="media/{name}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;{css}"></video>')
        plan["wins"].append((t0, t1)); plan["edges"] |= {round(t0, 3), round(t1, 3)}
        for b, rb, spec in grp:
            b["_tfx_ok"] = True                          # + the effect as built (short.json -> the sound brief: no start-time matching)
            b["_tfx_brief"] = {"fx": rb["fx"], "look": rb.get("look"), "hits": hits(spec, rb),
                               **({"text": str(b["text"])} if isinstance(b.get("text"), (str, int, float)) and str(b["text"]).strip() else {})}
            if spec.caps_of(b) == "off":
                plan["caps_off"].append((rb["start"], rb["end"]))
            plan["marks"] += hits(spec, rb); plan["used"].append(rb["fx"])
    print(f"[talkfx] {slug}: {len(plan['wins'])} talkfx window(s) ({', '.join(plan['used']) or 'none'}) in the {tag} face layer"
          + (" - captions in front there, no caption matte inside" if tag == "facecam" else " - no person matte inside"))
    return plan


def overlaps(a, b, wins, pad=0.0):
    """does [a, b] overlap any window?"""
    return any(a < t1 + pad and b > t0 - pad for t0, t1 in wins)


# ================================================================ clipper (Podcast Reaper clip styles, layout full)
def style_accent(st):
    for k in ("accent", "ac"):
        if isinstance(st.get(k), str) and st[k].startswith("#"):
            return st[k]
    css = st.get("css") or ""
    m = re.search(r"--ac\s*:\s*(#[0-9a-fA-F]{6})", css) or re.search(r"\.em\s*\{[^}]*?color\s*:\s*(#[0-9a-fA-F]{3,6})", css)
    return m.group(1) if m else "#FFD60A"


ONE_FACE = ("single", "speaker")                        # clipper framings with ONE speaker on screen (not split / letterbox / wide)
# effects that put the on-screen speaker's face (face_chip) next to "the member's own" name / handle / Follow - a profile card. In a
# podcast / stream clip the face is usually a guest's or another show's host: their face as the avatar of the member's channel (a
# false endorsement) or a fake profile card of a real person. Refused in clips unless the fx says "speaker_is_member": true (the
# member clips their OWN show and is the one on screen - they said so); without these keys the effects draw no card (a handle alone
# is only drawn on the name / reply row).
IDENTITY_KEYS = {"pastel-word": ("name",), "profile-wall": ("name",), "glass-widgets": ("name",), "comment-box": ("reply",)}


def identity_card(fx):
    """the profile-card keys a clip fx sets (pastel-word / profile-wall / glass-widgets name, comment-box reply: the speaker's face chip)
    -> [keys] when they would put the on-screen speaker's face next to a name, else []"""
    try:
        name = R.resolve(fx.get("fx"))[0]
    except KeyError:
        return []
    if fx.get("speaker_is_member") is True:
        return []
    return [k for k in IDENTITY_KEYS.get(name, ()) if str(fx.get(k) or "").strip()]


def clipper(slug, c, st, items, pieces, h0, total, words, base, hf, splits=(), punch_end=None, layout="full", frames=None):
    """items [(k, fx, oa, ob)] (output times) of the short's talkfx fx -> {k: {...} | None}. frames = cut_pieces' framing per piece:
    a talkfx window may only cover one-speaker crops (a split / letterboxed / wide piece has no single face to work on)"""
    from studio.clipper import P, to_out
    from studio.clipper1 import word_time
    out = {k: None for k, *_ in items}
    if not items:
        return out
    if layout != "full":
        print(f"[talkfx] {c['id']}: talkfx needs a full-frame style (this style shows the speaker in a {layout}) - "
              f"{len(items)} talkfx fx skipped"); return out
    spans, o = [], h0
    for i, (a, b) in enumerate(pieces):
        spans.append((o, o + b - a, (frames[i] or {}).get("type") if frames and i < len(frames) else "single")); o += b - a
    sel = []
    for k, fx, oa, ob in items:
        if any(sa - 0.02 <= oa < sb or sa < ob <= sb + 0.02 for sa, sb in splits):
            print(f"[talkfx] {c['id']}: fx {k} ({fx.get('fx')}) sits in a split / photo_top window - skipped"); continue
        bad = sorted({ty for s0, s1, ty in spans if s0 < ob - 0.02 and s1 > oa + 0.02 and ty not in ONE_FACE})
        if bad:
            print(f"[talkfx] {c['id']}: fx {k} ({fx.get('fx')}) covers a {'/'.join(bad)} framing (not one speaker in a close crop) - "
                  f"skipped; put it on a close-up moment"); continue
        idk = identity_card(fx)
        if idk:
            print(f"[talkfx] {c['id']}: fx {k} ({fx.get('fx')}) puts the speaker's face next to {'/'.join(idk)} (a profile card) - in a "
                  f"clip the face on screen is the guest's / the show's, not the member's: skipped. Leave out {'/'.join(idk)} (no card), "
                  f"or add \"speaker_is_member\": true only when the member clips their OWN show and is the one on screen"); continue
        ob = snap_end(oa, ob, [s0 for s0, _, _ in spans] + [s1 for _, s1, _ in spans])
        b = dict(fx, k=k, t=oa, e=ob)
        sel.append((b, oa, ob))

    def when(v):
        n = _num(v)
        if n is not None:                                  # clips.json times are SOURCE seconds
            o = to_out(pieces, n, "next")
            return None if o is None else o + h0
        return word_time(v, words)
    wins = _prepare_beats(sel, P(slug), "9:16", when, c["id"] + " fx")
    cam = Q.clipper_cam(pieces, h0, st.get("punch"), total, punch_end=punch_end)
    jobs, names = [], []
    for t0, t1, grp in wins:
        jobs.append(Q.make_job(base, t0, t1, [rb for _, rb, _ in grp], cam=cam, accent=style_accent(st), words=words, emph=c.get("emph"),
                               root=P(slug), cache=P(slug, "talkfx")))
        names.append(f"{c['id']} " + " + ".join(rb["fx"] for _, rb, _ in grp))
    paths = _render(jobs, names)
    for (t0, t1, grp), p in zip(wins, paths):
        if not p:
            continue
        b0 = grp[0][0]; k = b0["k"]; ds, dd = clip_times(t0, t1)
        name = f"tfx{k}.mp4"
        shutil.copy(p, os.path.join(hf, "media", name))
        html = (f'<div class="clip vid" style="z-index:7" id="tfxw{k}" data-start="{ds}" data-duration="{dd}" data-track-index="19">'
                f'<video id="tfx{k}" class="clip" data-start="{ds}" data-duration="{dd}" data-track-index="20" muted playsinline '
                f'src="media/{name}" data-volume="0" style="filter:var(--grade,none)"></video></div>')
        caps = [(rb["start"], rb["end"]) for b, rb, spec in grp if spec.caps_of(b) == "off"]
        out[k] = {"html": html, "label": "talkfx " + " + ".join(rb["fx"] for _, rb, _ in grp), "caps_off": caps, "oa": t0, "ob": t1,
                  "marks": sorted({m for _, rb, spec in grp for m in hits(spec, rb)}), "ks": sorted(b["k"] for b, _, _ in grp)}
    return out
