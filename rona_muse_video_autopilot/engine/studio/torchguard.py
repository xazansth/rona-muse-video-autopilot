# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Never load a half-installed PyTorch (2026-11-09). tools/gpu_setup.py swaps PyTorch for its GPU build in 1-3 minutes (pip, under
its OS install lock). A video step in the console that loaded PyTorch in that window got a broken copy: the footage pass ran with its
picture checks off, or the transcription failed. before_torch() - called right before a step's FIRST import of torch / whisperx /
demucs / transformers - waits while an install runs (a short hold silently, a long one says what it waits for; max 20 minutes) and
imports torch WHILE HOLDING the install lock SHARED: steps load PyTorch side by side, never during an install, and the installer
(exclusive) sees them through its check that no program has PyTorch loaded (right before each pip run). Thread-safe: a second
thread of the step waits for the first, never past it. Once a process (after a successful import); never raises; no wait at all
when nothing is being installed (a Mac never installs). The installer's own processes never call it (its PyTorch checks run in
child processes)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os
import sys
import threading

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DONE, _G = [], []
_TL = threading.RLock()
WAIT_S = 20 * 60
QUIET_S = 10                                            # a short hold (a studio binding, a check) is waited out without a word


def _gs():
    """tools/gpu_setup.py, loaded by path once (it is no package) - None when it cannot load"""
    if not _G:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("rona_gpu_setup_tg", os.path.join(_ROOT, "tools", "gpu_setup.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _G.append(m)
        except Exception:                               # noqa: BLE001
            _G.append(None)
    return _G[0]


def busy():
    """(2026-11-15) True while ANOTHER process holds the install lock alone - a GPU install's pip run (or a studio binding its port,
    a second) - and PyTorch is not loaded here yet: a step that must never wait (the Video Reaper's "drawn or filmed?" sample in
    study and in the video maker's app.status show) asks first and skips instead of waiting up to WAIT_S. False when nothing holds
    it, the lock cannot be read, or torch is loaded already (before_torch never waits then). Never raises, never waits."""
    if _DONE or "torch" in sys.modules:
        return False
    try:
        g = _gs()
        if g is None or not os.path.isdir(os.path.dirname(g.ILOCK)):
            return False
        L = g.OsLock(g.ILOCK, shared=True)                  # (shared: steps loading PyTorch side by side never count as an install)
        try:
            return not L.acquire(0) and L.f is not None
        finally:
            L.release()
    except Exception:                                       # noqa: BLE001
        return False


def before_torch(what="this step", wait_s=None):
    """wait for a running GPU install, then import torch under the install lock (shared) - once a process"""
    if _DONE or "torch" in sys.modules:
        return
    with _TL:                                           # (two threads of one step: the second waits for the first)
        if _DONE or "torch" in sys.modules:
            return
        try:
            _guard(what, wait_s)
        except Exception:                               # noqa: BLE001
            pass
        if "torch" in sys.modules:
            _DONE.append(1)


def _guard(what, wait_s):
    g = _gs()
    if g is None or not os.path.isdir(os.path.dirname(g.ILOCK)):
        return
    L = g.OsLock(g.ILOCK, shared=True)
    if not L.acquire(QUIET_S):                          # (a studio binding its port: a second, silently)
        if L.f is None:                                 # (the lock file cannot be opened / locked: nothing to wait for)
            return
        inst = os.path.exists(g.MARK) or os.path.exists(g.PEND)
        print(f"[gpu] {what} waits for " + ("PyTorch's GPU install (usually 1-3 minutes)" if inst else
                                            "the GPU lock (a studio starting?)") + "...", flush=True)
        if not L.acquire(WAIT_S if wait_s is None else wait_s):
            print("[gpu] it still runs after 20 minutes - going on without waiting", flush=True)
            return
        print("[gpu] done - going on", flush=True)
    try:
        import torch  # noqa: F401  (its files load now, under the lock)
    except Exception:                                   # noqa: BLE001 (the caller's own import shows the real error)
        pass
    finally:
        L.release()
