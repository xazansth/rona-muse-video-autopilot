# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""What's new since this member last looked (library/whatsnew.json is updated with every release; seen ids in .whatsnew_seen).

  python -m studio.whatsnew          the LATEST new entry only (Claude explains it in plain words after every update)
  python -m studio.whatsnew --new    every entry not seen yet
  python -m studio.whatsnew --all    everything
  python -m studio.whatsnew --seen   mark all as seen (the page does this when the member closes the popup)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "library", "whatsnew.json")
SEEN = os.path.join(ROOT, ".whatsnew_seen")


def entries():
    try:
        return json.load(open(SRC, encoding="utf-8"))
    except Exception:
        return []


def seen():
    try:
        return set(json.load(open(SEEN)))
    except Exception:
        return set()


def unseen():
    s = seen()
    return [e for e in entries() if e["id"] not in s]


SHOW = 1    # the popup and the console show the newest unseen entry only (2026-11-03: a new member got all 84 at once - too much;
            # the file keeps major releases on top, so this is the latest major update). Closing it marks everything seen.
MAJOR = re.compile(r"V\d+( update)?:")    # a major release's title ("V7: ...", "V6 update: ..."; a "V5.1: ..." point release is none)


def latest(n=SHOW):
    """the newest unseen entries: the newest unseen MAJOR release first, then the file's order. The major releases sit on top
    of library/whatsnew.json oldest first (V5, V6, the V6 update, V7 ...): a new install, or a member who never closed an older
    one's popup, sees the newest major release - never an old one that hides it for good once closed (2026-12-08, V7)"""
    s, run = seen(), []
    for e in entries():                              # the leading run of major releases (old "V3..." entries sit at the bottom)
        if not MAJOR.match(str(e.get("title", ""))):
            break
        run.append(e)
    top = [e for e in run if e["id"] not in s][-1:]
    return (top + [e for e in unseen() if e not in top])[:n]


def mark_seen():
    json.dump(sorted({e["id"] for e in entries()} | seen()), open(SEEN, "w"))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if "--seen" in a:
        mark_seen(); print("marked as seen"); sys.exit()
    rows = entries() if "--all" in a else unseen() if "--new" in a else latest()

    def _next():                                     # (2026-11-30) after an update: one question with something never used
        if "--all" in a or "--new" in a:
            return
        try:
            from studio import suggest as _SG
            _ln = _SG.block("update_done")
            if _ln:
                print()
                for _l in _ln:
                    print(_l)
        except Exception:                            # noqa: BLE001 - a suggestion never stops this
            pass

    if not rows:
        print("nothing new since your last look"); _next(); sys.exit()
    more = len(unseen()) - len(rows)
    for e in rows:
        print(f"\n== {e['title']}  ({e['date']})")
        for it in e["items"]:
            print("  -", it)
        if e.get("try"):
            print("  TRY:", e["try"])
    if more > 0 and "--all" not in a and "--new" not in a:
        print(f"\n({more} older update(s) not shown - python -m studio.whatsnew --new lists them)")
    _next()
