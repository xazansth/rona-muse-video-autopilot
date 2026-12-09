# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d people: realistic FACELESS clothed people (suit + tie, overcoat, shirt, skirt suit, sweater ...) built offline from
MakeHuman CC0 data into rigged .glb files whose skeleton plays the 86 Quaternius UAL animations (library/3d/human) by bone name.

  python -m studio.doc3d.people list                       every look: outfit / sex / clothes / hair + whether its .glb is here
  python -m studio.doc3d.people build [<look> ...|all]     (re)build looks -> library/3d/people/<look>.glb (~10 s each)
  python -m studio.doc3d.people fetch [<look> ...|all]     only download the CC0 source data those looks need
  python -m studio.doc3d.people lock                       write sources.lock.json (sha256 of every source file, after checking them)

WHAT SHIPS: library/3d/people/<look>.glb (in git, 4-8 MB each since the strand-card hair, licence.txt beside them; before a push the
branch is squashed so only the final .glb files are in its history: tools/squash_people_glb.sh) - a member's PC never builds anything;
the doc3d build copies the looks a doc uses into hf/assets/people/. The SOURCE data (library/3d/people/src/, git-ignored, ~25 MB for
the catalogue) is downloaded only when someone builds a look, on first use:
  MPFB2 bundled assets - the hm08 base mesh, macro body targets, the "game_engine" rig + weights (Unreal bone names):
    https://raw.githubusercontent.com/makehumancommunity/mpfb2/<MPFB_SHA: a pinned commit>/<path>
  MakeHuman asset packs - clothes, hair, shoes: https://files.makehumancommunity.org/asset_packs/<pack>/<pack>_cc0.zip, read with
    HTTP range requests: only the items a look uses come down (a few MB), never the whole 280 MB system pack.
  Every downloaded file is checked against library/3d/people/sources.lock.json (sha256, in git): an upstream change stops the build;
  only data files (DATA_EXT) are extracted, never a path outside the item's folder.
LICENCE: all CC0 1.0 (MPFB2 LICENSE.md section C: base mesh, targets, rigs, clothes ... "released under CC0 1.0 Universal", no claim
on output; every item of the 4 packs is "license": "CC0" in its pack manifest; the system assets' files say "explicitly released as
CC0"). Only DATA files are read, by this module's own code - no MakeHuman / MPFB program code, nothing executed. Not used: the
t-shirts printed with the MakeHuman logo (male_casualsuit01/02/04, female_casualsuit01/02); the portrait cameo brooch in the
toigo_female_suit atlas is painted over. No face is ever made: eyes / brows, nose and mouth are replaced by a smooth blank surface.

HOW (no Blender, no MakeHuman app, numpy + scipy + Pillow only):
 * body: base mesh + macro targets (sex, age 25-90, weight, muscle, height, proportions, race) -> metres, feet at 0
 * clothes / hair / shoes: .mhclo = every vertex is 3 body vertices x weights + an offset; skinned with the body's weights; body skin
   under the clothes is removed (the clothes' delete list, or the skin a cloth lies on)
 * skeleton: every game_engine bone takes the UAL mannequin's WORLD rest rotation turned onto the MakeHuman bone direction, so a UAL
   clip's local rotations give the same pose (the runtime keeps only rotations + the pelvis height x extras.hipScale)
 * faceless: a thin-plate surface fitted to the forehead / cheeks / jaw replaces the eyes, brows, nose and mouth (+ their pockets)
 * garment regions (for doc.json "colors": jacket / pants / shirt / tie): each cloth's UV islands are classed from where they sit on
   the body and their colour (a shirt + tie painted on one island are split by colour); a small RGBA mask (r jacket, g pants,
   b shirt, a = 1 - tie) is stored in the .glb (material extras.mask = texture index) + each region's mean linear colour
 * an overcoat = the suit + a coat skirt made from MakeHuman's skirt helper, with a twill wool texture drawn here
A look's spec keys: sex, age (.5 = 25 y .. 1 = 90 y), weight, muscle, height, proportions, race {"caucasian": 1}, clothes [...],
hair, coat {top, bottom, flare, off0, off1, repeat, lap}, upper ("jacket" | "shirt": what the main garment is called), roles {item: region},
patch {item: [[x0, y0, x1, y1, [r, g, b]]]} (atlas paint-over, UV fractions, y down), defaults {region: "#hex"} (the colour a region
takes when doc.json names none), face {...} (blank-face tuning), tex (1024).
ROUND 2 (2026-10-25): * hair = a strand-card cut grown by studio/doc3d/hair.py ("side", "side_r", "seventies", "crop", "bob", "bun",
"long", or {"style": ..., any hair.py key}) - our own geometry + strand texture, no outside art; an old MakeHuman hair name still works.
* BODY: every look starts from a slimmer, longer-legged adult (weight .42 / .36, ideal proportions, "height" .62 = longer legs) scaled
to "stature" (1.78 m / 1.65 m); a look's own macro keys win. * inflate {item: dm} = an outer garment pushed off the one under it (a
sweater over the trouser waistband). * the blank face is smoothed with the jaw / chin band (face keys "taubin" 8, "mu" 0, "chinCut" .3,
"rings" 3, "core" 1.05, "nsmooth" 4): no crease under the chin in a close-up. * the overcoat skirt: one wide wool texture round it with
a lapped front edge ("lap": .045 dm).
ROUND 3 (2026-10-26): * face key "chinSoft": 250 (Taubin passes on the whole lower face, weighted by a soft mask; "chinW", "chinMu"): the
chin is rounded - the shelf above it and the crease under it are gone (the folded lip layers ride along with the skin). * "collar": true
= the neck skin grows out to a shirt collar (close_collar: no dark gap, no jagged line). * "pads": .55 = the suit jacket's shoulder
padding cut towards the body (soften_pads; 0 = as modelled). * coat {"top": 2.35 (the waist), "bottom": -3.5 (below the knee), "flare":
.9, "off0": .3, "vent": .42, "ventW": .028, "belt": true, "beltColor"}: the coat skirt starts at the waist over the jacket under a cloth
belt and has a back vent (it read as a kilt). * hair: men's cuts stop at the hairline and above the ears ("below", "earGap"), "side" is
less slick ("sweepBack" .3), new cut "fringe" (casual_m). * normals come from the welded mesh (they broke at every UV seam: hard
light / dark panels on cloth, e.g. a skirt's lap).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import gzip, io, json, os, re, shutil, struct, sys, time, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PEOPLE = os.path.join(ROOT, "library", "3d", "people")
SRC = os.environ.get("DOC3D_PEOPLE_SRC") or os.path.join(PEOPLE, "src")
UAL = os.path.join(ROOT, "library", "3d", "human", "human.glb")
MPFB_SHA = "6ff1eb358f6c1959ced77e79e6dd2406d9a71f49"           # pinned: a fixed commit (2026-10-24), never "master"
MPFB_URL = f"https://raw.githubusercontent.com/makehumancommunity/mpfb2/{MPFB_SHA}/"
LOCK = os.path.join(PEOPLE, "sources.lock.json")                    # sha256 of every source file the catalogue was built from (in git)
DATA_EXT = (".obj", ".mhclo", ".proxy", ".mhmat", ".png", ".jpg", ".json", ".mhw", ".target.gz")   # the only files ever extracted
PACK_URL = "https://files.makehumancommunity.org/asset_packs/{p}/{p}_cc0.zip"
PACKS = ("makehuman_system_assets", "suits01", "shirts01", "pants01")
UA = {"User-Agent": "Rona/1.0 (Rona tool; doc3d people)"}
BODY_N = 13380                                       # hm08: vertices 0..13379 = the body; the rest = helpers / joint cubes

# ------------------------------------------------------------------ the catalogue (doc.json: "outfit" + "sex", or "look": "<id>")
LOOKS = {
    "suit_m":   {"outfit": "suit", "sex": "male", "clothes": ["male_elegantsuit01", "shoes04"], "hair": "side",
                 "note": "dark suit, white shirt, striped tie"},
    "suit2_m":  {"outfit": "suit", "sex": "male", "age": .56, "weight": .48, "clothes": ["toigo_male_suit_3", "shoes03"], "hair": "seventies",
                 "note": "navy suit, light blue shirt, red tie (a 2nd agent / banker)"},
    "coat_m":   {"outfit": "coat", "sex": "male", "age": .62, "weight": .48, "clothes": ["male_elegantsuit01", "shoes03"], "coat": {},
                 "hair": "side_r", "note": "an overcoat over the dark suit"},
    "shirt_m":  {"outfit": "shirt", "sex": "male", "age": .7, "weight": .5, "clothes": ["male_casualsuit03", "shoes01"], "hair": "crop",
                 "upper": "shirt", "defaults": {"shirt": "#d3d0c6"}, "flat": {"shirt": .85}, "shoes": "#2b231d",
                 "note": "an open long-sleeved shirt (plain pale: its stripes flattened) over a t-shirt, jeans, dark shoes"},
    "casual_m": {"outfit": "casual", "sex": "male", "clothes": ["toigo_fisherman_sweater", "toigo_wool_pants", "shoes02"], "hair": "fringe", "inflate": {"toigo_fisherman_sweater": .05},
                 "roles": {"toigo_fisherman_sweater": "jacket", "toigo_wool_pants": "pants"}, "defaults": {"jacket": "#5e4b3b"},
                 "note": "a knit sweater (brown), wool trousers"},
    "skirt_f":  {"outfit": "skirt", "sex": "female", "clothes": ["toigo_female_suit", "shoes04"], "hair": "bun",
                 "patch": {"shoes04": [[.82, 0, 1, .28, [168, 124, 100]]]}, "note": "a skirt suit (jacket, blouse, skirt), stockings, hair pulled back"},
    "suit_f":   {"outfit": "suit", "sex": "female", "age": .55, "clothes": ["toigo_female_double-breasted_suit", "shoes04"], "hair": {"style": "bun", "seed": 3},
                 "note": "a double-breasted trouser suit"},
    "shirt_f":  {"outfit": "shirt", "sex": "female", "age": .6, "clothes": ["female_elegantsuit01", "shoes04"], "hair": "bob",
                 "upper": "shirt", "patch": {"shoes04": [[.82, 0, 1, .28, [168, 124, 100]]]}, "note": "a striped blouse, a grey pencil skirt"},
    "coat_f":   {"outfit": "coat", "sex": "female", "age": .58, "clothes": ["toigo_female_suit", "shoes03"], "coat": {"top": 1.9, "bottom": -3.6, "off0": .3, "off1": .36},
                 "hair": {"style": "bob", "part": -24, "seed": 5}, "patch": {"toigo_female_suit": [], "shoes03": []}, "note": "an overcoat over the skirt suit"},
    "casual_f": {"outfit": "casual", "sex": "female", "age": .52, "clothes": ["toigo_fisherman_sweater", "toigo_wool_pants", "shoes02"], "inflate": {"toigo_fisherman_sweater": .09},
                 "hair": "long", "roles": {"toigo_fisherman_sweater": "jacket", "toigo_wool_pants": "pants"}, "defaults": {"jacket": "#6b4f45"},
                 "note": "a knit sweater (rose brown), wool trousers"},
}
# round 2: the bodies were a bit stocky (average weight, average proportions, short legs under the clothes' bulk): every look now
# starts from a slimmer, longer-legged adult (MakeHuman's own macros: weight under average, ideal proportions, a little taller - the
# runtime scales the figure to its height, so "height" here = longer legs / neck, not a bigger person); a look's own keys win
BODY = {"male": {"weight": .42, "muscle": .56, "height": .62, "proportions": .92},
        "female": {"weight": .36, "muscle": .44, "height": .62, "proportions": .95}}


def body_macro(spec):
    sex = spec.get("sex", "male"); B = dict(BODY.get(sex, {}))
    g = lambda k, d=.5: spec.get(k, B.get(k, d))
    return dict(gender=1.0 if sex == "male" else 0.0, age=g("age"), muscle=g("muscle"), weight=g("weight"), height=g("height"),
                proportions=g("proportions"), race=spec.get("race"))


# an item's role in every look (shoes / hats are never recoloured); everything else is classed island by island
ROLES = {"shoes01": "other", "shoes02": "other", "shoes03": "other", "shoes04": "other", "shoes05": "other", "shoes06": "other",
         "fedora01": "other", "toigo_wool_pants": "pants", "toigo_fisherman_sweater": "jacket"}
# atlas parts painted over everywhere (UV fractions, image y down): no portrait cameo on the women's suit brooch
PATCH = {"toigo_female_suit": [(.755, .305, .975, .545, (24, 24, 28))],     # the cameo becomes a plain jet stone in its gold frame
         "male_casualsuit03": [(.538, .021, .572, .040, (150, 131, 118))]}     # the jeans' leather patch: its word mark painted out
FEMALE = ("skirt", "dress", "blouse")


def look_for(it):
    """a doc.json person -> its catalogue look id, or None = the CC0 mannequin (no "outfit" / "look": the old clay figure)"""
    if it.get("look"):
        return it["look"] if it["look"] in LOOKS else None
    o = it.get("outfit")
    if not o:
        return None
    sex = it.get("sex") or ("female" if o in FEMALE else "male")
    o = {"dress": "skirt", "blouse": "shirt"}.get(o, o)
    for lid, L in LOOKS.items():                                       # the first look of that outfit + sex
        if L["outfit"] == o and L["sex"] == sex:
            return lid
    for lid, L in LOOKS.items():
        if L["outfit"] == o:
            return lid
    return "suit_m"


def glb_path(lid):
    return os.path.join(PEOPLE, lid + ".glb")


# ------------------------------------------------------------------ source data: downloaded on first use (CC0)
def _get(url, rng=None, timeout=120):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    h = dict(UA)
    if rng:
        h["Range"] = f"bytes={rng[0]}-{rng[1]}"
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read()
        except Exception as e:
            if k == 3 or getattr(e, "code", None) == 404:
                raise SystemExit(f"[people] could not download {url} ({e}) - building a look needs the internet (MakeHuman CC0 data)")
            time.sleep(2 + 3 * k)


_LOCK = None


def _verify(rel, data):
    """a downloaded source file against sources.lock.json (sha256): an upstream change stops the build instead of changing the looks"""
    global _LOCK
    import hashlib
    if _LOCK is None:
        _LOCK = json.load(open(LOCK, encoding="utf-8")) if os.path.exists(LOCK) else {}
    want, got = _LOCK.get(rel), hashlib.sha256(data).hexdigest()
    if want and want != got:
        raise SystemExit(f"[people] {rel} changed upstream (sha256 {got[:12]} is not the pinned {want[:12]}) - not used. Check its "
                         f"licence and the looks, then: python -m studio.doc3d.people lock")
    if not want and _LOCK:
        print(f"[people] note: {rel} is new (not in sources.lock.json) - check it, then: python -m studio.doc3d.people lock")


def lock():
    """sources.lock.json = sha256 of every source file under src/ (the MPFB2 data + the MakeHuman pack items the catalogue uses)"""
    import hashlib
    out = {}
    for base, _, files in os.walk(SRC):
        for f in files:
            if f == "licence.txt" or f.endswith(".part"):
                continue
            p = os.path.join(base, f)
            out[os.path.relpath(p, SRC).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    json.dump(dict(sorted(out.items())), open(LOCK, "w", encoding="utf-8"), indent=1)
    print(f"[people] {LOCK}: {len(out)} files")


class _RangeFile(io.RawIOBase):
    """a remote zip read with HTTP range requests (1 MB blocks, cached): zipfile only pulls the central directory + the members asked"""
    BLK = 1 << 20

    def __init__(self, url):
        self.url, self.pos, self.cache = url, 0, {}
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        self.size = int(urllib.request.urlopen(req, timeout=60).headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def _blk(self, i):
        if i not in self.cache:
            a = i * self.BLK; b = min(self.size, a + self.BLK) - 1
            self.cache[i] = _get(self.url, (a, b))
        return self.cache[i]

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos)); out = bytearray()
        while n > 0:
            i, o = divmod(self.pos, self.BLK); chunk = self._blk(i)[o:o + n]
            out += chunk; self.pos += len(chunk); n -= len(chunk)
            if not chunk:
                break
        return bytes(out)

    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)


_ZIPS = {}


def _zip(pack):
    if pack not in _ZIPS:
        _ZIPS[pack] = zipfile.ZipFile(_RangeFile(PACK_URL.format(p=pack)))
    return _ZIPS[pack]


def _pack_licence(pack):
    d = os.path.join(SRC, pack); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "licence.txt")
    if not os.path.exists(p):
        open(p, "w").write(
            f'MakeHuman community asset pack "{pack}" - CC0 1.0 Universal (public domain dedication): any use, commercial / monetised\n'
            f'videos included, no attribution required. Every item is "license": "CC0" in packs/{pack}.json (the pack\'s own manifest).\n'
            f"Source: {PACK_URL.format(p=pack)} (only the items doc3d uses, read with HTTP range requests by studio/doc3d/people.py),\n"
            "licence page https://static.makehumancommunity.org/about/license.html. Only .obj / .mhclo / .proxy / .mhmat / .png / .jpg / .json / .mhw\n"
            "(shoe weights) / .target.gz data files,\n"
            "read by our own code - nothing executed. Not used: the t-shirts printed with the MakeHuman logo.\n")
    return d


_INDEX = {}


def _which_pack(name, kind):
    for pack in PACKS:                                                # already here?
        if os.path.isdir(os.path.join(SRC, pack, kind, name)):
            return pack
    for pack in PACKS:                                                # else: the pack whose manifest lists it
        if pack not in _INDEX:
            mp = os.path.join(SRC, pack, "packs", pack + ".json")
            if not os.path.exists(mp):
                os.makedirs(os.path.dirname(mp), exist_ok=True)
                open(mp, "wb").write(_zip(pack).read(f"packs/{pack}.json")); _pack_licence(pack)
            _INDEX[pack] = json.load(open(mp, encoding="utf-8"))
        meta = _INDEX[pack].get(name)
        if meta:
            if meta.get("license") != "CC0":
                raise SystemExit(f"{name} in {pack} is not CC0 ({meta.get('license')}) - not used")
            return pack
    raise SystemExit(f"no MakeHuman CC0 pack has the {kind} '{name}' (packs: {', '.join(PACKS)})")


def asset_dir(name, kind="clothes"):
    """the folder of a clothes / hair item, fetched from its pack (range reads) the first time"""
    pack = _which_pack(name, kind)
    d = os.path.join(SRC, pack, kind, name)
    if not os.path.isdir(d) or not any(f.endswith((".mhclo", ".proxy")) for f in os.listdir(d)):
        z = _zip(pack); pre = f"{kind}/{name}/"; got = 0
        for m in z.namelist():
            rel = m[len(pre):]
            if not m.startswith(pre) or m.endswith("/") or not rel.lower().endswith(DATA_EXT):     # data files only (no .thumb, nothing else)
                continue
            dst = os.path.normpath(os.path.join(d, rel))
            if ".." in rel.replace(chr(92), "/").split("/") or not dst.startswith(os.path.normpath(d) + os.sep):
                raise SystemExit(f"{pack}: unsafe path in the zip: {m}")
            data = z.read(m); _verify(f"{pack}/{m}", data)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst + ".part", "wb").write(data); os.replace(dst + ".part", dst); got += 1
        if not got:
            raise SystemExit(f"{pack} has no {pre}")
        _pack_licence(pack)
        print(f"[people] fetched {kind}/{name} from {pack} (CC0)")
    return d


def mpfb(rel):
    """a file of the MPFB2 bundled assets (CC0), relative to the repository (src/mpfb/data/...), fetched the first time"""
    p = os.path.join(SRC, "mpfb2", rel.replace("/", os.sep))
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = _get(MPFB_URL + rel); _verify("mpfb2/" + rel, data)
        open(p + ".part", "wb").write(data); os.replace(p + ".part", p)
        lic = os.path.join(SRC, "mpfb2", "licence.txt")
        if not os.path.exists(lic):
            for f in ("LICENSE.md", "LICENSE.ASSETS.md"):
                open(os.path.join(SRC, "mpfb2", f), "wb").write(_get(MPFB_URL + f))
            open(lic, "w").write(
                "MakeHuman / MPFB2 bundled ASSETS - CC0 1.0 Universal (LICENSE.md section C + LICENSE.ASSETS.md in this folder):\n"
                '"The assets are defined as any data contributing to the output from MPFB. This includes: the base mesh and proxies,\n'
                ' targets and modifiers, textures, clothes, rigs, poses and expressions, JSON data with mesh information. These assets\n'
                ' have been released under CC0 1.0 Universal." No claim on output. MPFB\'s program CODE (GPLv3) is not used.\n'
                f"Source: {MPFB_URL}<path> (only the data files doc3d reads: 3dobjs/base.obj, mesh_metadata, rigs/standard/*.game_engine.json,\n"
                "targets/macrodetails/...), fetched by studio/doc3d/people.py.\n")
    return p


D = "src/mpfb/data/"


# ------------------------------------------------------------------ readers (MakeHuman formats)
def load_obj(path):
    import numpy as np
    V, VT, F, FT, G = [], [], [], [], []
    g = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if ln.startswith("v "):
                V.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("vt "):
                VT.append([float(x) for x in ln.split()[1:3]])
            elif ln.startswith("f "):
                vs, ts = [], []
                for tok in ln.split()[1:]:
                    p = tok.split("/")
                    vs.append(int(p[0]) - 1); ts.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
                F.append(vs); FT.append(ts); G.append(g)
            elif ln.startswith("g "):
                g = ln.split(None, 1)[1].strip()
    return np.array(V, np.float64), np.array(VT, np.float64) if VT else np.zeros((0, 2)), F, FT, G


def load_target(path):
    import numpy as np
    idx, d = [], []
    with gzip.open(path, "rt") as fh:
        for ln in fh:
            p = ln.split()
            if len(p) == 4 and not ln.startswith("#"):
                idx.append(int(p[0])); d.append([float(x) for x in p[1:]])
    return np.array(idx, np.int64), np.array(d, np.float64).reshape(-1, 3)


def _interp(v, low, mid, high):
    if v < .5:
        return {low: (.5 - v) / .5, mid: v / .5}
    return {mid: (1 - v) / .5, high: (v - .5) / .5}


def macro_targets(gender=1.0, age=.5, muscle=.5, weight=.5, height=.5, proportions=.5, race=None):
    """the macro target files + weights of a body (MakeHuman's own rules; adults: 25 (age .5) .. 90 (age 1) years)"""
    race = race or {"caucasian": 1.0}
    G = {"female": 1 - gender, "male": gender}
    A = {"young": 1 - (age - .5) / .5, "old": (age - .5) / .5} if age >= .5 else {"young": 1.0}
    Mu = _interp(muscle, "minmuscle", "averagemuscle", "maxmuscle")
    W = _interp(weight, "minweight", "averageweight", "maxweight")
    H = {"minheight": max(0, .5 - height) / .5, "maxheight": max(0, height - .5) / .5}
    P = {"idealproportions": max(0, proportions - .5) / .5}
    out = []
    for r, rw in race.items():
        for g, gw in G.items():
            for a, aw in A.items():
                out.append((f"{r}-{g}-{a}.target.gz", rw * gw * aw))
    for g, gw in G.items():
        for a, aw in A.items():
            for m, mw in Mu.items():
                for w, ww in W.items():
                    base = gw * aw * mw * ww
                    out.append((f"universal-{g}-{a}-{m}-{w}.target.gz", base))
                    for h, hw in H.items():
                        out.append((f"height/{g}-{a}-{m}-{w}-{h}.target.gz", base * hw))
                    for p, pw in P.items():
                        out.append((f"proportions/{g}-{a}-{m}-{w}-{p}.target.gz", base * pw))
    return [(f, w) for f, w in out if w > 1e-4]


def base_mesh(**macro):
    V, VT, F, FT, G = load_obj(mpfb(D + "3dobjs/base.obj"))
    for f, w in macro_targets(**macro):
        i, d = load_target(mpfb(D + "targets/macrodetails/" + f))
        if len(i):
            V[i] += w * d
    return V, VT, F, FT, G


def vgroups():
    return json.load(open(mpfb(D + "mesh_metadata/basemesh_vertex_groups.json")))


def load_mhclo(path):
    """.mhclo / .proxy: every vertex = 3 base-mesh vertices x weights + an offset scaled by the body's size"""
    import numpy as np
    refs, wts, offs, scales, delete, info = [], [], [], {}, [], {}
    mode = None
    for ln in open(path, encoding="utf-8", errors="replace"):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        p = s.split()
        if p[0] == "verts":
            mode = "verts"; continue
        if p[0] == "delete_verts":
            mode = "delete"; continue
        if p[0] in ("weights", "end"):
            mode = None
        if mode == "verts" and re.match(r"^-?\d", p[0]):
            if len(p) == 1:
                refs.append([int(p[0])] * 3); wts.append([1, 0, 0]); offs.append([0, 0, 0])
            else:
                refs.append([int(x) for x in p[0:3]]); wts.append([float(x) for x in p[3:6]]); offs.append([float(x) for x in p[6:9]])
            continue
        if mode == "delete" and re.match(r"^\d", p[0]):
            k = 0
            while k < len(p):
                if k + 2 < len(p) and p[k + 1] == "-":
                    delete.extend(range(int(p[k]), int(p[k + 2]) + 1)); k += 3
                else:
                    delete.append(int(p[k])); k += 1
            continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            scales[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        else:
            info[p[0]] = " ".join(p[1:])
    return {"refs": np.array(refs, np.int64), "w": np.array(wts, np.float64), "off": np.array(offs, np.float64),
            "scales": scales, "delete": np.array(sorted(set(delete)), np.int64), "info": info, "dir": os.path.dirname(path)}


def fit(clo, V):
    import numpy as np
    sc = np.ones(3)
    for k, ax in (("x", 0), ("y", 1), ("z", 2)):
        if k in clo["scales"]:
            a, b, den = clo["scales"][k]
            sc[ax] = abs(V[a, ax] - V[b, ax]) / den
    r, w = clo["refs"], clo["w"]
    return (V[r] * w[..., None]).sum(1) + clo["off"] * sc


def load_mhmat(path):
    m = {}
    if os.path.exists(path):
        for ln in open(path, encoding="utf-8", errors="replace"):
            p = ln.strip().split(None, 1)
            if len(p) == 2 and not p[0].startswith("#") and not p[0].startswith("//"):
                m[p[0]] = p[1]
    return m


def item_file(name, kind="clothes"):
    d = asset_dir(name, kind)
    for f in sorted(os.listdir(d)):
        if f.endswith(".mhclo") or f.endswith(".proxy"):
            return os.path.join(d, f)
    raise SystemExit(f"{kind}/{name}: no .mhclo")


# ------------------------------------------------------------------ the rig (game_engine, Unreal bone names)
def rig(V):
    import numpy as np
    R = json.load(open(mpfb(D + "rigs/standard/rig.game_engine.json")))
    vg = vgroups()

    def pos(spec):
        if spec["strategy"] == "CUBE":
            return V[[i for a, b in vg[spec["cube_name"]] for i in range(a, b + 1)]].mean(0)
        if spec["strategy"] == "MEAN":
            return V[spec["vertex_indices"]].mean(0)
        if spec["strategy"] == "VERTEX":
            return V[spec["vertex_index"]]
        d = spec["default_position"]
        return np.array([d[0], d[2], -d[1]]) * 10
    order, seen = [], set()

    def add(n):
        if n in seen:
            return
        p = R[n]["parent"]
        if p:
            add(p)
        seen.add(n); order.append(n)
    for n in R:
        add(n)
    return order, {n: R[n]["parent"] for n in order}, {n: pos(R[n]["head"]) for n in order}, {n: pos(R[n]["tail"]) for n in order}


def weights(order, nv):
    import numpy as np
    W = json.load(open(mpfb(D + "rigs/standard/weights.game_engine.json")))["weights"]
    M = np.zeros((nv, len(order)), np.float32)
    for bi, b in enumerate(order):
        for v, w in W.get(b, []):
            M[v, bi] += w
    return M


def top4(M):
    import numpy as np
    idx = np.argsort(-M, axis=1)[:, :4]
    w = np.take_along_axis(M, idx, 1)
    s = w.sum(1, keepdims=True); s[s == 0] = 1
    return idx.astype(np.uint16), (w / s).astype(np.float32)


def tri_faces(F, FT):
    import numpy as np
    tv, tt = [], []
    for f, t in zip(F, FT):
        for k in range(1, len(f) - 1):
            tv.append([f[0], f[k], f[k + 1]]); tt.append([t[0], t[k], t[k + 1]])
    return np.array(tv, np.int64).reshape(-1, 3), np.array(tt, np.int64).reshape(-1, 3)


def normals(P, T):
    import numpy as np
    n = np.zeros_like(P)
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True); l[l == 0] = 1
    return n / l


def unweld(P, UV, T, TT):
    """one glTF vertex per (position, uv) pair"""
    import numpy as np
    key = T.reshape(-1) * (len(UV) + 1) + TT.reshape(-1)
    uniq, inv = np.unique(key, return_inverse=True)
    vi = uniq // (len(UV) + 1); ti = uniq % (len(UV) + 1)
    return {"pos": P[vi], "uv": UV[np.clip(ti, 0, len(UV) - 1)] if len(UV) else np.zeros((len(vi), 2)), "idx": inv.reshape(-1, 3), "src": vi}


# ------------------------------------------------------------------ glTF writer
class GLB:
    def __init__(self):
        self.j = {"asset": {"version": "2.0", "generator": "studio/doc3d/people.py (MakeHuman CC0 data)"}, "scene": 0, "scenes": [{"nodes": []}],
                  "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": [], "skins": [],
                  "images": [], "textures": [], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]}
        self.bin = bytearray()

    def view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        off = len(self.bin); self.bin += data
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
        if target:
            v["target"] = target
        self.j["bufferViews"].append(v); return len(self.j["bufferViews"]) - 1

    def acc(self, arr, kind, target=None, minmax=False):
        import numpy as np
        arr = np.ascontiguousarray(arr)
        ct = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125, np.dtype(np.uint8): 5121}[arr.dtype]
        a = {"bufferView": self.view(arr.tobytes(), target), "componentType": ct, "count": int(arr.shape[0]), "type": kind}
        if minmax:
            a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        self.j["accessors"].append(a); return len(self.j["accessors"]) - 1

    def image(self, im, fmt="JPEG", q=88):
        b = io.BytesIO()
        if fmt == "PNG":
            im.save(b, "PNG", optimize=True); mime = "image/png"
        else:
            im.convert("RGB").save(b, "JPEG", quality=q); mime = "image/jpeg"
        self.j["images"].append({"bufferView": self.view(bytes(b.getvalue())), "mimeType": mime})
        self.j["textures"].append({"sampler": 0, "source": len(self.j["images"]) - 1})
        return len(self.j["textures"]) - 1

    def material(self, m):
        self.j["materials"].append(m); return len(self.j["materials"]) - 1

    def node(self, n, root=False):
        self.j["nodes"].append(n); i = len(self.j["nodes"]) - 1
        if root:
            self.j["scenes"][0]["nodes"].append(i)
        return i

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"] = [{"byteLength": len(self.bin)}]
        js = json.dumps(self.j, separators=(",", ":")).encode()
        while len(js) % 4:
            js += b" "
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(self.bin)))
            fh.write(struct.pack("<II", len(js), 0x4E4F534A)); fh.write(js)
            fh.write(struct.pack("<II", len(self.bin), 0x004E4942)); fh.write(self.bin)
        os.replace(tmp, path)


# ------------------------------------------------------------------ quaternions (x, y, z, w)
def qmul(a, b):
    import numpy as np
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qinv(q):
    import numpy as np
    return np.array([-q[0], -q[1], -q[2], q[3]]) / np.dot(q, q)


def qrot(q, v):
    import numpy as np
    return qmul(qmul(q, np.array([v[0], v[1], v[2], 0.0])), qinv(q))[:3]


def qfrom(u, v):                                                       # the smallest rotation u -> v (unit vectors)
    import numpy as np
    d = np.dot(u, v)
    if d < -0.999999:
        ax = np.cross([1, 0, 0], u)
        if np.linalg.norm(ax) < 1e-6:
            ax = np.cross([0, 1, 0], u)
        ax /= np.linalg.norm(ax); return np.array([ax[0], ax[1], ax[2], 0.0])
    c = np.cross(u, v); q = np.array([c[0], c[1], c[2], 1 + d]); return q / np.linalg.norm(q)


def qmat(q):
    import numpy as np
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


NAME = {"Root": "root", "head": "Head"}                                 # MakeHuman game_engine -> UAL names (the rest already match)
MAIN = {"root": "pelvis", "pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "Head",
        **{f"{a}_{s}": b + "_" + s for s in "lr" for a, b in (("clavicle", "upperarm"), ("upperarm", "lowerarm"), ("lowerarm", "hand"),
                                                              ("hand", "middle_01"), ("thigh", "calf"), ("calf", "foot"), ("foot", "ball"))},
        **{f"{f}_0{i}_{s}": f"{f}_0{i + 1}_{s}" for s in "lr" for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2)}}
LEAF = {**{f"{f}_03_{s}": f"{f}_04_leaf_{s}" for s in "lr" for f in ("thumb", "index", "middle", "ring", "pinky")},
        **{f"ball_{s}": f"ball_leaf_{s}" for s in "lr"}}


def ual_rest():
    """the UAL mannequin's rest pose: bone name -> (world position, world rotation)"""
    import numpy as np
    b = open(UAL, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n])
    N = g["nodes"]; parent = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
    W = {}

    def world(i):
        if i in W:
            return W[i]
        nd = N[i]; t = np.array(nd.get("translation", [0, 0, 0]), float); q = np.array(nd.get("rotation", [0, 0, 0, 1]), float)
        if i in parent:
            pp, pq = world(parent[i]); W[i] = (pp + qrot(pq, t), qmul(pq, q))
        else:
            W[i] = (t, q)
        return W[i]
    return {N[j]["name"]: world(j) for j in g["skins"][0]["joints"]}


# ------------------------------------------------------------------ faceless: a smooth blank face (thin-plate fairing)
def smooth_(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blank_face(P, T, hw, el, er, look=None, N=None):
    """eyes + brows, nose, mouth (and their pockets) move onto a smooth surface z = S(x, y) fitted to the plain skin around them
    (forehead, temples, cheeks, jaw, chin). Sizes in eye distances. Returns (new P, {vertex: normal})."""
    import numpy as np
    from scipy import sparse
    from scipy.interpolate import RBFInterpolator
    L = look or {}
    ec = (el + er) / 2; de = abs(el[0] - er[0])
    Q = (P - ec) / de
    if N is None:
        N = normals(P, T)
    x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]; ax = np.abs(x)
    head = hw > .3
    nose = head & (ax < .25) & (y > -1.3) & (y < .1)
    yn = y[nose][np.argmax(z[nose])] if nose.any() else -.75
    mid = head & (ax < .2) & (y < yn - .3) & (y > -3.2)
    chin, low = yn - 1.3, 0
    for y0 in np.arange(yn - .3, -3.2, -.05):
        sl = z[mid & (y <= y0) & (y > y0 - .1)]
        low = low + 1 if (len(sl) and sl.max() < -.2) else 0
        if low == 2:
            chin = y0 + .05; break

    def feat(g=0.0):
        eye = ((ax - .5) / (.43 + g)) ** 2 + ((y - .06) / (.38 + g)) ** 2
        nos = np.maximum((ax / (.36 + g)) ** 4, ((y - (yn + .02 + .5 * .2)) / (.62 + g)) ** 4)
        lip_top, lip_bot = yn - .18, chin + L.get("lip", .42)
        mou = np.maximum((ax / (.6 + g)) ** 4, ((y - (lip_top + lip_bot) / 2) / ((lip_top - lip_bot) / 2 + g)) ** 4)
        return np.minimum(np.minimum(eye, nos), mou), mou
    f0, mou = feat(0.0)
    f1, _ = feat(L.get("blend", .28))
    front = (z > -L.get("front", .85)) & ((N[:, 1] > -.5) | (y > chin + .45))
    pocket = (mou < 1) & (z > -L.get("deep", 1.65))
    move = head & (f1 < 1) & (front | pocket)
    data = head & (f0 >= L.get("dgap", 1.25)) & (ax < 1.15) & (y > chin - .08) & (y < 1.25) & (z > -.95) & (N[:, 2] > .08) & (N[:, 1] > -.5)
    Dd = Q[data]
    if len(Dd) > 1200:
        Dd = Dd[np.linspace(0, len(Dd) - 1, 1200).astype(int)]
    S = RBFInterpolator(Dd[:, :2], Dd[:, 2], kernel="thin_plate_spline", smoothing=L.get("smooth", 4.0))
    idx = np.where(move)[0]
    xy = Q[idx, :2]; zs = S(xy)
    h = 1e-3; gx = (S(xy + [h, 0]) - S(xy - [h, 0])) / (2 * h); gy = (S(xy + [0, h]) - S(xy - [0, h])) / (2 * h)
    n = np.stack([-gx, -gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    t = np.clip((np.minimum(f0[idx], 9) - 1) / (np.maximum(f0[idx] / np.maximum(f1[idx], 1e-6), 1.0001) - 1), 0, 1)
    m = np.where(f0[idx] < 1, 1.0, 1 - t * t * (3 - 2 * t))
    m = np.where(pocket[idx] & ~front[idx], 1.0, m)
    far = np.abs(zs - z[idx]) / L.get("reach", .3)
    m = np.where(f0[idx] < 1, m, m * np.clip(1.5 - far, 0, 1))
    out = P.copy()
    out[idx, 2] = P[idx, 2] * (1 - m) + (zs * de + ec[2]) * m
    nv = len(P); r = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]); c = np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    A = sparse.coo_matrix((np.ones(2 * len(r)), (np.concatenate([r, c]), np.concatenate([c, r]))), shape=(nv, nv)).tocsr(); A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    d = out[:, 2] - P[:, 2]; moved = np.zeros(nv, bool); moved[idx] = True
    free = head & ~moved & (y < chin + .4) & (y > chin - .7) & (N[:, 1] < -.2) & (ax < 1.0)   # the skin under the chin follows
    for _ in range(L.get("diffuse", 12)):
        d = np.where(free, .5 * d + .5 * (A @ d) / deg, d)
    out[:, 2] = P[:, 2] + d
    if L.get("taubin", 8):
        # round 2: the blend left a faint crease along the jaw / under the chin in tight close-ups (a ledge where the fitted surface
        # met the real chin, and painted-on normals that did not match the geometry). Now the jaw / chin / under-chin band and three
        # rings round the new face are smoothed in 3D ("taubin": 8 passes, "mu": 0 = plain Laplacian; the chin under the lower lip
        # too), the plugged features (folded nose / lip layers, "core") follow in depth only, the mouth cavity plug stays a hair
        # behind them; normals: the geometry's, the features' fitted ones eased into them. The eye sockets stay out of it.
        inner = head & (f0 < 1.4) & ~front & ~moved                      # the cavities the blank face did not plug (eye sockets)
        keep = ~inner
        Ak = A.multiply(keep[:, None]).multiply(keep[None, :]).tocsr()
        dk = np.asarray(Ak.sum(1)).ravel(); dk[dk == 0] = 1
        ym = (yn - .18 + chin + L.get("lip", .42)) / 2                     # the mouth's centre line; below it = the lower lip + chin
        core = moved & keep & front & (f0 < L.get("core", 1.05)) & ~((mou < 1.2) & (y < ym - L.get("chinCut", .3)))   # the plugged
        # features (folded layers): depth from S only; the chin under the lower lip is smoothed like the band (no overhanging ledge)
        plug = moved & keep & ~front                                        # the mouth cavity plugged onto the surface: depth only
        sm = moved & keep
        for _ in range(L.get("rings", 3)):
            sm = sm | ((Ak @ sm.astype(float)) > 0)
        band = head & (ax < 1.6) & (y < .2) & (y > chin - 1.2) & (z > -1.6)       # jaw + chin + under the chin
        sm = (sm | band) & head & keep & ~core & ~plug
        i3, iz, ip = np.where(sm)[0], np.where(core)[0], np.where(plug)[0]
        z0 = out[:, 2].copy()
        for _ in range(L.get("taubin", 8)):
            for k in (.5, L.get("mu", 0.0)):
                if not k:
                    continue
                avg = (Ak @ out) / dk[:, None]
                out[i3] += k * (avg[i3] - out[i3])
                out[iz, 2] += k * (avg[iz, 2] - out[iz, 2])
        near = None
        if len(ip) and len(iz):                                         # the plug follows the surface in front of it, a hair behind it
            from scipy.spatial import cKDTree
            dd, near = cKDTree(out[iz, :2]).query(out[ip, :2], k=3)
            w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True)
            out[ip, 2] = z0[ip] + ((out[iz, 2] - z0[iz])[near] * w).sum(1) - L.get("plugSink", .006) * de
        # round 3: the chin still jutted out under the flattened mouth as a shelf with a hard edge above it and a crease under it (a
        # close-up showed both). The whole lower face (under the nose -> under the chin) is now eased towards a strongly smoothed copy
        # of itself (Taubin: no shrinking), weighted by a soft mask: a rounded mannequin chin and jaw, no ledge, no crease
        # ("chinSoft": smoothing passes, 0 = off; "chinW": how far it goes, 1 = all the way).
        cs = L.get("chinSoft", 250)
        creg = np.zeros(nv, bool)
        if cs:
            wy = smooth_(chin - 1.25, chin - .55, y) * smooth_(yn - .05, yn - .45, y)
            wx = smooth_(1.35, .75, ax)
            wz = smooth_(-1.5, -1.0, z)
            wc = np.clip(wy * wx * wz, 0, 1) * L.get("chinW", 1.0) * head * keep
            creg = wc > 1e-3
            surf = head & keep & ~core & ~plug                             # the skin surface only: the folded lip layers / the mouth
            As = A.multiply(surf[:, None]).multiply(surf[None, :]).tocsr()  # plug ride along with it (their nearest skin's move)
            ds = np.asarray(As.sum(1)).ravel(); ds[ds == 0] = 1
            big = creg & surf
            for _ in range(4):
                big = big | (((As @ big.astype(float)) > 0) & surf)
            ib = np.where(big)[0]
            sm_out = out.copy()
            for _ in range(cs):
                for k in (.5, L.get("chinMu", -.53)):
                    if not k:
                        continue
                    avg = (As @ sm_out) / ds[:, None]
                    sm_out[ib] += k * (avg[ib] - sm_out[ib])
            D = (sm_out - out) * wc[:, None]; D[~surf] = 0
            ride = np.where(creg & ~surf & head & keep)[0]
            if len(ride):
                from scipy.spatial import cKDTree
                si = np.where(creg & surf)[0]
                dd_, nn_ = cKDTree(out[si, :2]).query(out[ride, :2], k=4)
                ww = 1 / (dd_ + 1e-4); ww /= ww.sum(1, keepdims=True)
                D[ride] = (D[si][nn_] * ww[..., None]).sum(1)
            out = out + D
            sm = sm | (creg & surf)
        Nn = normals(out, T)                                                # normals: the geometry's, the features' S normal, eased
        nf = n * m[:, None] + N[idx] * (1 - m[:, None])                     # across the rings by a few normal-smoothing passes
        Nf = Nn.copy(); Nf[idx] = np.where(core[idx][:, None], nf, Nn[idx])
        free = np.where(sm & ~core)[0]
        for _ in range(L.get("nsmooth", 4)):
            Nf[free] = .5 * Nf[free] + .5 * ((Ak @ Nf) / dk[:, None])[free]
            Nf[free] /= np.linalg.norm(Nf[free], axis=1, keepdims=True) + 1e-12
        if near is not None:
            Nf[ip] = (Nf[iz][near] * w[..., None]).sum(1)
        res = {int(i): Nf[i] / (np.linalg.norm(Nf[i]) + 1e-12) for i in np.where(core | sm | plug)[0]}
        return out, res
    touched = np.union1d(np.where(np.abs(d) > 1e-6)[0], idx)
    nf = {int(i): nn for i, nn in zip(idx, (N[idx] * (1 - m[:, None]) + n * m[:, None]))}
    Nn = normals(out, T)
    res = {}
    for i in touched:
        v = nf[int(i)] if int(i) in nf else Nn[i]
        res[int(i)] = v / (np.linalg.norm(v) + 1e-12)
    return out, res


def faceless(V, Wb, order, F, G, look=None):
    hw = Wb[:BODY_N, order.index("head")] + Wb[:BODY_N, order.index("neck_01")] * .5
    vg = vgroups(); cube = lambda n: V[[i for a, b in vg[n] for i in range(a, b + 1)]].mean(0)
    body = [f for f, g in zip(F, G) if g == "body"]
    T, _ = tri_faces(body, body)
    Pn, nf = blank_face(V[:BODY_N], T, hw, cube("joint-l-eye"), cube("joint-r-eye"), look)
    V[:BODY_N] = Pn
    return nf


def anchors(V, Wb, order, to_m, cloth=(), hip=.93, neck=1.5, body_tris=None):
    """rest-pose points the runtime needs (metres, model space): the ears (outer skin at the ear canal), the mouth, the head top -
    props.js maps them through the Head bone (a handset at the ear, the phone hand beside it) - and "front": the outermost surface on
    the chest's midline [[y, z], ...] from the collar to the belt (a tie drawn on a shirt that has none: "tie": true)"""
    import numpy as np
    vg = vgroups(); cube = lambda n: to_m(V[[i for a, b in vg[n] for i in range(a, b + 1)]].mean(0))
    P = to_m(V[:BODY_N]); hw = Wb[:BODY_N, order.index("head")]
    eye = (cube("joint-l-eye") + cube("joint-r-eye")) / 2
    out = {"mouth": np.array([eye[0], eye[1] - .072, eye[2] - .01]), "eye": eye}             # the lips (the mouth joint sits deep inside)
    for side, sx in (("ear_l", 1), ("ear_r", -1)):
        sel = (hw > .5) & (np.abs(P[:, 1] - (eye[1] - .025)) < .015) & (np.abs(P[:, 2] - (eye[2] - .095)) < .025) & (P[:, 0] * sx > 0)
        x = (P[sel, 0] * sx).max() if sel.any() else .075
        out[side] = np.array([sx * x, eye[1] - .025, eye[2] - .095])
    out["top"] = np.array([eye[0], float(P[hw > .5, 1].max()), eye[2] - .05])
    res = {k: [round(float(c), 4) for c in v] for k, v in out.items()}
    front = []                                                          # rays from the front at x = -4, 0, +4 cm (the tie's width)
    tris = [P_[T_] for P_, T_ in cloth] + ([to_m(V)[body_tris]] if body_tris is not None else [])
    tri = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
    for y in np.linspace(neck - .02, hip + .1, 18):
        zs = []
        for x in (-.04, 0, .04):
            a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
            d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
            ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1)
            l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
            l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
            l3 = 1 - l1 - l2; inside = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if inside.any():
                zs.append(float((l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[inside].max()))
        if zs:
            front.append([round(float(y), 4), round(max(zs), 4)])
    res["front"] = front
    return res


def scalp(V, F, G, H, alpha=None):
    """0..1 per vertex of the whole mesh: the skin under VISIBLE hair - a hair vertex within ~2 cm along the skin normal, weighted by
    how opaque the hair texture is there (alpha: per hair vertex; the cut-out fringe over the forehead does not count) - softened
    over the mesh so the painted scalp fades out at the hairline (no bald skin line showing through the strands)"""
    import numpy as np
    from scipy import sparse
    from scipy.spatial import cKDTree
    body = [f for f, g in zip(F, G) if g == "body"]
    T, _ = tri_faces(body, body)
    Pb = V[:BODY_N]; N = normals(Pb, T)
    a = np.ones(len(H)) if alpha is None else alpha
    d, k = cKDTree(H).query(Pb, k=12, distance_upper_bound=.45)
    w = np.zeros(len(V))
    for j in range(k.shape[1]):
        ok = np.isfinite(d[:, j]); kk = np.where(ok, k[:, j], 0)
        Dv = H[kk] - Pb; along = (Dv * N).sum(1); side = np.linalg.norm(Dv - along[:, None] * N, axis=1)
        hit = ok & (along > -.03) & (along < .25) & (side < .2)
        w[:BODY_N] = np.maximum(w[:BODY_N], np.where(hit, a[kk], 0))
    nv = len(V); r = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]); c = np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    A = sparse.coo_matrix((np.ones(2 * len(r)), (np.concatenate([r, c]), np.concatenate([c, r]))), shape=(nv, nv)).tocsr(); A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    for _ in range(3):
        w = .5 * w + .5 * (A @ w) / deg
    return w


def hair_alpha(clo, nm):
    """per hair vertex: how opaque its texture is around its uv (the strands' coverage, blurred) - 0 on the cut-out fringe"""
    import numpy as np
    from PIL import Image, ImageFilter
    PV, PVT, PF, PFT, _ = load_obj(os.path.join(clo["dir"], clo["info"].get("obj_file", nm + ".obj")))
    mat = load_mhmat(os.path.join(clo["dir"], clo["info"].get("material", nm + ".mhmat")))
    dif = _tex_path(clo["dir"], mat.get("diffuseTexture"))
    n = len(clo["refs"])
    if not dif or not len(PVT):
        return np.ones(n)
    im = Image.open(dif).convert("RGBA").getchannel("A").resize((256, 256), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    A = np.asarray(im).astype(np.float64) / 255
    uv = np.zeros((n, 2)); seen = np.zeros(n, bool)
    for f, t in zip(PF, PFT):
        for v, ti in zip(f, t):
            if 0 <= v < n and ti >= 0 and not seen[v]:
                uv[v] = PVT[ti]; seen[v] = True
    x = np.clip((uv[:, 0] * 255).astype(int), 0, 255); y = np.clip(((1 - uv[:, 1]) * 255).astype(int), 0, 255)
    return np.clip(A[y, x] * 1.6, 0, 1)


def covered(V, F, G, C, lat=.12, depth=.45):
    """body vertices under cloth C (dm): a cloth vertex straight above them along the skin normal, within `depth`"""
    import numpy as np
    from scipy.spatial import cKDTree
    body = [f for f, g in zip(F, G) if g == "body"]
    T, _ = tri_faces(body, body)
    Pb = V[:BODY_N]; N = normals(Pb, T)
    d, k = cKDTree(C).query(Pb, k=10, distance_upper_bound=depth + .2)
    out = np.zeros(len(Pb), bool)
    for j in range(k.shape[1]):
        ok = np.isfinite(d[:, j]); kk = np.where(ok, k[:, j], 0)
        Dv = C[kk] - Pb; along = (Dv * N).sum(1); side = np.linalg.norm(Dv - along[:, None] * N, axis=1)
        out |= ok & (along > -.03) & (along < depth) & (side < lat)
    return np.where(out)[0]


def soften_pads(P, V, F, G, heads, pads=.5):
    """round 3: boxy suit shoulders - the jacket's shoulder padding stands well off the body: in the shoulder zone (from the neck's
    side out to the arm, above the armpit) the cloth's stand-off from the skin is cut by `pads` (0 = as modelled, 1 = on the skin
    + 3 mm)"""
    import numpy as np
    from scipy.spatial import cKDTree
    if not pads:
        return P
    Pb = V[:BODY_N]; d, k = cKDTree(Pb).query(P)
    o = P - Pb[k]
    sh = (heads["upperarm_l"] if "upperarm_l" in heads else heads[[n for n in heads if "upperarm" in n.lower() or "upper_arm" in n.lower()][0]])
    sy, sx = sh[1], abs(sh[0])
    ax = np.abs(P[:, 0])
    w = np.clip((P[:, 1] - (sy - .9)) / .7, 0, 1) * np.clip((ax - sx * .35) / (sx * .4), 0, 1) * np.clip((sx * 1.55 - ax) / (sx * .35), 0, 1)
    w = w * w * (3 - 2 * w)
    keep = .03 / np.maximum(d, 1e-6)                                   # never closer than 3 mm
    f = np.clip(1 - pads * w * (1 - np.minimum(1, keep)), 0, 1)
    return Pb[k] + o * f[:, None]


def close_collar(V, F, G, Wb, order, C, gap=.03, reach=.3, lat=.1):
    """round 3: a dark gap showed between the neck and a shirt / blouse collar (and a jagged dark line along its edge) in close-ups:
    the neck skin under a collar grows out to it, `gap` dm short of the cloth (only where a collar is straight out along the skin
    normal within `reach` dm), the move smoothed over the skin. C = the cloth vertices (dm), fitted to the body BEFORE this."""
    import numpy as np
    from scipy import sparse
    from scipy.spatial import cKDTree
    if not len(C):
        return 0
    body = [f for f, g in zip(F, G) if g == "body"]
    T, _ = tri_faces(body, body)
    Pb = V[:BODY_N]; N = normals(Pb, T)
    wn = Wb[:BODY_N, order.index("neck_01")] + .5 * Wb[:BODY_N, order.index("head")]
    cand = np.where(wn > .2)[0]
    d, k = cKDTree(C).query(Pb[cand], k=16, distance_upper_bound=reach + lat)
    best = np.full(len(cand), np.inf)
    for j in range(k.shape[1]):
        ok = np.isfinite(d[:, j]); kk = np.where(ok, k[:, j], 0)
        Dv = C[kk] - Pb[cand]; along = (Dv * N[cand]).sum(1); side = np.linalg.norm(Dv - along[:, None] * N[cand], axis=1)
        good = ok & (along > 0) & (along < reach) & (side < lat)
        best = np.where(good, np.minimum(best, along), best)
    mv = np.zeros(BODY_N)
    hit = np.isfinite(best) & (best > gap)
    mv[cand[hit]] = (best[hit] - gap) * np.clip(wn[cand[hit]] * 1.5, 0, 1)
    r = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]); c = np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    A = sparse.coo_matrix((np.ones(2 * len(r)), (np.concatenate([r, c]), np.concatenate([c, r]))), shape=(BODY_N, BODY_N)).tocsr(); A.data[:] = 1
    dg = np.asarray(A.sum(1)).ravel(); dg[dg == 0] = 1
    for _ in range(3):                                                  # no jagged edge: the move is eased over the skin
        mv = np.maximum(mv * .6, .5 * mv + .5 * (A @ mv) / dg) * (wn > .05)
    V[:BODY_N] += N * mv[:, None]
    return int((mv > 1e-3).sum())


def wool(size=512, base=(40, 40, 44), seed=3, width=None, front=None):
    """our own tileable twill wool (no outside art): a dark cloth that doc.json colours recolour. width = a wide strip (an overcoat
    skirt's whole circumference); front = u (0..1) of the coat's front edge: the left panel's edge over the right one (a shadow line
    + a lit edge), so the coat reads as a coat that closes, not a skirt"""
    import numpy as np
    from PIL import Image
    W = width or size
    r = np.random.default_rng(seed); y, x = np.mgrid[0:size, 0:W]
    tw = .5 + .5 * np.sin((x + y) * 2 * np.pi / 6.0)
    n = r.normal(0, 1, (size // 8, W // 8)); n = np.kron(n, np.ones((8, 8)))
    n = (np.roll(n, 4, 0) + n + np.roll(n, 4, 1)) / 3
    fine = r.normal(0, 1, (size, W))
    l = 1 + .10 * (tw - .5) + .05 * n + .05 * fine
    if front is not None:
        dx = x - front * W
        l = l * (1 - .55 * np.exp(-((dx + 2.5) / 2.2) ** 2)) * (1 + .18 * np.exp(-((dx - 2.0) / 1.6) ** 2))
    return Image.fromarray(np.clip(np.array(base)[None, None, :] * l[..., None], 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ garment regions (doc.json "colors": jacket / pants / shirt / tie)
REG = ("jacket", "pants", "shirt", "tie")


def _lin(a):
    import numpy as np
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def regions(P, UV, T, TT, img, role, upper, hip, neck, res=512):
    """the regions of one cloth -> (mask RGBA image | None, {region: mean linear colour}, {island: class} for the log).
    P: fitted rest positions (m, feet at 0, face +z), UV: obj uvs (v up), img: its diffuse (PIL RGB, patched). A fixed role (pants
    item, sweater, shoes) = one region, no mask. Else every UV island is classed: tiny = buttons (none), low = pants, narrow on the
    front midline = tie, light = shirt (a dark compact patch painted inside a light island = its tie), the rest = `upper`."""
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy import ndimage
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    W = res; H = max(8, round(res * img.height / img.width))
    rgb = np.asarray(img.convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float64) / 255
    lin = _lin(rgb); lum_s = rgb @ [.2126, .7152, .0722]
    n = len(UV)
    r_ = np.concatenate([TT[:, 0], TT[:, 1], TT[:, 2]]); c_ = np.concatenate([TT[:, 1], TT[:, 2], TT[:, 0]])
    k, lab = connected_components(coo_matrix((np.ones(len(r_)), (r_, c_)), shape=(n, n)), directed=False)
    tl = lab[TT[:, 0]]
    canvas = Image.new("I", (W, H), 0); dr = ImageDraw.Draw(canvas)
    px = np.stack([UV[:, 0] * W, (1 - UV[:, 1]) * H], 1)
    for i, tt in enumerate(TT):
        dr.polygon([tuple(px[j]) for j in tt], fill=int(tl[i]) + 1)
    isl = np.asarray(canvas, np.int64)
    cls = np.zeros((H, W), np.int8) - 1                                  # -1 empty, 0 none, 1 jacket, 2 pants, 3 shirt, 4 tie
    up = 1 + REG.index(upper)
    names = {}
    for i in range(k):
        sel = tl == i
        if not sel.any():
            continue
        tex = isl == i + 1
        if not tex.any():
            continue
        q = P[np.unique(T[sel].ravel())]
        diag = float(np.linalg.norm(q.max(0) - q.min(0)))
        lum = float(np.median(lum_s[tex]))
        if role:
            c = 0 if role == "other" else 1 + REG.index(role)
        elif diag < .05:
            c = 0
        elif q[:, 1].min() < hip - .15 and q[:, 1].mean() < hip + .05:      # reaches well below the crotch: trousers / a skirt
            c = 2
        elif np.abs(q[:, 0]).max() < .06 and q[:, 2].max() > .05 and q[:, 1].min() > hip - .05 and q[:, 1].max() < neck + .05 and lum < .6:
            c = 4
        elif lum > .45:
            c = 3
        else:
            c = up
        cls[tex] = c
        names[i] = (REG[c - 1] if c > 0 else "none", int(sel.sum()), round(diag, 3), round(lum, 2), round(float(q[:, 1].min()), 2),
                    round(float(q[:, 1].mean()), 2), round(float(q[:, 1].max()), 2), round(float(np.abs(q[:, 0]).max()), 2))
        if c == 3 and not role and np.abs(q[:, 0]).max() < .12:          # a tie painted on the shirt front: its dark, compact patch
            dark = tex & (lum_s < min(.35, .6 * lum))
            frac = dark.sum() / max(1, tex.sum())
            if .05 < frac < .6:
                dk = ndimage.binary_closing(dark, structure=np.ones((5, 5)), iterations=2) & tex
                dk = ndimage.binary_opening(dk, structure=np.ones((3, 3)))
                lb, nl = ndimage.label(dk)
                if nl:
                    sizes = ndimage.sum(dk, lb, range(1, nl + 1)); keep = np.isin(lb, 1 + np.where(sizes > .02 * tex.sum())[0])
                    cls[keep] = 4
                    names[i] = names[i] + ("+tie",)
    used = cls >= 0
    if not used.any():
        return None, {}, names
    _, (iy, ix) = ndimage.distance_transform_edt(~used, return_indices=True)    # bleed the classes into the empty atlas (no seam lines)
    full = cls[iy, ix]
    mean = {}
    for c in range(1, 5):
        sel = used & (cls == c)
        if sel.sum() > 20:
            mean[REG[c - 1]] = [round(float(v), 5) for v in lin[sel].mean(0)]
    if role:
        return None, mean, names
    m = np.zeros((H, W, 4), np.uint8); m[..., 3] = 255
    m[..., 0] = np.where(full == 1, 255, 0); m[..., 1] = np.where(full == 2, 255, 0); m[..., 2] = np.where(full == 3, 255, 0)
    m[..., 3] = np.where(full == 4, 0, 255)
    return Image.fromarray(m, "RGBA"), mean, names


# ------------------------------------------------------------------ build one look
def coat_skirt(V, F, G, c):
    """the skirt of an overcoat from MakeHuman's skirt helper (a gown-shaped shell round the legs, skinned like a skirt): cut from under
    the jacket hem to below the knee, pushed off the trousers, the flare narrowed; cylindrical UVs on a wool texture made here"""
    import numpy as np
    # round 3 (it read as a kilt / a skirt under the jacket): it starts at the WAIST over the jacket (a belt hides the join), is cut
    # just below the knee, and has a back vent (open below "vent" of its length) so the two halves follow their legs
    top, bot = c.get("top", 2.35), c.get("bottom", -3.5)                # obj dm (y): waist .. just below the knee
    sk = [f for f, gg in zip(F, G) if gg == "helper-skirt"]
    fs = [f for f in sk if all(bot <= V[v, 1] <= top for v in f)]
    vy = bot + (top - bot) * c.get("vent", .42); vw = c.get("ventW", .028)
    if vw > 0:                                                         # the back vent (u ~ 0 / 1 = the centre back)
        zc0 = V[[v for f in fs for v in f], 2].mean()
        def back(f):
            a = np.arctan2(V[f, 0], V[f, 2] - zc0) / (2 * np.pi) + .5
            return np.all(np.minimum(a, 1 - a) < vw) and np.all(V[f, 1] < vy)
        fs = [f for f in fs if not back(f)]
    vids = sorted({v for f in fs for v in f}); P = V[vids].copy(); pos = {v: i for i, v in enumerate(vids)}
    zc = P[:, 2].mean(); t = np.clip((top - P[:, 1]) / (top - bot), 0, 1)
    d = np.stack([P[:, 0], P[:, 2] - zc], 1); rad = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    k = 1 + (c.get("flare", .9) - 1) * t                                # an overcoat hangs nearly straight (round 3: .82 -> .9)
    off = c.get("off0", .3) + (c.get("off1", .32) - c.get("off0", .3)) * t   # over the jacket's hips from the waist down
    nd = d / rad * (rad[:, 0] * k + off)[:, None]
    P[:, 0] = nd[:, 0]; P[:, 2] = nd[:, 1] + zc
    full = np.array(V); full[vids] = P
    ang = np.arctan2(P[:, 0], P[:, 2] - zc) / (2 * np.pi) + .5
    rep = c.get("repeat", 1.0)                                          # u = the whole way round (the front edge at u = .5)
    lap = np.clip(1 - (ang - .5) / .07, 0, 1) * (ang >= .5)               # the left panel laps over the right: its edge stands out
    nd2 = np.stack([P[:, 0], P[:, 2] - zc], 1)
    nd2 /= np.linalg.norm(nd2, axis=1, keepdims=True) + 1e-9
    P[:, 0] += nd2[:, 0] * lap * c.get("lap", .045); P[:, 2] += nd2[:, 1] * lap * c.get("lap", .045)
    full[vids] = P
    uvs, T, TT = [], [], []
    for f in fs:
        u = ang[[pos[v] for v in f]] * rep
        if u.max() - u.min() > rep / 2:
            u = np.where(u < rep / 2, u + rep, u)
        idx = []
        for v, uu in zip(f, u):
            uvs.append([uu, (V[v, 1] - bot) * .35]); idx.append(len(uvs) - 1)
        for kk in range(1, len(f) - 1):
            T.append([f[0], f[kk], f[kk + 1]]); TT.append([idx[0], idx[kk], idx[kk + 1]])
    return full, np.array(uvs), np.array(T), np.array(TT)


def coat_belt(full, vids_y, top, Wsk, h=.34, out=.05, n=96):
    """a cloth belt round the coat's waist (hides the join of the coat skirt and the jacket): a band following the skirt's top
    rows, `out` dm proud of it, skinned like the skirt there. full = the skirt's vertices (dm), Wsk their weights."""
    import numpy as np
    sel = np.where((full[:, 1] > top - .55) & (full[:, 1] <= top + 1e-6))[0]
    if len(sel) < 12:
        return None
    P = full[sel]; zc = P[:, 2].mean()
    ang = np.arctan2(P[:, 0], P[:, 2] - zc); rad = np.hypot(P[:, 0], P[:, 2] - zc)
    th = np.linspace(-np.pi, np.pi, n, endpoint=False)
    rr = np.array([rad[np.abs(np.angle(np.exp(1j * (ang - a)))) < .12].max() if (np.abs(np.angle(np.exp(1j * (ang - a)))) < .12).any() else np.nan for a in th])
    ok = np.isfinite(rr); rr = np.interp(np.arange(n), np.where(ok)[0], rr[ok], period=n)
    for _ in range(3):                                                  # a smooth band, not one that follows every fold (it looked bumpy)
        rr = np.maximum(rr * .985, (np.roll(rr, 1) + rr * 2 + np.roll(rr, -1)) / 4)
    rr = (np.roll(rr, 2) + np.roll(rr, 1) + rr + np.roll(rr, -1) + np.roll(rr, -2)) / 5
    y0, y1 = top - h - .05, top - .05
    pos, uv, tri, near = [], [], [], []
    for i, a in enumerate(th):
        for j, (yy, ro) in enumerate(((y0, out * .7), (y0 + .03, out), (y1 - .03, out), (y1, out * .7))):
            pos.append([np.sin(a) * (rr[i] + ro), yy, zc + np.cos(a) * (rr[i] + ro)]); uv.append([i / n * 6, j / 3])
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(3):
            a0, a1, b0, b1 = i * 4 + j, i * 4 + j + 1, i2 * 4 + j, i2 * 4 + j + 1
            tri += [[a0, b0, a1], [a1, b0, b1]]
    pos = np.array(pos); from scipy.spatial import cKDTree
    _, nn = cKDTree(full[sel]).query(pos)
    return pos, np.array(uv), np.array(tri), Wsk[sel][nn]


def _tex_path(d, name):
    if not name:
        return None
    p = os.path.join(d, os.path.basename(name.replace("\\", "/")))
    return p if os.path.exists(p) else None


def _load_img(path, patch=(), size=1024, mode="RGB"):
    from PIL import Image, ImageDraw
    im = Image.open(path); im = im.convert("RGBA" if mode == "RGBA" else "RGB")
    for x0, y0, x1, y1, col in patch or []:
        Wd, Hd = im.size; ImageDraw.Draw(im).rectangle([x0 * Wd, y0 * Hd, x1 * Wd, y1 * Hd], fill=tuple(col) + ((255,) if mode == "RGBA" else ()))
    if size and max(im.size) > size:
        im = im.resize((size, size * im.size[1] // im.size[0]), Image.LANCZOS)
    return im


def build(lid, spec=None, out=None, verbose=True):
    """one look -> library/3d/people/<lid>.glb; returns the stats lines"""
    import numpy as np
    spec = dict(spec or LOOKS[lid]); out = out or glb_path(lid)
    t0 = time.time()
    sex = spec.get("sex", "male")
    macro = body_macro(spec)
    V, VT, F, FT, G = base_mesh(**macro)
    ymin = V[:BODY_N, 1].min(); k_ = spec.get("stature", 1.78 if sex == "male" else 1.65) * 10 / (V[:BODY_N, 1].max() - ymin)
    V = (V - [0, ymin, 0]) * k_ + [0, ymin, 0]                          # the longer-legged body at a normal stature (1.78 / 1.65 m)
    order, par, heads, tails = rig(V)
    Wb = weights(order, len(V))
    fnorm = faceless(V, Wb, order, F, G, spec.get("face")) if spec.get("faceless", True) else {}
    root = heads["Root"].copy()
    to_m = lambda X: (X - root) * .1
    Hm = {NAME.get(n, n): to_m(heads[n]) for n in order}
    Tm = {NAME.get(n, n): to_m(tails[n]) for n in order}
    names = [NAME.get(n, n) for n in order]
    parent = {NAME.get(n, n): NAME.get(par[n], par[n]) if par[n] else None for n in order}
    U = ual_rest()

    def direction(Hh, n, leaf_tail=None):
        c = MAIN.get(n)
        if c and c in Hh:
            d = Hh[c] - Hh[n]
        elif leaf_tail is not None:
            d = leaf_tail - Hh[n]
        else:
            return None
        return d / (np.linalg.norm(d) or 1)
    Uh = {k: v[0] for k, v in U.items()}
    Rb = {}
    for n in names:
        qu = U[n][1]
        du = direction(Uh, n, Uh.get(LEAF.get(n)) if LEAF.get(n) in Uh else None)
        dm = direction(Hm, n, Tm[n])
        if n == "root" or du is None or dm is None:
            al = np.array([0, 0, 0, 1.0])
            if n != "root" and parent[n]:
                al = qmul(Rb[parent[n]][0], qinv(U[parent[n]][1]))      # the same turn as the parent
            Rb[n] = (qmul(al, qu), al); continue
        al = qfrom(du, dm)
        Rb[n] = (qmul(al, qu), al)
    hip_scale = float(Hm["pelvis"][1] / Uh["pelvis"][1])
    hip_y, neck_y = float(Hm["thigh_l"][1]), float(Hm["neck_01"][1])

    g = GLB()
    arm = g.node({"name": "Armature", "children": []}, root=True)
    jidx = {}
    for n in names:
        q = Rb[n][0]
        if parent[n]:
            pq = Rb[parent[n]][0]; t = qrot(qinv(pq), Hm[n] - Hm[parent[n]]); lq = qmul(qinv(pq), q)
        else:
            t = Hm[n]; lq = q
        jidx[n] = g.node({"name": n, "translation": [float(x) for x in t], "rotation": [float(x) for x in lq / np.linalg.norm(lq)], "children": []})
        (g.j["nodes"][jidx[parent[n]]] if parent[n] else g.j["nodes"][arm])["children"].append(jidx[n])
    ibm = []
    for n in names:
        M = np.eye(4); M[:3, :3] = qmat(Rb[n][0]); M[:3, 3] = Hm[n]
        ibm.append(np.linalg.inv(M).T.reshape(-1))
    g.j["skins"].append({"joints": [jidx[n] for n in names], "skeleton": jidx["root"], "inverseBindMatrices": g.acc(np.array(ibm, np.float32).reshape(-1, 16), "MAT4"), "name": "mh"})
    for nd in g.j["nodes"]:
        if not nd.get("children"):
            nd.pop("children", None)
    tex = spec.get("tex", 1024)

    def add_mesh(name, P, UV, T, TT, Wv, mat, nfix=None, extra=None):
        u = unweld(P, UV, T, TT)
        pos = to_m(u["pos"]).astype(np.float32)
        # round 3: normals from the WELDED mesh (one per position), then copied to its glTF vertices - per unwelded vertex they broke
        # at every UV seam: hard light / dark panels on cloth (a skirt's lap read as a hard-edged "W")
        nrm = normals(to_m(np.asarray(P, np.float64)), np.asarray(T))[u["src"]].astype(np.float32)
        if nfix:
            for kk, v in enumerate(u["src"]):
                if int(v) in nfix:
                    nrm[kk] = nfix[int(v)]
        ji, jw = top4(Wv[u["src"]])
        uv = u["uv"].copy(); uv[:, 1] = 1 - uv[:, 1]
        attrs = {"POSITION": g.acc(pos, "VEC3", 34962, True), "NORMAL": g.acc(nrm, "VEC3", 34962), "TEXCOORD_0": g.acc(uv.astype(np.float32), "VEC2", 34962),
                 "JOINTS_0": g.acc(ji, "VEC4", 34962), "WEIGHTS_0": g.acc(jw, "VEC4", 34962)}
        for k, arr in (extra or {}).items():                           # custom attributes ("_SCALP", "_HAIR"), per source vertex
            a_ = np.ascontiguousarray(arr[u["src"]], np.float32)
            attrs[k] = g.acc(a_, "SCALAR" if a_.ndim == 1 else "VEC%d" % a_.shape[1], 34962)
        idx = u["idx"].astype(np.uint32 if len(pos) > 65535 else np.uint16).reshape(-1)
        g.j["meshes"].append({"name": name, "primitives": [{"attributes": attrs, "indices": g.acc(idx, "SCALAR", 34963), "material": mat}]})
        g.j["nodes"][arm]["children"].append(g.node({"name": name, "mesh": len(g.j["meshes"]) - 1, "skin": 0}))
        return len(pos), len(idx) // 3

    stats, hide, items = [], set(), []
    for c in spec.get("clothes", []):                                   # clothes first: they say which body skin they hide
        clo = load_mhclo(item_file(c, "clothes")); items.append(("clothes", c, clo))
        hide.update(clo["delete"].tolist() if len(clo["delete"]) else covered(V, F, G, fit(clo, V)).tolist())
    Vc = V.copy()                                                       # the clothes are fitted to the body before the neck grows out
    if spec.get("collar", True):
        cl = [fit(clo, Vc) for kind, nm, clo in items if kind == "clothes" and dict(ROLES, **(spec.get("roles") or {})).get(nm) != "other"]
        close_collar(V, F, G, Wb, order, np.concatenate(cl) if cl else np.zeros((0, 3)))
    from studio.doc3d import hair as HR
    cut = HR.style(spec.get("hair")) if spec.get("hair") else None      # a strand-card haircut grown here (hair.py), or a MakeHuman item
    if spec.get("hair") and not cut:
        items.append(("hair", spec["hair"], load_mhclo(item_file(spec["hair"], "hair"))))
    bm = g.material({"name": "skin", "pbrMetallicRoughness": {"baseColorFactor": [.69, .44, .32, 1], "metallicFactor": 0, "roughnessFactor": .52}})
    bf = [(f, t) for f, t, gg in zip(F, FT, G) if gg == "body" and not any(v in hide for v in f)]
    T, TT = tri_faces([f for f, _ in bf], [t for _, t in bf])
    extra = {}
    hc = None
    if cut:
        vg = vgroups(); cube = lambda n: V[[i for a, b in vg[n] for i in range(a, b + 1)]].mean(0)
        bodyT = tri_faces(*[[f for f, gg in zip(F, G) if gg == "body"]] * 2)[0]
        hc = HR.grow(V, bodyT, Wb, cube("joint-l-eye"), cube("joint-r-eye"), cut, BODY_N, seed=sum(map(ord, lid)))
        extra["_SCALP"] = hc["scalp"]                                   # the scalp under the hair, painted in its colour, faded out
    elif spec.get("hair"):                                              # the scalp under the hair: a mask the runtime paints in the
        extra["_SCALP"] = scalp(V, F, G, fit(items[-1][2], V), hair_alpha(items[-1][2], spec["hair"]))   # hair's colour (no bald line)
    stats.append(("body",) + add_mesh("body", V, VT, T, TT, Wb, bm, fnorm, extra))
    if hc:                                                              # the strand cards: one mesh, the strand atlas, kind "hairc"
        nP = len(hc["P"]); ar = np.arange(nP)
        img = hc["atlas"]; a = np.asarray(img).astype(np.float64) / 255
        col = np.array([int(cut.get("color", "#2a2019")[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        m = {"name": "hair_cards", "alphaMode": "MASK", "alphaCutoff": .35, "doubleSided": True,
             "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .55, "baseColorTexture": {"index": g.image(img, "PNG")}},
             "extras": {"kind": "hairc", "style": cut["style"], "color": cut.get("color", "#2a2019"),
                        "mean": [round(float(v), 5) for v in _lin(col)], "ref": round(float((a[..., :3][a[..., 3] > .5] @ [.2126, .7152, .0722]).mean()), 4)}}
        nfx = {int(i): v / (np.linalg.norm(v) + 1e-9) for i, v in enumerate(hc["N"])}
        stats.append(("hair_cards",) + add_mesh("hair_cards", hc["P"], hc["UV"], hc["T"], hc["T"], hc["W"], g.material(m), nfx, {"_HAIR": hc["K"]}))
    roles = dict(ROLES, **(spec.get("roles") or {}))
    reg_log, cloth_pts = {}, []
    for kind, nm, clo in items:
        PV, PVT, PF, PFT, _ = load_obj(os.path.join(clo["dir"], clo["info"].get("obj_file", nm + ".obj")))
        P = fit(clo, Vc)
        if kind == "clothes" and roles.get(nm) != "other" and spec.get("upper", "jacket") == "jacket" and spec.get("pads", .55):
            P = soften_pads(P, Vc, F, G, heads, spec.get("pads", .55))   # narrower, softer suit shoulders
        inf = (spec.get("inflate") or {}).get(nm)                          # an outer layer pushed off the one under it (dm)
        if inf:
            PF_t = tri_faces(PF, PF)[0]; Pn = normals(P, PF_t); P = P + Pn * inf
        if kind == "clothes" and roles.get(nm) != "other":
            cloth_pts.append((to_m(P), tri_faces(PF, PFT)[0]))
        Wv = (Wb[clo["refs"]] * clo["w"][..., None]).sum(1)
        mat = load_mhmat(os.path.join(clo["dir"], clo["info"].get("material", nm + ".mhmat")))
        dif = _tex_path(clo["dir"], mat.get("diffuseTexture")); nor = _tex_path(clo["dir"], mat.get("normalmapTexture"))
        m = {"name": nm, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .85 if kind == "clothes" else .6}, "extras": {"kind": kind}}
        T, TT = tri_faces(PF, PFT)
        if kind == "hair" or mat.get("transparent", "False") == "True":
            m["alphaMode"] = "MASK"; m["alphaCutoff"] = .45; m["doubleSided"] = True
            if dif:
                im = _load_img(dif, size=tex, mode="RGBA"); a = np.asarray(im).astype(np.float64) / 255
                m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": g.image(im, "PNG")}
                sel = a[..., 3] > .5
                if sel.any():
                    m["extras"]["mean"] = [round(float(v), 5) for v in _lin(a[..., :3][sel]).mean(0)]
        elif dif:
            patch = list(PATCH.get(nm, [])) + [tuple(x) for x in (spec.get("patch") or {}).get(nm, [])]
            im = _load_img(dif, patch, size=tex)
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": g.image(im)}
            role = roles.get(nm)
            mask, mean, log = regions(to_m(P), PVT, T, TT, im, role, spec.get("upper", "jacket"), hip_y, neck_y)
            m["extras"]["mean"] = mean
            if role:
                m["extras"]["role"] = role
            if mask is not None:
                m["extras"]["mask"] = g.image(mask, "PNG")
            reg_log[nm] = log
        if nor:
            m["normalTexture"] = {"index": g.image(_load_img(nor, size=tex), q=92)}
        if mat.get("backfaceCull", "True") == "False":
            m["doubleSided"] = True
        stats.append((nm,) + add_mesh(nm, P, PVT, T, TT, Wv, g.material(m)))
    if spec.get("coat") is not None and spec.get("coat") is not False:   # an overcoat: the jacket + a coat skirt made here
        full, uv, T, TT = coat_skirt(Vc, F, G, spec["coat"] if isinstance(spec["coat"], dict) else {})
        wim = wool(512, width=2048, front=.5)
        mean = {"jacket": [round(float(v), 5) for v in _lin(np.asarray(wim).astype(np.float64) / 255).reshape(-1, 3).mean(0)]}
        m = {"name": "coat_skirt", "doubleSided": True, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .9,
             "baseColorTexture": {"index": g.image(wim, q=90)}}, "extras": {"kind": "clothes", "role": "jacket", "mean": mean}}
        stats.append(("coat_skirt",) + add_mesh("coat_skirt", full, uv, T, TT, Wb, g.material(m)))
        cs_ = spec["coat"] if isinstance(spec["coat"], dict) else {}
        if cs_.get("belt", True):                                       # the belt over the join (round 3)
            used = np.unique(T.reshape(-1))
            bl = coat_belt(full[used], None, cs_.get("top", 2.35), Wb[used])
            if bl is not None:
                bp, buv, bt, bw = bl
                bc = cs_.get("beltColor", [.06, .05, .045])
                mb = {"name": "coat_belt", "doubleSided": True, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .6, "baseColorFactor": list(bc) + [1]},
                      "extras": {"kind": "other"}}
                stats.append(("coat_belt",) + add_mesh("coat_belt", bp, buv, bt, bt, bw, g.material(mb)))
    height = float((V[:BODY_N, 1].max() - root[1]) * .1)
    g.j["nodes"][arm]["extras"] = {"hipScale": hip_scale, "height": round(height, 4), "look": lid, "spec": spec, "defaults": spec.get("defaults") or {},
                                   "anchors": anchors(V, Wb, order, to_m, cloth_pts, hip_y, neck_y, tri_faces(*[[f for f, gg in zip(F, G) if gg == "body"]] * 2)[0]),
                                   "licence": "CC0 1.0 - built by studio/doc3d/people.py from MakeHuman / MPFB2 CC0 data"}
    g.save(out)
    if verbose:
        for nm, log in reg_log.items():
            cnt = {}
            for v in log.values():
                cnt[v[0] + ("+tie" if v[-1] == "+tie" else "")] = cnt.get(v[0] + ("+tie" if v[-1] == "+tie" else ""), 0) + 1
            print(f"  regions {nm:36s} " + ", ".join(f"{k} x{v}" for k, v in sorted(cnt.items())))
        for s in stats:
            print(f"  {s[0]:36s} {s[1]:6d} verts {s[2]:6d} tris")
        print(f"[people] {lid}: {out} {os.path.getsize(out) / 1e6:.1f} MB, {height:.2f} m, hipScale {hip_scale:.3f} ({time.time() - t0:.0f} s)")
    return stats


def fetch(lids):
    """the CC0 source data the looks need (nothing is built)"""
    for lid in lids:
        L = LOOKS[lid]
        sex = L.get("sex", "male")
        for f, _ in macro_targets(**body_macro(L)):
            mpfb(D + "targets/macrodetails/" + f)
        for rel in ("3dobjs/base.obj", "mesh_metadata/basemesh_vertex_groups.json", "rigs/standard/rig.game_engine.json", "rigs/standard/weights.game_engine.json"):
            mpfb(D + rel)
        for c in L.get("clothes", []):
            asset_dir(c, "clothes")
        if L.get("hair"):
            asset_dir(L["hair"], "hair")
    print(f"[people] source data ready in {SRC}")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    want = [x for x in a[1:] if not x.startswith("--")]
    lids = list(LOOKS) if not want or want == ["all"] else want
    bad = [x for x in lids if x not in LOOKS]
    if bad:
        raise SystemExit(f"unknown look(s): {', '.join(bad)} - python -m studio.doc3d.people list")
    if a[0] == "list":
        for lid, L in LOOKS.items():
            p = glb_path(lid)
            print(f"  {lid:9s} outfit {L['outfit']:7s} {L['sex']:6s} {'+'.join(L['clothes'] + (['coat'] if 'coat' in L else []))} / hair {L.get('hair')}"
                  f"  {'%.1f MB' % (os.path.getsize(p) / 1e6) if os.path.exists(p) else 'NOT BUILT'}  - {L.get('note', '')}")
    elif a[0] == "fetch":
        fetch(lids)
    elif a[0] == "lock":
        lock()
    elif a[0] == "build":
        os.makedirs(PEOPLE, exist_ok=True)
        for lid in lids:
            build(lid)
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
