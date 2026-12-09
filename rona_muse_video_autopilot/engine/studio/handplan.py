# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Hand-plan engine for footage-first videos (used by projects/<slug>/make_plan.py).

A make_plan script defines GROUPS (name -> pool films) and SHOTS rows (time, src, note, overlays[, template]):
  src  "grp"       next unused clean take of that film group (pool/cat/segments.json), auto-assigned
       ("V", f, t)  exact moment of film f      ("I", photo) pool photo      ("F", f, t|None) still frame of film f
       None         template-only shot (backdrop frame)
Long rows are split at word starts into ~3.6 s cuts from the same group, never inside an overlay window.
Template values: "self" -> this shot's own media, "items" (in a list) -> item-card photos, "CLIP:grp" 7 s clip,
"FR:grp" / "FR:film@t" frame, "CUT:film[@t]" rembg cutout, "pool:x" pool file.
overrides.json {note: src} replaces a row's source after review; banned.json [[film, a, e], ...] removes windows from auto-picking."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, subprocess, sys
from studio import enc as ENC  # noqa: E402  (NVENC when available)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VF = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p"


def build(R, GROUPS, SHOTS, plan_extra=None, points=None, fallback=("ocean",), target=3.6, maxd=4.8, whip_every=5, check=False, crops=None, gaps=None, strict=False):
    from studio import joblock; joblock.guard_plan(os.path.basename(os.path.normpath(R)), "rebuild the hand plan")
    STRICT = strict
    slug = os.path.basename(R); rel = f"projects/{slug}"
    POOL = os.path.join(R, "pool")
    W = json.load(open(os.path.join(R, "words.json"), encoding="utf-8")); words = W["words"]
    sp = os.path.join(POOL, "cat", "segments.json")
    SEG = json.load(open(sp)) if os.path.exists(sp) or not check else []
    FILMS = json.load(open(os.path.join(POOL, "films.json"), encoding="utf-8")) if os.path.exists(os.path.join(POOL, "films.json")) else {}
    if os.path.exists(os.path.join(R, "films_extra.json")):
        FILMS.update(json.load(open(os.path.join(R, "films_extra.json"), encoding="utf-8")))
    jl = lambda n, d: json.load(open(os.path.join(R, n), encoding="utf-8")) if os.path.exists(os.path.join(R, n)) else d
    OVR, BAN, PIN = jl("overrides.json", {}), jl("banned.json", []), jl("pinned.json", {})
    PREV = {v["note"]: v["src"] for v in jl("assigned.json", {}).values() if v.get("src")}   # sticky picks across rebuilds
    crops = crops or {}
    starts = [w["s"] for w in words]

    def snap(t):
        if t < 0.3: return 0.0
        c = min(starts, key=lambda x: abs(x - t))
        return c if abs(c - t) < 0.7 else t

    def wfind(w, a, b):
        w = w.lower().strip("$").rstrip(".,")
        for x in words:
            if a - 0.01 <= x["s"] < b and x["w"].lower().strip(".,!?'\"$“”").startswith(w):
                return x["s"]
        return None

    from studio import commentary as CM            # commentary (movie / comic / game explainer): characters' close-ups are the footage
    com = (plan_extra or {}).get("commentary")     # (this hand plan's own "commentary" key, else what plan.json / the request /
    big = 10 ** 6 if (com if isinstance(com, bool) else CM.for_slug(slug)[0]) else 40   # a catalog style decided)
    KEEP = [s for s in SEG if s["face"] < big and s["luma"] > 25 and s.get("dup", 0) < 0.3]
    AV = {}
    for s in KEEP:
        if os.path.exists(os.path.join(POOL, s["film"] + ".mp4")):
            AV.setdefault(s["film"], []).append([s["a"], s["e"]])
    ALLOW = jl("allowed.json", {})                  # allowed.json {film: [[a, e], ...]}: hand-reviewed windows only (overrides the auto filters)
    for f, wins in ALLOW.items():
        if os.path.exists(os.path.join(POOL, f + ".mp4")):
            pts = sorted({p for x in SEG if x["film"] == f for p in (x["a"], x["e"])})   # split at the catalog's source cuts (no take across a cut)
            iv = []
            for wa, we in wins:
                edges = [wa] + [p for p in pts if wa < p < we] + [we]
                iv += [[edges[i] + (0.25 if i else 0), edges[i + 1] - 0.25] for i in range(len(edges) - 1) if edges[i + 1] - edges[i] >= 2]
            AV[f] = iv or [list(w) for w in wins]
    for b in BAN:                                   # cut banned windows out of the available takes
        if b[0] in AV:
            new = []
            for a, e in AV[b[0]]:
                if b[2] <= a or b[1] >= e: new.append([a, e]); continue
                if b[1] - a > 3: new.append([a, b[1] - 0.2])
                if e - b[2] > 3: new.append([b[2] + 0.2, e])
            AV[b[0]] = new
    import random
    for f in AV:                                    # visit takes in a fixed shuffled order: not every film's intro first
        random.Random(f).shuffle(AV[f])
    GPTR = {}
    ORIG = {f: [list(iv) for iv in v] for f, v in AV.items()}
    LASTUSE = {}                                   # (film, take start) -> times reused

    def reuse(group, need):
        """group exhausted: least-reused original take, mirrored, from its other end"""
        films = [f for f in GROUPS.get(group, [group]) if ORIG.get(f)]
        best = None
        for f in films:
            for iv in ORIG[f]:
                if iv[1] - iv[0] >= need:
                    k = (f, iv[0]); n = LASTUSE.get(k, 0)
                    if best is None or n < best[0]:
                        best = (n, f, iv)
        if not best:
            return None
        n, f, iv = best; LASTUSE[(f, iv[0])] = n + 1
        return f, (iv[1] - need if n % 2 == 0 else iv[0]), group     # repeat (recap-style), not mirrored

    def take_from(group, need, consume=True, strict=False):
        for g in [group] + ([] if strict else [x for x in fallback if x != group]):
            films = [f for f in GROUPS.get(g, [g]) if AV.get(f)]
            if not films: continue
            k0 = GPTR.get(g, 0)
            for j in range(len(films)):
                f = films[(k0 + j) % len(films)]
                for iv in AV[f]:
                    if iv[1] - iv[0] >= need:
                        a = iv[0]
                        if consume:
                            iv[0] = a + need + (gaps or {}).get(f, 8); GPTR[g] = k0 + j + 1        # 8 s gap: the next pick from one long take must look different
                        return f, a, g
        return None

    def anchor(t):
        """t = seconds, or "word@approx" -> start of that word nearest approx (rows stay on the spoken word after re-alignment)"""
        if isinstance(t, str):
            wd, _, ap = t.rpartition("@"); ap = float(ap)
            c = [x["s"] for x in words if abs(x["s"] - ap) < 12 and x["w"].lower().strip(".,!?'\"$“”").startswith(wd.lower())]
            if not c:
                print(f"ANCHOR NOT FOUND: {t}"); return ap
            return min(c, key=lambda x: abs(x - ap))
        return t

    rows = []
    for row in SHOTS:
        t, src, note, ovs = row[:4]
        t = anchor(t)
        rows.append({"t": snap(t), "src": src, "note": note, "ovs": ovs, "tpl": row[4] if len(row) > 4 else None})
    rows.sort(key=lambda r: r["t"])
    END = W["duration"] + 0.4

    def ends():
        for i, r in enumerate(rows):
            r["e"] = rows[i + 1]["t"] if i + 1 < len(rows) else END
    ends()
    # a template needs >= 2.2 s on screen: push the next row back to a later word start
    for i, r in enumerate(rows[:-1]):
        if r["tpl"] and r["e"] - r["t"] < 2.2:
            later = [x for x in starts if x >= r["t"] + 2.2]
            if later and later[0] < rows[i + 1]["e"] - 1.0:
                rows[i + 1]["t"] = later[0]
            elif not rows[i + 1]["tpl"]:              # no room: the template takes over the next row
                r["ovs"] += rows[i + 1]["ovs"]; rows[i + 1]["drop"] = True
    rows[:] = [r for r in rows if not r.get("drop")]
    ends()
    # a footage row under 1.6 s ("The proof.") merges into the next row (or the previous one if the next is a template)
    k = 0
    while k < len(rows):
        r = rows[k]
        if not r["tpl"] and r["e"] - r["t"] < 1.6 and len(rows) > 1:
            if k + 1 < len(rows) and not rows[k + 1]["tpl"]:
                nx = rows[k + 1]; nx["t"] = r["t"]; nx["ovs"] = r["ovs"] + nx["ovs"]
                if isinstance(r["src"], tuple) and not isinstance(nx["src"], tuple):
                    nx["src"] = r["src"]
                rows.pop(k); ends(); continue
            if k > 0 and not rows[k - 1]["tpl"]:
                rows[k - 1]["ovs"] += r["ovs"]; rows.pop(k); ends(); continue
        k += 1

    shots = []
    for r in rows:
        d = r["e"] - r["t"]
        grp = r["src"] if isinstance(r["src"], str) else (r["src"][1] if r["src"] and r["src"][0] == "V" else None)
        if r["tpl"] or d <= maxd or not grp:
            shots.append(r); continue
        prot = []                                   # no cut right as an overlay lands; overlays then span the cuts
        for o in r["ovs"]:
            t0 = wfind(o["at_word"], r["t"], r["e"]) or r["t"]
            prot.append((t0 - 0.5, t0 + 0.9))
            o["span"] = True
        cuts = [r["t"]]
        while r["e"] - cuts[-1] > maxd:
            cands = [x for x in starts if cuts[-1] + 2.6 <= x <= r["e"] - 2.6 and not any(a < x < b for a, b in prot)]
            if not cands: break
            cuts.append(min(cands, key=lambda x: abs(x - (cuts[-1] + target))))
        for k, c in enumerate(cuts):
            e = cuts[k + 1] if k + 1 < len(cuts) else r["e"]
            shots.append({"t": c, "e": e, "note": r["note"] + ("" if k == 0 else f" #{k}"), "tpl": None,
                          "src": r["src"] if k == 0 else grp,
                          "ovs": [o for o in r["ovs"] if c - 0.01 <= (wfind(o["at_word"], r["t"], r["e"]) or r["t"]) < e]})

    for k, s in enumerate(shots):                   # a spanning overlay must end before the next full-screen template
        for o in s["ovs"]:
            if not o.get("span"): continue
            t0 = wfind(o["at_word"], s["t"], s["e"]) or s["t"]
            nxt = next((x["t"] for x in shots[k + 1:] if x["tpl"]), END)
            o["dur"] = round(max(min(o.get("dur", 3.0), nxt - t0 - 0.3), 1.0), 2)
    bad = 0
    for i, s in enumerate(shots, 1):
        s["id"] = i
        if s["note"] in OVR:
            o = OVR[s["note"]]; s["src"] = tuple(o) if isinstance(o, list) else o
        if str(i) in PIN:                              # pinned.json: exact source per shot id (keeps rendered parts identical)
            s["src"] = tuple(PIN[str(i)])
        d = s["e"] - s["t"]
        fl = "  <-- short" if d < 1.4 else ("  <-- long" if d > 6.5 and not s["tpl"] else "")
        for o in s["ovs"]:
            if wfind(o["at_word"], s["t"], s["e"]) is None:
                fl += f"  <-- word '{o['at_word']}' not in shot"
        if fl:
            bad += 1; print(f"shot {i} {s['t']:.1f}-{s['e']:.1f} ({d:.1f}s) {s['note']}{fl}")
    print(len(shots), "shots,", bad, "flags,", sum(1 for s in shots if s["tpl"]), "templates")
    if check:
        return

    media = os.path.join(R, "media"); os.makedirs(media, exist_ok=True)
    cache_p = os.path.join(media, "_cache.json")
    CACHE = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    NEWC = {}
    reg = {}; extra_n = [0]

    def cached(dst, key):
        NEWC[dst] = key
        return CACHE.get(dst) == key and os.path.exists(os.path.join(R, dst))

    def carve(film, a, b):                          # remove [a, b] from the available takes of film
        new = []
        for iv in AV.get(film, []):
            if b <= iv[0] or a >= iv[1]: new.append(iv); continue
            if a - iv[0] > 2.6: new.append([iv[0], a - 0.3])
            if iv[1] - b > 2.6: new.append([b + 0.3, iv[1]])
        AV[film] = new

    def frame(film, t, dst):
        rd = os.path.relpath(dst, R).replace(os.sep, "/")
        if cached(rd, f"F|{film}|{t:.2f}|{crops.get(film, '')}"): return
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", os.path.join(POOL, film + ".mp4"), "-frames:v", "1",
                        "-vf", crops.get(film, "") + "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-q:v", "2", dst], check=True)

    def best_take(film):
        c = [s for s in KEEP if s["film"] == film]
        if not c:
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      os.path.join(POOL, film + ".mp4")], capture_output=True, text=True).stdout.strip() or 20)
            print("  (no catalogued take for", film, "- frame at 40%)"); return d * 0.4
        s = max(c, key=lambda s: s["e"] - s["a"])
        return (s["a"] + s["e"]) / 2

    def extra(spec):
        kind, _, arg = spec.partition(":")
        if kind == "pool":
            return f"{rel}/pool/{arg}"
        extra_n[0] += 1; n = extra_n[0]
        film, _, t = arg.partition("@")
        if kind == "CLIP":
            f, a, _ = take_from(film, 7.0)
            dst = f"media/x{n}.mp4"
            if not cached(dst, f"C|{f}|{a:.2f}|{crops.get(f, '')}"): ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-i", os.path.join(POOL, f + ".mp4"), "-t", "7", "-an", "-vf", crops.get(f, "") + VF,
                            *ENC.v(), os.path.join(R, dst)], check=True)
            return f"{rel}/{dst}"
        if film in GROUPS and not t:                    # film@t is always an exact frame, even if film is also a group name
            got = take_from(film, 4.0, consume=False) or reuse(film, 4.0)
            f, a, _ = got; t = a + 1.5; film = f
        elif not t:
            t = best_take(film)
        dst = f"media/x{n}.jpg"; frame(film, float(t), os.path.join(R, dst))
        if kind == "CUT":
            out = f"media/x{n}_cut.png"
            if not cached(out, f"X|{film}|{t}"): subprocess.run([sys.executable, "-m", "studio.cutout", os.path.join(R, dst), os.path.join(R, out)], cwd=REPO, check=True)
            return f"{rel}/{out}"
        return f"{rel}/{dst}"

    BADC = {}

    def clean_start(film, a, need, play):
        """Never let a source cut, dissolve or black flash show inside a shot: scan the film once (cached in pool/cat/bad_<film>.json)
        and move the take to the nearest clean start INSIDE the same reviewed / catalogued window. Unchanged if already clean."""
        from studio import clean_cuts as CC
        if film not in BADC:
            bp = os.path.join(POOL, "cat", f"bad_{film}.json")
            if os.path.exists(bp) and os.path.getmtime(bp) >= os.path.getmtime(os.path.join(POOL, film + ".mp4")):
                BADC[film] = json.load(open(bp))
            else:
                BADC[film] = sorted(CC.bad_times(CC.scores(os.path.join(POOL, film + ".mp4"))))
                os.makedirs(os.path.dirname(bp), exist_ok=True); json.dump(BADC[film], open(bp, "w"))
        bad = BADC[film]; vis0 = a + 0.3                       # the renderer starts every clip 0.3 s in
        flen = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                     os.path.join(POOL, film + ".mp4")], capture_output=True, text=True).stdout.strip() or 1e9)
        if not any(vis0 - 0.05 <= b <= vis0 + play + 0.05 for b in bad):
            return a
        ivs = ORIG.get(film) or [[0, 1e9]]
        lo, hi = next(((iv[0], iv[1]) for iv in ivs if iv[0] - 0.05 <= a <= iv[1]), (a - 30, a + need + 30))
        hi = min(hi, flen - 0.2)
        st = CC.clean_window(bad, vis0, play, max(lo, 0) + 0.3, hi)
        if st is None:
            for iv in sorted(ivs, key=lambda iv: abs(iv[0] - a)):  # same film, another reviewed window
                st = CC.clean_window(bad, iv[0] + 0.3, play, iv[0] + 0.3, iv[1])
                if st is not None: break
        if st is None:                                         # fast-cut promo: no clean take this long -> use a still of the cleanest moment
            mids = [(b2 - b1, (b1 + b2) / 2) for b1, b2 in zip([lo] + bad, bad + [hi]) if lo <= (b1 + b2) / 2 <= hi]
            t = min(max(mids)[1] if mids else a + 1, flen - 0.5)
            print(f"  still frame: {film}@{a:.1f} has no clean {play:.1f}s take -> frame at {t:.1f}")
            return ("F", t)
        print(f"  clean cut: {film} {a:.1f} -> {st - 0.3:.1f}")
        return round(st - 0.3, 2)

    def cut(film, a, need, dst, flip=False):
        if cached(dst, f"V|{film}|{a:.2f}|{need:.2f}|{crops.get(film, '')}|{flip}"): return
        ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-i", os.path.join(POOL, film + ".mp4"), "-t", f"{need:.2f}", "-an",
                        "-vf", crops.get(film, "") + ("hflip," if flip else "") + VF, *ENC.v(), os.path.join(R, dst)], check=True)

    for s in shots:                                  # keep last build's pick when it is still valid (reviewed shots stay put)
        need = s["e"] - s["t"] + 1.0; pv = PREV.get(s["note"])
        if isinstance(s["src"], str) and pv and pv[0] == "V" and len(pv) == 3:
            f, a = pv[1], pv[2]
            ok = f in GROUPS.get(s["src"], [s["src"]])            # a fallback pick is re-tried once the group's own films exist
            ok = ok and not any(b[0] == f and a < b[2] and a + need > b[1] for b in BAN)
            ok = ok and any(iv[0] - 0.05 <= a and a + need <= iv[1] + 0.05 for iv in AV.get(f, []))
            if ok:
                s["src"] = ("V", f, a); carve(f, a, a + need)
    for s in shots:
        if isinstance(s["src"], tuple) and s["src"][0] == "V" and s["src"][1] in AV:
            carve(s["src"][1], s["src"][2], s["src"][2] + s["e"] - s["t"] + 1.0)
    for s in shots:
        sid = str(s["id"]); src = s["src"]; need = s["e"] - s["t"] + 1.0
        if src is None:
            continue
        flip = False
        if isinstance(src, str):
            got = take_from(src, need, strict=bool(STRICT))       # strict: never jump to the fallback groups before trying this topic's stills
            if not got:
                got = reuse(src, need)
                if not got:                                    # topic films exhausted: a still of the SAME topic beats an off-topic clip
                    on = [(f, iv) for f in GROUPS.get(src, [src]) for iv in ORIG.get(f, []) if iv[1] - iv[0] >= 1.0]
                    if on:
                        k = sum(1 for x in shots if x is not s and isinstance(x.get("used"), tuple) and x["used"][0] == "F") % len(on)
                        f, iv = on[k]; t = round((iv[0] + iv[1]) / 2, 2)
                        print(f"shot {sid} {s['note']}: still of {f} @{t} (topic {src} has no free take)")
                        s["src"] = src = ("F", f, t)
                if not got and not (isinstance(src, tuple) and src[0] == "F"):
                    got = next((r for g in fallback for r in [reuse(g, need)] if r), None)
                flip = True
                if not got and not (isinstance(src, tuple) and src[0] == "F"):
                    print("NO FOOTAGE for", sid, s["note"]); continue
                if got: print(f"shot {sid} {s['note']}: REUSE {got[0]} {got[1]:.1f}")
            if got:
                f, a, g = got
                if g != src and not flip: print(f"shot {sid} {s['note']}: fallback {src} -> {g}")
                src = ("V", f, a)
        s["used"] = src
        if src[0] == "I":
            dst = f"media/shot_{sid}{os.path.splitext(src[1])[1]}"
            import shutil
            if not cached(dst, f"I|{src[1]}"): shutil.copy(os.path.join(POOL, src[1]), os.path.join(R, dst))
            reg[sid] = {"platform": "web-image", "kind": "image", "file": dst, "from": 0, "to": 0, "title": src[1], "url": "", "query": "hand-picked"}
            continue
        m = FILMS.get(src[1], {})
        if src[0] == "F":
            film = src[1]; t = src[2] if src[2] is not None else best_take(film)
            dst = f"media/shot_{sid}.jpg"; frame(film, t, os.path.join(R, dst))
            reg[sid] = {"platform": "youtube-frame", "kind": "image", "file": dst, "from": t, "to": t, "title": m.get("title", film),
                        "channel": m.get("channel", ""), "url": m.get("url", ""), "query": "hand-picked", "pool_src": film}
            continue
        _, film, a = src
        a = clean_start(film, a, need, s["e"] - s["t"] + 0.45)
        if isinstance(a, tuple):                               # no clean video take: Ken Burns still of the same film
            t = a[1]; dst = f"media/shot_{sid}.jpg"; frame(film, t, os.path.join(R, dst)); s["used"] = ("F", film, t)
            reg[sid] = {"platform": "youtube-frame", "kind": "image", "file": dst, "from": t, "to": t, "title": m.get("title", film),
                        "channel": m.get("channel", ""), "url": m.get("url", ""), "query": "hand-picked", "pool_src": film}
            continue
        s["used"] = (src[0], film, a)
        dst = f"media/shot_{sid}.mp4"; cut(film, a, need, dst, flip=src[0] == "VF")
        reg[sid] = {"platform": "youtube", "id": m.get("id", ""), "title": m.get("title", film), "channel": m.get("channel", ""), "url": m.get("url", ""),
                    "license": "any (hand-cut)", "file": dst, "from": round(a, 2), "to": round(a + need, 2), "kind": "video", "query": "hand-cut",
                    "pool_src": film, "crop": ""}

    item_imgs = [f"{rel}/{reg[str(s['id'])]['file']}" for s in shots if s["tpl"] and s["tpl"]["type"] == "item_card" and str(s["id"]) in reg]
    plan_shots = []
    for s in shots:
        sid = str(s["id"])
        if s["src"] is None:
            f, a, _ = take_from(fallback[0], 3, consume=False)
            dst = f"media/shot_{sid}.jpg"; frame(f, a + 1, os.path.join(R, dst))
            reg[sid] = {"platform": "template", "kind": "image", "file": dst, "from": 0, "to": 0, "title": "template backdrop", "url": "", "query": "template"}
        sh = {"id": s["id"], "start": round(s["t"], 3), "kind": reg.get(sid, {}).get("kind", "video"), "queries": [], "must_show": s["note"],
              "overlays": s["ovs"]}
        tp = s["tpl"]
        if tp:
            tp = json.loads(json.dumps(tp))
            for key, v in list(tp.items()):
                if v == "self":
                    tp[key] = f"media:{sid}"
                elif isinstance(v, str) and re.match(r"^(CLIP|FR|CUT|pool):", v):
                    tp[key] = extra(v)
                elif isinstance(v, list) and key != "labels" and key != "points":
                    out = []
                    for x in v:
                        if x == "self": out.append(f"media:{sid}")
                        elif x == "items": out.extend(item_imgs[:6])
                        elif isinstance(x, str) and re.match(r"^(CLIP|FR|CUT|pool):", x): out.append(extra(x))
                        else: out.append(x)
                    tp[key] = out
            if isinstance(tp.get("points"), str):
                tp["points"] = (points or {})[tp["points"]]
            sh["template"] = tp
        plan_shots.append(sh)
    for k in range(1, len(plan_shots)):               # whip-blur into/out of every item card and on every Nth cut
        a, b = plan_shots[k - 1], plan_shots[k]
        if "item_card" in ((b.get("template") or {}).get("type"), (a.get("template") or {}).get("type")) or (whip_every and k % whip_every == 0):
            b["transition"] = "whip"
    plan = {"subject": "", "da": {"accent": "#C8FF3D", "background": "#0B0D0C", "text": "#FFFFFF"}, "captions": False, "photo_every": 0,
            "any_license": True, "motion": True, "theme": "signal", "cuts_only": True, "wipes": 0, "glitch": False, "burn_style": "leak",
            "burns": 7, "icons": False, "money_rain": False, "credit_tags": True, **(plan_extra or {}), "shots": plan_shots}
    json.dump(reg, open(os.path.join(R, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(plan, open(os.path.join(R, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for f in os.listdir(media):                     # drop media no longer used
        if f != "_cache.json" and f"media/{f}" not in NEWC:
            os.remove(os.path.join(media, f))
    json.dump(NEWC, open(cache_p, "w"), indent=0)
    json.dump({str(s["id"]): {"note": s["note"], "src": list(s.get("used") or [])} for s in shots}, open(os.path.join(R, "assigned.json"), "w"), indent=0)
    print(len(plan_shots), "shots written,", len(reg), "media")
