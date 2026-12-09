# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HEAD CAST short-form presets (2026-10-21, research/headcast/NEW_STYLES.md): caption kinds + devices for notebook / essay / editorial /
diary / framed / tierlist / techtest and the "premise" device pack (object_label, money_float, name_tag, cta_arrow) that every preset can
use. Plugged into studio/headcast.py (DEVICES, captions(), build()). Grammar only: our fonts (library/fonts), our sfx, the member's own
words; never a creator's name, face, logo, set, music or copy, never a platform's logo (hearts / buttons / app tiles are our drawings).

Caption kinds (facecam.json "captions": {"kind": ...} or the preset):
  pill        white rounded pill, the whole phrase, spoken words dark / coming words light grey (karaoke wipe, no motion)   notebook
  serif       EB Garamond lower-case as spoken, faint shadow, hard swap (+ "outline": true = yellow + black outline)        essay
  editorial   Playfair 700 sentence case with punctuation; the accent word drops to its own line at 2x (caps <= 8 letters)  editorial
  clean_dark  Inter 700 white, 1-3 words, hard swap, no accent colour                                                      diary
  kinetic     stacked lines: small caps lead words + the accent word huge on its own line (red if negative, a number giant) diary
  mixed       Inter 700 small + the accent word 1.6x, a "soft" word in Instrument Serif italic, words blur in left to right  framed
  subtitle    Inter 600 full sentence, dark outline, hard swap                                                              techtest
  gradient_caps  keywords only: the accent word of every 2nd phrase in mint -> teal gradient italic caps, outlined         techtest
  popcaps     small white Inter 800 words stacking left-aligned + the accent word as a HUGE ultra-condensed caps slam (Anton)
              in "color" (default #F7D35C) with a pink + cyan offset double outline, pop + wiggle ("x", "pink", "cyan")  ig_collage_talk
Devices (beat "type"; times like every beat: at / until / dur):
  notes        lines ["*Key* idea in 3-7 words"], page_lines [earlier lines of the same page], last, style serif|caps|coral, blob,
               swash "word", hide_caps - a notebook page at the top: each beat WRITES one headline on (pen-like left -> right reveal,
               >= 60 px) when it is said; earlier lines of the page stay above it; `auto` drafts one per idea every ~6-12 s
  roll_number  value, prefix, suffix, label, ring - gold serif number rolling through blurred digits at the top
  hook_band    text ("*key*" italic) - black band across the chin with the hook line, hard on / off
  title_box    text ("line 1|line 2") - white rounded box, black serif caps (hook)
  banner       text ("line 1|line 2") - white square box, black heavy caps (hook promise)
  label_arrow  text, sub - small label top-right + a hand-drawn curved arrow at the speaker (credential, once)
  draw_arrow   kind circle|down|up|left|right, x, y, size - a white stroke drawn over the body while said
  flat_card    text, invert - teal card with typed white caps (inside the framed window)
  tier_board   title, rows ["S","A","B","C","D","F"], height (.33) - the ranking panel: enters with the first tier beat, slides up for
               each ranking and tucks away between them (the face breathes)
  tier         item, row, emoji - the item pops big above the board, then flies into its row (40+ px label + emoji)
  price_tag    text ("$500"), n (ramp index) - glossy pill top-centre, a new one drops in and pushes the old one out
  badge        text (initials / glyph), color - white circle bottom-centre with a squash pop
  object_label text, x, y (the object, output px), arrow - lime caps label + red arrow pointing at the thing
  money_float  value, prefix, from, x, y, neg - big green number on the thing, rolls (red when it drops)
  name_tag     name, sub, x, y - white rounded name pill with an avatar circle
  cta_arrow    (no params) - fat yellow arrow bouncing at the bottom (the last 2 s)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, re
from studio.clipper import esc
from studio import clipper1 as C1B

ft, to, st = C1B.ft, C1B.to, C1B.st

# fonts used by these kinds / devices (headcast page() loads every one of them)
FACES = [("HSFraunces", "Fraunces-700.ttf", "700"), ("HSFrauncesI", "Fraunces-700i.ttf", "700"), ("HSFraunces9", "Fraunces-900.ttf", "900"),
         ("HSBebas", "BebasNeue-Regular.ttf", "400"), ("HSGaramond", "EBGaramond-500.ttf", "500"), ("HSGaramondI", "EBGaramond-500i.ttf", "500"),
         ("HSPlayfair", "PlayfairDisplay-700.ttf", "700"), ("HSArchivo", "Archivo-900.ttf", "900"), ("HSArchivoI", "Archivo-900i.ttf", "900"),
         ("HSInstr", "InstrumentSerif-Italic.ttf", "400"), ("HSAnton", "Anton-Regular.ttf", "400"), ("HSPopX", "Poppins-ExtraBold.ttf", "800"),
         ("HSPop", "Poppins-Bold.ttf", "700"), ("HSInter", "Inter.ttf", "100 900"), ("HSMontB", "Montserrat-Bold.ttf", "700"),
         ("HSMontK", "Montserrat-Black.ttf", "900"), ("HSAllura", "Allura-400.ttf", "400"), ("HSCormorant", "CormorantGaramond-700.ttf", "700")]
NEG = set("not no never nothing nobody none lie lies lying abuse dead death die kill fail failed failure wrong bad worst broke debt "
          "pas jamais rien mort échec faux".split())


def _f(name):
    return f"'{name}'"


def _words(text):
    """'a *b* !c!' -> [(word, kind)] kind '' | 'acc' | 'neg'"""
    out = []
    for m in re.finditer(r"\*([^*]+)\*|!([^!]+)!|(\S+)", text or ""):
        if m.group(1):
            out += [(w, "acc") for w in m.group(1).split()]
        elif m.group(2):
            out += [(w, "neg") for w in m.group(2).split()]
        else:
            out.append((m.group(3), ""))
    return out


def _times(Bd, t, e, toks):
    """spoken start time of each token when the beat's spoken words match, else a gentle stagger"""
    sp = [w for w in Bd.spoken(t - .1, e + .3)]
    clean = [C1B.tok(w["w"]) for w in sp]; out = []; j = 0
    for x, _ in toks:
        k = next((i for i in range(j, len(clean)) if clean[i] == C1B.tok(x)), None)
        if k is not None and k - j <= 3:
            out.append(max(t, sp[k]["s"] - .03)); j = k + 1
        else:
            out.append(None)
    last = t
    for i, v in enumerate(out):
        out[i] = v if v is not None else last + .12
        last = out[i]
    return out


# ================================================================ caption kinds
def captions(Bd, kind, cc, gs):
    """html for the extra caption kinds (gs = caption groups of word indices)"""
    K, W, H = Bd.K, Bd.W, Bd.H; words = Bd.words
    y = int(cc.get("y", H * .75)); size = int(cc.get("size", 50)); html = []
    for g_i, g in enumerate(gs):
        toks = [C1B.clean(words[k]["w"]) for k in g]
        raw = [words[k]["w"] for k in g]
        ai = C1B.pick_accent([x.lower() for x in toks], Bd.cfg.get("emph"))
        a = max(0.0, words[g[0]]["s"] - .04)
        b = min((words[gs[g_i + 1][0]]["s"] - .04) if g_i + 1 < len(gs) else Bd.total, words[g[-1]]["e"] + .7)
        gid = K.uid("cx")
        times = [max(a, words[k]["s"] - .03) for k in g]
        if kind == "gradient_caps":
            if g_i % 2 or ai is None:
                continue
            w_ = toks[ai].upper(); fs = int(min(size, W * .9 / max(len(w_), 1) / .72))
            html.append(f'<div id="{gid}" style="position:absolute;left:30px;right:30px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0">'
                        f'<span style="font-family:{_f("HSArchivoI")};font-size:{fs}px;line-height:1;background:linear-gradient(#FFFFFF 0%,#9CFFD6 18%,#12B886 100%);'
                        f'-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-stroke:5px #063D2E;paint-order:stroke fill;'
                        f'filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))">{esc(w_)}</span></div>')
            ta = times[ai]
            st(K, f"#{gid}", ta, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            ft(K, f"#{gid}", ta, {"scale": .8, "filter": "blur(6px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .1, "ease": "power2.out", "immediateRender": False})
            Bd.K.mark(ta)
            continue
        if kind == "popcaps":                              # Instagram collage talk: white words + ONE condensed yellow slam word
            col, pink, cyan = cc.get("color", "#F7D35C"), cc.get("pink", "#FF5FA2"), cc.get("cyan", "#4FE3F0")
            x0 = int(cc.get("x", 60)); rows = ""
            for k, x in enumerate(toks):
                if k == ai and (len(toks) > 1 or len(x) >= 3):
                    w_ = x.upper(); fs = int(min(size * 3.4, (W - 2 * x0) / max(len(w_), 1) / .5))
                    rows += (f'<div id="{gid}w{k}" style="opacity:0;font-family:{_f("HSAnton")};font-size:{fs}px;line-height:.92;color:{col};'
                             f'text-shadow:-6px -5px 0 {pink},6px 5px 0 {cyan},0 14px 26px rgba(0,0,0,.55);transform-origin:0 60%">{esc(w_)}</div>')
                else:
                    rows += (f'<span id="{gid}w{k}" style="opacity:0;display:inline-block;margin-right:.22em;font-family:{_f("HSInter")};font-weight:800;'
                             f'font-size:{size}px;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.65)">{esc(x)}</span>')
            html.append(f'<div id="{gid}" style="position:absolute;left:{x0}px;right:{x0}px;top:{y}px;transform:translateY(-50%);opacity:0;'
                        f'text-align:left;line-height:1.1">{rows}</div>')
            st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            for k, tt in enumerate(times):
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "scale": .6, "rotation": -4}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .16,
                                                                                    "ease": "back.out(2.6)", "immediateRender": False})
            continue
        if kind == "pill":
            spans = "".join(f'<span id="{gid}w{k}" style="color:#B9B9B9">{esc(x)}</span>{" " if k + 1 < len(toks) else ""}' for k, x in enumerate(toks))
            html.append(f'<div id="{gid}" style="position:absolute;left:0;right:0;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0">'
                        f'<span style="display:inline-block;background:rgba(255,255,255,.92);border-radius:14px;padding:10px 22px;font-family:{_f("HSPop")};'
                        f'font-size:{size}px;line-height:1.2">{spans}</span></div>')
            st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            for k, tt in enumerate(times):
                st(K, f"#{gid}w{k}", tt, {"color": "#1E1E1E"})
            continue
        if kind in ("serif", "clean_dark", "subtitle"):
            if kind == "serif":
                col = cc.get("color", "#F3E07A")
                txt = " ".join(r.strip() for r in raw).lower() if not cc.get("keep_case") else " ".join(raw)
                css = (f"font-family:{_f('HSGaramond')};color:{col};" + ("-webkit-text-stroke:3px #000;paint-order:stroke fill;" if cc.get("outline") else
                                                                        "text-shadow:0 2px 6px rgba(0,0,0,.6);"))
            elif kind == "clean_dark":
                txt = " ".join(toks); css = f"font-family:{_f('HSInter')};font-weight:700;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.6)"
            else:
                txt = " ".join(r.strip() for r in raw); css = (f"font-family:{_f('HSInter')};font-weight:600;color:#fff;-webkit-text-stroke:3px rgba(10,10,10,.9);"
                                                               f"paint-order:stroke fill")
            html.append(f'<div id="{gid}" style="position:absolute;left:60px;right:60px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                        f'font-size:{size}px;line-height:1.15;{css}">{esc(txt)}</div>')
            st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            continue
        if kind == "editorial":
            txt = [r.strip() for r in raw]
            if ai is not None and len(toks) > 1:
                big = toks[ai]; big = big.upper() if len(big) <= 8 else big
                lead = " ".join(txt[:ai]); tail = " ".join(txt[ai + 1:])   # reading order kept: lead / BIG word / tail
                bs = int(min(size * 2, W * .86 / max(len(big), 1) / .62))
                html.append(f'<div id="{gid}" style="position:absolute;left:50px;right:50px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                            f'font-family:{_f("HSPlayfair")};color:#fff;text-shadow:0 0 28px rgba(0,0,0,.6)">'
                            + (f'<div style="font-size:{size}px;line-height:1.15">{esc(lead)}</div>' if lead else "") +
                            f'<div id="{gid}b" style="font-size:{bs}px;line-height:1.05">{esc(big)}</div>'
                            + (f'<div style="font-size:{int(size * .8)}px;line-height:1.15">{esc(tail)}</div>' if tail else "") + '</div>')
                st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
                ft(K, f"#{gid}b", times[ai], {"opacity": 0, "scale": 1.06, "filter": "blur(8px)"},
                   {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .2, "ease": "power2.out"})
            else:
                html.append(f'<div id="{gid}" style="position:absolute;left:50px;right:50px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                            f'font-family:{_f("HSPlayfair")};font-size:{size}px;color:#fff;text-shadow:0 0 28px rgba(0,0,0,.6)">{esc(" ".join(txt))}</div>')
                st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            continue
        if kind == "kinetic":
            lines = []; cur = []
            for k, x in enumerate(toks):
                if k == ai:
                    if cur:
                        lines.append(("lead", cur)); cur = []
                    lines.append(("big", [(k, x)]))
                else:
                    cur.append((k, x))
            if cur:
                lines.append(("lead", cur))
            rows = ""
            for kind_, items in lines:
                if kind_ == "big":
                    k, x = items[0]
                    num = bool(re.match(r"^\d", x)); neg = C1B.tok(x) in NEG
                    fs = int(min(160 if num else 104, W * .86 / max(len(x), 1) / .7))
                    col = "#E5484D" if neg else "#FFFFFF"
                    rows += (f'<div style="font-family:{_f("HSMontK")};font-size:{fs}px;line-height:1;color:{col};text-transform:uppercase">'
                             f'<span id="{gid}w{k}" style="display:inline-block;opacity:0">{esc(x)}</span></div>')
                else:
                    rows += (f'<div style="font-family:{_f("HSMontB")};font-size:{int(size * .75)}px;line-height:1.15;color:#fff;text-transform:uppercase">'
                             + " ".join(f'<span id="{gid}w{k}" style="display:inline-block;opacity:0;{"color:#E5484D" if C1B.tok(x) in NEG else ""}">{esc(x)}</span>'
                                        for k, x in items) + "</div>")
            html.append(f'<div id="{gid}" style="position:absolute;left:40px;right:40px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                        f'text-shadow:0 4px 18px rgba(0,0,0,.55)">{rows}</div>')
            st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            for k, tt in enumerate(times):
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 4}, {"opacity": 1, "y": 0, "duration": .06, "ease": "none"})
            continue
        if kind == "mixed":
            soft = ai if (ai is not None and toks[ai].isalpha() and len(toks[ai]) >= 5 and g_i % 3 == 1) else None
            spans = ""
            for k, x in enumerate(toks):
                if k == soft:
                    css = f"font-family:{_f('HSInstr')};font-size:{int(size * 1.9)}px;font-weight:400"
                elif k == ai:
                    css = f"font-family:{_f('HSInter')};font-weight:700;font-size:{int(size * 1.6)}px"
                else:
                    css = f"font-family:{_f('HSInter')};font-weight:700;font-size:{size}px"
                spans += f'<span id="{gid}w{k}" style="display:inline-block;margin:0 .14em;opacity:0;{css}">{esc(x)}</span>'
            x0 = cc.get("x")
            pos = (f"left:{x0}px;width:{W - x0 - 60}px;text-align:left" if x0 else "left:60px;right:60px;text-align:center")
            html.append(f'<div id="{gid}" style="position:absolute;{pos};top:{y}px;transform:translateY(-50%);opacity:0;color:#fff;line-height:1.05;'
                        f'text-shadow:0 2px 14px rgba(0,0,0,.6)">{spans}</div>')
            st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
            for k, tt in enumerate(times):
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "filter": "blur(6px)"}, {"opacity": 1, "filter": "blur(0px)", "duration": .15, "ease": "power2.out"})
            continue
    return "".join(html)


# ================================================================ devices
def d_notes(Bd, b):
    """a NOTEBOOK PAGE at the top (Ali Abdaal grammar): each beat writes ONE headline - the key idea as a complete 3-7 word line, >= 60 px -
    drawn on left to right like a pen (clip wipe + soft blur) when it is said. Earlier lines of the same page ("page_lines", the auto draft
    fills them) stay above it, smaller and dimmer, so the page stacks idea by idea; a new page starts when page_lines is empty.
    lines ["*Big* idea"] (usually one), style serif|caps|coral, blob, swash "word", accent words *x* gold italic, !x! crimson caps."""
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("nt")
    lines = b.get("lines")
    if not lines:
        from studio.headcast import _whole, _phrase
        sp = _whole(Bd.spoken(t, e)); toks = [C1B.clean(w["w"]) for w in sp]
        ai = C1B.pick_accent([x.lower() for x in toks], Bd.cfg.get("emph"))
        ph = _phrase(toks, ai, 6, Bd.cfg.get("emph")).split()
        lines = [" ".join(f"*{x}*" if C1B.tok(x) == C1B.tok(toks[ai] if ai is not None else "") else x for x in ph)]
    prev = b.get("page_lines") or []
    styles = b.get("styles") or [b.get("style", "serif")] * len(lines)
    sc = 1.0 if not Bd.wide else .8
    wmax = W * (.88 if not Bd.wide else .6)

    def line_html(ln, sty, size, lid, dim=False):
        toks = _words(ln)
        n = max(len(" ".join(w for w, _ in toks)), 1)
        if sty == "caps":
            fs = int(max(64, min(130, wmax / n / .42)) * sc * size)
            base = (f"font-family:{_f('HSBebas')};font-size:{fs}px;line-height:1;letter-spacing:.01em;background:linear-gradient(#F6E27A,#A8E6C1 55%,#F5A3B5);"
                    f"-webkit-background-clip:text;background-clip:text;color:transparent")
            up = True
        elif sty == "coral":
            fs = int(max(60, min(96, wmax / n / .62)) * sc * size)
            base = (f"font-family:{_f('HSFraunces9')};font-size:{fs}px;line-height:1.05;background:linear-gradient(#F7A27B,#E86A5C);"
                    f"-webkit-background-clip:text;background-clip:text;color:transparent")
            up = True
        else:
            fs = int(max(60, min(84, wmax / n / .5)) * sc * size)
            base = f"font-family:{_f('HSFraunces')};font-size:{fs}px;line-height:1.12;color:#fff;text-shadow:0 2px 16px rgba(0,0,0,.4)"
            up = False
        spans = ""
        for k, (w, kd) in enumerate(toks):
            css = ""
            if kd == "acc" and sty == "serif":
                css = f"font-family:{_f('HSFrauncesI')};color:{b.get('accent_color', '#F2C14E')}"
            elif kd == "neg":
                css = "color:#D7263D;-webkit-text-fill-color:#D7263D;text-transform:uppercase"
            under = ""
            if not dim and b.get("swash") and C1B.tok(w) == C1B.tok(b["swash"]):
                under = (f'<svg style="position:absolute;left:-4%;bottom:-.2em;width:108%;height:.35em;overflow:visible" viewBox="0 0 100 20" preserveAspectRatio="none">'
                         f'<path id="{lid}_u" d="M2 12 C 30 4, 60 18, 98 8" fill="none" stroke="#E8475F" stroke-width="5" stroke-linecap="round" '
                         f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>')
            spans += f'<span style="position:relative;{css}">{esc(w.upper() if up else w)}{under}</span> '
        blob = (f'<div style="position:absolute;left:50%;top:50%;width:{min(wmax, 640):.0f}px;height:{fs * 1.9:.0f}px;transform:translate(-50%,-50%);border-radius:50%;'
                f'background:{["#A8E6C1", "#F5A3B5", "#C9B6F2"][len(prev) % 3]};opacity:.38;filter:blur(30px)"></div>') if (b.get("blob") and not dim) else ""
        return (f'<div style="position:relative;margin:{fs * .1:.0f}px 0;{"opacity:.62;" if dim else ""}">{blob}'
                f'<div id="{lid}" style="position:relative;display:inline-block;max-width:{wmax:.0f}px;padding:.08em .22em .16em;{base}">{spans.strip()}</div></div>')
    rows = "".join(line_html(ln, "serif" if not isinstance(ln, (list, tuple)) else ln[1], .74, f"{i}_p{k}", True)
                   for k, ln in enumerate(prev))
    for li, ln in enumerate(lines):
        sty = styles[li] if li < len(styles) else "serif"
        rows += line_html(ln, sty, 1.0, f"{i}_l{li}")
    y0 = int(b.get("y", H * (.045 if not Bd.wide else .06)))
    inner = (f'<div id="{i}_s" style="position:absolute;left:0;right:0;top:0;height:{H * (.36 if not Bd.wide else .42):.0f}px;'
             f'background:linear-gradient(rgba(0,0,0,.55),rgba(0,0,0,0))"></div>'
             f'<div id="{i}_k" style="position:absolute;left:{W * .05:.0f}px;right:{W * .05:.0f}px;top:{y0}px;text-align:center">{rows}</div>')
    Bd.clip(i, t, e - t, 32, inner)
    first = not prev
    if first:                                            # a new page: the scrim fades in; a page that goes on just stays
        ft(K, f"#{i}_s", t, {"opacity": 0}, {"opacity": 1, "duration": .3, "ease": "power1.out"})
    # each new line is WRITTEN on: a left -> right reveal (pen speed ~ 0.07 s per character, .45-1.1 s) on its first spoken word
    start = t
    line_at = b.get("line_at") or []
    for li, ln in enumerate(lines):
        if li < len(line_at):
            start = Bd.K.when(line_at[li], start) if not isinstance(line_at[li], (int, float)) else float(line_at[li])
        n = len(re.sub(r"[*!]", "", ln)); d = min(1.1, max(.45, n * .035))
        tt = _times(Bd, start, e, _words(ln))[0] if _words(ln) else start
        ft(K, f"#{i}_l{li}", tt, {"clipPath": "inset(0% 100% 0% 0%)", "filter": "blur(4px)"},
           {"clipPath": "inset(0% 0% 0% 0%)", "filter": "blur(0px)", "duration": d, "ease": "power1.inOut"})
        if b.get("swash"):
            to(K, f"#{i}_l{li}_u", tt + d, {"strokeDashoffset": 0, "duration": .35, "ease": "power2.out"})
        Bd.sfx(tt, "notes", .05)
        start = tt + d + .2
    if b.get("last", True):                              # the page closes (the next beat opens a new page)
        if b.get("exit") == "pan":
            to(K, f"#{i}_k", e - .4, {"x": -W, "duration": .4, "ease": "power2.in"})
        else:
            to(K, f"#{i}_k", e - .25, {"opacity": 0, "filter": "blur(12px)", "duration": .25, "ease": "power1.in"})
        to(K, f"#{i}_s", e - .25, {"opacity": 0, "duration": .25})
    if b.get("hide_caps"):
        Bd.caps_hide.append((t, e))
    return i


def d_roll_number(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("rn")
    v1 = float(b.get("value", 100)); v0 = float(b.get("from", 0)); dec = int(b.get("dec", 0))
    pre, suf = b.get("prefix", ""), b.get("suffix", "")
    fs = int(b.get("size", 96 if not Bd.wide else 84))
    ring = (f'<svg style="position:absolute;left:-18%;top:-22%;width:136%;height:144%;overflow:visible" viewBox="0 0 100 60" preserveAspectRatio="none">'
            f'<path id="{i}_r" d="M50 3 C 90 2, 99 28, 92 44 C 82 60, 18 60, 6 42 C -2 26, 14 5, 54 6" fill="none" stroke="#F2C14E" stroke-width="2.2" '
            f'stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>') if b.get("ring") else ""
    inner = (f'<div id="{i}_k" style="position:absolute;left:0;right:0;top:{H * (.07 if not Bd.wide else .08):.0f}px;text-align:center;'
             f'text-shadow:0 3px 18px rgba(0,0,0,.45)"><div style="display:inline-block;position:relative">'
             f'<div id="{i}_n" style="font-family:{_f("HSFraunces")};font-size:{fs}px;line-height:1;color:#F2C14E">{esc(pre)}<span id="{i}_v">{v0:,.{dec}f}</span>{esc(suf)}</div>{ring}</div>'
             f'<div style="font-family:{_f("HSInter")};font-weight:600;font-size:{int(fs * .38)}px;color:#fff;margin-top:8px">{esc(b.get("label", ""))}</div></div>')
    Bd.clip(i, t, e - t, 32, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "y": -16}, {"opacity": 1, "y": 0, "duration": .3, "ease": "power2.out"})
    ft(K, f"#{i}_n", t + .05, {"filter": "blur(6px)"}, {"filter": "blur(0px)", "duration": .65, "ease": "power2.out"})
    C1B.J(K, f'(function(){{var o={{v:{v0}}};tl.to(o,{{v:{v1},duration:.6,ease:"power2.out",onUpdate:function(){{var e=document.querySelector("#{i}_v");'
             f'if(e)e.textContent=o.v.toFixed({dec}).replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,",");}}}},{t + .05:.3f});}})();')
    if b.get("ring"):
        to(K, f"#{i}_r", t + .7, {"strokeDashoffset": 0, "duration": .4, "ease": "power2.out"})
    to(K, f"#{i}_k", e - .25, {"opacity": 0, "filter": "blur(10px)", "duration": .25})
    Bd.sfx(t, "roll", .06)
    return i


def _box_lines(text):
    return [x.strip() for x in (text or "").split("|") if x.strip()]


def d_hook_band(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("hb")
    if b.get("text"):
        toks = _words(b["text"])
    else:
        from studio.headcast import _whole
        toks = [(C1B.clean(w["w"]), "") for w in _whole(Bd.spoken(t, e))]
    n = len(" ".join(w for w, _ in toks)); fs = int(min(58, W * .92 / max(n, 1) / .46))
    y = int(b.get("y", H * .443 if not Bd.wide else H * .7)); hh = int(fs * 1.65)
    spans = " ".join(f'<span style="{"font-family:" + _f("HSGaramondI") + ";font-weight:600" if k_ == "acc" else ""}">{esc(w)}</span>' for w, k_ in toks)
    inner = (f'<div style="position:absolute;left:0;right:0;top:{y}px;height:{hh}px;background:#000;display:flex;align-items:center;justify-content:center;'
             f'font-family:{_f("HSGaramond")};font-size:{fs}px;color:#fff;white-space:nowrap"><span>{spans}</span></div>')
    Bd.clip(i, t, e - t, 33, inner)
    Bd.caps_hide.append((t, e))
    return i


def d_title_box(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("tb")
    ls = _box_lines(b.get("text")) or ["THE KEY IDEA"]
    fs = int(min(52, W * .66 / max(max(len(x) for x in ls), 1) / .62))
    y = int(b.get("y", H * .38 if not Bd.wide else H * .62))   # above the running captions (they continue under it)
    inner = (f'<div id="{i}_k" style="position:absolute;left:{W * .12:.0f}px;right:{W * .12:.0f}px;top:{y}px;background:#fff;border-radius:10px;padding:18px 24px;'
             f'text-align:center;font-family:{_f("HSPlayfair")};font-size:{fs}px;line-height:1.12;color:#111;text-transform:uppercase;box-shadow:0 14px 40px rgba(0,0,0,.3)">'
             + "".join(f"<div>{esc(x)}</div>" for x in ls) + "</div>")
    Bd.clip(i, t, e - t, 33, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "y": 30, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .45, "ease": "expo.out"})
    to(K, f"#{i}_k", e - .22, {"opacity": 0, "y": -10, "duration": .22, "ease": "power2.in"})
    Bd.sfx(t, "title", .08)
    return i


def d_banner(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("bn")
    ls = _box_lines(b.get("text")) or ["THE PROMISE"]
    fs = int(min(44, W * .8 / max(max(len(x) for x in ls), 1) / .66))
    y = int(b.get("y", H * .73 if not Bd.wide else H * .75))
    inner = (f'<div style="position:absolute;left:0;right:0;top:{y}px;text-align:center"><div id="{i}_k" style="display:inline-block;background:#fff;padding:10px 16px;'
             f'font-family:{_f("HSArchivo")};font-size:{fs}px;line-height:1.1;color:#000;text-transform:uppercase;text-align:center">'
             + "<br>".join(esc(x) for x in ls) + "</div></div>")
    Bd.clip(i, t, e - t, 33, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "y": 16}, {"opacity": 1, "y": 0, "duration": .3, "ease": "expo.out"})
    Bd.caps_hide.append((t, e))
    Bd.sfx(t, "title", .06)
    return i


def d_label_arrow(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("la")
    fx, fy, fw = Bd.face(t, e)
    x0, y0 = W * .64, H * (.12 if not Bd.wide else .1)
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;width:{W * .32:.0f}px;font-family:{_f("HSInter")};font-weight:600;'
             f'font-size:28px;line-height:1.2;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.6)">{esc(b.get("text", ""))}<br>'
             f'<span style="opacity:.8;font-weight:400">{esc(b.get("sub", ""))}</span></div>'
             f'<svg style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;overflow:visible"><path id="{i}_a" d="M{x0 + 40:.0f} {y0 + 96:.0f} '
             f'C {x0 + 90:.0f} {y0 + 260:.0f}, {fx + fw * 1.1:.0f} {fy + fw * .05:.0f}, {fx + fw * .6:.0f} {fy + fw * .1:.0f}" fill="none" stroke="#fff" '
             f'stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>')
    Bd.clip(i, t, e - t, 33, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "x": 20}, {"opacity": 1, "x": 0, "duration": .3, "ease": "expo.out"})
    to(K, f"#{i}_a", t + .15, {"strokeDashoffset": 0, "duration": .35, "ease": "power2.out"})
    to(K, f"#{i}", e - .2, {"opacity": 0, "duration": .2})
    Bd.sfx(t, "title", .05)
    return i


def d_draw_arrow(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("da")
    fx, fy, fw = Bd.face(t, e)
    x = float(b.get("x", min(fx + fw * .95, W - 120))); y = float(b.get("y", fy + fw * 1.0)); r = float(b.get("size", fw * .45))   # beside the body
    kind = b.get("kind", "circle")
    if kind == "circle":
        d = f"M{x + r:.0f} {y:.0f} A {r:.0f} {r:.0f} 0 1 1 {x + r * .7:.0f} {y - r * .7:.0f}"
        head = (x + r * .7, y - r * .7, -45)
    else:
        dx, dy = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}.get(kind, (0, 1))
        d = f"M{x - dx * r:.0f} {y - dy * r:.0f} L {x + dx * r:.0f} {y + dy * r:.0f}"
        head = (x + dx * r, y + dy * r, math.degrees(math.atan2(dy, dx)))
    hx, hy, ang = head
    inner = (f'<svg style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;overflow:visible"><path id="{i}_p" d="{d}" fill="none" stroke="#fff" stroke-width="6" '
             f'stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" style="filter:drop-shadow(0 2px 6px rgba(0,0,0,.5))"/>'
             f'<path id="{i}_h" d="M-14 -12 L 4 0 L -14 12" transform="translate({hx:.0f},{hy:.0f}) rotate({ang:.0f})" fill="none" stroke="#fff" stroke-width="6" '
             f'stroke-linecap="round" stroke-linejoin="round" opacity="0"/></svg>')
    Bd.clip(i, t, e - t, 33, inner)
    to(K, f"#{i}_p", t, {"strokeDashoffset": 0, "duration": .3, "ease": "power2.out"})
    st(K, f"#{i}_h", t + .3, {"opacity": 1})
    to(K, f"#{i}", e - .15, {"opacity": 0, "duration": .15})
    Bd.sfx(t, "title", .04)
    return i


def d_flat_card(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("fc")
    win = Bd.window or {"x": 0, "y": 0, "w": W, "h": H, "r": 0}
    inv = b.get("invert")
    bg, fg = ("#FFFFFF", "#14A38B") if inv else ("#35D6C0", "#FFFFFF")
    text = (b.get("text") or "").upper()
    if "|" not in text and len(text) > 12:              # two balanced lines, bigger letters
        ws = text.split(); h = math.ceil(len(ws) / 2); text = " ".join(ws[:h]) + "|" + " ".join(ws[h:])
    fs = int(min(110, win["w"] * .84 / max(max((len(x) for x in text.split("|")), default=1), 1) / .68))
    letters = "".join(f'<span id="{i}_c{k}" style="opacity:0">{esc(c) if c != "|" else "<br>"}</span>' for k, c in enumerate(text))
    inner = (f'<div style="position:absolute;left:{win["x"]}px;top:{win["y"]}px;width:{win["w"]}px;height:{win["h"]}px;border-radius:{win["r"]}px;background:{bg};'
             f'display:flex;align-items:center;justify-content:center;text-align:center;padding:40px;font-family:{_f("HSInter")};font-weight:900;font-size:{fs}px;'
             f'line-height:1.05;color:{fg}"><div>{letters}</div></div>')
    Bd.clip(i, t, e - t, 50, inner)
    for k in range(len(text)):
        st(K, f"#{i}_c{k}", t + .05 + k / 30, {"opacity": 1})
    Bd.sfx(t, "card", .08)
    return i


def _tier_windows(Bd, t0):
    """when the board is up: from 0.45 s before each tier item to 2.8 s after it lands, merged when items come close (< 1.2 s of
    face between) - the face breathes between rankings"""
    ts = sorted(x for x in (getattr(Bd, "tier_times", None) or []) if x >= t0 - .5) or [t0 + .45]
    out = []
    for x in ts:
        a, e = max(t0, x - .45), min(Bd.total, x + 3.6)
        if out and a - out[-1][1] < 1.2:
            out[-1][1] = e
        else:
            out.append([a, e])
    return out


def d_tier_board(Bd, b):
    """the ranking panel (<= 35 % of the height): it slides up from the bottom when an item is ranked and tucks away again between
    rankings (the face breathes); the title box rides with it. It first appears with the first `tier` beat (build moves it there)."""
    W, H, K = Bd.W, Bd.H, Bd.K; t = b["t"]; e = Bd.total; i = K.uid("tbd")
    rows = b.get("rows") or ["S", "A", "B", "C", "D", "F"]
    cols = ["#F28B82", "#F6B26B", "#F9E07F", "#FFF2A8", "#C8F08F", "#E57BE5", "#9FC5F8"]
    ph = int(H * float(b.get("height", .33))); px, pw = 60, W - 120; py = H - ph - 36
    rh = ph / len(rows); cls = f"tg_{i}"
    Bd.tier = {"rows": rows, "geo": (px, py, pw, ph), "n": {r: 0 for r in rows}, "x": {r: 0.0 for r in rows}, "cls": cls}
    lab = int(min(56, rh * .5))
    rr = "".join(f'<div style="position:absolute;left:0;top:{k * rh:.0f}px;width:{pw}px;height:{rh - 3:.0f}px;border-bottom:3px solid #2a2a2a">'
                 f'<div style="position:absolute;left:0;top:0;width:{rh * 1.05:.0f}px;height:100%;background:{cols[k % len(cols)]};display:flex;align-items:center;'
                 f'justify-content:center;font-family:{_f("HSInter")};font-weight:900;font-size:{lab}px;color:#000">{esc(r)}</div></div>' for k, r in enumerate(rows))
    ttl = _box_lines(b.get("title"))
    tt = (f'<div style="position:absolute;left:0;right:0;top:{H * .036:.0f}px;text-align:center"><div style="display:inline-block;background:#fff;border-radius:16px;'
          f'padding:12px 26px;font-family:{_f("HSInter")};font-weight:700;font-size:52px;line-height:1.12;color:#000">{"<br>".join(esc(x) for x in ttl)}</div></div>') if ttl else ""
    inner = (f'<div id="{i}_t" style="position:absolute;inset:0;opacity:0">{tt}</div><div class="{cls}" style="position:absolute;inset:0">'
             f'<div id="{i}_p" style="position:absolute;left:{px}px;top:{py}px;width:{pw}px;height:{ph}px;background:rgba(22,22,22,.96);border-radius:16px;'
             f'overflow:hidden;box-shadow:0 18px 50px rgba(0,0,0,.55)">{rr}</div></div>')
    Bd.clip(i, t, e - t, 34, inner)
    off = ph + 80
    st(K, f".{cls}", t, {"y": off})
    for a, z in _tier_windows(Bd, t):
        ft(K, f".{cls}", a, {"y": off}, {"y": 0, "duration": .42, "ease": "expo.out", "immediateRender": False})
        ft(K, f"#{i}_t", a, {"opacity": 0, "y": -20}, {"opacity": 1, "y": 0, "duration": .35, "ease": "expo.out", "immediateRender": False})
        Bd.sfx(a, "whoosh", .05)
        if z < Bd.total - .3:
            to(K, f".{cls}", z - .35, {"y": off, "duration": .35, "ease": "power2.in"})
            to(K, f"#{i}_t", z - .3, {"opacity": 0, "duration": .3})
        K.mark(a); K.mark(z)
    return i


def d_tier(Bd, b):
    """one ranked item: its name pops big (emoji + 72 px) above the board, then flies into its row as a 40+ px label with its emoji"""
    W, H, K = Bd.W, Bd.H, Bd.K; t = b["t"]; i = K.uid("ti")
    tb = getattr(Bd, "tier", None)
    if not tb:
        print("[headcast] tier: no tier_board - add a tier_board beat first"); return None
    rows = tb["rows"]; px, py, pw, ph = tb["geo"]; row = str(b.get("row", rows[-1])).upper()
    r = rows.index(row) if row in rows else len(rows) - 1; rh = ph / len(rows)
    item = b.get("item", "Item"); fs = int(max(40, min(48, rh * .42)))
    em = b.get("emoji")
    if not em:
        from studio.headcast import EMOJI
        em = next((EMOJI[C1B.tok(w)] for w in item.split() if C1B.tok(w) in EMOJI), None)
    icon = (K.emoji(em, int(fs * 1.15)) if em else
            f'<span style="display:inline-flex;width:{fs * 1.1:.0f}px;height:{fs * 1.1:.0f}px;border-radius:12px;background:#3a3a3a;align-items:center;'
            f'justify-content:center;font-weight:800;font-size:{fs * .6:.0f}px">{esc(item[:1].upper())}</span>')
    wdt = len(item) * fs * .58 + fs * 1.6 + 26
    x = px + rh * 1.05 + 18 + tb["x"][rows[r]]; tb["x"][rows[r]] += wdt; tb["n"][rows[r]] += 1
    if x + wdt > px + pw:
        print(f"[headcast] tier row {rows[r]} is full - '{item}' overflows (shorter item names, or rows: [...])")
    y = py + r * rh + (rh - 3) / 2
    chip = (f'<div class="{tb["cls"]}" style="position:absolute;inset:0"><div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y - fs * .7:.0f}px;'
            f'height:{fs * 1.4:.0f}px;display:flex;align-items:center;gap:10px;font-family:{_f("HSInter")};font-weight:700;font-size:{fs}px;color:#fff;'
            f'white-space:nowrap;transform-origin:0 50%">{icon}<span>{esc(item)}</span></div></div>')
    Bd.clip(i, t, Bd.total - t, 35, chip)
    cx, cy = W / 2 - x - wdt * .8, H * .52 - y            # the big caption spot (above the board) -> the row slot
    ft(K, f"#{i}_k", t, {"x": cx, "y": cy, "scale": 1.7, "opacity": 0}, {"opacity": 1, "duration": .12, "immediateRender": True})
    to(K, f"#{i}_k", t + .85, {"x": 0, "y": 0, "scale": 1, "duration": .4, "ease": "power3.out"})
    Bd.sfx(t + .85, "tier", .08)
    Bd.caps_hide.append((t, t + 1.0))                   # the big item caption replaces the running caption while it pops
    return i


RAMP = ["#2B4BFF", "#7A2BF0", "#C02BD0", "#E0202A", "#F07A12", "#E8C912", "#3CC23C", "#0E8A3E"]


def d_price_tag(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("pt")
    c = RAMP[int(b.get("n", getattr(Bd, "_pt", 0))) % len(RAMP)]; Bd._pt = getattr(Bd, "_pt", 0) + 1
    inner = (f'<div style="position:absolute;left:0;right:0;top:{H * .047:.0f}px;text-align:center"><div id="{i}_k" style="display:inline-block;min-width:260px;'
             f'padding:6px 30px;border-radius:14px;border:3px solid #fff;background:linear-gradient({c} 0%,{c} 55%,rgba(0,0,0,.25) 100%),{c};'
             f'box-shadow:inset 0 10px 14px rgba(255,255,255,.35),0 10px 24px rgba(0,0,0,.35);font-family:{_f("HSArchivoI")};font-size:60px;color:#fff;'
             f'text-shadow:0 3px 6px rgba(0,0,0,.5)">{esc(b.get("text", "$0"))}</div></div>')
    Bd.clip(i, t, e - t, 36, inner)
    ft(K, f"#{i}_k", t, {"y": -120, "filter": "blur(6px)"}, {"y": 0, "filter": "blur(0px)", "duration": .2, "ease": "power2.out"})
    to(K, f"#{i}_k", e - .2, {"y": 140, "opacity": 0, "duration": .2, "ease": "power2.in"})
    Bd.sfx(t, "tier", .1)
    return i


def d_badge(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("bg")
    inner = (f'<div style="position:absolute;left:0;right:0;top:{H * .86:.0f}px;text-align:center"><div id="{i}_k" style="display:inline-flex;width:160px;height:160px;'
             f'border-radius:50%;background:#fff;align-items:center;justify-content:center;box-shadow:0 10px 30px rgba(0,0,0,.4);font-family:{_f("HSArchivo")};'
             f'font-size:64px;color:{b.get("color", "#111")}">{esc(b.get("text", "?"))}</div></div>')
    Bd.clip(i, t, e - t, 36, inner)
    ft(K, f"#{i}_k", t, {"scale": .6}, {"scale": 1, "duration": .3, "ease": "back.out(2.4)"})
    Bd.sfx(t, "badge", .08)
    return i


# ---- premise pack (every preset)
def d_object_label(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("ol")
    x = float(b.get("x", W / 2)); y = float(b.get("y", H * .55))
    up = y > H * .3
    ly = y - 230 if up else y + 120
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x - 400:.0f}px;width:800px;top:{ly:.0f}px;text-align:center;font-family:{_f("HSPopX")};font-size:64px;'
             f'line-height:1;color:#fff;-webkit-text-stroke:4px #000;paint-order:stroke fill;text-transform:uppercase">{esc(b.get("text", ""))}</div>'
             f'<div id="{i}_r" style="position:absolute;left:{x - 22:.0f}px;top:{(ly + 84) if up else (y + 30):.0f}px;width:0;height:0;border-left:22px solid transparent;'
             f'border-right:22px solid transparent;{"border-top" if up else "border-bottom"}:56px solid #E0202A;filter:drop-shadow(0 3px 4px rgba(0,0,0,.5))"></div>')
    Bd.clip(i, t, e - t, 37, inner)
    ft(K, f"#{i}_k", t, {"scale": .6}, {"scale": 1, "duration": .15, "ease": "back.out(3)"})
    st(K, f"#{i}_k", t + .15, {"color": "#B6FF2E"})
    ft(K, f"#{i}_r", t + .05, {"opacity": 0, "y": -20 if up else 20}, {"opacity": 1, "y": 0, "duration": .15})
    Bd.sfx(t, "pop", .08)
    return i


def d_money_float(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("mf")
    v1 = float(b.get("value", 1000)); v0 = float(b.get("from", 0)); neg = b.get("neg") or v1 < v0
    x = float(b.get("x", W / 2)); y = float(b.get("y", H * .4)); pre = b.get("prefix", "$")
    col, ol = ("#E0202A", "#5A0A0A") if neg else ("#2BE02B", "#0B4D12")
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x - 500:.0f}px;width:1000px;top:{y - 70:.0f}px;text-align:center;font-family:{_f("HSPopX")};font-size:120px;'
             f'line-height:1;color:{col};-webkit-text-stroke:6px {ol};paint-order:stroke fill;filter:drop-shadow(0 8px 10px rgba(0,0,0,.45))">{esc(pre)}<span id="{i}_v">'
             f'{v0:,.0f}</span></div>')
    Bd.clip(i, t, e - t, 37, inner)
    ft(K, f"#{i}_k", t, {"scale": .6, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .18, "ease": "back.out(2.5)"})
    C1B.J(K, f'(function(){{var o={{v:{v0}}};tl.to(o,{{v:{v1},duration:.7,ease:"power2.out",onUpdate:function(){{var e=document.querySelector("#{i}_v");'
             f'if(e)e.textContent=Math.round(o.v).toString().replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,",");}}}},{t + .1:.3f});}})();')
    Bd.sfx(t, "cash", .08)
    return i


def d_name_tag(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; t, e = b["t"], b["e"]; i = K.uid("nt")
    fx, fy, fw = Bd.face(t, e)
    x = float(b.get("x", min(fx + fw * .8, W - 380))); y = float(b.get("y", fy + fw * .4))
    nm = b.get("name", "Name")
    inner = (f'<div id="{i}_k" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:330px;height:90px;border-radius:45px;background:#fff;display:flex;'
             f'align-items:center;gap:14px;padding:0 18px;box-shadow:0 10px 26px rgba(0,0,0,.3)"><div style="width:58px;height:58px;border-radius:50%;'
             f'background:#D9D9D9;display:flex;align-items:center;justify-content:center;font-family:{_f("HSInter")};font-weight:800;font-size:26px;color:#555">'
             f'{esc(nm[:1].upper())}</div><div><div style="font-family:{_f("HSInter")};font-weight:700;font-size:30px;color:#111">{esc(nm)}</div>'
             f'<div style="font-family:{_f("HSInter")};font-size:22px;color:#888">{esc(b.get("sub", ""))}</div></div></div>')
    Bd.clip(i, t, e - t, 37, inner)
    ft(K, f"#{i}_k", t, {"scale": .7, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .25, "ease": "back.out(2)"})
    to(K, f"#{i}_k", e - .18, {"scale": .8, "opacity": 0, "duration": .18})
    Bd.sfx(t, "pop", .06)
    return i


def d_cta_arrow(Bd, b):
    W, H, K = Bd.W, Bd.H, Bd.K; e = b["e"]; t = b["t"]; i = K.uid("ca")
    inner = (f'<div id="{i}_k" style="position:absolute;left:{W / 2 - 110:.0f}px;top:{H * .74:.0f}px;width:220px;height:220px">'
             f'<svg viewBox="0 0 100 100" width="220" height="220" style="filter:drop-shadow(0 10px 10px rgba(0,0,0,.45))"><defs><linearGradient id="{i}_g" x1="0" y1="0" x2="1" y2="1">'
             f'<stop offset="0" stop-color="#FFF59A"/><stop offset=".5" stop-color="#FFE600"/><stop offset="1" stop-color="#D9A400"/></linearGradient></defs>'
             f'<path d="M32 4 H68 V52 H90 L50 96 L10 52 H32 Z" fill="url(#{i}_g)" stroke="#7A5A00" stroke-width="3" stroke-linejoin="round"/></svg></div>')
    Bd.clip(i, t, e - t, 37, inner)
    ft(K, f"#{i}_k", t, {"scale": 0}, {"scale": 1, "duration": .25, "ease": "back.out(2)"})
    n = max(1, int((e - t - .3) * 2))
    ft(K, f"#{i}_k", t + .25, {"y": 0}, {"y": 30, "duration": .25, "ease": "sine.inOut", "repeat": n * 2 - 1, "yoyo": True, "immediateRender": False})
    Bd.sfx(t, "pop", .06)
    return i


DEVICES = {"notes": d_notes, "roll_number": d_roll_number, "hook_band": d_hook_band, "title_box": d_title_box, "banner": d_banner,
           "label_arrow": d_label_arrow, "draw_arrow": d_draw_arrow, "flat_card": d_flat_card, "tier_board": d_tier_board, "tier": d_tier,
           "price_tag": d_price_tag, "badge": d_badge, "object_label": d_object_label, "money_float": d_money_float, "name_tag": d_name_tag,
           "cta_arrow": d_cta_arrow}
FULL = {"flat_card"}
KINDS = {"pill", "serif", "editorial", "clean_dark", "kinetic", "mixed", "subtitle", "gradient_caps", "popcaps"}
