"""Started by every Python process Rona's engine runs on Muse (rona_engine.py puts this folder first on PYTHONPATH).
It adds the YouTube Data API search fallback (rona_ytapi.py) without changing the engine's files, then runs the OS's own
sitecustomize, if it has one (Debian / Ubuntu ship one), so nothing it did is lost."""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
try:
    import rona_ytapi
    rona_ytapi.install()
except Exception as _e:                                 # never stop the engine over the fallback
    print(f"[ytapi] fallback not loaded: {_e}", file=sys.stderr, flush=True)

try:
    from importlib.machinery import PathFinder
    _spec = PathFinder.find_spec("sitecustomize", [p for p in sys.path if os.path.abspath(p or ".") != _here])
    if _spec and _spec.loader and _spec.origin and os.path.abspath(_spec.origin) != os.path.abspath(__file__):
        exec(compile(open(_spec.origin, "rb").read(), _spec.origin, "exec"), {"__name__": "sitecustomize", "__file__": _spec.origin})
except Exception:
    pass
