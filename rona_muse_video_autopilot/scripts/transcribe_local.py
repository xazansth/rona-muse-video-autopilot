"""The user's own voice-over -> its words with their times, on Muse's own CPU (no AI33, no credits).

  python3 transcribe_local.py --job <dir> [--keep-script] [--model base]
      -> <job>/transcript.json {"words": [{"word", "start", "end"}]} and, unless --keep-script, <job>/script.txt
  python3 transcribe_local.py --job <dir> --align
      -> <job>/align.json only: the times of the words heard in an AI33 voice-over (rona_engine.py job lays the script's own
         words on them - AI33's transcript cues drifted 4-9 s on a 21-minute voice-over)

faster-whisper (CTranslate2, int8 on CPU) with word timestamps; the model comes from Hugging Face once (huggingface.co / hf.co,
approved at Setup) into $WORK/tools/hf and is reused. About 1/8 of real time with "base" on Muse's CPU: a 10-minute voice-over
in ~1-2 minutes. The package goes into rona_pylib the first time a row brings its own audio (rona_engine.py transcribe).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import StepError, log, main_wrap  # noqa: E402


def quiet_onnxruntime():
    """faster-whisper's voice-activity filter runs on onnxruntime, and onnxruntime 1.32 on Linux sends usage events to
    mobile.events.data.microsoft.com (2026-12-20: those calls raised approval cards that timed out in the scheduled runs).
    Its events switched off before any session -> True (the filter stays on); onnxruntime without that switch -> False:
    the filter is left off, so onnxruntime is never started (the words are still heard, timed by Whisper alone)"""
    try:
        import onnxruntime
        onnxruntime.disable_telemetry_events()
        return True
    except Exception as e:                   # noqa: BLE001 - not installed / no such switch: no filter, no onnxruntime session
        log(f"[transcribe] onnxruntime's usage events could not be switched off ({type(e).__name__}) - no voice filter")
        return False


def main(a):
    job = Path(a.job).resolve()
    audio = job / "voice.mp3"
    if not audio.exists():
        raise StepError("transcribe", f"no voice.mp3 in {job}", retry=False)
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise StepError("transcribe", f"faster-whisper is not installed ({e}): run rona_engine.py transcribe", retry=False)
    import subprocess
    import numpy as np
    # the audio decoded by ffmpeg, not by faster-whisper's PyAV (the engine pins its own av: a version clash, found in testing)
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(audio), "-ac", "1", "-ar", "16000", "-f", "s16le",
                          "-"], capture_output=True, timeout=900).stdout
    if len(raw) < 16000 * 2 * 5:
        raise StepError("transcribe", "voice.mp3 could not be decoded (or is under 5 s)", retry=False)
    pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    vad = quiet_onnxruntime()
    m = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, info = m.transcribe(pcm, word_timestamps=True, vad_filter=vad, beam_size=1)
    words, text = [], []
    for s in segs:
        text.append(s.text.strip())
        for w in s.words or []:
            t = w.word.strip()
            if t:
                words.append({"word": t, "start": round(w.start, 3), "end": round(w.end, 3)})
    if len(words) < 20:
        raise StepError("transcribe", f"only {len(words)} words heard in voice.mp3", retry=False)
    if a.align:                              # (an AI33 voice-over: only the heard words' times, for rona_engine.words_json)
        (job / "align.json").write_text(json.dumps({"words": words, "language": info.language}, indent=1), encoding="utf-8")
        log(f"[transcribe] align: {len(words)} words heard, {info.duration:.1f} s of audio")
        return {"words": len(words), "duration": round(info.duration, 2), "timing": "align.json"}
    (job / "transcript.json").write_text(json.dumps({"words": words, "language": info.language}, indent=1), encoding="utf-8")
    keep = a.keep_script and (job / "script.txt").exists()
    if not keep:
        (job / "script.txt").write_text(" ".join(text).strip() + "\n", encoding="utf-8")
    log(f"[transcribe] {len(words)} words, language {info.language}, {info.duration:.1f} s of audio")
    return {"words": len(words), "language": info.language, "duration": round(info.duration, 2), "timing": "transcript.json",
            "kept_user_script": bool(keep), "script": str(job / "script.txt")}


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--keep-script", action="store_true", help="the row gave a script too: keep its words, take only the times")
    ap.add_argument("--model", default="base")
    ap.add_argument("--align", action="store_true", help="only align.json: the heard words' times (script.txt, transcript.json "
                                                        "untouched) - an AI33 voice-over's real timing")
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
