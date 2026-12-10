"""YouTube Data API fallback for Rona's footage search, added from outside the engine (its files stay Rona's own).

Rona searches YouTube with yt-dlp (www.youtube.com/results). On Muse that page can stop answering: found in the first Muse
test, every search timed out after 20 s x 3 retries x 2 pages (2 min 41 s each), the redo estimated 6 h 38 min and fixed nothing.
With a YouTube Data API key in Muse's Secure Vault (custom connector `custom.youtube`, host youtube.googleapis.com, header
X-goog-api-key), a search YouTube does not answer is made through the API instead, and after FAILS_TO_SWITCH failures in a row
the next API_FOR_S seconds go straight to the API (no 2-minute wait each), then YouTube's own search is tried again.

What it does not change: the clips are still downloaded by yt-dlp from YouTube. When YouTube blocks the whole IP, downloads fail
too and the API only saves the waiting. The CC filter is kept (videoLicense=creativeCommon).

Quota: one search = search.list (100 units) + videos.list (1 unit); a free key has 10,000 units a day, about 99 searches. A
quota error or a missing / wrong key switches the API off for the rest of the process, said once in the log.

How it is hooked: rona_engine.py puts rona_shim first on PYTHONPATH, so every engine process loads its sitecustomize, which
calls install(). That wraps yt_dlp.YoutubeDL.extract_info when yt_dlp is imported (works for `python -m studio.fetch` too, where
a patch of studio.fetch itself would not run). Only search-page URLs are touched. RONA_YTAPI=0 turns it off.
"""
import html
import os
import re
import sys
import threading
import time
import urllib.parse

CONNECTOR = "custom.youtube"
API = "https://youtube.googleapis.com/youtube/v3"
SEARCH_PREFIX = "https://www.youtube.com/results?search_query="
FAILS_TO_SWITCH = 2          # YouTube searches failed in a row -> the API alone for API_FOR_S
API_FOR_S = 600
_S = {"fails": 0, "until": 0.0, "off": "", "said": set(), "used": 0}
_LK = threading.Lock()


def _say(msg, once=None):
    if once:
        with _LK:
            if once in _S["said"]:
                return
            _S["said"].add(once)
    print(f"[fetch] {msg}", flush=True)


def _skill_scripts():
    d = os.environ.get("RONA_SKILL_SCRIPTS")
    if d and d not in sys.path:
        sys.path.append(d)                      # last: the engine's own modules always win a name


def available():
    if os.environ.get("RONA_YTAPI") == "0" or _S["off"]:
        return False
    _skill_scripts()
    try:
        import creds
        return creds.available(CONNECTOR)
    except Exception:
        return False


def _get(path, params):
    import common
    url = f"{API}/{path}?" + urllib.parse.urlencode(params)
    return common.http(url, "ytapi", auth=CONNECTOR, timeout=20, tries=2)


def _secs(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def api_search(query, limit=16, cc=True):
    """the hits of one search through the Data API, in yt-dlp's flat-entry shape (id, url, title, duration, channel)"""
    p = {"part": "snippet", "type": "video", "q": query, "maxResults": max(1, min(int(limit or 16), 50))}
    if cc:
        p["videoLicense"] = "creativeCommon"
    items = (_get("search", p) or {}).get("items") or []
    ids = [it["id"]["videoId"] for it in items if (it.get("id") or {}).get("videoId")]
    dur = {}
    if ids:
        for v in (_get("videos", {"part": "contentDetails", "id": ",".join(ids)}) or {}).get("items") or []:
            dur[v.get("id")] = _secs((v.get("contentDetails") or {}).get("duration"))
    out = []
    for it in items:
        vid = (it.get("id") or {}).get("videoId")
        if not vid:
            continue
        sn = it.get("snippet") or {}
        out.append({"_type": "url", "ie_key": "Youtube", "id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": html.unescape(sn.get("title") or ""), "description": html.unescape(sn.get("description") or ""),
                    "duration": dur.get(vid, 0), "channel": html.unescape(sn.get("channelTitle") or ""),
                    "channel_id": sn.get("channelId") or ""})
    with _LK:
        _S["used"] += 1
    return out


def _api_or_raise(query, limit, cc, err):
    try:
        hits = api_search(query, limit, cc)
    except Exception as e:
        why = str(e)
        _S["off"] = ("its daily quota is used up" if "quota" in why.lower()
                     else f"it failed ({why[:160]})")
        _say(f"the YouTube Data API is off for this step: {_S['off']}", once="off")
        if err is not None:
            raise err
        raise
    _say(f"search '{query[:60]}' made through the YouTube Data API ({len(hits)} hits)")
    return {"_type": "playlist", "id": query, "title": query, "entries": hits}


def _search_of(url):
    q = urllib.parse.urlsplit(url).query
    d = urllib.parse.parse_qs(q)
    return (d.get("search_query") or [""])[0], "sp" in d


def wrap(YoutubeDL):
    orig = YoutubeDL.extract_info
    if getattr(orig, "_rona_ytapi", False):
        return

    def extract_info(self, url, *a, **k):
        if not (isinstance(url, str) and url.startswith(SEARCH_PREFIX)) or not available():
            return orig(self, url, *a, **k)
        query, cc = _search_of(url)
        limit = (getattr(self, "params", None) or {}).get("playlistend") or 16
        if time.time() < _S["until"]:
            return _api_or_raise(query, limit, cc, None)
        try:
            info = orig(self, url, *a, **k)
        except Exception as e:
            with _LK:
                _S["fails"] += 1
                switch = _S["fails"] >= FAILS_TO_SWITCH
                if switch:
                    _S["fails"], _S["until"] = 0, time.time() + API_FOR_S
            if switch:
                _say(f"YouTube's own search is not answering here - the next {API_FOR_S // 60} min search through the YouTube "
                     "Data API (the clips still download from YouTube), then YouTube's own search is tried again")
            return _api_or_raise(query, limit, cc, e)
        _S["fails"] = 0
        return info
    extract_info._rona_ytapi = True
    YoutubeDL.extract_info = extract_info


class _Finder:
    """wraps yt_dlp's YoutubeDL as soon as yt_dlp is imported (nothing is imported here before that)"""
    def find_spec(self, name, path=None, target=None):
        if name != "yt_dlp":
            return None
        from importlib.machinery import PathFinder
        spec = PathFinder.find_spec(name, path)
        if spec is None or spec.loader is None or not hasattr(spec.loader, "exec_module"):
            return spec
        run = spec.loader.exec_module

        def exec_module(module):
            run(module)
            try:
                wrap(module.YoutubeDL)
            except Exception as e:                      # never break yt-dlp
                print(f"[ytapi] fallback not added: {e}", file=sys.stderr, flush=True)
        spec.loader.exec_module = exec_module
        return spec

    def invalidate_caches(self):
        pass


def install():
    if "yt_dlp" in sys.modules:
        wrap(sys.modules["yt_dlp"].YoutubeDL)
    elif not any(isinstance(f, _Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, _Finder())
