# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Thumbnail Studio (2026-12-08, the owner: "our own editable project with pngs like photoshop, not crazy, but control over our
thumbnail ... the user writes in a box, add text, circle here"): a simple layered thumbnail editor in its own app window
(http://localhost:8765/thumbapp, app/static/thumbapp.html + thumbapp.js, served by app/thumbapp_api.py). This file = the project's
files, the checks every picture goes through, the CLI Claude edits with, and the window. The ONE renderer is app/thumbrender.py.

  python -m app.thumbapp open [<slug>] [--pane]   the window (Edge / Chrome --app=), on that video's project; --pane: nothing is
                                                  opened, the PANE line is the url for Claude's Browser pane
  python -m app.thumbapp show <slug> [--version vN]            the layers + the open requests of the member's box
  python -m app.thumbapp requests                              every project (video slugs + ~name ones) with OPEN requests: id + text
  python -m app.thumbapp new <slug>                            the project (a video's, or ~name = a standalone one)
  python -m app.thumbapp add-text <slug> "TEXT" [key=value ...]    e.g. color=#ff2222 size=140 x=640 y=120 stroke=10 shadow=1 caps=1
  python -m app.thumbapp add-shape <slug> circle|rect|arrow|line [key=value ...]   e.g. x=400 y=300 w=260 h=260 color=#ff0000 thick=10
  python -m app.thumbapp add-image <slug> <file> [key=value ...]   a PNG / JPEG / WebP; fill=1 = cover the canvas
  python -m app.thumbapp set <slug> <layer> key=value ...      <layer> = its id, its name, a number from `show` or "last"
  python -m app.thumbapp rm <slug> <layer>                     delete a layer
  python -m app.thumbapp render <slug> [--out file] [--version vN]   the same renderer as the page's Export; no --out = the video's
                                                  thumbnail folder (out/thumbnail/studio_<version>.jpg - My videos / Post on YouTube read it)
  python -m app.thumbapp done <slug> <request id> [note]       mark a member's request done
  python -m app.thumbapp request <slug> "text"                 add a request (the page's Ask Claude box does the same)
  Keys of a layer (x, y = centre; canvas 1280x720): image: file flip bright blur | text: text font size color stroke strokeColor
  shadow caps box boxPad | shape: kind color thick fill | all: name x y w h rot opacity hidden locked
Projects: a video's = projects/<slug>/thumbstudio/ (project.json, project_<id>.json for other versions, index.json, requests.json,
assets/); a standalone one (no video; the slug is ~name) = projects/.thumbstudio/<name>/ (git-ignored like all of projects/)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, io, json, os, re, secrets, shutil, sys, threading, time

from app import thumbrender as R

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.environ.get("RONA_THUMBS_PROJECTS") or os.path.join(ROOT, "projects")   # (the self-test's own folder)
SOLO = os.path.join(PROJ, ".thumbstudio")
MAX_UPLOAD = 15 * 1024 * 1024
MAX_LAYERS = 200
MAX_ASSETS = 400
_SLUG = re.compile(r"\w[\w.-]{0,120}\Z", re.A)
_SOLO = re.compile(r"~[\w-]{1,60}\Z", re.A)
_VID = re.compile(r"v\d{1,4}\Z")
_ASSET = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
_LOCK = threading.RLock()
_TL = threading.local()


@contextlib.contextmanager
def locked(pid):
    """every load-modify-save of a project runs inside this: a lock FILE (projects/.../.lock, O_EXCL, a short retry) so the CLI - a
    separate process - and the page never overwrite each other; re-entrant in a thread. A lock older than 20 s is stale"""
    held = _TL.__dict__.setdefault("held", {})
    if held.get(pid):
        held[pid] += 1
        try:
            yield
        finally:
            held[pid] -= 1
        return
    lp = os.path.join(root(pid, create=True), ".lock")
    with _LOCK:
        end = time.time() + 15
        while True:
            try:
                os.close(os.open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - os.path.getmtime(lp) > 20:
                        os.remove(lp)
                        continue
                except OSError:
                    pass
                if time.time() > end:
                    raise Bad("busy", "the project is being changed by another process - try again")
                time.sleep(0.03)
        held[pid] = 1
        try:
            yield
        finally:
            held[pid] = 0
            try:
                os.remove(lp)
            except OSError:
                pass


def enabled():
    """the Thumbnail Studio is OFF for members since 2026-12-08 (Rona: it comes back once it is improved with real assets): HOME's card and the app switcher hide it,
    its page goes back to HOME, its API answers 404 {"error": "off"}, this CLI refuses. RONA_THUMBAPP=1 (the environment or .env)
    turns it on - a builder's test PC"""
    return os.environ.get("RONA_THUMBAPP", "").strip() == "1"


class Bad(Exception):
    """a refused request: .code is a short code the page words with t()"""
    def __init__(self, code, msg="", chars=""):
        super().__init__(msg or code)
        self.code = code
        self.chars = chars


# ------------------------------------------------------------------ where a project lives
def valid_pid(pid):
    return isinstance(pid, str) and bool(_SOLO.fullmatch(pid) or (_SLUG.fullmatch(pid) and ".." not in pid))


def root(pid, create=False):
    """the folder of a project: a video's slug -> projects/<slug>/thumbstudio, ~name -> projects/.thumbstudio/<name>"""
    if not valid_pid(pid):
        raise Bad("project")
    if pid.startswith("~"):
        d = os.path.join(SOLO, pid[1:])
    else:
        if not os.path.isdir(os.path.join(PROJ, pid)):
            raise Bad("novideo")
        d = os.path.join(PROJ, pid, "thumbstudio")
    if not os.path.isdir(d):
        if not create:
            raise Bad("noproject")
        os.makedirs(os.path.join(d, "assets"), exist_ok=True)
    return d


def assets_dir(pid):
    return os.path.join(root(pid), "assets")


def export_path(pid, vid):
    """where Export lands. A video: out/thumbnail/studio_<version>.jpg - the folder studio/thumbnail.py (My videos' Thumbnail area,
    the feed check) and studio/videopost.py (Post on YouTube: the NEWEST .jpg there) read. A standalone project: its own export/"""
    if not valid_pid(pid) or not _VID.fullmatch(str(vid)):
        raise Bad("project")
    if pid.startswith("~"):
        return os.path.join(root(pid), "export", f"{vid}.jpg")
    return os.path.join(PROJ, pid, "out", "thumbnail", f"studio_{vid}.jpg")


def _jread(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _corrupt(p):
    """a file that exists but is not what it should be: a copy is kept as <name>.bad, never silently replaced by an empty project"""
    try:
        shutil.copyfile(p, p + ".bad")
    except OSError:
        pass
    raise Bad("corrupt", f"{os.path.basename(p)} ({os.path.dirname(p)}) is damaged - a copy was kept as {os.path.basename(p)}.bad; "
                         "fix or delete the file, then open the project again")


def _jread_strict(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except ValueError:
        _corrupt(p)
    except OSError:
        return default


def _jwrite(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _vfile(vid):
    return "project.json" if vid == "v1" else f"project_{vid}.json"


# ------------------------------------------------------------------ the project: layers
def blank():
    return {"w": R.W, "h": R.H, "bg": "#101014", "layers": []}


def new_id(prefix="l"):
    return prefix + secrets.token_hex(3)


def default_layer(typ, **kw):
    """a new layer of that type with the studio's defaults; kw overrides"""
    base = {"id": new_id(), "type": typ, "x": R.W / 2, "y": R.H / 2, "rot": 0, "opacity": 1, "hidden": False, "locked": False}
    if typ == "text":
        base.update(name="Text", text="TEXT", font=R.DEFAULT_FONT, size=130, color="#ffffff", stroke=8, strokeColor="#000000",
                    shadow=True, caps=True, box="", boxPad=0.25)
    elif typ == "shape":
        base.update(name="Shape", kind="circle", color="#ff2a2a", thick=10, fill="", w=300, h=300)
    elif typ == "image":
        base.update(name="Picture", file="", w=640, h=360, flip=False, bright=1, blur=0)
    base.update(kw)
    if typ == "text":
        base["w"], base["h"] = (round(v, 1) for v in R.measure_text(base))
    return base


_NUM = {"x": (-5000, 6000), "y": (-5000, 6000), "w": (1, 8000), "h": (1, 8000), "rot": (-3600, 3600), "opacity": (0, 1),
        "size": (4, 600), "stroke": (0, 80), "boxPad": (0, 2), "thick": (1, 200), "bright": (0.2, 2), "blur": (0, 40)}
_BOOL = ("hidden", "locked", "flip", "shadow", "caps")
_COLOR = ("color", "strokeColor")
_OPTCOLOR = ("box", "fill")
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\Z")


def clean_layer(L):
    """a layer from the page / the CLI -> the layer as it is kept (unknown keys dropped, numbers clamped, colours and names checked)"""
    if not isinstance(L, dict) or L.get("type") not in ("image", "text", "shape"):
        raise Bad("layer")
    t = L["type"]
    o = default_layer(t, id=str(L.get("id") or new_id())[:16])
    if not re.fullmatch(r"[\w-]{1,16}", o["id"], re.A):
        o["id"] = new_id()
    for k in o:
        if k in ("id", "type") or k not in L:
            continue
        v = L[k]
        if k in _NUM:
            o[k] = round(R.num(v, o[k], *_NUM[k]), 3)
        elif k in _BOOL:
            o[k] = bool(v)
        elif k in _COLOR:
            o[k] = v if isinstance(v, str) and _HEX.fullmatch(v) else o[k]
        elif k in _OPTCOLOR:
            o[k] = v if isinstance(v, str) and _HEX.fullmatch(v) else ""
        elif k == "name":
            o[k] = str(v)[:60]
        elif k == "text":
            o[k] = str(v)[:500]
        elif k == "font":
            o[k] = v if isinstance(v, str) and v in R.font_names() else R.DEFAULT_FONT
        elif k == "file":
            o[k] = v if isinstance(v, str) and _ASSET.fullmatch(v) else ""
        elif k == "kind":
            o[k] = v if v in ("circle", "rect", "arrow", "line") else "circle"
    if t == "shape":
        o["w"], o["h"] = min(o["w"], 4000), min(o["h"], 4000)
        o["thick"] = max(1, min(o["thick"], min(o["w"], o["h"])))     # (a line thicker than its box is clipped by the renderer)
    if t == "text":
        o["text"] = "\n".join(ln[:R.MAX_LINE] for ln in o["text"].split("\n")[:12])
        o["w"], o["h"] = (round(v, 1) for v in R.measure_text(o))
    return o


def clean_project(d):
    if not isinstance(d, dict):
        raise Bad("project")
    out = blank()
    if isinstance(d.get("bg"), str) and _HEX.fullmatch(d["bg"]):
        out["bg"] = d["bg"]
    seen = set()
    for L in (d.get("layers") or [])[:MAX_LAYERS]:
        c = clean_layer(L)
        while c["id"] in seen:
            c["id"] = new_id()
        seen.add(c["id"])
        out["layers"].append(c)
    return out


# ------------------------------------------------------------------ versions, requests
def index(pid):
    r = root(pid)
    p = os.path.join(r, "index.json")
    ix = _jread_strict(p, None)
    if ix is None:
        ix = {"current": "v1", "versions": [{"id": "v1", "name": "Version 1"}]}
    elif not isinstance(ix, dict) or not isinstance(ix.get("versions"), list) or not ix["versions"]:
        _corrupt(p)
    ix["versions"] = [v for v in ix["versions"] if isinstance(v, dict) and _VID.fullmatch(str(v.get("id")))]
    if not ix["versions"]:
        _corrupt(p)
    if ix.get("current") not in [v["id"] for v in ix["versions"]]:
        ix["current"] = ix["versions"][0]["id"]
    return ix


def ensure(pid):
    """make the project's folder + its first version when they are not there yet -> the folder"""
    with locked(pid):
        r = root(pid, create=True)
        os.makedirs(os.path.join(r, "assets"), exist_ok=True)
        if not os.path.isfile(os.path.join(r, "index.json")):
            _jwrite(os.path.join(r, "index.json"), index(pid))
        if not os.path.isfile(os.path.join(r, "project.json")):
            _jwrite(os.path.join(r, "project.json"), blank())
        return r


def load(pid, vid=None):
    ix = index(pid)
    vid = vid or ix["current"]
    if vid not in [v["id"] for v in ix["versions"]]:
        raise Bad("version")
    p = os.path.join(root(pid), _vfile(vid))
    d = _jread_strict(p, None)
    if d is None:
        return blank(), vid
    if not isinstance(d, dict):
        _corrupt(p)
    return clean_project(d), vid


def save(pid, proj, vid=None, base=None):
    with locked(pid):
        ensure(pid)
        ix = index(pid)
        vid = vid or ix["current"]
        if vid not in [v["id"] for v in ix["versions"]]:
            raise Bad("version")
        if base is not None and int(R.num(base, -1, -1, 1e18)) != pstamp(pid):
            raise Bad("changed")                     # Claude (the CLI) changed the project since the page read it
        c = clean_project(proj)
        vp = os.path.join(root(pid), _vfile(vid))
        if not isinstance(_jread_strict(vp, {}), dict):
            _corrupt(vp)
        _jwrite(vp, c)                              # (a file that exists but does not parse raised corrupt above: never overwritten)
        return c


def set_current(pid, vid):
    with locked(pid):
        ix = index(pid)
        if vid not in [v["id"] for v in ix["versions"]]:
            raise Bad("version")
        ix["current"] = vid
        _jwrite(os.path.join(root(pid), "index.json"), ix)


def dup_version(pid, src=None, name=""):
    with locked(pid):
        ensure(pid)
        ix = index(pid)
        src = src or ix["current"]
        proj, src = load(pid, src)
        if len(ix["versions"]) >= 30:
            raise Bad("toomany")
        n = 1 + max(int(v["id"][1:]) for v in ix["versions"])
        vid = f"v{n}"
        label = (name or "").strip()[:40] or f"Version {n}"
        _jwrite(os.path.join(root(pid), _vfile(vid)), proj)
        ix["versions"].append({"id": vid, "name": label})
        ix["current"] = vid
        _jwrite(os.path.join(root(pid), "index.json"), ix)
        return vid


def add_version(pid, proj, name=""):
    """a NEW version made of the given layers (the page's unsaved edits after a conflict); the current version stays"""
    with locked(pid):
        ensure(pid)
        ix = index(pid)
        if len(ix["versions"]) >= 30:
            raise Bad("toomany")
        n = 1 + max(int(v["id"][1:]) for v in ix["versions"])
        vid = f"v{n}"
        _jwrite(os.path.join(root(pid), _vfile(vid)), clean_project(proj))
        ix["versions"].append({"id": vid, "name": (name or "").strip()[:40] or f"Version {n}"})
        _jwrite(os.path.join(root(pid), "index.json"), ix)
        return vid


def rename_version(pid, vid, name):
    with locked(pid):
        ix = index(pid)
        for v in ix["versions"]:
            if v["id"] == vid:
                v["name"] = (name or "").strip()[:40] or v["name"]
                _jwrite(os.path.join(root(pid), "index.json"), ix)
                return
        raise Bad("version")


def delete_version(pid, vid):
    with locked(pid):
        ix = index(pid)
        if len(ix["versions"]) < 2:
            raise Bad("last")
        if vid not in [v["id"] for v in ix["versions"]]:
            raise Bad("version")
        ix["versions"] = [v for v in ix["versions"] if v["id"] != vid]
        if ix["current"] == vid:
            ix["current"] = ix["versions"][0]["id"]
        for f in (os.path.join(root(pid), _vfile(vid)), export_path(pid, vid)):   # (its exported studio_vN.jpg too: it must not stay the newest)
            try:
                os.remove(f)
            except OSError:
                pass
        _jwrite(os.path.join(root(pid), "index.json"), ix)
        ensure(pid)       # re-make project.json HERE (locked() is re-entrant): the pstamp in the DELETE's answer already counts it


def requests_of(pid):
    p = os.path.join(root(pid), "requests.json")
    try:
        r = _jread_strict(p, [])
    except Bad:
        r = []
    return [q for q in r if isinstance(q, dict)] if isinstance(r, list) else []


def add_request(pid, text, layer=None):
    text = (text or "").strip()
    if not text:
        raise Bad("empty")
    with locked(pid):
        ensure(pid)
        rs = requests_of(pid)
        if sum(1 for q in rs if not q.get("done")) >= 40:
            raise Bad("toomany")
        n = 1 + max([int(m.group(1)) for m in (re.fullmatch(r"r(\d+)", str(q.get("id", ""))) for q in rs) if m] or [0])
        q = {"id": f"r{n}", "text": text[:1000], "at": int(time.time()), "done": False}
        if isinstance(layer, str) and re.fullmatch(r"[\w-]{1,16}", layer, re.A):
            q["layer"] = layer
        rs.append(q)
        _jwrite(os.path.join(root(pid), "requests.json"), rs[-200:])
        return q


def finish_request(pid, rid, note=""):
    with locked(pid):
        rs = requests_of(pid)
        for q in rs:
            if q.get("id") == rid:
                q["done"] = True
                q["done_at"] = int(time.time())
                if note:
                    q["note"] = str(note)[:300]
                _jwrite(os.path.join(root(pid), "requests.json"), rs)
                return q
        raise Bad("request")


def _stamp(pid, only_project=False):
    r = root(pid)
    best = 0
    for f in os.listdir(r):
        if f.endswith(".json") and (not only_project or f == "index.json" or f.startswith("project")):
            try:
                best = max(best, os.stat(os.path.join(r, f)).st_mtime_ns // 1000000)
            except OSError:
                pass
    return best


def stamp(pid):
    """the newest change in any of the project's json files (ms) - the page asks every few seconds and reloads when Claude changed something"""
    return _stamp(pid)


def pstamp(pid):
    """the same for the layers + versions only (not the requests): the page's save sends the one it read; a different one = a conflict"""
    return _stamp(pid, True)


# ------------------------------------------------------------------ pictures: the checks every upload goes through
def sniff(data):
    """the picture's real type by its first bytes -> png | jpg | webp | None (the file name and the browser's type are never trusted)"""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def save_asset(pid, data):
    """bytes -> assets/img_<time>_<random>.<ext> -> {file, w, h}. Refused (Bad): not a PNG / JPEG / WebP by its magic bytes, over
    15 MB, a picture Pillow cannot read, over 12000 px a side. The name is generated here: nothing the client sent reaches a path"""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise Bad("empty")
    if len(data) > MAX_UPLOAD:
        raise Bad("big")
    ext = sniff(bytes(data[:16]))
    if not ext:
        raise Bad("type")
    from PIL import Image
    try:
        with R.bomb_guard():
            im = Image.open(io.BytesIO(data))
            w, h = im.size
            if not (1 <= w <= 12000 and 1 <= h <= 12000) or w * h > R.MAX_PIXELS:
                raise Bad("size")
            im.verify()
            im = Image.open(io.BytesIO(data))
            im.load()
    except Bad:
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise Bad("size")
    except Exception:                                     # noqa: BLE001 - a broken / fake picture
        raise Bad("type")
    try:                                                  # a phone photo's EXIF Orientation: stored upright, so the page and the renderer agree
        if im.getexif().get(0x0112, 1) not in (None, 1):
            from PIL import ImageOps
            im = ImageOps.exif_transpose(im)
            buf = io.BytesIO()
            im.save(buf, {"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}[ext], quality=95)
            data = buf.getvalue()
            w, h = im.size
    except Exception:                                     # noqa: BLE001 - an odd EXIF block: stored as it came
        pass
    with locked(pid):
        a = os.path.join(ensure(pid), "assets")
        if len(os.listdir(a)) >= MAX_ASSETS:
            raise Bad("toomany")
        name = f"img_{int(time.time() * 1000):x}_{secrets.token_hex(2)}.{ext}"
        tmp = os.path.join(a, name + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, os.path.join(a, name))
    return {"file": name, "w": w, "h": h}


def asset_path(pid, name):
    if not isinstance(name, str) or not _ASSET.fullmatch(name) or name.endswith(".tmp"):
        raise Bad("name")
    p = os.path.join(assets_dir(pid), name)
    if not os.path.isfile(p) or os.path.dirname(os.path.realpath(p)) != os.path.realpath(assets_dir(pid)):
        raise Bad("name")
    return p


def pictures(pid):
    """the video's own pictures for the side panel -> [{id, group, name, url}] (id = the path under out/thumbnail/). Groups: reaper =
    `thumbnail make` (reaper/), ai = the AI thumbnails (ai_*.jpg) and the others made / used, frames = a frame of the video,
    plates = the 4 best real pictures `make` kept (reaper/assets/). Standalone projects have none"""
    from urllib.parse import quote
    if not valid_pid(pid) or pid.startswith("~"):
        return []
    base = os.path.join(PROJ, pid, "out", "thumbnail")
    out = []

    def add(group, rel):
        p = os.path.join(base, *rel.split("/"))
        if os.path.isfile(p) and p.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            out.append({"id": rel, "group": group, "name": rel.split("/")[-1],
                        "url": f"/media/{quote(pid)}/out/thumbnail/{quote(rel)}?v={int(os.path.getmtime(p))}"})
    skip = {"candidates.jpg", "sheet.jpg", "winners.jpg", "feed.jpg", "pool.jpg"}
    if os.path.isdir(base):
        for f in sorted(os.listdir(base)):
            if f in skip or f.startswith("studio_"):
                continue
            g = "ai" if f.startswith("ai_") else "frames" if f.startswith("frame") else "reaper" if f.startswith("reaper_") else "ai"
            add(g, f)
        for sub, g in (("reaper", "reaper"), ("reaper/assets", "plates")):
            d = os.path.join(base, *sub.split("/"))
            if os.path.isdir(d):
                for f in sorted(os.listdir(d)):
                    if f not in skip and os.path.isfile(os.path.join(d, f)):
                        add(g, sub + "/" + f)
    return out[:120]


def import_picture(pid, rel):
    """one of pictures()'s ids -> copied into assets/ through the same checks as an upload"""
    if not valid_pid(pid) or pid.startswith("~") or not isinstance(rel, str) or any(s in ("", ".", "..") for s in rel.split("/")) or "\\" in rel or ":" in rel:
        raise Bad("name")
    base = os.path.realpath(os.path.join(PROJ, pid, "out", "thumbnail"))
    p = os.path.realpath(os.path.join(base, *rel.split("/")))
    if os.path.commonpath([base, p]) != base or not os.path.isfile(p) or os.path.getsize(p) > MAX_UPLOAD:
        raise Bad("name")
    with open(p, "rb") as f:
        return save_asset(pid, f.read())


def projects():
    """what the project picker lists -> {videos: [{id, has, mtime}], solos: [{id, mtime}]}: the video projects (newest first, at most
    80) and the standalone ones"""
    vids = []
    try:
        for n in os.listdir(PROJ):
            p = os.path.join(PROJ, n)
            if n.startswith((".", "_")) or not os.path.isdir(p) or not _SLUG.fullmatch(n) or re.search(r"_p\d+\Z", n):
                continue
            has = os.path.isfile(os.path.join(p, "thumbstudio", "project.json"))
            if has or os.path.isdir(os.path.join(p, "out")):
                vids.append({"id": n, "has": has, "mtime": int(os.path.getmtime(p))})
    except OSError:
        pass
    vids.sort(key=lambda v: (not v["has"], -v["mtime"]))
    solos = []
    if os.path.isdir(SOLO):
        for n in sorted(os.listdir(SOLO)):
            if re.fullmatch(r"[\w-]{1,60}", n, re.A) and os.path.isdir(os.path.join(SOLO, n)):
                solos.append({"id": "~" + n, "mtime": int(os.path.getmtime(os.path.join(SOLO, n)))})
    return {"videos": vids[:80], "solos": solos}


def export_version(pid, vid=None):
    """the page's Export and the CLI's render: the same Pillow render -> the file where the video's thumbnail is read"""
    if True:
        proj, vid = load(pid, vid)
        out = export_path(pid, vid)
        try:
            res = R.export(proj, assets_dir(pid), out)
        except R.ExportTooBig:
            raise Bad("big")
        except R.Glyphs as e:
            raise Bad("glyphs", f"the font cannot draw: {e.chars}", e.chars)
        res["version"] = vid
        return res


# ------------------------------------------------------------------ the CLI (Claude edits the project with it)
def _typed(layer, k, v):
    cur = layer.get(k)
    if isinstance(cur, bool) or k in _BOOL:
        return str(v).strip().lower() in ("1", "true", "yes", "on")
    if k in _NUM:
        return float(v)
    if k == "text":
        return str(v).replace("\\n", "\n")
    return v


def _kv(layer, pairs):
    for a in pairs:
        if "=" not in a:
            raise Bad("kv", f"{a!r}: key=value expected")
        k, v = a.split("=", 1)
        if k not in layer and k not in _NUM and k not in ("fill",):
            raise Bad("key", f"unknown key {k!r}")
        if k in _COLOR or k in _OPTCOLOR:
            if not (_HEX.fullmatch(v) or (v == "" and k in _OPTCOLOR)):
                raise Bad("kv", f"{k}: a colour like #ff0000 (or #f00) expected, not {v!r}" + (" - or an empty value for none" if k in _OPTCOLOR else ""))
        elif k == "font" and v not in R.font_names():
            raise Bad("kv", f"font: unknown font {v!r}. Valid names: {', '.join(R.font_names())}")
        elif k == "kind" and v not in ("circle", "rect", "arrow", "line"):
            raise Bad("kv", f"kind: circle, rect, arrow or line expected, not {v!r}")
        try:
            layer[k] = _typed(layer, k, v)
        except ValueError:
            raise Bad("kv", f"{k}: a number expected, not {v!r}")


def find_layer(proj, ref):
    L = proj["layers"]
    if ref == "last" and L:
        return L[-1]
    for x in L:
        if x["id"] == ref:
            return x
    for x in L:
        if x.get("name") == ref:
            return x
    if ref.isdigit() and 1 <= int(ref) <= len(L):
        return L[int(ref) - 1]
    raise Bad("layer", f"no layer {ref!r} (`show` lists them)")


def _line(i, L):
    keys = {"image": ("file", "flip", "bright", "blur"), "text": ("text", "font", "size", "color", "stroke", "shadow", "caps", "box"),
            "shape": ("kind", "color", "thick", "fill")}[L["type"]]
    base = f"x={L['x']:g} y={L['y']:g} w={L['w']:g} h={L['h']:g} rot={L['rot']:g} opacity={L['opacity']:g}"
    flags = (" HIDDEN" if L.get("hidden") else "") + (" LOCKED" if L.get("locked") else "")
    return f"  {i:>2}. {L['id']}  {L['type']:<5} {L.get('name', '')!r}{flags}\n      {base}\n      " + " ".join(f"{k}={L.get(k)!r}" for k in keys)


def show(pid, vid=None, say=print):
    proj, vid = load(pid, vid)
    ix = index(pid)
    say(f"PROJECT {pid}   version {vid} ({', '.join(v['id'] + ' ' + v['name'] for v in ix['versions'])})   canvas {proj['w']}x{proj['h']} bg {proj['bg']}")
    say(f"folder  {root(pid)}")
    say(f"layers (bottom first; 1280x720, x / y = the centre):" if proj["layers"] else "layers: none yet")
    for i, L in enumerate(proj["layers"], 1):
        say(_line(i, L))
    try:
        say("pictures in assets/: " + (", ".join(sorted(os.listdir(assets_dir(pid)))) or "none"))
    except OSError:
        pass
    op = [q for q in requests_of(pid) if not q.get("done")]
    say(f"OPEN REQUESTS: {len(op)}" if op else "open requests: none")
    for q in op:
        say(f"  {q['id']}: {q['text']}" + (f"   (layer {q['layer']})" if q.get("layer") else ""))
    if op:
        say("Do each one with add-text / add-shape / add-image / set, LOOK at the render, then `done <slug> <id>`.")


def _push(pid, vid, layer, say):
    proj, vid = load(pid, vid)
    proj["layers"].append(layer)
    c = save(pid, proj, vid)
    say(f"ADDED {c['layers'][-1]['id']} ({layer['type']})  - {len(c['layers'])} layers")


def _opts(a):
    v = None
    if "--version" in a:
        i = a.index("--version")
        v = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
    out = None
    if "--out" in a:
        i = a.index("--out")
        out = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
    return v, out


def open_requests(say=print):
    """`requests`: every project (videos and ~name ones) with OPEN requests -> each request's id + text"""
    ps = projects()
    n = 0
    for pid in [v["id"] for v in ps["videos"] if v["has"]] + [s["id"] for s in ps["solos"]]:
        try:
            op = [q for q in requests_of(pid) if not q.get("done")]
        except Bad:
            continue
        if op:
            n += 1
            say(f"{pid}: {len(op)} open")
            for q in op:
                say(f"  {q.get('id')}: {' '.join(str(q.get('text') or '').split())[:200]}")
    if not n:
        say("no open requests")
    return 0


def cli(a, say=print):
    if a and a[0] == "requests":
        return open_requests(say)
    cmd, a = a[0], list(a[1:])
    vid, out = _opts(a)
    if not a:
        raise Bad("usage", f"{cmd} needs a project slug")
    pid, rest = a[0], a[1:]
    if cmd not in ("show", "render"):
        with locked(pid):                                  # (the page, another CLI: one load-modify-save at a time)
            return _cli(cmd, pid, rest, vid, out, say)
    return _cli(cmd, pid, rest, vid, out, say)


def _cli(cmd, pid, rest, vid, out, say):
    if cmd == "new":
        ensure(pid)
        say(f"project ready: {root(pid)}")
    elif cmd == "show":
        show(pid, vid, say)
    elif cmd == "add-text":
        if not rest:
            raise Bad("usage", "add-text <slug> \"TEXT\" [key=value ...]")
        ensure(pid)
        L = default_layer("text", text=rest[0].replace("\\n", "\n"))
        _kv(L, rest[1:])
        _push(pid, vid, clean_layer(L), say)
    elif cmd == "add-shape":
        if not rest or rest[0] not in ("circle", "rect", "arrow", "line"):
            raise Bad("usage", "add-shape <slug> circle|rect|arrow|line [key=value ...]")
        ensure(pid)
        kind = rest[0]
        dim = {"circle": dict(w=300, h=300), "rect": dict(w=400, h=240), "arrow": dict(w=320, h=90, thick=22), "line": dict(w=400, h=20)}[kind]
        L = default_layer("shape", kind=kind, name=kind.capitalize(), **dim)
        _kv(L, rest[1:])
        _push(pid, vid, clean_layer(L), say)
    elif cmd == "add-image":
        if not rest:
            raise Bad("usage", "add-image <slug> <file> [key=value ...]")
        ensure(pid)
        try:
            with open(rest[0], "rb") as f:
                data = f.read(MAX_UPLOAD + 1)
        except OSError as e:
            raise Bad("file", f"cannot read {rest[0]}: {e.strerror}")
        s = save_asset(pid, data)
        fill = any(x in ("fill=1", "fill=true") for x in rest[1:])
        w, h = s["w"], s["h"]
        k = max(R.W / w, R.H / h) if fill else min(1.0, R.W / w, R.H / h) if w > R.W or h > R.H else 1.0
        L = default_layer("image", file=s["file"], name=os.path.basename(rest[0])[:40], w=round(w * k), h=round(h * k))
        _kv(L, [x for x in rest[1:] if x not in ("fill=1", "fill=true")])
        _push(pid, vid, clean_layer(L), say)
    elif cmd == "set":
        if len(rest) < 2:
            raise Bad("usage", "set <slug> <layer> key=value ...")
        proj, vid = load(pid, vid)
        L = find_layer(proj, rest[0])
        _kv(L, rest[1:])
        save(pid, proj, vid)
        say(f"SET {L['id']}")
    elif cmd == "rm":
        proj, vid = load(pid, vid)
        L = find_layer(proj, rest[0] if rest else "")
        proj["layers"].remove(L)
        save(pid, proj, vid)
        say(f"REMOVED {L['id']}")
    elif cmd == "render":
        proj, vid = load(pid, vid)
        if out:
            try:
                res = R.export(proj, assets_dir(pid), out)
            except R.ExportTooBig:
                raise Bad("big", "the picture stays over 2 MB even at 1024 px")
            except R.Glyphs as e:
                raise Bad("glyphs", f"the font cannot draw: {e.chars} - change those characters", e.chars)
        else:
            res = export_version(pid, vid)
        say(f"RENDERED {res['path']}  {res['w']}x{res['h']}  {res['bytes'] // 1024} KB (quality {res['q']})  - LOOK at it before you say it is done")
    elif cmd == "done":
        if not rest:
            raise Bad("usage", "done <slug> <request id> [note]")
        finish_request(pid, rest[0], " ".join(rest[1:]))
        say(f"DONE {rest[0]}")
    elif cmd == "request":
        q = add_request(pid, " ".join(rest))
        say(f"REQUEST {q['id']} saved")
    else:
        raise Bad("usage", f"no verb {cmd}")
    return 0


# ------------------------------------------------------------------ the window
def window_url(pid=None, port=8765):
    from urllib.parse import quote
    return f"http://localhost:{port}/thumbapp" + (f"#{quote(pid)}" if pid else "")


def window_here(pid=None, port=8765, browser=None, launch=None):
    """the window opened BY the running studio (POST /api/thumbapp/open) -> True = a window of its own was started"""
    from app import editor as E
    b = (browser or E.app_browser)()
    if not b:
        return False
    try:
        (launch or E._launch)(list(b[1]) + [f"--app={window_url(pid, port)}"])
        return True
    except OSError:
        return False


def open_window(pid=None, pane=False, say=print, AO=None, browser=None, launch=None, fallback=None):
    """`open [<slug>] [--pane]` -> the exit code: 0 = open (or the PANE line printed), 1 = the studio did not start, 2 = no such
    project, 4 = the studio is still starting / runs code from before this window (restart it)"""
    from app import editor as E
    if pid is not None:
        try:
            ensure(pid)
        except Bad as e:
            say(f"no project {pid} ({e.code}) - nothing was opened")
            return 2
    if AO is None:
        from app import open as AO                    # noqa: N811
    port = AO.PORT
    if not AO.running():
        st = AO.start()
        if st == AO.WAITING:
            say(AO._still(port))
            return 4
        if not st:
            say("studio did not start - the reason is in studio_server.log.")
            return 1
    code, _ans = AO._http("/thumbapp")
    if code == 404:
        say("The studio runs code from before the Thumbnail Studio - restart it, then run this again: python -m app.open --restart --pane")
        return 4
    url = window_url(pid, port)
    if pane:
        say(f"PANE: {url}")
        return 0
    return E._own_window(url, "Thumbnail Studio", "; its menu offers Install", say, browser or E.app_browser, launch or E._launch, fallback)


def main(a):
    cmd = a[0] if a else ""
    if cmd in ("", "help", "-h", "--help"):
        print(__doc__)
        return 0
    if not enabled():
        print("the Thumbnail Studio is off for now - it comes back once it is improved with real assets "
              "(a builder's test PC: RONA_THUMBAPP=1)")
        return 2
    if cmd == "open":
        port_val = a[a.index("--port") + 1] if "--port" in a and a.index("--port") + 1 < len(a) else None
        args = [x for x in a[1:] if not x.startswith("--") and x != port_val]
        return open_window(args[0] if args else None, pane="--pane" in a)
    try:
        return cli(a)
    except Bad as e:
        print(f"ERROR {e.code}: {e}")
        return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
