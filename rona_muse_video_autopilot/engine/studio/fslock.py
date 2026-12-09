# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Lock files made with O_EXCL that survive the Windows "delete pending" moment (studio/fslock.py).

The studio's cross-process locks are files created with os.open(path, O_CREAT | O_EXCL | O_WRONLY): FileExistsError = another
holder has it, and each lock decides by its own rules what to do then (stale after N s, owner pid, wait or give up). On Windows a
lock file that its holder is removing while some other handle is still open on it (a waiter reading its pid, the virus scanner)
stays "delete pending" until that handle closes, and a new O_EXCL create of the same name fails with PermissionError (errno 13,
ERROR_ACCESS_DENIED) instead of FileExistsError. That is a held lock too - the caller crashed on it (2026-11-14:
tools/cloud_export_selftest.py died on "[Errno 13] Permission denied: ...\\fake\\faults.lock"; studio/sounddesign.py _web_lock
documents the rule).

  excl_open(path, flags=O_CREAT | O_EXCL | O_WRONLY, mode=0o777) -> fd
      os.open with one difference: on Windows, a PermissionError while the path still exists (the delete-pending file) is raised
      as FileExistsError, so the caller's own busy branch handles it exactly like a held lock (its stale time, owner pid, wait or
      give-up rule stay as they are). A PermissionError with nothing there means the delete finished in between: it is tried
      again at once (twice). A PermissionError that stays with no file there is a real permission problem (a folder that refuses
      the file) and is raised as it is - it is never taken for a lock someone holds, and never for success. Elsewhere (macOS /
      Linux) every error is os.open's own.

  drop_stale(path) -> bool
      os.remove of a lock file its caller found stale: True = the name is gone now (removed, or gone already) - the caller tries
      its create again at once; False = it is still there (Windows refuses to delete a delete-pending file - it still stats with
      its old holder's mtime, so it stays "stale" until that handle closes - or a file another program holds open, or a folder
      that refuses the delete): the caller goes on to its OWN wait / give-up step, exactly as for a held lock. Going straight
      back to the create instead spun at 100 % CPU and skipped the give-up limits (2026-11-14 review: gta6._CapLock past its
      20 s, premiere._Lock past its wait=, nicheideas._BLock past its 30 s, linkdl._StreamLock).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import errno
import os

WINDOWS = os.name == "nt"
EXCL = os.O_CREAT | os.O_EXCL | os.O_WRONLY


def excl_open(path, flags=EXCL, mode=0o777):
    """os.open(path, flags, mode) for an O_EXCL create; Windows' delete-pending PermissionError -> FileExistsError (busy)"""
    if not (WINDOWS and flags & os.O_EXCL):
        return os.open(path, flags, mode)
    for i in range(3):
        try:
            return os.open(path, flags, mode)
        except PermissionError as e:
            if os.path.lexists(path):                  # delete pending (or held open by a scanner): a lock that is still there
                raise FileExistsError(errno.EEXIST, "the lock file is being deleted (Windows: delete pending)", path) from e
            if i == 2:                                 # nothing there and still refused: a real permission problem
                raise


def drop_stale(path):
    """os.remove(path) of a stale lock file -> True when the name is gone now (try the create again at once), False when it is
    still there (the remove was refused: wait / give up as for a held lock - never straight back to the create)"""
    try:
        os.remove(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True
