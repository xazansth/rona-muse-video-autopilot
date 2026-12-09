# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Repair WhisperX holes. The base model sometimes drops a clause or squashes a number-dense sentence into its first
second, leaving a 'gap' of seconds where the narrator is still talking. For every word gap > min_gap that contains
speech, the window from the start of that sentence to the end of the gap is transcribed again with a bigger model,
aligned, and its words replace the old ones.
python -m studio.fix_align <slug> [--apply]"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rms_track(audio, hop=0.05):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", audio, "-af", f"asetnsamples=n={int(16000 * hop)},astats=metadata=1:reset=1,"
                        "ametadata=print:key=lavfi.astats.Overall.RMS_level", "-ar", "16000", "-ac", "1", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    v = [float(x) if x not in ("-inf", "inf") else -120.0 for x in re.findall(r"RMS_level=(\S+)", p.stderr)]
    return v, hop


def spread(w, v, hop, min_gap=1.2):
    """second pass: digits have no characters in the wav2vec dictionary, so number-dense sentences stay squashed.
    Re-spread such a sentence over its speech frames (words weighted by length)."""
    n = 0
    for i in range(len(w) - 1):
        a, b = w[i]["e"], w[i + 1]["s"]
        act = sum(1 for x in v[int(a / hop):int(b / hop)] if x > -38) * hop
        if b - a < min_gap or act < 0.5 * (b - a):
            continue
        j = i
        while j > 0 and not re.search(r"[.!?]$", w[j - 1]["w"]):
            j -= 1
        t0 = w[j]["s"]; t1 = b - 0.2
        frames = [k for k in range(int(t0 / hop), int(t1 / hop)) if k < len(v) and v[k] > -38]
        if not frames:
            continue
        wt = [max(len(re.sub(r"[^\w]", "", x["w"])), 1) + 1 for x in w[j:i + 1]]
        tot = sum(wt); acc = 0
        for k, x in enumerate(w[j:i + 1]):
            s_ = frames[min(int(acc / tot * len(frames)), len(frames) - 1)] * hop
            acc += wt[k]
            e_ = frames[min(max(int(acc / tot * len(frames)) - 1, 0), len(frames) - 1)] * hop + hop
            x["s"], x["e"] = round(max(s_, t0), 3), round(max(e_, s_ + 0.05), 3)
        print(f"  spread {i + 1 - j} words {t0:.1f}-{t1:.1f}: {' '.join(x['w'] for x in w[j:i + 1])[:90]}")
        n += 1
    return n


def main(slug, apply=False, min_gap=1.2, model_name="small"):
    R = os.path.join(ROOT, "projects", slug)
    wp = os.path.join(R, "words.json"); W = json.load(open(wp, encoding="utf-8")); w = W["words"]
    audio = os.path.join(R, "voice.mp3")
    v, hop = rms_track(audio)
    speech = lambda a, b: sum(1 for x in v[int(a / hop):int(b / hop)] if x > -38) * hop
    wins = []
    for i in range(len(w) - 1):
        a, b = w[i]["e"], w[i + 1]["s"]
        if b - a < min_gap or speech(a, b) < 0.5:
            continue
        j = i
        while j > 0 and not re.search(r"[.!?]$", w[j - 1]["w"]):
            j -= 1
        wins.append((w[j]["s"] - 0.15, b - 0.05))
    print(len(wins), "windows")
    if "--spread" in sys.argv:
        print(spread(w, v, hop, min_gap), "sentences re-spread")
        if apply:
            json.dump(W, open(wp, "w", encoding="utf-8"), ensure_ascii=False); print("words.json updated")
        return
    if not wins:
        return
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    from studio.torchguard import before_torch; before_torch("the alignment")
    import torch, whisperx
    model = whisperx.load_model(model_name, device="cpu", compute_type="int8", language="en")
    am, meta = whisperx.load_align_model(language_code="en", device="cpu")
    full = whisperx.load_audio(audio); sr = 16000
    for a, b in wins:
        seg = full[int(a * sr):int(b * sr)]
        res = model.transcribe(seg, batch_size=8, language="en")
        res = whisperx.align(res["segments"], am, meta, seg, "cpu", return_char_alignments=False)
        new = [{"w": x["word"].strip(), "s": float(round(x["start"] + a, 2)), "e": float(round(x["end"] + a, 2))}
               for sg in res["segments"] for x in sg.get("words", []) if "start" in x]
        old = [x for x in w if a <= x["s"] < b]
        nrm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
        if old:                                  # the slice may start with the tail of the previous sentence: drop it
            k = next((k for k, x in enumerate(new) if nrm(x["w"]) == nrm(old[0]["w"])), 0)
            new = new[k:]
        print(f"\n{a:.1f}-{b:.1f}\n  OLD: {' '.join(x['w'] for x in old)}\n  NEW: {' '.join(x['w'] for x in new)}")
        if new and len(new) >= len(old) * 0.8:
            w[:] = [x for x in w if not (a <= x["s"] < b)] + new
            w.sort(key=lambda x: x["s"])
    if apply:
        if not os.path.exists(wp + ".orig"):
            shutil.copy(wp, wp + ".orig")
        json.dump(W, open(wp, "w", encoding="utf-8"), ensure_ascii=False)
        print("words.json updated (original kept as words.json.orig)")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1], "--apply" in sys.argv)
