# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Re-time a finished edit to a NEW take of the same voice-over (the wrong audio was used, or the member re-recorded it).

  python -m studio.retime <slug> <new_audio>

Works IN PLACE (a long video's footage pool is many GB - never copy it): the old take is kept in projects/<slug>/_old_take/
(plan.json, words.json, voice.*, out/ video renamed *_old_take.mp4), then the new audio is transcribed
(WhisperX), aligns the old and new transcripts word by word and moves every shot start through the matched words (piecewise
linear between anchors). Overlays are tied to spoken words (at_word) and follow by themselves. Lines missing from the new take:
their shots collapse below 0.6 s and are dropped (printed); new lines that the old take did not have stretch the shot before them
(printed as gaps to look at). Then render with `python -m studio.render_parts <new_slug>` and run the usual QC / frozen-footage check.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import bisect, difflib, glob, json, os, re, shutil, sys


def _words(path):
    W = json.load(open(path, encoding="utf-8"))
    W = W["words"] if isinstance(W, dict) else W
    return [(re.sub(r"[^a-z0-9]", "", (w.get("w") or w.get("word") or "").lower()), w.get("s", w.get("start")), w.get("e", w.get("end"))) for w in W
            if w.get("s", w.get("start")) is not None]


def time_map(old, new, min_run=3):
    """anchor pairs (old_t, new_t) from runs of >= min_run identical words -> f(t_old) -> t_new"""
    sm = difflib.SequenceMatcher(None, [w[0] for w in old], [w[0] for w in new], autojunk=False)
    A = [(0.0, 0.0)]
    for b in sm.get_matching_blocks():
        if b.size >= min_run:
            for k in range(b.size):
                A.append((old[b.a + k][1], new[b.b + k][1]))
    A.sort(); xs = [a for a, _ in A]; ys = [b for _, b in A]
    cover = sum(b.size for b in sm.get_matching_blocks() if b.size >= min_run) / max(1, len(old))

    def f(t):
        i = bisect.bisect_right(xs, t) - 1
        if i >= len(xs) - 1:
            return ys[-1] + (t - xs[-1])
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
        return y0 + (t - x0) * (y1 - y0) / max(1e-6, x1 - x0)
    return f, cover, sm


def retime(slug, audio, new_slug=None):
    from studio import joblock                           # a plan writer like the others (before any file is touched): never while
    joblock.guard_plan(slug, "re-time it to a new voice take")   # another process downloads its footage; Team mode: never a video
    new_slug = slug                                      # sent to the other PC, or one from it that is not started here
    from studio import voicecheck                        # (2026-11-16, bug mwj48xrg - see below)
    dst = os.path.join("projects", slug); bk = os.path.join(dst, "_old_take"); os.makedirs(bk, exist_ok=True)
    # (a kept original - voice.orig.wav - holds the same samples as its clean voice.wav: never a 2nd copy of it, 2026-11-17 review)
    for f in ("plan.json", "words.json") + tuple(x for x in os.listdir(dst) if x.startswith("voice.") and not voicecheck.kept_original(x)):
        if os.path.exists(os.path.join(dst, f)) and not os.path.exists(os.path.join(bk, f)):
            shutil.copy2(os.path.join(dst, f), os.path.join(bk, f))         # first run only: the old take stays safe
    for f in glob.glob(os.path.join(dst, "voice.*")):
        os.remove(f)
    ext = os.path.splitext(audio)[1].lower() or ".mp3"
    shutil.copy(audio, os.path.join(dst, "voice" + ext))
    # 2026-11-16 (bug mwj48xrg): a new take whose WAV header is not its sound is made clean before it is transcribed (its original:
    voicecheck.make_clean(os.path.join(dst, "voice" + ext))   # voice.orig.wav)
    old_words = os.path.join(bk, "words.json"); nw = os.path.join(dst, "words.json")
    if os.path.exists(nw) and open(nw, "rb").read() == open(old_words, "rb").read():
        os.remove(nw)                                                   # still the OLD transcript: transcribe the new take
    plan_src = os.path.join(bk, "plan.json")
    from studio.transcribe import transcribe
    transcribe(os.path.join(dst, "voice" + ext), new_slug)
    old, new = _words(old_words), _words(nw)
    f, cover, sm = time_map(old, new)
    print(f"[retime] {len(old)} old words, {len(new)} new words, {cover * 100:.0f} % of the old words matched in order")
    plan = json.load(open(plan_src, encoding="utf-8"))               # always from the old take: re-runs give the same result
    shots = plan["shots"]; end_new = new[-1][2] or new[-1][1]
    starts = [round(max(0.0, f(s["start"])), 2) for s in shots]
    keep, dropped = [], []
    for k, s in enumerate(shots):
        nxt = starts[k + 1] if k + 1 < len(shots) else end_new
        if nxt - starts[k] < 0.6 and k + 1 < len(shots):
            dropped.append(s["id"]); continue
        s["start"] = starts[k]; keep.append(s)
        if isinstance(s.get("start_was"), (int, float)):                # a card started on its word keeps its own cut on the new
            s["start_was"] = round(max(0.0, f(s["start_was"])), 2)       # take too (2026-11-15 review: plan_agents.card_times)
    plan["shots"] = keep
    json.dump(plan, open(os.path.join(dst, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for op in sm.get_opcodes():                                         # new lines the old take did not have
        if op[0] in ("insert", "replace") and op[4] - op[3] >= 6:
            print(f"  new words at {new[op[3]][1]:.1f}-{new[op[4] - 1][1]:.1f} s (not in the old take): "
                  + " ".join(w[0] for w in new[op[3]:op[3] + 12]) + " ... -> check that shot")
    print(f"[retime] {len(keep)} shots kept, {len(dropped)} dropped (their line is not in the new take): {dropped[:30]}")
    print(f"  next: python -m studio.render_parts {new_slug}")
    return new_slug


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    retime(sys.argv[1], sys.argv[2])
