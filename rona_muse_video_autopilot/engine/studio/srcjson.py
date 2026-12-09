# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""sources.json written by several programs at once without losing a shot (the assembly line, studio/assembly.py).

Before 2026-11-02 one fetch owned sources.json: it rewrote the whole file from memory, so every other writer (review fill, the
cards of a finished part) had to wait for the fetch to end. Now a write is a MERGE under a short OS lock: the writer reads the
file as it is on disk, puts in only the shots IT changed, and swaps the file in atomically. Two writers never lose each other's
shots, and a reader never sees half a file.

  merge(path, changed, order=None, drop=(), keep=False)
                                              -> the merged dict on disk now (changed = {sid: entry}; order = shot ids in plan order);
                                                 keep = a swap Windows keeps refusing leaves the merged file in tmp_path(path)
  read(path)                                  -> the dict on disk ({} when missing / broken)
  tmp_path(path)                              -> this process's temp file for path (<path>.<pid>.m.tmp)
  give_own(root, reg, plays, keep=(), changed=None)
                                              -> every OTHER shot that plays a file about to be written / deleted gets its own copy
                                                 first (reg changed in place) - the ids moved
  free_media(reg, sid, ext, avoid=())         -> a media name for shot sid that no entry plays
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, os, shutil, time
from studio.fslock import excl_open

LOCK_STALE = 30          # s: a lock is held for milliseconds - an older one was left by a killed process


@contextlib.contextmanager
def _lock(path, wait=30.0):
    lp, t0 = path + ".lock", time.time()
    while True:
        try:
            fd = excl_open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
            break
        except FileExistsError:     # held, also Windows' delete-pending lock file (excl_open). A PermissionError with no file there
            # (a folder that refuses it) is raised - taken for busy, it waited forever: wait= sat behind a getmtime of no file (2026-11-14)
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(lp) > LOCK_STALE or time.time() - t0 > wait:
                    os.remove(lp); continue
            time.sleep(0.02)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(lp)


def read(path):
    for _ in range(20):                       # (a swap in progress on Windows: try again a moment later)
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            return d if isinstance(d, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            time.sleep(0.05)
    return {}


def tmp_path(path):
    return f"{path}.{os.getpid()}.m.tmp"


def merge(path, changed, order=None, drop=(), tries=10, keep=False):
    """the file on disk + these shots (changed wins for its keys; drop = keys to remove) -> written atomically, returned.
    None = Windows kept refusing the swap (another program had the file open): nothing written, the caller tries again later.
    keep = that refused merge stays in tmp_path(path) instead of being deleted (studio.fetch: a run whose LAST save is refused ends,
    and its finished shots must survive for the next run to take back in - deleting it lost them, while the run's error said they
    waited there: tools/fetch_lanes_selftest R6 since the merge came in, 2026-11-02 -> fixed 2026-11-07). The next merge of this
    process writes the same file again, so a refused save never leaves more than one."""
    with _lock(path):
        cur = read(path)
        cur.update(changed)
        for k in drop:
            cur.pop(k, None)
        if order:
            out = {k: cur[k] for k in order if k in cur}
            out.update((k, v) for k, v in cur.items() if k not in out)
        else:
            out = cur
        tmp = tmp_path(path)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False)
        for i in range(tries):
            try:
                os.replace(tmp, path)
                return out
            except PermissionError:
                time.sleep(0.1)
        if not keep:
            with contextlib.suppress(OSError):
                os.remove(tmp)
        return None


# ------------------------------------------------------------------ every shot plays its OWN media file (2026-11-08: a fill's
# borrower played its lender's media/shot_<lender>.mp4; a later `rushes place` made the lender a still, deleted that file, and the
# borrower's build crashed with FileNotFoundError). studio.review fill / cards, studio.rushes place and studio.gta6 place call
# give_own before they write or delete a shot's media/shot_<id>.* (an older fill's borrowers still share their lender's file)
def free_media(reg, sid, ext, avoid=()):
    """a media name for shot sid that no sources.json entry plays: media/shot_<sid><ext>, else media/shot_<sid>_own<ext>, _own2 ...
    (studio.fetch's redo names its copies the same way)"""
    taken = {e.get("file") for e in reg.values() if isinstance(e, dict)} | set(avoid)
    name, k = f"media/shot_{sid}{ext}", 1
    while name in taken:
        k += 1
        name = f"media/shot_{sid}_own{'' if k == 2 else k - 1}{ext}"
    return name


def give_own(root, reg, plays, keep=(), changed=None):
    """every shot but those in keep whose sources.json entry plays a file plays(file) is true for gets its OWN copy of it first
    (copy2: the same clip with its own time - the one its review judged) under a name no other shot plays -> their ids (reg is
    changed in place, changed collects them). Run before a step writes or deletes a file another shot may play"""
    keep, moved = {str(k) for k in keep}, []
    for sid, e in list(reg.items()):
        f = e.get("file") if isinstance(e, dict) else None
        if not isinstance(f, str) or not f or str(sid) in keep or not plays(f) or not os.path.isfile(os.path.join(root, f)):
            continue
        new = free_media(reg, sid, os.path.splitext(f)[1], avoid={f})
        shutil.copy2(os.path.join(root, f), os.path.join(root, new))
        reg[sid] = dict(e, file=new)
        moved.append(str(sid))
        if changed is not None:
            changed.add(str(sid))
    return moved


def own_copy(root, sid, key, src):
    """another shot's media file `src` (project-relative, "media/shot_12.mp4") copied as shot sid's OWN picture for its template's
    `key` -> the path a template takes ("projects/<slug>/media/shot_<sid>_<key><ext>", repo-relative like every template path): a
    "media:<shot id>" pointed at the other shot's CURRENT file - a later re-cut swapped the picture, a device (no file) crashed
    the build"""
    import re
    ext = os.path.splitext(src)[1] or ".mp4"
    name = f"media/shot_{sid}_{re.sub(r'[^a-z0-9_]+', '', str(key).lower()) or 'pic'}{ext}"
    a, b = os.path.join(root, src), os.path.join(root, name)
    if os.path.abspath(a) != os.path.abspath(b):
        shutil.copy2(a, b)
    try:                                    # a copy of another creator's GTA clip (studio.gta6 place marks its entry "creator": true)
        if any(isinstance(e, dict) and e.get("creator") is True and e.get("file") == src   # is theirs too: noted, so an opt-out
               for e in read(os.path.join(root, "sources.json")).values()):            # takes it out with the clip and the guard
            cp = os.path.join(root, "creator_copies.json")                              # sees it (studio.gtacue creator_copies -
            with _lock(cp):                                                             # 2026-11-12 review: it survived, unseen)
                try:
                    with open(cp, encoding="utf-8") as fh:
                        d = json.load(fh)
                except (OSError, ValueError):
                    d = {}
                d = d if isinstance(d, dict) else {}
                d[name] = {"from": src, "shot": str(sid), "key": str(key)}
                with open(cp + ".tmp", "w", encoding="utf-8") as fh:
                    json.dump(d, fh, indent=1)
                os.replace(cp + ".tmp", cp)
    except OSError:
        pass
    return os.path.join(root, name).replace(os.sep, "/")


def shared_media(reg):
    """the borrowers that still play their lender's own file (an older fill: "reused_from" + the lender's file name) ->
    {lender id: {its file}} - studio.review fill gives them their own copies once"""
    out = {}
    for sid, e in reg.items():
        if not isinstance(e, dict) or e.get("reused_from") is None or not e.get("file"):
            continue
        ln = reg.get(str(e["reused_from"]))
        if isinstance(ln, dict) and ln.get("file") == e["file"]:
            out.setdefault(str(e["reused_from"]), set()).add(e["file"])
    return out
