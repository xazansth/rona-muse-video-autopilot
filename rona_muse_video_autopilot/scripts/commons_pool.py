"""Free photos of the video's subject from its Wikimedia Commons categories, for the archive step's pick.

An old subject's films are few (V0005, the Wright brothers 1896-1905: 56 of 92 shots still weak) but its photographs are many:
Commons keeps them by category ("Category:Wright brothers": 97 public-domain files, plus subcategories such as "1902 Wright
Glider"). The archive step's find stage builds this pool once (the subject's best categories, one level of subcategories,
public domain / CC0 / CC BY only, at least 600 px wide), scores every photo against each weak line with the picture check and
offers the best ones next to the film moments; the same pick worker chooses. Library of Congress is behind a bot check
(Cloudflare): never used.
"""
import json
import re
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import USER_AGENT, log  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php"
LIC = re.compile(r"^(public domain|pd\b|pd-|cc0|cc[ -]by[ -]?\d|cc[ -]by$|no restrictions)", re.I)
BAD = re.compile(r"\b(sa|nc|nd)\b", re.I)
EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
MIN_W = 600
MAX_FILES = 400
CATS = 4                    # the subject's best categories searched
SUBCATS = 12                # subcategories (one level) taken in all


def _get(params, timeout=40):
    import urllib.request
    from common import SSL_CTX
    params = {**params, "format": "json"}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as r:
        return json.load(r)


def _plain(html):
    t = re.sub(r"<[^>]+>", "", str(html or "")).strip()
    return re.sub(r"\s+", " ", t)[:120]


def categories(subject):
    words = [w for w in re.findall(r"[a-z0-9]+", subject.lower()) if len(w) > 2]
    r = _get({"action": "query", "list": "search", "srsearch": subject, "srnamespace": 14, "srlimit": 12})
    out = []
    for x in r.get("query", {}).get("search", []):
        t = x["title"]
        low = t.lower()
        if words and sum(w in low for w in words) >= max(1, len(words) - 1) and t not in out:
            out.append(t)
    return out[:CATS]


def members(cat, kinds="file|subcat", limit=200):
    r = _get({"action": "query", "generator": "categorymembers", "gcmtitle": cat, "gcmtype": kinds, "gcmlimit": limit,
              "prop": "imageinfo", "iiprop": "extmetadata|size|url", "iiurlwidth": 448,
              "iiextmetadatafilter": "LicenseShortName|Artist|DateTimeOriginal"})
    return list((r.get("query") or {}).get("pages", {}).values())


def collect(subject):
    cats = categories(subject)
    if not cats:
        return [], []
    seen, files, subs = set(), [], []
    for c in cats:
        for p in members(c):
            if p.get("ns") == 14:
                if len(subs) < SUBCATS:
                    subs.append(p["title"])
                continue
            files.append(p)
    for c in subs:
        if len(files) >= MAX_FILES * 2:
            break
        files += [p for p in members(c, "file") if p.get("ns") == 6]
    out = []
    for p in files:
        t = p.get("title", "")
        if t in seen or not t.lower().endswith(EXT):
            continue
        seen.add(t)
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = _plain((md.get("LicenseShortName") or {}).get("value"))
        if not LIC.search(lic) or BAD.search(lic.replace("CC BY", "")) or int(ii.get("width") or 0) < MIN_W:
            continue
        if not ii.get("thumburl"):
            continue
        out.append({"key": "commons:" + t, "title": t[5:], "page": ii.get("descriptionurl"), "license": lic,
                    "author": _plain((md.get("Artist") or {}).get("value")) or "Wikimedia Commons",
                    "thumb": ii["thumburl"], "url": ii.get("url"), "w": ii.get("width"), "h": ii.get("height")})
        if len(out) >= MAX_FILES:
            break
    return out, cats + subs


def _thumb(c):
    import urllib.request
    from PIL import Image
    from common import SSL_CTX
    try:
        req = urllib.request.Request(c["thumb"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=40, context=SSL_CTX) as r:
            return Image.open(BytesIO(r.read())).convert("RGB")
    except Exception:                                    # noqa: BLE001 - one photo, never the pool
        return None


class Pool:
    def __init__(self, subject):
        self.photos, self.ims, self.cats = [], [], []
        if not subject:
            return
        try:
            found, self.cats = collect(subject)
        except Exception as e:                           # noqa: BLE001 - no pool is never a stop
            log(f"[archive] Commons photo pool for '{subject}' not built: {str(e)[:120]}")
            return
        with ThreadPoolExecutor(8) as ex:
            ims = list(ex.map(_thumb, found))
        self.photos = [c for c, im in zip(found, ims) if im is not None]
        self.ims = [im for im in ims if im is not None]
        log(f"[archive] Commons photo pool: {len(self.photos)} free photo(s) from {len(self.cats)} categor(ies) "
            f"({', '.join(c[9:] for c in self.cats[:4])})")

    def best(self, want, used, k=2, floor=0.3):
        """[(score, photo)] the k best photos for these wordings, never one already in the video"""
        if not self.photos or not want:
            return []
        from studio import gate
        sc = gate.score_pics_cached("commons_pool:" + str(len(self.photos)), self.ims, want) or []
        rows = sorted(((s, p) for s, p in zip(sc, self.photos) if s >= floor and p["key"] not in used), key=lambda x: -x[0])
        return rows[:k]

    def save(self, photo, dest, width=1920):
        """the photo at up to 1920 px wide as a JPEG (Commons' own resized file: never the 20-100 MB TIFF)"""
        import urllib.request
        from PIL import Image
        from common import SSL_CTX
        url = photo["thumb"].replace("/448px-", f"/{min(width, int(photo['w'] or width))}px-")
        if int(photo["w"] or 0) <= width and photo.get("url", "").lower().endswith((".jpg", ".jpeg", ".png")):
            url = photo["url"]
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=90, context=SSL_CTX) as r:
            im = Image.open(BytesIO(r.read())).convert("RGB")
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=92)
        return im.size
