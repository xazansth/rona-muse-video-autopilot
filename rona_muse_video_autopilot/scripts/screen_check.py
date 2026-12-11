"""The last picture check before the render: pictures that must never be in a monetised history video, whatever line they are on.

  python3 screen_check.py <ID> --root <$WORK/rona>              -> flagged shots (review/screen.json), nothing changed
  python3 screen_check.py <ID> --root <$WORK/rona> --hardmiss   -> the ids for `studio.review hardmiss <ID> <ids>`: the review's
                                                                   hard misses plus the flagged shots
  python3 screen_check.py <ID> --root <$WORK/rona> --drop       -> a shot still flagged after hardmiss / cards loses its clip: Rona's
                                                                   build holds the picture next to it (better than a hotline sign)

What it looks for, on 3 frames of every clip and photo (SigLIP, the picture check's model, zero-shot against ordinary pictures):
  - a suicide-prevention / crisis-hotline sign (V0004 had one on a bridge-safety line: the reviewers read the bridge, not the sign)
  - an old film's title card / intertitle, a page of text (V0004: "FINAL TRIBUTES TO GREAT STATESMAN" on a construction line) -
    allowed when the line itself is about a document, a newspaper, a sign or a letter
  - a gruesome injury or a dead body, a gun pointed at the camera
  - a company logo
Shots the channel made (cards, graphics, templates) and the people step's portraits are not looked at.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import StepError, log, main_wrap  # noqa: E402

NEG = {
    "hotline": "a sign about suicide prevention or a crisis hotline",
    "intertitle": "a title card of an old silent film with only words",
    "text": "a page of text",
    "gore": "a gruesome injury or a dead body",
    "gun": "a gun pointed at the camera",
    "logo": "a company logo",
}
OK = ["a photograph of a landscape", "a photograph of a building or a bridge", "old black and white film of people",
      "a photograph of a city street", "a close-up photograph of a machine", "a photograph of people working",
      "a photograph of an airplane or a ship", "a portrait photograph of a person", "a photograph of the sea or the sky",
      "a map", "a museum object"]
FLAG = 0.6                     # softmax share of one bad label among all labels (tested: the V0004 hotline sign 1.00, a made
                               # intertitle 0.97, ordinary bridge / film / street frames <= 0.13)
TEXT_OK = re.compile(r"\b(document|newspaper|headline|letter|telegram|patent|sign|poster|notebook|diary|page|book|"
                     r"article|map|plaque|ticket|certificate|record|title)\b", re.I)
FRACS = (0.15, 0.5, 0.85)


def _model():
    from studio import gate
    M = gate._load()
    if not M:
        raise StepError("screen", "the picture check is off (run rona_engine.py deps --gate on)", retry=False)
    return M


def judge(M, ims, text_ok):
    import torch
    labels = list(NEG.values()) + OK
    inp = M["p"](text=["a photo of " + x for x in labels], padding="max_length", return_tensors="pt")
    with torch.no_grad():
        te = torch.nn.functional.normalize(M["m"].get_text_features(**inp).float(), dim=-1)
        ie = torch.nn.functional.normalize(M["m"].get_image_features(**M["p"](images=ims, return_tensors="pt")).float(),
                                           dim=-1)
        p = torch.softmax((ie @ te.T) * 100, dim=1)
    keys = list(NEG)
    worst = None
    for i, row in enumerate(p):
        for k, key in enumerate(keys):
            if text_ok and key in ("intertitle", "text"):
                continue
            v = float(row[k])
            if v >= FLAG and (worst is None or v > worst[1]):
                worst = (key, v, i)
    return worst


def main(a):
    root = Path(a.root).resolve()
    proj = root / "projects" / a.slug
    sys.path.insert(0, str(root))
    import os
    os.chdir(root)
    from studio import gate
    plan = json.loads((proj / "plan.json").read_text(encoding="utf-8"))
    reg = json.loads((proj / "sources.json").read_text(encoding="utf-8"))
    from people_photos import person_shots
    keep = person_shots(proj)
    M = _model()
    flagged, looked = {}, 0
    for s in plan.get("shots") or []:
        sid = str(s["id"])
        e = reg.get(sid) if isinstance(reg, dict) else None
        if sid in keep or s.get("kind") == "card" or s.get("template") or not isinstance(e, dict) or not e.get("file"):
            continue
        if e.get("kind") not in ("video", "image"):
            continue
        f = proj / e["file"]
        if not f.exists():
            continue
        try:
            ims = gate._frames(str(f), FRACS)
        except Exception as ex:                          # noqa: BLE001 - one unreadable file, never the step
            log(f"[screen] shot {sid}: frames not read ({str(ex)[:80]})")
            continue
        if not ims:
            continue
        looked += 1
        said = " ".join(str(x) for x in [s.get("must_show"), *(s.get("queries") or [])] if x)
        w = judge(M, ims, bool(TEXT_OK.search(said)))
        if w:
            flagged[sid] = {"what": w[0], "p": round(w[1], 2), "frame": FRACS[w[2]] if len(ims) > 1 else 0,
                            "file": e["file"], "title": str(e.get("title", ""))[:80]}
            log(f"[screen] shot {sid}: {NEG[w[0]]} ({w[1]:.2f}) in '{flagged[sid]['title'][:50]}'")
    out = proj / "review" / "screen.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"flagged": flagged, "looked": looked}, indent=1), encoding="utf-8")
    log(f"[screen] {looked} shot(s) looked at, {len(flagged)} flagged")
    res = {"slug": a.slug, "looked": looked, "flagged": {k: v["what"] for k, v in flagged.items()}}
    if a.hardmiss:
        from studio import review
        try:
            hard = [int(i) for i in review.hard_misses(a.slug, None)]
        except Exception:                                # noqa: BLE001
            hard = []
        ids = sorted(set(hard) | {int(k) for k in flagged})
        res["hardmiss_ids"] = ",".join(map(str, ids))
        res["next"] = (f"rona_engine.py run studio.review hardmiss {a.slug} {res['hardmiss_ids']}" if ids else "nothing for hardmiss")
    if a.drop and flagged:                               # its clip leaves sources.json: Rona's build then holds the picture
        gone = []                                        # next to it (hf_build._no_empty_cards), never a card of words
        for sid in flagged:
            if reg.pop(sid, None) is not None:
                gone.append(int(sid))
        if gone:
            (proj / "sources.json").write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")
            log(f"[screen] took the clip off shot(s) {gone}: the build holds the picture next to each")
        res["dropped"] = gone
    return res


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--root", required=True)
    ap.add_argument("--hardmiss", action="store_true", help="also give the ids for studio.review hardmiss")
    ap.add_argument("--drop", action="store_true", help="take shots still flagged out of the plan")
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
