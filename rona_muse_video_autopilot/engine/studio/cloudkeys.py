# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The member's own Cloud render keys (RunPod, Vast.ai) - pasted by the MEMBER (the page's "Cloud render keys" box, or a line in .env);
Claude never sees, prints, asks for or logs one.

  RUNPOD_API_KEY=...    the member's RunPod key (best: Restricted - GraphQL API = Read/Write, REST API = Pods Read/Write: RunPod
                        checks pod creation against the GraphQL right, the price list and the balance read it -
                        studio/cloudsetup.py RIGHTS, the setup guide; that right lets the key manage the member's whole RunPod
                        account, not only the studio's pods: kept secret, deleted on RunPod's API Keys tab once unused)
  VAST_API_KEY=...      the member's Vast.ai key (best: a key with instance_read, instance_write and misc only) - no run uses it
                        while Vast.ai is locked (studio/cloud.py provider_open, until its own real test); the page saves none then

Read like every .env setting (studio.netproxy's rule: the LAST .env line wins, else the environment; setup's "your_..." placeholder
is no key). Written like the Gemini keys (studio/gemkeys.py _env_set: an owner-only temp file + os.replace, every other line byte for
byte, under studio.netproxy's .env lock).

WHERE A KEY MAY GO: only the Authorization header of a request to its own provider (studio/cloudprov). Never a URL, a command line,
a child process's environment (child_env takes both names out of every ssh / sftp / ffmpeg / npx child), the box (the box deletes
itself with the BOX-SCOPED key the provider injects), run.json / state.json, a log, a bug report or an add-on. Shown only as
mask() (first 4 ... last 4). scrub(text) hides every saved value BY VALUE (also URL-quoted and base64) - it runs next to every
gemkeys.scrub: studio/bugreport.py, studio/addons.py (the add-on scan), app/jobs.py log(), app/status.py, and every line
studio/cloud.py prints or writes.
Tests point ENV_FILE elsewhere with RONA_CLOUDKEYS_ENV (tools/cloud_export_selftest.py)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, contextlib, os, re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.environ.get("RONA_CLOUDKEYS_ENV") or os.path.join(ROOT, ".env")
NAMES = {"runpod": "RUNPOD_API_KEY", "vast": "VAST_API_KEY"}
LABEL = {"runpod": "RunPod", "vast": "Vast.ai"}
FORMAT = re.compile(r"^[A-Za-z0-9_.:+/=-]{16,200}$")              # what the page accepts as a key's shape (both providers)
BOM = b"\xef\xbb\xbf"


def _lines():
    try:
        with open(ENV_FILE, "rb") as f:
            return f.read().splitlines()
    except OSError:
        return []


def _value(line):
    v = line.split(b"=", 1)[1].strip().decode("utf-8", "replace")
    if v[:1] in ("'", '"'):
        return v[1:].split(v[0], 1)[0].strip()
    return re.split(r"\s+#", v, 1)[0].strip()


def _raw(name):
    """(value, from the environment?) - the LAST .env line of that name wins (an empty line too: a removed key never comes back from
    an old copy in os.environ), setup's 'your_...' placeholder reads as no line"""
    pat = re.compile(rb"\s*(?:\xef\xbb\xbf)?\s*(?:export\s+)?" + re.escape(name.encode()) + rb"\s*=")
    hits = [_value(l) for l in _lines() if pat.match(l)]
    if hits and "your_" not in hits[-1].lower():
        return hits[-1], False
    return _env(name), True


_HELD = {}                                       # the keys hold_environ() took out of os.environ (still read by get())


def _env(name):
    return (os.environ.get(name) or _HELD.get(name) or "").strip()


def hold_environ():
    """a cloud run takes both key names OUT of its own os.environ (kept here, still read by get()): every child it starts -
    ffmpeg in the join, the sound pass, app.status, ssh - then inherits no key, also the ones that do not go through child_env()"""
    for n in NAMES.values():
        v = os.environ.pop(n, None)
        if v:
            _HELD[n] = v


def _real(v):
    return bool(v) and "your_" not in v.lower() and len(v) >= 16 and " " not in v


def get(provider):
    """the member's key for that provider, '' when none - for studio.cloudprov ONLY (it goes in one header and nowhere else)"""
    name = NAMES.get(provider)
    if not name:
        return ""
    v, _ = _raw(name)
    return v if _real(v) else ""


def mask(v):
    """rpa_...x7Qk - the first 4 and the last 4 characters: the only form a key is ever shown in"""
    v = str(v or "")
    return f"{v[:4]}...{v[-4:]}" if len(v) >= 12 else "..."


def fingerprint(provider):
    """a one-way fingerprint of the saved key (salted SHA-256, 16 hex) - tells one saved key from another (the setup guide's mark
    of a key RunPod refused a pod, studio/cloudsetup.py) and can never be turned back into the key; '' when none is saved"""
    import hashlib
    v = get(provider)
    return hashlib.sha256(b"ronacloud-key-fingerprint\0" + v.encode("utf-8")).hexdigest()[:16] if v else ""


def keys():
    """[{provider, label, name, set, mask, env}] - never a value"""
    out = []
    for p, name in NAMES.items():
        v, env = _raw(name)
        out.append({"provider": p, "label": LABEL[p], "name": name, "set": _real(v), "mask": mask(v) if _real(v) else "",
                    "env": bool(env and _real(v))})
    return out


def any_set():
    return any(k["set"] for k in keys())


def _values():
    vals = set()
    for name in NAMES.values():
        for v in [_raw(name)[0]] + [_value(l) for l in _lines() if re.match(rb"\s*(?:export\s+)?" + re.escape(name.encode()) + rb"\s*=", l)]:
            if v and len(v) >= 8 and "your_" not in v.lower():
                vals.add(v)
    return sorted(vals, key=len, reverse=True)


def scrub(text):
    """text with every saved cloud key value replaced by [key hidden] - by VALUE, also URL-quoted, base64 (a provider's error page
    or an Authorization header dumped in a traceback) and inside "Bearer ...". Never raises."""
    t = str(text if text is not None else "")
    try:
        for v in _values():
            forms = {v, quote(v, safe=""), base64.b64encode(v.encode()).decode().rstrip("="),
                     base64.b64encode(f"Bearer {v}".encode()).decode().rstrip("="),
                     base64.urlsafe_b64encode(v.encode()).decode().rstrip("=")}
            for s in sorted(forms, key=len, reverse=True):
                if s and s in t:
                    t = t.replace(s, "[key hidden]")
    except Exception:                                                   # noqa: BLE001 - a scrubber never breaks a log line
        pass
    return t


def child_env(env=None):
    """a copy of the environment WITHOUT the cloud keys (every ssh / sftp / ffmpeg / npx / python child of a cloud run)"""
    e = dict(os.environ if env is None else env)
    for n in NAMES.values():
        e.pop(n, None)
    return e


def run_env(env=None):
    """the environment of a cloud RUN process the studio itself starts (app/cloudexport_api.py): child_env() + the keys that live ONLY
    in the environment (a Windows user variable, no .env line: the page shows them with the 'env' badge and quotes with them). The
    studio's own hold_environ() took them out of os.environ, so child_env() alone would start a run that has no key and refuses -
    the run needs them like a console run inherits them. A .env key is never added (the run reads .env itself), so _raw()'s rule
    (the last .env line wins, an empty 'removed' line too) is unchanged. The run's own import of this module holds them again
    before any ssh / ffmpeg / sound-pass child of the run starts."""
    e = child_env(env)
    for name in NAMES.values():
        v, from_env = _raw(name)
        if from_env and _real(v):
            e[name] = v
    return e


def summary():
    """a counts-only line for bug reports: 'runpod yes, vast no' - never a key"""
    return ", ".join(f"{k['provider']} {'yes' if k['set'] else 'no'}" for k in keys())


# ------------------------------------------------------------------ .env writes (the page's box; never Claude)
class KeyRefused(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _env_write(data):
    """an owner-only temp file + os.replace, never the old .env's mode copied back onto it (security report 1, M-03): on macOS /
    Linux .env ends owner-only (0600), on Windows the folder's ACL decides"""
    tmp = f"{ENV_FILE}.ck{os.getpid()}.tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            f.write(data)
        try:
            os.replace(tmp, ENV_FILE)
        except OSError:                                             # Windows holds .env open: write it in place
            with open(ENV_FILE, "wb") as f:
                f.write(data)
        if os.name != "nt":
            with contextlib.suppress(OSError):
                os.chmod(ENV_FILE, 0o600)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)                                          # the temp file held a key: it never stays


def _env_set(name, value):
    """that name's LAST line = value (earlier lines of the name go), else appended in the file's own line ending; every other line
    byte for byte. Under studio.netproxy's .env lock (every .env edit of the studio takes it)."""
    try:
        from studio import netproxy as NP
        lock = NP._LOCK
    except Exception:                                                   # noqa: BLE001
        lock = contextlib.nullcontext()
    rx = re.compile(rb"(\s*(?:export\s+)?)(" + re.escape(name.encode()) + rb")\s*=")
    with lock:
        try:
            with open(ENV_FILE, "rb") as fh:
                data = fh.read()
        except FileNotFoundError:
            data = b""
        lines, nl = data.splitlines(keepends=True), (b"\r\n" if b"\r\n" in data else b"\n")
        hits = []
        for i, l in enumerate(lines):
            body = l[len(BOM):] if i == 0 and l.startswith(BOM) else l
            m = rx.match(body)
            if m:
                hits.append((i, m.group(1)))
        new = f"{name}={value or ''}".encode("utf-8")
        if hits:
            i, pre = hits[-1]
            body = lines[i]
            bom = BOM if i == 0 and body.startswith(BOM) else b""
            ending = body[len(body.rstrip(b"\r\n")):] or (nl if i < len(lines) - 1 else b"")
            lines[i] = bom + pre.lstrip(b"\r\n") + new + ending
            for j, _ in reversed(hits[:-1]):
                del lines[j]
        else:
            if lines and not lines[-1].endswith((b"\n", b"\r")):
                lines[-1] += nl
            lines.append(new + nl)
        _env_write(b"".join(lines))


def save(provider, value):
    """the member pasted a key on the page -> written to .env (never anywhere else). KeyRefused code: provider | bad"""
    if provider not in NAMES:
        raise KeyRefused("provider")
    v = str(value or "").strip().strip('"').strip("'").strip()
    if v.lower().startswith("bearer "):
        v = v[7:].strip()
    if not FORMAT.match(v):
        raise KeyRefused("bad")
    _env_set(NAMES[provider], v)
    return mask(v)


def clear(provider):
    if provider not in NAMES:
        raise KeyRefused("provider")
    _env_set(NAMES[provider], "")


hold_environ()                                   # at import: the studio's own process (and so every child it starts) never carries a key
