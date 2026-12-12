"""Dispatch - our own history style (library/style_pack/dispatch/theme.py, built-in style pack), designed from the voice-over, 2026-10-18.
A 1940s newsroom / war-room world: wire teletype strips, radio pulses, 2.5D parallax archive photos with a period clock, typed
sentences with a red-pen correction and a handwritten word, Battleship-Row silhouettes, a dot grid that counts every life, the
real document with vote tallies and a rubber stamp, a newsreel film strip to close. Black, grain, one red.
Templates dp_<what>(ctx, t0, dur, ...). Never reuses devices of a reference video.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

ID = "dispatch"
HERE = os.path.dirname(os.path.abspath(__file__))
RED = "#E0281F"


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _fx():
    return '<i class="dpgr"></i><i class="dpvig"></i>'


def _out(ctx, eid, t_end, d=.25):
    ctx.js.append(f'tl.to("#{eid}",{{opacity:0,duration:{d}}},{t_end - d:.3f});')


def _typejs(sel, t, per=.03):
    return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:.01,stagger:{per}}},{t:.3f});'


def _chars(text):
    """one span per letter (typed one by one), grouped per word: the letters are inline-blocks, so ungrouped a line broke
    between ANY two letters ("HOWARD CAR / TER", Muse autopilot V0001 - the collage_paper / red_protocol fix)"""
    return " ".join('<span style="display:inline-block;white-space:nowrap">' + "".join(f'<span class="c">{E(ch)}</span>' for ch in w)
                    + "</span>" for w in str(text).split(" ") if w)


def _wire_fs(text, k):
    """the first wire line is 210px Anton, made for a one-word "FLASH": a long headline is sized to 2 lines of the 1160px strip
    and its longest word to one line (Muse autopilot V0001: "TWELVE STEPS UNCOVERED" ran off the strip)"""
    if k:
        return ""
    t = str(text).strip()
    fs = int(min(210, 4000 / max(len(t), 1), 2300 / max((len(w) for w in t.split()), default=1)))
    return "" if fs >= 210 else f' style="font-size:{max(fs, 90)}px"'


# ------------------------------------------------------------------ WIRE: teletype strip + radio pulse
def dp_wire(ctx, t0, dur, lines, header="ASSOCIATED PRESS  ·  TELETYPE  ·  DEC 7 1941", flag="FLASH"):
    """a yellowed teletype strip feeds up from the bottom of a dark desk and prints the lines letter by letter on the voice
    (lines: [(text, at)]); a red FLASH flag, sprocket holes on both edges, a radio waveform pulsing under it"""
    ls = "".join(f'<p class="l{k}"{_wire_fs(t, k)}>{_chars(t)}</p>' for k, (t, _) in enumerate(lines))
    bars = "".join(f'<i style="left:{k * 16}px"></i>' for k in range(70))
    eid = ctx.clip(f'<div class="dpwire">{_fx()}<div class="strip"><div class="hd">{E(header)}</div><em class="fl">{E(flag)}</em>{ls}</div>'
                   f'<div class="wave">{bars}</div></div>', t0, dur, 12)
    js = (f'tl.fromTo("#{eid} .strip",{{y:700,rotation:-3}},{{y:40,rotation:-1.5,duration:.55,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .strip",{{y:-20,duration:{dur - .55:.2f},ease:"none"}},{t0 + .55:.3f});'
          f'tl.fromTo("#{eid} .fl",{{scale:2,opacity:0}},{{scale:1,opacity:1,duration:.2,ease:"power4.in"}},{t0 + .35:.3f});'
          f'tl.fromTo("#{eid} .wave i",{{scaleY:.1}},{{scaleY:"random(0.2,1)",duration:.12,repeat:{int(dur / .12)},yoyo:true,ease:"none",stagger:{{each:.01,from:"center"}}}},{t0:.3f});')
    for k, (t, at) in enumerate(lines):
        js += _typejs(f"#{eid} .l{k} .c", t0 + at, min(.045, .9 / max(len(t), 1)))
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


dp_wire.items_at = lambda tp, t0: [(x[0], t0 + float(x[1])) for x in tp.get("lines") or ()]   # (its lines print on their own
#   "at": one after its shot's end holds the wire over the next shot - studio/tplsync.py late, 2026-11-23)


# ------------------------------------------------------------------ PARALLAX: cut-out over its blurred scene + period clock
def dp_parallax(ctx, t0, dur, bg, cut, stamp="", title="", sub="", clock=(17, 20), title_at=.6):
    """2.5D: the photo blurred and drifting one way, the cut-out subject drifting the other, a warm lamp glow; a 1940s wall clock
    winds its hands from clock[0] to clock[1] o'clock; a typed dateline and a serif headline"""
    h0, h1 = clock
    eid = ctx.clip(f'<div class="dppx"><img class="bg" src="{ctx.media(bg)}"/><i class="glow"></i><img class="cut" src="{ctx.media(cut)}"/>{_fx()}'
                   f'<div class="clk"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="92" class="rim"/>'
                   + "".join(f'<line x1="100" y1="16" x2="100" y2="{30 if k % 3 else 38}" transform="rotate({k * 30} 100 100)" class="tk"/>' for k in range(12))
                   + f'<line class="hh" x1="100" y1="100" x2="100" y2="52"/><line class="mh" x1="100" y1="100" x2="100" y2="28"/><circle cx="100" cy="100" r="6" class="ax"/></svg></div>'
                   f'<div class="st">{_chars(stamp)}</div><div class="tt"><b>{E(title)}</b><em>{E(sub)}</em></div></div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .bg",{{scale:1.18,x:40}},{{scale:1.1,x:-60,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .cut",{{scale:1.0,x:-30}},{{scale:1.08,x:40,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .bg,#{eid} .cut",{{opacity:0}},{{opacity:1,duration:.4}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .hh",{{rotation:{h0 * 30}}},{{rotation:{h1 * 30},svgOrigin:"100 100",duration:{dur - .4:.2f},ease:"power1.inOut"}},{t0 + .2:.3f});'
                  f'tl.fromTo("#{eid} .mh",{{rotation:0}},{{rotation:{(h1 - h0) * 360},svgOrigin:"100 100",duration:{dur - .4:.2f},ease:"power1.inOut"}},{t0 + .2:.3f});'
                  f'tl.fromTo("#{eid} .clk",{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.5,ease:"back.out(1.6)"}},{t0 + .2:.3f});'
                  + _typejs(f"#{eid} .st .c", t0 + .25, .03)
                  + f'tl.fromTo("#{eid} .tt b",{{y:50,opacity:0}},{{y:0,opacity:1,duration:.7,ease:"power3.out"}},{t0 + title_at:.3f});'
                  f'tl.fromTo("#{eid} .tt em",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.5}},{t0 + title_at + .35:.3f});')
    _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ KINETIC: typed sentence, red-pen strike, handwritten word, slam
def dp_kinetic(ctx, t0, dur, words, strike=(), ink="", ink_at=None, slam="", slam_at=None, kicker="", bg=None):
    """the real document drifts blurred behind; each word types in on the voice (words: [(text, at)]); the words in `strike`
    get a wobbly hand-drawn red pen line, `ink` is written in red ink above them, then `slam` hits huge and the page falls back"""
    wav = '<svg viewBox="0 0 100 20" preserveAspectRatio="none"><path d="M0 12 C14 8 26 15 40 11 S66 7 80 12 S94 10 100 9" pathLength="1"/></svg>'
    sk = {k for k, _ in strike}
    first = min(sk) if sk else -1
    inkh = f'<b class="ink">{_chars(ink).replace(chr(34) + "c" + chr(34), chr(34) + "ic" + chr(34))}</b>' if ink else ""
    ws = "".join(f'<span class="k k{k}">{_chars(t)}{wav if k in sk else ""}{inkh if k == first else ""}</span> ' for k, (t, _) in enumerate(words))
    bgh = f'<img class="doc" src="{ctx.media(bg)}"/>' if bg else ""
    eid = ctx.clip(f'<div class="dpkin">{bgh}{_fx()}<div class="kk">{_chars(kicker)}</div><div class="sn">{ws}</div><b class="sl">{E(slam)}</b></div>', t0, dur, 12)
    js = (_typejs(f"#{eid} .kk .c", t0 + .05, .03)
          + (f'tl.fromTo("#{eid} .doc",{{scale:1.25,rotation:-4,y:60}},{{scale:1.12,rotation:-1,y:-40,duration:{dur:.2f},ease:"none"}},{t0:.3f});' if bg else ""))
    for k, (t, at) in enumerate(words):
        js += _typejs(f"#{eid} .k{k} .c", t0 + at, min(.04, .25 / max(len(t), 1)))
    for k, at in strike:
        js += (f'tl.set("#{eid} .k{k} path",{{opacity:1}},{t0 + at:.3f});'
               f'tl.to("#{eid} .k{k} path",{{strokeDashoffset:0,duration:.35,ease:"power1.inOut"}},{t0 + at:.3f});'
               f'tl.to("#{eid} .k{k} .c",{{color:"#6d665f",duration:.3}},{t0 + at:.3f});')
    if ink:
        ia = t0 + (ink_at if ink_at is not None else dur - 1.8)
        js += _typejs(f"#{eid} .ink .ic", ia, .06)
    if slam:
        sa = t0 + (slam_at if slam_at is not None else dur - 1.0)
        js += (f'tl.to("#{eid} .sn",{{opacity:.14,scale:.9,filter:"blur(4px)",duration:.28}},{sa - .05:.3f});'
               f'tl.fromTo("#{eid} .sl",{{scale:3,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power4.in"}},{sa:.3f});'
               f'tl.fromTo("#{eid} .dpkin",{{x:0}},{{x:16,duration:.045,repeat:7,yoyo:true}},{sa + .3:.3f});'
               f'tl.to("#{eid} .sl",{{scale:1.06,duration:{max(dur - (sa - t0) - .6, .3):.2f},ease:"none"}},{sa + .3:.3f});')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ BATTLESHIP ROW + DOT GRID
SHIP = ('<svg viewBox="0 0 300 70"><path d="M8 44 L292 44 L272 62 L30 62 Z" class="h"/><rect x="70" y="30" width="40" height="14" class="s"/>'
        '<rect x="130" y="16" width="34" height="28" class="s"/><rect x="142" y="2" width="8" height="16" class="s"/><rect x="180" y="26" width="46" height="18" class="s"/>'
        '<rect x="38" y="36" width="24" height="8" class="s"/><rect x="236" y="36" width="24" height="8" class="s"/>'
        '<line x1="20" y1="38" x2="44" y2="34" class="g"/><line x1="250" y1="38" x2="276" y2="34" class="g"/></svg>')


def dp_row(ctx, t0, dur, names, sunk, sunk_at, count, count_label, count_at, cols=89, kicker="BATTLESHIP ROW  ·  PEARL HARBOR"):
    """8 battleship silhouettes moored in a diagonal row with their names; on sunk_at the sunk ones turn red, list and go under;
    then the row lifts away and a grid of `count` dots (cols x rows) fills red while the counter runs"""
    rows = -(-count // cols)
    sh = "".join(f'<div class="sp p{k}" style="left:{180 + k * 190}px;top:{170 + k * 62}px"><div class="hull">{SHIP}</div><span>{E(n)}</span></div>' for k, n in enumerate(names))
    eid = ctx.clip(f'<div class="dprow">{_fx()}<div class="kk">{_chars(kicker)}</div><i class="water"></i>{sh}'
                   f'<div class="grid" style="width:{cols * 15}px;height:{rows * 15}px"><i class="g0"></i><i class="g1"></i></div>'
                   f'<div class="cnt"><b>0</b><span>{E(count_label)}</span></div></div>', t0, dur, 12)
    js = (_typejs(f"#{eid} .kk .c", t0 + .05, .02)
          + f'tl.fromTo("#{eid} .sp",{{opacity:0,x:-80}},{{opacity:1,x:0,stagger:.06,duration:.4,ease:"power3.out"}},{t0 + .1:.3f});')
    for k in sunk:
        js += (f'tl.to("#{eid} .p{k} .hull",{{"--c":"{RED}",duration:.15}},{t0 + sunk_at + k * .05:.3f});'
               f'tl.to("#{eid} .p{k} .hull",{{rotation:-12,y:46,opacity:.35,duration:1.0,ease:"power2.in"}},{t0 + sunk_at + .3 + k * .05:.3f});'
               f'tl.to("#{eid} .p{k} span",{{color:"{RED}",duration:.15}},{t0 + sunk_at + k * .05:.3f});')
    ca = t0 + count_at
    js += (f'tl.to("#{eid} .sp,#{eid} .water",{{opacity:0,y:-60,duration:.35}},{ca - .35:.3f});'
           f'tl.fromTo("#{eid} .grid",{{opacity:0}},{{opacity:1,duration:.3}},{ca - .1:.3f});'
           f'tl.fromTo("#{eid} .g1",{{width:"0%"}},{{width:"100%",duration:1.0,ease:"power2.out"}},{ca:.3f});'
           f'tl.fromTo("#{eid} .cnt",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.35}},{ca:.3f});'
           f'(function(){{const e=document.querySelector("#{eid} .cnt b");const o={{v:0}};tl.to(o,{{v:{count},duration:1.0,ease:"power2.out",'
           f'onUpdate:function(){{e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{ca:.3f});}})();')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ VOTE: the document in 3D, tallies, stamp
def dp_vote(ctx, t0, dur, doc, tallies, tally_at, stamp="DECLARED", stamp_at=2.0, title="JOINT RESOLUTION  ·  DECEMBER 8, 1941"):
    """the real document stands in 3D on the left with a light sweep; on the right the vote tallies count up (tallies: [(house,
    yes, no)]); a red rubber stamp thumps onto the document"""
    ts = "".join(f'<div class="t t{k}"><span>{E(h)}</span><b><i class="y" data-v="{y}">0</i><em>–</em><i class="n">{E(n)}</i></b><s>YEAS · NAYS</s></div>'
                 for k, (h, y, n) in enumerate(tallies))
    eid = ctx.clip(f'<div class="dpvote">{_fx()}<div class="kk">{_chars(title)}</div><div class="d3"><div class="pg"><img src="{ctx.media(doc)}"/><i class="sweep"></i>'
                   f'<b class="sp">{E(stamp)}</b></div></div><div class="tal">{ts}</div></div>', t0, dur, 12)
    js = (_typejs(f"#{eid} .kk .c", t0 + .05, .02)
          + f'tl.fromTo("#{eid} .pg",{{rotationY:32,rotationX:8,x:-200,opacity:0}},{{rotationY:16,rotationX:4,x:0,opacity:1,duration:.8,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .pg",{{rotationY:8,rotationX:2,duration:{dur - .8:.2f},ease:"sine.inOut"}},{t0 + .8:.3f});'
          f'tl.fromTo("#{eid} .sweep",{{x:-700}},{{x:900,duration:1.6,ease:"power1.inOut"}},{t0 + .5:.3f});'
          f'tl.fromTo("#{eid} .sp",{{scale:2.6,opacity:0,rotation:-20}},{{scale:1,opacity:.92,rotation:-12,duration:.22,ease:"power4.in"}},{t0 + stamp_at:.3f});'
          f'tl.fromTo("#{eid} .pg img",{{scale:1}},{{scale:.98,duration:.08,yoyo:true,repeat:1}},{t0 + stamp_at + .22:.3f});')
    for k, (_, y, _n) in enumerate(tallies):
        a = t0 + tally_at + k * .45
        js += (f'tl.fromTo("#{eid} .t{k}",{{opacity:0,x:60}},{{opacity:1,x:0,duration:.4,ease:"power3.out"}},{a:.3f});'
               f'(function(){{const e=document.querySelector("#{eid} .t{k} .y");const o={{v:0}};tl.to(o,{{v:{int(y)},duration:.8,ease:"power2.out",'
               f'onUpdate:function(){{e.textContent=Math.round(o.v);}}}},{a:.3f});}})();')
    ctx.js.append(js); _out(ctx, eid, t0 + dur)


# ------------------------------------------------------------------ REEL: newsreel film strip + title
def dp_reel(ctx, t0, dur, imgs, title, sub="", title_at=.3):
    """a 35 mm newsreel strip (sprockets, frame numbers, flicker) rolls across the frame with archive photos; the closing title
    rises over it in condensed caps with a red rule"""
    fr = "".join(f'<div class="f"><img src="{ctx.media(s)}"/><s>{k + 1:02d}</s></div>' for k, s in enumerate((imgs * 3)[:9]))
    eid = ctx.clip(f'<div class="dpreel">{_fx()}<div class="strip"><i class="sk t"></i>{fr}<i class="sk b"></i></div><i class="flick"></i>'
                   f'<div class="tt"><em>{E(sub)}</em><b>{E(title)}</b><i class="rule"></i></div></div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .strip",{{x:0}},{{x:-1500,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .flick",{{opacity:0}},{{opacity:"random(0.02,0.12)",duration:.06,repeat:{int(dur / .06)},yoyo:true,ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .tt em",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5}},{t0 + title_at:.3f});'
                  f'tl.fromTo("#{eid} .tt b",{{opacity:0,y:60,letterSpacing:"0.3em"}},{{opacity:1,y:0,letterSpacing:"0.04em",duration:.8,ease:"power3.out"}},{t0 + title_at + .2:.3f});'
                  f'tl.fromTo("#{eid} .rule",{{scaleX:0}},{{scaleX:1,duration:.6,ease:"power2.out"}},{t0 + title_at + .6:.3f});')


TEMPLATES = [dp_wire, dp_parallax, dp_kinetic, dp_row, dp_vote, dp_reel]

OWN_CSS = r"""
.dpgr{position:absolute;inset:-50%;opacity:.08;pointer-events:none;background-image:radial-gradient(#fff 1px,transparent 1.3px);background-size:4px 4px;animation:dpg .3s steps(3) infinite;z-index:5}
@keyframes dpg{0%{transform:translate(0,0)}50%{transform:translate(-6px,3px)}100%{transform:translate(4px,-5px)}}
.dpvig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,transparent 45%,rgba(0,0,0,.78));z-index:5}
.c,.ic{display:inline-block}
.kk{position:absolute;left:0;right:0;top:110px;text-align:center;font-family:'CourierP';font-size:30px;letter-spacing:.32em;color:#a39a8f;z-index:6}
.dpwire{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,#26211c,#0a0908 75%);overflow:hidden}
.dpwire .strip{position:absolute;left:290px;width:1340px;top:150px;min-height:760px;padding:70px 90px;box-sizing:border-box;background:linear-gradient(#efe4c8,#e6d8b6);
 box-shadow:0 40px 90px rgba(0,0,0,.7);font-family:'CourierP';color:#24201b;
 background-image:radial-gradient(circle at 26px 30px,#0a0908 9px,transparent 10px),radial-gradient(circle at calc(100% - 26px) 30px,#0a0908 9px,transparent 10px),linear-gradient(#efe4c8,#e2d3ae);
 background-size:100% 60px,100% 60px,100% 100%;background-repeat:repeat-y,repeat-y,no-repeat}
.dpwire .hd{font-size:26px;letter-spacing:.2em;color:#6b5f4f;border-bottom:2px dashed #b7a78a;padding-bottom:16px;margin-bottom:40px}
.dpwire .fl{position:absolute;right:90px;top:56px;font-style:normal;font-family:'Anton';font-size:44px;letter-spacing:.12em;color:#fff;background:#E0281F;padding:4px 22px}
.dpwire p{margin:0 0 26px;font-size:92px;font-weight:700;line-height:1.05;letter-spacing:.02em}
.dpwire p.l0{font-family:'Anton';font-size:210px;color:#E0281F;letter-spacing:.04em}
.dpwire .wave{position:absolute;left:400px;bottom:60px;width:1120px;height:90px}
.dpwire .wave i{position:absolute;bottom:0;width:8px;height:90px;background:#E0281F;border-radius:4px;transform-origin:50% 100%;opacity:.85}
.dppx{position:absolute;inset:0;background:#000;overflow:hidden}
.dppx .bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) blur(9px) brightness(.45)}
.dppx .glow{position:absolute;left:55%;top:-10%;width:900px;height:900px;border-radius:50%;background:radial-gradient(circle,rgba(255,196,120,.32),transparent 65%)}
.dppx .cut{position:absolute;left:330px;bottom:-40px;height:980px;filter:grayscale(1) contrast(1.15) brightness(1.05) drop-shadow(0 30px 60px rgba(0,0,0,.8))}
.dppx .clk{position:absolute;right:150px;top:150px;width:250px;height:250px;z-index:6}
.dppx .clk .rim{fill:rgba(240,232,214,.94);stroke:#1a1714;stroke-width:6}.dppx .clk .tk{stroke:#1a1714;stroke-width:5}
.dppx .clk .hh{stroke:#1a1714;stroke-width:9;stroke-linecap:round}.dppx .clk .mh{stroke:#E0281F;stroke-width:5;stroke-linecap:round}.dppx .clk .ax{fill:#1a1714}
.dppx .st{position:absolute;left:110px;top:100px;font-family:'CourierP';font-size:32px;letter-spacing:.14em;color:#f2ede4;background:rgba(0,0,0,.55);padding:10px 18px;z-index:6}
.dppx .tt{position:absolute;left:1180px;right:100px;bottom:150px;z-index:6}
.dppx .tt b{display:block;font-family:'DMSerif';font-weight:400;font-size:96px;line-height:1.02;color:#fff;text-shadow:0 6px 40px rgba(0,0,0,.7)}
.dppx .tt em{display:inline-block;margin-top:22px;font-style:normal;font-family:'InterV';font-weight:700;font-size:30px;letter-spacing:.2em;text-transform:uppercase;color:#fff;background:#E0281F;padding:8px 16px}
.dpkin{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#1f1b18,#060505 75%);overflow:hidden}
.dpkin .doc{position:absolute;left:50%;top:50%;width:1300px;margin:-900px 0 0 -650px;filter:grayscale(1) blur(5px) brightness(.5);opacity:.32}
.dpkin .sn{position:absolute;left:160px;right:160px;top:400px;text-align:center;font-family:'CourierP';font-weight:700;font-size:96px;line-height:1.5;color:#f3eee6;z-index:6}
.dpkin .k{position:relative;display:inline-block}
.dpkin .k svg{position:absolute;left:-8px;right:-8px;top:38%;width:calc(100% + 16px);height:40px;overflow:visible}
.dpkin .k path{fill:none;stroke:#E0281F;stroke-width:5;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0}
.dpkin .ink{position:absolute;left:30px;top:88%;line-height:1;font-family:'IndieF';font-weight:400;font-size:110px;color:#E0281F;white-space:nowrap;transform:rotate(-5deg)}
.dpkin .sl{position:absolute;left:0;right:0;top:340px;text-align:center;font-family:'Anton';font-weight:400;font-size:340px;line-height:1;color:#E0281F;letter-spacing:.03em;text-shadow:0 20px 90px rgba(224,40,31,.5);opacity:0;z-index:7}
.dprow{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 60%,#13202a,#05080b 75%);overflow:hidden}
.dprow .water{position:absolute;left:-10%;right:-10%;top:420px;height:700px;background:repeating-linear-gradient(-8deg,rgba(255,255,255,.035) 0 2px,transparent 2px 26px)}
.dprow .sp{position:absolute;width:300px;z-index:2}.dprow .hull{--c:#d9d3c8;transform-origin:50% 100%}
.dprow .hull svg{width:300px;height:70px;display:block}.dprow .hull .h,.dprow .hull .s{fill:var(--c)}.dprow .hull .g{stroke:var(--c);stroke-width:4}
.dprow .sp span{display:block;margin-top:8px;font-family:'CourierP';font-size:24px;letter-spacing:.12em;color:#b9b2a7}
.dprow .grid{position:absolute;left:250px;top:330px;opacity:0}
.dprow .grid i{position:absolute;left:0;top:0;height:100%;background-size:15px 15px}
.dprow .g0{width:100%;background-image:radial-gradient(circle,rgba(255,255,255,.18) 3.2px,transparent 3.8px)}
.dprow .g1{width:0;overflow:hidden;background-image:radial-gradient(circle,#E0281F 3.6px,transparent 4.2px)}
.dprow .cnt{position:absolute;left:250px;top:800px;display:flex;align-items:baseline;gap:30px;opacity:0}
.dprow .cnt b{font-family:'Anton';font-weight:400;font-size:190px;line-height:1;color:#fff}
.dprow .cnt span{font-family:'InterV';font-weight:800;font-size:54px;letter-spacing:.16em;text-transform:uppercase;color:#E0281F}
.dpvote{position:absolute;inset:0;background:radial-gradient(ellipse at 40% 50%,#221d18,#070605 75%);overflow:hidden}
.dpvote .d3{position:absolute;left:150px;top:170px;width:760px;height:900px;perspective:1600px}
.dpvote .pg{position:relative;width:640px;height:845px;overflow:hidden;box-shadow:30px 40px 90px rgba(0,0,0,.8);transform-origin:0 50%}
.dpvote .pg img{width:100%;display:block;filter:sepia(.3) contrast(1.05)}
.dpvote .sweep{position:absolute;top:0;bottom:0;width:260px;background:linear-gradient(90deg,transparent,rgba(255,250,235,.45),transparent);transform:skewX(-14deg)}
.dpvote .sp{position:absolute;left:70px;top:420px;padding:10px 30px;border:10px solid #C8201A;border-radius:12px;font-family:'Anton';font-weight:400;font-size:110px;letter-spacing:.08em;color:#C8201A;opacity:0}
.dpvote .tal{position:absolute;left:1020px;top:280px}
.dpvote .t{margin-bottom:70px;opacity:0}.dpvote .t span{display:block;font-family:'CourierP';font-size:34px;letter-spacing:.3em;color:#a39a8f}
.dpvote .t b{display:flex;align-items:baseline;gap:26px;font-family:'Anton';font-weight:400;font-size:200px;line-height:1;color:#fff}
.dpvote .t b i{font-style:normal}.dpvote .t b em{font-style:normal;color:#6a625a}.dpvote .t .n{color:#E0281F}
.dpvote .t s{text-decoration:none;font-family:'InterV';font-weight:700;font-size:24px;letter-spacing:.3em;color:#6f675f}
.dpreel{position:absolute;inset:0;background:#070606;overflow:hidden}
.dpreel .strip{position:absolute;left:-40px;top:150px;height:520px;display:flex;align-items:center;gap:22px;padding:0 40px;background:#141210;transform:rotate(-3deg)}
.dpreel .sk{position:absolute;left:0;right:0;height:40px;background-image:radial-gradient(ellipse 12px 9px at 50% 50%,#070606 98%,transparent);background-size:46px 40px}
.dpreel .sk.t{top:6px}.dpreel .sk.b{bottom:6px}
.dpreel .f{position:relative;flex:none;width:560px;height:400px;overflow:hidden}.dpreel .f img{width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.2) brightness(.9)}
.dpreel .f s{position:absolute;right:10px;bottom:6px;text-decoration:none;font-family:'CourierP';font-size:22px;color:#d8cfbf}
.dpreel .flick{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none;z-index:4}
.dpreel .tt{position:absolute;left:0;right:0;top:720px;text-align:center;z-index:6}
.dpreel .tt em{display:block;font-style:normal;font-family:'CourierP';font-size:36px;letter-spacing:.3em;color:#cfc6b8;text-transform:uppercase}
.dpreel .tt b{display:block;font-family:'Anton';font-weight:400;font-size:190px;line-height:1.05;color:#fff;letter-spacing:.04em}
.dpreel .rule{display:block;margin:10px auto 0;width:520px;height:10px;background:#E0281F}
"""


def _borrowed():
    """the intro devices come from our other styles (year scrub, arc map, polaroid)"""
    from studio import motion as M
    out = ""
    for t in ("documentary", "carinvest"):
        th = M.THEMES.get(t)
        if th:
            out += th["css"].replace("__A__", th["accent"])
    return out + ".cimap{filter:brightness(1.9) contrast(1.1)}"


def _faces():
    from studio import motion as M
    f = [("DMSerif", "DMSerifDisplay-Regular.ttf", "400"), ("CourierP", "CourierPrime-Bold.ttf", "700"), ("InterV", "Inter.ttf", "100 900"),
         ("Anton", "Anton-Regular.ttf", "400"), ("IndieF", "IndieFlower-Regular.ttf", "400")]
    for t in ("documentary", "carinvest"):
        for face in (M.THEMES.get(t) or {}).get("faces", []):
            if face[0] not in [x[0] for x in f]:
                f.append(face)
    return f


class _LazyTheme(dict):
    def __missing__(self, k):
        if k == "css":
            self["css"] = _borrowed() + OWN_CSS; return self["css"]
        if k == "faces":
            self["faces"] = _faces(); return self["faces"]
        raise KeyError(k)

    def get(self, k, d=None):
        try:
            return self[k]
        except KeyError:
            return d


THEME = _LazyTheme(accent=RED, hl_h="100%")

STYLE = {
    "name": "Dispatch",
    "niche": "History / WW2 / turning points",
    "tagline": "1940s newsroom: teletype flashes, parallax archive photos, red-pen corrections, Battleship-Row silhouettes, stamps, newsreel.",
    "description": "History turning points told like a wire service: a year scrub and an arc map set the scene, a teletype strip flashes the "
                   "news, archive photos come alive in 2.5D with a period clock, key sentences type in and get corrected with a red pen and a "
                   "handwritten word that slams in, ships and every life lost are counted visually, the real document gets its vote tally "
                   "and a rubber stamp, and a newsreel strip closes the story.",
    "templates": ["Year scrub", "Teletype flash", "Arc map", "Parallax photo + clock", "Red-pen sentence", "Battleship row + dot grid",
                  "Vote + stamp", "Newsreel close"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "2-5",
    "planner": """STYLE: DISPATCH (history turning points, 1940s newsroom)
- year_scrub (date) -> dp_wire (the news) -> arc_map (who came from where) -> dp_parallax (scene + clock) -> dp_kinetic (key sentence,
  red-pen strike, ink word, slam) -> dp_row (losses: units + dot grid) -> dp_vote (the decision) -> dp_reel (closing title).
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    dp_wire(ctx, 0, 3.0, [("FLASH", .5), ("MAN WALKS ON MOON", 1.1)], header="WIRE  ·  JULY 20 1969")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 3.0))
