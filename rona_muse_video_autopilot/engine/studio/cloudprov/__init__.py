# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Cloud render providers (studio/cloud.py): the member's own account at RunPod (first) or Vast.ai (second), and a FAKE provider for
the selftests (RONA_CLOUD_FAKE=1 - no network, no money).

  offers(need)      -> [Offer]  the GPU boxes that can render a part (NVENC cards only - ALLOWED / DENIED below), cheapest first
  cpu_offers(need)  -> [Offer]  the processor-only boxes (LOCKED - CPU_SIZES below: RunPod's general-purpose CPU pods at 16 / 32
                                vCPU, kind "cpu"); [] at a provider without them
  wide_offers(need) -> [Offer]  the 16+ vCPU GPU boxes (WIDE_CARDS below, made with that floor - an "or" line of the quote, never
                                its pick); [] at a provider without them
  create(offer, spec) -> box id  rent ONE box (spec: image, disk_gb, env, label) - a label "ronacloud-<run>-<pc>-<deadline>" always
  get(id)           -> Box      state: starting | running | gone | failed, ssh (host, port), usd_h, created
  find(prefix)      -> [Box]    the boxes of this account whose label starts with prefix (the sweep, a create that raised)
  destroy(id)       -> bool     DELETE / terminate - idempotent, "not found" counts as done. NEVER a "stop" (a stopped box still
                                bills its disk) and never a volume (nothing outlives the box)
  check()           -> None     one read-only call: the key works (raises BadKey / ProviderDown)
  balance()         -> float | None   one read-only call: the account's balance in USD (RunPod: GraphQL myself.clientBalance);
                                None = not shown (the field is missing; Vast.ai: not shown) - the setup guide (studio/cloudsetup.py)
Errors: NoCapacity (try the next offer; .taken = the provider said that no machine is free - nothing was made: RunPod's create
answer "could not be placed" (REST v2: a 400 - studio/cloudprov/runpod.py) or its 500 "no instances currently available" (REST v1,
2026-11-14), a Vast.ai offer already taken), NoMoney (402: stop, nothing created), BadKey (401 / 403, .status), RateLimited
(.retry_after), ProviderDown (any other 5xx - a create may still have made a box -, the network, a timeout; _server_error below;
.unreachable = the connection never came up: the name did not resolve, refused, no route, a connect timeout - the member reads
"<provider> could not be reached", never a stack trace). A 4xx error's own words (an RFC 9457 problem object's detail / title /
errors - RunPod REST v2 -, or the older {"error" / "message" / "msg"}) ride in its text and in .detail (problem()). Their text
passes cloudkeys.scrub (a provider's error page may echo the key).

THE KEY lives in a private attribute only: it goes in the Authorization header of a request to that provider's own host and
nowhere else - never a URL, a log line, an exception text or repr() (which shows the mask)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, time
import truststore; truststore.inject_into_ssl()   # the Windows certificate store, as studio/fetch.py: an antivirus that scans HTTPS
#                                                   (Avast / AVG Web Shield, Kaspersky, ...) signs with its own root, which certifi
#                                                   does not know - every provider call failed with SSLError (the 2026-11-13 test PC)

PREFIX = "ronacloud-"                       # every box this tool rents carries it; boxes without it are never touched (the sweep)

# NVENC cards only. A100 / H100 / H200 / B200 / B300 / A30 / MI300X have NO video encoder (and cost the most): never offered, also
# not when a provider renames them. A MIG slice or several GPUs: never (one box = one card). The allow-list is matched on the
# provider's name (RunPod's gpuTypeId "NVIDIA RTX A5000", Vast's gpu_name "RTX A5000").
ALLOWED = re.compile(r"\b(RTX\s?A(4000|4500|5000|6000)|A40|A10G?|L4|L40S?|RTX\s?(2000|4000|4500|5000|6000)\s?Ada|"
                     r"RTX\s?(2000|4000|5000|6000)\s?Ada\s?Generation|RTX\s?(3080|3090|4080|4090|5080|5090)(\s?(Ti|SUPER))?|"
                     r"RTX\s?PRO\s?(4500|6000)( Blackwell)?)\b", re.I)
DENIED = re.compile(r"A100|H100|H200|B200|B300|\bA30\b|MI300|MI250|\bMIG\b|\d+g\.\d+gb|V100|T4\b|K80|P100", re.I)
MIN_VCPU, MIN_RAM_GB = 8, 24               # Chrome capture is CPU work: the box's vCPU / RAM matter more than the GPU model
MIN_CUDA = 12.4                            # the image's NVENC ffmpeg (n7.1) needs a host driver >= ~550. Vast.ai filters its offers
#                                            on it (cuda_max_good); RunPod cannot: its REST allowedCudaVersions matched NO machine
#                                            (2026-11-14: every create "no instances", the same body without it made the pod at
#                                            once) - there the box's own NVENC test at boot is the guard (cloudbox/ronabox.py
#                                            nvenc_test -> cloud.py hello: BoxBad, deleted, the next offer - billed for its image
#                                            pull + boot + the up-to-60 s test + the delete: at most cloud.FAIL_BOX_S, ~14 min,
#                                            counted in the quote's worst case)


def nvenc_card(name):
    """True when this GPU name is an NVENC card the box may run on (never a datacenter card without a video encoder)"""
    n = str(name or "")
    return bool(ALLOWED.search(n)) and not DENIED.search(n)


# THE GPU POD'S REAL CPU SHARE (2026-11-23, a capped paid probe of two RunPod GPU pods - rona-admin status/2026-11-19-bugs-night.md
# "item 6 round 2"): a pod may use exactly SHARE_PCT % of RunPod's own vCPU for it - its cgroup quota (the pod's record gpu.vcpuCount
# = RUNPOD_CPU_COUNT inside it): an A40 of 9 -> 7.65, an L40S of 32 -> 27.2 (its price table says 16). sched_getaffinity / nproc
# show the whole host (96 / 256), never the share; its memory limit is the record's GB in bytes (A40 50 GB -> 46.6 GiB).
# studio/cloud.py names it (pod_size's pct, the run's share line) and times a box's Chrome workers on it (share_vcpu / share_load:
# all of them share it), but never shrinks a box to it: the release check (2026-12-02) timed an A40 box sized to it (BOX_VCPU 7:
# 1 part at a time x 4 Chrome workers) 19 % slower than its own sizing - nothing is sent
SHARE_PCT = 85
# video-time item 11 (the 16-vCPU floor, before any CPU-only box): a GPU box made with at least WIDE_VCPU / WIDE_RAM_GB - asked at
# the same price list with that floor (runpod.wide_offers: the stock of the machines that have it), these cards only, the RTX 3090
# first, the L40S when it is taken (RunPod's own table lists 16+ vCPU for both). Its offer id is the card's + WIDE_TAG
# ("runpod:NVIDIA L40S@16"), its "gpu" name says the floor ("L40S (16+ vCPU)"). The quote shows it as an "or" line with its own
# minutes when it is faster per video - NEVER the pick (studio/cloud.py quote), and a run on it falls back only to another such box
WIDE_VCPU, WIDE_RAM_GB = 16, 64
WIDE_CARDS = ("NVIDIA GeForce RTX 3090", "NVIDIA L40S")
WIDE_TAG = "@16"


def wide_offer_id(offer_id):
    """True when an offer id names a 16+ vCPU GPU box ("runpod:NVIDIA L40S@16")"""
    s = str(offer_id or "")
    return ":" in s and s.endswith(WIDE_TAG)


def offer_class(o):
    """a box's class for the quote's pick and a run's fallbacks: "cpu" (no graphics card - LOCKED), "wide" (a GPU card made with the
    16+ vCPU floor: an "or" line, never the pick), else "gpu". o: an Offer, a quote row or a ledger box row (wide: True there)"""
    if offer_kind(o) == "cpu":
        return "cpu"
    if isinstance(o, dict) and (o.get("wide") or wide_offer_id(o.get("id"))):
        return "wide"
    return "gpu"


# ------------------------------------------------------------------ the processor-only box (CPU pods) - LOCKED (studio/cloud.py
# CPU_UNLOCKED / cpu_open: no CPU offer is ever asked for, quoted or rented until its real test). A box WITHOUT a graphics card:
# Chrome captures and libx264 encodes on its processor (HyperFrames -q standard without --gpu, as on a member PC without NVIDIA).
# RunPod Secure Cloud CPU pods only (studio/cloudprov/runpod.py cpu_offers), GENERAL PURPOSE flavors (4 GB a vCPU) at CPU_SIZES:
# never under 16 vCPU (about a GPU box's price, minus its encoder), never 64 until the 3-parts / 8-workers caps are raised and
# measured, never compute-optimised (2 GB a vCPU: 2 parts of 30 clips unpacking at once can run out of memory) or
# memory-optimised. Their real vCPU / RAM ride in the Offer (a GPU offer carries its price list's least pod, else the box's floor
# MIN_VCPU / MIN_RAM_GB - its box sizes itself on the host's threads), so a CPU offer is never auto-picked against a GPU one (the
# quote shows it as an "or" line) and a fallback box is always the same
# kind and size. The design note: rona-admin status/2026-11-19-bugs-night.md "## 6. CPU-only Cloud render".
CPU_SIZES = (16, 32)
CPU_GENERAL = re.compile(r"\bgeneral\b", re.I)            # the flavor's own name (RunPod's catalog "name": "General Purpose")
CPU_OTHER = re.compile(r"compute|memory|gpu", re.I)       # ... never a compute- / memory-optimised one
# the price a CPU offer is quoted at when RunPod shows the key no CPU price (its REST catalog needs a catalog:read scope the setup
# guide's key does not have; the GraphQL list's shape is second-hand): a CEILING, never a price - $0.06 a vCPU-hour, ~30 % above
# the dearest general-purpose price seen (2026-11-21 note: $0.03-0.046). The offer says so (price_source "ceiling") and the run
# deletes a box at once whose real rate (RunPod's own "cost" of the pod) is above the price it was rented at (cloud.py
# Run._real_rate - its deadline was set with that price)
CPU_CEILING_USD_VCPU_H = 0.06
_CPU_OFFER_ID = re.compile(r"[a-z]+:cpu[0-9a-z-]*-(\d+)")


def offer_kind(o):
    """"cpu" for a box without a graphics card (an Offer, a quote row or a ledger box row with kind "cpu"), else "gpu" """
    return "cpu" if isinstance(o, dict) and str(o.get("kind") or "") == "cpu" else "gpu"


def cpu_offer_id(offer_id):
    """True when an offer id names a processor-only box ("runpod:cpu3g-32") - a GPU offer id is the provider's GPU type
    ("runpod:NVIDIA RTX A5000"), never "cpu<letters / digits>-<vCPU>" """
    return bool(_CPU_OFFER_ID.fullmatch(str(offer_id or "")))


def cpu_flavor_ok(name, vcpu, sizes=CPU_SIZES):
    """a CPU flavor the box may run on: general purpose (by its own name), at one of CPU_SIZES (sizes: only the paid probe of the
    two unknowns asks for the smallest pod - tools/cloud_cpu_probe.py; a render never runs under 16 vCPU)"""
    n = str(name or "")
    try:
        v = int(vcpu)
    except (TypeError, ValueError):
        return False
    return bool(CPU_GENERAL.search(n)) and not CPU_OTHER.search(n) and v in sizes


class CloudError(RuntimeError):
    code = "error"

    def __init__(self, msg="", **kw):
        try:
            from studio import cloudkeys
            msg = cloudkeys.scrub(msg)
        except Exception:                  # noqa: BLE001
            pass
        super().__init__(msg)
        self.__dict__.update(kw)


class NoCapacity(CloudError):
    code = "capacity"


class NoMoney(CloudError):
    code = "money"


class BadKey(CloudError):
    code = "key"


class RateLimited(CloudError):
    code = "rate"


class ProviderDown(CloudError):
    code = "down"


def problem(data):
    """the words of a provider's error answer -> one short line ('' when none; never raises): an RFC 9457 problem object (RunPod
    REST v2: "detail" - else "title" - plus its "errors" list, https://docs.runpod.io/api-reference-v2/migrate-from-v1) or the
    older {"error" / "msg" / "message"} forms (RunPod REST v1, Vast.ai - in the order the studio always read them)"""
    if not isinstance(data, dict):
        return ""
    out = []
    for k in ("detail", "error", "msg", "message", "title"):
        v = data.get(k)
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
            break
    errs = data.get("errors")
    if isinstance(errs, list):
        out += [str(x).strip() for x in errs[:5] if isinstance(x, str) and x.strip()]
    return "; ".join(out)[:300]


def _clean(s):
    """a provider's own words, scrubbed (an error page may echo the key) - kept on an error as .detail"""
    try:
        from studio import cloudkeys
        return cloudkeys.scrub(str(s or ""))
    except Exception:                      # noqa: BLE001
        return ""


_UNREACHED = re.compile(r"getaddrinfo|name or service not known|nodename nor servname|failed to resolve|name ?resolution|"
                        r"no address associated|temporary failure in name|actively refused|connection refused|"
                        r"network is unreachable|no route to host", re.I)


def unreached(e):
    """True when a requests error means the connection itself never came up - the host name did not resolve (2026-11-16: RunPod's
    retired rest.runpod.io, NXDOMAIN), the connection was refused, no route, a connect timeout: nothing reached the provider"""
    try:
        import requests
        if isinstance(e, requests.ConnectTimeout):
            return True
        if not isinstance(e, requests.ConnectionError):
            return False
        from urllib3.exceptions import NewConnectionError          # (urllib3 2: NameResolutionError is a NewConnectionError)
        reason = getattr(e.args[0], "reason", None) if e.args else None
        return isinstance(reason, NewConnectionError) or bool(_UNREACHED.search(str(e)))
    except Exception:                      # noqa: BLE001 - only the wording depends on it
        return False


class Offer(dict):
    """{id, provider, gpu, gpu_id, vcpu, ram_gb, usd_h, disk_usd_h, inet_up_usd_gb, inet_down_usd_gb, stock} - a processor-only box
    (LOCKED, offer_kind) adds kind "cpu", cpu_id (the provider's flavor id), price_source ("catalog" | "graphql" | "ceiling") and
    its REAL vcpu / ram_gb; its "gpu" is a display name ("CPU 32 vCPU (Gen 3)") so every line that names the box still reads.
    A GPU offer may add min_vcpu / min_ram_gb (the create's floor - RunPod's minVcpuCountPerGpu / minRamPerGpu) and size: "floor"
    when vcpu / ram_gb are only that floor (a RunPod price list without lowestPrice's minVcpu / minMemory), "offer" (or none) when
    they are the box's own size (RunPod: those two - the least a pod made with that floor gets); a 16+ vCPU box (offer_class
    "wide") adds wide: True"""
    __getattr__ = dict.get


class Box(dict):
    """{id, label, state, ssh: (host, port) | ("local", folder), usd_h, created}"""
    __getattr__ = dict.get


class Provider:
    name = "?"
    label = "?"

    def __init__(self, key, base=None):
        self.__key = str(key or "")
        self.base = base

    def __repr__(self):
        from studio import cloudkeys
        return f"<{type(self).__name__} key={cloudkeys.mask(self.__key)}>"

    __str__ = __repr__

    def _auth(self):
        return {"Authorization": f"Bearer {self.__key}"}

    def _has_key(self):
        return bool(self.__key)

    def _req(self, method, url, body=None, timeout=30, ok404=False):
        """one HTTPS call with the key in its header -> (status, json or None). Raises the provider errors (their text scrubbed);
        a 404 with ok404 is returned (destroy / get of a box that is gone)"""
        import requests
        try:
            r = requests.request(method, url, json=body, timeout=timeout,
                                 headers=dict(self._auth(), Accept="application/json, application/problem+json"))
        except requests.RequestException as e:
            if unreached(e):                               # (2026-11-16: rest.runpod.io stopped resolving - plain words)
                raise ProviderDown(f"{self.label} could not be reached - check this PC's internet connection; if it works, "
                                   f"{self.label} may be down or have moved: try again in a few minutes (or update the studio)",
                                   unreachable=True) from None
            raise ProviderDown(f"{self.label} did not answer ({type(e).__name__})") from None
        try:
            data = r.json() if r.content else None
        except ValueError:
            data = None
        if r.status_code in (401, 403):
            raise BadKey(f"{self.label} refused the key (HTTP {r.status_code})", status=r.status_code, detail=_clean(problem(data)))
        if r.status_code == 402:
            raise NoMoney(f"{self.label}: not enough balance on the account (HTTP 402)")
        if r.status_code == 429:
            try:
                ra = float(r.headers.get("Retry-After") or 10)
            except ValueError:
                ra = 10.0
            raise RateLimited(f"{self.label}: too many requests - wait {ra:.0f} s", retry_after=min(120.0, max(1.0, ra)))
        if r.status_code >= 500:
            raise self._server_error(r.status_code, data, method, url)
        if r.status_code == 404 and ok404:
            return 404, data
        if r.status_code >= 400:
            msg = problem(data)[:200]
            raise NoCapacity(f"{self.label} refused (HTTP {r.status_code}){': ' + msg if msg else ''}", status=r.status_code,
                             detail=_clean(msg))
        return r.status_code, data

    def _server_error(self, status, data, method, url):
        """the error a 5xx answer raises: ProviderDown - the call may still have done its work (a create may have made a box:
        the run looks for it by its label). A provider whose 5xx says in so many words that nothing was made overrides it
        (RunPod's "no instances currently available" on create: NoCapacity)"""
        return ProviderDown(f"{self.label} had a server error (HTTP {status})")

    # the API every provider gives (see the module header)
    def offers(self, need):
        raise NotImplementedError

    def cpu_offers(self, need):
        """the processor-only boxes (LOCKED - studio/cloud.py asks only while cpu_open()): [Offer kind "cpu"], cheapest first.
        None at this provider by default (RunPod only: studio/cloudprov/runpod.py)"""
        return []

    def wide_offers(self, need):
        """the 16+ vCPU GPU boxes (WIDE_CARDS made with the WIDE_VCPU / WIDE_RAM_GB floor - video-time item 11): [Offer wide True],
        cheapest first. None at this provider by default (RunPod only: studio/cloudprov/runpod.py)"""
        return []

    def create(self, offer, spec):
        raise NotImplementedError

    def get(self, box_id):
        raise NotImplementedError

    def find(self, prefix=PREFIX):
        raise NotImplementedError

    def destroy(self, box_id):
        raise NotImplementedError

    def check(self):
        raise NotImplementedError

    def balance(self):
        """the account's balance in USD, or None when this provider does not show it here (read-only)"""
        return None


NAMES = ("runpod", "vast")


def fake_on():
    return os.environ.get("RONA_CLOUD_FAKE") == "1"


def get_provider(name, key=None):
    """the provider object for the member's account (its key from .env through cloudkeys) - the FAKE one when RONA_CLOUD_FAKE=1"""
    if fake_on():
        from studio.cloudprov import fake
        return fake.FakeProvider(name)
    from studio import cloudkeys
    k = key if key is not None else cloudkeys.get(name)
    if name == "runpod":
        from studio.cloudprov import runpod
        return runpod.RunPod(k)
    if name == "vast":
        from studio.cloudprov import vast
        return vast.Vast(k)
    raise ValueError(f"unknown provider {name!r}")


def retry(fn, tries=4, what=""):
    """fn() with the providers' back-off: RateLimited waits its Retry-After, ProviderDown 2 / 4 / 8 s; others raise at once"""
    for i in range(tries):
        try:
            return fn()
        except RateLimited as e:
            if i == tries - 1:
                raise
            time.sleep(getattr(e, "retry_after", 10))
        except ProviderDown:
            if i == tries - 1:
                raise
            time.sleep(float(os.environ.get("RONA_CLOUD_BACKOFF_S") or 2 ** (i + 1)))
