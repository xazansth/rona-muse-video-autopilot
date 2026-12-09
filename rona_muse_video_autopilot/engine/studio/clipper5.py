# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 5 = RED ROOM - the cinematic dark talking-head edit with a glowing RED FLOOR (research/clippers/clipper5: BREAKDOWN.md,
a 43 s design-educator reel). DEFAULT = the speaker PLAIN FULL FRAME 1080x1920 (dark, slightly desaturated grade) with the red room
laid OVER him: a red floor glow + vignette at the bottom of the frame, the CTA as a red glass lower-third pill, stacked white phrase
captions at the chest. The style's devices are either short accents over the face (pill_show / orbit_word / hex_grid with
"over": true, big_num, app_dock) or brief full-screen cut-aways into the black room with the red floor (floor_card, card_cloud,
thumb_wall, and the others without "over"). Text is never a subtitle bar: short phrases stack left / right (first word big Inter
Tight, the rest small, ONE word in a thin signature script or bold italic), white with a soft glow.
Rebuilt with our own shapes / drawn icons - never the reference's brands, logos, faces, app names or copy.

facecam.json: "style": "clipper5", "theme": "red" | "ember" | "crimson"  or a dict {"base": "red", "cta": "comment *SPACE* for the full video",
"caps": "front" | "back"}  ("back" = phrases behind the speaker, needs "behind": true); "caption": {"y": 1090} = top of the phrase stack.
Opt-in framing: "show": {"layout": "showcase"} = the OLD reference framing: the whole edit inside a 16:9 BAND in the middle of the
9:16 frame (black bars above / below, the CTA as one line over the band, the face shifted down into the band - set "frame":
{"zoom": 1.0-1.15}); every device then draws inside the band (y 656-1264). Without it (default) everything is full frame.

Devices (*word* = accent; over-the-face devices take "zone": "top" (above the head) | "chest" | "low" (lower third) | a y centre):
  floor_card   label (red pill under the card)                       FULL: the speaker shrinks from full screen into a glass card on the red floor
  card_cloud   text ("Too *complex*"), n (cards)                      FULL: 3D wall of mock UI windows flying past a dolly camera + headline
  pill_show    items [{title, icon, tone}], items_at, over, zone     one glass tile, red pill label under it, swaps per item
               tags [..] (two side pills that pop around the tile)    (full: on the red floor; "over": true: on the face, zone low)
  orbit_word   items [{center, chips [..], icons [..]}], items_at,   a word with red icon buttons + mono code pills floating around it
               over, zone                                             ("over": true: on the face, zone top = above the head)
  hex_grid     title ("5 STAGES"), sub, icons [..], items_at,        red honeycomb pulls back from blur, title types, hexes light up one by one
               over, zone                                             ("over": true: a honeycomb floor rising in the lower third)
  big_num      value, unit, from, zone (always over the face)         huge white number counts up at the chest, unit blurs in on the right
  app_dock     icons [..], focus (1-based), click, zone (over)       dark glass dock on the chest, cursor hops, the focused tile bounces
  thumb_wall   text ("50 Videos"), to (count), n                     FULL: thumbnails pop around the speaker, big count, the frame then
                                                                     shrinks into a player card on the red floor
Transitions (beat "in" / "out"): pixel (red mosaic burst, also the auto "glitch") · redflash (floor bloom, auto "blob" / "diag")
  · push · blur · flash · card (facecam) · cut.
Icons for every device: ICON names (drawn SVG line icons): phone chat clock eye home camera pen cube film search spark bolt layers play
  star grid user chart check mic globe rocket heart lock gear flame drop wave music bag.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re

from studio import clipper1 as C1
from studio.clipper1 import *                                         # noqa: F401,F403  (Kit, emit, ft, to, st, blur_in, ...)
from studio.clipper1 import _rgba, _fmt_js, _fmt_py                    # noqa: F401  (facecam uses C1._rgba)
from studio.clipper import esc

B0, B1 = 656, 1264                     # the 16:9 band of the opt-in "showcase" layout (1080 x 608)
BH = B1 - B0
BC = (B0 + B1) // 2
ZONES = {"top": 230, "chest": 1250, "low": 1430}     # over-the-face zones (y centre) on the full-frame speaker
CTA_Y = 1752                                          # the CTA lower-third pill (full frame)

FACES = C1.FACES + [("C5Tight", "InterTight-800.ttf", "800"), ("C5TightM", "InterTight-600.ttf", "600"), ("C5TightI", "InterTight-800i.ttf", "800"),
                    ("C5Script", "Allura-400.ttf", "400"), ("C5Mono", "SpaceMono-700.ttf", "700")]

_R = dict(C1._D, dark=True, tx="#FFFFFF", mu="#C9A9AB", lf="C5TightM", lw=600, af="C5Script", aw=400, nf="C5Tight", on="#FFFFFF", pill="#2A0306",
          cta=None, caps="front", yel="#FFE14D")
THEMES = {
    "red": dict(_R, name="Red room (dark grade, red floor glow, white Inter Tight + script)", bg0="#C3161D", bg1="#070001", ac="#E3262E", ac2="#FF9C9C"),
    "ember": dict(_R, name="Ember (dark grade, orange-red floor)", bg0="#D2400F", bg1="#080200", ac="#FF5A1F", ac2="#FFB48A", pill="#2A0C03"),
    "crimson": dict(_R, name="Crimson violet (dark grade, magenta-red floor)", bg0="#B0124A", bg1="#060004", ac="#E8246A", ac2="#FF9CC4", pill="#2A0314"),
}


def theme(t):
    if isinstance(t, dict):
        base = THEMES.get(t.get("base", "red"), THEMES["red"])
        return dict(base, **{k: v for k, v in t.items() if k != "base"}, id=t.get("base", "red"))
    return dict(THEMES.get(t or "red", THEMES["red"]), id=t or "red")


class Kit(C1.Kit):
    def __init__(self, hf, th="red", *a, **k):
        super().__init__(hf, th if isinstance(th, dict) else {}, *a, **k)
        self.th = theme(th)


# ================================================================ layout: plain full frame (default) or the opt-in 16:9 band
def _show(K):
    """facecam.json "show" block of the project the Kit renders into"""
    if getattr(K, "_c5show", None) is None:
        fr = {}
        try:
            if getattr(K, "hf", None):
                fr = json.load(open(os.path.join(os.path.dirname(K.hf), "facecam.json"), encoding="utf-8")).get("show") or {}
        except Exception:
            fr = {}
        K._c5show = fr if isinstance(fr, dict) else {}
    return K._c5show


def showcase(K):
    return _show(K).get("layout") == "showcase"


class G:
    """where a device draws: mode band (showcase) / full (whole screen) / over (a zone on the face); k = size scale, vy = vertical spread"""
    def __init__(self, mode, y0, h, k=1.0, vy=1.0, bg=True):
        self.mode, self.y0, self.h, self.k, self.vy, self.bg = mode, int(y0), int(h), k, vy, bg
        self.y1 = self.y0 + self.h
        self.cy = self.y0 + self.h // 2

    def y(self, dy):                    # band offsets (relative to the band centre) -> this geometry
        return int(round(self.cy + dy * self.vy))

    def n(self, px):
        return int(round(px * self.k))


def geo(K, p=None, over=False, zone="low", full_only=False):
    p = p or {}
    ov = bool(p.get("over", over)) and not full_only
    if showcase(K):
        return G("band", B0, BH, bg=not ov)
    if ov:
        z = p.get("zone", zone)
        cy = z if isinstance(z, (int, float)) else ZONES.get(z, ZONES["low"])
        tall = 420 if z == "top" else 560
        return G("over", cy - tall / 2, tall, k=1.12, vy=tall / BH, bg=False)
    return G("full", 0, 1920, k=1.45, vy=2.0)


CSS = C1.CSS + f"""
#facev{{filter:contrast(1.06) saturate(.82) brightness(.93)}}
.c1bg{{background:var(--bg1)}}
.c5floor{{position:absolute;left:0;right:0;top:{B0}px;height:{BH}px;overflow:hidden;background:FLOOR}}
.c5grain{{position:absolute;inset:0;opacity:.08;mix-blend-mode:overlay;background-image:repeating-radial-gradient(circle at 17% 32%,#fff 0 1px,transparent 1px 3px),
  repeating-radial-gradient(circle at 71% 68%,#000 0 1px,transparent 1px 4px)}}
.c5pill{{position:absolute;white-space:nowrap;border-radius:999px;padding:12px 30px;font-family:'C5TightM';font-weight:600;font-size:30px;color:#fff;
  background:linear-gradient(180deg,{'{'}var(--pill){'}'},#160103);border:2px solid var(--ac);box-shadow:0 0 26px var(--acg),inset 0 1px 0 rgba(255,255,255,.18)}}
.c5glass{{position:absolute;border-radius:22px;background:linear-gradient(160deg,rgba(255,255,255,.16),rgba(255,255,255,.04));border:1.5px solid rgba(255,255,255,.28);
  box-shadow:0 30px 60px rgba(0,0,0,.6),inset 0 1px 0 rgba(255,255,255,.35);backdrop-filter:blur(14px);overflow:hidden}}
.c5h{{font-family:'C5Tight';font-weight:800;color:#fff;letter-spacing:-.02em;text-shadow:0 0 24px rgba(255,255,255,.35),0 6px 22px rgba(0,0,0,.6)}}
.c5cap{{position:absolute;left:0;right:0;top:0;height:0}}
.c5g{{position:absolute;top:{B0 + 54}px;opacity:0;line-height:1.02}}
.c5g .w{{display:inline-block;margin-right:.22em}}
.c5g .big{{display:block;font-family:'C5Tight';font-weight:800;font-size:96px;color:#fff;letter-spacing:-.02em;
  text-shadow:0 0 26px rgba(255,255,255,.3),0 4px 18px rgba(0,0,0,.7)}}
.c5g .sm{{display:block;font-family:'C5TightM';font-weight:600;font-size:50px;color:#fff;margin-top:6px;text-shadow:0 3px 14px rgba(0,0,0,.8)}}
.c5g .scr{{font-family:'C5Script';font-weight:400;font-size:84px;line-height:.6;letter-spacing:0;color:#fff}}
.c5g .itl{{font-family:'C5TightI';font-weight:800;font-style:italic}}
.c5g.f .big{{font-size:122px;text-shadow:0 0 30px rgba(255,255,255,.32),0 6px 26px rgba(0,0,0,.85)}}
.c5g.f .sm{{font-size:62px;text-shadow:0 3px 18px rgba(0,0,0,.9),0 0 3px rgba(0,0,0,.6)}}
.c5g.f .scr{{font-size:108px}}
"""
_FLOOR = ("radial-gradient(75% 60% at 50% 112%,var(--ac2) 0%,var(--bg0) 32%,rgba(90,6,10,.9) 58%,transparent 82%),"
          "radial-gradient(40% 50% at 0% 108%,var(--ac2),transparent 70%),radial-gradient(40% 50% at 100% 108%,var(--ac2),transparent 70%),"
          "linear-gradient(180deg,var(--bg1) 0%,#1A0204 55%,#3C0408 100%)")
_FLOOR_FULL = ("radial-gradient(85% 30% at 50% 104%,var(--ac2) 0%,var(--bg0) 30%,rgba(90,6,10,.9) 60%,transparent 88%),"
               "radial-gradient(40% 22% at 0% 103%,var(--ac2),transparent 70%),radial-gradient(40% 22% at 100% 103%,var(--ac2),transparent 70%),"
               "radial-gradient(70% 40% at 50% 42%,rgba(60,4,8,.55),transparent 80%),"
               "linear-gradient(180deg,var(--bg1) 0%,#0E0102 45%,#2A0306 78%,#3C0408 100%)")
CSS = CSS.replace("{var(--pill)}", "var(--pill)").replace("FLOOR", _FLOOR)
# the old 16:9 band framing: only injected (as a <style> in the composition) with "show": {"layout": "showcase"}
SHOW_CSS = (f"#facew,#mattew{{top:300px!important;bottom:-300px!important}}"
            f".c1bg::after{{content:\"\";position:absolute;left:0;right:0;top:{B0 + 4}px;height:{BH}px;background:{_FLOOR}}}")

# ================================================================ drawn icons (original line icons, 24x24 grid)
ICON = {
    "phone": "M6.6 3h3l1.5 4.2-2 1.3a12 12 0 0 0 6.4 6.4l1.3-2 4.2 1.5v3a2 2 0 0 1-2.2 2A18 18 0 0 1 4.6 5.2 2 2 0 0 1 6.6 3z",
    "chat": "M4 5h16v11H9l-5 4z M8 9.5h8 M8 12.5h5",
    "clock": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7v5.5l3.5 2",
    "eye": "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
    "home": "M3.5 11 12 4l8.5 7 M6 9.5V20h12V9.5 M10 20v-5h4v5",
    "camera": "M3 7.5h4l1.8-2.5h6.4L17 7.5h4V19H3z M12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z",
    "pen": "M4 20l1-4.5L15.5 5a2.1 2.1 0 0 1 3 3L8 18.5z M13.5 7l3 3",
    "cube": "M12 3 20 7.5v9L12 21l-8-4.5v-9z M4 7.5l8 4.5 8-4.5 M12 12v9",
    "film": "M4 4h16v16H4z M8 4v16 M16 4v16 M4 8h4 M4 12h4 M4 16h4 M16 8h4 M16 12h4 M16 16h4",
    "search": "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z M15.5 15.5 20 20",
    "spark": "M12 2.5c.7 5.2 4.3 8.8 9.5 9.5-5.2.7-8.8 4.3-9.5 9.5-.7-5.2-4.3-8.8-9.5-9.5 5.2-.7 8.8-4.3 9.5-9.5z",
    "bolt": "M13 2.5 5 13.5h6l-1 8 8-11h-6z",
    "layers": "M12 3 21 8l-9 5-9-5z M3 12.5l9 5 9-5 M3 16.5l9 5 9-5",
    "play": "M7 4.5v15l12.5-7.5z",
    "star": "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z",
    "grid": "M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z",
    "user": "M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M4.5 20.5c1.3-4 4.2-6 7.5-6s6.2 2 7.5 6",
    "chart": "M4 20V4 M4 20h16 M7.5 16l4-5 3 3 5-7",
    "check": "M4.5 12.5l5 5L19.5 7",
    "mic": "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z M5.5 11.5a6.5 6.5 0 0 0 13 0 M12 18v3",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M3 12h18 M12 3c2.6 2.8 3.8 5.8 3.8 9s-1.2 6.2-3.8 9c-2.6-2.8-3.8-5.8-3.8-9S9.4 5.8 12 3z",
    "rocket": "M14.5 4.5c3-1.5 5-1.5 5-1.5s0 2-1.5 5l-6.5 6.5-3.5-3.5z M9 11l-4 1-2 3 4 .5 M13 15l-1 4-3 2-.5-4 M15 9h.01",
    "heart": "M12 20s-7.5-4.6-7.5-10A4.2 4.2 0 0 1 12 7.6 4.2 4.2 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z",
    "lock": "M6 11h12v9H6z M8.5 11V8a3.5 3.5 0 0 1 7 0v3",
    "gear": "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z M12 2.5v3 M12 18.5v3 M2.5 12h3 M18.5 12h3 M5.3 5.3l2.1 2.1 M16.6 16.6l2.1 2.1 M5.3 18.7l2.1-2.1 M16.6 7.4l2.1-2.1",
    "flame": "M12 21c-4 0-6.5-2.7-6.5-6.2 0-4.3 4-6.3 4-10.3 2.7 1.6 4 3.6 4 6 1-1 1.5-2.2 1.5-3.5 2 1.7 3.5 4.6 3.5 7.8 0 3.5-2.5 6.2-6.5 6.2z",
    "drop": "M12 3.5S5.5 10.5 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.5 12 3.5 12 3.5z",
    "wave": "M2.5 12c2.4-4 4.8-4 7.2 0s4.8 4 7.2 0 3.3-2.6 4.6-1.3",
    "music": "M9 18V5.5l11-2V16 M9 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z M20 16a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z",
    "bag": "M5 8h14l-1.2 12H6.2z M9 8V6.5a3 3 0 0 1 6 0V8",
}
TILE = ["#FF6A3D,#C2185B", "#3D7BFF,#6A2BD9", "#22C1A4,#0D6E8C", "#FFB23D,#E8541E", "#B44DFF,#4B2BD9", "#E8E8EE,#9EA3B5", "#2BD96B,#0F8C55", "#FF3D6E,#8C0F3A"]


def icon(name, size=48, color="#fff", sw=1.9, fill=False):
    d = ICON.get(name) or ICON["spark"]
    fl = f'fill="{color}" stroke="none"' if fill or name in ("spark", "play") else f'fill="none" stroke="{color}" stroke-width="{sw}"'
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" style="display:block"><path d="{d}" {fl} stroke-linecap="round" '
            f'stroke-linejoin="round"/></svg>')


def tile(name, size=96, k=0, rad=None):
    """an original app-style tile: gradient rounded square, gloss, white line icon"""
    a, b = TILE[k % len(TILE)].split(",")
    rad = rad or int(size * .24)
    return (f'<div style="width:{size}px;height:{size}px;border-radius:{rad}px;background:linear-gradient(145deg,{a},{b});display:flex;align-items:center;'
            f'justify-content:center;box-shadow:0 10px 24px rgba(0,0,0,.45),inset 0 2px 0 rgba(255,255,255,.35),inset 0 -6px 12px rgba(0,0,0,.18);position:relative">'
            f'{icon(name, int(size * .52), "#fff", 2.1)}<div style="position:absolute;left:8%;right:8%;top:5%;height:38%;border-radius:{rad}px {rad}px 40% 40%;'
            f'background:linear-gradient(180deg,rgba(255,255,255,.28),transparent)"></div></div>')


def acc_split(text):
    raw = (text or "").split()
    return [(w.strip("*"), w.startswith("*")) for w in raw]


def _mock(rnd, w, h, k):
    """a generic UI window: white panel / dark panel / gradient thumb - lines, chips, a toggle"""
    kind = k % 4
    if kind == 0:
        lines = "".join(f'<div style="height:{rnd.choice([8, 10])}px;width:{rnd.randint(40, 90)}%;background:#D9DCE3;border-radius:5px;margin:10px 0"></div>' for _ in range(3))
        return (f'<div style="width:{w}px;height:{h}px;border-radius:14px;background:#F6F6F8;padding:16px;box-shadow:0 20px 40px rgba(0,0,0,.6)">{lines}'
                f'<div style="width:46%;height:26px;border-radius:9px;background:#2B2B31;margin-top:12px"></div></div>')
    if kind == 1:
        lines = "".join(f'<div style="height:8px;width:{rnd.randint(30, 85)}%;background:rgba(255,255,255,.18);border-radius:4px;margin:11px 0"></div>' for _ in range(3))
        return (f'<div style="width:{w}px;height:{h}px;border-radius:14px;background:linear-gradient(160deg,#1B1B24,#0D0D12);border:1px solid rgba(255,255,255,.1);'
                f'padding:16px;box-shadow:0 20px 40px rgba(0,0,0,.6)">{lines}<div style="display:flex;gap:8px;margin-top:10px">'
                f'<div style="width:36px;height:20px;border-radius:10px;background:#3D7BFF"></div><div style="width:60px;height:20px;border-radius:10px;background:rgba(255,255,255,.14)"></div></div></div>')
    if kind == 2:
        g = rnd.choice(["#FFB38A,#FF5E62", "#8E7BFF,#3D2BD9", "#7CF2D0,#2B8CD9", "#FFD86B,#FF7A2B", "#2B2B31,#55556A"])
        a, b = g.split(",")
        return (f'<div style="width:{w}px;height:{h}px;border-radius:14px;background:radial-gradient(80% 90% at 30% 30%,{a},{b});box-shadow:0 20px 40px rgba(0,0,0,.6);'
                f'filter:saturate(1.1)"></div>')
    return (f'<div style="width:{w}px;height:{h}px;border-radius:14px;background:linear-gradient(160deg,#141418,#09090C);border:1px solid rgba(255,255,255,.1);'
            f'display:flex;align-items:center;justify-content:center;box-shadow:0 20px 40px rgba(0,0,0,.6)">{tile(rnd.choice(list(ICON)), int(min(w, h) * .45), k)}</div>')


def face_video(K, t, dur, style=""):
    return (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
            f'src="{K.face}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;{style}"></video>')




def floor(extra="", g=None):
    """the red-floor room behind a device: the band (showcase), the whole screen (full) or only a soft scrim + red under-glow (over)"""
    if g is None or g.mode == "band":
        if g is not None and not g.bg:
            return extra
        return f'<div class="c5floor">{extra}<div class="c5grain"></div></div>'
    if g.mode == "full":
        return f'<div class="c5floor" style="top:0;height:1920px;background:{_FLOOR_FULL}">{extra}<div class="c5grain"></div></div>'
    if g.cy < 700:                      # above the head: a dark fade from the top edge
        return (f'<div class="c1a" style="left:0;right:0;top:0;height:{g.y1 + 90}px;'
                f'background:linear-gradient(180deg,rgba(0,0,0,.62) 0%,rgba(0,0,0,.4) 55%,transparent 100%)"></div>{extra}')
    return (f'<div class="c1a" style="left:-60px;right:-60px;top:{g.y0 - 90}px;height:{g.h + 180}px;'
            f'background:radial-gradient(62% 48% at 50% 52%,rgba(0,0,0,.55),rgba(0,0,0,.22) 60%,transparent 80%)"></div>{extra}')


# ================================================================ captions: stacked phrase, first word big, one script / italic word
def captions_html(K, words, emph=None, y=None, breaks=(), total=None, n=4, cls="", place=None):
    th = K.th
    _letterbox(K, total or (words[-1]["e"] + 1 if words else 1))
    full = not showcase(K)
    top = int(y or 1090) if full else B0 + 54
    gs = C1.caption_groups(words, emph, breaks, 6)
    els = []
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]
        a = words[g[0]]["s"] - 0.04
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg")
        ai = pick_accent(toks, emph)
        ai = 0 if ai is None else ai
        rest = [k for k in range(len(toks)) if k != ai and tok(toks[k]) not in STOP and len(toks[k]) >= 4 and "'" not in toks[k]]
        si = max(rest, key=lambda k: len(toks[k])) if rest else None
        script = g_i % 2 == 0
        right = g_i % 3 == 1

        def span(k):
            c = "w" + ((" scr" if script and len(toks[k]) <= 11 else " itl") if k == si else "")
            return f'<span class="{c}" id="{gid}w{k}">{esc(toks[k])}</span>'

        def lines_of(ks):
            out, cur = [], []
            for k in ks:
                cur.append(k)
                if len(" ".join(toks[j] for j in cur)) >= 12:
                    out.append(cur); cur = []
            if cur:
                out.append(cur)
            return "".join(f'<span class="sm">{"".join(span(k) for k in ln)}</span>' for ln in out)
        html = lines_of(range(0, ai))
        html += f'<span class="big"><span class="w" id="{gid}w{ai}">{esc(toks[ai])}</span></span>'
        html += lines_of(range(ai + 1, len(toks)))
        side = "right:60px;text-align:right" if right else "left:60px;text-align:left"
        els.append(f'<div class="c5g{" f" if full else ""}" id="{gid}" style="{side};top:{top}px">{html}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            if k == ai:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "scale": 1.25, "filter": "blur(14px)"},
                   {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
            elif k == si and script:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "clipPath": "inset(0 100% 0 0)"}, {"opacity": 1, "clipPath": "inset(0 0% 0 0)", "duration": .45, "ease": "power1.inOut"})
            else:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 10, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .2, "ease": "power2.out"})
    html = f'<div class="c5cap cap {cls}" style="{tvars(th)}">{"".join(els)}</div>'
    if place:
        return {th.get("caps", "front") if th.get("caps") in ("front", "back") else "front": html}
    return html


def _cta_html(K, size=36):
    return "".join(f'<span style="color:{K.th["yel"] if a else "#fff"}">{esc(w)}</span> ' for w, a in acc_split(K.th.get("cta")))


def _letterbox(K, total):
    """the room around the speaker, once per video. Default (full frame): red floor glow + vignette over the speaker (z 3, under the
    captions) and the CTA as a red glass lower-third pill (z 8, full-screen devices cover it). Showcase: black bars outside the
    16:9 band + the CTA line over it (z 95) + the band CSS."""
    if getattr(K, "_lb", False):
        return
    K._lb = True
    cta = K.th.get("cta")
    if showcase(K):
        ctah = ""
        if cta:
            ctah = (f'<div style="position:absolute;left:0;right:0;top:{B0 - 66}px;text-align:center;font-family:C5TightM;font-weight:600;font-size:36px;'
                    f'color:#fff;letter-spacing:-.01em">{_cta_html(K)}</div>')
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:95;pointer-events:none">'
                     f'<style>{SHOW_CSS}</style>'
                     f'<div style="position:absolute;left:0;right:0;top:0;height:{B0}px;background:#000"></div>'
                     f'<div style="position:absolute;left:0;right:0;top:{B1}px;bottom:0;background:#000"></div>{ctah}</div>')
        return
    th = K.th
    room = (f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:3;pointer-events:none;{tvars(th)}">'
            f'<div style="position:absolute;inset:0;background:radial-gradient(115% 80% at 50% 42%,transparent 52%,rgba(7,0,1,.62) 100%)"></div>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:760px;background:'
            f'radial-gradient(80% 52% at 50% 112%,{_rgba(th["ac2"], .7)} 0%,{_rgba(th["bg0"], .55)} 30%,{_rgba(th["bg0"], .16)} 62%,transparent 84%),'
            f'radial-gradient(34% 34% at 0% 106%,{_rgba(th["ac2"], .45)},transparent 72%),radial-gradient(34% 34% at 100% 106%,{_rgba(th["ac2"], .45)},transparent 72%),'
            f'linear-gradient(180deg,transparent 0%,{_rgba(th["bg1"], .35)} 70%,{_rgba(th["bg1"], .55)} 100%)"></div>'
            f'<div class="c5grain" style="opacity:.06"></div></div>')
    K.els.append(room)
    if cta:
        i = K.uid("cta")
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:8;pointer-events:none;{tvars(th)}">'
                     f'<div id="{i}" style="position:absolute;left:50%;top:{CTA_Y}px;transform:translateX(-50%);display:flex;align-items:center;gap:16px;white-space:nowrap;'
                     f'padding:14px 36px 14px 16px;border-radius:999px;background:linear-gradient(180deg,{_rgba(th["pill"], .88)},rgba(16,1,3,.88));'
                     f'border:2px solid var(--ac);box-shadow:0 0 30px var(--acg),0 14px 30px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.2);'
                     f'font-family:C5TightM;font-weight:600;font-size:38px;color:#fff;letter-spacing:-.01em;opacity:0">'
                     f'<div style="width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;'
                     f'background:radial-gradient(circle at 35% 30%,var(--ac2),var(--ac) 55%,#5A050A);box-shadow:0 0 18px var(--acg)">{icon("chat", 28, "#fff", 2.3)}</div>'
                     f'<div>{_cta_html(K)}</div></div></div>')
        ft(K, f"#{i}", .6, {"opacity": 0, "y": 40, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})


def _over_caps(K, g, t, dur):
    """an over-the-face device in the chest / lower third replaces the phrase captions while it is on"""
    if g.mode == "over" and g.cy > 700:
        K.hide_caps(t, t + dur)


# ================================================================ devices
def floor_card(K, t, dur, label=None, **p):
    i = K.uid("fl")
    if not K.face:
        print("[clipper5] floor_card needs the face video"); return None
    g = geo(K, p, full_only=True)
    if g.mode == "band":
        cw, ch, top, pos, rad, end, ly = 640, 360, BC - 190, "50% 27%", 20, .8, BC + 210
    else:
        cw, ch, top, pos, rad, end = 640, 1138, 920 - 569, "50% 50%", 34, .74
        ly = int(920 + ch * end / 2 + 70)
    inner = floor(g=g)
    inner += (f'<div class="c1a" id="{i}_k" style="left:{540 - cw // 2}px;top:{top}px;width:{cw}px;height:{ch}px;border-radius:{rad}px;overflow:hidden;'
              f'border:2px solid rgba(255,255,255,.4);box-shadow:0 40px 80px rgba(0,0,0,.75),0 0 0 1px rgba(0,0,0,.4),0 0 60px {_rgba(K.th["ac"], .35)}">'
              f'{face_video(K, t, dur, f"object-position:{pos};filter:contrast(1.06) saturate(.82) brightness(.93)")}'
              f'<div style="position:absolute;inset:0;background:linear-gradient(160deg,rgba(255,255,255,.18),transparent 35%)"></div></div>')
    if label:
        fs = 30 if g.mode == "band" else 44
        inner += (f'<div class="c5pill" id="{i}_l" style="left:50%;top:{ly}px;transform:translateX(-50%);opacity:0;font-size:{fs}px;'
                  f'padding:{fs * .4:.0f}px {fs:.0f}px">{esc(label)}</div>')
    emit(K, i, t, dur, inner, stage=False)
    y0 = 10 if g.mode == "band" else 40
    ft(K, f"#{i}_k", t, {"scale": 1080 / cw, "y": y0, "borderRadius": 0}, {"scale": 1, "y": 0, "borderRadius": rad, "duration": .5, "ease": "expo.out"})
    to(K, f"#{i}_k", t + .5, {"scale": end, "y": 24, "duration": max(.3, dur - .5), "ease": "power1.inOut"})
    if label:
        ft(K, f"#{i}_l", t + .35, {"opacity": 0, "y": 20, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3})
    K.sfx(t, "whoosh", .2)
    return i


def card_cloud(K, t, dur, text="Too *complex*", n=26, **p):
    i = K.uid("cc"); rnd = random.Random(len(text or "") * 13 + n)
    g = geo(K, p, full_only=True)
    if g.mode == "full":
        n = int(round(n * 1.5))
    cards = ""
    for k in range(n):
        w = g.n(rnd.choice([120, 150, 180, 220, 260])); h = int(w * rnd.choice([.56, .62, .75, 1.0]))
        x = rnd.uniform(-120, 1080 - w + 120); y = rnd.uniform(g.y0 - 60, g.y1 - h + 40); z = rnd.uniform(-900, 150)
        cards += (f'<div class="c1a" id="{i}_m{k}" style="left:{x:.0f}px;top:{y:.0f}px;transform:translateZ({z:.0f}px);opacity:0">{_mock(rnd, w, h, k)}</div>')
    words = acc_split(text)
    tx = "".join(f'<span class="c1w" id="{i}_w{k}" style="{"background:linear-gradient(90deg,var(--ac2),#B44DFF 55%,#4B7BFF);-webkit-background-clip:text;background-clip:text;color:transparent;font-family:C5TightI" if a else ""}">'
                 f'{esc(w)}</span>' for k, (w, a) in enumerate(words))
    fs = int(min(110, 1700 / max(len(text or ""), 8)) * (1.3 if g.mode == "full" else 1))
    sh = g.n(340)
    inner = (floor(g=g) + f'<div class="c1a" style="left:0;top:0;width:1080px;height:1920px;perspective:{1100 if g.mode == "band" else 1500}px;perspective-origin:50% {g.cy}px">'
             f'<div class="c1a" id="{i}_d" style="left:0;top:0;width:1080px;height:1920px;transform-style:preserve-3d">{cards}</div></div>'
             f'<div class="c1a" style="left:20px;right:20px;top:{g.cy - sh // 2}px;height:{sh}px;border-radius:50%;background:radial-gradient(closest-side,rgba(0,0,0,.84),transparent)"></div>'
             f'<div class="c1a c5h" style="left:30px;right:30px;top:{g.cy}px;transform:translateY(-50%);text-align:center;font-size:{fs}px;line-height:1.05">{tx}</div>'
             f'<div class="c1a" id="{i}_sp" style="left:{880 if g.mode == "band" else 840}px;top:{g.y(114) - (0 if g.mode == "band" else 140)}px;opacity:0;filter:drop-shadow(0 0 30px #6A8BFF)">'
             f'<svg width="{g.n(140)}" height="{g.n(140)}" viewBox="0 0 24 24"><defs><linearGradient id="{i}_g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9CB8FF"/>'
             f'<stop offset="1" stop-color="#4B5BFF"/></linearGradient></defs><path d="{ICON["spark"]}" fill="url(#{i}_g)"/></svg></div>')
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_d", t, {"z": -350, "x": 40}, {"z": 260, "x": -40, "duration": dur, "ease": "power1.inOut"})
    for k in range(n):
        ft(K, f"#{i}_m{k}", t + rnd.uniform(0, min(.7, dur * .45)), {"opacity": 0, "y": 60, "filter": "blur(10px)"},
           {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    ts = words_for(K, t, dur, text)
    for k, (w, tt, a) in enumerate(ts):
        ft(K, f"#{i}_w{k}", tt + .1, {"opacity": 0, "y": 30, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_sp", t + dur * .55, {"opacity": 0, "scale": 0, "rotation": -40}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .4, "ease": "back.out(2.2)"})
    K.sfx(t, "whoosh", .22)
    return i


def pill_show(K, t, dur, items=(), at=None, tags=(), **p):
    i = K.uid("ps")
    g = geo(K, p)
    items = [x if isinstance(x, dict) else {"title": x} for x in (items or [{"title": "Deep glow", "icon": "flame"}])]
    ts = items_times(K, t, dur, len(items), at, span=.85)
    tw, th_ = g.n(440), g.n(270); cx, cy = 540, g.y(-40)
    pf = g.n(26); tf = g.n(30)
    inner = floor(g=g)
    for k, it in enumerate(items):
        tone = it.get("tone", "dark")
        bg = ("linear-gradient(160deg,#FDFDFE,#DADDE6)" if tone == "light" else
              "radial-gradient(90% 90% at 50% 35%,#3A0A0C,#0A0A0D)" if tone == "dark" else f"linear-gradient(150deg,{TILE[k % len(TILE)]})")
        ic = icon(it.get("icon", "spark"), g.n(130), "#1E2230" if tone == "light" else "#fff", 1.4)
        inner += (f'<div class="c5glass" id="{i}_t{k}" style="left:{cx - tw // 2}px;top:{cy - th_ // 2}px;width:{tw}px;height:{th_}px;background:{bg};opacity:0;'
                  f'border-radius:{g.n(22)}px;display:flex;align-items:center;justify-content:center"><div id="{i}_ic{k}" style="filter:drop-shadow(0 0 24px {_rgba(K.th["ac2"], .7) if tone != "light" else "rgba(0,0,0,.2)"})">{ic}</div>'
                  f'<div style="position:absolute;inset:0;background:linear-gradient(165deg,rgba(255,255,255,.22),transparent 40%)"></div></div>'
                  f'<div class="c5pill" id="{i}_p{k}" style="left:50%;top:{cy + th_ // 2 + g.n(26)}px;transform:translateX(-50%);opacity:0;font-size:{pf}px;padding:{pf * .35:.0f}px {pf:.0f}px">'
                  f'{esc(it.get("title", ""))}</div>')
    for k, tg in enumerate(tags or []):
        if g.mode == "band":
            pos = f"left:{120 if k % 2 == 0 else 740}px"
        else:
            pos = "left:44px" if k % 2 == 0 else "right:44px"
        y = g.y(-80) if k % 2 == 0 else g.y(-190)
        inner += f'<div class="c5pill" id="{i}_g{k}" style="{pos};top:{y}px;opacity:0;font-size:{tf}px;padding:{tf * .4:.0f}px {tf:.0f}px">{esc(tg)}</div>'
    emit(K, i, t, dur, inner, z=40 if g.bg else 30, stage=False)
    ft(K, f"#{i}_c", t, {"scale": 1.06}, {"scale": 1, "duration": dur, "ease": "power1.out"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_t{k}", tk, {"opacity": 0, "scale": .82, "y": 40, "filter": "blur(14px)"}, {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
        ft(K, f"#{i}_ic{k}", tk + .1, {"scale": .6, "rotation": -12}, {"scale": 1, "rotation": 0, "duration": .45, "ease": "back.out(2)"})
        ft(K, f"#{i}_p{k}", tk + .15, {"opacity": 0, "y": 16}, {"opacity": 1, "y": 0, "duration": .25, "ease": "power2.out"})
        if k + 1 < len(ts):
            to(K, f"#{i}_t{k}", ts[k + 1] - .02, {"opacity": 0, "scale": 1.08, "filter": "blur(14px)", "duration": .2})
            to(K, f"#{i}_p{k}", ts[k + 1] - .02, {"opacity": 0, "duration": .15})
        K.sfx(tk, "pop", .18)
    for k in range(len(tags or [])):
        ft(K, f"#{i}_g{k}", t + .3 + k * .2, {"opacity": 0, "scale": .5, "x": -60 if k % 2 == 0 else 60}, {"opacity": 1, "scale": 1, "x": 0, "duration": .35, "ease": "back.out(2)"})
        ft(K, f"#{i}_g{k}", t + .65 + k * .2, {"y": 0}, {"y": -14, "duration": .9, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
    _over_caps(K, g, t, dur)
    return i


def orbit_word(K, t, dur, items=(), at=None, **p):
    i = K.uid("ow")
    g = geo(K, p, zone="top")
    items = list(items) or [{"center": p.get("center", "Software"), "chips": p.get("chips", []), "icons": p.get("icons", ["pen", "cube", "film"])}]
    ts = items_times(K, t, dur, len(items), at, span=.9)
    inner = floor(g=g)
    pos_ic = [(250, -130), (780, 80), (300, 110), (820, -150)]
    pos_ch = [(620, -200), (140, -230)]
    bsz = g.n(84)
    for k, it in enumerate(items):
        c = it.get("center", "")
        fs = g.n(min(88, int(1500 / max(len(c), 6))))
        gh = f'<div class="c1a c5h" style="left:0;right:0;top:{g.cy - fs // 2 - 6}px;text-align:center;font-size:{fs}px;line-height:1.05">{esc(c)}</div>'
        for j, ic in enumerate(it.get("icons", [])[:4]):
            x, dy = pos_ic[j]
            x = int(540 + (x - 540) * (1.12 if g.mode != "band" else 1)) - bsz // 2 + 42
            yy = g.y(dy)
            if g.mode == "over":             # a row above the word, never on it
                x = [150, 846, 498, 330][j]; yy = g.cy - fs // 2 - bsz - 18
            sq = it.get("tiles")
            vis = (tile(ic, g.n(104), j + k) if sq else
                   f'<div style="width:{bsz}px;height:{bsz}px;border-radius:50%;background:radial-gradient(circle at 35% 30%,var(--ac2),var(--ac) 55%,#5A050A);display:flex;'
                   f'align-items:center;justify-content:center;box-shadow:0 0 30px var(--acg),inset 0 2px 0 rgba(255,255,255,.4)">{icon(ic, g.n(42), "#fff", 2.2)}</div>')
            gh += f'<div class="c1a" id="{i}_{k}i{j}" style="left:{x}px;top:{yy}px">{vis}</div>'
        for j, chp in enumerate(it.get("chips", [])[:2]):
            x, dy = pos_ch[j]
            cpos = f"left:{x}px;top:{g.y(dy)}px"
            if g.mode == "over":
                cpos = f"{'right' if j == 0 else 'left'}:56px;top:{g.cy + fs // 2 + 22}px"
            gh += (f'<div class="c1a" id="{i}_{k}c{j}" style="{cpos};padding:{g.n(10)}px {g.n(26)}px;border-radius:999px;background:#2A0306;border:2px solid var(--ac);'
                   f'font-family:C5Mono;font-size:{g.n(26)}px;color:#FFD6D6;box-shadow:0 0 22px var(--acg);white-space:nowrap">{esc(chp)}</div>')
        inner += f'<div class="c1a" id="{i}_g{k}" style="inset:0;opacity:0">{gh}</div>'
    emit(K, i, t, dur, inner, z=40 if g.bg else 30, stage=False)
    for k, tk in enumerate(ts):
        end = ts[k + 1] if k + 1 < len(ts) else t + dur
        ft(K, f"#{i}_g{k}", tk, {"opacity": 0, "scale": .86, "filter": "blur(16px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .32, "ease": "power3.out"})
        ft(K, f"#{i}_g{k}", tk, {"y": 20}, {"y": -20, "duration": max(.3, end - tk), "ease": "none"})
        it = items[k]
        for j in range(min(4, len(it.get("icons", [])))):
            ft(K, f"#{i}_{k}i{j}", tk + .08 + j * .08, {"scale": 0, "rotation": -30}, {"scale": 1, "rotation": 0, "duration": .4, "ease": "back.out(2.4)"})
            ft(K, f"#{i}_{k}i{j}", tk + .5, {"y": 0}, {"y": -16 if j % 2 else 16, "duration": .8, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
        for j in range(min(2, len(it.get("chips", [])))):
            ft(K, f"#{i}_{k}c{j}", tk + .2 + j * .1, {"opacity": 0, "x": 80, "filter": "blur(10px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
        if k + 1 < len(ts):
            to(K, f"#{i}_g{k}", ts[k + 1] - .02, {"opacity": 0, "scale": 1.15, "filter": "blur(18px)", "duration": .18})
        K.sfx(tk, "whoosh" if k == 0 else "pop", .18)
    _over_caps(K, g, t, dur)
    return i


def _hexes(cols=7, rows=4, r=96, ox=-40, oy=B0 - 40):
    hs = []
    w = r * math.sqrt(3)
    for row in range(rows + 1):
        for c in range(cols + 1):
            cx = ox + c * w + (w / 2 if row % 2 else 0); cy = oy + row * r * 1.5
            hs.append((cx, cy))
    return hs, w


def _hexpath(cx, cy, r):
    return "M" + " L".join(f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f} {cy + r * math.sin(math.radians(60 * k - 30)):.1f}" for k in range(6)) + "Z"


def hex_grid(K, t, dur, title="5 STAGES", sub="", icons=None, at=None, **p):
    i = K.uid("hx")
    g = geo(K, p)
    icons = list(icons or ["pen", "film", "cube", "eye", "rocket"])
    r = g.n(96) if g.mode != "full" else 124
    w_ = r * math.sqrt(3)
    hs, w = _hexes(cols=int(1160 / w_) + 1, rows=int((g.h + 80) / (r * 1.5)) + 1, r=r, oy=g.y0 - 40)
    defs = (f'<defs><radialGradient id="{i}_f" cx="50%" cy="35%" r="70%"><stop offset="0" stop-color="#8E0F16"/><stop offset="1" stop-color="#2A0306"/></radialGradient>'
            f'<radialGradient id="{i}_h" cx="45%" cy="35%" r="70%"><stop offset="0" stop-color="#FF8A8F"/><stop offset=".55" stop-color="var(--ac)"/><stop offset="1" stop-color="#8E0F16"/></radialGradient></defs>')
    sw = 5 if g.mode == "band" else 6
    grid = "".join(f'<path d="{_hexpath(x, y, r - 7)}" fill="url(#{i}_f)" stroke="#9A8C8E" stroke-opacity=".55" stroke-width="{sw}"/>' for x, y in hs)
    n = len(icons); lit = []
    x0 = 540 - (n - 1) * w / 4
    ly = g.y(40) if g.mode != "over" else g.cy + 30
    for k in range(n):
        lit.append((x0 + k * w / 2, ly + (r * .75 if k % 2 else -r * .75) * .95))
    lith = "".join(f'<g id="{i}_l{k}" style="opacity:0;transform-origin:{x:.0f}px {y:.0f}px"><path d="{_hexpath(x, y, r - 7)}" fill="url(#{i}_h)" stroke="#FFC9CB" stroke-width="{sw}" '
                   f'style="filter:drop-shadow(0 0 22px var(--ac))"/></g>' for k, (x, y) in enumerate(lit))
    isz = g.n(60) if g.mode != "full" else 80
    ics = "".join(f'<div class="c1a" id="{i}_i{k}" style="left:{x - isz / 2:.0f}px;top:{y - isz / 2:.0f}px;opacity:0">{icon(icons[k], isz, "rgba(255,255,255,.92)", 2)}</div>'
                  for k, (x, y) in enumerate(lit))
    num, _, rest = (title or "").partition(" ")
    mask = ""
    if g.mode == "over":
        mask = ";-webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 38%);mask-image:linear-gradient(180deg,transparent 0%,#000 38%);opacity:.94"
    tfs = {"band": 84, "full": 124, "over": 92}[g.mode]
    ttop = {"band": B0 + 34, "full": 170, "over": g.y0 + 10}[g.mode]
    tl_ = 46 if g.mode == "band" else 60
    inner = (f'<div class="c5floor" style="top:{g.y0}px;height:{g.h}px;background:#1A0204{mask}">'
             f'<svg class="c1a" id="{i}_s" style="left:0;top:-{g.y0}px;overflow:visible" width="1080" height="1920">{defs}{grid}{lith}</svg>'
             f'<div class="c5grain"></div></div><div class="c1a" id="{i}_ic" style="inset:0">{ics}</div>'
             f'<div class="c1a c5h" style="left:{tl_}px;top:{ttop}px;font-size:{tfs}px;line-height:1"><span id="{i}_n" class="c1w" style="margin:0">{esc(num)}</span>'
             f'<span id="{i}_r" class="c1w">{esc(rest)}</span></div>'
             f'<div class="c1a" id="{i}_sb" style="left:{tl_ + 6}px;top:{ttop + int(tfs * 1.12)}px;font-family:C5TightM;font-weight:600;font-size:{int(tfs * .31)}px;'
             f'color:rgba(255,255,255,.8);text-shadow:0 2px 10px rgba(0,0,0,.8)">{esc(sub)}</div>')
    emit(K, i, t, dur, inner, z=40 if g.bg else 30, stage=False)
    ft(K, f"#{i}_s", t, {"scale": 1.7, "filter": "blur(10px)", "transformOrigin": f"540px {g.cy}px"},
       {"scale": 1, "filter": "blur(0px)", "duration": min(1.0, dur * .4), "ease": "power3.out"})
    ft(K, f"#{i}_n", t + .3, {"opacity": 0, "y": 30}, {"opacity": 1, "y": 0, "duration": .25})
    ft(K, f"#{i}_r", t + .55, {"opacity": 0, "x": -30, "filter": "blur(10px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .3})
    ft(K, f"#{i}_sb", t + .7, {"opacity": 0}, {"opacity": 1, "duration": .3})
    tsx = items_times(K, t + .6, max(.5, dur - .7), n, at, span=.75)
    for k, tk in enumerate(tsx):
        ft(K, f"#{i}_l{k}", tk, {"opacity": 0, "scale": .6}, {"opacity": 1, "scale": 1, "duration": .3, "ease": "back.out(2.2)"})
        ft(K, f"#{i}_i{k}", tk + .08, {"opacity": 0, "scale": .4}, {"opacity": 1, "scale": 1, "duration": .3, "ease": "back.out(2.2)"})
        K.sfx(tk, "pop", .14)
    K.sfx(t, "whoosh", .2)
    _over_caps(K, g, t, dur)
    return i


def big_num(K, t, dur, value=45, unit="", over=True, **p):
    i = K.uid("bn"); a = float(p.get("from", 0)); b = float(value)
    g = geo(K, dict(p, over=True), zone="chest")
    dec = 0 if float(b).is_integer() else 1
    nf, uf = g.n(200), g.n(170)
    inner = (f'<div class="c1a c5h" style="left:60px;top:{g.y(-120)}px;font-size:{nf}px;line-height:1"><span id="{i}_v">{_fmt_py(a, dec, ",")}</span></div>'
             f'<div class="c1a c5h" id="{i}_u" style="right:60px;top:{g.y(-100)}px;font-size:{uf}px;line-height:1;opacity:0">{esc(unit)}</div>'
             f'<div class="c1a" id="{i}_d" style="left:{60 + nf * .64 * len(_fmt_py(b, dec, ",")):.0f}px;top:{g.y(-120) + int(nf * .45)}px;width:{g.n(46)}px;height:{g.n(8)}px;background:#fff;'
             f'border-radius:4px;opacity:0;box-shadow:0 0 14px #fff"></div>')
    if g.mode == "over":
        inner = floor(g=g) + inner
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_v", t, {"opacity": 0, "scale": 1.2, "filter": "blur(14px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    run = max(.35, min(.9, dur * .4))
    J(K, f'(function(){{var f={_fmt_js(dec, ",")};var o={{v:{a}}};tl.to(o,{{v:{b},duration:{run:.2f},ease:"power2.out",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=f(o.v);}}}},{t + .05:.3f});}})();')
    if unit:
        ft(K, f"#{i}_d", t + run, {"opacity": 0, "scaleX": 0}, {"opacity": 1, "scaleX": 1, "duration": .2})
        ft(K, f"#{i}_u", t + run + .1, {"opacity": 0, "x": 40, "filter": "blur(14px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    K.hide_caps(t, t + dur)
    K.sfx(t, "pop", .2)
    return i


def app_dock(K, t, dur, icons=None, focus=3, click=None, over=True, **p):
    i = K.uid("ad"); icons = list(icons or ["layers", "pen", "spark", "film", "globe"])
    g = geo(K, dict(p, over=True), zone="chest")
    n = len(icons); sz = g.n(86); gap = g.n(18); pd = g.n(20); wd = n * sz + (n - 1) * gap + 2 * pd
    x0 = 540 - wd // 2; y = g.y(154) if g.mode == "band" else g.cy - (sz + 32) // 2
    tiles = "".join(f'<div class="c1a" id="{i}_t{k}" style="left:{pd + k * (sz + gap)}px;top:{g.n(16)}px">{tile(ic, sz, k + 3)}</div>' for k, ic in enumerate(icons))
    fx = x0 + pd + (int(focus) - 1) * (sz + gap) + sz // 2
    clk = K.when(click, None) or (t + min(dur * .55, dur - .4))
    inner = (f'<div class="c1a" id="{i}_d" style="left:{x0}px;top:{y}px;width:{wd}px;height:{sz + 2 * g.n(16)}px;border-radius:{g.n(30)}px;background:rgba(20,20,26,.55);'
             f'border:1.5px solid rgba(255,255,255,.3);backdrop-filter:blur(16px);box-shadow:0 20px 40px rgba(0,0,0,.5),0 0 40px {_rgba(K.th["ac"], .25)}">{tiles}</div>'
             + cursor_click(K, i, clk, fx - 10, y + sz + 6, frm=(-260, 40)))
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_d", t, {"opacity": 0, "y": 60, "scale": .9, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    for k in range(n):
        ft(K, f"#{i}_t{k}", t + .1 + k * .05, {"scale": 0}, {"scale": 1, "duration": .3, "ease": "back.out(2.5)"})
    k = int(focus) - 1
    ft(K, f"#{i}_t{k}", clk, {"y": 0, "scale": 1}, {"y": -34, "scale": 1.25, "duration": .2, "ease": "power2.out"})
    to(K, f"#{i}_t{k}", clk + .2, {"y": 0, "duration": .45, "ease": "bounce.out"})
    K.hide_caps(t, t + dur)
    return i


def thumb_wall(K, t, dur, text="50 Videos", n=10, **p):
    i = K.uid("tw"); rnd = random.Random(7)
    if not K.face:
        print("[clipper5] thumb_wall needs the face video"); return None
    g = geo(K, p, full_only=True)
    band = g.mode == "band"
    m = re.match(r"\s*([\d.,]+)\s*(.*)", text or "")
    num, rest = (m.group(1), m.group(2)) if m else ("", text)
    if band:
        slots = [(40, B0 + 30), (250, B0 + 20), (720, B0 + 24), (880, B0 + 70), (60, B0 + 200), (820, B0 + 220), (330, B0 + 150), (660, B0 + 170), (150, B0 + 330), (870, B0 + 360)]
        tw_, th2, fy, cfs, ui_y, pos = 180, 102, BH - 200, 150, B1 - 96, "50% 27%"
    else:                                  # around the head (head ~ x 380-780, y 380-980), never over the eyes
        slots = [(24, 70), (296, 40), (560, 64), (812, 96), (18, 330), (822, 360), (26, 600), (832, 630), (40, 880), (818, 900)]
        tw_, th2, fy, cfs, ui_y, pos = 246, 140, 1300, 200, 1505, "50% 50%"
    th = ""
    for k in range(min(n, len(slots))):
        x, y = slots[k]
        gg = rnd.choice(["#7A0F14,#2A0306", "#C8541E,#3A0F06", "#3A3A44,#101014", "#8E1A40,#22040E", "#B58B2B,#3A2606"])
        a, b = gg.split(",")
        q = tw_ / 180
        th += (f'<div class="c1a" id="{i}_m{k}" style="left:{x}px;top:{y}px;width:{tw_}px;height:{th2}px;border-radius:{10 * q:.0f}px;overflow:hidden;opacity:0;'
               f'background:radial-gradient(90% 90% at 35% 35%,{a},{b});box-shadow:0 10px 24px rgba(0,0,0,.6);border:1px solid rgba(255,255,255,.18)">'
               f'<div style="position:absolute;left:{10 * q:.0f}px;top:{12 * q:.0f}px;width:{70 * q:.0f}px;height:{8 * q:.0f}px;border-radius:4px;background:rgba(255,255,255,.7)"></div>'
               f'<div style="position:absolute;left:{10 * q:.0f}px;top:{26 * q:.0f}px;width:{46 * q:.0f}px;height:{8 * q:.0f}px;border-radius:4px;background:rgba(255,255,255,.4)"></div>'
               f'<div style="position:absolute;right:{12 * q:.0f}px;bottom:{12 * q:.0f}px">{icon("play", int(26 * q), "rgba(255,255,255,.85)")}</div></div>')
    frame = (f'<div class="c1a" id="{i}_k" style="left:0;top:{g.y0}px;width:1080px;height:{g.h}px;overflow:hidden;transform-origin:50% 40%">'
             f'{face_video(K, t, dur, f"object-position:{pos};filter:contrast(1.06) saturate(.82) brightness(.93)")}'
             f'<div class="c1a" style="left:0;top:-{g.y0}px;width:1080px;height:1920px">{th}</div>'
             f'<div class="c1a c5h" style="left:0;right:0;top:{fy}px;text-align:center;font-size:{cfs}px;line-height:1">'
             f'<span id="{i}_v"{"" if num else " style=\"display:none\""}>0</span> <span id="{i}_r" style="opacity:0;display:inline-block">{esc(rest)}</span></div></div>')
    bw = 680 if band else 760
    bar = (f'<div class="c1a" id="{i}_ui" style="left:{540 - bw // 2}px;top:{ui_y}px;width:{bw}px;opacity:0">'
           f'<div style="height:8px;border-radius:4px;background:rgba(255,255,255,.25)"><div style="width:62%;height:8px;border-radius:4px;background:#fff"></div></div>'
           f'<div style="display:flex;align-items:center;gap:14px;margin-top:16px"><div style="width:40px;height:40px;border-radius:50%;background:linear-gradient(135deg,var(--ac2),var(--ac))"></div>'
           f'<div style="width:160px;height:10px;border-radius:5px;background:rgba(255,255,255,.7)"></div><div style="width:70px;height:28px;border-radius:14px;background:#fff"></div></div></div>')
    emit(K, i, t, dur, floor(g=g) + frame + bar, stage=False)
    for k in range(min(n, len(slots))):
        ft(K, f"#{i}_m{k}", t + .15 + k * .06, {"opacity": 0, "scale": .6, "filter": "blur(8px)"}, {"opacity": .92, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.8)"})
    try:
        to_ = float(str(p.get("to", num)).replace(",", "")) if (num or p.get("to")) else 0
    except ValueError:
        to_ = 0
    run = max(.4, min(.9, dur * .3))
    J(K, f'(function(){{var o={{v:0}};tl.to(o,{{v:{to_},duration:{run:.2f},ease:"power2.out",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=Math.round(o.v);}}}},{t + .1:.3f});}})();')
    ft(K, f"#{i}_r", t + run * .6, {"opacity": 0, "x": 40, "filter": "blur(12px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .3})
    ts = t + max(run + .4, dur * .55)
    if ts < t + dur - .3:
        to(K, f"#{i}_k", ts, {"scale": .62, "y": -50, "borderRadius": 22 if band else 34, "boxShadow": "0 40px 80px rgba(0,0,0,.8)", "duration": .5, "ease": "expo.inOut"})
        ft(K, f"#{i}_ui", ts + .35, {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0, "duration": .3})
        K.sfx(ts, "whoosh", .2)
    K.sfx(t, "pop", .2)
    return i


# ================================================================ transitions (band-limited in showcase, full frame by default)
def _tgeo(K):
    return (B0, BH) if showcase(K) else (0, 1920)


def t_pixel(K, T, in_sel=None, **_):
    i = K.uid("tp"); rnd = random.Random(int(T * 100)); bl = ""
    y0, h = _tgeo(K)
    band = h == BH
    nb = 34 if band else 64
    for k in range(nb):
        s = rnd.choice([24, 36, 48, 64]) if band else rnd.choice([36, 54, 72, 96])
        x = rnd.uniform(200, 880) if band else rnd.uniform(40, 1000)
        y = rnd.uniform(y0 + 40, y0 + h - 60)
        bl += f'<i id="{i}_b{k}" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{s}px;height:{s}px;background:{rnd.choice([K.th["ac"], K.th["ac2"], "#FF2B2B"])};opacity:0"></i>'
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .1:.3f}" data-duration=".3" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;mix-blend-mode:screen">{bl}</div>')
    for f in range(9):
        tf = T - .1 + f / 30
        for k in range(nb):
            if rnd.random() < .5:
                st(K, f"#{i}_b{k}", tf, {"opacity": rnd.choice([0, .6, .9]), "x": rnd.uniform(-40, 40)})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(10px) saturate(2)"}, {"filter": "blur(0px) saturate(1)", "duration": .25, "immediateRender": False})
    K.sfx(T - .06, "impact", .14); K.mark(T - .1); K.mark(T)


def t_redflash(K, T, **_):
    i = K.uid("tr")
    y0, h = _tgeo(K)
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .15:.3f}" data-duration=".45" data-track-index="{K.track()}" style="inset:0;z-index:90;pointer-events:none">'
                 f'<div id="{i}_b" style="position:absolute;left:-200px;right:-200px;top:{y0}px;height:{h}px;opacity:0;'
                 f'background:radial-gradient(70% {90 if h == BH else 60}% at 50% 100%,#fff 0%,var(--ac2,#FF9C9C) 25%,{K.th["ac"]} 55%,transparent 90%)"></div></div>')
    ft(K, f"#{i}_b", T - .15, {"opacity": 0, "scaleY": .4, "transformOrigin": "50% 100%"}, {"opacity": 1, "scaleY": 1.4, "duration": .15, "ease": "power2.in"})
    to(K, f"#{i}_b", T, {"opacity": 0, "duration": .3, "ease": "power2.out"})
    K.sfx(T - .15, "whoosh", .2); K.mark(T - .15); K.mark(T)


def t_bflash(K, T, **_):
    i = K.uid("tf")
    y0, h = _tgeo(K)
    K.els.append(f'<div id="{i}" class="clip" data-start="{T:.3f}" data-duration=".3" data-track-index="{K.track()}" style="left:0;right:0;top:{y0}px;height:{h}px;z-index:90;background:#fff;opacity:0"></div>')
    ft(K, f"#{i}", T, {"opacity": .85}, {"opacity": 0, "duration": .3, "ease": "power2.out"})
    K.sfx(T - .05, "whoosh", .16); K.mark(T)


TRANSITIONS = dict(C1.TRANSITIONS, pixel=t_pixel, redflash=t_redflash, glitch=t_pixel, blob=t_redflash, diag=t_redflash, flash=t_bflash)
DEVICES = {"floor_card": floor_card, "card_cloud": card_cloud, "pill_show": pill_show, "orbit_word": orbit_word, "hex_grid": hex_grid,
           "big_num": big_num, "app_dock": app_dock, "thumb_wall": thumb_wall}
OVER_ONLY = {"big_num", "app_dock"}
FULL_ONLY = {"floor_card", "card_cloud", "thumb_wall"}


def is_fullscreen(kind, params):
    return kind in DEVICES and (kind in FULL_ONLY or (kind not in OVER_ONLY and not params.get("over")))


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    return DEVICES[kind](K, t, dur, **p)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
