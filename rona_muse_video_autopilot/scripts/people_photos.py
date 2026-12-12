"""Real people on screen: the first time the narrator names a real person, that shot shows the person's own photo.

  python3 people_photos.py <ID> --root <$WORK/rona> [--max 8] [--dry]
  -> {"people": [{name, shot, photo | card, licence}], "skipped": [{name, why}]}

Why: the fourth Muse test named Joseph Strauss, Leon Moisseiff, Charles Ellis, Irving Morrow and Al Zampa, and showed none of
them (Strauss got a photo of a Jacksonville drawbridge). The planner searches for the line's things, not its people, and
YouTube rarely has a free portrait.

How: the names come from the voice-over itself (Rona's subjectpool.name_runs: words capitalised mid-sentence). Each name is
looked up on Wikidata, and only a HUMAN that belongs in this video is taken: its Wikipedia article names the video's subject,
or (a titled name: President, General ...) the person was alive at the year the script talks about there. Its photo is the
Wikidata image (P18) or a Commons file named after the person - public domain, CC0 or CC BY only, like every other picture.
The photo goes into the shot where the name is first said (media/shot_<id>_person.jpg, sources.json "person"), and the shot's
must_show becomes the name: Rona's photo treatments then draw a name tag / name bar / round portrait in the style's look on a
face they can confirm. No free photo: the shot keeps its footage and gets a name card (a lower third: the name + its Wikidata
role, in the style's look). Runs after the footage, before the first review, so a reviewer judges every portrait.
"""
import argparse
import io
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import StepError, http, log, main_wrap  # noqa: E402

MAX_PEOPLE = 8
MIN_SIDE = 300            # a portrait smaller than this turns to mush at 1080p
SK = {"tries": 3, "timeout": 30, "fail_fast_429": True}
WIKI_LIC = re.compile(r"^(public domain|pd\b|pd-|cc0|cc[ -]by[ -]?\d|cc[ -]by$)", re.I)
TITLES = {"president", "general", "senator", "governor", "mayor", "king", "queen", "emperor", "pope", "admiral", "colonel",
          "captain", "prince", "princess", "chancellor", "premier", "minister", "secretary", "judge", "justice", "sir", "dr",
          "doctor", "professor", "lord", "lady", "saint"}
NOT_PEOPLE = re.compile(r"\b(bridge|river|bay|street|company|corporation|railroad|railway|county|city|state|states|river|lake|"
                        r"mount|island|canal|army|navy|corps|district|university|college|church|department|times|news|"
                        r"exposition|war|act|day|ocean|sea|park|tower|building|hall|club|party|council|court|house)\b", re.I)
STOP = set("the and with from that this into over under about their there where which while what when".split())


def words_of(s):
    return [w for w in re.findall(r"[a-z0-9]+", str(s).lower()) if len(w) >= 4 and w not in STOP]


def _plain(v):
    t = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", str(v or ""))).strip()
    m = re.fullmatch(r"(.+?)\s*\1", t)                  # Commons' "Unknown author" markup says it twice
    return m.group(1) if m else t


def free_licence(lic):
    return bool(WIKI_LIC.match(lic)) and not re.search(r"\bsa\b|-sa\b|nc|nd", lic.lower())


# ---------- who is it ----------

def wd_search(name):
    d = http("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
        "action": "wbsearchentities", "search": name, "language": "en", "type": "item", "limit": 7, "format": "json"}),
        "people", **SK)
    ids = [x["id"] for x in d.get("search", [])]
    if not ids:
        return []
    e = http("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
        "action": "wbgetentities", "ids": "|".join(ids), "props": "claims|descriptions|sitelinks|labels",
        "languages": "en", "format": "json"}), "people", **SK)
    ents = e.get("entities") or {}
    return [ents[i] for i in ids if i in ents]


def _claims(ent, p):
    out = []
    for c in (ent.get("claims") or {}).get(p, []):
        v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if v is not None:
            out.append(v)
    return out


def _year(ent, p):
    for v in _claims(ent, p):
        m = re.match(r"[+-](\d{1,4})-", str(v.get("time", "")) if isinstance(v, dict) else "")
        if m:
            return int(m.group(1))
    return None


def is_human(ent):
    return any(isinstance(v, dict) and v.get("id") == "Q5" for v in _claims(ent, "P31"))


def article_text(title):
    d = http("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "prop": "extracts", "explaintext": 1, "titles": title, "redirects": 1, "format": "json"}),
        "people", **SK)
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        return str(p.get("extract") or "")
    return ""


def year_near(words, t):
    """the last year (1000-2099) the narrator said before t, else the first one after it; None in a script without one"""
    ys = [(w["s"], int(m.group(0))) for w in words for m in [re.fullmatch(r"(1\d{3}|20\d{2})", re.sub(r"\W", "", w["w"]))] if m]
    before = [y for s, y in ys if s <= t]
    return before[-1] if before else (ys[0][1] if ys else None)


def who(name, subject_keys, year, titled):
    """the Wikidata person this name is in THIS video, or (None, why)"""
    try:
        ents = wd_search(name)
    except StepError as e:
        return None, f"Wikidata did not answer ({str(e)[:80]})"
    humans = [e for e in ents if is_human(e)]
    if not humans:
        return None, "no person of that name on Wikidata"
    for ent in humans:
        born, died = _year(ent, "P569"), _year(ent, "P570")
        alive = year is None or ((born is None or born <= year - 16) and (died is None or died >= year))
        if not alive:
            continue
        title = ((ent.get("sitelinks") or {}).get("enwiki") or {}).get("title")
        need = min(2, len(subject_keys))
        relevant = False
        if title and need:
            try:
                txt = article_text(title).lower()
            except StepError:
                txt = ""
            relevant = sum(1 for k in subject_keys if k in txt) >= need
        if relevant or (titled and year is not None and born is not None):
            desc = ((ent.get("descriptions") or {}).get("en") or {}).get("value", "")
            label = ((ent.get("labels") or {}).get("en") or {}).get("value", name)
            return {"qid": ent["id"], "label": label, "desc": desc, "born": born, "died": died, "wiki": title,
                    "image": [v for v in _claims(ent, "P18") if isinstance(v, str)]}, None
    return None, "no person of that name who belongs in this video (article does not name the subject, or wrong years)"


def name_runs(words):
    """2-4 capitalised words in a row, not across a comma or full stop -> [{"name", "words", "s", "e"}]. Unlike Rona's
    subjectpool.name_runs a first name that starts a sentence counts ("Joseph Strauss was ..."): a person is named first, and
    the 2-word minimum, the stop words and the Wikidata check keep "The Golden" / "In March" out."""
    from studio import subjectpool as SP
    stop = SP.NAME_STOP | SP.MONTHS_DAYS
    out, cur = [], []

    def flush():
        if 2 <= len(cur) <= 4:
            ws = [SP._nw(words[k]["w"]) for k in cur]
            out.append({"name": " ".join(ws), "words": ws, "s": float(words[cur[0]].get("s") or 0),
                        "e": float(words[cur[-1]].get("e") or words[cur[-1]].get("s") or 0)})
        cur.clear()
    for i, w in enumerate(words):
        t = SP._nw(w.get("w"))
        t = re.sub(r"['’]s$", "", t)
        if t[:1].isupper() and t[1:2].islower() and t.lower() not in stop and not t.isupper():
            cur.append(i)
            if re.search(r"[,.;:!?)\]\"']$", str(w.get("w", "")).strip()):
                flush()
        else:
            flush()
    flush()
    return out


# ---------- the photo ----------

def file_info(titles):
    d = http("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": "|".join(titles), "prop": "imageinfo",
        "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600}), "people", **SK)
    out = []
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = _plain((md.get("LicenseShortName") or {}).get("value"))
        out.append({"title": p.get("title", ""), "license": lic, "author": _plain((md.get("Artist") or {}).get("value"))[:80],
                    "page": ii.get("descriptionurl"), "url": ii.get("thumburl") or ii.get("url"),
                    "w": int(ii.get("width") or 0), "h": int(ii.get("height") or 0), "mime": ii.get("mime", "")})
    return out


def commons_search(name):
    d = http("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "list": "search", "srsearch": f'"{name}" filetype:bitmap',
        "srnamespace": 6, "srlimit": 10}), "people", **SK)
    return [x["title"] for x in (d.get("query") or {}).get("search", [])]


def pick_photo(person, name):
    """a free photo of the person: the Wikidata image first, else a Commons file whose name holds the surname"""
    tried = []
    for titles in ([f"File:{f}" for f in person["image"][:2]], None):
        if titles is None:
            try:
                parts = [x.lower() for x in re.findall(r"[A-Za-z]{2,}", person["label"])]
                titles = [t for t in commons_search(person["label"])            # the whole name in the file's name
                          if all(x in t.lower() for x in (parts[:1] + parts[-1:]))][:8]
            except StepError:
                titles = []
        if not titles:
            continue
        try:
            infos = file_info(titles)
        except StepError:
            continue
        for f in infos:
            if not f["url"] or not f["mime"].startswith("image/") or "svg" in f["mime"]:
                continue
            if min(f["w"], f["h"]) < MIN_SIDE:
                tried.append(f"{f['title'][:50]} too small")
                continue
            if not free_licence(f["license"]):
                tried.append(f"{f['title'][:50]} {f['license'] or 'no licence'}")
                continue
            return f, None
    return None, "; ".join(tried[:3]) or "no photo on Wikidata or Commons"


def save_jpg(url, dest):
    from PIL import Image
    raw = http(url, "people", want="bytes", **SK)
    im = Image.open(io.BytesIO(raw))
    im = im.convert("RGB")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=92)
    return im.size


# ---------- the shots ----------

def shot_at(shots, t):
    for i, s in enumerate(shots):
        nxt = shots[i + 1]["start"] if i + 1 < len(shots) else 1e9
        if s["start"] - 0.05 <= t < nxt:
            return i
    return None


def usable(s):
    """a shot that shows a picture of its own. A "layout" shot does (an inset = the picture framed over a backdrop, a fine way to
    show a portrait): found in the live install, Dispatch gives many shots a layout, and Howard Carter was skipped because every
    shot within 6 s of his name counted as a card"""
    return not (s.get("kind") == "card" or s.get("card") or s.get("template") or s.get("url"))


def role_of(desc):
    """the name card's kicker: the Wikidata description, at most 3 words ("American civil engineer")"""
    w = re.sub(r"\(.*?\)|\d{3,4}\s*[-–]\s*\d{0,4}", "", desc).split(",")[0].split()
    return " ".join(w[:3]).strip().upper() if w else ""


def tags_off(plan):
    """True when Rona's photo treatments will draw NO name on a face in this video: photo treatments off, or the style's own
    templates show names (Discovery: photofx.CHARACTER "never" holds nametag and namebar - its subject tag is its name) - then
    the portrait gets the name card too"""
    import os
    fx = plan.get("photofx")
    if fx is False or os.environ.get("RONA_PHOTOFX") == "0":
        return True
    never = set(fx.get("never") or []) if isinstance(fx, dict) else set()
    try:
        from studio import photofx as PF
        never |= set((PF.CHARACTER.get(str(plan.get("theme") or "")) or {}).get("never") or ())
    except Exception:                                    # noqa: BLE001 - not readable: a name card is the safe side
        return True
    return {"nametag", "namebar"} <= never


def name_card(s, r, ws, person):
    ovs = s.setdefault("overlays", [])
    if not any(o.get("type") == "lower_third" for o in ovs if isinstance(o, dict)):
        ovs.append({"type": "lower_third", "at": round(max(0.0, r["s"] - s["start"]), 2), "at_word": ws[0],
                    "kicker": role_of(person["desc"]), "text": person["label"][:40], "dur": 3.5, "person": True})


def write_plan(path, plan, raw):
    ind = 1
    m = re.match(r"\{\s*\n( +)", raw)
    if m:
        ind = len(m.group(1))
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(plan, indent=ind, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def main(a):
    t0 = time.time()
    root = Path(a.root).resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    proj = root / "projects" / a.slug
    pp = proj / "plan.json"
    raw = pp.read_text(encoding="utf-8")
    plan = json.loads(raw)
    shots = plan.get("shots") or []
    try:
        words = json.loads((proj / "words.json").read_text(encoding="utf-8"))["words"]
    except (OSError, ValueError, KeyError):
        raise StepError("people", f"no words.json for {a.slug}: run it after the voice-over is transcribed", retry=False)
    stp = proj / "people.json"
    st = json.loads(stp.read_text(encoding="utf-8")) if stp.exists() else {"done": {}, "skipped": {}}
    runs = name_runs(words)
    subject = str(plan.get("subject") or "")
    skeys = words_of(subject)[:4]
    sub_low = subject.lower()
    seen, people, skipped = set(), [], []
    for r in runs:
        ws = r.get("words") or []
        titled = bool(ws) and ws[0].lower().rstrip(".") in TITLES
        if len(ws) < 2 or len(ws) > 4:
            continue                                     # one word: a surname said again, a place, a thing - never looked up
        name = r["name"]
        key = name.lower()
        if key in sub_low or NOT_PEOPLE.search(name) or any(key in k or k in key for k in seen):
            continue
        last, first = ws[-1].lower(), ws[0].lower().rstrip(".")
        if any(last == k.split()[-1] and (first in TITLES or first == k.split()[0] or k.split()[0].rstrip(".") in TITLES)
               for k in seen):
            continue                                     # (the same person with a title: "President Roosevelt"; never a
                                                         # brother with his own first name: Orville and Wilbur Wright)
        seen.add(key)
        if len(people) >= a.max:
            break
        if key in st["done"]:
            people.append(st["done"][key])
            continue
        if key in st["skipped"]:
            skipped.append({"name": name, "why": st["skipped"][key]})
            continue
        i = shot_at(shots, r["s"])
        if i is None:
            continue
        j = i                                            # a card or graphic where the name starts: the next shot that
        while not usable(shots[j]) and j + 1 < len(shots) and shots[j + 1]["start"] < r["e"] + 6:
            j += 1                                       # can hold a photo within ~6 s (found in V0005: Lilienthal, Langley)
        if usable(shots[j]):
            i = j
        s = shots[i]
        if not usable(s):
            st["skipped"][key] = f"its shot {s['id']} is a graphic or a card"
            skipped.append({"name": name, "why": st["skipped"][key]})
            continue
        year = year_near(words, r["s"])
        person, why = who(" ".join(ws[1:]) if titled and len(ws) > 2 else name, skeys, year, titled)
        if not person and titled:
            person, why = who(name, skeys, year, titled)
        if not person:
            log(f"[people] {name}: {why}")
            st["skipped"][key] = why
            skipped.append({"name": name, "why": why})
            stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
            continue
        photo, why = pick_photo(person, name)
        sid = str(s["id"])
        rec = {"name": name, "shot": s["id"], "qid": person["qid"], "label": person["label"], "role": person["desc"]}
        if a.dry:
            rec.update({"photo": photo and photo["title"], "licence": photo and photo["license"], "why_not": why})
            people.append(rec)
            log(f"[people] {name} -> {person['label']} ({person['desc']}), shot {sid}: "
                + (f"{photo['title']} {photo['license']}" if photo else f"name card ({why})"))
            continue
        if photo:
            dest = proj / "media" / f"shot_{sid}_person.jpg"
            try:
                w, h = save_jpg(photo["url"], dest)
            except Exception as e:                      # noqa: BLE001 - one photo failing is a name card, never a stop
                photo, why = None, f"download failed: {str(e)[:80]}"
        if photo:
            from studio import srcjson as SJ
            entry = {"platform": "wikimedia", "title": photo["title"], "url": photo["page"], "license": photo["license"],
                     "author": photo["author"] or "Wikimedia Commons", "file": f"media/{dest.name}", "from": 0, "to": 0,
                     "kind": "image", "query": name, "person": person["label"], "person_fill": True}
            SJ.merge(str(proj / "sources.json"), {sid: entry}, [str(x["id"]) for x in shots])
            s.setdefault("person_was", {"must_show": s.get("must_show"), "queries": s.get("queries"), "kind": s.get("kind")})
            s["kind"] = "image"
            # the name as SAID first: Rona's photo treatments put a name tag only on a face whose spoken name the must_show holds
            s["must_show"] = name if name.lower() in person["label"].lower() else f"{name}, {person['label']}"
            s["queries"] = [f"{person['label']} portrait"] + [q for q in (s.get("queries") or []) if q][:2]
            rec.update({"photo": photo["title"], "licence": photo["license"], "size": [w, h]})
            if tags_off(plan):
                name_card(s, r, ws, person)
                rec["card"] = True
            log(f"[people] {name} -> {person['label']} ({person['desc']}): shot {sid} shows {photo['title'][:60]} "
                f"({photo['license']})")
        else:
            name_card(s, r, ws, person)
            rec.update({"card": True, "why_no_photo": why})
            log(f"[people] {name} -> {person['label']}: no free photo ({why}) - shot {sid} gets a name card")
        write_plan(pp, plan, raw)
        raw = pp.read_text(encoding="utf-8")
        st["done"][key] = rec
        stp.write_text(json.dumps(st, indent=1), encoding="utf-8")
        people.append(rec)
    photos = sum(1 for p in people if p.get("photo"))
    cards = sum(1 for p in people if p.get("card"))
    log(f"[people] done in {(time.time() - t0) / 60:.1f} min: {len(people)} person(s), {photos} photo(s), "
        f"{cards} name card(s), {len(skipped)} name(s) skipped")
    return {"slug": a.slug, "people": people, "skipped": skipped, "photos": photos, "dry": bool(a.dry)}


def person_shots(proj):
    """the shots the people step gave a real person's photo: the review's redo and the archive step leave them alone (the
    reviewer reads the line, not the name: V0005's Orville Wright portrait was a "hard miss" for a line about his machine)"""
    try:
        st = json.loads((Path(proj) / "people.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {str(p["shot"]) for p in (st.get("done") or {}).values() if isinstance(p, dict) and p.get("photo")}


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--root", required=True, help="Rona's root ($WORK/rona)")
    ap.add_argument("--max", type=int, default=MAX_PEOPLE, help="the most people shown")
    ap.add_argument("--dry", action="store_true", help="only say who and which photo, change nothing")
    return main(ap.parse_args())


if __name__ == "__main__":
    main_wrap(cli)
