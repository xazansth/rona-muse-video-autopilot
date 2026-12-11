# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CONSUMER NEWS theme: trending store / consumer news reports (Costco, Walmart, Target, airlines, product changes).
Built from the user's reference (Downloads/style about news reports for consuming users.mp4, breakdown in
research/news_ref/BREAKDOWN.md): first-hand phone footage, vertical clips on a blurred fill, few graphics, and each
graphic confirms exactly one thing (the point number, the product name, the price).

Our look: Montserrat Black labels; white point box with a sunflower number chip (#FFC928); word tags in sunflower,
prices in mint (#2EE59D), both with a thick ink outline; Inter for card bodies; a small channel pill in the corner.

Templates  T(ctx, t0, dur, **params):
  point_label   "N" chip + one-line point, white rounded box bottom-centre, blur-in, holds, blur-out
  word_tag      bold outlined word pinned on the object (x, y in frame px), pops with a small overshoot
  price_pop     outlined price that counts up next to the object ("$1.50", "$100–$250" shown as-is)
  post_card     Reddit-style post over the blurred image (sub, user, age, title, body, votes, comments)
  product_card  product cutout on a soft white stage, slow push, optional name + price under it
  news_title    big two-line title card over blurred footage (topic openers)
  intro         subscribe-button click (like / SUBSCRIBE -> SUBSCRIBED / bell) then a flash into the channel title
  watermark     small channel pill top-left for the whole composition
  smash         zoom-blur topic change between two on-screen elements (outgoing punches in, incoming bursts out)
Footage helper: VFILL (ffmpeg filter) puts a vertical clip full-height on its own blurred, darkened copy.
python -m studio.motion_consumer  -> projects/_motion_demo/consumer/hf (demo reel)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re

W, H = 1920, 1080
SUN, MINT, INK = "#FFC928", "#2EE59D", "#111111"
# vertical (9:16) source -> 1920x1080: full-height clip centred on a blurred, darkened, zoomed copy of itself
VFILL = ("split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=28:4,"
         "eq=brightness=-0.10:saturation=0.85[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p")


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return p.lower().endswith((".mp4", ".mov", ".webm"))


# ------------------------------------------------------------------------------------------------ point label
def point_label(ctx, t0, dur, num, text, y=930):
    M = _m()
    eid = ctx.clip(f'<div class="cpt" style="top:{y}px"><b class="cpn">{M.esc(num)}</b><span class="cpx">{M.esc(text)}</span></div>', t0, dur, 14)
    if y >= 840:                                    # (Rona Muse patch) a label on the subtitles' line: no captions
        try:                                        # under it (hf_build._caps_off), as Discovery's karaoke
            ctx.caps_off = list(getattr(ctx, "caps_off", None) or []) + [(t0, t0 + dur)]
        except AttributeError:
            pass
    ctx.js.append(f'tl.fromTo("#{eid} .cpt",{{opacity:0,y:24,filter:"blur(12px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:0.45,ease:"power3.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .cpn",{{scale:0,rotation:-25}},{{scale:1,rotation:0,duration:0.45,ease:"back.out(3)"}},{t0 + 0.12:.3f});'
                  f'tl.to("#{eid} .cpt",{{opacity:0,y:10,filter:"blur(10px)",duration:0.3,ease:"power2.in"}},{t0 + dur - 0.3:.3f});')


# ------------------------------------------------------------------------------------------------ word tag
def word_tag(ctx, t0, dur, text, x=960, y=820, color=SUN, size=78, rot=-3):
    M = _m()
    eid = ctx.clip(f'<div class="cwt" style="left:{x}px;top:{y}px;color:{color};font-size:{size}px;--r:{rot}deg">{M.esc(text)}</div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .cwt",{{scale:0.2,opacity:0}},{{scale:1,opacity:1,duration:0.38,ease:"back.out(2.6)"}},{t0:.3f});'
                  f'tl.to("#{eid} .cwt",{{y:"-=8",duration:{max(dur - 0.7, 0.3):.2f},ease:"sine.inOut"}},{t0 + 0.38:.3f});'
                  f'tl.to("#{eid} .cwt",{{scale:0.6,opacity:0,duration:0.22,ease:"power2.in"}},{t0 + dur - 0.22:.3f});')


# ------------------------------------------------------------------------------------------------ price pop
def price_pop(ctx, t0, dur, text, x=1400, y=520, size=150):
    """text like "$1.50", "$65", "$100–$250". A single number counts up (decimals kept); ranges just pop."""
    M = _m()
    nums = re.findall(r"\d[\d,]*\.?\d*", text)
    if len(nums) == 1:
        num = nums[0]; i = text.index(num); dec = len(num.split(".")[1]) if "." in num else 0
        inner = f'{M.esc(text[:i])}<span class="cpv">{num}</span>{M.esc(text[i + len(num):])}'
    else:
        inner = M.esc(text); num = None
    eid = ctx.clip(f'<div class="cpp" style="left:{x}px;top:{y}px;font-size:{size}px">{inner}</div>', t0, dur, 14)
    if num:                                          # the count-up changes its width while it scales: centred by GSAP (motion.centre_js)
        ctx.js.append(M.centre_js(ctx, "cpp", f"#{eid} .cpp"))
    ctx.js.append(f'tl.fromTo("#{eid} .cpp",{{scale:0.3,opacity:0,rotation:8}},{{scale:1,opacity:1,rotation:-4,duration:0.42,ease:"back.out(2.4)"}},{t0:.3f});'
                  f'tl.to("#{eid} .cpp",{{scale:0.5,opacity:0,duration:0.22,ease:"power2.in"}},{t0 + dur - 0.22:.3f});')
    if num:
        v = float(num.replace(",", "")); v = int(v) if v.is_integer() else v
        ctx.js.append(f'(function(){{const e=document.querySelector("#{eid} .cpv");const o={{v:0}};tl.to(o,{{v:{v},duration:0.8,ease:"power2.out",'
                      f'onUpdate:function(){{e.textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}});}}}},{t0:.3f});}})();')


# ------------------------------------------------------------------------------------------------ reddit-style post
def post_card(ctx, t0, dur, bg, sub, user, age, title, body="", votes="1.2k", comments="348"):
    M = _m()
    bid = ctx.bg(bg, t0, dur)
    ctx.js.append(f'tl.set("#{bid}",{{filter:"blur(18px) brightness(.55)"}},{t0:.3f});')
    up = '<svg viewBox="0 0 20 20"><path d="M10 3l7 8h-4v6H7v-6H3z" fill="currentColor"/></svg>'
    cm = '<svg viewBox="0 0 20 20"><path d="M3 4h14v9H8l-4 3v-3H3z" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
    eid = ctx.clip(f'<div class="cpwrap"><div class="cpost"><div class="cph"><i class="cpi">r/</i><b>r/{M.esc(sub)}</b><span>· Posted by u/{M.esc(user)} · {M.esc(age)}</span></div>'
                   f'<div class="cptl">{M.esc(title)}</div>' + (f'<div class="cpb">{M.esc(body)}</div>' if body else "") +
                   f'<div class="cpf"><span class="cpu">{up}<b class="cvn">{M.esc(votes)}</b></span><span>{cm}{M.esc(comments)} Comments</span><span>Share</span></div></div></div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .cpost",{{y:120,opacity:0,scale:0.92}},{{y:0,opacity:1,scale:1,duration:0.6,ease:"power3.out"}},{t0 + 0.1:.3f});'
                  f'tl.to("#{eid} .cpost",{{scale:1.06,duration:{dur - 0.8:.2f},ease:"none"}},{t0 + 0.7:.3f});'
                  f'tl.fromTo("#{eid} .cpu",{{color:"#878A8C"}},{{color:"#FF4500",duration:0.2}},{t0 + 1.0:.3f});'
                  f'tl.fromTo("#{eid} .cpu svg",{{scale:1}},{{scale:1.5,duration:0.15,yoyo:true,repeat:1}},{t0 + 1.0:.3f});')
    M.exit_fade(ctx, f"#{eid} .cpost", t0 + dur, d=0.3)


# ------------------------------------------------------------------------------------------------ product card
def product_card(ctx, t0, dur, img, name="", price=""):
    M = _m()
    eid = ctx.clip(f'<div class="cprod"><div class="cpimg"><img src="{ctx.media(img)}"/></div>'
                   + (f'<div class="cpname">{M.esc(name)}</div>' if name else "") + '</div>', t0, dur, 11)
    ctx.js.append(f'tl.fromTo("#{eid} .cpimg",{{scale:0.85,y:40,opacity:0}},{{scale:1,y:0,opacity:1,duration:0.5,ease:"back.out(1.6)"}},{t0:.3f});'
                  f'tl.to("#{eid} .cpimg",{{scale:1.08,duration:{dur - 0.5:.2f},ease:"none"}},{t0 + 0.5:.3f});'
                  f'tl.fromTo("#{eid} .cpname",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{t0 + 0.35:.3f});')
    if price:
        price_pop(ctx, t0 + 0.6, dur - 0.6, price, x=1430, y=380, size=130)


# ------------------------------------------------------------------------------------------------ news title
def news_title(ctx, t0, dur, bg, line1, line2="", kicker=""):
    M = _m()
    if bg:
        b = ctx.bg(bg, t0, dur); ctx.dim(b, t0, 0.42, d=0.01)
    eid = ctx.clip((f'<div class="cnk">{M.esc(kicker)}</div>' if kicker else "") +
                   f'<div class="cnt"><div class="cn1">{M.esc(line1)}</div>' + (f'<div class="cn2">{M.esc(line2)}</div>' if line2 else "") + '</div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .cnk",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.4,ease:"back.out(3)"}},{t0 + 0.05:.3f});'
                  f'tl.fromTo("#{eid} .cn1",{{y:80,opacity:0,skewY:6}},{{y:0,opacity:1,skewY:0,duration:0.55,ease:"expo.out"}},{t0 + 0.15:.3f});'
                  f'tl.fromTo("#{eid} .cn2",{{y:80,opacity:0,skewY:6}},{{y:0,opacity:1,skewY:0,duration:0.55,ease:"expo.out"}},{t0 + 0.3:.3f});'
                  f'tl.to("#{eid} .cnt",{{scale:1.05,duration:{dur - 0.9:.2f},ease:"none"}},{t0 + 0.6:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ------------------------------------------------------------------------------------------------ intro
def intro(ctx, t0, dur, bg, channel, sub=""):
    """bg footage with the subscribe button: cursor clicks like, SUBSCRIBE turns grey 'SUBSCRIBED', bell rings;
    then a white flash and the channel title punches in (letters drop one by one)."""
    M = _m()
    ctx.bg(bg, t0, dur)
    hand = '<svg viewBox="0 0 24 24"><path d="M2 21h4V9H2v12zm20-11c0-1.1-.9-2-2-2h-6.3l1-4.6v-.3c0-.4-.2-.8-.4-1.1L13.2 1 6.6 7.6C6.2 8 6 8.5 6 9v10c0 1.1.9 2 2 2h9c.8 0 1.5-.5 1.8-1.2l3-7.1c.1-.2.2-.5.2-.7v-2z" fill="currentColor"/></svg>'
    bell = '<svg viewBox="0 0 24 24"><path d="M12 22c1.1 0 2-.9 2-2h-4c0 1.1.9 2 2 2zm6-6V11c0-3.1-1.6-5.6-4.5-6.3V4a1.5 1.5 0 0 0-3 0v.7C7.6 5.4 6 7.9 6 11v5l-2 2v1h16v-1l-2-2z" fill="currentColor"/></svg>'
    cur = '<svg viewBox="0 0 24 24"><path d="M5 2l14 11-6 1 4 7-3 1-4-7-5 4z" fill="#fff" stroke="#000" stroke-width="1.2"/></svg>'
    letters = "".join(f'<span class="cil">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in channel.upper())
    tc = t0 + min(3.2, dur * 0.5)                      # flash + title moment
    eid = ctx.clip(f'<div class="csub"><span class="clike">{hand}</span><span class="cbtn"><b class="cb1">SUBSCRIBE</b><b class="cb2">SUBSCRIBED</b></span>'
                   f'<span class="cbell">{bell}</span><i class="ccur">{cur}</i></div><div class="cflash"></div>'
                   f'<div class="ctitle"><div class="ctl">{letters}</div>' + (f'<div class="cts">{M.esc(sub)}</div>' if sub else "") + '</div>', t0, dur, 14)
    j = ctx.js.append
    j(f'tl.fromTo("#{eid} .csub",{{y:60,opacity:0,scale:0.8}},{{y:0,opacity:1,scale:1,duration:0.45,ease:"back.out(2)"}},{t0 + 0.2:.3f});'
      f'tl.fromTo("#{eid} .ccur",{{x:260,y:180,opacity:0}},{{x:0,y:0,opacity:1,duration:0.6,ease:"power2.inOut"}},{t0 + 0.6:.3f});'
      f'tl.to("#{eid} .clike",{{color:"#3EA6FF",scale:1.3,duration:0.15,yoyo:true,repeat:1}},{t0 + 1.2:.3f});'
      f'tl.to("#{eid} .ccur",{{x:150,duration:0.35,ease:"power2.inOut"}},{t0 + 1.45:.3f});'
      f'tl.to("#{eid} .cbtn",{{backgroundColor:"#8a8a8a",scale:0.92,duration:0.12,yoyo:true,repeat:1}},{t0 + 1.85:.3f});'
      f'tl.set("#{eid} .cb1",{{display:"none"}},{t0 + 1.9:.3f});tl.set("#{eid} .cb2",{{display:"inline"}},{t0 + 1.9:.3f});'
      f'tl.set("#{eid} .cbtn",{{backgroundColor:"#8a8a8a"}},{t0 + 2.15:.3f});'
      f'tl.to("#{eid} .ccur",{{x:330,duration:0.3,ease:"power2.inOut"}},{t0 + 2.2:.3f});'
      f'tl.to("#{eid} .cbell",{{rotation:18,duration:0.08,yoyo:true,repeat:5,color:"{SUN}"}},{t0 + 2.55:.3f});'
      f'tl.to("#{eid} .csub",{{opacity:0,duration:0.2}},{tc - 0.2:.3f});'
      f'tl.fromTo("#{eid} .cflash",{{opacity:0}},{{opacity:1,duration:0.15}},{tc - 0.15:.3f});tl.to("#{eid} .cflash",{{opacity:0,duration:0.5}},{tc + 0.1:.3f});'
      f'tl.fromTo("#{eid} .cil",{{y:-260,opacity:0,rotation:-12}},{{y:0,opacity:1,rotation:0,duration:0.5,ease:"bounce.out",stagger:0.05}},{tc:.3f});'
      f'tl.fromTo("#{eid} .cts",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{tc + 0.6:.3f});'
      f'tl.to("#{eid} .ctitle",{{scale:1.08,duration:{max(t0 + dur - tc - 0.9, 0.3):.2f},ease:"none"}},{tc + 0.6:.3f});')
    M.exit_fade(ctx, f"#{eid} .ctitle", t0 + dur, d=0.3)


# ------------------------------------------------------------------------------------------------ watermark
def watermark(ctx, total, text, img=None):
    M = _m()
    inner = f'<img src="{ctx.media(img)}"/>' if img else f'<i></i>{M.esc(text)}'
    ctx.clip(f'<div class="cwm">{inner}</div>', 0, total, 19)


# ------------------------------------------------------------------------------------------------ zoom smash
def smash(ctx, t, out_sel=None, in_sel=None, d=0.32):
    """Topic-change transition at time t: the outgoing element punches into its centre with blur, the incoming one bursts
    out of a blurred zoom. A short white bloom covers the swap."""
    if out_sel:
        ctx.js.append(f'tl.to("{out_sel}",{{scale:1.6,filter:"blur(16px)",duration:{d:.2f},ease:"power3.in"}},{t - d:.3f});')
    if in_sel:
        ctx.js.append(f'tl.fromTo("{in_sel}",{{scale:1.55,filter:"blur(18px)"}},{{scale:1,filter:"blur(0px)",duration:{d + 0.12:.2f},ease:"power3.out"}},{t:.3f});')
    eid = ctx.clip('<div class="cbloom"></div>', t - 0.12, 0.4, 18)
    ctx.js.append(f'tl.fromTo("#{eid} .cbloom",{{opacity:0}},{{opacity:0.55,duration:0.1}},{t - 0.12:.3f});tl.to("#{eid} .cbloom",{{opacity:0,duration:0.28}},{t - 0.02:.3f});')


CSS = """
html,body{font-family:'Mont',sans-serif}
.cpt{position:absolute;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:22px;background:#fff;border-radius:22px;
  padding:14px 34px 14px 16px;box-shadow:0 14px 40px rgba(0,0,0,.45);white-space:nowrap;max-width:1700px}
.cpn{width:70px;height:70px;border-radius:50%;background:__A__;color:#111;font-weight:900;font-size:42px;display:flex;align-items:center;justify-content:center;flex:none}
.cpx{font-weight:800;font-size:46px;color:#111;letter-spacing:-.01em}
.cwt{position:absolute;transform:translate(-50%,-50%) rotate(var(--r));font-weight:900;white-space:nowrap;letter-spacing:-.01em;
  -webkit-text-stroke:12px #111;paint-order:stroke fill;text-shadow:0 8px 22px rgba(0,0,0,.45)}
.cpp{position:absolute;transform:translate(-50%,-50%);font-weight:900;color:#2EE59D;white-space:nowrap;letter-spacing:-.02em;
  -webkit-text-stroke:14px #111;paint-order:stroke fill;text-shadow:0 10px 26px rgba(0,0,0,.5)}
.cpwrap{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.cpost{width:1320px;background:#fff;border-radius:20px;padding:36px 46px 28px;box-shadow:0 40px 90px rgba(0,0,0,.55);font-family:'InterV',sans-serif}
.cph{display:flex;align-items:center;gap:14px;font-size:28px;color:#787C7E}.cph b{color:#1A1A1B}
.cpi{width:52px;height:52px;border-radius:50%;background:#FF4500;color:#fff;font-style:normal;font-weight:800;font-size:20px;display:flex;align-items:center;justify-content:center}
.cptl{margin-top:18px;font-weight:700;font-size:58px;line-height:1.22;color:#1A1A1B}
.cpb{margin-top:16px;font-size:36px;line-height:1.45;color:#2b2b2b}
.cpf{display:flex;gap:44px;margin-top:26px;font-size:28px;font-weight:700;color:#878A8C}.cpf span{display:flex;align-items:center;gap:10px}
.cpf svg{width:30px;height:30px}.cpu{color:#878A8C}
.cprod{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#ffffff 0%,#EEF1F4 60%,#DCE2E8 100%)}
.cpimg{position:absolute;left:460px;top:90px;width:1000px;height:740px}.cpimg img{width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 30px 40px rgba(0,0,0,.18))}
.cpname{position:absolute;left:0;right:0;top:850px;text-align:center;font-weight:900;font-size:64px;color:#111;letter-spacing:-.01em}
.cnk{position:absolute;left:50%;top:300px;transform:translateX(-50%);background:__A__;color:#111;font-weight:900;font-size:34px;padding:8px 24px;border-radius:999px;letter-spacing:.04em}
.cnt{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.cn1{font-weight:900;font-size:120px;line-height:1.02;color:#fff;letter-spacing:-.02em;text-shadow:0 10px 40px rgba(0,0,0,.6)}
.cn2{font-weight:900;font-size:120px;line-height:1.02;color:__A__;letter-spacing:-.02em;-webkit-text-stroke:10px #111;paint-order:stroke fill}
.csub{position:absolute;left:50%;top:800px;margin-left:-300px;width:600px;height:110px;display:flex;align-items:center;justify-content:center;gap:26px;
  background:rgba(255,255,255,.96);border-radius:999px;box-shadow:0 16px 40px rgba(0,0,0,.4)}
.clike{width:56px;height:56px;color:#111}.clike svg,.cbell svg{width:100%;height:100%}
.cbtn{background:#E00000;color:#fff;border-radius:12px;padding:14px 26px;font-weight:900;font-size:30px;letter-spacing:.02em}.cb2{display:none}
.cbell{width:56px;height:56px;color:#111;transform-origin:50% 10%}
.ccur{position:absolute;left:150px;top:55px;width:48px;height:48px}.ccur svg{width:100%;height:100%}
.cflash{position:absolute;inset:0;background:#fff;opacity:0}
.ctitle{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.ctl{font-weight:900;font-size:190px;color:__A__;letter-spacing:-.01em;-webkit-text-stroke:16px #111;paint-order:stroke fill;text-shadow:0 14px 40px rgba(0,0,0,.5)}
.cil{display:inline-block}.cts{font-weight:800;font-size:44px;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.8);margin-top:10px}
.cwm{position:absolute;left:34px;top:30px;display:flex;align-items:center;gap:10px;background:rgba(17,17,17,.62);color:#fff;border-radius:999px;
  padding:8px 18px 8px 10px;font-weight:900;font-size:22px;letter-spacing:.02em}.cwm i{width:22px;height:22px;border-radius:50%;background:__A__}
.cwm img{height:44px}
.cbloom{position:absolute;inset:0;background:radial-gradient(circle at 50% 50%,#fff 0%,rgba(255,255,255,.6) 40%,transparent 75%);opacity:0}
/* generic overlays in this look */
.pill3{background:#fff;color:#111;border-radius:22px;font-family:'Mont';font-weight:800;box-shadow:0 14px 40px rgba(0,0,0,.45)}
.lk3{background:__A__;color:#111;font-family:'Mont';border-radius:999px}
.lx3{font-family:'Mont';font-weight:900;background:#fff;color:#111;border:0;border-radius:22px}
.ls3{background:#fff;border:0;border-radius:22px}.li3{font-family:'Mont';font-weight:800;color:#111}.li3 i{background:__A__;box-shadow:none}
.plate{background:transparent;box-shadow:none}.pv{font-family:'Mont';font-weight:900;color:#2EE59D;-webkit-text-stroke:12px #111;paint-order:stroke fill}
.pfx{color:#2EE59D}.plab{font-family:'Mont';font-weight:800;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.9)}
.hlbox{background:#fff;border-radius:22px}.hlt{font-family:'Mont';font-weight:900;color:#111}
.chbg{background:#111}.chtitle{font-family:'Mont';font-weight:900;color:__A__;-webkit-text-stroke:10px #111;paint-order:stroke fill}
.ghost{display:none}.chsub{font-family:'Mont';color:#fff}
"""

THEME = {"accent": SUN, "hl_h": "100%", "faces": [("InterV", "Inter.ttf", "100 900")], "css": CSS}


def demo():
    """python -m studio.motion_consumer -> projects/_motion_demo/consumer/hf"""
    import shutil
    M = _m()
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    hf = os.path.join(R, "projects", "_motion_demo", "consumer", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="consumer")
    S = lambda f: os.path.join(R, "projects", "_motion_demo", "consumer_src", f)
    seq = json.load(open(S("seq.json")))           # demo footage picks (made by consumer_src/prep.py)
    t = 0.0

    def clip(name, d):
        nonlocal t
        b = ctx.bg(S(name), t, d); t += d
        return b
    intro(ctx, 0, 5.0, S(seq["intro"]), "Shelf Watch", "store news that saves you money"); t = 5.0
    b1 = clip(seq["aisle"], 3.5)
    smash(ctx, t, f"#{b1}", None)
    b2 = ctx.bg(S(seq["card"]), t, 4.5); ctx.js.append(f'tl.fromTo("#{b2}",{{scale:1.55,filter:"blur(18px)"}},{{scale:1,filter:"blur(0px)",duration:0.44,ease:"power3.out"}},{t:.3f});')
    point_label(ctx, t + 0.6, 3.6, "2", "Executive early hours, Gold Star members locked out"); t += 4.5
    b3 = clip(seq["food"], 4.0)
    word_tag(ctx, t - 3.4, 2.8, "Hot Dog Combo", x=960, y=250)
    price_pop(ctx, t - 2.8, 2.6, "$1.50", x=1500, y=560)
    news_title(ctx, t, 3.8, S(seq["aisle"]), "Costco just", "changed the rules", kicker="BREAKING"); t += 3.8
    post_card(ctx, t, 5.0, S(seq["checkout"]), "Costco", "frugal_fran", "5h", "Self-checkout now has a 15 item limit at my warehouse",
              "Staff said it starts this week. Anyone else seeing this?", "2.4k", "612"); t += 5.0
    product_card(ctx, t, 4.0, S(seq["product"]), "Kirkland Signature Water", "$4.99"); t += 4.0
    b5 = clip(seq["checkout"], 4.0)
    point_label(ctx, t - 3.4, 3.2, "6", "Self-checkout lanes now have item limits")
    smash(ctx, t, f"#{b5}", None)
    b6 = ctx.bg(S(seq["aisle"]), t, 3.0); ctx.js.append(f'tl.fromTo("#{b6}",{{scale:1.55,filter:"blur(18px)"}},{{scale:1,filter:"blur(0px)",duration:0.44,ease:"power3.out"}},{t:.3f});')
    word_tag(ctx, t + 0.5, 2.3, "Ohio", x=960, y=880, color=SUN); t += 3.0
    watermark(ctx, t, "SHELF WATCH")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[consumer] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import sys
    demo()
