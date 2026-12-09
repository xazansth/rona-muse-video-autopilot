# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLOUD RENDER: a long-form video's heavy render runs on a GPU box the member rents with THEIR OWN RunPod (first) or Vast.ai (second)
key - not on their PC (members' overheating / blue screens while rendering; Macs and PCs without NVIDIA; long videos).

UNLOCKED FOR EVERY MEMBER since 2026-11-14 (the owner: "Yes, unlock it"), after every real test passed on the owner's RunPod account
that day: a console render ($0.06, the same video as a local render, SSIM 0.995), the box deleting itself 23.4 min after a simulated
PC crash, and the page's flow (the setup guide with a real key, the card's quote, the confirm box, a live price change -> requote, an
A40 render from the page, $0.12). Its What's new entry is library/whatsnew.json's "cloud-render-unlocked" (on top).
HISTORY - the lock (2026-11-13 .. 2026-11-14, the owner: "those features are private or add a locked button on that section we will
unlock it when all of the tests are ready"). It is kept as a switch for a future lock: UNLOCKED below, or - only while UNLOCKED is
False - a tester's RONA_CLOUD_UNLOCK=1 (.env first, then the environment - netproxy._get, like the PC switches; the builder's / Rona's
PC only); every place asks unlocked(). While locked: the page shows a greyed "Render on a rented GPU" button with a lock + "Coming
soon" and no price, the Cloud render keys box on HOME is hidden (and the setup guide inside it), every /api/cloud* route that quotes,
rents, saves or removes a key refuses, GET /api/cloudsetup answers only {locked: true}, run / resume / quote / setup below refuse
with LOCKED_MSG, and --check says only the locked line of the cloud's own reasons (never a key / OpenSSH / image line). ALWAYS
working, locked or not (never lock the way out): stop, sweep, status, the key masking (cloudkeys.scrub). A future lock = UNLOCKED =
False + the editor-export skill's Cloud render section, the CLAUDE.md / AGENTS.md row and tools/cloud_export_selftest.py's "L"
default check turned the other way; its unlock then needs a NEW What's new id (closing the popup marks every id in the file seen -
studio/whatsnew.py mark_seen: never c43208c's "2026-11-13-cloud-render" nor "cloud-render-unlocked").
VAST.AI STAYS LOCKED (review of the unlock, 2026-11-14): only RunPod had the real tests - Vast.ai (studio/cloudprov/vast.py) has
never run against its real API. Its own switch, VAST_UNLOCKED below (or - only while it is False - a tester's
RONA_CLOUD_VAST_UNLOCK=1), keeps it out of every quote, run and fallback (open_providers / provider_open), the keys box and the
setup guide until its own paid test passes; the sweep, stop, status and removing a saved Vast.ai key always work.
THE BOX WITHOUT A GRAPHICS CARD IS LOCKED (2026-11-22, built for its real test; its real test the same day: as fast as the GPU box
for about 5x the money - it stays locked): CPU_UNLOCKED below (or - only while it is False - a tester's RONA_CLOUD_CPU_UNLOCK=1, as
Vast.ai's RONA_CLOUD_VAST_UNLOCK). While locked nothing changes for a member: no CPU price is asked for, no CPU line is quoted, a
`run --offer <a CPU offer>` refuses. Its rules (an "or" line never picked, same kind + size fallbacks, no NVENC accepted only there,
libx264's MEASURED figure for the deadline / part limit / stall guard / learned speed, BOX_VCPU / BOX_RAM_GB, its RAM's clip cap, a
CEILING price checked against the pod's real rate) are in its own block below; the paid probes of its unknowns and of a GPU pod's
real CPU share: tools/cloud_cpu_probe.py. A box image built since 2026-11-23 reports its real CPU share in its hello (box_share): the
run's history row - the pinned image reports none: the history row keeps reported: false. Since 2026-11-28 the PC reads every box's
share over ssh itself (read_share, below - any image): the run's ONE share line.
THE GPU BOX'S SIZE + THE UPLOAD IN THE QUOTE (2026-11-28, findings 2 + 3 of the Cloud render test, video-time item 11): a RunPod GPU
pod may use 85 % of RunPod's own vCPU for it (its cgroup quota - cloudprov.SHARE_PCT: an A40 of 9 vCPU had 7.65 usable on a
96-thread host), while the PINNED image's box agent sizes its parts and Chrome workers from the HOST's threads (up to 3 parts at
once x 8 / 7 / 4 workers on an A40). The release check (2026-12) timed a box shrunk to 85 % of its pod (BOX_VCPU / BOX_RAM_GB:
1 part at a time x 4 workers) SLOWER than its own sizing, so no RunPod GPU create sends them: the box sizes itself, and the quote
plans what it really runs (pod_size: the pinned agent's rule on the host's threads - at least HOST_THREADS - and the pod's GB as
its memory.max) with the pod's best size this PC knows BEFORE the create - the smaller of the offer's own (RunPod's price list:
lowestPrice's minVcpu / minMemory, the least a pod made with the create's floor gets - cloudprov/runpod.py; a GraphQL that refuses
them: the query as before) and this PC's last pods of that card (their record + the share read on the box: remember_card), else
RunPod's floor the create asks for (8 vCPU / 24 GB, said in the log). The box's real share is read over ssh on any image
(read_share: ONE line per run, the run's history row, the card's next quote). Every Chrome worker of its parts shares that
share, so the quote TIMES them on it (share_load, 2026-12-02 - the release check's own A40: 2 parts x 7 workers on a 7.65-vCPU
quota rendered 3.5 x slower per worker than 1 part x 4, the same ~23 frames a second); the learned speed x - times it really took
with the workers it really ran - is kept per share worker (each part over the load of the captures that really overlapped it:
their starts on the box, read with the workers - learn_x) and multiplied back for the box each quote plans. The quote plans each
card's parts at once, Chrome workers and minutes with that (every card its own minutes); a 16+ vCPU card (the RTX 3090, else the
L40S, made with that floor) is an "or" line with its own minutes
when it is faster per video - never the pick, and LOCKED until its real test (WIDE_UNLOCKED below, or a tester's
RONA_CLOUD_WIDE_UNLOCK=1); the learned speed (x) is computed with the Chrome workers each part really ran (read_workers - a GPU
card's x learned before that, with fewer workers than its box ran, never times a box faster than SERVER_X on its share:
remember_speed's "w"). The
upload: the SLOWEST of this PC's last measured cloud uploads (upload_speed - never faster than measured), none yet:
UP_MBPS_DEFAULT, marked "estimated" (it was an assumed 20 Mbit/s; this PC measured 5.5-6.5); one plain line names it.

  python -m studio.cloud <slug> --check                  ready? (the same refusals as Fast export, minus the colour-graded styles)
  python -m studio.cloud <slug> quote [--provider P]     the GPU, the time and the price BEFORE anything is rented (costs nothing:
                                                         one price list call) -> out/cloud/quote.json (the "run" guard reads it)
  python -m studio.cloud <slug> run --yes --offer ID [--max-usd 3] [--finish] [--detach]
                                                         rent -> upload -> render -> download -> delete the box -> join + QC here
  python -m studio.cloud <slug> resume --yes             go on after an interruption: finished parts are never paid for again
  python -m studio.cloud <slug> status | stop            the run's state / stop it now (the box is deleted at once)
  python -m studio.cloud sweep                           delete this PC's left-over boxes (past their deadline / of ended runs)
  python -m studio.cloud setup [--provider runpod|vast]  the member's setup, step by step (studio/cloudsetup.py): account, credit (the
                                                         balance), key, ready as a checklist [x] / [ ] + the official link of the next
                                                         step - read-only (at most a key check + a balance read), never the key
  (estimate = quote; the slug may come before or after the command; --help prints this)

MONEY RULES (Claude): --check and quote cost nothing. `run --yes` only after the member said yes IN THE CHAT to the quoted GPU and
price; it is refused without --yes, without a quote younger than 10 min, and when the live price is more than 10 % above the quote.
With the price, before that yes, say what starts WITHOUT a new ask (quote prints it, 2026-11-15): up to +10 %, or another free card
at the same provider at most 10 % dearer - never above the quote's "never more than".
Never create an account, never type / read / print a key (the member pastes it on the page or in .env - studio/cloudkeys.py).

THE FLOW (one box per run, RunPod Secure Cloud first):
 1 preflight (free): readiness, the key, ssh / sftp, the image, this video's render lock (render_parts._RenderLock: Fast export and
   another render refuse each other) and ONE cloud run per PC at a time (<cloud home>/run.lock)
 2 BUILD BEFORE RENTING (render_parts.build_parts + ffmix.hf_premix + vendor.localize - the 2-4 CPU minutes are never billed),
   skipped when the edit and every built part match the ledger (a rebuild re-encodes the clips: new bytes = a new upload + render)
 3 pack (studio/cloudpack.py): each part's hf/ by file hash - a font used by 13 parts is uploaded once
 4 rent: the quoted offer, else the next one no dearer than +10 % of the price the member confirmed - at the SAME provider only
   (the member said yes to that provider's box and balance: a RunPod "no instances" never moves the run to Vast.ai - review
   2026-11-14; --provider must name it). 3 boxes at most; the run's ceiling = the "never more than" the member said yes to (the
   page: the confirm box's own figure, quote.json "confirmed"), network + disk included. The ledger gets the box's label BEFORE
   the create call (a crash right after it never loses a fresh box) and its id right after. A create that failed with a server
   error or was cut off (Ctrl+C, a crash) may still have made a box: find(label) deletes it. A create the provider answers with "no machine free"
   (NoCapacity .taken - RunPod's REST v2 400 "could not be placed" since 2026-11-16, its REST v1 500 "There are no instances
   currently available" on 2026-11-14) made nothing: the next offer at once, and it is not one of the 3 boxes (those cap the
   BILLED failed boxes; MAX_CREATES caps the create calls); every offer
   taken = a plain "quote again" (a new quote lists what is free) - "every" only once every offer was asked, else how many were
   (a run stopped after 3 taken creates said every card was taken, a free 4th never asked - review 2026-11-14). A RunPod create
   refused with 403 (a key without GraphQL API = Read/Write) marks that key for the setup guide (cloudsetup.note_create).
   Ready within READY_S (8 min) or it is deleted and the next offer tried - only once that delete is confirmed (never a 2nd box
   while one may still bill).
 5 hello: the box's NVENC test, its self-check of the box-scoped delete key, its vCPU / disk - any failure: deleted, next offer
   (a processor-only box - LOCKED: no NVENC is right there; its real hourly rate was checked right after the create: _real_rate)
 6 upload part by part (resumable), the box renders as parts arrive (render_parts' flags: -q standard --sdr --workers N --gpu, a
   card-encoder failure renders again on the box's CPU), each part downloaded AS SOON AS it is done: sha + frame count checked,
   projects/<slug>_pK/out/part.mp4 (the exact path a local render writes: the join, the Premiere / CapCut exports and the page
   pipeline read it there - nothing to relink; its mtime is this PC's download time, what gtacue's stale_render expects)
 7 last part down -> `bye` + DELETE the box (verified: "deleted" only once the provider no longer lists it) BEFORE the join, so the
   PC's join never bills; then render_parts.join_and_qc here (the render doctor off: its fixes re-render parts - a new quoted run)
 8 --finish (the page's runs): the sound pass + app.status done, as the console does after render_parts
AUTO-STOP ON EVERY PATH: an error, a timeout, Ctrl+C / closing the console (SIGINT / SIGTERM / SIGBREAK -> teardown), the page's
Stop (a stop file polled every 2 s), more than --max-usd spent, 15 min without progress -> the box is deleted. The PC dies -> the
box deletes ITSELF (cloudbox/ronabox.py watchdog: no hello in 15 min, the heartbeat lost 8 min + 15 min pickup, all fetched, an
absolute deadline = created + 2 x the estimate + 30 min, also enforced by kill.sh without Python). NOT a stop: one dropped ssh call
(a Wi-Fi blip) - every ctl call is retried for CTL_GRACE_S (3 min) and a box that comes up slowly gets SSH_UP_S to answer, so a
network hiccup never deletes a box full of rendered parts (a host key that is not ours is never retried).
RESUME: projects/<slug>/out/cloud/run.json is the ledger (no key, no private key in it): per part its signature, state, the box's
sha and this PC's sha. A part whose part.mp4 on disk still has the downloaded sha and whose signature is unchanged is never
uploaded, rendered or paid again; a live box within its deadline is reconnected (the run's keys stay in the cloud home until it
ends); a gone box -> a new box for the parts not yet downloaded. Honest limit: parts rendered but not downloaded when the PC died
or the run was stopped are rendered again (at most the parts that were rendering at that moment - the card counts them).
A STOPPED RUN NEVER READS "running": its own stop (_fail) and a run whose process is gone (a crash, taskkill /F, its pid given to
another program after a restart - state() writes it down the first time the page's poll, `status` or app.status check sees it;
`stop` / the page's Stop when they come first) leave the request "interrupted" with its stage "STOPPED: cloud render - ..." and
the card's Resume; `status` and the page's card ask the provider (read-only) about a dead run's box and record one that deleted
itself (never "deletes itself by HH:MM" for a box that is gone).
Check: python tools/cloud_export_selftest.py (the fake provider - no network, no money)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import atexit, hashlib, json, math, os, re, secrets, shutil, signal, subprocess, sys, threading, time, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
from studio import cloudkeys, cloudpack, cloudssh  # noqa: E402
from studio import cloudprov as CP  # noqa: E402

# The image every box runs (cloudbox/Dockerfile), pinned BY DIGEST - a tag can move, a digest cannot. Built and pushed by
# .github/workflows/cloud-image.yml (run 43557924367, 2026-11-14, from 8d0b4ef: the box checks / deletes itself through RunPod's
# GraphQL with its pod key - the REST self-check of d575c638... answered 403 on the first real box) to the GitHub container
# registry; the package is PUBLIC (a rented box pulls it without a login - a private one fails at the pull).
IMAGE = os.environ.get("RONA_CLOUD_IMAGE_OVERRIDE") if os.environ.get("RONA_CLOUD_FAKE") == "1" else None
IMAGE = IMAGE or "ghcr.io/xazansth/rona-render@sha256:0ceff58dd5ae2372a7857116654f9cb14851220ce64a1ea02dd28e5640bef23d"
IMAGE_PUBLISHED = not re.search(r"REPLACE_ME|sha256:0{64}$", IMAGE)
PROVIDERS = ("runpod", "vast")                      # the order offers are asked in: RunPod first (judge: v1 = RunPod Secure first)
VERSION = 1

# ------------------------------------------------------------------ the lock switch (see HISTORY in the module header)
UNLOCKED = True                                     # True = Cloud render for every member (since 2026-11-14); False = a future lock
LOCKED_MSG = ("Cloud render is coming soon (locked) - it is being tested and unlocks in a future update. Until then: Fast export or "
              "the normal render on this PC")      # (only said while locked)


def _switch(name):
    """a tester's switch: 1 / true / yes / on, read NOW through netproxy._get (.env's line first, then the environment, as the PC
    switches are)"""
    try:
        from studio import netproxy
        v = netproxy._get(name)
    except Exception:                                # noqa: BLE001 - a settings read never unlocks by accident
        v = os.environ.get(name) or ""
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def unlocked():
    """THE one switch every place asks (this CLI's run / resume / quote, app/cloudexport_api.py, the page's card + keys box through
    it): UNLOCKED, or - while UNLOCKED is False - a tester's RONA_CLOUD_UNLOCK=1 / true / yes / on, read NOW through netproxy._get
    (.env's line first, then the environment, as the PC switches are). stop, sweep, status and the key masking never ask it"""
    if UNLOCKED:
        return True
    return _switch("RONA_CLOUD_UNLOCK")


# ------------------------------------------------------------------ Vast.ai's own lock (the unlock's review, 2026-11-14)
# Cloud render was unlocked after RunPod's real tests only. Vast.ai (studio/cloudprov/vast.py) has NEVER run against its real API -
# its create (runtype "args" + "-p 22:22"), the box deleting itself with CONTAINER_API_KEY, find / destroy and the sweep are
# unproven - so until its own paid test passes (the owner's rule: locked until tested) it is OFF for members: no Vast.ai offer is
# quoted, rented or fallen back to (open_providers: _all_offers asks only those; quote / run / setup --provider vast refuse with
# VAST_LOCKED_MSG), a saved Vast.ai key is no key for readiness, the keys box offers RunPod only (a Vast.ai key saved earlier
# keeps its row and its Remove) and the setup guide shows RunPod's steps. ONE switch: VAST_UNLOCKED, or - only while it is False -
# a tester's RONA_CLOUD_VAST_UNLOCK=1 (.env first, then the environment: the builder's / Rona's PC, for that paid test). Its
# unlock = its own small commit with its own What's new entry (+ the page's RunPod-only words: idx.ck.title / idx.ck.intro /
# idx.cl.intro / idx.cl.no_key, NO_KEY_WHY). Check the pick before it: a RunPod offer is planned on its price list's least pod
# (else the box's minimum, 8 vCPU / 24 GB) and timed on its 85 % CPU share while Vast.ai's report the host's effective cores, so a
# Vast.ai offer at the same $/h may estimate faster and win the pick (review 2026-11-14; the share since 2026-12-02). ALWAYS
# working, locked or not (never lock the way out): the sweep, stop, status and a resume onto a live box at Vast.ai, and removing
# a saved Vast.ai key.
VAST_UNLOCKED = False
VAST_LOCKED_MSG = ("Vast.ai is not open yet - it has not had its real test (RunPod has): cloud render uses RunPod for now")


def provider_open(name):
    """may a run quote / rent at this provider? RunPod: yes (tested on real boxes, 2026-11-14). Vast.ai: VAST_UNLOCKED, or - while
    it is False - a tester's RONA_CLOUD_VAST_UNLOCK=1 / true / yes / on. Anything else: no"""
    if name == "runpod":
        return True
    if name != "vast":
        return False
    return VAST_UNLOCKED or _switch("RONA_CLOUD_VAST_UNLOCK")


def open_providers():
    """the providers a quote asks, in PROVIDERS' order (RunPod first)"""
    return [n for n in PROVIDERS if provider_open(n)]


# ------------------------------------------------------------------ the processor-only box: LOCKED until its real test (2026-11-22)
# A member asked to render on a CPU-only box (our render is mostly CPU work: Chrome capturing the pages, plus ffmpeg). Built LOCKED
# (the owner's rule: locked until tested) from the design note rona-admin status/2026-11-19-bugs-night.md "## 6": RunPod's
# general-purpose CPU pods at 16 / 32 vCPU (studio/cloudprov CPU_SIZES, runpod.cpu_offers), no graphics card - libx264 on the
# processor. While locked NOTHING is new for a member: no CPU offer is asked for (no catalog call), quoted, rented or fallen back
# to; `run --offer <a CPU offer>` refuses with CPU_LOCKED_MSG; the page shows no CPU line. ONE switch: CPU_UNLOCKED, or - only
# while it is False - a tester's RONA_CLOUD_CPU_UNLOCK=1 (.env first, then the environment: the builder's / Rona's PC, for the paid
# probes + comparison renders - tools/cloud_cpu_probe.py; the same shape as Vast.ai's RONA_CLOUD_VAST_UNLOCK. 2026-11-23: round 1's
# RONA_CLOUD_CPU_TEST opens nothing any more). Once open (cpu_open): the quote lists the CPU box as an "or" line - NEVER the pick (its
# real vCPU against a GPU offer's planned least size is the Vast.ai trap); a run on it falls back only to a box of the same kind and size; hello()
# accepts "no NVENC" only for it; its deadline, the box's part time limit (BOX_PART_TIMEOUT_S), the stall guard and the learned
# speed use the libx264 figure (encode_s) - the part limit and the stall guard with ONE capture factor (guard_x); the PC sends it
# BOX_VCPU / BOX_RAM_GB (a CPU offer knows its real size; a RunPod GPU box gets none: it sizes itself - pod_size);
# its parts hold at most box_part_videos() clips (its RAM); its price is RunPod's, or a marked CEILING (cloudprov.
# CPU_CEILING_USD_VCPU_H) and the pod's real rate is checked right after the create (Run._real_rate: a box billing more is deleted
# at once and its seconds counted at that real rate). The real test (2026-11-22, the builder's results): a 2:20 video in 2 parts
# rendered on cpu3g-32 as fast as on the GPU pick (122 / 118 s a part vs 121 / 103 s), the same picture (SSIM 0.993 vs a local
# render), for $1.2855/h against $0.2555/h - so it stays LOCKED. Its unlock = its own commit with a NEW What's new id, only if a
# later test shows it winning per video, after the main PC's review and the owner's OK.
CPU_UNLOCKED = False
CPU_LOCKED_MSG = ("the box without a graphics card (processor only) is not open yet - it has not had its real test: cloud render "
                  "uses a GPU box")


def cpu_open():
    """may a quote list / a run rent a processor-only box? CPU_UNLOCKED, or - while it is False - a tester's RONA_CLOUD_CPU_UNLOCK=1 /
    true / yes / on (.env first, then the environment - like RONA_CLOUD_VAST_UNLOCK; round 1's RONA_CLOUD_CPU_TEST opens nothing)"""
    return CPU_UNLOCKED or _switch("RONA_CLOUD_CPU_UNLOCK")


# ------------------------------------------------------------------ the 16+ vCPU GPU box: LOCKED until its real test (2026-11-28)
# video-time item 11 (the 16-vCPU floor before any CPU-only box): a GPU card made with at least 16 vCPU / 64 GB (cloudprov.WIDE_*:
# the RTX 3090, else the L40S) as an "or" line of the quote with its own minutes and price when it is faster per video - NEVER the
# pick; a run on it falls back only to another such box (and a regular run never to one). Built, but no pod has been made with that
# floor yet (RunPod's price list asked with minVcpuCount 16 / minMemoryInGb 64, a create with minVcpuCountPerGpu 16 / minRamPerGpu
# 64), and the member-suggestions note puts a new line on only once a real run shows it winning per video - so (the owner's rule:
# locked until tested) while locked NOTHING is new for a member: no 16+ price call, no 16+ line in `quote` or on the card, `run
# --offer <a 16+ offer>` refuses. ONE switch: WIDE_UNLOCKED, or - only while it is False - a tester's RONA_CLOUD_WIDE_UNLOCK=1 (.env
# first, then the environment: the builder's / Rona's PC, for its paid check). Its unlock = its own small commit with its own
# What's new line, after that check and the main PC's / owner's OK
WIDE_UNLOCKED = False
WIDE_LOCKED_MSG = ("the 16+ vCPU box is not open yet - it has not had its real test: cloud render uses the regular GPU boxes")


def wide_open():
    """may a quote list / a run rent a 16+ vCPU GPU box (video-time item 11)? WIDE_UNLOCKED, or - while it is False - a tester's
    RONA_CLOUD_WIDE_UNLOCK=1 / true / yes / on (.env first, then the environment - like RONA_CLOUD_CPU_UNLOCK)"""
    return WIDE_UNLOCKED or _switch("RONA_CLOUD_WIDE_UNLOCK")


def offer_provider(offer_id):
    """the provider an offer id names ("runpod:NVIDIA RTX A5000" -> "runpod", "vast:123" -> "vast") - None for another shape"""
    p = str(offer_id or "").split(":", 1)[0]
    return p if p in PROVIDERS else None


# (The unlock's What's new entry lived here as UNLOCK_NOTES while locked - it is library/whatsnew.json's "cloud-render-unlocked" now.)


def _num(name, d):
    try:
        return float(os.environ.get(name) or d)
    except ValueError:
        return float(d)


READY_S = _num("RONA_CLOUD_READY_S", 480)           # a box not running + booted within 8 min: deleted, the next offer (judge e)
POLL_S = _num("RONA_CLOUD_POLL_S", 15)              # status = the box's heartbeat (its HB_LOST is 8 min)
SSH_UP_S = _num("RONA_CLOUD_SSH_UP_S", 150)         # "running" -> the box's sshd answers: at most this long, else the next offer
CTL_GRACE_S = _num("RONA_CLOUD_CTL_GRACE_S", 180)   # a box that stops answering mid-run (Wi-Fi blip): retried this long, then the end
STOP_POLL_S = 2.0
MAX_BOXES = 3                                       # boxes tried per run (each failed one bills up to FAIL_BOX_S, ~14 minutes) - a
#                                                     create the provider answered "no machine free" (NoCapacity .taken) made no box
#                                                     and bills nothing: never one of these
MAX_CREATES = 8                                     # create calls per run, taken ones included (Vast.ai lists up to 64 offers)
QUOTE_MAX_AGE = 600                                 # s: `run` needs a quote younger than this
PRICE_SLACK = 1.10                                  # ... and the live price within +10 % of it (judge graft 1)
REAL_RATE_SLACK = 1.01                              # a box without a graphics card: its REAL rate vs the price it was rented at
#                                                     (rounding only - Run._real_rate; LOCKED, cpu_open)
MAX_USD = _num("RONA_CLOUD_MAX_USD", 3.0)            # a run's hard ceiling unless the member set another (judge graft 5)
NO_PROGRESS_S = _num("RONA_CLOUD_NO_PROGRESS_S", 900)
DESTROY_WAIT_S = _num("RONA_CLOUD_DESTROY_WAIT_S", 120)
# a box that FAILS (not ready / hello refused) bills at most: not ready within READY_S, then hello (the sshd window or the 3-min
# boot check, + its last 60 s ctl call), the 20 s bye, the verified delete - the "never more than" figure counts each failed box
# at THIS, not at READY_S alone (two late hello failures billed ~14 min each, above the figure the member said yes to)
FAIL_BOX_S = READY_S + max(SSH_UP_S + 25, 180) + 60 + 20 + DESTROY_WAIT_S
FIND_WAIT_S = _num("RONA_CLOUD_FIND_WAIT_S", 30)     # a create that failed / was cut off: its box can show up in the list this late
BOOT_MIN = 4.0                                     # min: pull + boot of the image before the box answers (estimate)
# this PC's upload until a cloud run measured it (upload_speed: then the SLOWEST of its last UP_RUNS_KEEP measured uploads): an
# ESTIMATE, marked so wherever it is shown. 2026-11-28 (finding 3 of the Cloud render test): it was an assumed 20 Mbit/s - this PC
# measured 5.5-6.5, and on a long video the member's upload, not the box, sets the time. 5 = a slow home line (never faster than a
# line we know). The download: 50 Mbit/s (a part of a few dozen MB - it never sets the time)
UP_MBPS_DEFAULT, DOWN_MBPS_DEFAULT = 5.0, 50.0
UP_RUNS_KEEP = 5
UP_MEASURE_MIN_B, UP_MEASURE_MIN_S = 20e6, 1.0     # an upload smaller / shorter than this says nothing about the line (ssh calls)
WIDE_GAIN_MIN = 1.0                                 # the 16+ vCPU "or" line shows only when it saves at least this many minutes
SHARE_PODS_KEEP = 3                                 # a card's learned pod size: the smallest of this PC's last 3 pods of it
HOST_THREADS = 96                                   # the fewest host threads a RunPod GPU pod's container showed (A40 96, RTX A4000
#                                                     128, L40S 256 - 2026-11-22/23): the PINNED image's queue sizes a GPU box from them.
#                                                     An image built from cloudbox/ronabox.py since fb5cbdce sizes by its cgroup quota
#                                                     instead (the smallest of BOX_VCPU, affinity, RUNPOD_CPU_COUNT, the quota): this
#                                                     plan and that rule are decided again with the next IMAGE
CAPTURE_S, SERVER_X, ENCODE_S, PART_FIXED_S = 0.146, 1.3, 0.0175, 13.0   # measured on a GPU PC (render inventory); 1.3 = a server
                                                    # vCPU's penalty until a real run teaches the real value (.cloud_speed.json) - per
                                                    # Chrome worker its CPU share feeds (a RunPod GPU box: share_load)
# the processor-only box (LOCKED - cpu_open): libx264 instead of NVENC (HyperFrames 0.7.111 -q standard without --gpu = libx264
# preset medium, CRF 18). MEASURED 2026-11-22 on RunPod's 32-vCPU general-purpose pod (cpu3g-32, the real test: 2 parts at once, 8
# Chrome workers each - the box logs' encode phase): part 1 encoded 1885 frames in 35.8 s = 0.019 s a frame (its encode shared the
# box with part 2's capture), part 2 2330 frames in 23.5 s = 0.010 (alone). The figure = the slow end 0.019 x X264_MARGIN_X 1.3
# (a 3rd part at once on a long video, a 16-vCPU box - neither measured yet) = 0.0247 s a frame. Round 1's 0.055 x1.3 = 0.0715 (a
# member PC's encode, 66 s vs NVENC's 21 s a part) was 4-7x too slow: join() computed a capture factor of -0.96 from the real parts
# and stored its 0.3 floor as cpu3g-32's learned speed (learn_x; with this figure the same parts teach 1.28). cloudbox/ronabox.py
# X264_S is the same figure (the selftest pins the two); the learned speed stays per flavor + size (remember_speed)
ENCODE_X264_S, X264_MARGIN_X = 0.019, 1.3
BYTES_PER_FRAME = 7.9e6 / 8 / 30                    # a rendered part at ~7.9 Mbit/s
SPEED_FILE = os.environ.get("RONA_CLOUD_SPEED_FILE") or os.path.join(PROJ, ".cloud_speed.json")   # this PC only (the selftest: a temp one)


# ------------------------------------------------------------------ small helpers
def P(slug, *a):
    return os.path.join(PROJ, slug, *a)


def _j(p, d=None, whole=False):
    """a JSON file -> its data; d when there is no such file (at once, as always) or when it stays unreadable.
    2026-11-15: a file that is there but cannot be read or parsed is read again a few times (6 reads over ~0.3 s) before d. On
    Windows a read that lands while _put's os.replace swaps the file in raises PermissionError (a writer that writes in place
    would show half a file): state() read {"state": "none"} for a moment in the middle of a run - the page's card, app.status
    check and the selftest saw "no cloud run" mid-render - and set_state wrote the card back without its other fields.
    whole=True (2026-11-15 review, the speed file): a file only _put writes (a temp file + os.replace - never half a file): a text
    that does not parse is damage (NUL bytes or 0 bytes on NTFS after a power cut: _put never fsyncs), not a write in progress -
    d at once, one read; only a read that cannot open it (PermissionError while os.replace swaps it in) is tried again"""
    for i in range(6):
        try:
            with open(p, encoding="utf-8-sig") as f:
                return json.load(f)
        except (FileNotFoundError, NotADirectoryError):
            return d
        except (OSError, ValueError) as e:
            if whole and isinstance(e, ValueError):
                return d
            if i < 5:
                time.sleep(0.02 * (i + 1))
    return d


def _put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    for i in range(20):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.05 * (i + 1))
    os.replace(tmp, p)


def say(*a):
    """every line this module prints goes through cloudkeys.scrub (a provider's error text may echo the key)"""
    print(cloudkeys.scrub(" ".join(str(x) for x in a)), flush=True)


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _alive(pid):
    if not pid:
        return False
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"], capture_output=True, text=True)
            return str(int(pid)) in r.stdout
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def _valid_slug(slug):
    return bool(slug) and bool(re.fullmatch(r"[\w.-]{1,120}", slug)) and not slug.startswith(".") and os.path.isdir(P(slug))


def machine():
    """this PC's random 6-letter id (in every box label: the sweep of PC B never deletes PC A's live box - judge graft b)"""
    p = os.path.join(cloudssh.home(), "machine")
    v = (open(p).read().strip() if os.path.isfile(p) else "")
    if not re.fullmatch(r"[0-9a-f]{6}", v):
        v = secrets.token_hex(3)
        with open(p, "w") as f:
            f.write(v)
    return v


def label_of(runid, deadline):
    return f"{CP.PREFIX}{runid}-{machine()}-{int(deadline)}"


def parse_label(label):
    m = re.fullmatch(re.escape(CP.PREFIX) + r"([0-9a-f]{8})-([0-9a-f]{6})-(\d{9,11})", str(label or ""))
    return (m.group(1), m.group(2), int(m.group(3))) if m else None


# ------------------------------------------------------------------ files of a run
def run_path(slug):
    return P(slug, "out", "cloud", "run.json")


def state_path(slug):
    return P(slug, "out", "cloud", "state.json")


def quote_path(slug):
    return P(slug, "out", "cloud", "quote.json")


def stop_path(slug):
    return P(slug, "out", "cloud", "stop")


def ledger(slug):
    return _j(run_path(slug), {}) or {}


def set_state(slug, **kw):
    """the card's state (out/cloud/state.json) - every text scrubbed"""
    p = state_path(slug)
    old = _j(p, {}) or {}
    old.pop("crashed", None)                         # (a crashed run's mark, state(): any later write is a newer run's / a stop's)
    d = dict(old, **{k: (cloudkeys.scrub(v) if isinstance(v, str) else v) for k, v in kw.items()}, at=time.time())
    _put(p, d)
    return d


def _index(runid, slug):
    """<cloud home>/runs.json: run id -> its video (the sweep finds a label's run.json through it)"""
    p = os.path.join(cloudssh.home(), "runs.json")
    d = _j(p, {}) or {}
    d[runid] = {"slug": slug, "root": ROOT, "at": time.time()}
    _put(p, d)


# ------------------------------------------------------------------ one cloud run per PC
class PcLock:
    """<cloud home>/run.lock: ONE cloud run on this PC at a time (judge graft 10) - a heartbeat every 15 s, stale after 90 s or when
    its process is gone"""

    def __init__(self, slug):
        self.slug, self.path, self.stop = slug, os.path.join(cloudssh.home(), "run.lock"), threading.Event()

    def holder(self):
        d = _j(self.path)
        if not d:
            return None
        try:
            age = time.time() - os.path.getmtime(self.path)
        except OSError:
            return None
        if age > 90 or not _alive(d.get("pid")) or d.get("pid") == os.getpid():
            return None
        return d

    def __enter__(self):
        h = self.holder()
        if h:
            raise Refused(f"a cloud render of another video runs on this PC right now ({h.get('slug')}) - one at a time: wait for it "
                          f"(python -m studio.cloud {h.get('slug')} status)")
        _put(self.path, {"pid": os.getpid(), "slug": self.slug, "at": time.time()})

        def beat():
            while not self.stop.wait(15):
                try:
                    os.utime(self.path)
                except OSError:
                    return
        threading.Thread(target=beat, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.stop.set()
        d = _j(self.path) or {}
        if d.get("pid") == os.getpid():
            try:
                os.remove(self.path)
            except OSError:
                pass


class Refused(RuntimeError):
    """a plain-words reason nothing was rented"""


class Stopped(RuntimeError):
    """the member stopped the run (the page's Stop, Ctrl+C)"""


# ------------------------------------------------------------------ readiness
# the one reason the page's card still shows its "add a key" line for (app/cloudexport_api.py need_key: ready in every way but this).
# Only an OPEN provider's key counts (provider_open): a Vast.ai key alone is no key while Vast.ai is locked
NO_KEY_WHY = ("no RunPod key is saved yet: the member pastes their own key in the studio's 'Cloud render keys' box (home page, "
              "under the Gemini keys) - never in the chat (a Vast.ai key does not count: Vast.ai is not open yet)")


def readiness(slug, starting=False):
    """(ok, [plain reasons], facts) - nothing is changed, nothing rented. The Fast export refusals (studio.fastexport.readiness,
    mode "render": a colour-graded style is fine - the box renders the whole picture) + a key, ssh / sftp, the image, the locks.
    starting=True: the run's OWN check - the card's "building" state is then this very run (the page writes it as it starts the
    process, and on Windows a venv's python.exe is a launcher, so its pid is not this process's): the real guards are the locks
    (PcLock, render_parts._RenderLock) taken right after"""
    cloudkeys.hold_environ()
    from studio import fastexport as FE
    from studio import render_parts as RP
    ok, why, facts = FE.readiness(slug, mode="render")
    why = list(why)
    # 2026-11-19 (bug mwn1ggm8): the EDIT itself is ready (busy at most: a render of it running now) - the card then says why the run
    # cannot start (that render, the disk...) instead of hiding itself with no word
    facts["edit_ok"] = bool(ok) or (bool(facts.get("busy")) and why == [facts["busy"]])
    locked = not unlocked()
    if locked:                                            # first: `--check` says it before anything else (Claude offers Fast export only)
        why.insert(0, LOCKED_MSG)
    if not _valid_slug(slug):
        return False, why or [f"there is no project called {slug!r}"], facts
    # LOCKED: never the key / OpenSSH / image lines - no paid key is asked for before the feature works, and the Cloud render keys
    # box NO_KEY_WHY points at is hidden on the page while locked
    if not locked and not CP.fake_on():
        if not any(cloudkeys.get(n) for n in open_providers()):   # (a locked provider's key is no key: it could rent nothing)
            why.append(NO_KEY_WHY)
        tok, miss = cloudssh.tools_found()
        if not tok:
            why.append(f"this PC has no {' / '.join(miss)} (Windows: Settings -> System -> Optional features -> OpenSSH Client)")
        if not IMAGE_PUBLISHED:
            why.append("the Cloud render image is not published yet (Rona) - render on this PC for now")
    if RP.fast_export_running(slug):
        why.append("a Fast export of this video is running (it rebuilds the same part folders) - wait for it")
    busy = RP.other_render(slug)
    if busy:
        why.append(busy)
    st = state(slug)
    if st.get("state") in BUSY_STATES and not starting:
        why.append("a cloud render of this video is running right now")
    plan = _j(P(slug, "plan.json"), {}) or {}
    wd = _j(P(slug, "words.json"), {}) or {}
    secs = float(wd.get("duration") or 0) + 0.4
    need = secs / 60 * (0.59 / 10) * 2.5 + 0.5           # GB: the parts + the final + its sound-pass copy (10 min ~ 0.6 GB each)
    try:
        free = shutil.disk_usage(PROJ).free / 2 ** 30
    except OSError:
        free = 1e9
    facts.update(free_gb=round(free, 1), need_gb=round(need, 1), seconds=round(secs, 1), shots=len(plan.get("shots") or []))
    if free < need:
        why.append(f"not enough free disk space for the download: about {need:.1f} GB is needed, {free:.1f} GB is free")
    return not why, why, facts


BUSY_STATES = ("building", "renting", "starting", "uploading", "rendering", "downloading", "deleting", "joining", "sound")


# ------------------------------------------------------------------ the estimate
def _speed():
    """this PC's measured speeds (remember_speed) - {} before a real run. 2026-11-15 review: only _put writes the file, so one
    that does not parse gives the defaults at once (whole=True) - it had waited ~0.3 s per read, once per offer in every quote"""
    d = _j(SPEED_FILE, {}, whole=True) or {}
    return d if isinstance(d, dict) else {}


def _pos(v, whole=False, top=1e6):
    """a positive number under `top` -> it (int when whole), else None (a text, a bool, NaN, infinity, <= 0, absurd)"""
    if isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if not 0 < x < top:                                    # (also NaN / infinity)
        return None
    return int(x) if whole else x


def upload_speed(sp=None):
    """(Mbit/s, measured?, how many runs) - the upload the quote, the deadline and the stall guard time with: the SLOWEST of this
    PC's last UP_RUNS_KEEP measured cloud uploads (bytes sent / seconds - Run.uploader, remember_speed's up_runs), so the quote never
    shows an upload faster than one measured here; a speed file from before 2026-11-28 holds only the running mean of its runs
    (up_mbps): that one, measured. None yet -> UP_MBPS_DEFAULT, ESTIMATED (every line that shows it says so). Never under 0.01 (a
    hand-edited 0.001 rounded to 0.0 and every time divided by it)"""
    sp = _speed() if sp is None else sp
    sp = sp if isinstance(sp, dict) else {}
    runs = sp.get("up_runs") if isinstance(sp.get("up_runs"), list) else []
    vals = [v for v in (_pos(r.get("mbps")) for r in runs[-UP_RUNS_KEEP:] if isinstance(r, dict)) if v]
    if vals:
        return max(0.01, round(min(vals), 2)), True, len(vals)
    old = _pos(sp.get("up_mbps"))
    if old:
        return max(0.01, round(old, 2)), True, 1
    return UP_MBPS_DEFAULT, False, 0


def remember_speed(gpu=None, server_x=None, up_mbps=None, cpu=None, up_bytes=None, up_s=None):
    """after a real run: this PC's upload speed and the GPU's measured capture speed (a running mean) - never from the fake
    provider (its renders are test patterns). cpu = a processor-only box's speed key ("cpu3g-32": its flavor + size - speed_key):
    its own figure under "cpu", never mixed with a GPU's. The upload (2026-11-28): each run's measured upload is KEPT (up_runs: the
    last UP_RUNS_KEEP - Mbit/s, the MB sent and the seconds it took), never averaged away; up_mbps = the figure the quote uses (the
    slowest of them - upload_speed). The older running mean (up_mbps alone) is kept as one run of its own"""
    if CP.fake_on() and not os.environ.get("RONA_CLOUD_SPEED_FILE"):
        return _speed()
    d = _speed()
    if _pos(up_mbps):
        runs = [r for r in (d.get("up_runs") if isinstance(d.get("up_runs"), list) else []) if isinstance(r, dict)]
        if not runs and _pos(d.get("up_mbps")):              # (the speed file's older mean: a measurement too - never dropped)
            runs.append({"mbps": round(float(d["up_mbps"]), 2), "at": "earlier"})
        runs.append({"mbps": round(float(up_mbps), 2), "mb": round(float(_pos(up_bytes, top=1e15) or 0) / 1e6, 1),
                     "s": round(float(_pos(up_s, top=1e7) or 0), 1), "at": time.strftime("%Y-%m-%d")})
        d["up_runs"] = runs[-UP_RUNS_KEEP:]
        d["up_mbps"] = upload_speed(d)[0]
    for grp, name in (("gpu", gpu), ("cpu", cpu)):
        if name and server_x:
            g = dict(d.get(grp) or {}) if isinstance(d.get(grp), dict) else {}
            prev = g.get(name) if isinstance(g.get(name), dict) else {}
            # (2026-11-30: a GPU card's figure from before it - learned with the rule's fewest Chrome workers, fewer than its box ran -
            # is replaced, never averaged in; "w" marks one learned with the workers its parts really ran - a RunPod box's per share
            # worker, learn_x: estimate takes only those as they are, times the load of the box it plans)
            old = _pos(prev.get("x")) if grp == "cpu" or prev.get("w") else None
            g[name] = {"x": round(server_x if not old else 0.5 * old + 0.5 * server_x, 3), "at": time.strftime("%Y-%m-%d"),
                       **({"w": 1} if grp == "gpu" else {})}
            d[grp] = g
    try:
        _put(SPEED_FILE, d)
    except OSError:
        pass
    return d


def speed_key(o):
    """where an offer's (or a ledger box row's) learned speed lives in the speed file: ("gpu", its GPU name) - or, for a
    processor-only box, ("cpu", "<flavor>-<vCPU>") - per flavor AND size: a 16 and a 32 vCPU box of one flavor are not one speed"""
    if CP.offer_kind(o) == "cpu":
        return "cpu", str(o.get("speed") or f"{o.get('cpu_id')}-{int(o.get('vcpu') or 0)}")
    return "gpu", o.get("gpu")


def encode_s(kind):
    """seconds a frame the box's encoder takes: NVENC on a GPU box, libx264 on a processor-only box (measured, + its margin)"""
    return ENCODE_X264_S * X264_MARGIN_X if kind == "cpu" else ENCODE_S


def part_seconds(frames, nw, x, kind="gpu"):
    """one part's render on a box (the estimate, the stall guard and a CPU box's part time limit): Chrome capture over its
    workers x the server penalty + the encode + the fixed per-part steps"""
    return frames * CAPTURE_S / nw * x + frames * encode_s(kind) + PART_FIXED_S


def guard_x(o, sp=None):
    """the capture factor a box's GUARDS use - the box's own part time limit (cpu_box_env's BOX_PART_TIMEOUT_S) and the PC's stall
    guard (Run.stall_window) take the SAME one, so the stall guard never fires before the box's own part limit (2026-11-23, the
    review of round 1: the stall guard used SERVER_X while the part limit used the learned speed - from a learned x of ~2.8-4.0 it
    deleted a slow but healthy box). A processor-only box: its learned speed (per flavor + size), never below SERVER_X; a GPU box:
    SERVER_X (its box computes its own part limit with it - cloudbox/ronabox.py _expected_s). o: an offer or a ledger box row"""
    if CP.offer_kind(o) != "cpu":
        return SERVER_X
    grp, key = speed_key(o)
    sp = _speed() if sp is None else sp
    try:
        x = float((((sp or {}).get(grp) or {}).get(key) or {}).get("x") or SERVER_X)
    except (TypeError, ValueError):
        x = SERVER_X
    return max(SERVER_X, x) if math.isfinite(x) else SERVER_X


def part_limit_s(frames, nw, x):
    """a processor-only box's time limit for ONE part (BOX_PART_TIMEOUT_S): 3 x its estimate at libx264's figure + 10 min - the
    rule cloudbox/ronabox.py render_one applies with its own estimate on a GPU box"""
    return int(math.ceil(3 * part_seconds(frames, nw, x, "cpu") + 600))


def learn_x(renders, cpu, ram, kind="gpu", share=None):
    """the capture factor a finished run teaches (join -> remember_speed): each part's real seconds on the box minus the fixed steps
    and the encode figure (encode_s), over the model's capture at the Chrome workers that part really ran with (its "workers", read
    on the box), else the workers the estimate plans for that box (a GPU box: its parts at once for this many parts) -> (the mean,
    that mean clamped to 0.3 .. 4.0 - a GPU box: 0.3 .. 8.0 - what is stored). A processor-only box (LOCKED) as before: its fewest
    workers (all its parts at once) whatever its parts ran - its estimate plans with those, so its x stays the one that times the
    next quote right.
    renders: [{render_s, frames, workers?, box_started?}]. 2026-11-23: on the real 32-vCPU run's parts (121.8 s
    for 1885 frames, 118.3 s for 2330) round 1's libx264 figure gave -0.96 (stored as the 0.3 floor); the measured one gives 1.28.
    share (2026-12-02): a RunPod GPU box that sized itself - its CPU share (share_vcpu). Each part's x is then divided by the load
    its capture ran under (share_load: the Chrome workers capturing on the box over what the share feeds, never under 1), so the
    figure kept is per share worker and the estimate multiplies it back for the box it plans. TIMED when the box said when each
    part started and its workers (Run.read_workers: its job.json "started"): each part's capture = its seconds from that start minus
    the encode figure and the fixed steps (the estimate's own split, put at its end), its x over the time-weighted load of the
    captures that really overlapped it (1 / the mean of 1 / load; a resume's parts downloaded before it are not among them - their
    overlap uncounted, the figure errs slow) - parts the upload paced (started one by one, each with the workers the box's rule gave
    it then) teach what parts started together teach (a fluid model of the pinned agent: the next render-bound quote 0-4 % above the
    model's render, where the rule below gave 0.5-1.4 x it). Else (an image that does not say it): the parts in flight it STARTED
    with (the most, up to this run's parts at once, that the box's rule gives that many workers) for its whole render - a known
    limit: upload-paced parts, and a box whose rule gives the same workers for several counts of parts in flight (its RAM over ~52
    GiB), can teach a figure up to 2-3 x too fast. The release check's A40 (a
    7.65-vCPU quota): 2 parts x 7 workers taught 4.16 = 1.24 a share worker timed (1.19 by the start rule), 1 part x 4 1.17 - one
    figure for both. Their MEDIAN then (the last part of a round ends alone and reads too fast). A GPU box's ceiling is 8.0: a
    self-sized box's x over 4 is a measured value (the check's raw 4.16 was stored as 4.0)"""
    jobs = auto_jobs(int(cpu), float(ram))
    # (a part whose workers the box did not say: the estimate's own rule - x learned with the workers the next quote plans with)
    live0 = jobs if kind == "cpu" else max(1, min(jobs, len(renders) or 1))
    nw = box_workers(live0, int(cpu), float(ram))
    enc = encode_s(kind)
    per_share = bool(_pos(share)) and kind != "cpu"
    ws, xs = [], []
    for r in renders:
        # (2026-11-28, finding 2: a GPU part's OWN Chrome workers when the box said them - Run.read_workers, its render.log; the 11-22
        # A4000 box ran 2 parts x 8 workers while the old rule assumed 5 (its fewest) and learned x = 1.042 from that, not ~1.67)
        w = (_pos(r.get("workers"), True) if kind != "cpu" else None) or nw
        ws.append(w)
        xs.append((float(r["render_s"]) - PART_FIXED_S - float(r["frames"]) * enc) / max(1.0, float(r["frames"]) * CAPTURE_S / w))
    t0 = [_pos(r.get("box_started"), top=1e11) for r in renders] if per_share else []
    if per_share and renders and all(t0) and all(_pos(r.get("workers"), True) for r in renders):
        # TIMED (2026-12-02, review round 5): each capture's window on the box's clock -> the load over the captures that overlap it
        sw = share_workers(share, ram)
        cap = [(t, t + max(0.0, float(r["render_s"]) - PART_FIXED_S - float(r["frames"]) * enc), w) for t, r, w in zip(t0, renders, ws)]
        for i, (a0, b0, _) in enumerate(cap):
            if b0 <= a0:
                continue                                   # (no capture left: its x stays as it is - the median and the floor)
            ov = [c for c in cap if c[0] < b0 and c[1] > a0]
            cuts = sorted({a0, b0} | {t for c in ov for t in c[:2] if a0 < t < b0})
            inv = sum((b - a) / max(1.0, sum(c[2] for c in ov if c[0] <= (a + b) / 2 < c[1]) / sw) for a, b in zip(cuts, cuts[1:]))
            xs[i] *= inv / (b0 - a0)
    elif per_share:
        for i, w in enumerate(ws):
            live = max([n for n in range(1, live0 + 1) if box_workers(n, int(cpu), float(ram)) == w] or [1])
            xs[i] /= share_load(share, ram, live, w)
    if per_share:
        s = sorted(xs)
        raw = s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2
    else:
        raw = sum(xs) / len(xs)
    return raw, max(0.3, min(8.0 if kind != "cpu" else 4.0, raw))


# ------------------------------------------------------------------ the box's real CPU share (2026-11-23 - the "deciding unknown")
# A GPU pod listed with 8-9 vCPU showed 96-128 in sched_getaffinity (the host's threads): its real share is the cgroup quota and / or
# RunPod's RUNPOD_CPU_COUNT. Every box's hello (cloudbox/ronabox.py host_share - an image built since 2026-11-23; the published one
# reports none of it) says: affinity, the cgroup CPU quota, RUNPOD_CPU_COUNT (read from /proc/1/environ on the box - ONLY that one
# variable), memory.max and the CPU model; the PC keeps them in the run's history row - for GPU boxes too (the CPU unlock's decision
# needs them). The box's render queue sizes itself with the smallest of them (ronabox vcpu). The run's ONE share line: read_share
# (read over ssh on any image since 2026-11-28 - this report only when that read gives nothing)
SHARE_KEYS = ("affinity", "cpu_quota", "runpod_cpu_count", "mem_max_gb", "cpu_model")


def box_share(h):
    """a box's real CPU share as its hello reports it -> plain values only (never anything else the box sent): affinity /
    runpod_cpu_count whole vCPU, cpu_quota vCPU (quota / period), mem_max_gb, cpu_model (a short text), vcpu / ram_gb = hello's own
    figures (the box's queue without BOX_VCPU: the smallest of its share) - None where the box could not read one; reported =
    False for an image older than that report"""
    h = h if isinstance(h, dict) else {}

    def num(v, whole=False):
        if isinstance(v, bool):
            return None
        try:
            x = float(v)
        except (TypeError, ValueError):
            return None
        if not 0 < x < 1e5:                                # (also NaN / infinity / a negative number)
            return None
        return int(x) if whole else round(x, 2)
    model = " ".join(re.sub(r"[^\w .,:/()@+-]", " ", str(h.get("cpu_model") or "")[:200]).split())[:80]
    return {"reported": any(k in h for k in SHARE_KEYS), "affinity": num(h.get("affinity"), True),
            "cpu_quota": num(h.get("cpu_quota")), "runpod_cpu_count": num(h.get("runpod_cpu_count"), True),
            "mem_max_gb": num(h.get("mem_max_gb")), "cpu_model": model, "vcpu": num(h.get("vcpu"), True), "ram_gb": num(h.get("ram_gb"))}


# ------------------------------------------------------------------ the GPU box's size (2026-11-28, findings 2 + 3 - the module header)
def card_key(o):
    """where a card's learned pod sizes live (the speed file's "cards"): its provider + display name - the 16+ vCPU line has its own
    ("runpod:L40S (16+ vCPU)": a pod made with that floor is another size than one made with 8)"""
    o = o or {}
    return f"{o.get('provider') or offer_provider(o.get('id')) or '?'}:{str(o.get('gpu') or '')[:80]}"


def card_seen(sp, key):
    """this PC's last SHARE_PODS_KEEP pods of that card: [{vcpu, ram_gb, quota, at}] (remember_card)"""
    cards = (sp or {}).get("cards") if isinstance((sp or {}).get("cards"), dict) else {}
    rows = cards.get(key) if isinstance(cards.get(key), list) else []
    return [r for r in rows if isinstance(r, dict)][-SHARE_PODS_KEEP:]


def remember_card(key, vcpu=None, ram_gb=None, quota=None):
    """ONE pod of a card as this PC saw it -> the speed file's "cards" (the last SHARE_PODS_KEEP pods of each): vcpu = RunPod's own
    vCPU for it (the pod's record gpu.vcpuCount, else RUNPOD_CPU_COUNT read on the box), ram_gb = its record's GB, quota = the cgroup
    CPU quota it really got (vCPU). The card's next quote is sized and timed from them (pod_size: the smallest - the create sends
    nothing; share_vcpu: the quota when it is under 85 % of the vCPU).
    Never from the fake provider outside the selftest (as remember_speed)"""
    if CP.fake_on() and not os.environ.get("RONA_CLOUD_SPEED_FILE"):
        return
    row = {k: v for k, v in (("vcpu", _pos(vcpu, True)), ("ram_gb", _pos(ram_gb)), ("quota", _pos(quota))) if v}
    if not key or not row:
        return
    for k in ("ram_gb", "quota"):
        if k in row:
            row[k] = round(row[k], 2)
    d = _speed()
    cards = dict(d.get("cards") or {}) if isinstance(d.get("cards"), dict) else {}
    rows = [r for r in (cards.get(key) if isinstance(cards.get(key), list) else []) if isinstance(r, dict)]
    rows.append(dict(row, at=time.strftime("%Y-%m-%d")))
    cards[key] = rows[-SHARE_PODS_KEEP:]
    d["cards"] = cards
    try:
        _put(SPEED_FILE, d)
    except OSError:
        pass


def pod_size(o, sp=None):
    """a GPU offer's box as the quote plans it BEFORE the create -> {vcpu, ram_gb: the pod's own size as best known; src: "offer"
    (its price list states it - RunPod's lowestPrice minVcpu / minMemory: the least a pod made with the create's floor gets; the
    fake market), "learned" (this PC's last pods of that card: their record + the share read on them - card_seen), both, or
    "floor" (neither: the minimum the create asks for, min_vcpu / min_ram_gb - RunPod places the pod on a machine with at least
    that); box_vcpu / box_ram_gb: what its box's queue sizes itself with (a RunPod GPU box: nothing is sent - the PINNED image's
    agent takes the host's threads, at least HOST_THREADS, and its memory.max = the pod's GB in bytes, as GiB); quota: a learned
    cgroup quota or None (its real share - the estimate times the box's Chrome workers on it: share_vcpu, share_load); pct;
    runpod}. The size is the SMALLEST known. The
    price list's size and the create's floor are lower bounds of any pod of that card (RunPod's own API calls minVcpuCountPerGpu
    a placement filter: a pod may get more); this PC's last pods are an observation, not a bound. With nothing sent (a RunPod GPU
    box sizes its vCPU itself) the size decides the RAM the quote plans with and the CPU share it times the box's Chrome workers
    on (share_vcpu - 85 % of its vCPU, or a smaller quota learned): a card whose price list states a size never plans above it,
    even when this PC's last pods of it had more; without a list size (the floor), its last pods' alone - a later, smaller pod
    renders on its own memory.max and share, and the card's next quote plans with them. A RunPod GPU box is never shrunk to its
    share (the release check, 2026-12: 85 % of its pod's vCPU rendered slower than its own sizing): A40 50 GB -> 46.6 GiB, the
    floor 24 -> 22.4. Another provider's offer states its box's own share (Vast.ai's effective cores, LOCKED): all of it, as
    before"""
    sp = _speed() if sp is None else sp
    fv, fr = _pos(o.get("min_vcpu"), True) or CP.MIN_VCPU, _pos(o.get("min_ram_gb")) or float(CP.MIN_RAM_GB)
    vs, rs, src = [], [], []
    if o.get("size") != "floor":
        v_, r_ = _pos(o.get("vcpu"), True), _pos(o.get("ram_gb"))
        if v_:
            vs.append(v_)
            src.append("offer")
        if r_:
            rs.append(r_)
    runpod = (o.get("provider") or offer_provider(o.get("id"))) == "runpod"
    seen = card_seen(sp, card_key(o)) if runpod else []
    lv = [x for x in (_pos(s.get("vcpu"), True) for s in seen) if x]
    lr = [x for x in (_pos(s.get("ram_gb")) for s in seen) if x]
    lq = [x for x in (_pos(s.get("quota")) for s in seen) if x]
    if lv:
        vs.append(min(lv))
        src.append("learned")
    if lr:
        rs.append(min(lr))
    v, r = (min(vs) if vs else fv), (min(rs) if rs else fr)
    pct = CP.SHARE_PCT if runpod else 100
    # (a RunPod GPU box sizes itself - the pinned agent's vcpu() / ram_gb(): the host's threads and its memory.max in GiB)
    bv = HOST_THREADS if runpod else v
    br = round(r * 1e9 / 2 ** 30, 1) if runpod else round(r, 1)
    return {"vcpu": int(v), "ram_gb": round(r, 1), "src": "+".join(src) or "floor", "box_vcpu": int(bv), "box_ram_gb": br,
            "quota": round(min(lq), 2) if lq else None, "pct": pct, "runpod": runpod}


def size_words(ps):
    """pod_size's figures in plain words: "no BOX_VCPU / BOX_RAM_GB sent - the box sizes itself (the pinned image's rule: the host's
    threads and its memory.max of 46.6 GiB - the 9 vCPU / 50 GB its price list gives)"; the floor says that the card's own size is
    not known before its first pod here"""
    size = f"{ps['vcpu']} vCPU / {ps['ram_gb']:g} GB"
    src = str(ps.get("src") or "floor")
    why = (f"RunPod's {size} minimum the create asks for - this card's own size is not known before its first pod here"
           if src == "floor" else
           f"the {size} this PC's last pods of this card had" if src == "learned" else
           f"the {size} its price list gives" if src == "offer" else
           f"{size}: the smaller of its price list and this PC's last pods of this card")
    if not ps.get("runpod"):
        return f"its offer's own share ({why})"
    if ps.get("quota"):
        why += f"; its real share: the {ps['quota']:g}-vCPU quota one of them got"
    return (f"no BOX_VCPU / BOX_RAM_GB sent - the box sizes itself (the pinned image's rule: the host's threads and its memory.max "
            f"of {ps['box_ram_gb']:g} GiB - {why})")


def gpu_box_env(offer, sp=None):
    """what the PC tells a GPU box about its size -> (env, pod_size): NOTHING. The release check (2026-12) timed a RunPod GPU box
    shrunk to 85 % of its pod (BOX_VCPU / BOX_RAM_GB: 1 part at a time x 4 workers on an A40) SLOWER than its own sizing - the
    PINNED image's queue on the host's threads and its memory.max (up to 3 parts at once x 8 / 7 / 4). Vast.ai's box (LOCKED)
    states its own share, as before. pod_size: what the quote and the run's log plan with"""
    return {}, pod_size(offer, sp)


# the box's real CPU share READ OVER SSH (cloudssh.SHARE_SH - any image, the published one too): ONE line per run (Run.read_share),
# kept in the run's history row and the card's learned size (remember_card)
SHARE_FIELDS = ("nproc", "affinity", "cpu.max", "cfs_quota_us", "cfs_period_us", "runpod_cpu_count", "memory.max", "cpu_model")


def quota_cpus(cpu_max=None, cfs_quota=None, cfs_period=None):
    """a cgroup CPU quota in vCPU - cloudbox/ronabox.py quota_cpus' own rule (the selftest pins the two): cgroup v2's cpu.max
    ("<quota> <period>"; "max <period>" = no quota), else v1's cpu.cfs_quota_us / cpu.cfs_period_us (-1 = no quota) -> None for no
    quota, nothing read or a text it does not know"""
    try:
        if cpu_max is not None and str(cpu_max).strip():
            q, _, p = str(cpu_max).strip().partition(" ")
            if q.strip() == "max":
                return None
            q, p = int(q), int(p.strip() or 100000)
        elif cfs_quota is not None and cfs_period is not None:
            q, p = int(str(cfs_quota).strip()), int(str(cfs_period).strip())
        else:
            return None
    except (TypeError, ValueError):
        return None
    return round(q / p, 3) if q > 0 and p > 0 else None


def parse_share(text):
    """cloudssh.SHARE_SH's answer (key=value lines) -> {read, nproc, affinity, cpu_quota (vCPU), runpod_cpu_count, mem_max_gb,
    cpu_model}: None / "" where the box gave nothing or something else, read False when no line came back. Only these fields and
    plain values (a number, a short text) are ever kept - tools/cloud_cpu_probe.py parse_share's rule"""
    kv = {}
    for line in str(text or "").splitlines():
        k, sep, v = line.partition("=")
        if sep and k.strip() in SHARE_FIELDS and k.strip() not in kv:
            kv[k.strip()] = v.strip()

    def whole(s):                                          # (ASCII digits only: str.isdigit() takes "²", which int() refuses)
        return int(s) if s and re.fullmatch(r"[0-9]{1,5}", s) and 0 < int(s) < 100000 else None
    mm = kv.get("memory.max") or ""
    return {"read": bool(kv), "nproc": whole(kv.get("nproc")), "affinity": whole(kv.get("affinity")),
            "cpu_quota": quota_cpus(cpu_max=kv.get("cpu.max") or None, cfs_quota=kv.get("cfs_quota_us") or None,
                                    cfs_period=kv.get("cfs_period_us") or None),
            "runpod_cpu_count": whole(kv.get("runpod_cpu_count")),
            "mem_max_gb": (round(int(mm) / 2 ** 30, 1) if re.fullmatch(r"[0-9]{1,16}", mm) and 0 < int(mm) < 1 << 50 else None),
            "cpu_model": " ".join(re.sub(r"[^\w .,:/()@+-]", " ", kv.get("cpu_model") or "")[:200].split())[:80]}


def share_seen_line(sh, sent=None, why=""):
    """the ONE line a run prints about the share its box really got (read over ssh - parse_share) and the size the PC sent it.
    sent: (BOX_VCPU, BOX_RAM_GB) or None (a box that sizes itself - every RunPod GPU box since the release check). A quota under
    the size sent is stated as a fact alone: no quote sizes a box with a quota (the box sizes itself; the quote times its Chrome
    workers on its share - share_load)"""
    sh = sh or {}
    tail = (f" - it renders as BOX_VCPU {sent[0]} / BOX_RAM_GB {sent[1]:g}" if sent else " - no BOX_VCPU was sent: it sizes itself")
    if not sh.get("read"):
        return f"[cloud] the box's real CPU share could not be read ({why or 'no answer'}){tail}"
    q, rc = sh.get("cpu_quota"), sh.get("runpod_cpu_count")
    parts = [f"a cgroup quota of {q:g} vCPU" if q else "no cgroup CPU quota",
             f"RUNPOD_CPU_COUNT {rc} (RunPod's vCPU for this pod)" if rc else "no RUNPOD_CPU_COUNT",
             f"memory.max {sh['mem_max_gb']:g} GB" if sh.get("mem_max_gb") else "no memory.max"]
    aff = sh.get("affinity")
    host = (f"; affinity {aff}" + (" (the host's threads - never its share)" if (q and aff > q) or (rc and aff > rc) else "")) if aff else ""
    line = f"[cloud] the box's real CPU share: {', '.join(parts)}{host}" + (f", {sh['cpu_model']}" if sh.get("cpu_model") else "") + tail
    if sent and q and int(q) < int(sent[0]):
        line += " - its quota is SMALLER than that"
    return line


_WORKERS_LINE = re.compile(r"W ([0-9a-f]{64}) --- render part (\d{1,4}) (?:--gpu|cpu) workers (\d{1,3})")
_STARTED_LINE = re.compile(r"S ([0-9a-f]{64}) (\d{9,11}(?:\.\d{1,17})?)")


def parse_workers(text):
    """cloudssh.workers_sh's answer -> {a part's box sha: the Chrome workers its last render ran with} (other lines ignored)"""
    out = {}
    for line in str(text or "").splitlines():
        m = _WORKERS_LINE.fullmatch(line.strip())
        if m and 0 < int(m.group(3)) <= 64:
            out[m.group(1)] = int(m.group(3))
    return out


def parse_started(text):
    """cloudssh.workers_sh's answer -> {a part's box sha: when its last render started on the box (its job.json "started": the
    box's clock, seconds)} - learn_x times each part's load with them (other lines ignored)"""
    out = {}
    for line in str(text or "").splitlines():
        m = _STARTED_LINE.fullmatch(line.strip())
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def auto_jobs(cpu, ram):
    """render_parts.auto_jobs' rule for a box (cloudbox/ronabox.py has the same; the selftest pins all three)"""
    return max(1, min(3, cpu // 6, int(ram // 8)))


def box_workers(jobs, cpu, ram):
    mem = int(ram * 1e9 / 2 ** 20 * 0.5 // 1536) // max(jobs, 1)
    return max(2, min(8, cpu * 2 // 3 // max(jobs, 1), mem))


def box_part_videos(cpu, ram):
    """the most <video> clips one part's page may hold on a processor-only box of this size (its RAM - the design note: a part of
    30-40 clips takes ~17-23 GB while HyperFrames unpacks them at 15+ threads, so 2 parts on a 16 vCPU / 32 GB box can run out).
    HyperFrames extracts every clip of a part at once (one ffmpeg each: render_parts.CLIP_GB, 0.08 GB + 0.033 GB a thread, at most 15
    threads), `auto_jobs` parts at once, beside their Chrome workers (1.5 GB each, HyperFrames' own rule): what 80 % of the box's
    RAM pays for - never more than render_parts.PART_VIDEOS (a GPU box's cap), never fewer than PART_VIDEOS_MIN. The general-purpose
    16 / 32 vCPU boxes (4 GB a vCPU) keep 30; a box with 2 GB a vCPU would get 11"""
    from studio import render_parts as RP
    jobs = auto_jobs(int(cpu), float(ram))
    nw = box_workers(jobs, int(cpu), float(ram))
    per = RP.CLIP_GB[0] + RP.CLIP_GB[1] * min(int(cpu), 15)
    budget = float(ram) * 0.8 / jobs - nw * 1.5
    return max(RP.PART_VIDEOS_MIN, min(RP.PART_VIDEOS, int(budget / per)))


# ------------------------------------------------------------------ the GPU box's CPU share in the TIME (2026-12-02, the fallback's review)
# A RunPod GPU box sizes itself on the HOST's threads (pod_size), so all its parts' Chrome workers share its CPU share - 85 % of the
# pod's vCPU. The release check (one A40 pod, a 7.65-vCPU quota, the same 2 parts three times): sized to its share, 1 part x 4
# workers, its parts' x was 1.17 / 1.22; sizing itself, 2 parts x 7 = 14 workers, 4.16 - 3.5 x the 4 workers' figure, the same ~23
# frames a second. SERVER_X alone planned that run at 117 s where it took 233.7 (main had planned 284)
def share_vcpu(vcpu=None, quota=None):
    """the vCPU a RunPod GPU pod may really use - its CPU share: cloudprov.SHARE_PCT % of RunPod's vCPU for it (the cgroup quota two
    real pods had: an A40's 9 -> 7.65, an L40S's 32 -> 27.2), or a quota read on one of its pods when that is smaller -> None when
    neither is known"""
    v, q = _pos(vcpu), _pos(quota)
    vals = [s for s in (v * CP.SHARE_PCT / 100 if v else None, q) if s]
    return round(min(vals), 2) if vals else None


def share_workers(share, ram):
    """the Chrome workers in all - its parts at once x the workers each, the box agent's own rule - a box sized to its CPU share
    would run: what that share feeds at the server penalty SERVER_X (an A40's 7.65 -> 1 part x 4 = 4)"""
    v = max(1, int(float(share)))
    j = auto_jobs(v, float(ram))
    return j * box_workers(j, v, float(ram))


def share_load(share, ram, live, nw):
    """how many times more Chrome workers a box that sizes itself runs (live parts at once x nw workers each) than its CPU share
    feeds (share_workers): each worker's capture is that much slower than x says (the A40: 3 parts x 4 = 12 -> 3.0, 2 x 7 -> 3.5,
    1 x 8 -> 2.0). 1.0 when it runs no more than that, or its share is not known (a box sized to its own share: Vast.ai, LOCKED;
    the processor-only box, LOCKED)"""
    if not _pos(share):
        return 1.0
    return max(1.0, int(live) * int(nw) / share_workers(share, ram))


def estimate(offer, frames, up_bytes, up_first, mbps=None, sp=None):
    """one offer's minutes and dollars for these parts (frames: each part's frame count) -> {min, usd, cap_min, cap_usd, ...}.
    cap = the box's absolute deadline: 2 x the estimate + 30 min (+ the boot) - the box deletes itself then whatever happens;
    worst = cap + what up to 2 more boxes may bill while they fail (FAIL_BOX_S each, at up to +10 % - judge graft e). The run's
    own ceiling is this worst figure (Run.offers_to_try): the "never more than" the member said yes to holds on every path.
    sp: the speed file's data (_speed()) - quote and rent read it ONCE for all their offers and pass it (2026-11-15 review: read
    once per offer, a speed file that could not be read made every quote wait ~0.3 s per offer); None = read it here.
    2026-11-28 (findings 2 + 3): a GPU box's parts at once and Chrome workers are the ones it REALLY runs (pod_size: a RunPod box
    sizes itself - the pinned agent's rule on the host's threads and the pod's memory.max; every card its own minutes from its own
    RAM and its learned speed), its workers from the parts it runs at once for THIS video (the box's own rule: fewer parts than it
    could run = more workers each), the upload from upload_speed (the slowest measured here, else
    the marked estimate). A processor-only box (LOCKED) keeps its offer's real size. 2026-12-02 (the fallback's review): a RunPod GPU
    box's Chrome workers are timed on its CPU share (share_load - SERVER_X alone planned the release check's A40 run at half the
    233.7 s it took); share_vcpu / load are in the row"""
    sp = _speed() if sp is None else sp
    up_v, up_meas, up_n = upload_speed(sp)
    up = float(mbps or up_v)
    kind = CP.offer_kind(offer)                     # (a processor-only box: libx264's figure, its own learned speed - LOCKED)
    grp, key = speed_key(offer)
    xe = (sp.get(grp) if isinstance(sp.get(grp), dict) else {}).get(key)
    xe = xe if isinstance(xe, dict) else {}
    x = _pos(xe.get("x")) or SERVER_X
    if kind != "cpu" and not xe.get("w"):
        # (a GPU card's x learned before 2026-11-30 used the rule's fewest Chrome workers - fewer than its box really ran - so it
        # reads too fast: never under SERVER_X - on its share, below - until a run learns it again with the workers each part ran -
        # learn_x, remember_speed)
        x = max(x, SERVER_X)
    if kind == "cpu":
        ps = {"vcpu": int(offer["vcpu"]), "ram_gb": float(offer["ram_gb"]), "src": "offer", "box_vcpu": int(offer["vcpu"]),
              "box_ram_gb": float(offer["ram_gb"])}
    else:
        ps = pod_size(offer, sp)
    cpu, ram = int(ps["box_vcpu"]), float(ps["box_ram_gb"])
    jobs = auto_jobs(cpu, ram)
    # a GPU box: its Chrome workers from the parts it runs at once for THIS video (cloudbox/ronabox.py worker: min(jobs, the parts in
    # flight) at once - fewer parts than it could run = more workers each); a processor-only box (LOCKED): unchanged - its fewest
    # workers (all its parts at once)
    live = jobs if kind == "cpu" else max(1, min(jobs, len(frames) or 1))
    nw = box_workers(live, cpu, ram)
    # a RunPod GPU box: its live x nw Chrome workers share its CPU share - timed on it (share_load: an A40's 3 x 4 = 3 x what its
    # 7.65 vCPU feed). A card's x learned with the workers its parts really ran ("w") is per share worker (learn_x): multiplied back;
    # an x from before (no "w") carried its box's load already: it counts only when it is slower (never multiplied again)
    share = share_vcpu(ps["vcpu"], ps.get("quota")) if kind != "cpu" and ps.get("runpod") else None
    load = share_load(share, ram, live, nw)
    xp = x * load if kind == "cpu" or xe.get("w") else max(x, SERVER_X * load)
    part_s = [part_seconds(f, nw, xp, kind) for f in frames]
    rounds = math.ceil(len(frames) / jobs) if frames else 0
    render_min = (max(part_s) if part_s else 0) * rounds / 60
    up_min = up_bytes * 8 / (up * 1e6) / 60
    up_first_min = up_first * 8 / (up * 1e6) / 60
    last_dl = (frames[-1] if frames else 0) * BYTES_PER_FRAME * 8 / (DOWN_MBPS_DEFAULT * 1e6) / 60
    box_min = BOOT_MIN + 1 + max(up_min, up_first_min + render_min) + last_dl + 0.5
    down_gb = sum(frames) * BYTES_PER_FRAME / 1e9
    usd_h = float(offer["usd_h"]) + float(offer.get("disk_usd_h") or 0)
    # the network both ways at the DEARER of the two rates: Vast names inet_up / inet_down from the HOST's side (the PC's upload is
    # the host's inbound traffic - its speed filters read the same way), so billing each direction at the higher rate is honest
    # whichever way Vast means it (a $0.08/GB download host billed the PC's 5 GB upload at $0.005 = $0.03 quoted, ~$0.40 billed)
    net_rate = max(float(offer.get("inet_up_usd_gb") or 0), float(offer.get("inet_down_usd_gb") or 0))
    net = (up_bytes / 1e9 + down_gb) * net_rate
    usd = box_min / 60 * usd_h + net
    cap_min = 2 * box_min + 30
    cap_usd = cap_min / 60 * usd_h + net
    worst = cap_usd + (MAX_BOXES - 1) * FAIL_BOX_S / 3600 * usd_h * PRICE_SLACK   # the next offers may cost up to +10 %
    return {"min": round(box_min, 1), "usd": round(usd, 3), "cap_min": round(cap_min), "cap_usd": round(cap_usd, 2), "net_usd": round(net, 4),
            "worst_usd": round(worst, 2), "up_gb": round(up_bytes / 1e9, 2), "down_gb": round(down_gb, 2), "up_min": round(up_min, 1),
            "jobs": live, "workers": nw, "box_vcpu": cpu, "box_ram_gb": ram, "pod_vcpu": ps["vcpu"], "size_src": ps["src"],
            "share_vcpu": share, "load": round(load, 2),
            "up_mbps": round(up, 2), "up_measured": bool(up_meas and not mbps), "up_runs": up_n,
            "speed_measured": abs(xp - SERVER_X * load) > 1e-9}


def _plan_parts(slug):
    """(frames per part, upload bytes, first part's bytes, built?) - the real pack when the parts are built and match the edit,
    else a forecast from the edit (render_parts.default_parts, the clips on disk + the fonts once)"""
    from studio import render_parts as RP
    lg = ledger(slug)
    if lg.get("inputs") == inputs_sig(slug) and lg.get("parts"):
        try:
            pk = cloudpack.pack(slug, len(lg["parts"]))
            todo = [k for k in pk["parts"] if not _part_done(slug, k, pk["parts"][k]["sig"], lg)]
            frames = [pk["parts"][k]["frames"] for k in todo]
            shas = {}
            for k in todo:
                for rel, sha, size in pk["parts"][k]["files"]:
                    shas[sha] = size
            first = sum(s for _, _, s in pk["parts"][todo[0]]["files"]) if todo else 0
            return frames, sum(shas.values()), first, True
        except cloudpack.PackRefused:
            pass
    plan = _j(P(slug, "plan.json"), {}) or {}
    wd = _j(P(slug, "words.json"), {}) or {}
    total = float(wd.get("duration") or 0) + 0.4
    n = RP.default_parts(plan) if plan.get("shots") else 1
    frames = [math.ceil(total / n * 30)] * n
    reg = _j(P(slug, "sources.json"), {}) or {}
    clips = 0
    for v in reg.values():
        f = (v or {}).get("file") if isinstance(v, dict) else None
        if f and os.path.isfile(P(slug, f)):
            clips += os.path.getsize(P(slug, f))
    up = int(clips * 0.85 + 33e6 + total * 11.5e6 / 60 * 0.2 + n * 2e6)   # clips re-encoded ~ the same size, fonts once, the sounds
    return frames, up, up // max(1, n), False


def wide_line(rows, pick):
    """video-time item 11: the 16+ vCPU card the quote shows as an "or" line (rows: the estimated wide offers) - the RTX 3090, else
    the L40S (CP.WIDE_CARDS' order: the first one free whose own minutes beat the pick's by at least WIDE_GAIN_MIN - faster per
    video). Never the pick, never without one (no regular card free: a box with that floor is not free either)"""
    if not pick:
        return None
    for gid in CP.WIDE_CARDS:
        r = next((r for r in rows if r.get("gpu_id") == gid and CP.offer_class(r) == "wide"), None)
        if r and float(r["min"]) <= float(pick["min"]) - WIDE_GAIN_MIN:
            return r
    return None


def _all_offers(providers, need, kinds=("gpu", "cpu")):
    """[(offer, provider name)] from every provider with a key, cheapest first - a provider that fails is skipped (its reason kept).
    Only OPEN providers are ever asked (provider_open: Vast.ai stays out until its own real test - every quote and every run's
    fallback goes through here). kinds: "gpu" (the GPU boxes), "wide" (the 16+ vCPU GPU boxes: video-time item 11 - the quote's
    "or" line, a run on one - asked ONLY while wide_open(): LOCKED) and / or "cpu" - the processor-only boxes, asked ONLY while
    cpu_open() (LOCKED: never a catalog call on a member's PC); a run asks only its own class (Run.offers_to_try)"""
    offers, errs = [], []
    for name in providers:
        if not provider_open(name):
            continue
        if not CP.fake_on() and not cloudkeys.get(name):
            continue
        if "gpu" in kinds:
            try:
                prov = CP.get_provider(name)
                offers += CP.retry(lambda: prov.offers(need), tries=3)
            except CP.CloudError as e:
                errs.append(f"{cloudkeys.LABEL.get(name, name)}: {e}")
        if "wide" in kinds and wide_open():           # (LOCKED until its real test: never a 16+ price call on a member's PC)
            try:
                prov = CP.get_provider(name)
                offers += CP.retry(lambda: prov.wide_offers(need), tries=2)
            except CP.CloudError as e:
                errs.append(f"{cloudkeys.LABEL.get(name, name)} (16+ vCPU): {e}")
        if "cpu" in kinds and cpu_open():
            try:
                prov = CP.get_provider(name)
                offers += CP.retry(lambda: prov.cpu_offers(need), tries=3)
            except CP.CloudError as e:
                errs.append(f"{cloudkeys.LABEL.get(name, name)} (the box without a graphics card): {e}")
    return offers, errs


def quote(slug, provider=None, save=True):
    """{offers [<= 3 GPU boxes + a tester's 16+ vCPU "or" line and CPU lines], pick, local_min, parts, frames, errors, at} - the
    GPU, minutes and dollars of each offer, BEFORE renting. Costs nothing (price-list calls only: RunPod's regular list - + the same
    list with the 16+ vCPU floor once that line is open, wide_open). The pick: the cheapest in total, unless a faster one costs
    <= 25 % more and saves >= 20 % of the time - among the regular GPU boxes only. Saved to out/cloud/quote.json (`run` refuses
    without a fresh one). Locked: Refused, no price asked.
    Only the open providers (provider_open): a provider that is not open (Vast.ai until its own test) -> Refused, no price asked."""
    if not unlocked():
        raise Refused(LOCKED_MSG)
    if provider and not provider_open(provider):
        raise Refused(VAST_LOCKED_MSG if provider == "vast" else f"there is no provider called {provider!r} (runpod)")
    cloudkeys.hold_environ()
    frames, up, first, built = _plan_parts(slug)
    disk = max(40, int((up * 2 + sum(frames) * BYTES_PER_FRAME) / 1e9) + 20)
    providers = [provider] if provider else open_providers()
    offers, errs = _all_offers(providers, {"disk_gb": disk, "frames": sum(frames)})
    sp = _speed()                                    # once for every offer (2026-11-15 review: never once per offer)
    rows = []
    for o in offers:
        e = estimate(o, frames, up, first, sp=sp)
        rows.append(dict(o, **e))
    rows.sort(key=lambda r: (r["usd"], r["min"]))
    # the pick is ALWAYS a GPU box: a processor-only box (LOCKED - only a tester's quote has one) is never auto-picked across kinds
    # - its offer knows its real vCPU while a GPU box's minutes rest on a planned size (its price list's least pod, else the 8 / 24
    # floor - timed on its CPU share), so it would win on a figure the GPU box may beat (the Vast.ai trap the module header notes).
    # It is an "or" line: the cheapest of each size, after the GPU ones
    gpu_rows = [r for r in rows if CP.offer_class(r) == "gpu"]
    pick = gpu_rows[0] if gpu_rows else None
    for r in gpu_rows[1:]:
        if pick and r["usd"] <= pick["usd"] * 1.25 and r["min"] <= pick["min"] * 0.8:
            pick = r
            break
    show = ([pick] + [r for r in gpu_rows if r is not pick])[:3] if pick else []
    # video-time item 11: a 16+ vCPU card (the RTX 3090, else the L40S - made with that floor) as an "or" line with ITS OWN minutes
    # and price, only when it is faster per video than the pick - never the pick (asked on its own and fail-soft: a refusal there
    # never costs the regular offers; its errors are not the member's). LOCKED until its real test: wide_open()
    if pick and wide_open():
        try:
            wide, _ = _all_offers(providers, {"disk_gb": disk, "frames": sum(frames)}, kinds=("wide",))
            wl = wide_line([dict(o, **estimate(o, frames, up, first, sp=sp)) for o in wide], pick)
        except Exception:                            # noqa: BLE001 - a nicety: an answer it cannot read never costs the quote
            wl = None
        if wl:
            show.append(wl)
    by_size = {}
    for r in rows:
        if CP.offer_kind(r) == "cpu":
            by_size.setdefault(int(r["vcpu"]), r)
    show += [by_size[n] for n in sorted(by_size)]
    try:
        from studio import fastexport as FE
        local = FE.estimate(slug).get("normal_min")
    except Exception:                                # noqa: BLE001 - the comparison is a nicety
        local = None
    q = {"v": VERSION, "at": time.time(), "slug": slug, "offers": show, "pick": pick["id"] if pick else None, "local_min": local,
         "parts": len(frames), "frames": sum(frames), "built": built, "disk_gb": disk, "errors": errs}
    if save:
        _put(quote_path(slug), q)
    return q


def upload_words(o):
    """the ONE plain line naming the upload speed a quote used (its offers all use the same): measured here (the slowest of this
    PC's last cloud uploads) or the marked estimate. A measured figure is named as it is, a small one too (estimate keeps 2
    decimals: a measured 0.04 read 0.0 there and this line named the 5 Mbit/s estimate as measured)"""
    mb = float(o["up_mbps"]) if o.get("up_mbps") is not None else UP_MBPS_DEFAULT
    if o.get("up_measured"):
        n = int(o.get("up_runs") or 1)
        return (f"upload: {mb:g} Mbit/s - measured on this PC's cloud render{'s' if n != 1 else ''} "
                f"({'the slowest of its last ' + str(n) if n > 1 else 'its last one'}: the quote never times the upload faster)")
    return (f"upload: {mb:g} Mbit/s - ESTIMATED: no cloud render has measured this PC's upload yet (the first one does; a slower "
            f"line makes the run longer than quoted)")


def _box_words(o):
    """a GPU line's box: "3 parts at once x 4 Chrome workers - the box sizes itself on the 9 vCPU its price list gives, timed on
    its 7.65-vCPU share" (share_load: all its workers share it)"""
    jobs, nw, bv = o.get("jobs"), o.get("workers"), o.get("box_vcpu")
    if not (jobs and nw and bv):
        return f"{o.get('vcpu')} vCPU"
    at = "1 part at a time" if int(jobs) == 1 else f"{int(jobs)} parts at once"
    if o.get("provider") != "runpod":
        return f"{at} x {int(nw)} Chrome workers on {int(bv)} vCPU (its offer's own share)"
    src, pv = str(o.get("size_src") or ""), int(o.get("pod_vcpu") or 0)
    pod = (f"the {pv}-vCPU floor the create asks for - this card's own size is learned on its first pod here" if src == "floor" else
           f"the {pv} vCPU this PC's last pods of this card had" if src == "learned" else
           f"the {pv} vCPU its price list gives" if src == "offer" else
           f"{pv} vCPU: the smaller of its price list and this PC's last pods of this card")
    share = _pos(o.get("share_vcpu"))
    return f"{at} x {int(nw)} Chrome workers - the box sizes itself on {pod}" + (f", timed on its {share:g}-vCPU share" if share else "")


def quote_lines(q):
    out = []
    for o in q.get("offers") or []:
        star = "*" if o["id"] == q.get("pick") else " "
        stock = str(o.get("stock") or "").lower()      # RunPod's stockStatus (Vast.ai's offers carry none)
        stock = f" (stock: {stock})" if stock in ("high", "medium", "low") else ""
        tail = (f"about {o['min']:.0f} min and ${o['usd']:.2f}; the box deletes itself after {o['cap_min']} min whatever happens (never "
                f"more than ${o['worst_usd']:.2f}); uploads {o['up_gb']:.2f} GB (~{o['up_min']:.0f} min at {float(o['up_mbps']):g} "
                f"Mbit/s{'' if o['up_measured'] else ', estimated'})")
        if CP.offer_kind(o) == "cpu":                  # (LOCKED: only a tester's quote has one - an "or" line, never the pick)
            price = (f"${o['usd_h']:.2f}/h at most - RunPod did not show this key the price: a CEILING of "
                     f"${CP.CPU_CEILING_USD_VCPU_H:.2f} a vCPU-hour, the box is deleted at once if RunPod bills more"
                     if o.get("price_source") == "ceiling" else f"${o['usd_h']:.2f}/h")
            out.append(f"  or {o['id']}: NO graphics card - it encodes on the processor: {o['gpu']}, {o['ram_gb']:.0f} GB RAM at "
                       f"{cloudkeys.LABEL.get(o['provider'], o['provider'])} - {price}{stock}, {tail}")
            continue
        if CP.offer_class(o) == "wide":                # (video-time item 11: an "or" line, never the pick - wide_line)
            out.append(f"  or {o['id']}: {o['gpu']} at {cloudkeys.LABEL.get(o['provider'], o['provider'])} - ${o['usd_h']:.2f}/h{stock}, "
                       f"a box made with at least {CP.WIDE_VCPU} vCPU / {CP.WIDE_RAM_GB} GB - FASTER per video than the pick: "
                       f"{_box_words(o)}, {tail}")
            continue
        out.append(f"{star} {o['id']}: {o['gpu']} at {cloudkeys.LABEL.get(o['provider'], o['provider'])} - ${o['usd_h']:.2f}/h{stock}, "
                   f"{_box_words(o)}, {tail}")
    if q.get("offers"):
        out.append("  " + upload_words(q["offers"][0]))
    if q.get("local_min"):
        out.append(f"  this PC: about {q['local_min']:.0f} min (render + sound pass + Premiere export)")
    for e in q.get("errors") or []:
        out.append(f"  ({e})")
    return out


def no_new_ask_line(q):
    """what starts WITHOUT a new ask, said WITH the price before the member's yes (2026-11-15): the chat's offer is made from the
    make-video skill's step 5 and these lines - the editor-export guide, whose Money rules said it, loads only after the yes - so
    `quote` prints it, as the page's confirm box does (idx.cl.ask_slack). What a run does: Run.offers_to_try (PRICE_SLACK, the
    confirmed offer's provider only) under the quote's "never more than" (the run's ceiling)"""
    provs = sorted({str(o.get("provider") or "") for o in q.get("offers") or []})
    card = (f"another free {cloudkeys.LABEL.get(provs[0], provs[0])} card" if len(provs) == 1
            else "another free card at the SAME provider")
    pct = round((PRICE_SLACK - 1) * 100)
    cpu = any(CP.offer_kind(o) == "cpu" for o in q.get("offers") or [])
    wide = any(CP.offer_class(o) == "wide" for o in q.get("offers") or [])
    return (f"[cloud] say it WITH the price, before the member's yes - what starts WITHOUT a new ask: the price up to {pct} % higher "
            f"when the box starts, or (that card taken, or its box failed) {card} at most {pct} % dearer - never above the offer's "
            f"\"never more than\" (a bigger rise: quote again, ask again)"
            + (f"; the {CP.WIDE_VCPU}+ vCPU \"or\" line: only another free {CP.WIDE_VCPU}+ vCPU box (never a smaller one)" if wide else "")
            + (f"; the box without a graphics card (an \"or\" line - LOCKED, a tester only): only another free box of the SAME size "
               f"(vCPU and RAM), never a GPU card - and it has no graphics card: it encodes on the processor" if cpu else ""))


def over_max_words(offer, e, max_usd, need):
    """Run.rent's refusal of an offer whose estimate does not fit the run's maximum: the figure the editor-export skill quotes ("does
    not fit the maximum of $3.00"), the reason - the maximum must pay for 1.2 x the estimate's minutes (the box's deadline), so a
    slower render still finishes - with the least maximum that fits (need: what the run spent + the network + 1.2 x the minutes at
    the card's rate with its disk, up to the next cent) and, while this PC's upload is the marked estimate, that a shorter video's
    cloud render measures it first (2026-12-02, review r4: a page-only member read "$2.73 does not fit $3.00" as a contradiction)"""
    s = (f"the estimate on {offer['gpu']} (${e['usd']:.2f}) does not fit the maximum of ${max_usd:.2f}: the box must be able to run "
         f"1.2 x its {e['min']:.0f} min so a slower render still finishes - that needs a maximum of "
         f"${math.ceil(need * 100 - 1e-6) / 100:.2f}")
    if not e.get("up_measured"):
        s += (f"; its minutes rest on the {float(e.get('up_mbps') or UP_MBPS_DEFAULT):g} Mbit/s upload ESTIMATE - a shorter video's "
              f"cloud render first measures this PC's upload")
    return s


# ------------------------------------------------------------------ the edit's own signature (rebuild or not)
def inputs_sig(slug):
    """the edit a build is made from: plan / words / sources / job options (the build env) - equal = the built parts are still
    this edit's (a rebuild would re-encode every clip: new bytes, a new upload and a new paid render). An edit with a website card
    also carries the card rule's revision (studio/webcard.py REV, 2026-11-16): parts built with the old "80% 26%" zoom are built
    and rendered again - every other edit keeps its signature"""
    h = hashlib.sha256()
    for n in ("plan.json", "words.json", "sources.json"):
        try:
            h.update(open(P(slug, n), "rb").read())
        except OSError:
            h.update(b"-")
    o = ((_j(P(slug, "job.json"), {}) or {}).get("options") or {})
    h.update(json.dumps({k: o.get(k) for k in ("runner", "sound_pass", "autopilot", "sfx")}, sort_keys=True).encode())
    reg = _j(P(slug, "sources.json"), {}) or {}
    if isinstance(reg, dict) and any(isinstance(v, dict) and v.get("platform") == "web" for v in reg.values()):
        from studio import webcard
        h.update(f"\nwebcard {webcard.REV}".encode())
    return h.hexdigest()[:32]


def _part_done(slug, k, sig, lg):
    """part k is on this PC and paid for: its part.mp4 still has the sha it was downloaded with AND its signature is unchanged"""
    row = (lg.get("parts") or {}).get(str(k)) or {}
    p = os.path.join(PROJ, f"{slug}_p{k}", "out", "part.mp4")
    if row.get("state") != "downloaded" or row.get("sig") != sig or not os.path.isfile(p):
        return False
    st = os.stat(p)
    if row.get("local_size") == st.st_size and row.get("local_mtime") == st.st_mtime_ns:
        return True                                      # unchanged since the download (no re-hash of 50 MB per part)
    return _sha(p) == row.get("local_sha")


# ------------------------------------------------------------------ the run
class Run:
    def __init__(self, slug, offer_id=None, provider=None, finish=False, max_usd=None, check=True, guard=True, resume=False):
        self.slug, self.offer_id, self.provider_name, self.finish = slug, offer_id, provider, finish
        self.max_usd = float(max_usd) if max_usd else MAX_USD
        self._max_explicit = bool(max_usd)              # --max-usd: the member's own ceiling, never lowered to the quote's worst
        self.check, self.guard, self.resume = check, guard, resume
        # True once go() runs under PcLock + _RenderLock: only then are the ledger's run, box and keys THIS process's. A run refused
        # before (another live run of this video, another video's run, disk space ...) never deletes their keys, never marks their
        # ledger "error" and never writes over a live run's card - a live box's next ssh call would fail on a deleted known_hosts
        self.owned = False
        self.lg = ledger(slug)
        self.prov = None
        self.box = None                                   # the ledger's box row (id, label, provider, deadline, usd_h ...)
        self.tp = None
        self.halt = threading.Event()
        self.up_err = []
        self.t0 = time.time()
        self.progress_at = time.time()
        self.torn = False
        self.boxes_tried = 0
        self.rows_lock = threading.RLock()                 # the parts' ledger states: the uploader thread and the main loop (uploader)

    # ---- ledger
    def save(self):
        self.lg["v"] = VERSION
        _put(run_path(self.slug), self.lg)

    def st(self, state, pct=None, detail=None, **kw):
        d = {"state": state, "pid": os.getpid()}
        if pct is not None:
            d["pct"] = round(pct)
        if detail is not None:
            d["detail"] = detail
        d.update(kw)
        if self.box:                                      # (kind: the card's own words for a box without a graphics card)
            d.update(gpu=self.box.get("gpu"), provider=self.box.get("provider"), usd_h=self.box.get("usd_h"), usd=round(self.spent(), 3),
                     cap_usd=self.lg.get("spend", {}).get("cap"), label=self.box.get("label"), kind=CP.offer_kind(self.box))
        stall = getattr(self, "stall_s", None) if state in ("uploading", "rendering", "downloading") else None   # (render watch:
        d.update(progress_at=round(self.progress_at, 1) if stall else None,   # the studio's own stall clock - app.status watch /
                 stall_s=round(stall) if stall else None)                     # check and status read it; none before pump() set
        #   it, an older run's never shows - and none once the box stopped working: the join / sound pass after its deletion said
        #   "the studio deletes the box by itself" (2026-11-24 review)
        set_state(self.slug, **d)
        try:
            from studio import progress
            if state in ("building", "renting", "starting", "uploading", "rendering", "downloading"):
                progress.set(self.slug, "build" if state == "building" else "render", pct or 0,
                             f"cloud render: {detail or state}", quiet=True)
        except Exception:                                 # noqa: BLE001
            pass

    def spent(self):
        """dollars of THIS run so far: every deleted box (history: its minutes + the network of a box that ran), the live one's
        minutes + its network (counted from the start: OverBudget and the max price must see it before it is billed), and every
        box of the run left behind unconfirmed (lg['left']) - it bills until its deadline or a later delete"""
        rid, now = self.lg.get("runid"), time.time()
        hist = [h for h in self.lg.get("history") or [] if h.get("runid") == rid]
        usd = sum(float(h.get("usd") or 0) for h in hist)
        live_id = None
        if self.box and self.box.get("created") and not self.box.get("destroyed"):
            live_id = self.box.get("id")
            usd += (now - self.box["created"]) / 3600 * float(self.box.get("usd_h") or 0)
            if self.box.get("ran"):
                usd += float(self.box.get("net_usd") or 0)
        for x in self.lg.get("left") or []:
            if x.get("deleted") or not x.get("id") or x.get("id") == live_id:
                continue
            h = next((h for h in hist if h.get("box") == x["id"] and not h.get("destroyed")), None)
            if h and h.get("created"):
                usd += max(0.0, min(now, float(x.get("deadline") or now)) - float(h["created"])) / 3600 * float(h.get("usd_h") or 0)
        return usd

    def stopped(self):
        if os.path.exists(stop_path(self.slug)):
            raise Stopped("stopped on the page")
        if self.halt.is_set():
            raise Stopped("stopped")

    def ctl(self, cmd, data=None, timeout=120):
        """one ctl call to the box, retried while the network blips: one dropped ssh call must never end a paid run (and delete
        a box full of rendered parts). Every ctl command is idempotent on the box (have / seal / submit / status answer the same
        when asked twice), so a retry is safe. After CTL_GRACE_S the TransportError ends the run (the box keeps rendering
        meanwhile: its own HB_LOST is 8 min). A host key that is not ours is never retried; the page's Stop is still seen."""
        t0 = time.time()
        while True:
            try:
                return self.tp.ctl(cmd, data, timeout=timeout)
            except cloudssh.TransportError as e:
                if "host key" in str(e).lower() or time.time() - t0 > CTL_GRACE_S:
                    raise
                say(f"[cloud] the box did not answer '{cmd}' ({e}) - trying again")
                time.sleep(min(10.0, max(0.2, POLL_S / 3)))
                self.stopped()

    # ---- 1-3: build + pack (before renting: never billed)
    def chosen(self):
        """the quoted offer this run starts from (--offer, else the quote's pick) - None without one (read before the build: a
        processor-only box's parts are cut to its RAM - part_videos)"""
        q = _j(quote_path(self.slug), {}) or {}
        quoted = {o.get("id"): o for o in q.get("offers") or [] if isinstance(o, dict)}
        return quoted.get(self.offer_id) if self.offer_id else quoted.get(q.get("pick"))

    def part_videos(self):
        """the most video clips a built part may hold for the box this run rents: render_parts.PART_VIDEOS (a GPU box - as always),
        or a processor-only box's RAM cap (box_part_videos - a fallback box is the same size: Run.offers_to_try)"""
        from studio import render_parts as RP
        o = self.chosen()
        if o and CP.offer_kind(o) == "cpu":
            try:
                return box_part_videos(int(o["vcpu"]), float(o["ram_gb"]))
            except (KeyError, TypeError, ValueError):
                pass
        return RP.PART_VIDEOS

    def build(self):
        from studio import render_parts as RP
        plan = _j(P(self.slug, "plan.json"), {}) or {}
        sig = inputs_sig(self.slug)
        n = int((self.lg.get("parts_n") or 0))
        prebuilt = CP.fake_on() and os.environ.get("RONA_CLOUD_TEST_PREBUILT") == "1"
        videos = self.part_videos()
        reuse = False
        if (self.lg.get("inputs") == sig and n) or prebuilt:
            n = n or int((_j(P(self.slug, "parts.json"), {}) or {}).get("parts") or 0)
            try:
                pk = cloudpack.pack(self.slug, n) if n else None
                reuse = bool(pk) and (prebuilt or all(str(k) in (self.lg.get("parts") or {}) and
                                                      self.lg["parts"][str(k)].get("sig") == pk["parts"][k]["sig"] for k in pk["parts"]))
            except cloudpack.PackRefused:
                reuse = False
        if reuse and not prebuilt:                     # 2026-11-16 (bug mwj48xrg): parts built before the fix may hold a voice slice from
            why = RP.voice_problems(self.slug, n, "nothing was rented")   # another moment - checked BEFORE renting: built again (the
            if why:                                                       # slicer cuts them right now, or says why it cannot)
                say(f"[cloud] the built parts' voice is not right ({why[:300]}) - building them again")
                reuse = False
        if reuse and not prebuilt and videos < RP.PART_VIDEOS:   # a processor-only box with less RAM: parts built for a GPU box
            heavy = [k for k in range(1, n + 1) if RP.page_weight(self.slug, k)[0] > videos]   # may hold more clips than it unpacks
            if heavy:
                say(f"[cloud] {len(heavy)} built part(s) hold more than {videos} video clips (this box's memory) - building them again")
                reuse = False
        if not reuse:
            self.st("building", 2, "building the parts on this PC (before anything is rented)")
            from studio.voicecheck import VoiceSliceError
            try:
                n = _build(self.slug, RP.default_parts(plan), videos=videos)
            except VoiceSliceError as e:                   # 2026-11-16 (bug mwj48xrg): a part's voice slice is not its piece of the
                raise Refused(str(e)) from e               # voice-over - nothing is rented, the card says why ("Not started: ...")
            pk = cloudpack.pack(self.slug, n)
        else:
            say(f"[cloud] the built parts still match the edit - no rebuild ({n} parts)")
        # a part keeps its ledger row (downloaded, its shas) ONLY while its signature is the same; any other part starts over
        old = self.lg.get("parts") or {}
        self.lg["parts"] = {str(k): (old[str(k)] if (old.get(str(k)) or {}).get("sig") == v["sig"] else
                                     {"sig": v["sig"], "state": "packed"}) for k, v in pk["parts"].items()}
        self.lg.update(inputs=sig, parts_n=n)
        for k, v in pk["parts"].items():
            self.lg["parts"][str(k)].update(sig=v["sig"], frames=v["frames"], bytes=v["bytes"])
        self.pk = pk
        self.todo = [k for k in sorted(pk["parts"]) if not _part_done(self.slug, k, pk["parts"][k]["sig"], self.lg)]
        # 2026-11-23 (review of the resume race): a part rendered again whose kept row still says "downloaded" - its signature is
        # the same, but its part.mp4 is gone or no longer has the downloaded sha (deleted, or a local render wrote over it) - starts
        # over. pump skips a "downloaded" part, _ndone() counts it and the uploader never steps back from it: the run ended without
        # it (the box deleted, then the join failed on the missing file or joined the local one) after the box had rendered it -
        # paid, on every resume. So "downloaded" inside a run only ever comes from this run's download()
        for k in self.todo:
            if self.lg["parts"][str(k)].get("state") == "downloaded":
                self.lg["parts"][str(k)]["state"] = "packed"
        self.save()
        done = len(pk["parts"]) - len(self.todo)
        say(f"[cloud] {n} parts, {pk['bytes'] / 1e9:.2f} GB in all ({len(pk['unique'])} unique files)"
            + (f" - {done} already rendered and on this PC (never paid again)" if done else ""))

    # ---- 4-5: rent + hello
    def offers_to_try(self):
        q = _j(quote_path(self.slug), {}) or {}
        if self.guard:
            if not q or time.time() - float(q.get("at") or 0) > QUOTE_MAX_AGE:
                raise Refused("no price quote from the last 10 minutes: run `python -m studio.cloud " + self.slug + " quote`, tell the "
                              "member the GPU and the price, and start it only after they said yes")
            if self.offer_id and self.offer_id not in [o["id"] for o in q.get("offers") or []]:
                raise Refused(f"offer {self.offer_id} is not in the last quote - quote again and let the member choose")
        quoted = {o["id"]: o for o in q.get("offers") or []}
        first = quoted.get(self.offer_id) or (quoted.get(q.get("pick")) if not self.offer_id else None)
        if self.offer_id and not first and not self.guard:
            first = {"id": self.offer_id, "usd_h": 1e9}
        if not first:
            raise Refused("no offer chosen - quote first")
        # the box's KIND: a processor-only box (LOCKED - cpu_open) is rented only while it is open, and falls back only to a box of
        # its own kind and size (never a GPU card); a GPU run never gets a processor-only box (nor asks for its prices)
        kind = "cpu" if CP.offer_kind(first) == "cpu" or CP.cpu_offer_id(first.get("id")) else "gpu"
        if kind == "cpu" and not cpu_open():
            raise Refused(CPU_LOCKED_MSG)
        # (a 16+ vCPU GPU box - video-time item 11, LOCKED until its real test: wide_open - asks for and falls back only to boxes
        # made with that floor: its quote's minutes and the member's yes were for that size; a regular GPU run never gets one of
        # them, nor the other way round)
        kind = "cpu" if kind == "cpu" else CP.offer_class(first)
        if kind == "wide" and not wide_open():
            raise Refused(WIDE_LOCKED_MSG)
        conf = q.get("confirmed") or {}
        mine = conf.get("id") == first["id"]              # a page run: what the member's confirm box SHOWED for this offer
        # the run's ceiling = the "never more than" the member said yes to (the quote's worst case, on top of what this run already
        # spent on earlier boxes - a resume's quote covers only the parts left) unless --max-usd set another: rent()'s deadline clamp
        # and pump's OverBudget then hold that figure on every path (page and console). A page run: the confirm box's OWN figure
        # (quote.json "confirmed" worst_usd, app/cloudexport_api.py) - never the click's fresh re-quote, whose figure is higher when
        # the price rose in between (review 2026-11-14: the box said "never more than $0.64", the run held $0.69)
        worst = float(first.get("worst_usd") or 0)
        if mine and conf.get("worst_usd"):
            worst = min(worst, float(conf["worst_usd"])) if worst else float(conf["worst_usd"])
        if worst and not self._max_explicit:
            self.max_usd = min(self.max_usd, self.spent() + worst)
        # ONE +10 % slack, counted from the price the member CONFIRMED on the page (quote.json "confirmed", written by
        # app/cloudexport_api.py) - not from the click's fresh re-quote, which may already be up to 10 % above it (two slacks
        # stacked to +21 %, and a fallback offer could be a slower GPU rented without asking again)
        base = float(first["usd_h"])
        if mine and conf.get("usd_h"):
            base = min(base, float(conf["usd_h"]))
        ceiling = base * PRICE_SLACK
        # ONE provider: the confirmed offer's. The member said yes to a box at THAT provider, paid from THAT balance (the page's
        # confirm box names it; its Vast.ai line - "someone else's computer" - shows only for a Vast.ai offer): a RunPod "no
        # instances" moved a confirmed RunPod run onto a Vast.ai box, --provider runpod too (review 2026-11-14). --provider must
        # name that same provider; a provider that is not open (Vast.ai until its own real test) rents nothing
        prov = first.get("provider") or offer_provider(first["id"]) or self.provider_name or PROVIDERS[0]
        if self.provider_name and self.provider_name != prov:
            raise Refused(f"offer {first['id']} is at {cloudkeys.LABEL.get(prov, prov)}, not at "
                          f"{cloudkeys.LABEL.get(self.provider_name, self.provider_name)} - quote again with --provider "
                          f"{self.provider_name} and let the member choose")
        if not provider_open(prov):
            raise Refused(VAST_LOCKED_MSG if prov == "vast" else f"there is no provider called {prov!r}")
        live, errs = _all_offers([prov], {"disk_gb": int(q.get("disk_gb") or 40)}, kinds=(kind,))
        if not live and errs:
            raise Refused("no provider answered: " + "; ".join(errs))
        by_id = {o["id"]: o for o in live}
        out = []
        lv = by_id.get(first["id"])
        if lv and float(lv["usd_h"]) <= ceiling:
            out.append(lv)
        elif lv and self.guard:
            raise Refused(f"the price of {lv['gpu']} went up to ${lv['usd_h']:.2f}/h (quoted ${base:.2f}/h) - quote again and "
                          "ask the member")
        # the next offers: the same provider, never dearer than the price the member said yes to (+10 %), quoted ones first - and
        # the SAME kind (a processor-only box: also the same size, never less RAM)
        rest = [o for o in live if o["id"] not in {x["id"] for x in out} and o.get("provider") == prov
                and float(o["usd_h"]) <= ceiling and _same_box(o, first, kind)]
        rest.sort(key=lambda o: (o["id"] not in quoted, o["usd_h"]))
        out += rest
        if not out:
            raise Refused(f"no box at ${base:.2f}/h or less is free right now - quote again later")
        self.quote = q
        self.ceiling_usd_h = ceiling                     # (a processor-only box's real rate is checked against it: _real_rate)
        return out

    def rent(self, offers):
        frames = [self.pk["parts"][k]["frames"] for k in self.todo]
        up = sum(sz for sha, (p, sz) in self.pk["unique"].items())
        first = self.pk["parts"][self.todo[0]]["bytes"] if self.todo else 0
        disk = max(40, int((up * 2 + sum(frames) * BYTES_PER_FRAME) / 1e9) + 20)
        keys = cloudssh.keypair(self.lg["runid"])
        sp = _speed()                                     # once for every offer tried (2026-11-15 review: never once per offer)
        last, why, taken = None, [], []                   # why: each offer's failure (taken / budget / refused / down / box)
        creates = 0                                       # create calls (taken ones too) - boxes_tried counts only the ones that
        for i, offer in enumerate(offers):                # may have made a box (each may bill up to FAIL_BOX_S: worst_usd)
            if self.boxes_tried >= MAX_BOXES or creates >= MAX_CREATES:
                break
            self.stopped()
            self.tp = None                                # (a failed box's transport: its bye never goes to the next box's address)
            e = estimate(offer, frames, up, first, sp=sp)
            cap_min = e["cap_min"]
            # the member's maximum counts EVERY charge: the GPU + its disk per hour (rate) and the network (fixed - Vast bills it)
            rate = float(offer["usd_h"]) + float(offer.get("disk_usd_h") or 0)
            fixed = float(e.get("net_usd") or 0)
            if self.spent() + fixed + cap_min / 60 * rate > self.max_usd:
                # the member's max price, enforced by the box itself (its deadline)
                cap_min = (self.max_usd - self.spent() - fixed) / rate * 60 if rate > 0 else -1
                if cap_min < e["min"] * 1.2:
                    # (the reason and the way out - the page shows this text alone: over_max_words)
                    last = Refused(over_max_words(offer, e, self.max_usd, self.spent() + fixed + e["min"] * 1.2 / 60 * rate))
                    why.append("budget")
                    continue
            deadline = int(time.time() + cap_min * 60)
            label = label_of(self.lg["runid"], deadline)
            kind = CP.offer_kind(offer)                   # (a processor-only box - LOCKED: its kind, size and quoted price ride along)
            # its real size + a part time limit from the libx264 figure; the box row keeps that limit and the capture factor it was
            # set with - the stall guard uses the SAME ones (stall_window: it never fires before the box's own part limit). A RunPod
            # GPU offer: NOTHING about its size (2026-12, the release check: a box shrunk to 85 % of its pod's vCPU rendered slower
            # than its own sizing) - pod_size is what its quote planned with; the box row keeps its card and the size's source
            ps = None
            if kind == "cpu":
                size_env = cpu_box_env(offer, frames, sp)
            else:
                size_env, ps = gpu_box_env(offer, sp)
            cpu_row = ({"kind": "cpu", "speed": speed_key(offer)[1], "vcpu_offer": int(offer["vcpu"]), "ram_offer": float(offer["ram_gb"]),
                        "quoted_usd_h": float(offer["usd_h"]), "disk_usd_h": float(offer.get("disk_usd_h") or 0),
                        "price_source": offer.get("price_source"), "part_limit_s": int(size_env["BOX_PART_TIMEOUT_S"]),
                        "guard_x": guard_x(offer, sp)} if kind == "cpu" else {})
            gpu_row = {"size_src": ps["src"], "card": card_key(offer), "box_own": True} if ps and ps.get("runpod") else {}
            if CP.offer_class(offer) == "wide":
                gpu_row["wide"] = True
            self.box = {"label": label, "provider": offer["provider"], "gpu": offer["gpu"], "usd_h": rate, "net_usd": fixed,
                        "offer": offer["id"], "deadline": deadline, "state": "creating", "id": None, "created": None, "destroyed": None,
                        **cpu_row, **gpu_row}
            self.lg["box"] = self.box                     # the label BEFORE the create call (judge graft a)
            self.lg.setdefault("spend", {}).update(est=e["usd"], cap=round(self.spent() + fixed + cap_min / 60 * rate, 2), est_min=e["min"])
            self.save()
            self.prov = CP.get_provider(offer["provider"])
            env = {"BOX_DEADLINE": str(deadline), "BOX_IMAGE": IMAGE, "RONA_AUTHKEY_B64": keys["auth_b64"], "RONA_HOSTKEY_B64": keys["host_b64"],
                   **size_env}
            spec = {"image": IMAGE, "disk_gb": disk, "env": env, "label": label}
            self.st("renting", 5, f"renting a {offer['gpu']} at {cloudkeys.LABEL.get(offer['provider'], offer['provider'])}")
            say(f"[cloud] renting {offer['gpu']} at {cloudkeys.LABEL.get(offer['provider'])} (${offer['usd_h']:.2f}/h, the box deletes "
                f"itself by {time.strftime('%H:%M', time.localtime(deadline))})")
            if gpu_row.get("box_own"):
                say(f"[cloud] its box: {size_words(ps)}")
            self.boxes_tried += 1
            creates += 1
            try:
                bid = _create(self.prov, offer, spec)
            except (CP.NoMoney, CP.BadKey) as ex:
                self.box.update(state="never")
                self.save()
                if isinstance(ex, CP.BadKey) and getattr(ex, "status", None) == 403 and offer["provider"] == "runpod":
                    _key_create(offer["provider"], refused=True)   # (RIGHTS_403: the setup guide shows key [ ] for THIS key)
                raise Refused(str(ex)) from None
            except CP.NoCapacity as ex:
                self.box.update(state="never")
                self.save()
                last = ex
                if getattr(ex, "taken", False):           # no machine free (RunPod's "no instances"): nothing was made - the next
                    why.append("taken")                   # offer at once, never the find / list wait below; it made no box and
                    taken.append(offer["gpu"])            # bills nothing: not one of the MAX_BOXES tries (MAX_CREATES caps these)
                    self.boxes_tried -= 1
                    more = i + 1 < len(offers) and creates < MAX_CREATES
                    say(f"[cloud] {ex} - nothing was rented" + (", trying the next offer" if more else ""))
                else:
                    why.append("refused")
                    say(f"[cloud] {offer['gpu']}: {ex} - the next offer")
                continue
            except CP.CloudError as ex:                   # a server error / timeout: the POST may have made a box anyway
                say(f"[cloud] {offer['gpu']}: {ex} - looking for a box that call may have made")
                last = ex
                why.append("down")
                # destroy_box finds a 'creating' box by its label (and deletes it, verified); a list that fails = box_left
                if not self.destroy_box("the create call failed"):
                    raise CloudFailed(UNCONFIRMED) from None
                continue
            self.box.update(id=bid, created=time.time(), state="starting")
            _key_create(offer["provider"], refused=False)  # (this key may make a pod: an earlier 403 mark is gone)
            self.lg.setdefault("history", []).append({"runid": self.lg["runid"], "box": bid, "label": label, "provider": offer["provider"],
                                                      "gpu": offer["gpu"], "usd_h": rate, "net_usd": fixed, "created": self.box["created"],
                                                      "destroyed": None, "usd": 0,
                                                      **{k: cpu_row[k] for k in ("kind", "speed") if k in cpu_row},
                                                      **{k: gpu_row[k] for k in ("box_vcpu", "box_ram_gb", "size_src", "wide")
                                                         if k in gpu_row}})
            self.save()
            try:
                self.wait_ready()
                self.hello()
                return
            except (BoxBad, cloudssh.TransportError) as ex:
                last = ex
                why.append("box")
                say(f"[cloud] {offer['gpu']}: {ex} - deleting it, the next offer")
                # never a second box while one may still bill: an unconfirmed delete stops the run (box_left: the red card, lg.left)
                if not self.destroy_box(f"box failed: {ex}"):
                    raise CloudFailed(UNCONFIRMED) from None
                continue
        if why and all(w == "taken" for w in why):       # (the money rule stays: only offers within the confirmed price + 10 %)
            gpus = ", ".join(dict.fromkeys(taken))
            # a run on a box without a graphics card (LOCKED - its fallbacks are boxes of its own size) never says "graphics card"
            what = (f"every box without a graphics card of this size ({int(offers[0].get('vcpu') or 0)} vCPU)"
                    if offers and CP.offer_kind(offers[0]) == "cpu" else "every graphics card")
            if len(why) >= len(offers):                   # "every" only when every offer was asked
                raise Refused(f"{what} at the price you said yes to is taken right now ({gpus}) - nothing was rented. "
                              "Quote again: a new quote lists what is free now")
            raise Refused(f"the first {len(why)} of the {len(offers)} offers at the price you said yes to are taken right now ({gpus}; "
                          f"a run asks at most {MAX_CREATES}) - nothing was rented. Quote again: a new quote lists what is free now")
        raise Refused(f"no box could be rented ({last})" if last else "no box could be rented")

    def _adopt_or_destroy(self, label):
        """a create call that failed / was cut off (Ctrl+C, a crash) may have made a box: find it by its label and delete it ->
        True deleted (verified) | False found but NOT confirmed deleted (box_left recorded) | "none" no box has that label | None
        the list failed (the box may exist). A just-made box can show up in the list late: "none" only after FIND_WAIT_S."""
        t_end = time.time() + FIND_WAIT_S
        while True:
            try:
                found = [b for b in CP.retry(lambda: self.prov.find(label), tries=3) if b.label == label]
            except CP.CloudError as e:
                say(f"[cloud] could not list the boxes ({e}) - the box (if any) deletes itself at its deadline; the sweep checks again")
                return None
            if found or time.time() >= t_end:
                break
            time.sleep(min(5.0, max(0.1, FIND_WAIT_S / 6)))
        if not found:
            return "none"
        ok = True
        for b in found:
            say(f"[cloud] found box {b.id} the failed call made - deleting it")
            self.box.update(id=b.id, created=self.box.get("created") or time.time())
            if not any(h.get("box") == b.id for h in self.lg.get("history") or []):
                self.lg.setdefault("history", []).append({"runid": self.lg["runid"], "box": b.id, "label": label,
                                                          "provider": self.box["provider"], "gpu": self.box.get("gpu"),
                                                          "usd_h": self.box.get("usd_h"), "created": self.box["created"],
                                                          "destroyed": None, "usd": 0,
                                                          **{k: self.box[k] for k in ("kind", "speed") if self.box.get(k)}})
            self.save()
            ok = self.destroy_box("the create call failed") and ok
        return ok

    def _real_rate(self, b):
        """a processor-only box (LOCKED): RunPod's OWN hourly rate of the pod (get-a-pod "cost": "The pod's hourly compute rate in
        USD") against the rate the box was rented at - the live offer's price that set its deadline and the run's money clamp
        (rent: never above the yes + 10 %). Above it (+ REAL_RATE_SLACK's rounding: an offer quoted at the CEILING whose real price
        is higher, a price list that lied) -> BoxBad: deleted at once, the next offer of the same size - its deadline, set with the
        lower rate, would no longer hold the "never more than" figure if this PC died. 2026-11-23 (the review of round 1): its
        seconds are billed at the REAL rate until the delete lands, so the box row and its history row carry that rate first
        (_rate_to): spent(), the card and the delete's bill count them at it - and when that delete cannot be confirmed (box_left)
        its minutes up to its deadline and the run's "never more than" (_left) are counted at it too, never at the lower price it
        was rented at. Lower -> the run counts the real rate from here (spent(), the card); the deadline stays the one set at the
        create, so the box never bills more than that figure. Asked once, at the first get() that shows a rate (a CEILING-priced
        box whose rate never shows before it is ready is deleted too - wait_ready)"""
        try:
            real = float(b.usd_h)
        except (TypeError, ValueError):
            return
        if not 0 < real < 1e6 or self.box.get("real_usd_h") is not None:   # (also NaN / infinity)
            return
        self.box["real_usd_h"] = real
        quoted = float(self.box.get("quoted_usd_h") or 0)
        most = quoted * REAL_RATE_SLACK if quoted else float(getattr(self, "ceiling_usd_h", 0) or 0)
        if most and real > most + 1e-9:
            self._rate_to(real)
            self.save()
            raise BoxBad(f"RunPod bills ${real:.2f}/h for it - more than the ${quoted or most:.2f}/h it was rented at (its deadline "
                         "was set with that price: the \"never more than\" would not hold)")
        if quoted and real < quoted:
            self._rate_to(real)
            say(f"[cloud] RunPod bills ${real:.2f}/h for this box (quoted ${quoted:.2f}/h)")
        self.save()

    def _rate_to(self, real):
        """the live box bills at RunPod's REAL rate (+ its disk) from now on: its box row and its history row say so - spent(), the
        card, its delete's bill (_mark_destroyed) and a box_left's minutes all read the rate from there"""
        rate = round(float(real) + float(self.box.get("disk_usd_h") or 0), 6)
        self.box["usd_h"] = rate
        for h in self.lg.get("history") or []:
            if h.get("box") == self.box.get("id") and not h.get("destroyed"):
                h.update(usd_h=rate, real_usd_h=float(real))
        return rate

    def wait_ready(self):
        t0 = time.time()
        while True:
            self.stopped()
            b = CP.retry(lambda: self.prov.get(self.box["id"]), tries=3)
            if CP.offer_kind(self.box) == "cpu":       # (LOCKED: a processor-only box's real rate, before anything goes up)
                self._real_rate(b)
            elif self.box.get("pod_vcpu") is None and _pos(b.get("vcpu"), True):
                # its record's own size (RunPod's gpu.vcpuCount / memory: the vCPU and RAM it gave THIS pod) - the box row, its history
                # row and the card's next quote (remember_card, in hello) learn it; the env sent is fixed already
                self.box.update(pod_vcpu=_pos(b.get("vcpu"), True), pod_ram_gb=_pos(b.get("ram_gb")))
                for hh in self.lg.get("history") or []:
                    if hh.get("box") == self.box.get("id") and not hh.get("destroyed"):
                        hh.update(pod_vcpu=self.box["pod_vcpu"], pod_ram_gb=self.box["pod_ram_gb"])
                self.save()
            if b.state == "running" and b.ssh:
                if (CP.offer_kind(self.box) == "cpu" and self.box.get("price_source") == "ceiling"
                        and self.box.get("real_usd_h") is None):
                    # its price was only the CEILING (RunPod showed this key none) and RunPod never showed the pod's own rate either:
                    # nothing proves the "never more than" holds - deleted before anything goes up (the review of round 1)
                    raise BoxBad("RunPod showed no hourly rate for it, and its price was only a ceiling - the \"never more than\" "
                                 "could not be checked")
                self.box["ssh"] = list(b.ssh)
                self.save()
                return
            if b.state in ("gone", "failed"):
                raise BoxBad(f"the box {'stopped' if b.state == 'failed' else 'vanished'} while starting")
            if time.time() - t0 > READY_S:
                raise BoxBad(f"not ready after {READY_S / 60:.0f} min")
            self.st("starting", 8, f"waiting for the {self.box['gpu']} box to start ({(time.time() - t0) / 60:.0f} min)")
            time.sleep(min(10.0, max(0.2, POLL_S / 3)))

    def hello(self):
        self.tp = cloudssh.transport({"ssh": tuple(self.box["ssh"])}, self.lg["runid"])
        t0 = time.time()
        while True:
            self.stopped()
            try:
                h = self.tp.ctl("hello", timeout=60)
            except cloudssh.TransportError as e:
                # sshd comes up a few seconds after the provider says "running" (and a public port mapping can lag behind it): keep
                # knocking for SSH_UP_S - but a host key that is not OURS is never retried (someone else answers at that address)
                if "host key" in str(e).lower() or time.time() - t0 > SSH_UP_S:
                    raise
                time.sleep(min(5.0, max(0.2, POLL_S / 3)))
                continue
            if h.get("error"):
                raise BoxBad(f"the box agent: {h['error']}")
            if h.get("booted") and h.get("selfkill") != "pending":
                break
            if time.time() - t0 > 180:
                raise BoxBad("the box did not finish its boot checks in 3 min")
            time.sleep(1)
        if h.get("killing"):
            raise BoxBad("the box is deleting itself")
        cpu_box = CP.offer_kind(self.box) == "cpu"         # (LOCKED: a processor-only box has no card - "no NVENC" is fine ONLY there)
        if not h.get("nvenc") and not cpu_box:
            raise BoxBad("its graphics card cannot encode video (NVENC test failed)")
        if h.get("selfkill") not in ("ok",):
            raise BoxBad(f"the box could not check its own delete key ({h.get('selfkill')}) - it might not be able to delete itself")
        need = sum(self.pk["parts"][k]["bytes"] for k in self.todo) / 2 ** 30 * 1.2 + 10
        if float(h.get("disk_free_gb") or 0) < min(need, 30):
            raise BoxBad(f"only {h.get('disk_free_gb')} GB of disk on the box")
        self.hw = h
        # its real CPU share as its hello reports it (box_share: affinity, the cgroup quota, RUNPOD_CPU_COUNT, memory.max, the CPU
        # model - an image built since 2026-11-23; the published one reports none) goes in the run's history row - for a GPU box too.
        # The run's ONE share line is read_share's (2026-11-28: read over ssh on any image - never a 2nd copy in "box ready")
        share = box_share(h)
        # ran: from here on files go up and parts come down - its network is billed (spent(); a box that failed before moved nothing)
        self.box.update(vcpu=h.get("vcpu"), ram_gb=h.get("ram_gb"), state="running", work=h.get("work") or "/work", ran=True, share=share)
        for hh in self.lg.get("history") or []:
            if hh.get("box") == self.box.get("id") and not hh.get("destroyed"):
                hh["share"] = share
        self.save()
        cpu, ram = self.box_size()
        smaller = cpu_box and cpu < int(self.box.get("vcpu_offer") or cpu)
        # (a RunPod GPU box made with BOX_VCPU / BOX_RAM_GB - only a resume of a run started before the fallback: the size it renders
        # with = the ones sent - its hello, an ssh session, sees the container's view: the HOST's threads on the published image)
        sent_gpu = not cpu_box and self.box.get("box_vcpu")
        say(f"[cloud] box ready: {h.get('vcpu')} vCPU, {h.get('ram_gb')} GB RAM, "
            + (f"no graphics card - it encodes on the processor (libx264); it renders as {cpu} vCPU / {ram:g} GB (BOX_VCPU / "
               f"BOX_RAM_GB{' - its CPU share is smaller than the ' + str(self.box.get('vcpu_offer')) + ' vCPU sent' if smaller else ''})"
               f" - the first figures are what its container sees" if cpu_box else
               f"NVENC ok; it renders as {cpu} vCPU / {ram:g} GB (BOX_VCPU / BOX_RAM_GB) - the first figures are what its container "
               f"sees" if sent_gpu else "NVENC ok"))
        try:
            self.read_share()
        except Exception as e:                             # noqa: BLE001 - a nicety: never a reason to end a paid run
            say(f"[cloud] the box's real CPU share could not be read ({type(e).__name__})")

    def read_share(self):
        """the CPU share this box REALLY got, read over ssh on ANY image (cloudssh.SHARE_SH - the published image's agent reports
        none of it; 2026-11-28, the main PC's ask: "log the share each run sees in ONE line", so a later pod generation that keeps
        more cores shows up): that ONE line (share_seen_line - with the BOX_VCPU / BOX_RAM_GB it was sent), the box row and its
        history row (share_seen), and - a RunPod GPU box - the card's learned size for its next quote (remember_card:
        RunPod's vCPU for it from its record, else the RUNPOD_CPU_COUNT read here; its record's GB; the quota). /proc/1/environ: ONLY
        its RUNPOD_CPU_COUNT digits leave the box. Never fails the run (a box that does not answer it: the line says so). An ssh read
        that gives nothing on an image whose hello reported the share (box_share): that one, in the same ONE line"""
        b, why = self.box or {}, ""
        try:
            sh = parse_share(self.tp.share())
        except Exception as e:                             # noqa: BLE001 - a nicety: never a reason to end a paid run
            sh, why = parse_share(""), cloudkeys.scrub(f"{type(e).__name__}: {e}")[:120]
        hs = b.get("share") if isinstance(b.get("share"), dict) else {}
        if not sh.get("read") and hs.get("reported"):
            sh = dict({k: hs.get(k) for k in ("affinity", "cpu_quota", "runpod_cpu_count", "mem_max_gb", "cpu_model")},
                      read=True, nproc=None)
        try:
            sent = ((int(b["box_vcpu"]), float(b.get("box_ram_gb") or 0)) if b.get("box_vcpu") else
                    (int(b["vcpu_offer"]), float(b["ram_offer"])) if CP.offer_kind(b) == "cpu" and b.get("vcpu_offer") else None)
        except (TypeError, ValueError):
            sent = None
        learn = CP.offer_kind(b) != "cpu" and b.get("provider") == "runpod" and not b.get("card_kept")
        say(share_seen_line(sh, sent, why))
        keep = {k: sh.get(k) for k in ("read", "cpu_quota", "runpod_cpu_count", "affinity", "nproc", "mem_max_gb", "cpu_model")}
        b["share_seen"] = keep
        for hh in self.lg.get("history") or []:
            if hh.get("box") == b.get("id") and not hh.get("destroyed"):
                hh["share_seen"] = keep
        if learn:
            b["card_kept"] = True                          # (one row per pod: a resume's hello on the same box adds none)
        self.save()
        if learn:
            mm = _pos(sh.get("mem_max_gb"))
            remember_card(b.get("card") or card_key(b), vcpu=b.get("pod_vcpu") or sh.get("runpod_cpu_count"),
                          ram_gb=b.get("pod_ram_gb") or (round(mm * 2 ** 30 / 1e9, 1) if mm else None), quota=sh.get("cpu_quota"))

    def reconnect(self):
        """a resume: the ledger's box is still alive and within its deadline -> carry on with it (no new rent). A live box this run
        cannot carry on with (not running, near its deadline, no answer) is DELETED (verified) before anything new is rented - never
        walked away from: it would bill next to the new box and its parts would be rendered and paid twice. An unconfirmed delete
        stops the run (CloudFailed: box_left) - never a second box while one may still bill."""
        b = self.lg.get("box") or {}
        if not b.get("id") or b.get("destroyed") or b.get("state") in ("never", "deleted"):
            return False
        lab = parse_label(b.get("label"))
        if not lab or lab[1] != machine():
            return False
        self.prov = CP.get_provider(b["provider"])
        self.box = b                     # from here on, a "no" deletes this box (verified) or records it as box_left - never forgets it
        g = None
        try:
            g = CP.retry(lambda: self.prov.get(b["id"]), tries=3)
        except CP.CloudError:
            pass                         # a provider API blip: the box's own ssh address in the ledger may still answer
        if g is not None and g.state == "gone":
            self._mark_destroyed(b)
            self.box = None
            return False
        if g is not None and g.state == "running" and g.ssh:
            b["ssh"] = list(g.ssh)
        if (g is not None and g.state != "running") or not b.get("ssh") or time.time() > float(b.get("deadline") or 0) - 120:
            if not self.destroy_box("resume: the earlier box cannot carry on"):
                raise CloudFailed(UNCONFIRMED)
            self.box = None
            return False
        try:
            self.hello()
        except (BoxBad, cloudssh.TransportError) as e:
            say(f"[cloud] the earlier box answers no more ({e}) - deleting it")
            if not self.destroy_box("resume: the box did not answer"):
                raise CloudFailed(UNCONFIRMED) from None
            self.box = None
            return False
        say(f"[cloud] carrying on with the earlier box ({b['gpu']}, deletes itself by "
            f"{time.strftime('%H:%M', time.localtime(b['deadline']))})")
        return True

    # ---- 6: upload + render + download
    def uploader(self):
        """part by part, in order: the missing files (resumable), sealed (the box checks each sha), then the part is submitted"""
        try:
            have = self.ctl("have")
            sealed, partial = set(have.get("have") or []), dict(have.get("partial") or {})
            # the upload's seconds = the time of the parts that SENT bytes (their puts, retries, seal and submit) - never a part whose
            # files were all on the box already (a resume: dozens of ssh calls for a few MB read as a far slower line, and the quote
            # keeps the slowest of the last runs). Its bytes = what each such part HAD to send (its missing files, minus what the box
            # already held of each; a file the seal found damaged once more), counted once the part is sealed and submitted - never
            # the transport's own count: the real sftp counts a put only when the WHOLE put went through, so a put that broke
            # part-way moved bytes nobody counted while its seconds counted (2026-12-02, the review: every part's first put dying
            # at 90 % stored 31 Mbit/s for a 313 Mbit/s line, kept 5 runs by the slowest-of-the-last rule)
            up_s, up_b = 0.0, 0
            for k in self.todo:
                if self.halt.is_set():
                    return
                row = self.lg["parts"][str(k)]
                files = self.pk["parts"][k]["files"]
                need = sorted({sha for _, sha, _ in files} - sealed)
                t_k = time.time()
                b_need = sum(max(0, int(self.pk["unique"][sha][1]) - (_pos(partial.get(sha), True, 1e15) or 0)) for sha in need)
                for attempt in range(4):
                    if not need:
                        break
                    if self.halt.is_set():
                        return
                    pairs = [(self.pk["unique"][sha][0], sha) for sha in need]
                    try:
                        self.tp.put(pairs, partial, work=self.box.get("work", "/work"))
                    except cloudssh.TransportError as e:
                        if attempt == 3:
                            raise
                        say(f"[cloud] upload of part {k} broke ({e}) - resuming")
                        partial = dict(self.ctl("have").get("partial") or {})
                        time.sleep(min(2 ** attempt, 10) if not CP.fake_on() else 0.05)
                        continue
                    r = self.ctl("seal", {"shas": need})
                    sealed |= set(r.get("sealed") or [])
                    bad = r.get("bad") or []
                    for sha in bad:
                        partial.pop(sha, None)                 # a wrong upload goes again from the start
                        b_need += int(self.pk["unique"][sha][1])
                    if bad:
                        say(f"[cloud] {len(bad)} file(s) of part {k} arrived damaged - sending them again")
                    need = sorted(set(need) - sealed)
                    self.progress_at = time.time()
                if need:
                    raise UploadFailed(f"part {k}'s files did not arrive intact after 4 tries")
                r = self.ctl("submit", {"k": k, "sig": row["sig"], "frames": self.pk["parts"][k]["frames"],
                                           "files": [list(f) for f in files]})
                if r.get("error"):
                    raise UploadFailed(f"the box refused part {k}: {r['error']}")
                # 2026-11-22: a resume onto a live box re-submits parts the box has already rendered ("cached") while the main loop
                # may be downloading them - its "downloaded" was overwritten with "rendered" here, the run waited for a part already
                # on this PC (the box: "fetched") until its stall guard deleted the box, and the next resume paid to render it again.
                # One lock for the ledger rows' states (download, the main loop) and never a step back from "downloaded" (only this
                # run's download() writes it: build() starts a part over whose old "downloaded" row is not on this PC any more)
                with self.rows_lock:
                    if row.get("state") != "downloaded":
                        row["state"] = "uploaded" if not r.get("cached") else "rendered"
                    self.save()
                self.progress_at = time.time()
                if b_need:
                    up_s += time.time() - t_k
                    up_b += b_need
            sent = up_b
            if sent > UP_MEASURE_MIN_B and up_s > UP_MEASURE_MIN_S:
                # this PC's MEASURED upload (the bytes those parts had to send / their seconds, their ssh calls included - a little
                # slower than the line itself): kept per run in the speed file (up_runs - the quote takes the slowest of the last
                # ones: upload_speed) and in the run's history row
                mbps = sent * 8 / up_s / 1e6
                remember_speed(up_mbps=mbps, up_bytes=sent, up_s=up_s)
                with self.rows_lock:
                    for hh in self.lg.get("history") or []:
                        if hh.get("box") == (self.box or {}).get("id") and not hh.get("destroyed"):
                            hh["up"] = {"mbps": round(mbps, 2), "mb": round(sent / 1e6, 1), "s": round(up_s, 1)}
                    self.save()
        except BaseException as e:                         # noqa: BLE001 - the main loop raises it
            self.up_err.append(e)

    def download(self, k, row):
        """part k's file from the box -> part.mp4.cloud.part -> sha + frames checked -> os.replace into projects/<slug>_pK/out/"""
        out = os.path.join(PROJ, f"{self.slug}_p{k}", "out")
        os.makedirs(out, exist_ok=True)
        tmp = os.path.join(out, "part.mp4.cloud.part")
        final = os.path.join(out, "part.mp4")
        # a broken transfer gets the same time-based grace as ctl() (a 5 s Wi-Fi drop made 4 instant tries fail, ended the run and
        # deleted a box full of rendered parts - paid again on the next box): each retry resumes byte-wise (sftp get -a). Only a
        # DAMAGED file counts against the 4 tries.
        t0, bad = time.time(), 0
        while True:
            self.stopped()
            try:
                self.tp.get(row["path"], tmp, work=self.box.get("work", "/work"))
            except cloudssh.TransportError as e:
                if "host key" in str(e).lower() or time.time() - t0 > CTL_GRACE_S:
                    raise
                say(f"[cloud] download of part {k} broke ({e}) - resuming")
                time.sleep(min(10.0, max(0.2, POLL_S / 3)))
                continue
            except OSError as e:
                raise DownloadFailed(f"part {k} could not be saved on this PC ({e.strerror or e}) - free up disk space, then resume")
            if os.path.getsize(tmp) == int(row.get("size") or -1) and _sha(tmp) == row.get("sha"):
                break
            bad += 1
            if bad >= 4:
                raise DownloadFailed(f"part {k} did not arrive intact after 4 tries")
            say(f"[cloud] part {k} arrived damaged - downloading it again")
            os.remove(tmp)
        from studio import premiere as PR
        n = PR._nframes(tmp) or 0
        want = int(self.pk["parts"][k]["frames"])
        if abs(n - want) > 1:
            os.remove(tmp)
            raise DownloadFailed(f"part {k} has {n} frames, {want} expected")
        os.replace(tmp, final)                             # this PC's own time as its mtime (gtacue stale_render reads it)
        st = os.stat(final)
        with self.rows_lock:                               # (the uploader thread writes the same row - see uploader)
            p = self.lg["parts"][str(k)]
            p.update(state="downloaded", box_sha=row.get("sha"), local_sha=row.get("sha"), local_size=st.st_size,
                     local_mtime=st.st_mtime_ns, gpu=row.get("gpu"), render_s=row.get("seconds"))
            p.pop("box_started", None)                     # (a start read with an earlier render never stays with this one's seconds)
            self.save()
        try:
            self.tp.ctl("fetched", {"k": k})
        except cloudssh.TransportError:
            pass
        self.progress_at = time.time()

    def pump(self):
        """the uploader thread + this loop: status (= the heartbeat) every POLL_S, each finished part downloaded at once"""
        def up():
            try:
                self.uploader()
            except BaseException as e:                     # noqa: BLE001 - the main loop raises it (Ctrl+C there too)
                self.up_err.append(e)
        th = threading.Thread(target=up, daemon=True, name="cloud-upload")
        self.stall_s = self.stall_window()               # no part came back / went up for this long -> Stalled (the box deleted)
        # the stall clock starts HERE: the build, the rent, the boot and hello are not "no progress" (READY_S / SSH_UP_S guard
        # those) - counted from __init__, a slow PC's build + a slow image pull ended healthy runs at ~21 min
        self.progress_at = time.time()
        th.start()
        n, polls = len(self.todo), 0
        while True:
            for _ in range(max(1, int(POLL_S / STOP_POLL_S))):
                self.stopped()
                if self.up_err:
                    raise self.up_err[0]
                time.sleep(min(STOP_POLL_S, POLL_S))
            polls += 1
            s = self.ctl("status")
            if s.get("killing"):
                raise BoxGone(f"the box is deleting itself ({s['killing']})")
            parts = s.get("parts") or {}
            for k in self.todo:
                row = parts.get(str(k)) or {}
                lp = self.lg["parts"][str(k)]
                if lp.get("state") == "downloaded":
                    continue
                if row.get("state") == "failed":
                    raise PartFailed(f"part {k} failed twice on the box ({row.get('err') or 'see its log'})")
                if row.get("state") == "done":
                    with self.rows_lock:
                        if lp.get("state") not in ("rendered", "downloaded"):
                            lp["state"] = "rendered"
                            self.save()
                    self.st("downloading", 20 + 75 * self._ndone() / n, f"downloading part {k} of {n}")
                    self.download(k, row)
            done = self._ndone()
            if done == n:
                return
            rendering = sum(1 for k in self.todo if (parts.get(str(k)) or {}).get("state") == "rendering")
            up = sum(1 for k in self.todo if self.lg["parts"][str(k)].get("state") in ("uploaded", "rendered", "downloaded"))
            self.st("rendering" if up == n else "uploading", 15 + 80 * done / n,
                    f"{done} of {n} parts back, {rendering} rendering, {up} of {n} uploaded")
            if self.spent() >= self.max_usd:
                raise OverBudget(f"the run reached its maximum of ${self.max_usd:.2f}")
            if time.time() - self.progress_at > self.stall_s:
                raise Stalled(f"no progress for {self.stall_s / 60:.0f} min")
            if time.time() > float(self.box.get("deadline") or 0):
                raise BoxGone("the box reached its deadline")
            if polls % 4 == 0:
                # a liveness check only: the box itself just answered `status` and the deadline / stall / budget guards still hold,
                # so a provider API error here (5xx, 429) never ends a paid run - it is asked again 4 polls later
                try:
                    g = CP.retry(lambda: self.prov.get(self.box["id"]), tries=3)
                except (CP.ProviderDown, CP.RateLimited) as e:
                    say(f"[cloud] {e} - the box itself answers; checking the provider again later")
                else:
                    if g.state == "gone":
                        raise BoxGone("the provider says the box is gone")

    def _ndone(self):
        return sum(1 for k in self.todo if self.lg["parts"][str(k)].get("state") == "downloaded")

    def read_workers(self):
        """the Chrome workers each part REALLY rendered with (cloudssh.workers_sh: the last "--- render part K ... workers N" line of
        its render.log + its done.json's sha - the published image writes both) -> that part's ledger row "workers": join's learned
        speed is computed with them (learn_x - finding 2: the 11-22 A4000 box ran 2 parts x 8 workers while the rule assumed 5); and
        when that render started on the box (its job.json "started" - the published image writes it, the release check read it on
        its pod) -> "box_started": learn_x times each part's load by the captures that really overlapped it (review round 5).
        Asked ONCE, after the last download, before the box is deleted (a few seconds of box time); never fails the run"""
        if not self.tp or not self.box:
            return
        try:
            txt = self.tp.part_workers(self.box.get("work") or "/work")
            got, began = parse_workers(txt), parse_started(txt)
        except Exception:                                  # noqa: BLE001 - a nicety: never a reason to end a paid run
            return
        with self.rows_lock:
            hit = 0
            for k in self.todo:
                row = self.lg["parts"][str(k)]
                sha = str(row.get("box_sha") or "")
                n = got.get(sha)
                if n:
                    row["workers"] = n
                    hit += 1
                if began.get(sha):
                    row["box_started"] = began[sha]
                    hit += 1
            if hit:
                self.save()

    def stall_window(self):
        """seconds without progress (no part uploaded / downloaded) before the run stops and deletes its box (Stalled): the longest
        part's time limit on the box (3x its estimate + 10 min) + 5 min, never under NO_PROGRESS_S, + part 1's upload time at this
        PC's speed (part 1 carries every shared font + sound and the real sftp reports only at its end: a 300 MB first part at 8
        Mbit/s takes ~5 min). The estimate uses the SAME capture factor as the box's own part limit (guard_x - kept in the box row
        at the rent) and, for a processor-only box, never less than the BOX_PART_TIMEOUT_S it was sent + 5 min: this guard never
        fires before the box's own part limit (2026-11-23, the review of round 1). Exactly RONA_CLOUD_NO_PROGRESS_S when that is set
        (tests). A box whose render agent died keeps its parts "rendering" for ever otherwise."""
        if os.environ.get("RONA_CLOUD_NO_PROGRESS_S"):
            return NO_PROGRESS_S
        b = self.box or {}
        longest = max([self.pk["parts"][k]["frames"] for k in self.todo] or [0])
        cpu, ram = self.box_size()
        try:
            x = float(b.get("guard_x") or guard_x(b))
        except (TypeError, ValueError):
            x = guard_x(b)
        # (a processor-only box - LOCKED: libx264's figure, as its deadline and its part time limit)
        kind, nw = CP.offer_kind(b), box_workers(auto_jobs(cpu, ram), cpu, ram)
        part_s = part_seconds(longest, nw, x, kind)
        limit = float(b.get("part_limit_s") or 0) or (part_limit_s(longest, nw, x) if kind == "cpu" else 0)
        s = max(NO_PROGRESS_S, 3 * part_s + 900, limit + 300)
        if self.todo:
            first_b = sum(sz for _, _, sz in self.pk["parts"][self.todo[0]]["files"])
            s += first_b * 8 / (float(upload_speed()[0]) * 1e6)      # (the slowest measured here, else the marked estimate)
        return s

    def box_size(self):
        """(vCPU, GB of RAM) the box renders with: what its hello said (a box the PC sent no size) - for a processor-only box (LOCKED)
        and a RunPod GPU box made before the release check (a resume) the size the PC SENT it (BOX_VCPU / BOX_RAM_GB: its render
        queue sizes itself from them, while hello - an ssh session that does not see the container's environment - reports the
        container's own view, maybe the host's cores) - or its real CPU share when that is smaller (an image that reports it: its
        queue renders with the smallest - cloudbox/ronabox.py vcpu)"""
        b = self.box or {}
        # a RunPod GPU box made with BOX_VCPU / BOX_RAM_GB (a resume of a run started before the fallback - since then none is sent:
        # hello's own view, below): the published image's queue renders with exactly those; an image that reports its share takes
        # the smallest, as below
        sent = ((b.get("vcpu_offer"), b.get("ram_offer")) if CP.offer_kind(b) == "cpu" else (b.get("box_vcpu"), b.get("box_ram_gb")))
        if sent[0] and sent[1]:
            v, sh = int(sent[0]), b.get("share") or {}
            # (ronabox vcpu's own rule on what the box could READ - its affinity, the quota rounded down, RUNPOD_CPU_COUNT; never
            # hello's vcpu alone: with none of them readable that is the host's os.cpu_count)
            seen = [n for n in (sh.get("affinity"), sh.get("runpod_cpu_count"),
                                max(1, int(sh["cpu_quota"])) if sh.get("cpu_quota") else None) if isinstance(n, int) and n > 0]
            if sh.get("reported") and seen and min(seen) < v:
                v = min(seen)
            return v, float(sent[1])
        hw = getattr(self, "hw", None) or {}
        return int(hw.get("vcpu") or 8), float(hw.get("ram_gb") or 24)

    # ---- 7: delete the box (verified)
    def _mark_destroyed(self, b):
        b.update(destroyed=b.get("destroyed") or time.time(), state="deleted")
        for x in self.lg.get("left") or []:
            if x.get("id") == b.get("id"):
                x["deleted"] = b["destroyed"]
        for h in self.lg.get("history") or []:
            if h.get("box") == b.get("id") and not h.get("destroyed"):
                net = float(h.get("net_usd") or 0) if b.get("ran") else 0.0     # (the network of a box that moved files)
                h.update(destroyed=b["destroyed"], usd=round((b["destroyed"] - float(h.get("created") or b["destroyed"])) / 3600 *
                                                             float(h.get("usd_h") or 0) + net, 4))
        self.save()

    def destroy_box(self, why):
        """bye + DELETE, up to 5 tries over DESTROY_WAIT_S; "deleted" only once get() says gone AND find() no longer lists it
        (judge graft 2). Else the state is box_left: a loud card + the sweep keeps trying. -> True when verified deleted.
        A box with a label but no id yet ('creating': the create call failed or was cut off by a Ctrl+C / a crash) is looked up by
        its label - the provider may have made it - and "nothing to delete" only once the list says so."""
        b = self.box
        if not b or b.get("destroyed") or b.get("state") in ("never", "deleted"):
            return True
        intr = None
        if not b.get("id"):
            if b.get("state") not in ("creating", "box_left") or not b.get("label"):   # (box_left: an earlier list failed - again)
                return True
            self.prov = self.prov or CP.get_provider(b["provider"])
            r = self._adopt_or_destroy(b["label"])
            if r == "none":
                b["state"] = "never"
                self.save()
                return True
            if r is not None:
                return r                                   # found: deleted (verified), or box_left recorded by that very call
            # None: the list failed - the box may exist: box_left below (its label + deadline - the card, stop, the sweep retry)
        else:
            if self.lg.get("state") == "running":           # (a finished run's card keeps its own state while a retry deletes)
                self.st("deleting", None, "deleting the rented box")
            if self.tp:
                try:
                    self.tp.ctl("bye", timeout=20)
                except KeyboardInterrupt as e:             # a Ctrl+C during the bye: the DELETE below still runs, then it stops
                    intr = e
                except Exception:                          # noqa: BLE001 - the box may be gone / unreachable
                    pass
            prov = self.prov or CP.get_provider(b["provider"])
            if destroy_verified(prov, b["id"], b.get("label")):
                was_left = b.get("state") == "box_left"
                self._mark_destroyed(b)
                if was_left and self.lg.get("state") == "done":    # deleted on a later try: the card goes back to "done"
                    set_state(self.slug, state="done", pid=None, error=None)
                say(f"[cloud] the box was deleted ({why}) - about ${self.spent():.2f} in all")
                if intr:
                    raise intr
                return True
        self._left(b)
        if intr:
            raise intr
        return False

    def _left(self, b):
        """a box that could NOT be confirmed deleted -> box_left: in lg['left'] (every unconfirmed box of the run, a failed box
        before a good one too), the red card, a loud line. stop / the sweep / the box's own deadline delete it later."""
        b["state"] = "box_left"
        left = self.lg.setdefault("left", [])
        if (b.get("id") or b.get("label")) not in [x.get("id") or x.get("label") for x in left]:
            left.append({"id": b.get("id"), "label": b.get("label"), "provider": b.get("provider"), "deadline": b.get("deadline"),
                         "usd_h": b.get("usd_h")})
        # it may bill until its deadline, at the rate it bills - a box billing above the price it was rented at: its REAL rate
        # (_real_rate wrote it in the box row, 2026-11-23). The run's "never more than" (the card's) becomes what the run may cost by
        # then - never lower than the figure the member said yes to; for a box whose deadline was set with its own rate the two agree
        spend = self.lg.setdefault("spend", {})
        try:
            worst = self.spent() + max(0.0, float(b.get("deadline") or 0) - time.time()) / 3600 * float(b.get("usd_h") or 0)
            spend["cap"] = round(max(float(spend.get("cap") or 0), worst), 2)
        except (TypeError, ValueError):
            pass
        self.save()
        set_state(self.slug, state="box_left", pid=None, label=b.get("label"), provider=b.get("provider"), deadline=b.get("deadline"),
                  cap_usd=spend.get("cap"), usd=round(self.spent(), 3),
                  error=f"The rented box could not be confirmed deleted - delete it in your {cloudkeys.LABEL.get(b['provider'])} "
                        "console now (it also deletes itself at its deadline)")
        say(f"[cloud] WARNING: the box {b.get('label')} at {cloudkeys.LABEL.get(b['provider'])} could NOT be confirmed deleted - it deletes "
            f"itself by {time.strftime('%H:%M', time.localtime(float(b.get('deadline') or 0)))}; delete it in your "
            f"{cloudkeys.LABEL.get(b['provider'])} console now, or: python -m studio.cloud {self.slug} stop")
        return False

    # ---- the whole run
    def _earlier_box(self):
        """the ledger's box when it may still bill and THIS PC rented it (its label's machine id) - else None"""
        b = self.lg.get("box") or {}
        if b.get("destroyed") or b.get("state") in ("never", "deleted") or not (b.get("id") or b.get("state") == "creating"):
            return None
        lab = parse_label(b.get("label"))
        return b if lab and lab[1] == machine() else None

    def go(self):
        self.owned = True                                  # PcLock + _RenderLock are held: the ledger's run, box and keys are ours
        say(f"[cloud] {self.slug}: cloud render")
        eb = self._earlier_box()
        if eb and not eb.get("id"):                        # an interrupted create (a crash / Ctrl+C mid-call): its box may exist
            self.box = eb
            if not self.destroy_box("an interrupted create"):
                raise CloudFailed(UNCONFIRMED)
            self.box = None
        b = self.lg.get("box") or {}
        live = b.get("id") and not b.get("destroyed") and b.get("state") not in ("never", "deleted")
        if not self.lg.get("runid") or not live:
            self.lg["runid"] = secrets.token_hex(4)          # a fresh run: its own keys, its own labels (a live box keeps its run)
        self.lg.update(state="running", started=time.time(), image=IMAGE, slug=self.slug)
        _index(self.lg["runid"], self.slug)
        self.save()
        # the card is this run's now: an earlier run's stop / crash line goes (a console resume kept "WHY: The cloud render stopped
        # before the end" under its live state - the page's start clears it itself); its box's kind is this run's offer's (the card's
        # titles for a box without a graphics card - never an earlier run's kind)
        set_state(self.slug, error=None, orphan=False, refused=False, kind=CP.offer_kind(self.chosen() or {}))
        # only a STALE stop file goes (an earlier run's Stop, older than this start): a Stop the member clicked while this process
        # was still starting (python + the imports + readiness + the locks take seconds) ends the run HERE, before anything is
        # built or rented (it was deleted unread, the run rented a box, and the page's 30 s fallback deleted it under the run)
        since = float(os.environ.get("RONA_CLOUD_PAGE_T0") or self.t0)
        try:
            if os.path.getmtime(stop_path(self.slug)) < since:
                os.remove(stop_path(self.slug))
        except OSError:
            pass
        self.stopped()
        self.build()
        if self.todo:
            if not self.reconnect():
                offers = self.offers_to_try()
                self.rent(offers)
            self.st("uploading", 12, f"uploading {len(self.todo)} parts")
            self.pump()
            self.read_workers()                            # (before the box goes: the workers each part really ran - learn_x)
        elif not self.box and self._earlier_box():
            self.box = self._earlier_box()                 # every part is here: the earlier run's live box is deleted (verified) too
        self.destroy_box("every part is on this PC")
        self.halt.set()
        self.join()
        return True

    def join(self):
        from studio import render_parts as RP
        n = int(self.lg["parts_n"])
        self.st("joining", 97, "joining the parts and checking the video on this PC")
        plan = _j(P(self.slug, "plan.json"), {}) or {}
        ok = RP.join_and_qc(self.slug, n, plan, doctor=False)
        if not ok:
            raise CloudFailed("the join stopped (render.log says why)")
        final = P(self.slug, "out", f"{self.slug}.mp4")
        video = f"{self.slug}/out/{self.slug}.mp4"
        if self.finish:
            self.st("sound", 98, "the sound pass")
            video = finish_video(self.slug) or video
        qc = ((_j(P(self.slug, "progress.json"), {}) or {}).get("steps") or {}).get("qc") or {}
        gpus = sorted({self.lg["parts"][str(k)].get("gpu") for k in self.lg["parts"]} - {None})
        self.lg.update(state="done", ended=time.time(), video=video)
        self.save()
        hist = [h for h in self.lg.get("history") or [] if h.get("runid") == self.lg["runid"]]
        set_state(self.slug, state="done", pct=100, pid=None, video=video, usd=round(self.spent(), 3),
                  minutes=round((time.time() - self.t0) / 60, 1), gpu=(hist[-1]["gpu"] if hist else None),
                  provider=(hist[-1]["provider"] if hist else None), qc=qc.get("detail"), final=os.path.isfile(final),
                  nvenc=gpus == [True], error=None, detail=None, kind=CP.offer_kind(hist[-1]) if hist else "gpu")
        try:
            self.learn_speed(hist)
        except Exception:                                  # noqa: BLE001 - a nicety
            pass
        left = [x for x in self.lg.get("left") or [] if not x.get("deleted")]
        if left:                                                       # the video is here, but a box must be deleted by hand
            set_state(self.slug, state="box_left", pid=None, label=left[-1].get("label"), provider=left[-1].get("provider"),
                      deadline=left[-1].get("deadline"),
                      error=f"Your video is ready, but the rented box could not be confirmed deleted - delete it in your "
                            f"{cloudkeys.LABEL.get(left[-1].get('provider'))} console now")
        say(f"[cloud] DONE: {video} - rendered on {hist[-1]['gpu'] if hist else 'the box'}, about ${self.spent():.2f}")

    def learn_speed(self, hist):
        """the capture factor this run's parts teach -> the speed file (learn_x, remember_speed): its rendered parts' seconds on the
        box with the workers each really ran (and when each started there: learn_x's timed load). A RunPod GPU box that sized
        itself: per share worker (learn_x's share - the estimate multiplies it back by the load of the box it plans), its share from
        the pod's record / RUNPOD_CPU_COUNT and the quota read on it (share_vcpu); none of them known: it teaches nothing (a figure
        with its box's load still in it would be multiplied by that load again). hist: this run's history rows -> the x kept, or None"""
        renders = [self.lg["parts"][str(k)] for k in self.todo if self.lg["parts"][str(k)].get("render_s")]
        if not (renders and hist and self.hw):
            return None
        cpu, ram = self.box_size()                         # (a processor-only box: the size the PC sent it)
        kind = CP.offer_kind(hist[-1])                     # (a processor-only box: libx264's figure comes off, its own speed key)
        b = self.box or {}
        sh = b.get("share_seen") if isinstance(b.get("share_seen"), dict) else {}
        own = kind != "cpu" and bool(b.get("box_own"))
        share = share_vcpu(b.get("pod_vcpu") or sh.get("runpod_cpu_count"), sh.get("cpu_quota")) if own else None
        if own and not share:
            return None
        xv = learn_x(renders, cpu, ram, kind, share=share)[1]
        if kind == "cpu":
            remember_speed(cpu=speed_key(hist[-1])[1], server_x=xv)
        else:
            remember_speed(gpu=hist[-1]["gpu"], server_x=xv)
        return xv

    def teardown(self, why):
        """ALWAYS (finally / atexit / a signal): the box deleted (verified), the state written - never raises. A run that does not
        own this video (refused before its locks) touches no box and no keys: they belong to another live run or an orphan."""
        if self.torn:
            return
        self.torn = True
        self.halt.set()
        # one Ctrl+C already stops the run: a 2nd one (pressed again while "deleting the rented box" shows, up to ~2.3 min) or
        # closing the window (SIGBREAK) must never cut the delete short and leave a billing box behind - ignored while it runs
        old = {}
        if threading.current_thread() is threading.main_thread():
            for s in ("SIGINT", "SIGTERM", "SIGBREAK"):
                if hasattr(signal, s):
                    try:
                        old[s] = signal.signal(getattr(signal, s), signal.SIG_IGN)
                    except (ValueError, OSError):
                        pass
        try:
            if self.owned and not self.box:
                eb = self._earlier_box()                   # ended before it took the earlier run's live box over (a Stop or an
                if eb:                                     # error right at its start): that box is deleted too
                    self.box = eb
            ok = self.destroy_box(why)
        except BaseException as e:                         # noqa: BLE001 - a KeyboardInterrupt too: the delete was not finished
            b = self.box or {}
            ok = not b or bool(b.get("destroyed")) or b.get("state") in ("never", "deleted")
            if not ok:
                self.torn = False                          # _fail / atexit try the delete again
                try:
                    self._left(b)                          # until then: box_left, never "deleted" on the card
                except BaseException:                      # noqa: BLE001
                    pass
            say(f"[cloud] teardown: {type(e).__name__}: {e}")
        finally:
            for s, h in old.items():
                try:
                    signal.signal(getattr(signal, s), h if h is not None else signal.SIG_DFL)
                except (ValueError, OSError, TypeError):
                    pass
        try:
            if ok and self.owned and self.lg.get("runid") and not self._earlier_box():
                cloudssh.forget(self.lg["runid"])          # the box is gone: no box can use the run's keys any more
        except Exception:                                  # noqa: BLE001
            pass


def _create(prov, offer, spec):
    """the create call, retried ONLY after a 429 (nothing was made then). A server error / timeout is NOT retried here: that call
    may have made a box, and a blind retry would rent a second one - the caller looks for it by its label instead."""
    for i in range(4):
        try:
            return prov.create(offer, spec)
        except CP.RateLimited as e:
            if i == 3:
                raise
            time.sleep(getattr(e, "retry_after", 10))


def _same_box(o, first, kind):
    """a fallback offer may stand in for the confirmed one: the same KIND (a GPU run never gets a box without a graphics card, nor
    the other way round; kind = CP.offer_class: "gpu", "wide" - a 16+ vCPU GPU box falls back only to another one -, "cpu") - and
    for a processor-only box the same SIZE: its vCPU, never less RAM (its parts were cut to that RAM, its deadline and part time
    limit were set for that size)"""
    if CP.offer_class(o) != kind:
        return False
    if kind != "cpu":
        return True
    try:
        return int(o["vcpu"]) == int(first["vcpu"]) and float(o["ram_gb"]) >= float(first["ram_gb"])
    except (KeyError, TypeError, ValueError):
        return False


def cpu_box_env(offer, frames, sp=None):
    """what the PC tells a processor-only box about itself (its container env - cloudbox/ronabox.py reads them at boot): BOX_VCPU /
    BOX_RAM_GB = the offer's REAL size (the box sizes its parts and Chrome workers as the quote did - its own sched_getaffinity
    can show the host's cores under a CPU quota; its queue takes the smallest of BOX_VCPU and its real share), BOX_KIND = cpu,
    BOX_PART_TIMEOUT_S = a part's time limit from the libx264 figure: 3 x the longest part at the box's fewest workers (all its parts
    at once) + 10 min (part_limit_s), with the capture factor of guard_x - the PC's stall guard uses the same one. The published image
    computes its own limit with round 1's libx264 figure. Only ever for a CPU offer (a RunPod GPU box: gpu_box_env)"""
    v, ram = int(offer["vcpu"]), float(offer["ram_gb"])
    nw = box_workers(auto_jobs(v, ram), v, ram)
    limit = part_limit_s(max(frames or [0]), nw, guard_x(offer, sp))
    return {"BOX_VCPU": str(v), "BOX_RAM_GB": f"{ram:g}", "BOX_KIND": "cpu", "BOX_PART_TIMEOUT_S": str(limit)}


def _key_create(provider, refused):
    """what a create told about the saved key, for the setup guide (studio/cloudsetup.py note_create: RunPod's 403 marks it, a
    create that worked clears the mark) - never fails the run"""
    try:
        from studio import cloudsetup
        cloudsetup.note_create(provider, refused)
    except Exception:                                    # noqa: BLE001
        pass


def destroy_verified(prov, box_id, label=None):
    """DELETE + verify: True only when get() says gone AND find() no longer lists that id / label (5 tries over DESTROY_WAIT_S)"""
    deadline = time.time() + DESTROY_WAIT_S
    tries, wait = 0, max(0.2, DESTROY_WAIT_S / 30)
    while True:
        tries += 1
        try:
            prov.destroy(box_id)
        except (CP.ProviderDown, CP.RateLimited) as e:
            say(f"[cloud] delete try {tries}: {e}")
        except CP.CloudError as e:
            say(f"[cloud] delete try {tries}: {e}")
        try:
            g = prov.get(box_id)
            if g.state == "gone":
                left = [b for b in prov.find(CP.PREFIX) if b.id == str(box_id) or (label and b.label == label)]
                if not left:
                    return True
        except CP.CloudError:
            pass
        if tries >= 5 or time.time() > deadline:
            return False
        time.sleep(wait)
        wait = min(wait * 2, DESTROY_WAIT_S / 4)


class BoxBad(RuntimeError):
    pass


class BoxGone(RuntimeError):
    pass


class UploadFailed(RuntimeError):
    pass


class DownloadFailed(RuntimeError):
    pass


class PartFailed(RuntimeError):
    pass


class OverBudget(RuntimeError):
    pass


class Stalled(RuntimeError):
    pass


class CloudFailed(RuntimeError):
    pass


# a box that failed / must go could not be confirmed deleted: the run stops there - never a second box while one may still bill
# (outside spent() and the "never more than" figure). The box is box_left: the red card, lg['left'], stop / the sweep retry.
UNCONFIRMED = "a failed box's delete was not confirmed at once, so no other box was rented while it might still bill"
# (_fail then adds the truth of the teardown's own retry: "the rented box was deleted", or "could NOT be confirmed deleted - delete
# it in your provider's console now" with the red box_left card)


def _build(slug, parts, videos=None):
    """build like a render (render_parts.build_parts), then each part's premix + local GSAP (render_parts._render does both right
    before its HyperFrames call - here BEFORE the pack, so the uploaded page is the one a local render would render). videos = the
    rented box's clip cap (Run.part_videos: a processor-only box's RAM), else render_parts.PART_VIDEOS"""
    from studio import ffmix as FM
    from studio import render_parts as RP
    from studio import vendor
    n = RP.build_parts(slug, parts, videos=videos or RP.PART_VIDEOS)   # the RENTED box renders them: never this PC's low-RAM part size (2026-11-18)
    for k in range(1, n + 1):
        hf = os.path.join(PROJ, f"{slug}_p{k}", "hf")
        FM.hf_premix(hf, tag=f"[cloud] part {k}:", quiet=True)
        vendor.localize(hf)
    return n


def finish_video(slug):
    """--finish (the page's runs): the sound pass of the request's SOUND choice, then app.status done -> the video's path"""
    from studio import sounddesign as S
    env = cloudkeys.child_env(dict(os.environ, PYTHONIOENCODING="utf-8"))
    # ABSOLUTE, as app/jobs.py passes it: sounddesign uses the path exactly as given and runs with cwd=ROOT - "out/<slug>.mp4" was
    # ROOT/out/<slug>.mp4, which does not exist, so no page cloud render ever got its sound pass (no effects, no music, no master)
    vid = P(slug, "out", f"{slug}.mp4")
    if S.sfx_on(slug) and os.path.isfile(P(slug, "sound", "cues.json")):
        cmd = [sys.executable, "-m", "studio.sounddesign", "apply", slug, vid]
    else:
        cmd = [sys.executable, "-m", "studio.sounddesign", "auto", slug, vid] + ([] if S.sfx_on(slug) else ["--no-sfx"])
    r = subprocess.run(cmd, cwd=ROOT, env=env)
    sd = P(slug, "out", f"{slug}_sd.mp4")
    if r.returncode != 0 or not os.path.isfile(sd):
        say(f"[cloud] WARNING: the sound pass did not finish (exit {r.returncode}) - the video is delivered without it; run it "
            f"again: python -m {' '.join(cmd[2:])}")
    video = f"{slug}/out/{slug}_sd.mp4" if os.path.isfile(sd) else f"{slug}/out/{slug}.mp4"
    subprocess.run([sys.executable, "-m", "app.status", "done", slug, video], cwd=ROOT, env=env)
    return video


# ------------------------------------------------------------------ entry points
_LIVE = {}


def _on_signal(signum, frame):
    raise KeyboardInterrupt(f"signal {signum}")


def _keep_awake(on):
    """Windows: the PC does not fall asleep in the middle of a run (a closed lid still does: the box's watchdog covers that)"""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
        except Exception:                                  # noqa: BLE001
            pass


def run(slug, offer_id=None, provider=None, finish=False, max_usd=None, yes=False, check=True, guard=True, resume=False):
    """the whole cloud render (see the module header) -> True when the video is joined on this PC. Never without yes."""
    from studio import render_parts as RP
    if not unlocked():                                    # nothing rented, nothing written (never over a card / ledger)
        say(f"[cloud] STOPPED: {LOCKED_MSG}")
        return False
    if not yes:
        say("[cloud] STOPPED: a cloud render rents a paid box - it starts only with --yes, after the member said yes to the quoted "
            f"price (python -m studio.cloud {slug} quote)")
        return False
    if not _valid_slug(slug):
        say(f"[cloud] STOPPED: there is no project called {slug!r}")
        return False
    cloudkeys.hold_environ()                              # no child of this run ever inherits a key (ffmpeg, the sound pass ...)
    r = Run(slug, offer_id, provider, finish, max_usd, check, guard, resume)
    try:
        if check:
            ok, why, _ = readiness(slug, starting=True)
            if not ok:
                raise Refused("; ".join(why))
        if RP.fast_export_running(slug):
            raise Refused("a Fast export of this video is running - wait for it")
        busy = RP.other_render(slug)
        if busy:
            raise Refused(busy)
        if threading.current_thread() is threading.main_thread():
            for s in ("SIGINT", "SIGTERM", "SIGBREAK"):
                if hasattr(signal, s):
                    try:
                        signal.signal(getattr(signal, s), _on_signal)
                    except (ValueError, OSError):
                        pass
        atexit.register(r.teardown, "the program ended")
        _keep_awake(True)
        with PcLock(slug), RP._RenderLock(slug):
            try:
                r.go()
                return True
            finally:
                r.teardown("the run ended")
    except KeyboardInterrupt:
        _fail(r, "stopped", "Stopped (Ctrl+C / the window was closed) - the rented box was deleted. Finished parts are kept: resume to "
                            "render the rest.")
        return False
    except Stopped as e:
        _fail(r, "stopped", f"Stopped ({e}) - the rented box was deleted. Finished parts are kept: resume to render the rest.")
        return False
    except Refused as e:
        _fail(r, "error", f"Not started: {e}", refused=True)
        return False
    except Exception as e:                                 # noqa: BLE001 - every failure: the box is already deleted (finally)
        tb = cloudkeys.scrub(traceback.format_exc(limit=6))
        try:
            with open(P(slug, "out", "cloud", "error.log"), "a", encoding="utf-8") as f:
                f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}\n{tb}\n")
        except OSError:
            pass
        _fail(r, "error", f"The cloud render stopped: {e} - the rented box was deleted. Finished parts are kept: resume to render the "
                          "rest.")
        return False
    finally:
        _keep_awake(False)
        try:
            atexit.unregister(r.teardown)
        except Exception:                                  # noqa: BLE001
            pass


def _live_elsewhere(slug):
    """True while ANOTHER live process runs this video (its fresh render lock, or the PC's cloud lock naming it)"""
    from studio import render_parts as RP
    if RP.other_render(slug):
        return True
    h = PcLock(slug).holder()
    return bool(h and h.get("slug") == slug)


def _fail(r, state, msg, refused=False):
    r.teardown(msg)
    if refused and not r.owned and _live_elsewhere(r.slug):
        # refused before it took this video's locks, and a run of THIS video is live right now: the card, the ledger and the keys
        # are that run's - nothing is written over them (a sweep reading "error, no pid" would delete the live run's box)
        say(f"[cloud] STOPPED: {msg}")
        return
    # every box of the run that could not be confirmed deleted - the last one OR an earlier failed one (lg['left'], as join() reads
    # it): the card is the red box_left one, never "Not started" / "deleted" while a box may still bill
    still = [x for x in r.lg.get("left") or [] if not x.get("deleted")]
    b = r.lg.get("box") or {}
    left = b.get("state") == "box_left" or bool(still)
    if left:
        msg = msg.replace("the rented box was deleted", "a rented box could NOT be confirmed deleted - delete it in your provider's "
                                                        "console now")
    if r.owned and r.lg.get("state") == "running":
        r.lg["state"] = "box_left" if left else state
        r.lg["ended"] = time.time()
        try:
            r.save()
        except OSError:
            pass
    lost = sum(1 for k in getattr(r, "todo", []) if (r.lg.get("parts") or {}).get(str(k), {}).get("state") == "rendered")
    if b.get("state") != "box_left" and still:
        b = still[-1]                                      # the card names the box that is actually still billing
    try:
        orphan = not r.owned and bool(r._earlier_box())    # refused before it took over: the earlier run's box still bills -
    except Exception:                                      # noqa: BLE001 - the card keeps its "Delete it now"
        orphan = False
    set_state(r.slug, state="box_left" if left else state, pid=None, error=msg, refused=refused and not left, lost_parts=lost,
              usd=round(r.spent(), 3), label=b.get("label"), provider=b.get("provider"), deadline=b.get("deadline"), orphan=orphan)
    say(f"[cloud] {'STOPPED' if state != 'stopped' else 'STOPPED BY THE MEMBER'}: {msg}")
    try:
        from studio import progress
        if not refused or r.owned:                         # (refused AFTER it owned the video - a 402 / 401 on the create: its
            #                                                "cloud render: renting ..." line is on the card - it says STOPPED too)
            progress.set(r.slug, "render", 95, f"STOPPED: cloud render - {msg[:140]}", quiet=True)
            _request_stopped(r.slug, own=True)             # the request reads "interrupted", never "running" under a STOPPED line
    except Exception:                                      # noqa: BLE001
        pass


DEAD_MSG = "The cloud render stopped before the end (the studio or the PC restarted?)"
_ALIVE = {}                                         # pid -> (checked at, alive): state() runs on every page poll (tasklist is slow)


def _alive_soon(pid, ttl=10.0):
    hit = _ALIVE.get(pid)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    a = _alive(pid)
    _ALIVE[pid] = (time.time(), a)
    return a


def _heartbeat(slug):
    """the run's own heartbeats are fresh: the PC's cloud lock (run.lock, touched every 15 s) names this video, or a render lock of
    it is (render_parts._RenderLock, every 15 s)"""
    p = os.path.join(cloudssh.home(), "run.lock")
    try:
        if (_j(p) or {}).get("slug") == slug and time.time() - os.path.getmtime(p) <= 90:
            return True
    except OSError:
        pass
    from studio import render_parts as RP
    return bool(RP.render_locks(slug))


def _run_alive(slug, d, soon=False):
    """is the run state.json names (d: its pid + "at", the card's last write) still alive? Its pid runs AND that process is the
    run: one that started AFTER the card's last write got the pid once the run was gone (Windows / macOS reuse pids - after a PC
    restart a dead run's card read "rendering" for ever, Resume refused, the request "running": review 2026-11-14), unless the
    run's own heartbeat is fresh (a clock set back). A run's own process started before every write it made, the page's launcher
    pid before the page wrote it (cloudexport_api) - a PC that slept stays alive. A start time that cannot be read: the pid alone."""
    pid = d.get("pid")
    if not pid or not (_alive_soon(pid) if soon else _alive(pid)):
        return False
    try:
        from studio.animindex import proc_started, LOCK_SLACK
        born, slack = proc_started(pid), LOCK_SLACK
    except Exception:                                      # noqa: BLE001
        born, slack = None, 2.0
    try:
        at = float(d.get("at") or 0)
    except (TypeError, ValueError):
        at = 0.0
    if born is None or at <= 0 or born <= at + slack:
        return True
    return _heartbeat(slug)


def _hm(t):
    return time.strftime("%H:%M", time.localtime(float(t or 0)))


def _crash_view(slug):
    """a crashed run's card from the ledger AS IT IS NOW: its box may still bill (the 'Delete it now' button) until the provider no
    longer lists it - recorded by `status`, the page's card (check_gone_soon, read-only, once a minute), stop or a resume (2026-11-14:
    `status` said "its box deletes itself by 13:58" hours after the box had deleted itself). The sweep never records it: it walks
    only the boxes the provider still lists."""
    b = ledger(slug).get("box") or {}
    # (a box still 'creating' counts: the dead run's create call may have made it - stop() finds it by its label)
    live = (b.get("id") or b.get("state") == "creating") and not b.get("destroyed") and b.get("state") not in ("never", "deleted")
    dl = float(b.get("deadline") or 0)
    tail = ""
    if live:
        tail = (f" - its box deletes itself by {_hm(dl)}" if time.time() < dl else
                f" - its box was due to delete itself at {_hm(dl)} (python -m studio.cloud {slug} stop makes sure)")
    return {"pid": None, "orphan": bool(live), "deadline": b.get("deadline"), "label": b.get("label"), "error": DEAD_MSG + tail}


def state(slug):
    """what the page's card shows: none | building ... | done | error | stopped | box_left - a run whose process is gone shows as
    stopped at once (its box, if any, deletes itself; the card offers Delete it now / Continue). That stop is WRITTEN DOWN the first
    time it is seen (state.json "crashed", and the request: _request_stopped) - the page's poll (app/jobs.sync_disk), `status`,
    app.status check and the card all see it, so a crashed console run never reads "running" for ever (2026-11-14: taskkill /F of a
    `run` left job.json "running 70% - cloud render: 0 of 4 parts back, 3 rendering" for hours). Gone = its pid runs no more, or
    another program got that pid (_run_alive)."""
    d = _j(state_path(slug), {}) or {}
    if (d.get("state") in BUSY_STATES and d.get("pid") and time.time() - float(d.get("at") or 0) > 8
            and not _run_alive(slug, d, soon=True)):
        d = _crashed(slug, d)
    if d.get("crashed") and d.get("state") == "error":
        d = dict(d, **_crash_view(slug))
    return d or {"state": "none"}


def _crashed(slug, d):
    """state.json of a run whose process is gone -> "error" + crashed, written once: only while the file still holds what was read
    (a run that started meanwhile writes its own); then the request's card (_request_stopped)"""
    nd = dict(d, state="error", crashed=True, **_crash_view(slug))
    cur = _j(state_path(slug), {}) or {}
    if cur.get("at") == d.get("at") and cur.get("pid") == d.get("pid") and cur.get("state") == d.get("state"):
        try:
            _put(state_path(slug), dict(nd, at=time.time()))
            _request_stopped(slug, d.get("state"))
        except Exception:                                  # noqa: BLE001 - the card is computed anyway
            pass
    return nd


def _request_stopped(slug, was=None, own=False):
    """the request (job.json, the My videos card) of a run that stopped: "interrupted" + its stage "STOPPED: cloud render - ..." -
    never "running" for ever; the card's cloud box offers Resume on a rented GPU (finished parts are never paid again).
    own=False: a run whose process is gone (state()) - its STOPPED line is written here (progress.json, the stage, job.log), only
    while the card still shows THIS run: a catalog request "running" at build / render / join whose last render line is the run's
    own ("cloud render: ...", or it died while building the parts: was = "building") and nothing else renders the video now.
    own=True: the run's own stop (_fail, its STOPPED line just written). -> True when it was changed"""
    jp = P(slug, "job.json")
    j = _j(jp)
    if not isinstance(j, dict) or j.get("status") != "running" or j.get("kind"):
        return False
    stg, stages = j.get("stage"), j.get("stages") or {}
    if stg not in ("build", "render", "join") or not isinstance(stages.get(stg), dict):
        return False
    rline = str((stages.get("render") or {}).get("detail") or "")
    if own:
        if stg != "render" or not rline.startswith("STOPPED: cloud render"):
            return False
    else:
        from studio import render_parts as RP
        if not (rline.startswith("cloud render") and stg in ("render", "join")) and not (stg == "build" and was == "building"):
            return False
        if RP.other_render(slug) or RP.fast_export_running(slug):
            return False
        from studio import progress
        why = f"STOPPED: cloud render - {DEAD_MSG} - resume it on this card (finished parts are never paid again)"
        pct = int(float(stages[stg].get("pct") or 0))
        progress.set(slug, {"join": "qc"}.get(stg, stg), min(pct, 99), why, quiet=True)   # progress.json + the stage's line + job.log
        j = _j(jp)
        if not isinstance(j, dict) or j.get("status") != "running":
            return False
    j["status"] = "interrupted"
    if isinstance((j.get("stages") or {}).get(j.get("stage")), dict):
        j["stages"][j["stage"]]["status"] = "error"
    _put(jp, j)
    return True


def box_gone(b):
    """the provider asked about a ledger box (read-only - nothing is deleted): True when it no longer lists it (get: gone AND find:
    not listed, as destroy_verified), False while it does, None when it cannot be asked (no key here, no answer)"""
    if not b or not b.get("id") or not b.get("provider"):
        return None
    if not CP.fake_on() and not cloudkeys.get(b["provider"]):
        return None
    try:
        prov = CP.get_provider(b["provider"])
        if prov.get(b["id"]).state != "gone":
            return False
        return not [x for x in prov.find(CP.PREFIX) if x.id == str(b["id"]) or (b.get("label") and x.label == b.get("label"))]
    except Exception:                                      # noqa: BLE001 - CloudError, no network: unknown
        return None


def _record_gone(slug, box_id):
    """the ledger's box is gone (it deleted itself - its watchdog / deadline): written down like a verified delete (its minutes up to
    now, at most to its deadline) - the card's 'Delete it now' and `status`'s 'deletes itself by' go"""
    lg = ledger(slug)
    b = lg.get("box") or {}
    if not b or b.get("id") != box_id or b.get("destroyed"):
        return
    now = time.time()
    end = min(now, float(b.get("deadline") or now))
    b.update(destroyed=now, state="deleted", gone="itself")
    for x in lg.get("left") or []:
        if x.get("id") == box_id:
            x["deleted"] = now
    for h in lg.get("history") or []:
        if h.get("box") == box_id and not h.get("destroyed"):
            net = float(h.get("net_usd") or 0) if b.get("ran") else 0.0
            h.update(destroyed=end, usd=round(max(0.0, end - float(h.get("created") or end)) / 3600 * float(h.get("usd_h") or 0) + net, 4))
    still = [x for x in lg.get("left") or [] if not x.get("deleted")]
    if lg.get("state") == "box_left" and not still:
        lg["state"] = "stopped"
    _put(run_path(slug), lg)
    if (_j(state_path(slug), {}) or {}).get("state") == "box_left" and not still:     # the red card goes (as the sweep does)
        done = lg.get("state") == "done"
        set_state(slug, state="done" if done else "stopped", pid=None, orphan=False,
                  error=None if done else "The left-over box deleted itself.")


def check_gone(slug, st=None):
    """the ledger's box no live run holds (a dead run's, a box_left one): the provider is asked (read-only - box_gone) and a box
    that deleted itself (its watchdog after a crash, its deadline) is written down -> True when it was. `status` and the page's
    card (check_gone_soon)"""
    b = ledger(slug).get("box") or {}
    if not b.get("id") or b.get("destroyed") or b.get("state") in ("never", "deleted"):
        return False
    if (st or state(slug)).get("state") in BUSY_STATES or _live_elsewhere(slug):
        return False
    if box_gone(b):
        _record_gone(slug, b["id"])
        return True
    return False


_GONE_AT = {}                                       # slug -> when the page's card last asked the provider about its box


def check_gone_soon(slug, every=60.0):
    """the page's card of a box that may still bill (Delete it now: a dead run's box, a box_left one): check_gone in the
    background, at most once a minute per video - its next poll drops "its box deletes itself by HH:MM" and the button for a box
    that is gone (review 2026-11-14: only `status` asked; the card kept them, with no end after the deadline, until a click)"""
    now = time.time()
    if now - _GONE_AT.get(slug, 0.0) < every:
        return False
    _GONE_AT[slug] = now

    def go():
        try:
            check_gone(slug)
        except Exception:                                  # noqa: BLE001 - never breaks the page
            pass
    threading.Thread(target=go, daemon=True).start()
    return True


def stop(slug):
    """the page's Stop / `stop`: the run sees the stop file within 2 s and deletes its box; when its process is gone this deletes the
    ledger's box itself (verified) -> a plain line. A dead run's request is written down as stopped here too (_request_stopped):
    `stop` may run before anything read state() (a PC that died, then the documented stop with no page open; the page's Stop in
    state()'s 8 s grace) - its "stopped" below is no busy state, so no later state() would see the crash and the request read
    "running 70%" for ever (review 2026-11-14)"""
    cloudkeys.hold_environ()
    os.makedirs(os.path.dirname(stop_path(slug)), exist_ok=True)
    open(stop_path(slug), "w").close()
    st = _j(state_path(slug), {}) or {}
    if st.get("pid") and st.get("state") in BUSY_STATES and _run_alive(slug, st):
        for _ in range(60):
            time.sleep(0.5)
            gone = not _run_alive(slug, st)
            if (_j(state_path(slug), {}) or {}).get("state") not in BUSY_STATES:
                return "stopped - the rented box was deleted"      # (the run's own stop, _fail, wrote its card)
            if gone:
                break                                              # it died without its own stop: below, as a dead run
    if st.get("pid") and st.get("state") in BUSY_STATES and not _run_alive(slug, st):
        try:
            _request_stopped(slug, st.get("state"))
        except Exception:                                  # noqa: BLE001 - the box below matters more
            pass
    lg = ledger(slug)
    b = lg.get("box") or {}
    now, deleted, still = time.time(), False, []
    # 1 the run's last box - one still 'creating' (the create call was cut off) is looked up by its label: the provider may have
    #   made it
    if not b.get("destroyed") and b.get("state") not in ("never", "deleted") and (b.get("id") or b.get("state") == "creating"):
        r = _delete_row(b)
        if r == "none":
            b["state"] = "never"
        elif r:
            b.update(destroyed=now, state="deleted")
            for h in lg.get("history") or []:
                if h.get("box") == b.get("id") and not h.get("destroyed"):
                    h.update(destroyed=now, usd=round((now - float(h.get("created") or now)) / 3600 * float(h.get("usd_h") or 0), 4))
            deleted = True
        else:
            still.append(b)
    # 2 every EARLIER box of the run that could not be confirmed deleted (lg['left'] - the box join() / _fail name on the red card
    #   when the last box was deleted fine): "Delete it now" deletes those too, each verified
    for x in lg.get("left") or []:
        if x.get("deleted"):
            continue
        same = (x.get("id") and x.get("id") == b.get("id")) or (not x.get("id") and x.get("label") == b.get("label"))
        if same:
            if b.get("state") in ("deleted", "never"):
                x["deleted"] = now
            continue
        r = _delete_row(x)
        if r:                                              # (deleted, or "none": never made / already gone)
            x["deleted"] = now
            deleted = deleted or r is True
        else:
            still.append(x)
    if not still and lg.get("state") in ("running", "box_left"):
        lg["state"] = "stopped"
    if lg:
        _put(run_path(slug), lg)
    if still:
        s = still[-1]
        set_state(slug, state="box_left", pid=None, label=s.get("label"), provider=s.get("provider"), deadline=s.get("deadline"),
                  error="The rented box could not be confirmed deleted - delete it in your provider's console now")
        return "could NOT confirm the box was deleted - delete it in the provider's console"
    if deleted:
        done = lg.get("state") == "done"                   # like sweep(): a finished video's card goes back to "done"
        set_state(slug, state="done" if done else "stopped", pid=None, orphan=False,
                  error=None if done else "Stopped - the rented box was deleted. Finished parts are kept.")
        try:
            cloudssh.forget(lg.get("runid") or "")
        except Exception:                                  # noqa: BLE001
            pass
        return "the rented box was deleted"
    if st.get("state") in BUSY_STATES or st.get("state") == "box_left" or st.get("orphan"):
        done = lg.get("state") == "done"                   # (nothing bills any more: the red card / Delete button go)
        set_state(slug, state="done" if done else "stopped", pid=None, orphan=False, error=None if done else "Stopped.")
    return "no rented box to delete"


def _delete_row(x):
    """one ledger box row deleted (verified) -> True | False (not confirmed) | "none" (an interrupted create that made no box). A
    row without an id (the create call was cut off) is looked up by its label first."""
    prov = CP.get_provider(x["provider"])
    if not x.get("id"):
        try:
            hits = [h for h in prov.find(x.get("label") or "-") if h.label == x.get("label")]
        except CP.CloudError:
            return False
        if not hits:
            return "none"
        x["id"] = hits[0].id
    return destroy_verified(prov, x["id"], x.get("label"))


def sweep(quiet=False):
    """delete this PC's left-over boxes (at studio start / from the page every 5 min / `sweep`) -> [(label, why)]. A box is deleted
    when its label's deadline passed (any PC: it should have deleted itself), or it is THIS PC's and its run ended (done / error /
    stopped / box_left) or no run of this PC knows it any more and no run is live. Never: a box without our prefix, another PC's box
    inside its deadline, a live run's box, a dead run's box still inside its deadline (the card offers Continue / Delete)."""
    cloudkeys.hold_environ()
    out = []
    if not CP.fake_on() and not cloudkeys.any_set():
        return out
    idx = _j(os.path.join(cloudssh.home(), "runs.json"), {}) or {}
    me = machine()
    for name in PROVIDERS:                                 # EVERY provider with a key, open or not (a tester's Vast.ai box while
        if not CP.fake_on() and not cloudkeys.get(name):   # Vast.ai is locked): never lock the way out
            continue
        prov = CP.get_provider(name)
        try:
            boxes = prov.find(CP.PREFIX)
        except CP.CloudError as e:
            if not quiet:
                say(f"[cloud] sweep: {cloudkeys.LABEL.get(name)}: {e}")
            continue
        for b in boxes:
            lab = parse_label(b.label)
            if not lab:
                continue
            runid, mach, deadline = lab
            why = None
            if time.time() > deadline + 60:
                why = "past its deadline"
            elif mach == me:
                ent = idx.get(runid)
                lg = _j(os.path.join(ent["root"], "projects", ent["slug"], "out", "cloud", "run.json"), {}) if ent else None
                if lg and lg.get("runid") == runid:
                    st = (_j(os.path.join(ent["root"], "projects", ent["slug"], "out", "cloud", "state.json"), {}) or {})
                    alive = st.get("state") in BUSY_STATES and st.get("pid") and _alive(st.get("pid"))
                    if lg.get("state") in ("done", "error", "stopped", "box_left") and not alive:
                        why = f"its run ended ({lg.get('state')})"
                    elif (lg.get("box") or {}).get("id") not in (None, b.id) and not alive and lg.get("state") != "running":
                        why = "an earlier box of a run that moved on"
                elif lg and lg.get("runid") != runid and not PcLock(None).holder():
                    why = "an earlier run's box"               # (PcLock's own rule: a stale run.lock of a crash / blue screen is no run)
            if not why:
                continue
            ok = destroy_verified(prov, b.id, b.label)
            out.append((b.label, why if ok else why + " - NOT confirmed deleted"))
            if not quiet:
                say(f"[cloud] sweep: {b.label} ({why}) {'deleted' if ok else 'NOT confirmed deleted'}")
            if ok and mach == me and idx.get(runid):
                ent = idx[runid]
                rp = os.path.join(ent["root"], "projects", ent["slug"], "out", "cloud", "run.json")
                lg = _j(rp, {}) or {}
                # (a row without an id = an interrupted create: it is this box when the labels match)
                is_b = lambda x: x.get("id") == b.id or (not x.get("id") and x.get("label") == b.label)   # noqa: E731
                for x in lg.get("left") or []:
                    if is_b(x):
                        x["deleted"] = time.time()
                if lg.get("box") and is_b(lg["box"]):
                    lg["box"].update(id=lg["box"].get("id") or b.id, destroyed=time.time(), state="deleted")
                if lg.get("state") == "box_left" and not [x for x in lg.get("left") or [] if not x.get("deleted")]:
                    lg["state"] = "stopped"
                _put(rp, lg)
                sp = os.path.join(ent["root"], "projects", ent["slug"], "out", "cloud", "state.json")
                sd = _j(sp, {}) or {}
                still = [x for x in lg.get("left") or [] if not x.get("deleted")]
                live = (lg.get("box") or {}).get("id") and not (lg.get("box") or {}).get("destroyed")
                if (sd.get("state") == "box_left" and not still and not live) or (sd.get("orphan") and not live):
                    done = lg.get("state") == "done"           # the card goes back to the video's own state
                    _put(sp, dict(sd, state="done" if done else "stopped", orphan=False, at=time.time(),
                                  error=None if done else "The left-over box was deleted."))
    return out


def status_lines(slug):
    st = state(slug)                                       # (a run whose process is gone is written down first)
    # no live run holds the ledger's box: the provider is asked (read-only) - a box that deleted itself (its watchdog after a crash,
    # its deadline) is never "deletes itself by HH:MM" again (2026-11-14: hours after it was gone)
    if check_gone(slug, st):
        st = state(slug)
    lg = ledger(slug)
    b = lg.get("box") or {}
    out = [f"STATE: {st.get('state', 'none')}" + (f" - {st.get('detail')}" if st.get("detail") else "")]
    if st.get("error"):
        out.append(f"WHY: {st['error']}")
    if st.get("state") in BUSY_STATES:                     # (render watch: a live run's money so far and its stall clock)
        try:
            if st.get("usd") is not None and st.get("cap_usd") is not None:
                out.append(f"SPENT SO FAR: about ${float(st['usd']):.2f} - never more than ${float(st['cap_usd']):.2f}")
            if st.get("progress_at") and st.get("stall_s"):
                out.append(f"LAST PROGRESS: {int(max(0.0, time.time() - float(st['progress_at'])) / 60)} min ago - the studio deletes "
                           f"the box by itself after {int(float(st['stall_s']) / 60 + 0.5)} min without progress")
        except (TypeError, ValueError):
            pass
    parts = lg.get("parts") or {}
    if parts:
        c = {}
        for v in parts.values():
            c[v.get("state")] = c.get(v.get("state"), 0) + 1
        out.append("PARTS: " + ", ".join(f"{n} {s}" for s, n in sorted(c.items(), key=lambda x: str(x[0]))))
    if b.get("id"):
        dl = float(b.get("deadline") or 0)
        if b.get("state") == "never":
            w = "never made"
        elif b.get("destroyed"):
            w = "deleted" + (" (it deleted itself - the provider no longer lists it)" if b.get("gone") == "itself" else "")
        elif time.time() < dl:
            w = f"deletes itself by {_hm(dl)}"
        else:
            w = f"was due to delete itself at {_hm(dl)} - not confirmed: python -m studio.cloud {slug} stop deletes it if it is still there"
        out.append(f"BOX: {b.get('gpu')} at {cloudkeys.LABEL.get(b.get('provider'), b.get('provider'))} ({b.get('label')}) - {w}")
    usd = sum(float(h.get("usd") or 0) for h in lg.get("history") or [] if h.get("runid") == lg.get("runid"))
    if usd:
        out.append(f"SPENT: about ${usd:.2f} on this run")
    if not unlocked():
        out.append(f"LOCKED: {LOCKED_MSG} (stop and sweep still work)")
    return out


def main(argv):
    a = list(argv)
    if not a:
        print(__doc__)
        return 2
    if "--help" in a or "-h" in a:
        print(__doc__)
        return 0
    cmds = {"--check": "check", "check": "check", "quote": "quote", "estimate": "quote", "--quote": "quote", "run": "run",
            "resume": "resume", "status": "status", "stop": "stop", "sweep": "sweep", "setup": "setup"}
    cmd = next((cmds[x] for x in a if x in cmds), None)
    get = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    flags_with_value = {"--offer", "--provider", "--max-usd"}
    pos = [x for i, x in enumerate(a) if x not in cmds and not x.startswith("--") and (i == 0 or a[i - 1] not in flags_with_value)]
    slug = pos[0] if pos else None
    if cmd == "sweep":
        r = sweep()
        say(f"[cloud] sweep: {len(r)} box(es) deleted" if r else "[cloud] sweep: nothing to delete")
        return 0
    if cmd in ("run", "resume", "quote", "setup") and not unlocked():
        # LOCKED (coming soon): before the slug, the detach and any price-list / key / balance call; stop / sweep / status / --check
        # still answer (--check: the locked line first, never a key / OpenSSH / image line - readiness)
        say(f"[cloud] STOPPED: {LOCKED_MSG}")
        return 1
    if cmd in ("run", "resume", "quote", "setup"):
        # a provider that is not open (Vast.ai until its own real test - provider_open): refused before the slug, the detach and any
        # price-list / key / balance call - never a quote, a run or a setup checklist for it
        pv = get("--provider")
        if pv is not None and pv not in PROVIDERS:
            say("[cloud] --provider is runpod or vast")
            return 2
        if any(p_ and not provider_open(p_) for p_ in (pv, offer_provider(get("--offer")))):
            say(f"[cloud] STOPPED: {VAST_LOCKED_MSG}")
            return 1
        if CP.cpu_offer_id(get("--offer")) and not cpu_open():
            # the processor-only box (LOCKED until its real test): refused before the slug, the detach and any provider call
            say(f"[cloud] STOPPED: {CPU_LOCKED_MSG}")
            return 1
        if CP.wide_offer_id(get("--offer")) and not wide_open():
            # the 16+ vCPU GPU box (LOCKED until its real test - wide_open): the same - before the slug, the detach, the local build
            # of the parts and any provider call (the run itself refuses one too: a resume of a tester's run, WIDE_LOCKED_MSG)
            say(f"[cloud] STOPPED: {WIDE_LOCKED_MSG}")
            return 1
    if cmd == "setup":                               # the member's setup guide (no slug): studio/cloudsetup.py
        prov = get("--provider") or "runpod"
        if prov not in PROVIDERS:
            say("[cloud] --provider is runpod or vast")
            return 2
        from studio import cloudsetup
        for line in cloudsetup.lines(cloudsetup.setup_state(prov)):
            say(line)
        return 0
    if not slug or not _valid_slug(slug):
        say(f"[cloud] there is no project called {slug!r}")
        return 2
    if cmd == "check" or cmd is None:
        ok, why, facts = readiness(slug)
        say(f"[cloud] {slug}: " + ("READY for a cloud render" if ok else "NOT READY"))
        for w in why:
            say(f"  - {w}")
        return 0 if ok else 1
    if cmd == "quote":
        # never a price for a run that would be refused (no key, no OpenSSH client, the image not published, a Fast export running
        # ...): the member would say yes to a quote `run` then refuses - Claude offers Fast export only (quote() itself stays
        # unchecked: the page asks only when ready)
        ok, why, _ = readiness(slug)
        if not ok:
            say(f"[cloud] {slug}: NOT READY - no quote (offer Fast export only)")
            for w in why:
                say(f"  - {w}")
            return 1
        q = quote(slug, get("--provider"))
        if not q["offers"]:
            say("[cloud] no offer right now" + (": " + "; ".join(q["errors"]) if q["errors"] else " (no key saved?)"))
            return 1
        say(f"[cloud] {slug}: {q['parts']} parts, {q['frames']} frames - offers (* = the pick):")
        for line in quote_lines(q):
            say(line)
        say(no_new_ask_line(q))      # 2026-11-15: told with the price, before the yes (the chat's offer has no editor-export guide)
        if q.get("pick"):
            say(f"[cloud] start it ONLY after the member said yes to that price: python -m studio.cloud {slug} run --yes --offer {q['pick']}")
        else:                        # (only "or" lines - a tester's quote with no GPU box free: never a pick of another kind)
            say("[cloud] no GPU box is free right now (no pick) - the \"or\" line is a box without a graphics card: start one ONLY after "
                f"a yes to ITS price: python -m studio.cloud {slug} run --yes --offer <its id>")
        return 0
    if cmd in ("run", "resume"):
        if "--detach" in a:
            from studio import detach
            if not "--yes" in a:
                say("[cloud] STOPPED: --yes is missing (a paid box)")
                return 2
            detach.relaunch(slug, "studio.cloud", a, "cloud", root=ROOT)
            return 0
        mx = get("--max-usd")
        ok = run(slug, get("--offer"), get("--provider"), finish="--finish" in a, max_usd=float(mx) if mx else None,
                 yes="--yes" in a, resume=cmd == "resume" or "--resume" in a)
        return 0 if ok else 1
    if cmd == "status":
        for line in status_lines(slug):
            say(line)
        return 0
    if cmd == "stop":
        say(f"[cloud] {stop(slug)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
