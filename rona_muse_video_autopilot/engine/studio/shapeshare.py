# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""RI3 M2a - THE SHARED SCENE MEMORY'S DATA, no network: what this PC would send one day, and how what it would receive is read.
M2a itself never sends or fetches; M2b (the client below) does, behind scenemem's SHARE_UNLOCKED (ON since 2026-11-26) and the
member's switches; M2c: the community Worker's routes (deployed 2026-11-26 - rona-lib, behind the check-in Worker's /lib forward).

  - build_enums(): the ONE list both sides check rows against, GENERATED from the code (topics.KEYS, linekinds.KINDS, the scenes'
    beats / item kinds / FORMS) - never typed by hand; enums_json_text() is the Worker's own copy (M2c) and a selftest diffs them.
  - clean_cell(row): the strict row - exactly {t, k, s, kp, rp, rm}: a topic of topics.KEYS (or "*", a roll-up); a line kind in
    its canonical form ("plain", or linekinds' kinds sorted, unique, "+"-joined); a shape of 6 parts - its beat, then 1-6 item kinds
    of THAT beat with each form part from its list or "?" ("map" only behind a place), or "beat|?|?|?|?|?" (the beat's roll-up);
    three integers 0..10^6 (never a bool); at most 256 bytes of compact JSON. Anything else -> None (a row is never repaired).
  - clean_shared_cell(row): a row of the published table - the same keys and enums, kp / rp / rm SHARES: multiples of 5, 0..100.
  - month_rows(): counts.json's "weeks" ONLY (never "closed", pending.json or state.json) summed into monthly cumulative rows - a
    week belongs to the month of its Thursday (ISO 8601's own rule, as the weeks are) -, the current and the previous UTC month
    only, recomputed every time (an idempotent resend, never a delta). A cell under FLOOR_SCENES scenes never leaves as it is: it
    is rolled up (its shape -> "beat|?|?|?|?|?", then its topic -> "*") and withheld when even that stays under the floor; a cell
    that is not clean even rolled up is dropped. The floor is a MINIMUM-EVIDENCE rule per send, not anonymity from the server: a
    month's rows are tied to the licence in the signed headers, and two sends can be differenced - the anonymity of what is
    PUBLISHED is the Worker's 5-licence / 20-scene rule, and the Worker must REPLACE a licence's whole month on each send (M2c), so
    a roll-up row a later send no longer holds never lingers beside its cell's own row.
  - month_totals(): each month's RAW total (every scene of its weeks, before the floor and the roll-ups) - it only grows within a
    month (the 26-week prune never reaches the current or previous month), so it is what monotonic_ok compares, never the rows' sum
    (a cell leaving a roll-up for its own row can make the rows' sum drop). It can still drop when a release removes an enum value
    (clean_counts then drops its cells) or while counts.json cannot be read (counts() reads as empty): that month is then refused
    until its total regrows - and M2b must treat an empty month_rows / month_totals as "send nothing", never as "replace the month
    with nothing".
  - pack(rows): the over-cap rule - the biggest totals first (then by cell), whole rows only, one row a cell, at most 200 rows and
    16 KB of body.
  - share state: share.json in the memory's folder - never state.json (a bad write there would switch the memory off) nor
    counts.json: {v, first_told, last_send, sent: {month: {digest, scenes}}, fetched, err} - epochs, recent months, digests, raw
    totals and an error's TYPE from a fixed list (never a server's text); a damaged, too big or too deep file is set aside as
    share.json.bad. monotonic_ok(): while that record exists a month is never sent with a smaller raw total than it was (a
    damaged counts file would otherwise overwrite a true total on the server); `scenemem forget` deletes the record with the rest
    - what was already sent stays on the community server (anonymous per-licence counts; there is no delete route yet).
  - The switches: M2a reads nothing while the memory is off; M2b checks SHARE_UNLOCKED, the member's share_shapes setting and the
    community share before it calls any of this.
  - M2b (the client, ON since 2026-11-26 - scenemem.SHARE_UNLOCKED; before it a tester's RONA_SCENEMEM_SHARE_UNLOCK=1): sharing_on() - the memory on,
    the unlock, the member's switches (smartlib's settings.json share_shapes and share: on only when missing or exactly true; FAIL
    CLOSED), told about SHARING by its own line (told_share_at - M2b-2; the memory's "on this PC" line never covers sharing), 24 h
    since -; send() - a round a day and a try a RETRY_S, the newest month first, each month's packed rows unless empty (an empty
    send would ERASE the month), unchanged (its digest) or smaller (its raw total), counted only on the server's ok; fetch() - the
    published table, every cell through clean_shared_cell, into shared.json (compact); shared_table() - read back clean, nothing
    while the member's switch is off; publish() - the Worker's rules in Python (the local store's answer). Errors are kept as
    their type, never raised. The Worker's client never follows a redirect and caps its answers. Nothing calls it yet (M2b-2).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime, functools, hashlib, itertools, json, math, os, re, time

V = 1
FLOOR_SCENES = 3                 # a cell under this many scenes (kept + replaced + removed) never leaves this PC as it is
ROWS_MAX, BODY_BYTES, ROW_BYTES = 200, 16 * 1024, 256
CAP = 10 ** 6
ANY, ROLL = "*", "?"             # a roll-up's topic; a roll-up's part (and shape()'s own "unknown")
KEYS = ("t", "k", "s", "kp", "rp", "rm")
SHARE, SHARED = "share.json", "shared.json"
MONTHS_SENT = 2                  # the current and the previous UTC month - never an older one
STATE_MAX = 64 * 1024            # share.json bigger than this is damaged (set aside, never read whole)
MONTHS_KEPT = 12                 # share.json keeps a month's record this long at most (a month far off is junk)
ERRS = frozenset({"Refused", "Limited", "NotTaken", "FilesOff", "URLError", "HTTPError", "TimeoutError", "SSLError",
                  "ConnectionError", "ValueError", "LicenseError", "OSError", "RuntimeError"})   # (an error's TYPE - nothing else)
_MONTH = re.compile(r"[0-9]{4}-(?:0[1-9]|1[0-2])")
_HEX32 = re.compile(r"[0-9a-f]{32}")
_BAD = object()


def build_enums():
    """the ONE list both sides check a row against - generated from the code objects, never typed by hand -> a plain dict"""
    from studio import linekinds as LK, scenes as SC, topics as TP
    ks = sorted(LK.KINDS)
    kinds = ["plain"] + sorted("+".join(c) for n in range(1, len(ks) + 1) for c in itertools.combinations(ks, n))
    items = dict(SC.ITEMS, **SC.PLACE_ITEMS, **SC.LIST_ITEMS, **SC.TIMELINE_ITEMS, **SC.VERSUS_ITEMS,   # (RI3 R2a .. R2d: a
                 **SC.EXPLAIN_ITEMS)
    #                                                                                     list's row, a versus's two sides, a timeline's
    #                                                                                     event too)
    beats = list(SC._SHAPE_BEATS)
    map_beat = sorted({d.get("beat") for d in SC.PLACE_ITEMS.values()})   # (the place items' own beat - the map's only beat)
    return {"v": V, "topics": list(TP.KEYS), "any_topic": ANY, "roll": ROLL, "kinds": kinds, "beats": beats,
            "items": {b: [k for k, d in items.items() if d.get("beat") == b] for b in beats},
            "layout": list(SC.FORMS["layout"]), "entrance": list(SC.FORMS["entrance"]), "camera": list(SC.FORMS["camera"]),
            "backdrop": list(SC._shape_enum("backdrop")), "map_beat": map_beat[0] if len(map_beat) == 1 else None,
            "items_max": int(SC.LIMITS["items"][1]),
            "cap": CAP, "share_step": 5, "rows_max": ROWS_MAX, "body_bytes": BODY_BYTES, "row_bytes": ROW_BYTES}


def enums_json_text():
    """build_enums() as its canonical text (sorted keys, ASCII, one trailing newline) - the Worker's copy is this text"""
    return json.dumps(build_enums(), sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def enums_js_text():
    """the community Worker's enums.js (M2c - owner/communitylib on the board repo): enums_json_text() as an ES module. Generated,
    never typed: the selftest diffs the Worker's copy when the board repo sits beside the studio"""
    return ("// GENERATED from the studio (studio/shapeshare.py: enums_js_text) - never edit by hand: the studio's shapeshare selftest "
            "diffs\n// this file against its own enums. RI3 M2c - the shared scene memory's lists (topics, line kinds, beats, items, "
            "forms, caps).\nexport const ENUMS = " + enums_json_text().rstrip("\n") + ";\n")


@functools.lru_cache(maxsize=1)
def _sets():
    e = build_enums()
    return {"topics": frozenset(e["topics"]) | {ANY}, "kinds": frozenset(e["kinds"]), "beats": frozenset(e["beats"]),
            "items": {b: frozenset(v) for b, v in e["items"].items()},
            "forms": tuple(frozenset(e[k]) for k in ("layout", "entrance", "camera", "backdrop")), "items_max": e["items_max"],
            "map_beat": e["map_beat"]}


def _compact(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True)


def _shape_ok(s, st):
    if not (type(s) is str and s.isascii()):              # (exactly a str: no subclass with its own == / hash)
        return False
    p = s.split("|")
    if len(p) != 6 or p[0] not in st["beats"]:
        return False
    if p[1] == ROLL:
        return all(x == ROLL for x in p[2:])              # (the beat's roll-up: every other part "?")
    its = p[1].split("+")
    if not (1 <= len(its) <= st["items_max"] and all(i in st["items"].get(p[0], ()) for i in its)):
        return False
    return all(x == ROLL or x in opts for x, opts in zip(p[2:], st["forms"])) and (p[5] != "map" or p[0] == st["map_beat"])


def _row(row, num_ok):
    try:
        if not (isinstance(row, dict) and len(row) == len(KEYS) and set(row) == set(KEYS)):
            return None
        st = _sets()
        t, k, s = row["t"], row["k"], row["s"]
        if not (type(t) is str and t in st["topics"] and type(k) is str and k in st["kinds"] and _shape_ok(s, st)):
            return None
        n = [row["kp"], row["rp"], row["rm"]]
        if not all(type(x) is int and num_ok(x) for x in n):   # (exactly an int: never a bool, an IntEnum or a float)
            return None
        out = {"t": t, "k": k, "s": s, "kp": n[0], "rp": n[1], "rm": n[2]}
        return out if len(_compact(out).encode("utf-8")) <= ROW_BYTES else None
    except Exception:                                    # noqa: BLE001 - (a row of no form: none)
        return None


def clean_cell(row):
    """a row as it is SENT (and as the receiver takes it) -> the row (exactly its keys, its own values) or None - never repaired"""
    return _row(row, lambda x: 0 <= x <= CAP)


def clean_shared_cell(row):
    """a row of the PUBLISHED table -> the row, its kp / rp / rm shares (multiples of 5, 0..100), or None"""
    return _row(row, lambda x: 0 <= x <= 100 and x % 5 == 0)


def month_of_week(wk):
    """an ISO week 'YYYY-Www' -> the month 'YYYY-MM' of its Thursday (ISO 8601's rule: a week is in the year of its Thursday), or
    None (no such week)"""
    from studio import scenemem as SM
    d = SM._week_start(wk)
    return (d + datetime.timedelta(days=3)).strftime("%Y-%m") if d else None


def months(now=None):
    """the months that may be sent at `now` (an epoch - time.time() when none): the current UTC month and the MONTHS_SENT - 1
    before it, newest first"""
    d = datetime.datetime.fromtimestamp(time.time() if now is None else float(now), datetime.timezone.utc).date().replace(day=1)
    out = []
    for _ in range(MONTHS_SENT):
        out.append(d.strftime("%Y-%m"))
        d = (d - datetime.timedelta(days=1)).replace(day=1)
    return tuple(out)


def weeks_for_share():
    """counts.json's "weeks" only, read back clean and pruned (scenemem.counts) - never its "closed" keys, pending.json or
    state.json; {} while the memory is off (nothing read then)"""
    from studio import scenemem as SM
    if not SM.on():
        return {}
    w = (SM.counts() or {}).get("weeks")
    return {wk: dict(cells) for wk, cells in w.items() if isinstance(cells, dict)} if isinstance(w, dict) else {}


def _add(a, n):
    for i in range(3):
        a[i] = min(CAP, a[i] + int(n[i]))


def _roll(s):
    b = s.split("|", 1)[0] if isinstance(s, str) else None
    return b + "|?|?|?|?|?" if b in _sets()["beats"] else None


def rolled(fine):
    """{(topic, kind, shape): [kept, replaced, removed]} -> the rows that may leave: a cell of FLOOR_SCENES+ scenes as it is; under
    it, rolled into its beat's roll-up (the same topic and kind), then into topic "*"; still under: withheld. Disjoint: a scene is
    in one row only. Sorted: the biggest total first, then by cell"""
    sent, cur = {}, {k: list(v) for k, v in fine.items()}
    for level in range(3):
        nxt = {}
        for (t, k, s), n in sorted(cur.items()):
            if sum(n) <= 0:
                continue
            if sum(n) >= FLOOR_SCENES and clean_cell({"t": t, "k": k, "s": s, "kp": n[0], "rp": n[1], "rm": n[2]}):
                _add(sent.setdefault((t, k, s), [0, 0, 0]), n)
                continue
            up = (t, k, _roll(s)) if level == 0 else (ANY, k, s) if level == 1 else None
            if up and up[2]:
                _add(nxt.setdefault(up, [0, 0, 0]), n)
        cur = nxt
    rows = [clean_cell({"t": t, "k": k, "s": s, "kp": n[0], "rp": n[1], "rm": n[2]}) for (t, k, s), n in sent.items()]
    return sorted((r for r in rows if r), key=lambda r: (-(r["kp"] + r["rp"] + r["rm"]), r["t"], r["k"], r["s"]))


def month_sums(now=None):
    """each sendable month's cells -> {month: {(topic, kind, shape): [kept, replaced, removed]}} for the current and the previous
    UTC month: summed again from counts' weeks every time - never a delta"""
    want = months(now)
    sums = {m: {} for m in want}
    for wk, cells in weeks_for_share().items():
        m = month_of_week(wk)
        if m not in sums:
            continue
        for cell, c in cells.items():
            q = cell.split("|", 2) if isinstance(cell, str) else []
            if len(q) != 3 or not isinstance(c, dict):
                continue
            _add(sums[m].setdefault(tuple(q), [0, 0, 0]), [c.get("kept", 0), c.get("replaced", 0), c.get("removed", 0)])
    return sums


def month_rows(now=None, sums=None):
    """the rows this PC would send -> {month: [rows]} for the current and the previous UTC month (a month with none left out):
    each month's cumulative totals per cell, the floor and the roll-ups applied"""
    sums = month_sums(now) if sums is None else sums
    out = {}
    for m in sorted(sums, reverse=True):
        rows = rolled(sums[m])
        if rows:
            out[m] = rows
    return out


def month_totals(now=None, sums=None):
    """each sendable month's RAW total -> {month: scenes} - every scene of its weeks, before the floor and the roll-ups (it only
    grows within a month: what monotonic_ok compares)"""
    sums = month_sums(now) if sums is None else sums
    return {m: min(CAP * ROWS_MAX * 3, sum(sum(n) for n in cells.values())) for m, cells in sums.items()}


def body_of(month, rows):
    """the request body: {"v", "m", "rows"} - the month and the rows only (who sends it travels in the signed headers)"""
    return _compact({"v": V, "m": month, "rows": rows}).encode("utf-8")


def pack(rows, month="0000-00"):
    """the over-cap rule: the biggest totals first (then by cell), whole rows only, ONE row a cell (a second row of the same cell
    is dropped - a server that adds would count it twice) - at most ROWS_MAX rows and BODY_BYTES of body"""
    ok_rows = sorted((r for r in (clean_cell(x) for x in rows or []) if r),
                     key=lambda r: (-(r["kp"] + r["rp"] + r["rm"]), r["t"], r["k"], r["s"]))
    size, out, seen = len(body_of(month, [])), [], set()
    for r in ok_rows:
        if (r["t"], r["k"], r["s"]) in seen:
            continue
        b = len(_compact(r).encode("utf-8")) + (1 if out else 0)
        if len(out) >= ROWS_MAX or size + b > BODY_BYTES:
            break
        out.append(r)
        seen.add((r["t"], r["k"], r["s"]))
        size += b
    return out


def digest(month, rows):
    return hashlib.sha256(body_of(month, rows)).hexdigest()[:32]


def scenes_of(rows):
    return sum(r["kp"] + r["rp"] + r["rm"] for r in rows)


# ------------------------------------------------------------------ share.json (M2b writes it; nothing does yet)
def _p(name):
    from studio import scenemem as SM
    return SM._p(name)


def _ep(x):
    """an epoch (seconds) -> int, or None: the range is checked FIRST (math.isfinite of an int too big for a float raises)"""
    return int(x) if type(x) in (int, float) and 0 <= x < 2 ** 40 and math.isfinite(x) else None


def _recent(m, now):
    """a month a share record may keep: the current UTC month or one of the MONTHS_KEPT before it (never a month far off)"""
    d = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    cur = d.year * 12 + d.month - 1
    k = int(m[:4]) * 12 + int(m[5:]) - 1
    return cur - MONTHS_KEPT < k <= cur


def clean_state(d, now=None):
    """share.json as read -> its clean form: epochs, recent months (never a far one), 32-hex digests, raw totals (0..what 200 rows
    could hold), an error's TYPE from ERRS - nothing else"""
    d = d if isinstance(d, dict) else {}
    now = time.time() if now is None else float(now)
    sent = {}
    for m, v in (d.get("sent").items() if isinstance(d.get("sent"), dict) else []):
        if (type(m) is str and _MONTH.fullmatch(m) and _recent(m, now) and isinstance(v, dict) and type(v.get("digest")) is str
                and _HEX32.fullmatch(v["digest"]) and type(v.get("scenes")) is int and 0 <= v["scenes"] <= CAP * ROWS_MAX * 3):
            sent[m] = {"digest": v["digest"], "scenes": v["scenes"]}
    err = d.get("err")
    return {"v": V, "first_told": _ep(d.get("first_told")), "last_send": _ep(d.get("last_send")),
            "sent": dict(sorted(sent.items())[-6:]), "fetched": _ep(d.get("fetched")),
            "send_try": _ep(d.get("send_try")), "fetch_try": _ep(d.get("fetch_try")),
            "err": err if type(err) is str and err in ERRS else None}


def _load(setaside):
    """share.json as read: {} when none; a file too big (STATE_MAX), too deep or no JSON object counts as damaged - set aside as
    share.json.bad when `setaside` (a writer under its lock), else {}; one that cannot be read now raises (never overwritten blind)"""
    from studio import jsonio
    p = _p(SHARE)
    try:
        try:
            big = os.path.isfile(p) and os.path.getsize(p) > STATE_MAX
        except OSError:
            big = False                                  # (gone meanwhile: the retrying read decides)
        if big or (os.path.lexists(p) and not os.path.isfile(p)):
            raise ValueError("share.json is too big, or no file (a folder)")
        d = jsonio.read_json(p, _BAD, strict=True) if os.path.lexists(p) else {}
        if not isinstance(d, dict):
            raise ValueError("share.json is no JSON object")
    except (ValueError, RecursionError, MemoryError):
        d = {}
        if setaside:
            try:
                os.replace(p, p + ".bad")                # (the writer's own set-aside - an error here leaves it as it is)
            except OSError:
                pass
    return d


def share_state():
    """share.json read back clean (its defaults when there is none, when it is damaged - or while the memory is off: nothing read
    then); one that cannot be read now raises - never overwritten blind"""
    from studio import scenemem as SM
    if not SM.on():
        return clean_state({})
    return clean_state(_load(setaside=False))


def share_update(**kw):
    """share.json changed under its lock -> the new state; None when its lock is busy or the memory is off (nothing written then).
    "sent" is MERGED per month (the months not named keep their record); any other key replaces (None: reset). A damaged file is
    set aside as share.json.bad first"""
    from studio import jsonio, scenemem as SM
    if not SM.on():
        return None
    os.makedirs(SM._dir(), exist_ok=True)
    p = _p(SHARE)
    with jsonio.locked(p) as lk:
        if not lk.held:
            return None
        st = clean_state(_load(setaside=True))
        if "sent" in kw:                                 # (only a VALID month record replaces one; a bad entry or no dict: no change)
            new = clean_state({"sent": kw["sent"]})["sent"] if isinstance(kw["sent"], dict) else {}
            kw = dict(kw, sent=dict(st["sent"], **new))
        st.update(kw)
        st = clean_state(st)
        jsonio.write_json(p, st)
    return st


def monotonic_ok(month, scenes, state=None):
    """False when share.json says this month was already sent with a bigger RAW total (month_totals - never the rows' sum): never
    overwrite a true total with a smaller one. A state passed in is cleaned first"""
    prev = (clean_state(state) if isinstance(state, dict) else share_state())["sent"].get(month)
    return not prev or (type(scenes) is int and scenes >= prev["scenes"])

# ------------------------------------------------------------------ M2b: the client - ON since 2026-11-26 (scenemem.SHARE_UNLOCKED)
# smartlib's background join calls it (M2b-2). Every gate is checked before ANY file of M2's is read or written, a server is
# built or a socket opened, and again before each request; an error is kept as its TYPE only and never raised. Sharing waits for
# its OWN told line (told_share_at, M2b-2): the memory's current line says "on this PC" - nothing is ever shared under it. What the
# server sees besides the rows: the licence's signed proof on every send and read (the Worker's rate counters keep a per-day trace),
# and the days a send happens follow the days videos are finished. What was sent stays on the server after off / forget until the
# owner's purge by member hash (no member-facing delete).
SETTLE_S = 24 * 3600          # after the member was told about sharing, this long before anything is shared
SEND_EVERY_S = 24 * 3600      # a send round a day at most
FETCH_EVERY_S = 24 * 3600     # a table read a day at most
RETRY_S = 6 * 3600            # after a failed try, this long before the next (a failing server is never hammered)
SHARED_MAX = 1024 * 1024      # shared.json read back up to this size (the Worker answers 2000 cells at most)
CELLS_MAX = 2000
LICENCES, SCENES, LICENCE_SCENES, LICENCE_MIN = 5, 20, 10, 3   # the Worker's publish rules (worker_lib.js LIMITS.shape*)
_NO_CALL = ("SS.after_join(", "shapeshare.after_join(", "sharing_on(", "share_update(", "shapes_server(", "SS.send(", "SS.fetch(",
            "shared_table(")   # (the selftest: only smartlib's background join calls the client - after_join, M2b-2)


def share_unlocked():
    """scenemem.SHARE_UNLOCKED (ON since 2026-11-26: the owner's release after the Worker deploy), or a tester's
    RONA_SCENEMEM_SHARE_UNLOCK=1 - never while the community library or the Smart finder is killed (RONA_NO_COMMUNITYLIB=1 /
    RONA_NO_SMARTLIB=1)"""
    from studio import scenemem as SM
    if os.environ.get("RONA_NO_COMMUNITYLIB", "").strip() == "1" or os.environ.get("RONA_NO_SMARTLIB", "").strip() == "1":
        return False
    return getattr(SM, "SHARE_UNLOCKED", False) is True or _tester()


def _tester():
    return os.environ.get("RONA_SCENEMEM_SHARE_UNLOCK", "").strip() == "1"


def share_shapes_on():
    """the member's own switches - smartlib's settings.json: "share_shapes" AND the community "share", each on only when missing or
    exactly true (the owner's decision 1: on unless turned off). FAIL CLOSED: a file that exists but cannot be read, or a switch of
    any other value ("off", 0), is off"""
    from studio import jsonio, smartlib as SL
    p = SL._p("settings.json")
    if not os.path.exists(p):
        return True
    try:
        s = jsonio.read_json(p, _BAD, strict=True) if os.path.getsize(p) <= STATE_MAX else _BAD
    except Exception:                                    # noqa: BLE001
        return False
    return isinstance(s, dict) and s.get("share_shapes") in (None, True) and s.get("share") in (None, True)


def told_since():
    """when the member was told about SHARING -> an epoch, or None: the switch file's told_share_at (written only by sharing's own
    told line - M2b-2). The memory's told / told_at never count: that line says "on this PC" """
    from studio import scenemem as SM
    st = SM._state()
    return _ep(st.get("told_share_at")) if isinstance(st, dict) else None


def sharing_on(now=None):
    """every gate, in this order: the memory on; SHARE_UNLOCKED (or a tester's); the member's share switches (fail closed); told about
    sharing; SETTLE_S since -> True. Nothing of M2's is read before the first three hold; never raises (False)"""
    try:
        from studio import scenemem as SM
        now = time.time() if now is None else float(now)
        if not SM.on() or not share_unlocked() or not share_shapes_on():
            return False
        t = told_since()
        return t is not None and 0 <= now - t and now - t >= SETTLE_S
    except Exception:                                    # noqa: BLE001
        return False


def shapes_server(now=None):
    """the index this PC would share with - None unless sharing_on(): the owner's Worker over https only; a tester's local store
    (RONA_COMMUNITY_DIR) or plain-http address (RONA_COMMUNITY_URL) only while RONA_SCENEMEM_SHARE_UNLOCK=1 too - a stray .env line
    never redirects a real unlock, and signed headers never travel in clear"""
    from studio import communitylib as CL
    if not sharing_on(now):
        return None
    tester = _tester()
    if os.environ.get("RONA_COMMUNITY_DIR", "").strip():
        return CL.LocalServer(os.environ["RONA_COMMUNITY_DIR"].strip()) if tester else None
    if os.environ.get("RONA_COMMUNITY_URL", "").strip() and not tester:
        return None
    b = CL.base_url()
    if not b or not isinstance(b[0], str):
        return None
    u = b[0].strip().lower()
    if not (u.startswith("https://") or (tester and u.startswith("http://"))):
        return None
    return CL.HttpServer(*b)


def _err_name(e):
    """an error -> its type's name as share.json keeps it: the nearest class in ERRS (a JSONDecodeError is a ValueError, a
    ConnectionResetError a ConnectionError), else RuntimeError - never its text"""
    for c in type(e).__mro__:
        if c.__name__ in ERRS:
            return c.__name__
    return "RuntimeError"


def _note(**kw):
    try:
        return share_update(**kw) or share_update(**kw)  # (a busy lock: one more try)
    except Exception:                                    # noqa: BLE001
        return None


def _due(last, every, now):
    """True when `last` (an epoch or None) is at least `every` ago - a stamp in the future counts as none (a clock once set wrong
    never blocks for years)"""
    return last is None or not (0 <= now - last < every)


def send(srv=None, now=None):
    """this PC's month rows to the shared memory -> how many months were sent. A round a SEND_EVERY_S, a try a RETRY_S at most; the
    newest month first, each in its own try (one refused month never stops the other); a month with no row is never sent (an empty
    send ERASES the month on the server), nor one whose rows did not change (its digest) or whose raw total is smaller than sent;
    a month counts as sent only on the server's {"ok": true}; every gate checked again before each request. Never raises: an
    error's TYPE is kept in share.json"""
    now = time.time() if now is None else float(now)
    try:
        if not sharing_on(now):
            return 0
        st = share_state()
        if not _due(st["last_send"], SEND_EVERY_S, now) or not _due(st["send_try"], RETRY_S, now):
            return 0
        sums = month_sums(now)
        rows_by, totals = month_rows(now, sums), month_totals(now, sums)
        todo = []
        for m in sorted(rows_by, reverse=True):
            rows = pack(rows_by[m], m)
            d = digest(m, rows)
            if rows and monotonic_ok(m, totals.get(m, 0), st) and (st["sent"].get(m) or {}).get("digest") != d:
                todo.append((m, rows, d))
        if not todo:
            return 0
        srv = srv or shapes_server(now)
        if srv is None:
            return 0
        n = 0
        for m, rows, d in todo:
            if not sharing_on(now):
                break
            try:
                ans = srv.shapes(rows, m)
                if not (isinstance(ans, dict) and ans.get("ok") is True):
                    raise ValueError("the server did not take the month")
            except Exception as e:                       # noqa: BLE001 - (its type kept; the other month still tried)
                _note(send_try=int(now), err=_err_name(e))
                continue
            if _note(sent={m: {"digest": d, "scenes": totals.get(m, 0)}}, last_send=int(now), send_try=int(now), err=None) is None:
                return n + 1                             # (sent but not recorded: the round stops - the Worker's cap guards a resend)
            n += 1
        return n
    except Exception as e:                               # noqa: BLE001
        _note(send_try=int(now), err=_err_name(e))
        return 0


def _shared_write(cells):
    from studio import jsonio, scenemem as SM
    os.makedirs(SM._dir(), exist_ok=True)
    p = _p(SHARED)
    with jsonio.locked(p) as lk:
        if not lk.held:
            raise OSError("shared.json is busy")
        if not share_shapes_on():                        # (shapes_off holds this lock too: an off that came first wins)
            return
        jsonio.write_json(p, {"v": V, "cells": cells}, indent=None, separators=(",", ":"))


def _cells(cells):
    out, seen = [], set()
    for c in (cells if isinstance(cells, list) else [])[:CELLS_MAX * 2]:
        r = clean_shared_cell(c)
        if r and (r["t"], r["k"], r["s"]) not in seen:
            seen.add((r["t"], r["k"], r["s"]))
            out.append(r)
            if len(out) >= CELLS_MAX:
                break
    return out


def fetch(srv=None, now=None):
    """the published table (the Worker's daily snapshot) into shared.json -> how many cells were kept. A read a FETCH_EVERY_S, a try
    a RETRY_S at most; every cell through clean_shared_cell (a bad one dropped - the answer never kept raw), CELLS_MAX at most; a
    bad answer leaves the kept table as it was. Never raises"""
    now = time.time() if now is None else float(now)
    try:
        if not sharing_on(now):
            return 0
        st = share_state()
        if not _due(st["fetched"], FETCH_EVERY_S, now) or not _due(st["fetch_try"], RETRY_S, now):
            return 0
        srv = srv or shapes_server(now)
        if srv is None:
            return 0
        got = srv.shapes_get()
        if not (isinstance(got, dict) and got.get("v") == V and isinstance(got.get("cells"), list)):
            raise ValueError("no table")
        cells = _cells(got["cells"])
        if not sharing_on(now):                          # (switched off while the answer came: nothing kept)
            return 0
        _shared_write(cells)
        _note(fetched=int(now), fetch_try=int(now), err=None)
        return len(cells)
    except Exception as e:                               # noqa: BLE001
        _note(fetch_try=int(now), err=_err_name(e))
        return 0


def shared_table():
    """the published table as kept here -> its cells, read back clean every time (a hand-edited or damaged file never feeds
    anything); [] unless the memory is on, sharing unlocked AND the member's share switches on (off = no collective influence
    either). Enums and integers only - a server's text never reaches a prompt (read by members_keep: Rona Studio's planner line,
    2026-11-27)"""
    from studio import jsonio, scenemem as SM
    try:
        if not SM.on() or not share_unlocked() or not share_shapes_on():
            return []
        p = _p(SHARED)
        if not os.path.isfile(p) or os.path.getsize(p) > SHARED_MAX:
            return []
        d = jsonio.read_json(p, _BAD, strict=True)
        return _cells(d.get("cells")) if isinstance(d, dict) else []
    except Exception:                                    # noqa: BLE001
        return []


def members_keep(topic):
    """(2026-11-27, the owner's V6 post: "it learns from what you like") the published table read back for Rona Studio's planners ->
    "MEMBERS KEEP (...): number lines - kept stat 70%, kept gauge 20%" or "" (sharing off - shared_table() is [] then -, nothing fits,
    any failure). Per kind of line (the scene's own beat) and graphic: the video's topic's own rows, else the other niches' rows (the
    server publishes a graphic only in a niche's own rows - a roll-up, "*" included, names none and is never used), their kept shares
    averaged to a multiple of 5. Enums and integers only: a server's text never
    reaches it"""
    try:
        from studio import scenemem as SM
        rows = {}
        for c in shared_table():
            els, k = SM._els(c["s"]), SM.BEAT_WORDS.get(SM._beat(c["s"]))
            if not els or not k:                         # (a roll-up - every "*" row - names no graphic: never used)
                continue
            rows.setdefault((k, els), {}).setdefault(c["t"] == topic, []).append(int(c["kp"]))
        tab = {}
        for (k, els), by in rows.items():
            ps = by.get(True) or by.get(False) or []
            if ps:
                tab.setdefault(k, {})[els] = int(round(sum(ps) / len(ps) / 5.0)) * 5
        out = []
        for k in sorted(tab, key=lambda k_: (-len(tab[k_]), k_))[:SM.LINE_KINDS]:
            best = sorted(tab[k].items(), key=lambda r: (-r[1], r[0]))[:3]
            out.append(k + " lines - " + ", ".join(f"kept {e} {p}%" for e, p in best))
        return (SM.HEAD_SHARED + "; ".join(out) + ".") if out else ""
    except Exception:                                    # noqa: BLE001
        return ""


def after_join(say=None):
    """smartlib's background join (after a video's clips are in - never the done path): send, then fetch -> (months sent, cells
    kept). Never raises, says nothing"""
    try:
        return send(), fetch()
    except Exception:                                    # noqa: BLE001
        return 0, 0


SHARE_TELL = ("SHARED SCENE MEMORY (BETA): tell the member once, in one line, in their language: 'Rona Studio learns and keeps a "
              "memory of how to edit videos with quality - faster, with no direction and no reference - and the more videos community "
              "members make, the better it gets for you and for Rona Studio. It shares only anonymous counts of which kinds of its scene "
              "graphics you keep, replace or remove - never your words, numbers, names, places or videos. Turn it off anytime: say "
              "\"turn off shape sharing\" (python -m studio.smartlib set share_shapes off) (what was already shared stays unless you "
              "ask for it to be removed).'")


def share_tell_line(j=None):
    """sharing's own one-time notice (the told_share_at that sharing_on waits 24 h from): only while sharing is UNLOCKED, the memory
    on, the member's share switches on and the memory's own line already told; never for an Autopilot video or a run the app
    started; once (under the switch file's lock: two dones at once tell once) -> the line or "" (never raises). scenemem.after_done
    asks it only for a done that really recorded a video"""
    try:
        from studio import jsonio, scenemem as SM
        j = j if isinstance(j, dict) else {}
        if not SM.on() or not share_unlocked() or not share_shapes_on():
            return ""
        if (j.get("options") or {}).get("autopilot") or os.environ.get("RONA_APP_RUNS_PIPELINE") == "1":
            return ""
        p = SM._p(SM.STATE)
        with jsonio.locked(p) as lk:
            if not lk.held:
                return ""
            st = SM._state()
            if not isinstance(st, dict) or st.get("told") is not True or st.get("told_share_at") is not None:
                return ""
            jsonio.write_json(p, dict(st, told_share_at=int(time.time())))
        return SHARE_TELL
    except Exception:                                    # noqa: BLE001
        return ""


def shapes_off():
    """the member turned shape sharing off (smartlib set share_shapes off, or the community share off): the kept table goes - no
    collective influence any more (what was already sent stays on the server until the owner's purge). No folder is made"""
    try:
        from studio import jsonio, scenemem as SM
        if not os.path.isdir(SM._dir()):
            return
        p = _p(SHARED)
        with jsonio.locked(p):                           # (the write's own lock: a fetch in flight never writes it back after)
            if os.path.exists(p):
                os.remove(p)
    except Exception:                                    # noqa: BLE001
        pass


def _jsround(y):
    """JavaScript's Math.round for y >= 0 (floor(y + 0.5) differs at 0.49999999999999994)"""
    f = math.floor(y)
    return f + (1 if y - f >= 0.5 else 0)


def publish(stored):
    """the Worker's publishShapes in Python - the SAME rules (worker_lib.js; communitylib.LocalServer answers with it - keep both in
    step): rows {who, t, k, s, kp, rp, rm} -> the published cells (shares). Levels: fine cells, then the remainder rolled to its
    beat ("beat|?|?|?|?|?"), then topic "*"; a cell only with LICENCES+ licences of LICENCE_MIN+ scenes each AND SCENES+ scenes (a
    licence counting at most LICENCE_SCENES); each licence weighed once; shares rounded to 5 as Math.round does; the
    best-evidenced CELLS_MAX"""
    lv = [{}, {}, {}]

    def add(level, cell, who, n):
        c = lv[level].setdefault(cell, {})
        a = c.get(who, [0, 0, 0])
        c[who] = [a[0] + n[0], a[1] + n[1], a[2] + n[2]]

    def roll(s):
        return s.split("|")[0] + "|?|?|?|?|?"
    for r in stored or []:
        if not isinstance(r, dict) or not isinstance(r.get("who"), str):
            continue
        c = clean_cell({k: r.get(k) for k in KEYS})
        if not c:
            continue
        n = [c["kp"], c["rp"], c["rm"]]
        if c["t"] == ANY:
            add(2, (ANY, c["k"], roll(c["s"])), r["who"], n)
        elif c["s"].split("|")[1] == ROLL:
            add(1, (c["t"], c["k"], c["s"]), r["who"], n)
        else:
            add(0, (c["t"], c["k"], c["s"]), r["who"], n)
    out = []
    for level in range(3):
        for cell in sorted(lv[level]):
            by = lv[level][cell]
            lic, scenes, sh = 0, 0, [0.0, 0.0, 0.0]
            for n in by.values():
                tot = n[0] + n[1] + n[2]
                if tot < LICENCE_MIN:
                    continue
                lic += 1
                scenes += min(tot, LICENCE_SCENES)
                for i in range(3):
                    sh[i] += n[i] / tot
            t, k, s = cell
            if lic >= LICENCES and scenes >= SCENES:
                kp, rp, rm = (int(_jsround(x / lic * 20)) * 5 for x in sh)
                out.append(({"t": t, "k": k, "s": s, "kp": kp, "rp": rp, "rm": rm}, scenes))
            elif level < 2:
                up = (t, k, roll(s)) if level == 0 else (ANY, k, s)
                for who, n in by.items():
                    add(level + 1, up, who, n)
    out.sort(key=lambda x: (-x[1], "\0".join((x[0]["t"], x[0]["k"], x[0]["s"]))))
    return [x[0] for x in out[:CELLS_MAX]]
