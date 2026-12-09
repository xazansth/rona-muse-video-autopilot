# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Caches for what the studio page asks again every few seconds (studio/statcache.py, 2026-11-22).

A member's GTA 6 Farm page went blank section by section and the studio server sat at 100 % of a core: every poll (/api/gta6,
/api/livehunt, /api/live) worked out the cue suggestions of every cue of every GTA script again (studio/gta6.py capture -> cue_check
-> moments_for -> shots). The caches that fix it (studio/gta6.py "poll caches") are keyed on WHAT a result is made of, never on a
timer alone - these are their parts:

  sig(path) -> (mtime_ns, size, file id) | None
      the cheap stat signature of a file (None: missing / unreadable). A rewrite through studio.jsonio (a temp file + replace) gets
      a new file id, so even one in the same clock tick shows.
  racy(*sigs) -> bool
      one of the files changed less than RACY_S seconds ago: an in-place rewrite of the same size in the same clock tick (the file
      system's time moves in steps - up to 2 s on FAT) could still follow and keep the signature, so a result read from it is not
      kept on its signature: the next call reads again (git's "racily clean" rule).
  cp(obj) -> a copy of JSON-like data (dicts, lists, tuples: new; str / numbers / None / frozensets: shared)
      what a cache hands out - a caller may change what it gets (the page adds "job" to a gameplay row ...).
  Memo(cap=64, wait=120.0)
      an LRU of key -> value under one lock. get(key, fn, keep=None): the kept value, else fn() - computed by ONE thread at a time
      per key: the others asking for the same key meanwhile wait for it and get the same value (a burst of page polls never runs
      the same work N times over - the 100 % CPU pile-up). keep() (when given) runs after fn: false = the value is handed out but
      not kept (a file changed while it was worked out). A value fn raised is never kept (the waiters work it out themselves). The
      thread already working out a key never waits on itself; a wait longer than `wait` s works it out too. clear(), len().
Every value a Memo keeps is SHARED: hand out cp(value) whenever the caller may change it. No import of studio.* (like jsonio)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, copy, os, threading, time

RACY_S = 3.0
_IMM = (str, int, float, bool, type(None), bytes, frozenset, complex)


def sig(p):
    """(mtime_ns, size, file id) of path p - None when it is missing or cannot be read"""
    try:
        st = os.stat(p)
    except (OSError, ValueError, TypeError):
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def racy(*sigs):
    """True when one of the signatures changed less than RACY_S seconds ago (a time in the future is no recent change: a rewrite
    now would carry the time of now)"""
    now = time.time_ns()
    lim = int(RACY_S * 1e9)
    for s in sigs:
        if s is not None and 0 <= now - s[0] < lim:
            return True
    return False


def cp(o):
    """a copy of JSON-like data: dicts, lists and tuples new all the way down, immutable leaves shared (anything else: deepcopy)"""
    t = type(o)
    if t is dict:
        return {k: cp(v) for k, v in o.items()}
    if t is list:
        return [cp(v) for v in o]
    if t in _IMM:
        return o
    if t is tuple:
        return tuple(cp(v) for v in o)
    if t is set:
        return set(o)
    return copy.deepcopy(o)


class _Flight:
    __slots__ = ("owner", "ev", "ok", "val")

    def __init__(self, owner):
        self.owner, self.ev, self.ok, self.val = owner, threading.Event(), False, None


class Memo:
    """key -> value, the newest `cap` kept (LRU), one lock; one computation per key at a time (see the module's text)"""

    def __init__(self, cap=64, wait=120.0):
        self.cap, self.wait = int(cap), float(wait)
        self._lock = threading.Lock()
        self._d = collections.OrderedDict()
        self._busy = {}

    def __len__(self):
        with self._lock:
            return len(self._d)

    def clear(self):
        with self._lock:
            self._d.clear()

    def get(self, key, fn, keep=None):
        me = threading.get_ident()
        while True:
            with self._lock:
                if key in self._d:
                    self._d.move_to_end(key)
                    return self._d[key]
                fl = self._busy.get(key)
                if fl is None:
                    fl = self._busy[key] = _Flight(me)
                    break
                again = fl.owner == me
            if again:                                     # (this thread works it out already, further up its own stack: never a wait
                return fn()                               #  on itself - and fn runs outside the lock, like every fn here)
            if not fl.ev.wait(self.wait):                 # (the other thread takes too long: worked out here too)
                return fn()
            if fl.ok:
                return fl.val
            # (its computation raised: this thread tries itself - the loop looks again first)
        try:
            v = fn()
            kept = keep() if keep is not None else True
        except BaseException:
            with self._lock:
                self._busy.pop(key, None)
            fl.ev.set()
            raise
        with self._lock:
            if kept:
                self._d[key] = v
                self._d.move_to_end(key)
                while len(self._d) > self.cap:
                    self._d.popitem(last=False)
            self._busy.pop(key, None)
        fl.val, fl.ok = v, True
        fl.ev.set()
        return v
