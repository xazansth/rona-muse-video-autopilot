# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER - Twitch chat, read like a logged-out viewer (V5.1, 2026-11-17).

Anonymous IRC: irc.chat.twitch.tv, TLS 6697 first (the OS trust store); a TLS failure tries plain 6667 in the same attempt, at once,
and once plain worked after a TLS failure the run reconnects on plain FIRST (TLS blocked on this PC - an antivirus that re-signs TLS,
a firewall; status: "plain - TLS blocked on this PC"); only an attempt where no port connected backs off (2026-11-17 verifier: each
reconnect tried TLS twice with a backoff after each - the chat was away 27 s after a drop);
`CAP REQ :twitch.tv/tags twitch.tv/commands`, `PASS SCHMOOPIIE`, `NICK justinfan<5 digits>`, on 001 `JOIN #<login>`.
NEVER a login, a token, a cookie or a message: send() takes CAP / PASS / NICK / JOIN # / PART # / PONG / PING only - anything else
raises (the code has no way to post in a chat). PING -> PONG with the same params; our own PING after 5 min of silence (1 min
on a busy chat - 20+ messages in the last 5 min: a link that died without a word), no PONG in 10 s = reconnect (the chat counts as
down from its last data); RECONNECT = reconnect at once; drops / errors: backoff 1, 2, 4, 8, 16, 30 s (cap) +-20 % (reset after a
connection held 60 s).

Stored (projects/<slug>/chat_live.jsonl, append only): {"w": tmi-sent-ts seconds, "name", "msg"} - no user id, badge, colour or emote
id (the chat import keeps name + msg too; clips show "viewer N" unless the request allows names). Moderation: CLEARMSG -> a {"drop": k}
tombstone (k = the message's line number); CLEARCHAT with a user -> that login's lines of the last 15 min; CLEARCHAT alone -> the last
60 s. Logins + message ids live in memory only (15 min) for that. Bots (BOTS) and "!command" lines are neither counted nor stored;
USERNOTICE (subs, gifts, raids ...) is counted in its bucket as a notice, never stored. ChatLog.compact() -> chat.json {"source",
"messages": [{"t", "name", "msg"}]} on the rec clock (tombstones applied, lines outside the recording / in an ad break dropped) - the
file studio.streamclips.load_chat / streamhooks / the chat fx read unchanged.

Buckets: 10 s of Twitch time each (k = floor(w / 10)); this PC's offset = the median of (arrival - w) over the last 200 messages;
bucket k closes when now - offset >= (k + 1) x 10 + 1.5 s. spike_rule() is the live rule (pure, unit-tested): the reel's rule (>= 2.5 x
the median of the last 18 buckets and >= MIN messages) + an emote burst + "clip it" from 2+ different chatters; a sub / raid train is
no moment unless called. While the chat is down its buckets never enter the 3-min history (a 2-min outage would make normal chat
look like a x10 spike). ChatTail = the brain's incremental reader of chat_live.jsonl. Seam (tests only): RONA_LIVE_IRC=
"127.0.0.1:<tls port>,<plain port>", RONA_LIVE_IRC_CA=<pem>, RONA_LIVE_IRC_IDLE_S / RONA_LIVE_IRC_BUSY_IDLE_S (the silence before our
own PING)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, json, os, random, re, socket, ssl, statistics, threading, time

HOST, TLS_PORT, PLAIN_PORT = "irc.chat.twitch.tv", 6697, 6667
ALLOWED = ("CAP", "PASS", "NICK", "JOIN", "PART", "PONG", "PING")
BOTS = {"nightbot", "streamelements", "streamlabs", "moobot", "fossabot", "wizebot", "sery_bot", "soundalerts", "kofistreambot",
        "botrixoficial", "commanderroot", "pokemoncommunitygame", "streamlabsbot", "blerp", "own3d", "buttsbot"}
BACKOFF = (1, 2, 4, 8, 16, 30)
BUCKET = 10.0
MEMORY_S = 15 * 60
CALL_RX = re.compile(r"\bclip (?:it|that|this)\b|\bclipped\b|\bsomebody clip\b|\bclip\s*!+", re.I)
EMOTE_RX = re.compile(r"(\bLUL\w*|\bKEKW\b|\bOMEGALUL\b|\bLMAO+\b|\bLOL+\b|\bW\b|\bL\b|\?\?+|💀|😂|🤣|😭|\bPogU?\b|\bPogChamp\b|\bmonkaS\b|"
                      r"\bKappa\b|\bCLIP IT\b|\bHAHA\w*|\bx+D+\b|\bICANT\b|\bKEKL\b|\bpoggers\b|\bLULW\b)", re.I)   # (whole words: never
#                                                         "boxdrop", "apogee", "pogo" - they inflated the emote share)


def _unesc(v):
    out, i = [], 0
    while i < len(v):
        ch = v[i]
        if ch == "\\":
            if i + 1 >= len(v):
                break                                     # (a trailing backslash is dropped)
            out.append({"s": " ", ":": ";", "\\": "\\", "r": "\r", "n": "\n"}.get(v[i + 1], v[i + 1]))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_line(line):
    """one IRC line -> {"tags": {..}, "prefix", "cmd", "params": [..]} (IRCv3 tags unescaped)"""
    line = line.rstrip("\r\n")
    tags, prefix = {}, None
    if line.startswith("@"):
        raw, _, line = line[1:].partition(" ")
        for kv in raw.split(";"):
            if kv:
                k, _, v = kv.partition("=")
                tags[k] = _unesc(v)
    line = line.lstrip(" ")
    if line.startswith(":"):
        prefix, _, line = line[1:].partition(" ")
    trailing = None
    if line.startswith(":"):
        trailing, line = line[1:], ""
    elif " :" in line:
        line, _, trailing = line.partition(" :")
    parts = line.split()
    return {"tags": tags, "prefix": prefix, "cmd": (parts[0].upper() if parts else ""),
            "params": parts[1:] + ([trailing] if trailing is not None else [])}


def message(p, arrival=None):
    """a parsed PRIVMSG -> {"w", "name", "msg", "login", "id", "emote", "call"}; w = tmi-sent-ts (Twitch's clock), else the arrival"""
    tags = p.get("tags") or {}
    login = (p.get("prefix") or "").split("!", 1)[0].lower()
    text = p["params"][-1] if len(p.get("params") or []) >= 2 else ""
    if text.startswith("\x01ACTION ") and text.endswith("\x01"):
        text = text[8:-1]
    try:
        w = float(tags["tmi-sent-ts"]) / 1000.0
    except (KeyError, ValueError):
        w = arrival
    return {"w": w, "name": (tags.get("display-name") or "").strip() or login, "msg": text, "login": login, "id": tags.get("id"),
            "emote": bool(tags.get("emotes")) or bool(EMOTE_RX.search(text)), "call": bool(CALL_RX.search(text))}


def counted(m):
    """a bot or a !command is neither counted nor stored"""
    return bool(m.get("msg")) and m.get("login") not in BOTS and not m["msg"].lstrip().startswith("!")


# ------------------------------------------------------------------------------------------------ the live spike rule
def spike_rule(hist, c, e=0, callers=(), n=0, min_=5, factor=2.5):
    """a closed 10-s bucket (c messages, e of them with emotes, callers = the chatters who said "clip it", n notices) against hist
    (the counts of the closed buckets before it) -> None or {"x", "score", "base", "n", "emote", "calls", "notice", "kinds"}.
    Warm-up: fewer than 6 buckets of history -> nothing."""
    hist = list(hist)[-18:]
    if len(hist) < 6:
        return None
    base = max(1.0, float(statistics.median(hist)))
    x = c / base
    ncall = len(set(callers))
    share = (e / c) if c else 0.0
    chat_spike = c >= max(min_, factor * base)
    call_spike = ncall >= 2
    emote_burst = c >= max(min_, 1.5 * base) and share >= 0.4
    notice_heavy = (c + n) > 0 and n >= 0.3 * (c + n)
    if not ((chat_spike or call_spike or emote_burst) and not (notice_heavy and not call_spike)):
        return None
    score = min(x, 6.0) + (1 if share >= 0.4 else 0) + (2 if ncall >= 2 else 0) + (1 if ncall >= 4 else 0)
    kinds = [k for k, v in (("chat", chat_spike), ("emote", emote_burst), ("call", call_spike)) if v]
    return {"x": round(x, 2), "score": round(score, 2), "base": round(base, 1), "n": int(c), "emote": round(share, 2), "calls": ncall,
            "notice": round(n / (c + n), 2) if (c + n) else 0.0, "kinds": kinds}


class Buckets:
    """10-s buckets on Twitch time; close() hands back the buckets whose time is over (an empty one counts 0, a bucket while the
    chat was down is left out of the history). Down = a span the chat was not connected: known LIVE (set_state: the chat is down
    right now - every bucket closing meanwhile is a down one) and afterwards (mark_down: the span, from the last data received -
    its buckets already in the spike history are taken out again: take_purge()). Without that, a 2-minute outage put 12 empty
    buckets into the 3-minute median and the normal chat after it fired as a x10 spike (2026-11-17 review)"""

    def __init__(self, size=None):
        self.size = float(size or os.environ.get("RONA_LIVE_BUCKET_S") or BUCKET)      # (RONA_LIVE_BUCKET_S: tests only)
        self.b = {}
        self.offsets = collections.deque(maxlen=200)
        self.k_last = None                                # the last closed bucket
        self.down = []                                    # [(w0, w1)] Twitch-time spans the chat was not connected
        self.down_open = None                             # this PC's time the chat went down (it is down now), else None
        self.purge = []                                   # down spans learned since the spike thread last looked (take_purge)
        self.lock = threading.Lock()

    def offset(self):
        return float(statistics.median(self.offsets)) if self.offsets else None

    def _bk(self, k):
        return self.b.setdefault(k, {"c": 0, "e": 0, "callers": set(), "n": 0})

    def add_msg(self, m, arrival):
        with self.lock:
            w = m["w"] if m.get("w") is not None else arrival
            if m.get("w") is not None:
                self.offsets.append(arrival - w)
            k = int(w // self.size)
            if self.k_last is not None and k <= self.k_last:
                return                                    # (a late message of a bucket already closed)
            if self.k_last is None:
                self.k_last = k - 1
            bk = self._bk(k)
            bk["c"] += 1
            bk["e"] += 1 if m.get("emote") else 0
            if m.get("call"):
                bk["callers"].add(m.get("login") or m.get("name"))

    def add_notice(self, w):
        with self.lock:
            if w is None or self.k_last is None:
                return
            k = int(w // self.size)
            if k > self.k_last:
                self._bk(k)["n"] += 1

    def set_state(self, up, since=None):
        """the chat connection now: up (ok) or not; since = this PC's time it went down (the last data received)"""
        with self.lock:
            if up:
                self.down_open = None
            elif self.down_open is None:
                self.down_open = since if since is not None else time.time()

    def mark_down(self, a_local, b_local):
        off = self.offset()
        if off is not None:
            with self.lock:
                self.down.append((a_local - off, b_local - off))
                self.down = self.down[-50:]
                self.purge.append((a_local - off, b_local - off))

    def take_purge(self):
        """the down spans learned since the last call (Twitch time) - their buckets leave the spike history"""
        with self.lock:
            out, self.purge = self.purge, []
        return out

    def overlaps(self, k, spans):
        w0, w1 = k * self.size, (k + 1) * self.size
        return any(a < w1 and b > w0 for a, b in spans)

    def close(self, now):
        """-> [(k, bucket, was_down)] closed now, in order"""
        off = self.offset()
        out = []
        if off is None or self.k_last is None:
            return out
        with self.lock:
            k_max = int((now - off - 1.5) // self.size) - 1
            d_open = (self.down_open - off) if self.down_open is not None else None
            for k in range(self.k_last + 1, k_max + 1):
                bk = self.b.pop(k, None) or {"c": 0, "e": 0, "callers": set(), "n": 0}
                w1 = (k + 1) * self.size
                was_down = self.overlaps(k, self.down) or (d_open is not None and d_open < w1)
                out.append((k, bk, was_down))
            if k_max > self.k_last:
                self.k_last = k_max
        return out


# ------------------------------------------------------------------------------------------------ the chat log on disk
class ChatLog:
    """chat_live.jsonl: {"w", "name", "msg"} lines + {"drop": k} tombstones; logins / ids in memory only (15 min)"""

    def __init__(self, path):
        self.path = path
        self.n = 0
        self.lock = threading.Lock()
        try:
            with open(path, encoding="utf-8") as fh:
                for ln in fh:
                    try:
                        d = json.loads(ln)
                    except ValueError:
                        continue
                    if isinstance(d, dict) and "drop" not in d:
                        self.n += 1
        except OSError:
            pass
        from studio.livesrc import ensure_nl
        ensure_nl(path)                                   # (a line cut by a power loss: the next message never glues onto it)
        self.fh = open(path, "a", encoding="utf-8")
        self.recent = collections.deque()                 # (k, w, login, id)

    def add(self, m):
        with self.lock:
            line = {"w": round(float(m["w"]), 3), "name": str(m.get("name") or "viewer")[:40], "msg": str(m.get("msg") or "")[:500]}
            self.fh.write(json.dumps(line, ensure_ascii=False) + "\n")
            self.fh.flush()
            k = self.n
            self.n += 1
            self.recent.append((k, m["w"], m.get("login"), m.get("id")))
            while self.recent and self.recent[0][1] is not None and m["w"] - self.recent[0][1] > MEMORY_S:
                self.recent.popleft()
            return k

    def _tomb(self, ks):
        for k in ks:
            self.fh.write(json.dumps({"drop": k}) + "\n")
        self.fh.flush()

    def drop_id(self, mid):
        with self.lock:
            self._tomb([k for k, _, _, i in self.recent if mid and i == mid])

    def drop_login(self, login):
        with self.lock:
            self._tomb([k for k, _, lg, _ in self.recent if login and lg == login])

    def drop_since(self, w0):
        with self.lock:
            self._tomb([k for k, w, _, _ in self.recent if w is not None and w >= w0])

    def close(self):
        with self.lock:
            try:
                self.fh.close()
            except OSError:
                pass

    @staticmethod
    def read(path):
        """-> ([message lines], {dropped k})"""
        msgs, drops = [], set()
        try:
            with open(path, encoding="utf-8") as fh:
                for ln in fh:
                    try:
                        d = json.loads(ln)
                    except ValueError:
                        continue
                    if not isinstance(d, dict):
                        continue
                    if "drop" in d:
                        drops.add(d["drop"])
                    else:
                        msgs.append(d)
        except OSError:
            pass
        return msgs, drops

    @staticmethod
    def compact(path, clock, login):
        """chat_live.jsonl -> the chat.json dict on the rec clock (tombstones applied; outside the recording / in a gap: dropped)"""
        msgs, drops = ChatLog.read(path)
        out = []
        for k, m in enumerate(msgs):
            if k in drops or not m.get("msg"):
                continue
            t, flag = clock.rec_of_wall(m.get("w"))
            if t is None or flag in ("gap", "after", "before"):
                continue
            out.append({"t": round(t, 2), "name": m.get("name") or "viewer", "msg": m["msg"]})
        out.sort(key=lambda x: x["t"])
        return {"source": f"live chat (twitch.tv/{login})", "messages": out}


class ChatTail:
    """chat_live.jsonl for the brain, read INCREMENTALLY: update() reads only the bytes added since its last call (a sparse index -
    every STEP-th message's Twitch time, byte offset and number - plus every tombstone), window(wa, wb) reads only the lines of that
    stretch of Twitch time. The brain parsed the whole file for every scored part before: O(N^2) over a stream, and its RAM grew
    with the whole chat (2026-11-17 review: millions of lines by hour 12 of a big launch stream). Message numbers count exactly as
    ChatLog / ChatLog.read count them (every JSON line that is a dict and no tombstone), so a {"drop": k} hits the same message"""
    STEP = 500
    SLACK = 30.0                                          # s: tmi-sent-ts is not strictly in the order the lines arrive

    def __init__(self, path):
        self.path = path
        self.off, self.k = 0, 0
        self.idx = []                                     # [(w, byte offset, message number)], every STEP messages
        self.drops = set()
        self.read_lines = 0                               # lines parsed by the last update() / window() (tests)

    def update(self):
        try:
            if os.path.getsize(self.path) < self.off:     # (another file under that name: from the start again)
                self.off, self.k, self.idx, self.drops = 0, 0, [], set()
            fh = open(self.path, "rb")
        except OSError:
            self.read_lines = 0
            return 0
        n = 0
        with fh:
            fh.seek(self.off)
            while True:
                pos = fh.tell()
                ln = fh.readline()
                if not ln or not ln.endswith(b"\n"):
                    break                                 # (a line still being written: read again next time)
                self.off = fh.tell()
                n += 1
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                if "drop" in d:
                    self.drops.add(d["drop"])
                    continue
                if self.k % self.STEP == 0:
                    try:
                        self.idx.append((float(d.get("w")), pos, self.k))
                    except (TypeError, ValueError):
                        pass
                self.k += 1
        self.read_lines = n
        return n

    def window(self, wa, wb):
        """the messages (not dropped) whose Twitch time is in [wa, wb] -> [{"w", "name", "msg"}] (only what update() has read)"""
        self.read_lines = 0
        if wa is None or wb is None:
            return []
        start, k = 0, 0
        for w, pos, kk in reversed(self.idx):
            if w <= wa - self.SLACK:
                start, k = pos, kk
                break
        out, n = [], 0
        try:
            fh = open(self.path, "rb")
        except OSError:
            return []
        with fh:
            fh.seek(start)
            while fh.tell() < self.off:
                ln = fh.readline()
                if not ln:
                    break
                n += 1
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(d, dict) or "drop" in d:
                    continue
                kk, k = k, k + 1
                try:
                    w = float(d.get("w"))
                except (TypeError, ValueError):
                    continue
                if w > wb + self.SLACK:
                    break
                if wa <= w <= wb and kk not in self.drops:
                    out.append(d)
        self.read_lines = n
        return out


# ------------------------------------------------------------------------------------------------ the IRC client
class IrcClient:
    """one anonymous, read-only chat connection. on_msg(message, arrival) for every PRIVMSG; on_event(kind, **info): "state"
    (ok | connecting | down, tls, since, tls_blocked), "notice" (w), "clearmsg" (id), "clearchat" (login | None, w), "gone" (the
    channel's chat cannot be read: suspended / unknown). Hooks for a subclass (studio.livehunt.HuntChat - one connection, many rooms,
    counts only): CAPS (the capabilities _session() asks for), _welcome() (on 001, so after a RECONNECT too: JOIN self.chan here) and
    _tick(now) (once per pass of _session()'s loop: nothing here)"""
    CAPS = "twitch.tv/tags twitch.tv/commands"

    def __init__(self, login, on_msg, on_event, stop_ev=None):
        self.login = login.lower()
        self.chan = "#" + self.login
        self.nick = f"justinfan{random.randint(10000, 99999)}"
        self.on_msg, self.on_event = on_msg, on_event
        self.stop_ev = stop_ev or threading.Event()
        self.sock = None
        self.state, self.tls, self.tags_ok = "connecting", None, True
        self.tls_blocked = False                          # TLS failed on this run while plain worked: plain first from then on
        seam = os.environ.get("RONA_LIVE_IRC")
        if seam:
            host, _, ports = seam.rpartition(":")
            tls_p, _, plain_p = ports.partition(",")
            self.host, self.tls_port, self.plain_port = host, int(tls_p or 0), int(plain_p or 0)
        else:
            self.host, self.tls_port, self.plain_port = HOST, TLS_PORT, PLAIN_PORT
        self.ca = os.environ.get("RONA_LIVE_IRC_CA")
        self.idle_s = float(os.environ.get("RONA_LIVE_IRC_IDLE_S") or 300)
        self.busy_idle_s = float(os.environ.get("RONA_LIVE_IRC_BUSY_IDLE_S") or 60)   # a BUSY chat silent this long: our own PING
        self.down_since = None
        self.connects = 0
        self.last_rx = None                               # this PC's time the last data arrived (a dead link's down span starts there)
        self.rx_t = collections.deque(maxlen=64)          # arrival times of the last messages (busy = 20+ in 5 min)

    # the ONLY way out of this client: commands that read, never write in a chat
    def send(self, line):
        cmd = line.split(" ", 1)[0].upper()
        if cmd not in ALLOWED:
            raise PermissionError(f"the live chat reader never sends {cmd} (read-only)")
        if cmd in ("JOIN", "PART") and not line.split(" ", 1)[1].startswith("#"):
            raise PermissionError("JOIN / PART take a #channel only")
        if "\r" in line or "\n" in line:
            raise PermissionError("one command per line")
        self.sock.sendall((line + "\r\n").encode("utf-8"))

    def _welcome(self):
        """001 (a new connection, a RECONNECT's too): this client's one room"""
        self.send(f"JOIN {self.chan}")

    def _tick(self, now):
        """once per pass of _session()'s loop (about every second, more often while lines arrive) - for a subclass's pacer"""

    def stop(self):
        self.stop_ev.set()
        s = self.sock
        if s is not None:
            try:
                s.close()
            except OSError:
                pass

    def _ctx(self):
        if self.ca:
            ctx = ssl.create_default_context(cafile=self.ca)
        else:
            try:
                import truststore
                ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            except Exception:                             # noqa: BLE001
                ctx = ssl.create_default_context()
        return ctx

    def _connect(self, use_tls):
        port = self.tls_port if use_tls else self.plain_port
        if not port:
            raise OSError("no port")
        raw = socket.create_connection((self.host, port), timeout=10)
        if use_tls:
            sni = "localhost" if self.host in ("127.0.0.1", "::1") else self.host
            try:
                raw = self._ctx().wrap_socket(raw, server_hostname=sni)
            except Exception:
                raw.close()
                raise
        raw.settimeout(1.0)
        self.sock, self.tls = raw, use_tls

    def _order(self):
        """the ports one attempt tries, in order: TLS first - plain first once TLS was found blocked on this run (a port the seam
        leaves at 0 is never tried)"""
        tls, plain = ([True] if self.tls_port else []), ([False] if self.plain_port else [])
        return plain + tls if self.tls_blocked else tls + plain

    def _connect_any(self):
        """one attempt: every port in order, one right after the other (a TLS failure is no reason to wait) -> connected, else the
        last error. TLS failed and plain worked: TLS is blocked on this PC (an antivirus re-signing TLS, a firewall) - the next
        reconnects go to plain first; TLS worked: TLS first again"""
        err, tls_failed = None, False
        for use_tls in self._order():
            try:
                self._connect(use_tls)
            except (OSError, ssl.SSLError) as e:
                err, tls_failed = e, tls_failed or use_tls
                continue
            if use_tls:
                self.tls_blocked = False
            elif tls_failed:
                self.tls_blocked = True
            return
        raise err or OSError("no port")

    def _set(self, state, since=None):
        """since: this PC's time the chat really went quiet (a link that died without a word: its last data), else now"""
        if state != self.state:
            self.state = state
            now = time.time()
            if state == "ok" and self.down_since:
                self.on_event("down_span", a=self.down_since, b=now)
                self.down_since = None
            elif state != "ok" and self.down_since is None:
                self.down_since = min(now, since) if since else now
            self.on_event("state", state=state, tls=self.tls, since=self.down_since, tls_blocked=self.tls_blocked)

    def run(self):
        k = 0
        self.down_since = time.time()
        while not self.stop_ev.is_set():
            try:
                self._connect_any()                       # (TLS, then plain at once - or plain first once TLS is blocked here)
            except (OSError, ssl.SSLError):
                self._set("down" if k >= 2 else "connecting")
                self.stop_ev.wait(self._backoff(k))       # (no port connected: a real failure - only this backs off)
                k += 1
                continue
            self.connects += 1
            t_up = time.time()
            why = self._session()
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
            if self.stop_ev.is_set():
                break
            if why == "gone":
                self._set("down")
                self.on_event("gone")
                return
            self._set("connecting", since=self.last_rx if why == "idle" else None)   # (silent, then no PONG: down since its last data)
            if time.time() - t_up >= 60:
                k = 0
            if why == "reconnect":
                continue
            self.stop_ev.wait(self._backoff(k))
            k += 1
        self._set("down")

    @staticmethod
    def _backoff(k):
        return BACKOFF[min(k, len(BACKOFF) - 1)] * random.uniform(0.8, 1.2)

    def _idle(self, now):
        """the silence before our own PING: a busy chat (20+ messages in the last 5 min) that says nothing for a minute is a dead link
        that still looks open (a half-open socket) - 60 s; a quiet one: 5 min (Twitch's own PING comes about every 5 min)"""
        return self.busy_idle_s if sum(1 for t in self.rx_t if now - t < 300) >= 20 else self.idle_s

    def _session(self):
        try:
            self.send(f"CAP REQ :{self.CAPS}")
            self.send("PASS SCHMOOPIIE")
            self.send(f"NICK {self.nick}")
        except OSError:
            return "drop"
        buf, last_rx, ping_at = b"", time.time(), None
        while not self.stop_ev.is_set():
            try:
                data = self.sock.recv(65536)
            except socket.timeout:
                data = None
            except (OSError, ssl.SSLError):
                return "drop"
            now = time.time()
            if data == b"":
                return "drop"
            if data:
                last_rx, ping_at = now, None                 # (any line proves the connection is alive)
                self.last_rx = now
                buf += data
                while b"\r\n" in buf:
                    raw, buf = buf.split(b"\r\n", 1)
                    try:
                        r = self._handle(raw.decode("utf-8", "replace"), now)
                    except OSError:
                        return "drop"
                    if r:
                        return r
            try:
                self._tick(now)
            except OSError:
                return "drop"
            if ping_at is not None and now - ping_at > 10:
                return "idle"
            if ping_at is None and now - last_rx > self._idle(now):
                try:
                    self.send("PING :tmi.twitch.tv")
                except OSError:
                    return "drop"
                ping_at = now
        return "stop"

    def _handle(self, line, now):
        if not line:
            return None
        p = parse_line(line)
        c = p["cmd"]
        if c == "PING":
            self.send("PONG :" + (p["params"][-1] if p["params"] else "tmi.twitch.tv"))
        elif c == "PONG":
            pass
        elif c == "001":
            self._welcome()
        elif c == "CAP" and len(p["params"]) >= 2 and p["params"][1].upper() == "NAK":
            self.tags_ok = False
        elif c in ("JOIN", "ROOMSTATE"):
            if c == "ROOMSTATE" or (p["prefix"] or "").split("!", 1)[0].lower() == self.nick:
                self._set("ok")
        elif c == "PRIVMSG":
            m = message(p, now)
            if self.state != "ok":
                self._set("ok")
            self.rx_t.append(now)
            self.on_msg(m, now)
        elif c == "USERNOTICE":
            try:
                w = float(p["tags"].get("tmi-sent-ts")) / 1000.0
            except (TypeError, ValueError):
                w = None
            self.on_event("notice", w=w)
        elif c == "CLEARMSG":
            self.on_event("clearmsg", id=p["tags"].get("target-msg-id"))
        elif c == "CLEARCHAT":
            try:
                w = float(p["tags"].get("tmi-sent-ts")) / 1000.0
            except (TypeError, ValueError):
                w = None
            user = p["params"][1].lower() if len(p["params"]) >= 2 else None
            self.on_event("clearchat", login=user, w=w)
        elif c == "NOTICE":
            mid = p["tags"].get("msg-id") or ""
            if mid in ("msg_channel_suspended", "msg_room_not_found", "msg_channel_blocked", "tos_ban") or \
                    "does not exist" in (p["params"][-1] if p["params"] else "").lower():
                return "gone"
        elif c == "RECONNECT":
            return "reconnect"
        return None
