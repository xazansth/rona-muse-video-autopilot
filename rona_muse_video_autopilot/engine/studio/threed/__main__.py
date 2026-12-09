import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
import sys
from studio.progress import live_output
from studio.threed import build, render, check, preview, __doc__

live_output()                                        # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
if len(sys.argv) < 3:
    sys.exit(__doc__)
{"build": build, "render": render, "check": check, "preview": preview}[sys.argv[1]](*sys.argv[2:4])
