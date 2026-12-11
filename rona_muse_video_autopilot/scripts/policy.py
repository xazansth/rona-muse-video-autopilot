"""YouTube monetization and repeat checks for a Rona video: the sheet's `Policy` column.

  python3 policy.py script --job <dir> --title "<title>"        the script: advertiser-unfriendly words, the title's promise
  python3 policy.py note   --job <dir> --part script|thumbnail --verdict "pass" | "warn: <why>"   Muse's own reading
  python3 policy.py edit   --job <dir> --root <$WORK/rona> --id <ID>   third-party clips, one source's share, narration
  python3 policy.py repeat --job <dir> --root <$WORK/rona> --id <ID>   against the channel's earlier videos (history)
  python3 policy.py final  --job <dir>                           -> {"policy": "pass" | "warn: ...; ..."} for the sheet
  python3 policy.py remember --job <dir> --root <$WORK/rona> --id <ID>   this video's fingerprint into the history

Why: YouTube's Partner Programme pays only for original, advertiser-friendly videos. Its "inauthentic content" rule (the old
"repetitious content") hits channels whose videos look mass-produced: the same template, the same opening, the same clips, the
same music; its "reused content" rule hits videos made mostly of other people's footage without enough narration over it.
The checks are a warning for the person who uploads, never a stop. The results live in <job>/state/policy.json; the history in
$WORK/channel_history.json (one fingerprint per finished video).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import main_wrap  # noqa: E402

# advertiser-friendly guidelines: words that limit ads when used gratuitously. A hit is a note for the reader, never a stop
# (a history video may name a death); counted, with a few words around the first ones
RISK = {
    "profanity": r"\b(fuck\w*|shit\w*|bitch\w*|cunt\w*|motherfuck\w*|asshole\w*|bastard\w*)\b",
    "graphic violence": r"\b(decapitat\w*|dismember\w*|disembowel\w*|gore|gory|mutilat\w*|entrails|brains? (?:splattered|blown))\b",
    "self-harm": r"\b(suicide|suicidal|kill(?:ed|s)? (?:him|her|them)sel(?:f|ves)|self-harm|overdos\w*)\b",
    "sexual": r"\b(porn\w*|sexual(?:ly)? explicit|nude|naked|rape\w*|molest\w*)\b",
    "drugs": r"\b(cocaine|heroin|meth(?:amphetamine)?|fentanyl|crack pipe)\b",
}
CLICKBAIT = r"\b(you won'?t believe|shocking|gone wrong|insane|exposed|destroyed|must see|what happens next)\b"
STOP = set("the a an and or but of to in on at by for with from that this these those it its is are was were be been how why "
           "what who when where which into over under after before more most very just also only even still".split())


def _st(job):
    p = Path(job) / "state" / "policy.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(job, st):
    p = Path(job) / "state" / "policy.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, indent=1), encoding="utf-8")


def _words(t):
    return [w for w in re.findall(r"[a-z0-9']+", str(t).lower()) if w not in STOP and len(w) > 2]


def script_check(a):
    job = Path(a.job)
    text = (job / "script.txt").read_text(encoding="utf-8")
    low = text.lower()
    hits = {}
    for k, rx in RISK.items():
        m = list(re.finditer(rx, low))
        if m:
            hits[k] = {"count": len(m), "first": [low[max(0, x.start() - 40):x.end() + 40].replace("\n", " ") for x in m[:2]]}
    warns = []
    for k, h in hits.items():
        if k == "self-harm":
            warns.append(f"script names self-harm {h['count']}x: keep it non-graphic, no method (ads limited otherwise)")
        elif k in ("profanity", "sexual") or h["count"] >= 3:
            warns.append(f"script: {k} words {h['count']}x")
    tw = [w for w in _words(a.title) if not w.isdigit()]
    missing = [w for w in tw if w not in low]
    if tw and len(missing) > len(tw) / 2:
        warns.append(f"title words not in the script: {', '.join(missing[:4])} (the video must deliver the title's promise)")
    if re.search(CLICKBAIT, a.title.lower()) or sum(c.isupper() for c in a.title) > 0.6 * max(1, sum(c.isalpha() for c in a.title)):
        warns.append("title reads as clickbait (shock words / all caps)")
    st = _st(job)
    st["script_auto"] = {"hits": hits, "warns": warns}
    _save(job, st)
    return {"warns": warns, "hits": {k: v["count"] for k, v in hits.items()}}


def note(a):
    st = _st(a.job)
    st[a.part] = a.verdict.strip()[:240]
    _save(a.job, st)
    return {a.part: st[a.part]}


def _shots(root, vid):
    proj = Path(root) / "projects" / vid
    plan = json.loads((proj / "plan.json").read_text(encoding="utf-8"))
    shots = plan.get("shots") or []
    try:
        wd = json.loads((proj / "words.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        wd = {}
    total = float(wd.get("duration") or ((shots[-1]["start"] + 4) if shots else 0))
    lens = {str(s["id"]): max(0.0, (shots[i + 1]["start"] if i + 1 < len(shots) else total) - s["start"])
            for i, s in enumerate(shots)}
    try:
        reg = json.loads((proj / "sources.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        reg = {}
    return plan, shots, lens, total, reg, wd


def _src_key(e):
    return str(e.get("id") or e.get("url") or e.get("title") or "")[:200]


def _free(e):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
    try:
        from studio import footage
        return bool(footage._FREE.search(str(e.get("license") or "")))
    except Exception:                                    # noqa: BLE001
        return bool(re.search(r"public domain|cc0|cc[ -]by|creative commons|nasa", str(e.get("license") or ""), re.I))


def edit_check(a):
    plan, shots, lens, total, reg, wd = _shots(a.root, a.id)
    by, nonfree, ai = {}, [], 0
    for sid, ln in lens.items():
        e = reg.get(sid) if isinstance(reg, dict) else None
        if not isinstance(e, dict) or not e.get("file"):
            continue
        if e.get("query") == "ai_broll" or "AI image" in str(e.get("title", "")):
            ai += 1
            continue
        if e.get("kind") != "video":
            continue
        k = _src_key(e)
        by[k] = by.get(k, {"s": 0.0, "title": e.get("title", "")})
        by[k]["s"] += ln
        if not _free(e):
            nonfree.append((sid, ln))
    warns = []
    if total:
        top = sorted(by.values(), key=lambda v: -v["s"])[:3]
        for v in top:
            if v["s"] / total > 0.20:
                warns.append(f"one source is {v['s'] / total:.0%} of the video ('{str(v['title'])[:40]}'): reused-content risk")
        nf = sum(ln for _, ln in nonfree)
        if nf / total > 0.15:
            warns.append(f"{nf / total:.0%} of the video is clips with no free licence (claimable)")
        longest = max((ln for _, ln in nonfree), default=0)
        if longest > 10:
            warns.append(f"a clip with no free licence runs {longest:.0f} s unbroken")
    ws = wd.get("words") or []
    spoken = sum(max(0.0, float(w.get("e", w.get("s", 0))) - float(w.get("s", 0))) for w in ws)
    gaps = 0.0
    for x, y in zip(ws, ws[1:]):
        g = float(y.get("s", 0)) - float(x.get("e", x.get("s", 0)))
        if g > 4:
            gaps += g
    if total and ws and gaps / total > 0.15:
        warns.append(f"{gaps / total:.0%} of the video has no narration (long silent stretches over footage)")
    notes = []
    if ai:
        notes.append(f"{ai} AI image(s): tick YouTube's 'altered or synthetic content' box if they look real")
    st = _st(a.job)
    st["edit"] = {"warns": warns, "notes": notes, "sources": len(by), "ai_images": ai,
                  "narration_share": round(spoken / total, 2) if total else None}
    _save(a.job, st)
    return st["edit"]


def _hist_path(job):
    return Path(job).resolve().parent.parent / "channel_history.json"


def _skeleton(title):
    t = re.sub(r"\d[\d,.]*", "N", str(title))
    t = re.sub(r"(?<!^)\b[A-Z][\w'’-]*(?:\s+(?:of|the|and)?\s*[A-Z][\w'’-]*)*", "X", t)
    return re.sub(r"\s+", " ", t.lower()).strip()


def fingerprint(job, root, vid):
    job = Path(job)
    plan, shots, lens, total, reg, wd = _shots(root, vid)
    try:
        script = (job / "script.txt").read_text(encoding="utf-8")
    except OSError:
        script = ""
    first = re.split(r"(?<=[.!?])\s", script.strip(), maxsplit=1)[0][:200] if script else ""
    music = None
    try:
        cues = json.loads((Path(root) / "projects" / vid / "sound" / "cues.json").read_text(encoding="utf-8"))
        music = (cues.get("music") or {}).get("file")
    except (OSError, ValueError, AttributeError):
        pass
    try:
        th = json.loads((job / "state" / "thumbs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        th = {}
    try:
        title = json.loads((job / "job.json").read_text(encoding="utf-8")).get("title", "")
    except (OSError, ValueError):
        title = ""
    return {"id": vid, "time": time.strftime("%Y-%m-%d"), "title": title or plan.get("title", ""),
            "style": plan.get("style") or plan.get("theme"), "music": music, "first": first,
            "clips": sorted({_src_key(e) for e in reg.values() if isinstance(e, dict) and e.get("kind") == "video"}),
            "thumb": th.get("layout"), "minutes": round(total / 60, 1)}


def repeat_check(a):
    hp = _hist_path(a.job)
    try:
        hist = [h for h in json.loads(hp.read_text(encoding="utf-8")) if h.get("id") != a.id]
    except (OSError, ValueError):
        hist = []
    me = fingerprint(a.job, a.root, a.id)
    if a.title:
        me["title"] = a.title
    warns = []
    last = hist[-20:]
    if me["style"] and sum(1 for h in last[-3:] if h.get("style") == me["style"]):
        warns.append(f"style {me['style']} again within the last 3 videos")
    if me["music"] and any(h.get("music") == me["music"] for h in last[-5:]):
        warns.append("the same music track as one of the last 5 videos")
    fw = set(_words(me["first"]))
    for h in last:
        hw = set(_words(h.get("first", "")))
        if fw and hw and len(fw & hw) / len(fw | hw) > 0.5:
            warns.append(f"opening line close to {h['id']}'s")
            break
    sk = _skeleton(me["title"])
    same = [h["id"] for h in last[-10:] if sk and _skeleton(h.get("title", "")) == sk]
    if len(same) >= 2:
        warns.append(f"title pattern '{sk}' used by {', '.join(same)} too: vary the titles")
    mine = set(me["clips"])
    for h in last:
        sh = mine & set(h.get("clips") or [])
        if mine and len(sh) / len(mine) > 0.10:
            warns.append(f"{len(sh)} clip(s) also in {h['id']} ({len(sh) / len(mine):.0%})")
    if me["thumb"] and [h.get("thumb") for h in last[-2:]] == [me["thumb"]] * 2:
        warns.append(f"thumbnail layout '{me['thumb']}' a 3rd time in a row")
    st = _st(a.job)
    st["repeat"] = {"warns": warns, "compared": len(last)}
    _save(a.job, st)
    return st["repeat"]


def remember(a):
    hp = _hist_path(a.job)
    try:
        hist = json.loads(hp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = []
    me = fingerprint(a.job, a.root, a.id)
    if a.title:
        me["title"] = a.title
    hist = [h for h in hist if h.get("id") != a.id] + [me]
    hp.write_text(json.dumps(hist[-200:], indent=1), encoding="utf-8")
    return {"remembered": a.id, "history": len(hist)}


def final(a):
    st = _st(a.job)
    warns = []
    warns += (st.get("script_auto") or {}).get("warns") or []
    for part in ("script", "thumbnail"):
        v = str(st.get(part) or "")
        if v.startswith("warn"):
            warns.append(f"{part}: {v[5:].strip(' :')}")
    try:
        th = json.loads((Path(a.job) / "state" / "thumbs.json").read_text(encoding="utf-8"))
        if th.get("policy") and th["policy"] != "pass":
            warns.append(f"thumbnail/title: {th['policy']}")
    except (OSError, ValueError):
        pass
    warns += (st.get("edit") or {}).get("warns") or []
    warns += (st.get("repeat") or {}).get("warns") or []
    notes = (st.get("edit") or {}).get("notes") or []
    out = ("pass" if not warns else "warn: " + "; ".join(dict.fromkeys(warns)))
    if notes:
        out += " | " + "; ".join(notes)
    st["final"] = out
    _save(a.job, st)
    return {"policy": out[:480], "warns": len(warns)}


def cli():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("script"); x.add_argument("--job", required=True); x.add_argument("--title", required=True)
    x = sp.add_parser("note"); x.add_argument("--job", required=True)
    x.add_argument("--part", choices=["script", "thumbnail"], required=True); x.add_argument("--verdict", required=True)
    for name in ("edit", "repeat", "remember"):
        x = sp.add_parser(name)
        x.add_argument("--job", required=True); x.add_argument("--root", required=True); x.add_argument("--id", required=True)
        x.add_argument("--title", default="")
    x = sp.add_parser("final"); x.add_argument("--job", required=True)
    a = ap.parse_args()
    return {"script": script_check, "note": note, "edit": edit_check, "repeat": repeat_check, "remember": remember,
            "final": final}[a.cmd](a)


if __name__ == "__main__":
    main_wrap(cli)
