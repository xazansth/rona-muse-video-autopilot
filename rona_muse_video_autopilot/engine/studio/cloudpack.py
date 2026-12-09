# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Cloud render: what of a built part goes to the rented box, and its signature (studio/cloud.py).

A built part is self-contained: projects/<slug>_pK/hf/ after hf_build + ffmix.hf_premix + vendor.localize holds index.html, media/
(the normalised clips, pictures, backgrounds, burns, stickers, template media), audio/ (the voice slice + every sound effect), fonts/,
gsap-3.14.2-gsap.min.js, rona_premix.wav and the HyperFrames scaffold (hyperframes.json, meta.json, package.json) - every reference
in the page is relative. That folder is exactly what the box renders, so it is what is packed:

  pack(slug, parts)   -> {"parts": {k: {sig, files [(rel, sha256, size)], frames, bytes}}, "unique": {sha: (path, size)}, "bytes"}
  signature(slug, k)  -> (sig, files, frames)
LEFT OUT: render.log / render_gfx.log (a local render's logs), media709/ (Fast export only), work-*, *.tmp, and NEVER a link: the
part's own `media` junction points at the whole project's media (the page never reads it) - the walk never follows a symlink or a
Windows junction (reparse point), so a packer can never upload a whole drive by accident.
REFUSED (PackRefused): a page that still points outside its folder - an http(s) script / link (vendor.localize could not put GSAP
beside it: the box has no internet for the page) or an absolute path (C:\\..., /Users/..., file:).
SIGNATURE: sha256 of the sorted (rel, sha256, size) list + the render flags + the frame count - the same built part always gets
the same signature, so a part already rendered and downloaded is never uploaded, rendered or paid for again. The image / HyperFrames
version is NOT in it (judge graft c: a tool update between an interrupt and the resume must not re-render parts already on disk);
the box adds the image to its OWN cache key. Hashes are cached in projects/<slug>/out/cloud/hashes.json by (path, size, mtime)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re, stat, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
FLAGS = "-q standard --sdr"                      # render_parts._render's own flags (the box adds --workers N and --gpu)
FPS = 30
SKIP_NAMES = {"render.log", "render_gfx.log", "hf_build.log"}
SKIP_DIRS = {"media709", "node_modules", ".cache"}
_BAD = re.compile(r"""(?:\bsrc|\bhref)\s*=\s*["']\s*(?:https?:|file:|//|/(?:Users|home|mnt|tmp|private|Volumes)/|[A-Za-z]:[\\/])"""
                  r"""|url\(\s*["']?\s*(?:https?:|file:|//|/(?:Users|home|mnt|tmp|private|Volumes)/|[A-Za-z]:[\\/])""", re.I)
_LOCK = threading.Lock()


class PackRefused(RuntimeError):
    pass


def P(slug, *a):
    return os.path.join(PROJ, slug, *a)


def hf_dir(slug, k):
    return os.path.join(PROJ, f"{slug}_p{k}", "hf")


def _is_link(entry):
    """a symlink or a Windows junction / any reparse point - never followed, never packed"""
    try:
        if entry.is_symlink():
            return True
        st = entry.stat(follow_symlinks=False)
        return bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    except OSError:
        return True


def walk(hf):
    """[(rel with /, absolute path)] of the files a box needs, sorted - links / junctions never followed"""
    out = []

    def go(d, rel):
        try:
            entries = list(os.scandir(d))
        except OSError:
            return
        for e in entries:
            if _is_link(e):
                continue
            r = f"{rel}{e.name}"
            if e.is_dir(follow_symlinks=False):
                if e.name in SKIP_DIRS or e.name.startswith("work-"):
                    continue
                go(e.path, r + "/")
            elif e.is_file(follow_symlinks=False):
                if e.name in SKIP_NAMES or e.name.endswith((".tmp", ".part", ".lock")) or e.name.startswith("."):
                    continue
                out.append((r, e.path))
    go(hf, "")
    return sorted(out)


def bad_refs(html):
    """the references in a page that point outside its folder (refused: the box cannot reach them)"""
    return sorted({m.group(0)[:90] for m in _BAD.finditer(html or "")})


def frames_of(hf):
    """the part's frame count: its root composition's data-duration (hf_build writes it) x 30, rounded up - what HyperFrames
    renders (ceil(length x fps), studio/premiere.py lf_timemap)"""
    try:
        html = open(os.path.join(hf, "index.html"), encoding="utf-8", errors="replace").read()
    except OSError:
        return 0
    m = re.search(r'id="root"[^>]*?data-duration="([\d.]+)"', html) or re.search(r'data-composition-id="main"[^>]*?data-duration="([\d.]+)"', html)
    return int(math.ceil(float(m.group(1)) * FPS - 1e-6)) if m else 0


def _cache_path(slug):
    return P(slug, "out", "cloud", "hashes.json")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class _Hashes:
    """sha256 per file, cached by (path, size, mtime_ns) - a 400 MB pack is hashed once, not at every resume"""

    def __init__(self, slug):
        self.slug, self.path = slug, _cache_path(slug)
        try:
            self.d = json.load(open(self.path, encoding="utf-8"))
        except (OSError, ValueError):
            self.d = {}
        self.dirty = False

    def sha(self, path):
        st = os.stat(path)
        key = os.path.relpath(path, PROJ).replace("\\", "/")
        hit = self.d.get(key)
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            return hit[2], st.st_size
        s = _sha(path)
        self.d[key] = [st.st_size, st.st_mtime_ns, s]
        self.dirty = True
        return s, st.st_size

    def save(self):
        if not self.dirty:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = f"{self.path}.{os.getpid()}.tmp"
        with _LOCK:
            json.dump(self.d, open(tmp, "w", encoding="utf-8"))
            os.replace(tmp, self.path)


def sig_of(files, frames):
    h = hashlib.sha256()
    h.update(f"rona-cloud-part v1\n{FLAGS}\nframes {frames}\n".encode())
    for rel, sha, size in sorted(files):
        h.update(f"{rel}\t{sha}\t{size}\n".encode())
    return h.hexdigest()


def signature(slug, k, hashes=None):
    hf = hf_dir(slug, k)
    if not os.path.isfile(os.path.join(hf, "index.html")):
        raise PackRefused(f"part {k} is not built (projects/{slug}_p{k}/hf/index.html is missing)")
    bad = bad_refs(open(os.path.join(hf, "index.html"), encoding="utf-8", errors="replace").read())
    if bad:
        raise PackRefused(f"part {k}'s page still points outside its folder ({bad[0]}) - the rented box cannot reach that. Render it "
                          "on this PC, or tell Rona (the page must be self-contained: vendor.localize)")
    frames = frames_of(hf)
    if frames <= 0:
        raise PackRefused(f"part {k}'s page has no length (index.html without its root data-duration)")
    own = hashes or _Hashes(slug)
    files = []
    for rel, path in walk(hf):
        sha, size = own.sha(path)
        files.append((rel, sha, size))
    if hashes is None:
        own.save()
    return sig_of(files, frames), files, frames


def pack(slug, parts):
    """every built part 1..parts -> the pack (nothing is copied: the box gets the files by their hash)"""
    hs = _Hashes(slug)
    out, unique = {}, {}
    for k in range(1, parts + 1):
        sig, files, frames = signature(slug, k, hs)
        hf = hf_dir(slug, k)
        for rel, sha, size in files:
            unique.setdefault(sha, (os.path.join(hf, *rel.split("/")), size))
        out[k] = {"sig": sig, "files": files, "frames": frames, "bytes": sum(s for _, _, s in files)}
    hs.save()
    return {"parts": out, "unique": unique, "bytes": sum(s for _, s in unique.values())}
