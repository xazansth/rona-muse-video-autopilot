# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The member's OWN picture or clip on a shot (2026-11-30, the owner: "is the editor allowing to import images ... or fill shot
where the AI didn't found footage - like flexibility"): a file the member made, or may use, goes on ONE shot of their video - a
shot whose search found nothing, or one they want to show something else on. The Editor window's shot panel has the drop zone;
in the chat it is "use my own clip on shot 7: <file>".

  python -m studio.ownshot add <slug> <shot id> <file> [--start <seconds>]   a JPG / PNG / WEBP picture, or a video clip (--start:
                                                                           where in the clip the shot begins)
  python -m studio.ownshot clear <slug> <shot id>                            take it out: the shot's found footage is back
  python -m studio.ownshot status <slug>                                     which shots hold one

What it does:
- A picture is fitted to 16:9 and saved as media/own_shot_<id>_<n>.jpg (the renderer moves it slowly, like every still).
- A clip is cut from --start to the shot's own length (+ a short handle), made 1080p / 30 fps without its sound, and saved as
  media/own_shot_<id>_<n>.mp4. A clip much shorter than its shot is refused with the length it needs (a clip is slowed at most
  2.5x - never a frozen last frame). The member's file itself is never moved, changed or kept: only this copy is.
- It is THEIR choice: the shot's row in sources.json says "platform": "own" - the footage search never searches that shot again,
  the review never judges or replaces it, the footage report counts it as their own (never as "no free licence"), and no source
  tag is drawn on it. What the search had found for that shot is remembered and comes back with `clear`.
- own_shots.json in the project is the record ({"files", "real", "kind_was"}); apply() writes it into sources.json / plan.json
  and is idempotent. While a footage search holds the project (studio.joblock) nothing of its files is written - the record
  waits, the window already shows the file, and studio.slice applies it before every render (studio.review before every look).
Never a link, a page or a download: a file on this PC. Only its bytes are read (Pillow's JPG / PNG / WEBP parsers, ffprobe /
ffmpeg) - never run, never taken at its name.
Check: python tools/editor_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
STATE = "own_shots.json"
PIC_MAX = 25 * 1024 * 1024                              # a picture
CLIP_MAX = 600 * 1024 * 1024                            # a clip (only the seconds its shot needs are kept)
HANDLE = 1.2                                            # seconds kept past the shot's own length (the renderer starts 0.72 s in)
SLOW_MAX = 2.5                                          # = studio.hf_build SLOW_MAX: a short clip is slowed this much at most
_LOCK = threading.Lock()
_PIC_HEADS = ((b"\xff\xd8\xff", "image"), (b"\x89PNG\r\n\x1a\n", "image"))


class OwnError(Exception):
    """a refusal with its code (the page says it in the member's language) and its plain English words (the console)"""

    def __init__(self, code, msg, **kw):
        super().__init__(msg)
        self.code, self.kw = code, kw


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _write_json(p, data, indent=1):
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    for i in range(10):                                 # Windows: a reader holding the file open blocks the rename briefly
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 9:
                raise
            time.sleep(0.05 * (i + 1))


def pdir(slug):
    """the project's folder (a slug is ONE folder name of projects/ that holds a plan)"""
    if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,120}", slug) or ".." in slug:
        raise OwnError("slug", f"no such video: {slug!r}")
    d = os.path.join(PROJ, slug)
    if not os.path.isfile(os.path.join(d, "plan.json")):
        raise OwnError("slug", f"{slug} has no plan yet - a shot gets its own file once the shots are planned")
    return d


def load_state(d):
    st = _j(os.path.join(d, STATE), {})
    st = st if isinstance(st, dict) else {}
    for k in ("files", "real", "kind_was"):
        if not isinstance(st.get(k), dict):
            st[k] = {}
    return st


def _shots(plan):
    return [s for s in (plan.get("shots") or []) if isinstance(s, dict) and isinstance(s.get("start"), (int, float))
            and not isinstance(s.get("start"), bool) and s.get("id") is not None] if isinstance(plan, dict) else []


def need(d, sid, plan=None):
    """the seconds shot sid plays: to the next shot's start (the last shot: to the end of the voice-over)"""
    plan = plan if plan is not None else _j(os.path.join(d, "plan.json"), {})
    S = sorted(_shots(plan), key=lambda s: float(s["start"]))
    k = next((i for i, s in enumerate(S) if str(s["id"]) == str(sid)), None)
    if k is None:
        raise OwnError("shot", f"shot {sid} is not in this video's plan")
    a = float(S[k]["start"])
    if k + 1 < len(S):
        return max(0.3, float(S[k + 1]["start"]) - a)
    wd, job = _j(os.path.join(d, "words.json"), {}), _j(os.path.join(d, "job.json"), {})
    end = None
    for v in ((wd or {}).get("duration") if isinstance(wd, dict) else None, (job or {}).get("audio_seconds") if isinstance(job, dict) else None):
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > a:
            end = float(v)
            break
    return max(0.3, (end - a) if end else 5.0)


def _kind(path):
    """what the file IS, by its own bytes: "image" (JPG / PNG / WEBP) | "video" (ffprobe finds a video stream) -> (kind, probe)"""
    try:
        with open(path, "rb") as f:
            head = f.read(16)
    except OSError:
        raise OwnError("read", "that file cannot be read") from None
    if any(head.startswith(h) for h, _k in _PIC_HEADS) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"):
        return "image", None
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=codec_type,codec_name,width,height,color_transfer:format=duration,format_name", "-of", "json", path],
                           capture_output=True, text=True, errors="replace", timeout=60)
        pr = json.loads(r.stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pr = {}
    st = [s for s in (pr.get("streams") or []) if isinstance(s, dict) and s.get("codec_type") == "video"]
    try:
        dur = float((pr.get("format") or {}).get("duration") or 0)
    except (TypeError, ValueError):
        dur = 0.0
    fmt = str((pr.get("format") or {}).get("format_name") or "")
    if not st or dur <= 0.2 or any(x in fmt for x in ("image2", "_pipe", "gif", "tty")):     # (a GIF, a BMP, a text file: no clip)
        raise OwnError("type", "that file is not a JPG / PNG / WEBP picture or a video clip")
    return "video", {"dur": dur, "hdr": str(st[0].get("color_transfer") or "") in ("arib-std-b67", "smpte2084")}


def _free_name(d, sid, ext, old=None):
    k = 1
    while os.path.exists(os.path.join(d, "media", f"own_shot_{sid}_{k}{ext}")) or old == f"media/own_shot_{sid}_{k}{ext}":
        k += 1
    return f"media/own_shot_{sid}_{k}{ext}"


def _clip(src, dst, start, cut, hdr):
    """the seconds the shot needs, made the renderer's way (studio.hf_build norm_video: 1080p, 30 fps, closed GOP, SDR, no sound)"""
    from studio.hf_build import _fit
    tm = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
          "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,") if hdr else ""
    tmp = dst + ".tmp"
    try:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", src, "-t", f"{cut:.3f}", "-an", "-sn", "-dn",
                            "-map", "0:v:0", "-vf", tm + _fit(src), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-g", "30", "-keyint_min", "30", "-sc_threshold", "0", "-map_metadata", "-1", "-movflags", "+faststart",
                            "-f", "mp4", tmp], capture_output=True, text=True, errors="replace", timeout=900)
        ok = r.returncode == 0 and os.path.getsize(tmp) > 1000
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    if not ok:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise OwnError("read", "that clip could not be read (ffmpeg refused it) - try an MP4 or MOV file")
    os.replace(tmp, dst)


def add(slug, shot_id, src, filename="", start=0.0):
    """the member's file `src` (a path on this PC) on shot shot_id -> {"id", "kind", "file", "dur", "applied"}.
    start: where in a clip the shot begins (seconds; a picture ignores it)."""
    d = pdir(slug)
    sid = str(shot_id).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", sid):     # (it becomes part of a file name: never a path)
        raise OwnError("shot", f"shot {sid!r} is not in this video's plan")
    from studio import teamflag as _tf                   # Team mode: never on a video sent to the other PC
    _tf.guard(slug, "put your own footage on a shot", d)
    plan = _j(os.path.join(d, "plan.json"), {})
    shot = next((s for s in _shots(plan) if str(s["id"]) == sid), None)
    if shot is None:
        raise OwnError("shot", f"shot {sid} is not in this video's plan")
    if shot.get("kind") == "card":
        raise OwnError("graphic", f"shot {sid} is a full-screen graphic of the style - it takes no footage")
    if not isinstance(src, str) or not os.path.isfile(src):
        raise OwnError("read", "that file is not there")
    size = os.path.getsize(src)
    kind, pr = _kind(src)
    if size > (PIC_MAX if kind == "image" else CLIP_MAX):
        raise OwnError("big", f"that file is too big ({size // (1024 * 1024)} MB) - a picture up to {PIC_MAX // (1024 * 1024)} MB, "
                              f"a clip up to {CLIP_MAX // (1024 * 1024)} MB", mb=(PIC_MAX if kind == "image" else CLIP_MAX) // (1024 * 1024))
    with _LOCK:
        st = load_state(d)
        old = (st["files"].get(sid) or {}).get("file")
        os.makedirs(os.path.join(d, "media"), exist_ok=True)
        info = {"kind": kind, "orig": os.path.basename(filename or src)[:120], "added": round(time.time(), 1)}
        if kind == "image":
            from studio import thumbnail as TH
            rel = _free_name(d, sid, ".jpg", old)
            try:
                im = TH.fit_16x9(TH.open_image(src), {})
                TH.save_jpg(im, os.path.join(d, *rel.split("/")), limit=4_000_000)
            except TH.ThumbError as e:
                raise OwnError("read", str(e).replace("for a thumbnail", "for a video picture").replace(" you downloaded", "")) from None
            info.update(file=rel, start=0.0, dur=0.0)
        else:
            want = need(d, sid, plan)
            try:
                start = max(0.0, float(start or 0))
            except (TypeError, ValueError):
                start = 0.0
            start = min(start, max(0.0, pr["dur"] - 0.5))
            have = pr["dur"] - start
            if have * SLOW_MAX < want - 0.05:
                raise OwnError("short", f"that clip has {have:.1f} s from there and shot {sid} lasts {want:.1f} s - it needs at least "
                                        f"{want / SLOW_MAX:.1f} s (a clip is slowed at most {SLOW_MAX}x, never frozen)",
                               have=round(have, 1), need=round(want / SLOW_MAX + 0.05, 1))
            cut = min(have, want + HANDLE)
            rel = _free_name(d, sid, ".mp4", old)
            _clip(src, os.path.join(d, *rel.split("/")), start, cut, pr["hdr"])
            info.update(file=rel, start=round(start, 2), dur=round(cut, 2))
        if old and old != rel:
            try:
                os.remove(os.path.join(d, *old.split("/")))
            except OSError:
                pass
        st["files"][sid] = info
        _write_json(os.path.join(d, STATE), st)
        done = _apply(slug, d, st)
    return {"id": sid, "kind": kind, "file": rel, "dur": info["dur"], "applied": done is not None}


def clear(slug, shot_id):
    """the member's file off that shot: what the search had found for it is back (or nothing) -> was there one?"""
    d = pdir(slug)
    sid = str(shot_id).strip()
    with _LOCK:
        st = load_state(d)
        info = st["files"].pop(sid, None)
        if info:
            try:
                os.remove(os.path.join(d, *str(info.get("file") or "x").split("/")))
            except OSError:
                pass
        _write_json(os.path.join(d, STATE), st)
        _apply(slug, d, st)
        return bool(info)


def _entry(info):
    """the shot's row in sources.json: the member's own file (no channel: no source tag is ever drawn on it)"""
    return {"platform": "own", "kind": "image" if info.get("kind") == "image" else "video", "file": info["file"], "from": 0,
            "to": info.get("dur") or 0, "title": ("your own file: " + str(info.get("orig") or "")).strip(": "), "channel": "",
            "url": "", "license": "your own file", "query": "own", "own": True}


def _have(d, st, ids=None):
    return {k: v for k, v in st["files"].items() if isinstance(v, dict) and v.get("file") and (ids is None or k in ids)
            and os.path.isfile(os.path.join(d, *str(v["file"]).split("/")))}


def overlay(d, reg):
    """sources.json as the video will use it: the member's own files on their shots, also while a footage search holds the project
    and nothing could be written yet (the Editor window reads this) -> a new dict"""
    reg = dict(reg) if isinstance(reg, dict) else {}
    st = load_state(d)
    for sid, info in _have(d, st).items():
        reg[sid] = _entry(info)
    return reg


def _busy(slug):
    try:
        from studio import joblock as JL
        return bool(JL.holder(slug))
    except Exception:                                   # noqa: BLE001 - a check that cannot run never blocks the member's file
        return False


def apply(slug):
    """the record into sources.json / plan.json (studio.slice before every render, studio.review before every look): idempotent ->
    the shots that use the member's own file, or None while a footage search holds the project (nothing is written then)"""
    try:
        d = pdir(slug)
    except OwnError:
        return 0
    if not os.path.isfile(os.path.join(d, STATE)):
        return 0
    with _LOCK:
        return _apply(slug, d, load_state(d))


def _apply(slug, d, st):
    if _busy(slug):
        return None
    sp, pp = os.path.join(d, "sources.json"), os.path.join(d, "plan.json")
    reg, plan = _j(sp), _j(pp)
    if not isinstance(plan, dict):
        return 0
    reg = reg if isinstance(reg, dict) else {}
    by = {str(s.get("id")): s for s in _shots(plan)}
    have = _have(d, st, by)
    ch_reg = ch_plan = ch_st = False
    for sid, info in have.items():
        e = _entry(info)
        if reg.get(sid) != e:
            if not (reg.get(sid) or {}).get("own"):
                st["real"][sid] = reg.get(sid)           # what the search found (or nothing): it comes back with clear
                ch_st = True
            reg[sid] = e
            ch_reg = True
    for sid in [k for k, v in reg.items() if isinstance(v, dict) and v.get("own") and k not in have]:   # taken out: the found footage back
        real = st["real"].pop(sid, None)
        ch_st = True
        if isinstance(real, dict):
            reg[sid] = real
        else:
            reg.pop(sid, None)
        ch_reg = True
    for sid, s in by.items():
        if sid in have:
            want = "image" if have[sid].get("kind") == "image" else "video"
            if s.get("kind") != want:
                st["kind_was"].setdefault(sid, s.get("kind"))
                s["kind"] = want
                ch_plan = ch_st = True
        elif sid in st["kind_was"]:
            was = st["kind_was"].pop(sid)
            ch_st = True
            if was and s.get("kind") in ("image", "video"):      # (the kind the file gave it - never over one the plan got since)
                s["kind"] = was
                ch_plan = True
    if ch_reg:
        _write_json(sp, reg, indent=None)
    if ch_plan:
        _write_json(pp, plan)
    if ch_st:
        _write_json(os.path.join(d, STATE), st)
    return len(have)


def status(slug):
    """[{"id", "kind", "file", "orig", "start", "applied"}] - the shots that hold the member's own file"""
    d = pdir(slug)
    st, reg = load_state(d), _j(os.path.join(d, "sources.json"), {}) or {}
    return [{"id": sid, "kind": v.get("kind"), "file": v["file"], "orig": v.get("orig") or "", "start": v.get("start") or 0,
             "applied": bool((reg.get(sid) or {}).get("own"))} for sid, v in sorted(_have(d, st).items(), key=lambda x: (len(x[0]), x[0]))]


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = a[0]
    try:
        if cmd == "add" and len(a) >= 4:
            start = float(a[a.index("--start") + 1]) if "--start" in a and a.index("--start") + 1 < len(a) else 0.0
            slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
            r = add(slug, a[2], a[3], start=start)
            print(f"shot {r['id']}: the member's own {'picture' if r['kind'] == 'image' else 'clip'} is on it ({r['file']})"
                  + ("" if r["applied"] else " - a footage search runs: it goes into the video's files when that ends (the render applies it)"))
            return 0
        if cmd == "clear" and len(a) >= 3:
            slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
            print(f"shot {a[2]}: " + ("the member's own file is out - what the search found is back" if clear(slug, a[2]) else "held no own file"))
            return 0
        if cmd == "status" and len(a) >= 2:
            slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
            rows = status(slug)
            print(f"{slug}: {len(rows)} shot(s) with the member's own file" + (" - never searched again, never judged, never replaced" if rows else ""))
            for r in rows:
                print(f"  shot {r['id']}: {r['kind']} {r['file']} (from {r['orig'] or '?'}" + (f", from {r['start']} s" if r["kind"] == "video" else "")
                      + ")" + ("" if r["applied"] else " - waits for the footage search to end"))
            return 0
    except OwnError as e:
        print(f"[own] {e}")
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                          # a file name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
