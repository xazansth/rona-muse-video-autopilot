# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""AdsPower import for the download lanes (studio.netproxy): the proxies of AdsPower browser profiles become lanes.

  python -m studio.netproxy adspower list                               profiles + their proxy (masked) - nothing changes
  python -m studio.netproxy adspower use <profile id> [...]             those proxies become lanes (RONA_PROXIES lines in .env,
                                                                        marked "# adspower:<profile id>")
  python -m studio.netproxy adspower use <id> ... --cookies <id>        + that profile's YouTube cookies for ITS lane only - ONLY
                                                                        for a profile made for downloads, never a channel account

Reads AdsPower's Local API on this PC (AdsPower must be open): http://127.0.0.1:50325 only - never a DNS name by itself (security
report 1, L-06: local.adspower.net, tried when 127.0.0.1 refused, sent the API key over plain HTTP to whatever a hostile DNS
answered, and trusted that answer's proxies and cookies; it resolves to 127.0.0.1 anyway). Another address only when the member
writes it in .env as RONA_ADSPOWER_URL=... (e.g. http://local.adspower.net:50325). When "security verification" is on in AdsPower's API settings, its API key goes in .env as
RONA_ADSPOWER_KEY=... (sent as "Authorization: Bearer <key>"). Read-only: it never opens, changes or closes a profile, and reads no
login (a profile's user name / password / notes are dropped as soon as the answer arrives).
Endpoints (localapi-doc-en.adspower.com): POST /api/v2/browser-profile/list (older AdsPower: GET /api/v1/user/list) -> each
profile's user_proxy_config {proxy_soft, proxy_type http|https|socks5, proxy_host, proxy_port, proxy_user, proxy_password} or
fbcc_proxy_acc_id (a proxy saved in AdsPower's proxy list: POST /api/v2/proxy-list/list); GET /api/v2/browser-profile/cookies
(no browser start needed). About 1 call a second (AdsPower's limit). A socks5 profile becomes a socks5h:// lane (its browser lets
the proxy look the host names up, so the lane does too).
Use proxies of profiles you do NOT use for your channels: download traffic on a channel's IP can get that IP - and the channel's
logins from it - a bot check.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from studio import netproxy as NP

DEFAULT, TIMEOUT = "http://127.0.0.1:50325", 3                     # this PC, by its address: the key never goes via DNS
NOT_RUNNING = "AdsPower is not running on this PC (or its Local API is off) - open AdsPower, then try again"
NEEDS_KEY = ("AdsPower's Local API asks for its API key (security verification is on): copy the key from AdsPower's API "
             "settings and add the line RONA_ADSPOWER_KEY=<the key> to .env, then try again")
WARN = ("Cookies only from a profile you made FOR DOWNLOADS - never a profile logged in to one of your channels: YouTube would tie "
        "the download traffic to that account. Your channel accounts stay separate.")
AUTH = ("SAPISID", "__Secure-3PAPISID", "__Secure-1PSID", "__Secure-3PSID", "SID", "LOGIN_INFO")
_LAST = [0.0]


class AdsError(RuntimeError):
    def __init__(self, msg, kind="other"):
        super().__init__(msg)
        self.kind = kind                                                # down | key | other


def _bases():
    """where the Local API is asked: the member's RONA_ADSPOWER_URL, else 127.0.0.1 only (no DNS fallback: AdsPower closed = the
    plain-words NOT_RUNNING, the key sent nowhere else)"""
    u = NP._get("RONA_ADSPOWER_URL").rstrip("/")
    return [u] if u else [DEFAULT]


def _call(path, body=None, query=None):
    """one Local API call -> its "data". AdsError in plain words (kind down: not running; key: needs the API key)."""
    key = NP._get("RONA_ADSPOWER_KEY")
    hdr = {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # straight to this PC, never through a proxy
    for base in _bases():
        url = base + path + ("?" + urllib.parse.urlencode(query) if query else "")
        req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=hdr,
                                     method="GET" if body is None else "POST")
        wait = 1.05 - (time.time() - _LAST[0])
        if wait > 0:
            time.sleep(wait)                                            # AdsPower allows about 1 call a second
        try:
            with opener.open(req, timeout=TIMEOUT) as r:
                raw = r.read()
        except urllib.error.HTTPError as e:
            _LAST[0] = time.time()
            if e.code in (401, 403):
                raise AdsError(NEEDS_KEY, "key")
            raise AdsError(f"AdsPower answered HTTP {e.code} for {path}")
        except (urllib.error.URLError, OSError):                       # refused, no such host, timed out: try the next address
            _LAST[0] = time.time()
            continue
        _LAST[0] = time.time()
        try:
            d = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            raise AdsError("AdsPower gave an answer this tool can't read - update AdsPower")
        if d.get("code") != 0:
            msg = str(d.get("msg") or "failed")
            if re.search(r"api.?key|unauthori|verif|permission", msg, re.I):
                raise AdsError(NEEDS_KEY, "key")
            raise AdsError(f"AdsPower said: {msg[:120]}")
        return d.get("data") or {}
    raise AdsError(NOT_RUNNING, "down")


def running():
    """'' when AdsPower's Local API answers, else the plain-words reason"""
    try:
        _call("/status")
        return ""
    except AdsError as e:
        return str(e)


def _row(r):
    """a profile from the API -> only what this tool needs (never its logins, notes or cookies)"""
    cfg = r.get("user_proxy_config") or {}
    if isinstance(cfg, str):
        try:
            cfg = json.loads(cfg)
        except ValueError:
            cfg = {}
    return {"id": str(r.get("profile_id") or r.get("user_id") or ""), "no": str(r.get("profile_no") or r.get("serial_number") or ""),
            "name": str(r.get("name") or "")[:60], "group": str(r.get("group_name") or "")[:40],
            "cfg": cfg if isinstance(cfg, dict) else {}, "saved": str(r.get("fbcc_proxy_acc_id") or "")}


def profiles():
    """every profile (pages of 100): v2 list first, the v1 list on an older AdsPower"""
    out = []
    try:
        for page in range(1, 51):
            rows = _call("/api/v2/browser-profile/list", body={"page": page, "limit": 100}).get("list") or []
            out += [_row(r) for r in rows]
            if len(rows) < 100:
                break
    except AdsError as e:
        if e.kind != "other":
            raise
        out = []
        for page in range(1, 51):
            rows = _call("/api/v1/user/list", query={"page": page, "page_size": 100}).get("list") or []
            out += [_row(r) for r in rows]
            if len(rows) < 100:
                break
    return [r for r in out if r["id"]]


def _soft(row):
    return str(row["cfg"].get("proxy_soft") or "").lower()


def _saved(rows):
    """proxies saved in AdsPower's proxy list that profiles point to (fbcc_proxy_acc_id) -> {proxy id: fields}; {} if unreadable"""
    ids = sorted({r["saved"] for r in rows if r["saved"] and (not r["cfg"].get("proxy_host") or _soft(r) == "no_proxy")})
    out = {}
    for i in range(0, len(ids), 100):
        try:
            d = _call("/api/v2/proxy-list/list", body={"proxy_id": ids[i:i + 100], "page": 1, "limit": 200})
        except AdsError as e:
            if e.kind != "other":
                raise
            return out
        for p in d.get("list") or []:
            out[str(p.get("proxy_id") or "")] = {"type": p.get("type"), "host": p.get("host"), "port": p.get("port"),
                                                 "user": p.get("user"), "password": p.get("password")}
    return out


def _shown(typ, user, pw, host, port):
    return f"{typ}://" + ((f"{user}:***@" if user and pw else "***@") if (user or pw) else "") + f"{host}:{port}"


def proxy_of(row, saved=None):
    """-> (proxy url ready for a lane or '', why not usable, how to show it - masked)"""
    c, saved = row["cfg"], saved or {}
    host, port = str(c.get("proxy_host") or "").strip(), str(c.get("proxy_port") or "").strip()
    typ = str(c.get("proxy_type") or "http").lower()
    user, pw = str(c.get("proxy_user") or ""), str(c.get("proxy_password") or "")
    soft = _soft(row)
    if soft == "no_proxy":                                              # its own proxy fields are leftovers then: they never count
        host = port = ""
        if not row["saved"]:                                            # ...and no saved proxy picked: no proxy, never a lane
            return "", "no proxy", ""
    if not host and row["saved"] in saved:
        s = saved[row["saved"]]
        host, port = str(s.get("host") or "").strip(), str(s.get("port") or "").strip()
        typ, user, pw = str(s.get("type") or "http").lower(), str(s.get("user") or ""), str(s.get("password") or "")
    if not host or not port:
        if row["saved"]:
            return "", "uses a proxy from AdsPower's proxy list this tool could not read - update AdsPower, or paste it by hand", ""
        if not soft:
            return "", "no proxy", ""
        if str(c.get("global_config")) == "1":
            return "", "uses AdsPower's global proxy setting - paste that proxy by hand", ""
        return "", f"{soft} proxy without a fixed address - paste it by hand", ""
    shown = _shown(typ, user, pw, host, port)
    if typ not in ("http", "https", "socks5", "socks5h"):
        return "", f"a {typ} proxy - only HTTP and SOCKS5 proxies work", shown
    scheme = "http" if typ.startswith("http") else "socks5h"            # AdsPower's browser lets a SOCKS5 proxy look the names up
    q = lambda x: urllib.parse.quote(x, safe="")
    raw = f"{scheme}://" + ((q(user) + (":" + q(pw) if pw else "") + "@") if user or pw else "") + f"{host}:{port}"
    try:
        u = NP._norm(raw)
    except ValueError as e:
        return "", str(e), shown
    return u, "", NP.masked(u)


def view():
    """for the page / CLI: {"ok", "error", "profiles": [{id, no, name, group, proxy (masked), usable, why, lane}]} - no password"""
    try:
        rows = profiles()
        saved = _saved(rows)
    except AdsError as e:
        return {"ok": False, "error": str(e), "profiles": []}
    have = {l["id"] for l in NP.lanes(every=True) if l["proxy"]}
    out = []
    for r in rows:
        u, why, shown = proxy_of(r, saved)
        out.append({"id": r["id"], "no": r["no"], "name": r["name"], "group": r["group"], "proxy": shown, "usable": bool(u),
                    "why": why, "lane": bool(u) and NP._key(u) in have})
    return {"ok": True, "error": "", "profiles": out}


def use(ids, cookies_for=""):
    """those profiles' proxies -> lanes (.env RONA_PROXIES lines marked "# adspower:<id>"); cookies_for = also that profile's
    YouTube cookies for its own lane (a DOWNLOAD account only). -> {"ok", "error", "added", "skipped", "cookies", ...lanes_status}"""
    ids = list(dict.fromkeys(str(i).strip() for i in ids if str(i).strip()))
    if not ids and not cookies_for:
        return {"ok": False, "error": "Pick at least one profile", "added": [], "skipped": []}
    try:
        rows = {r["id"]: r for r in profiles()}
        saved = _saved([rows[i] for i in ids if i in rows])
    except AdsError as e:
        return {"ok": False, "error": str(e), "added": [], "skipped": []}
    entries, skipped = [], []
    for i in ids:
        r = rows.get(i)
        if not r:
            skipped.append(f"{i}: no such profile in AdsPower")
            continue
        u, why, _ = proxy_of(r, saved)
        if u:
            entries.append((u, f"adspower:{i}", r))
        else:
            skipped.append(f"{r['name'] or i} ({i}): {why}")
    had = {l["source"] for l in NP.lanes(every=True)}
    new = set(NP.add([(u, c) for u, c, _ in entries]))
    added = [f"{NP.masked(u)} (AdsPower {r['name'] or i}" + (", its proxy changed: lane updated)" if c in had else ")")
             for u, c, r in entries if u in new for i in [c[9:]]]
    skipped += [f"{r['name'] or c[9:]} ({c[9:]}): already one of your lanes" for u, c, r in entries if u not in new]
    res = {"ok": True, "error": "", "added": added, "skipped": skipped, "cookies": ""}
    if cookies_for:
        try:
            res["cookies"] = f"{cookies(cookies_for)} YouTube cookies saved for the lane of profile {cookies_for} (download account)"
            ln = next((l for l in NP.lanes() if l["source"] == f"adspower:{cookies_for}"), None)
            others = NP.shared_with(ln["n"]) if ln else []
            if others:                                                  # one spare account on several lanes: allowed, said calmly
                res["cookies"] += ". INFO: " + NP.share_info(sorted(others + [ln["n"]]))
        except AdsError as e:
            res["cookies"] = f"Cookies not saved: {e}"
    return {**res, **NP.lanes_status()}


def _yt(domain):
    d = str(domain or "").lstrip(".").lower()
    return d == "youtube.com" or d.endswith(".youtube.com")


def cookies(pid):
    """the profile's youtube.com cookies -> .lanes/cookies_<id>.txt (Netscape format; only that profile's lane uses them).
    ONLY for a profile the member made for downloads - callers show WARN first. -> how many were saved. Refused (AdsError, plain
    words, nothing saved): the home cookies.txt's login (salted fingerprints only). The spare account another lane already uses is
    allowed (Rona, 2026-10-26: its own account per proxy is best, sharing works - use() says it in one calm INFO line)."""
    pid = str(pid).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", pid or ""):
        raise AdsError("not a profile id")
    if not any(l["source"] == f"adspower:{pid}" for l in NP.lanes(every=True)):
        raise AdsError(f"profile {pid} is not one of your lanes - add it first: python -m studio.netproxy adspower use {pid} --cookies {pid}")
    raw = _call("/api/v2/browser-profile/cookies", query={"profile_id": pid}).get("cookies") or "[]"
    try:
        lst = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise AdsError("AdsPower gave cookies this tool can't read - update AdsPower")
    keep = [c for c in lst if isinstance(c, dict) and _yt(c.get("domain")) and c.get("name")
            and not any(ch in str(c.get(k) or "") for k in ("name", "value", "domain", "path") for ch in "\t\r\n")]
    if not any(c.get("name") in AUTH for c in keep):
        raise AdsError(f"profile {pid} is not logged in to YouTube - nothing saved (its lane downloads with cookies.txt as usual)")
    out = ["# Netscape HTTP Cookie File", f"# YouTube cookies of AdsPower profile {pid} (a download account) - studio.netproxy lane only", ""]
    for c in keep:
        dom = str(c["domain"])
        exp = c.get("expires", c.get("expirationDate")) or 0
        try:
            exp = 0 if c.get("session") else max(int(float(exp)), 0)
        except (TypeError, ValueError):
            exp = 0
        out.append("\t".join([("#HttpOnly_" if c.get("httpOnly") else "") + dom, "TRUE" if dom.startswith(".") else "FALSE",
                              str(c.get("path") or "/"), "TRUE" if c.get("secure") else "FALSE", str(exp), str(c["name"]),
                              str(c.get("value") or "")]))
    os.makedirs(NP.LANE_DIR, exist_ok=True)
    dest = os.path.join(NP.LANE_DIR, f"cookies_{pid}.txt")
    tmp = dest + ".tmp"
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    ln = next(l for l in NP.lanes(every=True) if l["source"] == f"adspower:{pid}")
    if NP._is_home(tmp):                                                # the home login on a proxy: bot checks (salted fingerprints
        os.remove(tmp)                                                  # only, never the values)
        raise AdsError(NP.same_login_text("home", ln["n"]))             # use(): "Cookies not saved: ..."
    os.replace(tmp, dest)
    if not NP.mark_cookies(pid):                                        # lanes() attaches the file only to a line marked "cookies"
        os.remove(dest)
        raise AdsError(f"profile {pid}'s lane is not saved in .env - nothing saved")
    return len(keep)


def main(a):
    a = list(a) or ["list"]
    if a[0] == "list":
        v = view()
        if not v["ok"]:
            print(v["error"])
            return 1
        if not v["profiles"]:
            print("AdsPower has no profiles.")
            return 0
        print(f"AdsPower profiles ({len(v['profiles'])}):")
        for p in v["profiles"]:
            print(f"  {p['id']:<10} #{p['no']:<5} {p['name'][:28]:<28} " + (f"[{p['group'][:16]}] " if p["group"] else "") +
                  (p["proxy"] + ("  - already a lane" if p["lane"] else "") if p["usable"] else
                   (p["proxy"] + "  - " if p["proxy"] else "") + p["why"]))
        print("Add as lanes: python -m studio.netproxy adspower use <id> [<id> ...]  (profiles you do NOT use for your channels)")
        return 0
    if a[0] == "use":
        ck, ids, i = "", [], 1
        while i < len(a):
            if a[i] == "--cookies" and i + 1 < len(a):
                ck = a[i + 1]; i += 2; continue
            if a[i].startswith("--cookies="):
                ck = a[i].split("=", 1)[1]
            elif not a[i].startswith("--"):
                ids.append(a[i])
            i += 1
        if ck:
            print("WARNING: " + WARN)
        r = use(ids, ck)
        if not r["ok"]:
            print(r["error"])
            return 1
        for x in r["added"]:
            print("Added lane:", x)
        for x in r["skipped"]:
            print("Skipped:", x)
        if r.get("cookies"):
            print(r["cookies"])
        print(f"{r['count']} proxy lanes now. Next: python -m studio.netproxy test")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
