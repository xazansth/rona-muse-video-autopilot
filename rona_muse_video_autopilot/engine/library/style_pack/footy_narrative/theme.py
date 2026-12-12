"""Footy Narrative - our own football storytelling style (library/style_pack/footy_narrative/theme.py, built-in style pack), 2026-10-18.
A football narrative documentary look: archive match footage under a warm red-black grade with a heavy vignette and grain, slow
push-ins, condensed GOLD kinetic titles with glow over the footage, the player cut out and isolated on black under a spotlight
(rim glow, huge outlined word behind), a framed handwritten letter, white web-news HEADLINE pages from invented outlets
(THE TERRACE, MATCHDAY POST, ...), red REJECTED stamps that slam and pile up, and a closing gold quote card on a dark photo.
Templates fn_<what>(ctx, t0, dur, ...). Reference look only: never a reference channel's footage, name, outlets or logos.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re

ID = "footy_narrative"
HERE = os.path.dirname(os.path.abspath(__file__))
GOLD = "#F2C14E"
RED = "#D3281E"


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _fx(vig=True):
    return '<i class="fngrade"></i><i class="fngr"></i>' + ('<i class="fnvig"></i>' if vig else "")


def _chars(text, cls="c"):
    """letters grouped per word, so a line only breaks between words (letters are inline-blocks)"""
    return " ".join('<span style="display:inline-block;white-space:nowrap">' + "".join(f'<span class="{cls}">{E(ch)}</span>' for ch in w)
                    + "</span>" for w in str(text).split(" ") if w)


def _vid(ctx, src, t0, dur, track=12, cls="fnv", start=0.0):
    rel = ctx.media(src)
    if str(src).lower().endswith((".mp4", ".mov", ".webm")):
        vid = ctx.uid("fnv")
        return vid, (f'<video id="{vid}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                     f'data-media-start="{start}" data-volume="0" muted playsinline src="{rel}"></video>')
    iid = ctx.uid("fni")
    return iid, f'<img id="{iid}" class="{cls}" src="{rel}"/>'


def _out(ctx, eid, t_end, d=.22):
    ctx.js.append(f'tl.to("#{eid}",{{opacity:0,duration:{d}}},{t_end - d:.3f});')


def _type(sel, t, n, span=.6):
    per = min(.05, span / max(n, 1))
    return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:.01,stagger:{per:.4f}}},{t:.3f});'


# ------------------------------------------------------------------ FOOTAGE: graded archive clip + slow push-in
def fn_footage(ctx, t0, dur, src, push=(1.03, 1.13), drift=(0, 0), mono=False, start=0.0, origin="50% 45%"):
    """full-frame match footage under the warm red-black grade, vignette and grain, slow push-in (push=(from, to) scale,
    drift=(x from, x to) px); mono=True drains it to a cold black-and-white (for rejection beats)"""
    vid, v = _vid(ctx, src, t0, dur, 12, "fnv" + (" mono" if mono else ""), start)
    eid = ctx.clip(f'<div class="fnfoot">{v}{_fx()}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{vid}",{{scale:{push[0]},x:{drift[0]},transformOrigin:"{origin}"}},'
                  f'{{scale:{push[1]},x:{drift[1]},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    return eid


# ------------------------------------------------------------------ GOLD: kinetic condensed gold caps with glow
def fn_gold(ctx, t0, dur, text, at=.1, sub="", sub_at=None, y=470, size=210, count=None, count_dur=.9, below="", below_at=None):
    """gold condensed caps assemble letter by letter on the voice (blur + drop), a light streak flares behind, slow grow, glow.
    sub = small spaced caps line above; below = small cream line under; count=(from, to) turns '{n}' in text into a count-up"""
    if count and "{n}" in text:
        pre, post = text.split("{n}")
        w = int(len(str(count[1])) * size * .54 + (len(f"{count[1]:,}") - len(str(count[1]))) * size * .2)   # digits + commas (Anton)
        from studio import vlang as VL                  # (its first figure the video's own way, as its count: 2026-11-15)
        n0 = VL.num(count[0]) if isinstance(count[0], int) else f"{count[0]:,}"
        body = _chars(pre) + f'<span class="c num" style="width:{w}px">{n0}</span>' + _chars(post)
    else:
        body = _chars(text)
    eid = ctx.clip(f'<i class="fnshade" style="top:{y - 160}px"></i><div class="fngold" style="top:{y}px"><i class="flare"></i><em class="sb">{_chars(sub, "s")}</em>'
                   f'<b class="tx" style="font-size:{size}px">{body}</b><s class="bl">{_chars(below, "s")}</s></div>', t0, dur, 20)
    a = t0 + at
    js = (f'tl.fromTo("#{eid} .tx .c",{{y:70,opacity:0,scale:1.35,filter:"blur(10px)"}},{{y:0,opacity:1,scale:1,filter:"blur(0px)",duration:.5,'
          f'stagger:{min(.045, .5 / max(len(text), 1)):.3f},ease:"power3.out"}},{a:.3f});'
          f'tl.fromTo("#{eid} .flare",{{scaleX:0,opacity:0}},{{scaleX:1,opacity:1,duration:.5,ease:"power2.out"}},{a + .05:.3f});'
          f'tl.to("#{eid} .flare",{{opacity:.35,duration:.6}},{a + .6:.3f});'
          f'tl.fromTo("#{eid} .tx",{{scale:1}},{{scale:1.06,duration:{max(dur - at, .3):.2f},ease:"none"}},{a:.3f});')
    if sub:
        js += _type(f"#{eid} .sb .s", t0 + (sub_at if sub_at is not None else max(at - .25, 0)), len(sub), .35)
    if below:
        js += (f'tl.fromTo("#{eid} .bl .s",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.3,stagger:.015}},'
               f'{t0 + (below_at if below_at is not None else at + .5):.3f});')
    if count:
        js += (f'(function(){{const e=document.querySelector("#{eid} .num");const o={{v:{count[0]}}};tl.to(o,{{v:{count[1]},duration:{count_dur},'
               f'ease:"power2.out",onUpdate:function(){{e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{a:.3f});}})();')
    js += f'tl.fromTo("#{eid} .fnshade",{{opacity:0}},{{opacity:1,duration:.4}},{max(a - .3, t0):.3f});tl.to("#{eid} .fngold,#{eid} .fnshade",{{opacity:0,duration:.25}},{t0 + dur - .25:.3f});'
    ctx.js.append(js)
    return eid


# ------------------------------------------------------------------ CUTOUT: player isolated on black, spotlight + rim glow
def fn_cutout(ctx, t0, dur, png, name, kicker="", tag="", bgword="", glow=("#E0A33A", "#B3261E"), at=(.15, .35, .7), side="right",
              mono=False):
    """the player cut-out stands in a spotlight on pure black: a coloured rim glow (glow=(left, right) colours), a huge outlined
    word drifting behind, dust in the beam; kicker / gold name / tag reveal at at=(kicker, name, tag) seconds"""
    src = ctx.media(png)
    dust = "".join(f'<i style="left:{(k * 137) % 900 + 40}px;top:{(k * 263) % 900 + 60}px;width:{2 + k % 3}px;height:{2 + k % 3}px"></i>' for k in range(16))
    eid = ctx.clip(f'<div class="fncut {side}{" mono" if mono else ""}"><i class="beam"></i><b class="bgw">{E(bgword)}</b>'
                   f'<i class="gl" style="background:radial-gradient(circle,{glow[0]}88,transparent 62%)"></i>'
                   f'<i class="gr" style="background:radial-gradient(circle,{glow[1]}88,transparent 62%)"></i>'
                   f'<div class="pw"><img class="halo" src="{src}"/><img class="pl" src="{src}"/><div class="dust">{dust}</div></div>'
                   f'<div class="nm"><em>{_chars(kicker, "s")}</em><b>{_chars(name)}</b><s>{E(tag)}</s></div>{_fx()}</div>', t0, dur, 10)
    ka, na, ta = (t0 + x for x in at)
    ctx.js.append(f'tl.fromTo("#{eid} .pw",{{y:90,opacity:0,scale:1.06}},{{y:0,opacity:1,scale:1,duration:1.0,ease:"power3.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .pw",{{scale:1.06,duration:{dur - 1:.2f},ease:"none"}},{t0 + 1:.3f});'
                  f'tl.fromTo("#{eid} .halo",{{opacity:.25}},{{opacity:.7,duration:.9,yoyo:true,repeat:{max(int(dur / .9), 1)},ease:"sine.inOut"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .bgw",{{x:-80,opacity:0}},{{x:60,opacity:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .beam",{{opacity:0}},{{opacity:1,duration:.5}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .gl,#{eid} .gr",{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:1.2,ease:"power2.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .dust i",{{y:0}},{{y:-120,x:"random(-30,30)",duration:{dur:.2f},ease:"none",stagger:.05}},{t0:.3f});'
                  + _type(f"#{eid} .nm em .s", ka, len(kicker), .4)
                  + f'tl.fromTo("#{eid} .nm b .c",{{y:60,opacity:0,filter:"blur(8px)"}},{{y:0,opacity:1,filter:"blur(0px)",duration:.45,stagger:.035,ease:"power3.out"}},{na:.3f});'
                  f'tl.fromTo("#{eid} .nm s",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4,ease:"power2.out"}},{ta:.3f});')
    _out(ctx, eid, t0 + dur, .15)
    return eid


# ------------------------------------------------------------------ LETTER: framed handwritten letter, red underline, stamp
def _hand(text, k):
    out = ""
    for n, part in enumerate(re.split(r"\[\[|\]\]", text)):
        if n % 2:
            out += (f'<span class="hl">{_chars(part)}<svg viewBox="0 0 100 12" preserveAspectRatio="none">'
                    f'<path d="M1 7 C20 3 40 10 60 6 S90 4 99 8" pathLength="1"/></svg></span>')
        else:
            out += _chars(part)
    return f'<p class="l{k}">{out}</p>'


def fn_letter(ctx, t0, dur, lines, head="", sign="", kicker="", strike_at=None, stamp="", stamp_at=None, date=""):
    """a handwritten letter in a heavy dark frame with a gold fillet, lit by a warm lamp; each line writes itself on the voice
    (lines: [(text, at)], [[words]] get a red pen underline at strike_at), then a red stamp thumps onto the page"""
    ls = "".join(_hand(t, k) for k, (t, _) in enumerate(lines))
    eid = ctx.clip(f'<div class="fnlet"><i class="lamp"></i><div class="kk">{_chars(kicker, "s")}</div>'
                   f'<div class="frm"><div class="pp"><div class="hd"><span>{E(head)}</span><span>{E(date)}</span></div>{ls}'
                   f'<div class="sg">{_chars(sign)}</div><b class="stp">{E(stamp)}</b></div></div>{_fx()}</div>', t0, dur, 10)
    js = (f'tl.fromTo("#{eid} .frm",{{scale:.94,rotation:-3,y:70,opacity:0}},{{scale:1,rotation:-1.2,y:0,opacity:1,duration:.7,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .frm",{{scale:1.12,rotation:.4,y:-30,duration:{dur - .7:.2f},ease:"none"}},{t0 + .7:.3f});'
          + _type(f"#{eid} .kk .s", t0 + .1, len(kicker), .4))
    for k, (t, at) in enumerate(lines):
        js += _type(f"#{eid} .l{k} .c", t0 + at, len(t), min(.8, .032 * len(t)))
    if sign:
        js += _type(f"#{eid} .sg .c", t0 + lines[-1][1] + .5, len(sign), .4)
    if strike_at is not None:
        js += (f'tl.set("#{eid} .hl path",{{opacity:1}},{t0 + strike_at:.3f});'
               f'tl.to("#{eid} .hl path",{{strokeDashoffset:0,duration:.35,ease:"power1.inOut"}},{t0 + strike_at:.3f});'
               f'tl.to("#{eid} .hl .c",{{color:"{RED}",duration:.2}},{t0 + strike_at:.3f});')
    if stamp:
        sa = t0 + (stamp_at if stamp_at is not None else dur - 1)
        js += (f'tl.fromTo("#{eid} .stp",{{scale:2.8,opacity:0,rotation:-24}},{{scale:1,opacity:.9,rotation:-14,duration:.2,ease:"power4.in"}},{sa:.3f});'
               f'tl.fromTo("#{eid} .frm",{{x:0}},{{x:10,duration:.04,repeat:5,yoyo:true}},{sa + .2:.3f});')
    ctx.js.append(js)
    return eid


fn_letter.items_at = lambda tp, t0: [(x[0], t0 + float(x[1])) for x in tp.get("lines") or ()]   # (its lines write on their own
#   "at": one after its shot's end holds the letter over the next shot - studio/tplsync.py late, 2026-11-23)


# ------------------------------------------------------------------ HEADLINE: white web-news page from an invented outlet
NAV = ["Football", "Transfers", "Championship", "Premier League", "Europe", "Opinion"]


def fn_headline(ctx, t0, dur, outlet, headline, photo, section="FOOTBALL", date="", author="", layout="stack", mark="serif",
                badge="", badge_at=None, caption="", hl_at=.25):
    """an online news article (invented outlet wordmark, nav bar, red section tag, bold headline, byline, big photo or video
    below); the page rises in, the headline lands word by word, the camera pushes down onto the photo; optional gold seal
    badge pops onto the photo at badge_at. layout 'stack' (headline over photo) or 'split' (photo left, headline right)"""
    pid, ph = _vid(ctx, photo, t0, dur, 12, "ph")
    words = "".join(f'<span class="w">{E(w)}</span> ' for w in headline.split())
    nav = "".join(f"<span>{E(n)}</span>" for n in NAV)
    bd = f'<b class="bdg"><span>{E(badge)}</span></b>' if badge else ""
    cap = f'<div class="cap">{E(caption)}</div>' if caption else ""
    eid = ctx.clip(f'<div class="fnnews {layout}"><div class="pg"><div class="top"><b class="mk {mark}">{E(outlet)}</b><nav>{nav}</nav></div>'
                   f'<div class="art"><div class="tx"><em class="sec">{E(section)}</em><h1>{words}</h1><i class="ul"></i>'
                   f'<div class="by"><b>{E(author)}</b><span>{E(date)}</span></div></div>'
                   f'<div class="pf"><div class="pi">{ph}</div>{bd}{cap}</div></div></div>'
                   f'<i class="fnvig soft"></i><i class="fngr"></i></div>', t0, dur, 10)
    ty = -150 if layout == "stack" else -20
    js = (f'tl.fromTo("#{eid} .pg",{{y:120,opacity:0,scale:.97}},{{y:0,opacity:1,scale:1,duration:.55,ease:"power3.out"}},{t0:.3f});'
          f'tl.to("#{eid} .pg",{{y:{ty},scale:1.09,duration:{dur - .55:.2f},ease:"sine.inOut"}},{t0 + .55:.3f});'
          f'tl.fromTo("#{eid} h1 .w",{{y:26,opacity:0}},{{y:0,opacity:1,duration:.3,stagger:.05,ease:"power2.out"}},{t0 + hl_at:.3f});'
          f'tl.fromTo("#{eid} .ul",{{scaleX:0}},{{scaleX:1,duration:.6,ease:"power2.out"}},{t0 + hl_at + .35:.3f});'
          f'tl.fromTo("#{pid}",{{scale:1.12}},{{scale:1.0,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if badge:
        ba = t0 + (badge_at if badge_at is not None else dur * .5)
        js += f'tl.fromTo("#{eid} .bdg",{{scale:2.4,opacity:0,rotation:-30}},{{scale:1,opacity:1,rotation:-8,duration:.32,ease:"back.out(1.8)"}},{ba:.3f});'
    ctx.js.append(js)
    return eid


# ------------------------------------------------------------------ STAMP: red REJECTED stamps slam and pile up
def fn_stamp(ctx, t0, dur, word, ats, spots=((960, 520, -8, 1.0),)):
    """one red rubber stamp per time in ats (seconds from t0), each at spots[k] = (centre x, centre y, rotation, scale); a red
    flash and a shake on every hit; the earlier stamps stay"""
    st = "".join(f'<b class="st s{k}" style="left:{spots[k % len(spots)][0]}px;top:{spots[k % len(spots)][1]}px"><span>{E(word)}</span></b>' for k in range(len(ats)))
    eid = ctx.clip(f'<div class="fnstk"><i class="rf"></i>{st}</div>', t0, dur, 20)
    js = ""
    for k, a in enumerate(ats):
        x, y, r, s = spots[k % len(spots)]
        js += (f'tl.fromTo("#{eid} .s{k}",{{xPercent:-50,yPercent:-50,scale:{s * 2.6},opacity:0,rotation:{r - 14}}},'
               f'{{xPercent:-50,yPercent:-50,scale:{s},opacity:.94,rotation:{r},duration:.16,ease:"power4.in"}},{t0 + a:.3f});'
               f'tl.fromTo("#{eid} .rf",{{opacity:.45}},{{opacity:0,duration:.35}},{t0 + a + .16:.3f});'
               f'tl.fromTo("#{eid} .fnstk",{{x:0,y:0}},{{x:14,y:-6,duration:.04,repeat:5,yoyo:true}},{t0 + a + .16:.3f});')
        if k:
            js += f'tl.to("#{eid} .s{k - 1}",{{opacity:.55,duration:.2}},{t0 + a:.3f});'
    ctx.js.append(js)
    return eid


# ------------------------------------------------------------------ QUOTE: closing gold quote card on a dark photo
def fn_quote(ctx, t0, dur, bg, words, pre="", attrib="", attrib_at=None):
    """the photo / clip sits dark and blurred on the right, a gold glow pools behind the quote; the quote's words light up from dim
    to gold on the voice (words: [(word, at)]); pre = a small cream line above, attrib = small source line under"""
    vid, v = _vid(ctx, bg, t0, dur, 12, "qv")
    ws = "".join(f'<span class="w w{k}">{E(w)}</span> ' for k, (w, _) in enumerate(words))
    eid = ctx.clip(f'<div class="fnq">{v}<i class="qd"></i><i class="qg"></i><div class="qb"><em class="pre">{E(pre)}</em>'
                   f'<b class="qm">&ldquo;</b><div class="qt">{ws}</div><s class="qa">{E(attrib)}</s></div>{_fx()}</div>', t0, dur, 10)
    js = (f'tl.fromTo("#{vid}",{{scale:1.18,x:60}},{{scale:1.06,x:-20,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .qg",{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:1.4,ease:"power2.out"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .pre,#{eid} .qm",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5,stagger:.1}},{t0 + .05:.3f});'
          f'tl.fromTo("#{eid} .qt .w",{{opacity:0,y:30}},{{opacity:.16,y:0,duration:.2,stagger:.03}},{t0 + .05:.3f});')
    for k, (_, at) in enumerate(words):
        at = max(at, .05 + .03 * k + .21)
        js += f'tl.to("#{eid} .w{k}",{{opacity:1,color:"{GOLD}",textShadow:"0 0 40px rgba(242,193,78,.75)",duration:.25}},{t0 + at:.3f});'
    if attrib:
        js += f'tl.fromTo("#{eid} .qa",{{opacity:0}},{{opacity:1,duration:.5}},{t0 + (attrib_at if attrib_at is not None else dur - 1.6):.3f});'
    js += f'tl.fromTo("#{eid} .qb",{{scale:1}},{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
    ctx.js.append(js)
    return eid


# ------------------------------------------------------------------ FLASH: warm film flash on a cut
def fn_flash(ctx, t, d=.28, color="255,214,160"):
    eid = ctx.clip(f'<i class="fnflash" style="background:radial-gradient(ellipse at 50% 50%,rgba({color},1),rgba({color},.55) 70%)"></i>', t - d / 2, d, 30)
    ctx.js.append(f'tl.fromTo("#{eid} .fnflash",{{opacity:0}},{{opacity:.85,duration:{d * .35:.3f},yoyo:true,repeat:1,ease:"power2.out"}},{t - d / 2:.3f});')


TEMPLATES = [fn_footage, fn_gold, fn_cutout, fn_letter, fn_headline, fn_stamp, fn_quote, fn_flash]

CSS = r"""
.fngr{position:absolute;inset:-50%;opacity:.09;pointer-events:none;background-image:radial-gradient(#fff 1px,transparent 1.3px);background-size:4px 4px;animation:fng .3s steps(3) infinite;z-index:5}
@keyframes fng{0%{transform:translate(0,0)}50%{transform:translate(-6px,3px)}100%{transform:translate(4px,-5px)}}
.fnvig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 46%,transparent 38%,rgba(20,0,0,.55) 68%,rgba(0,0,0,.95) 100%);z-index:5}
.fnvig.soft{background:radial-gradient(ellipse at 50% 46%,transparent 55%,rgba(0,0,0,.45) 100%)}
.fngrade{position:absolute;inset:0;pointer-events:none;z-index:4;background:linear-gradient(180deg,rgba(90,10,6,.22),rgba(40,4,2,.05) 40%,rgba(90,10,6,.3))}
.fnfoot{position:absolute;inset:0;background:#000;overflow:hidden}
.fnfoot video,.fnq video{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}
.fnv{filter:sepia(.32) saturate(1.3) contrast(1.16) brightness(.8) hue-rotate(-10deg)}
.fnv.mono{filter:grayscale(1) contrast(1.35) brightness(.72)}
.fnshade{position:absolute;left:160px;right:160px;height:620px;background:radial-gradient(ellipse 50% 45% at 50% 50%,rgba(8,2,1,.62),transparent 100%);opacity:0}
.fngold{position:absolute;left:0;right:0;text-align:center;filter:drop-shadow(0 0 22px rgba(242,170,50,.55)) drop-shadow(0 8px 30px rgba(0,0,0,.85))}
.fngold .flare{position:absolute;left:260px;right:260px;top:58%;height:6px;border-radius:6px;background:radial-gradient(ellipse at 50% 50%,rgba(255,236,190,1),rgba(242,170,50,.6) 35%,transparent 70%);opacity:0}
.fngold .sb{display:block;font-style:normal;font-family:'InterV';font-weight:700;font-size:34px;letter-spacing:.42em;color:#f3e6cf;margin-bottom:6px;text-shadow:0 2px 12px #000}
.fngold .tx{display:inline-block;font-family:'Anton';font-weight:400;line-height:1.02;letter-spacing:.03em;white-space:nowrap}
.fngold .tx .c,.fngold .num{display:inline-block;background:linear-gradient(180deg,#FFF1C2 0%,#F6CF62 42%,#D9952A 72%,#A8641A 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.fngold .num{text-align:center}
.fngold .bl{display:block;text-decoration:none;margin-top:14px;font-family:'InterV';font-weight:600;font-size:36px;letter-spacing:.24em;color:#efe2cc;text-shadow:0 2px 14px #000}
.fngold .s{display:inline-block}
.fncut{position:absolute;inset:0;background:radial-gradient(ellipse at 62% 30%,#1c1310,#050404 55%,#000 80%);overflow:hidden}
.fncut .beam{position:absolute;left:50%;top:-300px;width:1300px;height:1500px;margin-left:-200px;background:radial-gradient(ellipse 34% 60% at 50% 0%,rgba(255,226,170,.22),transparent 70%)}
.fncut .bgw{position:absolute;left:-200px;right:-200px;top:170px;text-align:center;font-family:'Anton';font-weight:400;font-size:520px;line-height:1;letter-spacing:.06em;color:transparent;-webkit-text-stroke:3px rgba(242,193,78,.28);white-space:nowrap}
.fncut .gl,.fncut .gr{position:absolute;width:1100px;height:1100px;top:60px;border-radius:50%}
.fncut .gl{left:600px}.fncut .gr{left:1080px}
.fncut .pw{position:absolute;left:880px;bottom:-30px;height:1040px;width:1000px;transform-origin:50% 100%}
.fncut.left .pw{left:80px}.fncut.left .gl{left:-200px}.fncut.left .gr{left:300px}
.fncut .pl,.fncut .halo{position:absolute;left:50%;bottom:0;height:1040px;transform:translateX(-50%)}
.fncut .pl{filter:contrast(1.12) saturate(.9) brightness(.96) drop-shadow(0 0 3px rgba(255,220,160,.55)) drop-shadow(0 0 40px rgba(242,170,60,.35))}
.fncut.mono .pl{filter:grayscale(1) contrast(1.2) drop-shadow(0 0 3px rgba(255,255,255,.5))}
.fncut .halo{filter:blur(34px) brightness(1.9) saturate(1.6);opacity:.4}
.fncut .dust{position:absolute;inset:0}.fncut .dust i{position:absolute;border-radius:50%;background:rgba(255,230,180,.75);filter:blur(1px)}
.fncut .nm{position:absolute;left:140px;bottom:190px;z-index:6;filter:drop-shadow(0 0 20px rgba(242,170,50,.45))}
.fncut.left .nm{left:auto;right:140px;text-align:right}
.fncut .nm em{display:block;font-style:normal;font-family:'InterV';font-weight:700;font-size:30px;letter-spacing:.4em;color:#e9dcc6;margin-bottom:10px}
.fncut .nm b{display:block;font-family:'Anton';font-weight:400;font-size:170px;line-height:1;letter-spacing:.02em}
.fncut .nm b .c{display:inline-block;background:linear-gradient(180deg,#FFF1C2,#F6CF62 45%,#C98425);-webkit-background-clip:text;background-clip:text;color:transparent}
.fncut .nm s{display:inline-block;margin-top:18px;text-decoration:none;font-family:'InterV';font-weight:800;font-size:34px;letter-spacing:.2em;color:#120c08;background:#F2C14E;padding:8px 20px}
.fncut .nm .s{display:inline-block}
.fnlet{position:absolute;inset:0;overflow:hidden;background:radial-gradient(ellipse at 50% 40%,#2a1712,#0b0605 60%,#000)}
.fnlet .lamp{position:absolute;left:300px;top:-200px;width:1300px;height:1000px;background:radial-gradient(ellipse,rgba(255,200,130,.18),transparent 65%)}
.fnlet .kk{position:absolute;left:0;right:0;top:56px;text-align:center;font-family:'InterV';font-weight:700;font-size:30px;letter-spacing:.42em;color:#F2C14E;z-index:6;text-shadow:0 0 18px rgba(242,170,50,.5)}
.fnlet .kk .s{display:inline-block}
.fnlet .frm{position:absolute;left:290px;top:120px;width:1340px;height:880px;padding:34px;background:linear-gradient(135deg,#3a0f0c,#1b0605 60%,#2c0b09);box-shadow:0 50px 120px rgba(0,0,0,.85),inset 0 0 0 2px #5a1a14}
.fnlet .pp{position:relative;width:100%;height:100%;padding:56px 80px;box-sizing:border-box;outline:3px solid #b58a3c;outline-offset:-14px;
 background:linear-gradient(180deg,#f3ead7,#e8dcc0);background-image:repeating-linear-gradient(180deg,transparent 0 90px,rgba(90,110,160,.22) 90px 92px),linear-gradient(180deg,#f3ead7,#e6d8ba);overflow:hidden}
.fnlet .hd{display:flex;justify-content:space-between;font-family:'CourierP';font-size:28px;letter-spacing:.2em;color:#7b6a52;border-bottom:2px solid #c8b48e;padding-bottom:10px;margin-bottom:26px}
.fnlet p{margin:0;font-family:'IndieF';font-size:74px;line-height:92px;color:#1d2a4a;white-space:nowrap}
.fnlet .c{display:inline-block}
.fnlet .hl{position:relative;display:inline-block}
.fnlet .hl svg{position:absolute;left:-6px;bottom:2px;width:calc(100% + 12px);height:18px;overflow:visible}
.fnlet .hl path{fill:none;stroke:#D3281E;stroke-width:5;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0}
.fnlet .sg{margin-top:6px;font-family:'IndieF';font-size:60px;color:#1d2a4a;text-align:right}
.fnlet .stp{position:absolute;left:110px;bottom:60px;padding:8px 26px;border:9px double #C8201A;border-radius:10px;font-family:'Anton';font-weight:400;font-size:96px;letter-spacing:.08em;color:#C8201A;opacity:0}
.fnnews{position:absolute;inset:0;background:#0b0807;overflow:hidden}
.fnnews .pg{position:absolute;left:150px;right:150px;top:40px;height:1500px;background:#fbfaf7;box-shadow:0 40px 120px rgba(0,0,0,.7);transform-origin:50% 20%}
.fnnews .top{display:flex;align-items:center;gap:60px;height:120px;padding:0 70px;border-bottom:1px solid #ddd8cf}
.fnnews .mk{font-weight:400;font-size:64px;color:#111;white-space:nowrap}
.fnnews .mk.serif{font-family:'DMSerif';letter-spacing:.01em}
.fnnews .mk.block{font-family:'Anton';letter-spacing:.04em;color:#fff;background:#B3121B;padding:4px 18px;font-size:50px}
.fnnews nav{display:flex;gap:34px;font-family:'InterV';font-weight:600;font-size:22px;color:#6b665e}
.fnnews .art{padding:60px 170px 0}
.fnnews .sec{display:inline-block;font-style:normal;font-family:'InterV';font-weight:800;font-size:22px;letter-spacing:.2em;color:#B3121B;margin-bottom:18px}
.fnnews h1{margin:0;font-family:'InterV';font-weight:800;font-size:92px;line-height:1.08;letter-spacing:-.015em;color:#111}
.fnnews h1 .w{display:inline-block}
.fnnews .ul{display:block;width:240px;height:8px;background:#F2C14E;margin:26px 0 20px;transform-origin:0 50%}
.fnnews .by{display:flex;gap:24px;font-family:'InterV';font-size:24px;color:#77716a}.fnnews .by b{color:#222;font-weight:700}
.fnnews .pf{position:relative;margin-top:40px;width:1280px;height:720px}
.fnnews .top nav{flex:1}
.fnnews .pi{position:absolute;inset:0;overflow:hidden;background:#000}
.fnnews .pi video,.fnnews .pi img{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover}
.fnnews .cap{position:absolute;left:0;top:732px;font-family:'InterV';font-size:20px;color:#8a847b}
.fnnews .bdg{position:absolute;right:-70px;top:-70px;width:250px;height:250px;border-radius:50%;display:flex;align-items:center;justify-content:center;
 background:radial-gradient(circle at 40% 35%,#FFE7A3,#F2C14E 45%,#B97A1E);box-shadow:0 20px 50px rgba(0,0,0,.5),inset 0 0 0 8px rgba(255,255,255,.35)}
.fnnews .bdg span{font-family:'Anton';font-weight:400;font-size:86px;color:#2a1605}
.fnnews.split .pg{height:1100px;transform-origin:50% 55%}
.fnnews.split .art{display:flex;flex-direction:row-reverse;gap:70px;padding:80px 90px 0}
.fnnews.split .tx{flex:1;padding-top:20px}.fnnews.split h1{font-size:72px}
.fnnews.split .pf{margin-top:0;width:780px;height:600px;flex:none}
.fnstk{position:absolute;inset:0}
.fnstk .rf{position:absolute;inset:0;background:radial-gradient(ellipse,rgba(211,40,30,.5),rgba(120,0,0,.85));opacity:0}
.fnstk .st{position:absolute;padding:10px 40px;border:12px solid #D3281E;border-radius:14px;opacity:0;box-shadow:0 0 0 4px rgba(211,40,30,.35),0 20px 60px rgba(0,0,0,.6);background:rgba(20,0,0,.25)}
.fnstk .st span{display:block;font-family:'Anton';font-weight:400;font-size:190px;line-height:1;letter-spacing:.06em;color:#E3342A;text-shadow:0 0 30px rgba(211,40,30,.6)}
.fnq{position:absolute;inset:0;background:#000;overflow:hidden}
.fnq .qv{filter:grayscale(.4) sepia(.3) brightness(.5) blur(2px) contrast(1.1)}
.fnq .qd{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.94) 0%,rgba(0,0,0,.8) 45%,rgba(0,0,0,.25) 100%)}
.fnq .qg{position:absolute;left:-200px;top:40px;width:1500px;height:1000px;background:radial-gradient(ellipse,rgba(242,193,78,.22),transparent 62%)}
.fnq .qb{position:absolute;left:170px;top:250px;width:1300px;z-index:6;transform-origin:0 50%}
.fnq .pre{display:block;font-style:normal;font-family:'InterV';font-weight:700;font-size:36px;letter-spacing:.3em;color:#e9dcc6;margin-bottom:10px}
.fnq .qm{display:block;font-family:'Anton';font-weight:400;font-size:220px;line-height:.8;height:120px;color:#F2C14E;text-shadow:0 0 40px rgba(242,193,78,.6)}
.fnq .qt{font-family:'BarlowC';font-weight:700;font-size:168px;line-height:.98;text-transform:uppercase;color:#e9dcc6}
.fnq .qt .w{display:inline-block}
.fnq .qa{display:block;text-decoration:none;margin-top:34px;font-family:'InterV';font-weight:700;font-size:28px;letter-spacing:.3em;color:#c9b48f}
.fnflash{position:absolute;inset:0;opacity:0}
"""


def _faces():
    return [("Anton", "Anton-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900"), ("DMSerif", "DMSerifDisplay-Regular.ttf", "400"),
            ("IndieF", "IndieFlower-Regular.ttf", "400"), ("CourierP", "CourierPrime-Bold.ttf", "700"), ("BarlowC", "BarlowCondensed-Bold.ttf", "700")]


THEME = {"accent": GOLD, "hl_h": "100%", "faces": _faces(), "css": CSS}

STYLE = {
    "name": "Footy Narrative",
    "niche": "Football stories / player rise documentaries",
    "tagline": "Warm red-black archive football, gold kinetic titles, the player cut out in a spotlight, news headlines, a framed letter.",
    "description": "Football player stories told like a narrative documentary: match footage under a warm red-black grade with grain, "
                   "vignette and slow push-ins; gold condensed titles that assemble on the voice (dates, clubs, fees with count-ups); the "
                   "player cut out and isolated on black in a spotlight with a rim glow; a framed handwritten letter for the turning point; "
                   "white web-news headline pages from invented outlets for every milestone; red REJECTED stamps that pile up; a gold "
                   "quote card to close.",
    "templates": ["Graded footage + push-in", "Gold kinetic title / count", "Spotlight cut-out", "Framed handwritten letter",
                  "News headline page", "Rejected stamps", "Gold quote close", "Warm flash"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "2-5",
    "planner": """STYLE: FOOTY NARRATIVE (football player stories, narrative documentary)
- Build as a timed scene list on the voice (words.json), every scene on its exact words. Footage = real match / training clips of
  the named player and club (rushes catalog), cropped clear of broadcaster logos and burned-in captions.
- fn_footage(src, push, drift, mono) on every footage line; mono=True for rejection beats.
- fn_gold(text, at, sub, below, count=(0, N) with '{n}' in text) over footage: dates, places, clubs, fees, trophies.
- fn_cutout(png, name, kicker, tag, bgword, glow) when the player is introduced or reaches a peak (cut-outs: studio.cutout).
- fn_letter(lines [(text, at)] with [[words]] underlined at strike_at, stamp) for a decision / rejection / letter.
- fn_headline(outlet, headline, photo, layout stack|split, mark serif|block, badge) for milestones: INVENTED outlets only
  (THE TERRACE, MATCHDAY POST, FULL-TIME GAZETTE, THE TOUCHLINE) - never real outlet names or logos.
- fn_stamp(word, ats, spots) over mono footage for repeated rejection; fn_quote(bg, words, pre, attrib) to close; fn_flash at chapter cuts.
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    clips = os.path.join(os.path.dirname(os.path.dirname(HERE)), "..", "projects", "olise", "s3", "clips")
    src = os.path.join(clips, "bayern.mp4")
    fn_footage(ctx, 0, 3.0, src)
    fn_gold(ctx, 0, 3.0, "{n} TITLES", count=(0, 35), sub="ONE CLUB")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 3.0))
