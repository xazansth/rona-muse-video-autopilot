# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""RunPod (the first Cloud render provider) - Secure Cloud pods only (a public IP and direct SSH are guaranteed there; Community
Cloud is off). Built from RunPod's public docs (docs.runpod.io, read 2026-11-13); first real calls 2026-11-14 on the owner's
account (probes that could never rent, or deleted the pod within a second - 0 pods left, nothing spent): what they showed is
marked 2026-11-14 below. The full paid test (Rona's go) is still to come.

REST API v2 SINCE 2026-11-16 (bug mwjjlwrm: the setup guide said "RunPod did not answer" for every member): RunPod retired its
REST API v1 (https://rest.runpod.io/v1 - its host no longer resolves) - "Breaking: REST API v1 retired", 2026-11-15
(https://docs.runpod.io/release-notes; https://docs.runpod.io/api-reference-v2/migrate-from-v1: "will be retired on November 15,
2026"). Pods go through https://api.runpod.io/v2 now: the same key as "Authorization: Bearer", NESTED create bodies, WRAPPED list
answers, errors as RFC 9457 problem objects {title, status, detail, errors?} (migrate-from-v1). Every v2 shape below names the page
it comes from (read 2026-11-16, https://docs.runpod.io/api-reference-v2/...); what the pages do NOT say is marked "not documented"
and read both ways. The v2 calls have NOT met the real API yet (the PC that ported them has no key): their first real probe (a
create + a verified delete within seconds) is Rona's call. GraphQL (prices, the balance, the box's own self-check / self-delete)
is unchanged: deprecated since 2026-08-18 - "will be retired in early 2027" (https://docs.runpod.io/sdks/graphql/configurations,
the release notes) - and the balance has no v2 equivalent yet ("Keep using the GraphQL API for this", migrate-from-v1).

  prices    POST https://api.runpod.io/graphql  { gpuTypes { id displayName memoryInGb securePrice
                                                   lowestPrice(input: {gpuCount: 1, secureCloud: true, minVcpuCount: 8,
                                                   minMemoryInGb: 24}) { uninterruptablePrice stockStatus } } }
            (the box's own minimum, as create asks it - RunPod accepted those input fields, 2026-11-14; the REST API has no price
            list; the key goes in the Authorization header, never in the ?api_key= URL form). stockStatus (High / Medium / Low)
            rides in the Offer: the quote's lines show it. The 16+ vCPU line (video-time item 11, wide_offers): the SAME query
            with minVcpuCount: 16, minMemoryInGb: 64, for the RTX 3090 / L40S only - its own call.
            THE CARD'S OWN SIZE (2026-11-30, studio/cloud.py pod_size - the size the quote plans a box with BEFORE its create):
            the list is asked with lowestPrice's minVcpu / minMemory too (_QS - the fields runpodctl's `get cloud` prints as its
            vCPU / memory columns; the live API answered them on 2026-12-02, the release check: the A40's 9 / 50 = its pod's
            record): the smallest vCPU / RAM in GB of the machines that meet the floor = the least a pod made with that floor
            gets (RunPod's table lists an A40 at 9 / 50, its record said 9 / 50 - an L40S at 16 / 94, a pod of it had 32 / 125).
            An offer with both carries them (size "offer"; never under the floor, an absurd figure ignored); else the floor
            (size "floor": the pod's record says its real size after the create - get). NOT YET MET ON THE REAL API: a GraphQL
            that refuses those two fields (a 4xx, or a 200 with errors / without the list) gets today's query word for word
            (_Q) at once - and this process never asks them again (_SIZES); a 5xx answer to it: today's query, that time only -
            so a member never loses an offer to them
  check     GET /v2/pods?limit=1  (https://docs.runpod.io/api-reference-v2/pods/list-pods: 200; 401 Unauthorized, 403 Forbidden)
  create    POST /v2/pods  {name, image, cloud: "SECURE", gpu: {id, count: 1, minVcpuCountPerGpu, minRamPerGpu}, disk, ports:
            ["22/tcp"], env: {KEY: "value"}}  -> 201 the Pod object, its "id"
            (https://docs.runpod.io/api-reference-v2/pods/create-a-pod; unknown fields answer 422). v1 -> v2 (migrate-from-v1 +
            create-a-pod): imageName -> image; gpuTypeIds [one] + gpuCount -> gpu.id + gpu.count (one GPU type a pod); minVCPUPerGPU
            -> gpu.minVcpuCountPerGpu; minRAMPerGPU -> gpu.minRamPerGpu; cloudType -> cloud (default SECURE - sent anyway);
            containerDiskInGb -> disk (GB, ephemeral); volumeInGb: 0 -> no "mounts" ("Without mounts, the Pod has no persistent
            storage": nothing outlives the pod); interruptible: false -> nothing (v2 has no Spot pods at all); computeType: GPU ->
            the gpu object itself (exactly one of gpu / cpu); ports: no default in v2 (22/tcp listed). Never sent: mounts, queue
            (a queued request could deploy LATER), startSsh / startJupyter, templateId, dataCenterIds (RunPod picks),
            globalNetworking, gpu.allowedCudaVersions / gpu.minCudaVersion (below).
            NEVER allowedCudaVersions (2026-11-14): with it EVERY create answered 500 "There are no instances currently available"
            (RTX A5000, RTX 4000 Ada, an RTX 4090 with stock High; 12.4-13.0, with 12.7 added, or only 12.0-12.3), the same body
            without it made the RTX 4090 pod at once (201). The image's NVENC ffmpeg needs a driver >= ~550 (cloudprov.MIN_CUDA):
            the box's own NVENC test at boot is the guard (cloudbox/ronabox.py nvenc_test -> cloud.py hello: BoxBad "its graphics
            card cannot encode video", deleted, the next offer). Such a box bills its image pull + boot (BOOT_MIN, ~4 min) + the
            test (up to 60 s) + the verified delete - at most cloud.FAIL_BOX_S (~14 min), which the quote's worst case counts.
            (v2 still says "a version no machine reports yields a capacity error rather than a fallback" - the v2 openapi.json)
            ITS ANSWERS (create-a-pod's own table: 422 "Fix the request. Never retry", 400 "Try your next candidate", 402 "Stop",
            403 "Skip this candidate", 429 "Back off using Retry-After", 5xx "Retry the same candidate with backoff"):
            400 = "breaks a cross-field rule, or this GPU and data center combination could not be placed" - "capacity exhaustion
            currently carries no machine-readable code of its own - only a human-readable detail": NoCapacity "no free <GPU> at
            RunPod right now (RunPod: <its detail>)" (.taken) - nothing was made, the run tries the next offer at once. This body
            breaks none of the cross-field rules the reference names (one of gpu / cpu, allowedCudaVersions vs minCudaVersion,
            mounts, queue), and RunPod's own advice holds when EVERY offer answers 400: "read the last detail as a problem with
            the request rather than as absent capacity" (the detail rides in each "no free" line).
            5xx: ProviderDown - that create may have made a pod: the run looks for it by its label (never a blind retry: it could
            make a second pod) - EXCEPT a 5xx in RunPod's 2026-11-14 words, word for word {"error": "create pod: There are no
            instances currently available", "status": 500} (REST v1; read in v2's detail / title too): NoCapacity taken (no_instances:
            only that wording, only on this call). 402 -> NoMoney. 403 -> BadKey naming the rights (RIGHTS_403 + RunPod's detail):
            on REST v1 a key without GraphQL API = Read/Write got 403 with an empty body (a key with GraphQL read-only + REST Pods
            Read/Write listed pods and prices but could never create one - RunPod checks pod creation against the GraphQL right);
            v2 also names 403 for "Your account cannot access the requested pool" - the run still stops there (nothing rented; the
            detail tells the two apart). 422 / another 4xx: NoCapacity refused (+ RunPod's detail and errors). 202 = a QUEUED pod
            (only for a request that carried "queue" - this one never does): ProviderDown, so the run looks for a pod by its label
            and the box's watchdog / the sweep catch one that deploys later. A 2xx without a pod id: ProviderDown the same way
  get       GET /v2/pods/{id}  -> the bare Pod object (https://docs.runpod.io/api-reference-v2/pods/get-a-pod): status
            PROVISIONING | STARTING | RUNNING | EXITED | ERROR | TERMINATED (the actual state - v1's desiredStatus is gone);
            cost (USD an hour); a GPU pod's gpu {count, id, memory, vcpuCount} = its own size (memory: the pod's RAM in GB,
            vcpuCount: RunPod's vCPU for it = RUNPOD_CPU_COUNT - two real pods, 2026-11-23) -> Box vcpu / ram_gb;
            ssh = runtime.ports [{private: 22, public, type: "tcp", ip}] (runtime: null unless RUNNING) or else
            ssh.direct {host, port} - never ssh.proxy (RunPod's ssh.runpod.io needs the account's own SSH keys) and never a private
            address; v1's publicIp + portMappings {"22": port} still read. 404 = gone ("not found or not accessible"). Whether a
            terminated pod answers 404 or 200 TERMINATED is not documented: both read as gone. EXITED / ERROR = failed
  find      GET /v2/pods[?cursor=...]  -> {"pods": [...], "pagination": {"nextCursor", "hasNextPage"}} (list-pods: newest first,
            up to 1000 a page - every page followed; v1's bare list still read; an answer without "pods" = ProviderDown, never
            "no pod"): filtered HERE by our name prefix, TERMINATED dropped (v2 has no name / status filter: "unknown query
            parameters are silently ignored, so filter results in your own code" - migrate-from-v1; a terminated pod "no longer
            appears in listPods" - terminate-a-pod; ssh / runtime are null in lists: get() reads them)
  destroy   POST /v2/pods/{id}/action {"action": "terminate"} -> 204 "Only returned when action=terminate; response has no body"
            (https://docs.runpod.io/api-reference-v2/pods/trigger-a-pod-state-transition); 404 = already gone. A refused action
            (another 4xx - 409 "Action not valid for current pod status") -> DELETE /v2/pods/{id} (operation deletePod, "Terminate
            a pod": 204 "Deleted. Response has no body." - https://docs.runpod.io/api-reference-v2/pods/terminate-a-pod), 404 =
            gone. NEVER the "stop" action: a stopped pod "isn't billed for compute, only for its volume disk" - delete = terminate.
            The caller verifies (get gone AND find no longer lists it: studio/cloud.py destroy_verified)
  balance   POST https://api.runpod.io/graphql  query { myself { clientBalance } }  (read-only, the setup guide: studio/cloudsetup.py)
            -> USD, None when the field is missing; a GraphQL "unauthorized" answer = BadKey (the key needs GraphQL API = Read/Write)
NEVER PUT /account/ssh-keys (it would replace the member's own key list): the box gets a per-run key through its env.
Inside the pod RunPod injects RUNPOD_POD_ID and a POD-SCOPED RUNPOD_API_KEY: the box checks and deletes itself with that one through
RunPod's GraphQL (query pod at boot, mutation podTerminate - podStop after 3 failed tries; cloudbox/ronabox.py, cloudbox/kill.sh), never
through the REST API above: REST v1 answered the pod-scoped key 403 (2026-11-14 - a real box failed its self-check and was deleted),
GraphQL read and deleted two probe pods with it (REST v2 with that key: not tried yet - it matters before GraphQL's retirement).
GraphQL answers HTTP 200 also when it refuses: the box judges its body. The key: only in the Authorization header (cloudprov._req) -
never in a URL (the cursor and the pod id are RunPod's own, the id URL-quoted), a body, a log line or an exception text."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import ipaddress
import json
import re
from urllib.parse import quote, urlencode

from studio.cloudprov import (CPU_CEILING_USD_VCPU_H, CPU_SIZES, MIN_RAM_GB, MIN_VCPU, PREFIX, WIDE_CARDS, WIDE_RAM_GB, WIDE_TAG,
                              WIDE_VCPU, BadKey, Box, NoCapacity, Offer, Provider, ProviderDown, cpu_flavor_ok, nvenc_card, offer_kind)

API = "https://api.runpod.io/v2"           # REST v2 (https://docs.runpod.io/api-reference-v2/overview); v1 (rest.runpod.io/v1): retired
GQL = "https://api.runpod.io/graphql"
DISK_USD_GB_H = 0.10 / 730                 # container disk: $0.10 per GB a month while running (RunPod's price list)
MAX_PAGES = 50                             # find(): pages of up to 1000 pods - a list that does not end by then = ProviderDown


def price_query(vcpu, ram_gb, sizes=False):
    """the GraphQL price list with a box floor (lowestPrice's own input fields, which RunPod accepted on 2026-11-14): the regular
    offers ask MIN_VCPU / MIN_RAM_GB, the 16+ vCPU line WIDE_VCPU / WIDE_RAM_GB - the same query, only the two numbers differ.
    sizes: lowestPrice's minVcpu / minMemory too (the card's own size - the module header); without: today's query word for word"""
    return ("query { gpuTypes { id displayName memoryInGb securePrice "
            f"lowestPrice(input: {{gpuCount: 1, secureCloud: true, minVcpuCount: {int(vcpu)}, minMemoryInGb: {int(ram_gb)}}}) "
            "{ uninterruptablePrice stockStatus" + (" minVcpu minMemory" if sizes else "") + " } } }")


_Q = price_query(MIN_VCPU, MIN_RAM_GB)
_QS = price_query(MIN_VCPU, MIN_RAM_GB, sizes=True)
# False once RunPod's GraphQL refused lowestPrice's minVcpu / minMemory (this process): every later price list asks _Q's shape only
_SIZES = {"ok": True}
_SIZE_FIELDS = re.compile(r"minVcpu|minMemory|Cannot query field", re.I)
SIZE_MAX_VCPU, SIZE_MAX_RAM_GB = 64, 1024    # a price list's per-pod size above these is not believed (the floor instead)
_QB = "query { myself { clientBalance } }"
_DENIED = re.compile(r"unauthori[sz]ed|forbidden|permission|not allowed|access denied", re.I)
# RunPod's 5xx when no machine fits the create right now (2026-11-14, REST v1, word for word: {"error": "create pod: There are no
# instances currently available", "status": 500}). Conservative: "no ... instance(s) ... available" or "instances (are) not /
# unavailable" - never a bare "not available" / "Service Unavailable" / "the instance is not available yet" (those may come after a
# pod was made). REST v2 answers "no capacity" with a 400 (create(): no_free) - this rule stays for a 5xx in those words
NO_INSTANCES = re.compile(r"\bno\s+(?:\w+\s+){0,2}instances?\b(?:\s+\w+){0,3}?\s+available\b|"
                          r"\binstances\s+(?:are\s+)?(?:currently\s+)?(?:not\s+|un)available\b", re.I)
RIGHTS_403 = ("RunPod refused to make a pod with this key (HTTP 403) - making a pod needs GraphQL API = Read/Write and REST API = "
              "Pods Read/Write (RunPod checks pod creation against the GraphQL right): make a new Restricted key with those and paste "
              "it in the Cloud render keys box")

# ------------------------------------------------------------------ the processor-only box (CPU pods) - LOCKED (cloudprov.CPU_SIZES,
# studio/cloud.py cpu_open: nothing here is called while it is locked). Its price + stock, in this order (cpu_offers):
#  1 REST v2 GET /v2/catalog/cpus?include=AVAILABILITY&product=POD&vcpuCount=<16 | 32> - operationId listCpuTypes, x-runpod-scope
#    catalog:read (https://api.runpod.io/v2/openapi.json, read 2026-11-22): {"cpus": [{id, name, group, vcpu {min, max},
#    ramGbPerVcpu, price {securePerVcpu, serverlessPerVcpu}, availability NONE | LOW | MEDIUM | HIGH, dataCenters}]}; the price
#    and the RAM are "per vCPU. Multiply by the chosen vCPU count"; the id is what create's cpu.id takes ("CPU flavor identifier,
#    as returned by GET /v2/catalog/cpus"); product is "Required with include=AVAILABILITY", vcpuCount "Must be a power of two".
#    The setup guide's key (GraphQL API = Read/Write + REST API = Pods Read/Write - no Catalog) may be refused there (403) -
#  2 GraphQL cpuFlavors - NOT read from a schema (RunPod's GraphQL spec site answered 403): the shape of runpod-python's own
#    SecureCpuTypes query (cpuFlavors { id groupId groupName specifics(input: {instanceId}) { stockStatus securePrice } }, its
#    instanceId "cpu3c-2-4" = flavor - vCPU - RAM GB), only for the gen-3 general-purpose flavor cpu3g at 4 GB a vCPU; a price is
#    taken only when it is plausible (CPU_PLAUSIBLE a vCPU-hour); stockStatus null = unknown (a 2026-10 report: null above 2 vCPU
#    in every data center) - else
#  3 the CEILING: cloudprov.CPU_CEILING_USD_VCPU_H a vCPU-hour, price_source "ceiling", the known general-purpose flavors
#    (runpod-python's list: cpu3c / cpu3g / cpu3m / cpu5c / cpu5g / cpu5m - c compute, g general, m memory) with no stock word.
# Whichever it was, the run checks the pod's REAL rate right after the create (get-a-pod's "cost": "The pod's hourly compute rate
# in USD" - studio/cloud.py Run._real_rate): above the price it was rented at (+1 % rounding) -> deleted at once.
# create: POST /v2/pods with "cpu": {"id": <flavor>, "vcpuCount": n} INSTEAD of "gpu" (create-a-pod: "Exactly one of gpu or cpu
# must be set"; CreateCpuConfig takes only id + vcpuCount - "memory is derived by the API from the selected flavor's RAM
# multiplier"; "queue with cpu ... is rejected with 400" and mounts.persistent is invalid with cpu - neither is ever sent).
CPU_GQL_FLAVOR, CPU_GENERAL_RAM = "cpu3g", 4            # GB a vCPU of a general-purpose flavor (the GraphQL / ceiling offers' RAM)
CPU_CEILING_FLAVORS = (("cpu3g", "Gen 3"), ("cpu5g", "Gen 5"))
CPU_PLAUSIBLE = (0.005, 0.20)                           # $ a vCPU-hour a GraphQL price must fall in to be believed


def cpu_gql_query(sizes=CPU_SIZES):
    """GraphQL cpuFlavors (runpod-python's shape) with one aliased specifics per size: s16 = instanceId "cpu3g-16-64" ..."""
    return ("query { cpuFlavors { id groupId groupName " + " ".join(
        f's{n}: specifics(input: {{instanceId: "{CPU_GQL_FLAVOR}-{n}-{n * CPU_GENERAL_RAM}"}}) {{ stockStatus securePrice }}'
        for n in sizes) + " } }")


_QC = cpu_gql_query()


def cpu_name(n, group=""):
    """a processor-only box's display name - it rides in the Offer's "gpu" field: "CPU 32 vCPU (Gen 3)" """
    return f"CPU {int(n)} vCPU" + (f" ({group})" if group else "")


def _cpu_offer(fid, n, ram, usd_h, disk, stock, source, group=""):
    return Offer(id=f"runpod:{fid}-{int(n)}", provider="runpod", kind="cpu", gpu=cpu_name(n, group), gpu_id=None, cpu_id=fid,
                 vcpu=int(n), ram_gb=round(float(ram), 1), usd_h=round(float(usd_h), 4), disk_usd_h=disk * DISK_USD_GB_H,
                 inet_up_usd_gb=0.0, inet_down_usd_gb=0.0, stock=stock, disk_gb=disk, price_source=source)


def catalog_offers(d, n, disk, sizes=CPU_SIZES):
    """one answer of GET /v2/catalog/cpus?include=AVAILABILITY&product=POD&vcpuCount=n -> the general-purpose offers at n vCPU
    ([] when none is free: availability NONE, a flavor without that size, n not one of `sizes`); a shape the studio does not know
    -> ProviderDown"""
    if not isinstance(d, dict) or not isinstance(d.get("cpus"), list):
        raise ProviderDown("RunPod's CPU list came back in a shape the studio does not know")
    out = []
    for c in d["cpus"]:
        if not isinstance(c, dict):
            continue
        fid, name, group = str(c.get("id") or ""), str(c.get("name") or ""), str(c.get("group") or "")
        if not re.fullmatch(r"cpu[0-9a-z][0-9a-z-]{0,40}", fid) or not cpu_flavor_ok(name, n, sizes):
            continue
        v = c.get("vcpu") if isinstance(c.get("vcpu"), dict) else {}
        lo, hi = _int(v.get("min")), _int(v.get("max"))
        pr = c.get("price") if isinstance(c.get("price"), dict) else {}
        try:
            per, usd = float(c.get("ramGbPerVcpu") or 0), float(pr.get("securePerVcpu") or 0)
        except (TypeError, ValueError):
            continue
        av = str(c.get("availability") or "").upper()
        if not lo or not hi or not lo <= n <= hi or per <= 0 or usd <= 0 or av == "NONE" or (av and av not in ("LOW", "MEDIUM", "HIGH")):
            continue
        out.append(_cpu_offer(fid, n, per * n, usd * n, disk, av.title(), "catalog", group))
    return out


def gql_cpu_offers(d, disk, sizes=CPU_SIZES):
    """GraphQL cpuFlavors' answer (cpu_gql_query(sizes)) -> the cpu3g offers whose price is plausible; [] when it gave none (the
    caller falls back to the ceiling - the shape is second-hand). A refusal in the body that names the rights -> BadKey; no
    cpuFlavors -> ProviderDown"""
    d = d if isinstance(d, dict) else {}
    fl = (d.get("data") or {}).get("cpuFlavors") if isinstance(d.get("data"), dict) else None
    if not isinstance(fl, list):
        errs = " ".join(str((e or {}).get("message") or "") for e in d.get("errors") or [] if isinstance(e, dict))
        if _DENIED.search(errs):
            raise BadKey("RunPod did not show the CPU prices to this key (GraphQL)")
        raise ProviderDown("RunPod's GraphQL CPU list came back in a shape the studio does not know")
    out = []
    for f in fl:
        if not isinstance(f, dict) or f.get("id") != CPU_GQL_FLAVOR:
            continue
        for n in sizes:
            sp = f.get(f"s{n}")
            if not isinstance(sp, dict):
                continue
            try:
                usd = float(sp.get("securePrice") or 0)
            except (TypeError, ValueError):
                continue
            st = "" if sp.get("stockStatus") is None else str(sp.get("stockStatus")).strip()
            if st.lower() in ("none", "null", "unavailable") or not CPU_PLAUSIBLE[0] <= usd / n <= CPU_PLAUSIBLE[1]:
                continue
            out.append(_cpu_offer(CPU_GQL_FLAVOR, n, n * CPU_GENERAL_RAM, usd, disk,
                                  st.title() if st.lower() in ("high", "medium", "low") else "", "graphql", "Gen 3"))
    return out


def ceiling_offers(disk, sizes=CPU_SIZES):
    """the CPU offers RunPod showed no price for: CPU_CEILING_USD_VCPU_H a vCPU-hour, marked price_source "ceiling" """
    return [_cpu_offer(fid, n, n * CPU_GENERAL_RAM, CPU_CEILING_USD_VCPU_H * n, disk, "", "ceiling", grp)
            for fid, grp in CPU_CEILING_FLAVORS for n in sizes]


def no_instances(data):
    """True when a create's 5xx answer says, in RunPod's words, that no machine fits right now (NO_INSTANCES in its JSON error /
    message text - v1's "error" / "message", v2's problem "detail" / "title") - nothing was made. Anything else (another text, no
    JSON) is not: ProviderDown, a pod may exist"""
    if not isinstance(data, dict):
        return False
    return bool(NO_INSTANCES.search(" ".join(str(data.get(k) or "") for k in ("error", "message", "msg", "detail", "title"))))


def no_free(offer, status=None, detail=""):
    """the member's line for it: "no free RTX A5000 at RunPod right now" (+ " (RunPod: <its detail>)" when RunPod gave one - v2's
    400 carries no code, only that text) - NoCapacity, taken: rent() goes straight to the next offer (never the find / list wait
    of a create that may have made a box) and says "quote again" when every offer was taken"""
    gpu = (offer or {}).get("gpu") or (offer or {}).get("gpu_id") or "graphics card"
    detail = str(detail or "").strip()[:160]
    return NoCapacity(f"no free {gpu} at RunPod right now" + (f" (RunPod: {detail})" if detail else ""), status=status, taken=True)


def _pid(box_id):
    """a pod id as one URL path segment (RunPod's own ids are letters and digits - quoted anyway: never a second path piece)"""
    return quote(str(box_id), safe="")


def _int(v):
    try:
        n = int(v)
    except (TypeError, ValueError, OverflowError):         # (OverflowError: a JSON Infinity - a record's vcpuCount too)
        return None
    return n if 0 < n < 65536 else None


def _gb(v):
    """a record's GB figure -> a plain number (None for anything else: a text, a bool, NaN, <= 0, absurd)"""
    if isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return round(x, 1) if 0 < x < 1e5 else None


def _size_num(v, top, whole=False):
    """a price list's minVcpu / minMemory -> a number in (0, top] (whole: an int - 9.0 reads 9, 9.5 nothing), else None (a text,
    a bool, NaN, infinity, <= 0, above top - not believed)"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if not 0 < v <= top:                                   # (also NaN; infinity is above top)
        return None
    if whole:
        return int(v) if float(v).is_integer() else None
    return round(float(v), 1)


def _gql_list(d):
    """a GraphQL price-list answer that can be read: a dict with data.gpuTypes a list and no errors"""
    return (isinstance(d, dict) and not d.get("errors") and isinstance(d.get("data"), dict)
            and isinstance(d["data"].get("gpuTypes"), list))


def _public(host):
    """a direct, public address for the box's own sshd: not RunPod's SSH proxy (ssh.runpod.io: the account's own keys, never ours)
    and not a private / loopback / link-local IP. A host name is taken as it is"""
    h = str(host or "").strip()
    if not h or h.lower().rstrip(".").endswith("ssh.runpod.io"):
        return False
    try:
        a = ipaddress.ip_address(h)
    except ValueError:
        return True
    return not (a.is_private or a.is_loopback or a.is_link_local or a.is_unspecified or a.is_multicast or a.is_reserved)


def ssh_of(d):
    """(host, port) of the pod's own sshd on 22/tcp, (None, None) while it has none: REST v2's runtime.ports (private 22, tcp, its
    public port and ip - get-a-pod), else ssh.direct {host, port}, else REST v1's publicIp + portMappings {"22": port}"""
    d = d if isinstance(d, dict) else {}
    rt = d.get("runtime") if isinstance(d.get("runtime"), dict) else {}
    for p in rt.get("ports") or []:
        if (isinstance(p, dict) and _int(p.get("private")) == 22 and str(p.get("type") or "tcp").lower() == "tcp"
                and _int(p.get("public")) and _public(p.get("ip"))):
            return str(p["ip"]).strip(), _int(p["public"])
    ssh = d.get("ssh") if isinstance(d.get("ssh"), dict) else {}
    dr = ssh.get("direct") if isinstance(ssh.get("direct"), dict) else {}
    if _int(dr.get("port")) and _public(dr.get("host")):
        return str(dr["host"]).strip(), _int(dr["port"])
    pm = d.get("portMappings") if isinstance(d.get("portMappings"), dict) else {}
    if _int(pm.get("22")) and _public(d.get("publicIp")):
        return str(d["publicIp"]).strip(), _int(pm["22"])
    return None, None


def status_of(d):
    """the pod's state word: REST v2's "status" (the actual state), REST v1's "desiredStatus" when that is all there is"""
    d = d if isinstance(d, dict) else {}
    return str(d.get("status") or d.get("desiredStatus") or "").upper()


class RunPod(Provider):
    name, label = "runpod", "RunPod"

    def __init__(self, key, base=None, gql=None):
        super().__init__(key, base or API)
        self.gql = gql or GQL

    def check(self):
        self._req("GET", f"{self.base}/pods?limit=1")

    def balance(self):
        """the account's balance in USD (read-only GraphQL, the key only in the header) - None when the answer has no clientBalance"""
        _, d = self._req("POST", self.gql, {"query": _QB})
        d = d if isinstance(d, dict) else {}
        me = (d.get("data") or {}).get("myself") if isinstance(d.get("data"), dict) else None
        v = me.get("clientBalance") if isinstance(me, dict) else None
        if v is None:
            errs = " ".join(str((e or {}).get("message") or "") for e in d.get("errors") or [] if isinstance(e, dict))
            if _DENIED.search(errs):                       # (a 200 with a GraphQL error: the key may not read GraphQL)
                raise BadKey("RunPod did not show the balance to this key (it needs GraphQL API = Read/Write)")
            return None
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    def _server_error(self, status, data, method, url):
        """RunPod's 5xx "no instances currently available" on the create call = no machine fits right now: NoCapacity (taken -
        nothing was made). Every other 5xx, and that text on any other call: the base rule (ProviderDown)"""
        if method == "POST" and url == f"{self.base}/pods" and no_instances(data):
            return NoCapacity("RunPod has no free machine for it right now", status=status, taken=True)
        e = super()._server_error(status, data, method, url)
        e.status = status                                  # (an ANSWER, never a connection that failed - _gpu_list tells them apart)
        return e

    def offers(self, need):
        return self._gpu_list(_Q, need, MIN_VCPU, MIN_RAM_GB)

    def wide_offers(self, need):
        """video-time item 11: the WIDE_CARDS (RTX 3090, L40S) made with the 16+ vCPU / 64 GB floor - the SAME price list asked with
        that floor (lowestPrice's stock is then the stock of the machines that have it) -> [Offer wide True] ("runpod:<card>@16",
        "<card> (16+ vCPU)"), [] when neither is free. Its own call (never inside the regular list: a refusal here must never cost
        a member the regular offers - studio/cloud.py asks it fail-soft)"""
        return self._gpu_list(price_query(WIDE_VCPU, WIDE_RAM_GB), need, WIDE_VCPU, WIDE_RAM_GB, cards=WIDE_CARDS)

    def _gpu_list(self, query, need, vcpu, ram_gb, cards=None):
        """one GraphQL price list -> its NVENC offers in Secure Cloud stock, cheapest first. Each carries the create's floor (min_vcpu
        / min_ram_gb - create_body sends it). Asked with the card's own size first (lowestPrice's minVcpu / minMemory - the
        module header): an offer whose answer has both carries them as vcpu / ram_gb (size "offer": the least a pod made with
        that floor gets - never under the floor); else vcpu / ram_gb are that floor (size "floor" - the pod's record says its
        real size after the create: _box). A GraphQL that refuses the two fields: the query as before (`query`), at once.
        cards: only these GPU ids - the 16+ vCPU line (wide)"""
        d = None
        if _SIZES["ok"]:
            try:
                _, d = self._req("POST", self.gql, {"query": price_query(vcpu, ram_gb, sizes=True)})
            except NoCapacity:                             # (a 4xx other than 401 / 402 / 403 / 429: a schema without the two fields -
                _SIZES["ok"], d = False, None              # this process never asks them again)
            except ProviderDown as e:                      # (a 5xx ANSWER to it: the query as before, this time only - RunPod down
                if not getattr(e, "status", None):        # answers that one 5xx too and it is raised as before; a connection that
                    raise                                  # failed / no answer: raised at once, never a 2nd call)
                d = None
            if d is not None and not _gql_list(d):         # (a 200 that refuses: errors, no list - the same when its errors name them)
                if _SIZE_FIELDS.search(json.dumps((d or {}).get("errors") if isinstance(d, dict) else d)[:2000]):
                    _SIZES["ok"] = False
                d = None
        if d is None:
            _, d = self._req("POST", self.gql, {"query": query})
        out = []
        for g in ((d or {}).get("data") or {}).get("gpuTypes") or []:
            gid = g.get("id") or ""
            if not nvenc_card(gid) or not nvenc_card(g.get("displayName") or gid) or (cards is not None and gid not in cards):
                continue
            lp = g.get("lowestPrice") or {}
            price = lp.get("uninterruptablePrice") or g.get("securePrice")
            stock = str(lp.get("stockStatus") or "")
            if not price or not stock or stock.lower() in ("none", "null", "unavailable"):
                continue                                   # not rentable in Secure Cloud right now
            disk = int(need.get("disk_gb") or 40)
            wide = cards is not None
            # the card's own size in the list (minVcpu / minMemory: both, or neither counts) - never under the floor the create asks
            sv, sr = _size_num(lp.get("minVcpu"), SIZE_MAX_VCPU, whole=True), _size_num(lp.get("minMemory"), SIZE_MAX_RAM_GB)
            own = bool(sv and sr)
            out.append(Offer(id=f"runpod:{gid}" + (WIDE_TAG if wide else ""), provider="runpod",
                             gpu=(g.get("displayName") or gid) + (f" ({WIDE_VCPU}+ vCPU)" if wide else ""), gpu_id=gid,
                             vcpu=max(int(vcpu), sv) if own else vcpu, ram_gb=max(float(ram_gb), sr) if own else ram_gb,
                             min_vcpu=vcpu, min_ram_gb=ram_gb, size="offer" if own else "floor", usd_h=round(float(price), 4),
                             disk_usd_h=disk * DISK_USD_GB_H, inet_up_usd_gb=0.0, inet_down_usd_gb=0.0, stock=stock, disk_gb=disk,
                             **({"wide": True} if wide else {})))
        return sorted(out, key=lambda o: o["usd_h"])

    def cpu_offers(self, need, sizes=CPU_SIZES):
        """the processor-only boxes (LOCKED - studio/cloud.py asks only while cpu_open()): general purpose at cloudprov.CPU_SIZES,
        cheapest first - the price from RunPod's REST catalog, else its GraphQL list, else the CEILING (see the block above the
        class). self.cpu_source = which one answered, self.cpu_why = why the others were not used (tools/cloud_cpu_probe.py prints
        both - its `sizes` are the smallest pods: a render never asks for other sizes); a provider that cannot be reached raises as
        offers() does"""
        disk = int(need.get("disk_gb") or 40)
        self.cpu_why = []
        try:
            out = []
            for n in sizes:
                _, d = self._req("GET", f"{self.base}/catalog/cpus?" + urlencode({"include": "AVAILABILITY", "product": "POD",
                                                                                  "vcpuCount": n}))
                out += catalog_offers(d, n, disk, sizes)
            self.cpu_source = "catalog"
            return sorted(out, key=lambda o: o["usd_h"])
        except (BadKey, NoCapacity, ProviderDown) as e:   # 403: no catalog:read on the key; a 4xx; a shape the studio does not know
            if getattr(e, "unreachable", False):
                raise
            self.cpu_why.append(f"catalog: {e}")
        try:
            _, d = self._req("POST", self.gql, {"query": cpu_gql_query(sizes)})
            out = gql_cpu_offers(d, disk, sizes)
            if out:
                self.cpu_source = "graphql"
                return sorted(out, key=lambda o: o["usd_h"])
            self.cpu_why.append(f"graphql: no plausible price for {CPU_GQL_FLAVOR}")
        except (BadKey, NoCapacity, ProviderDown) as e:
            if getattr(e, "unreachable", False):
                raise
            self.cpu_why.append(f"graphql: {e}")
        self.cpu_source = "ceiling"
        return sorted(ceiling_offers(disk, sizes), key=lambda o: o["usd_h"])

    def raw(self, box_id):
        """the pod's own record (GET /v2/pods/{id}, read-only) -> dict, None when it is gone - tools/cloud_cpu_probe.py reports what
        a CPU pod shows (its cost, cpu {vcpuCount, memory}, runtime.ports, ssh.direct)"""
        code, d = self._req("GET", f"{self.base}/pods/{_pid(box_id)}", ok404=True)
        return d if code != 404 and isinstance(d, dict) else None

    def create_body(self, offer, spec):
        """the REST v2 create body (create-a-pod) - see the module header for every field and every field it never has. A
        processor-only box (LOCKED, kind "cpu"): "cpu": {id, vcpuCount} INSTEAD of "gpu" (exactly one of the two), all else the same"""
        env = {str(k): str(v) for k, v in dict(spec.get("env") or {}, BOX_PROVIDER="runpod").items()}
        if offer_kind(offer) == "cpu":
            return {"name": spec["label"], "image": spec["image"], "cloud": "SECURE",
                    "cpu": {"id": str(offer["cpu_id"]), "vcpuCount": int(offer["vcpu"])},
                    "disk": int(spec["disk_gb"]), "ports": ["22/tcp"], "env": env}
        # the box floor: the offer's own (the 16+ vCPU line: 16 / 64 - its price list was asked with it), else MIN_VCPU / MIN_RAM_GB
        return {"name": spec["label"], "image": spec["image"], "cloud": "SECURE",
                "gpu": {"id": offer["gpu_id"], "count": 1, "minVcpuCountPerGpu": int(offer.get("min_vcpu") or MIN_VCPU),
                        "minRamPerGpu": int(offer.get("min_ram_gb") or MIN_RAM_GB)},
                "disk": int(spec["disk_gb"]), "ports": ["22/tcp"], "env": env}

    def create(self, offer, spec):
        body = self.create_body(offer, spec)
        # (no "allowedCudaVersions": it matched no machine through REST v1 - every create "no instances", 2026-11-14; the box's NVENC
        # test guards the driver. No "mounts": no volume - nothing outlives the pod. No "startSsh": the image's own sshd on 22/tcp
        # takes the run's key - RunPod's would want the account's keys. No entrypoint / cmd / args: the image's own ENTRYPOINT arms
        # the watchdog)
        try:
            code, d = self._req("POST", f"{self.base}/pods", body, timeout=60)
        except NoCapacity as e:
            st = getattr(e, "status", None)
            if getattr(e, "taken", False):                 # a 5xx in RunPod's "no instances ... available" words (_server_error)
                raise no_free(offer, st) from None
            if st == 400:                                  # v2: "could not be placed" (no capacity code - only its detail)
                raise no_free(offer, 400, getattr(e, "detail", "")) from None
            raise
        except BadKey as e:
            if getattr(e, "status", None) == 403:          # (REST v1, 2026-11-14: GraphQL read-only + REST Pods Read/Write -> 403)
                det = str(getattr(e, "detail", "") or "").strip()[:160]
                raise BadKey(RIGHTS_403 + (f" (RunPod: {det})" if det else ""), status=403) from None
            raise
        if code == 202:                                    # a queued pod - never asked for (no "queue"): it may deploy later
            raise ProviderDown("RunPod queued the pod instead of making it (HTTP 202) - looking for it")
        pid = (d or {}).get("id") if isinstance(d, dict) else None
        if not pid:                                        # a 2xx without its id: a pod may exist - the run looks for it by label
            raise ProviderDown("RunPod's answer had no pod id - looking for the pod it may have made")
        return str(pid)

    def _box(self, d):
        st = status_of(d)
        host, port = ssh_of(d)
        state = ("gone" if st == "TERMINATED" else "failed" if st in ("EXITED", "ERROR") else
                 "running" if st == "RUNNING" and host and port else "starting")
        usd = d.get("cost") if d.get("cost") is not None else d.get("costPerHr")
        cpu = d.get("cpu") if isinstance(d.get("cpu"), dict) else {}       # (a CPU pod's {id, vcpuCount, memory} - get-a-pod)
        # a GPU pod's own size in its record (2026-11-23, two real pods: "gpu": {"count": 1, "id": "NVIDIA A40", "memory": 50,
        # "vcpuCount": 9} - memory = the POD's RAM in GB, its cgroup limit in bytes; vcpuCount = RUNPOD_CPU_COUNT inside it)
        gpu = d.get("gpu") if isinstance(d.get("gpu"), dict) else {}
        size = ({"kind": "cpu", "vcpu": _int(cpu.get("vcpuCount")), "ram_gb": cpu.get("memory")} if cpu else
                {"vcpu": None if isinstance(gpu.get("vcpuCount"), bool) else _int(gpu.get("vcpuCount")),
                 "ram_gb": _gb(gpu.get("memory"))} if gpu else {})
        return Box(id=str(d.get("id")), label=d.get("name") or "", state=state, ssh=(host, port) if host and port else None,
                   usd_h=usd, created=d.get("startedAt") or d.get("createdAt") or d.get("lastStartedAt") or "", raw_status=st,
                   **size)

    def get(self, box_id):
        code, d = self._req("GET", f"{self.base}/pods/{_pid(box_id)}", ok404=True)
        if code == 404 or not isinstance(d, dict):
            return Box(id=str(box_id), state="gone", ssh=None)
        return self._box(d)

    def find(self, prefix=PREFIX):
        rows, cursor, seen = [], None, set()
        for _ in range(MAX_PAGES):
            _, d = self._req("GET", f"{self.base}/pods" + (f"?{urlencode({'cursor': cursor})}" if cursor else ""))
            if isinstance(d, list):                        # (REST v1's bare list)
                rows += d
                break
            if not isinstance(d, dict) or not isinstance(d.get("pods"), list):
                raise ProviderDown("RunPod's pod list came back in a shape the studio does not know - it cannot tell which pods exist")
            rows += d["pods"]
            pg = d.get("pagination") if isinstance(d.get("pagination"), dict) else {}
            if not pg.get("hasNextPage"):
                break
            cursor = pg.get("nextCursor")
            if not cursor or cursor in seen:
                raise ProviderDown("RunPod's pod list did not say where its next page is - it cannot tell which pods exist")
            seen.add(cursor)
        else:
            raise ProviderDown(f"RunPod's pod list did not end after {MAX_PAGES} pages")
        return [self._box(p) for p in rows if isinstance(p, dict) and str(p.get("name") or "").startswith(prefix)
                and status_of(p) != "TERMINATED"]

    def destroy(self, box_id):
        pid = _pid(box_id)
        try:
            self._req("POST", f"{self.base}/pods/{pid}/action", {"action": "terminate"}, ok404=True, timeout=30)
        except NoCapacity:                                 # the action refused (another 4xx, e.g. 409): the same terminate as DELETE
            self._req("DELETE", f"{self.base}/pods/{pid}", ok404=True, timeout=30)
        return True
