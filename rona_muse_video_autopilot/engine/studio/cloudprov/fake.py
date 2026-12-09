# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The FAKE Cloud render provider (RONA_CLOUD_FAKE=1) - the selftests' rented box, with no network and no money.

A "box" is a folder (RONA_CLOUD_FAKE_DIR/boxes/<id>/work) where the REAL box agent (cloudbox/ronabox.py) runs as local processes
(boot -> watchdog + render queue), its renderer swapped for an ffmpeg test pattern of exactly the part's frame count
(BOX_FAKE_RENDER=1). Files move through cloudssh.LocalTransport (the same API as the ssh / sftp one). The box deletes itself
through a stub of the provider's DELETE endpoint on 127.0.0.1 (RONA_CLOUD_FAKE_API, or one started in this process) with a
BOX-scoped token, as a real box does with its provider's box-scoped key (Vast.ai: REST DELETE; RunPod: GraphQL mutation
podTerminate with the pod-scoped key - tools/cloud_export_selftest.py K checks that path with urllib stubbed) - the stub kills the
box's processes like a provider tearing a container down.

registry.json (under a lock: the run, the page's API process, the sweep and the box's own delete all write it):
  boxes {id: {label, state, created, destroyed, by: pc | box, usd_h, gpu, work, token, pid, boot_fault}}, calls [{op, id, at}]
faults.json (the tests plant them; each list / count is used up in order):
  create  ["400" | "402" | "401" | "429" | "500" | "500_created" | "500_noinst" | "403_rights" | "timeout_created" | "kbi_created"
           | null, ...]   one per create call ("kbi_created": the box is made, then a Ctrl+C lands while the call is still in
                          flight; "500_noinst": RunPod's "no machine fits right now" - REST v1's 500 "There are no instances
                          currently available", REST v2's 400 "could not be placed" - nothing made, NoCapacity taken through
                          runpod.no_free, as studio/cloudprov/runpod.py raises it; "403_rights": its 403 for a key without
                          GraphQL API = Read/Write - BadKey RIGHTS_403, status 403)
  boot    ["stuck" | "error" | "exited" | "nonvenc" | "selfkill_fail" | "nossh" | null, ...]       one per created box
  destroy_fail  n         the next n destroy calls raise ProviderDown
  get_fail      n         the next n get calls raise ProviderDown (the provider's API blips while the box itself answers)
  net_usd_gb    x         every offer's network price, both ways ($ per GB - Vast's inet_up / inet_down)
  box     {...}           copied into the box's faults.json (ronabox: gpu_fail / render_fail / wrong_frames / hang per part)
  transport {...}         cloudssh.LocalTransport's faults (put_drop / put_full / get_drop / get_bad / ...)
  prices  {gpu: usd_h}    the next offers() answers these prices (the re-quote guard)
  market  [{gid, name, usd, vcpu, ram, size, pod_vcpu, pod_ram}]   the GPU cards instead of MARKET (_market: size "floor" = an
                          offer with only the create's floor, RunPod's shape; pod_vcpu / pod_ram = what the pod's record says)
  wide    {gid: stock} | "down"   the 16+ vCPU line (wide_offers: the RTX 3090 / L40S made with the 16 / 64 floor)
  check   ["401" | "down" | null, ...]   one per check() call (the key refused / the provider not answering)
  cpu_prices / cpu_avail / cpu_source / cpu_offers / bill_usd_h   the processor-only box (LOCKED): see CPU_MARKET below
  host    {affinity, cpu.max, cfs_quota_us, cfs_period_us, memory.max, environ {K: V}, cpuinfo}   every new box's own "/sys" and
                          "/proc" (planted under its WORK/host/ - cloudbox/ronabox.py host_share reads them there on a fake box): its
                          real CPU share as a RunPod pod would show it (2026-11-23)
  balance ["401" | "down" | "rate" | "missing" | null, ...]   one per balance() call
balance() otherwise answers RONA_CLOUD_FAKE_BALANCE (USD, default 10.0; "none" = the field missing) - the setup guide's tests;
  for "vast" always None and no fault used (the real Vast.balance() shows none and makes no call)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, secrets, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from studio.cloudprov import (CPU_SIZES, MIN_RAM_GB, MIN_VCPU, PREFIX, WIDE_CARDS, WIDE_RAM_GB, WIDE_TAG, WIDE_VCPU, BadKey, Box,
                              NoCapacity, NoMoney, Offer, Provider, ProviderDown, RateLimited, nvenc_card)
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = _yo.path.dirname(_yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))
RONABOX = os.path.join(ROOT, "cloudbox", "ronabox.py")
# the fake market: the A100 must never come out of offers() (no NVENC), the others are real Secure Cloud prices of 2026-11
MARKET = [("NVIDIA RTX A5000", "RTX A5000", 0.27, 9, 24), ("NVIDIA RTX A4500", "RTX A4500", 0.28, 12, 31), ("NVIDIA GeForce RTX 3090", "RTX 3090", 0.50, 16, 64),
          ("NVIDIA A100 80GB PCIe", "A100 PCIe", 1.19, 16, 117), ("NVIDIA GeForce RTX 4090", "RTX 4090", 0.69, 16, 61)]
# the processor-only boxes (LOCKED - studio/cloud.py cpu_open): RunPod's REST catalog in its own shape (GET /v2/catalog/cpus - read
# through runpod.catalog_offers, the real parser), general purpose at 2..32 (gen 3) and 2..64 (gen 5) vCPU; the compute-optimised
# flavor, 8 vCPU and 64 vCPU must never come out (cloudprov.CPU_SIZES). Faults: "cpu_prices" {flavor: usd a vCPU-hour},
# "cpu_avail" {"<flavor>-<n>": "NONE" ...}, "cpu_source": "ceiling" (RunPod showed no price: runpod.ceiling_offers),
# "cpu_offers": "down" (ProviderDown), "bill_usd_h" [x, ...] (one per created box: its REAL rate - get()'s usd_h, RunPod's "cost";
# "none" = RunPod shows the pod no rate at all)
CPU_MARKET = [("cpu3g", "General Purpose", "Gen 3", 2, 32, 4.0, 0.04), ("cpu5g", "General Purpose", "Gen 5", 2, 64, 4.0, 0.046),
              ("cpu3c", "Compute-Optimized", "Gen 3", 2, 32, 2.0, 0.03)]


BOX_SIZE_ENV = ("BOX_VCPU", "BOX_RAM_GB", "BOX_PART_TIMEOUT_S", "BOX_KIND")   # the create's env names a fake box takes over


def _market():
    """the fake GPU market as rows {gid, name, usd, vcpu, ram, size, pod_vcpu, pod_ram}: the "market" fault (a test's own cards -
    size "floor" = an offer that knows only the create's floor, as a RunPod price list without minVcpu / minMemory: the pod's
    record says its real size, pod_vcpu / pod_ram), else MARKET (each card's own size in its offer, as a price list that states
    it - RunPod's minVcpu / minMemory)"""
    rows = faults().get("market")
    if not isinstance(rows, list):
        rows = [{"gid": g, "name": n, "usd": u, "vcpu": c, "ram": r} for g, n, u, c, r in MARKET]
    return [r for r in rows if isinstance(r, dict) and r.get("gid")]


def _pod_size(offer):
    """what a fake GPU pod's record says of its size (RunPod's gpu.vcpuCount / memory): its market row's pod_vcpu / pod_ram, else
    its vcpu / ram; a 16+ vCPU box (wide) never under that floor - {} for a card the market does not have"""
    m = next((m for m in _market() if m["gid"] == (offer or {}).get("gpu_id")), None)
    if not m:
        return {}
    v, r = m.get("pod_vcpu") or m.get("vcpu"), m.get("pod_ram") or m.get("ram")
    if (offer or {}).get("wide"):
        v, r = max(WIDE_VCPU, int(v or 0)), max(WIDE_RAM_GB, float(r or 0))
    return {"vcpu": v, "ram": r}
# the "host" fault's files, where a box's agent reads them (cloudbox/ronabox.py: /sys/fs/cgroup/..., /proc/...) under WORK/host/
HOST_FILES = {"affinity": "affinity", "cpu.max": "sys/fs/cgroup/cpu.max", "cfs_quota_us": "sys/fs/cgroup/cpu/cpu.cfs_quota_us",
              "cfs_period_us": "sys/fs/cgroup/cpu/cpu.cfs_period_us", "memory.max": "sys/fs/cgroup/memory.max",
              "cpuinfo": "proc/cpuinfo"}


def plant_host(work, host):
    """a fake box's own /sys + /proc (the "host" fault): every file under WORK/host/, /proc/1/environ NUL-separated as Linux writes
    it (a test's planted key there must never reach the PC - only its RUNPOD_CPU_COUNT may)"""
    if not isinstance(host, dict):
        return
    for k, rel in HOST_FILES.items():
        if host.get(k) is not None:
            p = os.path.join(work, "host", *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(str(host[k]) + "\n")
    if isinstance(host.get("environ"), dict):
        p = os.path.join(work, "host", "proc", "1", "environ")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b"".join(f"{k}={v}".encode() + b"\0" for k, v in host["environ"].items()))


_LAUNCH = "\n".join([
    "import os, subprocess, sys",
    "log, work, exe, box = sys.argv[1:5]",
    # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP - never DETACHED_PROCESS: a box with no console gave every program it starts (its
    # watchdog, the venv's python launcher) a NEW visible console - a stream of terminal pop-ups during the selftest (app/open.py's rule)
    "kw = {'creationflags': 0x08000000 | 0x00000200} if os.name == 'nt' else {'start_new_session': True}",
    "fh = open(log, 'ab')",
    "p = subprocess.Popen([exe, '-I', box, 'boot'], cwd=work, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, **kw)",
    "print(p.pid)"])


def fdir():
    d = os.environ.get("RONA_CLOUD_FAKE_DIR") or os.path.join(tempfile.gettempdir(), "rona_cloud_fake")
    os.makedirs(d, exist_ok=True)
    return d


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _put(p, d):
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    for i in range(40):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.02 * (i + 1))
    os.replace(tmp, p)


class _Lock:
    """a cross-process lock file (O_EXCL); a lock older than 10 s is a dead holder's"""
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        for _ in range(1000):
            try:
                os.close(excl_open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:                    # (also Windows' delete-pending lock file: held - 2026-11-14 faults.lock)
                try:
                    if time.time() - os.path.getmtime(self.path) > 10:
                        os.remove(self.path)
                        continue
                except OSError:
                    pass
                time.sleep(0.01)
        return self

    def __exit__(self, *a):
        try:
            os.remove(self.path)
        except OSError:
            pass


def reg_edit(fn):
    """fn(registry) under the lock -> its return value (the registry is written back)"""
    d = fdir()
    with _Lock(os.path.join(d, "registry.lock")):
        r = _j(os.path.join(d, "registry.json"), {}) or {}
        r.setdefault("boxes", {})
        r.setdefault("calls", [])
        out = fn(r)
        _put(os.path.join(d, "registry.json"), r)
        return out


def registry():
    return _j(os.path.join(fdir(), "registry.json"), {}) or {"boxes": {}, "calls": []}


def fault_take(path, default=None):
    """the next planted fault at a dotted path ("create", "boot", "destroy_fail", "transport.put_drop") - a list is popped, a count
    counted down, a dict / value returned as it is"""
    d = fdir()
    with _Lock(os.path.join(d, "faults.lock")):
        f = _j(os.path.join(d, "faults.json"), {}) or {}
        keys = path.split(".")
        cur = f
        for k in keys[:-1]:
            cur = cur.get(k) if isinstance(cur, dict) else None
            if cur is None:
                return default
        v = cur.get(keys[-1]) if isinstance(cur, dict) else None
        if isinstance(v, list):
            if not v:
                return default
            x = v.pop(0)
            _put(os.path.join(d, "faults.json"), f)
            return x if x is not None else default
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if v <= 0:
                return default
            cur[keys[-1]] = v - 1
            _put(os.path.join(d, "faults.json"), f)
            return True
        return v if v is not None else default


def rmtree(d):
    """a fake box's folder away - its blobs are read-only (Windows refuses to delete those until they are made writable)"""
    for root, dirs, files in os.walk(d):
        for f in files:
            try:
                os.chmod(os.path.join(root, f), 0o666)
            except OSError:
                pass
    shutil.rmtree(d, ignore_errors=True)


def faults():
    return _j(os.path.join(fdir(), "faults.json"), {}) or {}


def kill_box_procs(b):
    """what a provider does to a deleted container: every process of that box goes"""
    work = b.get("work") or ""
    pids = _j(os.path.join(work, "pids.json"), {}) or {}
    for pid in [b.get("pid"), pids.get("watchdog"), pids.get("boot")] + list(pids.get("render") or []):
        if not pid:
            continue
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(int(pid))], capture_output=True)
            else:
                os.kill(int(pid), 9)
        except (OSError, ValueError):
            pass


def _destroy(bid, by):
    def fn(r):
        b = r["boxes"].get(bid)
        r["calls"].append({"op": f"destroy:{by}", "id": bid, "at": time.time()})
        if not b or b.get("state") == "gone":
            return None
        b.update(state="gone", destroyed=time.time(), by=by)
        return dict(b)
    b = reg_edit(fn)
    if b:
        threading.Thread(target=kill_box_procs, args=(b,), daemon=True).start()
    return b


# ------------------------------------------------------------------ the stub of the provider's DELETE endpoint (the box calls it)
class _Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _box(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "box":
            return None, None
        bid = parts[1]
        b = registry()["boxes"].get(bid)
        auth = self.headers.get("Authorization") or ""
        with open(os.path.join(fdir(), "stub_seen.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"method": self.command, "id": bid, "auth": auth, "at": time.time()}) + "\n")
        return bid, (b if b and auth == f"Bearer {b.get('token')}" else ("bad" if b else None))

    def _send(self, code, body=b"{}"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:                                     # the box went away mid-answer (its own delete landed)
            pass

    def do_GET(self):
        bid, b = self._box()
        if b == "bad":
            return self._send(401)
        if not b or b.get("state") == "gone":
            return self._send(404)
        self._send(200, json.dumps({"id": bid, "state": b.get("state")}).encode())

    def do_DELETE(self):
        bid, b = self._box()
        if fault_take("stub_refuse"):
            return self._send(500)
        if b == "bad":
            return self._send(401)
        if not b:
            return self._send(404)
        self._send(200)
        threading.Timer(0.2, _destroy, args=(bid, "box")).start()


_STUB = {}


def serve():
    """start a stub DELETE endpoint on 127.0.0.1 in this process -> (server, base url)"""
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def api_base():
    b = os.environ.get("RONA_CLOUD_FAKE_API")
    if b:
        return b
    if "base" not in _STUB:
        _STUB["srv"], _STUB["base"] = serve()
    return _STUB["base"]


# ------------------------------------------------------------------ the provider
class FakeProvider(Provider):
    label = "Fake"

    def __init__(self, name="runpod", key="fake"):
        super().__init__(key)
        self.name = name

    def check(self):
        c = fault_take("check")
        if c == "401":
            raise BadKey("Fake refused the key (HTTP 401) - echo: " + str(os.environ.get("RONA_CLOUD_FAKE_ECHO") or ""))
        if c == "down":
            raise ProviderDown("Fake did not answer (ConnectionError)")

    def balance(self):
        if self.name == "vast":                      # as the real Vast class (studio/cloudprov/vast.py): not shown, no call
            return None
        b = fault_take("balance")
        if b == "401":
            raise BadKey("Fake did not show the balance to this key (HTTP 401) - echo: " + str(os.environ.get("RONA_CLOUD_FAKE_ECHO") or ""))
        if b == "down":
            raise ProviderDown("Fake did not answer (ConnectionError)")
        if b == "rate":
            raise RateLimited("Fake: too many requests - wait 10 s", retry_after=10.0)
        v = str(os.environ.get("RONA_CLOUD_FAKE_BALANCE") or "10.0").strip().lower()
        if b == "missing" or v in ("none", "null", ""):
            return None
        try:
            return float(v)
        except ValueError:
            return None

    def offers(self, need):
        prices = faults().get("prices") or {}
        net = float(faults().get("net_usd_gb") or 0)
        disk = int(need.get("disk_gb") or 40)
        out = []
        for m in _market():
            gid, name = m["gid"], m.get("name") or m["gid"]
            if not nvenc_card(gid):
                continue
            floor = m.get("size") == "floor"               # (RunPod's own shape: the create's floor, never the card's size)
            out.append(Offer(id=f"{self.name}:{gid}", provider=self.name, gpu=name, gpu_id=gid,
                             vcpu=MIN_VCPU if floor else m["vcpu"], ram_gb=MIN_RAM_GB if floor else m["ram"], min_vcpu=MIN_VCPU,
                             min_ram_gb=MIN_RAM_GB, size="floor" if floor else "offer", usd_h=float(prices.get(name, m["usd"])),
                             disk_usd_h=disk * 0.10 / 730, inet_up_usd_gb=net, inet_down_usd_gb=net, stock="High", disk_gb=disk))
        return sorted(out, key=lambda o: o["usd_h"])

    def wide_offers(self, need):
        """the fake 16+ vCPU line (video-time item 11) in RunPod's shape (runpod.wide_offers: the card's price, the floor 16 / 64 in
        the offer, size "floor", wide) - only while a test plants "wide": {gid: stock} (a card at "none" or missing: not free; "down"
        = ProviderDown); every call counted (op "wide_offers")"""
        reg_edit(lambda r: r["calls"].append({"op": "wide_offers", "id": None, "at": time.time()}))
        f = faults()
        w = f.get("wide")
        if w == "down":
            raise ProviderDown("Fake did not answer (ConnectionError)")
        if not isinstance(w, dict) or self.name != "runpod":   # (Vast.ai has no such line: the base Provider's [])
            return []
        prices, disk = f.get("prices") or {}, int(need.get("disk_gb") or 40)
        out = []
        for m in _market():
            gid, name = m["gid"], m.get("name") or m["gid"]
            stock = str(w.get(gid) or "")
            if gid not in WIDE_CARDS or not nvenc_card(gid) or not stock or stock.lower() == "none":
                continue
            out.append(Offer(id=f"{self.name}:{gid}{WIDE_TAG}", provider=self.name, gpu=f"{name} ({WIDE_VCPU}+ vCPU)", gpu_id=gid,
                             vcpu=WIDE_VCPU, ram_gb=WIDE_RAM_GB, min_vcpu=WIDE_VCPU, min_ram_gb=WIDE_RAM_GB, size="floor", wide=True,
                             usd_h=float(prices.get(name, m["usd"])), disk_usd_h=disk * 0.10 / 730, inet_up_usd_gb=0.0,
                             inet_down_usd_gb=0.0, stock=stock, disk_gb=disk))
        return sorted(out, key=lambda o: o["usd_h"])

    def cpu_offers(self, need, sizes=None):
        """the fake CPU catalog through the REAL parser (runpod.catalog_offers / ceiling_offers) - every call counted in the registry
        (op "cpu_offers": a LOCKED studio must never make one)"""
        from studio.cloudprov import runpod as RPD
        reg_edit(lambda r: r["calls"].append({"op": "cpu_offers", "id": None, "at": time.time()}))
        f = faults()
        if f.get("cpu_offers") == "down":
            raise ProviderDown("Fake did not answer (ConnectionError)")
        disk = int(need.get("disk_gb") or 40)
        if f.get("cpu_source") == "ceiling":
            return sorted(RPD.ceiling_offers(disk, sizes or CPU_SIZES), key=lambda o: o["usd_h"])
        prices, avail = f.get("cpu_prices") or {}, f.get("cpu_avail") or {}
        out = []
        for n in (8, 16, 32, 64):                          # (8 and 64 asked too: the real parser must drop them)
            cat = {"cpus": [{"id": fid, "name": name, "group": grp, "vcpu": {"min": lo, "max": hi}, "ramGbPerVcpu": per,
                             "price": {"securePerVcpu": float(prices.get(fid, usd)), "serverlessPerVcpu": usd},
                             "availability": avail.get(f"{fid}-{n}", "HIGH")}
                            for fid, name, grp, lo, hi, per, usd in CPU_MARKET]}
            out += RPD.catalog_offers(cat, n, disk, sizes or CPU_SIZES)
        return sorted(out, key=lambda o: o["usd_h"])

    def create(self, offer, spec):
        f = fault_take("create")
        if f == "402":
            raise NoMoney("Fake: not enough balance on the account (HTTP 402)")
        if f == "401":
            raise BadKey("Fake refused the key (HTTP 401)")
        if f == "429":
            raise RateLimited("Fake: too many requests", retry_after=0.05)
        if f == "500":
            raise ProviderDown("Fake had a server error (HTTP 500)")
        if f == "400":
            raise NoCapacity("Fake refused (HTTP 400): no instances available", status=400)
        if f == "500_noinst":                              # RunPod's own "no machine fits right now" (2026-11-14): the real line
            from studio.cloudprov import runpod as RPD
            raise RPD.no_free(offer, 500)
        if f == "403_rights":                              # RunPod's 403 for a key without GraphQL API = Read/Write (2026-11-14)
            from studio.cloudprov import runpod as RPD
            raise BadKey(RPD.RIGHTS_403, status=403)
        boot = fault_take("boot")
        env = dict(spec.get("env") or {})
        from studio.cloudprov import offer_kind
        from studio.cloudprov import runpod as RPD
        kind = offer_kind(offer)
        # the body the REAL RunPod class would send for it (no call: create_body only) - kept without its env (the run's host key)
        body = {k: v for k, v in RPD.RunPod("x").create_body(offer, spec).items() if k != "env"}
        bill = fault_take("bill_usd_h")                      # (the box's REAL rate, RunPod's "cost" - the CPU price-ceiling tests)
        def reserve(r):                                     # the id is taken under the lock (two runs never share one)
            i = f"fk{len(r['boxes']) + 1}"
            r["boxes"][i] = {"id": i, "label": spec["label"], "state": "starting", "created": time.time(), "work": "", "usd_h": 0}
            return i
        bid = reg_edit(reserve)
        work = os.path.join(fdir(), "boxes", bid, "work")
        rmtree(os.path.dirname(work))                       # a new box starts with an empty disk (never an old box's files)
        os.makedirs(work, exist_ok=True)
        token = secrets.token_hex(16)
        box_faults = faults().get("box") or {}
        if box_faults:
            _put(os.path.join(work, "faults.json"), box_faults)
        plant_host(work, faults().get("host"))             # (its real CPU share, as a RunPod pod would show it)
        pod = _pod_size(offer) if kind != "cpu" else {}    # (what its record says of its size: RunPod's gpu.vcpuCount / memory)

        def add(r):
            r["boxes"][bid] = {"id": bid, "label": spec["label"], "state": "starting", "created": time.time(), "destroyed": None,
                               "by": None, "usd_h": float(bill) if isinstance(bill, (int, float)) and not isinstance(bill, bool)
                               else None if bill == "none" else offer["usd_h"], "gpu": offer["gpu"],
                               "work": work, "token": token, "pid": None, "boot_fault": boot, "disk_gb": spec.get("disk_gb"),
                               "env_names": sorted(env), "image": spec.get("image"), "volume": 0, "stops": 0, "kind": kind,
                               "body": body, "env_box": {k: env[k] for k in BOX_SIZE_ENV if k in env},
                               "pod_vcpu": pod.get("vcpu"), "pod_ram": pod.get("ram")}
            r["calls"].append({"op": "create", "id": bid, "at": time.time()})
        reg_edit(add)
        if boot not in ("stuck", "error", "exited"):
            benv = {k: v for k, v in os.environ.items() if not k.startswith(("RUNPOD", "VAST", "RONA_CLOUD", "BOX_")) and
                    "KEY" not in k.upper() and "TOKEN" not in k.upper() and "SECRET" not in k.upper()}
            # what the PC sends a processor-only box about its size (a real box reads them from its container's env) - before the
            # tests' own BOX_* timings, which win
            benv.update({k: str(env[k]) for k in BOX_SIZE_ENV if k in env})
            benv.update({k: v for k, v in os.environ.items() if k.startswith("BOX_")})   # the tests' short timings
            benv.update(WORK=work, BOX_DEADLINE=str(env.get("BOX_DEADLINE") or int(time.time() + 7200)), BOX_PROVIDER="fake",
                        BOX_FAKE="1", BOX_API_BASE=api_base(), BOX_ID=bid, BOX_TOKEN=token if boot != "selfkill_fail" else "wrong",
                        BOX_FAKE_RENDER=os.environ.get("BOX_FAKE_RENDER", "1"), BOX_IMAGE=str(spec.get("image") or ""),
                        BOX_FAKE_NVENC="0" if boot == "nonvenc" or kind == "cpu" else "1")   # (a CPU box has no card at all)
            # the box runs OUTSIDE the PC's process tree (started through a launcher that exits at once): a real box is
            # another computer, so killing the run's process tree (the "PC dies" test) must not kill the box with it
            log = os.path.join(work, "..", "box.log")
            r = subprocess.run([sys.executable, "-I", "-c", _LAUNCH, log, work, sys.executable, RONABOX], env=benv, cwd=work,
                               capture_output=True, text=True, timeout=60)
            pid = int((r.stdout or "0").strip().splitlines()[-1] or 0) if (r.stdout or "").strip() else None
            reg_edit(lambda rr: rr["boxes"][bid].update(pid=pid))
        if f in ("500_created", "timeout_created"):        # the POST made a box but its answer was lost: the run must find it
            raise ProviderDown("Fake had a server error after making the box (HTTP 500)")
        if f == "kbi_created":                             # the box exists, the member's Ctrl+C lands before the id came back
            raise KeyboardInterrupt("fake: Ctrl+C while the create call was in flight")
        return bid

    def get(self, box_id):
        if fault_take("get_fail"):
            raise ProviderDown("Fake had a server error (HTTP 502)")
        b = registry()["boxes"].get(str(box_id))
        if not b or b.get("state") == "gone":
            return Box(id=str(box_id), state="gone", ssh=None)
        bf = b.get("boot_fault")
        if bf == "stuck":
            st = "starting"
        elif bf in ("error", "exited"):
            st = "failed"
        else:
            st = "running" if os.path.exists(os.path.join(b["work"], "nvenc.json")) else "starting"
        return Box(id=b["id"], label=b["label"], state=st, ssh=("local", b["work"]) if st == "running" else None,
                   usd_h=b["usd_h"], created=b["created"],
                   **({"vcpu": b["pod_vcpu"], "ram_gb": b.get("pod_ram")} if b.get("pod_vcpu") else {}))

    def find(self, prefix=PREFIX):
        return [Box(id=b["id"], label=b["label"], state="running", ssh=None, usd_h=b["usd_h"], created=b["created"])
                for b in registry()["boxes"].values() if b.get("state") != "gone" and str(b.get("label", "")).startswith(prefix)]

    def destroy(self, box_id):
        if fault_take("destroy_fail"):
            raise ProviderDown("Fake had a server error (HTTP 503)")
        _destroy(str(box_id), "pc")
        return True


def spend():
    """{id: usd} what each fake box cost (created -> destroyed, or now)"""
    out = {}
    for b in registry()["boxes"].values():
        end = b.get("destroyed") or time.time()
        out[b["id"]] = (end - b["created"]) / 3600 * float(b.get("usd_h") or 0)
    return out


def renders():
    """[(box id, sig, k, gpu)] every render the fake boxes started (renders.jsonl) - the "never pay twice" count"""
    out = []
    for b in registry()["boxes"].values():
        try:
            for line in open(os.path.join(b["work"], "renders.jsonl"), encoding="utf-8"):
                d = json.loads(line)
                out.append((b["id"], d.get("sig"), d.get("k"), d.get("gpu")))
        except OSError:
            pass
    return out
