# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CPU priority of a process and every process it starts (2026-11-04) - no psutil.

The assembly line (studio/assembly.py) renders a finished part while its fetch still downloads, cuts and checks the next parts.
Test 11 (20 min, 16 parts): a part rendered beside the fetch 71 % of the fetch's 280 min, and the fetch fell from 1.78 to 1.10
shots a minute while one did (a render beside it took 10-13 min instead of 6). The fetch is the line's slowest step, so the
render yields: started with a `low` callable that says True, it runs at a lower priority - Windows BELOW_NORMAL_PRIORITY_CLASS
(every process it starts inherits it: HyperFrames' node, its Chrome workers, ffmpeg), macOS / Linux `nice -n 10`.

  run(cmd, low=callable, say=callable, **popen_kw)
      = subprocess.run(cmd, **popen_kw).returncode, at a lower priority while low() is True. low() is asked again every TICK s:
      still True = the whole process tree is lowered again (a Chrome worker that set its own priority); False = Windows puts the
      tree back to normal at once (a hybrid CPU - this PC's i5-12450H - keeps low-priority threads on its efficiency cores, so a
      part left low after the fetch ended would render slower than it can). macOS / Linux can only lower it (raising a niced
      process back needs root): a render started low stays low until it ends. say(bool) is told every switch.
  tree(pid) -> [pid, ...]            the process and everything it started, alive now
  set_low(pids, low) -> n changed    lower (True) / back to normal (False)
  klass(pid) -> "below normal" | "normal" | ... | None
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, subprocess, time

WIN = os.name == "nt"
TICK = 10.0                 # s between two looks at low() while the process runs
NICE = 10                   # macOS / Linux: the niceness of a low process

IDLE, BELOW, NORMAL, ABOVE, HIGH = 0x40, 0x4000, 0x20, 0x8000, 0x80
NAMES = {IDLE: "idle", BELOW: "below normal", NORMAL: "normal", ABOVE: "above normal", HIGH: "high", 0x100: "realtime"}

if WIN:
    import ctypes
    from ctypes import wintypes

    class _PE(ctypes.Structure):                       # PROCESSENTRY32W
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    _K = ctypes.WinDLL("kernel32", use_last_error=True)
    _K.CreateToolhelp32Snapshot.restype, _K.CreateToolhelp32Snapshot.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.DWORD]
    _K.Process32FirstW.argtypes = _K.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PE)]
    _K.OpenProcess.restype, _K.OpenProcess.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _K.CloseHandle.argtypes = [wintypes.HANDLE]
    _K.GetPriorityClass.restype, _K.GetPriorityClass.argtypes = wintypes.DWORD, [wintypes.HANDLE]
    _K.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    _K.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _QUERY, _SET = 0x1000, 0x0200                      # PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_SET_INFORMATION
    _BAD = ctypes.c_void_p(-1).value                   # INVALID_HANDLE_VALUE


def _pairs():
    """(pid, parent pid) of every running process"""
    rows = []
    if WIN:
        snap = _K.CreateToolhelp32Snapshot(0x2, 0)    # TH32CS_SNAPPROCESS
        if not snap or snap == _BAD:
            return rows
        try:
            e = _PE()
            e.dwSize = ctypes.sizeof(_PE)
            ok = _K.Process32FirstW(snap, ctypes.byref(e))
            while ok:
                rows.append((int(e.th32ProcessID), int(e.th32ParentProcessID)))
                ok = _K.Process32NextW(snap, ctypes.byref(e))
        finally:
            _K.CloseHandle(snap)
        return rows
    try:
        out = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return rows
    for ln in out.splitlines():
        a = ln.split()
        if len(a) == 2 and a[0].isdigit() and a[1].isdigit():
            rows.append((int(a[0]), int(a[1])))
    return rows


def _born(pid):
    """Windows: when the process started (FILETIME ticks), None when it cannot be read"""
    h = _K.OpenProcess(_QUERY, False, pid)
    if not h:
        return None
    try:
        t = [wintypes.FILETIME() for _ in range(4)]
        if not _K.GetProcessTimes(h, *[ctypes.byref(x) for x in t]):
            return None
        return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime
    finally:
        _K.CloseHandle(h)


def tree(root):
    """root + every process it started (and those started), alive now. Windows: a child must be younger than its parent - a
    dead process's pid can be given to a new one, and the dead one's old children would then look like ours"""
    kids = {}
    for pid, ppid in _pairs():
        if pid != ppid and pid:
            kids.setdefault(ppid, []).append(pid)
    born = {}

    def b(p):
        if p not in born:
            born[p] = _born(p) if WIN else 0
        return born[p]
    out, todo, seen = [], [root], {root}
    while todo:
        p = todo.pop()
        out.append(p)
        for c in kids.get(p, ()):
            if c in seen:
                continue
            if WIN and (b(p) is None or b(c) is None or b(c) < b(p)):
                continue
            seen.add(c)
            todo.append(c)
    return out


def klass(pid):
    """the process's priority as a word (Windows: its class; macOS / Linux: 'nice N'), None when it cannot be read"""
    if WIN:
        h = _K.OpenProcess(_QUERY, False, pid)
        if not h:
            return None
        try:
            c = _K.GetPriorityClass(h)
            return NAMES.get(c, hex(c)) if c else None
        finally:
            _K.CloseHandle(h)
    try:
        return f"nice {os.getpriority(os.PRIO_PROCESS, pid)}"
    except OSError:
        return None


def set_low(pids, low):
    """low=True: every process at normal or above -> below normal (one Chrome set lower by itself keeps its own); low=False:
    every process at below normal -> normal. -> how many changed (macOS / Linux: raising back fails without root = 0)"""
    n = 0
    for pid in pids:
        if WIN:
            h = _K.OpenProcess(_SET | _QUERY, False, pid)
            if not h:
                continue
            try:
                c = _K.GetPriorityClass(h)
                if low and c in (NORMAL, ABOVE, HIGH):
                    n += bool(_K.SetPriorityClass(h, BELOW))
                elif not low and c == BELOW:
                    n += bool(_K.SetPriorityClass(h, NORMAL))
            finally:
                _K.CloseHandle(h)
            continue
        try:
            c = os.getpriority(os.PRIO_PROCESS, pid)
            if low and c < NICE:
                os.setpriority(os.PRIO_PROCESS, pid, NICE)
                n += 1
            elif not low and c == NICE:
                os.setpriority(os.PRIO_PROCESS, pid, 0)
                n += 1
        except OSError:                                # gone, not ours, or raising without root
            pass
    return n


def run(cmd, low=None, say=None, **kw):
    """subprocess.run(cmd, **kw).returncode - at a lower CPU priority while low() is True (the module doc). low None = a plain run"""
    if low is None:
        return subprocess.run(cmd, **kw).returncode
    is_low = bool(low())
    if is_low:
        if WIN:
            kw["creationflags"] = kw.get("creationflags", 0) | BELOW
        else:
            cmd = ["nice", "-n", str(NICE), *cmd]
    p = subprocess.Popen(cmd, **kw)
    try:
        while True:
            try:
                return p.wait(timeout=TICK)
            except subprocess.TimeoutExpired:
                pass
            want = bool(low())
            if not (want or is_low):
                continue
            if not (want or WIN):                      # macOS / Linux: a niced process cannot be raised back without root -
                is_low = False                         # it stays low until it ends (nothing said: nothing changed)
                continue
            try:
                set_low(tree(p.pid), want)
            except Exception:                          # noqa: BLE001 - a priority is never worth a failed render
                pass
            if want != is_low:
                is_low = want
                if say:
                    say(want)
    except BaseException:
        p.kill()
        p.wait()
        raise


if __name__ == "__main__":                             # python -m studio.procprio <pid>: the tree and each one's priority
    import sys
    for pid in tree(int(sys.argv[1])):
        print(pid, klass(pid))
