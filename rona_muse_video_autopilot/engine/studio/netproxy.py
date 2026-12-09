# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Download proxies (optional) - only for members whose home internet YouTube has flagged ("confirm you're not a bot", only 360p
even with fresh cookies). The member pastes them once, on the page (Download proxies, at the top of HOME) or in .env:

  RONA_PROXY=http://user:pass@host:port        ("host:port:user:pass", "user:pass:host:port" and a row of a seller's table - IP, port,
                                              user, password with tabs / spaces / ; / , between them - are rewritten)
  RONA_PROXIES=http://user2:pass@host:port     more proxies = more download LANES (one RONA_PROXIES line each, or comma separated)
  RONA_LANES_DIRECT=1                          also use the home connection as a lane (off by default once proxies exist)
  RONA_MAX_LANES=5                             the most lanes used at once (1-10, default 5): the first ones saved; more stay
                                              saved, unused (the page / status / test say "using N of M proxies")
  RONA_FETCH_LANES=1                           the footage fetch of ONE video on one lane, as before (default: on every free
                                              lane at once; a number = at most that many)
  RONA_WEB_VIA_PROXY=1                         the footage step's OTHER web traffic too (website screenshots, web image search,
                                              Wikipedia / Commons / Openverse photos, picture downloads) only through the proxies,
                                              never the home internet; no proxy saved = those shots get a photo / card instead
                                              (web_guard(); a member's request, 2026-11-11). Gemini, GitHub, the licence check-in
                                              and localhost are not footage traffic: never routed. Off by default.

Empty or missing = no proxy: every download works exactly as before. A RESIDENTIAL proxy (YouTube blocks datacenter ones too) with a
STICKY session (same IP for 10-30 min: a YouTube stream link only plays from the IP that looked it up). http:// (https:// is saved as
http://, the address providers give for HTTP(S) proxies) or SOCKS5 - socks5:// / socks5h://, with or without a login (2026-10-30:
some providers sell only SOCKS5). ffmpeg, urllib and requests (no PySocks here) can't speak SOCKS: every client is given the local
relay (relay() below), whose leg to the proxy speaks SOCKS5 itself (_socks_open: RFC 1928 + 1929, a few lines, no new dependency).
Only YouTube traffic goes through it (yt-dlp options, ffmpeg reading a YouTube stream, youtube / googlevideo / ytimg URLs), never
GitHub, Gemini, Wikimedia or localhost. The password lives only in the member's .env: everything shown is user:***@host:port.

LANES - one per proxy (one IP), each at today's polite pace: studio.rushes spreads a video's films over the free lanes (one download
at a time per lane, 6 s apart), studio.fetch takes ONE free lane for its whole run - so two videos made at once (two agents) download
through two IPs, and one IP never carries two jobs (with ONE proxy the second job waits for it). 2026-10-30: a footage fetch
runs ONE video's shots on every free lane at once (one worker per lane, whole shots each; take_live() tests a lane before it gets
work; RONA_FETCH_LANES=1 = one lane as before), cookies.txt only on the home lane. The page's link downloads
(studio.linkdl: podcast / stream / reference links) take a free lane INSIDE the YouTube lock without waiting (run_lane(wait=0); all
busy = the first proxy's lane ridden unlocked, with its own login when it has one). A lane is held PC-wide with a lock
file in .lanes/ (created with O_EXCL; stale when its process is gone, or it was not refreshed for 300 s - 2 h while its process is
alive (a sleeping laptop); refreshed every 60 s while held) - take() / release() / run_lane() / light(). A job waiting for a lane
says so in .lanes/, and a rushes download holding several lanes gives one back after its current film.
A lane's id is an HMAC of its whole address (password included: providers like IPRoyal put the sticky session in it) with a random
salt kept in .lanes/salt, so the password never shows in a file name. Several identical masked labels get " #2", " #3".
cookies.txt (one Google login) rides on ONE lane per video at a time; the other lanes of that video download without it (one login
on several IPs at once looks like stolen cookies) - RONA_LANES_COOKIES=all gives it to every lane.
AdsPower: `adspower list | use <profile id> ...` adds the proxies of AdsPower profiles as lanes (studio/adspower.py).

  python -m studio.netproxy status        the saved proxies (masked) and the lanes in use
  python -m studio.netproxy set           paste one hidden - in the member's OWN terminal (Claude never types it); every other
                                          line of .env stays byte for byte
  python -m studio.netproxy add           one more lane (hidden paste, own terminal)
  python -m studio.netproxy import <file or folder> [--test] [--delete] [--replace]
                                          the proxies in the member's .txt (a folder: its .txt files), never shown - only counts and
                                          masked lanes; added to the saved ones (--replace: they become the list); --test then tests
                                          them; --delete removes the file once all its lines were read (it holds the password)
  python -m studio.netproxy clear         remove every proxy (downloads go straight out again)
  python -m studio.netproxy test [<lane n>]
                                          per lane: your IP without / with it (3 checks: sticky?) + ONE YouTube check -> plain verdict
                                          (<lane n> = that lane only - the page's Test on one proxy's box; Test all = every lane;
                                          each lane's last verdict is kept in .lanes/tests.json and shown on its box)
  python -m studio.netproxy direct on|off your own internet as one more lane (only when YouTube does not block it)
  python -m studio.netproxy web on|off    the footage step's OTHER web traffic (screenshots, image search, photos) only through the
                                          proxies (RONA_WEB_VIA_PROXY; none saved = a photo / card for those shots, never home)
  python -m studio.netproxy adspower list | use <profile id> [...] [--cookies <profile id>]
  python -m studio.netproxy cookies <lane n> <cookies.txt | off>
                                          that lane's OWN YouTube login (a spare account logged in through that proxy - an
                                          AdsPower lane too: the file exported in that profile's browser); the
                                          home cookies.txt or a copy of it is refused (compared by salted fingerprints only:
                                          one login on two IPs = bot checks); status / test flag such a lane. The same spare
                                          account on several lanes is allowed (Rona, 2026-10-26: its own spare account per
                                          proxy is the best setup, sharing works): every lane uses its own saved login file,
                                          status / the page say it as a calm INFO line, and a lane that FAILS (bot check,
                                          block, no video) while it shares its login gets ONE hint per run (hint_once): give
                                          it its own spare account. `import --replace`, `set` and a re-pasted proxy keep each
                                          lane's login (_carry); one that no new session could be given is kept 30 days in
                                          .lanes/lost/ and said, with how to give it back (lost_logins).

In code: apply(opts) on every yt-dlp options dict, ffmpeg_env() for ffmpeg reading a YouTube stream URL, check() before a run's
YouTube calls and explain(e) / failed(e) on their errors (a dead proxy is said ONCE in plain words, instead of slowly failing every
shot), proxies(url) (requests) / urlopen(url) (urllib) for any other call to a YouTube host, as_http(p) for a proxy handed to an
HTTP client by hand (p itself, the local relay for a SOCKS5 one). They all use the lane of the current
thread (using(lane) / run_lane(what)), else the first saved proxy. apply() / proxies() / urlopen() also load the system
certificate store once (_trust: antivirus HTTPS scanning). home_lane(): is the home connection a download lane - asked before
any YouTube call made on it on purpose (apply(force_direct=True)). mark_slow(why): studio.fetch sets a throttled lane aside like a dead
one. login_clash(file) / login_lanes(file) / login_warnings(): a lane login that is the home account (or another lane's);
login_groups() / shared_with(n): lanes whose logins are one spare account (allowed), shared_hint(n) / hint_once(e): the one line
said when such a lane fails (is_block(e): a bot check, "sign in to confirm", 403 / 429, only 360p / no video - never digits inside
a video id or a URL, a private / members-only / removed video, or the proxy's own answer before any YouTube call: _why_ip()).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import atexit, base64, contextlib, hashlib, hmac, json, os, re, secrets, sys, threading, time, uuid
from urllib.parse import quote, unquote, urlsplit
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)
from studio import cookiecopy  # noqa: E402  (the temp copies of a YouTube login: made, recorded, dropped and swept there - M-04)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# RONA_NETPROXY_ENV: a selftest's own .env for this process AND its children (tools/cloud_export_selftest.py: a copy of this PC's .env
# without its RONA_CLOUD_UNLOCK lines - a tester's RONA_CLOUD_UNLOCK=0 there would lock the runs it starts); never set for a member
ENV_FILE = os.environ.get("RONA_NETPROXY_ENV") or os.path.join(ROOT, ".env")
KEY, KEYS, DIRECT = "RONA_PROXY", "RONA_PROXIES", "RONA_LANES_DIRECT"
WEB = "RONA_WEB_VIA_PROXY"                                             # the footage step's other web traffic only through the proxies
WEB_NEVER = ("github.com", "githubusercontent.com", "workers.dev", "generativelanguage.googleapis.com", "anthropic.com",
             "pypi.org", "pythonhosted.org", "npmjs.org")              # not footage traffic: never routed by web_guard()
SOCKS = ("socks5", "socks5h")                                         # socks5h: the proxy looks the host names up (socks5: this PC)
MAXL, MAXL_DEFAULT, MAXL_TOP = "RONA_MAX_LANES", 5, 10                # the most lanes at once (never 30 downloads at once)
YT_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com", "ytimg.com", "ggpht.com",
            "youtubei.googleapis.com", "youtube.googleapis.com")      # NOT googleapis.com as a whole: Gemini lives there
IP_URL = "https://api64.ipify.org?format=json"
IP_URLS = (IP_URL, "https://ident.me", "https://icanhazip.com")     # dual-stack names: a proxy that exits on IPv6 gets its IPv6
#   back (2026-11-06, a member's report: the old IPv4-only names - checkip.amazonaws.com, api.ipify.org, ipinfo.io - failed every
#   such proxy while YouTube worked through it). 3 networks (Linode, Hetzner, Cloudflare): some proxy networks hang on one of them
#   (Cloudflare drops some Canadian ISP ranges) while YouTube runs 4K through them
YT_PING = "https://www.youtube.com/generate_204"                     # YouTube's empty page: does the proxy answer at all?
TEST_VIDEO = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"            # Big Buck Bunny (Blender, CC-BY): always up, has 1080p
SLOW_S, YT_SLOW_S, CHECK_S = 10, 45, 15
YT_RETRY_S = 3                                                      # a thin / empty YouTube answer in a test is asked again after it
FIX = "python -m studio.netproxy test, or fix / remove it under 'Download proxies' on the studio page (at the top of HOME)"
_IS = re.compile(rb"\s*(?:export\s+)?RONA_PROXY\s*=")
_ISM = re.compile(rb"\s*(?:export\s+)?RONA_PROXIES\s*=")
_HOST = re.compile(r"^(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)*[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$|^[0-9A-Fa-f:.]+$")
_LOCK = threading.Lock()
_STATE = {}                  # proxy url -> (why it is down, '' = it works; when): check() / failed() remember it

LANE_DIR = os.path.join(ROOT, ".lanes")                               # git-ignored: lock files + AdsPower download-account cookies
STALE_S, LIVE_S, BEAT_S, HANDOVER_S, POLL_S = 300, 7200, 60, 6, 3
_TL = threading.local()      # .box = {"lane", "swap", "what"}: the lane this thread downloads through
_HELD = {}                   # lane id -> token of the lock file this process holds
_HB = []                     # the heartbeat thread (started with the first lock)
_HLOCK, _PLOCK = threading.Lock(), threading.Lock()
_SALT, _ME, _K32 = {}, [], []  # lane folder -> its salt; this process's start time (pid reuse check); Windows kernel32


def say(*a):
    """print(*a) as ONE line even while several lanes print at once (threads never mix two lines)"""
    with _PLOCK:
        sys.stdout.write(" ".join(map(str, a)) + "\n")
        sys.stdout.flush()


# ------------------------------------------------------------------ reading the setting
def _value(line):
    v = line.split(b"=", 1)[1].strip().decode("utf-8", "replace")
    if v[:1] in ("'", '"'):
        return v[1:].split(v[0], 1)[0].strip()
    return re.split(r"\s+#", v, 1)[0].strip()


def _comment(line):
    """the '# ...' after a value ('adspower:<profile id>' marks a lane imported from AdsPower)"""
    v = line.split(b"=", 1)[1].strip().decode("utf-8", "replace")
    if v[:1] in ("'", '"'):
        p = v[1:].split(v[0], 1)
        m = re.search(r"#\s*(.*)$", p[1]) if len(p) > 1 else None
    else:
        m = re.search(r"\s#\s*(.*)$", v)
    return m.group(1).strip() if m else ""


def _lines():
    try:
        return open(ENV_FILE, "rb").read().splitlines()
    except OSError:
        return []


def _get(name):
    """a plain .env setting (the last line wins, like python-dotenv), else the environment"""
    return _where(name)[0]


def _where(name):
    """(value, where) of a plain setting: (.env's last line, ".env") - an empty line there counts too, it beats the environment -,
    else (the environment's, "environment"), else ("", ""). The PC switches (studio.enc.SWITCHES) are read through it at every
    step, and gpu_setup check / preflight / app.status pc say where a set one comes from (overheat Ship A, 2026-11-12: a member's
    switches were environment-only, so a forgotten Windows user variable kept a path off with nothing to show it)"""
    pat = re.compile(rb"\s*(?:export\s+)?" + re.escape(name.encode()) + rb"\s*=")
    hits = [_value(l) for l in _lines() if pat.match(l)]
    if hits:
        return hits[-1], ".env"
    v = os.environ.get(name, "").strip()
    return (v, "environment") if v else ("", "")


def _is_on(name):
    """a yes / no switch (RONA_NO_NVENC, RONA_NO_HWDEC, RONA_NO_SUBJECT_FILMS ...) read through _get: set and not 0 / false / no / off
    (a member who writes RONA_NO_NVENC=0 means "not off")"""
    return _get(name).strip().lower() not in ("", "0", "false", "no", "off")


def _raw():
    """(value, where it came from). The .env line wins over the environment: the page and the CLI edit .env, and a long-running
    process may still hold an old copy that python-dotenv put in os.environ."""
    try:
        data = open(ENV_FILE, "rb").read()
    except OSError:
        data = b""
    hits = [_value(l) for l in data.splitlines() if _IS.match(l)]
    if hits:
        return hits[-1], ".env"                                         # the last line wins, like python-dotenv
    v = os.environ.get(KEY, "").strip()
    return (v, "the RONA_PROXY environment variable") if v else ("", "")


def _split(s):
    """scheme, user, password, host, port, has_password - split by hand (a raw password may hold @ / : # ?)"""
    scheme, sep, rest = s.partition("://")
    if not sep:
        scheme, rest = "", s
    auth, _, hostport = rest.rpartition("@")
    hostport = hostport.split("/", 1)[0]
    if hostport.startswith("["):
        host, _, port = hostport[1:].partition("]")
        port = port.lstrip(":")
    else:
        host, _, port = hostport.rpartition(":")
        if not host:
            host, port = port, ""
    user, colon, pw = auth.partition(":")
    return scheme.lower(), user, pw, host, port, bool(colon)


def _norm(raw):
    """the pasted text -> http://user:pass@host:port with user / password %-encoded ('' = none). A row of a proxy seller's table
    works too (IP, port, user, password with tabs / spaces / ; / , / | between them; more columns after are ignored): _row().
    Every format that worked before reads exactly as before (it is tried first). ValueError never echoes it."""
    s = s0 = (raw or "").strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        s = s[1:-1].strip()
    if not s:
        return ""
    try:
        return _norm1(s)
    except ValueError as e:
        b = _row(s0) or (_row(s) if s != s0 else "")                    # s0: a CSV row "ip","port",... keeps its quotes
        if not b:
            if str(e) in (_SPACES, _NEEDS) and re.search(r"[\s;,|]", s):
                raise ValueError(_ROWERR) from None                     # columns, but no host + port in them
            raise
        try:
            return _norm1(b)
        except ValueError as e2:                                        # say what is wrong with the line, not with one column
            raise (e if str(e2) == _NEEDS else e2) from None


_NEEDS = "The proxy address needs a host and a port, like http://user:pass@host:port"
_SPACES = "Paste the proxy address on one line, without spaces"
_ROWERR = "Can't find the host and the port in it - a row needs the IP (or host), the port, then the user and the password"


def _port(c):
    return c.isascii() and c.isdigit() and 0 < int(c) < 65536


def _hostlike(c):
    """an IP (v4 / v6, [v6]), a host name with a dot, or localhost -> the host ('' = not one: a user name, a password, a word)"""
    import ipaddress
    c = c[1:-1] if c[:1] == "[" and c[-1:] == "]" else c
    try:
        ipaddress.ip_address(c)
        return c
    except ValueError:
        pass
    if c.lower() == "localhost" or ("." in c and _HOST.match(c) and not c.replace(".", "").isdigit()):
        return c
    return ""


_SEPS = ("\t", ";", "|", ",", None)                                    # None = runs of spaces


def _row(s):
    """one row of a proxy seller's table -> 'user:pass@host:port' (%-encoded) for _norm1, '' when s is not one. Columns: host (or
    IP), port, user, password - or host:port in one column, user:pass in one column, user + password BEFORE the host when nothing
    follows the port, or a whole proxy address in the first column; more columns (country, expiry date, ...) are ignored, and a
    type column that says SOCKS5 (or socks5h) makes it a SOCKS5 proxy. Each separator is tried in turn (a password may hold another
    one)."""
    for sep in _SEPS:
        if sep is not None and sep not in s:
            continue
        cells = [c.strip() for c in (s.split(sep) if sep else s.split())]
        cells = [c[1:-1].strip() if len(c) >= 2 and c[0] == c[-1] and c[0] in "'\"" else c for c in cells]    # CSV quotes
        if len(cells) < 2:
            continue
        b = _cells(cells)
        if b:
            return b
    return ""


def _cells(cells):
    kind = next((c.lower() for c in cells if c.lower() in SOCKS), "")     # a type column saying SOCKS5: a SOCKS5 proxy
    cells, pre = [c for c in cells if c.lower() not in SOCKS], (kind + "://" if kind else "")
    host = port = None
    for i, c in enumerate(cells):
        m = re.fullmatch(r"\[([0-9A-Fa-f:.]+)\]:(\d{1,5})|([^\[\]@/\s:]+):(\d{1,5})", c)          # host:port in one column
        if m and _hostlike(m.group(1) or m.group(3)) and _port(m.group(2) or m.group(4)):
            host, port, before, after = m.group(1) or m.group(3), m.group(2) or m.group(4), cells[:i], cells[i + 1:]
            break
        if i + 1 < len(cells) and _hostlike(c) and _port(cells[i + 1]):
            host, port, before, after = _hostlike(c), cells[i + 1], cells[:i], cells[i + 2:]
            break
    if host is None:                                                    # a whole address first, notes after it
        full = [c for c in cells if c]
        b = next((c for c in full if "://" in c), None) or next((c for c in full if _ok1(c)), "")
        return pre + b if b and "://" not in b else b
    if any(after):
        auth = after
    elif len(before) == 2 and all(before) or len(before) == 1 and ":" in before[0]:
        auth = before                                                   # user, password, host, port (nothing after the port)
    else:
        auth = []                                                       # a row number / country before the host: no login
    user, pw = (auth + ["", ""])[:2]
    if ":" in user:                                                     # user:pass in one column (a user name never holds ':')
        user, pw = user.split(":", 1)
    if any(ord(ch) < 32 for ch in user + pw):
        raise ValueError("A user name or password holds a hidden character - copy that line again from your provider")
    q = lambda x: quote(x, safe="")
    auth = (q(user) + (":" + q(pw) if pw else "") + "@") if (user or pw) else ""
    return f"{pre}{auth}{'[' + host + ']' if ':' in host else host}:{int(port)}"


def _ok1(s):
    try:
        return bool(_norm1(s))
    except ValueError:
        return False


def _norm1(s):
    """one proxy in the formats pasted so far: http(s)://user:pass@host:port, socks5(h)://user:pass@host:port, host:port:user:pass,
    user:pass:host:port, host:port (no scheme = http://)"""
    if any(c.isspace() or ord(c) < 32 for c in s):
        raise ValueError(_SPACES)
    m = re.match(r"([A-Za-z][A-Za-z0-9+.-]*)://", s)
    scheme, body = (m.group(1).lower(), s[m.end():]) if m else ("http", s)
    if scheme.startswith("socks") and scheme not in SOCKS:
        raise ValueError("Only SOCKS5 proxies work here: start the address with socks5:// (or paste the http:// address of the same "
                         "proxy, if your provider has one)")
    if scheme not in ("http", "https") + SOCKS:
        raise ValueError("The proxy address must start with http:// or socks5:// (copy it as your proxy provider shows it)")
    if "[" not in body and not re.search(r"@[^@:/\[\]]+:\d+/?$", body):      # not user:pass@host:port: a provider's colon list?
        p = body.split(":")
        if len(p) >= 4 and p[1].isdigit() and _HOST.match(p[0]):          # host:port:user:pass (the password may hold : or @)
            body = f"{p[2]}:{':'.join(p[3:])}@{p[0]}:{p[1]}"
        elif len(p) == 4 and p[3].isdigit() and "@" not in body:          # user:pass:host:port
            body = f"{p[0]}:{p[1]}@{p[2]}:{p[3]}"
    _, user, pw, host, port, has_pw = _split("http://" + body)
    if not host or not _HOST.match(host) or not _port(port):
        raise ValueError(_NEEDS)
    if scheme in SOCKS and max(len(unquote(user).encode("utf-8")), len(unquote(pw).encode("utf-8"))) > 255:
        raise ValueError("SOCKS5 takes a user name and a password of up to 255 characters each - use the http:// address of the "
                         "same proxy")                                  # RFC 1929: one length byte each
    q = lambda x: quote(unquote(x), safe="")
    auth = (q(user) + (":" + q(pw) if has_pw else "") + "@") if (user or has_pw) else ""
    scheme = scheme if scheme in SOCKS else "http"                      # https:// too: same proxy, ffmpeg needs http
    return f"{scheme}://{auth}{'[' + host + ']' if ':' in host else host}:{int(port)}"


def _ok(s):
    try:
        return bool(_norm(s))
    except ValueError:
        return False


def _pieces(v, keep=()):
    """one RONA_PROXIES value -> its proxies (comma separated; a comma inside one password keeps the value whole)"""
    v = (v or "").strip()
    parts = [p.strip() for p in v.split(",") if p.strip()]
    if len(parts) > 1 and all(p in keep or _ok(p) for p in parts):
        return parts
    return [v] if v else []


def _entries():
    """(raw value, comment, which setting) of every saved proxy: the RONA_PROXY line first, then each RONA_PROXIES value. As for
    RONA_PROXY, any RONA_PROXIES line in .env (even an empty one) beats an old copy in the environment."""
    lines, out = _lines(), []
    one = [l for l in lines if _IS.match(l)]
    v, c = (_value(one[-1]), _comment(one[-1])) if one else (os.environ.get(KEY, "").strip(), "")
    if v:
        out.append((v, c, KEY))
    more = [l for l in lines if _ISM.match(l)]
    if more:
        out += [(p, _comment(l), KEYS) for l in more for p in _pieces(_value(l))]
    else:
        out += [(p, "", KEYS) for line in os.environ.get(KEYS, "").splitlines() for p in _pieces(line)]
    return out


def _cur():
    b = getattr(_TL, "box", None)
    return b["lane"] if b else None


def proxy():
    """the proxy URL this thread downloads through ('' = none: behaviour exactly as before): its lane (using / run_lane), else the
    first saved proxy. An unusable value counts as none (status() says why)."""
    ln = _cur()
    if ln is not None:
        return ln["proxy"]
    return first()


def first():
    """the first saved proxy ('' = none), whatever lane this thread rides: the IP a job goes through when it has no lane"""
    try:
        u = _norm(_raw()[0])
    except ValueError:
        u = ""
    if u:
        return u
    for raw, _, w in _entries():
        if w == KEYS and _ok(raw):
            return _norm(raw)
    return ""


def masked(url=None):
    """user:***@host:port - the only form a proxy is ever shown in (a user name alone may be the secret token: ***@host:port)"""
    u = proxy() if url is None else url
    if not u:
        return ""
    try:
        scheme, user, pw, host, port, has_pw = _split(_norm(u))
    except ValueError:
        return "(hidden - not a valid proxy address)"
    auth = (f"{unquote(user)}:***@" if user and has_pw else "***@") if (user or has_pw) else ""
    return f"{scheme}://{auth}{'[' + host + ']' if ':' in host else host}:{port}"


def _scrub1(t, u):
    try:
        scheme, user, pw, host, port, has_pw = _split(u)
    except Exception:
        return t
    t = t.replace(u, masked(u))
    secret = pw if has_pw else user
    for s in sorted(dict.fromkeys(x for x in (secret, unquote(secret), quote(unquote(secret), safe="")) if x), key=len, reverse=True):
        t = (t.replace(s, "***") if len(s) >= 6 else                   # a very short one only as a whole word ("e" in "YouTube")
             re.sub(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9])", "***", t))
    return t


def scrub(text, url=None):
    """text with every trace of a proxy password / token replaced by *** (for errors before they are shown): the given proxy, else
    every saved one (an error may come from any lane)"""
    t = str(text)
    urls = [url] if url is not None else dict.fromkeys([proxy()] + [l["proxy"] for l in lanes(every=True)])
    for u in urls:
        if u:
            t = _scrub1(t, u)
    return t


# ------------------------------------------------------------------ using it
def apply(opts, force_direct=False, login=True):
    """yt-dlp options dict -> the same dict with "proxy" = this thread's proxy (the member's setting wins over one the caller put
    in), given as the local relay (relay() below: yt-dlp's own ffmpeg downloader then gets through too - a SOCKS5 proxy as well -
    and the password never reaches a command line). Unchanged when no proxy is set or force_direct=True. Loads the system
    certificate store first (_trust: antivirus HTTPS scanning). login=False: a call that carries no YouTube login at all (a flat
    search - studio.nichefinder._flat_on, bug mwo6h70m): the lane's own login is not copied for it (a copy no YoutubeDL uses
    would only wait in the temp folder - security report 1, M-04)."""
    _trust()
    if not force_direct:
        p = proxy()
        if p:
            opts["proxy"] = relay(p)
        if login and lane_cookies():                     # this lane (outside a lane: the first proxy's) has its OWN YouTube login: never
            opts.update(with_lane_login(opts))           # the home cookies.txt through it (members' Claude patched shorts / shorts_reverse
                                                         # / scripter for this, 2026-10-24)
        else:                                            # no login of its own (any more) / none for this call: this thread's temp copy
            cookiecopy.settle()                          # of a login the member took off goes with this call (security report 1, M-04)
    return opts


def ffmpeg_env():
    """env= for an ffmpeg that reads a YouTube stream URL: the URL is tied to the IP that looked it up, so ffmpeg must use the same
    proxy - through the local relay (ffmpeg's own CONNECT names the proxy as Host: proxies that route by Host never reached YouTube,
    so every b-roll cut failed). None = inherit (no proxy: as before)."""
    p = proxy()
    if not p:
        return None
    env = dict(os.environ)
    env["http_proxy"] = env["HTTP_PROXY"] = relay(p)
    return env


# ------------------------------------------------------------------ local relay for ffmpeg / yt-dlp (2026-10-22)
# ffmpeg asks a proxy for a tunnel with "CONNECT www.youtube.com:443" but sends "Host: <the proxy's own address>"; residential / ISP
# proxies that route by Host answer with a dead tunnel, so no clip could be cut. The relay listens on 127.0.0.1 only (one per proxy,
# a few daemon threads in this process), re-sends every request to the real proxy with the RIGHT Host + the login, then pipes bytes.
_RELAYS, _RELAY_LOCK = {}, threading.Lock()


def _read_head(s, limit=65536):
    buf = b""
    while b"\r\n\r\n" not in buf and len(buf) < limit:
        d = s.recv(4096)
        if not d:
            break
        buf += d
    return buf


def _pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(2)
            except OSError:
                pass


# SOCKS5 (2026-10-30: some providers sell only SOCKS5 - a member's Canadian residential one). The relay's leg to such a proxy speaks
# it (RFC 1928 greeting + CONNECT, RFC 1929 user / password): every client keeps talking HTTP to the relay. socks5h:// hands the
# proxy the host NAME, socks5:// this PC's IPv4 for it (as curl / requests do; the name when it has none) - and the name after all
# once the proxy can't reach that IPv4 (one that exits to the internet on IPv6: _socks_open, 2026-11-06). The proxy's own failure
# becomes the relay's HTTP answer (SocksError.status + its words: 407 a refused login, 403 its rules, 502 / 504 the rest), which
# yt-dlp, ffmpeg, urllib and requests all pass on as "Tunnel connection failed: 407 SOCKS5 proxy refused the login (...)" - _why
# reads those words. _check1 does the same handshake straight away (no relay).
_S5 = {1: "general SOCKS server failure", 2: "connection not allowed by ruleset", 3: "Network unreachable", 4: "Host unreachable",
       5: "Connection refused", 6: "TTL expired", 7: "Command not supported", 8: "Address type not supported"}   # yt-dlp's words
SOCKS_HELLO_S = 8            # the connection to a SOCKS5 proxy + its greeting / login: answered at once by a working one - and before
#                              the 10 s of the Test's requests, so a dead one is "can't reach the proxy", never "too slow"


class SocksError(OSError):
    """a SOCKS5 proxy's own failure in plain words (_socks_open); .status = the HTTP status the relay answers with"""

    def __init__(self, status, text):
        super().__init__(text)
        self.status = status


def is_socks(p):
    return (p or "").lower().startswith(tuple(s + "://" for s in SOCKS))


def as_http(p):
    """the proxy address an HTTP client is given for proxy p: p itself (http://), the local relay for a SOCKS5 one (ffmpeg / urllib
    can't speak SOCKS, requests only with PySocks); '' = no proxy"""
    return relay(p) if is_socks(p) else (p or "")


def _recv(s, n):
    b = b""
    while len(b) < n:
        d = s.recv(n - len(b))
        if not d:
            raise ConnectionError("closed")
        b += d
    return b


def _oserr(e):
    """the words for a connection that could not be made (Windows says them in its own language: the codes decide)"""
    m = f"{type(e).__name__} {e}".lower()
    return ("no such host" if isinstance(e, __import__("socket").gaierror) or "11001" in m or "getaddrinfo" in m else
            "connection refused" if isinstance(e, ConnectionRefusedError) or "10061" in m else "unreachable")


def _s5addr(scheme, host, port, by_name=False):
    """the CONNECT address: an IP as it is; a name as the name for socks5h:// (and by_name), this PC's IPv4 for it for socks5://
    (else the name)"""
    import ipaddress, socket
    ip = None
    with contextlib.suppress(ValueError):
        ip = ipaddress.ip_address(host)
    if ip is None and scheme == "socks5" and not by_name:
        with contextlib.suppress(OSError, UnicodeError, ValueError, IndexError):
            ip = ipaddress.ip_address(socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0])
    if ip is not None:
        return (b"\x01" if ip.version == 4 else b"\x04") + ip.packed
    try:
        n = host.encode("idna")
    except UnicodeError:
        n = host.encode("utf-8", "replace")
    return b"\x03" + bytes([len(n[:255])]) + n[:255]


def _s5fail(rep):
    """a CONNECT the proxy refused (RFC 1928 reply rep) -> its SocksError. A refused login shows up as reply 1 on many providers
    (yt-dlp says "general SOCKS server failure" for a refused login too); 3 / 4 / 5 = it can't reach the site"""
    w = _S5.get(rep, f"reply {rep}")
    e = (SocksError(407, f"SOCKS5 proxy refused the login ({w})") if rep == 1 else
         SocksError(403, f"SOCKS5 proxy refused the site ({w})") if rep == 2 else
         SocksError(502, f"SOCKS5 proxy can't reach the site ({w})") if rep in (3, 4, 5) else
         SocksError(504, f"SOCKS5 proxy timed out reaching the site ({w})") if rep == 6 else
         SocksError(502, f"SOCKS5 proxy failed ({w})"))
    e.rep = rep                                                         # 3 / 4 / 5: _socks_open asks again by name
    return e


_S5_NAME = set()       # socks5:// proxies that open sites only by their NAME (they exit on IPv6: this PC's IPv4 was refused)


def _socks_open(up, host, port, timeout=30):
    """a connection to host:port THROUGH the SOCKS5 proxy up -> the socket (blocking, no timeout), ready for the client's bytes.
    Every failure of the proxy itself is a SocksError (can't reach it, not a SOCKS5 port, refused login, can't reach the site);
    a site that the proxy is slow to open: TimeoutError after timeout s (a hang, as through an http:// proxy).
    socks5:// hands the proxy this PC's IPv4 for a host name: a proxy that can't reach it (reply 3 / 4 / 5 - one that exits to the
    internet on IPv6; 2026-11-06, a member's report: every CONNECT refused while socks5h:// worked) is asked again ONCE with the
    name, on a new connection (RFC 1928: a proxy closes after a failed CONNECT), and by name from then on (_S5_NAME, this run)"""
    scheme = urlsplit(up).scheme.lower()
    addr = _s5addr(scheme, host, port, by_name=up in _S5_NAME)
    try:
        return _s5connect(up, addr, port, timeout)
    except SocksError as e:
        name = _s5addr(scheme, host, port, by_name=True)
        if getattr(e, "rep", None) not in (3, 4, 5) or name == addr:  # another failure, or the name was what it refused
            raise
    s = _s5connect(up, name, port, timeout)
    _S5_NAME.add(up)
    return s


def _s5connect(up, addr, port, timeout):
    """_socks_open's one try: connect, greeting, login, CONNECT to addr (_s5addr's bytes)"""
    import socket
    u = urlsplit(up)
    user, pw = unquote(u.username or ""), unquote(u.password or "")
    try:
        s = socket.create_connection((u.hostname, u.port or 1080), timeout=min(timeout, SOCKS_HELLO_S))
    except TimeoutError:
        raise SocksError(502, "can't reach the SOCKS5 proxy (it did not answer in time)") from None
    except OSError as e:
        raise SocksError(502, f"can't reach the SOCKS5 proxy ({_oserr(e)})") from None
    step = "greeting"
    try:
        s.settimeout(SOCKS_HELLO_S)
        s.sendall(b"\x05\x02\x00\x02" if user or pw else b"\x05\x01\x00")      # no login, user / password
        v, meth = _recv(s, 2)
        if v != 5:
            raise SocksError(502, "this port speaks HTTP, not SOCKS5" if v == 0x48 else "this port does not speak SOCKS5")
        if meth == 0xFF or (meth == 2 and not (user or pw)):
            raise SocksError(407, "SOCKS5 proxy refused the login (all offered authentication methods were rejected)" if user or pw
                             else "SOCKS5 proxy wants a login (all offered authentication methods were rejected)")
        if meth == 2:
            step = "login"
            ub, pb = user.encode("utf-8")[:255], pw.encode("utf-8")[:255]
            s.sendall(b"\x01" + bytes([len(ub)]) + ub + bytes([len(pb)]) + pb)
            if _recv(s, 2)[1] != 0:
                raise SocksError(407, "SOCKS5 proxy refused the login (unknown username or invalid password)")
        elif meth != 0:
            raise SocksError(502, f"SOCKS5 proxy failed (it asks for login method {meth}, which this tool does not have)")
        step = "connect"
        s.settimeout(timeout)
        s.sendall(b"\x05\x01\x00" + addr + int(port).to_bytes(2, "big"))
        v, rep, _, at = _recv(s, 4)
        if rep:
            raise _s5fail(rep)
        _recv(s, (4 if at == 1 else 16 if at == 4 else _recv(s, 1)[0]) + 2)      # the address it bound: not needed
        s.settimeout(None)
        return s
    except SocksError:
        s.close()
        raise
    except TimeoutError:
        s.close()
        if step == "connect":
            raise
        raise SocksError(502, f"SOCKS5 proxy did not answer ({'the login' if step == 'login' else 'no SOCKS5 greeting'} in "
                              f"{SOCKS_HELLO_S} s)") from None
    except OSError:                                                     # closed / reset
        s.close()
        raise SocksError(407, "SOCKS5 proxy refused the login (it closed the connection)") if step == "login" else SocksError(
            502, "SOCKS5 proxy closed the connection at once" if step == "greeting" else
            "SOCKS5 proxy closed the connection instead of opening the site") from None


def _relay_socks(c, up, parts, lines, rest):
    """the relay's leg to a SOCKS5 proxy: a tunnel through it (CONNECT host:port), or a plain http:// request passed on to its site
    (origin form, Connection: close - this tunnel is that one site's) -> the socket, or None once the client has the proxy's
    failure as an HTTP answer"""
    method, target = parts[0].upper(), parts[1]
    try:
        if method == "CONNECT":
            host, _, port = target.rpartition(":")
            host, port = host.strip("[]"), int(port)
        else:
            t = urlsplit(target)
            host, port = t.hostname, t.port or 80
    except ValueError:
        host = None
    if not host:
        return None
    try:
        s = _socks_open(up, host, port)
    except SocksError as e:
        c.sendall(f"HTTP/1.1 {e.status} {e}\r\nContent-Length: 0\r\n\r\n".encode("latin-1", "replace"))
        return None
    except TimeoutError:
        c.sendall(b"HTTP/1.1 504 SOCKS5 proxy did not open the site in time\r\nContent-Length: 0\r\n\r\n")
        return None
    if method == "CONNECT":
        c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        if rest:
            s.sendall(rest)
    else:
        keep = [l for l in lines[1:] if not l.lower().startswith(("host:", "proxy-authorization:", "proxy-connection:",
                                                                   "connection:", "keep-alive:"))]
        path = (t.path or "/") + (f"?{t.query}" if t.query else "")
        s.sendall(("\r\n".join([f"{parts[0]} {path} {parts[2]}", f"Host: {t.netloc}"] + keep + ["Connection: close"])
                   + "\r\n\r\n").encode("latin-1") + rest)
    return s


def _relay_conn(c, up):
    import socket
    s = None
    try:
        c.settimeout(60)
        head = _read_head(c)
        if b"\r\n\r\n" not in head:
            return
        hdr, rest = head.split(b"\r\n\r\n", 1)
        lines = hdr.decode("latin-1").split("\r\n")
        parts = lines[0].split(" ")
        if len(parts) < 3:
            return
        method, target = parts[0].upper(), parts[1]
        u = urlsplit(up)
        auth = ""
        if u.username:
            tok = base64.b64encode(f"{unquote(u.username)}:{unquote(u.password or '')}".encode("utf-8")).decode("ascii")
            auth = f"Proxy-Authorization: Basic {tok}\r\n"
        socks = is_socks(up)
        s = None if socks else socket.create_connection((u.hostname, u.port or 80), timeout=30)
        if socks:                                               # its leg speaks SOCKS5 (a tunnel, or a plain http:// request)
            s = _relay_socks(c, up, parts, lines, rest)
            if s is None:
                return
        elif method == "CONNECT":
            s.sendall(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n{auth}Proxy-Connection: keep-alive\r\n\r\n".encode("latin-1"))
            resp = _read_head(s)
            first = resp.split(b"\r\n", 1)[0]
            if not re.match(rb"HTTP/1\.[01] 200\b", first):
                c.sendall((first if first.startswith(b"HTTP/") else
                           b"HTTP/1.1 502 This port speaks SOCKS5, not HTTP" if first[:1] == b"\x05" else   # saved as http://
                           b"HTTP/1.1 502 The proxy closed the connection without an answer" if not first else
                           b"HTTP/1.1 502 Bad Gateway") + b"\r\nContent-Length: 0\r\n\r\n")
                return
            c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            if b"\r\n\r\n" in resp and resp.split(b"\r\n\r\n", 1)[1]:
                c.sendall(resp.split(b"\r\n\r\n", 1)[1])
            if rest:
                s.sendall(rest)
        else:                                                   # plain http:// through the proxy: absolute URL, the right Host, the login -
            host = urlsplit(target).netloc                      # ONE request per connection: the login is added to this request only, so a
            keep = [l for l in lines[1:] if not l.lower().startswith(  # kept-alive connection's next request (a page's pictures in Chrome)
                ("host:", "proxy-authorization:", "proxy-connection:", "connection:", "keep-alive:"))]   # would reach the proxy without it
            s.sendall(("\r\n".join([lines[0], f"Host: {host}"] + keep + ["Connection: close"]) + "\r\n" + auth + "\r\n")
                      .encode("latin-1") + rest)
        c.settimeout(None); s.settimeout(None)
        threading.Thread(target=_pipe, args=(s, c), daemon=True).start()
        _pipe(c, s)
        s = c = None                                            # _pipe closed both
    except OSError:
        pass
    finally:
        for x in (c, s):
            if x is not None:
                try:
                    x.close()
                except OSError:
                    pass


def relay(up):
    """http://127.0.0.1:<port> that tunnels to the proxy `up` with the right Host + login - speaking SOCKS5 to a socks5(h):// one
    (started on first use, one per proxy)"""
    import socket
    with _RELAY_LOCK:
        if up in _RELAYS:
            return _RELAYS[up]
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))                              # this PC only: never an open proxy for the network
        srv.listen(64)

        def loop():
            while True:
                try:
                    c, a = srv.accept()
                except OSError:
                    return
                if a[0] != "127.0.0.1":
                    c.close(); continue
                threading.Thread(target=_relay_conn, args=(c, up), daemon=True).start()
        threading.Thread(target=loop, daemon=True, name="proxy-relay").start()
        _RELAYS[up] = f"http://127.0.0.1:{srv.getsockname()[1]}"
        return _RELAYS[up]


def for_url(url):
    """the proxy for this URL: only YouTube / Google video hosts get it ('' for GitHub, Gemini, Wikimedia, localhost, ...)"""
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return proxy() if any(host == h or host.endswith("." + h) for h in YT_HOSTS) else ""


def proxies(url):
    """requests: requests.get(url, proxies=netproxy.proxies(url)); {} = exactly as before (the system certificate store is loaded).
    A SOCKS5 proxy is given as its local relay (as_http)"""
    _trust()
    p = as_http(for_url(url))
    return {"http": p, "https": p} if p else {}


def urlopen(url, timeout=30):
    """urllib.request.urlopen(url) that sends only YouTube hosts through the proxy (every other URL: exactly as before; a SOCKS5
    proxy through its local relay)"""
    import urllib.request
    _trust()
    p = as_http(for_url(url.full_url if isinstance(url, urllib.request.Request) else url))
    if not p:
        return urllib.request.urlopen(url, timeout=timeout)
    return urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p})).open(url, timeout=timeout)


# ------------------------------------------------------------------ the footage step's other web traffic (RONA_WEB_VIA_PROXY)
class NoWebProxy(Exception):
    """RONA_WEB_VIA_PROXY is on and no proxy is saved: this web call is not made (the shot falls back to a photo / card)"""


def _host(url):
    try:
        return (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def _web_skip(host):
    """hosts the guard never touches: YouTube (the lanes decide), localhost / the LAN, and what is not footage traffic"""
    if not host or host in ("localhost", "::1") or host.startswith(("127.", "10.", "192.168.")):
        return True
    return any(host == h or host.endswith("." + h) for h in YT_HOSTS + WEB_NEVER)


def web_proxy(url):
    """with RONA_WEB_VIA_PROXY on: the proxy (an http:// address; a SOCKS5 one through its local relay) a non-YouTube footage web
    call to `url` must go through - this thread's lane, else the first saved proxy; '' = not routed (the setting is off, or a host
    the guard leaves alone). Raises NoWebProxy when it is on and no proxy is saved."""
    if not web_only() or _web_skip(_host(url)):
        return ""
    p = proxy()
    if not p:
        raise NoWebProxy("footage web traffic goes only through your download proxies (RONA_WEB_VIA_PROXY) and none is saved")
    return as_http(p)


_GUARD = []


def web_guard():
    """call once in a footage process (studio.fetch): every requests call there that has no proxies of its own goes through
    web_proxy() - a NoWebProxy becomes a requests ConnectionError, which every footage caller already treats as "no picture here"
    (a photo / card instead, never the home internet). The setting off: nothing changes. Idempotent."""
    if _GUARD:
        return
    import requests
    orig = requests.sessions.Session.request

    def request(self, method, url, *a, **kw):
        if not kw.get("proxies"):
            try:
                p = web_proxy(url)
            except NoWebProxy as e:
                raise requests.exceptions.ConnectionError(str(e))
            if p:
                _trust()
                kw["proxies"] = {"http": p, "https": p}
        return orig(self, method, url, *a, **kw)
    requests.sessions.Session.request = request
    _GUARD.append(orig)


def chrome_flags(url):
    """headless Chrome flags for a website screenshot of `url`: [] = as before, the proxy flags when RONA_WEB_VIA_PROXY routes it
    (WebRTC kept on the proxy too), None = it must not be taken (on, and no proxy saved). A proxy with a LOGIN is given as its
    local relay, like yt-dlp in apply() (2026-11-12, a member's report): Chrome takes no login written into --proxy-server, so with
    an http:// proxy that has a login every page got 407 and every screenshot failed - the relay adds the login, and the password
    never reaches Chrome's command line. A SOCKS5 proxy is its relay already (web_proxy); an http:// one with no login (an IP
    whitelist) stays direct, as before: one more local hop exposes Chrome's plain-http traffic to an antivirus that scans local
    HTTP (Avast's Web Shield stalled those pages in 10 s steps, measured 2026-11-12)."""
    try:
        p = web_proxy(url)
    except NoWebProxy:
        return None
    if not p:
        return []
    up = proxy()                                            # the saved proxy web_proxy() routed this call through
    login = bool(up) and not is_socks(up) and bool(urlsplit(up).username or urlsplit(up).password)
    return [f"--proxy-server={relay(up) if login else p}", "--proxy-bypass-list=<-loopback>",
            "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--webrtc-ip-handling-policy=disable_non_proxied_udp"]


def _first_lane():
    """the lane of the first saved proxy (first()) - the IP a YouTube call made outside every lane goes through - None = none"""
    p = first()
    return next((l for l in lanes(every=True) if l["proxy"] and l["proxy"] == p), None) if p else None


def ridden():
    """the lane whose IP this thread's YouTube calls use: its own lane (using / run_lane / light), else - outside every lane (the
    Autopilot channel's views check, the Niche Finder, Shorts find / source ...) - the first saved proxy's lane, the IP proxy()
    sends it through anyway (ridden without its lock, like _unlocked). None = no proxy saved and no lane."""
    ln = _cur()
    return ln if ln is not None else _first_lane()


def lane_cookies():
    """the OWN YouTube login file (`cookies <n> <file>` / an AdsPower download account imported with --cookies) of the lane this
    thread's calls go through (ridden(): outside a lane, the first saved proxy's lane - so the home cookies.txt never goes through a
    proxy that has its own login), '' = the usual cookies.txt"""
    ln = ridden()
    return (ln or {}).get("cookies") or ""


def with_lane_login(o):
    """yt-dlp options -> the same options with the YouTube login of the lane the call goes through (ridden(): this thread's lane,
    else the first saved proxy's: an AdsPower download account, `netproxy cookies`) in place of cookies.txt. Inside a lane
    (light() / run_lane() / using()) that is the lane's own login. A lane without its own login: o unchanged. yt-dlp rewrites its
    cookie file: it gets a temp copy, never the saved file - this thread's copy of that lane file (studio.cookiecopy.mine: one per
    thread and lane file, refreshed on every call, dropped when the thread ends - studio.linkdl drops it after its download - and
    at exit; a killed run's: cookiecopy.sweep). A login the member took off since: no copy, and this thread's copy of it goes
    with this call (cookiecopy.settle; the other threads' copies: _login_gone)."""
    lck = lane_cookies()
    if not lck:
        cookiecopy.settle()
        return o
    tmp = cookiecopy.mine(lck, "lane")                    # (its file gone since: None - and this thread's copy of it is dropped)
    if not tmp:
        return o
    o = {k: v for k, v in o.items() if k != "cookiesfrombrowser"}
    o["cookiefile"] = tmp
    return o


# The login copies in the temp folder (security report 1, M-04) - made, recorded, dropped and swept by studio.cookiecopy, the one
# way the studio does it (with_lane_login above, _yt_check below, studio.fetch, linkdl, rushes, shorts, scripter, ...).


def _login_gone(path):
    """a lane's saved login file was removed, parked or replaced by another one: the temp copies of it this process holds go at
    once (cookiecopy.drop_src) - a member who takes a login off expects it gone, not kept in the temp folder until a long session
    ends. The next call copies the new login, or finds none. Never raises."""
    cookiecopy.drop_src(path)


# ------------------------------------------------------------------ is it up? (said once, in plain words)
def _tag():
    """'lane 2: ' when the member has several lanes ('' with one: the lines read exactly as before)"""
    ls = lanes()
    if len(ls) < 2:
        return ""
    ln, p = _cur(), proxy()
    return f"lane {ln['n'] if ln else next((l['n'] for l in ls if l['proxy'] == p), 1)}: "


def _down(p):
    h = _STATE.get(p)
    return bool(h and h[0] and time.time() - h[1] < 600)


def _ldown(l):
    """this lane counts as not working now: its proxy is down / throttled, or it is the home internet set aside by mark_slow"""
    return _down(l["proxy"] or l["id"])


def _check1():
    p = proxy()
    if not p:
        ln = _cur()                                                     # the home internet as a lane (direct on): set aside by
        return _STATE[ln["id"]][0] if ln is not None and _ldown(ln) else ""     # mark_slow for 10 min
    hit = _STATE.get(p)
    if hit and (not hit[0] or time.time() - hit[1] < 600):
        return hit[0]
    import http.client
    _, user, pw, host, port, has_pw = _split(p)
    hdr = ({"Proxy-Authorization": "Basic " + base64.b64encode(f"{unquote(user)}:{unquote(pw)}".encode()).decode()}
           if user or has_pw else {})
    c = None if is_socks(p) else http.client.HTTPConnection(host, int(port), timeout=CHECK_S)
    try:
        if c is None:                                               # SOCKS5: the relay's own handshake, straight to the proxy
            _socks_open(p, "www.youtube.com", 443, CHECK_S).close()
        else:
            c.set_tunnel("www.youtube.com", 443, headers=hdr)
            c.connect()
        why = ""
    except TimeoutError:
        why = f"the proxy did not answer in {CHECK_S} s - check the host and the port, or your provider's status page"
    except Exception as e:
        why = _why_ip(e, p, "opening its connection to YouTube")   # a CONNECT answer is the proxy's: never a YouTube block
    finally:
        if c is not None:
            c.close()
    _STATE[p] = (why, time.time())
    tag = _tag()
    others = tag and any(l["proxy"] != p and not _ldown(l) for l in lanes())
    say(f"[proxy] {tag}YouTube goes through your download proxy {masked(p)}" if not why else
        f"[proxy] {tag}the download proxy is not working: {why}. " +
        (f"Other lanes take its downloads ({FIX})" if others else
         f"No other lane works either - its downloads are skipped ({FIX})" if tag else f"YouTube is skipped until it works ({FIX})"))
    return why


def check():
    """before a run's YouTube calls: '' = no proxy, or it opens a tunnel; else the plain-words reason it is down. One CONNECT
    handshake through the proxy (a SOCKS5 one: its greeting, login and CONNECT; no YouTube request, CHECK_S max) -> ONE line,
    masked. A working proxy is checked once per run, a dead one again after 10 min (the member may have fixed it). Inside
    run_lane(): a dead lane is swapped for a free working one."""
    why = _check1()
    b = getattr(_TL, "box", None)
    while why and b and b.get("swap") and _swap(b):
        why = _check1()
    return why


def failed(e):
    """'' or the plain-words reason when this error from a YouTube call means the member's proxy itself failed (login refused,
    plan out of data, unreachable). Remembered: the next check() skips YouTube instead of waiting on the proxy again."""
    p = proxy()
    m = str(e).lower()
    if not p or not any(k in m for k in ("unable to connect to proxy", "tunnel connection failed", "proxy authentication", "proxyerror",
                                         "socks5 proxy", "this port speaks")):     # the relay's words (a plain http:// request too)
        return ""
    why = _why(e, p)
    _STATE[p] = (why, time.time())
    return why


def mark_slow(why):
    """studio.fetch: YouTube sends this thread's proxy its pieces too slowly, even in small byte ranges (its IP is throttled) - the
    lane counts as not working for 10 min, exactly like a dead one: check() swaps a run's lane for a free working one, else the
    run's YouTube calls are skipped (said by the caller, in plain words). The home internet as a lane (`direct on`) the same way;
    without a lane (no proxies) it is never set aside here (studio.fetch skips YouTube for 10 min). -> True when set aside"""
    p, ln = proxy(), _cur()
    if p:
        _STATE[p] = (why, time.time())
        return True
    if ln is not None and ln["id"] == "direct" and ln["locked"]:
        _STATE[ln["id"]] = (why, time.time())
        return True
    return False


def explain(e, n=160):
    """an error from a YouTube call, ready to show: the proxy problem in plain words when the proxy caused it, else the error
    (scrubbed, cut to n characters - exactly str(e)[:n] when no proxy is set)"""
    why = failed(e)
    return f"the download proxy is not working: {why} ({FIX})" if why else scrub(str(e))[:n]


# ------------------------------------------------------------------ whose YouTube login is it? (fingerprints only)
_LOGIN_NAMES = ("SID", "__Secure-1PSID", "__Secure-3PSID", "LOGIN_INFO", "SAPISID")
_MARKS = {}                  # (path, size, mtime) -> fingerprints (this process only)


def _login_marks(path):
    """the Google login inside a cookies.txt (Netscape format) -> a set of salted fingerprints (cookie name, HMAC of name + value)
    of its login cookies on youtube.com / google.com. The values stay in this function: never printed, never stored. set() = no
    login in it / unreadable."""
    try:
        st = os.stat(path)
    except OSError:
        return set()
    k = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    if k in _MARKS:
        return _MARKS[k]
    out, salt = set(), _salt().encode()
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("#HttpOnly_"):
                    line = line[len("#HttpOnly_"):]
                elif line.startswith("#"):
                    continue
                f = line.rstrip("\r\n").split("\t")
                if len(f) < 7 or f[5] not in _LOGIN_NAMES or not f[6]:
                    continue
                dom = f[0].lower().lstrip(".")
                if dom in ("youtube.com", "google.com") or dom.endswith((".youtube.com", ".google.com")):
                    out.add((f[5], hmac.new(salt, f"{f[5]}\0{f[6]}".encode("utf-8", "replace"), hashlib.sha256).hexdigest()))
    except OSError:
        return set()
    _MARKS[k] = out
    return out


def _same(a, b):
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except (TypeError, ValueError):
        return False


def home_cookies():
    """the member's home cookies.txt files: the repo root's, then one in the folder the tool runs in (studio.fetch's lookup)"""
    out = []
    for p in (os.path.join(ROOT, "cookies.txt"), os.path.abspath("cookies.txt")):
        if os.path.isfile(p) and not any(_same(p, x) for x in out):
            out.append(p)
    return out


def _is_home(path, me=None):
    """this login file is the home cookies.txt itself, or holds the same Google login (a copy of it: the member's case)"""
    me = _login_marks(path) if me is None else me
    return bool(me) and any(_same(h, path) or me & _login_marks(h) for h in home_cookies())


def login_lanes(path, skip=()):
    """[lane numbers] whose own login file holds the same Google account as this file (a shared login cookie fingerprint), lowest
    first. skip = files left out (the lane being given this login: the same login on the same lane again)."""
    me = _login_marks(path)
    if not me:
        return []
    return [l["n"] for l in lanes(every=True) if l.get("cookies") and not any(_same(l["cookies"], x) for x in skip if x)
            and me & _login_marks(l["cookies"])]


def login_clash(path, skip=()):
    """'' / "home" / "lane N": this login file holds the SAME Google login as the home cookies.txt, or as another lane's own login
    (the lowest such lane; a lane's own file is never its own clash). One login on two IPs at the same time is what YouTube answers
    with bot checks. Offline: a NEW session of the same account has new cookies and cannot be told apart - the advice says "a
    different account"."""
    me = _login_marks(path)
    if not me:
        return ""
    if _is_home(path, me):                                      # cookies.txt itself, or a copy of it (the member's case)
        return "home"
    ns = login_lanes(path, tuple(skip) + (path,))
    return f"lane {ns[0]}" if ns else ""


def login_groups(ls=None):
    """[[lane numbers], ...]: the lanes in use (lanes()) whose own logins are ONE Google account - 2+ lanes each, lowest first
    (salted fingerprints only). Allowed (Rona, 2026-10-26: its own spare account per proxy is the best setup, sharing works):
    status / the page say it as a calm INFO line (share_info), a failing one gets its hint (hint_once). A login that is the home
    account is left out - that one is a PROBLEM of its own (same_login_text)."""
    ls = lanes() if ls is None else ls
    gs = []                                                             # [([lane n], fingerprints)]
    for l in ls:
        ck = l.get("cookies") or ""
        m = _login_marks(ck) if ck else set()
        if not m or _is_home(ck, m):
            continue
        ns, ms = [l["n"]], set(m)
        for g in [g for g in gs if g[1] & ms]:                          # one account seen on several lanes: one group
            gs.remove(g)
            ns, ms = g[0] + ns, ms | g[1]
        gs.append((ns, ms))
    return [sorted(ns) for ns, _ in gs if len(ns) > 1]


def shared_with(n, ls=None):
    """[the OTHER lanes in use] whose own login is the same Google account as lane n's ([] = its own account, or no login)"""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return []
    return next(([m for m in g if m != n] for g in login_groups(ls) if n in g), [])


def line_of(n, ls=None):
    """the line of proxy lane n in the page's proxy box: "Proxy 1" = the first SAVED proxy. Lane numbers count the home internet as
    lane 1 when it is a lane (`direct on`) - the box's lines never do, so there lane n is Proxy n-1 (Rona, 2026-11-07: his first
    proxy showed up as "Proxy 2" in the login list, and no box said "Proxy 1"). None = not a saved proxy (the home internet, no such
    lane). ls = lanes(every=True) when the caller has it."""
    every = [l for l in (lanes(every=True) if ls is None else ls) if l.get("proxy")]
    return next((i for i, l in enumerate(every, 1) if str(l["n"]) == str(n)), None)


# the rotation-safe export (bug mwdh701b, 2026-11-12 - the yt-dlp wiki, Extractors -> "Exporting YouTube cookies": "YouTube rotates
# account cookies frequently on open YouTube browser tabs as a security measure"): a member's 3 lane logins, exported ~1.5 h before a
# long run from browser profiles that stayed open, were dead by the time the run needed them
SAFE_STEPS = ("in a private window if you can (allow the cookie extension there), log in with the spare account, play a video, "
              "then open youtube.com/robots.txt in that same tab, export the youtube.com cookies with 'Get cookies.txt LOCALLY' and "
              "CLOSE that window without logging out: YouTube renews the login of an open YouTube tab every so often, and the copy "
              "you exported then stops working. Don't open YouTube in that profile again while the studio uses this login (if you "
              "do, export a fresh copy the same way)")


def safe_export(n=None):
    """the rotation-safe export, in plain words, for proxy lane n (its box: line_of) - every 'give a proxy its login' text"""
    return _get_login(n)


def _get_login(n):
    """how a member gives proxy lane n its own login (plain words, no file name): a cookies file exported THROUGH that proxy - the
    rotation-safe way (SAFE_STEPS) - and dropped on that proxy's own box on the page (the box's number = its line in the list:
    line_of), or the Claude console. An AdsPower lane: the file exported in that profile's browser (since 2026-11-07 the page
    takes it too), or its profile's login read by Claude."""
    ln = next((l for l in lanes(every=True) if str(l["n"]) == str(n)), None) if n else None
    pid = ln["source"][len("adspower:"):] if ln and ln["source"].startswith("adspower:") else ""
    box = line_of(n) if n else None
    box = box or n or "N"
    if pid:
        return (f"open AdsPower profile {pid} (it goes through that proxy), pass the robot check, log YouTube out of the old account "
                f"and in with the spare account, play a video, then open youtube.com/robots.txt in that same tab, export the "
                f"youtube.com cookies with 'Get cookies.txt LOCALLY' in that profile's browser and CLOSE that profile's browser "
                f"without logging out (YouTube renews the login of an open YouTube tab, and the copy you exported then stops working "
                f"- don't open YouTube in that profile again while the studio uses this login), then drop the file on Proxy {box}'s "
                f"own box under Download proxies (studio page - no chat needed), or tell Claude 'use the YouTube login of my "
                f"AdsPower profile {pid} for its lane'")
    return ("open YouTube THROUGH that proxy (its AdsPower profile, or a browser set to it), pass the robot check - " + SAFE_STEPS +
            f". Drop the file on Proxy {box}'s own box under Download proxies (studio page - no chat needed) or tell "
            f"Claude 'add this login to my proxy lane {n or 'N'}: <file>'")


GUIDE = "the guide is under Download proxies on the studio page (at the top of HOME)"


def _proxies_words(ns):
    """lane numbers in words: "proxy lane 2" / "proxy lanes 1, 2 and 4" - LANE numbers (status / Test all's "Lane N" rows, `cookies
    <n>`), never "proxy N": with RONA_LANES_DIRECT=1 lane 1 is the home internet, so lane n is the page box's proxy line n-1"""
    ns = [str(n) for n in ns]
    return f"proxy lane {ns[0]}" if len(ns) == 1 else "proxy lanes " + ", ".join(ns[:-1]) + " and " + ns[-1]


def share_info(ns):
    """the calm INFO line (status / the page's proxy box) for lanes ns that share one YouTube login - nothing to fix while they work"""
    w = _proxies_words(ns)
    return f"{w[0].upper()}{w[1:]} share one YouTube login - fine while they work; if one gets bot checks, give it its own spare account"


def share_hint(n, others):
    """the ONE plain line for proxy lane n when it FAILS (a bot check, a block, no video) and its YouTube login is the same Google
    account as the lanes `others` use - allowed (Rona, 2026-10-26); the member learns it here, where it may be the cause"""
    return (f"Proxy lane {n} uses the same YouTube login (the same spare Google account) as {_proxies_words(others)}. YouTube can block an "
            "account it sees from two places at once - if this proxy keeps failing, give it its own spare Google account (never one "
            f"that owns a channel): {_get_login(n)} - {GUIDE}.")


_SAID_BOT = (r"not a bot|not a robot|sign in to confirm(?! your age)|confirm you.{0,3}re not|bot check|youtube blocks this proxy|"
             r"too many requests|unusual traffic")
_BOT_WORDS = re.compile(_SAID_BOT, re.I)                      # YouTube said it in words: a block, whatever else the line says
_BLOCK = re.compile(_SAID_BOT + r"|youtube only gives|youtube gives no video|forbidden|refused the (?:stream|download)|"
                    r"(?<![\w-])(?:403|429)(?![\w-])|(?<!\d)3436169992(?!\d)", re.I)   # a code on its own: never digits inside a video id
_DEAD = re.compile(r"private video|video is private|members[- ]only|join this channel|has been removed|been terminated|"
                   r"no longer available|confirm your age|age[- ]restricted|inappropriate for some users", re.I)
_URLS = re.compile(r"\b(?:https?|wss?)://\S+", re.I)          # a stream / page URL: its itag=403, id=...429... are no status code
_PROXY_FAULT = ("unable to connect to proxy", "tunnel connection failed", "proxy authentication", "proxyerror", "the proxy refused",
                "before any youtube call", "socks5 proxy", "this port speaks")      # the relay's words for a SOCKS5 proxy's own failure


def is_block(e):
    """this error / test verdict is YouTube refusing the lane (a bot check, "sign in to confirm", HTTP 403 / 429, only 360p or no
    video) - not the proxy itself failing (its login, its tunnel, the IP check through it: failed(), _why_ip()), not an age gate,
    not a private / members-only / removed video, and never a 403 / 429 that is only digits inside a video id or a URL"""
    m = _URLS.sub(" ", str(e or ""))
    if any(k in m.lower() for k in _PROXY_FAULT):
        return False
    if _BOT_WORDS.search(m):
        return True
    return bool(_BLOCK.search(m)) and not _DEAD.search(m)


_HINTED, _HLK = set(), threading.Lock()                                # lane ids whose hint this process said (once per run per lane)


def shared_hint(n=None):
    """'' or the hint (share_hint) for proxy lane n - None = the lane this thread's calls go through (ridden(): its lane, else the
    first saved proxy's) - when its login is the same Google account as the login of another lane in use"""
    if n is None:
        ln = ridden()
        if not ln or not ln.get("proxy"):
            return ""
        n = ln["n"]
    others = shared_with(n)
    return share_hint(n, others) if others else ""


def hint_once(e=None, prefix="", n=None, out=None):
    """a YouTube call through a proxy lane FAILED: when e is a block (is_block; None = the caller knows it was one) and that lane's
    login is the same Google account as another lane's, say the hint ONCE per run per lane (out(line), default say) and return it;
    '' otherwise (a working lane, a lane with its own account, said already). n = the lane (None = the one this thread's calls go
    through: ridden()). Never raises."""
    try:
        if e is not None and not is_block(e):
            return ""
        ln = ridden() if n is None else next((l for l in lanes() if str(l["n"]) == str(n)), None)
        if not ln or not ln.get("proxy"):
            return ""
        with _HLK:
            if ln["id"] in _HINTED:
                return ""
        h = shared_hint(ln["n"])
        if not h:
            return ""
        with _HLK:
            if ln["id"] in _HINTED:
                return ""
            _HINTED.add(ln["id"])
        (out or say)(prefix + h)
        return h
    except Exception:                                                   # a hint never breaks a download
        return ""


def same_login_text(clash, n=None):
    """the plain words for a clash (login_clash) - what it costs and what to do"""
    what = "your home cookies.txt" if clash == "home" else f"{clash}'s own login"
    lane = f"proxy lane {n}" if n else "this proxy lane"
    return (f"this is the same YouTube login as {what}: one Google login on two IPs at the same time gets bot checks on both. "
            f"Give {lane} a DIFFERENT spare Google account (never one that owns a channel): {_get_login(n)}. (A new login of the "
            "same account can't be told apart here - it must be another account.)")


def login_warnings():
    """one plain line per lane whose own login is the home account: fetch / rushes say it at the start of a run - bot checks ahead.
    [] otherwise. Lanes that share one spare account are no warning (allowed): a failing one gets its hint (hint_once)."""
    return [f"lane {l['n']} ({l['label']}) uses the same YouTube login as your home cookies.txt - expect bot checks; give it a "
            "different spare account (python -m studio.netproxy test explains how)" for l in lanes()
            if l.get("cookies") and _is_home(l["cookies"])]


# ------------------------------------------------------------------ a lane's OWN saved YouTube login: does it still work?
# (bug mwdh701b, 2026-11-12: a member's 3 lanes each stopped at their FIRST bot check - their saved logins had gone stale ~1.5 h
# after the export, and nothing said so: yt-dlp's warning was dropped, the lane test passed on the CC test video.) A verdict per lane
# and login FILE (its hash: a fresh export of the same session has other rotating cookies) in .lanes/logins.json: lane id ->
# {state: ok | stale | blocked | unknown, why, at, hash}. studio.fetch's check before a long run, `test`, rushes and the fetch's own
# stops write it; the proxy's box, the bell and preflight read it (only while that file is the lane's current one).
DEAD_CK = re.compile(r"cookies are no longer valid", re.I)      # yt-dlp's warning when YouTube retired the login of a cookie file
LOGINS_NAME = "logins.json"
LOGIN_FRESH_S = 20 * 60                                         # a verdict this young for the same file: no new YouTube call
_LOGINS_LOCK = threading.Lock()
_AUTH = ("SAPISID", "__Secure-1PAPISID", "__Secure-3PAPISID")   # yt-dlp's test of a logged-in cookie file: LOGIN_INFO + one of these


def login_hash(path):
    """a login file's fingerprint (sha256, 16 hex) - '' when there is none"""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except (OSError, TypeError):
        return ""


def _logins_read():
    try:
        with open(os.path.join(LANE_DIR, LOGINS_NAME), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def login_note(lid, state, why="", h=None, path=None):
    """remember lane lid's login verdict (h = its file's hash; path = the file, hashed here). Never raises."""
    try:
        h = h if h is not None else login_hash(path)
        with _LOGINS_LOCK:
            d = _logins_read()
            d[lid] = {"state": state, "why": scrub(str(why or ""))[:300], "at": int(time.time()), "hash": h}
            keep = {l["id"] for l in lanes(every=True)}
            d = {k: v for k, v in d.items() if k in keep}
            os.makedirs(LANE_DIR, exist_ok=True)
            fp = os.path.join(LANE_DIR, LOGINS_NAME)
            with open(fp + f".{os.getpid()}.tmp", "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(fp + f".{os.getpid()}.tmp", fp)
    except Exception:                                                   # a note never breaks a download
        pass


def login_note_path(path, state, why=""):
    """the same, for the lane whose own login file is `path` (rushes, the lane test) - nothing when no lane has it"""
    try:
        ln = next((l for l in lanes(every=True) if l.get("cookies") and _same(l["cookies"], path)), None)
    except Exception:                                                   # noqa: BLE001
        ln = None
    if ln:
        login_note(ln["id"], state, why, path=ln["cookies"])


def login_drop(lid):
    try:
        with _LOGINS_LOCK:
            d = _logins_read()
            if d.pop(lid, None) is not None:
                fp = os.path.join(LANE_DIR, LOGINS_NAME)
                with open(fp + f".{os.getpid()}.tmp", "w", encoding="utf-8") as f:
                    json.dump(d, f)
                os.replace(fp + f".{os.getpid()}.tmp", fp)
    except Exception:                                                   # noqa: BLE001
        pass


def login_verdict(l):
    """the recorded verdict of lane l's CURRENT login file ({state, why, at}) - None: none, or it was about an older file"""
    ck = (l or {}).get("cookies") or ""
    if not ck:
        return None
    rec = _logins_read().get(l["id"])
    if not isinstance(rec, dict) or rec.get("hash") != login_hash(ck):
        return None
    return {k: rec.get(k) for k in ("state", "why", "at")}


def stale_logins(ls=None):
    """[{"n", "line", "state", "why", "at"}] - the lanes in use whose CURRENT own login was found stale / blocked (no network)"""
    out = []
    for l in (lanes() if ls is None else ls):
        if not l.get("proxy"):
            continue
        v = login_verdict(l)
        if v and v["state"] in ("stale", "blocked"):
            out.append({"n": l["n"], "line": line_of(l["n"]), **v})
    return out


def _offline_stale(path):
    """'' or why this login file cannot be a working YouTube login, read without a call: no LOGIN_INFO + SAPISID-family cookie
    (yt-dlp's own test - YouTube clears LOGIN_INFO when it retires a login), or those cookies' expiry has passed"""
    try:
        txt = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return "its login file cannot be read"
    now, seen = time.time(), {}
    for line in txt.splitlines():
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) < 7 or "youtube.com" not in f[0]:
            continue
        try:
            exp = int(float(f[4] or 0))
        except ValueError:
            exp = 0
        seen[f[5]] = max(seen.get(f[5], -1), exp)
    if "LOGIN_INFO" not in seen or not any(k in seen for k in _AUTH):
        return "its file holds no YouTube login any more (no LOGIN_INFO cookie - YouTube logged that copy out)"
    if all(0 < seen[k] < now for k in ["LOGIN_INFO"] + [k for k in _AUTH if k in seen]):
        return "its YouTube login cookies have expired"
    return ""


def _login_call(p, ck):
    """ONE YouTube call through the proxy with that login (the lane test's own call) -> (state, why)"""
    try:
        best = _yt_check(p, ck)
    except Exception as e:                                              # noqa: BLE001
        m = str(e)
        dead = any(DEAD_CK.search(w) for w in _yt_warns())
        if _BOT_WORDS.search(m):
            return "blocked", ("YouTube asked for its robot check even with its login" +
                               (" - and says its saved cookies are no longer valid" if dead else ""))
        return ("stale", "YouTube says its saved cookies are no longer valid") if dead else ("unknown", _short(e, p))
    if any(DEAD_CK.search(w) for w in _yt_warns()):
        return "stale", "YouTube says its saved cookies are no longer valid"
    if best >= 720:
        return "ok", ""
    return "unknown", f"YouTube gave {best}p" if best else "YouTube gave no video this time"


LOGIN_LOCK_WAIT_S = 60          # the login check waits at most this long for the PC's YouTube queue (studio.ytlock): a Podcast /
#                                 Stream link download holds it for a whole episode - the check before a fetch (and the console's
#                                 before --detach, whose tool call a 2-10 min timeout kills) waited behind it with no end
BUSY_WHY = "another YouTube job is using this PC's YouTube queue"      # (said as "its login could not be checked (...) - it
LANE_BUSY_WHY = "another job uses this lane right now"                  # runs as usual": studio.fetch._state_words)


def login_check(ls=None, call=True, fresh=LOGIN_FRESH_S, lock_wait=None):
    """every lane in use with its OWN YouTube login -> [{"n", "line", "id", "label", "state" (ok | stale | blocked | home |
    unknown), "why", "at", "fresh" (a recorded verdict used again), "added" (when that login was added, epoch s), "busy" (True:
    not asked because the PC's YouTube queue / that lane was busy - the caller may ask again later)}]. Offline first (the home
    account; a file with no login left in it); then a verdict for this file younger than `fresh` s is used again; a lane another
    job uses right now is never asked (one job per IP); else ONE YouTube call per lane (call=False: none - "unknown"), every call
    inside ONE hold of the PC's YouTube lock - waited for at most lock_wait s, else no call at all ("unknown": the run of before,
    its own dead-login / bot-check handling still catches a stale login; None = LOGIN_LOCK_WAIT_S). Recorded (never a busy
    "unknown")."""
    ls = lanes() if ls is None else ls
    out, todo = [], []
    rec = _logins_read()
    for l in ls:
        ck = l.get("cookies") or ""
        if not l.get("proxy") or not ck:
            continue
        h = login_hash(ck)
        try:
            added = int(os.path.getmtime(ck))
        except OSError:
            added = None
        row = {"n": l["n"], "line": line_of(l["n"]), "id": l["id"], "label": l["label"], "added": added, "fresh": False}
        if _is_home(ck):
            row.update(state="home", why="it is the same YouTube login as your home cookies.txt", at=int(time.time()))
            out.append(row)
            continue
        off = _offline_stale(ck)
        if off:
            row.update(state="stale", why=off, at=int(time.time()))
            login_note(l["id"], "stale", off, h)
            out.append(row)
            continue
        r = rec.get(l["id"])
        if isinstance(r, dict) and r.get("hash") == h and time.time() - (r.get("at") or 0) < fresh:
            row.update(state=r.get("state") or "unknown", why=r.get("why") or "", at=r.get("at"), fresh=True)
            out.append(row)
            continue
        if not call:
            row.update(state="unknown", why="not checked", at=None)
            out.append(row)
            continue
        # one job per IP (the lane locks + ride marks): never a 2nd YouTube session on a lane another process downloads on now (a
        # rushes film, another video's fetch) or another job rides unlocked - the console's check before --detach runs outside the
        # sourcing turn. Lanes THIS process holds (the run's first lane, the one-lane run's, _rejoin's) are asked as before.
        hd = holder(l["id"]) if l.get("locked") else None
        if (hd and hd.get("pid") != os.getpid()) or riders(l["id"]):
            row.update(state="unknown", why=LANE_BUSY_WHY, at=None, busy=True)   # the run's own check asks it once it is free
            out.append(row)
            continue
        todo.append((l, ck, h, row))
    if todo:
        try:
            from studio import ytlock as _yl                             # one YouTube session per PC (re-entrant: _yt_check's own)
            wait = LOGIN_LOCK_WAIT_S if lock_wait is None else lock_wait
            lock, busy = (lambda: _yl.YtLock(wait=wait)), _yl.Busy
        except ImportError:
            lock, busy = contextlib.nullcontext, ()
        try:
            with lock():                                                 # (Busy comes from the wait only: no call made yet)
                for l, ck, h, row in todo:
                    st, why = _login_call(l["proxy"], ck)
                    login_note(l["id"], st, why, h)
                    row.update(state=st, why=why, at=int(time.time()))
                    out.append(row)
        except busy:
            for l, ck, h, row in todo:                                   # no call, no note: the run of before for these lanes
                row.update(state="unknown", why=BUSY_WHY, at=None, busy=True)
                out.append(row)
    return sorted(out, key=lambda r: r["n"])


def ago(t, now=None):
    """'1 h 32 min' / '12 min' / 'a moment' - how long ago an epoch time was"""
    s = max(0, int((time.time() if now is None else now) - (t or 0)))
    if s < 90:
        return "a moment"
    m = s // 60
    if m < 60:
        return f"{m} min"
    h, m = divmod(m, 60)
    if h < 48:
        return f"{h} h {m} min" if m else f"{h} h"
    return f"{h // 24} days"


# ------------------------------------------------------------------ lanes: one per proxy, never two jobs on one IP
def _salt():
    """this PC's random salt for lane ids (.lanes/salt, made once, owner-only): every process of this checkout reads the same one"""
    d = LANE_DIR
    if d in _SALT:
        return _SALT[d]
    p, s = os.path.join(d, "salt"), None
    for _ in range(50):
        with contextlib.suppress(OSError, UnicodeDecodeError):
            v = open(p, encoding="ascii").read().strip()
            if re.fullmatch(r"[0-9a-f]{32,128}", v):
                s = v
                break
        try:
            os.makedirs(d, exist_ok=True)
            fd = excl_open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # a PermissionError with no file: OSError below
        except FileExistsError:                                         # (Windows: also a salt file being deleted right now)
            time.sleep(0.02)                                            # another process is writing it this instant
            continue
        except OSError:
            break
        s = secrets.token_hex(16)
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(s)
        break
    if s is None and os.path.exists(p):                                 # unreadable for 1 s: a broken file - write a new one
        s = secrets.token_hex(16)
        with contextlib.suppress(OSError):
            tmp = f"{p}.{os.getpid()}.tmp"
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="ascii") as f:
                f.write(s)
            os.replace(tmp, p)
    _SALT[d] = s or secrets.token_hex(16)                               # .lanes/ not writable: no lock can work anyway
    return _SALT[d]


def _key(u):
    """a lane's stable id (the name of its lock file): an HMAC of the WHOLE address - two sessions that differ only in the password
    (IPRoyal: pass_country-us_session-XXXX) are two lanes - with this PC's salt, so no file name tells anything about the password"""
    _, user, pw, host, port, _ = _split(u)
    msg = "\0".join((unquote(user), unquote(pw), host.lower(), port)).encode("utf-8")
    return "px-" + hmac.new(_salt().encode(), msg, hashlib.sha256).hexdigest()[:12]


def _direct():
    return _get(DIRECT).lower() in ("1", "true", "yes", "on")


def home_lane():
    """is the home connection a download lane - RONA_LANES_DIRECT on (`direct on`), or no usable proxy saved (then it is the only
    one)? The rule of lanes()' "direct" lane, without its lane ids. False = this PC's YouTube downloads go only through the
    proxies: no YouTube call may go out on the home internet then (apply(force_direct=True) - the GTA 6 pack's one more try with
    cookies.txt, 2026-11-22 review)"""
    return _direct() or not any(_ok(raw) for raw, _, _ in _entries())


def max_lanes():
    """RONA_MAX_LANES (.env, else the environment): the most download lanes used at once - default 5, 1 to 10 (a value that is not a
    number = 5). The first saved proxies are used (the home connection first with RONA_LANES_DIRECT=1); the others stay saved."""
    try:
        n = int(float(_get(MAXL) or MAXL_DEFAULT))
    except (ValueError, OverflowError):
        n = MAXL_DEFAULT
    return max(1, min(MAXL_TOP, n))


def cap_note(ls=None):
    """'' or, when more proxies are saved than RONA_MAX_LANES lets download at once, the sentence the page / status / test show"""
    ls = lanes() if ls is None else ls
    used, saved = sum(1 for l in ls if l["proxy"]), sum(1 for l in lanes(every=True) if l["proxy"])
    if saved <= used:
        return ""
    k = max_lanes()
    home = ", your own internet included" if any(not l["proxy"] for l in ls) else ""
    return (f"Using {used} of {saved} proxies: up to {k} download{'s' if k > 1 else ''} at the same time{home} "
            f"(RONA_MAX_LANES={k} in .env sets it, 1-{MAXL_TOP})")


_MARK = re.compile(r"adspower:([A-Za-z0-9_-]+)(\s+cookies\b)?")
_LOGIN = re.compile(r"login:([A-Za-z0-9_-]+)")               # any proxy lane + a YouTube login exported from a browser that used THAT proxy


def lanes(every=False):
    """every download lane, in order: [{"id", "n", "proxy" ('' = the home connection), "label" (masked; " #2" on a repeated one),
    "source" ("env" | "adspower:<profile>" | "direct"), "mark" (its .env comment), "cookies" (its OWN YouTube login file: a
    `cookies <n> <file>` login - "login:<id>" - or an AdsPower download account's cookies - only when its line is marked
    "adspower:<id> cookies" - else ''; two lanes may hold one spare account: each still uses its own file), "locked"}]. No
    proxies saved: one unlocked "direct" lane = exactly as before. "direct" next to proxies only with RONA_LANES_DIRECT=1. At most max_lanes() of them (the
    first ones: RONA_MAX_LANES); every=True = every saved proxy, past that limit too (the list the member edits, "already saved?",
    scrub())."""
    out, seen = [], set()
    for raw, com, _ in _entries():
        if not _ok(raw):
            continue
        u = _norm(raw)
        k = _key(u)
        if k in seen:
            continue
        seen.add(k)
        m, lg = _MARK.match(com), _LOGIN.match(com)
        ck = (os.path.join(LANE_DIR, f"cookies_{m.group(1)}.txt") if m and m.group(2) else
              os.path.join(LANE_DIR, f"cookies_{lg.group(1)}.txt") if lg else "")
        out.append({"id": k, "proxy": u, "label": masked(u), "source": f"adspower:{m.group(1)}" if m else "env",
                    "mark": (f"adspower:{m.group(1)}" + (" cookies" if m.group(2) else "")) if m else (f"login:{lg.group(1)}" if lg else ""),
                    "cookies": ck if ck and os.path.exists(ck) else "", "locked": True})
    d = _direct()
    if d or not out:
        out.insert(0, {"id": "direct", "proxy": "", "label": "your own internet", "source": "direct", "mark": "", "cookies": "",
                       "locked": d})
    times = {}
    for i, l in enumerate(out, 1):                                      # numbered on the whole list: lane n is lane n either way
        l["n"] = i
        k = times[l["label"]] = times.get(l["label"], 0) + 1
        if k > 1:                                                       # two masked lines alike (same user, other password)
            l["label"] = f"{l['label']} #{k}"
    return out if every else out[:max_lanes()]


def _lock(lid):
    return os.path.join(LANE_DIR, lid + ".lock")


def _alive(pid):
    from studio.joblock import _alive as alive                         # Windows-safe (never os.kill(pid, 0) there)
    try:
        return alive(int(pid))
    except (TypeError, ValueError):
        return False


def _pstart(pid, cheap=True):
    """when that process started (a string, None = unknown): a pid reused by another program after a crash has another one.
    Windows / Linux: one cheap system call; macOS: `ps`, only when cheap=False - in the C locale and UTC, so every process gets
    the same text for one process (ps writes it in the language and time zone of whoever runs it: a studio started from an
    Italian Terminal would take an English console job's live process for "another program" and drop its lock or ride mark)."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        if not _K32:
            k = ctypes.WinDLL("kernel32", use_last_error=True)          # our own handle: joblock's kernel32 setup stays untouched
            k.OpenProcess.restype = wintypes.HANDLE
            k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
            k.CloseHandle.argtypes = (wintypes.HANDLE,)
            _K32.append(k)
        k = _K32[0]
        h = k.OpenProcess(0x1000, False, pid)                           # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            t = [wintypes.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                return None
            return str((t[0].dwHighDateTime << 32) | t[0].dwLowDateTime)
        finally:
            k.CloseHandle(h)
    try:
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as f:
            return f.read().rsplit(")", 1)[1].split()[19]                # field 22: start time since boot
    except (OSError, IndexError):
        pass
    if cheap:
        return None
    try:
        import subprocess
        return subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=5,
                              env={**os.environ, "LC_ALL": "C", "TZ": "UTC0"}).stdout.strip() or None
    except Exception:
        return None


def _me():
    if not _ME:
        _ME.append(_pstart(os.getpid(), cheap=False))
    return _ME[0]


def holder(lid):
    """who holds this lane right now ({pid, what, since, lane}) or None: free, or a STALE lock - its process is gone (or the pid now
    belongs to another program), or it was not refreshed for STALE_S s (a live holder refreshes it every BEAT_S s). A holder that is
    provably the same live process (same start time) keeps it up to LIVE_S: a laptop that slept 10 min must not lose its lane."""
    p = _lock(lid)
    try:
        age = time.time() - os.path.getmtime(p)
    except OSError:
        return None
    try:
        with open(p, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):                                       # created this instant, not written yet
        return None if age > STALE_S else {"pid": None, "what": "starting", "since": time.time()}
    pid = info.get("pid")
    if not _alive(pid):
        return None
    rec = info.get("pstart")
    cur = _pstart(pid, cheap=age <= STALE_S) if rec else None
    if rec and cur:
        return info if cur == rec and age <= LIVE_S else None           # another start time: the pid was reused, the holder is gone
    return None if age > STALE_S else info


def _break(lid):
    """remove a STALE lock - under a short .break lock, and only the very file that was read and found stale (a lock another process
    has just made is never removed: a missing file is left alone, the caller simply tries O_EXCL again)"""
    b = _lock(lid) + ".break"
    try:
        os.close(excl_open(b, os.O_WRONLY | os.O_CREAT | os.O_EXCL))
    except FileExistsError:                                             # (also Windows' delete-pending .break: held)
        with contextlib.suppress(OSError):
            if time.time() - os.path.getmtime(b) > 30:                  # left by a process that died right here
                os.remove(b)
        return False
    except OSError:
        return False
    p = _lock(lid)
    try:
        with open(p, "rb") as f:
            seen = f.read()
        if holder(lid) is not None:
            return False
        with open(p, "rb") as f:
            if f.read() != seen:                                        # replaced meanwhile: not the stale one any more
                return False
        os.remove(p)
        return True
    except FileNotFoundError:
        return True                                                     # already gone: nothing removed
    except OSError:
        return False
    finally:
        with contextlib.suppress(OSError):
            os.remove(b)


def _beat():
    last = time.time()
    while True:
        time.sleep(min(5, BEAT_S))                                      # wakes often: right after a laptop resumes, not 60 s later
        if time.time() - last < BEAT_S:
            continue
        last = time.time()
        for lid in list(_HELD):
            with contextlib.suppress(OSError):
                os.utime(_lock(lid))                                    # "still mine": the lock never turns stale while held


def _take(lane, what):
    """lock this lane for this process: True when it got it (O_EXCL create - two processes can never both get it)"""
    if not lane.get("locked"):
        return True
    lid = lane["id"]
    if lid in _HELD:                                                    # another thread of this process has it
        return False
    os.makedirs(LANE_DIR, exist_ok=True)
    me = _me()
    for _ in range(2):
        try:
            fd = excl_open(_lock(lid), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:                                         # (also Windows' delete-pending lock file: held)
            if holder(lid) is not None or not _break(lid):
                return False
            continue
        except OSError:
            return False
        tok = uuid.uuid4().hex
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "pstart": me, "what": what, "since": time.time(), "lane": lane["label"], "token": tok}, f)
        with _HLOCK:
            _HELD[lid] = tok
            if not _HB:
                _HB.append(threading.Thread(target=_beat, daemon=True, name="lane-heartbeat"))
                _HB[0].start()
        return True
    return False


def _free(lid):
    with _HLOCK:
        tok = _HELD.pop(lid, None)
    if not tok:
        return
    p = _lock(lid)
    for _ in range(40):                                                 # Windows: another process may be reading it this instant
        try:
            with open(p, encoding="utf-8") as f:
                if json.load(f).get("token") != tok:
                    break                                               # not ours any more
            os.remove(p)
            break
        except (FileNotFoundError, ValueError):
            break
        except OSError:
            time.sleep(0.05)
    with contextlib.suppress(OSError):
        with open(os.path.join(LANE_DIR, lid + ".last"), "w") as f:
            f.write(str(time.time()))                                   # the next holder keeps today's spacing (HANDOVER_S)


def release(lane):
    """give a lane back (other processes may take it now). Safe to call twice, and for the unlocked direct lane."""
    if lane and lane.get("locked"):
        _free(lane["id"])


atexit.register(lambda: [_free(lid) for lid in list(_HELD)])


def _waiting(what):
    """this thread waits for a lane: say so in .lanes/ (a rushes download holding several lanes gives one back after its film)"""
    p = os.path.join(LANE_DIR, f"wait_{os.getpid()}_{threading.get_ident()}.json")
    with contextlib.suppress(OSError):
        os.makedirs(LANE_DIR, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "what": what, "since": time.time()}, f)
    return p


def others_waiting():
    """how many jobs of OTHER processes are waiting for a lane right now (their mark is refreshed every POLL_S s)"""
    n, me = 0, os.getpid()
    try:
        names = os.listdir(LANE_DIR)
    except OSError:
        return 0
    for f in names:
        m = re.fullmatch(r"wait_(\d+)_\d+\.json", f)
        if not m or int(m.group(1)) == me:
            continue
        p = os.path.join(LANE_DIR, f)
        try:
            age = time.time() - os.path.getmtime(p)
        except OSError:
            continue
        if age < 3 * POLL_S + 5 and _alive(m.group(1)):
            n += 1
        elif age > 60:
            with contextlib.suppress(OSError):
                os.remove(p)                                            # left by a job that crashed while waiting
    return n


def take(n=1, what="a download", timeout=None, tell=None, pick=None):
    """up to n free lanes for this job -> [lane, ...], held until release(lane). No proxies saved: [the direct lane] without any
    lock - exactly as before. pick(lane) -> False skips a lane (one this job saw fail); none left to pick -> [] at once. While every
    lane is busy (other videos are downloading) it waits, saying so once every 5 min, and marks itself as waiting in .lanes/;
    timeout (s) = give up -> []. A lane taken from another process starts HANDOVER_S after that process's last use."""
    tell = tell or say
    t0, said, wf = time.time(), 0, None
    try:
        while True:
            ls = lanes()
            if not any(l["locked"] for l in ls):
                return ls[:1]
            cands = [l for l in ls if pick is None or pick(l)]
            if not cands:
                return []
            got = []
            for l in sorted(cands, key=_ldown):                                             # working lanes first
                if len(got) < n and _take(l, what):
                    got.append(l)
            if got:
                break
            if timeout is not None and time.time() - t0 >= timeout:
                return []
            wf = _waiting(what)                                         # (re)written every POLL_S s: "still waiting"
            if time.time() - said > 300:
                busy = sorted({(holder(l["id"]) or {}).get("what") or "?" for l in cands})
                tell(f"[lanes] every download lane is busy ({', '.join(busy)}) - {what} waits for a free one" +
                     (" (one job per IP: " + ("raise RONA_MAX_LANES in .env" if cap_note(ls) else "add another proxy") +
                      " to download two videos at once)" if len(ls) == 1 else ""))
                said = time.time()
            time.sleep(POLL_S)
    finally:
        if wf:
            with contextlib.suppress(OSError):
                os.remove(wf)
    last = 0.0
    for l in got:
        with contextlib.suppress(OSError, ValueError):
            last = max(last, float(open(os.path.join(LANE_DIR, l["id"] + ".last")).read().strip() or 0))
    wait = HANDOVER_S - (time.time() - last)
    if 0 < wait <= HANDOVER_S:
        time.sleep(wait)
    return got


def acquire_lane(timeout=None, what="a download"):
    """the first free lane (waits up to timeout s while all are busy; None = none came free in time). release(lane) after."""
    got = take(1, what, timeout)
    return got[0] if got else None


@contextlib.contextmanager
def using(lane, swap=False, what=""):
    """with using(lane): every apply() / ffmpeg_env() / check() / explain() of THIS thread goes through that lane"""
    if lane is None:
        yield None
        return
    old = getattr(_TL, "box", None)
    _TL.box = {"lane": lane, "swap": swap, "what": what}
    try:
        yield lane
    finally:
        _TL.box = old


def _swap(b):
    """this thread's lane is down: move to a free working lane (the job goes on through another IP)"""
    cur = b["lane"]
    for ln in lanes():
        if ln["id"] == cur["id"] or _ldown(ln) or not ln["locked"]:
            continue
        if _take(ln, b["what"]):
            release(cur)
            b["lane"] = ln
            say(f"[lanes] lane {cur['n']} is not working - {b['what'] or 'the download'} goes on through lane {ln['n']} "
                f"({ln['label']})")
            return ln
    return None


@contextlib.contextmanager
def _riding(ln, what, swap=True):
    """this thread downloads through ln (a dead one is swapped by check(); swap=False: never - check() just says why, studio.fetch's
    lane workers stop instead, so a worker never lands on a lane its run stopped); released at the end"""
    box = {"lane": ln, "swap": swap, "what": what}
    old = getattr(_TL, "box", None)
    _TL.box = box
    try:
        yield ln
    finally:
        _TL.box = old
        release(box["lane"])


@contextlib.contextmanager
def _unlocked(what, ln=None):
    """every lane busy (run_lane / light with a wait): this thread rides the lane of the first saved proxy - the IP it goes through
    anyway (proxy()) - WITHOUT taking its lock (the other job keeps it; never released or swapped from here), so that lane's own
    YouTube login (lane_cookies / with_lane_login) and _tag() describe the IP it really uses: never the home cookies.txt through a
    proxy that has its own login. No proxy saved: nothing changes. While it rides, a mark in .lanes/ (ride_<pid>_<thread>.json)
    says so: a footage fetch holding that lane holds its next YouTube call until it is gone (riders(): one job per IP). The mark
    holds this process's start time from _me(), as a lane lock does (2026-11-07, a member's Mac: a cheap _pstart is None there,
    so every mark held None and a killed job's mark whose pid another program got was kept for 2 h). ln = ride THAT proxy lane
    instead of the first one (GitHub issue #14: the first proxy's lane rests after a bot check - studio.nichefinder's per-lane
    block - and the call goes around it on a lane that does not; the same mark, the same rules)."""
    ln = _first_lane() if ln is None else ln
    mk = None
    if ln is not None and ln.get("locked"):
        mk = os.path.join(LANE_DIR, f"ride_{os.getpid()}_{threading.get_ident()}.json")
        with contextlib.suppress(OSError):
            os.makedirs(LANE_DIR, exist_ok=True)
            with open(mk, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "started": _me(), "lane": ln["id"], "what": what, "since": time.time()}, f)
    try:
        with using(ln, what=what):
            yield None
    finally:
        if mk:
            with contextlib.suppress(OSError):
                os.remove(mk)


def riders(lid):
    """what OTHER jobs ride lane lid unlocked right now (_unlocked: a link download, the comment miner, the Script Reaper when every
    lane was busy) -> [what, ...]; a mark whose process is gone (or whose pid now belongs to another program: its start time
    differs - a job killed in Task Manager never removes its mark), or older than 2 h, is dropped. That start time is read with
    cheap=False: on a Mac only `ps` knows it (one call per mark of another live job; Windows / Linux: the same cheap call)."""
    out, me = [], (os.getpid(), threading.get_ident())
    try:
        names = os.listdir(LANE_DIR)
    except OSError:
        return out
    for f in names:
        m = re.fullmatch(r"ride_(\d+)_(\d+)\.json", f)
        if not m or (int(m.group(1)), int(m.group(2))) == me:
            continue
        p = os.path.join(LANE_DIR, f)
        try:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            stale = (time.time() - float(d.get("since") or 0) > LIVE_S or not _alive(m.group(1))
                     or (d.get("started") and _pstart(m.group(1), cheap=False) not in (None, d["started"])))
        except (OSError, ValueError):
            continue
        if stale:
            with contextlib.suppress(OSError):
                os.remove(p)
        elif d.get("lane") == lid:
            out.append(d.get("what") or "another job")
    return out


def _take_live(what, wait, pick=None):
    """run_lane(wait=) / light(): a free lane that WORKS, within wait s -> lane | None (none: the caller rides the first proxy unlocked).
    A lane known to be down is never taken (it would refuse the job while the first proxy only is busy), and a free lane whose
    handshake fails now (_check1: one CONNECT, cached per run) is given back and the next one tried. No proxies: the home lane.
    pick(lane) -> False skips a lane (a lane that rests after a YouTube bot check: studio.nichefinder.lane_free - GitHub issue #14)."""
    tried = set()
    while True:
        got = take(1, what, timeout=wait, tell=lambda s: None,
                   pick=lambda l: l["id"] not in tried and not _ldown(l) and (pick is None or pick(l)))
        if not got:
            return None
        ln = got[0]
        if not ln["locked"] or not ln["proxy"]:
            return ln
        with using(ln):
            why = _check1()
        if not why:
            return ln
        release(ln)
        tried.add(ln["id"])


def take_live(what, n=1, pick=None):
    """up to n free lanes that WORK now, never waiting -> [lane, ...] (locked; [] = none free): a lane known to be down is skipped,
    a proxy lane's handshake is tested once (_check1, cached per run) and a failing one given back. pick(lane) -> False skips a
    lane. studio.fetch's extra lanes for one video (never the unlocked home lane of a PC without proxies)."""
    got, tried = [], set()
    while len(got) < n:
        ls = [l for l in take(n - len(got), what, timeout=0, tell=lambda s: None,
                              pick=lambda l: l["id"] not in tried and not _ldown(l) and (pick is None or pick(l))) if l["locked"]]
        if not ls:
            break
        for ln in ls:
            tried.add(ln["id"])
            if ln["proxy"]:
                with using(ln):
                    why = _check1()
                if why:
                    release(ln)
                    continue
            got.append(ln)
    return got


def _ride_lane(pick):
    """the proxy lane a job with no free lane rides unlocked: the first saved proxy's (as before), or - pick given and the first one
    fails it (it rests after a YouTube bot check: GitHub issue #14) - the first proxy lane in use that passes pick and is not known
    down; None = the first one (no lane passes: the caller's own block check says why)"""
    if pick is None:
        return None
    fl = _first_lane()
    if fl is None or pick(fl):
        return None
    return next((l for l in lanes() if l.get("proxy") and pick(l) and not _ldown(l)), None)


@contextlib.contextmanager
def run_lane(what="a download", wait=None, pick=None):
    """with run_lane("footage fetch (slug)"): ... - ONE lane for a whole single-threaded job (waits while all are busy). A lane
    that stops working is swapped by check() for another free one. No proxies saved: nothing changes.
    wait=s: wait at most s for a free WORKING lane (_take_live: a known-down lane is never taken, a dead one is given back) - wait=0
    under the PC-wide YouTube lock (studio.ytlock: never that lock held while waiting for a lane; studio.linkdl's page downloads).
    None free in time -> yields None: the job goes through the first saved
    proxy without a lane (as before lanes existed), said once - on that proxy's lane unlocked (_unlocked: its own YouTube login,
    never cookies.txt through a proxy that has one). Inside a lane already (with wait=): that lane. pick(lane) -> False (with
    wait=): that lane is never taken nor ridden (a lane resting after a YouTube bot check - studio.nichefinder.lane_free)."""
    if wait is not None and _cur() is not None:
        yield _cur()
        return
    got = take(1, what) if wait is None else [l for l in [_take_live(what, wait, pick)] if l]
    if not got:
        alt = _ride_lane(pick) if wait is not None else None
        busy = sorted({(holder(l["id"]) or {}).get("what") or "?" for l in lanes() if l["locked"]})
        say(f"[lanes] every download lane is busy ({', '.join(busy)}) - {what} goes through "
            f"{(alt or {}).get('label') or masked() or 'your own internet'} "
            "alongside them instead of waiting (another proxy would give it a lane of its own)")
        with _unlocked(what, alt):
            yield None
        return
    ln = got[0]
    if ln["locked"] and len(lanes()) > 1:
        say(f"[lanes] {what} downloads through lane {ln['n']} ({ln['label']})")
    with _riding(ln, what):
        yield ln


@contextlib.contextmanager
def light(what="a YouTube lookup", wait=20, pick=None):
    """short YouTube calls outside the download jobs (Script Reaper sources, the old main.py fetcher): a free lane when one comes
    free within `wait` s, else the first saved proxy without a lock (a few metadata calls next to a running job beat making the
    member wait). Inside a lane already: that lane. No proxies saved: nothing changes. Under the PC-wide YouTube lock
    (studio.ytlock) pass wait=0: a free lane or the first proxy at once, never that lock held while waiting for a lane.
    Build the yt-dlp options (apply()) INSIDE the block: options applied before keep the first proxy on the home lane. A lane known
    to be down is skipped and a dead one given back (_take_live). None free: that first proxy's lane is ridden unlocked (_unlocked:
    its own YouTube login goes with its IP). pick(lane) -> False: that lane is never taken nor ridden - the Video Reaper / Niche
    Finder pass studio.nichefinder.lane_free (a lane resting after a YouTube bot check: GitHub issue #14)."""
    if _cur() is not None:
        yield _cur()
        return
    ln = _take_live(what, wait, pick)
    if ln is None:
        with _unlocked(what, _ride_lane(pick)):
            yield None
        return
    with _riding(ln, what) as ln:
        yield ln


# ------------------------------------------------------------------ changing it
def status():
    raw, src = _raw()
    try:
        p, problem = _norm(raw), ""
    except ValueError as e:
        p, problem = "", f"The saved proxy is not usable ({e}) - downloads use your own internet"
    return {"set": bool(p), "masked": masked(p) if p else "", "source": src if raw else "", "problem": problem}


def lanes_status():
    """for the page / CLI: every lane masked, what uses it now, and which saved proxies are not usable (never a password)"""
    ls = lanes()
    groups = login_groups(ls)                           # lanes that share one spare account: allowed, a calm INFO line each group
    rows = [{"n": l["n"], "key": l["id"], "label": l["label"], "source": l["source"], "cookies": bool(l["cookies"]),
             "same_login": "home" if l["cookies"] and _is_home(l["cookies"]) else "",   # "home": bot checks ahead (a PROBLEM)
             "shared_with": next(([m for m in g if m != l["n"]] for g in groups if l["n"] in g), []),
             "busy": ((holder(l["id"]) or {}).get("what") or "") if l["locked"] else ""} for l in ls]
    problems = []
    for i, (raw, _, where) in enumerate(_entries(), 1):
        try:
            _norm(raw)
        except ValueError as e:
            problems.append(f"Proxy {i} ({where}) is not usable: {e}.")
    alll = lanes(every=True)
    px, every = [l for l in ls if l["proxy"]], [l for l in alll if l["proxy"]]
    return {"count": len(px), "saved": len(every), "max": max_lanes(), "note": cap_note(ls), "lanes": rows,
            "text": "\n".join(l["label"] for l in every), "direct": _direct(), "web_only": web_only(), "problems": problems,   # text: EVERY saved one (the box)
            "login_info": [share_info(g) for g in groups],                 # the page's proxy box shows them (INFO, not a problem)
            "lost_login": [x["text"] for x in lost_logins(every)],     # a login no new proxy got: kept, said until given back
            "proxies": proxy_rows(ls, alll, groups)}                   # one box per saved proxy (its login, its Test, its last test)


def proxy_rows(ls=None, every=None, groups=None):
    """the page's proxy boxes (2026-11-07): one row per line of the proxy list, in its order - EVERY saved proxy, also those past
    RONA_MAX_LANES (saved, not used now: "used" false) - + the home internet first when it is a lane (`direct on`):
    [{"line" (1 = the first saved proxy; None = the home internet), "n" (its lane number: `cookies <n>`, the server's "lane N"
    words), "key", "label" (masked), "source", "ads" (its AdsPower profile id, '' = pasted), "cookies" (it has its OWN YouTube
    login), "login_at" (when that login was added, epoch s), "same_login" ("home" = the home account: a PROBLEM), "login_state"
    ({state: stale | blocked, at} = that login was found no longer working - .lanes/logins.json, for its CURRENT file), "shared_with"
    (the LINES of the other proxies on the same spare account), "used", "busy", "test" (its last Test: {ok, verdict, at} | None)}].
    No cookie, no password."""
    ls = lanes() if ls is None else ls
    every = lanes(every=True) if every is None else every
    groups = login_groups(ls) if groups is None else groups
    used, lines = {l["id"] for l in ls}, {l["n"]: i for i, l in enumerate([x for x in every if x["proxy"]], 1)}
    tests = _tests_read()
    out = []
    for l in every:
        if not l["proxy"] and l["id"] not in used:                      # the home internet only as a lane (direct on)
            continue
        ck = l["cookies"]
        try:
            at = int(os.path.getmtime(ck)) if ck else None              # the copy's time = when the login was added
        except OSError:
            at = None
        t = tests.get(l["id"])
        lv = login_verdict(l) if ck else None
        out.append({"line": lines.get(l["n"]), "n": l["n"], "key": l["id"], "label": l["label"], "source": l["source"],
                    "ads": l["source"][len("adspower:"):] if l["source"].startswith("adspower:") else "",
                    "cookies": bool(ck), "login_at": at, "same_login": "home" if ck and _is_home(ck) else "",
                    "login_state": ({"state": lv["state"], "at": lv["at"]} if lv and lv["state"] in ("stale", "blocked") else None),
                    "shared_with": [lines[m] for g in groups if l["n"] in g for m in g if m != l["n"] and m in lines],
                    "used": l["id"] in used, "busy": ((holder(l["id"]) or {}).get("what") or "") if l["id"] in used and l["locked"] else "",
                    "test": {k: t.get(k) for k in ("ok", "verdict", "at")} if isinstance(t, dict) else None})
    return out


# ------------------------------------------------------------------ the last Test of each lane (the page's proxy boxes show it)
TESTS_NAME = "tests.json"                                             # in LANE_DIR (git-ignored): lane id -> {ok, verdict, at}
_TESTS_LOCK = threading.Lock()


def _tests_read():
    try:
        with open(os.path.join(LANE_DIR, TESTS_NAME), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _tests_note(rows=(), drop=()):
    """remember each tested lane's verdict by its id (rows: {key, ok, verdict}; the verdicts are masked already), forget the lanes in
    drop (a new / removed login: its old verdict would mislead) and every lane that is no longer saved. Never raises."""
    try:
        with _TESTS_LOCK:
            d, now = _tests_read(), int(time.time())
            for r in rows:
                if r.get("key"):
                    d[r["key"]] = {"ok": bool(r.get("ok")), "verdict": str(r.get("verdict") or "")[:1500], "at": now}
            for k in drop:
                d.pop(k, None)
            keep = {l["id"] for l in lanes(every=True)}
            d = {k: v for k, v in d.items() if k in keep}
            os.makedirs(LANE_DIR, exist_ok=True)
            p = os.path.join(LANE_DIR, TESTS_NAME)
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(p + ".tmp", p)
    except Exception:                                                   # a note never breaks a test
        pass


def _write(data):
    tmp = ENV_FILE + ".tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:    # it holds a password: owner only
            f.write(data)                                               # (never the old .env's mode copied onto it: a 0644 .env
        try:                                                            #  stayed readable by every account of a Mac - report 1, M-03)
            os.replace(tmp, ENV_FILE)
        except OSError:                                                 # .env held open (Windows): write it in place
            with open(ENV_FILE, "wb") as f:
                f.write(data)
        if os.name != "nt":                                             # macOS / Linux: owner-only, also after the in-place write
            with contextlib.suppress(OSError):                          # (Windows: the folder's ACL decides)
                os.chmod(ENV_FILE, 0o600)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)                                              # never left behind (holds the password)


def _read():
    try:
        data = open(ENV_FILE, "rb").read()
    except FileNotFoundError:
        data = None
    return data, (data.splitlines(keepends=True) if data else []), (b"\r\n" if data and b"\r\n" in data else b"\n")


def save(url):
    """save the proxy as the RONA_PROXY line of .env ('' removes it: the line becomes empty, so it also beats an old copy in the
    environment). Every other byte of .env stays as it was. The lane keeps its mark - its own YouTube login / AdsPower profile -
    when the same proxy is saved again, or a new password / session on the same host:port (the rules of _carry); a proxy on
    another address drops that login (it was made through the old IP). Returns status(); ValueError for something that is not
    a proxy."""
    p = _norm(url)
    _STATE.clear()
    old = []
    for raw, com, which in _entries():                                  # the lane the RONA_PROXY line holds now
        if which == KEY and _ok(raw):
            k0 = _key(_norm(raw))
            old = [l for l in lanes(every=True) if l["proxy"] and l["id"] == k0][:1]
            break
    c = _carry(old, [(p, "")])[0][0][1] if (p and old) else ""
    with _LOCK:
        _STATE.clear()
        data, lines, nl = _read()
        hits = [i for i, l in enumerate(lines) if _IS.match(l)]
        if not p and not hits and not os.environ.get(KEY):
            return status()                                             # nothing saved anywhere: leave .env alone
        new = _mk(KEY, p, c)
        for i in hits:
            lines[i] = new + lines[i][len(lines[i].rstrip(b"\r\n")):]
        if not hits:
            if lines and not lines[-1].endswith((b"\n", b"\r")):
                lines[-1] += nl
            lines.append(new + nl)
        out = b"".join(lines)
        if out != data:
            _write(out)
    om = _LOGIN.match(old[0]["mark"] or "") if old else None
    if om and c != old[0]["mark"]:                                      # its login did not move with it: its file goes (as _put
        _STATE.clear()                                                  # does), unless another lane still uses it
        if not any(l["mark"] == old[0]["mark"] for l in lanes(every=True)):
            with contextlib.suppress(OSError):
                os.remove(os.path.join(LANE_DIR, f"cookies_{om.group(1)}.txt"))
            _login_gone(os.path.join(LANE_DIR, f"cookies_{om.group(1)}.txt"))
    return status()


def _mk(key, u, c=""):
    return (f"{key}={u}" + (f"   # {c}" if c else "")).encode("utf-8")


def _put(entries, lost=()):
    """the whole list -> .env: the first proxy on the RONA_PROXY line, the others as RONA_PROXIES lines right after it (or where the
    RONA_PROXIES lines were, or at the end). Every other byte stays. An emptied setting keeps an empty line, which beats an old copy
    in the environment (exactly like save('')). lost = _carry's lost logins: their files are parked (_park), never deleted."""
    with _LOCK:
        _STATE.clear()
        data, lines, nl = _read()
        h1 = [i for i, l in enumerate(lines) if _IS.match(l)]
        hm = [i for i, l in enumerate(lines) if _ISM.match(l)]
        first = [_mk(KEY, *entries[0])] if entries else ([_mk(KEY, "")] if h1 or os.environ.get(KEY) else [])
        rest = [_mk(KEYS, u, c) for u, c in entries[1:]] or ([_mk(KEYS, "")] if hm or os.environ.get(KEYS) else [])
        out, done = [], False
        for i, l in enumerate(lines):
            end = l[len(l.rstrip(b"\r\n")):]
            if i in h1:
                out.append(first[0] + end)
                if i == h1[-1] and rest:
                    if not end:
                        out[-1] += nl
                    out += [r + nl for r in rest]
                done = done or i == h1[-1]
            elif i in hm:
                if not h1 and not done:
                    blk = first + rest
                    out += [b + nl for b in blk[:-1]] + [blk[-1] + (end or b"")]
                    done = True
            else:
                out.append(l)
        if not done and (first or rest):
            if out and not out[-1].endswith((b"\n", b"\r")):
                out[-1] += nl
            out += [b + nl for b in first + rest]
        new = b"".join(out)
        if new != (data or b""):
            _write(new)
        _park(lost)
        _drop_cookies({m.group(1) for _, c in entries for m in [_MARK.match(c or "")] if m and m.group(2)}
                      | {m.group(1) for _, c in entries for m in [_LOGIN.match(c or "")] if m})
    lost_logins()                                                       # a parked login whose proxies are gone goes too


def _drop_cookies(keep):
    """AdsPower download-account cookies of profiles that are no longer a lane marked "cookies": deleted (Remove all = all of them),
    so a profile imported again later never gets its YouTube login back without --cookies"""
    with contextlib.suppress(OSError):
        for f in os.listdir(LANE_DIR):
            m = re.fullmatch(r"cookies_([A-Za-z0-9_-]+)\.txt", f)
            if m and m.group(1) not in keep:
                with contextlib.suppress(OSError):
                    os.remove(os.path.join(LANE_DIR, f))
                _login_gone(os.path.join(LANE_DIR, f))                  # (its temp copies in this process: at once)


LOST_DAYS = 30                       # a lane login that no new proxy could be given (lost_logins) is kept this long
_LOST_LOCK = threading.Lock()
_LID = re.compile(r"[A-Za-z0-9_-]+")


def _lost_dir():
    return os.path.join(LANE_DIR, "lost")


def _lost_read():
    try:
        with open(os.path.join(_lost_dir(), "lost.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if _LID.fullmatch(str(k)) and isinstance(v, dict)} if isinstance(d, dict) else {}


def _lost_write(d):
    """best effort (a status read must never fail on it): a file left without its entry goes after LOST_DAYS (lost_logins)"""
    p = os.path.join(_lost_dir(), "lost.json")
    if not d:
        with contextlib.suppress(OSError):
            os.remove(p)
        with contextlib.suppress(OSError):
            os.rmdir(_lost_dir())                                       # only when it is empty
        return
    tmp = f"{p}.{os.getpid()}.tmp"
    try:
        os.makedirs(_lost_dir(), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, p)
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _park(lost):
    """_carry's lost logins: each login file moves to .lanes/lost/ (git-ignored, kept LOST_DAYS from now) instead of being
    deleted, so the member can give it back to one of the new proxies (lost_logins / lost_text say how)"""
    if not lost:
        return
    with _LOST_LOCK:
        d = _lost_read()
        for x in lost:
            src = os.path.join(LANE_DIR, f"cookies_{x['lid']}.txt")
            if not _LID.fullmatch(x["lid"]) or not os.path.isfile(src):
                continue
            dst = os.path.join(_lost_dir(), f"cookies_{x['lid']}.txt")
            try:
                os.makedirs(_lost_dir(), exist_ok=True)
                os.replace(src, dst)
                _login_gone(src)                                        # (parked: no lane holds it now - its temp copies go)
                os.utime(dst)                                           # the 30 days count from today
            except OSError:
                continue
            d[x["lid"]] = {"hp": x["hp"], "was": x["was"], "at": time.time()}
        _lost_write(d)


def lost_logins(ls=None):
    """the lane logins _park kept that wait for a proxy: [{"lid", "hp", "was" (the lane number it had), "path" (the kept file),
    "lanes" (numbers of the proxies on that host:port without a login of their own), "text" (plain words + the console
    sentence)}]. Dropped (file and entry): older than LOST_DAYS, its file gone, or no proxy on its host:port without its own
    login any more (the member removed those proxies, gave each one a login, or pressed Remove all)."""
    with _LOST_LOCK:
        d = _lost_read()
        with contextlib.suppress(OSError):                              # a kept file without its entry: gone after LOST_DAYS too
            for f in os.listdir(_lost_dir()):
                m = re.fullmatch(r"cookies_([A-Za-z0-9_-]+)\.txt", f)
                fp = os.path.join(_lost_dir(), f)
                if m and m.group(1) not in d and time.time() - os.path.getmtime(fp) > LOST_DAYS * 86400:
                    os.remove(fp)
        if not d:
            return []
        ls = [l for l in (lanes(every=True) if ls is None else ls) if l.get("proxy")]
        out, keep = [], {}
        for lid, e in d.items():
            p = os.path.join(_lost_dir(), f"cookies_{lid}.txt")
            free = [l["n"] for l in ls if _hp_text(_hp(l["proxy"])) == e.get("hp") and not l["cookies"]]
            try:
                old = time.time() - float(e.get("at") or 0) > LOST_DAYS * 86400
            except (TypeError, ValueError):
                old = True
            if old or not free or not os.path.isfile(p):
                with contextlib.suppress(OSError):
                    os.remove(p)
                continue
            keep[lid] = e
            out.append({"lid": lid, "hp": e.get("hp"), "was": e.get("was"), "path": os.path.abspath(p), "lanes": free,
                        "text": lost_text(e.get("was"), e.get("hp"), os.path.abspath(p), free)})
        if keep != d:
            _lost_write(keep)
        return out


def lost_text(was, hp, path, free):
    """the plain-words line for a lost lane login (CLI import / status, the page's proxy box)"""
    n = str(free[0]) if len(free) == 1 else "N"
    pick = "" if len(free) == 1 else (" (N = " + ", ".join(map(str, free[:-1])) + f" or {free[-1]}: your proxies on {hp} "
                                      "without a login of their own)")
    box = line_of(free[0]) if len(free) == 1 else None
    return (f"Proxy lane {was} lost its own YouTube login: its proxy became a new session on {hp} next to other new ones, and "
            f"which one should get that login can't be told. The login is kept for {LOST_DAYS} days - to give it back, drop that "
            f"file on that proxy's own box under Download proxies{f' (Proxy {box})' if box else ''}, or say in the Claude console: "
            f"add this login to my proxy lane {n}: {path}{pick}")


def mark_cookies(pid, on=True):
    """the .env line(s) of AdsPower profile pid's lane get / lose the "cookies" mark (lanes() attaches its cookies file only then);
    every other byte stays. -> True when a line was marked"""
    pat = re.compile(rf"adspower:{re.escape(str(pid))}(\s+cookies)?\s*$")
    with _LOCK:
        data, lines, nl = _read()
        hit = False
        for i, l in enumerate(lines):
            if not (_IS.match(l) or _ISM.match(l)):
                continue
            body = l.rstrip(b"\r\n")
            if pat.match(_comment(body)):
                lines[i] = _mk(KEY if _IS.match(l) else KEYS, _value(body), f"adspower:{pid}" + (" cookies" if on else "")) + l[len(body):]
                hit = True
        if hit and b"".join(lines) != (data or b""):
            _write(b"".join(lines))
    return hit


def add(entries):
    """more lanes: [(url, comment)] appended as RONA_PROXIES lines after the last proxy line (or at the end of .env); every other
    byte stays, and lines this tool can't read are kept. A proxy that is already a lane is skipped; an AdsPower profile that is
    already a lane with ANOTHER proxy (its proxy changed in AdsPower) gets its line updated (mark kept). -> the urls added / updated."""
    with _LOCK:
        cur = [l for l in lanes(every=True) if l["proxy"]]
        have, new, upd = {l["id"] for l in cur}, [], []
        prof = {l["source"]: l for l in cur if l["source"].startswith("adspower:")}
        for u, c in entries:
            if not u or _key(u) in have:
                continue
            have.add(_key(u))
            m = _MARK.match(c or "")
            old = prof.pop(f"adspower:{m.group(1)}", None) if m else None
            (upd.append((old, u)) if old else new.append((u, c)))
        if not new and not upd:
            return []
        data, lines, nl = _read()
        for old, u in list(upd):
            for i, l in enumerate(lines):
                body = l.rstrip(b"\r\n")
                if ((_IS.match(l) or _ISM.match(l)) and _comment(body) == old["mark"] and _ok(_value(body))
                        and _norm(_value(body)) == old["proxy"]):
                    lines[i] = _mk(KEY if _IS.match(l) else KEYS, u, old["mark"]) + l[len(body):]
                    break
            else:                                                       # its line holds several proxies: add it as a new line
                upd.remove((old, u))
                new.append((u, old["mark"]))
        if new:
            at = max([i for i, l in enumerate(lines) if _IS.match(l) or _ISM.match(l)] or [len(lines) - 1])
            blk = [_mk(KEYS, u, c) + nl for u, c in new]
            if 0 <= at < len(lines) and not lines[at].endswith((b"\n", b"\r")):
                lines[at] += nl
            lines[at + 1:at + 1] = blk
        _write(b"".join(lines))
        _STATE.clear()
    return [u for _, u in upd] + [u for u, _ in new]


def _hp(u):
    _, _, _, host, port, _ = _split(u)
    return host.lower(), port


def _user(u):
    return unquote(_split(u)[1])


def _hp_text(hp):
    host, port = hp
    return f"[{host}]:{port}" if ":" in host else f"{host}:{port}"


def _carry(old, entries):
    """the new list [(url, comment)] that replaces the old lanes -> (the same list where each address keeps the mark of the lane it
    replaces, [url that kept a YouTube login], [lost login: {"lid", "hp", "was"}]). The same address (its key: password included)
    keeps its mark (AdsPower or login). A changed password / session on the same host:port: per host:port, the old lanes that LEFT
    the list and the new addresses that CAME (not saved before, no mark of their own) are paired - first by a user name that is
    once on each side (a new password; one IP per user name on some gateways), then the rest in order when as many left as came
    (one old lane -> one new address; a refreshed session list of one gateway: every new session there is a new IP alike) - and
    each paired address takes its old lane's `login:` mark. Otherwise nothing is guessed: the login of such a lane is LOST (its
    host:port still has new addresses, none got it) - _put parks its file and the member is told (lost_logins). A lane whose
    host:port has no new address was removed: its login goes. Each login goes to one lane only."""
    by_key = {l["id"]: l for l in old}
    new_keys = {_key(u) for u, _ in entries if u}
    gone, came = {}, {}
    for l in old:
        if l["id"] not in new_keys and not l["source"].startswith("adspower:"):
            gone.setdefault(_hp(l["proxy"]), []).append(l)
    for u, c in entries:
        if u and not c and _key(u) not in by_key:
            came.setdefault(_hp(u), []).append(u)
    pair = {}                                                           # new url -> the old lane it replaces
    for hp, gl in gone.items():
        gl, cl = list(gl), list(came.get(hp, []))
        for l in list(gl):
            un = _user(l["proxy"])
            a, b = [u for u in cl if _user(u) == un], [x for x in gl if _user(x["proxy"]) == un]
            if un and len(a) == 1 and len(b) == 1:
                pair[a[0]] = l
                cl.remove(a[0])
                gl.remove(l)
        if len(gl) == len(cl):
            pair.update(zip(cl, gl))
    used = {m.group(1) for _, c in entries for m in [_LOGIN.match(c or "")] if m}
    out, kept = [], []
    for u, c in entries:
        if not c:
            l = by_key.get(_key(u))
            if l and l["mark"]:
                c = l["mark"]
            elif u in pair:
                m = _LOGIN.match(pair[u]["mark"] or "")
                if m and m.group(1) not in used:
                    c = f"login:{m.group(1)}"
            m = _LOGIN.match(c or "")
            if m and m.group(1) not in used | {k for _, k in kept}:
                kept.append((u, m.group(1)))
            elif m:
                c = ""                                                  # that login already rides on another lane
        out.append((u, c))
    have = {m.group(1) for _, c in out for m in [_LOGIN.match(c or "")] if m}
    lost = [{"lid": m.group(1), "hp": _hp_text(hp), "was": l["n"]} for hp, gl in gone.items() if came.get(hp) for l in gl
            for m in [_LOGIN.match(l["mark"] or "")] if m and m.group(1) not in have]
    return out, [u for u, _ in kept], lost


def save_list(text):
    """the page's box: one proxy per line (or comma separated). A line shown masked (user:***@host:port, " #2" on a repeated one)
    keeps that saved proxy as it was (AdsPower mark included); a new line is checked like save(); an empty box removes every proxy. ValueError names the
    line, never echoes it. -> status() + lanes_status()"""
    keep = {l["label"]: l for l in lanes(every=True) if l["proxy"]}
    entries, seen = [], set()
    rows, notes = _proxy_lines(text)
    for i, line in rows:
        for piece in _pieces(line, keep):
            if piece in keep:
                l = keep[piece]
                u, c = l["proxy"], l["mark"]                            # its AdsPower mark (and cookies mark) stays
            elif "***" in piece:
                raise ValueError(f"Line {i}: a hidden proxy can only be kept as it was - paste it again in full")
            else:
                try:
                    u, c = _norm(piece), ""
                except ValueError as e:
                    raise ValueError(f"Line {i}: {e}")
            if u and _key(u) not in seen:
                seen.add(_key(u))
                entries.append((u, c))
    if not entries and notes:                                           # only a header / words: never "remove every proxy"
        raise ValueError(NO_PROXY)
    entries, kept, lost = _carry([l for l in keep.values()], entries)     # a full address pasted again keeps its YouTube login
    _put(entries, lost)
    return {**status(), **lanes_status(), "kept_login": len(kept)}     # lanes_status()["lost_login"]: a login no proxy got


NO_PROXY = ("No proxy address found - one proxy per line: http://user:pass@host:port, socks5://user:pass@host:port, "
            "host:port:user:pass, or a row of your provider's table (IP, port, user, password)")
_INVIS = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d\u2060"), None)    # copied from web pages / saved by Notepad
_IPISH = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.])|\[[0-9A-Fa-f:.]+\]|[^\s@]+:[^\s@]*@|@[^\s@:]+:\d")
_NAMEISH = re.compile(r"://|(?<![\w.-])localhost(?![\w.-])|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", re.I)
_PORTISH = re.compile(r"(?<![\w.-])\d{1,5}(?![\w.-])")


def _proxy_lines(text):
    """-> ([(line number, line)] of every line that may hold a proxy, number of header / note lines left out). Left out: empty
    lines, comments (# or //) and lines with no IP, no user:pass@ and no host name + port number in them - a table's header
    ("IP Port User Password"), "my proxies:", an expiry date, the seller's website or e-mail. A line with an IP that is not a
    proxy is NOT left out: it is reported (a row with a broken port must never vanish silently)."""
    rows, notes = [], 0
    for i, line in enumerate((text or "").splitlines(), 1):
        line = line.translate(_INVIS).strip()
        if not line or line.startswith(("#", "//")):
            continue
        if _IPISH.search(line) or (_NAMEISH.search(line) and _PORTISH.search(line)) or _ok(line):
            rows.append((i, line))
        else:
            notes += 1
    return rows, notes


# ------------------------------------------------------------------ proxies from a file (the member's .txt - never shown)
MAX_FILE = 1 << 20                                                      # a proxy list is a few KB


def _find(path):
    """the path as the member said it ("Downloads/proxy", "C:\\Users\\me\\Desktop\\proxies.txt", "~/Desktop/proxy") -> an
    existing file / folder ('' = none): as given, then from the home folder (and OneDrive's), each also with .txt added"""
    p = os.path.expandvars(os.path.expanduser((path or "").strip().strip("'\"")))
    if not p:
        return ""
    tries = [p]
    if not os.path.isabs(p):
        tries += [os.path.join(d, p) for d in (os.path.expanduser("~"), os.environ.get("OneDrive") or "") if d]
    for t in tries:
        for c in (t, t + ".txt"):
            if os.path.exists(c):
                return os.path.abspath(c)
    return ""


def _text(f):
    """the file as text (UTF-8 / UTF-16 as Notepad saves it, else Windows-1252). ValueError in plain words, never its content."""
    if os.path.getsize(f) > MAX_FILE:
        raise ValueError("too big to be a proxy list (over 1 MB)")
    with open(f, "rb") as fh:
        b = fh.read()
    if b[:4] in (b"PK\x03\x04", b"%PDF", b"\xd0\xcf\x11\xe0") or b[:5] == b"{\\rtf":
        raise ValueError("not a plain text file (a Word / PDF document?) - save the list as a .txt file in Notepad")
    enc = next((e for bom, e in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")) if b.startswith(bom)),
               None)
    if not enc and len(b) % 2 == 0 and b:                               # UTF-16 without its BOM: every other byte is 0
        enc = ("utf-16-le" if b[1::2].count(0) >= 0.9 * (len(b) // 2) else
               "utf-16-be" if b[0::2].count(0) >= 0.9 * (len(b) // 2) else None)
    try:
        t = b.decode(enc or "utf-8")
    except UnicodeDecodeError:
        t = b.decode("cp1252", "replace")
    if "\0" in t:
        raise ValueError("not a plain text file - save the list as a .txt file in Notepad")
    return t


def import_file(path, replace=False):
    """proxies from the member's text file, or from every .txt file in a folder -> download lanes. The file is NEVER shown: each
    line is read like the page's box (every format _norm takes, a seller's table too; headers, notes and comments are left
    out), and only counts and masked lanes come back. Adds to the saved proxies (one already saved is skipped); replace=True:
    they become the whole list. Nothing found = .env untouched.
    -> {"path", "folder", "files": [{"name", "path", "proxies", "notes", "bad": [(line number, why)], "error"}], "found",
        "added": [url], "already", "removed"}. ValueError (plain words) when the path is not there."""
    where = _find(path)
    if not where:
        raise ValueError("Can't find that file or folder (also looked in your home folder) - give its full path, "
                         r"like C:\Users\you\Downloads\proxy.txt")
    folder = os.path.isdir(where)
    if folder:
        files = sorted(os.path.join(where, f) for f in os.listdir(where)
                       if f.lower().endswith(".txt") and os.path.isfile(os.path.join(where, f)))
        if not files:
            raise ValueError("No .txt file in that folder - save the proxy list there as a .txt file (Notepad)")
    else:
        files = [where]
    out, urls, seen = [], [], set()
    for f in files:
        r = {"name": os.path.basename(f), "path": f, "proxies": 0, "notes": 0, "bad": [], "error": ""}
        out.append(r)
        try:
            text = _text(f)
        except ValueError as e:
            r["error"] = str(e)
            continue
        except OSError:
            r["error"] = "can't open it (no permission, or another program has it open)"
            continue
        rows, r["notes"] = _proxy_lines(text)
        for i, line in rows:
            for piece in _pieces(line):
                if "***" in piece:
                    r["bad"].append((i, "a hidden proxy (***) - the file needs the whole address"))
                    continue
                try:
                    u = _norm(piece)
                except ValueError as e:
                    r["bad"].append((i, str(e)))
                    continue
                except Exception:                                       # never a message that could quote the line
                    r["bad"].append((i, "can't read it"))
                    continue
                if u:
                    r["proxies"] += 1
                    if _key(u) not in seen:
                        seen.add(_key(u))
                        urls.append(u)
    res = {"path": where, "folder": folder, "files": out, "found": len(urls), "added": [], "already": 0, "removed": 0, "kept_login": [],
           "lost_login": []}
    if not urls:
        return res
    if replace:
        old = [l for l in lanes(every=True) if l["proxy"]]
        before = {l["id"] for l in old}
        ents, res["kept_login"], lost = _carry(old, [(u, "") for u in urls])    # a lane's own YouTube login stays with its proxy
        _put(ents, lost)
        res["lost_login"] = [x["text"] for x in lost_logins() if x["lid"] in {y["lid"] for y in lost}]
        res["added"] = [u for u in urls if _key(u) not in before]
        res["removed"] = len(before - seen)
    else:
        res["added"] = add([(u, "") for u in urls])
    res["already"] = len(urls) - len(res["added"])
    return res


def delete_imported(res):
    """after import_file: deletes each file whose every proxy line was read (its proxies are in .env now) - a file with a line
    that could not be read is kept, and a .txt in the folder without any proxy is never touched; then the folder, if it is empty
    now. -> [(name, deleted, why kept)]"""
    done = []
    for r in res["files"]:
        if not r["proxies"] or r["bad"] or r["error"]:
            if r["proxies"] or r["bad"]:
                done.append((r["name"], False, f"{len(r['bad'])} line(s) could not be read - fix or delete it yourself"))
            continue
        try:
            os.remove(r["path"])
            done.append((r["name"], True, ""))
        except OSError:
            done.append((r["name"], False, "can't delete it (another program has it open?) - delete it yourself"))
    if res["folder"] and done and all(d for _, d, _ in done):
        with contextlib.suppress(OSError):
            os.rmdir(res["path"])                                       # only when nothing else is in it
    return done


def set_direct(on):
    """RONA_LANES_DIRECT=1/0 in .env (the home connection as one more lane), every other byte as it was"""
    _set_flag(DIRECT, on)


def set_web(on):
    """RONA_WEB_VIA_PROXY=1/0 in .env (the footage step's other web traffic only through the proxies), every other byte as it was"""
    _set_flag(WEB, on)


def web_only():
    """is RONA_WEB_VIA_PROXY on?"""
    return str(_get(WEB) or "").strip().lower() in ("1", "true", "yes", "on")


def _set_flag(name, on):
    _set_value(name, "1" if on else "0")


def _set_value(name, value):
    """NAME=value in .env (every line of that name rewritten, else one added at the end), every other byte as it was - the GPU
    soak test's opt-in (tools/gpu_setup.py soak: RONA_HWENC=qsv) writes it so too"""
    pat = re.compile(rb"\s*(?:export\s+)?" + name.encode() + rb"\s*=")
    with _LOCK:
        data, lines, nl = _read()
        new = f"{name}={value}".encode()
        hits = [i for i, l in enumerate(lines) if pat.match(l)]
        for i in hits:
            lines[i] = new + lines[i][len(lines[i].rstrip(b"\r\n")):]
        if not hits:
            if lines and not lines[-1].endswith((b"\n", b"\r")):
                lines[-1] += nl
            lines.append(new + nl)
        out = b"".join(lines)
        if out != (data or b""):
            _write(out)


# ------------------------------------------------------------------ testing it
def _mask_ip(ip):
    ip = str(ip or "?")
    return ".".join(ip.split(".")[:3]) + ".x" if ip.count(".") == 3 else ":".join(ip.split(":")[:3]) + ":x" if ":" in ip else ip


def _short(e, url=None):
    t = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    return scrub(scrub(t, url) if url else t)[:160]                  # that proxy, then every saved one (any lane's error)


def _has(m, *codes):
    return any(re.search(rf"(?<!\d){c}(?!\d)", m) for c in codes)       # 407, not port 14070


def _no_pw(url):
    """a proxy with a user name but no password (a seller's table copied without its Password column)"""
    try:
        from urllib.parse import urlsplit
        u = urlsplit(url or "")
        return bool(u.username) and u.password is None
    except ValueError:
        return False


SLOW_PROXY = "too slow - the proxy did not answer in time; try another server or country of your provider"
NO_PW = ("the password is missing - this proxy has a user name but no password: copy the Password column of your provider's "
         "table too (or use its Download button), then save it again")
BAD_LOGIN = "the proxy refused the login - check the user name and password your provider shows"
SOCKS_PORT = "this port speaks SOCKS5: save the same address with socks5:// in front (socks5://user:pass@host:port)"
HTTP_PORT = "this port speaks HTTP, not SOCKS5: save the same address with http:// in front"
NEEDS_LOGIN = ("this proxy wants a login: paste it with its user name and password (socks5://user:pass@host:port) - or, if your "
               "provider has an IP whitelist (authorized IPs), add your home IP there")
_CLOSED = re.compile(r"remote end closed|remotedisconnected|connection (?:was )?reset|connectionreset|connection aborted|"
                     r"connectionaborted|forcibly closed|(?<!\d)1005[34](?!\d)|closed the connection without an answer|badstatusline")
_S5PORT = {}                 # (host, port) of an http:// lane -> (it answers a SOCKS5 greeting, when): _speaks_socks5


def _speaks_socks5(url):
    """this http:// lane's port answers a SOCKS5 greeting (a SOCKS5-only provider's address pasted without socks5://) - asked once
    per 10 min (3 s at most), only after the proxy closed / reset / garbled its CONNECT answer"""
    import socket
    try:
        host, port = _hp(url)
        port = int(port)
    except (ValueError, TypeError):
        return False
    hit = _S5PORT.get((host, port))
    if hit and time.time() - hit[1] < 600:
        return hit[0]
    yes = False
    try:
        with socket.create_connection((host, port), timeout=3) as s:
            s.settimeout(3)
            s.sendall(b"\x05\x02\x00\x02")
            yes = s.recv(2)[:1] == b"\x05"
    except OSError:
        pass
    _S5PORT[(host, port)] = (yes, time.time())
    return yes


def _why_socks(m, url):
    """_why's words for SOCKS5 ('' = not about it): a socks5:// lane's own failure (_socks_open's words, in an error or as the
    relay's answer, or yt-dlp's Socks5Error words), and an http:// lane whose port speaks SOCKS5 (http.client's BadStatusLine of
    the SOCKS5 answer \\x05.., or a closed / reset CONNECT and the port answers a SOCKS5 greeting)"""
    if not is_socks(url):
        if ("this port speaks socks5" in m or re.search(r"^\x05|badstatusline\(\s*['\"](?:\\x05|\x05)", m)
                or (url and _CLOSED.search(m) and _speaks_socks5(url))):
            return SOCKS_PORT
        return ""
    if "this port speaks http" in m or "expected 05 got 48" in m:         # yt-dlp: "...Expected 05 got 48" (an 'H')
        return HTTP_PORT
    if "does not speak socks5" in m or "invalid response version" in m:
        return "this port does not answer as a SOCKS5 proxy - check the port: your provider gives one for SOCKS5"
    if "can't reach the socks5 proxy" in m:
        return ("can't reach the proxy - it did not answer (check the host and the port)" if "did not answer" in m else
                "can't reach the proxy - check the host and the port")
    if re.search(r"socks5 proxy (?:refused the login|wants a login)|general socks server failure|unknown username or invalid "
                 r"password|all offered authentication methods", m):     # a refused login (yt-dlp: "general SOCKS server failure")
        return NO_PW if _no_pw(url) else BAD_LOGIN if _split(url)[1] else NEEDS_LOGIN
    if "socks5 proxy did not answer" in m:
        return "the proxy did not answer as a SOCKS5 proxy - check the port your provider gives for SOCKS5, or its status page"
    if "socks5 proxy closed the connection at once" in m:
        return ("the proxy closed the connection at once - check the port; if your provider has an IP whitelist (authorized IPs), "
                "add your home IP there")
    if "connection not allowed by ruleset" in m:
        return "the proxy refused to open the site (SOCKS5: not allowed by its rules) - your plan may not allow it; ask your provider"
    g = re.search(r"network unreachable|host unreachable|connection refused|closed the connection instead", m)
    if g and ("socks5 proxy" in m or "socks5error" in m):                 # RFC 1928 replies 3 / 4 / 5: the proxy, not its site
        w = "it closed the connection" if g.group(0).startswith("closed") else g.group(0)
        return f"the proxy can't reach the site (SOCKS5: {w}) - try another server or country of your provider"
    if "ttl expired" in m or "socks5 proxy timed out" in m or "socks5 proxy did not open the site in time" in m:
        return SLOW_PROXY
    return ""


def _why(e, url, own=False):
    """the plain words for a call through proxy url that failed; own = that lane already has its OWN YouTube login (a bot check then
    means that login is logged out / expired, or the IP itself is flagged - never "give it its own login": a member did, and the
    tool still said so)"""
    m = str(e).lower()
    w = _why_socks(m, url)
    if w:
        return w
    login = _tunnel(m) == "401"                          # a CONNECT answered 401: proxy plans that refuse a login say it so
    #                                                      (2026-11-23: two of the owner's plans - it read "the proxy did not work")
    if _no_pw(url) and (login or any(k in m for k in ("407", "proxy authentication", "remote end closed", "connection aborted",
                                                      "remotedisconnected"))):
        return NO_PW
    if login or _has(m, "407") or "proxy authentication" in m:
        return BAD_LOGIN
    if _has(m, "402") or any(k in m for k in ("payment required", "bandwidth", "quota", "traffic limit")):
        return "your proxy plan is out of data or expired - check your provider's dashboard"
    if ("not a bot" in m or "sign in to confirm" in m or _has(m, "429") or "too many requests" in m) and own:
        return ("YouTube blocks this proxy too, even with its own YouTube login: that login may have been logged out or expired - open "
                "YouTube THROUGH this proxy again (its AdsPower profile), check that the spare account is still logged in, play a "
                "video, export fresh cookies and drop them on this proxy's own box under Download proxies (or tell Claude 'add this "
                "login to my proxy lane N') - or the proxy's IP itself is flagged: ask your provider for another sticky session or a "
                "residential IP")
    if "not a bot" in m or "sign in to confirm" in m or _has(m, "429") or "too many requests" in m:
        return ("YouTube blocks this proxy too: either use a residential proxy, or give this proxy its own YouTube login - open YouTube "
                "THROUGH this proxy (an AdsPower profile), log in with a spare Google account, export its cookies and drop the file on "
                "this proxy's own box under Download proxies (no chat needed), or tell Claude 'add this login to my proxy' "
                "(python -m studio.netproxy cookies <lane> <cookies.txt>)")
    if any(k in m for k in ("refused", "getaddrinfo", "name or service", "nodename", "no such host", "unreachable", "10061", "11001")):
        return "can't reach the proxy - check the host and the port"
    if "timed out" in m or "timeout" in m:
        return ("can't reach the proxy - it did not answer (check the host and the port)"
                if "unable to connect to proxy" in m or "connecttimeout" in m else SLOW_PROXY)
    if _has(m, "403") and ("tunnel" in m or "proxy" in m):
        return "the proxy refused to open YouTube (403) - your plan may not allow it; ask your provider"
    return "the proxy did not work: " + _short(e, url)


_IP_AT = "the IP check through it"


def _why_ip(e, url, at=_IP_AT):
    """_why for a failure BEFORE any YouTube request: the IP check through the proxy (IP_URLS, _ip()) or the proxy's CONNECT handshake
    (check()). Whatever came back (a 403, a 429, a refused tunnel) is the proxy's own answer, never YouTube blocking the lane -
    worded so (is_block: "before any YouTube call"), so a lane that shares its login never gets the shared-login hint for it"""
    w = _why(e, url)
    if w.startswith(("YouTube blocks", "the proxy did not work")):
        return f"the proxy itself failed before any YouTube call ({at}): " + _short(e, url)
    if at == _IP_AT and w.startswith("the proxy refused to open YouTube"):
        return "the proxy refused the connection (403) before any YouTube call - your plan may not allow it; ask your provider"
    return w


_IP_SITE = {}                                                       # proxy -> the IP site that last answered through it


class _Silent(Exception):
    """no IP-check site answered through the proxy in time, while YouTube does (_ip's alive): those sites, not the proxy"""


def _tunnel(e):
    """the status a proxy answered a CONNECT with ('504'), else ''"""
    m = re.search(r"tunnel connection failed: (\d{3})", str(e).lower())
    return m.group(1) if m else ""


def _hung(e, p):
    """no answer in time: a read timeout, or the proxy saying the site timed out (CONNECT 408 / 504 / 522 / 524)"""
    return _tunnel(e) in ("408", "504", "522", "524") or _why(e, p or "").startswith("too slow")


_ITSELF = re.compile(r"can't reach the socks5 proxy|socks5 proxy did not answer|socks5 proxy closed the connection at once|"
                     r"this port (?:speaks|does not speak)")


def _site_only(e, p):
    """a failure that can be ONE IP site's own, so the next site is tried: a hang; any CONNECT answer for that host but a wrong login
    (407) or a dead plan (402) - the proxy did answer (504 it timed out, 502 refused, 403 its block list); the site's own 403 / 429
    (_why words a 429 'YouTube blocks'); a page that is not an IP. Not a wrong password, a dead plan or a proxy that can't be
    reached - those fail every site alike (the relay's 502 for a SOCKS5 proxy it can't reach / that speaks no SOCKS5 too: _ITSELF)"""
    if _ITSELF.search(str(e).lower()):
        return False
    c = _tunnel(e)
    if c:
        return c not in ("402", "407")
    return _why(e, p or "").startswith(("too slow", "the proxy did not work", "YouTube blocks", "the proxy can't reach the site",
                                        "the proxy refused to open the site"))      # a SOCKS5 reply for that one site


def _yt_alive(p):
    """one tiny YouTube request through p (its empty generate_204 page: no login, no YtLock, not a session) -> False only when it
    hangs too: a dead proxy, told apart from IP-check sites that hang through a working one"""
    import yt_dlp
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "socket_timeout": 10, "proxy": as_http(p)}) as y:
            y.urlopen(YT_PING).read(1)
    except Exception as e:
        return not _hung(e, p)
    return True


def _ip(p, alive=None):
    """the public IP the internet sees - IPv4, or IPv6 when that is how it goes out (a proxy that exits on IPv6, a home line with
    IPv6) - (p=None: no proxy setting, the way downloads ran before), seconds the answering site took.
    Tries IP_URLS in turn, the one that answered last time through p first: one site that hangs through a proxy is not the proxy
    failing. alive (the proxy test: _yt_alive) is asked at the first hang - YouTube silent too raises that hang at once, so a dead
    proxy fails as fast as before. No site answered: _Silent when one of them hung, else the last error. A SOCKS5 proxy is asked
    through its local relay - the way the downloads go"""
    import ipaddress, yt_dlp
    o = {"quiet": True, "no_warnings": True, "socket_timeout": 10}
    if p is not None:
        o["proxy"] = as_http(p)
    errs = []
    with yt_dlp.YoutubeDL(o) as y:
        for u in sorted(IP_URLS, key=lambda u: u != _IP_SITE.get(p)):
            t = time.time()
            try:
                raw = y.urlopen(u).read(200).decode("utf-8", "replace").strip()
                ip = str(ipaddress.ip_address((json.loads(raw)["ip"] if raw.startswith("{") else raw).strip()))  # not a login page
                _IP_SITE[p] = u
                return ip, time.time() - t
            except Exception as e:
                if not _site_only(e, p):
                    raise
                if alive and _hung(e, p):
                    if not alive():
                        raise
                    alive = None
                errs.append(e)
    hung = [e for e in errs if _hung(e, p)]
    if hung:
        raise _Silent(f"no IP-check site answered in time ({_short(hung[-1], p)})")
    raise errs[-1]


_YTW = threading.local()      # .last = the warnings yt-dlp gave on this thread's last _yt_check
_YTG = threading.local()      # .gate: this thread's own way into the PC's YouTube queue for _yt_check (yt_gate) - none: YtLock()


@contextlib.contextmanager
def yt_gate(gate):
    """with yt_gate(gate): this thread's lane-test calls to YouTube (_yt_check: a test's ONE metadata call and its one retry, never
    its IP checks) enter the PC's YouTube queue through gate() - a context manager - instead of a plain YtLock() (studio.lanecheck,
    2026-11-28: the queue waited for at most 60 s, then blocked.json read again - a pause written meanwhile: no call). An Exception
    gate() raises is that lane's verdict, as any failed call's; a BaseException (studio.lanecheck.Stop) leaves test() as it is -
    nothing is noted for that lane. Unset (every other caller): YtLock(), exactly as before"""
    old = getattr(_YTG, "gate", None)
    _YTG.gate = gate
    try:
        yield
    finally:
        _YTG.gate = old


_PUZZLE = re.compile(r"signature solving failed|n challenge solving failed|without a js runtime|javascript runtime", re.I)


def _yt_warns():
    return list(getattr(_YTW, "last", None) or [])


class _WarnLog:
    """yt-dlp's logger for the test: its warnings kept (they tell YouTube's own hiccup - its player puzzle not solved - from a
    proxy YouTube refuses), everything else dropped"""
    def __init__(self, out):
        self.out = out

    def debug(self, m):
        pass

    info = debug

    def warning(self, m):
        self.out.append(str(m))

    error = warning


def _yt_check(p, ck=""):
    """ONE YouTube metadata call through the proxy ('' = straight out) -> the best video height YouTube offers it. No cookies,
    except a lane's own login (ck: `cookies <lane> <file>`; a temp copy of its own per call - yt-dlp rewrites its cookie file, and
    two tests at once must never swap logins - dropped once the YoutubeDL is closed: cookiecopy.held). Its warnings: _yt_warns()."""
    import yt_dlp
    warns = _YTW.last = []
    o = {"quiet": True, "no_warnings": True, "skip_download": True, "socket_timeout": 30, "retries": 1, "extractor_retries": 1,
         "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"], "proxy": as_http(p), "logger": _WarnLog(warns)}
    try:
        from studio.ytlock import YtLock as lock                        # one YouTube session per PC, when that module exists
    except ImportError:
        lock = contextlib.nullcontext
    gate = getattr(_YTG, "gate", None)                                  # (yt_gate: a lane test's own way into that queue)
    with cookiecopy.held(ck if ck and os.path.exists(ck) else None, "test") as tmp:     # (a login copy never stays in the temp folder)
        if tmp:
            o["cookiefile"] = tmp
        with (gate or lock)():
            with yt_dlp.YoutubeDL(o) as y:
                info = y.extract_info(TEST_VIDEO, download=False, process=False)
    return max([f.get("height") or 0 for f in (info or {}).get("formats") or [] if f.get("vcodec") != "none"] or [0])


def _test_one(p, home, step, ck=""):
    """one lane -> (ok, verdict, ip it shows). p '' = the home connection: only the YouTube check."""
    ip, unsure = home, ""
    if p:
        step(f"Testing {masked(p)}")
        ip, alive = None, lambda: _yt_alive(p)
        try:
            ip, sec = _ip(p, alive)
            step(f"With the proxy, YouTube sees {_mask_ip(ip)} ({sec:.1f} s)")
            if home and ip == home:
                return False, "the proxy does not change your IP - YouTube would still see your home internet; check the address", ip
            if sec > SLOW_S:
                return False, f"too slow - the proxy took {sec:.0f} s for a tiny page; try another server or country of your provider", ip
            for _ in range(2):                                   # one by one: a rotating proxy fails before a later hang hides it
                if _ip(p, alive)[0] != ip:
                    return False, ("your proxy changes IP on every request, and YouTube's video links only play from the IP that "
                                   "found them: choose a sticky session (same IP for 10-30 min) in your provider's dashboard, then "
                                   "Test again"), ip
            step("Same IP on 3 checks (sticky session)")
        except _Silent:              # some networks drop those sites while YouTube runs 4K through them (a member's Canadian ISP proxy)
            step(f"None of the {len(IP_URLS)} IP-check sites answered through the proxy in time, but YouTube does - testing "
                 "YouTube itself instead")
            unsure = (" - its IP could not be checked (no IP-check site answered through it): make sure it is a sticky session "
                      "(one IP for 10-30 min)" if ip is None else " - an IP re-check did not answer: make sure it is a sticky "
                      "session (one IP for 10-30 min)")
        except Exception as e:                                   # the IP check failed: the proxy's fault, never a YouTube block
            return False, (SLOW_PROXY if _hung(e, p) else _why_ip(e, p)), None    # hung: YouTube did not answer either
    try:
        t = time.time()
        best = _yt_check(p, ck)
        yt = time.time() - t
    except Exception as e:
        m = str(e).lower()
        if p and ck and _BOT_WORDS.search(str(e)):                      # a robot check WITH its own login: that login looks stale
            login_note_path(ck, "blocked", "YouTube asked for its robot check even with its login")
        if not p:
            return False, ("YouTube asks your own internet for the bot check - leave it out of the lanes (python -m studio.netproxy "
                           "direct off)" if "not a bot" in m or "sign in to confirm" in m else "YouTube did not answer: " + _short(e)), ip
        return False, ("too slow - YouTube did not answer through the proxy in time; try another server or country of your provider"
                       if "timed out" in m and "unable to connect to proxy" not in m else _why(e, p, bool(ck))), ip
    warn = _yt_warns()
    if ck and any(DEAD_CK.search(w) for w in warn):                    # the video may still answer - the login is dead all the same
        login_note_path(ck, "stale", "YouTube says its saved cookies are no longer valid")      # (bug mwdh701b, 2026-11-12)
        n_ = next((l["n"] for l in lanes(every=True) if l.get("cookies") and _same(l["cookies"], ck)), None)
        return False, ("its own YouTube login no longer works - YouTube says its cookies are no longer valid (the browser renewed "
                       "them after you exported them). Export a fresh one: " + _get_login(n_)), ip
    if best < 720:                    # ONE thin or empty answer is no verdict (a member's lane 2, 2026-11-07: "best quality 0p - use a
        step(f"YouTube gave {f'only {best}p' if best else 'no video'} this time - asking once more in {YT_RETRY_S} s")   # residential
        time.sleep(YT_RETRY_S)        # proxy, not a datacenter one", and 2160p seconds later on the same lane): YouTube is asked again
        try:
            t = time.time()
            b2 = _yt_check(p, ck)
            if b2 > best:
                best, yt = b2, time.time() - t
            warn += _yt_warns()
        except Exception as e:                                          # the second check failed: the first answer decides
            step(f"The second check did not answer ({_short(e, p)})")
    step(f"YouTube answered in {yt:.1f} s, best quality {best}p" + (" (with this lane's own YouTube login)" if ck else ""))
    if best < 720:
        if any(_PUZZLE.search(w) for w in warn):                        # yt-dlp could not solve YouTube's player puzzle: formats
            return False, ("YouTube's player check could not be solved on this PC this time (yt-dlp's JavaScript puzzle), so it "   # missing
                           "listed no full video - that is not " + ("your internet" if not p else "this proxy") + ": press Test again "
                           "in a minute (if every test says this, update the tool)"), ip
        if not p:
            return False, (f"YouTube only gives {best}p to your own internet (flagged) - leave it out of the lanes (direct off)" if best
                           else "YouTube sent no video to your own internet, twice in a row - an empty answer: press Test again in a "
                           "minute"), ip
        if not best:                                                    # an empty answer says nothing about the kind of proxy
            return False, ("YouTube sent no video through this proxy, twice in a row - an empty answer, which says nothing about the "
                           "kind of proxy: press Test again in a minute. If every test says it, YouTube refuses this proxy's IP for now: "
                           + ("it already has its own YouTube login - export fresh cookies through it, or ask your provider for "
                              "another IP" if ck else "give it its own YouTube login (step by step under Download proxies), or ask your "
                              "provider for another IP")), ip
        return False, (f"YouTube only gives {best}p through this proxy, twice in a row - it treats this IP like a datacenter one (ISP "
                       "proxies get that too): " + ("it already has its own YouTube login - export fresh cookies through it, or use a "
                                                    "residential proxy" if ck else "give it its own YouTube login (step by step under "
                                                    "Download proxies), or use a residential proxy")), ip
    if yt > YT_SLOW_S:
        return False, f"too slow - YouTube took {yt:.0f} s to answer through the proxy; try another server of your provider", ip
    if ck:
        login_note_path(ck, "ok")                                       # (a long fetch right after needs no check of its own)
    v = f"works - YouTube sees {_mask_ip(ip)}" if ip else f"works - YouTube gives {best}p through it"
    bare = (" - no YouTube login on this proxy yet: give it its own spare-account login (step by step under Download proxies) "
            "before you count on it for footage" if p and not ck else "")     # one passing check is not a whole video's clips
    return True, v + (" (with this lane's own YouTube login)" if ck else "") + unsure + bare, ip


_TRUSTED = []


def _trust():
    """Python's HTTPS uses the Windows / macOS certificate store (truststore), once per process. Antivirus HTTPS scanning (Avast /
    AVG Web Shield, Kaspersky, ESET, Bitdefender) and company proxies re-sign every HTTPS site with their own root certificate,
    which only the system store knows: yt-dlp alone loads certifi and fails with CERTIFICATE_VERIFY_FAILED - also on its download
    of YouTube's player-puzzle solver, which then fails silently (slow / missing formats). apply() / proxies() / urlopen() call
    it, so every YouTube path has it, also in a new module. ffmpeg is not concerned (it checks no certificate here / uses the
    system store)."""
    if _TRUSTED:
        return
    _TRUSTED.append(1)
    try:
        import truststore; truststore.inject_into_ssl()
    except Exception:                                                   # not installed (old setup): as before
        pass


def test(say=print, key=None, n=None):
    """per lane: your IP without and with the proxy (3 times: a rotating IP breaks every download), then ONE YouTube metadata call
    through it -> {"ok", "verdict", "steps", "proxy", "lanes": [{n, key, label, source, ok, verdict}]}, all masked. key (its id, the
    page's Test button on one proxy's box) or n (its lane number, `test <n>`) = that one saved proxy only - also one past
    RONA_MAX_LANES; {"missing": True} when it is not saved (any more). Each tested lane's verdict is remembered (.lanes/tests.json:
    the page's proxy boxes show it after a reload)."""
    try:                                               # (bug mxcc6o42) a key-log path this process can no longer open (an antivirus
        from studio import tlsenv                      #  web shield's) fails every lane's check before it connects, and each
        tlsenv.ensure(every=0)                         #  verdict is SAVED: one look first - set aside when it cannot be opened
    except Exception:                                  # noqa: BLE001 - a look never stops a test
        pass
    if key or n:
        return _test_key(key, n, say)
    ls = lanes()
    if len(ls) > 1 or (ls[0]["locked"] and not ls[0]["proxy"]):
        return _test_lanes(ls, say)
    p, steps = proxy(), []
    _STATE.clear()                                                      # downloads re-check it after a test

    def step(s):
        steps.append(scrub(s, p))
        if say:
            say(steps[-1])

    def done(ok, verdict):
        verdict = scrub(verdict, p)
        if say:
            say(("Verdict: " if ok else "Problem: ") + verdict)
        rows = [{"n": 1, "key": ls[0]["id"], "label": masked(p), "source": ls[0]["source"], "ok": ok, "verdict": verdict}] if p else []
        _tests_note(rows)
        return {"ok": ok, "verdict": verdict, "steps": steps, "proxy": masked(p) if p else "", "lanes": rows}

    _trust()
    try:
        home, _ = _ip(None)
        step(f"Without the proxy, YouTube sees {_mask_ip(home)}")
    except Exception as e:
        home = None
        step(f"Could not check your own IP ({_short(e, p)})")
    if not p:
        return done(False, status()["problem"] or "no proxy set - downloads use your own internet (only add one if YouTube blocks it)")
    ck1 = next((l.get("cookies") or "" for l in lanes() if l.get("proxy") == p), "")
    if ck1 and _is_home(ck1):                                           # no YouTube call: it would only cost a bot check
        ok, verdict = False, same_login_text("home", 1)
    else:
        ok, verdict, _ = _test_one(p, home, step, ck1)
    note = cap_note(ls)
    return done(ok, verdict + (f". {note}" if note else ""))


def _test_lanes(ls, say):
    _STATE.clear()
    steps, rows, seen = [], [], {}

    def step(s):
        steps.append(scrub(s))
        if say:
            say(steps[-1])

    _trust()
    try:
        home, _ = _ip(None)
        step(f"Without a proxy, YouTube sees {_mask_ip(home)}")
    except Exception as e:
        home = None
        step(f"Could not check your own IP ({_short(e)})")
    for l in ls:
        tag = f"Lane {l['n']} ({l['label']})"
        if l.get("cookies") and _is_home(l["cookies"]):                 # no YouTube call: it would only cost a bot check
            ok, verdict, ip = False, same_login_text("home", l["n"]), None
        else:                                                           # with its own login file (shared with another lane or not)
            try:
                ok, verdict, ip = _test_one(l["proxy"], home, lambda s, tag=tag: step(f"{tag}: {s}"), l.get("cookies") or "")
            except Exception as e:                                      # one lane's crash never stops the others
                ok, verdict, ip = False, _why(e, l["proxy"]) if l["proxy"] else _short(e), None
            if not ok and l["proxy"] and is_block(verdict):             # YouTube refuses it AND its login is another lane's account:
                h = shared_hint(l["n"])                                 # the one hint (sharing is allowed, it may be the cause here)
                if h:
                    verdict = verdict.rstrip(". ") + ". " + h
        if ok and ip and ip in seen:
            ok, verdict = False, (f"same IP as lane {seen[ip]} - both are one session: give each proxy its own sticky session "
                                  "(another session id or port from your provider)")
        elif ok and ip:
            seen[ip] = l["n"]
        verdict = scrub(verdict)
        step(f"{tag}: " + ("OK - " if ok else "PROBLEM - ") + verdict)
        rows.append({"n": l["n"], "key": l["id"], "label": l["label"], "source": l["source"], "ok": ok, "verdict": verdict})
    _tests_note(rows)
    bad = [r for r in rows if not r["ok"]]
    verdict = (f"all {len(rows)} lanes work - up to {len(rows)} downloads at the same time" if not bad else
               f"{len(rows) - len(bad)} of {len(rows)} lanes work - fix or remove: " +
               "; ".join(f"lane {r['n']}: {r['verdict']}" for r in bad))
    note = cap_note(ls)
    verdict += f". {note}" if note else ""
    if say:
        say(("Verdict: " if not bad else "Problem: ") + verdict)
    return {"ok": not bad, "verdict": verdict, "steps": steps, "proxy": next((r["label"] for r in rows if r["source"] != "direct"), ""),
            "lanes": rows}


def _test_key(key, n, say):
    """test(key= | n=): ONE saved lane - the page's Test on a proxy's own box, `test <lane n>` - with the same checks Test all makes
    for it (its own login file, the home account refused without a YouTube call, the shared-login hint on a block). Test all's
    "same IP as lane N" needs every lane at the same moment: only Test all says it."""
    l = next((x for x in lanes(every=True) if (x["id"] == key if key else str(x["n"]) == str(n))), None)
    if not l:
        return {"ok": False, "missing": True, "steps": [], "proxy": "", "lanes": [],
                "verdict": "that proxy is not saved any more - your proxy list changed"}
    _STATE.pop(l["proxy"] or l["id"], None)                             # its downloads re-check it after a test
    steps = []

    def step(s):
        steps.append(scrub(s))
        if say:
            say(steps[-1])

    _trust()
    home = None
    try:
        home, _ = _ip(None)
        step(f"Without a proxy, YouTube sees {_mask_ip(home)}")
    except Exception as e:
        step(f"Could not check your own IP ({_short(e)})")
    if l.get("cookies") and _is_home(l["cookies"]):                     # no YouTube call: it would only cost a bot check
        ok, verdict = False, same_login_text("home", l["n"])
    else:
        try:
            ok, verdict, _ = _test_one(l["proxy"], home, step, l.get("cookies") or "")
        except Exception as e:                                          # never a crash on the page
            ok, verdict = False, _why(e, l["proxy"], bool(l.get("cookies"))) if l["proxy"] else _short(e)
        if not ok and l["proxy"] and is_block(verdict):                 # blocked AND its login is another lane's account: the hint
            h = shared_hint(l["n"])
            if h:
                verdict = verdict.rstrip(". ") + ". " + h
    verdict = scrub(verdict)
    if say:
        say(("Verdict: " if ok else "Problem: ") + verdict)
    row = {"n": l["n"], "key": l["id"], "label": l["label"], "source": l["source"], "ok": ok, "verdict": verdict}
    _tests_note([row])
    return {"ok": ok, "verdict": verdict, "steps": steps, "proxy": l["label"] if l["proxy"] else "", "lanes": [row], "key": l["id"]}


def _can_prompt():
    """a terminal the member types in - not Claude's tool (stdin is NUL or a pipe there; Windows even calls NUL a tty)"""
    try:
        if not sys.stdin.isatty():
            return False
        if os.name == "nt":
            import ctypes, msvcrt
            return bool(ctypes.windll.kernel32.GetConsoleMode(msvcrt.get_osfhandle(sys.stdin.fileno()), ctypes.byref(ctypes.c_uint())))
        return True
    except Exception:
        return False


def _ask(a):
    u = " ".join(a).strip()
    if u:
        return u
    if not _can_prompt():
        sys.exit("Paste your proxy under Download proxies on the studio page (at the top of HOME), or run this in your own terminal window")
    import getpass
    u = getpass.getpass("Paste your proxy (http:// or socks5://user:pass@host:port) - it stays hidden: ").strip()
    if not u:
        sys.exit("Nothing pasted - nothing changed (to remove the proxies: python -m studio.netproxy clear)")
    return u


def _print_lanes():
    s = lanes_status()
    if s["count"] + s["direct"] <= 1:
        st = status()
        p = proxy()
        r1 = next((r for r in s["lanes"] if r["source"] != "direct"), None)
        print((f"Download proxy: {st['masked']} (from {st['source']})" if st["set"] else
               f"Download proxy: {masked(p)} (from .env)" if p else
               f"Download proxy: none - {st['problem'] or 'downloads use your own internet'}")
              + ("  [its own YouTube login]" if r1 and r1["cookies"] and r1["source"] == "env" else ""))
        if r1 and r1["same_login"]:
            print("  PROBLEM: " + same_login_text(r1["same_login"], r1["n"]))
    else:
        print(f"Download lanes: {len(s['lanes'])} (up to {len(s['lanes'])} downloads at the same time, one per IP)")
        for r in s["lanes"]:
            src = {"env": "  [its own YouTube login]" if r["cookies"] else "", "direct": ""}.get(
                r["source"], f"  [AdsPower profile {r['source'][9:]}{', its YouTube cookies' if r['cookies'] else ''}]")
            print(f"  lane {r['n']}  {r['label']}{src}" + (f"  - in use: {r['busy']}" if r["busy"] else ""))
            if r["same_login"]:
                print("    PROBLEM: " + same_login_text(r["same_login"], r["n"]))
        for x in s["login_info"]:                                       # one spare account on several lanes: allowed - calm
            print("  INFO: " + x)
        fl = _get("RONA_FETCH_LANES")                                    # studio.fetch: one video's shots on every free lane
        print("  A video's footage fetch uses " + (f"at most {fl} of them at once (RONA_FETCH_LANES={fl} in .env)" if fl else
                                                   "every free lane at once (RONA_FETCH_LANES=1 in .env: one lane per video)"))
    for x in s.get("lost_login") or []:                                 # a lane login no new proxy got: kept, how to give it back
        print("  NOTE: " + x)
    if s["note"]:
        print("  " + s["note"])
    for p in s["problems"]:
        print("  " + p)


def _import_cli(a):
    """python -m studio.netproxy import <file or folder> [--test] [--delete] [--replace] - prints counts and masked lanes only"""
    flags = {x.lower() for x in a if x.startswith("--")}
    path = " ".join(x for x in a if not x.startswith("--")).strip()
    if flags - {"--test", "--delete", "--replace"} or not path:
        sys.exit("Usage: python -m studio.netproxy import <file or folder> [--test] [--delete] [--replace]")
    try:
        r = import_file(path, replace="--replace" in flags)
    except ValueError as e:
        sys.exit(str(e))
    except OSError as e:                                                # .env not writable: its path, never a proxy
        sys.exit(f"Could not save the proxies ({type(e).__name__}: {e.strerror or 'error'}) - nothing from the file was shown")
    if r["folder"]:
        print(f"Folder {os.path.basename(r['path'].rstrip(os.sep)) or r['path']}: {len(r['files'])} .txt file(s)")
    for f in r["files"]:
        if f["error"]:
            print(f"{f['name']}: not read - {f['error']}")
            continue
        extra = [f"{f['notes']} header / note line(s) left out"] if f["notes"] else []
        extra += [f"{len(f['bad'])} line(s) not read"] if f["bad"] else []
        print(f"{f['name']}: {f['proxies']} prox{'y' if f['proxies'] == 1 else 'ies'}" + (f" ({', '.join(extra)})" if extra else ""))
        for i, why in f["bad"][:10]:
            print(f"  line {i}: {why}")
        if len(f["bad"]) > 10:
            print(f"  ... and {len(f['bad']) - 10} more")
    if not r["found"]:
        print(NO_PROXY + ". Nothing changed.")                          # stdout: stays after the lines above in a pipe
        return 1
    ls = {l["id"]: l for l in lanes()}
    if r["added"]:
        print(f"Added {len(r['added'])} download lane(s):")
        for u in r["added"]:
            l = ls.get(_key(u))
            print(f"  lane {l['n']}  {l['label']}" if l else f"  {masked(u)} (saved - not used now: past the {max_lanes()}-lane limit)")
        if any(_no_pw(u) for u in r["added"]):
            print("  WARNING: " + NO_PW[0].upper() + NO_PW[1:])
    if r["already"]:
        print(f"{r['already']} already one of your lanes - kept as it was")
    if r["removed"]:
        print(f"Removed {r['removed']} proxy(ies) that were not in the file (--replace)")
    for u in r.get("kept_login") or []:
        l = ls.get(_key(u))
        print(f"lane {l['n'] if l else '?'} keeps its own YouTube login")
    for t in r.get("lost_login") or []:
        print("NOTE: " + t)
    n = len(ls)
    print(f"{n} download lane{'s' if n > 1 else ''} now" + (f" - up to {n} downloads at the same time, one per IP" if n > 1 else ""))
    if cap_note():
        print(cap_note())
    ok = True
    if "--test" in flags:
        ok = test()["ok"]
    else:
        print("Next: python -m studio.netproxy test")
    if "--delete" in flags:
        for name, gone, why in delete_imported(r):
            print(f"Deleted {name} (your proxies are saved in .env)" if gone else f"Kept {name}: {why}")
    else:
        print("The file still holds your proxy password in plain text: once the test works, delete it "
              "(python -m studio.netproxy import <same path> --delete does it)")
    return 0 if ok else 1


def attach_cookies(n, path):
    """`cookies <lane n> <cookies.txt | off>`: pair a proxy lane with a YouTube login (a SPARE Google account, never one that owns a
    channel) exported from a browser that went through THAT proxy (an AdsPower profile + "Get cookies.txt LOCALLY"). A flagged IP
    that asks "not a bot" works again with it (owner test 2026-10-23: 360p / 403 without, a full 1080p download with). The file is
    copied to .lanes/ (git-ignored); downloads on that lane use it (fetch / rushes read lane cookies). 'off' removes it. Refused
    (ValueError, plain words): the home cookies.txt or a copy of it. The same spare account as another lane's login is allowed
    (Rona, 2026-10-26): said in one calm INFO line - a failing lane that shares it gets its hint later (hint_once). An AdsPower lane
    takes a file too since 2026-11-07 (_attach_ads). n = the LANE number (with `direct on` lane 1 is the home internet: the page's
    "Proxy 1" box is lane 2 - line_of)."""
    import shutil
    ls = [l for l in lanes(every=True) if l.get("proxy")]
    ln = next((l for l in ls if str(l["n"]) == str(n)), None)
    if not ln:
        raise ValueError(f"no proxy lane {n} (python -m studio.netproxy status)")
    pid = ln["source"][len("adspower:"):] if ln["source"].startswith("adspower:") else ""
    if pid:                                                     # an AdsPower lane (2026-11-07): the file exported in that profile's
        return _attach_ads(ln, pid, path)                       # browser goes where `adspower use --cookies` puts its login
    m = _LOGIN.match(ln["mark"] or "")
    lid = m.group(1) if m else "L" + ln["id"][3:13]               # its saved login keeps its file name (an address that changed
    dst = os.path.join(LANE_DIR, f"cookies_{lid}.txt")             # password / session kept it: import --replace)
    off = path.strip().lower() == "off"
    made = False
    if not off:
        src = _login_file(path, n)
        os.makedirs(LANE_DIR, exist_ok=True)
        if not _same(src, dst):
            made = not os.path.exists(dst)
            shutil.copy(src, dst)
            _login_gone(dst)                                    # (another login now: the temp copies of the old one go at once)
    with _LOCK:
        data, lines, nl = _read()
        hit = False
        for i, l in enumerate(lines):
            if not (_IS.match(l) or _ISM.match(l)):
                continue
            body = l.rstrip(b"\r\n")
            try:
                if _key(_norm(_value(body))) != ln["id"]:
                    continue
            except ValueError:
                continue
            lines[i] = _mk(KEY if _IS.match(l) else KEYS, _value(body), "" if off else f"login:{lid}") + l[len(body):]
            hit = True
        if hit:
            _write(b"".join(lines))
    if off:
        with contextlib.suppress(OSError):
            os.remove(dst)
        _login_gone(dst)                                        # (taken off: its temp copies in this process go with it)
    if not hit:
        if made:                                                # a lane set outside .env: no stray copy of the login left behind
            with contextlib.suppress(OSError):
                os.remove(dst)
            _login_gone(dst)
        raise ValueError(f"lane {n} is not saved in .env (set outside it) - save it on the page first")
    return _attached(ln, None if off else src)


def _login_file(path, n):
    """the cookies file a member gives proxy lane n (a path, or a name _find knows) -> its path, checked: a YouTube login in it,
    never the home cookies.txt or a copy of it (ValueError in plain words - no cookie value in them)"""
    src = path if os.path.isfile(path) else _find(path)
    if not src or not os.path.isfile(src):
        raise ValueError("can't find that cookies file - give its full path")
    txt = open(src, encoding="utf-8", errors="replace").read()
    if "youtube.com" not in txt or not re.search(r"\t(__Secure-3PSID|SID|LOGIN_INFO)\t", txt):
        raise ValueError("that file has no YouTube login in it - export the youtube.com cookies while logged in (Get cookies.txt LOCALLY)")
    if _is_home(src):                                           # the member's 2 hours of bot checks (2026-10-24): refused
        raise ValueError("Not added - " + same_login_text("home", n))
    return src


def _attached(ln, src):
    """lane ln just got its own login (src = the file it came from) or lost it (src None): a parked copy of that login is released,
    the lane's last Test is forgotten (it said 'no login yet', or tested the old one), and a shared spare account is said once"""
    if src:                                                     # a kept login given back (its parked file, or the same login
        me = _login_marks(src)                                  # dropped on the page from another copy): its parked copy and entry go
        with _LOST_LOCK:
            d, gone = _lost_read(), []
            for lid_ in list(d):
                pk = os.path.join(_lost_dir(), f"cookies_{lid_}.txt")
                if os.path.normcase(os.path.abspath(pk)) == os.path.normcase(os.path.abspath(src)) or (me and me & _login_marks(pk)):
                    d.pop(lid_, None)
                    gone.append(pk)
            for pk in gone:
                with contextlib.suppress(OSError):
                    os.remove(pk)
            if gone:
                _lost_write(d)
    lost_logins()                                               # a lane that has a login now: a kept login for it may be done
    _tests_note(drop=[ln["id"]])
    login_drop(ln["id"])                                        # (its old login's verdict: .lanes/logins.json)
    others = shared_with(ln["n"]) if src else []
    if others:                                                  # allowed: one calm line (status / the page say it too)
        say("INFO: " + share_info(sorted(others + [ln["n"]])))
    return ln["label"]


def _attach_ads(ln, pid, path):
    """attach_cookies on an AdsPower lane: the youtube.com cookies the member exported in THAT profile's browser ("Get cookies.txt
    LOCALLY", the page's guide) become .lanes/cookies_<profile id>.txt - the file `adspower use <id> --cookies` writes from AdsPower
    itself - and its .env line gets the "cookies" mark (lanes() attaches the file only then); 'off' removes both. Before 2026-11-07
    such a lane refused a file: its row on the page was greyed out while the bell kept asking for its login, so a member could add
    it only through a chat."""
    import shutil
    dst = os.path.join(LANE_DIR, f"cookies_{pid}.txt")
    off = path.strip().lower() == "off"
    src, made = None, False
    if not off:
        src = _login_file(path, ln["n"])
        os.makedirs(LANE_DIR, exist_ok=True)
        if not _same(src, dst):
            made = not os.path.exists(dst)
            shutil.copy(src, dst)
            _login_gone(dst)                                    # (another login now: the temp copies of the old one go at once)
    if not mark_cookies(pid, on=not off):                       # its line is not in .env (set outside it)
        if made:                                                # no stray copy of the login left behind
            with contextlib.suppress(OSError):
                os.remove(dst)
            _login_gone(dst)
        raise ValueError(f"lane {ln['n']} is not saved in .env (set outside it) - save it on the page first")
    if off:
        with contextlib.suppress(OSError):
            os.remove(dst)
        _login_gone(dst)                                        # (taken off: its temp copies in this process go with it)
    return _attached(ln, src)


def main(a=None):
    a = (sys.argv[1:] if a is None else list(a)) or ["status"]
    if a[0] in ("status", "lanes"):
        _print_lanes()
    elif a[0] == "set":
        try:
            s = save(_ask(a[1:]))
        except ValueError as e:
            sys.exit(str(e))
        print(f"Saved in .env: {s['masked']}\nNext: python -m studio.netproxy test")
    elif a[0] == "add":
        try:
            new = add([(_norm(_ask(a[1:])), "")])
        except ValueError as e:
            sys.exit(str(e))
        print(f"Added: {masked(new[0])} - {len(lanes())} lanes now" + (f" ({cap_note()})" if cap_note() else "") +
              "\nNext: python -m studio.netproxy test" if new else
              "Already one of your lanes - nothing changed")
    elif a[0] in ("clear", "remove"):
        _put([])
        s = lanes_status()
        print("Download proxies removed: downloads use your own internet again." if not s["count"] else
              f"Still set outside .env: {s['text']}")
    elif a[0] == "test":
        if len(a) > 1:                                                  # one lane: `test <lane n>` (the page: Test on its box)
            r = test(n=a[1])
            if r.get("missing"):
                sys.exit(f"no lane {a[1]} (python -m studio.netproxy status)")
            sys.exit(0 if r["ok"] else 1)
        sys.exit(0 if test()["ok"] else 1)
    elif a[0] == "cookies" and len(a) > 2:
        try:
            lab = attach_cookies(a[1], " ".join(a[2:]))
        except ValueError as e:
            sys.exit(str(e))
        print(f"Lane {a[1]} ({lab}): " + ("YouTube login removed" if a[2].lower() == "off" else
              "uses this YouTube login from now on (keep that account a spare one)") + "\nNext: python -m studio.netproxy test")
    elif a[0] == "direct" and len(a) > 1 and a[1] in ("on", "off"):
        set_direct(a[1] == "on")
        print(f"Your own internet is {'now one of the download lanes' if a[1] == 'on' else 'no longer a download lane'}.")
        _print_lanes()
    elif a[0] == "web" and len(a) > 1 and a[1] in ("on", "off"):
        set_web(a[1] == "on")
        print("The footage step's other web traffic (screenshots, image search, photos) now goes ONLY through your download "
              "proxies - with none saved, those shots get a photo or card instead." if a[1] == "on" else
              "The footage step's other web traffic goes out as before (your own internet).")
    elif a[0] == "import":
        sys.exit(_import_cli(a[1:]))
    elif a[0] == "adspower":
        from studio import adspower
        sys.exit(adspower.main(a[1:]))
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
