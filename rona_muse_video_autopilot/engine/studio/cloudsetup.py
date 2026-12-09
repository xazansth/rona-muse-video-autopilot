# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLOUD RENDER SETUP - where the member stands on the way from no account to a working key (2026-11-13, the owner: "HOW TO ADD
runpod credit, this should be a workflow and you should guide"). One answer for `python -m studio.cloud setup [--provider P]`,
GET /api/cloudsetup (app/cloudexport_api.py) and the numbered guide inside the home page's Cloud render keys box (#cloudkeys).

BEHIND THE SAME LOCK as Cloud render (studio/cloud.py unlocked()): while locked setup_state() is {"locked": True} and nothing else -
no key read, no provider call (the CLI prints cloud.LOCKED_MSG, the page keeps the keys box - and so the guide - hidden).
Vast.ai's own lock (cloud.provider_open, until its real test): setup_state("vast") answers RunPod's guide, and the CLI's
`setup --provider vast` refuses with cloud.VAST_LOCKED_MSG.

  setup_state(provider="runpod") -> {locked, provider, label, mask, steps, balance_usd, next, code, say}
  steps, in this order - each {id, done: True | False | None (cannot tell), code (the page's words), note (plain English: the CLI
  and Claude), url (the provider's own page)}:
    account  an account exists - known once a key is saved and accepted (before: the member makes one / signs in THEMSELVES)
    credit   the balance is above $0 - RunPod: read-only GraphQL myself.clientBalance, a warning under LOW_USD; Vast.ai: not shown
             here (its own Billing page). The member pays on the provider's own Billing page, never in the studio (RunPod: its
             own "Auto-pay" OFF, so the balance is the hard limit)
    key      saved in .env (studio/cloudkeys.py) and the provider's read-only check accepts it (RunPod: also its balance read -
             the key needs GraphQL API = Read/Write: the prices and the balance read GraphQL, and RunPod checks every pod create
             against it - a GraphQL read-only key got 403 on create, 2026-11-14). Reads cannot see that write right (a GraphQL
             Read Only key lists pods and reads the balance - review 2026-11-14: the guide said ALL SET for it), and the guide never
             tries a create: its RunPod notes say the first run checks it, and a run whose RunPod create answered 403 marks THAT
             key (note_create: <cloud home>/key_rights.json, cloudkeys.fingerprint - never the key) -> key [ ] "nographql" until
             another key is saved or a create with it works
    ready    all of the above + this PC's OpenSSH client: a ready video's card shows Render on a rented GPU with a free quote first.
             A balance read that FAILED (rate / offline / error) holds it back (ready [ ] with that code - "All set!" after a
             blip told a $0 member they were done); only a balance the provider does not show ("unknown") is not blocking
  next = the first step that is not done (None: all set), code = that step's code ("ready" when all set), say = the next thing to do
  (+ the provider's page when the member fixes it there: ACT).
At most two read-only calls (check + balance), none without a saved key. Never in the answer: the key (cloudkeys.mask at most), a
stack trace, a provider's text unscrubbed. Claude never types a card number, a password or a key and never reads the key."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

import json, os, time

from studio import cloudkeys as CK
from studio import cloudprov as CP

LOW_USD = 2.0                                   # under this the credit step warns (a 20-minute video: about $0.20-0.65)
LINKS = {   # the providers' OWN pages - the member signs in, pays and makes the key there, in their own browser (RunPod: its
    #         console, docs.runpod.io "Manage credentials" 2026-11 - the keys live on the Credentials page, API Keys tab; the old
    #         www.runpod.io/console/... links only redirect, and /user/settings no longer holds the keys)
    "runpod": {"account": "https://console.runpod.io/signup", "credit": "https://console.runpod.io/user/billing",
               "key": "https://console.runpod.io/user/credentials"},
    "vast": {"account": "https://cloud.vast.ai/", "credit": "https://cloud.vast.ai/billing/", "key": "https://cloud.vast.ai/manage-keys/"},
}
ACT = ("nokey", "zero", "refused", "nographql")    # the codes the member fixes on the provider's page (its link is shown); offline /
#                                                   rate / error = their internet or a minute's wait - no link
# RunPod's words (docs.runpod.io "Manage credentials": the Credentials page, "the API Keys tab", "Create API Key", All / Restricted /
# Read Only; a Restricted key sets each Runpod API: GraphQL API, REST API, Serverless endpoints). Older RunPod pages still say
# Settings -> API Keys: both named. GraphQL = the prices + the balance (read) AND RunPod's check of every pod create (Read/Write:
# a key with GraphQL read-only + REST Pods Read/Write got 403 on every create, 2026-11-14), REST = the pods only (REST v2
# /v2/pods since 2026-11-16 - RunPod retired v1 on 2026-11-15; studio/cloudprov/runpod.py)
RIGHTS = {"runpod": "Credentials -> API Keys tab -> Create API Key (older RunPod pages: Settings -> API Keys) -> Restricted, with "
                    "only GraphQL API = Read/Write and REST API = Pods Read/Write (nothing else - RunPod checks pod creation "
                    "against the GraphQL right; your balance, with Auto-pay off, stays the hard limit). These rights let the key "
                    "manage your whole RunPod account, not only the studio's pods: keep it secret, and delete it on the API Keys "
                    "tab when you stop using cloud render",
          "vast": "Keys -> New -> only instance_read, instance_write and misc"}
# RunPod's GraphQL API = Read/Write is its whole legacy API (every pod of the member, volumes, endpoints, templates, account settings
# such as the SSH public key) - "(nothing else)" alone read as a pods-only key (review 2026-11-14)
BLIP = ("rate", "offline", "error")                # a balance read that failed: wait and check again - never "all set"
# the guide only READS with a RunPod key (its pods, the balance): the right to make a pod is checked by RunPod at the first run
POD_RIGHT = ("RunPod checks the key's right to make a pod (GraphQL API = Read/Write) only at the first run: if that run says HTTP 403, "
             "make a new key (step 3)")


def _rights_file():
    from studio import cloudssh
    return os.path.join(cloudssh.home(), "key_rights.json")


def _marks():
    try:
        with open(_rights_file(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def note_create(provider, refused):
    """a run's create with the saved key (studio/cloud.py rent): refused=True after RunPod's 403 (RIGHTS_403 - its GraphQL API is
    not Read/Write) marks THIS key - the guide then shows key [ ] "nographql"; refused=False (a create that worked) clears the mark.
    Kept as cloudkeys.fingerprint (one-way) in <cloud home>/key_rights.json - never the key; another key saved = not marked"""
    fp = CK.fingerprint(provider)
    d = _marks()
    if refused and fp:
        d[provider] = {"fp": fp, "at": int(time.time())}
    elif provider in d:
        d.pop(provider)
    else:
        return
    p = _rights_file()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, p)


def create_refused(provider):
    """True when the last run's create with THIS saved key was refused with 403 (note_create) - never raises (the guide)"""
    try:
        fp = CK.fingerprint(provider)
        return bool(fp) and (_marks().get(provider) or {}).get("fp") == fp
    except Exception:                                # noqa: BLE001
        return False


def _step(sid, done, code, note, url=None):
    return {"id": sid, "done": done, "code": code, "note": CK.scrub(note), "url": url}


def _local_ok():
    """(ok, code, plain why) - what this PC itself needs for a real box (the run's own readiness checks the same). Under the fake
    provider: ok, unless RONA_CLOUD_FAKE_LOCAL=1 (the selftest's ready-step checks run the real ones)"""
    if CP.fake_on() and not _yo.environ.get("RONA_CLOUD_FAKE_LOCAL"):
        return True, "ok", ""
    try:
        from studio import cloud as C, cloudssh
        tok, miss = cloudssh.tools_found()
        if not tok:
            return False, "nossh", (f"this PC has no {' / '.join(miss)} - Windows: Settings -> System -> Optional features -> "
                                    "OpenSSH Client")
        if not C.IMAGE_PUBLISHED:
            return False, "noimage", "the Cloud render image is not published yet (Rona) - render on this PC for now"
    except Exception:                                # noqa: BLE001 - never a stack trace in the guide
        return False, "error", "could not check this PC's OpenSSH client"
    return True, "ok", ""


def setup_state(provider="runpod"):
    """the guide's state (see the module header) - locked: {"locked": True}, no key read, no provider call"""
    from studio import cloud as C
    if not C.unlocked():
        return {"locked": True}
    # a provider that is not open (Vast.ai until its own real test - cloud.provider_open) gets RunPod's guide: no Vast.ai key check,
    # no "All set - your Vast.ai key works!" for a provider no run may rent at (the CLI's setup --provider vast refuses)
    provider = provider if provider in CK.NAMES and C.provider_open(provider) else "runpod"
    lb, ln = CK.LABEL[provider], LINKS[provider]
    key = CK.get(provider)
    mask = CK.mask(key) if key else ""
    bal = None
    if not key:
        acc = _step("account", False, "nokey", f"make a free {lb} account and sign in - you do it yourself, in your own browser "
                    "(already have one? go on with the credit and the key)", ln["account"])
        cred = _step("credit", False, "nokey", f"add credit on {lb}'s own Billing page (pay there with your card, never in the studio; "
                     + ("$10 is plenty to start) - Vast.ai's balance is not shown here: check it on its own Billing page"
                        if provider == "vast" else
                        "$10 is plenty to start, Auto-pay OFF) - the balance shows here once your key is saved"), ln["credit"])
        kst = _step("key", False, "nokey", f"no {lb} key saved yet: create one ({RIGHTS[provider]}), copy it and paste it in the "
                    "Cloud render keys box on HOME (never in a chat)", ln["key"])
    else:
        prov, why = None, None
        try:
            prov = CP.get_provider(provider)
            prov.check()
        except CP.BadKey:
            why = ("refused", f"your saved {lb} key ({mask}) was refused - it was deleted or mistyped: create a new one "
                              f"({RIGHTS[provider]}) and paste it in the Cloud render keys box")
        except CP.RateLimited:
            why = ("rate", f"{lb} says too many requests - wait a minute, then check again")
        except CP.ProviderDown as e:                 # (.unreachable: the name did not resolve / no connection - 2026-11-16)
            why = ("offline", f"your key is saved ({mask}) but {lb} "
                              + ("could not be reached" if getattr(e, "unreachable", False) else "did not answer")
                              + " - check your internet, then check again")
        except CP.CloudError as e:
            why = ("error", f"{lb} could not check your key right now ({str(e)[:120]}) - check again in a minute")
        except Exception as e:                       # noqa: BLE001 - plain words, never a stack trace
            why = ("error", f"could not check your {lb} key right now ({type(e).__name__}) - check again in a minute")
        if why:
            acc = _step("account", None, "unknown", f"not confirmed yet - the studio sees your {lb} account once a working key is saved",
                        ln["account"])
            cred = _step("credit", None, "unknown", f"not shown yet - the balance shows once {lb} accepts your key", ln["credit"])
            kst = _step("key", False, why[0], why[1], ln["key"])
        else:
            acc = _step("account", True, "ok", f"your {lb} account works (your key {mask} was accepted)", ln["account"])
            kst = _step("key", True, "ok", f"your {lb} key {mask} is saved and accepted " + (
                        "(read-only checks: your pods and the balance - RunPod checks its right to make a pod, GraphQL API = "
                        "Read/Write, only when the first run makes one)" if provider == "runpod" else "(one read-only check)"),
                        ln["key"])
            try:
                bal = prov.balance()
                if bal is None:
                    cred = _step("credit", None, "unknown",
                                 (f"the balance is not shown for {lb} - check it on its own Billing page" if provider == "vast" else
                                  f"{lb} did not show the balance - check it on its own Billing page"), ln["credit"])
                elif bal <= 0:
                    cred = _step("credit", False, "zero", f"your {lb} balance is ${bal:.2f} - add credit on {lb}'s own Billing page "
                                 "(pay there with your card, never in the studio; $10 is plenty to start, Auto-pay OFF)",
                                 ln["credit"])
                elif bal < LOW_USD:
                    cred = _step("credit", True, "low", f"your {lb} balance is ${bal:.2f} - enough for a short video, but add a little "
                                 "more before a long one (a 20-minute video is about $0.20-0.65)", ln["credit"])
                else:
                    cred = _step("credit", True, "ok", f"your {lb} balance is ${bal:.2f} - plenty to start (a 20-minute video is about "
                                 "$0.20-0.65)", ln["credit"])
            except CP.BadKey:
                cred = _step("credit", None, "unknown", f"{lb} did not show the balance to this key", ln["credit"])
                kst = _step("key", False, "nographql", f"your key {mask} works for pods but may not read the balance or the prices: "
                            f"create a new one ({RIGHTS[provider]}) and paste it in the Cloud render keys box", ln["key"])
            except CP.RateLimited:
                cred = _step("credit", None, "rate", f"{lb} says too many requests - check the balance again in a minute", ln["credit"])
            except CP.ProviderDown:
                cred = _step("credit", None, "offline", f"{lb} did not answer for the balance - check again in a minute", ln["credit"])
            except Exception as e:                   # noqa: BLE001
                cred = _step("credit", None, "error", f"could not read the balance right now ({type(e).__name__})", ln["credit"])
            if provider == "runpod" and create_refused(provider):    # the last run's create with THIS key: 403 (note_create)
                kst = _step("key", False, "nographql", f"RunPod refused to make a pod with your key {mask} at the last run (HTTP "
                            "403) - its GraphQL API is not Read/Write: create a new one "
                            f"({RIGHTS[provider]}) and paste it in the Cloud render keys box", ln["key"])
            bal = round(float(bal), 2) if isinstance(bal, (int, float)) else None
    if acc["done"] and kst["done"] and cred["done"] is not False and cred["code"] not in BLIP:
        lok, lcode, lwhy = _local_ok()
        rdy = (_step("ready", True, "ok", "on a video whose edit is ready, Render on a rented GPU shows the graphics card, the "
                     "minutes and the price before anything is rented (the quote is free)"
                     + (f" - {POD_RIGHT}" if provider == "runpod" else "")) if lok else
               _step("ready", False, lcode, lwhy))
    elif acc["done"] and kst["done"] and cred["code"] in BLIP:     # the balance read failed: credit stays [?], ready waits for it
        rdy = _step("ready", False, cred["code"], cred["note"])
    else:
        rdy = _step("ready", False, "wait", "not yet - finish the steps above")
    steps = [acc, cred, kst, rdy]
    nxt = next((s for s in steps if s["done"] is False), None)
    return {"locked": False, "provider": provider, "label": lb, "mask": mask, "steps": steps, "balance_usd": bal,
            "next": nxt["id"] if nxt else None, "code": nxt["code"] if nxt else "ready",
            "say": nxt["note"] + (f" -> {nxt['url']}" if nxt.get("url") and nxt["code"] in ACT else "") if nxt else rdy["note"]}


TITLE = {"account": "Account", "credit": "Credit", "key": "Key", "ready": "Ready"}


def lines(st):
    """the plain checklist of `python -m studio.cloud setup`: [x] / [ ] / [?] + one line each, the official link of the next step"""
    if st.get("locked"):
        return []
    out = [f"[cloud] Set up cloud render with {st['label']} - step by step:"]
    for i, s in enumerate(st["steps"], 1):
        box = "[x]" if s["done"] is True else "[ ]" if s["done"] is False else "[?]"
        out.append(f"  {box} {i}. {TITLE[s['id']]}: {s['note']}")
        if s["id"] == st.get("next") and s.get("url") and s["code"] in ACT:
            out.append(f"         open: {s['url']}")
    out.append(f"NEXT: {st['say']}" if st.get("next") else f"ALL SET: {st['say']}")
    if st.get("code") in ACT:
        out.append("  (the member signs in, pays and creates the key THEMSELVES on that page - then run setup again)")
    return [CK.scrub(x) for x in out]
