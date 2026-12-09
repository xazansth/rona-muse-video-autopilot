# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components components/56-earth-zoom/ (https://github.com/echris6/gta-components, commit 81181fd, MIT,
Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: their Three.js r160 WebGL globe and its
12 MB of textures per variant became a 2D pyramid zoom of our own - Python pre-renders the levels from our NASA Blue Marble (an
orthographic globe still, then flat crops) and NASA GIBS Landsat WELD 30 m tiles of South Florida (public domain, the source they
used for Los Angeles; their close-in tiles stop at western North America), cached in library/maps/cache; the page only scales the
level pictures on one camera; a pin and the place name in our fonts and the host accent land ON its spoken word; it hands off to the
shot's own footage or to our Leonida map; Python params instead of CONFIG.

gta_ui_dive - THE GLOBE DIVE DOWN TO VICE CITY (2026-11-22, item 7 of handoffs/2026-11-22-gta-components.md on the owner's PC): the
"zoom from space down to the location" establishing move, once a video, on the line that puts Leonida / Vice City on the real map.
  the dive     from space (a NASA Blue Marble globe on a starfield, turning a little) straight down onto the real Miami: five picture
               levels (the globe, the Gulf, South Florida, the Miami coast, the city - LEVELS) laid on ONE plane (an orthographic
               projection centred on the place), each a sharper inset of the one under it - its edge IS the level under it (the
               detail fades in towards its middle) and its low frequencies take that level's colours, so no seam and no colour
               jump; the camera (its log-altitude follows a smooth S-curve, the globe turning upright) is baked per frame in Python
               into literal tweens of one world element
  the landing  ON the place's spoken word (its name, else the real place's): a map pin in the host accent drops onto the place,
               squashes, two ripples; the place name (Archivo Expanded) and the real place under it (the line's own words) spring
               out of their masks; the imagery credit (NASA / USGS) sits small in a corner
  the hand-off ends "shot" (default): the satellite fades into the shot's own footage (the shot's own clip under it, as hf_build
               plays it) while the camera falls on, the pin pops away, the name stays over the footage until the cut;
               ends "map": the dive lands on the whole state instead - real Florida becomes OUR Leonida map (the Natural Earth
               coastline gh_map / gta_atlas draw, traced on in the host accent over the darkened satellite, where gh_map draws it)
               with its honesty chip (OUR LEONIDA MAP - NOT OFFICIAL), the pin on Vice City; a shot with no footage of its own stays
               on the satellite to the cut
  a full-screen card (gtakit.frame "card", until the footage shows: the game tag from there); no hold, on the cut ("on_cut": true)
Never Three.js / WebGL (gridstage's rule): plain images, CSS transforms and SVG. Never their media/ images: the levels are rendered
here from library/maps/bluemarble_bathy_21600.jpg (NASA, public domain) and NASA GIBS (Landsat WELD 2000, USGS / NASA, public domain:
fetched once per PC, cached; offline = the Blue Marble alone, softer close up - said). Credit: NASA / USGS on screen, CREDIT below
for the video's credits.
  gta_ui_dive(ctx, t0, dur, bg=None, target="vice_city", game_name=None, real="", ends="shot", on_word="", imagery=None, chip=None)
               (no param is called place / name / word / credit / into: hf_build and tplsync read those as on-screen names, an AI
               picture's credit and a picture path - a dive moved off its cut or into="map" became the shot's file, 2026-11-23)
  levels(target, ends) -> the level pictures + their geometry (made once, cached in library/maps/cache)
  demo(D)   its turn in motion_gtaui.demo()'s reel (the official pack's Vice City aerial)
  python -m studio.gtaui.dive prepare   makes (or checks) the cached levels of every place and mode now - fetches GIBS once
python tools/gta_ui_dive_selftest.py tests it (a real hf_build page too)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
from studio import gtaui as U
import hashlib, json, math, os, re, time

SOURCES = "components/56-earth-zoom/"
W, H = 1920, 1080
FPS = 30
R_KM = 6371.0
VERSION = 1                       # the levels' recipe (bump when a level changes: older cached levels are made again)

# the places the dive can land on - the real place each Leonida name stands for, as gh_map's REGION_PINS put them (a pin there IS
# that real place: never a guessed spot). lat / lon = where the pin lands (the camera's centre)
PLACES = {
    "vice_city": {"name": "VICE CITY", "lat": 25.7745, "lon": -80.1895},      # Vice City = Miami (downtown's bayfront)
}
# our Leonida map (studio/motion_gamehype.LEONIDA): an equirectangular drawing of the Natural Earth coastline - lon = LEO_LON0 + x / LEO_KX,
# lat = LEO_LAT0 - y / LEO_KY (fitted on the coastline, residual 0.04 units); gh_map draws its 1000 x 969 box at GH_BOX (page px)
LEO_LON0, LEO_LAT0, LEO_KX, LEO_KY = -87.6499, 31.0501, 129.0344, 145.7310
GH_BOX = (920.0, 143.0, 860.0, 833.0)

# the picture levels (shot mode): id, span (km across the level's width), width x height (px), source, keep. Each is centred on the
# place; its height is span x 9 / 16. "globe" = the orthographic disk (span = the Earth's diameter), "bm" = our Blue Marble, "weld" =
# Landsat WELD's land and shallow water over the level under it; keep = how much of its own colours its middle keeps (its edge
# always takes the colours of the level under it: 0 = all of them - the globe's palette carried down, the city its own Landsat look)
LEVELS = (("L0", 2 * R_KM, 2048, 2048, "globe", 0.0), ("L1", 7600.0, 3200, 1800, "bm", 0.0), ("L2", 1900.0, 3200, 1800, "weld", 0.2),
          ("L3", 480.0, 3200, 1800, "weld", 0.45), ("L4", 120.0, 3840, 2160, "weld", 0.7))
END_KM = 50.0                     # shot mode: the city view the dive lands on (km across the frame)
START_KM = 31000.0                # the first frame: the whole globe, ~73 % of the frame's height
MAP_SPAN = 2200.0                 # map mode: the last level (km across), centred where the state sits on screen
MAP_WH = (3200, 1800)             # ... and its picture's size (px)
BAND = 0.06                       # a level's outer band (share of its width) blends from the level under it into its own picture
GIBS = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
WELD_LAYER, WELD_TIME = "Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual", "2000-12-01"
CREDIT = ("Earth imagery: NASA Blue Marble (NASA Earth Observatory) and Landsat WELD 2000 (USGS / NASA, via NASA GIBS) - public "
          "domain, https://gibs.earthdata.nasa.gov")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPS = os.path.join(ROOT, "library", "maps")
CACHE = os.path.join(MAPS, "cache")
_GIBS_STATE = {"down": 0.0, "why": ""}      # a GIBS failure this run: not asked again for an hour (an offline PC never waits twice)


# ================================================================================================ the projection
def fwd(lat, lon, lat0, lon0):
    """orthographic projection centred on (lat0, lon0): degrees -> plane km (x east, y DOWN = south, as on the page) + whether the
    point faces the camera. numpy arrays or floats."""
    import numpy as np
    p, l = np.radians(lat), np.radians(lon)
    p0, l0 = math.radians(lat0), math.radians(lon0)
    cosc = math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l - l0)
    x = R_KM * np.cos(p) * np.sin(l - l0)
    y = -R_KM * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l - l0))
    return x, y, cosc > 0


def inv(x, y, lat0, lon0):
    """plane km (x east, y down) -> (lat, lon) degrees of the orthographic projection centred on (lat0, lon0) (past the limb: the
    limb's point). numpy arrays."""
    import numpy as np
    yn = -np.asarray(y, dtype=np.float64)
    x = np.asarray(x, dtype=np.float64)
    rho = np.hypot(x, yn)
    c = np.arcsin(np.clip(rho / R_KM, 0.0, 1.0))
    p0, l0 = math.radians(lat0), math.radians(lon0)
    sc, cc = np.sin(c), np.cos(c)
    safe = np.where(rho < 1e-9, 1.0, rho)
    lat = np.arcsin(np.clip(cc * math.sin(p0) + yn * sc * math.cos(p0) / safe, -1.0, 1.0))
    lon = l0 + np.arctan2(x * sc, safe * math.cos(p0) * cc - yn * math.sin(p0) * sc)
    lat = np.where(rho < 1e-9, p0, lat)
    lon = np.where(rho < 1e-9, l0, lon)
    return np.degrees(lat), (np.degrees(lon) + 180.0) % 360.0 - 180.0


def _shade(x, y):
    """the globe's light (the same on every level, so the levels match): a sun from the upper left, normalised to 1 at the centre,
    the limb darker - plane km arrays -> a factor"""
    import numpy as np
    nx, ny = x / R_KM, -y / R_KM
    nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))
    L = np.array([-0.42, 0.5, 0.757])
    L = L / np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0.0, None) / L[2]
    return (0.16 + 0.84 * np.clip(lam, 0.0, 1.12) ** 0.85), nz


# ================================================================================================ the sources
_BM = {}


def _bluemarble(scale):
    """our Blue Marble (library/maps/bluemarble_bathy_21600.jpg, NASA, public domain) decoded at 1/scale (JPEG draft: 2 -> 10800 x
    5400, 4 -> 5400 x 2700) as a numpy array - kept for this run (the big one is decoded once, never at full size: 700 MB)"""
    import numpy as np
    from PIL import Image
    if scale in _BM:
        return _BM[scale]
    p = os.path.join(MAPS, "bluemarble_bathy_21600.jpg")
    if not os.path.isfile(p):
        p = os.path.join(MAPS, "bluemarble_5400.jpg")
    if not os.path.isfile(p):
        raise OSError("library/maps/bluemarble_bathy_21600.jpg is not on this PC (git pull brings it)")
    keep = Image.MAX_IMAGE_PIXELS                        # our own 233-megapixel NASA picture is over Pillow's decompression-bomb
    Image.MAX_IMAGE_PIXELS = None                        # limit: lifted for THIS open only, put back right after (2026-11-23 review:
    try:                                                 # it stayed off for the whole process - every later picture had no cap)
        with Image.open(p) as im:
            im.draft("RGB", (im.size[0] // scale, im.size[1] // scale))
            a = np.asarray(im.convert("RGB"))
    finally:
        Image.MAX_IMAGE_PIXELS = keep
    _BM[scale] = a
    return a


def _bilinear(img, py, px):
    """img (h, w, 3) uint8 sampled at float pixel centres (py, px) -> float32 (..., 3); outside = the nearest edge pixel"""
    import numpy as np
    h, w = img.shape[:2]
    x0 = np.floor(px).astype(np.int32)
    y0 = np.floor(py).astype(np.int32)
    fx = (px - x0).astype(np.float32)[..., None]
    fy = (py - y0).astype(np.float32)[..., None]
    x0c, x1c = np.clip(x0, 0, w - 1), np.clip(x0 + 1, 0, w - 1)
    y0c, y1c = np.clip(y0, 0, h - 1), np.clip(y0 + 1, 0, h - 1)
    a = img[y0c, x0c].astype(np.float32)
    b = img[y0c, x1c].astype(np.float32)
    c = img[y1c, x0c].astype(np.float32)
    d = img[y1c, x1c].astype(np.float32)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _sample_eq(img, lat, lon, box=None):
    """an equirectangular picture sampled at (lat, lon): box = (lon0, lat0, lon1, lat1) it covers (None = the whole Earth)"""
    h, w = img.shape[:2]
    if box is None:
        lon0, lat0, lon1, lat1 = -180.0, -90.0, 180.0, 90.0
    else:
        lon0, lat0, lon1, lat1 = box
    px = (lon - lon0) / (lon1 - lon0) * w - 0.5
    py = (lat1 - lat) / (lat1 - lat0) * h - 0.5
    return _bilinear(img, py, px)


def _grid(cx, cy, span, w, h, rows=None):
    """plane km of a level's pixel centres (rows = a slice of them)"""
    import numpy as np
    mpp = span / w
    r0, r1 = (0, h) if rows is None else rows
    ys = cy + (np.arange(r0, r1, dtype=np.float64) + 0.5 - h / 2) * mpp
    xs = cx + (np.arange(w, dtype=np.float64) + 0.5 - w / 2) * mpp
    return np.meshgrid(xs, ys)


# ------------------------------------------------------------------------------------------------ NASA GIBS (Landsat WELD)
def _gibs_box(place, cx, cy, span, w, h):
    """the lat / lon box (lon0, lat0, lon1, lat1) a level's footprint covers, 2 % wider"""
    import numpy as np
    P = PLACES[place]
    n = 24
    t = np.linspace(0, 1, n)
    hw, hh = span / 2, span * h / w / 2
    bx = np.concatenate([cx - hw + 2 * hw * t, np.full(n, cx + hw), cx + hw - 2 * hw * t, np.full(n, cx - hw)])
    by = np.concatenate([np.full(n, cy - hh), cy - hh + 2 * hh * t, np.full(n, cy + hh), cy + hh - 2 * hh * t])
    la, lo = inv(bx, by, P["lat"], P["lon"])
    a, b = float(lo.min()), float(lo.max())
    c, d = float(la.min()), float(la.max())
    mx, my = (b - a) * 0.02, (d - c) * 0.02
    return (round(a - mx, 4), round(c - my, 4), round(b + mx, 4), round(d + my, 4))


def gibs_url(box, width, height):
    lon0, lat0, lon1, lat1 = box
    return (f"{GIBS}?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS={WELD_LAYER}&CRS=EPSG:4326"
            f"&BBOX={lat0},{lon0},{lat1},{lon1}&WIDTH={int(width)}&HEIGHT={int(height)}&FORMAT=image/jpeg&TIME={WELD_TIME}")


def _gibs_req(box, km_px):
    """a GIBS request for a lat / lon box at about km_px km a pixel (at most 4096 px wide) -> (url, cache file, width, height)"""
    lon0, lat0, lon1, lat1 = box
    wkm = (lon1 - lon0) * 111.32 * math.cos(math.radians((lat0 + lat1) / 2))
    hkm = (lat1 - lat0) * 110.57
    wpx = int(min(4096, max(256, math.ceil(wkm / km_px))))
    hpx = int(min(4096, max(128, round(wpx * hkm / max(wkm, 1e-6)))))
    url = gibs_url(box, wpx, hpx)
    return url, os.path.join(CACHE, f"gibs_weld2000_{hashlib.md5(url.encode()).hexdigest()[:12]}.jpg"), wpx, hpx


def _cached(path):
    """a cached picture as a numpy array, or None (a broken file is removed)"""
    import numpy as np
    from PIL import Image
    if not os.path.isfile(path):
        return None
    try:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGB"))
    except OSError:
        try:
            os.remove(path)
        except OSError:
            pass
        return None


def _gibs(box, km_px, fetch=True):
    """the Landsat WELD picture of a lat / lon box at about km_px km a pixel -> numpy array, cached in library/maps/cache
    (gibs_weld2000_<hash>.jpg) - None when it is not cached and fetch is False, or GIBS cannot be reached (said once; not asked
    again for an hour)"""
    import numpy as np
    from PIL import Image
    url, out, wpx, hpx = _gibs_req(box, km_px)
    a = _cached(out)
    if a is not None or not fetch or time.time() < _GIBS_STATE["down"]:
        return a
    os.makedirs(CACHE, exist_ok=True)
    try:
        try:
            import truststore
            truststore.inject_into_ssl()               # (Windows: the system certificate store, as every NASA download here)
        except Exception:                              # noqa: BLE001 - not installed: requests' own certificates
            pass
        from studio import photodl
        r, why = photodl.get(url, timeout=90)
        if r is None:
            raise OSError(why)
        ct = (r.headers.get("Content-Type") or "").lower()
        if not ct.startswith("image/") or len(r.content) < 2000:
            raise OSError(f"GIBS answered {ct or 'no picture'} ({len(r.content)} bytes)")
        tmp = out + ".part"
        with open(tmp, "wb") as fh:
            fh.write(r.content)
        with Image.open(tmp) as im:                      # (the size it was asked for, a JPEG - checked before it is decoded: the
            if im.format != "JPEG" or im.size[0] > 4096 or im.size[1] > 4096:   # Blue Marble lifts PIL's pixel limit in this process)
                raise OSError(f"GIBS answered a {im.format} picture of {im.size[0]} x {im.size[1]} px (asked {wpx} x {hpx} JPEG)")
            a = np.asarray(im.convert("RGB"))
        os.replace(tmp, out)
        print(f"[gtaui] gta_ui_dive: Landsat WELD {wpx} x {hpx} fetched from NASA GIBS (box {box}) -> {os.path.basename(out)}")
        return a
    except Exception as e:                             # noqa: BLE001 - offline / GIBS down: the Blue Marble alone (softer close up)
        try:
            os.remove(out + ".part")
        except OSError:
            pass
        _GIBS_STATE.update(down=time.time() + 3600, why=f"{type(e).__name__}: {str(e)[:160]}")
        print(f"[gtaui] gta_ui_dive: NASA GIBS not reachable ({_GIBS_STATE['why']}) - the close-up levels use our Blue Marble "
              f"alone (softer); asked again in an hour")
        return None


# ================================================================================================ the levels
def _sig(*parts):
    return hashlib.md5(json.dumps([VERSION, *parts], sort_keys=True, default=str).encode()).hexdigest()[:10]


def _gauss(a, s):
    """a small float32 (h, w) array blurred with a Gaussian of s px (separable, edges held)"""
    import numpy as np
    r = max(1, int(math.ceil(3 * s)))
    k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2.0 * s * s)).astype(np.float32)
    k /= k.sum()
    for ax in (0, 1):
        p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
        n = a.shape[ax]
        a = sum(k[j] * (p[j:j + n] if ax == 0 else p[:, j:j + n]) for j in range(2 * r + 1))
    return a


def _small(a, sigma):
    """a float32 (h, w, c) picture's low frequencies at ~sigma px, on a grid sigma / 3 times smaller -> (h', w', c)"""
    import numpy as np
    from PIL import Image
    h, w = a.shape[:2]
    k = max(1, int(sigma // 3))
    sw, sh = max(2, w // k), max(2, h // k)
    out = np.empty((sh, sw, a.shape[2]), np.float32)
    for ch in range(a.shape[2]):
        small = np.asarray(Image.fromarray(a[..., ch].astype(np.float32), mode="F").resize((sw, sh), Image.BOX), dtype=np.float32)
        out[..., ch] = _gauss(small, max(0.5, sigma / k))
    return out


def _grown(small, w, h):
    """a small float32 (h', w', c) array grown back to w x h (bilinear)"""
    import numpy as np
    from PIL import Image
    out = np.empty((h, w, small.shape[2]), np.float32)
    for ch in range(small.shape[2]):
        out[..., ch] = np.asarray(Image.fromarray(np.ascontiguousarray(small[..., ch]), mode="F").resize((w, h), Image.BILINEAR),
                                  dtype=np.float32)
    return out


def _band(w, h, band=BAND):
    """the inset's weight of its own picture: 0 at its edge, 1 inside its outer band (smoothstep)"""
    import numpy as np
    bx = np.clip((np.minimum(np.arange(w) + 0.5, w - np.arange(w) - 0.5)) / (band * w), 0, 1)
    by = np.clip((np.minimum(np.arange(h) + 0.5, h - np.arange(h) - 0.5)) / (band * w), 0, 1)
    bx = bx * bx * (3 - 2 * bx)
    by = by * by * (3 - 2 * by)
    return (by[:, None] * bx[None, :]).astype(np.float32)


def _render_globe(place, out, size):
    """L0: the orthographic globe centred on the place, the disk filling the picture (the page rounds it with border-radius)"""
    import numpy as np
    from PIL import Image
    P = PLACES[place]
    src = _bluemarble(4)
    S2 = int(size * 1.5)                                   # rendered 1.5x, shrunk with Lanczos (no aliasing)
    img = np.zeros((S2, S2, 3), np.uint8)
    for r0 in range(0, S2, 256):
        r1 = min(S2, r0 + 256)
        x, y = _grid(0.0, 0.0, 2 * R_KM, S2, S2, (r0, r1))
        rho = np.hypot(x, y)
        k = np.where(rho > R_KM * 0.9995, R_KM * 0.9995 / np.maximum(rho, 1e-9), 1.0)   # (the edge's colour carries on past it)
        lat, lon = inv(x * k, y * k, P["lat"], P["lon"])
        col = _sample_eq(src, lat, lon)
        sh, nz = _shade(x * k, y * k)
        haze = ((1.0 - nz) ** 2.2 * 0.55)[..., None]
        col = col * sh[..., None]
        col = col * (1 - haze) + np.array([120.0, 170.0, 235.0], np.float32) * sh[..., None] * haze
        img[r0:r1] = np.clip(col, 0, 255).astype(np.uint8)
    Image.fromarray(img).resize((size, size), Image.LANCZOS).save(out, quality=90)


def _grow(mask, n):
    """a 0-255 L picture's white grown by about n px (repeated small max filters: fast)"""
    from PIL import ImageFilter
    for _ in range(max(0, int(n) // 2)):
        mask = mask.filter(ImageFilter.MaxFilter(5))
    return mask


def _weld_use(wl, mpp, base=None, near_km=15.0):
    """how much of a Landsat WELD picture to use per pixel (mpp = km a pixel): its land and its shallow water near land (bay, banks,
    reefs: greener / brighter), never its deep water (dark navy with scene seams and blotches - the level under it carries the
    ocean), its no-data (black) or the light seams round its no-data (a margin of it is left out). Near land = near the land of the
    level under it (base: its picture on this grid - a seam line is no land there), else WELD's own"""
    import numpy as np
    from PIL import Image, ImageFilter
    R_, G_, B_ = wl[..., 0], wl[..., 1], wl[..., 2]
    h, w = R_.shape
    valid = Image.fromarray(((wl.max(-1) > 12) * 255).astype(np.uint8))
    for _ in range(3):                                    # (3 px off WELD's no-data: its light seam goes with it)
        valid = valid.filter(ImageFilter.MinFilter(3))
    valid = np.asarray(valid.filter(ImageFilter.GaussianBlur(2.0)), np.float32) / 255.0
    land = np.clip(1.0 - (B_ - R_ - 2.0) / 10.0, 0, 1)                          # water is bluer than red
    land = np.maximum(land, np.clip((R_ + G_ + B_ - 400.0) / 40.0, 0, 1))         # (bright sand / concrete)
    land = land * valid
    shallow = np.maximum(np.clip((G_ - B_ + 8.0) / 16.0, 0, 1), np.clip((G_ + B_ - 100.0) / 40.0, 0, 1))
    if base is not None:                                  # the level under it's land (the Blue Marble's water is far bluer - also
        ref = np.clip((1.7 - base[..., 2] / (base[..., 0] + 4.0)) / 0.5, 0, 1)   # on the globe's dark side: a ratio, not a step)
    else:
        ref = land
    cw = 400                                              # near land: on a coarse grid
    ch = max(2, int(round(h * cw / w)))
    ck = mpp * w / cw                                     # (km a coarse pixel)
    coarse = Image.fromarray((ref * 255).astype(np.uint8)).resize((cw, ch), Image.BOX).point(lambda v: 255 if v > 110 else 0)
    near = _grow(coarse, near_km / ck).filter(ImageFilter.GaussianBlur(2.0)).resize((w, h), Image.BILINEAR)
    near = np.asarray(near, np.float32) / 255.0
    # shallow water fades out over a few km round WELD's no-data (its blocks have straight edges: never a hard line there)
    hole = Image.fromarray(((wl.max(-1) <= 12) * 255).astype(np.uint8)).resize((cw, ch), Image.BOX).point(lambda v: 255 if v > 8 else 0)
    hole = _grow(hole, 3.0 / ck).filter(ImageFilter.GaussianBlur(max(1.0, 2.5 / ck))).resize((w, h), Image.BILINEAR)
    wide = 1.0 - np.asarray(hole, np.float32) / 255.0
    use = np.maximum(land * np.clip(near * 2.0, 0, 1), shallow * valid * wide * near)
    m = Image.fromarray((np.clip(use, 0, 1) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))      # (a seam line 1-2 px wide is no land and no bank)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0


def _bump(w, h, edge=0.32):
    """1 in a level's middle, 0 at its edges (smooth): where its own colours may stay its own"""
    import numpy as np
    u = np.minimum(np.arange(w) + 0.5, w - np.arange(w) - 0.5) / (edge * w)
    v = np.minimum(np.arange(h) + 0.5, h - np.arange(h) - 0.5) / (edge * h)
    u, v = np.clip(u, 0, 1), np.clip(v, 0, 1)
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (v[:, None] * u[None, :]).astype(np.float32)


def _render_flat(place, spec, base, out, weld=None):
    """one flat level (L1-L4 / the map level): its own picture (our Blue Marble; Landsat WELD's land and shallow water laid over it
    where the level asks for WELD), its low frequencies matched to the level under it (base: that level's picture already cut to
    this level's footprint and grown to its size) - fully at its edge, `keep` of its own in its middle - and its outer band = the
    level under it (no seam) -> JPEG; returns the source it used ("weld" / "bm")"""
    import numpy as np
    from PIL import Image
    P = PLACES[place]
    cx, cy, span, w, h, kind = spec["cx"], spec["cy"], spec["span"], spec["w"], spec["h"], spec["src"]
    bm = Image.fromarray(_bluemarble(2))
    BW, BH = bm.size
    own = np.asarray(bm.transform((w, h), Image.MESH, _mesh(P, cx, cy, span, w, h, lambda la, lo: ((lo + 180.0) / 360.0 * BW,
                                                                                                    (90.0 - la) / 180.0 * BH)),
                                  Image.BILINEAR), np.float32)
    gw, gh = max(2, w // 16), max(2, h // 16)                # (the light is smooth: worked out on a small grid, grown)
    sx_, sy_ = _grid(cx, cy, span, gw, gh)
    sh_small = _shade(sx_, sy_)[0].astype(np.float32)
    own = own * np.asarray(Image.fromarray(sh_small, mode="F").resize((w, h), Image.BILINEAR), np.float32)[..., None]
    wl = None
    if weld is not None:
        wimg, (b0, b1, b2, b3) = Image.fromarray(weld[0]), weld[1]
        WW, WH = wimg.size
        wl = np.asarray(wimg.transform((w, h), Image.MESH, _mesh(P, cx, cy, span, w, h, lambda la, lo: (
            (lo - b0) / (b2 - b0) * WW, (b3 - la) / (b3 - b1) * WH)), Image.BILINEAR), np.float32)
    used = "bm"
    if wl is not None:
        m = _weld_use(wl, span / w, base)[..., None]
        if base is not None:                             # deep water: the level under it (its ocean), never a blurred Blue Marble
            own = base * (1 - m) + wl * m
        else:
            own = own * (1 - m) + wl * m
        used = "weld"
    if base is not None:                                 # the low frequencies -> the level under it's (fully at the edge), its band
        sig = w * 0.025                                  # = that level itself (worked out on the small grid, grown once)
        lb, lo = _small(base, sig), _small(own, sig)
        sh_, sw_ = lb.shape[:2]
        k = 1.0 - float(spec.get("keep", 0.0)) * _bump(sw_, sh_)
        own = own * _grown(np.power(np.clip((lb + 2.0) / (lo + 2.0), 0.5, 2.0), k[..., None]), w, h)
        b = _band(w, h)[..., None]
        own = base * (1 - b) + own * b
    Image.fromarray(np.clip(own, 0, 255).astype(np.uint8)).save(out, quality=88)
    return used


def _mesh(P, cx, cy, span, w, h, to_px, step=48):
    """a level's pixel grid -> a source picture, as PIL MESH quads (the projection worked out at the corners of step-px boxes,
    PIL resamples in C between them - a level is smooth at that step): to_px(lat, lon) -> the source's pixel x, y"""
    import numpy as np
    xs = np.unique(np.r_[np.arange(0, w, step), w]).astype(int)
    ys = np.unique(np.r_[np.arange(0, h, step), h]).astype(int)
    mpp = span / w
    X, Y = np.meshgrid(cx + (xs - w / 2.0) * mpp, cy + (ys - h / 2.0) * mpp)
    lat, lon = inv(X, Y, P["lat"], P["lon"])
    sx, sy = to_px(lat, lon)
    out = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            out.append(((int(xs[i]), int(ys[j]), int(xs[i + 1]), int(ys[j + 1])),
                        (float(sx[j, i]), float(sy[j, i]), float(sx[j + 1, i]), float(sy[j + 1, i]),
                         float(sx[j + 1, i + 1]), float(sy[j + 1, i + 1]), float(sx[j, i + 1]), float(sy[j, i + 1]))))
    return out


def _cut(prev_path, prev_spec, spec):
    """the level under this one (its picture file + spec), cut to this level's footprint and grown to its size -> float32 array"""
    import numpy as np
    from PIL import Image
    with Image.open(prev_path) as im:
        pw, ph = im.size
        mpp = prev_spec["span"] / pw
        x0 = (spec["cx"] - spec["span"] / 2 - (prev_spec["cx"] - prev_spec["span"] / 2)) / mpp
        y0 = (spec["cy"] - spec["span"] * spec["h"] / spec["w"] / 2 - (prev_spec["cy"] - prev_spec["span"] * ph / pw / 2)) / mpp
        x1 = x0 + spec["span"] / mpp
        y1 = y0 + spec["span"] * spec["h"] / spec["w"] / mpp
        g = im.convert("RGB").transform((spec["w"], spec["h"]), Image.EXTENT, (x0, y0, x1, y1), Image.BICUBIC)
    return np.asarray(g, np.float32)


def _leonida_pts():
    """our Leonida map's outline vertices (studio/motion_gamehype.LEONIDA units, 1000 x 969) as a numpy array"""
    import numpy as np
    from studio import motion_gamehype as GH
    return np.array([(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", GH.LEONIDA["d"])])


def map_view(place="vice_city"):
    """map mode's last view: (cx, cy, span) in plane km - our Leonida map where gh_map draws it (GH_BOX): the camera that puts the
    outline's vertices (projected on the dive's plane) closest to gh_map's drawing of them (least squares; gh_map's equirectangular
    drawing differs by ~8 px on average, 30 px at the panhandle's tip - a cut to gh_map keeps the state in place)"""
    import numpy as np
    P = PLACES[place]
    pts = _leonida_pts()
    x, y, _v = fwd(LEO_LAT0 - pts[:, 1] / LEO_KY, LEO_LON0 + pts[:, 0] / LEO_KX, P["lat"], P["lon"])
    bx, by, bw, bh = GH_BOX
    gx, gy = bx + pts[:, 0] * bw / 1000.0, by + pts[:, 1] * bh / 969.0
    A = np.zeros((2 * len(x), 3))
    A[0::2, 0], A[0::2, 1], A[1::2, 0], A[1::2, 2] = x, 1.0, y, 1.0
    rhs = np.zeros(2 * len(x))
    rhs[0::2], rhs[1::2] = gx, gy
    k, a, b = np.linalg.lstsq(A, rhs, rcond=None)[0]       # page = (a, b) + k * plane (k: page px a km)
    return float((W / 2 - a) / k), float((H / 2 - b) / k), float(W / k)


def _specs(place, ends):
    """the level specs (id, cx, cy, span, w, h, src) of a dive: shot mode = LEVELS centred on the place; map mode = L0, L1 and one
    level over the state's view"""
    out = []
    for lid, span, w, h, src, keep in LEVELS:
        out.append({"id": lid, "cx": 0.0, "cy": 0.0, "span": float(span), "w": w, "h": h, "src": src, "keep": keep})
    if ends == "map":
        cx, cy, sp = map_view(place)
        out = out[:2] + [{"id": "M2", "cx": round(cx, 3), "cy": round(cy, 3), "span": round(max(MAP_SPAN, sp * 1.18), 3),
                          "w": MAP_WH[0], "h": MAP_WH[1], "src": "weld", "keep": 0.2}]
    return out


def levels(place="vice_city", ends="shot", fetch=True):
    """the dive's level pictures, made once and cached in library/maps/cache -> {"place", "ends", "levels": [{id, cx, cy, span, w, h,
    src, keep, file, used}], "weld": bool, "note"}. Each level's file is named by its own recipe and the recipes of the levels under
    it (dive_<place>_<id>_<sig>.jpg: the globe and the Gulf are the same pictures in both modes, made once). fetch=False: never asks
    GIBS (the Blue Marble alone where WELD is not cached yet). Raises OSError when a picture cannot be made (no Blue Marble on the
    PC)."""
    if place not in PLACES:
        raise ValueError(f"unknown place {place!r} (one of {', '.join(PLACES)})")
    specs = _specs(place, ends)
    os.makedirs(CACHE, exist_ok=True)
    weld = {}
    for s in specs:                                     # the WELD pictures first: their answer decides each level's recipe
        if s["src"] == "weld":
            box = _gibs_box(place, s["cx"], s["cy"], s["span"], s["w"], s["h"])
            a = _gibs(box, s["span"] / s["w"] * 0.8, fetch)      # (a little finer than the level: at most 4096 px wide)
            if a is not None:
                weld[s["id"]] = (a, box)
    chain = []
    for s in specs:
        s["used"] = "weld" if s["id"] in weld else "bm"
        chain.append({k: s[k] for k in ("id", "cx", "cy", "span", "w", "h", "src", "keep", "used")})
        s["file"] = os.path.join(CACHE, f"dive_{place}_{s['id']}_{_sig(place, chain)}.jpg")
    have = all(s["id"] in weld for s in specs if s["src"] == "weld")
    note = "" if have else "NASA GIBS not reached: the close-up levels are our Blue Marble alone (softer)"
    todo = [s for s in specs if not os.path.isfile(s["file"])]
    if todo:
        t_start = time.time()
        first = specs.index(todo[0])                    # (a level is made from the one under it: from the first missing one up)
        for i in range(first, len(specs)):
            s = specs[i]
            tmp = s["file"] + ".part.jpg"
            if s["src"] == "globe":
                _render_globe(place, tmp, s["w"])
            else:
                base = _cut(specs[i - 1]["file"], specs[i - 1], s) if i else None
                _render_flat(place, s, base, tmp, weld.get(s["id"]))
            os.replace(tmp, s["file"])                  # (whole or not at all: a killed run never leaves half a picture cached)
        print(f"[gtaui] gta_ui_dive: {len(specs) - first} level(s) for {place} ({ends}) made in {time.time() - t_start:.1f} s -> "
              f"library/maps/cache" + (" - " + note if note else ""))
    return {"place": place, "ends": ends, "weld": have, "note": note, "levels": specs}


# ================================================================================================ the page: look + timing
DIVE_MAX = 4.4                    # the longest dive (s): from the whole globe to the landing (a later word: the globe floats first)
DIVE_MIN = 2.3                    # the shortest dive that still reads (an earlier word: it lands this long after the cut, said)
DIVE_DEF = 3.4                    # the landing when the place's word is not said in the shot
HOLD = 0.85                       # the pin on the satellite before the hand-off to the footage (s)
FADE = 0.5                        # the hand-off's cross-fade (s)
PUSH = 0.045                      # the slow push around the dive (log-span a second: never a still frame)
ROT0 = -18.0                      # the globe's turn at the start (degrees: it turns upright during the first half of the dive)
FALL = math.log(1.45)             # the camera falls on into the footage this much more during the hand-off
TOL = 0.3                         # the baked camera: a tween spans frames while no page pixel moves off by more than this
PIN = {"h": 170.0, "r": 52.0, "cy": -114.0}      # the pin: its height over its tip, its head's radius and centre (px)
NAME_PX, NAME_MIN, NAME_W = 112, 56, 1480        # the place name: its size, its smallest, its widest line (px)
NAME_PX_MAP = 80                                  # (map mode: beside the pin on the state - never over half of it)
KICK_PX = 30
CREDIT_SHORT = "NASA · USGS"      # the imagery credit on screen (names: the same in every language)
# our Leonida map's honesty chip in the video's language (studio/vlang.py's code; any other language: English)
CHIP = {"en": "OUR LEONIDA MAP · NOT OFFICIAL", "fr": "NOTRE CARTE DE LEONIDA · NON OFFICIELLE",
        "es": "NUESTRO MAPA DE LEONIDA · NO OFICIAL", "de": "UNSERE LEONIDA-KARTE · NICHT OFFIZIELL",
        "pt": "NOSSO MAPA DE LEONIDA · NÃO OFICIAL", "nl": "ONZE KAART VAN LEONIDA · NIET OFFICIEEL",
        "ar": "خريطتنا لليونيدا · غير رسمية"}

CSS = """
.gtu-dive{background:#02040A;overflow:hidden}
.gtu-dive-sky{position:absolute;inset:0;background:radial-gradient(120% 95% at 50% 46%,#0A1330 0%,#050A1A 52%,#02040A 100%)}
.gtu-dive-st{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible;transform-origin:960px 540px}
.gtu-dive-w{position:absolute;left:0;top:0;width:1px;height:1px;transform-origin:0 0}
.gtu-dive-l{position:absolute;left:0;top:0;width:100px;max-width:none;transform-origin:0 0;display:block}
.gtu-dive-g{border-radius:50%}
.gtu-dive-atm{position:absolute;left:0;top:0;width:100px;height:100px;transform-origin:0 0;border-radius:50%;
  background:radial-gradient(closest-side,rgba(0,0,0,0) 85.4%,rgba(175,218,255,.62) 86.9%,rgba(98,168,255,.3) 88.4%,
  rgba(60,120,240,.12) 91.5%,rgba(20,60,160,0) 100%)}
.gtu-dive-mp{position:absolute;left:0;top:0;overflow:visible}
.gtu-dive-mp .k{fill:#040915;opacity:0}
.gtu-dive-mp .f{fill:__A__;fill-opacity:0;stroke:none}
.gtu-dive-mp .o{fill:none;stroke:__A__;stroke-linejoin:round;stroke-linecap:round}
.gtu-dive-mp .gl{fill:none;stroke:__A__;stroke-opacity:.28;stroke-linejoin:round;opacity:0}
.gtu-dive-vg{position:absolute;inset:0;background:radial-gradient(115% 100% at 50% 50%,rgba(0,0,0,0) 58%,rgba(0,0,0,.38) 100%)}
.gtu-dive-sc{position:absolute;opacity:0;background:radial-gradient(closest-side,rgba(3,6,12,.6),rgba(3,6,12,.3) 55%,rgba(3,6,12,0))}
.gtu-dive-p{position:absolute;left:0;top:0;width:0;height:0}
.gtu-dive-pb{position:absolute;overflow:visible;opacity:0;filter:drop-shadow(0 10px 14px rgba(0,0,0,.45))}
.gtu-dive-rp{position:absolute;border-radius:50%;border:3px solid __A__;opacity:0;box-shadow:0 0 14px __A__}
.gtu-dive-sh{position:absolute;border-radius:50%;opacity:0;background:radial-gradient(closest-side,rgba(0,0,0,.55),rgba(0,0,0,0))}
.gtu-dive-nw{position:absolute;overflow:hidden;white-space:nowrap}
.gtu-dive-nm{display:inline-block;font-family:'GTUX','GTUB',sans-serif;font-weight:900;line-height:1.14;color:#FFFFFF;
  text-shadow:0 3px 0 rgba(0,0,0,.28),0 10px 30px rgba(0,0,0,.55)}
.gtu-dive-kw{position:absolute;overflow:hidden;white-space:nowrap}
.gtu-dive-kk{display:inline-flex;align-items:center;gap:18px;font-family:'GTUH','GTUB',sans-serif;font-weight:800;line-height:1.5;
  letter-spacing:.3em;color:#FFFFFF;text-shadow:0 2px 10px rgba(0,0,0,.6)}
.gtu-dive-kk span{margin-right:-.3em}
.gtu-dive-kk[dir=rtl]{letter-spacing:0}
.gtu-dive-kk[dir=rtl] span{margin-right:0}
.gtu-dive-kk b{display:inline-block;width:46px;height:6px;border-radius:3px;background:__A__;box-shadow:0 0 12px __A__}
.gtu-dive-cr{position:absolute;right:96px;bottom:52px;font-family:'GTUB','GTUH',sans-serif;font-weight:600;font-size:15px;line-height:1;
  letter-spacing:.18em;color:rgba(255,255,255,.74);text-shadow:0 1px 4px rgba(0,0,0,.8);white-space:nowrap}
"""
FACES = []                        # (the shared faces: Archivo Expanded 900 for the name, Barlow Condensed 800 for the real place)

PLANNER = ('  {{"type":"gta_ui_dive","on_cut":true,"game_name":"<the Leonida place as the line names it: VICE CITY>","real":"<the '
           'real place the line puts it on, as said: MIAMI, FLORIDA - else leave it out>","ends":"shot"}} the globe dive: from space '
           'down onto the real Miami (NASA / USGS satellite pictures), a pin lands ON the place\'s name, then the satellite hands off '
           'to the shot\'s own footage of Vice City ("ends":"map" = it lands on the whole state and real Florida becomes our Leonida '
           'map) - once a video, on the line that puts Leonida / Vice City on the real map (a real-world or map video), on a 4-8 s '
           'shot whose footage shows Vice City; never a second time, never on a line that does not name the place')


# ================================================================================================ the camera
def _s(t):
    """smootherstep 0..1 (no speed and no acceleration at either end)"""
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def _cam_at(t, P):
    """the camera at page time t -> (span km, rotation deg, cx, cy km): P = the dive's plan (_plan)"""
    t0, ta, tl, Ls, Ll = P["t0"], P["ta"], P["tl"], P["Ls"], P["Ll"]
    if t <= ta:
        L = Ls - PUSH * (t - t0)
    elif t <= tl:
        u = (t - ta) / (tl - ta)
        La = Ls - PUSH * (ta - t0)
        L = La - PUSH * (t - ta) + (Ll - La + PUSH * (tl - ta)) * _s(u)
    else:
        L = Ll - PUSH * (t - tl)
        if P.get("th") is not None and t > P["th"]:
            v = min(1.0, (t - P["th"]) / FADE)
            L -= FALL * v * v
    C = math.exp(L)
    rot = ROT0 * (1.0 - _s((t - t0) / max(0.4, 0.55 * (tl - t0))))
    ex, ey = P["end"]
    if t <= tl:
        k = _s((t - ta) / (tl - ta)) if tl > ta and t > ta else 0.0
    else:
        k = C / math.exp(Ll)                             # (after the landing the place stays put on the page while the camera pushes)
    return C, rot, ex * k, ey * k


def _xf(C, rot, cx, cy):
    """the world element's transform for a camera: (x, y, rotation, scale) - GSAP draws translate(x, y) rotate(r) scale(s) about the
    world's origin (the place)"""
    s = W / C
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return (W / 2 - s * (ca * cx - sa * cy), H / 2 - s * (sa * cx + ca * cy), rot, s)


def _apply(p, wx, wy):
    x, y, rot, s = p
    a = math.radians(rot)
    return (x + s * (math.cos(a) * wx - math.sin(a) * wy), y + s * (math.sin(a) * wx + math.cos(a) * wy))


def _unapply(p, qx, qy):
    x, y, rot, s = p
    a = math.radians(-rot)
    dx, dy = (qx - x) / s, (qy - y) / s
    return (math.cos(a) * dx - math.sin(a) * dy, math.sin(a) * dx + math.cos(a) * dy)


_PROBES = [(0, 0), (W, 0), (0, H), (W, H), (W / 2, H / 2), (W / 2, 0), (W / 2, H), (0, H / 2), (W, H / 2)]


def _bake(frames, tol=TOL):
    """per-frame transforms [(t, (x, y, rot, s))] -> the fewest linear tweens [(t_a, t_b, p_a, p_b)] that keep every page pixel
    within tol px of the exact camera on every frame (a fast stretch: a tween a frame; a slow one: a few)"""
    out, i, n = [], 0, len(frames)
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            ta, pa = frames[i]
            tb, pb = frames[j + 1]
            bad = False
            for k in range(i + 1, j + 1):
                tk, pk = frames[k]
                u = (tk - ta) / (tb - ta)
                pi = tuple(pa[m] + (pb[m] - pa[m]) * u for m in range(4))
                for qx, qy in _PROBES:
                    wx, wy = _unapply(pk, qx, qy)
                    ex, ey = _apply(pi, wx, wy)
                    if math.hypot(ex - qx, ey - qy) > tol:
                        bad = True
                        break
                if bad:
                    break
            if bad:
                break
            j += 1
        out.append((frames[i][0], frames[j][0], frames[i][1], frames[j][1]))
        i = j
    return out


def _plan(t0, end, tl, into_end, handoff):
    """the dive's timing + camera ends: t0 the cut, end the next cut, tl the landing, into_end = (span, cx, cy) of the last view"""
    span, ex, ey = into_end
    ta = max(t0, tl - DIVE_MAX)
    return {"t0": t0, "ta": ta, "tl": tl, "end": (ex, ey), "Ls": math.log(START_KM), "Ll": math.log(span),
            "th": (tl + HOLD) if handoff else None, "stop": end}


def _covered(p, lv, inner=True):
    """the page is wholly inside a level's picture (its own part when inner: past its blending band) at this transform"""
    hw = lv["span"] / 2 * ((1 - 2 * BAND) if inner else 1.0)
    hh = lv["span"] * lv["h"] / lv["w"] / 2 - (lv["span"] * BAND if inner else 0.0)
    for qx, qy in _PROBES[:4]:
        wx, wy = _unapply(p, qx, qy)
        if abs(wx - lv["cx"]) > hw or abs(wy - lv["cy"]) > hh:
            return False
    return True


def _in_disk(p, r=R_KM * 0.985):
    return all(math.hypot(*_unapply(p, qx, qy)) < r for qx, qy in _PROBES[:4])


# ================================================================================================ colours + words
def _rgb(c):
    s = str(c or "").strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s)
    if m:
        h_ = m.group(1)
        h_ = "".join(ch * 2 for ch in h_) if len(h_) == 3 else h_
        return tuple(int(h_[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*[\d.]+\s*)?\)", s)
    if m:
        return tuple(max(0, min(255, int(v))) for v in m.groups())
    return None


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in rgb)


def _mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def _text(v, n=80):
    """a drawn text param -> its words on one line ("" = none); a list's items joined; never a dict"""
    if v is None or v is False or isinstance(v, dict):
        return ""
    if isinstance(v, (list, tuple)):
        v = " ".join(str(x) for x in v if x not in (None, False))
    return " ".join(str(v).split())[:n]


def _caps(s):
    return s if U.rtl(s) else s.upper()


def _f(v, d=3):
    return f"{v:.{d}f}"


def _g(v):
    return f"{v:.6g}"


def _say(t0, why):
    print(f"[gtaui] gta_ui_dive at {t0}: nothing drawn - {why}")


def _fold(w):
    """a word as compared in any script: casefolded, letters and digits only (gtakit's matcher keeps a-z / 0-9 only)"""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKC", str(w)).casefold() if unicodedata.category(c)[0] in "LN")


def _when(ctx, key, t0, dur):
    """when the narrator says `key` inside the shot: gtakit.when, else (a name in another script - Arabic, Cyrillic ...: gtakit's
    matcher sees no letters in it) its first word compared as written"""
    from studio import gtakit as K
    t = K.when(ctx, key, t0, dur)
    if t is not None:
        return t
    toks = [x for x in (_fold(x) for x in str(key).split()) if x]
    if not toks or toks[0].isascii():
        return None
    return next((s for w, s, _e in K.said(ctx, t0, dur) if _fold(w) == toks[0]), None)


def _leonida_world(place):
    """our Leonida map's coastline (studio/motion_gamehype.LEONIDA) as an SVG path in the dive's plane (km, y down)"""
    import numpy as np
    from studio import motion_gamehype as GH
    P = PLACES[place]
    out = []
    for ring in re.findall(r"M[^MZ]*Z", GH.LEONIDA["d"]):
        pts = [(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", ring)]
        if len(pts) < 3:
            continue
        xs = np.array([p[0] for p in pts])
        ys = np.array([p[1] for p in pts])
        x, y, _v = fwd(LEO_LAT0 - ys / LEO_KY, LEO_LON0 + xs / LEO_KX, P["lat"], P["lon"])
        out.append("M" + " L".join(f"{a:.2f},{b:.2f}" for a, b in zip(x.tolist(), y.tolist())) + " Z")
    return " ".join(out)


# ================================================================================================ the template
def gta_ui_dive(ctx, t0, dur, bg=None, target="vice_city", game_name=None, real="", ends="shot", on_word="", imagery=None, chip=None):
    """Ported from gta-components components/56-earth-zoom/ (https://github.com/echris6/gta-components, commit 81181fd, MIT,
    Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: a 2D pyramid zoom of our own NASA
    levels instead of their Three.js globe, our pin and lettering in the host accent on the spoken word, a hand-off to the shot or to
    our Leonida map.

    The globe dive on its shot (from its cut - the planner line gives "on_cut": true - to its end): from space straight down onto
    the place's real twin, a pin lands ON the place's spoken word with its name, then the hand-off. A full-screen card (no game tag
    on it until the footage shows).
      bg       the shot's own footage (hf_build passes it): "shot" hands off to it - the shot's own clip under the dive, as hf_build
               plays it; no footage = the dive stays on the satellite to the cut
      target     the place it lands on (PLACES: "vice_city" = Miami)
      game_name  the place's name on screen in the video's language (None / junk = PLACES' own: "VICE CITY"; "" = none)
      real       the real place under it, exactly as the line says it ("MIAMI, FLORIDA"; "" = none - never invented)
      ends       "shot" (default) | "map": the dive lands on the whole state instead and real Florida becomes our Leonida map (the
                 honesty chip OUR LEONIDA MAP · NOT OFFICIAL on it, chip = its words in the video's language)
      on_word    the spoken word the pin lands on ("" = the name's own words when said in the shot, else the real place's, else
                 DIVE_DEF s in)
      imagery    the imagery credit in the corner (None = "NASA · USGS"; "" = none - then the video's credits must carry CREDIT)
    Returns the template's element id, or None when it draws nothing (and says why): a shot under DIVE_MIN + 0.9 s, an unknown
    place, levels that cannot be made (no Blue Marble on the PC)."""
    from studio import gtakit as K
    try:
        t0, dur = float(t0), float(dur)
        if not (math.isfinite(t0) and math.isfinite(dur)):
            raise ValueError
    except (TypeError, ValueError):
        _say(repr(t0), f"its start / length are no numbers ({t0!r}, {dur!r})")
        return None
    end = t0 + dur - 0.05
    if end - t0 < DIVE_MIN + 0.9 - 1e-6:
        _say(f"{t0:.2f} s", f"the shot is {max(0.0, end - t0):.2f} s long and the dive needs at least {DIVE_MIN + 0.9:.1f} s "
                            f"(make its shot 4-8 s)")
        return None
    pl = str(target or "vice_city").strip().lower().replace(" ", "_")
    if pl not in PLACES:
        _say(f"{t0:.2f} s", f"target {target!r} is not one it knows ({', '.join(PLACES)}: each is the real twin the official footage "
                            f"makes plain - never a guessed spot)")
        return None
    mode = str(ends or "shot").strip().lower()
    if mode not in ("shot", "map"):
        print(f"[gtaui] gta_ui_dive at {t0:.2f} s: ends {ends!r} is not shot / map - it hands off to the shot")
        mode = "shot"
    n_el, n_js = len(ctx.els), len(ctx.js)
    try:
        return _draw(ctx, t0, end, bg, pl, game_name, real, mode, on_word, imagery, chip)
    except Exception as e:                                 # noqa: BLE001 - hf_build catches only OSError / ValueError around a template:
        del ctx.els[n_el:]                                 # one dive never stops a render part - what it drew is rolled back (no half
        del ctx.js[n_js:]                                  # card, no "card" frame left) and said
        K.begin(ctx)
        _say(f"{t0:.2f} s", f"{type(e).__name__}: {str(e)[:200]}")
        return None


def _draw(ctx, t0, end, bg, pl, name, real, mode, word, credit, chip):
    """gta_ui_dive's drawing, its values checked (t0 / dur numbers, a shot long enough, a known target, ends shot / map)"""
    from studio import gtakit as K, vlang as VL
    P = PLACES[pl]
    src = str(bg) if isinstance(bg, (str, os.PathLike)) and str(bg).strip() else ""
    footage = bool(src) and os.path.isfile(src)
    handoff = mode == "shot" and footage
    if handoff and end - t0 < DIVE_MIN + HOLD + FADE + 0.15 - 1e-6:
        print(f"[gtaui] gta_ui_dive at {t0:.2f} s: {end - t0:.2f} s is too short for the hand-off too - it stays on the satellite")
        handoff = False
    after = (HOLD + FADE + 0.15) if handoff else 0.9
    own = P["name"] if (name is None or isinstance(name, dict)) else name        # (junk: the place's own name)
    nm = _caps(_text(own))
    rl = _caps(_text(real))
    # ---- the landing: ON the place's spoken word
    lo, hi = t0 + DIVE_MIN, end - after
    keys = [k for k in (_text(word), _text(own), _text(real)) if k]
    said = None
    for k in keys:
        said = _when(ctx, k, t0, end + 0.05 - t0)
        if said is not None:
            break
    if said is None:
        tl = min(t0 + DIVE_DEF, hi)
    else:
        tl = min(max(said, lo), hi)
        if abs(tl - said) > 0.05:
            why = f"the dive needs {DIVE_MIN:.1f} s" if said < lo else "the hand-off needs the rest of the shot"
            print(f"[gtaui] gta_ui_dive at {t0:.2f} s: its word is said at {said:.2f} s - the pin lands at {tl:.2f} s ({why})")
    meta = levels(pl, mode)
    if not meta.get("weld"):
        print(f"[gtaui] gta_ui_dive at {t0:.2f} s: {meta.get('note')}")
    lvls = meta["levels"]
    if mode == "map":
        cx, cy, span = map_view(pl)
    else:
        cx, cy, span = 0.0, 0.0, END_KM
    plan = _plan(t0, end, tl, (span, cx, cy), handoff)
    K.frame(ctx, "card", until=(plan["th"] + FADE * 0.5) if handoff else None)
    eid = ctx.uid("gtudv")
    q = f"#{eid} .gtu-dive-"
    js = []
    # ---- the camera, per frame, baked into the fewest tweens (the page never computes it)
    stop = min(end, plan["th"] + FADE + 0.04) if handoff else end
    nfr = max(2, int(math.ceil((stop - t0) * FPS)) + 1)
    frames = []
    for i in range(nfr):
        t = min(stop, t0 + i / FPS)
        frames.append((t, _xf(*_cam_at(t, plan))))
    segs = _bake(frames)
    p0 = frames[0][1]
    js.append(f'tl.set("#{eid}w",{{x:{_f(p0[0], 2)},y:{_f(p0[1], 2)},rotation:{_f(p0[2])},scale:{_g(p0[3])}}},{_f(t0)});')
    for ta, tb, pa, pb in segs:
        js.append(f'tl.fromTo("#{eid}w",{{x:{_f(pa[0], 2)},y:{_f(pa[1], 2)},rotation:{_f(pa[2])},scale:{_g(pa[3])}}},'
                  f'{{x:{_f(pb[0], 2)},y:{_f(pb[1], 2)},rotation:{_f(pb[2])},scale:{_g(pb[3])},duration:{_f(tb - ta, 4)},ease:"none",'
                  f'immediateRender:false}},{_f(ta, 4)});')
    # ---- the levels: each on the plane where it belongs; a level is hidden once the one above it covers the page
    world = []
    for k_, lv in enumerate(lvls):
        rel = ctx.media(lv["file"])
        s_ = lv["span"] / 100.0
        tx, ty = lv["cx"] - lv["span"] / 2, lv["cy"] - lv["span"] * lv["h"] / lv["w"] / 2
        cls = "gtu-dive-l gtu-dive-g" if lv["src"] == "globe" else "gtu-dive-l"
        world.append(f'<img class="{cls} v{k_}" src="{rel}" decoding="sync" alt="" style="height:{100.0 * lv["h"] / lv["w"]:.4f}px;'
                     f'transform:translate({tx:.4f}px,{ty:.4f}px) scale({s_:.6f})"/>')
        if lv["src"] == "globe":
            world.append(f'<i class="gtu-dive-atm" style="transform:translate({-1.15 * R_KM:.3f}px,{-1.15 * R_KM:.3f}px) '
                         f'scale({2.3 * R_KM / 100.0:.6f})"></i>')
    for k_ in range(len(lvls) - 1):
        hide = next((t for t, p in frames if _covered(p, lvls[k_ + 1])), None)
        if hide is not None:
            js.append(f'tl.set("{q}l.v{k_}",{{opacity:0}},{_f(hide)});')
    t_disk = next((t for t, p in frames if _in_disk(p)), None)       # the globe fills the page: the stars and the rim are gone
    js.append(f'tl.fromTo("{q}st",{{scale:1}},{{scale:1.12,duration:{_f(max(0.2, (t_disk or stop) - t0))},ease:"none"}},{_f(t0)});')
    if t_disk is not None:
        js.append(f'tl.to("{q}st",{{opacity:0,duration:0.35,ease:"power1.in"}},{_f(max(t0, t_disk - 0.35))});')
        js.append(f'tl.to("{q}atm",{{opacity:0,duration:0.3,ease:"power1.in"}},{_f(max(t0, t_disk - 0.3))});')
    # ---- map mode: real Florida becomes our Leonida map (its coastline traced on in the accent, the satellite darkened)
    mapsvg = ""
    if mode == "map":
        s_end = W / span
        d = _leonida_world(pl)
        mapsvg = (f'<svg class="gtu-dive-mp" width="1" height="1" viewBox="0 0 1 1">'
                  f'<rect class="k" x="-8000" y="-8000" width="16000" height="16000"/>'
                  f'<path class="f" d="{d}"/>'
                  f'<path class="gl" d="{d}" stroke-width="{9.0 / s_end:.3f}"/>'
                  f'<path class="o" d="{d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" stroke-width="{3.2 / s_end:.3f}"/>'
                  f'</svg>')
        js.append(f'tl.fromTo("{q}mp .o",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:1.3,ease:"power2.inOut"}},{_f(tl - 1.05)});')
        js.append(f'tl.fromTo("{q}mp .gl",{{opacity:0}},{{opacity:1,duration:0.6,ease:"power2.out"}},{_f(tl - 0.4)});')
        js.append(f'tl.fromTo("{q}mp .k",{{opacity:0}},{{opacity:0.74,duration:1.0,ease:"power2.inOut"}},{_f(tl - 0.6)});')
        js.append(f'tl.fromTo("{q}mp .f",{{fillOpacity:0}},{{fillOpacity:0.16,duration:0.8,ease:"power2.out"}},{_f(tl - 0.2)});')
    # ---- the pin, its ripples, the place name and the real place under it (page px; the place stays put after the landing)
    px, py = _apply(_xf(*_cam_at(tl, plan)), 0.0, 0.0)
    pal_rgb = _rgb(getattr(ctx, "accent", None)) or (255, 46, 147)
    hi_, lo_, a_ = _hex(_mix(pal_rgb, (255, 255, 255), 0.38)), _hex(_mix(pal_rgb, (0, 0, 0), 0.38)), _hex(pal_rgb)
    ph, pr, pcy = PIN["h"], PIN["r"], PIN["cy"]
    sx = pr * math.sin(math.radians(50))
    sy = pcy + pr * math.cos(math.radians(50))
    body = (f"M0 0 C {-sx * 0.23:.1f} {sy * 0.31:.1f} {-sx * 0.74:.1f} {sy * 0.68:.1f} {-sx:.1f} {sy:.1f} "
            f"A {pr:.0f} {pr:.0f} 0 1 1 {sx:.1f} {sy:.1f} C {sx * 0.74:.1f} {sy * 0.68:.1f} {sx * 0.23:.1f} {sy * 0.31:.1f} 0 0 Z")
    pin = (f'<div class="gtu-dive-p" style="left:{px:.1f}px;top:{py:.1f}px">'
           f'<i class="gtu-dive-sh" style="left:-40px;top:-11px;width:80px;height:22px"></i>'
           f'<i class="gtu-dive-rp r1" style="left:-60px;top:-20px;width:120px;height:40px"></i>'
           f'<i class="gtu-dive-rp r2" style="left:-60px;top:-20px;width:120px;height:40px"></i>'
           f'<svg class="gtu-dive-pb" style="left:-60px;top:{-ph - 12:.0f}px" width="120" height="{ph + 14:.0f}" '
           f'viewBox="-60 {-ph - 12:.0f} 120 {ph + 14:.0f}"><defs><linearGradient id="{eid}pg" x1="0" y1="0" x2="1" y2="1">'
           f'<stop offset="0" stop-color="{hi_}"/><stop offset=".55" stop-color="{a_}"/><stop offset="1" stop-color="{lo_}"/>'
           f'</linearGradient></defs><path d="{body}" fill="url(#{eid}pg)" stroke="rgba(255,255,255,.55)" stroke-width="2"/>'
           f'<circle cx="0" cy="{pcy:.0f}" r="{pr * 0.36:.1f}" fill="#FFFFFF"/>'
           f'<ellipse cx="{-pr * 0.34:.1f}" cy="{pcy - pr * 0.42:.1f}" rx="{pr * 0.32:.1f}" ry="{pr * 0.19:.1f}" fill="#FFFFFF" opacity=".32" '
           f'transform="rotate(-32 {-pr * 0.34:.1f} {pcy - pr * 0.42:.1f})"/>'
           f'</svg></div>')
    # the label: under the pin (shot), or left of it (map: the place sits near the page's right edge)
    lang = VL.current()
    side = mode == "map" and px > W * 0.62
    room = (px - 64 - 96) if side else NAME_W
    fs = U.fit(nm, room, NAME_PX_MAP if mode == "map" else NAME_PX, min_px=NAME_MIN, face=U.BANNER, weight=900) if nm else 0
    if nm and U.text_w(nm, fs, U.BANNER, 900) > room + 0.5:
        print(f"[gtaui] gta_ui_dive at {t0:.2f} s: its name {nm[:40]!r} is too long to fit even at {NAME_MIN} px - left out")
        nm, fs = "", 0
    kfs = KICK_PX
    kls = 0.0 if U.rtl(rl) else 0.3
    if rl:
        kroom = room - 2 * (46 + 18)
        kfs = U.fit(rl, kroom, KICK_PX, min_px=18, face=U.HUD, weight=800, ls=kls)
        if U.text_w(rl, kfs, U.HUD, 800, kls) > kroom + 0.5:
            print(f"[gtaui] gta_ui_dive at {t0:.2f} s: its real place {rl[:40]!r} is too long to fit - left out")
            rl = ""
    nh = fs * 1.14
    nw = U.text_w(nm, fs, U.BANNER, 900) if nm else 0.0
    if side:
        right = px - 64
        n_top = py - pr * 2.6
        k_top = n_top + nh + 4
        box = (right - max(nw, 300) - 40, n_top - 30, right + 30, k_top + kfs * 1.5 + 30)
        nstyle = f"left:0;width:{right:.1f}px;top:{n_top:.1f}px;height:{nh:.1f}px;text-align:right"
        kstyle = f"left:0;width:{right:.1f}px;top:{k_top:.1f}px;height:{kfs * 1.5:.1f}px;text-align:right"
    else:
        n_top = py + 44
        k_top = n_top + nh + 6
        box = (W / 2 - max(nw, 420) / 2 - 80, n_top - 40, W / 2 + max(nw, 420) / 2 + 80, k_top + kfs * 1.5 + 40)
        nstyle = f"left:0;width:{W}px;top:{n_top:.1f}px;height:{nh:.1f}px;text-align:center"
        kstyle = f"left:0;width:{W}px;top:{k_top:.1f}px;height:{kfs * 1.5:.1f}px;text-align:center"
    label = (f'<div class="gtu-dive-sc" style="left:{box[0]:.0f}px;top:{box[1]:.0f}px;width:{box[2] - box[0]:.0f}px;'
             f'height:{box[3] - box[1]:.0f}px"></div>') if (nm or rl) else ""
    if nm:
        nd = ' dir="rtl"' if U.rtl(nm) else ""
        label += (f'<div class="gtu-dive-nw" style="{nstyle}"><span class="gtu-dive-nm" style="font-size:{fs}px"{nd}>{U.esc(nm)}</span>'
                  f'</div>')
    if rl:
        kd = ' dir="rtl"' if U.rtl(rl) else ""
        label += (f'<div class="gtu-dive-kw" style="{kstyle}"><span class="gtu-dive-kk" style="font-size:{kfs}px"{kd}>'
                  f'<b></b><span>{U.esc(rl)}</span><b></b></span></div>')
    cr = _text(CREDIT_SHORT if credit is None else credit, 60)
    extra = f'<div class="gtu-dive-cr">{U.esc(cr)}</div>' if cr else ""
    if mode == "map":
        lab = _text(chip, 60) or CHIP.get(str(lang or "en")[:2], CHIP["en"])
        extra += U.chip(lab, cls="gtu-dive-chip", style="left:96px;bottom:72px;opacity:0")
    ctx.clip(f'<div class="gtu-dive-sky"></div>{_stars(eid)}<div class="gtu-dive-w" id="{eid}w">{"".join(world)}{mapsvg}</div>'
             f'<div class="gtu-dive-vg"></div>{label}{pin}{extra}', t0, end + 0.05 - t0, 13, cls="gtu-dive", eid=eid,
             style="position:absolute;inset:0")
    # ---- the landing
    js.append(f'tl.fromTo("{q}pb",{{y:-230,opacity:0}},{{y:0,opacity:1,duration:0.3,ease:"power2.in"}},{_f(tl - 0.3)});')
    js.append(f'tl.fromTo("{q}pb",{{scaleX:1,scaleY:1}},{{scaleX:1.12,scaleY:0.8,duration:0.07,ease:"power2.out",'
              f'transformOrigin:"60px {ph + 12:.0f}px"}},{_f(tl)});')
    js.append(f'tl.fromTo("{q}pb",{{scaleX:1.12,scaleY:0.8}},{{scaleX:1,scaleY:1,duration:0.38,ease:"back.out(3)",immediateRender:false,'
              f'transformOrigin:"60px {ph + 12:.0f}px"}},{_f(tl + 0.07)});')
    js.append(f'tl.fromTo("{q}sh",{{opacity:0,scale:0.4}},{{opacity:1,scale:1,duration:0.3,ease:"power2.out"}},{_f(tl - 0.12)});')
    for r_, d_ in (("r1", 0.0), ("r2", 0.13)):
        js.append(f'tl.fromTo("{q}rp.{r_}",{{opacity:0.95,scale:0.3}},{{opacity:0,scale:1.9,duration:0.62,ease:"power2.out",'
                  f'immediateRender:false}},{_f(tl + d_)});')
    if nm or rl:
        js.append(f'tl.fromTo("{q}sc",{{opacity:0}},{{opacity:1,duration:0.35,ease:"power2.out"}},{_f(tl - 0.1)});')
    if nm:
        js.append(f'tl.fromTo("{q}nm",{{yPercent:108,scale:0.94}},{{yPercent:0,scale:1,duration:0.34,ease:"expo.out"}},{_f(tl + 0.04)});')
    if rl:
        js.append(f'tl.fromTo("{q}kk",{{yPercent:112}},{{yPercent:0,duration:0.3,ease:"expo.out"}},{_f(tl + 0.13)});')
        js.append(f'tl.fromTo("{q}kk b",{{scaleX:0.15}},{{scaleX:1,duration:0.3,ease:"expo.out"}},{_f(tl + 0.16)});')
    if mode == "map":
        js.append(f'tl.fromTo("#{eid} .gtu-dive-chip",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{_f(tl + 0.3)});')
    # ---- the hand-off: the satellite fades into the shot's own footage, the pin pops away, the name stays to the cut
    if handoff:
        th = plan["th"]
        js.append(f'tl.to("#{eid}w,{q}sky,{q}st,{q}vg",{{opacity:0,duration:{_f(FADE)},ease:"power2.inOut"}},{_f(th)});')
        js.append(f'tl.to("#{eid}",{{backgroundColor:"rgba(2,4,10,0)",duration:{_f(FADE)},ease:"power2.inOut"}},{_f(th)});')
        js.append(f'tl.to("{q}pb,{q}sh",{{scale:0,opacity:0,duration:0.22,ease:"back.in(2)"}},{_f(th)});')
        js.append(f'tl.to("{q}cr",{{opacity:0,duration:0.3,ease:"power1.in"}},{_f(th)});')
        if nm or rl:
            js.append(f'tl.to("{q}sc",{{opacity:0.75,duration:{_f(FADE)},ease:"power2.inOut"}},{_f(th)});')
    js.append(f'tl.set("#{eid}",{{opacity:0}},{_f(end)});')     # off at its own cut (gtakit.exit, not held): nothing of it over the
    ctx.js.append(U.script("".join(js)))                         # next shot - its clip runs 0.05 s past the cut by the house rule
    return eid


def _stars(eid):
    """the starfield behind the globe: seeded dots (U.rand) - the same on every render"""
    dots = []
    for i in range(210):
        x, y = U.rand(eid, "sx", i) * W, U.rand(eid, "sy", i) * H
        r = 0.5 + 1.25 * U.rand(eid, "sr", i) ** 3
        o = 0.25 + 0.7 * U.rand(eid, "so", i)
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#FFFFFF" opacity="{o:.2f}"/>')
    return f'<svg class="gtu-dive-st" viewBox="0 0 {W} {H}">{"".join(dots)}</svg>'


# ================================================================================================ its turn in the demo reel
def demo(D):
    """the dive on the official pack's Vice City aerial (Trailer 1, 2.67-5.0 s: the waterfront skyline and highway at sunset),
    slowed so its moment is what shows after the hand-off; the narrator says the place so the pin lands on it. No pack on this PC:
    the turn is left out (said) and the reel goes on"""
    try:
        clip = D.clip("dive_vice_city", "trailer1", 2.72, 6.3, slow=2.95)   # (6.4 s at 2.95x slower = 2.17 s of source: 2.72-4.89 s,
        #                                                                       inside the moment 2.67-5.0 - no frame of the next shot)
    except SystemExit as e:
        print(f"[gtaui] gta_ui_dive: no demo turn - {e}")
        return
    a = D.foot(clip, 6.3)
    D.say("Vice City is Miami", a + 3.55, 0.34)
    D.call(gta_ui_dive, a, 6.35, bg=clip, game_name="VICE CITY", real="MIAMI, FLORIDA")


def cli(argv):
    if argv[:1] == ["prepare"]:
        for pl in PLACES:
            for mode in ("shot", "map"):
                m = levels(pl, mode)
                print(f"[gtaui] gta_ui_dive {pl} ({mode}): {len(m['levels'])} levels ready" + ("" if m.get("weld") else " - " + m["note"]))
    else:
        print(__doc__)


if __name__ == "__main__":
    import sys
    from studio.progress import live_output
    live_output()
    from studio.gtaui import dive as _dv                 # (python -m runs this file as __main__: the one copy studio.motion imports)
    _dv.cli(sys.argv[1:])
