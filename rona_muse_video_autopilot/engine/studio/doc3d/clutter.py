# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d clutter (round 2): a set's "clutter" key -> real items, written into the set at build time (so the Poly Haven plants are
fetched like any other "ph" model and the page only builds props).

  "clutter": {"type": "office" | "lobby" | "counter" | "interrogation" | "lineup", "density": .7 (0..1), "seed": 1,
              "walls": ["back", "left", "right"] (which walls get furniture + decor; default the room's own walls), "keep": [[x0, z0, x1, z1]]
              (areas kept clear - the people and the camera's path are kept clear by themselves), "decor": true, "tops": true, "floor": true,
              "posters": ["travel", "map", ...], "signs": ["GATES 1-12", ...], "board": true (counter: the departures board), "month": "NOVEMBER"}

What goes where (by type): along the walls (flush, facing the room, never across a window / door / another item): bookcases of binders,
steel filing cabinets, stacked archive boxes, a coat rack with a coat + hat, a potted plant (Poly Haven potted_plant_02, CC0); on the
walls: a map / chart / notice / travel print, a cork board with pinned notes, a calendar, a plain clock, generic signs; on every desk /
table / counter top: loose typed papers, a folder stack, an in-out tray, a coffee cup or mug, a pen cup, a typewriter (offices), a small
desk plant (potted_plant_04); on the floor: waste bins by the desks, suitcases by the travellers (counter), rope stanchions (counter).
Density 0 = nothing, 1 = a crowded 1970s office. All drawn in code (studio/doc3d/clutter.js) except the two CC0 Poly Haven plants.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import random

SIZE = {"desk": (1.5, .75), "table": (1.4, .8), "counter": (4.0, .7), "seats": (1.5, .55), "ph": (.6, .6), "box": (.3, .3), "filebox": (.4, .31),
        "banker": (.3, .3), "phone": (.25, .25), "heightchart": (4.0, .1), "person": (.7, .7), "car": (2.1, 5.5)}
TOP = ("desk", "table", "counter")

TYPES = {
    "office": {"wall": [("bookcase", 1.0, .36, {"h": 1.95}), ("cabinet", .46, .62, {}), ("cabinet", .46, .62, {"color": "#4f5a5e"}),
                        ("boxes", .46, .34, {"n": 3}), ("coatrack", .55, .55, {}), ("plant", .6, .6, {}), ("bookcase", .8, .34, {"h": 1.6})],
               "decor": ["map", "corkboard", "calendar", "clock", "chart", "notice"],
               "top": [("papers", .32, .26), ("folders", .3, .36), ("cup", .12, .12), ("tray", .3, .36), ("pencup", .08, .08), ("typewriter", .44, .38),
                       ("deskplant", .16, .16), ("ashtray", .14, .14), ("rings", .2, .2)], "hero": ["desklamp"], "floor": ["bin"]},
    "lobby": {"wall": [("plant", .6, .6, {}), ("cabinet", .46, .62, {}), ("coatrack", .55, .55, {}), ("boxes", .46, .34, {"n": 2})],
              "decor": ["notice", "clock", "corkboard", "travel"], "top": [("papers", .32, .26), ("folders", .3, .36), ("cup", .12, .12), ("tray", .3, .36), ("ashtray", .14, .14)],
              "floor": ["bin"]},
    "counter": {"wall": [("plant", .6, .6, {}), ("boxes", .46, .34, {"n": 2}), ("cabinet", .46, .62, {})],
                "decor": ["travel", "clock", "travel", "notice"], "top": [("papers", .32, .26), ("cup", .12, .12), ("tray", .3, .36), ("folders", .3, .36)],
                "floor": ["bin", "suitcase", "stanchion"]},
    "interrogation": {"wall": [("coatrack", .55, .55, {}), ("cabinet", .46, .62, {}), ("boxes", .46, .34, {"n": 2})], "decor": ["notice", "clock"],
                      "top": [("papers", .32, .26), ("cup", .12, .12), ("folders", .3, .36), ("ashtray", .14, .14), ("rings", .2, .2)],
                      "hero": ["ashtray"], "floor": ["bin"]},
    "lineup": {"wall": [], "decor": [], "top": [], "floor": []},
}
TRAVEL = [("THE NORTHWEST", "FLY THE JET AGE", "#e8c27a", "#d9875a"), ("PACIFIC COAST", "SEE IT BY AIR", "#9fc3cf", "#e6c890"),
          ("MOUNTAIN COUNTRY", "VACATION NOW", "#d8b8a0", "#9a7aa8"), ("SUNNY SOUTH", "DAILY JETS", "#f2d27a", "#e88a5a")]
SIGNS = ["GATES 1-12", "BAGGAGE CLAIM", "TICKETS", "INFORMATION", "ROOM 214", "RECORDS", "AUTHORIZED PERSONNEL ONLY"]


def _foot(it):
    """an item's footprint: (x, z, radius) on the floor, or None (wall-hung / on another item)"""
    if it.get("on"):
        return None
    at = it.get("at") or [0, 0]
    x, z = at[0], (at[2] if len(at) == 3 else at[1])
    if len(at) == 3 and at[1] > .8:                                       # hung on a wall / high up
        return None
    k = it.get("kind")
    w, d = SIZE.get(k, (.5, .5))
    w, d = it.get("w", w), it.get("d", d)
    return (x, z, math.hypot(w, d) / 2 * .85 + .05)


def expand(sid, st, words_month=None):
    """the set's "clutter" key -> items appended to st["items"] (in place); returns how many"""
    C = st.get("clutter")
    if not C or st.get("type") != "room" or st.get("shape") == "cabin":
        return 0
    if C is True:
        C = {}
    typ = C.get("type", "office"); T = TYPES.get(typ, TYPES["office"])
    dens = max(0.0, min(1.0, float(C.get("density", .7))))
    R = random.Random(C.get("seed", 1) * 7919 + len(sid))
    w, d, h = (st.get("size") or [8, 6, 3])[:3]
    walls = C.get("walls") or st.get("walls") or ["back", "left", "right"]
    items = st.setdefault("items", [])
    feet = [f for f in (_foot(it) for it in items) if f]
    for it in items:                                                      # people: a wider berth (they gesture, walk)
        if it.get("kind") == "person" and not it.get("on"):
            at = it.get("at") or [0, 0]; feet.append((at[0], at[2] if len(at) == 3 else at[1], .75))
    keep = [tuple(k) for k in C.get("keep", [])]
    holes = {}
    for o in (st.get("windows") or []) + [dict(x, door=True) for x in (st.get("doors") or [])]:
        holes.setdefault(o.get("wall", "back"), []).append((o.get("at", 0) - o.get("w", 1.2) / 2 - .18, o.get("at", 0) + o.get("w", 1.2) / 2 + .18,
                                                             o.get("sill", 0 if o.get("door") else .95)))
    added = []

    def free(x, z, r):
        if abs(x) > w / 2 - .05 or abs(z) > d / 2 - .05:
            return False
        if any(math.hypot(x - fx, z - fz) < r + fr for fx, fz, fr in feet):
            return False
        return not any(a <= x <= c and b <= z <= e for a, b, c, e in keep)

    def wall_xz(side, u, depth):                                          # a point "depth" in front of a wall, u along it; + its rotation
        if side == "back":
            return u, -d / 2 + depth, 0
        if side == "front":
            return u, d / 2 - depth, 180
        if side == "left":
            return -w / 2 + depth, u, 90
        return w / 2 - depth, u, -90
    # ---- furniture along the walls
    tall_spans = {s: [] for s in walls}
    for side in walls:
        L = w if side in ("back", "front") else d
        u = -L / 2 + .25 + R.random() * .3
        while u < L / 2 - .3:
            if R.random() > dens * .75:
                u += .4 + R.random() * .6; continue
            kind, pw, pd, extra = R.choice(T["wall"]) if T["wall"] else (None, 0, 0, {})
            if not kind:
                break
            if u + pw > L / 2 - .1:
                break
            uc = u + pw / 2
            if any(a - pw / 2 < uc < b + pw / 2 for a, b, _ in holes.get(side, [])):
                u += .3; continue
            x, z, rot = wall_xz(side, uc, pd / 2 + .03)
            r = math.hypot(pw, pd) / 2 * .8
            if not free(x, z, r):
                u += .3; continue
            it = {"kind": kind, "at": [round(x, 3), round(z, 3)], "rot": rot, "_clutter": True, "seed": R.randrange(1000)}
            if kind == "plant":
                it = {"kind": "ph", "id": "potted_plant_02", "h": 1.15 + R.random() * .3, "at": it["at"], "rot": R.randrange(360), "_clutter": True}
            else:
                it.update(extra)
            if kind == "bookcase":
                it.setdefault("tex", "dark_paneled_wood")
            if kind == "cabinet":                                            # round 3: no row of identical cabinets - each its own
                nd = R.choice([4, 4, 3, 2]); it.update({"drawers": nd, "h": {4: 1.33, 3: 1.02, 2: .72}[nd],   # height, steel colour,
                    "color": it.get("color") or R.choice(["#5d6152", "#4f5a5e", "#6b6a62", "#3e4a3f", "#7a7468", "#56514a"]),   # a drawer
                    "open": [R.randrange(nd), round(.12 + R.random() * .2, 2)] if R.random() < .45 else None, "dent": R.random() < .3,   # pulled
                    "topper": R.choice(["boxes", "papers", "lamp", None, None])})                                                  # out, stuff on top
            if kind in ("bookcase", "cabinet", "boxes", "coatrack"):
                tall_spans[side].append((uc - pw / 2, uc + pw / 2, {"bookcase": extra.get("h", 1.9), "cabinet": it.get("h", 1.33) + (.3 if it.get("topper") else 0), "boxes": .8, "coatrack": 1.8}[kind]))
            items.append(it); added.append(it); feet.append((x, z, r))
            u += pw + .08 + R.random() * .35
    # ---- what already hangs on the walls (the doc's own clock, a counter's lit sign): the decor and the board keep clear of it
    placed = []
    for it in items:
        at_ = it.get("at") or [0, 0]
        if len(at_) == 3 and at_[1] > 1.2:
            for side in walls:
                if side == "back" and abs(at_[2] + d / 2) < .35: placed.append(("back", at_[0], at_[1], .5, .5))
                if side == "front" and abs(at_[2] - d / 2) < .35: placed.append(("front", at_[0], at_[1], .5, .5))
                if side == "left" and abs(at_[0] + w / 2) < .35: placed.append(("left", at_[2], at_[1], .5, .5))
                if side == "right" and abs(at_[0] - w / 2) < .35: placed.append(("right", at_[2], at_[1], .5, .5))
        if it.get("kind") == "counter" and it.get("sign") and abs((it.get("at") or [0, 0])[-1] + d / 2) < 2:
            placed.append(("back", (it.get("at") or [0])[0], it.get("signY", 2.4), it.get("signW", 2.2) + .2, .55))
    if typ == "counter" and C.get("board", True) and "back" in walls:     # the departures board high on the back wall, where it fits
        bw, bh, by = 2.2, .95, min(h - .75, 2.35)
        bx = C.get("boardAt")
        if bx is None:
            cands = sorted([-w / 2 + .3 + bw / 2 + k * .25 for k in range(int((w - bw - .6) / .25) + 1)], key=lambda x: abs(x + w * .3))
            bx = next((x for x in cands if not any(s2 == "back" and abs(x - a2) < (bw + w2) / 2 + .1 and abs(by - y2) < (bh + h2) / 2 + .05
                                                   for s2, a2, y2, w2, h2 in placed)), -w * .3)
        it = {"kind": "board", "at": [round(bx, 3), round(by, 3), round(-d / 2 + .07, 3)], "rot": 0, "w": bw, "h": bh, "_clutter": True}
        if C.get("rows"):
            it["rows"] = C["rows"]
        items.append(it); added.append(it); placed.append(("back", bx, by, bw, bh))
    # ---- on the walls: prints, a cork board, a calendar, a clock, signs (above whatever stands there, never over a window)
    if C.get("decor", True) and T["decor"]:
        pool = list(C.get("posters") or T["decor"]); R.shuffle(pool)
        if any(it.get("kind") == "clock" or it.get("id") in ("wall_clock", "vintage_telephone_wall_clock") for it in items):
            pool = [p for p in pool if p != "clock"] or ["notice"]           # one clock in a room
        tv = 0
        for side in walls:
            L = w if side in ("back", "front") else d
            n = int(round(dens * (1.5 + L / 3.2)))
            for _ in range(n):
                for _try in range(8):
                    style = pool[(tv + _try) % len(pool)]
                    sw, sh = {"map": (.9, .65), "corkboard": (1.0, .7), "calendar": (.32, .46), "clock": (.36, .36), "chart": (.6, .75), "notice": (.42, .56),
                              "travel": (.6, .85), "safety": (.42, .56)}.get(style, (.6, .8))
                    uc = (R.random() - .5) * (L - sw - .5)
                    if any(a - sw / 2 < uc < b + sw / 2 for a, b, _ in holes.get(side, [])):
                        continue
                    top = max([hh for a, b, hh in tall_spans.get(side, []) if a - sw / 2 < uc < b + sw / 2] or [0])
                    y = max(1.55, top + sh / 2 + .12) + R.random() * .12
                    if y + sh / 2 > h - .15:
                        continue
                    if any(s2 == side and abs(uc - a2) < (sw + w2) / 2 + .1 and abs(y - y2) < (sh + h2) / 2 + .05 for s2, a2, y2, w2, h2 in placed):
                        continue
                    x, z, rot = wall_xz(side, uc, .01)
                    if style == "clock":
                        it = {"kind": "clock", "at": [round(x, 3), round(y, 3), round(z, 3)], "rot": rot}
                    elif style == "calendar":
                        it = {"kind": "calendar", "at": [round(x, 3), round(y - .1, 3), round(z, 3)], "rot": rot, "month": C.get("month", "NOVEMBER")}
                    elif style == "corkboard":
                        it = {"kind": "corkboard", "at": [round(x, 3), round(y, 3), round(z, 3)], "rot": rot, "seed": R.randrange(1000)}
                    elif style == "travel":
                        tx = TRAVEL[R.randrange(len(TRAVEL))]
                        it = {"kind": "poster", "style": "travel", "text": tx[0], "sub": tx[1], "c1": tx[2], "c2": tx[3], "at": [round(x, 3), round(y, 3), round(z, 3)], "rot": rot,
                              "seed": R.randrange(1000)}
                    else:
                        it = {"kind": "poster", "style": style, "w": sw, "h": sh, "at": [round(x, 3), round(y, 3), round(z, 3)], "rot": rot, "seed": R.randrange(1000)}
                    it["_clutter"] = True
                    placed.append((side, uc, y, sw, sh))
                    if style in ("clock", "calendar", "corkboard") and len(pool) > 1:   # one of each in a room
                        pool = [p_ for p_ in pool if p_ != style]
                    items.append(it); added.append(it); tv += 1
                    break
        for sg in C.get("signs") or []:                                   # signs: {"text", "wall", "at", "y", "arrow", "lit"} or a text
            sg = {"text": sg} if isinstance(sg, str) else dict(sg)
            side = sg.pop("wall", "back"); x, z, rot = wall_xz(side, sg.pop("at", 0), .02)
            items.append(dict({"kind": "wallsign", "at": [x, sg.pop("y", 2.3), z], "rot": rot, "_clutter": True}, **sg))
    # ---- the tops of desks / tables / counters
    if C.get("tops", True) and T["top"]:
        hosts = [it for it in items if it.get("kind") in TOP and it.get("id")]
        for hst in hosts:
            hw, hd = hst.get("w", SIZE[hst["kind"]][0]), hst.get("d", SIZE[hst["kind"]][1])
            taken = []
            for it in items:                                              # what already stands on it
                if it.get("on") == hst["id"]:                               # a hero object (it has an id) keeps a wider berth: the
                    a = it.get("at") or [0, 0]                                  # close-up stays clean; the money / files keep theirs
                    taken.append((a[0], a[-1], .42 if it.get("id") or it.get("kind") in ("cash", "docs", "moneybag", "briefcase", "contract") else .22))
            n = int(round(dens * (2 + hw * hd * 3.5)))
            heroes = [(k, .3, .3) for k in T.get("hero", [])] if hst is hosts[0] else []   # round 3: one hero object per room, placed first
            for _ in range(n + len(heroes)):
                kind, pw, pd = heroes.pop(0) if heroes else R.choice(T["top"])
                if kind == "typewriter" and hst["kind"] != "desk":
                    continue
                for _try in range(10):
                    dx = (R.random() - .5) * (hw - pw - .12); dz = (R.random() - .5) * (hd - pd - .1)
                    r = math.hypot(pw, pd) / 2 * .9
                    if all(math.hypot(dx - tx, dz - tz) > r + tr for tx, tz, tr in taken):
                        it = {"kind": kind, "on": hst["id"], "at": [round(dx, 3), round(dz, 3)], "rot": R.randrange(-25, 25) + (180 if R.random() < .1 else 0),
                              "seed": R.randrange(1000), "_clutter": True}
                        if kind == "cup":
                            it["style"] = "mug" if R.random() < .5 else "paper"
                        if kind == "deskplant":
                            it = {"kind": "ph", "id": "potted_plant_04", "h": .22, "on": hst["id"], "at": it["at"], "rot": R.randrange(360), "_clutter": True}
                        if kind == "folders":
                            it["n"] = R.randrange(2, 7)
                        items.append(it); added.append(it); taken.append((dx, dz, r)); break
    # ---- the floor: bins by the desks, suitcases by travellers, rope stanchions in front of a counter
    if C.get("floor", True) and T["floor"]:
        for hst in [it for it in items if it.get("kind") in ("desk", "table") and not it.get("on")]:
            if "bin" in T["floor"] and R.random() < dens:
                a = hst.get("at") or [0, 0]; ry = math.radians(hst.get("rot", 0)); hw = hst.get("w", 1.4)
                ox, oz = (hw / 2 + .25) * (1 if R.random() < .5 else -1), .15
                x = a[0] + ox * math.cos(ry) + oz * math.sin(ry); z = a[-1] - ox * math.sin(ry) + oz * math.cos(ry)
                if free(x, z, .2):
                    it = {"kind": "bin", "at": [round(x, 3), round(z, 3)], "seed": R.randrange(1000), "_clutter": True}; items.append(it); added.append(it); feet.append((x, z, .2))
        if "suitcase" in T["floor"]:
            for p in [it for it in items if it.get("kind") == "person" and not it.get("on")]:
                if R.random() < dens * .7:
                    a = p.get("at") or [0, 0]; x, z = a[0] + .42, a[-1] + .12
                    it = {"kind": "suitcase", "at": [round(x, 3), round(z, 3)], "rot": R.randrange(-30, 30) + 90, "color": R.choice(["#5a3b2a", "#2f3a4a", "#6b5a3c", "#3c3c3c"]),
                          "_clutter": True}
                    items.append(it); added.append(it)
        if "stanchion" in T["floor"] and C.get("stanchions", True):
            for hst in [it for it in items if it.get("kind") == "counter"]:
                a = hst.get("at") or [0, 0]; hd = hst.get("d", .7)
                x, z = a[0] + (R.random() - .5) * 1.5, a[-1] + hd / 2 + 1.6
                if free(x, z, .4):
                    it = {"kind": "stanchion", "n": 3, "gap": 1.3, "at": [round(x, 3), round(z, 3)], "rot": hst.get("rot", 0), "_clutter": True}; items.append(it); added.append(it)
    return len(added)
