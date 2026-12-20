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
  - someone else's presenter: a person talking to the camera, a man giving a talk to an audience (video clips only)
  - a badly damaged film (black blotches of decay)
  - video game footage
  - a phone video filmed upright inside black side bars (live install V0001 at 1:54: three of them in a row) - a pixel test with
    Rona's own bar finder (gate._bar_box), no model; 4:3 archive film (75% of the width) stays
  - a video made by AI, by its credit line (title / channel: live install V0001 had an AI-drawn Howard Carter from "Redrawn AI")
Shots the channel made (cards, graphics, templates) and the people step's portraits are not looked at.
Before that, every downloaded photo is repaired in place (review/screen.json "repaired"): black bars baked into the file are
trimmed off, and a stereo card (the same photo twice side by side, common among 1900-1930 views on Commons) keeps its left copy.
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
    "gore": "a gruesome bloody injury",
    "corpse": "a dead body",          # split from gore after the live install: a Tutankhamun documentary moment (a mummy) read as
    #                                   a dead body at 0.90 - allowed when the line is about a burial, a mummy, a tomb or remains
    "gun": "a gun pointed at the camera",
    "logo": "a company logo",
    "presenter": "a person talking to the camera in a modern room",      # someone else's video: a talk, a vlog, a tour guide
    "talk": "a man giving a talk to an audience",                         # (V0005: a re-enactor's museum talk on 1899-1901 lines)
    "damaged": "a badly damaged film frame covered in black blotches",   # (V0005 at 1:48: a film eaten by decay)
    "game": "a screenshot of a video game",                               # (live install V0001: a Crimson Desert gameplay clip
}                                                                         #  filled a Tutankhamun shot)
# a bad label's share at which a frame is flagged: the clear cases score near 1.0; someone else's presenter and a damaged film
# score lower but ordinary frames stay near 0 for them (tested on V0005: presenter 0.15-0.21 vs <= 0.02, damage 0.59 vs 0.00)
LIMIT = {"presenter": 0.12, "talk": 0.12, "damaged": 0.4,
         "game": 0.85}   # real dashcam driving footage scored 0.72, Rona's own number cards up to 0.93 (cards are skipped)
VIDEO_ONLY = {"presenter", "talk"}             # a photo of a lecture can be the history itself; a clip of one is someone's video
OK = ["a photograph of a landscape", "a photograph of a building or a bridge", "old black and white film of people",
      "a photograph of a city street", "a close-up photograph of a machine", "a photograph of people working",
      "a photograph of an airplane or a ship", "a portrait photograph of a person", "a photograph of the sea or the sky",
      "a map", "a museum object", "an old airplane in a museum", "an old photograph of men with a glider"]
FLAG = 0.6                     # softmax share of one bad label among all labels (tested: the V0004 hotline sign 1.00, a made
                               # intertitle 0.97, ordinary bridge / film / street frames <= 0.13)
TEXT_OK = re.compile(r"\b(document|newspaper|headline|letter|telegram|patent|sign|poster|notebook|diary|page|book|"
                     r"article|map|plaque|ticket|certificate|record|title)\b", re.I)
BURIAL_OK = re.compile(r"\b(mumm(y|ies|ified)|tomb|burial|buried|grave|coffin|sarcophag\w*|remains|skeleton|bones?|"
                       r"pharaoh|embalm\w*|funeral|corpse|body|bodies|archaeolog\w*|excavat\w*)\b", re.I)
FRACS = (0.15, 0.5, 0.85)
WHY = {"pillarbox": "an upright phone video inside black bars", "ai_made": "a video made by AI (its title / channel says so)",
       "docu": "a clip of another channel's documentary (its channel name)",
       "branded": "someone else's branded or edited video (bodycam, visualizer, reaction... - its title / channel)"}
PILLAR_W = 0.6                 # a picture this narrow inside black side bars: an upright phone video (9:16 is 32% of 16:9, 4:3 is 75%)


def pillarbox(ims):
    """2 of the 3 frames show the picture inside black side bars narrower than PILLAR_W of the frame (Rona puts an upright clip
    on a blurred copy of itself, but bars baked into a 16:9 file reach the screen as they are)"""
    import numpy as np
    from studio import gate
    n = 0
    for im in ims:
        g = np.asarray(im.convert("L"), dtype=np.float32)
        box = gate._bar_box(g)
        if box and (box[1] - box[0]) < PILLAR_W * g.shape[1]:
            n += 1
    return n >= min(2, len(ims))


STEREO = 0.55                  # band-pass match of a still with itself shifted by 38-62% of its width: Commons stereo cards
#                                scored 0.59-0.95 (second live install V0001 at 0:38: a Burton stereo view shown as two pictures),
#                                ordinary photos, panoramas and 25 frames of that video at most 0.45


def stereo_pair(im):
    """the picture is a stereo card (the same photo twice, side by side): (score, the right copy's offset as a share of the width)
    when it is, else None"""
    import numpy as np
    from PIL import Image, ImageFilter
    w = 192
    s = im.convert("L").resize((w, max(8, round(w * im.height / im.width))), Image.BILINEAR)
    if s.height < 24:
        return None
    g = np.asarray(s, dtype=np.float32) - np.asarray(s.filter(ImageFilter.GaussianBlur(10)), dtype=np.float32)
    g = (g[:-1, :-1] + g[1:, :-1] + g[:-1, 1:] + g[1:, 1:]) / 4
    H, W = g.shape
    y0, y1 = int(0.1 * H), H - int(0.1 * H)
    lo, hi = int(0.38 * W), int(0.62 * W)
    best = (0.0, 0)
    for p in range(lo - 2, hi + 3):
        for dy in (-2, 0, 2):
            A = g[y0:y1, 3:W - p - 3]
            B = g[y0 + dy:y1 + dy, p + 3:W - 3]
            A, B = A - A.mean(), B - B.mean()
            c = float((A * B).sum() / (np.sqrt((A * A).sum() * (B * B).sum()) + 1e-6))
            if c > best[0]:
                best = (c, p)
    if best[0] < STEREO or not lo <= best[1] <= hi:     # (a peak at the edge of the search: a repeating pattern, a card's back)
        return None
    return best[0], best[1] / W


def repair_still(f):
    """a downloaded photo fixed in place before anything looks at it: black bars baked into the file trimmed off (second live
    install V0001 at 1:55: an upright museum photo boxed in black inside its card), a stereo card cut to its left copy.
    -> a note for the log, or None (nothing changed)"""
    import numpy as np
    from PIL import Image
    from studio import gate
    try:
        im = Image.open(f)
        im.load()
    except Exception:                                    # noqa: BLE001 - an unreadable file is the frames step's to report
        return None
    notes = []
    box = gate._bar_box(np.asarray(im.convert("L"), dtype=np.float32))
    if box:
        x0, x1, y0, y1 = box
        im = im.crop((x0, y0, x1, y1))
        notes.append(f"black bars trimmed ({x1 - x0}x{y1 - y0} left)")
    st = stereo_pair(im)
    if st:
        im = im.crop((0, 0, max(1, round(st[1] * im.width)), im.height))
        notes.append(f"a stereo card ({st[0]:.2f}): kept its left copy")
    if not notes:
        return None
    fmt = (Image.open(f).format or "").upper()
    if fmt in ("JPEG", "MPO") and im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    im.save(f, format=fmt if fmt in ("JPEG", "PNG", "WEBP") else "PNG", **({"quality": 95} if fmt == "JPEG" else {}))
    return ", ".join(notes)


def _model():
    from studio import gate
    M = gate._load()
    if not M:
        raise StepError("screen", "the picture check is off (run rona_engine.py deps --gate on)", retry=False)
    return M


_TE = {}


def _text_feats(M):
    """the labels' text features: once a run (they were worked out again for every shot - 25 prompts through the text model,
    as slow as the 3 frames themselves on Muse's CPU)"""
    if "te" not in _TE:
        import torch
        labels = list(NEG.values()) + OK
        inp = M["p"](text=["a photo of " + x for x in labels], padding="max_length", return_tensors="pt")
        with torch.no_grad():
            _TE["te"] = torch.nn.functional.normalize(M["m"].get_text_features(**inp).float(), dim=-1)
    return _TE["te"]


def judge(M, ims, text_ok, video=True, burial_ok=False):
    import torch
    te = _text_feats(M)
    with torch.no_grad():
        ie = torch.nn.functional.normalize(M["m"].get_image_features(**M["p"](images=ims, return_tensors="pt")).float(),
                                           dim=-1)
        p = torch.softmax((ie @ te.T) * 100, dim=1)
    keys = list(NEG)
    worst = None
    for i, row in enumerate(p):
        for k, key in enumerate(keys):
            if (text_ok and key in ("intertitle", "text")) or (key in VIDEO_ONLY and not video) or \
                    (burial_ok and key == "corpse"):
                continue
            v = float(row[k])
            if v >= LIMIT.get(key, FLAG) and (worst is None or v > worst[1]):
                worst = (key, v, i)
    return worst


CACHE = "screen_cache.json"    # (2026-12-20) each shot's verdict, by its file's size + time and the line's allowances: a run
#                                stopped by its time budget (or killed) goes on from there, and --drop after hardmiss / cards looks
#                                only at the shots whose picture changed. Before this every call looked at every shot again: on
#                                Muse's CPU 180-350 shots ran past the command's 600-1800 s limit (V0004-V0008: screen --hardmiss
#                                and --drop timed out and were skipped, so flagged clips stayed in the video).
BUDGET_S = 480                 # rona_engine.py's default: the run stops looking after this long, saves, and says to run it again


def _sig(f, *flags):
    st = f.stat()
    return f"{f.name}|{st.st_size}|{int(st.st_mtime)}|" + "".join("1" if x else "0" for x in flags)


def main(a):
    import time
    t0 = time.time()
    budget = float(getattr(a, "budget", 0) or 0)
    root = Path(a.root).resolve()
    proj = root / "projects" / a.slug
    sys.path.insert(0, str(root))
    import os
    os.chdir(root)
    from studio import gate
    plan = json.loads((proj / "plan.json").read_text(encoding="utf-8"))
    reg = json.loads((proj / "sources.json").read_text(encoding="utf-8"))
    from people_photos import person_shots
    from studio.fetch import DOCU_CH, branded, made_by_ai                  # (its credit line: title + channel, whichever lane brought it)
    keep = person_shots(proj)
    cpath = proj / "review" / CACHE
    cpath.parent.mkdir(parents=True, exist_ok=True)
    try:
        cache = json.loads(cpath.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    cache.setdefault("v", {}); cache.setdefault("rep", {}); cache.setdefault("repaired", {})

    def save_cache():
        tmp = cpath.with_suffix(".tmp")
        tmp.write_text(json.dumps(cache, indent=0), encoding="utf-8")
        tmp.replace(cpath)

    M = None
    flagged, looked, repaired, reused, new = {}, 0, dict(cache["repaired"]), 0, 0
    left = 0
    for s in plan.get("shots") or []:
        sid = str(s["id"])
        e = reg.get(sid) if isinstance(reg, dict) else None
        if budget and new and time.time() - t0 > budget:      # (at least one new shot a call: never stuck)
            left += 1
            continue
        if isinstance(e, dict) and e.get("kind") == "image" and e.get("file") and s.get("kind") != "card" \
                and not s.get("template") and (proj / e["file"]).exists():
            rf = proj / e["file"]
            if cache["rep"].get(sid) != _sig(rf):
                fixed = repair_still(rf)                  # (the people step's portraits too: a boxed or doubled one is no better)
                if fixed:
                    log(f"[screen] shot {sid}: {fixed}")
                    repaired[sid] = cache["repaired"][sid] = fixed
                cache["rep"][sid] = _sig(rf)
        if sid in keep or s.get("kind") == "card" or s.get("template") or not isinstance(e, dict) or not e.get("file"):
            continue
        if e.get("kind") not in ("video", "image"):
            continue
        f = proj / e["file"]
        if not f.exists():
            continue
        said = " ".join(str(x) for x in [s.get("must_show"), *(s.get("queries") or [])] if x)
        sig = _sig(f, TEXT_OK.search(said), BURIAL_OK.search(said), e.get("kind") == "video",
                   made_by_ai(e), e.get("kind") == "video" and branded(e),
                   e.get("kind") == "video" and DOCU_CH.search(str(e.get("channel") or "")))
        hit = cache["v"].get(sid)
        if isinstance(hit, dict) and hit.get("sig") == sig:
            looked += 1
            reused += 1
            w = hit.get("w")
            if w:
                flagged[sid] = {"what": w[0], "p": round(w[1], 2), "frame": w[2], "file": e["file"],
                                "title": str(e.get("title", ""))[:80]}
            continue
        if M is None:
            M = _model()
        try:
            ims = gate._frames(str(f), FRACS)
        except Exception as ex:                          # noqa: BLE001 - one unreadable file, never the step
            log(f"[screen] shot {sid}: frames not read ({str(ex)[:80]})")
            continue
        if not ims:
            continue
        looked += 1
        new += 1
        w = ("ai_made", 1.0, 1) if made_by_ai(e) else \
            ("branded", 1.0, 1) if e.get("kind") == "video" and branded(e) else \
            ("docu", 1.0, 1) if e.get("kind") == "video" and DOCU_CH.search(str(e.get("channel") or "")) else \
            ("pillarbox", 1.0, 1) if e.get("kind") == "video" and pillarbox(ims) else \
            judge(M, ims, bool(TEXT_OK.search(said)), e.get("kind") == "video", bool(BURIAL_OK.search(said)))
        if w:
            flagged[sid] = {"what": w[0], "p": round(w[1], 2), "frame": FRACS[w[2]] if len(ims) > 1 else 0,
                            "file": e["file"], "title": str(e.get("title", ""))[:80]}
            log(f"[screen] shot {sid}: {NEG.get(w[0], WHY.get(w[0], w[0]))} ({w[1]:.2f}) in '{flagged[sid]['title'][:50]}'")
        cache["v"][sid] = {"sig": sig, "w": [w[0], round(w[1], 3), flagged[sid]["frame"]] if w else None}
        if new % 10 == 0:
            save_cache()
    save_cache()
    if left:
        log(f"[screen] time budget used ({budget:.0f} s): {looked} shot(s) looked at so far ({new} new), {left} left - saved")
        return {"slug": a.slug, "done": False, "looked": looked, "left": left,
                "next": "run the same screen command again: it goes on from the saved shots (nothing was changed yet)"}
    out = proj / "review" / "screen.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"flagged": flagged, "looked": looked, "repaired": repaired}, indent=1), encoding="utf-8")
    log(f"[screen] {looked} shot(s) looked at ({reused} unchanged since the last look), {len(flagged)} flagged, "
        f"{len(repaired)} photo(s) repaired")
    res = {"slug": a.slug, "done": True, "looked": looked, "reused": reused, "flagged": {k: v["what"] for k, v in flagged.items()}, "repaired": repaired}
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
    ap.add_argument("--budget", type=float, default=0, help="stop looking after this many seconds (saved; run again to go on)")
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
