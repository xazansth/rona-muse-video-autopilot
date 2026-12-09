# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""A top list's countdown HEADINGS - where each entry starts in its voice-over / script: "Number 9. Hanse Explorer." and a BARE
number that opens a sentence, "7. Polar Bound". A light module on purpose (no Gemini, no network): the planner's list mode
(studio.plan_gemini.list_entries / script_entries) and the Smart finder's entry lock + the review's entry lines (studio.smartlib
.stale_shots: a plan made before the bare heading was read) read the SAME headings.

Why (the Smart finder's boat test, run B, 2026-11-16): the transcript wrote the 4th heading "7. Polar Bound" with no "Number", the
list had 3 entries instead of 4, and Polar Bound's 13 lines (28-40) were labelled Northabout - the review's ENTRY lines and the
library's entry lock then trusted the wrong boat.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re

NUMW = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                   "sixteen seventeen eighteen nineteen twenty".split())}
_BARE = re.compile(r"\d{1,2}[.:]")


def listnum(tok):
    """a heading's number as said / written: "7." / "seven," / "13" -> 7 / 7 / 13, else None"""
    x = str(tok or "").strip(".,:").lower()
    return NUMW.get(x, int(x) if x.isdigit() else None)


def _ends(t):
    return str(t).rstrip("\"')]”’").endswith((".", "!", "?"))


def heads(toks, cap_number=False):
    """every countdown heading of a list of words -> [(index, n, name_at)] in order, name_at = the index of the entry's first word.
    "Number <n>" as before (cap_number: a script's "Number" only with its capital - "the number 5 bus" is no heading there), and
    a BARE heading - a number of 1-2 digits with its full stop / colon that opens a sentence before a capital ("7. Polar Bound")
    - only where it continues the countdown: in one run of headings one number apart (9, 8, 7, 6 or 1, 2, 3, the same way all
    along) with a "Number" heading in it - never a run of bare ones alone (2026-11-16 verify: "5. Always back up your files. 4. Never
    ..." / "1. Download the app. 2. Open ..." are tips / steps, not a top list - main read no list there and still does). Never a
    number also said as "Number <n>", a year, a number inside a sentence ("It costs 5. That ...")"""
    T = [str(t) for t in toks]
    num = []
    for i in range(len(T) - 1):
        t = T[i]
        if t.strip(".,:?").lower() == "number" and (t[:1].isupper() or not cap_number):
            n = listnum(T[i + 1])
            if n is not None:
                num.append((i, n, i + 2))
    said = {n for _, n, _ in num}
    bare = [(i, int(T[i][:-1]), i + 1) for i in range(len(T) - 1)
            if _BARE.fullmatch(T[i]) and (i == 0 or _ends(T[i - 1])) and T[i + 1][:1].isupper() and int(T[i][:-1]) not in said
            and int(T[i][:-1]) > 0]
    if not bare:
        return num
    numset = set(num)
    anchors = {h for h in num if T[h[0]][:1].isupper() or h[0] == 0 or _ends(T[h[0] - 1])}   # a "Number" that can anchor bare
    allh = sorted(num + bare)                                          # headings: written with its capital or opening its sentence -
                                                                       # never "the number one rule is ..." inside a sentence (D2)
    runs, cur, step = [], [allh[0]], 0
    for h in allh[1:]:
        d = h[1] - cur[-1][1]
        if d in (1, -1) and (not step or d == step):
            cur.append(h)
            step = d
        else:
            runs.append(cur)
            cur, step = [h], 0
    runs.append(cur)
    keep = set(num)
    for r in runs:
        if any(h in anchors for h in r) and len(r) > 1:  # (a run of bare headings alone, or one a mid-sentence "number one"
                                                         # starts, is no countdown: tips / steps - 2026-11-16 verify, D2)
            keep |= set(r)
    return [h for h in allh if h in keep]


def bare_name(tokens):
    """the name right after a BARE heading: its leading words written as a name ("Polar Bound A 14.6-meter aluminium motor yacht"
    -> "Polar Bound", "The Ferrari F40." -> "Ferrari F40") - a leading "The" left out, up to 4 words, ending at the first word that
    is no name (a little word, lower case, a size such as "14.6-meter") or after a word with its own stop / comma. "" = none (the
    planner's sentence reader decides then)"""
    out = []
    for k, raw in enumerate(tokens[:6]):
        w = str(raw).strip("\"'“”‘’()[]")
        core = w.rstrip(".,;:!?")
        if not k and core in ("The", "the"):
            continue
        if (not core or not (core[:1].isupper() or core[:1].isdigit()) or core in _NOT_NAME or _SIZE.fullmatch(core.lower())
                or (not out and core[:1].isdigit())):
            break                                       # (a little word, lower case, a size; a name never opens on a number)
        out.append(core)
        if len(out) >= 4 or w != core:
            break                                       # (its own stop / comma ends it: "Polar Bound." / "Dirona, a ...")
    return " ".join(out) if any(ch.isupper() for ch in "".join(out)) else ""


_NOT_NAME = {"A", "An", "This", "It", "She", "He", "Her", "His", "Its", "Number", "And", "I", "We", "Our", "They", "Their"}
_SIZE = re.compile(r"\d[\d.,]*-?(?:m|ft|foot|feet|meters?|metres?|km|miles?|tons?|tonnes?|knots?|kn|hp|kw)")
