# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Vast.ai (the second Cloud render provider) - verified hosts, on-demand (never interruptible: an outbid box would stop mid-render),
one GPU. Built from Vast.ai's public docs (docs.vast.ai, read 2026-11-13) and NOT yet run against the real API: the one paid test
(Rona's go) checks it first - especially runtype "args" with "-p 22:22" (our image's own entrypoint and sshd). Until it passes,
Vast.ai is LOCKED for members (studio/cloud.py VAST_UNLOCKED / provider_open: never quoted, rented or fallen back to; a tester's
RONA_CLOUD_VAST_UNLOCK=1 opens it for that test).

  offers    POST https://console.vast.ai/api/v0/bundles/  {verified, rentable, rented: false, num_gpus: 1, reliability >= 0.98,
            direct_port_count >= 1, cpu_cores_effective >= 8, cpu_ram >= 24 GB, disk_space, inet_up / inet_down >= 200 Mbit/s,
            cuda_max_good >= 12.4, type: ondemand, order dph_total}  -> offers [{id, gpu_name, dph_total, cpu_cores_effective,
            cpu_ram (MB), inet_up_cost / inet_down_cost ($ / GB), storage_cost ($ / GB / month)}]
  create    PUT /asks/{offer id}/  {image, label, disk, runtype: "args", env: "-p 22:22 -e K=V ...", cancel_unavail: true,
            target_state: running}  -> {success, new_contract = the instance id}
  get       GET /instances/{id}/  -> {instances: {actual_status, public_ipaddr, ports {"22/tcp": [{HostPort}]}, dph_total, label}}
  find      GET /instances/  filtered here by our label prefix
  destroy   DELETE /instances/{id}/  (404 = already gone). Never "stop": a stopped Vast instance still bills its disk.
Inside the box Vast injects CONTAINER_ID and an instance-scoped CONTAINER_API_KEY: the box deletes itself with that one.
Vast bills the network too (inet_up_cost / inet_down_cost per GB): the estimate counts it. A member's clips sit on a stranger's
computer until the box is deleted - the confirm box says so for Vast.ai."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re

from studio.cloudprov import (MIN_CUDA, MIN_RAM_GB, MIN_VCPU, PREFIX, Box, NoCapacity, Offer, Provider, nvenc_card)

BASE = "https://console.vast.ai/api/v0"


def _envstr(env):
    """Vast's Docker-flag env string. Every value we send is made of [A-Za-z0-9_.:/=+-] only (the ssh keys go base64), because
    the string is split on spaces - a value with a space, a quote or a $ would be refused rather than mangled"""
    parts = ["-p 22:22"]
    for k, v in env.items():
        v = str(v)
        if not re.fullmatch(r"[A-Za-z0-9_.:/=+@,-]*", v) or not re.fullmatch(r"[A-Z0-9_]+", k):
            raise ValueError(f"env {k} holds a character Vast.ai's env string cannot carry")
        parts.append(f"-e {k}={v}")
    return " ".join(parts)


class Vast(Provider):
    name, label = "vast", "Vast.ai"

    def __init__(self, key, base=None):
        super().__init__(key, base or BASE)

    def check(self):
        self._req("GET", f"{self.base}/instances/")

    def balance(self):
        """not shown for Vast.ai: this module calls no current-user endpoint (the setup guide sends the member to Vast.ai's own
        Billing page instead) - None, no call"""
        return None

    def offers(self, need):
        disk = int(need.get("disk_gb") or 40)
        q = {"verified": {"eq": True}, "rentable": {"eq": True}, "rented": {"eq": False}, "num_gpus": {"eq": 1},
             "reliability": {"gte": 0.98}, "direct_port_count": {"gte": 1}, "cpu_cores_effective": {"gte": MIN_VCPU},
             "cpu_ram": {"gte": MIN_RAM_GB * 1024}, "disk_space": {"gte": disk}, "inet_up": {"gte": 200}, "inet_down": {"gte": 200},
             "cuda_max_good": {"gte": MIN_CUDA}, "type": "ondemand", "order": [["dph_total", "asc"]], "limit": 64}
        _, d = self._req("POST", f"{self.base}/bundles/", q)
        out = []
        for o in (d or {}).get("offers") or []:
            name = o.get("gpu_name") or ""
            if not nvenc_card(name) or int(o.get("num_gpus") or 1) != 1:
                continue
            ram = float(o.get("cpu_ram") or 0) / 1024
            out.append(Offer(id=f"vast:{o.get('id')}", provider="vast", gpu=name, gpu_id=str(o.get("id")),
                             vcpu=int(float(o.get("cpu_cores_effective") or MIN_VCPU)), ram_gb=round(ram, 1),
                             usd_h=round(float(o.get("dph_total") or 0), 4),
                             disk_usd_h=disk * float(o.get("storage_cost") or 0) / 730,
                             inet_up_usd_gb=float(o.get("inet_up_cost") or 0), inet_down_usd_gb=float(o.get("inet_down_cost") or 0),
                             stock="offer", disk_gb=disk))
        return sorted([o for o in out if o["usd_h"] > 0], key=lambda o: o["usd_h"])

    def create(self, offer, spec):
        # only fields of Vast's create-instance reference ("client_id" is not in it); env is ONE string of Docker flags, not an object
        body = {"image": spec["image"], "label": spec["label"], "disk": int(spec["disk_gb"]),
                "runtype": "args", "env": _envstr(dict(spec.get("env") or {}, BOX_PROVIDER="vast")), "cancel_unavail": True,
                "target_state": "running"}
        _, d = self._req("PUT", f"{self.base}/asks/{offer['gpu_id']}/", body, timeout=60)
        cid = (d or {}).get("new_contract")
        if not (d or {}).get("success") or not cid:
            raise NoCapacity("Vast.ai rented nothing (the offer was taken)", taken=True)
        return str(cid)

    def _box(self, d):
        st = str(d.get("actual_status") or "").lower()
        ip = d.get("public_ipaddr")
        port = None
        for m in ((d.get("ports") or {}).get("22/tcp") or []):
            if str(m.get("HostPort") or "").isdigit():
                port = int(m["HostPort"])
                break
        state = ("running" if st == "running" and ip and port else
                 "failed" if st in ("exited", "unknown", "offline") else "starting")
        return Box(id=str(d.get("id")), label=d.get("label") or "", state=state, ssh=(ip, port) if ip and port else None,
                   usd_h=d.get("dph_total"), created=d.get("start_date") or "", raw_status=st)

    def get(self, box_id):
        code, d = self._req("GET", f"{self.base}/instances/{box_id}/", ok404=True)
        inst = (d or {}).get("instances") if isinstance(d, dict) else None
        if code == 404 or not inst:
            return Box(id=str(box_id), state="gone", ssh=None)
        return self._box(dict(inst, id=inst.get("id") or box_id))

    def find(self, prefix=PREFIX):
        _, d = self._req("GET", f"{self.base}/instances/")
        return [self._box(i) for i in (d or {}).get("instances") or [] if str(i.get("label") or "").startswith(prefix)]

    def destroy(self, box_id):
        self._req("DELETE", f"{self.base}/instances/{box_id}/", ok404=True, timeout=30)
        return True
