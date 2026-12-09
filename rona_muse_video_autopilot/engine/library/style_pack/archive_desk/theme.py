"""Archive Desk - a Video Reaper style (library/style_pack/archive_desk/theme.py, built-in style pack).
Rebuilt from a 25 s WW2 history short (2026-10-18): one continuous "document camera" - the lens glides over real documents laid
on a desk, tilted in 3D, the page sharp in the middle and melting into depth-of-field blur at the edges, under a heavy vignette.
Marks are drawn on cue: a red marker scribble over a headline, a red box on one word, a yellow highlighter sweep, a red strike-out
with a handwritten correction above it, a black marker sweep on a web page. Scenes change with a fast whip-pan blur.
Pages: real scans (any image) or typeset in HTML (article with a round portrait, typewritten draft, wiki infobox, archive page).
Templates ad_<what>(ctx, t0, dur, ...). Camera: cam=[(t, x, y, zoom), ...] = page point centred on screen at that time.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re

ID = "archive_desk"
HERE = os.path.dirname(os.path.abspath(__file__))
RED, YEL = "#D9121B", "#F2E01A"


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


# ------------------------------------------------------------------ the document camera
def _camjs(eid, t0, cam, W=1920, H=1080):
    """GSAP keyframes for the camera: page point (x, y) centred at zoom z. First key = start state."""
    tr = lambda x, y, z: (W / 2 - x * z, H / 2 - y * z, z)
    x0, y0, z0 = tr(*cam[0][1:])
    js = f'tl.set("#{eid} .pg",{{x:{x0:.1f},y:{y0:.1f},scale:{z0:.4f}}},{t0:.3f});'
    for (ta, *_), (tb, xb, yb, zb) in zip(cam, cam[1:]):
        x, y, z = tr(xb, yb, zb)
        js += f'tl.to("#{eid} .pg",{{x:{x:.1f},y:{y:.1f},scale:{z:.4f},duration:{tb - ta:.2f},ease:"sine.inOut"}},{t0 + ta:.3f});'
    return js


def _marks(marks, t0):
    """marks: dict(kind, x, y, w, h, at, d) in page px. kind: scribble | box | hl | strike | black | ink (text=..., font size h)"""
    html, js = "", ""
    for k, m in enumerate(marks):
        x, y, w, h, at, d = m["x"], m["y"], m.get("w", 0), m["h"], t0 + m["at"], m.get("d", .45)
        c = f"mk{k}"
        if m["kind"] == "scribble":                          # rough marker zig-zag over a word
            n = max(6, int(w / 38)); pts = " ".join(f"{(i / n) * w:.0f},{(h * (.15 if i % 2 else .85)) + (i % 3) * 4:.0f}" for i in range(n + 1))
            html += (f'<svg class="mk {c}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" viewBox="0 0 {w} {h}">'
                     f'<polyline points="{pts}" fill="none" stroke="{RED}" stroke-width="{h * .26:.0f}" stroke-linecap="round" stroke-linejoin="round" '
                     f'opacity=".82" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>')
            js += f'tl.to(".{c} polyline",{{strokeDashoffset:0,duration:{d},ease:"none"}},{at:.3f});'
        elif m["kind"] in ("box", "hl", "black"):
            col = {"box": RED, "hl": YEL, "black": "#111"}[m["kind"]]
            html += f'<i class="mk sw {c} {m["kind"]}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{col}"></i>'
            js += f'tl.fromTo(".{c}",{{scaleX:0}},{{scaleX:1,transformOrigin:"0 50%",duration:{d},ease:"power2.out"}},{at:.3f});'
        elif m["kind"] == "strike":
            html += f'<i class="mk {c} strike" style="left:{x}px;top:{y + h * .45:.0f}px;width:{w}px"></i>'
            js += f'tl.fromTo(".{c}",{{scaleX:0}},{{scaleX:1,transformOrigin:"0 50%",duration:{d},ease:"power1.inOut"}},{at:.3f});'
        elif m["kind"] == "ink":                             # handwriting appears letter by letter
            letters = "".join(f'<span>{E(ch)}</span>' for ch in m["text"])
            html += f'<b class="mk ink {c}" style="left:{x}px;top:{y}px;font-size:{h}px;transform:rotate({m.get("rot", -4)}deg)">{letters}</b>'
            js += f'tl.fromTo(".{c} span",{{opacity:0}},{{opacity:1,duration:.04,stagger:{d / max(len(m["text"]), 1):.3f}}},{at:.3f});'
    return html, js


def ad_doc(ctx, t0, dur, page, cam, marks=(), size=(2200, 1400), tilt=(9, -12, -1.5), dof=True, whip_in=True, whip_out=True, pops=(), words=()):
    """document camera over one page. page: an image path, or HTML from the ad_*_page helpers. size: page size in px.
    pops: [(at, html)] elements that pop in over the page (e.g. a round portrait), in page coordinates via the html's own style."""
    W, H = size
    if isinstance(page, str) and os.path.exists(page):
        body = f'<img src="{ctx.media(page)}" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover"/>'
    else:
        body = page
    mh, mjs = _marks(marks, t0)
    ph = "".join(f'<div class="pop pp{k}">{h}</div>' for k, (_, h) in enumerate(pops))
    layer = lambda cls: f'<div class="pg {cls}" style="width:{W}px;height:{H}px">{body}{mh}{ph}</div>'
    eid = ctx.uid("ad")
    inner = (f'<div class="adst"><div class="tilt" style="transform:rotateX({tilt[0]}deg) rotateY({tilt[1]}deg) rotateZ({tilt[2]}deg)">'
             + (layer("soft") if dof else "") + layer("sharp") + '</div><i class="advig"></i></div>')
    ctx.clip(inner, t0, dur, 12, eid=eid)
    js = _camjs(eid, t0, cam) + mjs.replace('tl.to(".', f'tl.to("#{eid} .').replace('tl.fromTo(".', f'tl.fromTo("#{eid} .')
    for n, at, kind in words:                                 # [[word]] spans: red box / yellow highlighter / black marker (text turns white)
        col = {"red": RED, "yel": YEL, "black": "#111"}[kind]
        js += (f'tl.set("#{eid} .w{n} .wb",{{background:"{col}",opacity:{.85 if kind == "red" else .6 if kind == "yel" else 1}}},{t0:.3f});'
               f'tl.fromTo("#{eid} .w{n} .wb",{{scaleX:0}},{{scaleX:1,transformOrigin:"0 50%",duration:.4,ease:"power2.out"}},{t0 + at:.3f});')
        if kind == "black":
            js += f'tl.to("#{eid} .w{n} .wt",{{color:"#fff",duration:.2}},{t0 + at + .1:.3f});'
    for k, (at, _) in enumerate(pops):
        js += f'tl.fromTo("#{eid} .pp{k}",{{scale:.4,opacity:0}},{{scale:1,opacity:1,duration:.45,ease:"back.out(1.8)"}},{t0 + at:.3f});'
    if whip_in:                                               # fast whip-pan into the shot (directional smear + blur)
        js += f'tl.fromTo("#{eid} .tilt",{{x:1400,filter:"blur(18px)"}},{{x:0,filter:"blur(0px)",duration:.38,ease:"power3.out"}},{t0:.3f});'
    if whip_out:
        js += f'tl.to("#{eid} .tilt",{{x:-1400,filter:"blur(18px)",duration:.3,ease:"power3.in"}},{t0 + dur - .3:.3f});'
    ctx.js.append(js)
    return eid


def ad_date(ctx, t0, dur, text="December 7, 1941", bg=None, whip_out=True):
    """dark teal blurred photo; a bold serif date types in letter by letter, left of centre"""
    b = f'<img class="adbg" src="{ctx.media(bg)}"/>' if bg else ""
    letters = "".join(f'<span>{"&nbsp;" if ch == " " else E(ch)}</span>' for ch in text)
    eid = ctx.clip(f'<div class="addate">{b}<i class="tint"></i><b>{letters}</b><i class="advig"></i></div>', t0, dur, 12)
    js = (f'tl.fromTo("#{eid} b span",{{opacity:0}},{{opacity:1,duration:.02,stagger:{min(.11, (dur * .55) / len(text)):.3f}}},{t0 + .15:.3f});'
          f'tl.fromTo("#{eid} .adbg",{{scale:1.15}},{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if whip_out:
        js += f'tl.to("#{eid} b, #{eid} .adbg",{{x:-1400,filter:"blur(18px)",duration:.3,ease:"power3.in"}},{t0 + dur - .3:.3f});'
    ctx.js.append(js)


# ------------------------------------------------------------------ typeset pages (HTML, page px)
def article_page(title, paras, portrait=None):
    """a web article page (white, sans body). paras: list of strings; [[word]] marks a word to box later (class w0, w1...)"""
    n = [0]
    mark = lambda t: _mk(t, n)
    ps = "".join(f'<p>{mark(p)}</p>' if not p.startswith("## ") else f'<h4>{E(p[3:])}</h4>' for p in paras)
    return f'<div class="adart"><h3>{E(title)}</h3>{ps}</div>'


def _mk(text, n):
    """escape text; [[word]] -> a markable span (class w0, w1 ... counted across the page) for ad_doc(words=...)"""
    def r(m):
        n[0] += 1
        return f'<span class="w w{n[0] - 1}"><i class="wb"></i><span class="wt">{m.group(1)}</span></span>'
    return re.sub(r"\[\[(.+?)\]\]", r, E(text))


def portrait_pop(src_rel, x, y, d=420):
    return f'<div class="adport" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px"><img src="{src_rel}"/></div>'


def typed_page(lines, date="December 7, 1941.", header="DRAFT No. 1"):
    """a typewritten draft: lines = list of strings (Courier). Positions of words come from the layout: each line is 96 px high."""
    ls = "".join(f'<p style="top:{360 + k * 96}px">{E(t)}</p>' for k, t in enumerate(lines))
    return (f'<div class="adtyp"><b class="dt">{E(date)}</b><i class="hd">{E(header)}</i><b class="ti">PROPOSED MESSAGE TO THE CONGRESS</b>{ls}'
            f'<i class="ns n1"></i><i class="ns n2"></i></div>')


def wiki_page(left_rows, right_rows, head="Casualties and losses", photo=None):
    """a wiki infobox: two columns of 'N label' rows (blue links in [brackets]), a grey band title, optional photo card"""
    n = [0]

    def rows(rs):
        return "".join(f'<p>{re.sub(r"(?<!\[)\[([^\[\]]+)\](?!\])", r"<a>\1</a>", _mk(r, n))}</p>' for r in rs)
    ph = f'<div class="wph"><img src="{photo}"/></div>' if photo else ""
    return f'<div class="adwiki"><div class="band">{E(head)}</div><div class="c1">{rows(left_rows)}</div><div class="c2">{rows(right_rows)}</div>{ph}</div>'


def archive_page(kicker, title, lead, body):
    n = [0]
    return (f'<div class="adarc"><div class="top"><b>{E(kicker)}</b></div><h2>{E(title)}</h2><p class="ld">{_mk(lead, n)}</p>'
            + "".join(f'<p>{_mk(p, n)}</p>' for p in body) + '</div>')


TEMPLATES = [ad_doc, ad_date]

CSS = r"""
.adst{position:absolute;inset:0;background:#1b1d1c;perspective:2200px;overflow:hidden}
.adst .tilt{position:absolute;inset:0;transform-style:preserve-3d;transform-origin:50% 50%}
.adst .pg{position:absolute;left:0;top:0;transform-origin:0 0;background:#f4f2ee;box-shadow:0 30px 80px rgba(0,0,0,.6)}
.adst .soft{filter:blur(7px)}
.adst .sharp{-webkit-mask-image:radial-gradient(ellipse 62% 58% at 50% 50%,#000 45%,transparent 80%);mask-image:radial-gradient(ellipse 62% 58% at 50% 50%,#000 45%,transparent 80%)}
.advig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 50%,transparent 52%,rgba(0,0,0,.55) 82%,rgba(0,0,0,.85))}
.mk{position:absolute;display:block}.mk.sw{opacity:.5}.mk.box{opacity:.8}.mk.black{opacity:1;mix-blend-mode:normal}
.mk.strike{height:7px;background:#C0141C;border-radius:4px;transform:rotate(-2deg)}
.mk.ink{font-family:'IndieF';font-weight:400;color:#2a2a3a;white-space:nowrap;line-height:1}
.addate{position:absolute;inset:0;overflow:hidden;background:#20302f}
.addate .adbg{position:absolute;inset:-5%;width:110%;height:110%;object-fit:cover;filter:blur(14px) grayscale(1) brightness(.6)}
.addate .tint{position:absolute;inset:0;background:rgba(35,70,66,.62)}
.addate b{position:absolute;left:150px;top:440px;font-family:'DMSerif';font-weight:400;font-size:120px;color:#f4f2ee;letter-spacing:.005em;text-shadow:0 4px 30px rgba(0,0,0,.4)}
.adart{position:absolute;left:0;top:0;width:2200px;height:1500px;padding:120px 160px 0 900px;box-sizing:border-box;background:#fbfbfa;font-family:'OpenS';color:#222}
.adart h3{margin:0 0 30px;font-size:54px;font-weight:700}.adart h4{margin:40px 0 18px;font-size:40px;font-weight:700}
.adart p{margin:0 0 30px;font-size:36px;line-height:1.55}
.w{position:relative;display:inline-block}.w .wb{position:absolute;left:-6px;right:-6px;top:6%;bottom:2%;transform:scaleX(0);border-radius:3px}.w .wt{position:relative}
.adport{position:absolute;border-radius:50%;overflow:hidden;box-shadow:0 18px 50px rgba(0,0,0,.35);border:6px solid #fff}
.adport img{width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.1)}
.adtyp{position:absolute;left:0;top:0;width:2200px;height:1500px;background:#f1efe9;font-family:'CourierP';color:#2b2b2b}
.adtyp .dt{position:absolute;left:1330px;top:120px;font-size:46px;font-weight:400}
.adtyp .hd{position:absolute;left:240px;top:200px;font-style:normal;font-size:30px;background:rgba(242,224,26,.6);padding:2px 10px}
.adtyp .ti{position:absolute;left:420px;top:260px;font-size:34px;font-weight:400;letter-spacing:.06em}
.adtyp p{position:absolute;left:240px;margin:0;font-size:44px;white-space:nowrap;letter-spacing:.02em}
.adtyp .ns{position:absolute;height:3px;background:#555;opacity:.25}.adtyp .n1{left:240px;top:330px;width:1600px}.adtyp .n2{left:240px;top:1340px;width:1600px}
.adwiki{position:absolute;left:0;top:0;width:2200px;height:1500px;background:#fff;font-family:'OpenS';color:#202122}
.adwiki .band{position:absolute;left:200px;top:120px;width:1800px;padding:14px 0;text-align:center;background:#b8cbe6;font-weight:700;font-size:42px}
.adwiki .c1,.adwiki .c2{position:absolute;top:230px;width:860px}.adwiki .c1{left:220px}.adwiki .c2{left:1140px}
.adwiki p{margin:0 0 18px;font-size:44px;line-height:1.3}.adwiki a{color:#3366cc}
.adwiki .wph{position:absolute;left:1500px;top:520px;width:600px;height:420px;border-radius:14px;overflow:hidden;box-shadow:0 22px 50px rgba(0,0,0,.4);border:6px solid #fff}
.adwiki .wph img{width:100%;height:100%;object-fit:cover;filter:grayscale(1)}
.adarc{position:absolute;left:0;top:0;width:2200px;height:1500px;background:#fff;font-family:'OpenS';color:#1d1d1d}
.adarc .top{height:150px;background:#20343a;color:#cfe1e3;padding:40px 160px;box-sizing:border-box;font-size:48px;font-family:'DMSerif'}
.adarc h2{margin:80px 160px 30px;font-family:'DMSerif';font-weight:400;font-size:82px;line-height:1.1}
.adarc .ld{font-weight:700}.adarc p{margin:0 160px 34px;font-size:40px;line-height:1.5}
"""

FACES = [("DMSerif", "DMSerifDisplay-Regular.ttf", "400"), ("OpenS", "OpenSans.ttf", "300 800"), ("CourierP", "CourierPrime.ttf", "400"),
         ("IndieF", "IndieFlower-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")]
THEME = {"accent": RED, "hl_h": "100%", "faces": FACES, "css": CSS}

STYLE = {
    "name": "Archive Desk",
    "niche": "History / WW2 / document documentaries",
    "tagline": "A document camera gliding over real archives: depth-of-field blur, marker scribbles, highlights, strike-outs, whip pans.",
    "description": "History shorts and docs told through the documents themselves: a serif date types in on a dark teal blur, the lens glides over "
                   "real newspapers, drafts, wiki infoboxes and archive pages tilted on a desk with depth-of-field blur and a heavy vignette, "
                   "and marks land on the spoken words - red marker scribbles, red word boxes, yellow highlighter, strike-outs with a "
                   "handwritten correction, black marker sweeps - with whip-pan blurs between documents.",
    "templates": ["Document camera", "Typed date", "Article + portrait", "Typewritten draft", "Wiki infobox", "Archive page"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "3-6",
    "planner": """STYLE: ARCHIVE DESK (document camera over real archives)
- One document per beat, 3-6 s, the camera moving over it; a mark (scribble / box / hl / strike / ink / black) lands on the exact spoken word.
  ad_date(text, bg) / ad_doc(ctx, t0, dur, page, cam, marks, pops) with pages from article_page / typed_page / wiki_page / archive_page or a real scan.
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    ad_date(ctx, 0, 2.4, "July 20, 1969")
    ad_doc(ctx, 2.4, 3.6, typed_page(["We came in peace for all mankind."]), [(0, 900, 420, .9), (3.6, 1100, 420, 1.1)],
           marks=[dict(kind="hl", x=240, y=370, w=940, h=60, at=1.0)], whip_in=True)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 6.0))
