# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER - YouTube live chat, read like a logged-out viewer (2026-11-18; LOCKED with YouTube Live: studio.livesrc.yt_unlocked).

The page's own live chat, no login, no cookies, no API key of ours:
  1. GET https://www.youtube.com/live_chat?is_popout=1&v=<video id> - a page read, under the studio's YouTube lock (studio.ytlock: one
     YouTube session at a time on this PC): YouTube's own public web key (INNERTUBE_API_KEY), its client version and the chat's first
     continuation. The messages already on the page are older than the watch: never counted (as Twitch's chat starts at JOIN).
  2. POST /youtubei/v1/live_chat/get_live_chat {context: WEB client, continuation} every timeoutMs YouTube's answer asks for (never
     under MIN_POLL_S, never over MAX_POLL_S) - what the web player does while a viewer watches: outside the YouTube lock (a viewer's
     own player never waits behind the PC's downloads; the chat would come back minutes late). Each answer gives the next continuation.
Only those two requests exist here (read-only: the code has no way to post in a chat).

Messages (YtChat -> on_msg(m, arrival), the Twitch message shape of studio.livechat.message): addChatItemAction's
liveChatTextMessageRenderer -> {"w": timestampUsec / 1e6 (YouTube's own clock), "name": the author's name as shown, "msg": its text
(an emoji run = the emoji itself, a custom emoji = its first shortcut), "login": the author's channel id (memory only - chat_live.jsonl
keeps w / name / msg, like Twitch), "id", "emote", "call"}. Paid messages / stickers / memberships / gifted memberships -> a "notice"
(Twitch's USERNOTICE: counted in its bucket, never stored). Moderation: markChatItemAsDeletedAction -> "clearmsg" (id);
markChatItemsByAuthorAsDeletedAction -> "clearchat" (login = the channel id). A message id seen once is never counted twice.

Events like studio.livechat.IrcClient: "state" (ok | connecting | down, since), "down_span" (a, b), "notice" (w), "clearmsg" (id),
"clearchat" (login, w), "gone" (this video has no readable live chat: disabled, members-only, a premiere's or a VOD's). The video
the chat belongs to comes from vid_fn() (the recorder's: a channel's stream it restarts is a new video - the chat follows it); until
it is known the client waits. A continuation YouTube no longer accepts (4xx) = a new page read; network faults back off
1, 2, 4, 8, 16, 30 s (+-20 %).

sample(video_id) = Live now's chat speed of a YouTube row: ONE page read (under the lock) -> the messages per minute of the batch
already on the page (its own timestamps); 0.0 when it shows fewer than SAMPLE_MIN messages (a quiet chat), None when the video has no
chat to read.

Seams (tests only): RONA_LIVE_YT_BASE = "http://127.0.0.1:<port>" - the page and the API from a local server (no network);
RONA_LIVE_YT_POLL_S - the shortest poll gap (MIN_POLL_S on a member's PC)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, json, os, random, re, threading, time

BASE = "https://www.youtube.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
MIN_POLL_S, MAX_POLL_S = 5.0, 15.0
BACKOFF = (1, 2, 4, 8, 16, 30)
GONE_TRIES = 3                                            # page reads in a row that say the chat cannot be read -> "gone"
SAMPLE_MIN = 5
NOTICES = ("liveChatPaidMessageRenderer", "liveChatPaidStickerRenderer", "liveChatMembershipItemRenderer",
           "liveChatSponsorshipsGiftPurchaseAnnouncementRenderer", "liveChatSponsorshipsGiftRedemptionAnnouncementRenderer")
GONE_RX = re.compile(r"chat is disabled|live chat is disabled|chat is unavailable|members-only|subscribers-only mode|"
                     r"this live stream recording is not available|live chat replay", re.I)


def base():
    return (os.environ.get("RONA_LIVE_YT_BASE") or BASE).rstrip("/")


def min_poll_s():
    """the shortest gap between two chat polls (RONA_LIVE_YT_POLL_S: tests only)"""
    try:
        return max(0.05, float(os.environ.get("RONA_LIVE_YT_POLL_S") or MIN_POLL_S))
    except ValueError:
        return MIN_POLL_S


def _http():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    try:                                                  # the OS trust store (an antivirus that re-signs TLS - CLAUDE.md pitfalls)
        import truststore
        truststore.inject_into_ssl()
    except Exception:                                     # noqa: BLE001 - never a blocker
        pass
    return s


def page_info(html):
    """the live chat page -> {"key", "version", "cont", "items": its own actions, "gone": plain words | None}"""
    html = html or ""
    key = re.search(r'"INNERTUBE_API_KEY"\s*:\s*"([^"]+)"', html)
    ver = re.search(r'"INNERTUBE_CLIENT_VERSION"\s*:\s*"([^"]+)"', html)
    cont = re.search(r'"(?:invalidation|timed|reload)ContinuationData"\s*:\s*\{[^{}]*?"continuation"\s*:\s*"([^"]+)"', html) or \
        (None if GONE_RX.search(html) else re.search(r'"continuation"\s*:\s*"([^"]{20,})"', html))   # (a replay page's own
    #                                                       continuation is never taken for a live chat's: "live chat replay" = gone)
    items = []
    m = re.search(r"(?:window\[\"ytInitialData\"\]|var\s+ytInitialData)\s*=\s*({.*?})\s*;\s*</script>", html, re.DOTALL)
    if m:
        try:
            d = json.loads(m.group(1))
            items = ((((d.get("contents") or {}).get("liveChatRenderer")) or {}).get("actions")) or []
        except ValueError:
            items = []
    gone = None
    if not cont:
        g = GONE_RX.search(html)
        gone = g.group(0) if g else "this video has no live chat to read"
    return {"key": key.group(1) if key else None, "version": ver.group(1) if ver else None, "cont": cont.group(1) if cont else None,
            "items": items, "gone": gone}


def _text(runs):
    out, emo = [], False
    for r in runs or []:
        if not isinstance(r, dict):
            continue
        if "text" in r:
            out.append(str(r["text"]))
        elif "emoji" in r:
            e = r["emoji"] or {}
            emo = True
            eid = str(e.get("emojiId") or "")
            sc = (e.get("shortcuts") or [None])[0]
            out.append(eid if eid and not e.get("isCustomEmoji") and len(eid) <= 8 else (sc or ""))
    return "".join(out).strip(), emo


def message(rr, arrival=None):
    """a liveChatTextMessageRenderer -> the Twitch message shape (studio.livechat.message)"""
    from studio import livechat as LC
    text, emo = _text((rr.get("message") or {}).get("runs"))
    try:
        w = int(rr.get("timestampUsec")) / 1e6
    except (TypeError, ValueError):
        w = arrival
    name = str((rr.get("authorName") or {}).get("simpleText") or "").strip()
    return {"w": w, "name": name, "msg": text, "login": str(rr.get("authorExternalChannelId") or name).lower(), "id": rr.get("id"),
            "emote": emo or bool(LC.EMOTE_RX.search(text)), "call": bool(LC.CALL_RX.search(text))}


def actions_of(answer):
    """a get_live_chat answer -> (actions, next continuation | None, timeout s | None, ended: bool)"""
    lc = ((answer or {}).get("continuationContents") or {}).get("liveChatContinuation") or {}
    acts = lc.get("actions") or []
    nxt, tmo = None, None
    for c in lc.get("continuations") or []:
        for v in (c or {}).values():
            if isinstance(v, dict) and v.get("continuation"):
                nxt = v["continuation"]
                try:
                    tmo = float(v.get("timeoutMs")) / 1000.0
                except (TypeError, ValueError):
                    tmo = None
                break
        if nxt:
            break
    ended = not lc and bool(answer) and "continuationContents" not in (answer or {})
    return acts, nxt, tmo, ended


class YtChat:
    """one anonymous, read-only YouTube live chat - studio.livechat.IrcClient's contract (run / stop / on_msg / on_event)"""

    def __init__(self, vid_fn, on_msg, on_event, stop_ev=None):
        self.vid_fn = vid_fn if callable(vid_fn) else (lambda v=vid_fn: v)
        self.on_msg, self.on_event = on_msg, on_event
        self.stop_ev = stop_ev or threading.Event()
        self.state, self.tls, self.tls_blocked = "connecting", True, False
        self.down_since = None
        self.connects = 0
        self.seen = collections.deque(maxlen=5000)
        self.seen_set = set()
        self.http = None
        self.vid = None

    def stop(self):
        self.stop_ev.set()

    def _set(self, state, since=None):
        if state != self.state:
            self.state = state
            now = time.time()
            if state == "ok" and self.down_since:
                self.on_event("down_span", a=self.down_since, b=now)
                self.down_since = None
            elif state != "ok" and self.down_since is None:
                self.down_since = min(now, since) if since else now
            self.on_event("state", state=state, tls=True, since=self.down_since, tls_blocked=False)

    @staticmethod
    def _backoff(k):
        return BACKOFF[min(k, len(BACKOFF) - 1)] * random.uniform(0.8, 1.2) * float(os.environ.get("RONA_LIVE_BACKOFF_X") or 1.0)

    def _page(self, vid):
        from studio.ytlock import YtLock
        with YtLock():
            r = self.http.get(f"{base()}/live_chat", params={"is_popout": "1", "v": vid}, timeout=(10, 20))
        r.raise_for_status()
        return page_info(r.text)

    def _poll(self, info):
        r = self.http.post(f"{base()}/youtubei/v1/live_chat/get_live_chat", params={"key": info["key"], "prettyPrint": "false"},
                           json={"context": {"client": {"clientName": "WEB", "clientVersion": info["version"] or "2.20261116.00.00",
                                                        "hl": "en"}},
                                 "continuation": info["cont"]}, timeout=(10, 20))
        if 400 <= r.status_code < 500:
            return None
        r.raise_for_status()
        return r.json()

    def _mark(self, mid):
        if not mid or mid in self.seen_set:
            return False
        if len(self.seen) == self.seen.maxlen:
            self.seen_set.discard(self.seen[0])
        self.seen.append(mid)
        self.seen_set.add(mid)
        return True

    def handle(self, acts, now=None, count=True):
        """one batch of actions -> the callbacks (count False: only remember the ids - the page's own older messages)"""
        now = now or time.time()
        for a in acts or []:
            if not isinstance(a, dict):
                continue
            add = ((a.get("addChatItemAction") or {}).get("item")) or {}
            rr = add.get("liveChatTextMessageRenderer")
            if rr:
                if self._mark(rr.get("id")) and count:
                    self.on_msg(message(rr, now), now)
                continue
            notice = next((add[k] for k in NOTICES if k in add), None)
            if notice is not None:
                if self._mark(notice.get("id")) and count:
                    try:
                        w = int(notice.get("timestampUsec")) / 1e6
                    except (TypeError, ValueError):
                        w = None
                    self.on_event("notice", w=w)
                continue
            dl = a.get("markChatItemAsDeletedAction")
            if dl and count:
                self.on_event("clearmsg", id=dl.get("targetItemId"))
                continue
            da = a.get("markChatItemsByAuthorAsDeletedAction")
            if da and count:
                self.on_event("clearchat", login=str(da.get("externalChannelId") or "").lower() or None, w=now)

    def run(self):
        k, gone_n = 0, 0
        self.down_since = time.time()
        self.http = self.http or _http()
        while not self.stop_ev.is_set():
            vid = None
            try:
                vid = self.vid_fn()
            except Exception:                             # noqa: BLE001
                vid = None
            if not vid:
                self._set("connecting")
                self.stop_ev.wait(2.0)
                continue
            try:
                info = self._page(vid)
            except Exception:                             # noqa: BLE001 - the network, YouTube's answer: back off
                self._set("down" if k >= 2 else "connecting")
                self.stop_ev.wait(self._backoff(k))
                k += 1
                continue
            if not info["cont"] or not info["key"]:
                gone_n += 1
                if gone_n >= GONE_TRIES:
                    self._set("down")
                    self.on_event("gone")
                    return
                self._set("connecting")
                self.stop_ev.wait(self._backoff(k) + 5)
                k += 1
                continue
            gone_n = 0
            self.vid = vid
            self.connects += 1
            self.handle(info["items"], count=False)         # (older than the watch: remembered, never counted)
            t_up = time.time()
            why = self._session(info, vid)
            if self.stop_ev.is_set():
                break
            self._set("connecting")
            if time.time() - t_up >= 60:
                k = 0
            if why == "renew" and time.time() - t_up >= 30:
                continue                                  # (a renew after a session that worked: the page again at once)
            self.stop_ev.wait(self._backoff(k))           # (a chat that ends at once, again and again - a stream that ended: the page
            k += 1                                        #  reads back off 1 .. 30 s, never a page read after every answer)
        self._set("down")

    def _session(self, info, vid):
        """polls until the video changes ("renew"), YouTube no longer takes the continuation ("renew"), or a fault ("drop")"""
        while not self.stop_ev.is_set():
            try:
                cur = self.vid_fn()
            except Exception:                             # noqa: BLE001
                cur = vid
            if cur and cur != vid:
                return "renew"
            try:
                ans = self._poll(info)
            except Exception:                             # noqa: BLE001
                return "drop"
            if ans is None:
                return "renew"
            acts, nxt, tmo, ended = actions_of(ans)
            if ended or not nxt:
                return "renew"
            if self.state != "ok":
                self._set("ok")
            self.handle(acts)
            info = dict(info, cont=nxt)
            lo = min_poll_s()
            self.stop_ev.wait(max(lo, min(MAX_POLL_S, tmo or lo)))
        return "stop"


def sample(video_id, http=None, wait=None):
    """Live now: ONE read of the live chat page (under the YouTube lock; wait: give up with ytlock.Busy after that many s) ->
    messages a minute of the batch already on the page (counts only: no text, no name kept) | 0.0 (a chat with fewer than
    SAMPLE_MIN messages in it: a quiet chat) | None (no chat to read: off, members-only, the page did not answer)"""
    from studio.ytlock import YtLock
    http = http or _http()
    with YtLock(wait=wait):
        r = http.get(f"{base()}/live_chat", params={"is_popout": "1", "v": video_id}, timeout=(10, 20))
    if not r.ok:
        return None
    info = page_info(r.text)
    if info["gone"]:
        return None
    ts = []
    for a in info["items"]:
        rr = ((((a or {}).get("addChatItemAction") or {}).get("item")) or {}).get("liveChatTextMessageRenderer")
        if rr:
            try:
                ts.append(int(rr.get("timestampUsec")) / 1e6)
            except (TypeError, ValueError):
                pass
    if len(ts) < SAMPLE_MIN:
        return 0.0                                        # (a chat that is there and quiet - never "unknown")
    span = max(ts) - min(ts)
    return round(len(ts) / max(span / 60.0, 0.25), 1)
