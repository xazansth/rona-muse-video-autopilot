# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Device test shorts for studio/shortdevices.py + our own DRAWN football footage (no rights needed: every pixel is drawn here).

  python -m studio.shortdevices pitch <out.mp4> [freekick|header|run]   1920x1080 30 fps drawn broadcast-style clip + <out>.truth.json
                       (screen positions of every player's head / centre and the ball per frame - used to check the tracker)
  python -m studio.shortdevices demo [replay|countdown|visual|extras|curio] [--workers 2] [--no-render]
      replay     R2 one-moment breakdown (fact voice, blur layout): drawn free kick, replay passes with a NEW mark each pass (ring that
                 follows the keeper from `track`, arrows on the wall, dashed ball trajectory, held grey frame), red tint, pill, emoji slam
      countdown  R1 top-3 with a held-back #1 on NASA Apollo film (public domain): rank cards, chapter pill, flag badge, drawn table
      visual     silent montage in the 3:4 frame34 layout on a generated bed with beat-snapped cuts: tracked name tags, the three text
                 styles, red / green tint, height meter, versus split, choice board, standings table, drawn crest badge, emoji slam
      extras     say following a tracked player, tally, timer ring, label, strobe, green tint + layered goal sound, silhouette, grid recap
      curio      Zver-style curiosity explainer (style curio) on NASA Moon film: curio captions, flash_open, scribble, harrow, hlabel (textfx
                 ks38), drawline, band, sticker
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, shutil, subprocess, sys
from studio.clipper import P, jl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PITCH_V = 2                                                # bump when the drawn clips change (cache key)
SSF = 2                                                    # supersampling: drawn at 2x, downscaled (smooth edges)
TEAMS = {"red": ((200, 30, 40), (245, 245, 245), (200, 30, 40)), "white": ((244, 244, 240), (30, 40, 80), (244, 244, 240)),
         "keeper": ((40, 190, 190), (20, 20, 25), (40, 190, 190))}          # shirt, shorts, socks


# ================================================================ drawn football footage
class Cam:
    def __init__(self, F, Hc, YH, camX=0.0, W=1920, H=1080):
        self.F, self.Hc, self.YH, self.cx, self.W, self.H = F, Hc, YH, camX, W, H

    def p(self, X, Z, h=0.0):
        """pitch metres (X lateral, Z depth from the camera, h height) -> 1x screen pixels"""
        return self.W / 2 + self.F * (X - self.cx) / Z, self.YH + self.F * (self.Hc - h) / Z

    def s(self, Z):
        return self.F / Z


def _lerp(a, b, u):
    return a + (b - a) * u


def _seg(t, keys):
    """piecewise-linear (smoothstep inside each segment) over keys [(t, value), ...]; values may be tuples"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6); u = u * u * (3 - 2 * u)
            return tuple(_lerp(a, b, u) for a, b in zip(v0, v1)) if isinstance(v0, tuple) else _lerp(v0, v1, u)
    return keys[-1][1]


def _hop(t, a, b, hmax):
    return hmax * math.sin(math.pi * (t - a) / (b - a)) if a <= t <= b else 0.0


def _background(cam, scene, seed=4):
    """stands + boards + striped pitch with lines, drawn once at 2x"""
    from PIL import Image, ImageDraw
    W, H = cam.W * SSF, cam.H * SSF
    im = Image.new("RGB", (W, H), (22, 26, 34)); d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    far = scene["far"]
    _, y_far = cam.p(0, far)
    yb = int(y_far * SSF)
    # stands: rows of crowd dots in muted colours, darker towards the top
    for y in range(0, yb, 7 * SSF):
        for x in range(0, W, 7 * SSF):
            if rnd.random() < 0.82:
                c = rnd.choice([(170, 40, 50), (220, 220, 225), (40, 60, 120), (210, 170, 60), (70, 70, 80), (150, 150, 160)])
                k = 0.35 + 0.65 * (y / max(yb, 1))
                r = rnd.randint(2, 3) * SSF
                d.ellipse([x + rnd.randint(0, 4), y + rnd.randint(0, 4), x + r * 2, y + r * 2], fill=tuple(int(v * k) for v in c))
    # boards (plain colour panels, no text / brands)
    bh = int(cam.s(far) * 0.9 * SSF)
    for k, x in enumerate(range(-200, W + 200, 260 * SSF)):
        d.rectangle([x, yb - bh, x + 260 * SSF - 6, yb], fill=[(20, 60, 140), (230, 230, 235), (20, 120, 90)][k % 3])
    # pitch: stripes every 5 m of depth
    zs = [far] + [z for z in range(int(far) - 1, 2, -1)]
    for z0 in range(3, int(far) + 1):
        _, ya = cam.p(0, z0 + 1); _, yb2 = cam.p(0, z0)
        col = (54, 128, 52) if (z0 // 5) % 2 else (62, 142, 58)
        d.rectangle([0, int(ya * SSF), W, int(yb2 * SSF) + 1], fill=col)
    def line(pts, w=0.12):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            a = cam.p(x0, z0); b = cam.p(x1, z1)
            ww = max(2, int(cam.s((z0 + z1) / 2) * w * SSF))
            d.line([(a[0] * SSF, a[1] * SSF), (b[0] * SSF, b[1] * SSF)], fill=(235, 238, 230), width=ww)
    for seg in scene.get("lines", []):
        line(seg)
    return im


def _poly(d, pts, fill):
    d.polygon([(x * SSF, y * SSF) for x, y in pts], fill=fill)


def _player(d, cam, X, Z, team, num=None, phase=0.0, h=0.0, tilt=0.0, arms=0.0, front=False, run=1.0):
    """a drawn player: shadow, legs (stride), shorts, shirt (+ number on the back), arms, head; tilt rotates around the feet"""
    sh, so, sk = TEAMS[team]
    fx, fy = cam.p(X, Z, 0); s = cam.s(Z)
    d.ellipse([(fx - 0.42 * s) * SSF, (fy - 0.1 * s) * SSF, (fx + 0.42 * s) * SSF, (fy + 0.1 * s) * SSF], fill=(34, 80, 34))
    by = fy - h * s
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    R = lambda px, py: (fx + (px * ca - py * sa) * s, by - (px * sa + py * ca) * s)     # body metres (px right, py up) -> screen
    st = 0.16 * math.sin(phase) * run
    skin = (196, 150, 118) if (num or 0) % 3 else (120, 84, 60)
    for sgn in (-1, 1):                                  # legs
        k = st * sgn
        _poly(d, [R(0.09 * sgn - 0.065, 0.86), R(0.09 * sgn + 0.065, 0.86), R(0.1 * sgn + k + 0.06, 0.02), R(0.1 * sgn + k - 0.06, 0.02)], skin)
        _poly(d, [R(0.1 * sgn + k * 0.4 - 0.065, 0.36), R(0.1 * sgn + k * 0.4 + 0.065, 0.36), R(0.1 * sgn + k + 0.065, 0.0), R(0.1 * sgn + k - 0.065, 0.0)], sk)
        _poly(d, [R(0.1 * sgn + k - 0.07, 0.05), R(0.1 * sgn + k + 0.09 * (1 if front else 1), 0.05), R(0.1 * sgn + k + 0.09, -0.02), R(0.1 * sgn + k - 0.07, -0.02)], (20, 20, 20))
    _poly(d, [R(-0.22, 1.0), R(0.22, 1.0), R(0.24, 0.72), R(-0.24, 0.72)], so)          # shorts
    for sgn in (-1, 1):                                  # arms (behind the shirt edge)
        sw = -st * sgn * 0.8
        up = arms
        ex, ey = 0.3 * sgn + sw * (1 - up), 1.05 + up * 0.9
        _poly(d, [R(0.2 * sgn - 0.05, 1.46), R(0.2 * sgn + 0.05, 1.46), R(ex + 0.05, ey), R(ex - 0.05, ey)], skin)
        _poly(d, [R(0.2 * sgn - 0.07, 1.48), R(0.2 * sgn + 0.07, 1.48), R(0.2 * sgn + (ex - 0.2 * sgn) * 0.35 + 0.07, 1.48 + (ey - 1.48) * 0.35),
                  R(0.2 * sgn + (ex - 0.2 * sgn) * 0.35 - 0.07, 1.48 + (ey - 1.48) * 0.35)], sh)
    _poly(d, [R(-0.25, 1.5), R(0.25, 1.5), R(0.21, 0.95), R(-0.21, 0.95)], sh)           # shirt
    if num is not None and not front and s > 40:
        from PIL import ImageFont
        try:
            fnt = ImageFont.truetype(os.path.join(ROOT, "library", "fonts", "Montserrat-Black.ttf"), max(8, int(0.3 * s * SSF)))
            cx, cy = R(0, 1.24)
            col = (250, 250, 250) if team != "white" else (30, 40, 80)
            d.text((cx * SSF, cy * SSF), str(num), font=fnt, fill=col, anchor="mm")
        except Exception:
            pass
    hx, hy = R(0, 1.66)
    r = 0.13 * s
    d.ellipse([(hx - r) * SSF, (hy - r) * SSF, (hx + r) * SSF, (hy + r) * SSF], fill=skin)
    hair = (30, 22, 18)
    if front:
        d.chord([(hx - r) * SSF, (hy - r) * SSF, (hx + r) * SSF, (hy + r) * SSF], 180, 360, fill=hair)
    else:
        d.ellipse([(hx - r) * SSF, (hy - r) * SSF, (hx + r) * SSF, (hy + r * 0.6) * SSF], fill=hair)
    top = R(0, 1.8); mid = R(0, 1.15)
    return {"head": [round(top[0], 1), round(top[1], 1)], "centre": [round(mid[0], 1), round(mid[1], 1)], "feet": [round(fx, 1), round(fy, 1)]}


def _ball(d, cam, X, Z, h):
    gx, gy = cam.p(X, Z, 0); s = cam.s(Z)
    d.ellipse([(gx - 0.12 * s) * SSF, (gy - 0.04 * s) * SSF, (gx + 0.12 * s) * SSF, (gy + 0.04 * s) * SSF], fill=(34, 80, 34))
    bx, by = cam.p(X, Z, h + 0.11); r = max(3.0, 0.12 * s)
    d.ellipse([(bx - r) * SSF, (by - r) * SSF, (bx + r) * SSF, (by + r) * SSF], fill=(250, 250, 250), outline=(30, 30, 30), width=max(1, int(r * 0.18 * SSF)))
    d.ellipse([(bx - r * 0.35) * SSF, (by - r * 0.35) * SSF, (bx + r * 0.2) * SSF, (by + r * 0.2) * SSF], fill=(40, 40, 40))
    return [round(bx, 1), round(by, 1)]


def _goal(d, cam, Zg, bulge=None):
    """posts + crossbar + net (bulge = (X, h, depth) where the ball hits)"""
    def P_(X, Z, h):
        x, y = cam.p(X, Z, h); return (x * SSF, y * SSF)
    net = (205, 210, 205)
    back = Zg + 2.0
    def bz(X, h):
        if not bulge:
            return back
        bx_, bh_, dz = bulge
        return back + dz * math.exp(-((X - bx_) ** 2 + (h - bh_) ** 2) / 1.2)
    for k in range(0, 16):                               # back net verticals + horizontals
        X = -3.66 + k * 7.32 / 15
        d.line([P_(X, bz(X, h), h) for h in [0, 0.6, 1.2, 1.8, 2.44]], fill=net, width=SSF)
    for k in range(0, 7):
        h = k * 2.44 / 6
        d.line([P_(-3.66 + j * 7.32 / 15, bz(-3.66 + j * 7.32 / 15, h), h) for j in range(16)], fill=net, width=SSF)
    for X in (-3.66, 3.66):                              # side nets + roof
        d.line([P_(X, Zg, 2.44), P_(X, back, 2.44), P_(X, back, 0)], fill=net, width=SSF)
    d.line([P_(-3.66, back, 2.44), P_(3.66, back, 2.44)], fill=net, width=SSF)
    w = max(3, int(cam.s(Zg) * 0.12 * SSF))
    for X in (-3.66, 3.66):
        d.line([P_(X, Zg, 0), P_(X, Zg, 2.44)], fill=(250, 250, 250), width=w)
    d.line([P_(-3.66, Zg, 2.44), P_(3.66, Zg, 2.44)], fill=(250, 250, 250), width=w)


def _box_lines(Zg, wide=False):
    """penalty area, goal area, the D, goal line (X lateral, Z depth)"""
    L = [[(-20.15, Zg), (20.15, Zg)], [(-20.15, Zg - 16.5), (20.15, Zg - 16.5)], [(-20.15, Zg - 16.5), (-20.15, Zg)], [(20.15, Zg - 16.5), (20.15, Zg)],
         [(-9.16, Zg - 5.5), (9.16, Zg - 5.5)], [(-9.16, Zg - 5.5), (-9.16, Zg)], [(9.16, Zg - 5.5), (9.16, Zg)]]
    arc = []
    for k in range(25):                                   # the D: radius 9.15 around the spot, outside the box
        a = math.radians(180 + 37 + k * (106 / 24))
        x, z = 9.15 * math.cos(a), Zg - 11 + 9.15 * math.sin(a)
        if z <= Zg - 16.5:
            arc.append((x, z))
    if len(arc) > 1:
        L.append(arc)
    return L


SCENES = {
    "freekick": {"dur": 6.0, "cam": dict(F=2200, Hc=10.26, YH=-145, camX=0.4), "far": 47.0, "goal": 43.0},
    "header": {"dur": 4.0, "cam": dict(F=2600, Hc=2.2, YH=360, camX=0.0), "far": 40.0, "goal": None},
    "run": {"dur": 6.0, "cam": dict(F=2000, Hc=11.7, YH=-166, camX=0.0), "far": 48.0, "goal": None,
            "lines": [[(-60, 19.5), (60, 19.5)], [(0, 19.5), (0, 46)]] + [[(9.15 * math.cos(math.radians(a)), 39 + 9.15 * math.sin(math.radians(a)))
                                                                           for a in range(-180, 1, 10)]]},
}


def _state(scene, t):
    """every actor + the ball at time t: [(name, X, Z, team, num, kwargs)], ball (X, Z, h), goal bulge"""
    A = []; bulge = None
    if scene == "freekick":
        ph = t * 11
        tk = _seg(t, [(0, (-1.9, 19.9)), (0.5, (-1.9, 19.9)), (1.45, (-0.55, 21.25)), (1.9, (-0.2, 22.0)), (3.0, (0.2, 22.3)), (5.5, (4.5, 24.0))])
        running = 0.5 < t < 1.5 or 3.0 < t < 5.5
        A.append(("taker", tk[0], tk[1], "white", 10, dict(phase=ph, run=1.0 if running else 0.0, arms=_seg(t, [(3.0, 0.0), (3.4, 1.0)]))))
        for k, X in enumerate((-2.75, -2.1, -1.45, -0.8)):
            A.append((f"wall{k + 1}", X, 30.75, "red", None, dict(front=True, run=0.0, h=_hop(t, 1.55, 2.15, 0.45), arms=0.0)))
        cel = _seg(t, [(3.0, 0.0), (3.5, 1.0)])
        A.append(("att9", _seg(t, [(3.0, 0.1), (5.0, 1.6)]), _seg(t, [(3.0, 31.2), (5.0, 27.5)]), "white", 9, dict(phase=ph + 1, run=1.0 if 3 < t < 5 else 0, arms=cel)))
        A.append(("att7", 0.9, _seg(t, [(3.0, 30.4), (5.2, 26.5)]), "white", 7, dict(phase=ph + 2, run=1.0 if 3 < t < 5.2 else 0, arms=cel)))
        A.append(("def5", -5.0, 27.0, "red", 5, dict(front=True, run=0.0)))
        A.append(("att11", 5.5, 26.0, "white", 11, dict(run=0.0)))
        kx = _seg(t, [(0, 0.2), (0.9, 0.2), (1.45, -0.55), (2.25, -0.55), (2.75, 2.2)])
        kh = _hop(t, 2.25, 2.95, 0.65) if t < 2.95 else 0.0
        kt = _seg(t, [(2.25, 0.0), (2.6, 75.0), (3.8, 75.0), (4.6, 0.0)])
        A.append(("keeper", kx, 42.6, "keeper", 1, dict(front=True, run=0.0, h=kh + (0.25 * math.sin(math.radians(kt)) if t > 2.95 else 0), tilt=kt,
                                                          arms=_seg(t, [(2.2, 0.3), (2.4, 1.0), (3.6, 1.0), (4.2, 0.0)]))))
        if t < 1.5:
            ball = (-0.3, 21.6, 0.0)
        elif t < 2.62:
            u = (t - 1.5) / 1.12
            ball = (-0.3 + 3.45 * u ** 2.2, 21.6 + 21.4 * u, 9.5 * u - 7.46 * u * u)
        elif t < 2.85:
            u = (t - 2.62) / 0.23
            ball = (_lerp(3.15, 3.3, u), _lerp(43.0, 44.6, u), _lerp(2.04, 1.1, u))
        else:
            u = min(1.0, (t - 2.85) / 0.45)
            ball = (3.3, 44.7, max(0.0, 1.1 * (1 - u) ** 2))
        if t >= 2.62:
            bulge = (3.2, 1.6, 0.7 * math.exp(-(t - 2.75) * 2.5) if t > 2.75 else 0.7 * (t - 2.62) / 0.13)
    elif scene == "header":
        ph = t * 10
        rx = _seg(t, [(0, -1.9), (1.45, -0.45)]); wx = _seg(t, [(0, 1.8), (1.5, 0.45)])
        A.append(("red4", rx, 11.0, "red", 4, dict(front=False, phase=ph, run=1.0 if t < 1.5 else 0.0, h=_hop(t, 1.55, 2.15, 0.52),
                                                    arms=_seg(t, [(1.5, 0.0), (1.8, 0.7), (2.2, 0.0)]))))
        A.append(("white9", wx, 11.3, "white", 9, dict(front=True, phase=ph + 1.5, run=1.0 if t < 1.55 else 0.0, h=_hop(t, 1.62, 2.32, 0.92),
                                                        arms=_seg(t, [(1.6, 0.0), (1.9, 0.8), (2.4, 0.0)]))))
        if t < 0.9:
            ball = (-14.0, 13.0, 3.6)
        elif t < 2.03:
            u = (t - 0.9) / 1.13
            ball = (_lerp(-14.0, 0.42, u), _lerp(13.0, 11.3, u), 3.6 + 1.6 * math.sin(math.pi * u) - 1.15 * u)
        else:
            u = min(1.0, (t - 2.03) / 0.75)
            ball = (_lerp(0.42, 9.0, u), _lerp(11.3, 18.0, u), _lerp(2.45, 3.8, u))
    else:                                                # run: lateral counter-attack, #7 free on the near side
        ph = t * 12
        x10 = _seg(t, [(0, -7.0), (6, 5.0)]); x7 = _seg(t, [(0, -4.0), (6, 7.5)])
        A.append(("w10", x10, 28.0, "white", 10, dict(phase=ph)))
        A.append(("w7", x7, 22.5, "white", 7, dict(phase=ph + 1)))
        A.append(("w9", _seg(t, [(0, -9.0), (6, 2.0)]), 35.0, "white", 9, dict(phase=ph + 2)))
        A.append(("r4", _seg(t, [(0, -6.2), (6, 5.6)]), 28.9, "red", 4, dict(phase=ph + 0.5)))
        A.append(("r5", _seg(t, [(0, -8.5), (6, 2.5)]), 35.6, "red", 5, dict(phase=ph + 2.5)))
        A.append(("r3", _seg(t, [(0, 3.0), (6, 4.0)]), 31.0, "red", 3, dict(phase=ph + 3, run=0.4)))
        if t < 4.0:
            ball = (x10 + 0.45, 27.6, 0.0)
        elif t < 4.7:
            u = (t - 4.0) / 0.7
            ball = (_lerp(_seg(4.0, [(0, -7.0), (6, 5.0)]) + 0.45, _seg(4.7, [(0, -4.0), (6, 7.5)]) + 0.5, u), _lerp(27.6, 22.1, u), 0.35 * math.sin(math.pi * u))
        else:
            ball = (x7 + 0.5, 22.1, 0.0)
    return A, ball, bulge


def pitch(out, scene="freekick", fps=30):
    """render a drawn clip (1920x1080) + <out>.truth.json; cached: skipped when out exists and is newer than this file"""
    from PIL import Image, ImageDraw
    if os.path.exists(out) and (jl(out + ".truth.json", {}) or {}).get("v") == PITCH_V:
        return out
    sc = SCENES[scene]; cam = Cam(**sc["cam"])
    lines = sc.get("lines") or (_box_lines(sc["goal"]) if sc.get("goal") else [[(-40, 30), (40, 30)]])
    bg = _background(cam, {"far": sc["far"], "lines": lines})
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    n = int(sc["dur"] * fps)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(fps), "-i", "-",
                          "-vf", "noise=alls=4:allf=t,eq=saturation=1.05", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-g", str(fps), "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    truth = {"v": PITCH_V, "fps": fps, "scene": scene, "frames": []}
    for f in range(n):
        t = f / fps
        im = bg.copy(); d = ImageDraw.Draw(im)
        A, ball, bulge = _state(scene, t)
        rows = []
        for name, X, Z, team, num, kw in A:
            rows.append((Z, name, X, team, num, kw))
        if sc.get("goal") and sc["goal"] < sc["far"]:
            _goal(d, cam, sc["goal"], bulge)
        fr = {"t": round(t, 4)}
        bz = ball[1]
        drawn_ball = False
        for Z, name, X, team, num, kw in sorted(rows, key=lambda r: -r[0]):      # far to near
            if not drawn_ball and bz > Z:
                fr["ball"] = _ball(d, cam, *ball); drawn_ball = True
            fr[name] = _player(d, cam, X, Z, team, num, **kw)
        if not drawn_ball:
            fr["ball"] = _ball(d, cam, *ball)
        truth["frames"].append(fr)
        im = im.reduce(SSF)                               # box-filter downscale: smooth edges, ~20x faster than LANCZOS
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    json.dump(truth, open(out + ".truth.json", "w"), indent=0)
    print(f"[pitch] {scene} -> {out} ({n} frames)")
    return out


def truth_at(clip, name, t, part="centre"):
    tr = jl(clip + ".truth.json")
    k = min(len(tr["frames"]) - 1, max(0, int(round(t * tr["fps"]))))
    return tr["frames"][k][name][part] if part else tr["frames"][k][name]


# ================================================================ demos
def _voice(slug, script, rate="+6%"):
    from studio import shorts as S
    open(P(slug, "script.txt"), "w", encoding="utf-8").write(script)
    w = jl(P(slug, "words.json"), {}) or {}
    if w.get("script") != S._script(slug) or w.get("rate") != rate:
        S.voice(slug, "en-US-AndrewNeural", rate)
        w = jl(P(slug, "words.json")); w["script"] = S._script(slug); w["rate"] = rate
        json.dump(w, open(P(slug, "words.json"), "w", encoding="utf-8"), indent=0)


def demo(which=None, workers=2, render=True):
    from studio import shorts as S
    for key in ([which] if which else ["replay", "countdown", "visual", "curio", "extras"]):
        slug = f"sd_up_{key}"
        os.makedirs(P(slug, "pool"), exist_ok=True)
        cfg = globals()[f"_demo_{key}"](slug)
        json.dump(cfg, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        if render:
            S.make(slug, workers)
        else:
            S.build(slug)


def _nasa(slug, name):
    """NASA public-domain films already downloaded by the shorts demos"""
    src = {"fall": "projects/shorts_demo_comm2/src/fall.mp4", "moon": "projects/shorts_demo_commentary/pool/moon.mp4",
           "hammer": "projects/shorts_demo_commentary/pool/hammer.mp4"}[name]
    dst = P(slug, "pool", name + ".mp4")
    if not os.path.exists(dst):
        shutil.copy(os.path.join(ROOT, src), dst)
    return f"pool/{name}.mp4"


def _pool_clip(slug, scene):
    """our drawn clip in the project's pool (rendered once into projects/sd_up_pitch, then copied)"""
    base = os.path.join(ROOT, "projects", "sd_up_pitch", scene + ".mp4")
    pitch(base, scene)
    dst = P(slug, "pool", scene + ".mp4")
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(base):
        shutil.copy(base, dst); shutil.copy(base + ".truth.json", dst + ".truth.json")
    return f"pool/{scene}.mp4"


BLUR = lambda x, y: [round(x * 0.5625, 1), round(656 + y * 0.5625, 1)]             # 1920x1080 source, "blur" fit (full width band)
F34 = lambda x, y: [round(x * 4 / 3 - 740, 1), round(240 + y * 4 / 3, 1)]          # 1920x1080 source, "frame34" fit (centre crop)


def _demo_replay(slug):
    """R2 one-moment replay breakdown on our drawn free kick"""
    clip = _pool_clip(slug, "freekick"); src = P(slug, clip)
    _voice(slug, "# Free kick breakdown (device demo, drawn footage)\n"
                 "Everyone blamed the wall for this goal. But watch it again, slowly. Four defenders jump, right on time, and the ball still "
                 "clears them. Now look at the keeper. Before the kick, he takes one small step toward the wall. That step is the whole story. "
                 "The ball curls over the wall and drops into the corner he just left. One small step cost them the game.\n", rate="-2%")
    base = {"format": "fact", "layout": "blur", "caption": "bounce", "caption_opts": {"y": 1470}, "music": "gen", "music_db": -20,
            "drop": "One#2", "zoom": [1.0, 1.0], "watermark": None,
            "shots": [{"at": "Everyone", "src": clip, "in": 1.0, "lock": True}, {"at": "One#2", "src": clip, "in": 3.3, "lock": True}]}
    json.dump(base, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1)
    from studio import shortdevices as SD
    trk = SD.track(slug, clip, 0.6, *BLUR(*truth_at(src, "keeper", 0.6)), until=3.0, box=34, sheet=True)
    heads = [BLUR(*truth_at(src, f"wall{k}", 1.45, "head")) for k in range(1, 5)]
    tr = jl(src + ".truth.json")
    ball = [[round(f["t"], 3)] + BLUR(*f["ball"]) for f in tr["frames"] if 1.5 <= f["t"] <= 2.66][::3]
    corner = BLUR(*tr["frames"][81]["ball"])
    kc = BLUR(*truth_at(src, "keeper", 0.8))
    base["devices"] = [
        {"type": "pill", "at": "Everyone", "dur": 3.0, "text": "FREE KICK"},
        {"type": "replay", "at": "watch", "src": clip, "in": 1.0, "len": 2.0, "rewind": True, "passes": [
            {"from": 1.2, "to": 2.2, "until": "Four"},
            {"from": 1.0, "to": 2.5, "until": "Now", "zoom": 1.5, "focus": [heads[1][0] + 30, heads[1][1] + 40],
             "marks": [{"type": "arrow", "t": 1.3, "x": hx, "y": hy - 8, "angle": 90, "size": 0.42, "bob": False} for hx, hy in heads]},
            {"from": 0.6, "to": 2.6, "until": "The ball#2", "zoom": 1.9, "focus": kc,
             "marks": [{"type": "tag", "t": 0.65, "text": "KEEPER", "color": "#4FD8FF", "r": 34, "size": 30, "gap": 10, "spath": trk["spath"]}]},
            {"from": 1.42, "to": 2.72, "until": "One#2", "hold": 0.8, "zoom": 1.25, "focus": [540, 900],
             "marks": [{"type": "trajectory", "points": ball, "color": "#FFFFFF", "width": 7, "head": True},
                       {"type": "tint", "t": 2.62, "color": "red"},
                       {"type": "scribble", "t": 2.72, "x": corner[0], "y": corner[1], "rx": 30, "ry": 24, "width": 6, "draw": 0.3}]}]},
        {"type": "emoji", "at": "cost", "char": "\U0001F62C", "x": 540, "y": 1100, "size": 220, "in": "slam", "dur": 1.4},
    ]
    return base


def _demo_countdown(slug):
    """R1 top-3 with a held-back #1 (NASA Apollo film, public domain) + chapter pill, flag badge, drawn table"""
    fall = _nasa(slug, "fall"); moon = _nasa(slug, "moon")
    _voice(slug, "# Moon falls countdown (device demo, NASA public-domain film)\n"
                 "Walking on the Moon looks easy. These three falls prove it isn't. Number three. One step too fast, and down he goes. "
                 "Number two. Straight into the dust. And number one. Can you guess which fall was the worst? "
                 "The Apollo crews spent more than eighty hours walking on the Moon, and they still fell.\n")
    crest = lambda n: {"colors": ["#1B2A6B", "#E8E8E8"], "letter": str(n), "pattern": "band", "shape": "round"}
    return {"format": "fact", "layout": "blur", "caption": "fact", "caption_opts": {"y": 1450}, "music": "gen", "music_db": -20,
            "drop": "Number#3", "watermark": None,
            "shots": [{"at": "Walking", "src": fall, "in": 24.3}, {"at": "These", "src": fall, "in": 27.9},
                      {"at": "One", "src": fall, "in": 0.9}, {"at": "Straight", "src": fall, "in": 8.6},
                      {"at": "Can", "src": fall, "in": 16.3, "speed": 0.8}, {"at": "The Apollo", "src": moon, "in": 66.0},
                      {"at": "and they", "src": fall, "in": 21.2}],
            "devices": [
                {"type": "pill", "at": "Walking", "text": "TOP 3 MOON FALLS", "until": "Number"},
                {"type": "badge", "flag": "us", "pos": "bl"},
                {"type": "rankcard", "at": "Number", "n": 3, "kicker": "NUMBER", "item": "Too fast", "of": 3, "dur": 0.9},
                {"type": "rankcard", "at": "Number#2", "n": 2, "kicker": "NUMBER", "item": "Face first", "of": 3, "dur": 0.9},
                {"type": "rankcard", "at": "Number#3", "n": 1, "withheld": True, "item": "The slow fall", "reveal_t": 0.55, "of": 3, "dur": 1.1},
                {"type": "tint", "at": "worst", "color": "red"},
                {"type": "table", "at": "The Apollo", "until": "and they", "title": "Hours walking on the Moon", "cols": ["YEAR", "HOURS"],
                 "highlight": ["Apollo 17"],
                 "rows": [{"team": "Apollo 17", "crest": crest(17), "vals": [1972, 22.1]}, {"team": "Apollo 16", "crest": crest(16), "vals": [1972, 20.2]},
                          {"team": "Apollo 15", "crest": crest(15), "vals": [1971, 18.6]}, {"team": "Apollo 14", "crest": crest(14), "vals": [1971, 9.4]},
                          {"team": "Apollo 12", "crest": crest(12), "vals": [1969, 7.8]}, {"team": "Apollo 11", "crest": crest(11), "vals": [1969, 2.5]}]},
                {"type": "emoji", "at": "fell", "char": "\U0001F605", "x": 780, "y": 560, "size": 200, "in": "slam", "dur": 1.0},
            ]}


def _demo_visual(slug):
    """silent montage, 3:4 frame34, generated bed, beat-snapped cuts: tags (tracked), text styles, tints, meter, versus, choice, table"""
    from studio import shortdevices as SD
    run_, head, fk = _pool_clip(slug, "run"), _pool_clip(slug, "header"), _pool_clip(slug, "freekick")
    cfg = {"format": "montage", "layout": "frame34", "music": "gen", "music_db": -8, "beats": "auto", "drop": 0.0, "end_pad": 0.0,
           "zoom": [1.0, 1.0], "watermark": "@mychannel", "watermark_y": 1620,
           "shots": [{"src": run_, "in": 0.6, "beats": 8, "lock": True}, {"src": head, "in": 0.9, "beats": 5, "lock": True},
                     {"src": head, "in": 2.0, "beats": 6, "lock": True}, {"src": fk, "in": 0.3, "beats": 6, "lock": True},
                     {"src": fk, "in": 2.1, "beats": 4, "lock": True}, {"src": run_, "in": 1.0, "beats": 6, "lock": True}]}
    cfg = SD.beat_plan(slug, cfg)
    json.dump(cfg, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1)
    T = [0.0]
    for s in cfg["shots"]:
        T.append(round(T[-1] + s["dur"], 3))
    r = P(slug, run_); h = P(slug, head)
    t10 = SD.track(slug, run_, 2.0, *F34(*truth_at(r, "w10", 2.0)), until=0.6 + T[1], box=40, at=1.4, sheet=False)   # in the 3:4 picture from 2.0
    t7 = SD.track(slug, run_, 0.6, *F34(*truth_at(r, "w7", 0.6)), until=3.9, box=44, at=0.0, sheet=True)              # #7 leaves it at ~4.0
    lift = round((truth_at(h, "white9", 0.9, "head")[1] - truth_at(h, "white9", 0.9)[1]) * 4 / 3, 1)
    tw = SD.track(slug, head, 0.9, *F34(*truth_at(h, "white9", 0.9)), until=0.9 + T[2] - T[1], box=110, at=T[1], sheet=True, offset=(0, lift))
    ground = F34(*truth_at(h, "white9", 0.9, "feet"))
    cfg["devices"] = [
        {"type": "vtext", "t": 0.0, "dur": 2.2, "style": "typing", "text": "*#7 IS COMPLETELY FREE*", "y": 470},
        {"type": "tag", "t": 1.45, "dur": round(T[1] - 1.6, 3), "text": "OKAFOR", "color": "#FF9A1F", "path": t10["path"], "r": 44},
        {"type": "tag", "t": 0.1, "dur": 3.15, "text": "RUIZ", "color": "#2BFF5A", "path": t7["path"], "r": 50},
        {"type": "vtext", "t": 2.4, "dur": 2.0, "style": "caption", "text": "PASS IT *NOW*", "stars": True},
        {"type": "tint", "t": round(4.0 - 0.6, 3), "color": "green"},
        {"type": "pill", "t": T[1], "text": "THE DUEL", "until": T[3]},
        {"type": "vtext", "t": round(T[1] + 0.05, 3), "dur": 1.6, "style": "typing", "text": "WHO JUMPS *HIGHER*?", "y": 420, "anim": "ks06"},
        {"type": "meter", "t": round(T[1] + 0.2, 3), "dur": round(T[2] - T[1] - 0.3, 3), "kind": "height", "path": tw["path"], "base": ground,
         "per_px": round(1 / (4 / 3 * 2600 / 11.3), 5), "unit": "M", "dec": 2, "hud": "height meter"},
        {"type": "versus", "t": T[2], "dur": round(T[3] - T[2], 3), "stat": "jump", "unit": "M", "dec": 2,
         "a": {"name": "Red 4", "src": head, "in": 1.85, "x": 0.38, "keys": [[T[2] + 0.3, 0], [T[2] + 1.0, 0.52]], "color": "#FF6B6B"},
         "b": {"name": "White 9", "src": head, "in": 2.0, "x": 0.62, "keys": [[T[2] + 0.4, 0], [T[2] + 1.6, 0.92]], "color": "#4FD8FF"},
         "verdict": "b", "verdict_t": round(T[3] - T[2] - 1.2, 3)},
        {"type": "pill", "t": T[3], "text": "THE FREE KICK", "until": T[5]},
        {"type": "choice", "t": round(T[3] + 0.1, 3), "dur": round(T[4] - T[3] - 0.2, 3), "question": "WALL *OR* KEEPER?", "pick": "b",
         "pick_t": round(T[4] - T[3] - 1.3, 3), "y": 560, "h": 560,
         "options": [{"label": "The wall", "emoji": "\U0001F9F1", "color": "#5a2a20"}, {"label": "The keeper", "emoji": "\U0001F9E4", "color": "#123a4a"}]},
        {"type": "tint", "t": round(T[4] + (2.62 - 2.1), 3), "color": "red"},
        {"type": "vtext", "t": round(T[4] + 0.2, 3), "dur": 1.6, "style": "quote", "text": "NO CHANCE", "label": "fans:"},
        {"type": "emoji", "t": round(T[4] + (2.7 - 2.1), 3), "dur": round(T[5] - T[4] - 0.7, 3), "char": "\U0001F92F", "x": 540, "y": 820,
         "size": 230, "in": "slam"},
        {"type": "table", "t": round(T[5] + 0.1, 3), "dur": round(T[6] - T[5] - 0.2, 3), "title": "World Cup 2018 - Group G", "highlight": ["Belgium"],
         "rows": [{"team": "Belgium", "flag": "be", "vals": [3, "+7", 9]}, {"team": "England", "flag": "gb-eng", "vals": [3, "+5", 6]},
                  {"team": "Tunisia", "flag": "tn", "vals": [3, "-3", 3]}, {"team": "Panama", "flag": "pa", "vals": [3, "-9", 0]}]},
        {"type": "badge", "crest": {"colors": ["#0E5A3A", "#F2C200"], "letter": "FC", "pattern": "diag"}, "pos": "tr", "size": 110},
        {"type": "vtext", "t": round(T[5] + 0.1, 3), "dur": 2.0, "style": "tag", "text": "2018", "x": 540, "y": 330, "color": "#FFE14A"},
    ]
    return cfg


def _demo_extras(slug):
    """the visual-shorts extras on our drawn footage (montage, 9:16 blur): say following #7, tally HUD, strobe, timer ring on the
    keeper, label (fade exit), green tint with the layered goal sound, silhouette line-up, A-vs-B-vs-C grid recap"""
    from studio import shortdevices as SD, shortstyles as SS
    run_, head, fk = _pool_clip(slug, "run"), _pool_clip(slug, "header"), _pool_clip(slug, "freekick")
    r, f = P(slug, run_), P(slug, fk)
    cfg = {"format": "montage", "layout": "blur", "music": "gen", "music_db": -10, "sfx": True, "end_pad": 0.0, "zoom": [1.0, 1.0],
           "shots": [{"src": run_, "in": 0.6, "dur": 3.4, "lock": True}, {"src": fk, "in": 0.9, "dur": 3.0, "lock": True},
                     {"src": head, "in": 1.0, "dur": 2.6, "lock": True}, {"src": run_, "in": 3.0, "dur": 3.4, "lock": True}]}
    json.dump(cfg, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1)
    t7 = SD.track(slug, run_, 0.6, *BLUR(*truth_at(r, "w7", 0.6)), until=3.9, box=30, at=0.0, sheet=False)
    kp = BLUR(*truth_at(f, "keeper", 1.0))
    cut = lambda n: os.path.relpath(SS._twemoji(n), ROOT).replace("\\", "/")
    cfg["devices"] = [
        {"type": "say", "t": 0.3, "dur": 2.6, "text": "pass me", "icon": "⚽", "style": "green",
         "path": [[q[0], q[1], q[2] - 40] for q in t7["path"]]},
        {"type": "tally", "t": 0.2, "dur": 6.0, "items": [{"face": "\U0001F7E5", "n": 39}, {"face": "⬜", "n": 39}], "ticks": [[4.4, 1, 40]]},
        {"type": "ring", "t": 3.5, "dur": 2.6, "x": kp[0], "y": kp[1], "r": 34, "style": "timer", "width": 6},
        {"type": "label", "t": 3.5, "dur": 1.6, "text": "90 % GRAVITY", "pos": "top", "anim": "flash"},
        {"type": "strobe", "t": 4.95, "dur": 0.5, "mode": "bw"},
        {"type": "tint", "t": 5.0, "color": "green", "sfx": "goal"},
        {"type": "silhouette", "t": 6.5, "dur": 2.4, "slots": 3, "y": 1320, "size": 180,
         "fill": [{"slot": 1, "img": cut("\U0001F981"), "t": 7.1, "name": "Lion"}, {"slot": 2, "img": cut("\U0001F9E4"), "t": 7.5, "name": "Gloves"},
                  {"slot": 3, "img": cut("⚽"), "t": 7.9, "name": "Ball"}]},
        {"type": "grid", "t": 9.4, "dur": 3.0, "cells": [{"src": run_, "in": 2.0, "label": "Ruiz"}, {"src": head, "in": 1.9, "label": "White 9"},
                                                          {"src": fk, "in": 2.4, "label": "Taker"}], "emoji": ["\U0001F60E", "\U0001F525", "\U0001F480"]},
    ]
    return cfg


def _demo_curio(slug):
    """Zver-style curiosity explainer: curio captions + the hand-drawn devices + sticker + flash_open (NASA Goddard far-side film)"""
    from studio import shortstyles as SS
    moon = _nasa(slug, "moon")
    sat = SS._twemoji("\U0001F6F0")                        # satellite sticker (Twemoji, CC BY 4.0)
    _voice(slug, "# The Moon's far side (device demo, NASA public-domain visualisation)\n"
                 "The Moon never shows us its back. It's called tidal locking. The Moon spins exactly once every time it circles the Earth, "
                 "about every twenty-seven days, so the same face always points at us. But the far side is not dark. "
                 "It gets just as much sunlight as the side we see. Nobody saw it until 1959, when a Soviet probe photographed it. "
                 "And the first people to see it with their own eyes were the Apollo 8 crew, in 1968.\n", rate="+10%")
    sh = lambda at, t, **k: dict({"at": at, "src": moon, "in": t}, **k)     # style curio: landscape -> the ~1:1 box on a dark blur
    return {"format": "commentary", "style": "curio", "music": "gen", "music_db": -16, "watermark": "@mychannel",
            "shots": [sh("The", 34.0), sh("It's", 44.0), sh("The Moon#2", 48.5), sh("about", 56.0), sh("so", 132.6),
                      sh("But", 40.5), sh("It gets", 60.0), sh("Nobody", 66.0), sh("when", 73.0), sh("And", 106.0), sh("Apollo", 112.0)],
            "devices": [
                {"type": "flash_open", "t": 0, "frames": [{"src": moon, "in": 69.0, "fit": "box"}, {"src": moon, "in": 133.0, "fit": "box"}],
                 "each": 0.12},
                {"type": "scribble", "at": "back", "dur": 1.4, "x": 560, "y": 900, "rx": 150, "ry": 110, "rot": -8},
                {"type": "hlabel", "at": "tidal", "dur": 2.4, "text": "tidal locking", "x": 700, "y": 520, "arrow": {"to": [560, 800], "bend": 0.35}, "anim": "ks38"},
                {"type": "drawline", "at": "circles", "dur": 2.6, "points": [[160, 1150], [330, 760], [640, 640], [930, 820]], "color": "#FFE14A",
                 "width": 9, "draw": 0.6, "dash": [24, 16]},
                {"type": "band", "at": "far side", "dur": 2.2, "from": [540, 420], "to": [540, 1500], "width": 360, "color": "#8E2BB5", "opacity": 0.45,
                 "text": "far side"},
                {"type": "sticker", "at": "Soviet", "dur": 1.8, "src": os.path.relpath(sat, ROOT).replace("\\", "/") if sat else None, "x": 540, "y": 250,
                 "w": 220},
                {"type": "scribble", "at": "Nobody", "dur": 1.6, "x": 470, "y": 960, "rx": 210, "ry": 120, "rot": -14, "blink": True},
                {"type": "harrow", "at": "Apollo", "dur": 1.6, "x": 300, "y": 980, "angle": 200, "len": 190, "bend": -0.3, "color": "#FFFFFF"},
            ]}
