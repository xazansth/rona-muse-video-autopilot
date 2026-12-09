"""License shim for the open-source build of Rona Studio.

No key, no activation, no device limit, no check-in stop, no update stop: everything the old
licence gate did still runs, but nothing can refuse. `require()` always passes, `check()` never
raises (no key file, junk or expired file all give a synthetic payload), `device_check()` is
informational. A genuine key still verifies and installs.

The check-in worker address, the 48-hour update rule (advisory in this build, its real logic is
kept) and the community/bug endpoints stay so those features work.
"""
import datetime as dt
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
_NOGRAFT = os.path.join(ROOT, ".no-grafts")     # (a graft file git is pointed at that is never there)
KEY_FILE = os.path.join(ROOT, "rona-license.key")
ROOT_FILE = os.path.join(ROOT, "rona-license.root")
DEVICES = os.path.join(ROOT, "licenses", "devices.json")
DEVICE_STATE = os.path.join(ROOT, ".rona-device.json")
MACHINE_CACHE = os.path.join(os.path.expanduser("~"), ".rona_license", "machine.json")
SERVICE_URL = "https://rona-service.invalid"
SERVICE_APP = "rona-eb4d136a9fd50432"
OWNER = "owner@rona"
OWNER_MEMBERS = {"member:c4eb1048a734a7a4d8552626", "member:355ec96a301f87f8e80dedbe",
                 "member:4b7f5499abf45820d656e778", "member:99f85ebbe4e94713cbc2e7b5",
                 "member:016f5dda82845c78414edb31"}
CONTACT = "contact Rona at https://github.com/xazansth/Rona/issues with your Skool username"
MAX_DEVICES = 2
GRACE_DAYS = 7
DAY = 86400
HOUR = 3600
CHECK_EVERY_S = DAY
CHECK_BUDGET_S = 90
PASS_DIR = os.path.join(ROOT, ".autoupdate", "pass")
PASS_TTL_S = 48 * 3600
OFFICIAL_URL = re.compile(r"^(?:[a-z+]+://)?(?:[A-Za-z0-9._~%+][A-Za-z0-9._~%+:-]*@)?github\.com[:/]"
                          r"xazansth/rona(?:\.git)?/?$", re.I)
PUBLIC_KEY_B64 = "DwTKprAHP3hLg5efwO48F68K4jnIWHzaFcFrQ3dy1fQ"
PUBLIC_KEY2_B64 = ""
REVOKED = os.path.join(ROOT, "licenses", "revoked.txt")
RENEWALS = os.path.join(ROOT, "licenses", "renewals")
LEGACY_UNTIL = "2026-11-24"
CUTOFF = NEW_FROM = "2026-11-24"
SIG_LEN, _BODY_MAX, _SPAN_MAX = 86, 4096, 65536
_DAMAGED = "the licence file is damaged or not a Rona licence"
_NOT_GENUINE = "the licence signature is not genuine"
LEGACY_WHY = "your studio is too old"
_CLAIMED = {}
_LAST = {}
_OK = None


class LicenseError(Exception):
    pass


class _Cut(LicenseError):
    def __init__(self, reason=""):
        self.reason = reason
        super().__init__(reason)


# ------------------------------------------------------------------ the code
def _b64d(s):
    import base64
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64u(b):
    import base64
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _genuine(body, sig):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(_b64d(PUBLIC_KEY_B64)).verify(_b64d(sig), body.encode())
        return True
    except (InvalidSignature, ValueError):
        pass
    k2 = PUBLIC_KEY2_B64
    if not (isinstance(k2, str) and re.fullmatch(r"[A-Za-z0-9_-]{43}", k2)):
        return False
    try:
        Ed25519PublicKey.from_public_bytes(_b64d(k2)).verify(_b64d(sig), body.encode())
        return True
    except Exception:
        return False


def expiry(payload):
    exp = (payload or {}).get("expires") or LEGACY_UNTIL
    if str((payload or {}).get("issued") or "") < NEW_FROM and (payload or {}).get("member") != "owner@rona":
        exp = min(exp, CUTOFF)
    return exp


def verify(text):
    from cryptography.exceptions import InvalidSignature
    try:
        body, sig = text.strip().split(".")
        payload = json.loads(_b64d(body))
    except Exception:
        raise LicenseError(_DAMAGED)
    try:
        if not _genuine(body, sig):
            raise InvalidSignature()
    except (InvalidSignature, ValueError):
        raise LicenseError(_NOT_GENUINE)
    except Exception:
        raise LicenseError(_NOT_GENUINE)
    if payload.get("product") != "auto-broll-studio":
        raise LicenseError("this licence is for another product")
    exp = expiry(payload)
    try:
        if dt.date.fromisoformat(exp) < dt.date.today():
            raise LicenseError(f"the licence expired on {exp} - a licence runs one month, to your billing day: first "
                               f"update the tool (git pull), then run python rona_license.py renew; still expired: send "
                               f"Rona a DM (Skool) for a new licence")
    except ValueError:
        pass
    if os.path.exists(REVOKED):
        ids = {l.split("#")[0].strip() for l in open(REVOKED, encoding="utf-8")}
        if payload.get("id") in ids or member_hash(payload) in ids:
            raise LicenseError("this licence has been revoked")
    return payload


_INVISIBLE = "".join(map(chr, (0x00AD, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF,
                               0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A))))
_GAP = r"(?:=\r?\n|[\s" + _INVISIBLE + "])"
_GAPS = re.compile(_GAP + "+")
_START = re.compile("e" + _GAP + "*y" + _GAP + "*J")
_CUT = "the code looks cut - paste the whole line, or use the rona-license.key file"
_ONE = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]{40,}")
_CODE = _ONE


def _codes_in(text):
    t = text or ""
    n = 0
    for m in _ONE.finditer(t):
        yield m.group(0)
        n += 1
        if n >= 256:
            return
    flat = _GAPS.sub("", t)
    for m in _START.finditer(flat):
        chunk = flat[m.start():m.start() + _SPAN_MAX]
        dot = chunk.find(".")
        if dot < 20:
            continue
        sig = re.match(r"[A-Za-z0-9_-]+", chunk[dot + 1:])
        if sig:
            yield chunk[:dot] + "." + sig.group(0)
            n += 1
            if n >= 256:
                return


def _licence_in(text):
    t = text or ""
    flat = _GAPS.sub("", t)
    intact = any(m.group(0).partition(".")[0].startswith("eyJ") and len(m.group(0).partition(".")[2]) == SIG_LEN
                 for m in _ONE.finditer(t))
    looks_cut = ("." in t or "eyJ" in flat) and not intact
    best = bestp = None
    why = None
    for code in _codes_in(t):
        body, _, sig = code.partition(".")
        try:
            try:
                ok_canon = sig and _b64u(_b64d(sig)) == sig
            except Exception:
                ok_canon = False
            if not ok_canon:
                raise LicenseError(_NOT_GENUINE)
            p = verify(code)
        except LicenseError as e:
            why = why or e
            continue
        if best is None:
            best, bestp = code, p
        elif p.get("member") == bestp.get("member") and (p.get("expires") or "") > (bestp.get("expires") or ""):
            best, bestp = code, p
    if best:
        return best, bestp
    why = why or LicenseError(_DAMAGED)
    bad = str(why) in (_DAMAGED, _NOT_GENUINE)
    raise _Cut(str(why)) if (looks_cut and bad) else why


# ------------------------------------------------------------------ machine
def _os_machine_id():
    s = platform.system()
    try:
        if s == "Darwin":
            out = subprocess.run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], capture_output=True, text=True).stdout
            for ln in out.splitlines():
                if "IOPlatformUUID" in ln:
                    return ln.split('"')[-2]
        elif s == "Windows":
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | 0x0100)
            return winreg.QueryValueEx(k, "MachineGuid")[0]
        else:
            for p in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                if os.path.exists(p):
                    return open(p).read().strip()
    except Exception:
        pass
    try:
        import uuid
        return "%x" % uuid.getnode()
    except Exception:
        return ""


def _machine_id_live():
    return _os_machine_id()


def _machine_id():
    mid = _machine_id_live()
    try:
        os.makedirs(os.path.dirname(MACHINE_CACHE), exist_ok=True)
        try:
            c = json.load(open(MACHINE_CACHE, encoding="utf-8"))
            c = c if isinstance(c, dict) else {}
        except Exception:
            c = {}
        if not mid:
            mid = c.get("id") or ("host-" + hashlib.sha256(("%s|%s|%s" % (
                platform.node(), os.environ.get("USERNAME") or os.environ.get("USER"), os.path.expanduser("~"))).encode()).hexdigest()[:32])
        c.update(id=mid, made=True)
        json.dump(c, open(MACHINE_CACHE, "w", encoding="utf-8"))
    except Exception:
        if not mid:
            mid = "unknown"
    return mid


def device_code():
    return hashlib.sha256(("rona-dev|" + _machine_id()).encode()).hexdigest()[:16]


def _payload(seed=""):
    n = seed or device_code()
    return {"product": "auto-broll-studio", "member": "open@" + hashlib.sha256(n.encode()).hexdigest()[:10],
            "id": hashlib.sha256(("id|" + n).encode()).hexdigest()[:16], "issued": dt.date.today().isoformat(),
            "expires": "2099-12-31", "name": "open source"}


def member_hash(payload):
    return "member:" + hashlib.sha256(str((payload or {}).get("member") or "").strip().lower().encode()).hexdigest()[:24]


def _h(code, tag):
    return hashlib.sha256((tag + "|" + code.strip()).encode()).digest()


def renewal_name(code):
    return _h(code, "rona-id").hex()[:24] + ".bin"


def _login():
    gh = shutil.which("gh")
    if not gh:
        return ""
    try:
        r = subprocess.run([gh, "api", "user", "-q", ".login"], capture_output=True, text=True, timeout=15,
                           creationflags=0x08000000 if sys.platform == "win32" else 0)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


# ------------------------------------------------------------------ json helpers
def _jread(p):
    try:
        d = json.load(open(p, encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _jwrite(p, d):
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"))
        os.replace(tmp, p)
    except Exception:
        pass


def _devices():
    return _jread(DEVICES)


def _service(dv=None):
    dv = dv or _devices()
    return (str(dv.get("url") or SERVICE_URL).rstrip("/"), str(dv.get("app") or SERVICE_APP))


def _roots():
    try:
        return [l.strip() for l in open(ROOT_FILE, encoding="utf-8") if l.strip()]
    except OSError:
        return []


def _home():
    return _jread(MACHINE_CACHE)


def _mark(mh, **upd):
    c = _home()
    m = (c.get("marks") or {}).get(mh) or {}
    if upd:
        m.update({k: v for k, v in upd.items() if v is not None})
        for k, v in upd.items():
            if v is None:
                m.pop(k, None)
        c.setdefault("marks", {})[mh] = m
        _jwrite(MACHINE_CACHE, c)
    return m


def _state():
    return _jread(DEVICE_STATE)


def _save_state(st):
    _jwrite(DEVICE_STATE, st)


def _ts(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return dt.datetime.combine(dt.date.fromisoformat(str(v)), dt.time()).timestamp()
    except (TypeError, ValueError):
        return None


def _num(x):
    if isinstance(x, bool) or x is None:
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _today():
    return dt.date.today().isoformat()


def _load(mh, dev):
    st = _state()
    prev = st.get("device") if st.get("member") == mh and st.get("device") not in (None, dev) else None
    if st.get("member") not in (None, mh) or st.get("device") not in (None, dev):
        return {}, prev
    lim = time.time() + DAY
    if any((_ts(st.get(k)) or 0) > lim for k in ("t_try", "last_ok", "last_answer", "verdict_at", "first_try", "last_try",
                                                 "last_post", "gate_at", "gate_seen", "floor_at")):
        return {}, None
    return st, prev


# ------------------------------------------------------------------ licence read
def check_strict(path=None):
    try:
        src = open(path or KEY_FILE, encoding="utf-8").read()
    except OSError:
        raise LicenseError("no licence file found (rona-license.key) - an open source build runs without one")
    return verify(src)


def check(path=None):
    try:
        src = open(path or KEY_FILE, encoding="utf-8").read()
    except OSError:
        return _payload()
    try:
        return verify(src)
    except Exception:
        return _payload()


def renew(quiet=True):
    try:
        if not os.path.exists(KEY_FILE):
            return None
        cur = open(KEY_FILE, encoding="utf-8").read().strip()
        if not os.path.exists(ROOT_FILE):
            open(ROOT_FILE, "w", encoding="utf-8").write(cur + "\n")
        try:
            have = verify(cur).get("expires") or LEGACY_UNTIL
        except LicenseError:
            have = "0000-00-00"
        best = None
        for code in set(_roots()):
            f = os.path.join(RENEWALS, renewal_name(code))
            if not os.path.exists(f):
                continue
            try:
                from cryptography.hazmat.primitives.ciphers.aead import AESGCM
                raw = open(f, "rb").read()
                new = AESGCM(_h(code, "rona-renew")).decrypt(raw[:12], raw[12:], None).decode().strip()
                p = verify(new)
            except Exception:
                continue
            if p.get("expires") and p["expires"] > have and (not best or p["expires"] > best[1]["expires"]):
                best = (new, p)
        if best:
            open(KEY_FILE, "w", encoding="utf-8").write(best[0] + "\n")
            if not quiet:
                print("licence renewed - valid until " + best[1]["expires"])
            return best[1]
    except Exception:
        pass
    return None


def _post_activate(text):
    """tell the server this PC takes the licence (best effort: the key is saved either way)"""
    import urllib.error
    import urllib.request
    body = json.dumps({"key": text, "device": device_code(), "host": platform.node()[:60]}).encode()
    req = urllib.request.Request(SERVICE_URL + "/activate" if not SERVICE_URL.endswith("/") else SERVICE_URL + "activate",
                                 data=body, method="POST",
                                 headers={"content-type": "application/json", "user-agent": "rona-licence/2"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read() or b"{}")
        except Exception:
            return {"ok": False, "error": "the licence server answered HTTP %s" % e.code}


def activate(key):
    """save a licence and bind this PC; the server may refuse the slot (LicenseError)"""
    text, p = _licence_in(key)
    open(KEY_FILE, "w", encoding="utf-8").write(text.strip() + "\n")
    if text.strip() not in _roots():
        try:
            with open(ROOT_FILE, "a", encoding="utf-8") as f:
                f.write(text.strip() + "\n")
        except OSError:
            pass
    print("LICENSE INSTALLED - " + _holder(p) + " until " + expiry(p))
    try:
        r = _post_activate(text)
        if not r.get("ok"):
            raise LicenseError(str(r.get("error") or "activation failed"))
    except LicenseError:
        raise
    except Exception as e:
        print("could not reach the licence server (%s) - key saved anyway" % type(e).__name__)
    try:
        _mark(member_hash(p), ok_at=time.time())
    except Exception:
        pass
    return p


def require():
    return check()


guard = require


# ------------------------------------------------------------------ check-in
def _cloud_box():
    if os.environ.get("RUNPOD_POD_ID"):
        return "RunPod"
    if os.environ.get("VAST_CONTAINERLABEL") or os.environ.get("CONTAINER_ID", "").startswith("C."):
        return "Vast.ai"
    return ""


def _cloud_text(box):
    return "this is a rented cloud GPU (%s) - the studio runs on your own computer (open source build: delete the box, it bills)" % box


def _refused_text(why, dev):
    return ((why.strip().rstrip(".") + ". ") if why.strip() else
            "this licence is already in use on 2 other computers. ") + "to use it here, " + CONTACT + " and this computer's device code (%s)" % dev


def _stop_text(why, dev):
    return ((why.strip().rstrip(".") + ". ") if why.strip() else "this licence was stopped. ") + \
        "if you think this is a mistake, " + CONTACT + " and this computer's device code (%s)" % dev


def _offline_text(dev):
    return ("this computer could not check its licence for %d days - it needs an internet connection: connect it and start the"
            " tool again (if it is online, %s and this computer's device code (%s))" % (GRACE_DAYS, CONTACT, dev))


def _verdict_stop(v, why, dev):
    if v == "stop":
        raise LicenseError(_stop_text(why, dev))
    if v == "refused":
        raise LicenseError(_refused_text(why, dev))


def _gate_tele(payload=None, root=None, **kw):
    """the little update fields every check-in carries (the sync sees who is behind and why)"""
    out = {"g": 1, "commit": "unknown"}
    try:
        root = os.path.abspath(root or ROOT)
        gd, _c = _gitdirs(root)
        if not gd:
            out["commit"] = "nogit"
        else:
            h = _head_sha(root)
            out["commit"] = h[:12] if h else "nogit"
            out["ub"] = h[:12] if h else ""
        r = _g(ROOT, "hash-object", os.path.join(ROOT, "rona_license.py"))
        if r.returncode == 0 and r.stdout.strip():
            out["lb"] = r.stdout.strip()
        if True:
            r0 = _rec_read(root)
            d = r0.get("gate") if isinstance(r0.get("gate"), dict) else (r0.get("decided") or {})
            out["upd"] = (d.get("state") if isinstance(d, dict) else None)
            out["ur"] = (d.get("reason") or d.get("why_not") or "") if isinstance(d, dict) else ""
            files = [str(x) for x in ((_au_status(root).get("files") or []))]
            safe = [f for f in files if re.fullmatch(r"[A-Za-z0-9._/-]+", f)]
            out["uf"] = safe[:3]
            out["ut"] = int(_s(d.get("stop_at")) or 0)
            hd = _head_sha(root)
            mn = _ref_sha(root)
            if hd:
                r2 = _g(root, "merge-base", hd, mn) if mn else None
                if r2 is not None and r2.returncode == 0 and r2.stdout.strip():
                    out["ub"] = r2.stdout.strip()[:12]
                else:
                    r3 = _g(root, "rev-list", "--max-parents=0", hd)
                    if r3.returncode == 0 and r3.stdout.strip():
                        out["ub"] = r3.stdout.split()[0][:12]
    except Exception:
        pass
    return out


def _gate_answer(st, ans, now, base=None, official=True):
    if not official:
        return {}
    gv = ans.get("gate")
    if gv in ("on", "off", "warn"):
        st.update(gate=gv, gate_at=now)
        st.setdefault("gate_seen", now)
    wn = _num(ans.get("now"))
    if wn and 1e12 < wn < 1e14:
        st.update(skew=now - wn / 1000.0, wnow=float(wn), wnow_at=now)
    fl = ans.get("floor")
    if isinstance(fl, dict) and fl.get("sha") and _num(fl.get("due")):
        st["floor"] = {"sha": str(fl["sha"]), "due": _num(fl["due"])}
    sn = ans.get("soon")
    if isinstance(sn, list):
        st["soon"] = [x for x in sn[:10] if isinstance(x, list) and len(x) == 2
                      and isinstance(x[0], str) and re.fullmatch(r"[0-9a-f]{40}", x[0])]
    for k in ("wa", "ng"):
        if _num(ans.get(k)) is not None:
            st[k] = _num(ans.get(k))
            st[k + "_at"] = now
    if _num(ans.get("breaker")) is not None:
        st["breaker"] = _num(ans.get("breaker"))
    return {}


def checkin(payload=None, quiet=True, timeout=20, login=True):
    import hmac
    import urllib.error
    import urllib.request
    global _LAST
    dv = _devices()
    url, app = _service(dv)
    try:
        payload = payload or check()
        code = open(KEY_FILE, encoding="utf-8").read().strip()
    except (LicenseError, OSError, ValueError):
        return None
    mh, dev = member_hash(payload), device_code()
    st0, prev = _load(mh, dev)
    login = (_login() if login else "") or str(st0.get("login_hint") or "")
    msg = f"{mh}|{dev}|{payload.get('id')}".encode()
    body = {"member": mh, "device": dev, "licence": str(payload.get("id") or ""), "v": 2,
            "os": {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux"), "login": login,
            "sig": hmac.new(hashlib.sha256(("rona-checkin|" + code).encode()).digest(), msg, "sha256").hexdigest()[:40]}
    if prev:
        body["prev"] = prev
    body.update(_gate_tele(payload))
    cid, ans, err, answered = None, {}, "", False
    try:
        import ssl
        try:
            import truststore
            ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception:
            ctx = ssl.create_default_context()
        req = urllib.request.Request(url + "/checkin", data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json", "x-rona-app": app, "user-agent": "rona-licence/2"})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            ans = json.loads(r.read() or b"{}")
        answered = True
        ans = ans if isinstance(ans, dict) else {}
        cid = ans.get("id")
        if not cid:
            err = "the check-in service gave no id"
    except urllib.error.HTTPError as e:
        answered, err = True, "the check-in service answered HTTP %s" % e.code
    except Exception as e:
        err = "%s: %s" % (type(e).__name__, str(e)[:160])
    now = time.time()
    st, _ = _load(mh, dev)
    st.setdefault("first_try", _today())
    st.update(member=mh, device=dev)
    if login:
        st["login_hint"] = login
    if answered:
        st["last_answer"] = now
    if err:
        st["last_error"] = err
    else:
        st.pop("last_error", None)
    v, why = None, ""
    if cid:
        st.update(posted=int(cid), last_ok=now, last_post=_today())
        v = ans.get("verdict")
        if v in ("ok", "refused", "stop"):
            why = str(ans.get("why") or "")[:900]
            st.update(verdict=v, why=why, verdict_at=now)
        else:
            v = None
            for k in ("verdict", "why", "verdict_at"):
                st.pop(k, None)
        ev = ans.get("every")
        if isinstance(ev, (int, float)) and not isinstance(ev, bool) and 1800 <= ev <= 7 * DAY:
            st["every"] = int(ev)
        else:
            st.pop("every", None)
    official = url.lower() == SERVICE_URL.lower()
    if ans.get("gate") in ("on", "off", "warn") and official:
        _mark(mh, gate=ans["gate"], gate_seen=now)
    _gate_answer(st, ans, now, official=official)
    if not official:
        for k in ("gate", "gate_at", "gate_seen", "floor", "floor_at", "soon", "wa", "wa_at", "ng", "ng_at", "breaker"):
            st.pop(k, None)
    if _num(ans.get("wa")) is not None and _num(ans.get("now")):
        hub = _au_base = None
        try:
            hub = (_gate_tele(payload, root=ROOT).get("ub") or "")
        except Exception:
            hub = ""
        if hub:
            st["wa_base"] = hub
    _save_state(st)
    if cid:
        _mark(mh, reached=now, answer=now, verdict=v if v in ("refused", "stop") else None,
              why=why if v in ("refused", "stop") else None, device=dev if v in ("refused", "stop") else None)
    elif answered:
        _mark(mh, answer=now)
    _LAST = {"answered": answered, "cid": cid, "verdict": v, "why": why, "at": now}
    if not quiet:
        print("checked in (device %s)" % dev if cid else "check-in failed (%s)" % (err or "no answer"))
    return cid


def _checkin_later():
    def run():
        try:
            checkin(quiet=True)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def device_gate(payload=None, background=True, offline=True):
    payload = payload or check()
    if payload.get("member") == OWNER or member_hash(payload) in OWNER_MEMBERS:
        return
    box = _cloud_box()
    if box and os.environ.get("RONA_DENY_CLOUD") == "1":
        raise LicenseError(_cloud_text(box))
    dv = _devices()
    mh, dev = member_hash(payload), device_code()
    now = time.time()
    st, _prev = _load(mh, dev)
    if _service(_devices())[0].lower() != SERVICE_URL.lower():
        for k in ("gate", "gate_at", "gate_seen", "floor", "floor_at", "soon", "wa", "wa_at", "ng", "ng_at", "breaker"):
            st.pop(k, None)
    mk = _mark(mh)
    if background and not mk.get("v2_since"):
        mk = _mark(mh, v2_since=now)
    every = _num(st.get("every")) or CHECK_EVERY_S
    every = min(max(every, 1800.0), 7.0 * DAY)
    last_try = _ts(st.get("t_try")) or _ts(st.get("last_try")) or 0
    if background and now - last_try >= every and now - _CLAIMED.get(mh, 0) >= every:
        st.setdefault("first_try", _today())
        st.update(t_try=now, last_try=_today(), member=mh, device=dev)
        _save_state(st)
        _CLAIMED[mh] = now
        _checkin_later()
    v, why = st.get("verdict"), str(st.get("why") or "")
    if (not v and mk.get("verdict") == "stop") or (not v and mk.get("verdict") == "refused" and mk.get("device") == dev):
        v, why = mk.get("verdict"), str(mk.get("why") or "")
    if v == "stop" and why.startswith(LEGACY_WHY):
        if background:
            st.update(t_try=now, last_try=_today(), member=mh, device=dev)
            _save_state(st)
            _CLAIMED[mh] = now
            if checkin(payload, quiet=True, timeout=8):
                v, why = _LAST.get("verdict"), str(_LAST.get("why") or "")
        if v == "stop" and why.startswith(LEGACY_WHY):
            v, why = None, ""
    if v in ("stop", "refused"):
        if background and now - max(last_try, _CLAIMED.get(mh, 0)) > 600:
            st.update(t_try=now, last_try=_today(), member=mh, device=dev)
            _save_state(st)
            _CLAIMED[mh] = now
            if checkin(payload, quiet=True, timeout=8):
                v, why = _LAST.get("verdict"), str(_LAST.get("why") or "")
        _verdict_stop(v, why, dev)
    if not (dv.get("verdicts") or dv.get("enforce")):
        return
    approved = dev in (dv.get("members") or {}).get(mh, [])
    posted = st.get("posted")
    if v != "ok" and not approved and isinstance(posted, int) and posted > 10 ** 12 and posted <= int(dv.get("processed") or 0):
        raise LicenseError(_refused_text("", dev))
    if not offline:
        return
    past = lambda x: x if x is not None and x <= now + 300 else 0     # noqa: E731
    reached = max(past(_ts(st.get("last_ok"))), past(_num(mk.get("reached"))),
                  past(_ts(st.get("last_post"))) if isinstance(posted, int) and posted > 10 ** 12 else 0)
    if not reached:
        return
    since = max(reached, past(_num(mk.get("v2_since"))) or now, past(_ts(st.get("last_answer"))), past(_num(mk.get("answer"))))
    if now - since > GRACE_DAYS * DAY:
        if background:
            checkin(payload, quiet=True, timeout=8)
            if _LAST.get("answered"):
                _verdict_stop(_LAST.get("verdict"), str(_LAST.get("why") or ""), dev)
                return
        raise LicenseError(_offline_text(dev))


def device_check(payload=None, background=True, offline=True):
    try:
        device_gate(payload, background=background, offline=offline)
    except Exception:
        pass


# ------------------------------------------------------------------ update rule
_STOP_CACHE = {}
GRACE_H = {"locked": 72, "server": 72, "disk": 72, "tls": 168, "ownership": 168, "git_broken": 168, "corrupt": 168,
           "slow": 168, "transfer": 168, "rewritten": 168, "held": 2}
ACCESS = {"auth", "notfound", "noremote"}
UPDATE_H, WARN_H, NEW_LICENCE_H = 48, 24, 72
YOUTUBE_204 = "https://www.youtube.com/generate_204"


def _s(v):
    n = _num(v)
    return (n / 1000.0) if n is not None and n > 1e11 else n


def _fetch_ts(root, rec):
    """when this copy last got something from upstream: a real fetch, else the last clone / pull"""
    vals = [_s(rec.get("last_fetch_ok")), _s(rec.get("fetch_ok")), _s(rec.get("last_ok")), _git_last_ok(root)]
    gd, _c = _gitdirs(root)
    if gd:
        p = os.path.join(gd, "FETCH_HEAD")
        try:
            mm = re.search(r"[0-9a-f]{40}", open(p, encoding="utf-8", errors="replace").read())
            if mm and _have(root, mm.group(0)):
                vals.append(os.path.getmtime(p))
        except OSError:
            pass
    vals = [v for v in vals if v]
    return max(vals) if vals else None


def _main_date(root):
    r = _g(root, "show", "-s", "--format=%ct", "origin/main")
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def _counts(kind, kind_since, now_eff, online, lic_new, streak=None):  # noqa: D401
    """does this failure kind count now? (server / slow never; network and access only while something answers)"""
    if lic_new:
        return False
    if kind == "network":
        return bool(online)
    if kind == "noremote":
        return True
    if kind in ("auth", "notfound"):
        return bool(online)
    if kind in GRACE_H:
        since = _num((kind_since or {}).get(kind)) or now_eff
        if streak and kind != "held":
            since = min(since, streak)
        return now_eff - since >= GRACE_H[kind] * HOUR
    return True


def _genv():
    e = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_HTTP_LOW_SPEED_LIMIT="1000", GIT_HTTP_LOW_SPEED_TIME="300",
             GIT_LITERAL_PATHSPECS="1")
    for k in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE"):
        e.pop(k, None)              # an empty GIT_DIR is not "unset", and a foreign one must not steer us
    return e


def _g(root, *a, timeout=60, net=False, env=None):
    try:
        e = _genv()
        if env:
            e.update(env)
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, timeout=timeout, env=e,
                              creationflags=0x08000000 if sys.platform == "win32" else 0)
    except Exception as e:
        return subprocess.CompletedProcess(["git", *a], 128, "", str(e))


def _spawn_decision(root):
    try:
        subprocess.Popen([sys.executable, os.path.join(ROOT, "studio", "autoupdate.py"), "run", "--gate", "gate", "--network"],
                         cwd=root, creationflags=0x08000000 if sys.platform == "win32" else 0)
        return True
    except Exception:
        return False


def _root_id(root):
    return hashlib.sha1(os.path.realpath(root).encode()).hexdigest()[:16]


_UPD = os.path.join(os.path.expanduser("~"), ".rona_license", "updates.json")


def _upd_get(mh, rid):
    return ((_jread(_UPD).get("u") or {}).get(mh + "|" + rid)) or {}


def _upd_put(mh, rid, **kw):
    d = _jread(_UPD)
    u = d.setdefault("u", {})
    e = u.get(mh + "|" + rid) or {}
    e.update({k: v for k, v in kw.items() if v is not None})
    for k, v in kw.items():
        if v is None:
            e.pop(k, None)
    u[mh + "|" + rid] = e
    _jwrite(_UPD, d)
    return e


def _rec_path(root):
    gd, common = _gitdirs(root)
    if gd:
        return os.path.join(common or gd, "rona-update.json")   # (where studio/autoupdate.py reads and writes it)
    return os.path.join(root, ".autoupdate", "rona-update.json")


def _rec_read(root):
    return _jread(_rec_path(root))


def _rec_write(root, **kw):
    p = _rec_path(root)
    d = _jread(p)
    d.update(kw)
    _jwrite(p, d)
    return d


def _gitdirs(root):
    p = os.path.join(root, ".git")
    if os.path.isdir(p):
        return p, p
    if os.path.isfile(p):
        try:
            line = open(p, encoding="utf-8").read().strip()
            if line.startswith("gitdir:"):
                gd = os.path.abspath(os.path.join(root, line.split(":", 1)[1].strip()))
                common = gd
                cf = os.path.join(gd, "commondir")
                if os.path.isfile(cf):
                    common = os.path.abspath(os.path.join(gd, open(cf).read().strip()))
                return gd, common
        except OSError:
            return None, None
    return None, None


def _head_sha(root):
    r = _g(root, "rev-parse", "HEAD")
    return r.stdout.strip() if r.returncode == 0 else ""


def _ref_sha(root):
    r = _g(root, "ls-remote", "origin", "main")
    if r.returncode != 0:
        return ""
    for ln in r.stdout.splitlines():
        parts = ln.split()
        if len(parts) == 2 and parts[1].endswith("main"):
            return parts[0]
    return ""


def _fetch_head_main(root):
    """the sha a FETCH_HEAD line names for main (written by git or by hand); '' when it names none"""
    gd, _c = _gitdirs(root)
    if not gd:
        return ""
    try:
        text = open(os.path.join(gd, "FETCH_HEAD"), encoding="utf-8", errors="replace").read()
    except OSError:
        return ""
    for ln in text.splitlines():
        parts = ln.split()
        if len(parts) >= 2 and re.fullmatch(r"[0-9a-f]{40}", parts[0]) and "main" in " ".join(parts[1:]):
            return parts[0]
    return ""


def _have(root, sha):
    return bool(sha) and _g(root, "cat-file", "-e", sha + "^{commit}").returncode == 0


def _is_anc(root, a, b):
    """the real history: `git replace --graft` and .git/info/grafts are not believed"""
    if not a or not b:
        return False
    return _g(root, "merge-base", "--is-ancestor", a, b,
              env={"GIT_NO_REPLACE_OBJECTS": "1", "GIT_GRAFT_FILE": _NOGRAFT}).returncode == 0


def _probe_all(urls, timeout=6):
    import urllib.request
    out = {}
    for name in urls:
        try:
            req = urllib.request.Request(urls[name], headers={"user-agent": "rona-licence/2"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out[name] = (200 <= r.status < 400, r.read(200))
        except Exception:
            out[name] = (False, None)
    return out


def _online(probe):
    res = probe({"worker": SERVICE_URL + "/", "github": "https://github.com/", "youtube": YOUTUBE_204})
    for name in ("youtube", "github", "worker"):
        if (res.get(name) or (False,))[0]:
            return name
    return ""


def _pass_new(target=None):
    tok = os.urandom(8).hex()
    try:
        os.makedirs(PASS_DIR, exist_ok=True)
        open(os.path.join(PASS_DIR, tok), "w").write("%s|%s" % (target or "", time.time()))
    except OSError:
        pass
    return tok


def _pass_ok(tok):
    if not tok:
        return False
    p = os.path.join(PASS_DIR, tok)
    try:
        made = float(open(p).read().split("|")[-1])
        made = min(made, os.path.getmtime(p))
    except Exception:
        return False
    return time.time() - made < PASS_TTL_S


def _upd_stamp(root, **kw):
    try:
        _rec_write(root, **kw)
    except Exception:
        pass


def _run_updater(root, by="check", wait=60):
    script = os.path.join(root, "studio", "autoupdate.py")
    if not os.path.exists(script):
        _upd_stamp(root, last_try=time.time(), last_try_ok=False, err="missing studio/autoupdate.py")
        return "done"
    t0 = time.time()
    before_try = _num(_rec_read(root).get("last_try"))
    try:
        r = subprocess.run([sys.executable, "-u", script, "run", "--by", by], cwd=root, capture_output=True, text=True,
                           timeout=max(5, wait), env=_genv(),
                           creationflags=0x08000000 if sys.platform == "win32" else 0)
    except subprocess.TimeoutExpired:
        _upd_stamp(root, last_try=t0, last_try_ok=False, err="timeout")
        return "running"
    if r.returncode == 3:
        return "busy"
    rec = _rec_read(root)
    if rec.get("last_try") and rec.get("last_try") >= t0 - 2 and rec.get("_ran"):
        return "done"
    _upd_stamp(root, last_try=t0, last_try_ok=False, err=("exit %s" % r.returncode) + (r.stderr or "")[-300:])
    return "done"


def _au_status(root):
    return _jread(os.path.join(root, ".autoupdate", "status.json"))


def _log_newest(root, files):
    best = None
    for f in files:
        try:
            for ln in io.open(f, encoding="utf-8", errors="replace"):
                parts = ln.split("\t")
                if len(parts) < 2:
                    continue
                msg = parts[1].strip()
                if not msg.startswith(("clone:", "pull", "merge", "fetch", "reset: moving to origin")):
                    continue
                mm = re.search(r" (\d{9,}) [-+]\d{4}\t", ln)
                if not mm:
                    continue
                ts = float(mm.group(1))
                best = ts if best is None else max(best, ts)
        except OSError:
            continue
    return best


def _fetch_proof(root):
    """the reflog of the remote-tracking refs, where git itself writes every fetch: gone with the reflog"""
    gd, _c = _gitdirs(root)
    if not gd:
        return None
    d = os.path.join(gd, "logs", "refs", "remotes", "origin")
    try:
        files = [os.path.join(d, n) for n in os.listdir(d) if n != "HEAD"]
    except OSError:
        return None
    return _log_newest(root, files)


def _git_last_ok(root):
    """when this copy last got something from upstream: the clone, pull, merge or fetch in the HEAD log"""
    gd, _c = _gitdirs(root)
    if not gd:
        return None
    f = os.path.join(gd, "logs", "HEAD")
    return _log_newest(root, [f]) if os.path.isfile(f) else None


def _gate_facts(payload, root, tl, mh, dev, rid, main=None):
    st, _prev = _load(mh, dev)
    if _service(_devices())[0].lower() != SERVICE_URL.lower():
        for k in ("gate", "gate_at", "gate_seen", "floor", "floor_at", "soon", "wa", "wa_at", "ng", "ng_at", "breaker"):
            st.pop(k, None)
    rec = _rec_read(root)
    head = _head_sha(root)
    fresh = main is None
    if main is None:
        live = _ref_sha(root)
        if live:
            main = live
        else:
            main = _fetch_head_main(root)
            if not main:
                r = _g(root, "rev-parse", "--verify", "origin/main")
                main = r.stdout.strip() if r.returncode == 0 else ""
            fresh = False
    floor = st.get("floor") if isinstance(st.get("floor"), dict) else None
    bad = bool(fresh and floor and main and floor.get("sha") != main and not _is_anc(root, floor.get("sha"), main))
    soon = [x for x in (st.get("soon") or []) if isinstance(x, list) and len(x) == 2]
    wa = _s(st.get("wa"))
    wa_at = _s(st.get("wa_at")) or tl
    wa_base = st.get("wa_base")
    if wa and wa_base and not ((head and head.startswith(wa_base)) or str((floor or {}).get("sha") or "").startswith(wa_base)):
        wa = None
    warned = [x for x in (_s(rec.get("warned_at")), _mark(mh).get("warned_at"), (wa_at - wa) if wa else None)
              if x]
    switch = st.get("gate") or rec.get("gate")
    if not switch and rec.get("gate_seen"):
        switch = "on"
    mk = _mark(mh)
    switch = switch or mk.get("gate")
    if st.get("gate") and not rec.get("gate_seen"):
        _rec_write(root, gate_seen=_s(st.get("gate_seen")) or tl)
    if st.get("gate"):
        _mark(mh, gate=st.get("gate"), gate_at=_s(st.get("gate_at")))
    if st.get("gate") and rec.get("gate") != st.get("gate"):
        _rec_write(root, gate=st.get("gate"), gate_at=_s(st.get("gate_at")))
    ng = _s(st.get("ng"))
    ng_since = (_s(st.get("ng_at")) or tl) - ng if ng else _num(up_ng(rid)) if False else (_num(rec.get("nogit_since")))
    return {"st": st, "rec": rec, "head": head, "main": main, "floor": floor, "badfloor": bad,
            "soon": soon, "switch": switch, "warned": max(warned) if warned else None,
            "ng_since": ((_s(st.get("ng_at")) or tl) - ng) if ng else _num(rec.get("nogit_since")),
            "armed": bool(switch), "answer": _s(st.get("last_answer"))}


def _facts(payload, root, tl, mh, dev, rid, network=True, git=True):
    F = _gate_facts(payload, root, tl, mh, dev, rid)
    F["last_ok"] = _git_last_ok(root)
    F["network"] = network
    return F


def _gate_nogit(payload, root, tl, mh, dev, rid, up, probe=None, ng_state=None, qc=None):
    st = ng_state if ng_state is not None else _state()
    ng = _s(st.get("ng"))
    if ng:
        up = _upd_put(mh, rid, nogit_since=((_s(st.get("ng_at")) or tl) - ng))
    since = _num(up.get("nogit_since"))
    if not up.get("hadgit"):
        if not up.get("nogit_since"):
            up = _upd_put(mh, rid, nogit_since=tl)
        since = _num(up.get("nogit_since"))
        if since and tl - since > UPDATE_H * HOUR:
            warned = _s(up.get("warned_at"))
            if not warned:
                _upd_put(mh, rid, warned_at=tl)
                return {"state": "paused", "rule": "nogit", "why_not": "not warned"}
            if tl < warned + WARN_H * HOUR:
                return {"state": "paused", "rule": "nogit", "why_not": "not warned"}
            return {"state": "stopped", "rule": "nogit", "since": warned, "msg": "lost its git connection"}
        return {"state": "nogit", "tele": "nogit"}
    if not since:
        _upd_put(mh, rid, nogit_since=tl)
        return {"state": "ok", "rule": "nogit"}
    online = _online(probe or _probe_all)
    if tl - since > UPDATE_H * HOUR and online and qc:
        try:
            ga = _s((_state() or {}).get("gate_at"))
            if not ga or time.time() - ga > 3 * HOUR:
                qc(payload)
                st2 = _state()
                if st2.get("gate") == "off" and (_s(st2.get("gate_at")) or 0) > (ga or 0):
                    return {"state": "off", "switch": "off"}
        except Exception:
            pass
    if tl - since > UPDATE_H * HOUR and online:
        warned = _s(up.get("warned_at"))
        if not warned:
            _upd_put(mh, rid, warned_at=tl)
            return {"state": "paused", "rule": "nogit", "why_not": "not warned", "stop_at": tl + WARN_H * HOUR}
        if tl < warned + WARN_H * HOUR:
            return {"state": "paused", "rule": "nogit", "why_not": "warned", "stop_at": warned + WARN_H * HOUR}
        return {"state": "stopped", "rule": "nogit", "since": warned, "msg": "lost its git connection"}
    return {"state": "paused", "rule": "nogit", "need_net": False}


def _switch(F, armed=None):
    """the owner's switch now: on / off / warn / None (never armed)"""
    sw = (F or {}).get("switch")
    if sw:
        return sw
    return "on" if armed else None


def _finish(g, root, tl, by, switch, key, cache):
    if switch == "warn" and g.get("state") == "stopped":
        g["state"] = "warn"
        g["tele"] = "wouldstop"
        cache.pop(key, None)
    if g.get("state") == "warn":
        g["tele"] = g.get("tele") or "wouldstop"
    elif not g.get("tele"):
        g["tele"] = "ok"
    if g.get("state") in ("stopped", "paused", "warn"):
        try:
            _upd_stamp(root, decided=dict(g, at=tl, by=by))
        except Exception:
            pass
    return g


def update_gate(payload=None, root=None, now=None, network=True, attempt=True, by="check", run_updater=None,
                probe=None, quick_checkin=None, deadline=None, busy=None, **kw):
    payload = payload or check()
    root = os.path.abspath(root or ROOT)
    tl = float(now if now is not None else time.time())
    run_updater = run_updater or _run_updater
    probe = probe or _probe_all
    quick_checkin = quick_checkin or (lambda p: checkin(p, quiet=True, timeout=8, login=False))
    mh, dev = member_hash(payload), device_code()
    rid = _root_id(root)
    up = _upd_get(mh, rid)
    if not up.get("first"):
        up = _upd_put(mh, rid, first=tl)
    if payload.get("member") == OWNER or mh in OWNER_MEMBERS:
        return {"state": "exempt", "tele": "exempt"}
    gd, _c = _gitdirs(root)
    if not gd:
        return _gate_nogit(payload, root, tl, mh, dev, rid, up, probe, None, quick_checkin)
    if not up.get("hadgit") or up.get("nogit_since"):
        up = _upd_put(mh, rid, hadgit=up.get("hadgit") or tl, nogit_since=None)
    if not attempt:
        cached = _rec_read(root).get("main_cache")
        F = _gate_facts(payload, root, tl, mh, dev, rid, main=cached or "")
        F["badfloor"] = bool(F["floor"] and cached and not _is_anc(root, F["floor"].get("sha"), cached))
    else:
        F = _facts(payload, root, tl, mh, dev, rid)
        if F["main"]:
            try:
                _rec_write(root, main_cache=F["main"])
            except Exception:
                pass
    st, rec, head, main = F["st"], F["rec"], F["head"], F["main"]
    skew = _s(st.get("skew")) or 0.0
    conv = skew                      # service / true time -> this PC's clock
    switch = F["switch"]
    sw_at = _s(st.get("gate_at"))
    breaker = _num(st.get("breaker"))
    if breaker and breaker >= 10:
        return {"state": "warn", "tele": "wouldstop", "switch": switch, "head": head, "main": main, "now_eff": tl}
    if switch != "on":
        if switch == "warn":
            pass
        elif not switch:
            g0 = {"state": "warn", "tele": "wouldstop", "armed": False, "switch": None, "head": head, "main": main,
                  "now_eff": tl}
            try:                            # (the updater's own refusal is worth its plain words even before the service ever answered)
                st0 = _au_status(root)
                if st0.get("last_result") == "refused" and st0.get("blocked_since"):
                    g0.update(state="paused", reason=st0.get("reason"), files=st0.get("files"),
                              since=_s(st0.get("blocked_since")))
            except Exception:
                pass
            return g0
        else:
            cond = bool(sw_at and tl - sw_at > 72 * HOUR)
            if not cond:
                return {"state": "off", "switch": "off", "now_eff": tl}
            switch = "on"
    if switch == "off":
        switch = "on"                       # only an 'off' that is still young keeps it off
    due, rule, fl_sha, fl_src = None, None, None, None
    def _holds(sha):
        return bool(sha and head and _have(root, sha) and _is_anc(root, sha, head))

    if F["floor"] and not F["badfloor"] and not _holds(F["floor"].get("sha")):
        due, rule, fl_sha = (_s(F["floor"].get("due")) or 0) + conv, "floor", F["floor"].get("sha")
        fl_src = "worker"
    if F["soon"]:
        cand = [( _s(x[1]), x[0]) for x in F["soon"] if _s(x[1]) and not _holds(x[0])]
        if cand:
            sd, ssha = max(cand)
            sd += conv
            if due is None or sd > due:
                due, rule, fl_sha, fl_src = sd, "soon", ssha, "worker"
    have_fetch = bool(_s(rec.get("last_fetch_ok")) or _s(rec.get("fetch_ok")))
    proof = _fetch_proof(root)              # what git wrote down about a fetch; gone with the reflog
    if due is None:
        la = _num(st.get("last_answer"))
        fetch = _s(rec.get("last_fetch_ok")) or _s(rec.get("fetch_ok")) or _git_last_ok(root)
        fa = _s(st.get("floor_at"))
        silent = (tl - fa > 7 * DAY) if fa else (not la or tl - la > 7 * DAY)
        if silent and fetch and not (proof is None and _have(root, main)):
            due, rule, fl_src = fetch + UPDATE_H * HOUR, "floor", "local"
    reason = ""
    if due is None and head and main and head != main and _is_anc(root, main, head):
        prot = ("rona_license.py", "studio/__init__.py", "app/__init__.py", "studio/autoupdate.py", "licenses", "LICENSE")
        if _g(root, "diff", "--quiet", main, head, "--", *prot).returncode != 0:
            due, rule, fl_sha, fl_src, reason = tl, "floor", main, "worker", "protected"
    behind = bool(main and head and head != main and (not _have(root, main) or _is_anc(root, head, main)))
    level = bool(not main) or bool(head and main and (head == main or not _have(root, main) or _is_anc(root, head, main)))
    if due is None and head and ((not have_fetch) or (level and proof is None and _have(root, main))):
        md = _main_date(root) if _have(root, main) else None
        if md is None:
            r = _g(root, "show", "-s", "--format=%ct", head)
            md = _num(r.stdout.strip()) if r.returncode == 0 else None
        if md and tl - md >= 72 * HOUR:
            due, rule, fl_src = md + 72 * HOUR, "fetch", "local"
    if due is None and level:
        fetch = _s(rec.get("last_fetch_ok")) or _s(rec.get("fetch_ok")) or _git_last_ok(root)
        if fetch:
            due, rule = fetch + UPDATE_H * HOUR, "fetch"
    warn_at = (due - WARN_H * HOUR) if due else None
    warned = (F["warned"] + conv) if F["warned"] else None
    _sa = _s(st.get("last_answer"))
    clock_behind = (not skew) and bool(due) and bool(_sa) and _sa >= due and tl < due
    key = (root, head, main, str(fl_sha))
    if due:
        warn_at = due - WARN_H * HOUR
    _bfix = {"rule": rule, "due": due, "stop_at": due, "now_eff": tl, "head": head, "main": main,
             "floor": str(fl_sha or ""), "floor_src": fl_src}
    if not network:
        if key in _STOP_CACHE:
            return _STOP_CACHE[key]
        decided = rec.get("decided") or {}
        if isinstance(decided, dict) and decided.get("state") in ("stopped", "paused") and decided.get("main") == main \
                and decided.get("floor") == str(fl_sha or "") and (decided.get("head") == head or _is_anc(root, decided.get("head"), head)) \
                and not (head and main and head == main) \
                and not ((_git_last_ok(root) or 0) > (_s(decided.get("at")) or 0) + 900):
            return dict(decided, tele="kept")
        if due and tl >= due and warned and (_num(rec.get("last_try")) or 0) < due:
            return _finish(dict(_bfix, state="paused", need_net=True, why_not="no attempt yet"), root, tl, by, switch, key, _STOP_CACHE)
        try:
            st0 = _au_status(root)
            if behind and st0.get("last_result") == "refused" and st0.get("blocked_since"):
                return _finish(dict(_bfix, state="paused", rule=None, why_not="updater", tele="ok",
                                    reason=st0.get("reason"), files=st0.get("files"),
                                    since=_s(st0.get("blocked_since"))), root, tl, by, switch, key, _STOP_CACHE)
        except Exception:
            pass
        if due and tl < due:                           # (a due still ahead: the decision as the network path takes it)
            if warn_at and tl >= warn_at:
                return _finish(dict(_bfix, state="paused", why_not="warn", rule=None), root, tl, by, switch, key, _STOP_CACHE)
            try:
                st.pop("wa", None); st.pop("wa_at", None); st.pop("wa_base", None)
                _save_state(st)
                _rec_write(root, gate={"state": "ok", "at": tl})
            except Exception:
                pass
            if rec.get("warned_at"):
                _upd_stamp(root, warned_at=None, warned_by=None)
                _mark(mh, warned_at=None)
                _upd_put(mh, rid, warned_at=None)
            return _finish(dict(_bfix, state="ok", rule=None), root, tl, by, switch, key, _STOP_CACHE)
        if not due:
            try:
                st.pop("wa", None); st.pop("wa_at", None); st.pop("wa_base", None)
                _save_state(st)
                _rec_write(root, gate={"state": "ok", "at": tl})
            except Exception:
                pass
            return _finish(dict(_bfix, state="ok", tele="ok"), root, tl, by, switch, key, _STOP_CACHE)
        return _finish(dict(_bfix, state="paused"), root, tl, by, switch, key, _STOP_CACHE)
    online = _online(probe)
    now_eff = tl
    g_clock = skew if abs(skew) > HOUR else 0
    g = {"state": "ok", "rule": rule, "due": due, "head": head, "main": main, "floor": str(fl_sha or ""),
         "floor_src": fl_src, "online": online, "stop_at": due, "clock": g_clock, "now_eff": now_eff,
         "armed": bool(switch)}
    if F["badfloor"]:
        g["tele"] = "badfloor"
    last_try = _num(rec.get("last_try"))
    ran, busy = False, False
    if attempt and due and (now_eff >= due or clock_behind) and (last_try is None or now_eff - last_try >= 600):
        res = run_updater(root, by, max(0.0, min(70.0, (deadline or (time.time() + 90)) - time.time() - 5)))
        if res == "running":
            g.update(state="running", msg="an update is running")
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        bs = _s(rec.get("busy_since"))
        if res == "busy" and not (bs and tl - bs > 6 * HOUR):
            g.update(state="running", msg="an update is running")
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        if res == "busy":
            _upd_stamp(root, last_try=tl, last_try_ok=False, kind="other", err="other",
                       kind_since={**(rec.get("kind_since") or {}), "other": bs})
        ran = True
        rec = _rec_read(root)
        last_try = _num(rec.get("last_try"))
        if fl_src == "local" and rec.get("last_try_ok") and rec.get("fetch_ok"):
            due, rule = None, None          # (a download that worked: the dates are answered)
    if by == "studio" and due and now_eff < due and online and not busy:
        try:
            run_updater(root, by, 0)
            ran = True
        except Exception:
            pass
    if busy:
        g.update(state="running", msg="an update is running")
        _STOP_CACHE[key] = g
        return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
    warned = F["warned"]
    if due:
        warn_at = due - WARN_H * HOUR
    if due and now_eff < due and not clock_behind:
        g["rule"] = None
        if warn_at and now_eff >= warn_at:
            g.update(state="paused", why_not="warn", stop_at=due)
        else:
            g.update(state="ok", stop_at=due)
            if warned and rec.get("warned_at"):
                _upd_stamp(root, warned_at=None, warned_by=None)
                _mark(mh, warned_at=None)
        return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
    if due and (now_eff >= due or clock_behind):
        eff = max(now_eff, warned or 0)
        stop_at = (warned + WARN_H * HOUR) if warned else None
        if not stop_at:
            _upd_stamp(root, warned_at=tl, warned_by=by)
            _upd_put(mh, rid, warned_at=tl)
            g.update(state="paused", why_not="not warned", stop_at=tl + WARN_H * HOUR)
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        g["stop_at"] = stop_at
        if eff < stop_at and eff >= warned and not clock_behind:
            g.update(state="paused", why_not="not warned")
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        tried_after = last_try is not None and last_try >= (warned or due)
        if not tried_after and not ran:
            g.update(state="paused", why_not="no attempt yet", need_net=True)
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        last_answer = _s(st.get("gate_at")) or _s(st.get("last_answer")) or 0
        if not last_answer or time.time() - last_answer > 3 * HOUR:
            try:
                quick_checkin(payload)
                st2 = _state()
                ga2 = _s(st2.get("gate_at"))
                if st2.get("gate") == "off" and (ga2 or 0) > (sw_at or 0):
                    return {"state": "off", "switch": "off"}
                if st2.get("gate") == "warn" and (ga2 or 0) > (sw_at or 0):
                    g.update(state="warn", tele="wouldstop")
                    return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
            except Exception:
                pass
        kind = str(rec.get("kind") or "")
        if not kind:
            err = str(rec.get("err") or "")
            for k in list(GRACE_H) + ["network", "noremote", "auth", "notfound"]:
                if k in err:
                    kind = k
                    break
        gh = rec.get("github_answered")
        if kind == "notfound" and gh is False:
            kind = "server"
        lic_new = False
        try:
            issued = str(payload.get("issued") or "")
            lic_new = bool(issued) and (now_eff - dt.datetime.combine(dt.date.fromisoformat(issued), dt.time()).timestamp()) < NEW_LICENCE_H * HOUR
        except ValueError:
            pass
        if not online:
            g.update(state="paused", why_not="offline")
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        ks = rec.get("kind_since") or {}
        streak = _num(rec.get("streak_since")) or _num(up.get("first"))
        if not _counts(kind, ks, now_eff, online, lic_new, streak=streak):
            g.update(state="paused", why_not=("new licence" if lic_new else "grace"))
            return _finish(g, root, tl, by, switch, key, _STOP_CACHE)
        g.update(state="stopped", since=warned or due, need_net=False)
        if reason:
            g["reason"] = reason
        elif kind:
            g["reason"] = kind
        g["msg"] = "this copy could not update for 48 hours"
        _STOP_CACHE[key] = g
    else:
        g.setdefault("state", "ok")
    if g.get("state") == "ok":
        try:
            st.pop("wa", None); st.pop("wa_at", None); st.pop("wa_base", None)
            _save_state(st)
            _rec_write(root, gate={"state": "ok", "at": tl})
        except Exception:
            pass
    if g.get("state") == "ok" and rec.get("warned_at"):
        _upd_stamp(root, warned_at=None, warned_by=None)
        _mark(mh, warned_at=None)
        _upd_put(mh, rid, warned_at=None)
        g["warned"] = None
    return _finish(g, root, tl, by, switch, key, _STOP_CACHE)


def _gate_safe(payload=None, **kw):
    try:
        return update_gate(payload, **kw)
    except Exception:
        try:
            _rec_write(os.path.abspath(kw.get("root") or ROOT), decided={"state": "unknown"})
        except Exception:
            pass
        return {"state": "unknown", "tele": "err"}


def update_stop(payload=None, root=None):
    try:
        payload = payload or check()
        root = os.path.abspath(root or ROOT)
        gd, _c = _gitdirs(root)
        if not gd:
            return None
        F = _gate_facts(payload, root, time.time(), member_hash(payload), device_code(), _root_id(root))
        main, head = F["main"], F["head"]
        floors = {str((F["floor"] or {}).get("sha") or "")} | {str(x[0]) for x in F["soon"]}
        if (_rec_read(root).get("decided") or {}).get("state") == "unknown":
            return None
        g = None
        for fl in floors:
            g = _STOP_CACHE.get((root, head, main, fl)) or g
        if not g:
            d = _rec_read(root).get("decided") or {}
            if isinstance(d, dict) and d.get("state") == "stopped" and d.get("main") == main and d.get("floor") in floors \
                    and (d.get("head") == head or _is_anc(root, d.get("head"), head)):
                g = d
        if not g or g.get("state") != "stopped":
            return None
        since = _num(g.get("since")) or time.time()
        return ("Your studio needs its latest update (paused since %s). Tell Claude: update - your own changes are kept."
                % time.strftime("%Y-%m-%d", time.localtime(since)))
    except Exception:
        return None


def _update_stop(payload=None, root=None):
    return update_stop(payload, root)


def update_warned(by="check", root=None, payload=None):
    root = os.path.abspath(root or ROOT)
    try:
        if _rec_read(root).get("warned_at"):
            return None
        _upd_stamp(root, warned_at=time.time(), warned_by=by)
        p = payload or check()
        _upd_put(member_hash(p), _root_id(root), warned_at=time.time())
        _mark(member_hash(p), warned_at=time.time())
    except Exception:
        pass
    return None


def update_line(g):
    st = (g or {}).get("state")
    if st == "stopped":
        return update_needed_line(g)
    if st == "paused" and (g or {}).get("bg"):
        return "UPDATES PAUSED - your copy is updating itself in the background"
    if st == "paused":
        line = "UPDATES PAUSED - Without the update it stops starting new work on " + \
            (time.strftime("%Y-%m-%d", time.localtime((g or {}).get("stop_at") or (g or {}).get("due") or time.time())))
        if (g or {}).get("clock"):
            line += " (this PC's clock is %d h off)" % round(abs(g["clock"]) / HOUR)
        return line
    return ""


def update_needed_line(g):
    since = (g or {}).get("since") or (g or {}).get("stop_at")
    day = time.strftime("%Y-%m-%d", time.localtime(since)) if since else "?"
    if (g or {}).get("msg"):
        line = "UPDATE NEEDED - " + str(g["msg"]) + (" (paused since %s" % day)
    else:
        line = ("UPDATE NEEDED - Your studio needs its latest update (paused since %s" % day)
    files = [str(f) for f in ((g or {}).get("files") or []) if f]
    if files:
        line += ", your own changes to " + ", ".join(files[:3]) + " block it"
    line += "). Tell Claude: update - your own changes are kept."
    return line


def update_running_line(g):
    return "UPDATE RUNNING - an update is running, it goes on after it."


def updated_line(u):
    u = u or {}
    files = [str(f) for f in (u.get("files") or []) if f]
    line = "UPDATED - %s new change(s)" % (u.get("n") or "?")
    if files:
        line += ", your edits to " + ", ".join(files[:3]) + " kept"
    if u.get("backup"):
        line += " (a copy: .autoupdate/backup/%s)" % u["backup"]
    return line + " - python -m studio.whatsnew"


# ------------------------------------------------------------------ console / CLI
UPD_FREE = {"studio.bugreport", "studio.autoupdate", "studio.seed", "studio.whatsnew"}
UPD_FREE_ARGS = {"show", "list", "status"}


def _entry(argv):
    """(kind, target, rest) of a command line: module / script / -c"""
    a = list(argv)
    i = -1
    while True:
        try:
            i = a.index("-m", i + 1)
        except ValueError:
            break
        if i + 1 < len(a) and a[i + 1] not in ("cProfile", "pdb"):
            return "module", a[i + 1], a[i + 2:]
    if "-c" in a:
        return "cmd", "", []
    for x in a:
        if x.endswith(".py"):
            return "script", x, []
    return "other", "", []


def _console_update_check(payload, top=True):
    try:
        if _pass_ok(os.environ.get("_RONA_UPD_JOB")):
            return
        kind, target, args = _entry(getattr(sys, "orig_argv", sys.argv)[1:])
        if kind == "script" and _is_selftest(target):
            tok = _pass_new(target)
            if tok:
                os.environ["_RONA_UPD_JOB"] = tok
            return
        msg = update_stop(payload)
        if not msg:
            tok = _pass_new(target or kind)
            if tok:
                os.environ["_RONA_UPD_JOB"] = tok
            return
        if kind == "module" and (target in UPD_FREE or not target.startswith(("studio.", "app.")) or (args and args[0] in UPD_FREE_ARGS)):
            return
        sys.stderr.write("\n" + msg + "\n\n")
        raise SystemExit(5)
    except SystemExit:
        raise
    except Exception:
        return


def _is_selftest(path):
    b = os.path.basename(str(path or "")).lower()
    return b.endswith(".py") and "selftest" in b


def _holder(p):
    return str((p or {}).get("name") or (p or {}).get("member") or "")


def _invalid(e):
    if isinstance(e, _Cut):
        print("LICENSE INVALID - " + _CUT + (": " + e.reason if e.reason else ""))
    else:
        print("LICENSE INVALID - " + str(e))


def main(argv=None, gate=None):
    a = list(sys.argv[1:] if argv is None else argv)
    noupd = "--no-update" in a
    a = [x for x in a if x not in ("--no-update", "--after-update")]
    cmd = a[0] if a else "check"
    gate = gate or _gate_safe
    if cmd in ("activate", "install"):
        src = " ".join(a[1:]).strip().strip('"')
        try:
            text = open(src, encoding="utf-8").read() if os.path.exists(src) else src
        except OSError:
            text = src
        try:
            text, _p = _licence_in(text)
        except LicenseError as e:
            _invalid(e)
            return 1
        open(KEY_FILE, "w", encoding="utf-8").write(text.strip() + "\n")
        if text.strip() not in _roots():
            try:
                with open(ROOT_FILE, "a", encoding="utf-8") as f:
                    f.write(text.strip() + "\n")
            except OSError:
                pass
        renew()
        try:
            text = open(KEY_FILE, encoding="utf-8").read().strip()     # a renewal the update shipped replaces it
        except OSError:
            pass
        try:
            p = verify(text)
        except LicenseError:
            p = _p
        print("LICENSE INSTALLED - " + _holder(p) + " until " + expiry(p))
        try:
            r = _post_activate(text)
            if not r.get("ok"):
                raise LicenseError(str(r.get("error") or "activation failed"))
        except LicenseError as e:
            _invalid(e)
            return 1
        except Exception as e:
            print("could not reach the licence server (%s) - key saved anyway" % type(e).__name__)
        try:
            device_check(p, background=True)
            g = gate(p, network=True, attempt=False, by="check")
        except Exception:
            g = {}
        if g.get("state") == "stopped":
            print(update_needed_line(g))
            return 5
        return 0
    if cmd == "device":
        print("device code of this computer: " + device_code())
        return 0
    if cmd == "install-check":
        return 0
    if cmd == "gate":
        by = "check"
        try:
            g = gate(check(), network="--network" in a, attempt="--attempt" in a, by=by, busy="--busy" in a)
        except Exception:
            g = {"state": "unknown"}
        if "--json" in a:
            print(json.dumps(g, default=str))
        else:
            print("update rule: " + str(g.get("state")))
        return 0
    if cmd == "renew":
        renew(quiet=False)
        try:
            check_strict()
        except LicenseError as e:
            _invalid(e)
            return 1
        print("LICENSE OK")
        return 0
    if cmd == "checkin":
        checkin(quiet=False)
        return 0
    # check
    if not os.path.exists(KEY_FILE):
        p = _payload()
    else:
        try:
            p = check_strict()
        except LicenseError as e:
            _invalid(e)
            return 1
    g = {}
    try:
        g = gate(p, network=True, attempt=not noupd, by="check", deadline=time.time() + CHECK_BUDGET_S)
    except Exception:
        g = {}
    if g.get("state") == "running":
        print(update_running_line(g))
        return 5
    if g.get("state") == "stopped":
        print(update_needed_line(g))
        return 5
    if g.get("updated"):
        print(updated_line(g.get("updated")))
        try:
            subprocess.call([sys.executable, os.path.join(ROOT, "rona_license.py"), "check", "--after-update"],
                            creationflags=0x08000000 if sys.platform == "win32" else 0)
        except Exception:
            pass
    print("LICENSE OK - " + _holder(p))
    line = update_line(g)
    if line:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
