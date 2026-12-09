# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d assets: Poly Haven (CC0) textures + models, downloaded on first use and copied into a project's page.

  python -m studio.doc3d.assets tex <id> [<id> ...] [--res 1k|2k]     PBR texture -> library/3d/textures/<id>/{diff,nor,rough}.jpg
  python -m studio.doc3d.assets model <id> [<id> ...]                 model (glTF) -> library/3d/models/<id>/ (studio.threed.models)
  python -m studio.doc3d.assets list                                  what doc3d has downloaded + the licence of each

Only Poly Haven (polyhaven.com, every asset CC0 1.0 = public domain, free for monetised videos, no credit needed). Every id used
is listed in library/3d/CREDITS ("doc3d CASE FILE assets"). The build (studio/doc3d/__init__.py) calls need() for every
"tex" / "ph:<id>" a doc.json names, so a member's PC fetches what a video needs the first time it is built - plus the builders'
DEFAULT textures (wanted()): asphalt_02 + concrete_pavement (streets), large_red_bricks / concrete_tile_facade / sandstone_blocks_08
(brick / modern / classical facades), dirty_carpet + poly_wool_herringbone + rough_linen (the airliner cabin's carpet, seat cloth,
head-rest covers), brown_leather (briefcase), rough_linen (the bank bag), pine_bark (conifers).
Not here: the realistic people - library/3d/people/*.glb are in git (studio/doc3d/people.py builds them; its CC0 MakeHuman source
data is fetched only when someone builds a new look).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, shutil, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, "library", "3d", "textures")
MOD = os.path.join(ROOT, "library", "3d", "models")
UA = {"User-Agent": "Rona/1.0 (Rona tool)"}
MAPS = {"diff": ["Diffuse"], "nor": ["nor_gl"], "rough": ["Rough"], "arm": ["arm"]}   # arm = AO / rough / metal packed (fallback)


def _get(url, timeout=120):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def _why(e):
    code = getattr(e, "code", None)
    return f"HTTP {code}" if code else str(getattr(e, "reason", None) or e)[:160]


def tex(tid, res="1k"):
    """a Poly Haven texture set -> library/3d/textures/<id>/diff.jpg, nor.jpg, rough.jpg (+ licence.txt); returns the folder.
    licence.txt is written LAST and marks a complete set: the maps download into <id>.tmp/ and move into place only when every one
    of them is there, so an interrupted download is fetched again next time (never a set missing its normal / roughness maps)."""
    d = os.path.join(TEX, tid)
    if os.path.exists(os.path.join(d, "licence.txt")) and os.path.exists(os.path.join(d, "diff.jpg")):
        return d
    tmp = d + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp, exist_ok=True)
    try:
        try:
            files = json.loads(_get(f"https://api.polyhaven.com/files/{tid}"))
        except Exception as e:
            if getattr(e, "code", None) == 404:
                raise SystemExit(f"[doc3d] Poly Haven has no texture '{tid}' ({_why(e)}) - check the id in doc.json (polyhaven.com/textures)")
            raise SystemExit(f"[doc3d] Poly Haven texture '{tid}' could not be downloaded ({_why(e)}) - the first build of a doc needs the "
                             f"internet (CC0 textures from polyhaven.com are fetched once per PC)")
        got = []
        for name, keys in MAPS.items():
            for k in keys:
                e = ((files.get(k) or {}).get(res) or (files.get(k) or {}).get("1k") or {}).get("jpg")
                if e:
                    try:
                        data = _get(e["url"])
                    except Exception as ex:
                        raise SystemExit(f"[doc3d] Poly Haven texture '{tid}': its {name} map could not be downloaded ({_why(ex)}) - check the "
                                         f"internet connection and build again")
                    open(os.path.join(tmp, name + ".jpg"), "wb").write(data); got.append(name)
                    break
        if "diff" not in got:
            raise SystemExit(f"[doc3d] Poly Haven texture '{tid}' has no colour map - check the id in doc.json")
        open(os.path.join(tmp, "licence.txt"), "w").write(f"{tid} - Poly Haven (https://polyhaven.com/a/{tid}) - CC0 1.0 (public domain)\n")
        shutil.rmtree(d, ignore_errors=True)                           # a half set from an older, interrupted download
        os.replace(tmp, d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[doc3d] texture {tid}: {', '.join(got)} ({res}, CC0 Poly Haven)")
    return d


def model(mid, res="1k"):
    """a Poly Haven model -> library/3d/models/<id>/<id>_1k.gltf (+ bin + textures); returns the .gltf path"""
    from studio.threed.models import get
    try:
        p = get("ph:" + mid, res)
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit(f"[doc3d] Poly Haven model '{mid}' could not be downloaded ({_why(e)}) - check the id in doc.json and the internet "
                         f"connection (CC0 models from polyhaven.com are fetched once per PC)")
    lic = os.path.join(os.path.dirname(p), "licence.txt")
    if not os.path.exists(lic):
        open(lic, "w").write(f"{mid} - Poly Haven (https://polyhaven.com/a/{mid}) - CC0 1.0 (public domain)\n")
    return p


def wanted(doc):
    """every texture id and Poly Haven model id a doc.json names: {"tex": "<id>"} anywhere, "texture": "<id>", items
    {"kind": "ph", "id": "<id>"} / {"kind": "model", "ph": "<id>"}"""
    tx, md = set(), set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("tex", "texture") and isinstance(v, str) and v and not v.startswith(("#", "proc:")):
                    tx.add(v)
                elif k in ("tex", "texture") and isinstance(v, dict) and v.get("id"):
                    tx.add(v["id"])
                elif k == "ph" and isinstance(v, str):
                    md.add(v)
                else:
                    walk(v)
            if o.get("kind") == "ph" and isinstance(o.get("id"), str):
                md.add(o["id"])
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(doc)
    for s in (doc.get("sets") or {}).values():                       # plain texture ids in material keys + the builders' defaults
        for k in ("floor", "wall", "ceiling", "ground"):
            v = s.get(k)
            if isinstance(v, str) and v and not v.startswith("#"):
                tx.add(v)
        if s.get("type") == "street":
            tx.add("asphalt_02")
            if s.get("sidewalks"):
                tx.add("concrete_pavement")
            if any(not b.get("tex") and not b.get("color") for b in s.get("buildings") or []):
                tx.add("large_red_bricks")
        if s.get("shape") == "cabin" and not s.get("floor"):
            tx.add("dirty_carpet")
        if s.get("shape") == "cabin" and s.get("style") != "tube":    # the real cabin's seat cloth + head-rest covers (sets: cabin)
            rows = s.get("rows") or {}
            if not rows.get("fabric"):
                tx.add("poly_wool_herringbone")
            if not rows.get("coverTex"):
                tx.add("rough_linen")
        for b in s.get("buildings") or []:                            # facades with depth: their default walls
            if b.get("tex") or b.get("color") or b.get("style") == "flat":
                continue
            st = b.get("style") or ("classical" if b.get("columns") else "modern" if b.get("ground") in ("terminal", "glass", "lobby") else "brick")
            tx.add({"classical": "sandstone_blocks_08", "modern": "concrete_tile_facade"}.get(st, "large_red_bricks"))
        for it in list(s.get("items") or []) + [sc.get("item") or {"kind": sc.get("kind")} for sc in s.get("scatter") or []]:
            if it.get("kind") == "briefcase" and not it.get("tex"):
                tx.add("brown_leather")
            if it.get("kind") == "moneybag" and not it.get("tex"):    # the canvas weave of the bank bag (money.js)
                tx.add("rough_linen")
            if it.get("kind") == "pine" and not it.get("bark"):       # needle-card conifers: real bark
                tx.add("pine_bark")
            for k in ("top", "stone"):
                if isinstance(it.get(k), str) and not it[k].startswith("#"):
                    tx.add(it[k])
    return sorted(tx), sorted(md)


def need(doc, hf):
    """download what doc.json needs (once per PC) and copy it into hf/assets/tex/<id>/ and hf/assets/ph/<id>/"""
    tx, md = wanted(doc)
    for t in tx:
        src = tex(t)
        dst = os.path.join(hf, "assets", "tex", t)
        if not os.path.exists(os.path.join(dst, "diff.jpg")):
            shutil.copytree(src, dst, dirs_exist_ok=True)
    for m in md:
        p = model(m)
        dst = os.path.join(hf, "assets", "ph", m)
        if not os.path.exists(os.path.join(dst, os.path.basename(p))):
            shutil.copytree(os.path.dirname(p), dst, dirs_exist_ok=True)
    have = {"tex": {t: sorted(f[:-4] for f in os.listdir(os.path.join(hf, "assets", "tex", t)) if f.endswith(".jpg")) for t in tx},
            "ph": {m: f"assets/ph/{m}/{m}_1k.gltf" for m in md}}
    if tx or md:                                                      # Poly Haven API terms (2.5): say where the assets come from
        print(f"[doc3d] Textures & models: Poly Haven (polyhaven.com, CC0) - {len(tx)} textures, {len(md)} models")
    return have


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    res = a[a.index("--res") + 1] if "--res" in a else "1k"
    ids = [x for x in a[1:] if not x.startswith("--") and x != res]
    if a[0] == "tex":
        for t in ids:
            print(tex(t, res))
    elif a[0] == "model":
        for m in ids:
            print(model(m))
    elif a[0] == "list":
        for base in (TEX, MOD):
            for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
                lic = os.path.join(base, d, "licence.txt")
                if os.path.exists(lic):
                    print(open(lic).read().strip())
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
