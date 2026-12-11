"""Thumbnails for a Rona video: Rona's own 10 (made from the video's own pictures, free) plus, when asked, AI33 pictures; one
Muse worker ranks them and checks each against YouTube's thumbnail rules; the best 3 go to the job for the Drive upload.

  python3 thumbs.py make <ID> --root <$WORK/rona> --job <$WORK/jobs/ID> [--words "A|B"] [--ai 2 --ai-prompt "..."]
      -> projects/<ID>/out/thumbnail/pick_sheet.jpg (every candidate, numbered) + pick.prompt.md (the worker's prompt)
  python3 thumbs.py apply <ID> --root <$WORK/rona> --job <$WORK/jobs/ID>
      -> <job>/out/thumbnails/thumb_1.jpg ... thumb_3.jpg (ranked), <job>/state/thumbs.json (layout, policy)

Run after the render, before the project's media is deleted (Rona's maker reads the plan's own pictures). An AI picture never
shows a real person's face, a brand or a logo (YouTube's synthetic-content and likeness rules; the prompt says so and the worker
refuses one that does).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import StepError, log, main_wrap  # noqa: E402

KEEP = 3
AI_RULES = (" 16:9 YouTube thumbnail. No real person's face or likeness, no logos, no brand names, no watermark, no gore,"
            " no weapons pointed at anyone. Leave the top-left third calm for the title words.")


def tfolder(root, slug):
    return Path(root) / "projects" / slug / "out" / "thumbnail"


def own_thumbs(root, slug, words):
    cmd = [sys.executable, "-m", "studio.thumbnail", "make", slug] + (["--words", words] if words else [])
    p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace", timeout=1800)
    sys.stderr.write(p.stdout[-3000:] + p.stderr[-3000:])
    d = tfolder(root, slug) / "reaper"
    files = sorted(d.glob("[0-9][0-9]_*.jpg")) if d.exists() else []
    if not files:
        log(f"[thumbs] Rona's maker made none (exit {p.returncode}): {(p.stdout + p.stderr).strip()[-300:]}")
    spec = {}
    try:
        spec = {int(s["n"]): s for s in json.loads((d / "spec.json").read_text(encoding="utf-8")).get("specs") or []}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return [{"file": str(f), "kind": "own", "layout": (spec.get(int(f.name[:2])) or {}).get("layout")
             or f.stem.split("_", 1)[-1]} for f in files]


def ai_thumbs(root, slug, job, prompt, n):
    out = []
    if not prompt or n <= 0:
        return out
    d = tfolder(root, slug) / "ai"
    d.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(root))
    from studio import thumbnail as T
    for k in range(1, n + 1):
        raw = d / f"ai_{k}.png"
        rel = os.path.relpath(raw, job)
        p = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "ai33.py"), "image", "--job", str(job),
                            "--prompt", (prompt.strip() + (f" Variation {k}." if k > 1 else "") + AI_RULES)[:4900],
                            "--out", rel], capture_output=True, text=True, errors="replace", timeout=1500)
        if p.returncode or not raw.exists():
            log(f"[thumbs] AI33 picture {k} failed: {(p.stdout + p.stderr).strip()[-300:]}")
            continue
        fit = {}
        yt = d / f"ai_{k}_yt.jpg"
        try:
            T.to_youtube(str(raw), str(yt), fit)
        except Exception as e:                           # noqa: BLE001 - one picture, never the step
            log(f"[thumbs] AI33 picture {k} could not be fitted: {e}")
            continue
        out.append({"file": str(yt), "kind": "ai", "layout": "ai"})
    return out


def pick_sheet(cands, dest):
    from PIL import Image, ImageDraw, ImageFont
    cols, w, h = 4, 480, 270
    rows = (len(cands) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 34)), (20, 20, 20))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    dr = ImageDraw.Draw(sheet)
    for i, c in enumerate(cands):
        im = Image.open(c["file"]).convert("RGB").resize((w, h))
        x, y = (i % cols) * w, (i // cols) * (h + 34)
        sheet.paste(im, (x, y + 34))
        dr.text((x + 8, y + 4), f"#{i + 1}  {c['kind']} {c['layout'] or ''}"[:34], fill=(255, 220, 0), font=font)
    sheet.save(dest, "JPEG", quality=85)


def make(a):
    root, job = Path(a.root).resolve(), Path(a.job).resolve()
    os.chdir(root)
    cands = own_thumbs(root, a.slug, a.words) + ai_thumbs(root, a.slug, job, a.ai_prompt, a.ai)
    if not cands:
        raise StepError("thumbnails", "no thumbnail was made (Rona's maker and AI33 both gave none)", retry=False)
    d = tfolder(root, a.slug)
    d.mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(cands, 1):
        c["n"] = i
    (d / "cands.json").write_text(json.dumps(cands, indent=1), encoding="utf-8")
    pick_sheet(cands, d / "pick_sheet.jpg")
    try:
        people = [p.get("label") for p in json.loads((root / "projects" / a.slug / "people.json").read_text(
            encoding="utf-8")).get("done", {}).values()]
    except (OSError, ValueError):
        people = []
    script = ""
    for f in ("script.txt",):
        try:
            script = (job / f).read_text(encoding="utf-8")[:900]
        except OSError:
            pass
    rel = lambda p: os.path.relpath(p, root).replace(os.sep, "/")
    pr = d / "pick.prompt.md"
    pr.write_text(f"""# Thumbnail pick for {a.slug}

Title: "{a.title}"
The video opens: "{script.strip()[:600]}"
Real people shown in the video: {", ".join(people) or "none"}

Look at `{rel(d / 'pick_sheet.jpg')}`: every candidate, numbered #1-#{len(cands)} ("own" = made from the video's own pictures,
"ai" = an AI picture). Open a candidate's own file only when the sheet is not clear enough:
{chr(10).join(f"- #{c['n']}: `{rel(c['file'])}`" for c in cands)}

1. Refuse (with the reason) every candidate that breaks YouTube's rules or would mislead:
   - it promises something the video does not show or say (a different event, a bigger disaster, a person not in it)
   - shocking, gory, sexual or violent, a weapon pointed at someone, a real tragedy shown for shock
   - an AI picture with a real person's face or likeness, a brand or a logo
   - text that is misspelt, unreadable at phone size, or different from the title's facts
2. Rank the rest, best first, by: one clear subject, reads at phone size (168x94), high contrast, matches the title's promise
   without repeating it word for word.
3. The title itself: "pass", or "warn: <why>" when it is misleading, shocking or clickbait the video does not deliver.

Write only `{rel(d / 'pick.json')}`:
{{"rank": [<up to {KEEP} numbers, best first>], "refused": {{"<number>": "<why>"}}, "title": "pass" | "warn: <why>"}}
Run no command and change no other file.
""", encoding="utf-8")
    log(f"[thumbs] {len(cands)} candidate(s): {sum(c['kind'] == 'own' for c in cands)} Rona-made, "
        f"{sum(c['kind'] == 'ai' for c in cands)} AI33 - pick sheet {rel(d / 'pick_sheet.jpg')}")
    return {"slug": a.slug, "candidates": len(cands), "sheet": rel(d / "pick_sheet.jpg"), "prompt": rel(pr),
            "next": f"one worker reads the prompt and writes pick.json; then thumbs.py apply {a.slug}"}


def apply(a):
    root, job = Path(a.root).resolve(), Path(a.job).resolve()
    d = tfolder(root, a.slug)
    try:
        cands = {c["n"]: c for c in json.loads((d / "cands.json").read_text(encoding="utf-8"))}
        pick = json.loads((d / "pick.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise StepError("thumbnails", f"no cands.json / pick.json ({e}): run make and the pick worker first", retry=False)
    refused = {int(k): v for k, v in (pick.get("refused") or {}).items() if str(k).isdigit()}
    rank = [int(n) for n in pick.get("rank") or [] if str(n).isdigit() and int(n) in cands and int(n) not in refused][:KEEP]
    out = job / "out" / "thumbnails"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    files = []
    for i, n in enumerate(rank, 1):
        f = out / f"thumb_{i}.jpg"
        shutil.copy(cands[n]["file"], f)
        files.append(str(f))
    title = str(pick.get("title") or "pass")
    policy = "pass" if rank and title == "pass" else "; ".join(
        x for x in [("no thumbnail passed" if not rank else ""), (title if title != "pass" else "")] if x)
    st = {"files": files, "rank": rank, "layout": cands[rank[0]]["layout"] if rank else None,
          "kind": cands[rank[0]]["kind"] if rank else None, "refused": refused, "title": title, "policy": policy,
          "ai_used": any(cands[n]["kind"] == "ai" for n in rank)}
    (job / "state").mkdir(exist_ok=True)
    (job / "state" / "thumbs.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    log(f"[thumbs] kept {len(files)} (#{', #'.join(map(str, rank)) or '-'}), refused {len(refused)}; title {title}")
    return {"slug": a.slug, **st}


def cli():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("make", "apply"):
        x = sp.add_parser(name)
        x.add_argument("slug")
        x.add_argument("--root", required=True)
        x.add_argument("--job", required=True)
        if name == "make":
            x.add_argument("--title", default="")
            x.add_argument("--words", default="", help='the thumbnail words, "A|B" (two wordings take turns)')
            x.add_argument("--ai", type=int, default=0, help="AI33 pictures to add (550 credits each)")
            x.add_argument("--ai-prompt", default="", help="the scene: the ONE subject at its most dramatic moment, no person")
    a = ap.parse_args()
    return make(a) if a.cmd == "make" else apply(a)


if __name__ == "__main__":
    main_wrap(cli)
