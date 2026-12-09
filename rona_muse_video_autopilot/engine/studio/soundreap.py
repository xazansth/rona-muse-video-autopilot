# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Sound Reaper: learn a competitor's SOUND DESIGN from one video (the pattern, never their audio in our videos).

  python -m studio.soundreap <video> [outdir]

1. Demucs (free AI, Meta) splits the soundtrack: voice | everything else.
2. The rest is split again (harmonic / percussive): music bed | sound effects.
3. Every sound effect is found and labelled - impact, whoosh, riser, pop / click, ding - with its time, length and
   loudness, and whether it lands on a picture cut or right on a spoken word.
4. Music: tempo, how loud it sits under the voice, where it drops out.
Writes <outdir>/sound_map.json (+ voice.wav / music.wav / sfx.wav for listening) and prints a short report.
sound_map.json is then rebuilt with OUR sound library (studio.soundreap.rebuild): same kinds of sounds at the same
moments relative to the cuts and words - their isolated audio stays a private reference, never in a posted video."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, subprocess, sys

import numpy as np

SR = 44100


def _sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _load(p):
    import librosa
    y, _ = librosa.load(p, sr=SR, mono=True)
    return y


def separate(video, out):
    os.makedirs(out, exist_ok=True)
    wav = os.path.join(out, "mix.wav")
    _sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "2", "-ar", str(SR), wav])
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    from studio.torchguard import before_torch; before_torch("the vocal separation")
    from demucs.separate import main as demucs
    demucs(["-n", "htdemucs", "--two-stems", "vocals", "-o", os.path.join(out, "stems"), wav])
    d = os.path.join(out, "stems", "htdemucs", "mix")
    return wav, os.path.join(d, "vocals.wav"), os.path.join(d, "no_vocals.wav")


def cuts(video, thr=0.15):
    """picture cuts (scene changes) in seconds"""
    r = _sh(["ffmpeg", "-hide_banner", "-i", video, "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"])
    import re
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def _db(x):
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))


def classify(seg, sr=SR):
    """boom / hit / whoosh / riser / ding / click from length, low-end share, noisiness, brightness and where it peaks"""
    import librosa
    dur = len(seg) / sr
    S = np.abs(librosa.stft(seg, n_fft=1024, hop_length=256)) ** 2
    f = librosa.fft_frequencies(sr=sr, n_fft=1024)
    tot = S.sum() + 1e-12
    low = S[f < 150].sum() / tot                         # sub / boom energy
    flat = float(np.mean(librosa.feature.spectral_flatness(S=np.sqrt(S))))
    cent = float(np.mean(librosa.feature.spectral_centroid(S=np.sqrt(S), sr=sr)))
    rms = np.sqrt(S.mean(axis=0)); peak_at = int(np.argmax(rms)) / max(1, len(rms))
    if dur > 1.0 and peak_at > 0.55:
        return "riser"                                   # builds up to the end
    if low > 0.45:
        return "boom"                                    # deep sub hit / drop
    if dur < 0.12:
        return "click" if cent > 3000 else "hit"
    if flat < 0.01 and cent > 1500:
        return "ding"                                    # tonal chime
    if peak_at < 0.25 and dur < 0.6:
        return "hit"                                     # sharp attack: gunshot, punch, metal strike
    return "whoosh"                                      # noisy, swells and fades


def events(sfx, full=None, sr=SR, min_gap=0.15):
    """onsets in the effects track, each with its own length (until it falls 18 dB under its peak)"""
    import librosa
    env = librosa.onset.onset_strength(y=sfx, sr=sr)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, units="samples", backtrack=True, delta=0.25)
    rms = librosa.feature.rms(y=sfx, frame_length=1024, hop_length=256)[0]
    floor = max(np.percentile(rms, 30) * 2.5, rms.max() * 0.14)     # only effects you clearly hear
    out, last = [], -9
    for k, s in enumerate(on):
        t = s / sr
        if t - last < min_gap:
            continue
        nxt = on[k + 1] if k + 1 < len(on) else len(sfx)
        f0, f1 = s // 256, min(len(rms), nxt // 256 + 1)
        if f1 <= f0:
            continue
        pk = f0 + int(np.argmax(rms[f0:f1]))
        if rms[pk] < floor:
            continue                                     # too quiet: part of the music bed, not an effect
        end = pk
        while end < f1 - 1 and rms[end] > rms[pk] * 0.125:
            end += 1
        seg = (full if full is not None else sfx)[s: max(s + 512, end * 256)]   # classify on the full effects+music mix: booms live in the low end
        out.append({"t": round(t, 2), "dur": round(len(seg) / sr, 2), "kind": classify(seg), "db": round(_db(seg), 1)})
        last = t
    return out


def analyse(video, out=None):
    out = out or os.path.join(os.path.dirname(os.path.abspath(video)), "soundreap")
    import librosa, soundfile as sf
    mix, vpath, rpath = separate(video, out)
    voice, rest = _load(vpath), _load(rpath)
    harm, perc = librosa.effects.hpss(rest, margin=(1.0, 3.0))     # music bed (tonal) | effects (transients, noise)
    sf.write(os.path.join(out, "voice.wav"), voice, SR); sf.write(os.path.join(out, "music.wav"), harm, SR)
    sf.write(os.path.join(out, "sfx.wav"), perc, SR)
    ev = match(events(perc, rest), rest)
    cs = cuts(video)
    for e in ev:
        e["on_cut"] = any(abs(e["t"] - c) < 0.12 for c in cs)
    tempo = float(np.atleast_1d(librosa.beat.beat_track(y=harm, sr=SR)[0])[0]) if len(harm) > SR * 4 else 0.0
    m = {"video": os.path.basename(video), "duration": round(len(rest) / SR, 2), "cuts": cs, "events": ev,
         "music": {"tempo": round(tempo), "db_under_voice": round(_db(harm) - _db(voice), 1)},
         "voice_db": round(_db(voice), 1)}
    json.dump(m, open(os.path.join(out, "sound_map.json"), "w"), indent=1)
    kinds = {}
    for e in ev:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print(f"[soundreap] {m['duration']} s, {len(cs)} cuts, {len(ev)} effects ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items(), key=lambda x: -x[1]))}), "
          f"{sum(e['on_cut'] for e in ev)} on cuts, one every {m['duration'] / max(1, len(ev)):.1f} s; music ~{m['music']['tempo']} bpm, "
          f"{m['music']['db_under_voice']} dB under the voice -> {out}")
    return m


# ------------------------------------------------------------------ match each effect to OUR library (label + replacement)
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "sfx")


def _fp(y, sr=SR):
    """sound fingerprint: mel-band shape over the first 0.6 s (start / middle / end) + length + attack"""
    import librosa
    y = y[: int(sr * 0.6)]
    if len(y) < 2048:
        y = np.pad(y, (0, 2048 - len(y)))
    M = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=sr, n_mels=24, n_fft=2048, hop_length=512) + 1e-10)
    thirds = np.array_split(M, 3, axis=1)
    v = np.concatenate([t.mean(axis=1) for t in thirds])
    v = v - v.mean()
    return v / (np.linalg.norm(v) + 1e-9)


_LIBFP = None


def _library():
    global _LIBFP
    if _LIBFP is None:
        idx = json.load(open(os.path.join(LIB, "INDEX.json"), encoding="utf-8"))
        cache = os.path.join(LIB, ".fingerprints.npz")
        names = [(cat, f) for cat, fs in idx.items() for f in fs]
        if os.path.exists(cache):
            try:                                         # (security report 1, H-01: never unpickled - the cache holds only string +
                with np.load(cache, allow_pickle=False) as z:   # float arrays; a pickled or unreadable one is rebuilt below)
                    if list(z["names"]) == [f for _, f in names]:
                        _LIBFP = (names, z["fp"]); return _LIBFP
            except Exception:                            # noqa: BLE001 - ValueError (pickled data), a damaged / foreign file
                pass
        fps = np.stack([_fp(_load(os.path.join(LIB, f))) for _, f in names])
        np.savez(cache, names=np.array([f for _, f in names]), fp=fps)
        _LIBFP = (names, fps)
    return _LIBFP


def match(events, full, sr=SR, top=3):
    """label = the library category of the closest sounds; also the best replacement file for the rebuild"""
    names, fps = _library()
    for e in events:
        a = int(e["t"] * sr)
        sims = fps @ _fp(full[a: a + int(sr * 0.8)])
        best = np.argsort(-sims)[:top]
        cats = [names[i][0] for i in best]
        e["match"] = names[best[0]][1]; e["kind"] = max(set(cats), key=cats.count); e["sim"] = round(float(sims[best[0]]), 2)
    return events


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    analyse(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
