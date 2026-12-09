# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Country maps for map templates: NASA Blue Marble (topo + bathymetry, public domain) + Natural Earth borders (public domain).

  layers = render("australia_v1", ["Australia"], center=(134, -27), span=48)          # span = degrees of longitude across 1920 px
  layers["base"], layers["lit"], layers["meta"]  -> dark map jpg, lit country png (transparent elsewhere), projection json
  xy(meta, lon, lat) -> pixel on the rendered canvas

Files: library/maps/bluemarble_bathy_21600.jpg (falls back to bluemarble_5400.jpg), library/maps/geo/countries50m.geojson.
Renders are cached in library/maps/cache/<key>_*.

(RI3 SC3) Places by NAME for Rona Studio's place scenes - the planner writes names, never coordinates:
  resolve_country("Britain") -> "United Kingdom" (names and spoken forms only: never an ISO code - 'in', 'it', 'us' are words)
  resolve_pin("Texas", ["United States of America"]) -> {"name", "lon", "lat", "country"} (an admin-1 region of a scene country)
  place_args(names) -> the render's arguments (the frame: place_view) | cached(names) -> the cache files or None (never decodes)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "library", "maps")
CACHE = os.path.join(MAPS, "cache")
_SRC = {}          # (RI3 SC3) the decoded picture per JPEG draft scale (1 = full size)
_GEO = None
_FEAT = None       # (RI3 SC3) the countries file, parsed once (_geo and _names read it)

TINTS = {"native": None, "red": (214, 72, 58), "gold": (233, 170, 60), "green": (70, 160, 90), "blue": (60, 120, 220)}


def _src(scale=1):
    """the Blue Marble picture decoded at 1/scale (JPEG draft: 2 -> 10800 x 5400, ~175 MB; 4 -> 5400 x 2700) - kept for this process.
    (RI3 SC3) Pillow's decompression-bomb cap is lifted for THIS open only (it stayed off for the whole process: every later picture had
    no cap - the dive.py review), and an RGB picture is used as decoded: its .convert("RGB") made a second full copy (700 MB more)"""
    scale = scale if scale in (1, 2, 4, 8) else 1
    if scale not in _SRC:
        from PIL import Image
        p = os.path.join(MAPS, "bluemarble_bathy_21600.jpg")
        if not os.path.exists(p):
            p = os.path.join(MAPS, "bluemarble_5400.jpg")
        keep = Image.MAX_IMAGE_PIXELS
        Image.MAX_IMAGE_PIXELS = None
        try:
            im = Image.open(p)
            if scale > 1:
                im.draft("RGB", (im.size[0] // scale, im.size[1] // scale))
            im.load()                                    # (Pillow closes the file once a picture opened by name is loaded)
        finally:
            Image.MAX_IMAGE_PIXELS = keep
        _SRC[scale] = im if im.mode == "RGB" else im.convert("RGB")
    return _SRC[scale]


def _features():
    global _FEAT
    if _FEAT is None:
        with open(os.path.join(MAPS, "geo", "countries50m.geojson"), encoding="utf-8") as fh:
            _FEAT = json.load(fh)["features"]
    return _FEAT


def _geo():
    global _GEO
    if _GEO is None:
        _GEO = {}
        for f in _features():
            p = f["properties"]
            for k in ("ADMIN", "NAME", "NAME_LONG", "ISO_A2", "ISO_A3", "ADM0_A3"):
                v = p.get(k)
                if v and v != "-99":
                    _GEO.setdefault(str(v).lower(), f["geometry"])
        _GEO.setdefault("usa", _GEO.get("united states of america"))
        _GEO.setdefault("uk", _GEO.get("united kingdom"))
    return _GEO


def country_geom(name):
    g = _geo().get(name.lower())
    if not g:
        raise KeyError(f"unknown country: {name}")
    return g


def _rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        yield poly[0]                     # outer ring only (holes are lakes; fine for a highlight)


def _area(ring):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))) / 2


def bbox(names, keep=0.04):
    """bounding box of the main land of each country (rings smaller than `keep` x the largest ring are ignored)"""
    xs, ys = [], []
    for n in names:
        rings = list(_rings(country_geom(n))); big = max(_area(r) for r in rings)
        for ring in rings:
            if _area(ring) >= big * keep:
                xs += [p[0] for p in ring]; ys += [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def auto_view(names, pad=0.18):
    """centre + longitude span that frames the countries in 16:9 (mainland-weighted: tiny far islands are ignored)"""
    x0, y0, x1, y1 = bbox(names)
    if x1 - x0 > 180:                    # crosses the antimeridian (Russia, USA with Alaska ...): use the biggest ring
        big = max((r for n in names for r in _rings(country_geom(n))), key=len)
        x0, x1 = min(p[0] for p in big), max(p[0] for p in big); y0, y1 = min(p[1] for p in big), max(p[1] for p in big)
    lat_c = (y0 + y1) / 2; c = math.cos(math.radians(lat_c))
    span_x = (x1 - x0) * (1 + 2 * pad)
    span_y = (y1 - y0) * (1 + 2 * pad)
    span = max(span_x, span_y * 16 / 9 / c)
    return ((x0 + x1) / 2, lat_c), span


def meta_for(center, span, w=1920, h=1080):
    lon_c, lat_c = center
    c = math.cos(math.radians(lat_c))
    kx = w / span; ky = kx / c            # px per degree lon / lat
    return {"lon_c": lon_c, "lat_c": lat_c, "kx": kx, "ky": ky, "w": w, "h": h}


def xy(meta, lon, lat):
    return (round((lon - meta["lon_c"]) * meta["kx"] + meta["w"] / 2), round((meta["lat_c"] - lat) * meta["ky"] + meta["h"] / 2))


def centroid(name, meta):
    """label anchor: area-weighted centroid of the largest ring, in canvas pixels"""
    ring = max(_rings(country_geom(name)), key=len)
    pts = [xy(meta, *p) for p in ring]
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        f = x0 * y1 - x1 * y0; a += f; cx += (x0 + x1) * f; cy += (y0 + y1) * f
    if abs(a) < 1e-6:
        return pts[0]
    return round(cx / (3 * a)), round(cy / (3 * a))


def _sig(names, center, span, tint="native", dim=0.30, w=1920, h=1080, others=None, scale=1):
    """a render's cache signature - (RI3 SC3) the same as before for scale 1 (every cached map on a PC keeps its file name); a draft
    scale is its own picture"""
    s = hashlib.md5(json.dumps(["aug", names, center, span, tint, dim, w, h, others], sort_keys=True).encode()).hexdigest()[:10]
    return s if scale == 1 else f"{s}s{scale}"


def _put(p, write):
    """(RI3 SC3) a cache file written whole: to a temporary name, then moved over (two builds rendering one map never leave half a
    file under the real name)"""
    t = f"{p}.{os.getpid()}.tmp"
    try:
        write(t)
        os.replace(t, p)
    finally:
        if os.path.exists(t):
            os.remove(t)


def render(key, names, center=None, span=None, tint="native", dim=0.30, w=1920, h=1080, others=None, scale=1):
    """dark base + lit layer for `names` (list). others: [(name, tint, strength 0-1)] lit more softly (neighbours). (RI3 SC3) scale: the
    picture's JPEG draft scale (1 = full size, the default of every caller)"""
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
    scale = scale if scale in (1, 2, 4, 8) else 1        # (its name and its picture always agree)
    if center is None or span is None:
        c0, s0 = auto_view(names)
        center = center or c0; span = span or s0
    sig = _sig(names, center, span, tint, dim, w, h, others, scale)
    os.makedirs(CACHE, exist_ok=True)
    out = {k: os.path.join(CACHE, f"{key}_{sig}_{k}{ext}") for k, ext in (("base", ".jpg"), ("lit", ".png"), ("meta", ".json"))}
    meta = meta_for(center, span, w, h)
    if all(os.path.exists(p) for p in out.values()):
        return out
    src = _src(scale); S = src.size[0] / 360.0
    # canvas pixel -> lon/lat -> source pixel (affine)
    lon_l = meta["lon_c"] - (w / 2) / meta["kx"]; lat_t = meta["lat_c"] + (h / 2) / meta["ky"]
    sx0 = (lon_l + 180) * S; sy0 = (90 - lat_t) * S
    a = S / meta["kx"]; e = S / meta["ky"]
    bx0, by0 = max(int(sx0) - 4, 0), max(int(sy0) - 4, 0)
    bx1, by1 = min(int(sx0 + w * a) + 4, src.size[0]), min(int(sy0 + h * e) + 4, src.size[1])
    bx0, bx1 = int(sx0) - 4, int(sx0 + w * a) + 4               # may run past +-180 deg: wrap around
    crop = Image.new("RGB", (bx1 - bx0, by1 - by0))
    x = bx0
    while x < bx1:
        sxw = x % src.size[0]; n = min(src.size[0] - sxw, bx1 - x)
        crop.paste(src.crop((sxw, by0, sxw + n, by1)), (x - bx0, 0)); x += n
    img = crop.transform((w, h), Image.AFFINE, (a, 0, sx0 - bx0, 0, e, sy0 - by0), resample=Image.BICUBIC)
    # base: night-dark, slightly cool
    base = ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(0.75)).enhance(dim)
    base = Image.blend(base, Image.new("RGB", (w, h), (4, 10, 24)), 0.18)
    _put(out["base"], lambda t: base.save(t, "JPEG", quality=90))

    def mask_of(name):
        m = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(m)
        for ring in _rings(country_geom(name)):
            k = round((meta["lon_c"] - ring[0][0]) / 360.0) * 360.0   # (RI3 SC3: a ring moved WHOLE the short way round the frame's
            pts = [xy(meta, p[0] + k, p[1]) for p in ring]         #  centre - Fiji in a frame across the date line is lit; k = 0 for
            #                                                         every ring of a frame that does not cross it: as before)
            if max(abs(x) for x, _ in pts) > w * 6:
                continue
            d.polygon([(x * 2, y * 2) for x, y in pts], fill=255)
        return m.resize((w, h), Image.LANCZOS)

    lit = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hot = ImageEnhance.Contrast(ImageEnhance.Color(ImageEnhance.Brightness(img).enhance(1.12)).enhance(1.35)).enhance(1.08)
    for name, tn, strength in [(n, tint, 1.0) for n in names] + list(others or []):
        m = mask_of(name)
        col = hot
        if TINTS.get(tn):
            col = Image.blend(hot, ImageChops.multiply(hot.convert("RGB"), Image.new("RGB", (w, h), TINTS[tn])).point(lambda v: min(255, int(v * 1.9))), 0.55)
        layer = col.convert("RGBA"); layer.putalpha(m.point(lambda v: int(v * strength)))
        lit = Image.alpha_composite(lit, layer)
        # white rim + soft glow
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m.filter(ImageFilter.MinFilter(3)))
        glow = edge.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 0.9 * strength)))
        g = Image.new("RGBA", (w, h), (255, 255, 255, 0)); g.putalpha(glow); lit = Image.alpha_composite(lit, g)
        rim = Image.new("RGBA", (w, h), (255, 255, 255, 0)); rim.putalpha(edge.point(lambda v: int(min(255, v * 1.2) * (0.9 if strength >= 1 else 0.5))))
        lit = Image.alpha_composite(lit, rim)
    _put(out["lit"], lambda t: lit.save(t, "PNG"))

    def _meta(t):
        with open(t, "w") as fh:
            json.dump(dict(meta, names=names, center=list(center), span=span), fh)
    _put(out["meta"], _meta)                             # (the meta file last: the three exist only once all are whole)
    return out


# ================================================================================================ (RI3 SC3) places by name
ALIASES = {"usa": "United States of America", "u.s": "United States of America", "u.s.a": "United States of America",
           "america": "United States of America", "united states": "United States of America",
           "uk": "United Kingdom", "u.k": "United Kingdom", "britain": "United Kingdom", "great britain": "United Kingdom",
           "england": "United Kingdom", "scotland": "United Kingdom", "wales": "United Kingdom", "northern ireland": "United Kingdom",
           "holland": "Netherlands", "burma": "Myanmar", "turkiye": "Turkey", "t\u00fcrkiye": "Turkey",
           "dr congo": "Democratic Republic of the Congo", "drc": "Democratic Republic of the Congo",
           "congo-kinshasa": "Democratic Republic of the Congo", "congo-brazzaville": "Republic of the Congo",
           "cote d'ivoire": "Ivory Coast", "uae": "United Arab Emirates", "macau": "Macao S.A.R", "cape verde": "Cabo Verde",
           "bosnia": "Bosnia and Herzegovina", "viet nam": "Vietnam", "eire": "Ireland",
           "czech republic": "Czechia", "timor-leste": "East Timor", "swaziland": "eSwatini", "macedonia": "North Macedonia"}
#   (spoken / written forms -> the map's own country name, Natural Earth's ADMIN; never a bare "us" - "took us" is no country)
PLACE_SPAN = (30.0, 90.0)   # a place scene's longitude span: a tiny country sits in its region (never blurred), a giant one is
#                             framed on its own label point
PLACE_SPAN_MULTI = 150.0    # several countries may need more (the USA and Mexico); beyond it they are framed on their label points
#                             (the USA and Canada need ~140 even so; the USA and Japan ~190: refused)
AMBIGUOUS = {"congo", "korea"}   # (two countries each - never a guess: the planner writes which one)
_NAMES = None
_ADM1 = None


def _key(s):
    """a name as the index holds it: lower case, one kind of apostrophe, single spaces, no leading "the", no trailing dot ("U.S." ->
    "u.s", "The Bahamas" -> "bahamas")"""
    s = re.sub(r"\s+", " ", str(s or "").lower().replace("\u2019", "'")).strip().strip(".").strip()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))   # (Sao Paulo = São Paulo)
    return s[4:] if s.startswith("the ") else s


def _names():
    """lower-cased country name -> (ADMIN, ADM0_A3, LABEL_X, LABEL_Y): Natural Earth's ADMIN / NAME / NAME_LONG / FORMAL_EN and the
    ALIASES - never an ISO code ('in', 'it', 'be', 'us' are everyday words a narrator says)"""
    global _NAMES
    if _NAMES is None:
        idx = {}
        for f in _features():
            p = f["properties"]
            row = (p.get("ADMIN"), p.get("ADM0_A3"), p.get("LABEL_X"), p.get("LABEL_Y"))
            for k in ("ADMIN", "NAME", "NAME_LONG", "FORMAL_EN"):
                v = p.get(k)
                if isinstance(v, str) and v and v != "-99":
                    idx.setdefault(_key(v), row)
        for a, t in ALIASES.items():
            if _key(t) in idx:
                idx.setdefault(_key(a), idx[_key(t)])
        _NAMES = idx
    return _NAMES


def resolve_country(label):
    """(RI3 SC3) a country as a line names it -> the map's own name (Natural Earth ADMIN); KeyError when the map has no such country"""
    if _key(label) in AMBIGUOUS:
        raise KeyError(f"two countries are called {str(label)[:40]} - name which one")
    r = _names().get(_key(label))
    if not r or not r[0]:
        raise KeyError(f"unknown country: {str(label)[:40]}")
    return r[0]


def _in_rings(lon, lat, rings):
    """a point inside one of the rings (even-odd rule, the outer rings only)"""
    for ring in rings:
        if not (min(p[0] for p in ring) <= lon <= max(p[0] for p in ring) and min(p[1] for p in ring) <= lat <= max(p[1] for p in ring)):
            continue
        inside = False
        for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
            if (y0 > lat) != (y1 > lat) and lon < (x1 - x0) * (lat - y0) / ((y1 - y0) or 1e-12) + x0:
                inside = not inside
        if inside:
            return True
    return False


def _adm1():
    """lower-cased admin-1 name / name_en (NEVER its postal code: IN / OR / ME / OK / LA are words) -> [(name, ADM0_A3, lon, lat)],
    each region's label point - only the regions whose label point lies inside their own country (Natural Earth's 50m admin-1:
    294 regions of 9 countries - Russia, the USA, India, Indonesia, China, Brazil, Canada, Australia, South Africa)"""
    global _ADM1
    if _ADM1 is None:
        a = json.load(open(os.path.join(MAPS, "geo", "admin1_50m.geojson"), encoding="utf-8"))
        by_a3 = {}
        for r in _names().values():
            if r[1] and r[0]:
                by_a3.setdefault(r[1], r[0])
        idx = {}
        for f in a["features"]:
            p = f["properties"]
            a3, lon, lat, nm = p.get("adm0_a3"), p.get("longitude"), p.get("latitude"), p.get("name")
            if not (isinstance(nm, str) and nm and isinstance(lon, (int, float)) and isinstance(lat, (int, float)) and a3 in by_a3):
                continue
            if not _in_rings(lon, lat, list(_rings(country_geom(by_a3[a3])))):
                continue                                 # (its label point off its own land: Maluku's, Sakhalin's)
            area = p.get("area_sqkm") if isinstance(p.get("area_sqkm"), (int, float)) else 0
            if area <= 0:                                # (no area in the file: its land on the ground, from its own rings)
                area = max((_area(r) * math.cos(math.radians(lat)) for r in _rings(f["geometry"])), default=0)
            for v in {nm, p.get("name_en")}:
                if isinstance(v, str) and v:
                    idx.setdefault(_key(v), []).append((nm, a3, float(lon), float(lat), float(area)))
        _ADM1 = idx
    return _ADM1


def resolve_pin(label, countries):
    """(RI3 SC3) a state / province / region named `label` inside one of `countries` (map names) -> {"name", "lon", "lat", "country"}
    - its label point -, or None: no such region, a region of another country (Georgia the US state when the scene's only country is
    Georgia), or one name two regions of the scene's countries share"""
    want = set()
    for c in countries or []:
        try:
            want.add(_names()[_key(resolve_country(c))][1])
        except KeyError:
            pass
    hits = [r for r in _adm1().get(_key(label), []) if r[1] in want]
    exact = [r for r in hits if _key(r[0]) == _key(label)]   # (its own name first: Washington the state, never DC - whose
    hits = exact or hits                                     #  English name it is)
    if len({(r[1], r[2], r[3]) for r in hits}) > 1:
        hits = sorted(hits, key=lambda r: r[4])            # (two by the same English name: the smaller one - Moscow the city,
        if hits[0][4] <= 0 or hits[0][4] == hits[1][4]:    #  never the oblast round it; a tie or no area: no guess)
            return None
    if not hits:
        return None
    n, a3, lon, lat = hits[0][:4]
    return {"name": n, "lon": lon, "lat": lat, "country": a3}


def in_view(lon, lat, center, span, w=1920, h=1080, margin=60):
    """(RI3 SC3) a point inside a place frame - its longitude taken the short way round the frame's centre - at least `margin` px from
    every edge (a pin's head and its label fit): Alaska / Hawaii are off the USA's frame, Kamchatka off Russia's"""
    meta = meta_for(center, span, w, h)
    lon = lon + round((meta["lon_c"] - lon) / 360.0) * 360.0
    x, y = xy(meta, lon, lat)
    return margin <= x <= w - margin and margin <= y <= h - margin


def _mainland(name):
    """a country's main land, longitudes unwrapped across the antimeridian: its largest ring by ground area plus the rings of at least
    a fifth of it (never Alaska / Hawaii for the USA, never an overseas department for France)"""
    out = []
    for ring in _rings(country_geom(name)):
        xs = [p[0] for p in ring]
        if max(xs) - min(xs) > 180:                     # (a ring across the antimeridian: Russia's Chukotka, Fiji)
            ring = [((x + 360) if x < 0 else x, y) for x, y in ring]
        lat = sum(p[1] for p in ring) / len(ring)
        out.append((_area(ring) * math.cos(math.radians(lat)), ring))
    big = max(a for a, _ in out)
    return [r for a, r in out if a >= big * 0.2]


def place_view(names, pad=0.18):
    """(RI3 SC3) the frame of a place scene: its countries' main land (_mainland), padded to 16:9, the longitude span held to
    PLACE_SPAN - one country too wide for it (Russia, Canada) is framed on its own label point; countries that cannot share one
    frame (the USA and Japan) -> ValueError. -> ((lon, lat), span)"""
    names = list(names or [])
    if not names:
        raise ValueError("no country")
    pts = [p for n in names for r in _mainland(n) for p in r]
    xs = [p[0] for p in pts]
    if max(xs) - min(xs) > 180:                         # (countries on both sides of the antimeridian: the narrower way round)
        xs2 = [(x + 360) if x < 0 else x for x in xs]
        if max(xs2) - min(xs2) < max(xs) - min(xs):
            xs = xs2
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    lat_c = (y0 + y1) / 2
    c = max(math.cos(math.radians(lat_c)), 0.2)
    span = max((x1 - x0) * (1 + 2 * pad), (y1 - y0) * (1 + 2 * pad) * 16 / 9 / c)
    lo, hi = PLACE_SPAN
    if span > (hi if len(names) == 1 else PLACE_SPAN_MULTI):
        labels = [_names()[_key(resolve_country(n))] for n in names]
        if len(names) == 1:
            lon_c, lat_c = float(labels[0][2]), float(labels[0][3])
            return (round(((lon_c + 180) % 360) - 180, 3), round(lat_c, 3)), hi
        lx = [float(r[2]) for r in labels]               # (several: framed on their own label points, each with 8 degrees round
        if max(lx) - min(lx) > 180:                      #  it - Russia and Ukraine, the USA and Canada)
            lx2 = [(x + 360) if x < 0 else x for x in lx]
            lx = lx2 if max(lx2) - min(lx2) < max(lx) - min(lx) else lx
        ly = [float(r[3]) for r in labels]
        x0, x1, y0, y1 = min(lx) - 8, max(lx) + 8, min(ly) - 8, max(ly) + 8
        lat_c = (y0 + y1) / 2
        c = max(math.cos(math.radians(lat_c)), 0.2)
        span = max((x1 - x0) * (1 + 2 * pad), (y1 - y0) * (1 + 2 * pad) * 16 / 9 / c)
        if span > PLACE_SPAN_MULTI:
            raise ValueError("these countries are too far apart for one map")
    lon_c = ((((x0 + x1) / 2) + 180) % 360) - 180
    return (round(lon_c, 3), round(lat_c, 3)), round(max(span, lo), 3)


def place_args(names):
    """(RI3 SC3) a place scene's map: its countries by map name, sorted (one map for any order) -> the render's arguments"""
    ns = sorted({resolve_country(n) for n in names or []})
    center, span = place_view(ns)
    return {"key": "place", "names": ns, "center": [center[0], center[1]], "span": span, "tint": "native", "dim": 0.30,
            "w": 1920, "h": 1080, "others": None}


def cached(names):
    """(RI3 SC3) the cached map of a place scene -> {"base", "lit", "meta", "scale"} or None - NEVER decodes the picture (the page build
    only looks here; the decode is the 'scenes maps' step's). The sharpest one cached wins"""
    a = place_args(names)
    for scale in (1, 2, 4, 8):
        sig = _sig(a["names"], a["center"], a["span"], a["tint"], a["dim"], a["w"], a["h"], a["others"], scale)
        out = {k: os.path.join(CACHE, f"{a['key']}_{sig}_{k}{ext}") for k, ext in (("base", ".jpg"), ("lit", ".png"), ("meta", ".json"))}
        if all(os.path.isfile(p) for p in out.values()):
            return dict(out, scale=scale)
    return None


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import sys
    r = render("test", sys.argv[1:] or ["Australia"], tint="red")
    m = json.load(open(r["meta"])); print(r, centroid((sys.argv[1:] or ["Australia"])[0], m))
