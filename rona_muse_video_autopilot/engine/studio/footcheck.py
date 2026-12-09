# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Footage check for a top-list script, BEFORE the voice-over (test 6, 2026-11-02: 5 of 13 expedition yachts had almost no films
online - Turmoil, Latitude, Dirona, Northabout, Arctic P - so the fetch found nothing and fill reused 137 of 222 shots).

One YouTube search per entry (all of YouTube, the shared YouTube lock, >= 4 s apart) and a count of the films that name it:
    GOOD    >= 4 real films from >= 2 channels
    THIN    2-3 real films, or all from one channel (one tour = the same rooms on every shot)
    DESERT  0-1 real film (talk / review uploads only count apart: they are presenters, not footage)
A real film = over 60 s, not a Short, its title names the entry (the first 2 words of its name), not a reviewer's / vlogger's upload.
Swap every DESERT entry (and THIN ones when the list has better candidates) before the voice-over is recorded.

    python -m studio.footcheck <script.txt | slug> [--limit 20]
    -> prints a table + writes <script>.footage.md; exit code 1 when an entry is a DESERT"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse, os, re, sys, time

GOOD_FILMS, GOOD_CHANNELS, THIN_FILMS = 4, 2, 2
GAP = 4.0                                                           # seconds between two searches (YouTube etiquette)


# the kinds of thing a top list counts, and the title words that say a film shows one (a bare "Turmoil", "Latitude", "Legend",
# "Octopus" matched songs, games and animals: the first run of this check called all 13 yachts of test 6 GOOD)
FAMILY = {"yacht": "yacht|yachts|superyacht|boat|ship|vessel|explorer|trawler|expedition|sail|sailing|cruise",
          "boat": "boat|boats|yacht|ship|vessel|trawler|sail|sailing|fishing|cruiser",
          "ship": "ship|ships|vessel|boat|navy|cruise|liner|cargo|tanker|carrier|warship",
          "car": "car|cars|drive|driving|test drive|supercar|engine|road",
          "truck": "truck|trucks|hauling|semi|rig|pickup",
          "plane": "plane|planes|aircraft|jet|flight|landing|takeoff|airliner|cockpit",
          "aircraft": "aircraft|plane|jet|flight|landing|takeoff|fighter|airshow",
          "train": "train|trains|railway|locomotive|rail",
          "tank": "tank|tanks|armour|armor|army",
          "submarine": "submarine|sub|navy|dive",
          "building": "building|tower|skyscraper|construction|architecture",
          "bridge": "bridge|bridges|construction|span",
          "phone": "phone|smartphone|unboxing|hands-on"}


def noun_of(text):
    """the kind of thing the list counts, from the script's words ("" = none stands out)"""
    import collections
    from studio.subjectpool import _NOUNS
    c = collections.Counter(w.rstrip("s") for w in re.findall(r"[a-z]+", (text or "").lower()) if w.rstrip("s") in _NOUNS)
    return c.most_common(1)[0][0] if c else ""


def keys_of(name):
    """the words a title must hold to name the entry: its first 2 words ("La Datcha SeaXplorer 77" -> la, datcha)"""
    return [w.lower() for w in re.split(r"[^\w]+", name) if w][:2]


def names_it(title, keys, noun="", model=False):
    """the title names the entry and, unless the name holds a model number ("Arksen 85"), a word of the list's kind (a yacht /
    boat / vessel ...): "Polar Bound" alone matched a racehorse and a book-trimming machine"""
    t = re.sub(r"[^\w]+", " ", (title or "").lower())
    if not all(re.search(rf"\b{re.escape(k)}\b", t) for k in keys):
        return False
    return model or not noun or bool(re.search(rf"\b({FAMILY.get(noun, noun)})\b", t))


def _model(name):
    return any(c.isdigit() for c in name)


def query_of(name, noun):
    return name if _model(name) or not noun else f"{name} {noun}"


# another channel's explainer / essay: its title asks or sells ("Japan's Flexible Solar Film - What's the Catch?", "... Could
# Change Everything", "... Replaced Solar Panels Forever") - never footage for us (the reference-channel rule), so it is no film:
# the perovskite check counted 4 of them as GOOD footage of "Japan flexible solar"
_ESSAY_T = re.compile(r"\?|\b(could|forever|why|explained|breakthrough|change[sd]? everything|replace[sd]?|kills?|the catch|"
                      r"game.?changer|revolution\w*|insane|shocking|secret|truth|nobody|you need|here'?s)\b", re.I)


def judge(name, hits, noun=""):
    """-> dict(name, verdict, films, channels, talk, top) from one search's flat hits"""
    from studio.review import _PRESENTER_T
    keys = keys_of(name)
    films, talk = [], []
    for e in hits:
        if not names_it(e.get("title"), keys, noun, _model(name)) or "/shorts/" in (e.get("url") or ""):
            continue
        if not 60 <= (e.get("duration") or 0) <= 3600:
            continue
        title = e.get("title") or ""
        (talk if _PRESENTER_T.search(title) or _ESSAY_T.search(title) else films).append(e)
    chans = {e.get("channel") or e.get("uploader") or e.get("channel_id") or "?" for e in films}
    if len(films) >= GOOD_FILMS and len(chans) >= GOOD_CHANNELS:
        v = "GOOD"
    elif len(films) >= THIN_FILMS:
        v = "THIN"
    else:
        v = "DESERT"
    return {"name": name, "verdict": v, "films": len(films), "channels": len(chans), "talk": len(talk),
            "top": [e.get("title") for e in films[:3]]}


def _script_of(arg):
    p = arg if os.path.isfile(arg) else os.path.join("projects", arg, "script.txt")
    if not os.path.isfile(p):
        sys.exit(f"[footcheck] no script: {arg} (a script file, or a project with script.txt)")
    return p, open(p, encoding="utf-8").read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("script")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--names", help='any script (not a top list): its key subjects, "Sekisui perovskite, Tsutomu Miyasaka, ..."')
    ap.add_argument("--noun", help="the kind of thing the names are (a one-word name must come with it in a title)")
    a = ap.parse_args(argv)
    from studio.plan_gemini import script_entries, named_entries
    from studio.fetch import _yt_search
    from studio.ytlock import YtLock
    path, text = _script_of(a.script)
    if a.names:
        ents = [(i + 1, n.strip()) for i, n in enumerate(a.names.split(",")) if n.strip()]
        noun = a.noun or ""
    else:
        ents = named_entries(script_entries(text))                  # the planner's list mode reads the same entries
        if not ents:
            sys.exit("[footcheck] not a top list (fewer than 3 'Number <n>.' entries, or most of them name no item - a countdown "
                     'of tips / rules): name its key subjects with --names "A, B, C"')
        noun = a.noun or noun_of(text)
    print(f"[footcheck] {len(ents)} entries" + (f" ({noun}s)" if noun else "") +
          f", one YouTube search each (~{int(len(ents) * (GAP + 3))} s)", flush=True)
    rows = []
    for k, (n, name) in enumerate(ents):
        if k:
            time.sleep(GAP)
        try:
            with YtLock():
                hits = _yt_search(query_of(name, noun), limit=a.limit, cc=False)
        except Exception as ex:                                     # a block / no internet: say so, never guess GOOD
            print(f"[footcheck] search failed for {name!r}: {str(ex)[:120]} - stopping (try again later)")
            break
        r = judge(name, hits, noun); r["n"] = n; rows.append(r)
        print(f"  #{n:<3} {r['verdict']:<6} {name:<32} {r['films']} films / {r['channels']} channels"
              + (f" (+{r['talk']} presenter / essay uploads)" if r["talk"] else ""), flush=True)
    bad = [r for r in rows if r["verdict"] == "DESERT"]
    thin = [r for r in rows if r["verdict"] == "THIN"]
    md = ["# Footage check", "", f"script: {path}", "", "| # | entry | verdict | films | channels | presenters | first films |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r['n']} | {r['name']} | {r['verdict']} | {r['films']} | {r['channels']} | {r['talk']} | "
           + "; ".join(t.replace("|", "/") for t in r["top"] if t) + " |" for r in rows]
    if bad or thin:
        md += ["", "Swap before the voice-over: " + ", ".join(r["name"] for r in bad + thin)
               + " - pick entries with real films online (builders' launches, sea trials, owners' tours), or the video's footage "
                 "will be the same few clips again and again."]
    out = os.path.splitext(path)[0] + ".footage.md"
    open(out, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"[footcheck] {len(rows) - len(bad) - len(thin)} good, {len(thin)} thin, {len(bad)} desert -> {out}")
    if bad:
        print("[footcheck] SWAP: " + ", ".join(r["name"] for r in bad) + " (no real films online)")
    return 1 if bad else 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
