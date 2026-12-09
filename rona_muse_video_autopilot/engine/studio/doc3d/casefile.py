# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d CASE FILE graphic layer: HTML/CSS drawn over the 3D (like the lower thirds), animated by engine.js from data-at times.

Text types (doc.json "texts", every "t" may be "@word"; positions x / y are fractions of the frame, 0..1):
  stamp     {"text": "NOV 24, 1971", "sub": "PORTLAND, OREGON", "pos": "bl" | "br" | "tl" | "tr"}       small date / place stamp
  pill      {"text": "$200,000 RANSOM", "color": "green" | "red" | "amber" | "white", "x", "y", "sub", "count": 200000, "pre": "$", "suf": ""}
            a pill / stamp's entrance "anim": "pop" (a pill's default: scales up a little) | "fade" (a stamp's default) | "type" (the box
            is there in .1 s, then its text types in letter by letter at "cps": 28 letters a second - ~.5 s for a short tag - the sub-line
            after it, no scale pop; a board's pills take it too); a look's casefile "pill_anim" / "stamp_anim" / "type_cps" set it for
            every tag (looks.py); a typed tag still typing when it starts to fade out is named in the build log. A pill's "sub" line
            sits under the pill, on the picture: light text in a thin dark outline (it reads on light sand, a cream board or a lamp too),
            a look's casefile "sub_ink" sets its colour (a board's pills keep the board's ink)
  board     full-screen dark green case board with a fine grid: "title", "corner", "nodes" [{"id", "icon", "label", "sub", "x", "y", "t",
            "hi", "glyph": true (a big neon outline icon instead of the disc), "color": "red" | "white"}],
            "links" [{"from", "to", "t", "dur", "icon": "plane", "label"}], "pills" [pill...], "notes" [{"text", "x", "y", "t", "align"}],
            "list" {"x", "y", "title", "items": [...], "t"}, "icons" [{"icon", "x", "y", "t", "label"}], "push": .045, "pan": [px, px]
  timeline  a horizontal timeline on the board: "title", "items" [{"date", "label", "icon", "t"}], "y": .55, "x0": .12, "x1": .88
  clipping  a newspaper clipping on paper (an INVENTED paper name): "paper", "date", "headline", "deck", "body" [paragraphs], "kicker",
            markers in any string: [[words]] = a yellow highlighter sweep, ((words)) = a hand-drawn red circle, taken in order from
            "marks" [{"t": "@word"}, ...]; "rot": -1.5, "x" / "y" (paper centre), "width": 1100, "bg": "#16120e"
  corkboard pinned items + red string: "items" [{"kind": "photo" (+ "snap": {"set", "cam", "t", "aspect"} | "src") | "note" | "card",
            "text" / "title" / "lines" / "caption", "x", "y", "w", "rot", "t", "color"}], "strings" [{"from": i, "to": j, "t", "dur"}]
  terminal  green terminal text typing out: "lines" [...], "cps": 38, "pause": .25, "window": true, "title", "x", "y", "w", "h", "size": px
  cctv      a security-camera frame OVER the 3D shot (3D Doc Studio looks): corner brackets, a blinking-free REC dot, "cam": "CAM 04",
            "date": "11-02-1988", "clock": "20:31:07" (start; it runs with the video, studio/doc3d/extras.js), "ff": 24 (frames digits,
            0 = none), "rec": true, "label" (a line under the clock), "scan": true (scanlines + a grey-green cast), "inset": .045
Every full-screen type has a slow push ("push": scale gained over its time, "pan": [x, y] px) + grain + vignette, like the 3D shots.
Icons: plane bank person money briefcase parachute bomb doc phone clock pin search question shield calendar ticket cuffs river
building box tree badge computer server lock virus globe."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import html as _html, math, random

E = lambda s: _html.escape(str(s if s is not None else ""))

ICON = {
    "plane": '<path fill="currentColor" stroke="none" d="M12 1.6c.8 0 1.4.9 1.4 2.2v5.3l8.1 4.7v2.1l-8.1-2.6v4.9l2.6 2v1.6L12 20.8l-4 1V20.2l2.6-2v-4.9l-8.1 2.6v-2.1l8.1-4.7V3.8c0-1.3.6-2.2 1.4-2.2z"/>',
    "bank": '<path d="M3 9l9-5 9 5M4 9h16M6 9v8M10 9v8M14 9v8M18 9v8M3 17h18M2 20.5h20"/>',
    "person": '<path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>',
    "money": '<path d="M2 6h20v12H2zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM5.5 9v6M18.5 9v6"/>',
    "briefcase": '<path d="M3 8h18v12H3zM8.5 8V5h7v3M3 13h18"/>',
    "parachute": '<path d="M3 11a9 7 0 0 1 18 0zM3 11l8 8M21 11l-8 8M8 11l3 8M16 11l-3 8M10.5 19h3v3h-3z"/>',
    "bomb": '<path d="M10 21.5a6 6 0 1 0 0-12 6 6 0 0 0 0 12zM13.5 10l2-2.5M16 6.5l1.5.6M17.5 3.5v1.8M20 5l-1.5 1M20.5 8h-2"/>',
    "doc": '<path d="M6 2h9l4 4v16H6zM15 2v4h4M9 11h7M9 15h7M9 19h5"/>',
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    "clock": '<path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3.2 2"/>',
    "pin": '<path d="M12 22s7-7 7-12a7 7 0 1 0-14 0c0 5 7 12 7 12zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z"/>',
    "search": '<path d="M10.5 18a7.5 7.5 0 1 0 0-15 7.5 7.5 0 0 0 0 15zM16 16l5 5"/>',
    "question": '<path d="M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM9.2 9a2.9 2.9 0 1 1 4.3 2.5c-.9.5-1.5 1.2-1.5 2.4M12 17.5h.01"/>',
    "shield": '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/>',
    "calendar": '<path d="M3 5h18v16H3zM3 10h18M8 3v4M16 3v4"/>',
    "ticket": '<path d="M3 7h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4zM15 7v10"/>',
    "cuffs": '<path d="M7 18a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM17 18a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM11.5 12.5h1"/>',
    "river": '<path d="M2 8c3-2 5 2 8 0s5-2 8 0 4 1 4 1M2 13c3-2 5 2 8 0s5-2 8 0 4 1 4 1M2 18c3-2 5 2 8 0s5-2 8 0 4 1 4 1"/>',
    "building": '<path d="M4 21V5l8-3 8 3v16M2 21h20M9.5 21v-4h5v4M8 8h2M14 8h2M8 12h2M14 12h2"/>',
    "box": '<path d="M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10"/>',
    "tree": '<path d="M12 2l6 9h-3l4 6H5l4-6H6zM12 17v5"/>',
    "badge": '<path d="M5 3h14v18H5zM9 3v3h6V3M12 13a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM8.5 17.5c.6-1.7 2-2.5 3.5-2.5s2.9.8 3.5 2.5"/>',
    "computer": '<path d="M2 4h14v10H2zM4.5 6.5h9v5h-9zM6 14v3M12 14v3M4.5 17.5h9M18 3h4v18h-4zM19 6h2M19 8.5h2M20 17.5h.01"/>',
    "server": '<path d="M4 3h16v5H4zM4 9.5h16v5H4zM4 16h16v5H4zM7 5.5h.01M7 12h.01M7 18.5h.01M11 5.5h6M11 12h6M11 18.5h6"/>',
    "lock": '<path d="M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4M12 15v2.5"/>',
    "virus": '<path d="M12 16.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM12 2v5.5M12 16.5V22M2 12h5.5M16.5 12H22M4.9 4.9l3.9 3.9M15.2 15.2l3.9 3.9M4.9 19.1l3.9-3.9M15.2 8.8l3.9-3.9"/>',
    "globe": '<path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
}


def icon(name, cls="ico"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{ICON.get(name, ICON["doc"])}</svg>'


def _a(t, kind="pop", dur=None, extra=""):
    """the animation attributes of a part: when (absolute seconds), how, how long"""
    if t is None:
        return extra
    return f' data-at="{float(t):.3f}" data-anim="{kind}"' + (f' data-dur="{float(dur):.3f}"' if dur else "") + extra


def _pos(x, y):
    return f"left:{float(x) * 100:.3f}%;top:{float(y) * 100:.3f}%"


TYPE_CPS = 28                                                        # a typed tag's letters a second: ~.5 s for a 14-letter tag
ANIMS = {"pill": ("pop", "type"), "stamp": ("fade", "type")}         # the entrances a tag takes (the first one = its default)


def _anim(x, kind):
    """the tag's entrance ("anim"), its default when unset or unknown (an unknown one is named in the build log)"""
    a = x.get("anim") or ANIMS[kind][0]
    if a not in ANIMS[kind]:
        print(f"[doc3d] WARNING {kind} {str(x.get('text') or '')[:30]!r}: \"anim\": \"{a}\" is not one of {' | '.join(ANIMS[kind])} - "
              f"\"{ANIMS[kind][0]}\" is used")
        a = ANIMS[kind][0]
    return a


def _typed(s, t, cps):
    """a text that types in letter by letter from t (engine.js "type"); data-keep: the letters still to come hold their place (hidden),
    so a centred pill never grows or shifts while its text types - member report 2026-11-11 (a typed tag entrance for reaped looks)"""
    return f'<span class="a-type"{_a(t, "type", .1, f" data-cps={float(cps):.1f} data-keep=1")}>{E(s)}</span>'


def _fades_at(x, t):
    """when a text starts to fade out (engine.js: on screen from "t" to "until" - default 4 s later -, its last "fadeOut" s fading)"""
    return (float(x["until"]) if x.get("until") is not None else float(t) + 4) - float(x.get("fadeOut", .5))


def _fits(kind, x, t, done, fades, cps):
    """a typed tag still typing when it starts to fade out (its last letters / its sub-line never show) is named in the build log -
    review 2026-11-11: a look's "pill_anim": "type" types every pill, a long one on a short window too"""
    if fades is not None and done > fades + 1e-6:
        print(f"[doc3d] WARNING {kind} {str(x.get('text') or x.get('label') or '')[:30]!r}: types in for {done - t:.1f} s but is on screen "
              f"{max(0., fades - t):.1f} s before it fades - shorten it, give it a later \"until\" or a faster \"cps\" (now {cps:g} letters a second)")


def _fs(x):                                                          # the frame: background, the push layer, grain + vignette on top
    return x.get("bg", "board")


def pill_html(p, t0, fades=None):
    t = p.get("t", t0)
    col = p.get("color", "green")
    typed, cps = _anim(p, "pill") == "type", float(p.get("cps") or TYPE_CPS)
    tt = float(t) + .1 if typed else t                               # typed: the box is there first (.1 s), then its text types in
    txt = _typed(p.get("text"), tt, cps) if typed else E(p.get("text"))
    end = tt + len(str(p.get("text") or "")) / cps if typed else None   # its text has typed out: the sub-line types after it
    done = end                                                       # (typed) its last letter is there
    if p.get("count") is not None:                                   # a number counting up inside the pill
        attrs = f' data-to="{float(p["count"]):.2f}" data-pre="{E(p.get("pre", ""))}" data-suf="{E(p.get("suf", ""))}"'
        lab = (_typed(p["label"], tt, cps) if typed else E(p["label"])) if p.get("label") else ""
        txt = f'<span{_a(tt, "count", p.get("countDur", 1.4), attrs)}>0</span>' + (f' {lab}' if lab else "")
        end = tt + .15 if typed else None
        done = tt + len(str(p.get("label") or "")) / cps if typed else None
    sz = float(p.get("size", 1))
    box = f'a-fade"{_a(t, "fade", .1)}' if typed else f'a-pop"{_a(t, "pop", .45)}'
    out = f'<div class="pl pl-{E(col)} {box} style="{_pos(p.get("x", .5), p.get("y", .5))};font-size:{34 * sz:.1f}px">{txt}</div>'
    if p.get("sub"):
        pos = _pos(p.get("x", .5), float(p.get("y", .5)) + .052 * sz)
        if typed:
            out += f'<div class="ps" style="{pos}">{_typed(p.get("sub"), end + .05, cps)}</div>'
            done = max(done, end + .05 + len(str(p.get("sub"))) / cps)
        else:
            out += f'<div class="ps a-rise"{_a(t + .25, "rise", .5)} style="{pos}">{E(p.get("sub"))}</div>'
    if typed:
        _fits("pill", p, float(t), done, fades, cps)
    return out


def board_html(x, W, H):
    t0 = float(x["t"])
    b = []
    if x.get("title"):
        b.append(f'<div class="bt a-fade"{_a(t0 + .2, "fade", .6)}>{E(x["title"])}</div>')
    if x.get("corner"):
        b.append(f'<div class="bc a-fade"{_a(t0 + .3, "fade", .6)}>{E(x["corner"])}</div>')
    nodes = {n.get("id", str(i)): n for i, n in enumerate(x.get("nodes") or [])}
    for l in x.get("links") or []:                                   # a dashed link that draws, an icon travelling along it
        a, c = nodes.get(l["from"]), nodes.get(l["to"])
        if not a or not c:
            raise SystemExit(f"board link {l.get('from')} -> {l.get('to')}: no node with that id")
        x1, y1, x2, y2 = float(a["x"]) * W, float(a["y"]) * H, float(c["x"]) * W, float(c["y"]) * H
        ang, ln = math.degrees(math.atan2(y2 - y1, x2 - x1)), math.hypot(x2 - x1, y2 - y1)
        r = float(l.get("gap", 46))
        sx, sy = x1 + (x2 - x1) * r / ln, y1 + (y2 - y1) * r / ln
        lt, dur = float(l.get("t", t0 + .6)), float(l.get("dur", 1.4))
        ic = f'<span class="lk-ico a-slide"{_a(lt, "slide", dur, " data-ease=sine")}>{icon(l["icon"])}</span>' if l.get("icon") else ""
        lab = f'<span class="lk-lab a-fade"{_a(lt + dur * .6, "fade", .5)}>{E(l["label"])}</span>' if l.get("label") else ""
        b.append(f'<div class="lk{" lk-solid" if l.get("solid") else ""}" style="left:{sx:.1f}px;top:{sy:.1f}px;width:{ln - 2 * r:.1f}px;transform:rotate({ang:.2f}deg)">'
                 f'<div class="lk-in a-grow"{_a(lt, "grow", dur, " data-ease=sine")}></div>{ic}{lab}</div>')
    for i, (k, n) in enumerate(nodes.items()):
        t = n.get("t", t0 + .3 + i * .25)
        cls = (" nd-hi" if n.get("hi") else "") + (" nd-glyph" if n.get("glyph") else "") + (f" nd-{E(n['color'])}" if n.get("color") else "")
        b.append(f'<div class="nd{cls} a-pop"{_a(t, "pop", .5)} style="{_pos(n["x"], n["y"])}"><div class="ni">{icon(n.get("icon", "doc"))}</div>'
                 + (f'<div class="nl">{E(n.get("label"))}</div>' if n.get("label") else "") + (f'<div class="ns">{E(n.get("sub"))}</div>' if n.get("sub") else "") + "</div>")
    for i, ic in enumerate(x.get("icons") or []):                    # a row of small icons (lenders, houses, people ...)
        t = ic.get("t", t0 + .4 + i * .12)
        b.append(f'<div class="bi a-pop"{_a(t, "pop", .4)} style="{_pos(ic["x"], ic["y"])}">{icon(ic.get("icon", "person"))}' + (f'<span>{E(ic["label"])}</span>' if ic.get("label") else "") + "</div>")
    for p in x.get("pills") or []:
        b.append(pill_html(p, t0 + .8, _fades_at(x, t0)))             # a board's pill stays as long as the board
    for n in x.get("notes") or []:
        b.append(f'<div class="nt a-rise"{_a(n.get("t", t0 + 1), "rise", .6)} style="{_pos(n["x"], n["y"])};text-align:{n.get("align", "center")}">{E(n["text"])}</div>')
    if x.get("list"):
        L = x["list"]; t = float(L.get("t", t0 + .6))
        rows = "".join(f'<div class="lr a-up"{_a(t + .25 + i * .22, "rise", .45)}>{E(it)}</div>' for i, it in enumerate(L.get("items") or []))
        b.append(f'<div class="lst a-fade"{_a(t, "fade", .4)} style="{_pos(L.get("x", .5), L.get("y", .45))}">' + (f'<div class="lh">{E(L["title"])}</div>' if L.get("title") else "") + rows + "</div>")
    return b


def timeline_html(x, W, H):
    t0, its = float(x["t"]), x.get("items") or []
    y, x0, x1 = float(x.get("y", .55)), float(x.get("x0", .12)), float(x.get("x1", .88))
    b = [f'<div class="bt a-fade"{_a(t0 + .15, "fade", .6)}>{E(x.get("title", ""))}</div>'] if x.get("title") else []
    if x.get("corner"):
        b.append(f'<div class="bc a-fade"{_a(t0 + .3, "fade", .6)}>{E(x["corner"])}</div>')
    b.append(f'<div class="tl-axis a-grow"{_a(t0, "grow", 1.0, " data-ease=sine")} style="left:{x0 * 100:.2f}%;top:{y * 100:.2f}%;width:{(x1 - x0) * 100:.2f}%"></div>')
    n = max(1, len(its))
    for k in range(41):                                              # ruler ticks
        xx = x0 + (x1 - x0) * k / 40
        b.append(f'<div class="tl-tick{" big" if k % 10 == 0 else ""} a-fade"{_a(t0 + .2 + k * .012, "fade", .3)} style="left:{xx * 100:.2f}%;top:{y * 100:.2f}%"></div>')
    xs = [x0 + (x1 - x0) * (i + .5) / n for i in range(n)]
    prev = x0
    for i, it in enumerate(its):
        t = float(it.get("t", t0 + .5 + i * .6))
        b.append(f'<div class="tl-prog a-grow"{_a(t - .35, "grow", .35)} style="left:{prev * 100:.2f}%;top:{y * 100:.2f}%;width:{(xs[i] - prev) * 100:.2f}%"></div>')
        prev = xs[i]
        b.append(f'<div class="ti{" ti-hi" if it.get("hi") else ""} a-pop"{_a(t, "pop", .45)} style="left:{xs[i] * 100:.2f}%;top:{y * 100:.2f}%">'
                 f'<div class="td">{E(it.get("date"))}</div><div class="tc">{icon(it.get("icon", "clock"))}</div><div class="tlb">{E(it.get("label"))}</div>'
                 + (f'<div class="tsb">{E(it.get("sub"))}</div>' if it.get("sub") else "") + '</div>')
    return b


def _marks(s, marks, ids, x):
    """[[...]] highlighter, ((...)) red circle; each takes the next time from x["marks"]"""
    out, i = [], 0
    s = str(s)
    while i < len(s):
        if s.startswith("[[", i) or s.startswith("((", i):
            kind = "hl" if s[i] == "[" else "ci"
            j = s.find("]]" if kind == "hl" else "))", i + 2)
            if j < 0:
                break
            word = s[i + 2:j]
            m = marks.pop(0) if marks else {"t": float(x["t"]) + 1.0}
            if kind == "hl":
                out.append(f'<span class="hl a-sweep"{_a(m.get("t"), "sweep", m.get("dur", .7), " data-ease=inOut")}>{E(word)}</span>')
            else:
                cid = f"c{x.get('i', 0)}_{len(ids)}"; ids.append((cid, m))
                out.append(f'<span class="ct" id="{cid}">{E(word)}</span>')
            i = j + 2
        else:
            j = min([k for k in (s.find("[[", i), s.find("((", i)) if k >= 0] or [len(s)])
            out.append(E(s[i:j])); i = j
    return "".join(out)


def _ring_path(seed):
    """a hand-drawn ellipse (viewBox 0 0 100 100): wobbly, overshooting its start"""
    R = random.Random(seed)
    pts, a0 = [], R.uniform(-2.6, -2.2)
    for k in range(0, 46):
        a = a0 + k / 40 * 2 * math.pi * 1.06
        r = 1 + .045 * math.sin(a * 3 + seed) + R.uniform(-.015, .015) + .06 * k / 45
        pts.append((50 + 47 * r * math.cos(a), 50 + 44 * r * math.sin(a) * (1 - .05 * k / 45)))
    return "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)


def clipping_html(x, W, H):
    t0 = float(x["t"]); marks = list(x.get("marks") or []); ids = []
    rot = float(x.get("rot", -1.6)); wd = float(x.get("width", 1320))
    R = random.Random(int(t0 * 10) + 3)
    torn = ",".join(f"{k * 100 / 40:.1f}% {100 - R.uniform(0, 2.2):.1f}%" for k in range(41))
    top = ",".join(f"{100 - k * 100 / 40:.1f}% {R.uniform(0, 1.2):.1f}%" for k in range(41))
    body = "".join(f"<p>{_marks(p, marks, ids, x)}</p>" for p in x.get("body") or [])
    photo = ""
    if x.get("photo"):
        ph = x["photo"]
        photo = (f'<figure class="cp-ph">' + (f'<img data-snap="0" alt="">' if ph.get("snap") else '<div class="sil"></div>')
                 + (f'<figcaption>{E(ph.get("caption"))}</figcaption>' if ph.get("caption") else "") + "</figure>")
        if ph.get("snap"):
            x.setdefault("snaps", []).append(ph["snap"])
    paper = (f'<div class="paper" style="width:{wd:.0f}px;transform:translate(-50%,-50%) rotate({rot:.2f}deg);clip-path:polygon({top},{torn})">'
             f'<div class="mh">{E(x.get("paper", "THE EVENING LEDGER"))}</div><div class="mhl"><span>{E(x.get("date", ""))}</span><span>{E(x.get("edition", "FINAL EDITION"))}</span></div>'
             + (f'<div class="kk">{E(x["kicker"])}</div>' if x.get("kicker") else "")
             + f'<div class="hd">{_marks(x.get("headline", ""), marks, ids, x)}</div>'
             + (f'<div class="dk">{_marks(x["deck"], marks, ids, x)}</div>' if x.get("deck") else "")
             + f'<div class="cols">{photo}{body}</div>'
             + "".join(f'<div class="circ" data-circle="{cid}" data-pad="{m.get("pad", 12)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="a-draw"{_a(m.get("t"), "draw", m.get("dur", .9), " data-ease=inOut")} d="{_ring_path(len(cid) + k)}"/></svg></div>'
                       for k, (cid, m) in enumerate(ids))
             + "</div>")
    return [f'<div class="cp-wrap" style="{_pos(x.get("x", .5), x.get("y", .52))}">{paper}</div>']


def corkboard_html(x, W, H):
    t0, its = float(x["t"]), x.get("items") or []
    b, pins = [], []
    for i, it in enumerate(its):
        t = float(it.get("t", t0 + .3 + i * .35)); k = it.get("kind", "note")
        cx, cy, rot, wd = float(it.get("x", .5)) * W, float(it.get("y", .5)) * H, float(it.get("rot", 0)), float(it.get("w", 400 if k == "photo" else 300 if k == "note" else 420))
        style = f'left:{cx:.0f}px;top:{cy:.0f}px;width:{wd:.0f}px;--rot:{rot:.2f}deg'
        if k == "photo":
            if it.get("snap"):
                inner = f'<img data-snap="{len(x.setdefault("snaps", []))}" alt="">'; x["snaps"].append(it["snap"])
            elif it.get("src"):
                inner = f'<img src="{E(it["src"])}" alt="">'
            else:
                inner = '<div class="sil"></div>'
            body = f'<div class="pol">{inner}<div class="cap">{E(it.get("caption", ""))}</div></div>'
        elif k == "card":
            body = f'<div class="card"><div class="ch">{E(it.get("title", ""))}</div>' + "".join(f"<div>{E(l)}</div>" for l in it.get("lines") or []) + "</div>"
        else:
            body = f'<div class="stk stk-{E(it.get("color", "yellow"))}">{E(it.get("text", ""))}</div>'
        b.append(f'<div class="ci ci-{k} a-pop"{_a(t, "pop", .45)} style="{style}">{body}<i class="pinh"></i></div>')
        hh = float(it.get("h") or (wd * .8 + 90 if k == "photo" else max(280, wd * .96) if k == "note" else 84 + 42 * len(it.get("lines") or [])))
        oy, th_ = -hh / 2 + 17, math.radians(rot)
        pins.append((cx - oy * math.sin(th_), cy + oy * math.cos(th_), t))
    paths = []
    for s in x.get("strings") or []:                                  # red string pin to pin, sagging a little, drawn on
        a, c = pins[s["from"]], pins[s["to"]]
        mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2 + math.hypot(c[0] - a[0], c[1] - a[1]) * .08
        paths.append(f'<path class="a-draw"{_a(s.get("t", max(a[2], c[2]) + .3), "draw", s.get("dur", .8), " data-ease=inOut")} d="M{a[0]:.0f} {a[1]:.0f} Q{mx:.0f} {my:.0f} {c[0]:.0f} {c[1]:.0f}"/>')
    b.append(f'<svg class="strings" viewBox="0 0 {W} {H}">{"".join(paths)}</svg>')
    return b


def terminal_html(x, W, H):
    t, cps, pause = float(x["t"]) + float(x.get("delay", .35)), float(x.get("cps", 38)), float(x.get("pause", .25))
    rows = []
    for ln in x.get("lines") or []:
        rows.append(f'<div class="trow"><span class="a-type"{_a(t, "type", .1, f" data-cps={cps:.1f}")}>{E(ln)}</span></div>')
        t += len(str(ln)) / cps + pause
    head = f'<div class="tbar"><i></i><i></i><i></i><span>{E(x.get("title", ""))}</span></div>' if x.get("window", True) else ""
    box = (f'left:{float(x.get("x", .5)) * 100:.2f}%;top:{float(x.get("y", .5)) * 100:.2f}%;width:{float(x.get("w", .62)) * W:.0f}px;min-height:{float(x.get("h", .5)) * H:.0f}px'
           + (f';font-size:{float(x["size"]):.0f}px' if x.get("size") else ""))
    return [f'<div class="term{" term-win" if x.get("window", True) else ""}" style="{box}">{head}<div class="tbody">{"".join(rows)}</div></div>']


FULL = {"board": board_html, "timeline": timeline_html, "clipping": clipping_html, "corkboard": corkboard_html, "terminal": terminal_html}
BG = {"board": "cf-board", "timeline": "cf-board", "clipping": "cf-desk", "corkboard": "cf-cork", "terminal": "cf-term"}


def _secs(v):
    """"20:31:07" / "20:31" / 73867 -> seconds"""
    if isinstance(v, (int, float)):
        return float(v)
    p = [float(q) for q in str(v or "0").split(":") if q.strip()] or [0.0]
    while len(p) < 3:
        p.append(0.0)
    return p[0] * 3600 + p[1] * 60 + p[2]


def cctv_html(x):
    t0, ins = float(x["t"]), float(x.get("inset", .045))
    ff = int(x.get("ff", 24) or 0)
    corners = "".join(f'<i class="cc-c {k}"></i>' for k in ("tl", "tr", "bl", "br"))
    rec = '<div class="cc-rec"><span></span>REC</div>' if x.get("rec", True) else ""
    clock = (f'<span class="cc-clk" data-clock="{_secs(x.get("clock", 0)):.3f}" data-at="{t0:.3f}"' + (f' data-ff="{ff}"' if ff else "") + '>'
             + E(x.get("clock", "00:00:00")) + "</span>")
    return (f'<div class="cc{" cc-scan" if x.get("scan", True) else ""}" style="--ins:{ins * 100:.2f}%">{corners}{rec}'
            f'<div class="cc-cam">{E(x.get("cam", "CAM 01"))}</div>'
            f'<div class="cc-time">' + (f'<span>{E(x["date"])}</span>' if x.get("date") else "") + clock + "</div>"
            + (f'<div class="cc-lab">{E(x["label"])}</div>' if x.get("label") else "") + "</div>")


def html(x, W, H):
    """the inner HTML of a CASE FILE text (None = not one of these types)"""
    ty = x.get("type")
    if ty == "cctv":
        return cctv_html(x)
    if ty == "stamp":
        if _anim(x, "stamp") == "type":                               # the box in .1 s, then the date types in, the place after it
            t, cps = float(x["t"]), float(x.get("cps") or TYPE_CPS)
            t2 = t + .1 + len(str(x.get("text") or "")) / cps + .05
            _fits("stamp", x, t, t2 + len(str(x["sub"])) / cps if x.get("sub") else t2 - .05, _fades_at(x, t), cps)
            return (f'<div class="sb a-fade"{_a(t, "fade", .1)}><span class="sd"></span><div><div class="s1">{_typed(x.get("text"), t + .1, cps)}</div>'
                    + (f'<div class="s2">{_typed(x.get("sub"), t2, cps)}</div>' if x.get("sub") else "") + "</div></div>")
        return (f'<div class="sb a-fade"{_a(x["t"], "fade", .5)}><span class="sd"></span><div><div class="s1">{E(x.get("text"))}</div>'
                + (f'<div class="s2">{E(x.get("sub"))}</div>' if x.get("sub") else "") + "</div></div>")
    if ty == "pill":
        return pill_html(dict(x), float(x["t"]), _fades_at(x, x["t"]))
    if ty in FULL:
        parts = FULL[ty](x, W, H)
        bg = x.get("bg", BG[ty])
        bgdiv = f'<div class="cf-bg {E(bg)}"></div>' if bg and not str(bg).startswith("#") else (f'<div class="cf-bg" style="background:{E(bg)}"></div>' if bg else "")
        return bgdiv + f'<div class="push">{"".join(parts)}</div><div class="cf-grain"></div><div class="cf-vig"></div>'
    return None


def defaults(x):
    """full-screen graphics: no rise, quicker fades (they dissolve over / out of the 3D)"""
    if x.get("type") in FULL:
        x.setdefault("rise", 0); x.setdefault("fadeIn", .45); x.setdefault("fadeOut", .45)
    elif x.get("type") == "cctv":                                     # it frames the shot: on with the cut, off with the next one
        x.setdefault("rise", 0); x.setdefault("fadeIn", .001); x.setdefault("fadeOut", .001)
    elif x.get("type") in ("stamp", "pill"):                           # a typed tag's box is there in .1 s (then its text types)
        x.setdefault("rise", 0); x.setdefault("fadeIn", .1 if x.get("anim") == "type" else .3); x.setdefault("fadeOut", .4)
        if x.get("type") == "stamp":
            x.setdefault("cls", x.get("pos", "bl"))
    return x


CSS = """
.tx-board,.tx-timeline,.tx-clipping,.tx-corkboard,.tx-terminal,.tx-pill{left:0;top:0;width:%(w)dpx;height:%(h)dpx;text-shadow:none}
.tx-stamp{left:0;top:0;width:%(w)dpx;height:%(h)dpx;text-shadow:none}
.tx-cctv{left:0;top:0;width:%(w)dpx;height:%(h)dpx;text-shadow:0 0 6px rgba(0,0,0,.6)}
.cc{position:absolute;inset:0;font:500 26px 'JetBrains Mono',monospace;letter-spacing:.08em;color:#f2f5f0;text-transform:uppercase}
.cc-scan::before{content:"";position:absolute;inset:0;background:repeating-linear-gradient(rgba(0,0,0,.22) 0 2px,transparent 2px 5px);mix-blend-mode:multiply}
.cc-scan::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50%% 50%%,rgba(120,150,130,.06),rgba(0,0,0,.45) 100%%)}
.cc-c{position:absolute;width:64px;height:64px;border:0 solid rgba(242,245,240,.85)}
.cc-c.tl{left:var(--ins);top:var(--ins);border-left-width:3px;border-top-width:3px} .cc-c.tr{right:var(--ins);top:var(--ins);border-right-width:3px;border-top-width:3px}
.cc-c.bl{left:var(--ins);bottom:var(--ins);border-left-width:3px;border-bottom-width:3px} .cc-c.br{right:var(--ins);bottom:var(--ins);border-right-width:3px;border-bottom-width:3px}
.cc-rec{position:absolute;left:calc(var(--ins) + 30px);top:calc(var(--ins) + 26px);display:flex;align-items:center;gap:12px;font-weight:700}
.cc-rec span{width:16px;height:16px;border-radius:50%%;background:#ff2b2b;box-shadow:0 0 12px #ff2b2b}
.cc-cam{position:absolute;right:calc(var(--ins) + 30px);top:calc(var(--ins) + 26px);font-weight:700}
.cc-time{position:absolute;left:calc(var(--ins) + 30px);bottom:calc(var(--ins) + 26px);display:flex;gap:22px}
.cc-lab{position:absolute;right:calc(var(--ins) + 30px);bottom:calc(var(--ins) + 26px);font-size:20px;opacity:.85}
.push{position:absolute;inset:0;transform-origin:50%% 50%%}
.cf-bg{position:absolute;inset:-4%%}
.cf-grain{position:absolute;inset:0;background-image:var(--grain);background-position:var(--gx) var(--gy);opacity:.07;mix-blend-mode:overlay;pointer-events:none}
.cf-vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50%% 48%%,rgba(0,0,0,0) 45%%,rgba(0,0,0,.62) 100%%);pointer-events:none}
.cf-board{background:radial-gradient(ellipse at 50%% 42%%,#24392c 0%%,#16271d 50%%,#0a130e 100%%)}
.cf-board::after{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(150,255,180,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(150,255,180,.045) 1px,transparent 1px);background-size:26px 26px}
.cf-desk{background:radial-gradient(ellipse at 50%% 45%%,#3a2c20 0%%,#1d150f 55%%,#0b0806 100%%)}
.cf-cork{background:radial-gradient(ellipse at 50%% 38%%,rgba(255,206,150,.22),rgba(0,0,0,.5) 80%%),#86603a}
.cf-cork::after{content:"";position:absolute;inset:0;background-image:var(--grain);background-size:180px;opacity:.55;mix-blend-mode:multiply}
.cf-term{background:radial-gradient(ellipse at 50%% 45%%,#06140b 0%%,#020604 70%%,#000 100%%)}
.tx .a-pop{opacity:var(--k,0);transform:translate(-50%%,-50%%) rotate(var(--rot,0deg)) scale(calc(.82 + .18 * var(--k,0)))}
.tx .a-fade{opacity:var(--k,0)} .tx .a-rise{opacity:var(--k,0);transform:translate(-50%%,calc(-50%% + (1 - var(--k,0)) * 14px))}
.tx .a-up{opacity:var(--k,0);transform:translateY(calc((1 - var(--k,0)) * 14px))}
.tx .a-grow{transform:scaleX(var(--k,0));transform-origin:0 50%%} .tx .a-slide{left:calc(var(--k,0) * 100%%);opacity:calc(min(1, var(--u,0) * 6))}
.sb{position:absolute;left:%(m)dpx;bottom:%(b2)dpx;display:flex;gap:12px;align-items:flex-start;padding:11px 18px 11px 13px;background:rgba(4,10,6,.62);border:1px solid rgba(110,230,140,.35);font:500 19px 'JetBrains Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:#e7efe8}
.tx-stamp.tr .sb{left:auto;right:%(m)dpx;top:%(m2)dpx;bottom:auto} .tx-stamp.tl .sb{top:%(m2)dpx;bottom:auto} .tx-stamp.br .sb{left:auto;right:%(m)dpx}
.sb .sd{width:8px;height:8px;margin-top:6px;background:#3ee86a;box-shadow:0 0 10px #3ee86a} .sb .s2{color:#8fb79a;font-size:15px;margin-top:4px}
.pl{position:absolute;transform:translate(-50%%,-50%%);padding:.18em .5em .14em;border-radius:5px;font-family:'Inter Tight ExtraBold',sans-serif;letter-spacing:.02em;text-transform:uppercase;white-space:nowrap;line-height:1.15}
.pl-green{background:#3ee86a;color:#04140a;box-shadow:0 0 28px rgba(62,232,106,.45)} .pl-red{background:#ff3b3b;color:#fff;box-shadow:0 0 28px rgba(255,59,59,.4)}
.pl-amber{background:#ffc23a;color:#1d1300;box-shadow:0 0 28px rgba(255,194,58,.4)} .pl-white{background:#f1f3ef;color:#111;box-shadow:0 0 24px rgba(255,255,255,.25)}
.ps{position:absolute;transform:translate(-50%%,-50%%);font:500 19px 'JetBrains Mono',monospace;letter-spacing:.1em;color:#b9cdbf;text-transform:uppercase;white-space:nowrap;text-shadow:0 0 1px #000,0 0 1px #000,0 0 2px rgba(0,0,0,.9),0 1px 3px rgba(0,0,0,.7)}
.bt{position:absolute;left:50%%;top:7.5%%;transform:translateX(-50%%);font:500 20px 'JetBrains Mono',monospace;letter-spacing:.24em;color:#9fc3a9;text-transform:uppercase;white-space:nowrap}
.bc{position:absolute;right:%(m)dpx;top:7.5%%;font:500 18px 'JetBrains Mono',monospace;letter-spacing:.16em;color:#7fa58b;text-transform:uppercase}
.nd{position:absolute;display:flex;flex-direction:column;align-items:center;color:#dfe9e2}
.ni{width:108px;height:108px;border-radius:50%%;border:1.5px solid rgba(220,240,225,.55);display:flex;align-items:center;justify-content:center;background:rgba(10,24,15,.6)}
.ni .ico{width:52px;height:52px} .nd-hi .ni{border-color:#3ee86a;box-shadow:0 0 22px rgba(62,232,106,.35);color:#3ee86a}
.nd-glyph .ni{width:300px;height:300px;border:0;background:none;box-shadow:none;color:#3ee86a} .nd-glyph .ni .ico{width:280px;height:280px;stroke-width:1.1;filter:drop-shadow(0 0 10px currentColor) drop-shadow(0 0 26px currentColor)}
.nd-glyph .nl{top:316px;font-size:28px} .nd-glyph .ns{top:356px} .nd-red .ni{color:#ff3b3b;border-color:#ff3b3b} .nd-white .ni{color:#f1f3ef;border-color:#f1f3ef}
.nl{position:absolute;left:50%%;top:126px;transform:translateX(-50%%);font:600 23px 'JetBrains Mono',monospace;letter-spacing:.16em;white-space:nowrap}
.ns{position:absolute;left:50%%;top:162px;transform:translateX(-50%%);font:500 17px 'JetBrains Mono',monospace;letter-spacing:.12em;color:#86a892;white-space:nowrap}
.lk{position:absolute;height:0;transform-origin:0 0} .lk-in{position:absolute;left:0;top:-1px;width:100%%;border-top:2px dashed rgba(220,240,225,.55)} .lk-solid .lk-in{border-top-style:solid;border-color:#3ee86a}
.lk-ico{position:absolute;top:-24px;margin-left:-24px;color:#3ee86a} .lk-ico .ico{width:48px;height:48px;transform:rotate(90deg)}
.lk-lab{position:absolute;left:50%%;top:22px;transform:translateX(-50%%);font:500 18px 'JetBrains Mono',monospace;letter-spacing:.14em;color:#9fc3a9;white-space:nowrap}
.bi{position:absolute;display:flex;flex-direction:column;align-items:center;gap:6px;color:#cfe0d4} .bi .ico{width:52px;height:52px} .bi span{font:500 16px 'JetBrains Mono',monospace;letter-spacing:.12em;color:#86a892}
.nt{position:absolute;transform:translate(-50%%,-50%%);font:500 21px 'JetBrains Mono',monospace;letter-spacing:.12em;color:#b9cdbf;text-transform:uppercase;white-space:nowrap}
.lst{position:absolute;transform:translate(-50%%,-50%%);min-width:640px;padding:24px 32px;background:rgba(3,8,5,.72);border:1px solid rgba(140,220,160,.25);font:500 24px 'JetBrains Mono',monospace;color:#d7e4da;letter-spacing:.06em}
.lst .lh{font-size:16px;letter-spacing:.2em;color:#7fa58b;margin-bottom:12px} .lst .lr{margin:6px 0}
.tl-axis{position:absolute;height:3px;background:rgba(220,240,225,.5);margin-top:-1px} .tl-prog{position:absolute;height:3px;background:#3ee86a;margin-top:-1.5px;box-shadow:0 0 12px rgba(62,232,106,.6)}
.tl-tick{position:absolute;width:1px;height:14px;margin-top:-7px;background:rgba(220,240,225,.3)} .tl-tick.big{height:28px;margin-top:-14px;background:rgba(220,240,225,.55)}
.ti{position:absolute;display:flex;flex-direction:column;align-items:center;color:#dfe9e2}
.ti .tc{width:92px;height:92px;border-radius:50%%;border:1.5px solid rgba(220,240,225,.6);display:flex;align-items:center;justify-content:center;background:#0d1a12}
.ti .tc .ico{width:44px;height:44px} .ti-hi .tc{border-color:#3ee86a;color:#3ee86a;box-shadow:0 0 24px rgba(62,232,106,.45)}
.ti .td{position:absolute;bottom:80px;font:600 25px 'JetBrains Mono',monospace;letter-spacing:.12em;white-space:nowrap} .ti-hi .td{color:#3ee86a}
.ti .tlb{position:absolute;top:80px;font:600 22px 'JetBrains Mono',monospace;letter-spacing:.16em;white-space:nowrap;color:#cfe0d4}
.ti .tsb{position:absolute;top:114px;font:500 17px 'JetBrains Mono',monospace;letter-spacing:.12em;white-space:nowrap;color:#86a892}
.cp-wrap{position:absolute}
.paper{position:absolute;left:0;top:0;padding:46px 60px 80px;background:#ebe4d1;color:#1f1c18;box-shadow:0 30px 80px rgba(0,0,0,.6);font-family:'Source Serif',serif}
.paper::before{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 30%% 20%%,rgba(255,255,240,.35),rgba(120,95,55,.18) 80%%),var(--grain);background-size:auto,220px;mix-blend-mode:multiply;opacity:.38;pointer-events:none}
.paper .mh{font:400 86px/1 'Libre Caslon',serif;text-align:center;letter-spacing:.01em}
.paper .mhl{display:flex;justify-content:space-between;border-top:3px double #2a251f;border-bottom:1px solid #2a251f;margin:14px 0 18px;padding:5px 2px;font:600 13px 'Source Serif',serif;letter-spacing:.14em;text-transform:uppercase}
.paper .kk{font:600 15px 'Source Serif',serif;letter-spacing:.2em;text-transform:uppercase;color:#7a2a20;margin-bottom:6px}
.paper .hd{font:900 78px/1.04 'Playfair Display Black',serif;letter-spacing:-.01em;margin-bottom:12px}
.paper .dk{font:italic 400 30px/1.3 'Source Serif',serif;color:#3a342c;margin-bottom:18px}
.paper .cols{column-count:3;column-gap:34px;font:400 21px/1.5 'Source Serif',serif;text-align:justify;color:#2b2722}
.paper p{margin:0 0 10px;text-indent:1.2em}
.hl{background-image:linear-gradient(transparent 14%%,rgba(255,222,40,.85) 14%%,rgba(255,214,30,.85) 86%%,transparent 86%%);background-repeat:no-repeat;background-size:calc(var(--k,0) * 100%%) 100%%;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.ct{position:relative} .circ{position:absolute;pointer-events:none} .circ svg{position:absolute;inset:0;width:100%%;height:100%%;overflow:visible} .circ path{fill:none;stroke:#d0251c;stroke-width:4.5;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke;opacity:0}
.cp-ph{float:left;width:46%%;margin:0 18px 10px 0;break-inside:avoid} .cp-ph img,.cp-ph .sil{width:100%%;aspect-ratio:1.25;display:block;filter:grayscale(1) contrast(1.15) sepia(.15)}
.cp-ph figcaption{font:italic 14px 'Source Serif',serif;margin-top:6px;color:#3a342c}
.sil{background:radial-gradient(ellipse at 50%% 36%%,#8d949a 0 13%%,transparent 13.5%%),radial-gradient(ellipse at 50%% 100%%,#8d949a 0 34%%,transparent 34.5%%),linear-gradient(#cfd3d6,#b5babe)}
.ci{position:absolute}
.ci .pol{background:#f2efe6;padding:14px 14px 0;box-shadow:0 14px 34px rgba(0,0,0,.5)} .ci .pol img,.ci .pol .sil{width:100%%;aspect-ratio:1.25;display:block;object-fit:cover;filter:saturate(.75) contrast(1.05)}
.ci .cap{font:500 38px/1.6 'Caveat',cursive;color:#1d2a4a;text-align:center;min-height:30px;padding:4px 0 8px}
.ci .stk{padding:30px 26px;min-height:220px;font:500 44px/1.12 'Caveat',cursive;color:#1d2238;box-shadow:0 12px 26px rgba(0,0,0,.45);background:linear-gradient(170deg,#ffe46e,#f3cf45)}
.ci .stk-pink{background:linear-gradient(170deg,#ff9fb6,#f0819d)} .ci .stk-blue{background:linear-gradient(170deg,#a8d7ff,#84bde9)} .ci .stk-white{background:linear-gradient(170deg,#fbfaf5,#e9e6dc)}
.ci .card{background:#f7f4ea;padding:16px 20px 20px;box-shadow:0 12px 26px rgba(0,0,0,.45);font:400 26px/1.6 'Special Elite',monospace;color:#26221d;background-image:linear-gradient(#f7f4ea 56px,transparent 56px),repeating-linear-gradient(transparent 0 41px,rgba(70,110,170,.3) 41px 42px)}
.ci .card .ch{border-bottom:2px solid rgba(200,60,60,.6);margin-bottom:6px;font-size:30px}
.ci .pinh{position:absolute;left:50%%;top:6px;width:26px;height:26px;margin-left:-13px;border-radius:50%%;background:radial-gradient(circle at 35%% 30%%,#ff8a7a,#c0191b 55%%,#6d0b0c);box-shadow:3px 6px 6px rgba(0,0,0,.45)}
.strings{position:absolute;left:0;top:0;width:100%%;height:100%%;pointer-events:none} .strings path{fill:none;stroke:#c3161b;stroke-width:3.2;filter:drop-shadow(2px 5px 3px rgba(0,0,0,.45))}
.term{position:absolute;transform:translate(-50%%,-50%%);font:500 31px/1.55 'JetBrains Mono',monospace;color:#45ff7d;text-shadow:0 0 8px rgba(69,255,125,.55),0 0 22px rgba(69,255,125,.25)}
.term-win{border:2px solid rgba(69,255,125,.55);background:rgba(2,10,5,.88);box-shadow:0 0 40px rgba(69,255,125,.18),inset 0 0 60px rgba(69,255,125,.06)}
.term .tbar{display:flex;align-items:center;gap:8px;padding:8px 14px;border-bottom:1px solid rgba(69,255,125,.35);font-size:15px;letter-spacing:.2em}
.term .tbar i{width:10px;height:10px;border-radius:50%%;border:1px solid rgba(69,255,125,.7)} .term .tbar span{margin-left:10px}
.term .tbody{padding:18px 26px} .term .trow{min-height:1.55em;white-space:pre-wrap}
.term .typing::after{content:"\\2588";margin-left:2px}
.term::after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(rgba(0,0,0,.18) 0 2px,transparent 2px 4px);pointer-events:none}
"""
