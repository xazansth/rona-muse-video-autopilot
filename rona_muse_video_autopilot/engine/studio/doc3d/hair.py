# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d hair (round 2): REAL STRAND-CARD HAIR grown in code on the MakeHuman head - no outside art, nothing downloaded.

Why: the MakeHuman hair meshes are smooth shells (a helmet in a close-up, men's hair reads slicked back, a hard hairline) and the
CC0 community packs are shells too. Here every haircut is ~1-2 thousand thin cards (ribbons 1-2.5 cm wide) rooted on the scalp,
each one textured with a clump of single strands (alpha = coverage, ragged tapered tips) and combed by a direction field: a side
part, a short textured crop, longer 1970s cuts with sideburns, a bob that frames the face, hair pulled back into a bun ...
Cards lie on the hair under them (a volume that grows with the length), never inside the head, the ears or the face, and are skinned
like the scalp they grow from. The hairline is soft: short, thin, sparse cards at the edge, the scalp under the hair painted in the
hair's colour and faded out there.

people.py LOOKS: "hair": "<style>" (a key of STYLES) or {"style": "<style>", ...any style key to override..., "seed": n}; an
old MakeHuman hair name (short02 ...) still builds the shell hair. Style keys (lengths / volume in eye distances, ~6 cm):
  line      hairline: [[azimuth deg, elevation deg] ...] (0 = front, 90 = the character's left ear, 180 = back; elevation about the
            skull centre); mirrored to the other side unless the list covers both; "soft" degrees of fade
  part      azimuth of a side part (deg, + = the character's left), None = no part; "partLen" how far back it runs (elevation)
  flow      "side" | "crop" | "back" (to a bun) | "fall" (bob / long, from the part)
  len       {"top", "side", "back", "front"} card lengths; "jit" random share; "volume" how far the outer hair stands off the scalp
  end       (fall) the y (eye distances, eyes = 0) the tips reach; "curl" tips turn in under the cut; "face" keeps the face clear
  n         cards; "width" card width; "lift" how much the roots stand up; "messy" direction noise; "gravity"
  bun       {"at": [x, y, z], "r"} (flow "back"): the gathered hair coils round a sphere there
  color     the default colour (doc.json "hair": "#hex" tints it)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import numpy as np

STYLES = {
    # 1960s-70s businessman: a side part on the left, sides tapered, the top swept across and back, natural (not wet) volume
    # round 3: less slick - the big side sweeps ACROSS more than back ("sweepBack" .3, was .55), the roots lift more, more texture
    "side": {"flow": "side", "part": 38, "partLen": 64, "line": [[0, 34], [22, 40], [40, 38], [52, 22], [62, 0], [70, -26], [80, -24],
                                                                  [90, -8], [104, -20], [125, -46], [150, -50], [180, -52]],
             "len": {"top": 1.05, "front": 1.2, "side": .42, "back": .38}, "jit": .28, "volume": .3, "n": 2700, "width": .21,
             "lift": .32, "messy": .1, "gravity": .15, "seg": 6, "sweepBack": .3, "color": "#2a2019"},
    # the same cut, parted on the right, a touch longer on top (a second agent / an older man)
    "side_r": {"base": "side", "part": -36, "len": {"top": 1.15, "front": 1.25, "side": .46, "back": .42}, "seed": 7},
    # 1970s: longer all over, over the tops of the ears, sideburns to mid-ear, the back to the collar, fuller volume
    "seventies": {"flow": "side", "part": 30, "partLen": 60, "line": [[0, 34], [22, 39], [40, 37], [52, 20], [62, -4], [70, -38], [80, -34],
                                                                       [90, -10], [104, -24], [125, -50], [150, -56], [180, -58]],
                  "len": {"top": 1.45, "front": 1.55, "side": .62, "back": .72}, "jit": .2, "volume": .36, "n": 2800, "width": .24,
                  "lift": .25, "messy": .07, "gravity": .35, "color": "#3a2a1e"},
    # short textured crop: forward on top, short sides, lots of texture
    "crop": {"flow": "crop", "part": None, "line": [[0, 36], [22, 42], [40, 40], [52, 24], [62, 2], [70, -22], [80, -20], [90, -6],
                                                     [104, -18], [125, -44], [150, -49], [180, -51]],
             "len": {"top": .62, "front": .55, "side": .3, "back": .3}, "jit": .35, "volume": .2, "n": 2400, "width": .2,
             "lift": .45, "messy": .22, "gravity": .05, "seg": 5, "color": "#2b2622"},
    # round 3: a 1970s fringe - the top combed FORWARD onto the forehead (not swept back), fuller sides that stop above the ears
    "fringe": {"flow": "crop", "part": None, "line": [[0, 34], [22, 40], [40, 38], [52, 22], [62, 0], [70, -24], [80, -22], [90, -8],
                                                       [104, -20], [125, -46], [150, -51], [180, -53]],
               "len": {"top": 1.25, "front": 1.35, "side": .5, "back": .5}, "jit": .25, "volume": .3, "n": 2800, "width": .22,
               "lift": .3, "messy": .12, "gravity": .3, "seg": 6, "forward": 1.0, "color": "#3a2a1e"},
    # women: a chin-length bob from a side part, swept off the face, the ends curled under
    "bob": {"flow": "fall", "part": 22, "partLen": 70, "line": [[0, 32], [22, 36], [40, 33], [52, 18], [62, -2], [70, -18], [80, -16],
                                                                [90, -6], [104, -20], [125, -48], [150, -54], [180, -56]],
            "len": {"top": 4.0, "front": 4.0, "side": 4.0, "back": 4.0}, "end": -1.9, "curl": .35, "face": 1.4, "seg": 10, "jit": .08,
            "volume": .42, "n": 2400, "width": .34, "lift": .25, "messy": .07, "gravity": 1.0, "color": "#3b2a1e"},
    # women: hair pulled back from the face into a low bun (a 1970s stewardess / secretary)
    "bun": {"flow": "back", "part": None, "line": [[0, 32], [22, 36], [40, 33], [52, 18], [62, -2], [70, -18], [80, -16], [90, -6],
                                                   [104, -20], [125, -48], [150, -54], [180, -56]],
            "len": {"top": 4.0, "front": 4.0, "side": 4.0, "back": 4.0}, "bun": {"at": [0, -.75, -2.95], "r": .62, "n": 260},
            "jit": .05, "volume": .14, "n": 1700, "width": .3, "lift": .12, "messy": .05, "gravity": 0, "color": "#5a3d27"},
    # women: straight shoulder-length hair from a centre part (casual 1970s)
    "long": {"base": "bob", "part": 4, "end": -3.3, "curl": .12, "volume": .38, "n": 2600, "face": 1.4, "seg": 12, "color": "#4a3324"},
}


def style(spec):
    """a LOOKS "hair" value -> the full style dict (None = not a card style: the MakeHuman hair item)"""
    if isinstance(spec, str):
        spec = {"style": spec} if spec in STYLES else None
    if not spec or spec.get("style") not in STYLES:
        return None
    out, chain, k = {}, [], spec["style"]
    while k:
        chain.append(STYLES[k]); k = STYLES[k].get("base")
    for st in reversed(chain):
        for a, b in st.items():
            out[a] = dict(out.get(a, {}), **b) if isinstance(b, dict) and isinstance(out.get(a), dict) else b
    for a, b in spec.items():
        out[a] = dict(out.get(a, {}), **b) if isinstance(b, dict) and isinstance(out.get(a), dict) else b
    out["style"] = spec["style"]
    return out


def _line(S):
    """hairline elevation (deg) as a function of azimuth (deg, -180..180), from the style's control points (mirrored)"""
    pts = sorted({(float(a), float(e)) for a, e in S["line"]} | {(-float(a), float(e)) for a, e in S["line"] if not any(x < 0 for x, _ in S["line"])})
    A = np.array([p[0] for p in pts]); E = np.array([p[1] for p in pts])
    A = np.concatenate([A - 360, A, A + 360]); E = np.concatenate([E, E, E])
    return lambda az: np.interp(az, A, E)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def atlas(seed=5, W=512, H=1024, cols=4):
    """our own strand texture: `cols` clumps side by side, roots at the top (v = 0), tips at the bottom; RGB = strand value (grey,
    tinted at runtime), A = coverage (ragged tapered tips, gaps between strands, soft card edges)"""
    from PIL import Image, ImageDraw, ImageFilter
    r = np.random.default_rng(seed)
    big = 2                                                            # drawn at 2x, then filtered down (soft strand edges)
    im = Image.new("RGBA", (W * big, H * big), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cw = W // cols
    for c in range(cols):
        x0 = c * cw
        n = [46, 38, 52, 30][c % 4]                                    # strands in this clump
        for i in range(n):
            u = r.beta(2.2, 2.2)                                        # denser in the middle of the card, sparse at its edges
            x = (x0 + 4 + u * (cw - 8)) * big
            L = H * big * (r.uniform(.72, 1.0) if c != 3 else r.uniform(.45, .95))
            wv, ph, amp = r.uniform(.7, 2.2), r.uniform(0, 6.3), r.uniform(1.5, 6) * big
            drift = r.normal(0, 4) * big
            val = int(np.clip(r.normal(175, 38), 70, 255))
            thick = r.uniform(1.1, 2.4) * big
            pts = []
            steps = 48
            for k in range(steps + 1):
                t = k / steps
                pts.append((x + drift * t + amp * math.sin(ph + wv * t * 6.28), t * L))
            for k in range(steps):
                t = k / steps
                a = 255 if t < .72 else int(255 * (1 - (t - .72) / .28) ** 1.4)   # the tip tapers out
                a = int(a * (.35 + .65 * min(1.0, t / .07)))                       # the root fades in (no hard line at the hairline)
                a = int(a * (.8 + .2 * u * (1 - u) * 4))
                w = max(1, int(round(thick * (1 - .55 * t))))
                d.line([pts[k], pts[k + 1]], fill=(val, val, val, a), width=w)
    im = im.filter(ImageFilter.GaussianBlur(.6 * big)).resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3] / np.maximum(a[..., 3:4], 1) * 255                  # un-premultiply the blur (no dark fringes)
    a[..., :3] = np.clip(rgb, 0, 255)
    a[..., 3] = np.clip(a[..., 3] * 1.35, 0, 255)                       # strands a little more solid after the blur
    return Image.fromarray(a.astype(np.uint8), "RGBA"), cols


def grow(V, T, Wb, el, er, S, body_n, seed=0):
    """V: all mesh vertices (dm, MakeHuman space, y up, face +z), T: body triangles (indices < body_n), Wb: per-vertex bone weights,
    el / er: the eye joints, S: a style() dict. Returns {"P", "UV" (obj convention, v up), "T", "W" (bone weights), "K" (per vertex:
    [card random, edge]), "scalp" (per body vertex 0..1), "atlas" (PIL RGBA), "stats"}"""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(S.get("seed", 0) + seed + 11)
    ec = (el + er) / 2; de = abs(el[0] - er[0])
    P = V[:body_n]; Q = (P - ec) / de
    Tn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, T[:, k], Tn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    hc = np.array([0, .3, -1.25])                                       # the skull centre (eye distances)
    D = Q - hc
    az = np.degrees(np.arctan2(D[:, 0], D[:, 2]))                        # 0 front, +90 the character's left
    elv = np.degrees(np.arcsin(np.clip(D[:, 1] / (np.linalg.norm(D, axis=1) + 1e-9), -1, 1)))
    line = _line(S); soft = S.get("soft", 5.0)
    headish = (Q[:, 1] > -2.4) & (np.linalg.norm(D, axis=1) < 3.6) & (Q[:, 2] < .6)
    ev = (np.abs(Q[:, 0]) > 1.28) & (Q[:, 1] > -1.0) & (Q[:, 1] < .4) & (Q[:, 2] > -2.2) & (Q[:, 2] < -.6)   # the ears, measured
    if ev.sum() > 10:
        ey0, ey1, ez0, ez1 = Q[ev, 1].min() - .14, Q[ev, 1].max() + .1, Q[ev, 2].min() - .12, Q[ev, 2].max() + .1
    else:
        ey0, ey1, ez0, ez1 = -.8, .15, -1.75, -1.15
    ear = (np.abs(Q[:, 0]) > 1.05) & ((((Q[:, 1] - (ey0 + ey1) / 2) / ((ey1 - ey0) / 2)) ** 2 + ((Q[:, 2] - (ez0 + ez1) / 2) / ((ez1 - ez0) / 2)) ** 2) < 1)
    dens = smooth(line(az) - soft * .5, line(az) + soft, elv) * headish * ~ear
    # ---- roots: area-weighted on the head triangles, density = the hairline fade
    tri_d = dens[T].mean(1)
    tri_ok = (tri_d > .02) & headish[T].all(1)
    Ti = np.where(tri_ok)[0]
    area = np.linalg.norm(Tn[Ti], axis=1) * tri_d[Ti]
    n0 = int(S.get("n", 1800)); ne = int(n0 * S.get("fuzz", .18))       # + fine short cards along the hairline band (a soft edge)
    band = np.linalg.norm(Tn[Ti], axis=1) * np.clip(4 * tri_d[Ti] * (1 - tri_d[Ti]), 0, 1)
    pick = np.concatenate([rng.choice(Ti, size=n0, p=area / area.sum()), rng.choice(Ti, size=ne, p=band / band.sum())])
    n = len(pick)
    b = rng.dirichlet([1.2, 1.2, 1.2], size=n)
    tv = T[pick]
    R = (Q[tv] * b[..., None]).sum(1)
    Rn = (N[tv] * b[..., None]).sum(1); Rn /= np.linalg.norm(Rn, axis=1, keepdims=True)
    Rd = (dens[tv] * b).sum(1)
    Rw = (Wb[tv] * b[..., None]).sum(1)
    # ---- the surface the hair lies on: the body (head, neck, shoulders) + the ears pushed out (hair goes over them)
    near_body = (Q[:, 1] > -5.5) & (np.abs(Q[:, 0]) < 4.5)
    Bi = np.where(near_body)[0]
    Bp, Bn = Q[Bi].copy(), N[Bi].copy()
    Bp[ear[Bi]] += Bn[ear[Bi]] * .12
    tree = cKDTree(Bp)
    vol = S.get("volume", .25)
    Dr = R - hc
    raz = np.degrees(np.arctan2(Dr[:, 0], Dr[:, 2]))
    rel = np.degrees(np.arcsin(np.clip(Dr[:, 1] / np.linalg.norm(Dr, axis=1), -1, 1)))
    part = S.get("part")
    Lc = S["len"]

    def region_len(a, e):                                                # top / front / side / back length blend
        aa = np.abs(a)
        top = smooth(15, 55, e)
        front = smooth(70, 25, aa) * (1 - top * .5)
        back = smooth(110, 160, aa)
        side = 1 - np.clip(front + back, 0, 1)
        base = Lc["front"] * front + Lc["side"] * side + Lc["back"] * back
        return base * (1 - top) + Lc["top"] * top

    L = region_len(raz, rel) * (1 + S.get("jit", .2) * rng.uniform(-1, 1, n))
    edge = 1 - Rd                                                       # the hairline: shorter, thinner, sparser cards
    L *= 1 - .55 * edge
    if S["flow"] in ("side", "crop"):                                    # sideburns stay short (no spike in front of the ear)
        aR = np.abs(raz)
        L *= 1 - .5 * smooth(48, 60, aR) * smooth(90, 78, aR) * smooth(18, -2, rel)
    up = np.array([0, 1.0, 0]); down = -up; back = np.array([0, 0, -1.0]); left = np.array([1.0, 0, 0])
    flow = S["flow"]
    vreg = .5 + .5 * smooth(5, 45, rel) * smooth(150, 100, np.abs(raz)) if flow in ("side", "crop") else 1.0   # sides / back lie flatter
    bun = S.get("bun")

    def comb(p, a, e, k, side):                                         # the direction field (world, un-projected)
        aa = np.abs(a)
        if flow == "side":
            sp = part if part is not None else 0
            small = side > 0                                            # on the part's own side (towards its ear)
            sweep = -np.sign(sp or 1)                                   # the big side sweeps across, away from the part
            fr = smooth(110, 20, aa) * smooth(-10, 30, e)               # front / top region
            v_big = left * sweep * 1.0 + back * S.get("sweepBack", .55) + down * .12
            v_small = left * np.sign(sp or 1) * .35 + down * 1.0 + back * .45
            v_side = down * 1.0 + back * .5
            v_back = down * 1.0 + back * .1
            v = np.where(small[:, None], v_small, v_big * fr[:, None] + v_side * (1 - fr[:, None]))
            bk = smooth(115, 160, aa)[:, None]
            v = v * (1 - bk) + v_back * bk
            return v
        if flow == "crop":
            fr = smooth(100, 30, aa)[:, None] * smooth(0, 40, e)[:, None]
            crown = np.array([0, 1.6, -2.0])
            radial = p - crown; radial[:, 1] = np.minimum(radial[:, 1], 0)
            v_front = np.array([0, -.15 - .35 * S.get("forward", 0), 1.0])   # "forward": the fringe falls onto the forehead
            v = v_front * fr + (down * .8 + radial * .5) * (1 - fr)
            return v
        if flow == "back":
            g = np.array(bun["at"]) if bun else np.array([0, -.75, -2.95])
            return g - p
        if flow == "fall":
            sp = part if part is not None else 0
            sgn = np.where(side > 0, 1.0, -1.0)                         # away from the part, then down
            top = smooth(20, 60, e)[:, None]
            v = (left[None, :] * sgn[:, None] * 1.0 + back * .6 + down * .25) * top + (down * 1.0 + back * .15 + left[None, :] * sgn[:, None] * .2) * (1 - top)
            fh = (smooth(75, 30, aa) * smooth(48, 25, e) * (1 if k == 0 else smooth(2, 0, k)))[:, None]   # the front hairline: swept
            v = v * (1 - fh) + (back * 1.0 + up * .45 + left[None, :] * sgn[:, None] * .5) * fh            # back off the face
            return v
        return down

    # side of the part each root is on (+1 = the part's own ear side)
    if part is not None:
        sidev = np.sign(raz - part) * np.sign(part or 1)
        sidev = np.where(rel > S.get("partLen", 65), np.sign(raz) * np.sign(part or 1), sidev)  # behind the crown: by the side
    else:
        sidev = np.sign(raz + 1e-6)
    K = int(S.get("seg", 7))
    pts = np.zeros((n, K + 1, 3)); pts[:, 0] = R + Rn * .01
    tang = np.zeros((n, K + 1, 3))
    lift = S.get("lift", .3); messy = S.get("messy", .12); grav = S.get("gravity", .2)
    noise = rng.normal(0, 1, (n, 3))
    h0 = .02
    end_y = S.get("end"); face_x = S.get("face")
    done = np.zeros(n, bool); jy = rng.random(n)
    for k in range(K):
        p = pts[:, k]
        Dp = p - hc
        a = np.degrees(np.arctan2(Dp[:, 0], Dp[:, 2])); e = np.degrees(np.arcsin(np.clip(Dp[:, 1] / np.linalg.norm(Dp, axis=1), -1, 1)))
        dd, ii = tree.query(p)
        nrm = Bn[ii]
        c = comb(p, raz if k == 0 else a, rel if k == 0 else e, k, sidev)
        c = c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-9) + noise * messy * (.6 + .4 * k / K)
        s = k / K
        c = c + down * grav * s ** 1.5
        if k == 0:
            c = c + Rn * lift
        c = c - nrm * np.minimum(0, (c * nrm).sum(1))[:, None] * (0 if k == 0 else 1)      # never into the head
        c /= np.linalg.norm(c, axis=1, keepdims=True) + 1e-9
        if flow == "fall" and S.get("curl") and end_y is not None:          # the ends turn in under the cut
            near_end = smooth(end_y + .7, end_y + .05, p[:, 1])[:, None] * S["curl"]
            inward = -(Dp * [1, 0, 1]); inward /= np.linalg.norm(inward, axis=1, keepdims=True) + 1e-9
            c = c + inward * near_end; c /= np.linalg.norm(c, axis=1, keepdims=True) + 1e-9
        step = L / K
        q = p + c * step[:, None]
        # lie on the hair below: at least h(s) off the surface (the volume grows along the card)
        dd, ii = tree.query(q)
        hq = ((q - Bp[ii]) * Bn[ii]).sum(1)
        want = h0 + vol * vreg * min(1.0, (k + 1) / K * 1.4) * (1 - .5 * edge)
        q = q + Bn[ii] * np.maximum(0, want - hq)[:, None]
        if face_x and flow == "fall":                                      # keep the face clear: beside the cheeks, not over them
            inface = (q[:, 2] > -.55) & (q[:, 1] < .9) & (q[:, 1] > -2.6) & (np.abs(q[:, 0]) < face_x)
            q[inface, 0] = np.sign(q[inface, 0] + 1e-6) * face_x
        if end_y is not None and flow == "fall":                              # the cut: a strand stops at its length (no flick out)
            yend = end_y - .12 * jy
            over = (q[:, 1] < yend) & ~done
            if over.any():
                f = np.clip((p[over, 1] - yend[over]) / np.maximum(p[over, 1] - q[over, 1], 1e-6), 0, 1)
                q[over] = p[over] + (q[over] - p[over]) * f[:, None]
            q[done] = p[done]
            done |= over
        if flow in ("side", "crop"):                                       # round 3: a tapered men's cut stops at its hairline and
            Dq = q - hc                                                     # above the ears: no strands lying over the ear or down the
            aq = np.degrees(np.arctan2(Dq[:, 0], Dq[:, 2]))                 # nape (dark specks crawled over the ear in close-ups)
            eq = np.degrees(np.arcsin(np.clip(Dq[:, 1] / (np.linalg.norm(Dq, axis=1) + 1e-9), -1, 1)))
            below = eq < line(aq) - S.get("below", 7.0)
            eyc, ezc, eyr, ezr = (ey0 + ey1) / 2, (ez0 + ez1) / 2, (ey1 - ey0) / 2 + S.get("earGap", .2), (ez1 - ez0) / 2 + S.get("earGap", .2)
            inear = (np.abs(q[:, 0]) > 1.0) & ((((q[:, 1] - eyc) / eyr) ** 2 + ((q[:, 2] - ezc) / ezr) ** 2) < 1)
            stop = (below | inear) & ~done
            if k == 0:
                stop &= inear                                               # a root's first step may start at the hairline itself
            q[stop] = p[stop] + (q[stop] - p[stop]) * .35
            q[done] = p[done]
            done |= stop
        if flow == "back" and bun:                                          # stop at the bun
            g = np.array(bun["at"]); dg = np.linalg.norm(q - g, axis=1)
            inside = dg < bun["r"] * .9
            q[inside] = g + (q[inside] - g) / dg[inside, None] * bun["r"] * .9
        pts[:, k + 1] = q
    tang[:, :-1] = pts[:, 1:] - pts[:, :-1]; tang[:, -1] = tang[:, -2]
    tang /= np.linalg.norm(tang, axis=2, keepdims=True) + 1e-9
    strands = [(pts, tang, L, Rw, edge, Rn)]
    # ---- a bun: strands coiled round a sphere
    if flow == "back" and bun:
        g = np.array(bun["at"]); r0 = bun["r"]; m = int(bun.get("n", 240))
        axis = np.array([0, .3, -1.0]); axis /= np.linalg.norm(axis)
        bp = np.zeros((m, K + 1, 3)); bt = np.zeros_like(bp)
        rr = r0 * rng.uniform(.75, 1.05, m)
        th = rng.uniform(0, 2 * np.pi, m); sweep = rng.uniform(1.8, 3.2, m); lat = rng.uniform(-.85, .85, m)
        u = np.cross(axis, [1.0, 0, 0]); u /= np.linalg.norm(u); w = np.cross(axis, u)
        for k in range(K + 1):
            a = th + sweep * k / K
            cl = np.sqrt(1 - lat ** 2)
            v = (u[None] * np.cos(a)[:, None] + w[None] * np.sin(a)[:, None]) * cl[:, None] + axis[None] * lat[:, None]
            bp[:, k] = g + v * rr[:, None]
        bt[:, :-1] = bp[:, 1:] - bp[:, :-1]; bt[:, -1] = bt[:, -2]; bt /= np.linalg.norm(bt, axis=2, keepdims=True) + 1e-9
        _, ii = tree.query(np.tile(g, (1, 1)))
        wbun = np.tile(Wb[Bi[ii[0]]], (m, 1))
        bn = (bp[:, 0] - g) / (np.linalg.norm(bp[:, 0] - g, axis=1, keepdims=True) + 1e-9)
        Lb = rr * sweep
        strands.append((bp, bt, Lb, wbun, np.zeros(m), bn))
    # ---- cards
    img, cols = atlas(S.get("seed", 0) + 5)
    Pv, UVv, Tv, Wv, Kv, Nv = [], [], [], [], [], []
    base = 0
    width = S.get("width", .27)
    for pts_, tang_, L_, W_, edge_, n0 in strands:
        m = len(pts_)
        dd, ii = tree.query(pts_.reshape(-1, 3))
        nrm = Bn[ii].reshape(m, K + 1, 3)
        if pts_ is not strands[0][0]:                                    # the bun: the sphere's own normal
            nrm = pts_ - pts_.mean(1, keepdims=True); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-9
        side = np.cross(tang_, nrm); side /= np.linalg.norm(side, axis=2, keepdims=True) + 1e-9
        tw = rng.normal(0, .15, (m, 1, 1))                               # a little twist: not every card flat on the head
        side = side + nrm * tw; side /= np.linalg.norm(side, axis=2, keepdims=True) + 1e-9
        wcard = width * rng.uniform(.75, 1.25, m) * (1 - .6 * edge_)
        tt = np.linspace(0, 1, K + 1)
        wk = wcard[:, None] * (1 - .4 * tt[None, :])
        A = pts_ - side * wk[..., None] / 2; B = pts_ + side * wk[..., None] / 2
        col = rng.integers(0, cols, m); u0 = col / cols + .004; u1 = (col + 1) / cols - .004
        flip = rng.random(m) < .5
        uA = np.where(flip, u1, u0); uB = np.where(flip, u0, u1)
        verts = np.stack([A, B], 2).reshape(m, (K + 1) * 2, 3)
        uv = np.zeros((m, K + 1, 2, 2))
        uv[:, :, 0, 0] = uA[:, None]; uv[:, :, 1, 0] = uB[:, None]
        vv = 1 - tt * rng.uniform(.82, 1.0, (m, 1))                       # obj v (up): 1 = the root row of the atlas (image top)
        uv[:, :, 0, 1] = vv; uv[:, :, 1, 1] = vv
        Pv.append(verts.reshape(-1, 3)); UVv.append(uv.reshape(-1, 2))
        Nv.append(np.repeat(nrm, 2, axis=1).reshape(-1, 3))                 # shading normal: the scalp's (a volume, not flat ribbons)
        Wv.append(np.repeat(W_, (K + 1) * 2, axis=0))
        rk = rng.random(m)
        fade = np.repeat(edge_, (K + 1) * 2) * .6
        if flow in ("side", "crop") and pts_ is strands[0][0]:             # a tapered men's cut: every card vertex fades with the hair
            _, iv = tree.query(verts.reshape(-1, 3))                        # density of the scalp under it (a soft hairline, no cut-out
            fade = np.maximum(fade, 1 - smooth(.04, .6, dens[Bi[iv]]))     # edge where the cards end)
        Kv.append(np.stack([np.repeat(rk, (K + 1) * 2), fade], 1))
        for j in range(m):
            o = base + j * (K + 1) * 2
            for k in range(K):
                a0, b0, a1, b1 = o + 2 * k, o + 2 * k + 1, o + 2 * k + 2, o + 2 * k + 3
                Tv.append((a0, b0, a1)); Tv.append((b0, b1, a1))
        base += m * (K + 1) * 2
    Pc = np.concatenate(Pv) * de + ec
    # the scalp painted in the hair's colour under the cards that actually lie on it (+ a soft fade ~1 cm past them, smoothed over the
    # mesh): the hair's edge darkens the skin gradually like the fine hair / shadow at a real hairline - no cut-out edge
    Qc = np.concatenate(Pv); Kc = np.concatenate(Kv)
    cov = 1 - .5 * Kc[:, 1]
    ct = cKDTree(Qc)
    hb = np.where(headish | (Q[:, 1] > -3.0))[0]
    dd, ii = ct.query(Q[hb], k=6, distance_upper_bound=S.get("shade", .38))
    w = np.zeros(len(hb))
    for j in range(ii.shape[1]):
        ok = np.isfinite(dd[:, j])
        w = np.maximum(w, np.where(ok, cov[np.minimum(ii[:, j], len(cov) - 1)] * np.clip(1.15 - dd[:, j] / S.get("shade", .38), 0, 1), 0))
    sc = np.zeros(body_n); sc[hb] = w * ~ear[hb]
    r_ = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]); c_ = np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    from scipy import sparse
    Am = sparse.coo_matrix((np.ones(len(r_) * 2), (np.concatenate([r_, c_]), np.concatenate([c_, r_]))), shape=(body_n, body_n)).tocsr(); Am.data[:] = 1
    dg = np.asarray(Am.sum(1)).ravel(); dg[dg == 0] = 1
    for _ in range(5):
        sc = .5 * sc + .5 * (Am @ sc) / dg
    scalp = np.zeros(len(V))
    scalp[:body_n] = np.clip(np.maximum(sc * 1.25, dens * 1.1), 0, 1)
    return {"P": Pc, "UV": np.concatenate(UVv), "T": np.array(Tv, np.int64), "W": np.concatenate(Wv), "K": np.concatenate(Kv).astype(np.float32), "N": np.concatenate(Nv),
            "scalp": scalp, "atlas": img, "stats": (sum(len(s[0]) for s in strands), len(Pc))}
