# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos -> a request whose edit is ready -> "Render on a rented GPU" (studio/cloud.py), and the home page's "Cloud render keys" box.

  GET  /api/cloud?slug=          ready? (and why not), the member's keys (masked), the quote (GPU, minutes, dollars - cached 60 s;
                                 only when ready and a key is saved: one price-list call), the run's state; need_key = ready but
                                 for the member's key. &state=1: the run's state only (a finished video's card: no quote).
                                 edit_ready = the edit itself is ready (2026-11-19, bug mwn1ggm8): not ready + edit_ready -> the
                                 card shows its why lines (a local render of it running, the disk...) - it never hides silently
  POST /api/cloud      {slug, offer, usd_h, worst_usd}   start it - quoted AGAIN first: a price more than 10 % above what the page
                                 showed (or the offer gone) -> {state: "requote", quote} and the page asks the member again (ask.js)
                                 before anything is rented (up to +10 % starts without a new ask - the confirm box says so). quote.json
                                 "confirmed" = {id, usd_h, worst_usd}: the price AND the "never more than" the confirm box showed - the
                                 run's +10 % and its ceiling count from them, never from this click's re-quote (review 2026-11-14).
                                 Then a background process: python -m studio.cloud <slug> run --yes --offer ID --finish
  POST /api/cloud/stop {slug}    stop it: the box is deleted at once (the run's own teardown, or this process from run.json)
  GET  /api/cloudkeys            [{provider, label, set, mask, env, open}] - never a value. Only the OPEN providers' rows
                                 (studio/cloud.py provider_open: Vast.ai stays locked until its own real test) + a locked provider's
                                 row while a key of it is saved (open: false - its Remove; never lock the way out). GET /api/cloud's
                                 keys: the open providers' rows only (a Vast.ai key alone is no key for the card)
  POST /api/cloudkeys  {provider, key} -> saved to .env + one read-only check ({check: ok | refused | error}); {remove: provider}.
                                 A key of a provider that is not open is refused (400 {error: "closed"}, nothing saved); its remove works
  GET  /api/cloudsetup [?provider=runpod|vast&fresh=1]   the setup guide inside the keys box (studio/cloudsetup.py setup_state:
                                 account / credit (the balance) / key / ready, each done + a code the page words; next) - at most a
                                 key check + a balance read, cached 30 s (fresh=1: the page's Check again; a key saved / removed
                                 drops it - also an answer still being worked out then: _SGEN; a failed read - rate / offline /
                                 error - is never kept), never a key (the mask at most).
                                 Only from the studio page (X-Studio, like the POSTs: it calls the provider with the member's key)
Every POST only from the studio page (like app/gemkeys_api.py): an Origin other than this PC is refused, the X-Studio header is
required, the body is at most 1 KB. No answer ever holds a key: the key the member pastes is only written to .env.
Every 5 min (at most) a GET /api/cloud or /api/cloudkeys (the home page, on every load) also runs the orphan sweep in the
background when a key is saved (studio.cloud.sweep) - and once when the studio starts (the blueprint's registration).
WHILE LOCKED (studio/cloud.py unlocked() - unlocked for every member since 2026-11-14; the lock of 2026-11-13 is kept as a switch
for a future lock): GET /api/cloud answers {locked: true, state, edit_ready} (no readiness
of the run, no quote: the card draws its greyed "Coming soon" button where the edit is ready), GET /api/cloudkeys {locked: true,
keys: []} (the page keeps the keys box hidden), GET /api/cloudsetup {locked: true} and nothing else (no key read, no provider
call); POST /api/cloud and POST /api/cloudkeys (save / remove) refuse with 423 and
cloud.LOCKED_MSG before anything is read, written or rented. POST /api/cloud/stop and the sweep work ALWAYS (a tester's box must
always be deletable)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, subprocess, sys, threading, time

from flask import Blueprint, abort, jsonify, request

from studio import cloud as C
from studio import cloudkeys as CK

bp = Blueprint("cloudexport", __name__)
MAX_BODY = 1024
_Q, _LOCK = {}, threading.Lock()                # slug -> (time, readiness + quote): ~60 s
_E = {}                                         # LOCKED: slug -> (time, the edit is ready): ~60 s
_S = {}                                         # the setup guide: provider -> (time, setup_state): ~30 s
_SGEN = [0]                                     # bumped with every _S.clear() (a key saved / removed): a setup_get that started
#                                                 before it (a slow RunPod: up to 2 x 30 s) never caches the OLD key's answer over it
_SWEEP = {"at": 0.0}


def _setup_forget():
    """a key saved / removed: drop the guide's cached answers AND every one still being worked out (the generation moves on)"""
    with _LOCK:
        _Q.clear()                                   # (a removed key is never shown as ready from the 60 s cache)
        _S.clear()
        _SGEN[0] += 1


def _locked():
    """the answer of a route that quotes, rents, saves or removes a key while Cloud render is locked (coming soon)"""
    # (state: a page loaded before the lock shows the refusal as its card's error line; the page of today reads locked)
    return jsonify(locked=True, error=C.LOCKED_MSG, state={"state": "error", "error": C.LOCKED_MSG, "refused": True}), 423


def _edit_ready(slug):
    """LOCKED: is this video's edit ready (the place Fast export is offered)? The card shows its greyed button only then. The edit
    checks of the run (fastexport.readiness mode "render") - never a key, a price list or a lock of the run"""
    with _LOCK:
        hit = _E.get(slug)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    try:
        from studio import fastexport as FE
        ok = bool(FE.readiness(slug, mode="render")[0])
    except Exception:                                # noqa: BLE001 - never break the page
        ok = False
    with _LOCK:
        _E[slug] = (time.time(), ok)
    return ok


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _body():
    """the POST's JSON (at most 1 KB) -> dict, else a (response, code) to return"""
    if (request.content_length or 0) > MAX_BODY:
        return None, (jsonify(error="big"), 413)
    raw = request.get_data(cache=False, as_text=False)[:MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return None, (jsonify(error="big"), 413)
    try:
        d = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None, (jsonify(error="bad"), 400)
    return (d, None) if isinstance(d, dict) else (None, (jsonify(error="bad"), 400))


def _slug(d=None):
    s = str((d or {}).get("slug") or request.values.get("slug") or "").strip()
    return s if C._valid_slug(s) else None


def _key_rows(open_only=False):
    """the keys' rows (cloudkeys.keys - never a value) + open: whether a run may use that provider (cloud.provider_open). The keys box
    gets every open provider's row and a locked one's only while a key of it is saved (its Remove: never lock the way out); the
    card (open_only) gets the open providers' rows only - a Vast.ai key alone is no key while Vast.ai is locked"""
    rows = [dict(k, open=C.provider_open(k["provider"])) for k in CK.keys()]
    return [k for k in rows if k["open"] or (k["set"] and not open_only)]


def _offer_view(o):
    """what the card needs of an offer - plain numbers and names, never a key. A box without a graphics card (LOCKED: only a
    tester's quote has one - studio/cloud.py cpu_open) adds kind "cpu" + its price_source: the card shows it as an "or" line and its
    confirm box says it encodes on the processor (and when its price is a ceiling)"""
    keys = ("id", "provider", "gpu", "vcpu", "ram_gb", "usd_h", "min", "usd", "cap_min", "cap_usd", "worst_usd", "up_gb", "down_gb",
            "up_min", "up_mbps", "up_measured", "jobs", "workers", "box_vcpu")
    v = {k: o.get(k) for k in keys}
    if C.CP.offer_kind(o) == "cpu":
        v.update(kind="cpu", price_source=o.get("price_source"))
    elif C.CP.offer_class(o) == "wide":              # (the 16+ vCPU "or" line - video-time item 11: never the main button)
        v.update(wide=True)
    return v


def _sweep_soon():
    if time.time() - _SWEEP["at"] < 300 or not (CK.any_set() or os.environ.get("RONA_CLOUD_FAKE") == "1"):
        return
    _SWEEP["at"] = time.time()

    def go():
        try:
            C.sweep(quiet=True)
        except Exception:                            # noqa: BLE001 - the sweep never breaks the page
            pass
    threading.Thread(target=go, daemon=True).start()


def _check(slug, fresh=False):
    with _LOCK:
        hit = _Q.get(slug)
    if hit and not fresh and time.time() - hit[0] < 60:
        return hit[1]
    try:
        ok, why, facts = C.readiness(slug)
    except Exception as e:                           # noqa: BLE001 - never break the page
        ok, why, facts = False, [f"could not check the edit ({str(e)[:100]})"], {}
    # need_key: ready in every way but the member's own key - the card then shows its "add a key" line + button (POST still refuses:
    # ready stays false, the run's own readiness is unchanged)
    ans = {"ready": ok, "why": why, "seconds": facts.get("seconds"), "need_key": (not ok) and list(why) == [C.NO_KEY_WHY],
           "edit_ready": bool(facts.get("edit_ok"))}    # (2026-11-19, bug mwn1ggm8: not ready + edit_ready = the card's why lines)
    keyset = CK.any_set() or os.environ.get("RONA_CLOUD_FAKE") == "1"
    if ok and keyset:
        try:
            q = C.quote(slug)
            ans["quote"] = {"offers": [_offer_view(o) for o in q.get("offers") or []], "pick": q.get("pick"),
                            "local_min": q.get("local_min"), "parts": q.get("parts"), "errors": q.get("errors") or []}
        except Exception as e:                       # noqa: BLE001
            ans["quote"] = {"offers": [], "errors": [CK.scrub(str(e))[:200]]}
    with _LOCK:
        _Q[slug] = (time.time(), ans)
    return ans


@bp.get("/api/cloud")
def cloud_get():
    slug = _slug()
    if not slug:
        return jsonify(state="error", error="That request is not in your projects folder any more - refresh the page."), 400
    _sweep_soon()
    st = C.state(slug)
    busy = st.get("state") in C.BUSY_STATES
    if st.get("orphan") or st.get("state") == "box_left":
        # Delete it now: is that box still there? asked in the background (read-only, once a minute) - the next poll drops the
        # button and "its box deletes itself by HH:MM" for a box that deleted itself (the sweep only sees the boxes still listed)
        C.check_gone_soon(slug)
    if not C.unlocked():                             # the run's state (a tester's box can still be stopped) - never a quote
        out = {"state": st, "locked": True, "ready": False, "why": [C.LOCKED_MSG]}
        if not busy and not request.args.get("state"):
            out["edit_ready"] = _edit_ready(slug)
        return jsonify(out)
    out = {"state": st, "keys": _key_rows(open_only=True), "fake": os.environ.get("RONA_CLOUD_FAKE") == "1", "locked": False}
    if not busy and not request.args.get("state"):   # (&state=1: a finished video's card - the run's state only, never a quote)
        out.update(_check(slug))
    return jsonify(out)


@bp.post("/api/cloud")
def cloud_start():
    _from_page()
    if not C.unlocked():
        return _locked()
    d, err = _body()
    if err:
        return err
    slug = _slug(d)
    if not slug:
        return jsonify(state="error", error="That request is not in your projects folder any more - refresh the page."), 400
    st = C.state(slug)
    if st.get("state") in C.BUSY_STATES:
        return jsonify(state=st)
    ans = _check(slug, fresh=True)
    if not ans.get("ready"):
        return jsonify(state={"state": "error", "error": "Not possible yet: " + "; ".join(ans.get("why") or [])})
    q = ans.get("quote") or {}
    offer = next((o for o in q.get("offers") or [] if o["id"] == d.get("offer")), None)
    try:
        shown = float(d.get("usd_h") or 0)
    except (TypeError, ValueError):
        shown = 0.0
    if not offer or not shown or float(offer["usd_h"]) > shown * C.PRICE_SLACK:
        return jsonify(state={"state": "requote"}, quote=q)        # the price moved: the page asks the member again
    os.makedirs(C.P(slug, "out", "cloud"), exist_ok=True)
    # the price the member said yes to: the run's +10 % is counted from THIS (Run.offers_to_try), not from this click's fresh
    # re-quote (accepted above up to +10 % already) - two slacks stacked to +21 %. The same for the "never more than" the confirm box
    # showed (worst_usd): the run's ceiling is that figure, never the re-quote's higher one (review 2026-11-14: the box said $0.64,
    # the run held $0.69). A page without it (loaded before this update): the re-quote's figure scaled back to the price shown
    try:
        shown_worst = float(d.get("worst_usd") or 0)
    except (TypeError, ValueError):
        shown_worst = 0.0
    fresh_worst, fresh_h = float(offer.get("worst_usd") or 0), float(offer["usd_h"])
    if not (shown_worst > 0 and math.isfinite(shown_worst)):          # (also NaN / infinity / a negative number)
        shown_worst = math.floor(fresh_worst * min(1.0, shown / fresh_h) * 100 + 1e-6) / 100 if fresh_h > 0 else fresh_worst
    worst = min(shown_worst, fresh_worst) if fresh_worst > 0 else shown_worst
    qf = C._j(C.quote_path(slug), {}) or {}
    qf["confirmed"] = {"id": offer["id"], "usd_h": shown, "worst_usd": worst}
    C._put(C.quote_path(slug), qf)
    # an old run's Stop must not stop this new one; a Stop clicked from here on is kept (Run.go keeps a stop file newer than t_page,
    # also one written while the run's python is still starting)
    try:
        os.remove(C.stop_path(slug))
    except OSError:
        pass
    t_page = time.time()
    # the card says "starting" BEFORE the process exists (a run that is refused at once then overwrites it with its own reason -
    # written after the Popen, this line could hide that reason); the pid is added right after, only while nothing newer was written
    # (kind: a box without a graphics card - LOCKED, a tester's quote only - gets the card's own titles, never "a rented GPU")
    C.set_state(slug, state="building", pct=1, detail="starting", pid=None, error=None, gpu=offer["gpu"], provider=offer["provider"],
                usd_h=offer["usd_h"], est_usd=offer["usd"], cap_usd=worst, usd=0, orphan=False, refused=False, lost_parts=0,
                kind=C.CP.offer_kind(offer))
    log = open(C.P(slug, "out", "cloud", "cloud.log"), "a", encoding="utf-8")
    kw = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {"start_new_session": True}
    # run_env: child_env + a key that lives ONLY in the environment (held by this server's hold_environ - child_env alone started
    # a run with no key that refused); the run's own import holds it again before any ssh / ffmpeg child
    env = CK.run_env(dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", RONA_CLOUD_PAGE_T0=repr(t_page)))
    env.pop("_RONA_LICENSE_OK", None)                 # the run checks the licence itself (never "OK" from the studio's start)
    try:
        p = subprocess.Popen([sys.executable, "-u", "-m", "studio.cloud", slug, "run", "--yes", "--offer", offer["id"], "--finish"],
                             cwd=C.ROOT, stdout=log, stderr=subprocess.STDOUT, env=env, stdin=subprocess.DEVNULL, **kw)
    except OSError as e:
        C.set_state(slug, state="error", pid=None, error=f"Could not start the cloud render ({e.strerror or e}) - nothing was rented.")
        return jsonify(state=C.state(slug))
    finally:
        log.close()
    cur = C._j(C.state_path(slug), {}) or {}
    if cur.get("state") == "building" and not cur.get("pid") and cur.get("detail") == "starting":
        C.set_state(slug, pid=p.pid)                 # (the venv launcher's pid on Windows: alive exactly as long as the run)
    with _LOCK:
        _Q.pop(slug, None)
    return jsonify(state=C.state(slug))


@bp.post("/api/cloud/stop")
def cloud_stop():
    _from_page()
    d, err = _body()
    if err:
        return err
    slug = _slug(d)
    if not slug:
        return jsonify(error="bad"), 400
    threading.Thread(target=C.stop, args=(slug,), daemon=True).start()
    return jsonify(ok=True, state={"state": "deleting", "detail": "deleting the rented box"})


@bp.get("/api/cloudkeys")
def keys_get():
    _sweep_soon()                                    # the home page asks on every load: left-over boxes are swept with no card open
    if not C.unlocked():                             # (locked or not: the sweep above)
        return jsonify(keys=[], locked=True)
    return jsonify(keys=_key_rows(), locked=False)


# ... and once when the studio starts (the sweep's "at studio start"): a box left by a finished video's run is cleaned even when no
# unrendered video's card is ever opened
bp.record_once(lambda s: _sweep_soon())


@bp.post("/api/cloudkeys")
def keys_post():
    _from_page()
    if not C.unlocked():                             # no paid key is asked for before the feature works (save AND remove)
        return _locked()
    d, err = _body()
    if err:
        return err
    if "remove" in d:                                # (a locked provider's key too: never lock the way out)
        try:
            CK.clear(str(d.get("remove") or ""))
        except CK.KeyRefused as e:
            return jsonify(keys=_key_rows(), error=e.code), 400
        _setup_forget()
        return jsonify(keys=_key_rows(), removed=d.get("remove"))
    prov = str(d.get("provider") or "")
    if prov in CK.NAMES and not C.provider_open(prov):
        # Vast.ai until its own real test: no key of it is asked for or saved (the keys box offers RunPod only - a page loaded
        # before this update may still send one)
        return jsonify(keys=_key_rows(), error="closed"), 400
    try:
        mask = CK.save(prov, str(d.get("key") or ""))
    except CK.KeyRefused as e:
        return jsonify(keys=_key_rows(), error=e.code), 400
    check, why = "ok", ""
    try:                                             # one read-only call: does the provider accept the key?
        from studio import cloudprov as CP
        CP.get_provider(prov).check()
    except Exception as e:                           # noqa: BLE001
        from studio import cloudprov as CP
        check = "refused" if isinstance(e, CP.BadKey) else "error"
        why = CK.scrub(str(e))[:160]
    _setup_forget()
    return jsonify(keys=_key_rows(), saved=prov, mask=mask, check=check, why=why)


@bp.get("/api/cloudsetup")
def setup_get():
    """the setup guide's state (studio/cloudsetup.py) - locked: {locked: true}, no key read, no provider call"""
    _from_page()
    if not C.unlocked():
        return jsonify(locked=True)
    from studio import cloudsetup as CS
    prov = request.args.get("provider") or "runpod"
    if prov not in CK.NAMES:
        return jsonify(error="provider"), 400
    with _LOCK:
        hit, gen = _S.get(prov), _SGEN[0]
    if hit and not request.args.get("fresh") and time.time() - hit[0] < 30:
        return jsonify(hit[1])
    try:
        st = CS.setup_state(prov)                    # (outside the lock: a key check + a balance read, each up to 30 s)
    except Exception as e:                           # noqa: BLE001 - plain words, never a stack trace
        return jsonify(locked=False, provider=prov, steps=[], next=None, code="error",
                       say=CK.scrub(f"could not check the setup right now ({type(e).__name__})")), 200
    if st.get("locked"):
        return jsonify(locked=True)
    with _LOCK:
        if _SGEN[0] == gen and st.get("code") not in CS.BLIP:   # a key saved / removed meanwhile: maybe the old key's answer; a
            _S[prov] = (time.time(), st)                           # failed read (rate / offline / error): the next GET asks again
    return jsonify(st)
