"""War Tech - our own military-tech explainer look (library/style_pack/wartech/theme.py, built-in style pack), 2026-10-18.
A deep-navy 3D stage (radial #0E2A55 -> #050B17), soft blue light from above, a glossy reflective floor: hardware stands on it
as clean photo cut-outs (reflection + contact shadow + slow turntable drift) or drawn side profiles. Thin glowing timeline ruler
with a dot and a big year, bold white caps headlines with ONE red word (#E5383B), small spaced-caps labels, dashed stat bars with
"~" numbers, fleet grids that turn red, octagon flag badges, a dark relief map with red dashed routes, tilted document cards with
a red highlight, a person card. Look recreated with our own assets; never the reference channel's models, footage or name.
Templates wt_<what>(ctx, t0, dur, ...).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json
import math
import os

ID = "wartech"
HERE = os.path.dirname(os.path.abspath(__file__))
RED = "#E5383B"
W, H = 1920, 1080


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _out(ctx, eid, t_end, d=.3):
    ctx.js.append(f'tl.to("#{eid}",{{opacity:0,duration:{d}}},{t_end - d:.3f});')


def _in(ctx, eid, t0, d=.25):
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{d}}},{t0:.3f});')


def _head(text, red):
    """headline with ONE red word: words split in spans (.hw), the red one gets .r"""
    out = []
    for k, w in enumerate(text.split()):
        cls = "hw r" if w.upper() == (red or "").upper() else "hw"
        out.append(f'<span class="{cls} w{k}">{E(w)}</span>')
    return " ".join(out)


def _headjs(sel, t, per=.08, skip_red=False):
    return (f'tl.fromTo("{sel} .hw{":not(.r)" if skip_red else ""}",{{opacity:0,y:40,filter:"blur(10px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.45,'
            f'stagger:{per},ease:"power3.out"}},{t:.3f});')


def _count(sel, a, b, t, d, comma=True, ease="power2.out"):
    fmt = 'Math.round(o.v).toLocaleString("en-US")' if comma else 'String(Math.round(o.v))'
    return (f'(function(){{const e=document.querySelector("{sel}");const o={{v:{a}}};tl.to(o,{{v:{b},duration:{d:.2f},ease:"{ease}",'
            f'onUpdate:function(){{e.textContent={fmt};}}}},{t:.3f});}})();')


# ------------------------------------------------------------------ the stage (every scene stands on it)
def _stage(grid=True, n_dust=26, seed=3):
    import random
    rnd = random.Random(seed)
    dust = "".join(f'<i style="left:{rnd.randint(0, W)}px;top:{rnd.randint(80, 900)}px;width:{rnd.choice([2, 2, 3, 4])}px;'
                   f'height:{rnd.choice([2, 2, 3, 4])}px;opacity:{rnd.uniform(.15, .55):.2f}"></i>' for _ in range(n_dust))
    g = '<div class="flp"><div class="fgrid"></div></div>' if grid else ""
    return f'<div class="wst"><i class="beam"></i><i class="cone"></i>{g}<i class="hz"></i><div class="dust">{dust}</div></div>'


def _stagejs(eid, t0, dur):
    return (f'tl.fromTo("#{eid} .wst .beam",{{opacity:.75,scale:1}},{{opacity:1,scale:1.08,duration:{dur:.2f},ease:"sine.inOut"}},{t0:.3f});'
            f'tl.fromTo("#{eid} .wst .fgrid",{{y:0}},{{y:120,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
            f'tl.fromTo("#{eid} .wst .dust i",{{y:0,x:0}},{{y:"random(-90,-20)",x:"random(-40,40)",duration:{dur:.2f},ease:"none"}},{t0:.3f});')


def _model(src, left, floor, width, cls="mdl", extra=""):
    """a cut-out standing on the floor line `floor`: image + mirrored reflection + contact shadow"""
    return (f'<div class="{cls}" style="left:{left}px;top:0;width:{width}px;height:{floor}px">{extra}'
            f'<div class="tt"><img class="m" src="{src}"/><img class="rf" src="{src}"/></div><i class="sh"></i></div>')


# ------------------------------------------------------------------ flags + octagon badge (drawn, no clip-path)
def flag_svg(code):
    if code == "jp":
        return '<svg viewBox="0 0 150 100" preserveAspectRatio="xMidYMid slice"><rect width="150" height="100" fill="#f4f4f4"/><circle cx="75" cy="50" r="30" fill="#BC002D"/></svg>'
    st = "".join(f'<rect y="{k * 100 / 13:.2f}" width="190" height="{100 / 13:.2f}" fill="{"#B22234" if k % 2 == 0 else "#fff"}"/>' for k in range(13))
    stars = "".join(f'<circle cx="{6 + c * 12.6 + (6.3 if r % 2 else 0):.1f}" cy="{5 + r * 5.9:.1f}" r="1.6" fill="#fff"/>'
                    for r in range(9) for c in range(6 if r % 2 == 0 else 5))
    return f'<svg viewBox="0 0 190 100" preserveAspectRatio="xMidYMid slice">{st}<rect width="76" height="54" fill="#3C3B6E"/>{stars}</svg>'


def octagon(code, size, cls="oct"):
    r = size / 2
    pts = " ".join(f"{r + r * .96 * math.cos(math.radians(22.5 + 45 * k)):.1f},{r + r * .96 * math.sin(math.radians(22.5 + 45 * k)):.1f}" for k in range(8))
    pin = " ".join(f"{r + r * .80 * math.cos(math.radians(22.5 + 45 * k)):.1f},{r + r * .80 * math.sin(math.radians(22.5 + 45 * k)):.1f}" for k in range(8))
    fl = flag_svg(code).replace('<svg viewBox', f'<svg x="0" y="0" width="{size}" height="{size}" viewBox')
    uid = f"oc{code}{int(size)}"
    return (f'<svg class="{cls}" viewBox="0 0 {size} {size}" width="{size}" height="{size}"><defs><clipPath id="{uid}"><polygon points="{pin}"/></clipPath></defs>'
            f'<polygon points="{pts}" class="ocr"/><g clip-path="url(#{uid})">{fl}</g><polygon points="{pin}" class="oci"/></svg>')


# ------------------------------------------------------------------ battleship side profile (drawn, metallic)
SHIP = ('<svg viewBox="0 0 420 120" class="shp"><defs><linearGradient id="wtmet" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef3fa"/>'
        '<stop offset=".55" stop-color="#9aa7b8"/><stop offset="1" stop-color="#4c5868"/></linearGradient>'
        '<linearGradient id="wtred" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff6b6e"/><stop offset="1" stop-color="#8e1416"/></linearGradient></defs>'
        '<g class="body">'
        '<path d="M4 80 L408 76 L418 72 L398 104 L34 104 Z"/>'                                            # hull
        '<rect x="44" y="70" width="330" height="8"/>'                                                     # deck
        '<rect x="58" y="60" width="34" height="12" rx="4"/><rect x="100" y="56" width="34" height="16" rx="4"/>'   # aft turrets
        '<rect x="284" y="56" width="34" height="16" rx="4"/><rect x="326" y="60" width="34" height="12" rx="4"/>'  # fore turrets
        '<path d="M22 64 L60 63 L60 67 L22 67 Z M64 60 L102 58 L102 62 L64 63 Z M318 58 L356 60 L356 63 L318 62 Z M360 63 L398 64 L398 67 L360 67 Z"/>'
        '<rect x="150" y="44" width="120" height="28"/><rect x="170" y="30" width="70" height="16"/>'        # superstructure
        '<rect x="206" y="12" width="20" height="22" rx="3"/>'                                              # funnel
        '<path d="M160 44 L166 8 L172 44 Z M250 44 L256 2 L262 44 Z"/>'                                     # tripod masts
        '<rect x="152" y="2" width="28" height="10" rx="2"/><rect x="242" y="-4" width="28" height="10" rx="2"/>'
        '</g><path class="ln" d="M40 90 L396 90 M60 98 L380 98"/></svg>')


# ================================================================== TEMPLATES
def wt_timeline(ctx, t0, dur, year_from, year_to, land_at, small="", small_at=.3, label="", sub="", sub_at=None, model=None,
                model_label="", model_sub="", band=None, band_at=None, title="", title_red="", title_at=None, kicker=""):
    """the glowing timeline ruler on the floor slides from year_from to year_to (lands at land_at); a big glowing year counts
    above the dot, small red spaced-caps `small` above it; optional hardware (model = html) above the ruler with its label;
    band=(y_a, y_b) lights a red bracket on the ruler; title (with one red word) slams in for an end card"""
    PX = 380
    ys = list(range(year_from - 6, year_to + 9))
    ticks = "".join(f'<i class="tk{" mj" if k % 5 == 0 else ""}" style="left:{k * PX / 5:.0f}px"></i>' for k in range(len(ys) * 5))
    yrs = "".join(f'<b style="left:{(y - ys[0]) * PX}px">{y}</b>' for y in ys)
    x_of = lambda y: 960 - (y - ys[0]) * PX
    bandh = ""
    if band:
        bandh = f'<i class="band" style="left:{(band[0] - ys[0]) * PX}px;width:{(band[1] - band[0]) * PX}px"></i>'
    mh = ""
    if model:
        mh = (f'<div class="tmod">{model}</div><div class="tml"><b>{E(model_label)}</b><s>{E(model_sub)}</s></div>')
    th = f'<div class="ttl">{_head(title, title_red)}</div>' if title else ""
    eid = ctx.clip(f'<div class="wtl">{_stage()}{mh}<div class="rul"><div class="rt">{ticks}{yrs}{bandh}</div><i class="ln"></i></div>'
                   f'<i class="dot"></i><i class="dring"></i><div class="yr"><em>{E(small)}</em><b>{year_from}</b><s>{E(sub)}</s></div>'
                   f'<div class="kk">{E(kicker)}</div>{th}</div>', t0, dur, 12)
    la = t0 + land_at
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .rt",{{x:{x_of(year_from)}}},{{x:{x_of(year_to)},duration:{max(land_at - .1, .4):.2f},ease:"power3.inOut"}},{t0 + .1:.3f});'
          f'tl.to("#{eid} .rt",{{x:{x_of(year_to) - 60},duration:{max(dur - land_at, .3):.2f},ease:"none"}},{t0 + .1 + max(land_at - .1, .4):.3f});'
          f'tl.fromTo("#{eid} .rul",{{opacity:0,scaleX:.6}},{{opacity:1,scaleX:1,duration:.5,ease:"power3.out"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .dring",{{scale:.4,opacity:.9}},{{scale:2.6,opacity:0,duration:.9,repeat:{int(dur / .9)},ease:"power1.out"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .yr b",{{opacity:.35,scale:.7}},{{opacity:.6,scale:.8,duration:{max(land_at - .1, .4):.2f}}},{t0 + .1:.3f});'
          + _count(f"#{eid} .yr b", year_from, year_to, t0 + .1, max(land_at - .1, .4), comma=False, ease="power3.inOut")
          + f'tl.to("#{eid} .yr b",{{opacity:1,scale:1,duration:.35,ease:"back.out(2)"}},{la:.3f});'
          f'tl.fromTo("#{eid} .yr b",{{textShadow:"0 0 0px rgba(120,180,255,0)"}},{{textShadow:"0 0 60px rgba(120,180,255,.9)",duration:.25,yoyo:true,repeat:1}},{la:.3f});'
          f'tl.fromTo("#{eid} .dot",{{scale:1}},{{scale:1.8,duration:.15,yoyo:true,repeat:1}},{la:.3f});'
          f'tl.fromTo("#{eid} .yr em",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4}},{t0 + small_at:.3f});'
          f'tl.to("#{eid} .yr",{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if sub:
        js += f'tl.fromTo("#{eid} .yr s",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:.4}},{t0 + (sub_at if sub_at is not None else land_at + .2):.3f});'
    if kicker:
        js += f'tl.fromTo("#{eid} .kk",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.5}},{t0 + .2:.3f});'
    if model:
        js += (f'tl.fromTo("#{eid} .tmod",{{opacity:0,y:40,rotationY:-25}},{{opacity:1,y:0,rotationY:-6,duration:.9,ease:"power3.out"}},{t0 + .1:.3f});'
               f'tl.to("#{eid} .tmod",{{rotationY:8,x:-30,duration:{dur - 1:.2f},ease:"sine.inOut"}},{t0 + 1:.3f});'
               f'tl.fromTo("#{eid} .tml b,#{eid} .tml s",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.4,stagger:.12}},{t0 + .5:.3f});')
    if band:
        ba = t0 + (band_at if band_at is not None else land_at)
        js += f'tl.fromTo("#{eid} .band",{{scaleX:0}},{{scaleX:1,duration:.7,ease:"power2.out"}},{ba:.3f});'
    if title:
        ta = t0 + (title_at if title_at is not None else land_at)
        js += (f'tl.to("#{eid} .yr b,#{eid} .yr s",{{y:-40,scale:.8,opacity:0,duration:.35}},{ta - .1:.3f});'
               + _headjs(f"#{eid} .ttl", ta, .12)
               + f'tl.fromTo("#{eid} .ttl .r",{{scale:1.6}},{{scale:1,duration:.4,ease:"power4.in"}},{ta + .12:.3f});'
               f'tl.to("#{eid} .ttl",{{scale:1.06,duration:{max(dur - (ta - t0), .3):.2f},ease:"none"}},{ta:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def wt_hero(ctx, t0, dur, img, headline="", red="", head_at=.2, name="", sub="", name_at=.5, kicker="", ring=True, width=1250, floor=760):
    """hardware hero: a photo cut-out stands on the glossy floor (reflection, contact shadow, scan ring) and turns slowly like a
    3D model; headline above (one red word), red name + spaced-caps sub under it"""
    src = ctx.media(img)
    left = (W - width) // 2
    rg = '<svg class="ring" viewBox="0 0 900 200"><ellipse cx="450" cy="100" rx="440" ry="90"/><ellipse class="i2" cx="450" cy="100" rx="300" ry="58"/></svg>' if ring else ""
    eid = ctx.clip(f'<div class="whero">{_stage()}{rg}{_model(src, left, floor, width)}<i class="ffade"></i><i class="sweep"></i>'
                   f'<div class="hd">{_head(headline, red)}</div><div class="nm"><b>{E(name)}</b><s>{E(sub)}</s></div>'
                   f'<div class="kk">{E(kicker)}</div></div>', t0, dur, 12)
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .mdl .tt",{{x:-520,rotationY:-38,opacity:0}},{{x:0,rotationY:-10,opacity:1,duration:.9,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .mdl .tt",{{rotationY:10,x:40,duration:{dur - .9:.2f},ease:"sine.inOut"}},{t0 + .9:.3f});'
          f'tl.fromTo("#{eid} .mdl .sh",{{opacity:0,scaleX:.4}},{{opacity:1,scaleX:1,duration:.9}},{t0:.3f});'
          f'tl.fromTo("#{eid} .ring",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.8,ease:"power2.out"}},{t0 + .3:.3f});'
          f'tl.to("#{eid} .ring",{{rotation:4,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .sweep",{{x:-900}},{{x:2400,duration:1.4,ease:"power2.inOut"}},{t0 + .5:.3f});'
          f'tl.fromTo("#{eid} .whero",{{scale:1.04}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if headline:
        js += _headjs(f"#{eid} .hd", t0 + head_at) + f'tl.fromTo("#{eid} .hd .r",{{scale:1.8}},{{scale:1,duration:.35,ease:"power4.in"}},{t0 + head_at:.3f});'
    if name:
        js += f'tl.fromTo("#{eid} .nm b,#{eid} .nm s",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.4,stagger:.14}},{t0 + name_at:.3f});'
    if kicker:
        js += f'tl.fromTo("#{eid} .kk",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.5}},{t0 + .1:.3f});'
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def wt_map(ctx, t0, dur, lit, center, span, routes, pins, plane=None, route_at=1.0, route_dur=1.4, plane_at=None, label="", label_at=.3,
           headline="", red="", head_at=None):
    """dark relief map tilted on the stage: `lit` countries glow, red dashed routes draw on (routes: [[(lon,lat), (lon,lat)]] the
    short way round), plane cut-outs fly along them, pins = [(lon, lat, flag_code, name, sub, at)] octagon badges + plates"""
    from studio import geomap as G
    r = G.render("wtmap", lit, center=tuple(center), span=span, tint="red", dim=0.62)
    meta = json.load(open(r["meta"]))
    P = lambda lon, lat: G.xy(meta, lon if lon > center[0] - 180 else lon + 360, lat)
    paths, masks, planes = "", "", ""
    js = ""
    for k, (a, b) in enumerate(routes):
        (x1, y1), (x2, y2) = P(*a), P(*b)
        cx, cy = (x1 + x2) / 2, min(y1, y2) - max(abs(x2 - x1) * .22, 60)
        d = f"M{x1},{y1} Q{cx:.0f},{cy:.0f} {x2},{y2}"
        masks += f'<mask id="wm{k}" maskUnits="userSpaceOnUse"><path d="{d}" class="mk mk{k}"/></mask>'
        paths += f'<path d="{d}" class="rt" mask="url(#wm{k})"/><path d="{d}" class="rtg"/>'
        if plane:
            pts = []
            for s in range(13):
                u = s / 12
                px = (1 - u) ** 2 * x1 + 2 * (1 - u) * u * cx + u * u * x2
                py = (1 - u) ** 2 * y1 + 2 * (1 - u) * u * cy + u * u * y2
                dx = 2 * (1 - u) * (cx - x1) + 2 * u * (x2 - cx); dy = 2 * (1 - u) * (cy - y1) + 2 * u * (y2 - cy)
                pts.append((px, py, math.degrees(math.atan2(dy, dx))))
            planes += f'<img class="pl pl{k}" src="{ctx.media(plane) if k == 0 else "__PL__"}"/>'
            ra = t0 + (plane_at if plane_at is not None else route_at) + k * .18
            kf = ",".join(f'{{x:{x - 60:.0f},y:{y - 20:.0f},rotation:{ang:.1f}}}' for x, y, ang in pts)
            js += (f'tl.set("#__E__ .pl{k}",{{x:{pts[0][0] - 60:.0f},y:{pts[0][1] - 20:.0f},rotation:{pts[0][2]:.1f}}},{t0:.3f});'
                   f'tl.fromTo("#__E__ .pl{k}",{{opacity:0}},{{opacity:1,duration:.2}},{ra:.3f});'
                   f'tl.to("#__E__ .pl{k}",{{keyframes:[{kf}],duration:{route_dur + .3:.2f},ease:"none"}},{ra:.3f});'
                   f'tl.to("#__E__ .pl{k}",{{opacity:0,duration:.2}},{ra + route_dur + .1:.3f});')
        js += (f'(function(){{const p=document.querySelector("#__E__ .mk{k}");const L=p.getTotalLength();'
               f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:{route_dur:.2f},ease:"power1.inOut"}},{t0 + route_at + k * .18:.3f});}})();')
    pl0 = planes.split('src="')[1].split('"')[0] if plane else ""
    planes = planes.replace("__PL__", pl0)
    pinh = ""
    for k, (lon, lat, code, name, sub, at) in enumerate(pins):
        x, y = P(lon, lat)
        pinh += (f'<div class="pin p{k}" style="left:{x}px;top:{y}px"><i class="pr"></i><i class="pd"></i>{octagon(code, 92)}'
                 f'<div class="plate{" lft" if x > 1250 else ""}"><b>{E(name)}</b>{f"<s>{E(sub)}</s>" if sub else ""}</div></div>')
        js += (f'tl.fromTo("#__E__ .p{k} .oct",{{scale:0,rotation:-40}},{{scale:1,rotation:0,duration:.45,ease:"back.out(2)"}},{t0 + at:.3f});'
               f'tl.fromTo("#__E__ .p{k} .pd",{{scale:0}},{{scale:1,duration:.3}},{t0 + at - .1:.3f});'
               f'tl.fromTo("#__E__ .p{k} .pr",{{scale:.3,opacity:1}},{{scale:2.4,opacity:0,duration:1,repeat:{int(dur)},ease:"power1.out"}},{t0 + at:.3f});'
               f'tl.fromTo("#__E__ .p{k} .plate",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.35}},{t0 + at + .15:.3f});')
    hd = f'<div class="hd">{_head(headline, red)}</div>' if headline else ""
    eid = ctx.clip(f'<div class="wmap"><div class="cam"><img class="base" src="{ctx.media(r["base"])}"/><img class="lit" src="{ctx.media(r["lit"])}"/>'
                   f'<svg class="rsv" viewBox="0 0 {W} {H}"><defs>{masks}</defs>{paths}</svg>{planes}{pinh}</div>'
                   f'<i class="mvig"></i><div class="kk">{E(label)}</div>{hd}</div>', t0, dur, 12)
    js = js.replace("__E__", eid)
    js += (f'tl.fromTo("#{eid} .cam",{{scale:1.32,rotationX:28,y:60}},{{scale:1.16,rotationX:16,y:0,duration:{dur:.2f},ease:"power1.out"}},{t0:.3f});'
           f'tl.fromTo("#{eid} .lit",{{opacity:0}},{{opacity:1,duration:.6}},{t0 + .3:.3f});'
           f'tl.fromTo("#{eid} .rtg",{{opacity:0}},{{opacity:.5,duration:.6}},{t0 + route_at + route_dur:.3f});'
           f'tl.fromTo("#{eid} .kk",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4}},{t0 + label_at:.3f});')
    if headline:
        ha = t0 + (head_at if head_at is not None else .3)
        js += _headjs(f"#{eid} .hd", ha) + f'tl.fromTo("#{eid} .hd .r",{{scale:1.8}},{{scale:1,duration:.35,ease:"power4.in"}},{ha:.3f});'
    ctx.js.append(js); _in(ctx, eid, t0, .2); _out(ctx, eid, t0 + dur)
    return eid


wt_map.items_at = lambda tp, t0: [(p[3], t0 + float(p[5])) for p in tp.get("pins") or ()]   # its pins land on their own "at": one
#   after its shot's end holds the map over the next shot(s) - hf_build, studio/tplsync.py late (2026-11-23, bug mwq3d8sq)


def wt_person(ctx, t0, dur, img, name, title, name_at=.5, headline="", red="", head_at=1.0, red_at=None, tag="", tag_at=.3, ghost="", ghost_at=.2):
    """person card: portrait cut-out on the right lit from above with a blue rim, a giant red ghost word behind him, name plate
    (white name + red spaced-caps title); left: a small tag and a headline whose red word lands on its own beat"""
    words = headline.split()
    hh = " ".join(f'<span class="hw{" r" if w.upper() == red.upper() else ""} w{k}">{E(w)}</span>' for k, w in enumerate(words))
    eid = ctx.clip(f'<div class="wper">{_stage(grid=False)}<b class="gh">{E(ghost)}</b><div class="pc"><img class="pimg" src="{ctx.media(img)}"/>'
                   f'<i class="pfade"></i></div><div class="np"><i class="bar"></i><b>{E(name)}</b><s>{E(title)}</s></div>'
                   f'<div class="lf"><em class="tg"><i></i>{E(tag)}</em><div class="hd">{hh}</div><i class="ul"></i></div></div>', t0, dur, 12)
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .pc",{{x:120,opacity:0}},{{x:0,opacity:1,duration:.8,ease:"power3.out"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .pimg",{{scale:1.0,rotationY:-8}},{{scale:1.06,rotationY:4,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .gh",{{opacity:0,x:200}},{{opacity:1,x:0,duration:1.0,ease:"power3.out"}},{t0 + ghost_at:.3f});'
          f'tl.to("#{eid} .gh",{{x:-80,duration:{dur - 1:.2f},ease:"none"}},{t0 + ghost_at + 1:.3f});'
          f'tl.fromTo("#{eid} .np .bar",{{scaleY:0}},{{scaleY:1,duration:.3}},{t0 + name_at:.3f});'
          f'tl.fromTo("#{eid} .np b,#{eid} .np s",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4,stagger:.15,ease:"power3.out"}},{t0 + name_at + .1:.3f});'
          f'tl.fromTo("#{eid} .tg",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.4}},{t0 + tag_at:.3f});')
    for k, w in enumerate(words):
        at = t0 + (red_at if (w.upper() == red.upper() and red_at is not None) else head_at + k * .09)
        if w.upper() == red.upper():
            js += f'tl.fromTo("#{eid} .hd .w{k}",{{opacity:0,scale:1.8,filter:"blur(8px)"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:.3,ease:"power4.in"}},{at:.3f});'
        else:
            js += f'tl.fromTo("#{eid} .hd .w{k}",{{opacity:0,y:40,filter:"blur(10px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.45,ease:"power3.out"}},{at:.3f});'
    js += f'tl.fromTo("#{eid} .ul",{{scaleX:0}},{{scaleX:1,duration:.5,ease:"power2.out"}},{t0 + (red_at if red_at is not None else head_at) + .2:.3f});'
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def wt_document(ctx, t0, dur, header, date, title, paras, key_words, hl=(), hl_at=None, strike_at=None, slam="", slam_at=None,
                badge="", badge_at=.05, source=""):
    """tilted dark-blue document card in 3D; the key sentence lights word by word on the voice (key_words: [(word, at)]), the `hl`
    word indices get a red highlight, a red strike crosses them, then `slam` hits huge in white caps in front"""
    kw = ""
    for k, (w, _) in enumerate(key_words):
        cls = "kw" + (" hl" if k in hl else "")
        kw += f'<span class="{cls} k{k}">{"<i class=hlb></i>" if k in hl else ""}<span>{E(w)}</span>{"<i class=stk></i>" if k in hl else ""}</span> '
    body = paras[0].replace("{KEY}", f'<span class="key">{kw.strip()}</span>')
    ps = f'<p class="p0">{body}</p>' + "".join(f'<p>{E(p)}</p>' for p in paras[1:])
    eid = ctx.clip(f'<div class="wdoc">{_stage(grid=False)}<div class="d3"><div class="card"><div class="ch"><span>{E(header)}</span><span>{E(date)}</span></div>'
                   f'<h2>{E(title)}</h2>{ps}<em class="bd">{E(badge)}</em></div></div><div class="src"><i></i><b>{E(source)}</b></div>'
                   f'<div class="slam"><b>{E(slam)}</b><i></i></div></div>', t0, dur, 12)
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .card",{{rotationY:-34,rotationX:18,x:-300,y:120,opacity:0}},{{rotationY:-16,rotationX:10,x:0,y:0,opacity:1,duration:.9,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .card",{{rotationY:-6,rotationX:5,scale:1.12,x:120,y:-20,duration:{dur - .9:.2f},ease:"sine.inOut"}},{t0 + .9:.3f});'
          f'tl.fromTo("#{eid} .bd",{{scale:2.2,opacity:0,rotation:-10}},{{scale:1,opacity:1,rotation:-4,duration:.3,ease:"power4.in"}},{t0 + badge_at:.3f});'
          f'tl.fromTo("#{eid} .src",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4}},{t0 + .6:.3f});')
    for k, (w, at) in enumerate(key_words):
        js += f'tl.to("#{eid} .k{k} span",{{color:"#ffffff",duration:.15}},{t0 + at:.3f});'
    if hl:
        ha = t0 + (hl_at if hl_at is not None else key_words[min(hl)][1])
        for k in hl:
            js += (f'tl.fromTo("#{eid} .k{k} .hlb",{{scaleX:0}},{{scaleX:1,duration:.25,ease:"power2.out"}},{ha + (k - min(hl)) * .2:.3f});')
    if strike_at is not None:
        js += (f'tl.fromTo("#{eid} .stk",{{scaleX:0}},{{scaleX:1,duration:.22,stagger:.16,ease:"power2.inOut"}},{t0 + strike_at:.3f});'
               f'tl.to("#{eid} .hl span",{{opacity:.55,duration:.3}},{t0 + strike_at:.3f});')
    if slam:
        sa = t0 + (slam_at if slam_at is not None else dur - 1)
        js += (f'tl.to("#{eid} .d3",{{opacity:.25,filter:"blur(6px)",duration:.3}},{sa - .1:.3f});'
               f'tl.fromTo("#{eid} .slam b",{{scale:3,opacity:0}},{{scale:1,opacity:1,duration:.28,ease:"power4.in"}},{sa:.3f});'
               f'tl.fromTo("#{eid} .slam i",{{scaleX:0}},{{scaleX:1,duration:.4,ease:"power2.out"}},{sa + .25:.3f});'
               f'tl.fromTo("#{eid} .wdoc",{{x:0}},{{x:14,duration:.04,repeat:5,yoyo:true}},{sa + .28:.3f});'
               f'tl.to("#{eid} .slam",{{scale:1.08,duration:{max(dur - (sa - t0) - .3, .3):.2f},ease:"none"}},{sa + .3:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def wt_fleet(ctx, t0, dur, names, sunk, sunk_at, headline="", red="", head_at=.1, red_at=None, kicker="", per=4):
    """a fleet of drawn battleship profiles stands on the floor in two rows (reflections + shadows); the `sunk` ones flash red,
    list and sink through the floor; headline above with the red word on red_at"""
    rows = [names[:per], names[per:]]
    sh = ""
    for r, row in enumerate(rows):
        sc = .78 if r == 0 else 1.0
        wd = 440 * sc
        gap = 18 * sc
        tot = len(row) * wd + (len(row) - 1) * gap
        floor = 610 if r == 0 else 850
        for k, n in enumerate(row):
            i = r * per + k
            x = (W - tot) / 2 + k * (wd + gap) + (60 if r == 0 else 0)
            sh += (f'<div class="sp s{i} r{r}" style="left:{x:.0f}px;top:{floor - wd * 120 / 420:.0f}px;width:{wd:.0f}px">'
                   f'<div class="hull"><div class="g">{SHIP}</div><div class="rd">{SHIP.replace("wtmet", "wtred")}</div>'
                   f'<div class="rfl">{SHIP}</div></div><i class="sh"></i><span>{E(n)}</span></div>')
    eid = ctx.clip(f'<div class="wflt">{_stage()}{sh}<i class="ffade"></i><div class="hd">{_head(headline, red)}</div><div class="kk">{E(kicker)}</div></div>', t0, dur, 12)
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .sp",{{opacity:0,y:60,rotationY:-30}},{{opacity:1,y:0,rotationY:0,duration:.6,stagger:.05,ease:"power3.out"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .sp .hull",{{rotationY:-8}},{{rotationY:8,duration:{dur:.2f},ease:"sine.inOut"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .wflt",{{scale:1.06}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .kk",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4}},{t0 + .2:.3f});')
    if headline:
        js += _headjs(f"#{eid} .hd", t0 + head_at, skip_red=red_at is not None)
        if red_at is not None:
            js += f'tl.fromTo("#{eid} .hd .r",{{opacity:0,scale:1.8}},{{opacity:1,scale:1,duration:.3,ease:"power4.in"}},{t0 + red_at:.3f});'
    for j, i in enumerate(sunk):
        a = t0 + sunk_at + j * .12
        js += (f'tl.to("#{eid} .s{i} .rd",{{opacity:1,duration:.15}},{a:.3f});'
               f'tl.to("#{eid} .s{i} span",{{color:"{RED}",duration:.15}},{a:.3f});'
               f'tl.to("#{eid} .s{i} .g,#{eid} .s{i} .rd",{{rotation:-7,y:70,duration:1.3,ease:"power2.in"}},{a + .35:.3f});'
               f'tl.to("#{eid} .s{i} .rfl",{{opacity:0,duration:.6}},{a + .35:.3f});'
               f'tl.to("#{eid} .s{i} .sh",{{opacity:0,duration:.6}},{a + .35:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


PERSON = ('<svg viewBox="0 0 20 40"><circle cx="10" cy="6" r="5"/><path d="M3 14 Q10 10 17 14 L17 27 L14 27 L14 40 L6 40 L6 27 L3 27 Z"/></svg>')


def wt_stat(ctx, t0, dur, value, label, count_at=.1, label_at=None, sub="", cols=25, rows=4, kicker="", count_dur=1.0):
    """dashed-outline stat bar rising on the floor + a big '~' number counting up + red label, with a grid of person silhouettes
    filling red (each figure = value / (cols*rows))"""
    figs = "".join(f'<i class="f">{PERSON}</i>' for _ in range(cols * rows))
    eid = ctx.clip(f'<div class="wstat">{_stage()}<div class="bar"><i class="fill"></i><i class="cap"></i></div><i class="ffade"></i>'
                   f'<div class="num"><em>~</em><b>0</b></div><div class="lb">{E(label)}</div><div class="sb">{E(sub)}</div>'
                   f'<div class="figs" style="width:{cols * 34}px">{figs}</div><div class="kk">{E(kicker)}</div></div>', t0, dur, 12)
    ca = t0 + count_at
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .bar",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.4}},{t0:.3f});'
          f'tl.fromTo("#{eid} .fill",{{scaleY:0}},{{scaleY:1,duration:{count_dur:.2f},ease:"power2.out"}},{ca:.3f});'
          f'tl.fromTo("#{eid} .num",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35}},{ca:.3f});'
          + _count(f"#{eid} .num b", 0, int(value), ca, count_dur)
          + f'tl.fromTo("#{eid} .figs .f",{{opacity:0,y:10}},{{opacity:1,y:0,duration:.2,stagger:{.5 / (cols * rows):.4f}}},{t0 + .05:.3f});'
          f'tl.to("#{eid} .figs .f",{{color:"{RED}",duration:.1,stagger:{count_dur / (cols * rows):.4f}}},{ca:.3f});'
          f'tl.fromTo("#{eid} .lb",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.35}},{t0 + (label_at if label_at is not None else count_at + .5):.3f});'
          f'tl.fromTo("#{eid} .sb,#{eid} .kk",{{opacity:0}},{{opacity:1,duration:.4}},{ca + .3:.3f});'
          f'tl.fromTo("#{eid} .wstat",{{scale:1.04}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def wt_badge(ctx, t0, dur, code, headline, red, head_at, red_at=None, kicker="", kicker_at=.2, date="", bars=(), bars_at=.6):
    """a big octagon flag badge with a glowing ring stands over the floor; date plate under it; headline with its red word landing on
    red_at; dashed stat bars either side (bars: [(label, value, max, tail)]) count up"""
    bh = ""
    for k, (lab, v, mx, tail) in enumerate(bars):
        side = "l" if k == 0 else "r"
        bh += (f'<div class="vb {side} v{k}"><div class="ob"><i class="fl" style="height:{100 * v / mx:.1f}%"></i></div>'
               f'<div class="vn"><b>0</b><em>{E(tail)}</em></div><s>{E(lab)}</s></div>')
    eid = ctx.clip(f'<div class="wbdg">{_stage()}<i class="halo"></i><div class="ob3">{octagon(code, 330, "oct big")}</div><i class="ffade"></i>'
                   f'<div class="dt">{E(date)}</div>{bh}<div class="hd">{_head(headline, red)}</div><div class="kk">{E(kicker)}</div></div>', t0, dur, 12)
    js = (_stagejs(eid, t0, dur)
          + f'tl.fromTo("#{eid} .ob3",{{scale:0,rotationY:-180}},{{scale:1,rotationY:0,duration:.8,ease:"back.out(1.4)"}},{t0 + .05:.3f});'
          f'tl.to("#{eid} .ob3",{{rotationY:16,y:-12,duration:{dur - .9:.2f},ease:"sine.inOut"}},{t0 + .85:.3f});'
          f'tl.fromTo("#{eid} .halo",{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:.8}},{t0 + .1:.3f});'
          f'tl.to("#{eid} .halo",{{rotation:90,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .dt",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4}},{t0 + .4:.3f});'
          f'tl.fromTo("#{eid} .kk",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4}},{t0 + kicker_at:.3f});'
          + _headjs(f"#{eid} .hd", t0 + head_at, .1, skip_red=red_at is not None))
    if red_at is not None:
        js += f'tl.fromTo("#{eid} .hd .r",{{opacity:0,scale:2}},{{opacity:1,scale:1,duration:.3,ease:"power4.in"}},{t0 + red_at:.3f});'
    for k, (lab, v, mx, tail) in enumerate(bars):
        a = t0 + bars_at + k * .3
        js += (f'tl.fromTo("#{eid} .v{k}",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.4}},{a:.3f});'
               f'tl.fromTo("#{eid} .v{k} .fl",{{scaleY:0}},{{scaleY:1,duration:.9,ease:"power2.out"}},{a + .1:.3f});'
               + _count(f"#{eid} .v{k} .vn b", 0, int(v), a + .1, .9))
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


TEMPLATES = [wt_timeline, wt_hero, wt_map, wt_person, wt_document, wt_fleet, wt_stat, wt_badge]

CSS = r"""
.wst{position:absolute;inset:0;overflow:hidden;background:radial-gradient(ellipse 85% 75% at 50% 38%,#0E2A55 0%,#0a1a36 45%,#050B17 100%)}
.wst .beam{position:absolute;left:50%;top:-520px;width:1700px;height:1100px;margin-left:-850px;border-radius:50%;
 background:radial-gradient(ellipse at 50% 50%,rgba(110,165,255,.42),rgba(60,110,220,.12) 45%,transparent 70%)}
.wst .cone{position:absolute;left:50%;top:0;width:1300px;height:900px;margin-left:-650px;
 background:linear-gradient(180deg,rgba(130,180,255,.10),transparent 80%);transform:perspective(800px) rotateX(0deg);opacity:.8}
.wst .flp{position:absolute;left:-600px;right:-600px;top:640px;height:900px;perspective:700px;perspective-origin:50% 0}
.wst .fgrid{position:absolute;left:0;right:0;top:-120px;height:1600px;transform-origin:50% 0;transform:rotateX(72deg);
 background-image:linear-gradient(rgba(120,170,255,.07) 2px,transparent 2px),linear-gradient(90deg,rgba(120,170,255,.07) 2px,transparent 2px);background-size:120px 120px}
.wst .hz{position:absolute;left:0;right:0;top:600px;height:260px;background:radial-gradient(ellipse 60% 50% at 50% 50%,rgba(90,140,230,.16),transparent 70%)}
.wst .dust i{position:absolute;border-radius:50%;background:#bcd4ff}
.kk{position:absolute;left:110px;bottom:64px;font-family:'Mont';font-weight:800;font-size:22px;letter-spacing:.32em;color:#9fb4d6;text-transform:uppercase;z-index:6}
.hd{position:absolute;left:0;right:0;top:120px;text-align:center;font-family:'Mont';font-weight:900;font-size:96px;line-height:1;color:#fff;
 letter-spacing:.01em;text-transform:uppercase;text-shadow:0 6px 40px rgba(0,0,0,.6),0 0 30px rgba(120,170,255,.25);z-index:7}
.hw{display:inline-block}.hw.r{color:__A__;text-shadow:0 0 40px rgba(229,56,59,.45)}
.ffade{position:absolute;left:0;right:0;bottom:0;height:300px;background:linear-gradient(180deg,rgba(5,11,23,0),rgba(5,11,23,.85) 70%);z-index:3;pointer-events:none}
/* model on the floor */
.mdl{position:absolute;perspective:1600px;z-index:2}
.mdl .tt{position:absolute;left:0;right:0;bottom:0;transform-style:preserve-3d}
.mdl .m{position:absolute;left:0;bottom:0;width:100%;filter:brightness(1.12) contrast(1.12) drop-shadow(0 0 30px rgba(110,160,255,.25))}
.mdl .rf{position:absolute;left:0;top:100%;width:100%;transform:scaleY(-1);transform-origin:50% 0;opacity:.22;filter:blur(3px) brightness(.8)}
.mdl .sh{position:absolute;left:12%;right:12%;bottom:-26px;height:52px;border-radius:50%;background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,.75),transparent 70%)}
.sweep{position:absolute;top:-200px;width:260px;height:1500px;transform:rotate(18deg);background:linear-gradient(90deg,transparent,rgba(170,205,255,.10),transparent);z-index:4;pointer-events:none}
/* timeline */
.wtl .rul{position:absolute;left:0;right:0;top:700px;height:120px;z-index:5}
.wtl .rt{position:absolute;left:0;top:0;height:120px;width:9000px}
.wtl .ln{position:absolute;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,transparent,rgba(150,200,255,.95) 20%,rgba(150,200,255,.95) 80%,transparent);
 box-shadow:0 0 18px rgba(120,180,255,.9)}
.wtl .tk{position:absolute;top:-6px;width:2px;height:12px;background:rgba(150,200,255,.45)}.wtl .tk.mj{top:-14px;height:28px;background:rgba(170,210,255,.9)}
.wtl .rt b{position:absolute;top:30px;width:200px;margin-left:-100px;text-align:center;font-family:'Mont';font-weight:700;font-size:30px;letter-spacing:.06em;color:rgba(190,215,255,.55)}
.wtl .band{position:absolute;top:-5px;height:13px;background:__A__;box-shadow:0 0 24px rgba(229,56,59,.9);transform-origin:0 50%}
.wtl .dot{position:absolute;left:948px;top:689px;width:24px;height:24px;border-radius:50%;background:#e8f2ff;box-shadow:0 0 20px #9cc6ff,0 0 50px #5d9bff;z-index:6}
.wtl .dring{position:absolute;left:940px;top:681px;width:40px;height:40px;border-radius:50%;border:2px solid #9cc6ff;z-index:6}
.wtl .yr{position:absolute;left:0;right:0;top:290px;text-align:center;z-index:6;transform-origin:50% 100%}
.wtl .yr em{display:block;font-style:normal;font-family:'Mont';font-weight:800;font-size:38px;letter-spacing:.42em;color:__A__;margin-bottom:6px}
.wtl .yr b{display:inline-block;font-family:'Mont';font-weight:900;font-size:300px;line-height:.9;color:#fff;letter-spacing:-.01em}
.wtl .yr s{display:block;text-decoration:none;font-family:'Mont';font-weight:700;font-size:26px;letter-spacing:.4em;color:#9fb4d6;margin-top:18px}
.wtl .tmod{position:absolute;left:1340px;top:420px;width:500px;perspective:1200px;z-index:4}
.wtl .tmod .shp{width:500px;display:block;filter:drop-shadow(0 18px 24px rgba(0,0,0,.6)) drop-shadow(0 0 22px rgba(120,170,255,.25))}
.wtl .tml{position:absolute;left:1340px;width:500px;top:580px;text-align:center;z-index:6}
.wtl .tml b{display:block;font-family:'Mont';font-weight:900;font-size:40px;color:__A__;letter-spacing:.02em}
.wtl .tml s{display:block;text-decoration:none;font-family:'Mont';font-weight:700;font-size:18px;letter-spacing:.4em;color:#cfdcf2;margin-top:4px}
.wtl .ttl{position:absolute;left:0;right:0;top:400px;text-align:center;font-family:'Mont';font-weight:900;font-size:170px;line-height:1;color:#fff;
 text-transform:uppercase;text-shadow:0 0 50px rgba(120,170,255,.35);z-index:7}
.shp .body path,.shp .body rect{fill:url(#wtmet)}.rd .shp .body path,.rd .shp .body rect{fill:url(#wtred)}.shp .ln{stroke:rgba(30,40,60,.5);stroke-width:1.5;fill:none}
/* hero */
.whero .ring{position:absolute;left:510px;top:660px;width:900px;height:200px;z-index:1;overflow:visible}
.whero .ring ellipse{fill:none;stroke:rgba(160,205,255,.75);stroke-width:3;filter:drop-shadow(0 0 8px #7fb2ff)}
.whero .ring .i2{stroke:rgba(160,205,255,.3);stroke-dasharray:10 12}
.whero .nm{position:absolute;left:0;right:0;top:850px;text-align:center;z-index:6}
.whero .nm b{display:block;font-family:'Mont';font-weight:900;font-size:56px;color:__A__;letter-spacing:.02em}
.whero .nm s{display:block;text-decoration:none;font-family:'Mont';font-weight:700;font-size:22px;letter-spacing:.42em;color:#dbe6f7;margin-top:6px}
.whero .hd{top:110px;font-size:150px}
/* map */
.wmap{position:absolute;inset:0;background:#040912;overflow:hidden;perspective:1500px}
.wmap .cam{position:absolute;inset:0;transform-origin:50% 70%}
.wmap .base,.wmap .lit{position:absolute;inset:0;width:1920px;height:1080px}
.wmap .base{filter:brightness(1.7) saturate(.6) hue-rotate(10deg)}
.wmap .rsv{position:absolute;inset:0;width:1920px;height:1080px;overflow:visible}
.wmap .rt{fill:none;stroke:__A__;stroke-width:5;stroke-dasharray:16 12;stroke-linecap:round;filter:drop-shadow(0 0 6px rgba(229,56,59,.9))}
.wmap .rtg{fill:none;stroke:rgba(229,56,59,.25);stroke-width:16;opacity:0}
.wmap .mk{fill:none;stroke:#fff;stroke-width:24}
.wmap .pl{position:absolute;left:0;top:0;width:150px;filter:brightness(1.2) drop-shadow(0 8px 10px rgba(0,0,0,.7));transform-origin:60px 20px;opacity:0}
.wmap .pin{position:absolute;width:0;height:0}
.wmap .pin .oct{position:absolute;left:-46px;top:-120px;filter:drop-shadow(0 6px 14px rgba(0,0,0,.8))}
.wmap .pin .pd{position:absolute;left:-9px;top:-9px;width:18px;height:18px;border-radius:50%;background:#fff;box-shadow:0 0 16px #fff,0 0 30px __A__}
.wmap .pin .pr{position:absolute;left:-20px;top:-20px;width:40px;height:40px;border-radius:50%;border:3px solid __A__}
.wmap .plate{position:absolute;left:58px;top:-108px;white-space:nowrap;background:rgba(5,11,23,.85);border-left:6px solid __A__;padding:8px 18px 10px}
.wmap .plate.lft{left:auto;right:58px;border-left:0;border-right:6px solid __A__;text-align:right}
.wmap .plate b{display:block;font-family:'Mont';font-weight:900;font-size:34px;color:#fff;letter-spacing:.02em}
.wmap .plate s{display:block;text-decoration:none;font-family:'Mont';font-weight:700;font-size:16px;letter-spacing:.36em;color:__A__}
.wmap .mvig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 45%,rgba(2,6,14,.9));pointer-events:none}
.wmap .hd{top:70px;font-size:84px}
.oct .ocr{fill:#e8eef8;filter:drop-shadow(0 0 10px rgba(140,190,255,.8))}.oct .oci{fill:none;stroke:rgba(0,0,0,.35);stroke-width:3}
/* person */
.wper .gh{position:absolute;left:110px;top:70px;font-family:'Mont';font-weight:900;font-size:250px;line-height:1;color:__A__;letter-spacing:-.02em;
 text-shadow:0 0 80px rgba(229,56,59,.35);opacity:.9}
.wper .pc{position:absolute;left:1020px;top:170px;width:700px;height:910px;perspective:1400px}
.wper .pimg{position:absolute;left:0;bottom:0;width:700px;filter:grayscale(.15) contrast(1.1) brightness(1.05) drop-shadow(-12px 0 22px rgba(120,170,255,.45))}
.wper .pfade{position:absolute;left:-60px;right:-60px;bottom:0;height:200px;background:linear-gradient(180deg,rgba(5,11,23,0),#050B17 85%)}
.wper .np{position:absolute;left:800px;top:810px;padding:10px 60px 12px 28px;z-index:6;background:linear-gradient(90deg,rgba(5,11,23,.85) 60%,rgba(5,11,23,0))}
.wper .np .bar{position:absolute;left:0;top:4px;bottom:4px;width:7px;background:__A__;transform-origin:50% 0}
.wper .np b{display:block;font-family:'Mont';font-weight:900;font-size:50px;color:#fff;letter-spacing:.01em}
.wper .np s{display:block;text-decoration:none;font-family:'Mont';font-weight:700;font-size:21px;letter-spacing:.4em;color:__A__;margin-top:6px}
.wper .lf{position:absolute;left:120px;top:370px;width:820px;z-index:6}
.wper .tg{display:inline-flex;align-items:center;gap:14px;font-style:normal;font-family:'Mont';font-weight:800;font-size:22px;letter-spacing:.34em;color:#cfe0ff;
 border:2px solid rgba(160,200,255,.5);padding:10px 20px;background:rgba(14,42,85,.5)}
.wper .tg i{width:12px;height:12px;border-radius:50%;background:__A__;box-shadow:0 0 12px __A__}
.wper .hd{position:static;text-align:left;margin-top:34px;font-size:118px;line-height:1.02}
.wper .ul{display:block;margin-top:26px;width:300px;height:6px;background:linear-gradient(90deg,__A__,transparent);transform-origin:0 50%}
/* document */
.wdoc .d3{position:absolute;left:0;top:0;width:1920px;height:1080px;perspective:1700px}
.wdoc .card{position:absolute;left:330px;top:150px;width:1260px;height:760px;padding:56px 70px;box-sizing:border-box;
 background:linear-gradient(160deg,#16386f,#0b2147 60%,#081a39);border:1px solid rgba(150,195,255,.35);
 box-shadow:0 60px 120px rgba(0,0,0,.7),0 0 60px rgba(70,130,240,.25);transform-origin:50% 50%}
.wdoc .ch{display:flex;justify-content:space-between;font-family:'JBM';font-weight:700;font-size:20px;letter-spacing:.2em;color:#8fb0e0;
 border-bottom:1px solid rgba(150,195,255,.3);padding-bottom:16px;text-transform:uppercase}
.wdoc h2{margin:40px 0 30px;font-family:'Mont';font-weight:900;font-size:58px;line-height:1.05;color:#fff;text-transform:uppercase;letter-spacing:.01em}
.wdoc p{font-family:'InterV';font-weight:500;font-size:36px;line-height:1.55;color:rgba(200,215,240,.5);margin-bottom:22px}
.wdoc p.p0{color:rgba(205,220,245,.62)}
.wdoc .kw{position:relative;display:inline-block}.wdoc .kw span{position:relative;color:rgba(205,220,245,.62);font-weight:700}
.wdoc .key{position:relative}
.wdoc .hlb{position:absolute;left:-6px;right:-6px;top:2px;bottom:0;background:__A__;transform-origin:0 50%;border-radius:2px}
.wdoc .stk{position:absolute;left:-8px;right:-8px;top:50%;height:6px;margin-top:-2px;background:#fff;transform-origin:0 50%;box-shadow:0 0 10px rgba(0,0,0,.5)}
.wdoc .bd{position:absolute;right:50px;top:-26px;font-style:normal;font-family:'Mont';font-weight:900;font-size:30px;letter-spacing:.14em;color:#fff;background:__A__;padding:8px 20px}
.wdoc .src{position:absolute;left:110px;bottom:84px;display:flex;align-items:center;gap:0;background:#f3f6fb;z-index:6}
.wdoc .src i{width:8px;align-self:stretch;background:__A__}.wdoc .src b{font-family:'Mont';font-weight:800;font-size:18px;letter-spacing:.2em;color:#0b1830;padding:12px 20px}
.wdoc .slam{position:absolute;left:0;right:0;top:350px;text-align:center;z-index:8}
.wdoc .slam b{display:inline-block;font-family:'Mont';font-weight:900;font-size:250px;line-height:1;color:#fff;letter-spacing:.02em;opacity:0;
 text-shadow:0 0 60px rgba(120,170,255,.5),0 20px 60px rgba(0,0,0,.6)}
.wdoc .slam i{display:block;margin:18px auto 0;width:760px;height:12px;background:__A__;box-shadow:0 0 30px rgba(229,56,59,.8);transform:scaleX(0)}
/* fleet */
.wflt .sp{position:absolute;z-index:2;perspective:1200px}
.wflt .hull{position:relative;transform-style:preserve-3d}
.wflt .g,.wflt .rd{position:relative;transform-origin:50% 80%}
.wflt .rd{position:absolute;left:0;top:0;width:100%;opacity:0}
.wflt .shp{width:100%;display:block;overflow:visible;filter:drop-shadow(0 0 16px rgba(120,170,255,.22))}
.wflt .rd .shp{filter:drop-shadow(0 0 18px rgba(229,56,59,.7))}
.wflt .rfl{position:absolute;left:0;top:100%;width:100%;transform:scaleY(-1);transform-origin:50% 0;opacity:.18;filter:blur(2px)}
.wflt .sh{position:absolute;left:6%;right:6%;top:calc(100% - 22px);height:30px;border-radius:50%;background:radial-gradient(ellipse,rgba(0,0,0,.7),transparent 70%)}
.wflt .sp span{position:absolute;left:0;right:0;top:calc(100% + 34px);text-align:center;font-family:'Mont';font-weight:800;font-size:17px;letter-spacing:.3em;color:#a9bddc;z-index:5}
.wflt .sp.r0 span{font-size:14px}
.wflt .hd{top:110px}
/* stat */
.wstat .bar{position:absolute;left:330px;top:250px;width:250px;height:560px;border:3px dashed rgba(170,205,255,.8);z-index:2}
.wstat .fill{position:absolute;left:10px;right:10px;bottom:10px;top:10px;transform-origin:50% 100%;
 background:linear-gradient(180deg,rgba(229,56,59,.95),rgba(140,20,25,.9));box-shadow:0 0 40px rgba(229,56,59,.5)}
.wstat .cap{position:absolute;left:-3px;right:-3px;top:-3px;height:3px;background:#fff;box-shadow:0 0 14px #fff}
.wstat .num{position:absolute;left:660px;top:230px;display:flex;align-items:flex-start;z-index:6}
.wstat .num em{font-style:normal;font-family:'Mont';font-weight:900;font-size:130px;line-height:1.1;color:__A__;margin-right:8px}
.wstat .num b{font-family:'Mont';font-weight:900;font-size:230px;line-height:1;color:#fff;text-shadow:0 0 50px rgba(120,170,255,.35)}
.wstat .lb{position:absolute;left:672px;top:470px;font-family:'Mont';font-weight:900;font-size:84px;letter-spacing:.06em;color:__A__;z-index:6}
.wstat .sb{position:absolute;left:676px;top:575px;font-family:'Mont';font-weight:700;font-size:22px;letter-spacing:.4em;color:#cfdcf2;z-index:6}
.wstat .figs{position:absolute;left:676px;top:650px;display:flex;flex-wrap:wrap;gap:6px 14px;z-index:6}
.wstat .figs .f{display:block;width:20px;height:40px;color:rgba(170,200,245,.45)}.wstat .figs svg{width:20px;height:40px;fill:currentColor;display:block}
/* badge */
.wbdg .halo{position:absolute;left:660px;top:190px;width:600px;height:600px;border-radius:50%;border:2px dashed rgba(160,205,255,.5);
 box-shadow:0 0 80px rgba(80,140,255,.35),inset 0 0 80px rgba(80,140,255,.25)}
.wbdg .ob3{position:absolute;left:795px;top:325px;width:330px;height:330px;z-index:4}
.wbdg .oct.big{filter:drop-shadow(0 30px 40px rgba(0,0,0,.7)) drop-shadow(0 0 30px rgba(120,170,255,.5))}
.wbdg .dt{position:absolute;left:0;right:0;top:815px;text-align:center;font-family:'Mont';font-weight:800;font-size:30px;letter-spacing:.46em;color:#dbe6f7;z-index:6}
.wbdg .hd{top:80px;font-size:110px}
.wbdg .vb{position:absolute;top:340px;width:300px;text-align:center;z-index:5}.wbdg .vb.l{left:180px}.wbdg .vb.r{right:180px}
.wbdg .ob{position:relative;margin:0 auto;width:130px;height:330px;border:3px dashed rgba(170,205,255,.75)}
.wbdg .fl{position:absolute;left:8px;right:8px;bottom:8px;max-height:calc(100% - 16px);transform-origin:50% 100%;background:linear-gradient(180deg,rgba(90,150,255,.9),rgba(20,60,150,.85));
 box-shadow:0 0 30px rgba(90,150,255,.5)}
.wbdg .vn{margin-top:18px;font-family:'Mont';font-weight:900;font-size:80px;line-height:1;color:#fff}.wbdg .vn em{font-style:normal;color:__A__}
.wbdg .vb s{display:block;text-decoration:none;font-family:'Mont';font-weight:800;font-size:20px;letter-spacing:.4em;color:#9fb4d6;margin-top:10px}
"""


def _faces():
    return [("InterV", "Inter.ttf", "100 900"), ("JBM", "JetBrainsMono.ttf", "100 900"), ("Barlow", "BarlowCondensed-Bold.ttf", "700")]


THEME = {"accent": RED, "hl_h": "100%", "faces": _faces(), "css": CSS}

STYLE = {
    "name": "War Tech",
    "niche": "Military tech / defense / WW2 hardware explainers",
    "tagline": "Deep-navy 3D stage: hardware on a glossy floor, glowing timeline ruler, red-word headlines, fleet grids, flag badges, red dashed routes.",
    "description": "History and defense stories told like a high-end military-tech explainer: a glowing timeline ruler slides to the year, "
                   "aircraft and ships stand on a reflective navy stage and turn slowly, headlines in white caps with one red word, "
                   "red dashed flight paths on a dark relief map with octagon flag badges, a tilted document card with a red highlight, "
                   "a person card, a fleet of silhouettes that turns red and sinks, dashed stat bars with '~' numbers.",
    "templates": ["Timeline ruler + year", "Hardware hero", "Route map + flag badges", "Person card", "Document card + slam",
                  "Fleet grid", "Stat bar + figures", "Flag badge + vote bars"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "3-6",
    "planner": """STYLE: WAR TECH (military tech / WW2 hardware explainers, navy 3D stage)
Every shot is a stage template timed to words.json (words land on their beat):
- wt_timeline(year_from, year_to, land_at, small, sub, model=SHIP html, model_label, band, title, title_red): dates and eras.
- wt_hero(img=cut-out png, headline, red, name, sub): any aircraft / ship / vehicle named (cut-out with studio.cutout).
- wt_map(lit=[countries], center, span, routes=[[(lon,lat),(lon,lat)]], pins=[(lon,lat,flag,name,sub,at)], plane): who went where.
- wt_person(img, name, title, headline, red, red_at, tag, ghost): any person named.
- wt_document(header, date, title, paras with {KEY}, key_words, hl, strike_at, slam): quotes, drafts, reports.
- wt_fleet(names, sunk, sunk_at, headline, red): counts of ships / aircraft. wt_stat(value, label): one big number.
- wt_badge(flag, headline, red, bars=[(label, value, max, tail)]): decisions, votes, declarations.
Headlines: 1-3 words, exactly one red word. Labels in spaced caps. Never reuse the reference channel's models, logos or name.
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    wt_timeline(ctx, 0, 3.0, 1936, 1941, 1.6, small="DECEMBER 7", sub="PEARL HARBOR")
    wt_badge(ctx, 3.0, 3.0, "us", "WAR DECLARED", "WAR", .3, bars=[("SENATE", 82, 96, "–0"), ("HOUSE", 388, 435, "–1")])
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 6.0))

THEME["css"] = ".wtl,.whero,.wper,.wdoc,.wflt,.wstat,.wbdg{position:absolute;inset:0;overflow:hidden}" + THEME["css"]
