# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""urllib3's percent pattern: yt-dlp and streamlink both patch it, and ONE import order broke every download of a process (V5.1 fix,
2026-11-17 - found by the main PC in a demo studio: Live now said "Nobody on your list is live right now" while every check failed).

yt-dlp (yt_dlp/networking/_requests.py, Urllib3PercentREOverride) and streamlink 8.6.3 (streamlink/session/http.py,
Urllib3UtilUrlPercentReOverride) each put a wrapper over urllib3.util.url._PERCENT_RE whose subn() returns the string unchanged + the
count - both only stop urllib3 from upper-casing percent-encodings ("%2f" stays "%2f": some sites compare a URL byte by byte).
yt-dlp's wrapper hands every other attribute on with self.re.__getattribute__(item), which never reaches the wrapped object's
__getattr__. So streamlink imported FIRST and yt-dlp's networking SECOND = yt-dlp wraps streamlink's wrapper, and _PERCENT_RE.sub
raises AttributeError ("'Urllib3UtilUrlPercentReOverride' object has no attribute 'sub'"). urllib3 2.8.0 calls .sub for every host
name label, so from then on EVERY requests / urllib3 call of that process failed (the hunter's picture checks, cloud render, photo
downloads, proxy tests ...) until it restarted. The other order (yt-dlp first) works: streamlink's wrapper delegates with getattr.
The GTA 6 Farm page made it common: Live now and the Watch live card load streamlink first, and the studio loads yt-dlp later for
any link, footage or script download.

  prime()    yt-dlp's networking imported now, so its patch comes BEFORE streamlink's (yt-dlp inside, streamlink outside: the order
             that works); once per process - later calls read one flag; no yt-dlp on this PC (or a broken one): nothing to do
  check()    True when _PERCENT_RE.sub / .subn / .findall work the way urllib3 calls them (a wrapper's subn keeps "%2f" lower case)
  repair()   a process that got the bad order anyway (an import nobody guarded): ONE wrapper around the real re.Pattern, both
             libraries' intent kept, put in place by one module-attribute swap (another thread sees the old or the new one) + one
             plain line on stderr (the page server's studio_server.log)
  ensure()   prime() + check() + repair() when needed - studio.livesrc calls it before every streamlink import (its _streamlink()),
             the page server, the watcher and the hunter at their start. Never raises.

Plain on purpose: nothing heavy at import (yt-dlp loads only in prime(), urllib3 only in check() / repair()).
tools/urlorder_selftest.py proves the bug without the fix and every case with it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re, sys, threading

SAMPLE, SAMPLE_UP = "a%2fb%2Fc", "a%2Fb%2Fc"              # one lower-case and one upper-case percent-encoding; .sub's answer
SOURCE = r"%[a-fA-F0-9]{2}"                            # urllib3 1.26 / 2.x: _PERCENT_RE's own expression (only if no pattern is found)
_HOLDS = ("_rona_re", "re", "_re_percent_encoding")        # where a wrapper keeps what it wraps: ours, yt-dlp's (instance), streamlink's (class)
_LOCK = threading.Lock()
_ST = {"primed": None, "repairs": 0, "last": None}


def state():
    """{"primed": True | False | None (not tried yet), "repairs": n, "last": the last repair's words | None} - for tests and status"""
    return dict(_ST)


def _say(line):
    try:
        print(f"[net] {line}", file=sys.stderr, flush=True)   # (stderr: a console's --json output stays clean)
    except Exception:                                     # noqa: BLE001 - a closed stream never matters here
        pass


def _url_module(load=True):
    m = sys.modules.get("urllib3.util.url")
    if m is None and load:
        try:
            from urllib3.util import url as m
        except Exception:                                 # noqa: BLE001 - no urllib3: nothing to break
            return None
    return m


# ------------------------------------------------------------------------------------------------ the one correct wrapper
class PercentRe:
    """urllib3's _PERCENT_RE the way BOTH libraries want it: subn() = the string unchanged + the count (never upper-cased); sub,
    findall and the rest = the real pattern's, through a normal getattr. The methods urllib3 calls are real methods of this class
    (not only __getattr__): a wrapper that delegates with __getattribute__ (yt-dlp's) still finds them if it ever wraps this one"""

    def __init__(self, pattern):
        self._rona_re = pattern

    def __getattr__(self, item):
        if item == "_rona_re":                             # (before __init__ ran: never an endless lookup)
            raise AttributeError(item)
        return getattr(self._rona_re, item)

    def subn(self, repl, string, *args, **kwargs):
        return string, self._rona_re.subn(repl, string, *args, **kwargs)[1]

    def sub(self, repl, string, *args, **kwargs):
        return self._rona_re.sub(repl, string, *args, **kwargs)

    def findall(self, string, *args, **kwargs):
        return self._rona_re.findall(string, *args, **kwargs)

    def finditer(self, string, *args, **kwargs):
        return self._rona_re.finditer(string, *args, **kwargs)

    def search(self, string, *args, **kwargs):
        return self._rona_re.search(string, *args, **kwargs)

    def match(self, string, *args, **kwargs):
        return self._rona_re.match(string, *args, **kwargs)

    def fullmatch(self, string, *args, **kwargs):
        return self._rona_re.fullmatch(string, *args, **kwargs)

    def split(self, string, *args, **kwargs):
        return self._rona_re.split(string, *args, **kwargs)

    @property
    def pattern(self):
        return self._rona_re.pattern

    @property
    def flags(self):
        return self._rona_re.flags

    @property
    def groups(self):
        return self._rona_re.groups

    @property
    def groupindex(self):
        return self._rona_re.groupindex

    def __repr__(self):
        return f"PercentRe({self._rona_re!r})"


def _held(obj, name):
    """what `obj` holds under `name` itself - its own __dict__, then its class's - never through a __getattr__ / __getattribute__
    of the wrapper (yt-dlp's would hand the question on to the next one)"""
    try:
        d = object.__getattribute__(obj, "__dict__")
        if name in d:
            return d[name]
    except (AttributeError, TypeError):
        pass
    for k in type(obj).__mro__[:-1]:                      # (never object's own attributes)
        if name in vars(k):
            return vars(k)[name]
    return None


def _wraps(v):
    """a pattern, or a wrapper of one (it defines subn - ours, yt-dlp's and streamlink's all do)"""
    if isinstance(v, re.Pattern):
        return True
    if v is None or isinstance(v, (type, str, bytes, int, float)):
        return False
    return any("subn" in vars(k) for k in type(v).__mro__[:-1])


def inner(obj):
    """the real re.Pattern under the wrappers (ours ._rona_re, yt-dlp's .re, streamlink's class attribute _re_percent_encoding, else
    the one pattern / wrapper another library's wrapper holds) -> re.Pattern | None"""
    seen = set()
    while obj is not None and id(obj) not in seen and len(seen) < 16:   # (a chain of wrappers: never endless)
        if isinstance(obj, re.Pattern):
            return obj
        seen.add(id(obj))
        nxt = next((v for v in (_held(obj, n) for n in _HOLDS) if _wraps(v)), None)
        if nxt is None:                                   # another library's wrapper: the one thing it holds that looks like one
            try:
                own = list(object.__getattribute__(obj, "__dict__").values())
            except (AttributeError, TypeError):
                own = []
            for k in type(obj).__mro__[:-1]:
                own += [v for n, v in vars(k).items() if not n.startswith("__")]
            cands = [v for v in own if _wraps(v) and v is not obj]
            nxt = cands[0] if len(cands) == 1 else None
        obj = nxt
    return None


# ------------------------------------------------------------------------------------------------ prime / check / repair / ensure
def prime():
    """yt-dlp's networking imported now, so its urllib3 patch comes BEFORE streamlink's (once per process; later calls read one
    flag) -> True when yt-dlp's networking is loaded. No yt-dlp (or a broken one): False - streamlink alone is fine. In a process
    that imported streamlink already this import makes the bad order: ensure() repairs it right after (call ensure(), not prime())"""
    v = _ST["primed"]
    if v is not None:
        return v
    with _LOCK:
        if _ST["primed"] is None:
            ok = False
            try:
                import yt_dlp.networking._requests        # noqa: F401 - its import IS the patch
                ok = True
            except ImportError:
                pass                                      # (no yt-dlp, or one without its requests handler: nothing to put first)
            except Exception as e:                        # noqa: BLE001 - a broken yt-dlp never stops streamlink
                _say(f"yt-dlp's networking did not load ({type(e).__name__}) - the download libraries' order is checked instead")
            _ST["primed"] = ok
    return _ST["primed"]


def check():
    """True when urllib3's _PERCENT_RE works the way urllib3 2.x calls it: .sub (every host name label), .subn (paths, queries)
    and .findall on SAMPLE give the answers of the pattern under the wrappers (any urllib3's expression, not only today's) - and a
    wrapper's subn keeps "%2f" lower case (both libraries' intent). urllib3's own pattern with nothing around it (it upper-cases:
    urllib3's normal behaviour), urllib3 not here, or no _PERCENT_RE in this version: True - nothing of the two libraries' to
    break, so repair() never touches it (review 2026-11-17: a pattern that answered SAMPLE differently was "repaired" again at
    every call, one stderr line each)"""
    U = _url_module()
    p = getattr(U, "_PERCENT_RE", None) if U is not None else None
    if p is None or isinstance(p, re.Pattern):
        return True
    up = lambda m: m.group(0).upper()                     # noqa: E731 - urllib3's own replacement
    try:
        a = p.sub(up, SAMPLE)
        b, n = p.subn(up, SAMPLE)
        c = list(p.findall(SAMPLE))
    except Exception:                                     # noqa: BLE001 - the clash: AttributeError ... no attribute 'sub'
        return False
    real = inner(p)
    try:
        want = (real.sub(up, SAMPLE), real.subn(up, SAMPLE)[1], list(real.findall(SAMPLE))) if real is not None else None
    except Exception:                                     # noqa: BLE001 - (no answer from it: today's expression's answers)
        want = None
    return (a, n, c) == (want or (SAMPLE_UP, 2, ["%2f", "%2F"])) and b == SAMPLE


def repair():
    """when check() fails: ONE PercentRe around the innermost real re.Pattern, in place by one module-attribute swap (a thread
    sees the old or the new one) + one plain stderr line -> True when it repaired (False: nothing to repair, no urllib3, or our own
    wrapper is in place already - swapping it for the same one changes nothing: never a swap + a stderr line per call)"""
    U = _url_module()
    if U is None or getattr(U, "_PERCENT_RE", None) is None:
        return False
    with _LOCK:
        if check():
            return False
        cur = U._PERCENT_RE
        if isinstance(cur, PercentRe):
            return False
        found = inner(cur)
        pat = found if found is not None else re.compile(SOURCE)
        U._PERCENT_RE = PercentRe(pat)                    # (the one swap: urllib3 looks the name up at every call)
        _ST["repairs"] += 1
        ok = check()
        last = _ST["last"] = (f"{type(cur).__name__} -> PercentRe({'its own pattern' if found is not None else 'a new pattern'}), "
                              f"{'works' if ok else 'STILL BROKEN'}")
    if ok:
        _say("repaired: yt-dlp and streamlink were loaded in the order that breaks urllib3 (no attribute 'sub') - every download "
             "and check of this process works again")
    else:
        _say(f"tried to repair urllib3's percent pattern and it still fails ({last}) - restart the studio")
    return True


def ensure():
    """prime() + check() + repair() when needed -> True when urllib3's percent pattern works now. Cheap after the first call (a
    flag + a few regex calls on a 9-character string); never raises"""
    try:
        prime()
        if check():
            return True
        repair()
        return check()
    except Exception:                                     # noqa: BLE001 - never a blocker
        return False
