"""Red Map - faceless geopolitics-explainer look (library/style_pack/redmap/theme.py, built-in style pack), 2026-10-18.
Near-black satellite world, the aggressor lit deep red, the target lit blue, white condensed-caps place labels, red movement
routes with ship / plane icons, a "CHAPTER N:" lens card (red wedge sweeping over a dark map, bold italic serif caps title),
real documents with a yellow highlighter + red pen, archive TV frames with red lower thirds. No presenter.
Templates rm_<what>(ctx, t0, dur, ...). Maps: studio/geomap.py base + our own red / blue paint (lon wrap across the date line).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os

ID = "redmap"
HERE = os.path.dirname(os.path.abspath(__file__))
RED, RED_D, BLUE = "#E0281F", "#B3141B", "#2F6FD0"
W, H = 1920, 1080


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _fx():
    return '<i class="rmgr"></i><i class="rmvig"></i>'


def _out(ctx, eid, t_end, d=.25):
    ctx.js.append(f'tl.to("#{eid}",{{opacity:0,duration:{d}}},{t_end - d:.3f});')


def _in(ctx, eid, t0, d=.2):
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{d}}},{t0:.3f});')


def _hex(c):
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ MAPS
def _shift(meta, lon):
    while lon - meta["lon_c"] > 180:
        lon -= 360
    while lon - meta["lon_c"] < -180:
        lon += 360
    return lon


def pt(meta, lon, lat):
    from studio import geomap as G
    return G.xy(meta, _shift(meta, lon), lat)


def _mask(meta, name, w, h):
    from PIL import Image, ImageDraw
    from studio import geomap as G
    m = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(m)
    for ring in G._rings(G.country_geom(name)):
        mx = sum(p[0] for p in ring) / len(ring)
        sh = _shift(meta, mx) - mx
        pts = [G.xy(meta, p[0] + sh, p[1]) for p in ring]
        if max(abs(x) for x, _ in pts) > w * 6:
            continue
        d.polygon([(x * 2, y * 2) for x, y in pts], fill=255)
    return m.resize((w, h), Image.LANCZOS)


def rmap(key, center, span, lit=(), dim=0.5):
    """dark Blue Marble base (geomap) + our paint layer: each (country, hex colour) filled with the satellite texture
    shaded in that colour, white rim and a soft outer glow. Returns (base_jpg, paint_png, meta)."""
    from PIL import Image, ImageChops, ImageEnhance, ImageFilter
    from studio import geomap as G
    r = G.render("rm_" + key, [], center=tuple(center), span=span, dim=dim)
    meta = json.load(open(r["meta"]))
    sig = hashlib.md5(json.dumps(["v2", key, list(center), span, [list(x) for x in lit], dim]).encode()).hexdigest()[:10]
    out = os.path.join(G.CACHE, f"rm_{key}_{sig}_paint.png")
    if not os.path.exists(out):
        base = Image.open(r["base"]).convert("RGB"); w, h = base.size
        lum = ImageEnhance.Brightness(base).enhance(1 / dim).convert("L")
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for name, col in lit:
            m = _mask(meta, name, w, h)
            c = _hex(col)
            shade = lum.point(lambda v: int(min(255, 120 + v * 1.1)))
            fill = ImageChops.multiply(Image.new("RGB", (w, h), c), Image.merge("RGB", [shade] * 3))
            fill = ImageEnhance.Brightness(fill).enhance(1.3)
            glowm = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(16)), m).point(lambda v: int(v * .75))
            g = Image.new("RGBA", (w, h), c + (0,)); g.putalpha(glowm); lay = Image.alpha_composite(lay, g)
            L = fill.convert("RGBA"); L.putalpha(m); lay = Image.alpha_composite(lay, L)
            edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m.filter(ImageFilter.MinFilter(3)))
            rim = Image.new("RGBA", (w, h), (255, 255, 255, 0)); rim.putalpha(edge.point(lambda v: int(min(255, v * 1.1)))); lay = Image.alpha_composite(lay, rim)
        lay.save(out)
    return r["base"], out, meta


PLANE = ('<svg viewBox="0 0 40 40"><path d="M20 1 L23 13 L38 21 L38 25 L23 21 L22 31 L28 35 L28 38 L20 36 L12 38 L12 35 L18 31 L17 21 '
         'L2 25 L2 21 L17 13 Z"/></svg>')
SHIP = '<svg viewBox="0 0 70 24"><path d="M2 8 L58 8 L68 12 L58 16 L2 16 Z"/><rect x="40" y="4" width="8" height="5"/></svg>'


def _wedge_js(sel, R, a0, a1, at, d):
    """SVG sector (centre R,R radius R) from angle a0 sweeping to a1 degrees, drawn with an onUpdate on the timeline"""
    return (f'(function(){{const p=document.querySelector("{sel}");const o={{a:0.01}};const R={R};'
            f'function f(){{const s={a0}*Math.PI/180,e=({a0}+o.a)*Math.PI/180;const x0=R+R*Math.cos(s),y0=R+R*Math.sin(s),x1=R+R*Math.cos(e),y1=R+R*Math.sin(e);'
            f'p.setAttribute("d","M"+R+" "+R+" L"+x0+" "+y0+" A"+R+" "+R+" 0 "+(o.a>180?1:0)+" 1 "+x1+" "+y1+" Z");}}f();'
            f'tl.to(o,{{a:{a1 - a0},duration:{d},ease:"power3.out",onUpdate:f}},{at:.3f});}})();')


# ------------------------------------------------------------------ CHAPTER: lens with a red wedge over a dark map
def rm_chapter(ctx, t0, dur, num, lines, view, lit, words=(), num_at=.25, lens_r=430, inset=None, sweep=(-62, 96)):
    """dark sepia map (view = (center, span)) with countries lit; a radar lens magnifies the middle, a deep-red wedge sweeps
    in, contour rings + a rotating sweep line; "CHAPTER N:" in white caps then the title lines in bold italic serif caps
    (lines: [(text, at)], each lands on its word); words: [(text, at)] = a red date chip typed word by word."""
    base, paint, meta = rmap(f"ch{num}", view[0], view[1], lit)
    R = lens_r; lx, ly = W // 2, H // 2
    rings = "".join(f'<circle cx="{R}" cy="{R}" r="{R * k / 7:.0f}" class="ct"/>' for k in range(1, 7))
    ticks = "".join(f'<line x1="{R}" y1="6" x2="{R}" y2="{22 if k % 6 else 40}" transform="rotate({k * 5} {R} {R})" class="tk"/>' for k in range(72))
    tl_html = "".join(f'<div class="ln l{k}">{E(t)}</div>' for k, (t, _) in enumerate(lines))
    wd = "".join(f'<span class="w w{k}">{E(t)}</span> ' for k, (t, _) in enumerate(words))
    ins = ""
    if inset:
        ib, ip, im = rmap(inset["key"], inset["view"][0], inset["view"][1], inset["lit"])
        ix, iy = pt(im, *inset["pt"]); r2 = 150
        ins = (f'<div class="ins"><div class="iv" style="left:{r2 - ix}px;top:{r2 - iy}px"><img src="{ctx.media(ib)}"/><img src="{ctx.media(ip)}"/></div>'
               f'<i class="pin"></i><i class="ring"></i></div><b class="inl">{E(inset["label"])}</b>')
    eid = ctx.clip(
        f'<div class="rmch"><div class="mapw"><img class="b" src="{ctx.media(base)}"/><img class="l" src="{ctx.media(paint)}"/></div>'
        f'<div class="lens" style="left:{lx - R}px;top:{ly - R}px;width:{2 * R}px;height:{2 * R}px">'
        f'<div class="in" style="left:{R - lx}px;top:{R - ly}px"><img class="b" src="{ctx.media(base)}"/><img class="l" src="{ctx.media(paint)}"/></div>'
        f'<svg viewBox="0 0 {2 * R} {2 * R}"><path class="wedge"/>{rings}<line x1="0" y1="{R}" x2="{2 * R}" y2="{R}" class="ax"/>'
        f'<line x1="{R}" y1="0" x2="{R}" y2="{2 * R}" class="ax"/>{ticks}<line class="sw" x1="{R}" y1="{R}" x2="{R}" y2="8"/>'
        f'<circle cx="{R}" cy="{R}" r="{R - 3}" class="rim"/></svg></div>{ins}'
        f'<div class="txt"><div class="num">CHAPTER {E(num)}:</div>{tl_html}<div class="dt">{wd}</div></div>{_fx()}</div>', t0, dur, 12)
    s = f"#{eid}"
    js = (f'tl.fromTo("{s} .mapw,{s} .lens .in",{{scale:1.12}},{{scale:1.0,transformOrigin:"960px 540px",duration:{dur:.2f},ease:"power1.out"}},{t0:.3f});'
          f'tl.fromTo("{s} .mapw",{{opacity:0}},{{opacity:1,duration:.35}},{t0:.3f});'
          f'tl.fromTo("{s} .lens",{{opacity:0,scale:.82}},{{opacity:1,scale:1,duration:.6,ease:"power3.out"}},{t0 + .05:.3f});'
          f'tl.fromTo("{s} .l",{{opacity:.15}},{{opacity:1,duration:.8}},{t0 + .2:.3f});'
          + _wedge_js(f"{s} .wedge", R, sweep[0], sweep[0] + sweep[1] * 1.0, t0 + .15, .9)
          + f'tl.fromTo("{s} .wedge",{{rotation:0}},{{rotation:28,svgOrigin:"{R} {R}",duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("{s} .sw",{{rotation:0}},{{rotation:300,svgOrigin:"{R} {R}",duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("{s} .num",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4,ease:"power3.out"}},{t0 + num_at:.3f});')
    for k, (_, at) in enumerate(lines):
        js += f'tl.fromTo("{s} .l{k}",{{opacity:0,y:40,scale:1.08}},{{opacity:1,y:0,scale:1,duration:.45,ease:"power3.out"}},{t0 + at:.3f});'
    for k, (_, at) in enumerate(words):
        js += f'tl.fromTo("{s} .w{k}",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.18}},{t0 + at:.3f});'
    if words:
        js += f'tl.fromTo("{s} .dt",{{scaleX:0}},{{scaleX:1,duration:.3,ease:"power2.out"}},{t0 + words[0][1] - .1:.3f});'
    if inset:
        ia = t0 + inset.get("at", .8)
        js += (f'tl.fromTo("{s} .ins",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.45,ease:"back.out(1.7)"}},{ia:.3f});'
               f'tl.fromTo("{s} .inl",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.3}},{ia + .25:.3f});'
               f'tl.fromTo("{s} .ins .ring",{{scale:.3,opacity:1}},{{scale:2.2,opacity:0,duration:.9,repeat:{max(int((dur - inset.get("at", .8)) / .9), 1)},ease:"power1.out"}},{ia + .2:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur, .3)


rm_chapter.items_at = lambda tp, t0: [(x[0], t0 + float(x[1])) for k in ("lines", "words") for x in tp.get(k) or ()]   # (its
#   lines / date words land on their own "at": one after its shot's end holds it over the next shot - studio/tplsync.py late)


# ------------------------------------------------------------------ ATTACK MAP: wide route -> zoom -> planes on the target
def rm_attack(ctx, t0, dur, wide, close, route, origin, focus, target, launch, slam=None, focus_at=1.0, zoom_at=1.5, planes_at=2.0,
              route_label="", carrier_label="", n_planes=7, route_at=.25, route_dur=1.2):
    """wide = close = dict(key, view=(center, span), lit=[(country, colour)]). A red route draws across the wide map with a
    ship icon riding it (route: [(lon, lat)]); origin/focus = (lon, lat, LABEL); slam = (TEXT, at) hits big then parks as
    a corner chip; at zoom_at the camera dives into the close map; planes fly from launch (lon, lat) to target
    (lon, lat, LABEL) with red trails and a hit burst."""
    wb, wp, wm = rmap(wide["key"], wide["view"][0], wide["view"][1], wide["lit"])
    cb, cp, cm = rmap(close["key"], close["view"][0], close["view"][1], close["lit"])
    P = [pt(wm, lo, la) for lo, la in route]
    path = "M" + " L".join(f"{x},{y}" for x, y in P)
    ox, oy = pt(wm, origin[0], origin[1]); fx, fy = pt(wm, focus[0], focus[1])
    tx, ty = pt(cm, target[0], target[1]); lx, ly = pt(cm, launch[0], launch[1])
    fxa, fya = pt(wm, target[0], target[1])
    f = wide["view"][1] / close["view"][1]
    planes, trails, pjs = "", "", []
    for k in range(n_planes):
        sx = lx + (k - (n_planes - 1) / 2) * 70; sy = min(ly, -40) - (k % 3) * 60
        ex = tx + (k - (n_planes - 1) / 2) * 9; ey = ty - 6 + (k % 2) * 8
        rot = math.degrees(math.atan2(ex - sx, -(ey - sy)))
        planes += f'<div class="pl p{k}" style="left:0;top:0;opacity:0">{PLANE}</div>'
        trails += f'<line class="tr t{k}" x1="{sx:.0f}" y1="{sy:.0f}" x2="{ex:.0f}" y2="{ey:.0f}"/>'
        pjs.append((sx - 17, sy - 17, ex - 17, ey - 17, rot))
    carriers = "".join(f'<div class="cv" style="left:{lx - 150 + (k % 3) * 100 + (k // 3) * 40}px;top:{max(ly, 30) + (k // 3) * 34}px">{SHIP}</div>' for k in range(6))
    sl = f'<div class="slam">{E(slam[0])}</div>' if slam else ""
    eid = ctx.clip(
        f'<div class="rmat"><div class="wide"><img src="{ctx.media(wb)}"/><img class="lp" src="{ctx.media(wp)}"/>'
        f'<svg viewBox="0 0 {W} {H}"><path class="rt" d="{path}"/><path class="rt2" d="{path}"/><circle class="fr" cx="{fxa}" cy="{fya}" r="38"/>'
        f'<circle class="fr2" cx="{fxa}" cy="{fya}" r="38"/></svg>'
        f'<div class="lab big" style="left:{ox}px;top:{oy}px">{E(origin[2])}</div>'
        f'<div class="lab" style="left:{fx}px;top:{fy}px"><i></i>{E(focus[2])}</div>'
        f'<div class="rlab" style="left:{(P[len(P) // 2][0])}px;top:{P[len(P) // 2][1] - 64}px">{E(route_label)}</div>'
        f'<div class="ship" style="left:0;top:0">{SHIP}</div></div>'
        f'<div class="close"><img src="{ctx.media(cb)}"/><img class="lp" src="{ctx.media(cp)}"/>'
        f'<svg viewBox="0 0 {W} {H}">{trails}<circle class="bu b0" cx="{tx}" cy="{ty}" r="60"/><circle class="bu b1" cx="{tx}" cy="{ty}" r="60"/>'
        f'<line class="ld" x1="{tx}" y1="{ty}" x2="{tx + 150}" y2="{ty - 120}"/></svg>{carriers}'
        f'<div class="clab" style="left:{lx + 190}px;top:{max(ly, 30) + 6}px">{E(carrier_label)}</div>{planes}'
        f'<div class="tlab" style="left:{tx + 160}px;top:{ty - 170}px">{E(target[2])}</div></div>{sl}{_fx()}</div>', t0, dur, 12)
    s = f"#{eid}"
    # route length segments for the ship
    seg = [math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)]; tot = sum(seg)
    js = (f'tl.fromTo("{s} .wide",{{opacity:0,scale:1.06}},{{opacity:1,scale:1,transformOrigin:"{fxa}px {fya}px",duration:.5,ease:"power2.out"}},{t0:.3f});'
          f'tl.fromTo("{s} .wide .lp",{{opacity:0}},{{opacity:1,duration:.6}},{t0 + .1:.3f});'
          f'tl.fromTo("{s} .lab.big",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.35}},{t0 + .2:.3f});'
          f'(function(){{const p=document.querySelector("{s} .rt");const L=p.getTotalLength();'
          f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:{route_dur},ease:"none"}},{t0 + route_at:.3f});}})();'
          f'tl.fromTo("{s} .rt2",{{opacity:0}},{{opacity:1,duration:.3}},{t0 + route_at + route_dur:.3f});'
          f'tl.fromTo("{s} .rlab",{{opacity:0}},{{opacity:1,duration:.3}},{t0 + route_at + .3:.3f});'
          f'tl.set("{s} .ship",{{x:{P[0][0] - 22},y:{P[0][1] - 8},opacity:1}},{t0 + route_at:.3f});')
    a = t0 + route_at
    for i in range(len(P) - 1):
        d = route_dur * seg[i] / tot
        ang = math.degrees(math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]))
        js += (f'tl.set("{s} .ship",{{rotation:{ang:.1f}}},{a:.3f});'
               f'tl.to("{s} .ship",{{x:{P[i + 1][0] - 22},y:{P[i + 1][1] - 8},duration:{d:.3f},ease:"none"}},{a:.3f});')
        a += d
    fa = t0 + focus_at
    js += (f'tl.fromTo("{s} .lab:not(.big)",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.3}},{fa:.3f});'
           f'tl.fromTo("{s} .fr",{{scale:3,opacity:0}},{{scale:1,opacity:1,transformOrigin:"50% 50%",duration:.35,ease:"power3.in"}},{fa:.3f});'
           f'tl.fromTo("{s} .fr2",{{scale:1,opacity:.9}},{{scale:2.6,opacity:0,transformOrigin:"50% 50%",duration:.8,repeat:2,ease:"power1.out"}},{fa + .3:.3f});')
    if slam:
        sa = t0 + slam[1]
        js += (f'tl.fromTo("{s} .slam",{{scale:2.6,opacity:0}},{{scale:1,opacity:1,duration:.22,ease:"power4.in"}},{sa:.3f});'
               f'tl.fromTo("{s} .rmat",{{x:0}},{{x:14,duration:.04,repeat:5,yoyo:true}},{sa + .22:.3f});'
               f'tl.to("{s} .slam",{{scale:.32,x:-700,y:-380,duration:.45,ease:"power3.inOut"}},{sa + .7:.3f});')
    za = t0 + zoom_at; zd = .7
    js += (f'tl.to("{s} .wide",{{scale:{f:.3f},x:{tx - fxa},y:{ty - fya},transformOrigin:"{fxa}px {fya}px",duration:{zd},ease:"power2.in"}},{za:.3f});'
           f'tl.fromTo("{s} .close",{{opacity:0,scale:{1 / f:.4f},x:{fxa - tx},y:{fya - ty}}},{{opacity:1,scale:1,x:0,y:0,transformOrigin:"{tx}px {ty}px",duration:{zd},ease:"power2.in"}},{za:.3f});'
           f'tl.to("{s} .close",{{scale:1.06,duration:{max(dur - zoom_at - zd, .3):.2f},ease:"none"}},{za + zd:.3f});'
           f'tl.fromTo("{s} .cv",{{opacity:0,y:-10}},{{opacity:1,y:0,stagger:.04,duration:.25}},{za + zd - .1:.3f});'
           f'tl.fromTo("{s} .clab",{{opacity:0}},{{opacity:1,duration:.3}},{za + zd:.3f});')
    pa = t0 + planes_at; fl = 1.0
    for k in range(n_planes):
        st = pa + k * .06
        js += (f'tl.fromTo("{s} .t{k}",{{strokeDasharray:1400,strokeDashoffset:1400}},{{strokeDashoffset:0,duration:{fl},ease:"power1.in"}},{st:.3f});')
    for k, (sx, sy, ex, ey, rot) in enumerate(pjs):
        st = pa + k * .06
        js += (f'tl.set("{s} .p{k}",{{x:{sx:.0f},y:{sy:.0f},rotation:{rot:.1f}}},{t0:.3f});'
               f'tl.fromTo("{s} .p{k}",{{x:{sx:.0f},y:{sy:.0f},opacity:1}},{{x:{ex:.0f},y:{ey:.0f},duration:{fl},ease:"power1.in"}},{st:.3f});'
               f'tl.to("{s} .p{k}",{{opacity:0,scale:.4,duration:.2}},{st + fl:.3f});')
    ba = pa + fl
    js += (f'tl.fromTo("{s} .bu",{{scale:.2,opacity:1}},{{scale:2.4,opacity:0,transformOrigin:"50% 50%",duration:.7,stagger:.18,ease:"power2.out"}},{ba:.3f});'
           f'tl.fromTo("{s} .ld",{{strokeDasharray:200,strokeDashoffset:200}},{{strokeDashoffset:0,duration:.3}},{ba - .5:.3f});'
           f'tl.fromTo("{s} .tlab",{{opacity:0,x:-24}},{{opacity:1,x:0,duration:.3,ease:"power3.out"}},{ba - .3:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ ARCHIVE TV FRAME + red lower third
def rm_archive(ctx, t0, dur, img, name, sub, name_at=.5, tag="ARCHIVE · 1941", kicker="", kicker_at=.1, pos="50% 35%",
               card=None, tally=None, push=(1.06, 1.16)):
    """an archive photo as a broadcast frame: greyscale, grain, scanlines, slow push, a REC-style corner tag, a kicker chip,
    and a red lower third (name / sub) sliding in on name_at. card = dict(img, src_w, crop_h, hl=(x0, y0, x1, y1) in source
    px, at) slides a document strip in with a highlighter sweep; tally = [(label, value, at)] = counting vote boxes."""
    cardh = ""
    if card:
        k = 820 / card["src_w"]; x0, y0, x1, y1 = card["hl"]
        cardh = (f'<div class="card" style="height:{card["crop_h"] * k:.0f}px"><img src="{ctx.media(card["img"])}"/>'
                 f'<i class="hl" style="left:{x0 * k - 6:.0f}px;top:{y0 * k - 4:.0f}px;width:{(x1 - x0) * k + 12:.0f}px;height:{(y1 - y0) * k + 8:.0f}px"></i></div>')
    tal = ""
    if tally:
        tal = '<div class="tally">' + "".join(f'<div class="tb t{k}"><span>{E(lb)}</span><b data-v="{v}">0</b><em>{E(rest)}</em></div>'
                                              for k, (lb, v, rest, _) in enumerate(tally)) + '</div>'
    eid = ctx.clip(f'<div class="rmar"><img class="bgb" src="{ctx.media(img)}" style="object-position:{pos}"/>'
                   f'<img class="ph" src="{ctx.media(img)}" style="object-position:{pos}"/><i class="scan"></i>{_fx()}'
                   f'<div class="tag"><i></i>{E(tag)}</div>' + (f'<div class="kick">{E(kicker)}</div>' if kicker else "")
                   + f'{cardh}{tal}<div class="lt"><div class="bar"><b>{E(name)}</b></div><div class="sub">{E(sub)}</div></div></div>', t0, dur, 12)
    s = f"#{eid}"
    js = (f'tl.fromTo("{s} .ph",{{scale:{push[0]}}},{{scale:{push[1]},duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("{s} .rmar",{{opacity:0}},{{opacity:1,duration:.25}},{t0:.3f});'
          f'tl.fromTo("{s} .tag",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.3}},{t0 + .15:.3f});'
          f'tl.fromTo("{s} .tag i",{{opacity:1}},{{opacity:.15,duration:.4,repeat:{int(dur / .4)},yoyo:true}},{t0:.3f});')
    if kicker:
        js += f'tl.fromTo("{s} .kick",{{opacity:0,y:-20}},{{opacity:1,y:0,duration:.35,ease:"power3.out"}},{t0 + kicker_at:.3f});'
    na = t0 + name_at
    js += (f'tl.fromTo("{s} .lt .bar",{{scaleX:0}},{{scaleX:1,duration:.35,ease:"power3.out"}},{na:.3f});'
           f'tl.fromTo("{s} .lt b",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.35}},{na + .15:.3f});'
           f'tl.fromTo("{s} .lt .sub",{{opacity:0,y:-16}},{{opacity:1,y:0,duration:.3}},{na + .3:.3f});')
    if card:
        ca = t0 + card["at"]
        js += (f'tl.fromTo("{s} .card",{{x:760,rotation:9,opacity:0}},{{x:0,rotation:3,opacity:1,duration:.55,ease:"power3.out"}},{ca:.3f});'
               f'tl.to("{s} .card",{{rotation:1.5,y:-14,duration:{max(dur - card["at"] - .55, .3):.2f},ease:"none"}},{ca + .55:.3f});'
               f'tl.fromTo("{s} .card .hl",{{scaleX:0}},{{scaleX:1,duration:.5,ease:"power1.inOut"}},{ca + .45:.3f});')
    for k, (_, v, _r, at) in enumerate(tally or []):
        a = t0 + at
        js += (f'tl.fromTo("{s} .t{k}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.3,ease:"power3.out"}},{a:.3f});'
               f'(function(){{const e=document.querySelector("{s} .t{k} b");const o={{v:0}};tl.to(o,{{v:{int(v)},duration:.5,ease:"power2.out",'
               f'onUpdate:function(){{e.textContent=Math.round(o.v);}}}},{a:.3f});}})();')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ DOCUMENT: real page, camera moves, highlighter + red pen
def rm_document(ctx, t0, dur, img, size, cams, marks, tag="", slam=None, tilt=-2.0):
    """the real document (size = source px) held at a slight tilt on a dark desk; the camera moves through cams
    [(at, cx, cy, zoom)] (source px centred on screen); marks: {"kind": "hl", "x0", "y0", "y1", "steps": [(x_end, at)]}
    yellow highlighter growing word by word; {"kind": "strike", "x0", "x1", "y", "at"} red pen line; {"kind": "ring",
    "box": (x0, y0, x1, y1), "at"} red pen ellipse. slam = (TEXT, at) a huge red word lands and the page darkens."""
    w, h = size
    mk = ""
    for k, m in enumerate(marks):
        if m["kind"] == "hl":
            ww = m["steps"][-1][0] - m["x0"]
            mk += f'<i class="hl m{k}" style="left:{m["x0"]}px;top:{m["y0"]}px;width:{ww}px;height:{m["y1"] - m["y0"]}px"></i>'
        elif m["kind"] == "strike":
            mk += f'<i class="sk m{k}" style="left:{m["x0"]}px;top:{m["y"]}px;width:{m["x1"] - m["x0"]}px"></i>'
        elif m["kind"] == "ring":
            x0, y0, x1, y1 = m["box"]
            mk += (f'<svg class="rg m{k}" style="left:{x0}px;top:{y0}px;width:{x1 - x0}px;height:{y1 - y0}px" viewBox="0 0 100 100" preserveAspectRatio="none">'
                   f'<path pathLength="1" d="M60 4 C88 4 98 30 97 52 C96 80 70 97 46 96 C18 95 3 74 3 50 C3 24 24 3 56 6 C72 8 84 14 90 22"/></svg>')
    eid = ctx.clip(f'<div class="rmdoc"><i class="desk"></i><div class="tiltw" style="transform:rotate({tilt}deg)">'
                   f'<div class="pg" style="width:{w}px;height:{h}px"><img src="{ctx.media(img)}"/>{mk}</div></div>'
                   + (f'<div class="dtag">{E(tag)}</div>' if tag else "") + (f'<div class="slam">{E(slam[0])}</div>' if slam else "")
                   + f'{_fx()}</div>', t0, dur, 12)
    s = f"#{eid}"
    c0 = cams[0]
    xy = lambda c: (W / 2 - c[1] * c[3], H / 2 - c[2] * c[3])
    x, y = xy(c0)
    js = (f'tl.set("{s} .pg",{{transformOrigin:"0 0"}},{t0:.3f});'
          f'tl.fromTo("{s} .pg",{{x:{x:.0f},y:{y + 80:.0f},scale:{c0[3]},opacity:0}},{{x:{x:.0f},y:{y:.0f},opacity:1,duration:.45,ease:"power3.out"}},{t0:.3f});'
          f'tl.fromTo("{s} .tiltw",{{rotation:{tilt - 1.5}}},{{rotation:{tilt + 1},duration:{dur:.2f},ease:"sine.inOut"}},{t0:.3f});')
    if tag:
        js += f'tl.fromTo("{s} .dtag",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.35}},{t0 + .2:.3f});'
    for a, b in zip(cams, cams[1:]):
        x, y = xy(b)
        js += f'tl.to("{s} .pg",{{x:{x:.0f},y:{y:.0f},scale:{b[3]},duration:{max(b[0] - a[0], .2):.2f},ease:"{b[4] if len(b) > 4 else "power2.inOut"}"}},{t0 + a[0]:.3f});'
    for k, m in enumerate(marks):
        if m["kind"] == "hl":
            ww = m["steps"][-1][0] - m["x0"]
            js += f'tl.set("{s} .m{k}",{{scaleX:0,transformOrigin:"0 50%"}},{t0:.3f});'
            prev = None
            for xe, at in m["steps"]:
                d = .22 if prev is None else max(min(at - prev, .3), .12)
                js += f'tl.to("{s} .m{k}",{{scaleX:{(xe - m["x0"]) / ww:.4f},duration:{d:.2f},ease:"power1.out"}},{t0 + at:.3f});'
                prev = at
        elif m["kind"] == "strike":
            js += f'tl.fromTo("{s} .m{k}",{{scaleX:0}},{{scaleX:1,transformOrigin:"0 50%",duration:.35,ease:"power2.inOut"}},{t0 + m["at"]:.3f});'
        elif m["kind"] == "ring":
            js += (f''
                   f'tl.to("{s} .m{k} path",{{strokeDashoffset:0,duration:.4,ease:"power1.inOut"}},{t0 + m["at"]:.3f});')
    if slam:
        sa = t0 + slam[1]
        js += (f'tl.to("{s} .tiltw",{{opacity:.35,duration:.25}},{sa:.3f});'
               f'tl.fromTo("{s} .slam",{{scale:2.8,opacity:0}},{{scale:1,opacity:1,duration:.24,ease:"power4.in"}},{sa:.3f});'
               f'tl.fromTo("{s} .rmdoc",{{x:0}},{{x:16,duration:.045,repeat:7,yoyo:true}},{sa + .24:.3f});'
               f'tl.to("{s} .slam",{{scale:1.07,duration:{max(dur - slam[1] - .5, .3):.2f},ease:"none"}},{sa + .24:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ TARGETS: aerial photo, rings, red X, losses panel + counter
def rm_targets(ctx, t0, dur, img, size, targets, rings_at, x_at, names, count, count_label, count_at, kicker="", list_at=None):
    """aerial photo (size = source px, shown cover-width) with a slow push; red target rings + white condensed labels lock
    onto each target (targets: [(src_x, src_y, LABEL)]), red X's on x_at; a losses panel ticks every name (names) with a
    red strike and the big counter runs 0 -> count with count_label."""
    w, h = size; k = W / w; dh = h * k; top = (H - dh) / 2
    tg = ""
    for i, (sx, sy, lb) in enumerate(targets):
        x, y = sx * k, sy * k + top
        tg += (f'<div class="tg g{i}" style="left:{x:.0f}px;top:{y:.0f}px"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="50" class="c"/>'
               f'<line x1="60" y1="0" x2="60" y2="22" class="c"/><line x1="60" y1="98" x2="60" y2="120" class="c"/><line x1="0" y1="60" x2="22" y2="60" class="c"/>'
               f'<line x1="98" y1="60" x2="120" y2="60" class="c"/><path class="x" d="M38 38 L82 82 M82 38 L38 82"/></svg><b>{E(lb)}</b></div>')
    li = "".join(f'<div class="nm n{i}"><span>{E(n)}</span><i></i></div>' for i, n in enumerate(names))
    eid = ctx.clip(f'<div class="rmtg"><div class="cam"><img class="ph" style="top:{top:.0f}px;height:{dh:.0f}px" src="{ctx.media(img)}"/>{tg}</div>'
                   f'<i class="shade"></i>{_fx()}' + (f'<div class="kick">{E(kicker)}</div>' if kicker else "")
                   + f'<div class="rmpn"><div class="ph4"><b>{len(names)}</b><span>BATTLESHIPS<br/>SUNK</span></div>{li}</div>'
                   f'<div class="cnt"><b>0</b><span>{E(count_label)}</span></div></div>', t0, dur, 12)
    s = f"#{eid}"
    js = (f'tl.fromTo("{s} .cam",{{scale:1.0}},{{scale:1.12,transformOrigin:"55% 45%",duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("{s} .rmtg",{{opacity:0}},{{opacity:1,duration:.25}},{t0:.3f});')
    if kicker:
        js += f'tl.fromTo("{s} .kick",{{opacity:0,y:-20}},{{opacity:1,y:0,duration:.35}},{t0 + .1:.3f});'
    for i in range(len(targets)):
        a = t0 + rings_at + i * .14
        js += (f'tl.fromTo("{s} .g{i} svg",{{scale:2.5,opacity:0,rotation:-90}},{{scale:1,opacity:1,rotation:0,duration:.35,ease:"power3.out"}},{a:.3f});'
               f'tl.fromTo("{s} .g{i} b",{{opacity:0,x:-14}},{{opacity:1,x:0,duration:.25}},{a + .2:.3f});'
               f'tl.set("{s} .g{i} .x",{{strokeDasharray:70,strokeDashoffset:70}},{t0:.3f});'
               f'tl.to("{s} .g{i} .x",{{strokeDashoffset:0,duration:.25}},{t0 + x_at + i * .1:.3f});'
               f'tl.to("{s} .g{i} b",{{backgroundColor:"{RED}",duration:.15}},{t0 + x_at + i * .1:.3f});')
    la = t0 + (list_at if list_at is not None else x_at)
    js += f'tl.fromTo("{s} .rmpn",{{opacity:0,x:-60}},{{opacity:1,x:0,duration:.4,ease:"power3.out"}},{la - .3:.3f});'
    for i in range(len(names)):
        js += (f'tl.fromTo("{s} .n{i}",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.2}},{la + i * .1:.3f});'
               f'tl.fromTo("{s} .n{i} i",{{scaleX:0}},{{scaleX:1,transformOrigin:"0 50%",duration:.2}},{la + .25 + i * .1:.3f});')
    ca = t0 + count_at
    js += (f'tl.to("{s} .rmpn",{{opacity:.0,y:-30,duration:.3}},{ca - .2:.3f});'
           f'tl.to("{s} .shade",{{opacity:.75,duration:.35}},{ca - .2:.3f});'
           f'tl.fromTo("{s} .cnt",{{opacity:0,scale:1.4}},{{opacity:1,scale:1,duration:.3,ease:"power3.out"}},{ca - .1:.3f});'
           f'(function(){{const e=document.querySelector("{s} .cnt b");const o={{v:0}};tl.to(o,{{v:{int(count)},duration:.9,ease:"power2.out",'
           f'onUpdate:function(){{e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{ca:.3f});}})();')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


TEMPLATES = [rm_chapter, rm_attack, rm_archive, rm_document, rm_targets]

CSS = r"""
.rmgr{position:absolute;inset:-50%;opacity:.07;pointer-events:none;background-image:radial-gradient(#fff 1px,transparent 1.3px);background-size:4px 4px;animation:rmg .3s steps(3) infinite;z-index:8}
@keyframes rmg{0%{transform:translate(0,0)}50%{transform:translate(-6px,3px)}100%{transform:translate(4px,-5px)}}
.rmvig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 48%,transparent 50%,rgba(0,0,0,.72));z-index:8}
.rmch,.rmat,.rmar,.rmdoc,.rmtg{position:absolute;inset:0;background:#050608;overflow:hidden}
.rmch .mapw,.rmch .in{position:absolute;left:0;top:0;width:1920px;height:1080px}
.rmch .mapw img,.rmch .in img{position:absolute;inset:0;width:1920px;height:1080px}
.rmch .mapw .b{filter:sepia(.5) brightness(1.15) contrast(1.1)}
.rmch .mapw .l{opacity:.7}
.rmch .lens{position:absolute;border-radius:50%;overflow:hidden;box-shadow:0 0 0 3px rgba(255,255,255,.25),0 30px 120px rgba(0,0,0,.85);z-index:2}
.rmch .in .b{filter:sepia(.35) brightness(1.55) contrast(1.15)}
.rmch .lens svg{position:absolute;inset:0;width:100%;height:100%}
.rmch .wedge{fill:rgba(179,20,27,.74)}
.rmch .ct{fill:none;stroke:rgba(255,235,220,.22);stroke-width:1.5}.rmch .ax{stroke:rgba(255,235,220,.25);stroke-width:1.5}
.rmch .tk{stroke:rgba(255,240,230,.55);stroke-width:2}.rmch .rim{fill:none;stroke:rgba(255,240,230,.8);stroke-width:4}
.rmch .sw{stroke:rgba(255,90,80,.9);stroke-width:3}
.rmch .txt{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center;z-index:5}
.rmch .num{font-family:'Oswald';font-weight:700;font-size:64px;letter-spacing:.06em;color:#fff;text-shadow:0 4px 30px rgba(0,0,0,.9)}
.rmch .ln{font-family:'DMSerif';font-style:italic;font-weight:700;font-size:132px;line-height:1.0;color:#fff;letter-spacing:.02em;text-transform:uppercase;
 -webkit-text-stroke:2px #fff;text-shadow:0 6px 0 rgba(0,0,0,.55),0 10px 60px rgba(0,0,0,.9)}
.rmch .dt{display:inline-block;margin-top:26px;background:linear-gradient(90deg,#B3141B,#E0281F);padding:8px 26px;font-family:'Oswald';font-weight:700;font-size:44px;letter-spacing:.14em;color:#fff}
.rmch .w{display:inline-block}
.rmch .ins{position:absolute;right:120px;bottom:90px;width:300px;height:300px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 3px rgba(255,255,255,.7),0 20px 60px rgba(0,0,0,.8);z-index:4}
.rmch .ins .iv{position:absolute;width:1920px;height:1080px}.rmch .ins .iv img{position:absolute;inset:0;width:1920px;height:1080px}
.rmch .ins .pin{position:absolute;left:142px;top:142px;width:16px;height:16px;border-radius:50%;background:#E0281F;box-shadow:0 0 18px #E0281F}
.rmch .ins .ring{position:absolute;left:120px;top:120px;width:60px;height:60px;border-radius:50%;border:4px solid #E0281F}
.rmch .inl{position:absolute;right:120px;bottom:400px;width:300px;text-align:center;font-family:'BarlowC';font-weight:700;font-size:38px;letter-spacing:.14em;color:#fff;text-shadow:0 3px 16px #000;z-index:4}
.rmat .wide,.rmat .close{position:absolute;left:0;top:0;width:1920px;height:1080px}
.rmat .wide img,.rmat .close img{position:absolute;inset:0;width:1920px;height:1080px}
.rmat .wide>img:first-child,.rmat .close>img:first-child{filter:brightness(1.75) contrast(1.12) saturate(1.1)}
.rmat svg{position:absolute;inset:0;width:1920px;height:1080px;overflow:visible}
.rmat .rt{fill:none;stroke:#E0281F;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}
.rmat .rt2{fill:none;stroke:#fff;stroke-width:2;stroke-dasharray:10 14;opacity:0}
.rmat .fr,.rmat .fr2{fill:none;stroke:#fff;stroke-width:4}.rmat .fr2{stroke:#2F6FD0}
.rmat .lab{position:absolute;transform:translate(-50%,-50%);font-family:'BarlowC';font-weight:700;font-size:46px;letter-spacing:.14em;color:#fff;white-space:nowrap;text-shadow:0 3px 18px #000}
.rmat .lab.big{font-size:88px;letter-spacing:.08em;text-shadow:0 4px 30px rgba(0,0,0,.95)}
.rmat .lab:not(.big){transform:translate(70px,-50%)}
.rmat .rlab{position:absolute;transform:translate(-50%,0);font-family:'BarlowC';font-weight:700;font-size:30px;letter-spacing:.2em;color:#ffb4ad;white-space:nowrap;text-shadow:0 2px 12px #000}
.rmat .ship{position:absolute;width:44px;height:16px;opacity:0;transform-origin:22px 8px}
.rmat .ship svg,.rmat .cv svg{width:100%;height:100%;fill:#fff;filter:drop-shadow(0 0 6px #E0281F)}
.rmat .cv{position:absolute;width:92px;height:32px;transform:rotate(90deg)}
.rmat .clab{position:absolute;font-family:'BarlowC';font-weight:700;font-size:32px;letter-spacing:.16em;color:#fff;background:rgba(179,20,27,.9);padding:4px 14px;white-space:nowrap}
.rmat .pl{position:absolute;width:34px;height:34px;transform-origin:17px 17px}
.rmat .pl svg{width:100%;height:100%;fill:#fff;filter:drop-shadow(0 0 5px rgba(224,40,31,.9))}
.rmat .tr{stroke:#E0281F;stroke-width:3;opacity:.85}
.rmat .bu{fill:none;stroke:#E0281F;stroke-width:8;opacity:0}
.rmat .ld{stroke:#fff;stroke-width:3}
.rmat .tlab{position:absolute;font-family:'BarlowC';font-weight:700;font-size:64px;letter-spacing:.1em;color:#fff;white-space:nowrap;text-shadow:0 4px 24px #000;border-bottom:6px solid #E0281F;line-height:1.05}
.rmat .slam{position:absolute;left:0;right:0;top:300px;text-align:center;font-family:'Anton';font-size:300px;line-height:1;color:#E0281F;letter-spacing:.03em;
 text-shadow:0 0 50px rgba(224,40,31,.55),0 14px 0 rgba(0,0,0,.6);z-index:6;opacity:0}
.rmar .bgb{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) blur(18px) brightness(.4)}
.rmar .ph{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.2) brightness(.95) sepia(.12)}
.rmar .scan{position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(0,0,0,.18) 0 2px,transparent 2px 5px);z-index:7;pointer-events:none}
.rmar .tag{position:absolute;left:70px;top:60px;display:flex;align-items:center;gap:14px;font-family:'BarlowC';font-weight:700;font-size:32px;letter-spacing:.2em;color:#fff;
 background:rgba(0,0,0,.55);padding:8px 18px;z-index:9}
.rmar .tag i{width:16px;height:16px;border-radius:50%;background:#E0281F}
.rmar .kick{position:absolute;right:70px;top:60px;font-family:'Oswald';font-weight:700;font-size:42px;letter-spacing:.1em;color:#fff;background:#E0281F;padding:6px 20px;z-index:9}
.rmar .lt{position:absolute;left:90px;bottom:110px;z-index:9}
.rmar .lt .bar{display:inline-block;background:linear-gradient(90deg,#B3141B,#E0281F);padding:14px 34px 10px;transform-origin:0 50%;box-shadow:0 10px 40px rgba(0,0,0,.6)}
.rmar .lt b{display:block;font-family:'Oswald';font-weight:700;font-size:62px;line-height:1.05;letter-spacing:.03em;color:#fff;text-transform:uppercase}
.rmar .lt .sub{display:block;width:max-content;margin-top:0;background:#0b0c10;padding:8px 34px;font-family:'BarlowC';font-weight:700;font-size:34px;letter-spacing:.14em;color:#fff;border-bottom:4px solid #E0281F}
.rmar .card{position:absolute;right:80px;top:170px;width:820px;overflow:hidden;background:#f2f0ea;box-shadow:0 30px 80px rgba(0,0,0,.8);z-index:9}
.rmar .card img{display:block;width:820px}
.rmar .card .hl{position:absolute;background:rgba(255,226,0,.55);transform-origin:0 50%}
.rmar .tally{position:absolute;right:90px;top:200px;display:flex;flex-direction:column;gap:22px;z-index:9}
.rmar .tb{background:rgba(8,9,12,.86);border-left:10px solid #E0281F;padding:14px 30px;min-width:430px}
.rmar .tb span{display:block;font-family:'BarlowC';font-weight:700;font-size:32px;letter-spacing:.2em;color:#cfd3da}
.rmar .tb b{font-family:'Anton';font-weight:400;font-size:120px;line-height:1;color:#fff}
.rmar .tb em{font-style:normal;font-family:'Anton';font-size:120px;line-height:1;color:#E0281F;margin-left:10px}
.rmdoc .desk{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#1b1d24,#050608 75%)}
.rmdoc .tiltw{position:absolute;inset:0;transform-origin:50% 50%}
.rmdoc .pg{position:absolute;left:0;top:0;background:#f4f1ea;box-shadow:0 40px 140px rgba(0,0,0,.9)}
.rmdoc .pg img{display:block;width:100%;height:100%;filter:sepia(.18) contrast(1.08)}
.rmdoc .hl{position:absolute;background:rgba(255,224,0,.5);border-radius:6px}
.rmdoc .sk{position:absolute;height:9px;margin-top:-4px;background:#E0281F;border-radius:5px;box-shadow:0 0 0 1px rgba(150,0,0,.4)}
.rmdoc .rg{position:absolute;overflow:visible}.rmdoc .rg path{fill:none;stroke:#E0281F;stroke-width:3;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1}
.rmdoc .dtag{position:absolute;left:70px;top:60px;font-family:'BarlowC';font-weight:700;font-size:34px;letter-spacing:.2em;color:#fff;background:#E0281F;padding:8px 20px;z-index:9}
.rmdoc .slam{position:absolute;left:0;right:0;top:330px;text-align:center;font-family:'Anton';font-size:330px;line-height:1;color:#E0281F;letter-spacing:.04em;
 text-shadow:0 0 70px rgba(224,40,31,.5),0 16px 0 rgba(0,0,0,.65);opacity:0;z-index:9}
.rmtg .cam{position:absolute;inset:0}
.rmtg .ph{position:absolute;left:0;width:1920px;filter:contrast(1.15) brightness(1.05)}
.rmtg .shade{position:absolute;inset:0;background:#000;opacity:0;z-index:3}
.rmtg .tg{position:absolute;width:0;height:0;z-index:2}
.rmtg .tg svg{position:absolute;left:-60px;top:-60px;width:120px;height:120px;overflow:visible}
.rmtg .tg .c{fill:none;stroke:#E0281F;stroke-width:5}.rmtg .tg .x{fill:none;stroke:#E0281F;stroke-width:11;stroke-linecap:round}
.rmtg .tg b{position:absolute;left:66px;top:-70px;white-space:nowrap;font-family:'BarlowC';font-weight:700;font-size:36px;letter-spacing:.12em;color:#fff;background:rgba(0,0,0,.7);padding:4px 12px}
.rmtg .kick{position:absolute;left:70px;top:60px;font-family:'BarlowC';font-weight:700;font-size:34px;letter-spacing:.2em;color:#fff;background:rgba(0,0,0,.6);border-left:8px solid #E0281F;padding:8px 20px;z-index:9}
.rmtg .rmpn{position:absolute;right:70px;bottom:70px;width:520px;background:rgba(6,7,10,.86);padding:26px 30px;z-index:9;border-top:8px solid #E0281F}
.rmtg .ph4{display:flex;align-items:center;gap:20px;margin-bottom:12px}
.rmtg .ph4 b{font-family:'Anton';font-weight:400;font-size:130px;line-height:1;color:#E0281F}
.rmtg .ph4 span{font-family:'Oswald';font-weight:700;font-size:40px;line-height:1.05;letter-spacing:.06em;color:#fff}
.rmtg .nm{position:relative;display:block;width:max-content;font-family:'BarlowC';font-weight:700;font-size:40px;letter-spacing:.14em;color:#fff;margin:6px 0}
.rmtg .nm i{position:absolute;left:-6px;right:-6px;top:52%;height:6px;background:#E0281F}
.rmtg .cnt{position:absolute;left:0;right:0;top:330px;text-align:center;z-index:9;opacity:0}
.rmtg .cnt b{display:block;font-family:'Anton';font-weight:400;font-size:300px;line-height:1;color:#fff;text-shadow:0 10px 60px rgba(0,0,0,.8)}
.rmtg .cnt span{display:inline-block;margin-top:14px;font-family:'Oswald';font-weight:700;font-size:72px;letter-spacing:.2em;color:#fff;background:linear-gradient(90deg,#B3141B,#E0281F);padding:4px 30px}
"""

THEME = {"accent": RED, "hl_h": "100%",
         "faces": [("DMSerif", "DMSerifDisplay-Regular.ttf", "400"), ("BarlowC", "BarlowCondensed-Bold.ttf", "700"),
                   ("Anton", "Anton-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")],
         "css": CSS}

STYLE = {
    "name": "Red Map",
    "niche": "History / geopolitics explainers (faceless)",
    "tagline": "Geopolitics-explainer look: dark satellite maps, aggressor lit red, target lit blue, chapter lenses, highlighted documents.",
    "description": "A faceless geopolitics explainer: near-black satellite maps where the aggressor glows deep red and the target "
                   "blue, red routes with ship and plane icons that dive from the ocean view down onto the target, CHAPTER cards "
                   "with a red wedge sweeping a radar lens and bold italic serif titles, real documents with a yellow highlighter "
                   "and red pen, archive TV frames with red lower thirds, aerial photos with target rings and a counted toll.",
    "templates": ["Chapter lens", "Attack map + dive", "Archive frame + lower third", "Highlighted document", "Targets + toll"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "3-6",
    "planner": """STYLE: RED MAP (faceless geopolitics / history explainer)
- rm_chapter(num, lines, view, lit, words): every new act; lens + red wedge, title lines land on their words.
- rm_attack(wide, close, route, origin, focus, target, launch, slam): who moved where; red aggressor, blue target, dive + planes.
- rm_archive(img, name, sub, name_at, card / tally): archive photo of the person or event named, red lower third.
- rm_document(img, size, cams, marks, slam): the real document, highlighter on the quoted words, red pen on corrections.
- rm_targets(img, size, targets, names, count): aerial / photo evidence with target rings, X marks and the counted toll.
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    rm_chapter(ctx, 0, 3.0, "1", [("THE ATTACK", .6)], ((138, 36), 46), [("Japan", RED_D)], words=[("DECEMBER 7, 1941", 1.2)])
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 3.0))
