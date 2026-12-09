# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""MEMBERSHIP ENDING - a member who CANCELLED their Rona membership on Skool is told by their own Claude (the owner,
2026-12-01: "so they know"): when their paid month ends, the membership ends and the banner says so (a notice only - the open source build keeps running) - the licence goes
with the membership. To keep it, they keep the membership active on Skool. (An email goes out separately; this is the lasting
channel, for every future cancellation too.)

  python -m studio.membership        what Claude sees when this PC's member is on the list (else one line: nothing to tell)
  python -m studio.membership told   Claude told them: later conversations on this PC get one short line instead of the block
  python -m studio.membership kept   they say they ALREADY kept their membership: the note and the banner go away on this PC

The list: library/membership.json {"v": 1, "at": "<YYYY-MM-DD>", "ending": ["member:<hash>", ...]}, shipped with the updates. The
owner fills it from his Skool export (the "cancelling" tab: members who cancelled but are still inside their paid month) with his
own tool and pushes it. Member HASHES only (rona_license.member_hash: "member:" + sha256 of the licence's address, the lines of
licenses/revoked.txt) - the file never holds an address. A member who kept their membership is not in the owner's NEXT list: the
note clears once that list arrives - an ordinary update never clears it (the list changes only when the owner refreshes it); a
list older than FRESH_DAYS says nothing (every paid month in it has ended).
Told / kept (2026-12-01 review: the block came back in every new conversation for up to FRESH_DAYS, and "it clears by itself with
the next update" was not true): this PC's own mark, projects/.membership.json (git-ignored, never sent), made for this member AND
this list - told = one short line for Claude instead of the block, kept = nothing for Claude and no banner. Each holds for its own
list, and for QUIET_DAYS whatever the list (the owner may refresh it often - never told more than once a week); after that a newer
list that still names them brings the block back once.

Where Claude sees it: the top of `python -m app.status list` and `app.status show <slug>`, and `python -m studio.preflight` (first
contact / setup). The member sees it too: a small banner on HOME and in the Editor window (GET /api/membership -> {"ending": bool},
app/membership_api.py + app/static/membership.js - its x hides it for the day).
ending() is False for the owner's own addresses (rona_license.OWNER / OWNER_MEMBERS) and on ANY problem - no licence, a missing,
broken or oversized file: never a crash, never slow (an empty list never even reads the licence).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime as dt, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.environ.get("RONA_MEMBERSHIP_FILE") or os.path.join(ROOT, "library", "membership.json")    # (the env vars and a
MARK = os.environ.get("RONA_MEMBERSHIP_MARK") or os.path.join(ROOT, "projects", ".membership.json")   # self-test: temp files)
SKOOL = "https://github.com/xazansth/Rona"
FRESH_DAYS = 35            # a cancelling member's paid month ends within ~31 days of the export: an older list says nothing
MAX_BYTES = 1_000_000      # a list of hashes (~40 bytes each): a bigger file is not the owner's list - never read
MARK_BYTES = 65_536        # this PC's mark is a few lines: a bigger file is not ours - never read
QUIET_DAYS = 7             # told / kept quiet the note for their own list - and for this many days whatever the list
BAR = "=" * 72


def _fresh(at, today=None):
    """is the list young enough to say something? (undated - a list made by hand - counts; a date ahead of this PC's clock too)"""
    try:
        d = dt.date.fromisoformat(str(at).strip()[:10])
    except (TypeError, ValueError):
        return True
    return ((today or dt.date.today()) - d).days <= FRESH_DAYS


def _read(path=None, today=None):
    """library/membership.json -> (the set of "member:<hash>" lines of its "ending" list, its "at" as written) - (set(), "") when
    it is missing, broken, oversized, stale or of any other shape"""
    try:
        p = path or FILE
        if os.path.getsize(p) > MAX_BYTES:
            return set(), ""
        with open(p, encoding="utf-8-sig") as f:
            d = json.load(f)
        if not isinstance(d, dict) or not isinstance(d.get("ending"), list) or not _fresh(d.get("at"), today):
            return set(), ""
        return ({h.strip().lower() for h in d["ending"] if isinstance(h, str) and h.strip().lower().startswith("member:")},
                str(d.get("at") or "").strip())
    except Exception:                                       # noqa: BLE001 - a notice never breaks anything
        return set(), ""


def _payload():
    """this PC's licence payload (rona_license.check: rona-license.key - genuine, not expired, not revoked); None without one"""
    try:
        import rona_license as YL
        p = YL.check()
        return p if isinstance(p, dict) else None
    except Exception:                                       # noqa: BLE001 - no licence / not valid: no notice
        return None


def _owner(p):
    """one of the owner's own addresses (his licence, his other accounts - hashes only)"""
    import rona_license as YL
    return p.get("member") == YL.OWNER or YL.member_hash(p) in YL.OWNER_MEMBERS


def _ids(mh, hs, at):
    """(this list's id, this member's id) for the mark - short hashes, neither holds the member's own hash: a mark made for one
    list never quiets another (after QUIET_DAYS), one made for one member never quiets another member"""
    return (hashlib.sha256("|".join(["rona-membership-list", at] + sorted(hs)).encode()).hexdigest()[:16],
            hashlib.sha256(("rona-membership-who|" + mh).encode()).hexdigest()[:16])


def _mark():
    """this PC's mark (MARK): {"told": {"list": <list id>, "who": <member id>, "on": <date>}, "kept": {...}} (_ids) - {} when there
    is none or on any problem"""
    try:
        if os.path.getsize(MARK) > MARK_BYTES:
            return {}
        with open(MARK, encoding="utf-8-sig") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:                                       # noqa: BLE001 - no mark / a broken one = nothing noted
        return {}


def _quiet(v, ids, today=None):
    """a told / kept mark that still holds: this member's (ids[1]), made for this list (ids[0]) - or in the last QUIET_DAYS days,
    whatever the list"""
    if not isinstance(v, dict) or v.get("who") != ids[1]:
        return False
    if v.get("list") == ids[0]:
        return True
    try:
        return 0 <= ((today or dt.date.today()) - dt.date.fromisoformat(str(v.get("on") or "")[:10])).days < QUIET_DAYS
    except (TypeError, ValueError):
        return False


def _status(payload=None):
    """(state, (this list's id, this member's id), the mark) - state "" = nothing to tell (not on the list, the owner's own
    address, no licence, any problem), "ending" = on the list and not told yet on this PC, "told" = Claude told them, "kept" =
    they said they kept their membership (each: for this list, or in the last QUIET_DAYS days)"""
    try:
        hs, at = _read()
        if not hs:
            return "", (), {}
        p = payload if payload is not None else _payload()
        if not isinstance(p, dict) or not str(p.get("member") or "").strip() or _owner(p):
            return "", (), {}
        import rona_license as YL
        mh = YL.member_hash(p)
        if mh not in hs:
            return "", (), {}
        ids, m = _ids(mh, hs, at), _mark()
        for st in ("kept", "told"):
            if _quiet(m.get(st), ids):
                return st, ids, m
        return "ending", ids, m
    except Exception:                                       # noqa: BLE001
        return "", (), {}


def state(payload=None):
    """"" | "ending" | "told" | "kept" for this PC's licence member (payload: that licence payload instead) - see _status()"""
    return _status(payload)[0]


def ending(payload=None):
    """True when this PC's licence member (payload: that licence payload instead of this PC's own) is on the list of cancelled
    memberships and did not say they kept it (told or not: the page's banner shows) - never for the owner's own addresses; False
    on any problem"""
    return state(payload) in ("ending", "told")


def _lines(st, m):
    if st == "told":
        on = str((m.get("told") or {}).get("on") or "")[:10]
        return ["MEMBERSHIP ENDING (this member cancelled their Rona membership on Skool - Rona Studio stops when their paid "
                "month ends): they were told" + (" on " + on if on else "") + " - do not tell them again. If they say they "
                "ALREADY kept their membership (renewed or re-joined on Skool), thank them and run python -m studio.membership kept"]
    if st != "ending":
        return []
    return [BAR,
            "MEMBERSHIP ENDING: this member cancelled their Rona membership on Skool. When their paid month ends, the "
            "membership ends and Rona Studio stops on this PC (the licence goes with the membership).",
            "  Tell them ONCE, in plain words and in their language, at the start of your next reply - kindly, no pressure, never "
            "argue: to keep Rona Studio, they keep the membership active on Skool (" + SKOOL + " -> their membership settings) "
            "before the month ends; their videos, styles and settings stay on their PC either way. Then "
            "run python -m studio.membership told (later conversations on this PC get one short line instead of this block).",
            "  If they say they ALREADY kept it (renewed or re-joined on Skool): thank them and "
            "run python -m studio.membership kept - this note and the banner go away on this PC at once. Never promise that an "
            "update clears it: only Rona's next membership list does (a newer one that still names them brings this note back, "
            "at most once a week). Then carry on with what they asked (this note never stops or delays any work).",
            BAR]


def lines(payload=None):
    """what Claude sees: the MEMBERSHIP ENDING block (on the list, not told yet), one short line (told), [] (nothing to tell,
    kept - the rules of _status())"""
    st, _ids_, m = _status(payload)
    return _lines(st, m)


def note(what, payload=None):
    """python -m studio.membership told | kept -> (exit code, the line to print): this PC's mark for this member on this list"""
    st, ids, m = _status(payload)
    if not st:
        return 0, ("MEMBERSHIP: nothing to note - this PC's member is not on the list of cancelled memberships "
                   "(library/membership.json)")
    if what == "told" and st == "kept":
        return 0, "MEMBERSHIP: nothing to note - they already said they kept their membership (Claude and the page show nothing)"
    m = dict(m, v=1)
    m[what] = {"list": ids[0], "who": ids[1], "on": dt.date.today().isoformat()}
    try:
        os.makedirs(os.path.dirname(MARK), exist_ok=True)
        tmp = MARK + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=1)
        os.replace(tmp, MARK)
    except OSError as e:
        return 1, (f"MEMBERSHIP: could not note it on this PC ({type(e).__name__}: the mark file projects/.membership.json cannot "
                   "be written) - nothing else changed")
    if what == "told":
        return 0, ("MEMBERSHIP: noted - they were told. Later conversations on this PC get one short line instead of the block (a "
                   f"newer membership list that still names them {QUIET_DAYS} days or more from now brings it back once); the "
                   "banner on HOME stays - its x hides it for the day.")
    return 0, ("MEMBERSHIP: noted - they kept their membership: the note and the banner are gone on this PC. A newer membership "
               f"list from Rona that still names them {QUIET_DAYS} days or more from now brings the note back once.")


def main(argv=None):
    """python -m studio.membership [told | kept] -> its exit code (an odd word: the usage, 2)"""
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0].strip().lower() if a else ""
    if cmd in ("told", "kept"):
        code, line = note(cmd)
        print(line)
        return code
    if cmd:
        print("usage: python -m studio.membership [told | kept]")
        return 2
    st, _ids_, m = _status()
    print("\n".join(_lines(st, m)) or (
        "MEMBERSHIP: nothing to tell - this member said they kept their membership (noted on this PC)" if st == "kept" else
        "MEMBERSHIP: nothing to tell - this PC's member is not on the list of cancelled memberships (library/membership.json)"))
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # (every console tool: a title the console cannot show never stops a print)
    raise SystemExit(main())
