# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER - members' own styles, rebuilt by Claude from a reference video they upload in the app.

Each style lives in user_styles/<id>/ (git-ignored, never pushed, survives `git pull`):
  request.json   Rona Studio request: name, niche, notes, reference files, status / stage / pct / detail (shown on the page)
  ref/           the uploaded reference video(s) (+ optional voice-over audio)
  research/      contact sheets, motion sequences, BREAKDOWN.md (Claude's analysis)
  theme.py       the rebuilt style: THEME dict, template functions named <id>_<what>, TEMPLATES list, STYLE dict, demo()
  preview.mp4 / poster.jpg   the style's preview reel (720p, muted)

studio.motion imports this module last: every user_styles/<id>/theme.py is loaded, its THEME is registered as THEMES[<id>] and its
TEMPLATES functions become studio.motion attributes (so plans can use {"template": {"type": "<id>_<what>", ...}}).
studio.styles lists every style whose theme.py has a STYLE dict and a preview.

library/style_pack/<id>/ (shipped in git) holds the built-in Reaper-built styles (same files, request.json has "pack": true).
Every file is looked up in user_styles/<id>/ first, then in the pack, so a member's own style with the same id always wins.

request.json "format": absent = a long-form catalog style (THEME / TEMPLATES / STYLE); "short" = a clipper style for the Podcast Reaper
(theme.py CLIP, studio/clipstyles.py); "headcast" = a Head Cast Studio style (theme.py HEADCAST = a studio/headcast_styles.py preset dict,
"headcast": {"aspect"} kept beside it); "stickman" = a cloned Stickman Studio look (theme.json STICKMAN); "shortstyle" = a saved Shorts
Studio format (shortstyle.json + STYLE.md, "shortstyle": {engine, seconds, ...} beside it; app/short_saved.py) - none of those ever show
in the Style catalog. A request made from a LINK (the page's train cards,
slider at 1) starts as status "downloading": download_ref() fetches the video into ref/ref.mp4 (studio/linkdl.py), then "waiting".
On a FINISHED (ready) style download_ref keeps what it was in request.json "undo" (status, url, files + a fingerprint of theme.py /
research / the preview) and its own ref/ref.mp4 in ref/ref_before_download.mp4: `python -m app.reaper done <id>` puts it back (undo()).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import errno, importlib.util, json, os, re, sys, time
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)
from studio import jsonio as JIO     # noqa: E402  (request.json: a download thread rewrites it while the page polls it)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("RONA_USER_STYLES") or os.path.join(ROOT, "user_styles")   # RONA_USER_STYLES: a selftest's own folder (its spawned
#                                                                                   Channel Analyzer runner reads the same one)
PACK = os.path.join(ROOT, "library", "style_pack")
_LOADED = {}


def _reserved():
    """ids a member's style must never take: the built-in Head Cast presets + their aliases, the clip styles, clipper1 ... clipper99"""
    out = {"reference", "style"} | {f"clipper{i}" for i in range(1, 100)}
    try:
        from studio import headcast_styles as HS
        out |= set(HS.PRESETS) | set(HS.ALIASES)
    except Exception:
        pass
    try:
        from studio import clipstyles as CS
        out |= set(CS.STYLES) | set(CS.LAZY) | set(getattr(CS, "STREAM", {}))     # "Stream Talk" -> stream_talk_mine
    except Exception:
        pass
    return out


def builtin_looks():
    """ids of the studio's own looks a style zip must never install under (review of security report 1, 2026-11-23): every theme
    studio.motion registers itself (BUILTIN_THEMES - the catalog looks, report / auto / caprae, a private house style of this PC)
    + every catalog style's id and theme (studio.styles STYLES: navalpower ...). register() sets M.THEMES[<id>] to the style's own
    THEME, so user_styles/documentary/ replaced the Documentary look of every video (app/server.py style_zip_check)"""
    out = set()
    try:
        from studio import styles as S
        out |= {str(s[k]) for s in S.STYLES for k in ("id", "theme") if s.get(k)}
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from studio import motion as M
        out |= set(getattr(M, "BUILTIN_THEMES", ()))
    except Exception:                                    # noqa: BLE001
        pass
    return out


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:28] or "style"
    if s[0].isdigit():
        s = "s_" + s
    if s in _reserved() or s == "reaper":                # "Hormozi" / "Pop" / "Clipper 4": the built-in style would win the lookup
        #                                                  ("Reaper": its device "scene" would be reaper_scene - the tool's own
        #                                                  scene interpreter, RI phase 3 - so a NEW one takes reaper_mine)
        s = s[:22] + "_mine"
    base, n = s, 2
    while os.path.exists(os.path.join(DIR, s)) or os.path.exists(os.path.join(PACK, s)):
        s = f"{base}_{n}"; n += 1
    return s


def _addon_dirs():
    """installed + approved style add-ons (library/addons/<id>, see studio/addons.py)"""
    try:
        from studio import addons
        return {os.path.basename(d): d for d in addons.installed_dirs("style")}
    except Exception:
        return {}


def path(sid, *p):
    """user_styles/<id>/... if it exists there, else the built-in pack copy, else an installed add-on, else the user_styles path"""
    mine = os.path.join(DIR, sid, *p)
    if p and not os.path.exists(mine):
        if os.path.exists(os.path.join(PACK, sid, *p)):
            return os.path.join(PACK, sid, *p)
        add = _addon_dirs().get(sid)
        if add and os.path.exists(os.path.join(add, *p)):
            return os.path.join(add, *p)
    return mine


def _ids():
    ids = set(_addon_dirs())
    for d in (DIR, PACK):
        if os.path.isdir(d):
            ids |= {x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))}
    return sorted(ids)


def requests(studies=False):
    """every request, newest first. A niche study's folder (studio/nichestudy.py: request.json "niche_study", user_styles/ns_<hash>)
    is never a style and never waiting: it is left out unless studies=True - so the page's list, app.reaper list, the catalog and
    every other reader stay as they were (chananalyze._borrow_windows lists the folders itself and still finds a study's windows)"""
    out = []
    for sid in _ids():
        f = path(sid, "request.json")
        if os.path.exists(f):
            r = JIO.read_json(f, None)                   # (2026-11-17: Windows - a read that meets the download's rewrite is read again:
            if isinstance(r, dict) and (studies or "niche_study" not in r):   # the request no longer vanishes from the list for a poll)
                out.append(r)
    return sorted(out, key=lambda r: -r.get("created", 0))


def read(sid):
    """the request (raises when it is missing or broken, as before). Windows: a read that meets a rewrite is read again (~0.4 s,
    studio.jsonio), one that stays refused raises - never a request rebuilt from nothing"""
    f = path(sid, "request.json")
    r = JIO.read_json(f, _NONE, strict=True)
    if r is _NONE:                                       # missing / broken: the same error as before
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    return r


_NONE = object()


def write(req):
    """request.json written atomically (temp file + os.replace): the page polls it every 3 s while a download rewrites it every 2 s,
    a half-written file made the request vanish from the list for a poll (and a crash mid-write broke it). (2026-11-17) Through
    studio.jsonio: its own temp file per process + thread + call (it was one per process: two threads wrote into one temp file),
    the replace tried again for ~2 s while the page holds the file (it raised after 1 s and left its temp behind)"""
    req["updated"] = time.time()
    f = path(req["id"], "request.json")
    if not os.path.isdir(os.path.dirname(f)):            # (as before: a style folder removed meanwhile is never made again by a write)
        raise FileNotFoundError(errno.ENOENT, "the style's folder is gone", os.path.dirname(f))
    JIO.write_json(f, req)


def new_request(name, niche, notes, files):
    """files: [(filename, bytes | save_fn)] - the reference video(s) and optional audio; save_fn(path) streams an upload to disk
    (a Head Cast reference can be several GB: never read into memory)"""
    sid = slug(name)
    os.makedirs(path(sid, "ref"), exist_ok=True)
    saved = []
    for fn, data in files:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(fn)) or "ref.mp4"
        if callable(data):
            data(path(sid, "ref", safe))
        else:
            open(path(sid, "ref", safe), "wb").write(data)
        saved.append("ref/" + safe)
    req = {"id": sid, "name": name.strip()[:40], "niche": niche.strip()[:80], "notes": notes.strip()[:1500], "files": saved,
           "status": "waiting", "stage": "waiting", "pct": 0, "detail": "Waiting for Claude", "created": time.time()}
    write(req)
    return req


def _dl_lockfile(sid):
    return os.path.join(DIR, sid, ".download.lock")


def download_alive(sid):
    """True while a download of this request's reference runs (its lock belongs to a live process: the page server or a console fetch)"""
    try:
        pid = int(open(_dl_lockfile(sid)).read().strip() or 0)
        from studio.joblock import _alive
        return bool(pid and _alive(pid))
    except Exception:
        return False


def _dl_lock(sid):
    """one download per request (a page thread and `python -m app.reaper fetch <id>` never write the same file); None = one runs"""
    f = _dl_lockfile(sid)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    for _ in range(2):
        try:
            fd = excl_open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd)
            return f
        except FileExistsError:                          # (also Windows' delete-pending lock file: held)
            if download_alive(sid):
                return None
            try:
                os.remove(f)                             # a dead download (the page server was restarted): take it over
            except OSError:
                return None
    return None


def download_ref(sid, url=None):
    """a train card's LINK (slider at 1): the reference video -> ref/ref.mp4 (studio/linkdl.py: <= 1080p, the YouTube lock, disk check);
    request.json shows the progress in "detail", then status "waiting" ("reap my style") or "error" with the reason. url None = the
    request's own "url" (a resumed download: python -m app.reaper fetch <id>, or the page server starting again)"""
    from studio import linkdl
    url = url or read(sid).get("url")
    if not url:
        print(f"{sid}: no link to download (this request was an upload)"); return False
    lk = _dl_lock(sid)
    if not lk:
        print(f"{sid}: a download of this reference is already running - wait for it"); return False
    try:
        return _download_ref(sid, url, linkdl)
    finally:
        try:
            os.remove(lk)
        except OSError:
            pass


UNDO_REF = "ref_before_download.mp4"      # a finished style's own ref/ref.mp4 while a download_ref sits over it (moved, never copied)
UNDO_KEYS = ("status", "stage", "pct", "detail", "url", "source", "files", "dl_pct", "error")


def fingerprint(sid):
    """what a finished style's checks verified, its reference aside: theme.py's bytes + its preview / reel / poster and every file
    under research/ and demo_src/ (name, size, time) -> one hash (a mistaken download_ref changes none of them)"""
    import hashlib
    base, h = os.path.join(DIR, sid), hashlib.sha1()
    tp = os.path.join(base, "theme.py")
    h.update(open(tp, "rb").read() if os.path.isfile(tp) else b"-")
    files = [os.path.join(base, f) for f in ("preview.mp4", "reel.mp4", "poster.jpg")]
    for sub in ("research", "demo_src"):
        for root, _ds, fs in os.walk(os.path.join(base, sub)):
            files += [os.path.join(root, f) for f in fs]
    for p in sorted(files):
        if os.path.isfile(p):
            st = os.stat(p)
            h.update(f"{os.path.relpath(p, base)}|{st.st_size}|{int(st.st_mtime)}\n".encode("utf-8"))
    return h.hexdigest()


def _keep_undo(sid, r):
    """a READY style that download_ref is about to turn into a request again (2026-11-15 review 2: a side reference sent to the wrong
    command took a finished style out of the catalog, and `done` then asked for a whole re-verification under today's rules):
    request.json "undo" keeps what it was (status, detail, url, source, files) + the fingerprint of what was verified, and its own
    ref/ref.mp4 waits in ref/ref_before_download.mp4 - `python -m app.reaper done <id>` puts it all back when nothing else changed"""
    ref, bak = os.path.join(DIR, sid, "ref", "ref.mp4"), os.path.join(DIR, sid, "ref", UNDO_REF)
    kept, had = None, os.path.isfile(ref)
    if had:
        try:
            os.replace(ref, bak); kept = UNDO_REF
        except OSError:                                  # (Windows: a viewer holds it open - a copy then)
            try:
                import shutil
                shutil.copy2(ref, bak); kept = UNDO_REF
            except OSError:
                kept = None
    r["undo"] = {"at": time.time(), "keep": {k: r[k] for k in UNDO_KEYS if k in r}, "fp": fingerprint(sid), "ref": kept, "had_ref": had}


def _ref_op(fn, *paths, name="ref/ref.mp4"):
    """os.replace / os.remove of a style's reference file -> None, or the plain reason it could not run (2026-11-15 review 3: on
    Windows a video player or an Explorer preview holding ref/ref.mp4 open made `done` stop with a PermissionError traceback)"""
    try:
        fn(*paths)
        return None
    except PermissionError:
        return f"{name} is open in another program (a video player, an Explorer preview): close it"
    except OSError as e:
        return f"{name} could not be changed ({e.strerror or e}): close any program that has it open"


def undo(sid):
    """`python -m app.reaper done <id>` after a mistaken download_ref on a FINISHED style -> (True, what it did): nothing but its
    reference changed since it was finished - its own ref/ref.mp4 is back (the side video gone) and its status / url / source / files
    are as they were, so the style is in the catalog again; (False, why): something else changed (its reference is back, the record
    gone: done runs today's checks then), or its own reference cannot come back by itself - another program holds a reference file
    open, or it is gone (the record stays: why says what to do); (None, ""): nothing to undo"""
    r = read(sid)
    u = r.get("undo")
    if not isinstance(u, dict) or r.get("status") == "ready":
        return None, ""
    if download_alive(sid):
        return False, "its download still runs - wait for it, then run done again"
    keep, base = u.get("keep") or {}, os.path.join(DIR, sid, "ref")
    ref, bak = os.path.join(base, "ref.mp4"), os.path.join(base, str(u.get("ref") or UNDO_REF))
    put_back = (f"put its own video back in user_styles/{sid}/ref/ref.mp4 (" + (f"python -m studio.linkdl get {keep['url']} "
                f"user_styles/{sid}/ref/ref.mp4" if keep.get("url") else "the member's own upload") + "), then python -m app.reaper "
                f"done {sid} again")
    again = f", then run python -m app.reaper done {sid} again"   # (a file held open: the record stays, done runs again once closed)
    if keep.get("url") and keep.get("url") == r.get("url") and os.path.isfile(ref):
        if u.get("ref") and os.path.isfile(bak):         # its OWN link downloaded again (app.reaper fetch --force): the new copy stays
            why = _ref_op(os.remove, bak, name=f"ref/{os.path.basename(bak)}")
            if why:
                return False, why + again
    elif u.get("had_ref") and not u.get("ref"):
        return False, f"its own ref/ref.mp4 could not be kept when download_ref ran (another program held it open): {put_back}"
    elif u.get("ref"):                                   # a side link: its video goes, the style's own comes back
        if not os.path.isfile(bak):
            return False, f"its own reference ref/{u['ref']} is no longer there: {put_back}"
        why = _ref_op(os.replace, bak, ref, name=f"ref/ref.mp4 (or ref/{os.path.basename(bak)})")
        if why:
            return False, why + again
    elif os.path.isfile(ref):
        why = _ref_op(os.remove, ref)                    # (the style had no ref/ref.mp4: the side video goes)
        if why:
            return False, why + again
    for k in ("url", "source", "files"):                # (the reference is the style's own again)
        if k in keep:
            r[k] = keep[k]
        else:
            r.pop(k, None)
    r.pop("undo", None)
    if u.get("fp") != fingerprint(sid):
        write(r)
        return False, ("its own reference is back in ref/, but theme.py, research/ or the preview changed after download_ref took it "
                       "out of the catalog")
    for k in UNDO_KEYS:
        if k in keep:
            r[k] = keep[k]
        else:
            r.pop(k, None)
    write(r)
    return True, ("only its reference had been downloaded over - nothing else changed since it was finished: its own reference is "
                  "back in ref/ and the style is back in the catalog as it was")


def _download_ref(sid, url, linkdl):
    os.makedirs(path(sid, "ref"), exist_ok=True)
    r = read(sid)
    if r.get("status") == "ready" and not isinstance(r.get("undo"), dict) and os.path.isdir(os.path.join(DIR, sid)):
        _keep_undo(sid, r)                               # (a FINISHED style: what `done` needs to put it back - review 2)
    if r.get("status") != "downloading":
        r.update(status="downloading", stage="download", detail="Downloading the reference video", url=url); r.pop("error", None); write(r)
    t0 = [0.0]

    def prog(done, total, phase, note=""):
        if phase != "done" and time.time() - t0[0] < 2:
            return
        t0[0] = time.time()
        r = read(sid)
        r["detail"] = {"queue": "Waiting for the YouTube queue (one YouTube download at a time on this PC)", "info": "Reading the video page",
                       "convert": "Converting the video to mp4", "done": "Downloaded"}.get(phase) or (
            f"Downloading the reference video: {done / 1e6:.0f} of ~{total / 1e6:.0f} MB" if total else f"Downloading the reference video: {done / 1e6:.0f} MB")
        r["dl_pct"] = 100 if phase == "done" else (max(1, min(99, int(done * 100 / total))) if total and phase == "download" else r.get("dl_pct", 0))
        write(r)

    try:
        info = linkdl.download(url, path(sid, "ref", "ref.mp4"), progress=prog, max_s=3 * 3600)
    except Exception as e:
        r = read(sid)
        msg = str(e) if isinstance(e, linkdl.LinkError) else f"The download failed: {str(e)[:200]}"
        r.update(status="error", stage="download", detail=msg, error=msg); write(r)
        return False
    r = read(sid)
    files = [f for f in r.get("files") or [] if f != "ref/ref.mp4"]
    r.update(files=["ref/ref.mp4"] + files, status="waiting", stage="waiting", detail="Waiting for Claude - say: reap my style", dl_pct=100,
             source={k: info.get(k) for k in ("title", "uploader", "duration", "url", "site", "mb")})
    r.pop("error", None); write(r)
    return True


def _load(sid):
    f = path(sid, "theme.py")
    if not os.path.exists(f):
        return None
    mt = os.path.getmtime(f)
    if sid in _LOADED and _LOADED[sid][0] == mt:
        return _LOADED[sid][1]
    spec = importlib.util.spec_from_file_location(f"user_style_{sid}", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    _LOADED[sid] = (mt, mod)
    return mod


CATALOG_ATTRS = ("hold_after", "hold_max", "hand_only", "text_params",   # what hf_build / plan_gemini read off a template function
                 "hold_span",                                            # (2026-11-15: gtakit.takes_hold - drawn for a Hold or not)
                 "pic_fill", "pic_scene")                                # (2026-11-15 review: hf_build fills a style's pictures by its
#                                                                          own scene grammar - Parallax Archive's transitions)


def _link_catalog(M, mod):
    """a NICHE MATCH copy of a catalog style (app.reaper seed_theme): every <ID>_<name> template that still calls the catalog's own
    <name> (its body is the seeded `return _m().<name>(...)`, or wraps it) is linked to it - fn._catalog_fn (hf_build.borrow_theme
    puts THAT template's CSS + fonts on the page: a borrowed device of another GTA pack rendered unstyled) - and gets the catalog's
    attributes it does not set itself (CATALOG_ATTRS: without hold_max a wrapped like / subscribe click stayed on through 13 cuts,
    without hand_only the automatic planner could use a hand-plan device). A template rewritten with its own body is left alone."""
    sid = getattr(mod, "ID", None)
    for f0 in getattr(mod, "TEMPLATES", []) or []:
        name = getattr(f0, "__name__", "")
        fn = getattr(M, name, f0)                    # (the function hf_build calls: an older load of the module may hold the name)
        code = getattr(fn, "__code__", None)
        if not sid or not name.startswith(f"{sid}_") or code is None:
            continue
        n = name[len(sid) + 1:]
        target = getattr(M, n, None)
        if not callable(target) or target is fn or "_m" not in code.co_names or n not in code.co_names:
            continue
        fn._catalog_fn = target
        copied = set(getattr(fn, "_catalog_copied", ()))      # (register runs again while the app runs: what we copied is refreshed,
        own = {a for a in getattr(fn, "__dict__", {}) if a in CATALOG_ATTRS and a not in copied}   # what the member set stays)
        for a in CATALOG_ATTRS:
            if a not in own and hasattr(target, a):
                setattr(fn, a, getattr(target, a))
                copied.add(a)
        fn._catalog_copied = tuple(sorted(copied))


def register(M):
    """called at the end of studio.motion: add every user theme + its template functions (a niche copy's templates linked to the
    catalog templates they call: _link_catalog)"""
    mods = []
    for sid in _ids():
        try:
            mod = _load(sid)
        except Exception as e:                       # a broken style must never break the app
            print(f"[user_styles] {sid}: {e}")
            continue
        if not mod or not hasattr(mod, "THEME"):
            continue
        M.THEMES[sid] = mod.THEME
        for fn in getattr(mod, "TEMPLATES", []):
            if not hasattr(M, fn.__name__):
                setattr(M, fn.__name__, fn)
            elif fn.__name__ == "reaper_scene":         # (RI phase 3: the tool's own scenes keep the name - never silently)
                print(f"[user_styles] {sid}: its template 'reaper_scene' has the name of Rona Studio's scenes - the style's own "
                      f"is not used (rename that device)")
        mods.append(mod)
    for mod in mods:                                 # (after every style is registered: a copy may wrap another pack's template)
        try:
            _link_catalog(M, mod)
        except Exception as e:                       # noqa: BLE001 - never breaks the app: the template works unlinked as before
            print(f"[user_styles] {getattr(mod, 'ID', '?')}: catalog link skipped ({e})")


def template_names():
    names = []
    for r in requests():
        try:
            mod = _load(r["id"])
        except Exception:
            continue
        names += [fn.__name__ for fn in getattr(mod, "TEMPLATES", []) if fn.__name__ != "reaper_scene"] if mod else []   # (RI3:
        #   the tool's own scenes' name - a member's old template of that name never passes as theirs, unchecked)
    return names


def entries():
    """catalog entries of finished user styles"""
    out = []
    for r in requests():
        if r.get("status") != "ready" or r.get("hidden"):     # hidden = kept installed (other styles build on it) but not in the catalog
            continue
        if r.get("format") == "headcast" or r.get("headcast"):  # Head Cast Studio styles (HEADCAST) live in that tab, never in the catalog
            continue
        if r.get("format") == "shortstyle" or isinstance(r.get("shortstyle"), dict):   # a saved Shorts Studio format (app/short_saved.py):
            continue                                    # Shorts Studio step 1 only, never the catalog
        if r.get("format") in ("stickman", "doc3d") or isinstance(r.get("stickman"), dict) or isinstance(r.get("doc3d"), dict):
            continue                                    # (2026-11-15 review) a Stickman / 3D Doc look lives in its studio, never the
                                                        # catalog - a look switched from a catalog reap (app.reaper drawn) kept a
                                                        # theme.py and showed up here as a footage style too
        try:
            mod = _load(r["id"])
        except Exception:
            continue
        st = dict(getattr(mod, "STYLE", None) or {})
        if not st:
            continue
        st.update({"id": r["id"], "theme": r["id"], "user": not r.get("pack"), "name": st.get("name") or r["name"],
                   "preview_url": f"/user_styles/{r['id']}/preview.mp4" if os.path.exists(path(r["id"], "preview.mp4")) else None,
                   "poster_url": f"/user_styles/{r['id']}/poster.jpg" if os.path.exists(path(r["id"], "poster.jpg")) else None})
        st.setdefault("preview", ""); st.setdefault("poster", ""); st.setdefault("formats", ["long"]); st.setdefault("example", "")
        st.setdefault("templates", []); st.setdefault("niche", r.get("niche", "")); st.setdefault("tagline", ""); st.setdefault("description", "")
        if isinstance(r.get("anim_builder"), dict) and r["anim_builder"].get("composed"):
            st["composed"] = True                       # (RI 2b) built by Rona Studio from the niche: its card's REAPER · BETA badge
        out.append(st)
    return out
