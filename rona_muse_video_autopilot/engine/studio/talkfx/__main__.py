# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""python -m studio.talkfx list | info <fx> | demo <fx> | still <fx> <t,t> | reel | lint <slug> | selftest | job <job.json>
(full usage: the studio/talkfx/__init__.py docstring)"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from studio import talkfx as R
from studio.talkfx import core as C

ROOT = C.ROOT
CLIPS = {"9:16": os.path.join(ROOT, "projects", "talkfx_test", "face.mp4"), "16:9": os.path.join(ROOT, "projects", "talkfx_test169", "face.mp4")}
DEMO = os.path.join(ROOT, "projects", "talkfx_demo")


def _val(v):
    try:
        return json.loads(v)
    except ValueError:
        return v


def _kv(items):
    out = {}
    for it in items or []:
        if "=" not in it:
            sys.exit(f"param {it!r}: use key=value")
        k, v = it.split("=", 1); out[k] = _val(v)
    return out


def _words_near(clip):
    p = os.path.join(os.path.dirname(clip), "words.json")
    try:
        j = json.load(open(p, encoding="utf-8"))
        return j["words"] if isinstance(j, dict) else j
    except (OSError, ValueError, KeyError):
        return []


def _emph_near(clip):
    p = os.path.join(os.path.dirname(clip), "facecam.json")
    try:
        return json.load(open(p, encoding="utf-8")).get("emph") or []
    except (OSError, ValueError):
        return []


def sheet(video, out, a, d, n=8, cols=4, width=None):
    """n frames of [a, a + d] tiled cols wide -> out (jpg)"""
    from studio.talkfx.render import probe
    info = probe(video)
    w = width or (270 if info["w"] < info["h"] else 480)
    rows = (n + cols - 1) // cols
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(a, 0):.3f}", "-t", f"{d:.3f}", "-i", video, "-vf",
                    f"fps={n / max(d, 0.1):.4f},scale={w}:-2,tile={cols}x{rows}:padding=4:color=white", "-frames:v", "1", "-q:v", "3", out],
                   check=True)
    return out


def _clip(a):
    """the clip a demo / still / reel runs on: --clip <video>, --slug <project> (its face.mp4: a facecam / Head Cast project), else the
    owner's test clips (projects/talkfx_test*/face.mp4 - not shipped: projects/ stays on each PC)"""
    if a.clip:
        clip = os.path.abspath(a.clip)
    elif getattr(a, "slug", None):
        clip = next((os.path.join(ROOT, "projects", a.slug, f) for f in ("face.mp4", "base.mp4")
                     if os.path.exists(os.path.join(ROOT, "projects", a.slug, f))), os.path.join(ROOT, "projects", a.slug, "face.mp4"))
    else:
        clip = CLIPS[a.aspect]
        if not os.path.exists(clip):
            sys.exit(f"[talkfx] no test clip on this PC ({os.path.relpath(clip, ROOT)}) - run it on your own talking-head video: "
                     f"--clip <your face.mp4> or --slug <your facecam / Head Cast project>")
    if not os.path.exists(clip):
        sys.exit(f"[talkfx] no clip {clip} - pass --clip <your face.mp4> or --slug <your facecam / Head Cast project>")
    return clip


def _demo_job(a, spec, look, clip, stills=None):
    from studio.talkfx.render import probe
    from studio.talkfx.request import make_job
    info = probe(clip)
    aspect = "9:16" if info["w"] < info["h"] else "16:9"
    lo, hi = spec.dur
    dur = float(a.dur or spec.demo.get("dur") or min(max(2.4, lo), hi))
    at = float(a.at)
    pad = 0.0 if a.cmd == "reel" else 0.5
    t0 = max(0.0, at - pad); t1 = min(info["dur"] - 0.05, at + dur + pad)
    prm = {k: v for k, v in spec.demo.items() if k != "dur"}
    prm.update(_kv(getattr(a, "kv", None)))
    if a.images:
        prm["images"] = a.images
    beat = dict(prm, fx=spec.name, start=at, end=min(at + dur, t1))
    if look:
        beat["look"] = look
    tag = spec.name + (f"_{look}" if look else "") + ("_916" if aspect == "9:16" else "_169")
    j = make_job(clip, t0, t1, [beat], accent=a.accent, words=_words_near(clip), emph=_emph_near(clip), root=ROOT,
                 cache=os.path.join(DEMO, "cache"), res=a.res)
    if stills:
        j["stills"] = [at + float(s) for s in stills]; j["still_base"] = at
    if a.cmd == "reel":
        j["label"] = spec.name + (f" ({look})" if look else "")
    return j, tag, aspect, at, dur, t0, t1


def cmd_list(a):
    R.load()
    rows = [s for s in R.EFFECTS.values() if a.batch in (None, s.batch)]
    for s in rows:
        kind = s.kind_of({}) if not callable(s.kind) else "graphic*"
        looks = (" looks: " + ", ".join(s.looks)) if s.looks else ""
        print(f"{s.name:16s} [{s.batch:4s}] {kind:8s} {s.aspect:4s} v{s.value} caps {s.caps if isinstance(s.caps, str) else 'auto':4s}"
              f"{' HEAVY' if s.heavy else ''}{' scene' if s.gap_full else ''}  {s.desc}{looks}")
    print(f"{len(rows)} effect(s)" + (f"; batches that failed to load: {R.LOAD_ERRORS}" if R.LOAD_ERRORS else "")
          + f"; not ported: {', '.join(R.SKIPPED)} (python -m studio.talkfx info <name> says why)")


def cmd_info(a):
    try:
        name, look = R.resolve(a.fx)
    except KeyError as ex:
        sys.exit(str(ex).strip("'\""))
    s = R.EFFECTS[name]
    print(f"{name}{' (look ' + look + ')' if look else ''} - {s.desc}")
    print(f"  batch {s.batch} | kind {s.kind_of({}) if not callable(s.kind) else 'depends on params'} | density value {s.value} | captions "
          f"{s.caps if isinstance(s.caps, str) else 'depends on params'} | aspect {s.aspect} | {s.dur[0]:g}-{s.dur[1]:g} s"
          f"{' | HEAVY (max one per video)' if s.heavy else ''}{' | scene change (counts toward min_gap)' if s.gap_full else ''}")
    if s.needs:
        print(f"  REQUIRED: {', '.join(s.needs)}")
    for k, v in s.params.items():
        print(f"  {k:10s} {v}")
    if s.looks:
        print("  looks: " + ", ".join(f"{k} (= {v})" if v else k for k, v in s.looks.items()))
    al = [k for k, v in R.ALIASES.items() if v == name]
    if al:
        print("  aliases: " + ", ".join(al))
    print("  facecam.json: " + info_template(s, look))
    opt = [k for k in s.params if k not in s.needs and k != "look"]
    print("  (a TEMPLATE: replace every <...> with the member's own words / real numbers / files - a beat still holding a <...> is "
          "refused; add an optional key only with what the member gave" + (": " + ", ".join(opt) if opt else "")
          + "; clips.json: \"a\" / \"b\" source seconds instead of at / dur)")


def _placeholder(k, desc):
    if k == "images":
        return ("<the member's own images folder / files, or the project's broll/ files of what is said>" if "broll/" in str(desc)
                else "<the member's own reels / screenshots folder or files>")
    if k in ("to", "total", "count") or "REAL" in str(desc):
        return "<the member's REAL number>"
    return f"<the member's own {k}>"


def info_template(s, look=None):
    """the beat `info` prints: the effect's REQUIRED keys as <placeholders> - never its demo params (the NASA test clip's own words /
    numbers: a copied demo value would ship invented data on a member's video)"""
    d = {"type": "talkfx", "fx": s.name}
    if look:
        d["look"] = look
    d.update({"at": "<word>", "dur": round(min(max(2.0, s.dur[0]), s.dur[1]), 2)})
    for k in s.needs:
        d[k] = _placeholder(k, s.params.get(k))
    return json.dumps(d, ensure_ascii=False)


def _resolve_or_exit(fx):
    try:
        name, look = R.resolve(fx)
    except KeyError as ex:
        sys.exit(str(ex).strip("'\""))
    return R.EFFECTS[name], look


def cmd_demo(a):
    from studio.talkfx.render import render
    spec, look = _resolve_or_exit(a.fx)
    look = a.look or look
    clip = _clip(a)
    j, tag, aspect, at, dur, t0, t1 = _demo_job(a, spec, look, clip)
    os.makedirs(os.path.join(DEMO, "out"), exist_ok=True)
    try:
        path = render(j)
    except C.Refuse as ex:
        sys.exit(f"[talkfx] refused: {ex}")
    out = a.out or os.path.join(DEMO, "out", tag + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", clip, "-map", "0:v", "-map", "1:a:0?",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    sh = sheet(out, out[:-4] + "_sheet.jpg", at - t0, dur)
    print(f"[talkfx] demo -> {out}\n[talkfx] sheet -> {sh}  (8 frames over the effect: LOOK at it)")


def cmd_still(a):
    from studio.talkfx.render import render
    spec, look = _resolve_or_exit(a.fx)
    look = a.look or look
    clip = _clip(a)
    ts = [float(x) for x in str(a.times).split(",") if x.strip()]
    j, tag, aspect, at, dur, t0, t1 = _demo_job(a, spec, look, clip, stills=ts)
    os.makedirs(os.path.join(DEMO, "out"), exist_ok=True)
    j["out"] = os.path.join(DEMO, "out", f"still_{tag}.png")
    try:
        paths = render(j)
    except C.Refuse as ex:
        sys.exit(f"[talkfx] refused: {ex}")
    for p in paths:
        print("[talkfx] still ->", p)


def labelled_sheet(clips, names, out, per=2, cols=6, w=None):
    """a contact sheet: per frames of every clip (at 35 % / 80 % of it) side by side, the effect's name under them -> out (jpg)"""
    import cv2
    from PIL import Image, ImageDraw
    cells = []
    for path, name in zip(clips, names):
        cap = cv2.VideoCapture(path); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); ims = []
        for f in ([0.35, 0.8] if per == 2 else [(k + 0.5) / per for k in range(per)]):
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(n * f) - 1)); ok_, fr = cap.read()
            if ok_:
                ims.append(Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
        cap.release()
        if ims:
            cells.append((ims, name))
    if not cells:
        return None
    fw = w or (180 if cells[0][0][0].width < cells[0][0][0].height else 300)
    fh = int(round(fw * cells[0][0][0].height / cells[0][0][0].width))
    cw, ch, lab = per * fw + (per - 1) * 4 + 12, fh + 40, C.font("uib", 19)
    rows = (len(cells) + cols - 1) // cols
    sheet_ = Image.new("RGB", (cols * cw + 12, rows * ch + 12), (16, 16, 18)); d = ImageDraw.Draw(sheet_)
    for k, (ims, name) in enumerate(cells):
        x0, y0 = 12 + (k % cols) * cw, 12 + (k // cols) * ch
        for j, im in enumerate(ims):
            sheet_.paste(im.resize((fw, fh), Image.LANCZOS), (x0 + j * (fw + 4), y0))
        d.text((x0, y0 + fh + 6), name, font=lab, fill=(255, 255, 255))
    sheet_.save(out, quality=88)
    return out


def cmd_reel(a):
    from studio.talkfx.render import probe, render_many
    R.load()
    clip = _clip(a)
    info = probe(clip)
    aspect = "9:16" if info["w"] < info["h"] else "16:9"
    fixed = a.dur                                   # None = each effect 2-3 s, inside its own sensible length
    jobs, tags, names = [], [], []
    for s in R.EFFECTS.values():
        if a.batch not in (None, s.batch):
            continue
        for look in [None] + [k for k in s.looks]:
            prob = R.check(s, dict(s.demo, look=look), aspect=aspect, root=ROOT)
            if prob:
                print(f"[talkfx] reel: skip {s.name}{' ' + look if look else ''}: {prob}"); continue
            a.dur = fixed or min(max(2.5, s.dur[0]), s.dur[1], 3.0)
            j, tag, *_ = _demo_job(a, s, look, clip)
            jobs.append(j); tags.append(tag); names.append(s.name + (f" ({look})" if look else ""))
    if not jobs:
        sys.exit("no effect to show")
    t = time.time()
    res = render_many(jobs, a.workers)
    reel = os.path.abspath(a.out) if a.out else os.path.join(ROOT, "projects", "talkfx_reel", "out", "reel.mp4")
    outd = os.path.dirname(reel); os.makedirs(outd, exist_ok=True)
    lst = os.path.join(outd, "reel_concat.txt"); ok, okp = [], []
    with open(lst, "w", encoding="utf-8") as f:
        for tag, nm, r in zip(tags, names, res):
            if isinstance(r, Exception):
                print(f"[talkfx] reel: {tag} FAILED: {str(r).splitlines()[0][:300]}"); continue
            f.write(f"file '{r.replace(os.sep, '/')}'\n"); ok.append(nm); okp.append(r)
    if not ok:
        sys.exit("[talkfx] reel: every effect failed")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", reel],
                   check=True)
    os.remove(lst)
    sh = labelled_sheet(okp, ok, reel[:-4] + "_sheet.jpg")
    print(f"[talkfx] reel: {len(ok)} of {len(jobs)} effect(s) in {time.time() - t:.0f}s -> {reel} + {os.path.basename(sh)} "
          f"(2 frames per effect, its name under them: LOOK at every one)")


def cmd_lint(a):
    from studio.clipper import P, jl
    probs = 0; n = 0
    fc = jl(P(a.slug, "facecam.json"))
    if fc:
        aspect = "16:9" if str(fc.get("aspect", "9:16")) in ("16:9", "landscape", "wide") else "9:16"
        for k, b in enumerate(fc.get("beats", [])):
            if b.get("type") == "talkfx":
                n += 1; probs += _lint_one(f"beat {k}", b, aspect, P(a.slug), dur=b.get("dur"))
    cj = jl(P(a.slug, "clips.json"))
    if cj:
        for c in cj.get("shorts", []):
            for k, fx in enumerate(c.get("fx", [])):
                if fx.get("type") == "talkfx":
                    n += 1
                    d = (float(fx["b"]) - float(fx["a"])) if "a" in fx and "b" in fx else None
                    from studio.talkfx.engine import identity_card
                    idk = identity_card(fx)
                    if idk:                                # the clip's speaker is a guest / another show's host, not the member
                        print(f"  {c.get('id')} fx {k} ({fx.get('fx')}): {'/'.join(idk)} puts the speaker's face on a profile card - "
                              f"refused in clips (leave {'/'.join(idk)} out, or \"speaker_is_member\": true when the member is on screen)")
                        probs += 1; continue
                    probs += _lint_one(f"{c.get('id')} fx {k}", fx, "9:16", P(a.slug), dur=d)
    print(f"[talkfx] lint {a.slug}: {n} talkfx beat(s), {probs} problem(s)")


def _lint_one(tag, b, aspect, root, dur=None):
    try:
        name, look = R.resolve(b.get("fx"))
    except KeyError as ex:
        print(f"  {tag}: {str(ex).strip(chr(39) + chr(34))}"); return 1
    s = R.EFFECTS[name]; d = dict(b, look=b.get("look") or look)
    prob = R.check(s, d, aspect=aspect, root=root)
    if prob:
        print(f"  {tag} ({name}): {prob}"); return 1
    if dur is not None and not (s.dur[0] - 0.05 <= float(dur) <= s.dur[1] + 0.05):
        print(f"  {tag} ({name}): {float(dur):.1f} s - this effect reads best at {s.dur[0]:g}-{s.dur[1]:g} s")
        return 1
    return 0


def cmd_selftest(a):
    test = os.path.join(ROOT, "tools", "talkfx_selftest.py")
    if not os.path.isfile(test):                     # (a member's copy: the releases leave the studio's own checks out)
        print("[talkfx] selftest: the studio's own checks are not part of this copy - nothing to run")
        sys.exit(0)
    cmd = [sys.executable, test] + (["--batch", a.batch] if a.batch else [])
    sys.exit(subprocess.call(cmd, cwd=ROOT))


def cmd_job(a):
    from studio.talkfx.render import render
    j = json.load(open(a.file, encoding="utf-8"))
    res = {}
    try:
        res["path"] = render(j)
    except C.Refuse as ex:
        res["refuse"] = str(ex)
    except Exception as ex:                          # noqa: BLE001 - reported to the parent
        import traceback
        res["error"] = f"{type(ex).__name__}: {ex}\n" + traceback.format_exc()[-1200:]
    json.dump(res, open(a.file + ".out", "w", encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m studio.talkfx", description=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("list"); p.add_argument("--batch")
    p = sp.add_parser("info"); p.add_argument("fx")
    for name in ("demo", "still", "reel"):
        p = sp.add_parser(name)
        if name != "reel":
            p.add_argument("fx")
        if name == "still":
            p.add_argument("times", help="seconds into the effect, comma separated")
        p.add_argument("--clip"); p.add_argument("--slug", help="a facecam / Head Cast project: its face.mp4")
        p.add_argument("--aspect", default="9:16", choices=("9:16", "16:9"))
        p.add_argument("--res", type=int, default=720); p.add_argument("--at", type=float, default=1.0); p.add_argument("--dur", type=float)
        p.add_argument("--look"); p.add_argument("--images"); p.add_argument("--accent"); p.add_argument("--out")
        p.add_argument("--batch"); p.add_argument("--workers", type=int, default=2)
        p.add_argument("kv", nargs="*", help="effect params key=value")
    p = sp.add_parser("lint"); p.add_argument("slug")
    p = sp.add_parser("selftest"); p.add_argument("--batch")
    p = sp.add_parser("job"); p.add_argument("file")
    a = ap.parse_args(argv)

    {"list": cmd_list, "info": cmd_info, "demo": cmd_demo, "still": cmd_still, "reel": cmd_reel, "lint": cmd_lint, "selftest": cmd_selftest,
     "job": cmd_job}[a.cmd](a)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
