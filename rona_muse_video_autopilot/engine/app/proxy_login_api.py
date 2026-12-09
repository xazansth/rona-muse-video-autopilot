# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Download proxies -> a proxy's own YouTube login, added by the MEMBER on the page (studio/netproxy.py attach_cookies).

Why (2026-10-31): a member's Claude did not attach a spare account's login to his proxies itself (it sees a proxy with its own
YouTube account as a way past YouTube's robot check and left that step to him: "you can do it in the studio"), but the page's guide
only said "Give it to Claude" - he was stuck with two working proxies and no login on either. Now the member drops the cookies file
on the proxy right here: it never goes through a chat, and no Claude is needed for it.

  POST /api/proxy/login   form: lane (the proxy's number) + key (its id from GET /api/proxy: the numbers can move - a proxy removed,
                          the home internet added as lane 1 - so a page loaded before never hits another proxy: 409 + the list again)
                          + file (the youtube.com cookies.txt exported THROUGH that proxy), or + off=1 -> that proxy's login removed
       -> the same answer as GET /api/proxy (the lanes, masked, and which have their own login), or {error} in plain words

Only from the studio page: an Origin other than this PC is refused and the X-Studio header is required (a form on another website can
send neither). At most 512 KB (a cookies file is a few KB). The file is checked - a YouTube login in it, never the home cookies.txt -
and copied to .lanes/ (git-ignored) by attach_cookies; the upload itself sits in .lanes/ for that moment only and is removed right
after, whatever happens. Its content never goes into an answer or a log."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os
import secrets

from flask import Blueprint, abort, jsonify, request

bp = Blueprint("proxy_login", __name__)
MAX_FILE = 512 * 1024


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


@bp.post("/api/proxy/login")
def proxy_login():
    _from_page()
    from studio import netproxy as NP
    if (request.content_length or 0) > MAX_FILE + 64 * 1024:              # before the form is read
        return jsonify(error="That file is too big for a cookies file - export the youtube.com cookies only (Get cookies.txt LOCALLY)."), 413
    lane, key = (request.form.get("lane") or "").strip(), (request.form.get("key") or "").strip()
    if not lane.isdigit() or not key:
        return jsonify(error="Pick the proxy first."), 400
    ln = next((l for l in NP.lanes(every=True) if str(l["n"]) == lane), None)
    if not ln or ln.get("id") != key:                                     # the numbers moved since the page loaded (a proxy removed,
        return jsonify({**NP.status(), **NP.lanes_status(),               # the home internet added as lane 1): never the wrong proxy
                        "error": "Your proxies changed since this page was loaded - pick the proxy again (the list is up to date now)."}), 409
    tmp = None
    try:
        if request.form.get("off") == "1":
            NP.attach_cookies(lane, "off")
        else:
            f = request.files.get("file")
            if not f or not f.filename:
                return jsonify(error="Drop the cookies file of this proxy's spare account (the .txt file Get cookies.txt LOCALLY saved)."), 400
            data = f.read(MAX_FILE + 1)
            if len(data) > MAX_FILE:
                return jsonify(error="That file is too big for a cookies file - export the youtube.com cookies only (Get cookies.txt LOCALLY)."), 413
            os.makedirs(NP.LANE_DIR, exist_ok=True)
            tmp = os.path.join(NP.LANE_DIR, f"upload_{secrets.token_hex(8)}.txt")
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fh:   # a login: owner only
                fh.write(data)
            NP.attach_cookies(lane, tmp)
    except ValueError as e:                                               # plain words from attach_cookies (no file content in them)
        return jsonify(error=str(e)), 400
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
    return jsonify({**NP.status(), **NP.lanes_status()})
