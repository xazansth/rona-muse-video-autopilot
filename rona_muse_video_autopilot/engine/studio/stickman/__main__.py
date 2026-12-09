import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
import sys
from studio.progress import live_output
from studio.stickman import build, render, __doc__
from studio.stickman import themes as _themes

live_output()                                        # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
if len(sys.argv) >= 2 and sys.argv[1] == "themes":
    sys.exit(print(_themes.describe()))
if len(sys.argv) < 3:
    sys.exit(__doc__)
cmd, pdir, rest = sys.argv[1], sys.argv[2], sys.argv[3:]


def _opt(name, conv=str):
    if name in rest:
        return conv(rest[rest.index(name) + 1])
    return None


if cmd == "render":                                  # 16:9 long-form: --only 2,3 (re-render those parts), --jobs N, --part-s 60
    only = _opt("--only", lambda v: {int(x) for x in v.split(",") if x.strip()})
    ok = render(pdir, only=only, jobs=_opt("--jobs", int), part_s=_opt("--part-s", float))
    sys.exit(0 if ok else 1)
{"build": build, "check": build}[cmd](pdir)
