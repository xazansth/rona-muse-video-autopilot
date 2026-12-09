# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Find 3D models for a script: the tool's own library first, then free CC0 sources online.

  python -m studio.threed.models search "<what>" [more words...]     best matches (local + Poly Haven), with licence
  python -m studio.threed.models get <source:id>                      download into library/3d/models/<id>/ (CC0 only)

Sources (all CC0 = free for any use, no credit needed, safe to ship to members):
  local:   library/3d/human (UAL1+2 mannequin, 86 animations), library/3d/animals (12 animated animals), library/3d/models
  ph:      Poly Haven models (521: props, nature, rocks, trees, furniture, tools, food, buildings ...) - open API, no key
  sf:      Sketchfab (the biggest library: animals, armour, weapons, vehicles, buildings ...) - needs SKETCHFAB_TOKEN in .env;
           only downloadable models with a licence that allows monetised videos: CC0, CC-BY, CC-BY-SA (never -NC).
           CC-BY / BY-SA need a credit line: get() writes it to CREDITS.txt next to the model and the build adds it to
           the project's credits.txt (paste into the video description). Sketchfab models stay on this PC (not shipped).
A scene uses the result as "model": "human" | "<Animal>" | "ph:<id>" | "sf:<uid>" | a path."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(REPO, "library", "3d")
CACHE = os.path.join(LIB, ".polyhaven_models.json")
UA = {"User-Agent": "Rona/1.0 (Rona tool)"}


def _get(url, timeout=60, auth=False):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    h = dict(UA)
    if auth:
        h["Authorization"] = f"Token {_sf_token()}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read()


def _sf_token():
    for f in (os.path.join(REPO, ".env"),):
        if os.path.exists(f):
            for l in open(f, encoding="utf-8"):
                if l.strip().startswith("SKETCHFAB_TOKEN="):
                    return l.split("=", 1)[1].strip().strip('"')
    return os.environ.get("SKETCHFAB_TOKEN", "")


SF_OK = {"cc0": "CC0", "by": "CC-BY", "by-sa": "CC-BY-SA"}


def sf_search(query, n=12, animated=False):
    from urllib.parse import quote
    out = []
    for lic in SF_OK:
        url = (f"https://api.sketchfab.com/v3/search?type=models&q={quote(query)}&downloadable=true&license={lic}&count={n}"
               + ("&animated=true" if animated else "") + "&sort_by=-likeCount")
        try:
            for r in json.loads(_get(url, auth=True)).get("results", []):
                out.append({"id": f"sf:{r['uid']}", "name": r.get("name", ""), "source": f"Sketchfab ({SF_OK[lic]}) by {r.get('user', {}).get('displayName', '?')}",
                            "likes": r.get("likeCount", 0), "faces": r.get("faceCount", 0), "animated": bool(r.get("animationCount")),
                            "author": r.get("user", {}).get("displayName", ""), "license": SF_OK[lic], "url": r.get("viewerUrl", "")})
        except Exception as e:
            print("Sketchfab search failed:", str(e)[:100]); break
    return out


STOP = {"for", "the", "and", "with", "free", "rigged", "download", "game", "ready", "model", "low", "poly", "lowpoly", "pbr", "ue4", "ue5"}


def _words(s):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 and w not in STOP}


def _ph_catalog():
    if not os.path.exists(CACHE) or os.path.getsize(CACHE) < 1000:
        open(CACHE, "wb").write(_get("https://api.polyhaven.com/assets?t=models"))
    return json.load(open(CACHE, encoding="utf-8"))


def _local():
    out = [{"id": "human", "name": "Human (mannequin, 86 animations: run, punch, fall, sit, swim, sword...)", "tags": "human man woman person people crowd soldier worker", "src": "local"}]
    for d in ("animals", "models"):
        p = os.path.join(LIB, d)
        for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            n = os.path.splitext(f)[0]
            out.append({"id": n if d == "animals" else f"ph:{n}" if os.path.isdir(os.path.join(p, f)) else n,
                        "name": n.replace("_", " "), "tags": n.replace("_", " ") + (" animal" if d == "animals" else ""), "src": "local"})
    return out


def search(query, n=8):
    q = _words(query)
    hits = []
    for m in _local():
        sc = len(q & _words(m["tags"] + " " + m["name"])) * 2 + .5
        if sc > .5:
            hits.append((sc, m["id"], m["name"], "local (CC0, already in the tool)"))
    try:
        for k, v in _ph_catalog().items():
            sc = len(q & _words(" ".join([v.get("name", ""), *v.get("tags", []), *v.get("categories", [])])))
            if sc:
                hits.append((sc, f"ph:{k}", v.get("name", k), "Poly Haven (CC0)"))
    except Exception as e:
        print("Poly Haven unreachable:", str(e)[:80])
    if _sf_token():
        for m in sf_search(query):
            sc = len(q & _words(m["name"])) + min(m["likes"], 500) / 500 + (.5 if m["license"] == "CC0" else 0) - (1 if m["faces"] > 300000 else 0)
            if sc > 0:
                hits.append((sc, m["id"], m["name"] + (" [animated]" if m["animated"] else "") + f" ({m['faces'] // 1000}k faces)", m["source"]))
    hits.sort(key=lambda h: -h[0])
    seen, out = set(), []
    for h in hits:
        if h[1] not in seen:
            seen.add(h[1]); out.append({"id": h[1], "name": h[2], "source": h[3], "score": h[0]})
    return out[:n]


def sf_get(uid):
    """download a Sketchfab model (glTF zip) into library/3d/models/sf_<uid>/ + CREDITS.txt; returns the .gltf path"""
    import zipfile, io
    d = os.path.join(LIB, "models", f"sf_{uid}")
    main = os.path.join(d, "scene.gltf")
    if os.path.exists(main):
        return main
    info = json.loads(_get(f"https://api.sketchfab.com/v3/models/{uid}", auth=True))
    lic = (info.get("license") or {}).get("slug", "")
    if lic not in SF_OK:
        raise SystemExit(f"licence {lic or '?'} does not allow monetised use - pick another model")
    dl = json.loads(_get(f"https://api.sketchfab.com/v3/models/{uid}/download", auth=True))
    z = zipfile.ZipFile(io.BytesIO(_get(dl["gltf"]["url"], timeout=300)))
    for n in z.namelist():
        if ".." in n or n.startswith(("/", "\\")):
            raise SystemExit("unsafe file name in the model zip")
    os.makedirs(d, exist_ok=True); z.extractall(d)
    credit = f'"{info.get("name")}" by {info.get("user", {}).get("displayName")} ({info.get("viewerUrl")}) - {SF_OK[lic]}'
    open(os.path.join(d, "CREDITS.txt"), "w", encoding="utf-8").write(credit + "\n")
    from studio.threed import _slim
    _slim(d)                                           # 4K-8K textures -> 2K colour / 1K data maps: faster loads, no visible change
    print(f"[models] {info.get('name')}: {sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs) / 1e6:.1f} MB, {SF_OK[lic]} -> {d}")
    return main


def get(mid, res="1k"):
    if mid.startswith("sf:"):
        return sf_get(mid[3:])
    """download a Poly Haven model (gltf + bin + textures) into library/3d/models/<id>/ ; returns the .gltf path"""
    if not mid.startswith("ph:"):
        raise SystemExit("only ph:<id> models are downloaded; local models are already in the tool")
    k = mid[3:]
    d = os.path.join(LIB, "models", k)
    main = os.path.join(d, f"{k}_{res}.gltf")
    if os.path.exists(main):
        return main
    files = json.loads(_get(f"https://api.polyhaven.com/files/{k}"))
    g = files["gltf"][res]["gltf"]
    os.makedirs(d, exist_ok=True)
    for rel, info in g.get("include", {}).items():
        dst = os.path.join(d, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(_get(info["url"]))
    open(main, "wb").write(_get(g["url"]))
    print(f"[models] {k}: {sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs) / 1e6:.1f} MB (CC0, Poly Haven) -> {d}")
    return main


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "search":
        for m in search(" ".join(a[1:])):
            print(f"  {m['id']:38s} {m['name'][:50]:50s} {m['source']}")
    elif a[0] == "get":
        print(get(a[1]))
