# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Team mode was removed from Rona Studio. These hooks stay as no-ops so the footage, download, plan and render steps that
call them run exactly as they always did on a PC without Team mode: nothing is linked, nothing is guarded, no YouTube turn.

  base() / root8()   the per-user app folder helpers studio.smartlib still uses for its own folder
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELD = []                       # always empty: no YouTube turn is ever held


def base():
    """the per-user app folder (never created here)"""
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local"), "rona", "team")
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support", "rona", "team")
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share"), "rona", "team")


_R8 = {}


def root8(root=None):
    """8 hex of this studio folder's real path: two installs on one PC keep separate folders"""
    r = root or ROOT
    if r not in _R8:
        p = os.path.normcase(os.path.realpath(os.path.abspath(r)))
        if sys.platform == "darwin":
            p = p.casefold()
        _R8[r] = hashlib.sha256(p.encode("utf-8")).hexdigest()[:8]
    return _R8[r]


def linked():
    return False


def guard(slug, doing, project_dir=None):
    return None


def guard_job(slug, j, doing):
    return None


def alone_here():
    return True


def yt_turn(slug, what, say=None, keep=None):
    return contextlib.nullcontext()


def yt_check():
    return None


def before_start(slug, root, j):
    return None


def after_done(slug, j, video):
    return None


def after_error(slug, j, msg):
    return None
