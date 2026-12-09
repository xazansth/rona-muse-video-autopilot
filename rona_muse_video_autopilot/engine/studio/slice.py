# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Split a long project into N independently renderable parts (HyperFrames chokes when one
composition holds ~75 video clips). Each part is a mini project: projects/<slug>_pK with its own
plan/words/sources, a junction to the shared media folder and a cut of the voice-over.
Cuts are made at shot starts, so no sentence is split. Each part is as long as its frames on the whole video's clock (part_duration),
so the joined video stays on the voice-over's clock. A fresh split (no cuts given) first times the card shots again from the final
footage (studio/plan_agents.py card_times, 2026-11-15 review)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, subprocess, sys, threading
from studio import voicecheck as VC                    # (2026-11-16, bug mwj48xrg: a WAV is cut by decoding, every slice checked)

FPS = 30                                               # the render's frame rate (HyperFrames: ceil(a page's length x FPS) frames)


def part_duration(t0, t1):
    """a part's words.json "duration" (its page = it + 0.4 s): its frames from t0 to t1 on the WHOLE video's clock, written a hair
    under (3 decimals, rounded down) so the renderer's ceil() renders exactly those frames. 2026-11-15, bug mwdmfoyt: a part was its
    own length rounded up to a whole frame and the join pads its sound to its picture, so each part after a join came up to a frame
    late - +163 ms over a 9-part video; now every part starts within half a frame of its cut, never later after more joins"""
    nf = round(t1 * FPS) - round(t0 * FPS)
    return round(math.floor(nf / FPS * 1000 + 1e-6) / 1000 - 0.4, 3)


def _drains(shots, reg, plan, root, words):
    """(2026-12-07, the grey drain) the photos that lose their colour on their bad line (studio/drain.py), picked for the WHOLE video
    right AFTER the photo treatments (they win every shot) and kept in plan.json by the same write. Never half a pass: on an error
    every shot's key is put back as it was, with one line. -> how many shots drain (0 on an error)"""
    was = [s.get("drain") for s in shots]
    try:
        from studio import drain
        return drain.assign(shots, reg, plan, root, words=words, log=print)
    except Exception as e:                             # noqa: BLE001 - never stops a render, nor the write
        print(f"[slice] grey drains not picked ({e.__class__.__name__}: {e})")
        for s, d in zip(shots, was):                   # (never half a pass: the keys as they were)
            if d is not None:
                s["drain"] = d
            else:
                s.pop("drain", None)
        return 0


def slice_project(slug, parts, cuts=None):
    try:                                               # AI images in some B-roll (beta): the member's pictures into their shots first
        from studio import aibroll
        n = aibroll.apply(slug)
        if n:
            print(f"[slice] AI images (beta): {n} shots use the member's picture")
    except Exception as e:                             # noqa: BLE001 - never stops a render: those shots keep their real footage
        print(f"[slice] AI images skipped ({e}) - those shots keep their real footage")
    try:                                               # the member's OWN picture / clip on a shot (studio/ownshot.py): it wins over
        from studio import ownshot                     # whatever a footage search wrote on that shot since
        n = ownshot.apply(slug)
        if n:
            print(f"[slice] {n} shots use the member's own file")
    except Exception as e:                             # noqa: BLE001 - never stops a render
        print(f"[slice] the member's own files were not applied ({e})")
    try:                                               # (2026-12-01) a two-take's shot: its two plan shots before the parts are cut
        from studio import twotake                     # (studio/twotake.py - the fetch's end does it already; a fetch cut short
        twotake.apply(slug, say=lambda m: print(m.replace("[two-take]", "[slice]")))   # left it waiting)
    except Exception as e:                             # noqa: BLE001 - never stops a render: the shot plays its 1st take, slowed
        print(f"[slice] two-take shots not split ({e.__class__.__name__}: {e})")
    if cuts is None:                                   # a fresh split (render_parts, Fast export, the page's build): the card shots
        try:                                           # timed again from the FINAL footage - graphics-merge ran while it downloaded,
            from studio import plan_agents             # a shot that found nothing later kept its text seconds before its word
            plan_agents.card_times(slug)               # (2026-11-15 review). Explicit cuts: parts already made with these starts
        except Exception as e:                         # noqa: BLE001 - never stops a render: those cards keep their starts
            print(f"[slice] card shots not timed again ({e.__class__.__name__}: {e}) - they keep their starts")
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    wd = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    shots = plan["shots"]
    try:                                               # the still moves, picked for the WHOLE video (studio/stillmotion.py) and kept in
        from studio import stillmotion                 # plan.json, so every part plays them as picked (never twice the same move across
        was = json.dumps(shots, sort_keys=True)        # a part join) and the exports read the same moves. The picker's own picks ("by")
        stillmotion.assign(shots, reg, plan, root, log=lambda m: print(m.replace("[stills]", "[slice]")))   # are picked again each time:
        fx_was = [s.get("photofx") for s in shots]     # (2026-12-03) the photo treatments (studio/photofx.py), picked for the WHOLE
        try:                                           # video beside the still moves and kept in plan.json by the same write
            from studio import photofx
            photofx.assign(shots, reg, plan, root, words=wd["words"], log=print)
        except Exception as e:                         # noqa: BLE001 - never stops a render, nor the still moves' write
            print(f"[slice] photo treatments not picked ({e.__class__.__name__}: {e})")
            for s, p in zip(shots, fx_was):            # (never half a pass: the picks as they were)
                if p is not None:
                    s["photofx"] = p
                else:
                    s.pop("photofx", None)
        n_dr = _drains(shots, reg, plan, root, wd["words"])   # (2026-12-07, the grey drain) right after the photo treatments, the same write
        try:                                           # (image engine release 2) the camera's calm push on the stills a drain asks it
            if n_dr:                                   # for, the same write (0: no drain, or a failed pass - nothing changes then)
                stillmotion.calm(shots, reg, plan, root, log=lambda m: print(m.replace("[camera]", "[slice]")))
        except Exception as e:                         # noqa: BLE001 - never stops a render: those stills keep the camera's move
            print(f"[slice] the grey drains' calm push not set ({e.__class__.__name__}: {e})")
        fd_new = False                                 # (image engine 2a) design on the footage (studio/footdesign.py): picked for the
        try:                                           # WHOLE video beside the photo treatments, kept in plan.json "footdesign" (never
            from studio import flags as _FL            # on the shots) by the same write
            if _FL.footdesign() and isinstance(plan.get("footdesign"), dict):
                from studio import footdesign
                fd_new = footdesign.assign(shots, reg, plan, root, words=wd["words"], log=print)
        except Exception as e:                         # noqa: BLE001 - never stops a render, nor the still moves' write
            print(f"[slice] design on the footage not picked ({e.__class__.__name__}: {e}) - the overlays as planned")
            fd_new = False
        if json.dumps(shots, sort_keys=True) != was or fd_new:   # an edit since the last render gets a fresh pick, an unchanged plan the same one
            tmp = os.path.join(root, f"plan.json.{os.getpid()}.{threading.get_ident()}.tmp")   # (never another writer's)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=1, ensure_ascii=False)
            os.replace(tmp, os.path.join(root, "plan.json"))
    except Exception as e:                             # noqa: BLE001 - never stops a render: each part picks its own (hf_build)
        print(f"[slice] still moves not kept in plan.json ({e.__class__.__name__}: {e}) - each part picks them itself")
    total = wd["duration"] + 0.4
    per = len(shots) / parts
    if cuts is None:                                   # explicit cuts: re-render only the parts that changed
        cuts = [shots[int(round(i * per))]["start"] for i in range(parts)] + [total]
        cuts[0] = 0.0
    names, made = [], []
    # 2026-11-16 (bug mwj48xrg): a WAV voice-over is cut by DECODING up to the part's start (-ss after -i), never by a seek its header
    # steers - a member's header said 96000 bytes a second for a 48000 sound, so ffmpeg's input seek landed at twice the time: the
    # later parts got an empty voice (HyperFrames failed on them) and the middle ones the wrong words. Measured on a synthetic 30-min
    # voice-over cut into 30 one-minute parts (this PC, busy, medians of 3): +0 to 4 s in all at 24 kHz mono (86 MB: 10.5 s against
    # 11.6 s with the MP3s; 8.3 against 4.0 s seek + decode alone), +14 s at 48 kHz stereo (346 MB: 37.0 against 22.6 s) - the
    # slices of a clean WAV byte for byte the same both ways. (It grows with the square of the length: a 60-min one about 4x.)
    # Any other file (MP3, M4A ...) is cut as before; every slice is then checked (_check_voice: 3.4 s for these 30 parts)
    wav = VC.is_wav(wd["audio"])
    HB = None
    if plan.get("caption_words") is not None:          # (2026-12-01) a style's own subtitle lines are cut once, over the WHOLE voice-
        from studio import hf_build as HB              # over, and each part gets its lines whole (hf_build.part_caption_lines) - cut
    for k in range(parts):                             # per part, every join started its sentence again (a 1-word "THEN" line)
        t0, t1 = cuts[k], cuts[k + 1]
        name = f"{slug}_p{k+1}"; names.append(name)
        pr = os.path.join("projects", name)
        os.makedirs(pr, exist_ok=True)
        sub = []
        for s in shots:
            if t0 - 1e-6 <= s["start"] < t1 - 1e-6:
                c = json.loads(json.dumps(s)); c["start"] = round(s["start"] - t0, 3); sub.append(c)
        ids = {str(s["id"]) for s in sub}
        json.dump({**plan, "shots": sub}, open(os.path.join(pr, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        json.dump({k2: v for k2, v in reg.items() if k2 in ids}, open(os.path.join(pr, "sources.json"), "w", encoding="utf-8"))
        words = [{"w": w["w"], "s": round(w["s"] - t0, 2), "e": round(w["e"] - t0, 2)}
                 for w in wd["words"] if t0 - 1e-6 <= w["s"] < t1 - 1e-6]
        audio = os.path.abspath(os.path.join(pr, "voice_part.mp3"))
        win = ["-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}"]
        subprocess.run(["ffmpeg", "-y", "-v", "error", *(["-i", wd["audio"], *win] if wav else [*win, "-i", wd["audio"]]),
                        "-c:a", "libmp3lame", "-b:a", "160k", audio], check=True)
        made.append((k + 1, t0, t1, audio))
        pw = {"audio": audio, "duration": part_duration(t0, t1), "words": words, "voice_cut": [round(t0, 3), round(t1, 3)]}
        try:
            cl = HB.part_caption_lines(wd["words"], plan, t0, t1) if HB else None
        except Exception as e:                         # noqa: BLE001 - never stops a render: the part cuts its own words
            cl = None
            print(f"[slice] {name}: subtitle lines not cut over the whole voice-over ({e.__class__.__name__}: {e}) - it cuts its own")
        if cl:                                         # (no key: the part's words.json as it always was)
            pw["caption_lines"] = cl
        json.dump(pw, open(os.path.join(pr, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)   # (voice_cut: the final QC's piece)
        media_link = os.path.join(pr, "media")
        if not os.path.exists(media_link):  # Windows: directory junction (no admin needed); Mac / Linux: symlink
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "mklink", "/J", media_link, os.path.abspath(os.path.join(root, "media"))],
                               check=True, capture_output=True)
            else:
                os.symlink(os.path.abspath(os.path.join(root, "media")), media_link)
        print(f"[slice] {name}: {t0:.1f}s - {t1:.1f}s, {len(sub)} shots, {sum(1 for s in sub if s['kind']=='video')} clips")
    k = parts + 1                                      # parts left over from an earlier, bigger split were joined at the end
    while os.path.isdir(os.path.join("projects", f"{slug}_p{k}")):
        _remove_part(os.path.join("projects", f"{slug}_p{k}")); print(f"[slice] removed old part {slug}_p{k}"); k += 1
    json.dump({"parts": parts}, open(os.path.join(root, "parts.json"), "w", encoding="utf-8"))
    _check_voice(wd, made)
    return names


def caption_lines_again(pr, words, plan, t0, t1):
    """(2026-12-01) a part built again without a new cut (render_parts --only): its words.json "caption_lines" from the plan it is
    built with now (a "caption_words" changed since the cut gets its lines; a key taken out takes them out) - its words, voice and
    times stay as they are. Never stops a build: on any problem the part cuts its own words (hf_build)"""
    try:
        p = os.path.join(pr, "words.json")
        pw = json.load(open(p, encoding="utf-8"))
        cl = None
        if isinstance(plan, dict) and plan.get("caption_words") is not None:
            from studio import hf_build as HB
            cl = HB.part_caption_lines(words, plan, t0, t1)
        if pw.get("caption_lines") == cl or (cl is None and "caption_lines" not in pw):
            return
        if cl:
            pw["caption_lines"] = cl
        else:
            pw.pop("caption_lines", None)
        tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(pw, f, ensure_ascii=False)
        os.replace(tmp, p)
    except Exception as e:                             # noqa: BLE001
        print(f"[slice] {os.path.basename(pr)}: subtitle lines not cut again ({e.__class__.__name__}: {e}) - it cuts its own words")


def _check_voice(wd, made):
    """2026-11-16 (bug mwj48xrg): every part's voice slice must be its own piece of the voice-over - an empty one, one far shorter than
    its part or one from another moment (studio/voicecheck.py part_problems) stops here, BEFORE HyperFrames, in plain words
    (VoiceSliceError: render_parts, Fast export, Cloud render, the assembly line and the page's build say it) - never a silent
    wrong-voice part. The check failing by itself never stops a render (the final QC checks the slices again)"""
    try:
        bad = VC.part_problems(wd["audio"], made)
    except Exception as e:                             # noqa: BLE001
        print(f"[slice] the voice slices were not checked ({e.__class__.__name__}: {e}) - the final QC checks them")
        return
    for b in bad:
        print(f"[slice] VOICE: {b}")
    if bad:
        raise VC.VoiceSliceError(VC.refusal(bad, wd["audio"], float(wd["duration"]), "nothing was rendered",
                                            "Report it with the bug button: this voice-over file is cut wrong on this PC."))


def _remove_part(pr):
    """Delete a part folder; its media/ is a junction / symlink to the SHARED media: unlink it first, never delete through it."""
    import shutil
    media = os.path.join(pr, "media")
    if os.path.islink(media) or getattr(os.path, "isjunction", lambda p: False)(media):
        os.unlink(media) if os.path.islink(media) else os.rmdir(media)   # rmdir on a junction removes only the link
    elif os.path.exists(media):
        print(f"[slice] {pr}/media is a real folder - left in place"); return
    shutil.rmtree(pr)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    try:
        slice_project(sys.argv[1], int(sys.argv[2]))
    except VC.VoiceSliceError as e:                    # 2026-11-16 (bug mwj48xrg): the page's build puts this line on its card
        print(f"[slice] STOPPED: {e}", flush=True)
        sys.exit(1)
