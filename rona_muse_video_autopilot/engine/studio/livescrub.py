# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE TOOLS - log scrubbing (2026-11-17 live test, the audit's finding F): nothing the Live Clip Watcher, its brain or the Livestream
hunter writes into a log may hold a signed Twitch URL, a playback token or an IP address. streamlink 8.6.3 logs "Reloading failed:
Unable to open URL: <url>" (a playlist reload that failed) and "Failed to fetch segment N: ..." (a segment) - Twitch's playlist and
segment URLs carry their signature in the PATH, the usher URL its token (which holds the viewer's IP) in the query; a network error's
own text (urllib3: "host='...ttvnw.net' ... with url: /v1/playlist/<signature>.m3u8") carries them too.

  mask(text)        every line kept, the secrets masked:
                      a URL of Twitch's video hosts (ttvnw.net, jtvnw.net, live-video.net, cloudfront.net, usher / video-weaver /
                      video-edge), of YouTube's (googlevideo.com: its manifest + segment paths carry the viewer's IP and a
                      signature - YouTube Live, 2026-11-18) or an IP address as host -> "<scheme>://*.<domain>/<masked>" (the path
                      and query gone); any other
                      URL -> its query + fragment cut (a user:password@ too); such a host named alone -> "*.<domain>" and every path
                      in that line -> "/<masked>"; a query string ("?a=b...") anywhere; sig= / token= / ... values; Client-ID /
                      Authorization / Cookie values, OAuth / Bearer tokens; IPv4 + IPv6 addresses -> <ip>; runs of 40+ token
                      characters -> <token>
  scrub(text)       one log line (the hunter's hunt.log): mask() of its first line, every "?..." / "#..." cut, <= 200 characters
  install()         this process: stdout + stderr (every print, traceback, warning) and EVERY logging record through mask() - the
                    watch process (studio.livewatch run) and the brain (studio.livebrain.run) call it first thing; idempotent
  install_logs()    EVERY logging record only (stdout / stderr untouched): the page server, where the hunter runs as a thread
                    (studio.livehunt: its thread start, a title call, its console main); idempotent
  FILTER            the logging filter (a record's message, its arguments and its traceback text masked)"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import ipaddress, logging, re, sys, threading

_VIDEO_DOM = re.compile(r"(?i)(?:^|\.)((?:ttvnw|jtvnw|live-video|cloudfront)\.net|googlevideo\.com)$")   # (+ YouTube's video hosts)
_VIDEO_WORD = re.compile(r"(?i)usher|video-weaver|video-edge")
_URL = re.compile(r"(?i)\b((?:https?|wss?|ircs?|rtmps?)://)([^\s/?#'\"<>()\[\],;]*(?:\[[0-9a-f:.%]+\])?[^\s/?#'\"<>()\[\],;]*)"
                  r"([^\s'\"<>()\[\],;]*)")
_BARE_HOST = re.compile(r"(?i)\b(?:[a-z0-9-]+\.)+((?:ttvnw|jtvnw|live-video)\.net|googlevideo\.com)\b")
_PATH = re.compile(r"(?<![\w:.<>/\\])/(?!<masked>)[^\s'\"()<>,;]+")
_QUERY = re.compile(r"\?[^\s'\"<>()?#]*=[^\s'\"<>()]*")
_KV = re.compile(r"(?i)\b(sig|signature|token|access_token|auth_token|refresh_token|nauth|nauthsig|client_secret|secret|password|"
                 r"passwd|api[_-]?key|play_session_id|device_id|x-device-id|session_id)([\"']?\s*[=:]\s*[\"']?)(?!<masked>)"
                 r"[^\s&\"',;)}\]]+")
_HDR = re.compile(r"(?i)\b(client-id|client_id|authorization|cookie|set-cookie|client-integrity|x-api-key)([\"']?\s*[:=]\s*[\"']?)"
                  r"(?!<masked>)[^\s\"',;)}\]]{4,}")
_BEARER = re.compile(r"(?i)\b(oauth|bearer)(\s*[:= ]\s*)(?!<masked>)[A-Za-z0-9._~+/=-]{8,}")
_IP4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_IP6 = re.compile(r"(?<![0-9A-Za-z:.])\[?([0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7})(%[0-9A-Za-z]+)?\]?(?![0-9A-Za-z:])")
_TOKEN = re.compile(r"(?<![A-Za-z0-9_\-+=])[A-Za-z0-9_\-+]{40,}={0,2}(?![A-Za-z0-9_\-+])")


def _video_host(host):
    """the domain of a Twitch / YouTube video host ("ttvnw.net", "googlevideo.com" ...) / "ip" for an address / None"""
    h = host.rsplit("@", 1)[-1]
    h = h[1:h.index("]")] if h.startswith("[") and "]" in h else h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    m = _VIDEO_DOM.search(h)
    if m:
        return m.group(1).lower()
    if _VIDEO_WORD.search(h):
        return "twitch"
    try:
        ipaddress.ip_address(h.split("%", 1)[0])
        return "ip"
    except ValueError:
        return None


def _url(m, hit=None):
    scheme, host, rest = m.group(1), m.group(2), m.group(3)
    if "@" in host:                                       # (a user:password@ before the host)
        host = "<user>@" + host.rsplit("@", 1)[-1]
    dom = _video_host(host)
    if dom:
        if hit is not None:
            hit[0] = True
        port = ""
        h = host.rsplit("@", 1)[-1]
        if h.count(":") == 1 and not h.startswith("["):
            port = ":" + h.split(":", 1)[1]
        shown = "<ip>" if dom == "ip" else ("*." + dom if "." in dom else "*")
        return f"{scheme}{shown}{port}" + ("/<masked>" if rest not in ("", "/") else rest)   # ("/" + an earlier "<masked>": kept)
    return scheme + host + re.split(r"[?#]", rest, 1)[0]


def _ip6(m):
    txt = m.group(1)
    if "::" not in txt and txt.count(":") != 7:
        return m.group(0)
    groups = [g for g in txt.split(":") if g]
    if len(groups) < 2:                                   # ("::1", "d::" - the loopback, a C++ "std::")
        return m.group(0)
    try:
        ipaddress.IPv6Address(txt)
    except ValueError:
        return m.group(0)
    return m.group(0).replace(txt + (m.group(2) or ""), "<ip>")


def _line(s):
    hit = [False]
    s = _URL.sub(lambda m: _url(m, hit), s)
    bare = _BARE_HOST.search(s)
    named = _VIDEO_WORD.search(_URL.sub("", s)) and re.search(r"(?i)host=|url:", s)
    if bare or named:                                     # (a Twitch video host named without its scheme: urllib3's "host='...'")
        hit[0] = True
        s = _BARE_HOST.sub(lambda m: "*." + m.group(1).lower(), s)
    if hit[0]:                                            # (a Twitch video host in this line: every path in it goes - urllib3's
        s = _PATH.sub("/<masked>", s)                     #  "with url: /v1/playlist/<signature>.m3u8" names its host apart)
    s = _QUERY.sub("", s)
    s = _KV.sub(lambda m: m.group(1) + m.group(2) + "<masked>", s)
    s = _BEARER.sub(lambda m: m.group(1) + m.group(2) + "<masked>", s)
    s = _HDR.sub(lambda m: m.group(1) + m.group(2) + "<masked>", s)
    s = _IP4.sub("<ip>", s)
    s = _IP6.sub(_ip6, s)
    s = _TOKEN.sub("<token>", s)
    return s


def mask(text):
    """text with every secret masked, its lines kept (see the docstring)"""
    s = str(text if text is not None else "")
    if not s:
        return s
    try:
        return "\n".join(_line(x) for x in s.split("\n"))
    except Exception:                                     # noqa: BLE001 - a scrubber never breaks a log: nothing of it then
        return "<a line that could not be scrubbed>"


def scrub(text):
    """one line safe for a log: its first line masked, every URL query / fragment cut (a playback token carries the viewer's IP),
    <= 200 characters"""
    s = str(text or "").strip()
    s = s.splitlines()[0] if s else ""
    s = mask(s)
    s = re.sub(r"[?#]\S*", "", s)
    return s[:200]


# ------------------------------------------------------------------------------------------------ the process-wide hooks
class ScrubFilter(logging.Filter):
    """a logging filter: the record's message (its arguments filled in), its traceback and stack text masked - it never drops one"""

    def filter(self, record):
        if getattr(record, "_rona_scrubbed", False):
            return True
        try:
            msg = record.getMessage()
        except Exception:                                 # noqa: BLE001
            msg = str(record.msg)
        record.msg, record.args = mask(msg), None
        try:
            if record.exc_info and not record.exc_text:
                record.exc_text = logging.Formatter().formatException(record.exc_info)
            if record.exc_text:
                record.exc_text = mask(record.exc_text)
            if record.stack_info:
                record.stack_info = mask(record.stack_info)
        except Exception:                                 # noqa: BLE001
            pass
        record._rona_scrubbed = True
        return True


FILTER = ScrubFilter()


class _Stream:
    """sys.stdout / sys.stderr through mask(): whole lines (a line per thread is held until its newline - two threads never glue
    their halves into one line, a secret is never split over two writes); flush() writes a thread's open half-line"""

    _rona_scrub = True

    def __init__(self, raw):
        self._raw, self._buf, self._lk = raw, {}, threading.Lock()

    def write(self, s):
        if not s:
            return 0
        s = str(s)
        k = threading.get_ident()
        with self._lk:
            buf = self._buf.get(k, "") + s
            if "\n" in buf:
                done, _, buf = buf.rpartition("\n")
                self._raw.write(mask(done) + "\n")
            if buf:
                self._buf[k] = buf
            else:
                self._buf.pop(k, None)
        return len(s)

    def writelines(self, lines):
        for ln in lines:
            self.write(ln)

    def flush(self):
        k = threading.get_ident()
        with self._lk:
            buf = self._buf.pop(k, "")
            if buf:
                self._raw.write(mask(buf))
        try:
            self._raw.flush()
        except Exception:                                 # noqa: BLE001
            pass

    def close_all(self):
        with self._lk:
            rest, self._buf = list(self._buf.values()), {}
            for b in rest:
                self._raw.write(mask(b))
        self.flush()

    def __getattr__(self, name):                          # (encoding, fileno, isatty, reconfigure, buffer ... of the real stream)
        return getattr(self._raw, name)


_OLD_FACTORY = []
_INSTALL_LOCK = threading.Lock()


def install():
    """this process's stdout + stderr and every logging record go through mask() (the watch + the brain processes, first thing).
    Idempotent. Handlers made later (logging.basicConfig after this call, a library's own) write through the wrapped streams, and the
    record factory masks every record whatever handler it reaches"""
    for name in ("stdout", "stderr"):
        st = getattr(sys, name, None)
        if st is not None and not getattr(st, "_rona_scrub", False):
            setattr(sys, name, _Stream(st))
    install_logs()


def install_logs():
    """every logging record of this process through mask() - the record factory + the filter on the root handlers and on
    logging.lastResort - WITHOUT touching stdout / stderr: the page server, where the Livestream hunter runs as a thread (its
    studio_server.log tail goes into every bug report; 2026-11-17 review of the fixes, finding 4), and the hunter's console. Idempotent"""
    with _INSTALL_LOCK:                                   # (the server's threads: the heartbeat's and the round's may come at once)
        if not _OLD_FACTORY:
            old = logging.getLogRecordFactory()
            _OLD_FACTORY.append(old)

            def factory(*a, **k):
                rec = old(*a, **k)
                FILTER.filter(rec)
                return rec
            logging.setLogRecordFactory(factory)
            import atexit
            atexit.register(_flush_all)                   # (a half-line still held at the end is written, masked)
        for h in list(logging.getLogger().handlers) + [logging.lastResort]:
            if h is not None and FILTER not in getattr(h, "filters", []):
                h.addFilter(FILTER)


def _flush_all():
    for name in ("stdout", "stderr"):
        st = getattr(sys, name, None)
        if getattr(st, "_rona_scrub", False):
            try:
                st.close_all()
            except Exception:                             # noqa: BLE001
                pass
