# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GAME HYPE theme ("gamehype"): big-release gaming news & analysis (GTA 6 and the like): trailer + real-world news footage,
one-word captions, sourced claims on screen. Breakdown: research/gta6/BREAKDOWN.md (5 references, Oct 2026).

Look: Vice-City night palette - hot pink #FF2E93, violet #7B2CBF, sunset orange #FF8A3D, caption yellow #FFD23F,
deep navy #12142A; Montserrat Black italic for captions, Montserrat SemiBold wide-tracked for statements, Inter for documents.

Templates  T(ctx, t0, dur, **params):
  gh_word     one-word captions driven by the voice-over words (yellow italic caps, black outline, lower third)
  gh_title    statement / date title: wide-tracked caps with a pink glow on a navy stage (optional footage behind)
  gh_article  a news article page; the quoted line gets a pink highlighter sweep (self-typeset: outlet, headline, quote)
  gh_bars     comparison bars on a dark topo stage: label tiles + bars growing to their values (e.g. hours to beat)
  gh_post     social post card (tweet / comment) centred on a bright blue stage, optional image inside the card
  gh_legend   legend card on a sunset-city gradient: icon circles + title + one line each (mechanics, markers, features)
  gh_arrow    red pointer arrow onto a detail of the footage, optional label
  gh_source   small source tag top-left on real-world clips ("CBS NEWS MIAMI")
  gh_zoom     missed-details beat: hold the trailer frame, push into the detail, red ring + label, trailer timecode bar
  gh_spot     checklist of details spotted in the trailer, ticking in one by one
  gh_chapter  chapter card (GTA 6 Farm's chaptered formats): huge outlined number, the title wiping in, a neon sunset bar
  gh_map      the Leonida map (Rockstar's Florida; coastline from Natural Earth, public domain) or any map picture, pins dropping in
  gh_stamp    proof stamp slammed on the footage: CONFIRMED / REPORTED / RUMOUR / LEAK / FAKE / SPOILERS
  gh_countdown  launch countdown: the number rolls down to the days left, the date under it
python -m studio.motion_gamehype -> projects/_motion_demo/gamehype/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, re, sys

W, H = 1920, 1080
PINK, VIOLET, ORANGE, YEL, NAVY, BLUE = "#FF2E93", "#7B2CBF", "#FF8A3D", "#FFD23F", "#12142A", "#1C6BFF"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm", ".mkv"))


def _med(ctx, src, t0, dur, track=12, start=0.0, cls="", style=""):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("ghv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}" style="{style}"></video>')
    return f'<img class="{cls}" src="{rel}" style="{style}"/>'


def _out(ctx, eid, sel, t0, dur, d=0.25):
    ctx.js.append(f'tl.to("#{eid} {sel}",{{opacity:0,duration:{d}}},{t0 + dur - d:.3f});')


# ================================================================================================ ON FOOTAGE
def gh_word(ctx, t0, dur, words, skip=("the", "a", "an", "of", "to", "and", "in", "is", "it", "on", "for", "that", "at", "as", "so", "be", "we", "i", "you", "are", "was", "with", "this", "there", "can", "also", "just"), every=1, y=760):
    """one-word captions: words = [{"w","s","e"}] in OUTPUT time; small filler words are skipped; each word holds until the next"""
    M = _m()
    ws = [w for w in words if t0 <= w["s"] < t0 + dur and w["w"].strip(".,!?;:\"'").lower() not in skip][::max(1, every)]
    for k, w in enumerate(ws):
        a = w["s"]; b = min(ws[k + 1]["s"] if k + 1 < len(ws) else w["e"] + 0.35, a + 0.9, t0 + dur)
        if b - a < 0.12:
            continue
        txt = w["w"].strip(".,!?;:\"'").upper()
        eid = ctx.clip(f'<div class="ghword" style="top:{y}px">{M.esc(txt)}</div>', a, b - a, 22)
        ctx.js.append(f'tl.fromTo("#{eid} .ghword",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:0.08,ease:"power2.out"}},{a:.3f});')


def gh_source(ctx, t0, dur, text):
    """small source tag top-left on a real-world clip"""
    M = _m()
    eid = ctx.clip(f'<div class="ghsrc">{M.esc(text.upper())}</div>', t0, dur, 21)
    ctx.js.append(f'tl.fromTo("#{eid} .ghsrc",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.3}},{t0:.3f});')


def gh_arrow(ctx, t0, dur, x, y, label="", angle=135):
    """red arrow pointing at (x, y) on the footage; angle = direction the arrow comes FROM (deg, 0 = from the right)"""
    M = _m()
    lab = f'<div class="gharl">{M.esc(label.upper())}</div>' if label else ""
    eid = ctx.clip(f'<div class="gharrow" style="left:{x}px;top:{y}px;transform:rotate({angle}deg)"><i></i></div>{lab}', t0, dur, 20,
                   style=f"--lx:{x}px;--ly:{y}px")
    ctx.js.append(f'tl.fromTo("#{eid} .gharrow i",{{x:90,opacity:0}},{{x:0,opacity:1,duration:0.25,ease:"back.out(2)"}},{t0:.3f});'
                  f'tl.to("#{eid} .gharrow i",{{x:14,duration:0.35,yoyo:true,repeat:{max(1, int(dur / 0.35) - 2)},ease:"sine.inOut"}},{t0 + 0.25:.3f});')
    if label:
        ctx.js.append(f'tl.fromTo("#{eid} .gharl",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.25}},{t0 + 0.2:.3f});')


# ================================================================================================ FULL-SCREEN STAGES
def gh_title(ctx, t0, dur, text, sub="", bg=None, start=0.0):
    """wide-tracked statement with a pink glow; letters fade in left to right"""
    M = _m()
    back = f'<div class="ghbgv">{_med(ctx, bg, t0, dur, 11, start)}</div>' if bg else ""
    letters = "".join(f'<span>{M.esc(c) if c != " " else "&nbsp;"}</span>' for c in text.upper())
    s = f'<div class="ghtsub">{M.esc(sub.upper())}</div>' if sub else ""
    n = len(text)
    fit = "" if n <= 22 else (' style="font-size:58px;letter-spacing:.16em"' if n <= 34 else ' style="font-size:50px;letter-spacing:.1em"')
    eid = ctx.clip(f'<div class="ghnavy"></div>{back}<div class="ghtitle"><b{fit}>{letters}</b>{s}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghtitle b span",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:0.25,stagger:{min(0.05, 0.9 / max(1, len(text))):.3f}}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .ghtitle",{{scale:1}},{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if sub:
        ctx.js.append(f'tl.fromTo("#{eid} .ghtsub",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.9:.3f});')
    if bg:
        ctx.js.append(f'tl.fromTo("#{eid} .ghbgv",{{scale:1.08}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});')


def gh_article(ctx, t0, dur, outlet, headline, quote, highlight, byline="", section="GAMING"):
    """article page scrolled to the quote; `highlight` (a part of `quote`) gets a pink highlighter sweep"""
    M = _m()
    q = M.esc(quote); h = M.esc(highlight)
    q = q.replace(h, f'<mark><i></i><span>{h}</span></mark>', 1) if h and h in q else q
    nav = "".join(f"<span>{x}</span>" for x in ["News", section.title(), "Reviews", "Business", "Opinion"])
    eid = ctx.clip(f'<div class="ghpage"><div class="ghbar"><b>{M.esc(outlet)}</b><nav>{nav}</nav></div>'
                   f'<div class="ghdoc"><div class="ghsec">{M.esc(section.upper())}</div><h1>{M.esc(headline)}</h1>'
                   f'<div class="ghby">{M.esc(byline)}</div><p>{q}</p></div></div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghpage",{{y:80,scale:1.02}},{{y:-40,scale:1.12,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} mark i",{{scaleX:0}},{{scaleX:1,duration:0.55,ease:"power2.inOut"}},{t0 + 0.8:.3f});')


def gh_bars(ctx, t0, dur, rows, unit="H", title=""):
    """rows = [[label, value, color?], ...] bars grow one after another and count up to their value"""
    M = _m()
    vmax = max(float(r[1]) for r in rows) or 1
    cols = [GREEN := "#3BE36B", "#FF3B3B", VIOLET, ORANGE, BLUE]
    out = []
    for k, r in enumerate(rows):
        c = r[2] if len(r) > 2 else cols[k % len(cols)]
        out.append(f'<div class="ghrow"><div class="ghtile" style="border-color:{c}">{M.esc(str(r[0]).upper())}</div>'
                   f'<div class="ghtrack"><i style="background:{c};width:{900 * float(r[1]) / vmax:.0f}px"></i></div>'
                   f'<b class="ghval" data-v="{float(r[1])}">0{M.esc(unit)}</b></div>')
    t = f'<div class="ghbt">{M.esc(title.upper())}</div>' if title else ""
    eid = ctx.clip(f'<div class="ghtopo"></div>{t}<div class="ghbars">{"".join(out)}</div>', t0, dur, 10)
    for k, r in enumerate(rows):
        a = t0 + 0.4 + k * 0.7
        ctx.js.append(f'tl.fromTo("#{eid} .ghrow:nth-child({k + 1}) .ghtrack i",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power2.out"}},{a:.3f});'
                      f'(function(){{const e=document.querySelector("#{eid} .ghrow:nth-child({k + 1}) .ghval"),o={{v:0}};'
                      f'tl.to(o,{{v:{float(r[1])},duration:0.6,ease:"power2.out",onUpdate:()=>{{e.textContent=Math.round(o.v)+"{M.esc(unit)}"}}}},{a:.3f});}})();'
                      f'tl.fromTo("#{eid} .ghrow:nth-child({k + 1}) .ghtile",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.3}},{a - 0.2:.3f});')


def gh_post(ctx, t0, dur, handle, text, name="", img=None, likes="", kind="post"):
    """social post card on a bright blue stage; kind 'post' (tweet style) or 'comment'"""
    M = _m()
    pic = f'<div class="ghpimg">{_med(ctx, img, t0, dur, 12)}</div>' if img else ""
    meta = f'<div class="ghpmeta">{M.esc(likes)}</div>' if likes else ""
    eid = ctx.clip(f'<div class="ghblue"></div><div class="ghpost {kind}"><div class="ghph"><i></i><div><b>{M.esc(name or handle)}</b>'
                   f'<span>@{M.esc(handle.lstrip("@"))}</span></div></div><p>{M.esc(text)}</p>{pic}{meta}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghpost",{{y:120,opacity:0,rotation:-2}},{{y:0,opacity:1,rotation:0,duration:0.45,ease:"back.out(1.4)"}},{t0:.3f});'
                  f'tl.to("#{eid} .ghpost",{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0 + 0.45:.3f});')


def gh_legend(ctx, t0, dur, items, title="", times=None):
    """items = [[symbol, title, line], ...] (symbol: 1-2 characters or an emoji-free glyph like ★ ● ▲ ✚); appear one by one - each
    on its spoken word with times (set by the renderer, hf_build 2026-11-15 - never by a plan)"""
    M = _m()
    rows = "".join(f'<div class="ghli"><i>{M.esc(s)}</i><div><b>{M.esc(t)}</b><span>{M.esc(l)}</span></div></div>' for s, t, l in items)
    tt = f'<div class="ghlt">{M.esc(title.upper())}</div>' if title else ""
    eid = ctx.clip(f'<div class="ghsun"><div class="ghsky"></div></div>{tt}<div class="ghleg">{rows}</div>', t0, dur, 10)
    stg = min(0.5, (dur - 1.5) / max(1, len(items)))
    if times:
        rows_js = "".join(f'tl.fromTo("#{eid} .ghli:nth-child({k + 1})",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.35}},'
                          f'{M._line_at(times, k, t0 + 0.3 + k * stg, t0 + 0.3):.3f});' for k in range(len(items)))
    else:
        rows_js = f'tl.fromTo("#{eid} .ghli",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.35,stagger:{stg:.2f}}},{t0 + 0.3:.3f});'
    ctx.js.append(rows_js + f'tl.fromTo("#{eid} .ghsun",{{scale:1}},{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});')



# ================================================================================================ MISSED DETAILS
def _tc(sec):
    sec = max(0, int(round(sec))); return f"{sec // 60}:{sec % 60:02d}"


def gh_zoom(ctx, t0, dur, src, x, y, zoom=2.4, label="", start=0.0, tc=None, total=None, source="LAUNCH TRAILER", r=110, at=0.6, slow=False):
    """missed-details beat: the trailer frame (1920x1080 video or still) holds, then pushes in so the detail at (x, y) (SOURCE pixels) comes to the
    middle of the screen (clamped so the frame always fills it); a red ring of radius r (SCREEN pixels) draws around it, a label pops;
    tc/total add the trailer timecode bar ("0:03 / 1:31")."""
    M = _m()
    z = float(zoom)
    cx = min(max(x, 960 / z), 1920 - 960 / z); cy = min(max(y, 540 / z), 1080 - 540 / z)     # where the camera can look without showing an edge
    tx, ty = 960 - cx * z, 540 - cy * z
    sx, sy = x * z + tx, y * z + ty                                                         # the detail on screen after the push
    lab = f'<div class="ghzl">{M.esc(label.upper())}</div>' if label else ""
    tcb = ""
    if tc is not None:
        pct = 100 * tc / total if total else 0
        tcb = (f'<div class="ghtc"><span>{M.esc(source.upper())}</span><b>{_tc(tc)}' + (f' / {_tc(total)}' if total else "") + '</b></div>'
               + (f'<div class="ghscrub"><i style="width:{pct:.1f}%"></i><em style="left:{pct:.1f}%"></em></div>' if total else ""))
    ring = f'<svg class="ghring" viewBox="0 0 1920 1080"><ellipse cx="{sx:.0f}" cy="{sy:.0f}" rx="{r}" ry="{r * 0.8:.0f}" pathLength="1"/></svg>'
    eid = ctx.clip(f'<div class="ghzbg"></div><div class="ghzw">{_med(ctx, src, t0, dur, 12, start, cls="ghzv")}</div>{ring}{lab}{tcb}', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghzw",{{x:0,y:0,scale:1}},{{x:{tx:.1f},y:{ty:.1f},scale:{z},duration:0.9,ease:"power3.inOut"}},{t0 + at:.3f});'
                  f'tl.to("#{eid} .ghzw",{{x:{sx - x * z * 1.06:.1f},y:{sy - y * z * 1.06:.1f},scale:{z * 1.06:.3f},duration:{max(0.5, dur - at - 0.9):.2f},ease:"none"}},{t0 + at + 0.9:.3f});'
                  f'tl.fromTo("#{eid} .ghring ellipse",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.45,ease:"power2.out"}},{t0 + at + 0.8:.3f});')
    if label:
        ctx.js.append(f'tl.fromTo("#{eid} .ghzl",{{opacity:0,y:20,scale:.9}},{{opacity:1,y:0,scale:1,duration:0.3,ease:"back.out(2)"}},{t0 + at + 1.0:.3f});')
    if tc is not None:
        ctx.js.append(f'tl.fromTo("#{eid} .ghtc",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.3}},{t0 + 0.1:.3f});')


BED_BACK = 3          # how many shots before the picture's shot a picture card looks back for moving footage


def _bed_start(p, want, dur):
    """the start in clip p that still leaves `dur` seconds of footage after it: `want` when the clip has room, else 0.3 s in (the clip
    plays again from near its start), else None. A start past the clip's end gave HyperFrames 0 frames ("Video bgN captured 0 of
    expected N frames") and failed the WHOLE render part, its retry too - members' GTA 6 videos, 2026-11-09."""
    from studio.hf_build import _vdur
    try:
        d = _vdur(p)
    except Exception:                                                   # noqa: BLE001 - ffprobe missing / unreadable: no bed
        return None
    need = max(0.0, float(dur or 0)) + 0.1
    for s in (want, 0.3, 0.0):
        if s is not None and s >= 0 and s + need <= d:
            return round(s, 3)
    return None


def _bed(ctx, img, bed, dur=0.0):
    """the MOVING footage under a picture card -> (clip path, start in that clip) or (None, 0) = the blurred picture instead.
    "prev" = the clip of the shot just before the picture's shot, carrying on from where that shot ended when the clip has the room
    (else from near its start); an image shot just before -> up to BED_BACK shots back; "media:<shot id>"; a file path. Every start
    leaves `dur` seconds of footage after it (_bed_start)."""
    import json as _json, re as _re
    b = str(bed or "").strip()
    if not b:
        return None, 0.0
    if b.lower() not in ("prev", "previous") and not b.startswith("media:"):
        p = b if os.path.isabs(b) else os.path.join(ROOT, b)
        s = _bed_start(p, 0.3, dur) if os.path.isfile(p) and _vid(p) else None
        return (p, s) if s is not None else (None, 0.0)
    root = os.path.dirname(os.path.abspath(ctx.hf))
    me = os.path.basename(str(img or ""))
    for base in [root] + ([_re.sub(r"_p\d+$", "", root)] if _re.search(r"_p\d+$", root) else []):
        try:
            reg = _json.load(open(os.path.join(base, "sources.json"), encoding="utf-8"))
            shots = _json.load(open(os.path.join(base, "plan.json"), encoding="utf-8")).get("shots") or []
        except (OSError, ValueError):
            continue
        if b.startswith("media:"):
            e = reg.get(b[6:].strip()) or {}
            p = os.path.join(base, e.get("file") or "")
            if not (e.get("file") and os.path.isfile(p) and _vid(p)):
                continue                                                # a render part holds only its own shots: the main project next
            s = _bed_start(p, 0.3, dur)
            return (p, s) if s is not None else (None, 0.0)
        k = next((i for i, s in enumerate(shots) if me and os.path.basename((reg.get(str(s.get("id"))) or {}).get("file") or "") == me), None)
        if k is None:
            continue
        for j in range(k - 1, max(-1, k - 1 - BED_BACK), -1):
            e = reg.get(str(shots[j].get("id"))) or {}
            p = os.path.join(base, e.get("file") or "")
            if not (e.get("file") and os.path.isfile(p) and _vid(p)):
                continue
            try:                                                        # carry on from where the shot just before ended
                want = 0.3 + max(0.0, float(shots[k].get("start", 0)) - float(shots[j].get("start", 0))) if j == k - 1 else None
            except (TypeError, ValueError):
                want = None
            s = _bed_start(p, want, dur)
            if s is not None:
                return p, s
        # nothing in this folder: a render part's first shots have no clip before them in the part - the main project's plan (its
        # starts are the video's own, so the carry-on start stays right) looks back next
    return None, 0.0


def gh_pip(ctx, t0, dur, img, bed="prev", label="", streak=True):
    """an official screenshot (or any picture) as a framed card OVER moving footage (2026-11-07, research/gta6_deeper/REPORT.md: a
    winning GTA 6 upload shows Rockstar's screenshots this way): the picture never moves, the footage behind it stays sharp and keeps
    playing - bed = "prev" (the clip of the shot just before, carrying on), "media:<shot id>" or a clip path; no clip found = a blurred
    dark copy of the picture. A slanted light streak wipes the card in (0.40 s) and out (0.30 s); label = a small caption under it.
    Put it on an IMAGE shot (an official screenshot): img = that shot's own picture (the build fills it)."""
    M = _m()
    bp, bs = _bed(ctx, img, bed, dur)
    if bp:
        ctx.bg(bp, t0, dur, move="none", start=round(bs, 3))
    else:
        ctx.clip(f'<div class="ghpipb" style="background-image:url({ctx.media(img)})"></div>', t0, dur, 4)
    w, h = 1344, 756                                                    # the card: 70 % of the frame, the picture's own shape
    try:
        from PIL import Image
        with Image.open(img) as im:
            a = im.size[0] / max(1, im.size[1])
        w, h = (round(h * a), h) if a < w / h else (w, round(w / a))
    except Exception:                                                   # noqa: BLE001
        pass
    x, y = (1920 - w) // 2, (1080 - h) // 2 - (24 if label else 0)
    cap = f'<div class="ghpl" style="top:{y + h + 26}px">{M.esc(str(label).upper())}</div>' if label else ""
    stk = f'<div class="ghstk" style="left:{x - 140}px;top:{y - 40}px;height:{h + 80}px"></div>' if streak else ""
    eid = ctx.clip(f'<div class="ghpip" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><img src="{ctx.media(img)}"/></div>{stk}{cap}',
                   t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} .ghpip",{{clipPath:"inset(0% 100% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:0.4,ease:"power2.out"}},{t0 + 0.05:.3f});'
                  f'tl.to("#{eid} .ghpip",{{clipPath:"inset(0% 0% 0% 100%)",duration:0.3,ease:"power2.in"}},{t0 + max(dur - 0.34, 0.6):.3f});')
    if streak:
        ctx.js.append(f'tl.fromTo("#{eid} .ghstk",{{x:0,opacity:1}},{{x:{w + 140},duration:0.4,ease:"power2.out"}},{t0 + 0.05:.3f});'
                      f'tl.set("#{eid} .ghstk",{{opacity:0}},{t0 + 0.46:.3f});'
                      f'tl.fromTo("#{eid} .ghstk",{{x:0,opacity:1}},{{x:{w + 140},duration:0.3,ease:"power2.in"}},{t0 + max(dur - 0.34, 0.6):.3f});'
                      f'tl.set("#{eid} .ghstk",{{opacity:0}},{t0 + max(dur - 0.03, 0.9):.3f});')
    if label:
        ctx.js.append(f'tl.fromTo("#{eid} .ghpl",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.3}},{t0 + 0.35:.3f});'
                      f'tl.to("#{eid} .ghpl",{{opacity:0,duration:0.2}},{t0 + max(dur - 0.34, 0.6):.3f});')


def gh_spot(ctx, t0, dur, items, title="SPOTTED IN THE TRAILER", times=None):
    """checklist of details spotted, ticking in one by one: items = [[text, sub], ...] - each on its spoken word with times (set by
    the renderer, hf_build 2026-11-15 - never by a plan)"""
    M = _m()
    rows = "".join(f'<div class="ghsp"><i></i><div><b>{M.esc(a)}</b>' + (f'<span>{M.esc(b)}</span>' if b else "") + '</div></div>' for a, b in items)
    eid = ctx.clip(f'<div class="ghtopo"></div><div class="ghspt">{M.esc(title.upper())}</div><div class="ghspl">{rows}</div>', t0, dur, 10)
    if times:
        stg = min(0.9, (dur - 1) / max(1, len(items)))
        at = [M._line_at(times, k, t0 + 0.3 + k * stg, t0 + 0.3) for k in range(len(items))]
        ctx.js.append("".join(f'tl.fromTo("#{eid} .ghsp:nth-child({k + 1})",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.3}},{a:.3f});'
                              f'tl.fromTo("#{eid} .ghsp:nth-child({k + 1}) i",{{scale:0}},{{scale:1,duration:0.25,ease:"back.out(3)"}},{a + 0.15:.3f});'
                              for k, a in enumerate(at))
                      + f'tl.fromTo("#{eid} .ghspl",{{scale:1}},{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
        return
    ctx.js.append(f'tl.fromTo("#{eid} .ghsp",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.3,stagger:{min(0.9, (dur - 1) / max(1, len(items))):.2f}}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} .ghspl",{{scale:1}},{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .ghsp i",{{scale:0}},{{scale:1,duration:0.25,ease:"back.out(3)",stagger:{min(0.9, (dur - 1) / max(1, len(items))):.2f}}},{t0 + 0.45:.3f});')

# ================================================================================================ GTA 6 FARM (2026-11-04)
LEONIDA = {"w": 1000, "h": 969, "d": "M798.5,0.0 L797.2,6.0 L793.5,19.9 L790.9,25.6 L791.5,36.2 L793.0,46.4 L799.1,59.6 L808.3,113.7 L814.6,132.4 L825.9,183.1 L844.6,232.2 L871.0,291.5 L914.3,363.4 L919.5,373.7 L913.8,382.3 L912.1,391.3 L911.6,404.9 L913.2,418.1 L918.3,434.3 L928.1,459.0 L922.6,454.0 L908.4,418.6 L906.7,397.8 L908.8,368.3 L905.4,369.0 L902.7,378.6 L901.2,389.9 L897.6,394.2 L892.7,377.0 L893.0,369.3 L898.3,360.2 L896.7,356.9 L888.3,352.3 L886.5,345.0 L887.6,337.7 L882.7,333.9 L878.9,334.1 L881.5,351.9 L885.5,362.8 L890.5,389.0 L898.5,404.8 L903.2,418.1 L957.9,560.1 L970.9,578.1 L975.7,591.1 L980.6,618.2 L981.8,653.1 L972.8,716.8 L970.8,760.2 L969.5,758.9 L968.7,754.3 L966.6,753.7 L958.8,773.6 L948.3,791.5 L944.8,819.4 L939.7,833.4 L924.6,848.2 L915.1,847.8 L892.1,858.9 L875.8,856.0 L856.5,862.3 L843.8,861.6 L836.5,848.4 L837.6,842.5 L840.5,836.6 L845.5,835.2 L862.5,849.0 L865.8,843.2 L860.6,836.3 L850.7,832.4 L843.4,828.2 L828.8,796.7 L813.5,775.0 L811.0,760.6 L784.7,751.8 L765.7,738.4 L753.4,714.7 L746.3,672.6 L737.9,667.8 L734.3,664.6 L742.5,648.9 L751.1,635.8 L744.3,639.1 L739.3,643.9 L732.9,655.5 L728.2,657.3 L723.9,655.5 L719.0,633.3 L720.4,606.0 L727.3,595.8 L716.7,595.6 L705.7,599.4 L707.3,608.5 L705.7,613.5 L697.7,612.2 L691.6,609.1 L683.3,599.6 L672.1,581.5 L649.0,531.8 L644.5,524.8 L636.8,517.4 L640.4,515.1 L647.0,513.8 L661.8,491.4 L673.5,477.8 L677.4,468.5 L676.7,464.5 L671.5,458.7 L664.8,463.7 L661.9,462.3 L654.2,450.5 L647.0,447.2 L641.9,449.8 L647.3,459.4 L652.1,463.0 L650.2,477.0 L648.3,481.5 L643.8,485.5 L636.7,483.4 L633.2,486.8 L629.0,483.2 L624.8,477.1 L620.2,466.9 L632.4,410.0 L643.8,373.7 L645.1,332.3 L645.9,326.2 L645.0,315.2 L629.8,291.2 L562.5,232.9 L510.4,163.8 L465.3,137.9 L431.0,143.6 L425.1,148.8 L422.5,155.6 L424.7,163.3 L421.6,166.5 L412.4,166.1 L400.0,167.9 L367.7,186.1 L356.3,185.4 L345.9,190.1 L338.2,193.7 L317.9,195.6 L300.8,199.6 L293.4,197.4 L288.5,186.9 L288.5,176.0 L292.5,184.3 L298.5,190.9 L301.3,188.3 L302.3,182.5 L296.3,171.1 L276.9,156.6 L254.7,135.3 L261.5,136.0 L263.2,131.4 L256.3,125.4 L259.2,118.5 L264.1,111.2 L254.7,112.3 L246.3,117.4 L246.1,123.7 L244.4,128.7 L239.9,128.0 L231.5,121.8 L190.3,104.6 L154.3,94.9 L181.9,90.5 L196.9,93.9 L195.1,88.7 L191.5,85.4 L179.7,81.2 L164.6,82.8 L155.1,80.8 L145.4,85.0 L134.7,91.1 L125.2,94.3 L88.0,98.8 L57.9,103.6 L62.7,98.5 L67.9,95.2 L85.7,90.2 L88.4,79.9 L84.2,69.9 L79.5,72.3 L74.6,80.1 L68.5,74.5 L61.9,74.5 L60.0,86.9 L51.5,95.2 L47.6,103.6 L22.5,110.1 L19.3,107.9 L26.6,100.0 L26.0,95.6 L17.6,99.4 L3.6,114.4 L0.0,114.8 L0.0,0.0 Z M724.2,669.9 L719.6,673.7 L710.3,670.9 L705.2,665.9 L703.0,656.1 L711.2,666.4 L714.1,668.8 L724.2,669.9 Z M718.2,655.5 L718.0,664.0 L711.5,649.7 L707.2,633.8 L713.4,639.0 L718.2,655.5 Z M937.8,861.0 L912.2,888.4 L915.0,881.5 L925.0,866.8 L928.3,859.9 L935.0,855.6 L941.3,847.6 L941.8,838.4 L950.9,832.0 L953.9,831.0 L937.8,861.0 Z M814.9,932.6 L811.0,935.6 L809.2,934.7 L809.2,930.3 L803.7,920.7 L803.9,918.1 L816.5,927.6 L816.8,930.1 L814.9,932.6 Z M880.1,910.3 L877.6,910.3 L878.9,908.2 L883.9,904.1 L885.8,905.7 L885.6,907.8 L880.1,910.3 Z M904.7,895.8 L901.3,896.5 L906.4,890.3 L907.8,890.7 L904.7,895.8 Z M852.4,923.0 L846.5,926.4 L840.3,923.9 L847.1,920.4 L867.0,916.7 L859.5,921.3 L852.4,923.0 Z M804.0,11.4 L798.3,47.0 L795.8,34.4 L795.5,22.2 L799.9,15.0 L804.0,11.4 Z M784.9,940.0 L776.6,941.4 L783.3,935.7 L785.5,927.0 L789.5,933.8 L789.4,937.9 L784.9,940.0 Z M963.0,549.6 L965.1,560.4 L953.2,535.5 L938.6,496.5 L930.7,466.3 L936.0,474.4 L941.2,491.3 L963.0,549.6 Z M756.9,948.1 L753.6,948.4 L753.4,946.1 L759.0,943.4 L762.8,943.6 L762.6,946.6 L756.9,948.1 Z M353.8,205.1 L340.9,210.3 L326.9,206.5 L335.6,205.8 L341.9,207.4 L357.8,199.9 L366.2,194.2 L375.9,192.0 L353.8,205.1 Z"}
# region pins on the built-in outline: only the three whose real-world twin the official footage makes plain (place others by eye)
REGION_PINS = {"vice_city": ("VICE CITY", 963, 769), "leonida_keys": ("LEONIDA KEYS", 819, 928), "grassrivers": ("GRASSRIVERS", 871, 758)}
STAMPS = {"confirmed": ("CONFIRMED", "#3BE36B"), "reported": ("REPORTED", "#3AD7FF"), "rumour": ("RUMOUR", "#FF8A3D"),
          "rumor": ("RUMOR", "#FF8A3D"), "leak": ("LEAK", "#FF2B2B"), "fake": ("FAKE", "#FF2B2B"), "spoilers": ("SPOILERS", "#FF2E93"),
          "official": ("OFFICIAL", "#3BE36B"), "unconfirmed": ("UNCONFIRMED", "#FF8A3D"),
          "gone": ("GONE IN GTA 6", "#FF2B2B")}                    # (2026-11-08: an "only in GTA 5" item, zFW's verdict on every entry)


def stamp_ripple(col, w, h, sub=False):
    """the winners' ripple under a slammed stamp (aYF 203.4, research/gta_anim_study_1108): a thin ellipse round the stamp that grows
    and fades in ~0.5 s - inline styles only, so it looks the same in every GTA style that borrows the stamp. w / h = the stamp's
    rough size (px) -> (html, js(selector_of_its_wrapper, t))"""
    w, h = max(200, w), max(110, h + (34 if sub else 0))
    html = (f'<i class="ghrip" style="position:absolute;left:{-w / 2:.0f}px;top:{-h / 2:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
            f'border:3px solid {col};border-radius:50%;opacity:0;box-shadow:0 0 12px {col}"></i>')
    return html, lambda sel, t: (f'tl.fromTo("{sel} .ghrip",{{opacity:.9,scale:.8}},{{opacity:0,scale:1.5,duration:.5,ease:"power2.out"}},'
                                 f'{t:.3f});')


def stamp_slam(sel, wrap, t, opacity=1):
    """the winners' slam (aYF 129.2 / 473.3, 2J37, zFW): the stamp (sel) 125 % -> 100 % in 0.1 s, no fade-in, then one 2 px settle of
    its wrapper (wrap: the zero-size point it is centred on - the stamp's own translate(-50%, -50%) stays untouched)"""
    return (f'tl.fromTo("{sel}",{{scale:1.25,opacity:{opacity}}},{{scale:1,opacity:{opacity},duration:.1,ease:"power3.out"}},{t:.3f});'
            f'tl.fromTo("{wrap}",{{y:0}},{{y:2,duration:.05,yoyo:true,repeat:1,ease:"sine.inOut"}},{t + 0.1:.3f});'
            f'tl.set("{wrap}",{{y:0}},{t + 0.21:.3f});')


def gh_chapter(ctx, t0, dur, n, title, sub="", bg=None, start=0.0):
    """chapter card for the chaptered GTA 6 formats: a huge outlined number, the title wiping in from the left, a neon sunset bar under
    it; bg = the shot's own footage behind it (darkened)"""
    M = _m()
    back = f'<div class="ghbgv">{_med(ctx, bg, t0, dur, 11, start)}</div>' if bg else ""
    num = f"{int(n):02d}" if str(n).isdigit() else str(n)
    s_ = f'<div class="ghchs">{M.esc(sub.upper())}</div>' if sub else ""
    fs = 104 if len(title) <= 16 else 88 if len(title) <= 26 else 72
    eid = ctx.clip(f'<div class="ghnavy"></div>{back}<div class="ghchn">{M.esc(num)}</div><div class="ghchk">CHAPTER {M.esc(num)}</div>'
                   f'<div class="ghcht"><b style="font-size:{fs}px">{M.esc(title.upper())}</b></div><div class="ghchb"><i></i></div>{s_}', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghchn",{{x:-120,opacity:0}},{{x:0,opacity:1,duration:0.5,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.fromTo("#{eid} .ghchk",{{opacity:0,y:-16}},{{opacity:1,y:0,duration:0.3}},{t0 + 0.25:.3f});'
                  f'tl.fromTo("#{eid} .ghcht b",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.55,ease:"power2.out"}},{t0 + 0.35:.3f});'
                  f'tl.fromTo("#{eid} .ghchb i",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power2.inOut"}},{t0 + 0.5:.3f});'
                  f'tl.fromTo("#{eid} .ghcht,#{eid} .ghchn",{{scale:1}},{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if sub:
        ctx.js.append(f'tl.fromTo("#{eid} .ghchs",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.9:.3f});')
    if bg:
        ctx.js.append(f'tl.fromTo("#{eid} .ghbgv",{{scale:1.08}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});')


def gh_map(ctx, t0, dur, pins, title="LEONIDA", sub="", img=None, focus=None):
    """map stage. Built-in: the Leonida outline (Rockstar's version of Florida; the coastline from Natural Earth, public domain) on a night
    grid - or img = a map picture (an official screenshot, the in-game map after launch). pins = [[name, x, y], ...] with x / y in 0-1
    of the map, or a region key ("vice_city", "leonida_keys", "grassrivers" - REGION_PINS); they drop one by one; focus = a pin's index:
    the camera pushes in on it at the end. A guessed position is said as a guess in the narration ("roughly here")."""
    M = _m()
    mw, mh = (860, 860) if img else (int(LEONIDA["w"] * 0.86), int(LEONIDA["h"] * 0.86))
    mx, my = 1920 - mw - 140, (1080 - mh) // 2 + 20
    if img:
        base = f'<div class="ghmimg" style="left:{mx}px;top:{my}px;width:{mw}px;height:{mh}px">{_med(ctx, img, t0, dur, 12)}</div>'
    else:
        base = (f'<svg class="ghmsvg" style="left:{mx}px;top:{my}px;width:{mw}px;height:{mh}px" viewBox="0 0 {LEONIDA["w"]} {LEONIDA["h"]}">'
                f'<path d="{LEONIDA["d"]}"/></svg>')
    P = []
    for p in pins or []:
        if isinstance(p, str):
            nm, px, py = REGION_PINS[p]
            P.append((nm, px / LEONIDA["w"], py / LEONIDA["h"]))
        elif isinstance(p, dict):
            P.append((str(p.get("name", "")), float(p["x"]), float(p["y"])))
        else:
            P.append((str(p[0]), float(p[1]), float(p[2])))
    boxes, pins_h = [], []
    pts = [(mx + x * mw, my + y * mh) for _n, x, y in P]
    tight = any(math.dist(pts[i], pts[j]) < 170 for i in range(len(pts)) for j in range(i))
    for k, (nm, x, y) in enumerate(P):
        px_, py_ = pts[k]
        if tight:                                        # pins close together: numbered pins + a legend beside the map (no crossing labels)
            pins_h.append(f'<div class="ghpin n" style="left:{px_:.0f}px;top:{py_:.0f}px"><i></i><em></em><u>{k + 1}</u></div>')
            continue
        w_ = 22 * len(nm) + 34                           # else each label beside its pin (east side: left of it), else above / below it,
        cands = []                                       # else shifted up / down with a leader line - never over another pin or label
        for side in (("l", "r") if x > 0.62 else ("r", "l")):
            x0 = px_ - 26 - w_ if side == "l" else px_ + 26
            for off in (0, -60, 60, -120, 120, -180, 180):
                cands.append((side, x0, py_ - 34 + off, off))
        cands[2:2] = [("u", px_ - w_ / 2, py_ - 112, 0), ("d", px_ - w_ / 2, py_ + 22, 0)]
        pick = cands[0]
        for c in cands:
            _s, x0, y0, _o = c
            if x0 < 20 or x0 + w_ > 1900 or y0 < 20 or y0 + 48 > 1060:
                continue
            if any(x0 - 8 < bx1 and bx0 < x0 + w_ + 8 and y0 - 8 < by1 and by0 < y0 + 56 for bx0, by0, bx1, by1 in boxes):
                continue
            if any(j != k and x0 - 18 < qx < x0 + w_ + 18 and y0 - 50 < qy < y0 + 60 for j, (qx, qy) in enumerate(pts)):
                continue
            pick = c; break
        side, x0, y0, dy = pick
        boxes.append((x0, y0, x0 + w_, y0 + 48))
        if side in ("u", "d"):
            lab, lead = f'<b class="c" style="left:{x0 - px_:.0f}px;top:{y0 - py_:.0f}px">{M.esc(nm.upper())}</b>', ""
        else:
            lab = f'<b class="{side}" style="top:{y0 - py_:.0f}px">{M.esc(nm.upper())}</b>'
            lead = (f'<s style="{"right" if side == "l" else "left"}:6px;top:{min(0, dy):.0f}px;height:{abs(dy):.0f}px"></s>' if dy else "")
        pins_h.append(f'<div class="ghpin" style="left:{px_:.0f}px;top:{py_:.0f}px"><i></i><em></em>{lead}{lab}</div>')
    legend = ("<div class=\"ghmleg\">" + "".join(f'<div><u>{k + 1}</u>{M.esc(nm.upper())}</div>' for k, (nm, _x, _y) in enumerate(P)) + "</div>"
              if tight else "")
    pins_h = "".join(pins_h)
    s_ = f'<div class="ghmsub">{M.esc(sub.upper())}</div>' if sub else ""
    eid = ctx.clip(f'<div class="ghmapbg"></div><div class="ghmw">{base}{pins_h}</div><div class="ghmt">{M.esc(title.upper())}</div>{s_}{legend}',
                   t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ghmsvg,#{eid} .ghmimg",{{opacity:0,scale:.94}},{{opacity:1,scale:1,duration:0.6,ease:"power2.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .ghmt",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.45,ease:"power3.out"}},{t0 + 0.15:.3f});')
    step = min(0.7, max(0.25, (dur - 1.6 - (1.2 if focus is not None else 0)) / max(1, len(P))))
    if legend:                                           # the legend box appears with its first pin (never an empty box)
        ctx.js.append(f'tl.fromTo("#{eid} .ghmleg",{{opacity:0}},{{opacity:1,duration:0.25}},{t0 + 0.75:.3f});')
    for k in range(len(P)):
        a = t0 + 0.6 + k * step
        sel = f"#{eid} .ghpin:nth-of-type({k + 1})"
        ctx.js.append(f'tl.fromTo("{sel} i",{{y:-60,opacity:0}},{{y:0,opacity:1,duration:0.35,ease:"bounce.out"}},{a:.3f});'
                      f'tl.fromTo("{sel} em",{{scale:.2,opacity:.9}},{{scale:2.4,opacity:0,duration:1.1,repeat:1}},{a + 0.3:.3f});'
                      f'tl.fromTo("{sel} b,{sel} u",{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2)"}},{a + 0.25:.3f});'
                      f'tl.fromTo("#{eid} .ghmleg div:nth-child({k + 1})",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.3}},{a + 0.2:.3f});')
    if sub:
        ctx.js.append(f'tl.fromTo("#{eid} .ghmsub",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.5:.3f});')
    if focus is not None and 0 <= int(focus) < len(P):
        nm, x, y = P[int(focus)]
        z = 1.9; fx, fy = mx + x * mw, my + y * mh
        ctx.js.append(f'tl.to("#{eid} .ghmw",{{x:{960 - fx * z:.0f},y:{540 - fy * z:.0f},scale:{z},duration:1.1,ease:"power3.inOut"}},{t0 + dur - 1.6:.3f});'
                      f'tl.to("#{eid} .ghmt,#{eid} .ghmsub",{{opacity:0,duration:0.4}},{t0 + dur - 1.6:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("#{eid} .ghmw",{{scale:1}},{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0:.3f});')


def _css_rule(css, sel):
    """the declarations of the LAST rule for exactly `sel` in css ("" when there is none) - the one the page applies"""
    got = re.findall(r"(?:^|[}\s])" + re.escape(sel).replace(r"\ ", r"\s+") + r"\s*\{([^{}]*)\}", css or "")
    return got[-1] if got else ""


def _decl(rule, prop, default=None):
    m = re.search(r"(?:^|[;{\s])" + re.escape(prop) + r"\s*:\s*([^;]+)", rule or "")
    return m.group(1).strip() if m else default


def _px(v, default):
    m = re.match(r"\s*(-?[\d.]+)\s*(px|em)?", str(v or ""))
    return float(m.group(1)) if m else float(default)


def _stamp_look(ctx):
    """how the page draws gh_stamp: its host style's own .ghstamp restyle (Sunset Countdown, Reveal Radar - the host's CSS comes last
    on the page) or Game Hype's -> the word's and the sub line's (font file, px, letter-spacing em, line-height), the padding + border
    of both sides (padx / pady) and the sub line's gap. hf_build keeps another BORROWED style's restyle off the page (one look a page)"""
    th = getattr(ctx, "theme", None) or {}
    host = (th.get("css") or "") if isinstance(th, dict) else ""
    css = host if _css_rule(host, ".ghstamp b") else CSS
    faces = list((th.get("faces") or []) if isinstance(th, dict) else []) + THEME["faces"]

    def face(rule, fallback):
        fam = str(_decl(rule, "font-family", "") or "").split(",")[0].strip().strip("'\"")
        wt = str(_decl(rule, "font-weight", "400") or "400").strip()
        cands = [(f, w) for nm, f, w in faces if nm == fam]
        for f, w in cands:
            ws = str(w).split()
            if wt in ws or (len(ws) == 2 and ws[0].isdigit() and ws[1].isdigit() and wt.isdigit() and int(ws[0]) <= int(wt) <= int(ws[1])):
                return f
        return cands[0][0] if cands else fallback
    box, b, sp = _css_rule(css, ".ghstamp"), _css_rule(css, ".ghstamp b"), _css_rule(css, ".ghstamp span")
    pad = [_px(p, 0) for p in str(_decl(box, "padding", "14px 34px 12px")).split()][:4] or [0.0]
    pad = (pad * 4)[:4] if len(pad) == 1 else (pad + pad)[:4] if len(pad) == 2 else (pad + [pad[1]])[:4] if len(pad) == 3 else pad
    bd = _px(_decl(box, "border", "9px"), 9)
    wpx, spx = _px(_decl(b, "font-size", "92px"), 92), _px(_decl(sp, "font-size", "26px"), 26)
    return {"word": (face(b, "Montserrat-Black.ttf"), wpx, _px(_decl(b, "letter-spacing", "0"), 0), _px(_decl(b, "line-height", "1"), 1)),
            "sub": (face(sp, "Montserrat-Bold.ttf"), spx, _px(_decl(sp, "letter-spacing", "0"), 0), 1.22),
            "padx": pad[1] + pad[3] + 2 * bd, "pady": pad[0] + pad[2] + 2 * bd, "gap": _px(_decl(sp, "margin-top", "6px"), 6)}


def stamp_size(ctx, word, sub=""):
    """(w, h) px of gh_stamp's box at 1x on this page (measured: the word's own font, its letter-spacing, padding and border)"""
    from studio import gtakit as K
    L = _stamp_look(ctx)
    f, px, ls, lh = L["word"]
    w = K.text_w(str(word).upper(), px, f, ls)
    h = px * (lh if lh <= 3 else lh / px)
    if sub:
        sf, spx, sls, slh = L["sub"]
        w = max(w, K.text_w(str(sub).upper(), spx, sf, sls))
        h += L["gap"] + spx * slh
    return w + L["padx"], h + L["pady"]


def gh_stamp(ctx, t0, dur, kind="confirmed", text=None, sub="", x=1440, y=230, angle=-8, slam=False, ring=False, size="", hold=0):
    """a proof stamp slammed onto the footage - a hype accent only where the line itself says it, never one per claim: kind confirmed
    (green) / reported (cyan) / rumour (orange) / leak, fake (red) / spoilers (pink) / official / unconfirmed / gone (GONE IN GTA 6,
    red); text overrides the word, sub = a small line under it (the source: "ROCKSTAR NEWSWIRE", "BLOOMBERG"). x, y = the stamp's
    centre on the 1920x1080 frame (keep it off faces). 2026-11-08, the winners' stamp (research/gta_anim_study_1108): slam = 125 % ->
    100 % in 0.1 s with one 2 px settle (instead of 240 % + a shake), ring = a thin ripple that grows and fades in ~0.5 s, size "big" =
    ~40 % of the frame wide (aYF's 35-45 %, for an empty corner; never smaller than the normal stamp; kept inside the frame), hold = it
    stays on over the next plain footage shots (a block the line names, e.g. an only-in-GTA-5 list). Without them: the old stamp. On
    older-game footage (it gets a game tag top-right) a stamp that reaches the tag's corner sends the tag to the top-left."""
    M = _m()
    from studio import gtakit as K
    word, col = STAMPS.get(str(kind).lower(), (str(kind).upper(), "#FF8A3D"))
    word = (text or word).upper()
    s_ = f'<span>{M.esc(sub.upper())}</span>' if sub else ""
    big = str(size or "").strip().lower() in ("big", "large", "xl")
    slam, ring = slam is True or str(slam).strip().lower() in ("true", "1", "yes"), ring is True or str(ring).strip().lower() in ("true", "1", "yes")
    k = 1.0
    w1, h1 = stamp_size(ctx, word, sub)                   # its real box at 1x, in the font the page draws it in (2026-11-08: the old
    if big:                                               # ~44 px a letter guess was 30-45 % short - a big stamp ran off the frame)
        k = round(max(1.0, min(1.6, 780 / w1)), 2)        # ~40 % of the frame wide (aYF: 35-45 %), never below the normal stamp
        bx = K.rot_box(0, 0, w1 * k, h1 * k, angle)
        hw, hh = bx[2] + 4, bx[3] + 4                     # (+ the drop shadow)
        try:
            x, y = min(max(float(x), hw + 40), 1880 - hw), min(max(float(y), hh + 40), 1040 - hh)
        except (TypeError, ValueError):
            x, y = 1880 - hw, hh + 40
        x, y = (960 if hw * 2 + 80 > 1920 else round(x)), round(y)
    try:                                                  # the game tag (older-game footage) leaves the stamp's corner
        corner = K.tag_corner(K.rot_box(float(x), float(y), w1 * k, h1 * k, angle))
    except (TypeError, ValueError):
        corner = None
    if corner:
        K.frame(ctx, K.OVER, corner=corner)
    rip, rip_js = stamp_ripple(col, len(word) * 61 + 110, 150, bool(sub)) if ring else ("", None)
    eid = ctx.clip(f'<div class="ghstw" style="left:{x}px;top:{y}px;transform:rotate({angle}deg){f" scale({k})" if big else ""}">{rip}'
                   f'<div class="ghstamp" style="--c:{col}"><b>{M.esc(word)}</b>{s_}</div></div>', t0, dur, 21)
    if slam:
        ctx.js.append(stamp_slam(f"#{eid} .ghstamp", f"#{eid} .ghstw", t0))
    else:
        ctx.js.append(f'tl.fromTo("#{eid} .ghstamp",{{scale:2.4,opacity:0}},{{scale:1,opacity:1,duration:0.16,ease:"power4.in"}},{t0:.3f});'
                      f'tl.fromTo("#{eid} .ghstw",{{x:-6}},{{x:6,duration:0.04,repeat:3,yoyo:true}},{t0 + 0.16:.3f});'
                      f'tl.set("#{eid} .ghstw",{{x:0}},{t0 + 0.34:.3f});')
    if rip_js:
        ctx.js.append(rip_js(f"#{eid}", t0 + (0.06 if slam else 0.16)))
    _out(ctx, eid, ".ghstamp", t0, dur, 0.2)


def gh_countdown(ctx, t0, dur, days, label="DAYS UNTIL GTA 6", date="NOVEMBER 19, 2026", bg=None, start=0.0):
    """launch countdown: the number rolls down from days + 9 to `days` (the days left on the day the video goes out - set it from the
    publish date), the label and the date under it; a sunset stage, or the shot's footage behind (darkened) when bg"""
    M = _m()
    back = f'<div class="ghbgv">{_med(ctx, bg, t0, dur, 11, start)}</div>' if bg else '<div class="ghsun"><div class="ghsky"></div></div>'
    d = int(days)
    eid = ctx.clip(f'{back}<div class="ghcd"><b class="ghcdn">{d + 9}</b><div class="ghcdl">{M.esc(label.upper())}</div>'
                   f'<div class="ghcdd">{M.esc(date.upper())}</div></div>', t0, dur, 10)
    ctx.js.append(f'(function(){{const e=document.querySelector("#{eid} .ghcdn"),o={{v:{d + 9}}};'
                  f'tl.to(o,{{v:{d},duration:1.1,ease:"power3.out",onUpdate:()=>{{e.textContent=Math.round(o.v)}}}},{t0 + 0.2:.3f});}})();'
                  f'tl.fromTo("#{eid} .ghcdn",{{scale:1.3,opacity:0}},{{scale:1,opacity:1,duration:0.35,ease:"power3.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .ghcdl",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .ghcdd",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 1.0:.3f});'
                  f'tl.fromTo("#{eid} .ghcd",{{scale:1}},{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if bg:
        ctx.js.append(f'tl.fromTo("#{eid} .ghbgv",{{scale:1.08}},{{scale:1,duration:{dur:.2f},ease:"none"}},{t0:.3f});')


TOPO = ("repeating-radial-gradient(ellipse at 30% 40%,transparent 0 38px,rgba(255,255,255,.035) 38px 40px),"
        "repeating-radial-gradient(ellipse at 75% 70%,transparent 0 52px,rgba(255,255,255,.03) 52px 54px)")
SKY = ("linear-gradient(180deg,#2a0f4a 0%,#7B2CBF 30%,#FF2E93 62%,#FF8A3D 86%,#FFC56B 100%)")
SKYLINE = ("linear-gradient(#170828,#170828) 0 100%/100% 120px no-repeat,"
           "linear-gradient(#170828,#170828) 8% 100%/60px 300px no-repeat,linear-gradient(#170828,#170828) 14% 100%/90px 220px no-repeat,"
           "linear-gradient(#170828,#170828) 22% 100%/50px 380px no-repeat,linear-gradient(#170828,#170828) 70% 100%/80px 340px no-repeat,"
           "linear-gradient(#170828,#170828) 78% 100%/60px 260px no-repeat,linear-gradient(#170828,#170828) 86% 100%/110px 420px no-repeat,"
           "linear-gradient(#170828,#170828) 94% 100%/70px 240px no-repeat")

CSS = """
.ghword{position:absolute;left:0;width:1920px;text-align:center;font-family:'GHK';font-weight:900;font-style:italic;font-size:112px;letter-spacing:.01em;color:__Y__;
  -webkit-text-stroke:5px #000;paint-order:stroke fill;text-shadow:0 6px 0 rgba(0,0,0,.55)}
.ghsrc{position:absolute;left:30px;top:24px;font-family:'GHB';font-weight:700;font-size:22px;letter-spacing:.06em;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.8)}
.gharrow{position:absolute;width:0;height:0}
.gharrow i{position:absolute;left:0;top:-18px;width:150px;height:36px;background:#FF2B2B;clip-path:polygon(0 50%,34% 0,34% 30%,100% 30%,100% 70%,34% 70%,34% 100%);
  filter:drop-shadow(0 4px 6px rgba(0,0,0,.6))}
.gharl{position:absolute;left:calc(var(--lx) + 40px);top:calc(var(--ly) + 60px);padding:6px 16px;background:#FF2B2B;font-family:'GHK';font-weight:900;font-size:34px;color:#fff}
.ghnavy{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,#1b1f3d 0%,__N__ 70%)}
.ghbgv{position:absolute;inset:0}.ghbgv video,.ghbgv img{width:100%;height:100%;object-fit:cover;filter:brightness(.35) saturate(1.2)}
.ghtitle{position:absolute;left:160px;top:440px;width:1600px;text-align:center}
.ghtitle b{display:block;font-family:'GHB';font-weight:600;font-size:64px;letter-spacing:.32em;line-height:1.35;color:#fff6fb;
  text-shadow:0 0 10px __P__,0 0 26px __P__,0 0 50px rgba(255,46,147,.6)}
.ghtsub{margin-top:24px;font-family:'GHB';font-weight:600;font-size:28px;letter-spacing:.4em;color:#ffb3d6}
.ghpage{position:absolute;inset:0;background:#f7f7f9;transform-origin:30% 40%}
.ghbar{height:110px;background:linear-gradient(90deg,__V__,__P__);display:flex;align-items:center;gap:60px;padding:0 70px;color:#fff}
.ghbar b{font-family:'GHK';font-weight:900;font-size:46px;letter-spacing:-.01em}
.ghbar nav{display:flex;gap:42px;font-family:'GHI';font-size:24px;opacity:.9}
.ghdoc{padding:110px 200px 0 200px;font-family:'GHI'}
.ghsec{font-size:28px;font-weight:700;letter-spacing:.14em;color:__P__}
.ghdoc h1{margin:18px 0 22px;font-family:'GHK';font-weight:900;font-size:84px;line-height:1.08;color:#111;letter-spacing:-.015em}
.ghby{font-size:28px;color:#777;margin-bottom:46px}
.ghdoc p{font-size:54px;line-height:1.45;color:#222;margin:0}
.ghdoc mark{position:relative;background:none;color:inherit}
.ghdoc mark i{position:absolute;left:-4px;right:-4px;top:6px;bottom:2px;background:rgba(255,46,147,.45);transform-origin:0 50%}
.ghdoc mark span{position:relative}
.ghtopo{position:absolute;inset:0;background:__TOPO__,#0b0b10}
.ghbt{position:absolute;left:0;top:150px;width:1920px;text-align:center;font-family:'GHB';font-weight:600;font-size:40px;letter-spacing:.24em;color:#fff}
.ghbars{position:absolute;left:330px;top:330px;display:grid;gap:56px}
.ghrow{display:grid;grid-template-columns:200px 920px 160px;align-items:center;gap:30px}
.ghtile{height:96px;border:5px solid;border-radius:16px;display:flex;align-items:center;justify-content:center;font-family:'GHK';font-weight:900;font-size:30px;color:#fff;
  background:rgba(255,255,255,.06);text-align:center;line-height:1}
.ghtrack{height:46px}.ghtrack i{display:block;height:46px;border-radius:23px;transform-origin:0 50%}
.ghval{font-family:'GHK';font-weight:900;font-size:56px;color:#fff;font-variant-numeric:tabular-nums}
.ghblue{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,#3d8bff 0%,__B__ 55%,#0d3fb8 100%)}
.ghpost{position:absolute;left:510px;top:120px;width:900px;padding:34px 38px;background:#0f1115;border-radius:28px;color:#e8eaed;
  box-shadow:0 30px 70px rgba(0,0,30,.55)}
.ghpost.comment{background:#fff;color:#111}
.ghph{display:flex;gap:18px;align-items:center}.ghph i{width:64px;height:64px;border-radius:50%;background:linear-gradient(135deg,__P__,__V__)}
.ghph b{display:block;font-family:'GHB';font-weight:700;font-size:30px}.ghph span{font-family:'GHI';font-size:24px;opacity:.6}
.ghpost p{margin:22px 0 0;font-family:'GHI';font-size:42px;line-height:1.35}
.ghpimg{margin-top:22px;height:380px;border-radius:18px;overflow:hidden}.ghpimg video,.ghpimg img{width:100%;height:100%;object-fit:cover}
.ghpmeta{margin-top:18px;font-family:'GHI';font-size:24px;opacity:.6}
.ghsun{position:absolute;inset:0;background:__SKY__}
.ghsky{position:absolute;inset:0;background:__SKYLINE__;opacity:.9}
.ghlt{position:absolute;left:0;top:80px;width:1920px;text-align:center;font-family:'GHK';font-weight:900;font-size:52px;color:#fff;text-shadow:0 4px 20px rgba(60,0,60,.5)}
.ghleg{position:absolute;left:400px;top:200px;width:1120px;display:grid;gap:30px}
.ghli{display:grid;grid-template-columns:96px 1fr;gap:26px;align-items:center}
.ghli i{width:96px;height:96px;border-radius:50%;background:#c4142e;border:5px solid #fff;display:flex;align-items:center;justify-content:center;
  font-style:normal;font-family:'GHK';font-weight:900;font-size:40px;color:#fff;box-shadow:0 8px 20px rgba(60,0,40,.45)}
.ghli b{display:block;font-family:'GHK';font-weight:900;font-size:48px;color:#fff;text-shadow:0 2px 10px rgba(60,0,60,.5)}
.ghli span{font-family:'GHI';font-size:32px;color:#fff;opacity:.95;text-shadow:0 2px 8px rgba(60,0,60,.6)}

.ghzbg{position:absolute;inset:0;background:#05060a}
.ghzw{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0}.ghzw .ghzv,.ghzw video,.ghzw img{position:absolute;inset:0;width:1920px;height:1080px;object-fit:contain}
.ghring{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}
.ghring ellipse{fill:none;stroke:#FF2B2B;stroke-width:8;stroke-dasharray:1;stroke-dashoffset:1;filter:drop-shadow(0 0 6px rgba(255,43,43,.6))}
.ghzl{position:absolute;left:50%;bottom:120px;transform:translateX(-50%);padding:12px 30px;background:#FF2B2B;font-family:'GHK';font-weight:900;font-size:50px;color:#fff;
  white-space:nowrap;box-shadow:0 10px 30px rgba(0,0,0,.5)}
.ghtc{position:absolute;left:40px;top:34px;display:flex;gap:14px;align-items:center;font-family:'GHB';font-weight:700;font-size:26px;letter-spacing:.08em;color:#fff;
  text-shadow:0 2px 8px rgba(0,0,0,.8)}
.ghtc span{padding:5px 12px;background:__P__;color:#fff}.ghtc b{font-variant-numeric:tabular-nums}
.ghscrub{position:absolute;left:40px;right:40px;bottom:40px;height:6px;background:rgba(255,255,255,.25);border-radius:3px}
.ghscrub i{position:absolute;left:0;top:0;bottom:0;background:__P__;border-radius:3px}
.ghscrub em{position:absolute;top:-7px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:#fff;box-shadow:0 0 10px __P__}
.ghspt{position:absolute;left:0;top:140px;width:1920px;text-align:center;font-family:'GHB';font-weight:600;font-size:48px;letter-spacing:.24em;color:#fff}
.ghspl{position:absolute;left:420px;top:300px;width:1100px;display:grid;gap:48px}
.ghsp{display:grid;grid-template-columns:90px 1fr;gap:30px;align-items:center}
.ghsp i{width:80px;height:80px;border-radius:50%;background:__P__;position:relative}
.ghsp i::after{content:"";position:absolute;left:28px;top:15px;width:18px;height:34px;border:solid #fff;border-width:0 6px 6px 0;transform:rotate(45deg)}
.ghsp b{display:block;font-family:'GHK';font-weight:900;font-size:68px;color:#fff}.ghsp span{font-family:'GHI';font-size:36px;color:#b9b9c9}
.ghchn{position:absolute;left:150px;top:150px;font-family:'GHK';font-weight:900;font-size:340px;line-height:1;color:transparent;
  -webkit-text-stroke:6px __P__;text-shadow:0 0 40px rgba(255,46,147,.35)}
.ghchk{position:absolute;left:170px;top:120px;font-family:'GHB';font-weight:700;font-size:30px;letter-spacing:.4em;color:__Y__}
.ghcht{position:absolute;left:170px;bottom:250px;width:1560px}
.ghcht b{display:inline-block;font-family:'GHK';font-weight:900;font-size:104px;line-height:1.02;color:#fff;letter-spacing:-.01em;text-shadow:0 6px 30px rgba(0,0,0,.6)}
.ghchb{position:absolute;left:170px;top:850px;width:760px;height:12px}
.ghchb i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,__V__,__P__,__O__);transform-origin:0 50%}
.ghchs{position:absolute;left:172px;top:890px;font-family:'GHB';font-weight:600;font-size:34px;letter-spacing:.2em;color:#ffb3d6}
.ghmapbg{position:absolute;inset:0;background:radial-gradient(ellipse at 70% 55%,#1c1240 0%,#0a0a16 65%),#0a0a16}
.ghmapbg::after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(255,46,147,.07) 2px,transparent 2px) 0 0/80px 80px,
  linear-gradient(90deg,rgba(255,46,147,.07) 2px,transparent 2px) 0 0/80px 80px}
.ghmw{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0}
.ghmsvg{position:absolute;overflow:visible}
.ghmsvg path{fill:rgba(255,46,147,.14);stroke:__P__;stroke-width:3;stroke-linejoin:round;filter:drop-shadow(0 0 10px rgba(255,46,147,.7))}
.ghmimg{position:absolute;border-radius:18px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.6)}.ghmimg img,.ghmimg video{width:100%;height:100%;object-fit:cover}
.ghpin{position:absolute;width:0;height:0}
.ghpin i{position:absolute;left:-16px;top:-46px;width:32px;height:46px;background:__Y__;border-radius:16px 16px 16px 16px / 16px 16px 30px 30px;
  clip-path:polygon(0 0,100% 0,100% 62%,50% 100%,0 62%);filter:drop-shadow(0 4px 6px rgba(0,0,0,.6))}
.ghpin em{position:absolute;left:-14px;top:-14px;width:28px;height:28px;border-radius:50%;border:3px solid __Y__}
.ghpin b{position:absolute;top:-34px;white-space:nowrap;padding:6px 14px;background:rgba(10,10,22,.86);border:2px solid __Y__;border-radius:10px;
  font-family:'GHK';font-weight:900;font-size:30px;color:#fff}
.ghpin b.r{left:26px}.ghpin b.l{right:26px}
.ghpin.n i{left:-24px;top:-24px;width:48px;height:48px;border-radius:50%;clip-path:none;border:4px solid #fff}
.ghpin.n u{position:absolute;left:-24px;top:-24px;width:48px;height:48px;line-height:48px;text-align:center;text-decoration:none;
  font-family:'GHK';font-weight:900;font-size:28px;color:#141026}
.ghmleg{position:absolute;left:134px;top:560px;display:grid;gap:18px;padding:22px 26px;background:rgba(10,10,22,.72);border:2px solid rgba(255,210,63,.5);border-radius:16px}
.ghmleg div{display:flex;align-items:center;gap:18px;font-family:'GHK';font-weight:900;font-size:40px;color:#fff}
.ghmleg u{width:52px;height:52px;line-height:52px;border-radius:50%;background:__Y__;text-align:center;text-decoration:none;color:#141026;font-size:30px}
.ghpin b.c{}
.ghpin s{position:absolute;width:3px;background:__Y__;opacity:.85}
.ghmt{position:absolute;left:130px;top:180px;width:700px;font-family:'GHK';font-weight:900;font-size:110px;line-height:1;color:#fff;text-shadow:0 0 30px rgba(255,46,147,.5)}
.ghmsub{position:absolute;left:134px;top:420px;width:640px;font-family:'GHB';font-weight:600;font-size:36px;letter-spacing:.14em;line-height:1.35;color:#ffb3d6}
.ghstw{position:absolute;width:0;height:0}
.ghstamp{position:absolute;left:0;top:0;transform:translate(-50%,-50%);padding:14px 34px 12px;border:9px solid var(--c);border-radius:14px;text-align:center;
  white-space:nowrap;background:rgba(0,0,0,.18);box-shadow:0 0 0 3px rgba(0,0,0,.25) inset;filter:drop-shadow(0 6px 14px rgba(0,0,0,.55))}
.ghstamp b{display:block;font-family:'GHK';font-weight:900;font-size:92px;line-height:1;letter-spacing:.06em;color:var(--c)}
.ghstamp span{display:block;margin-top:6px;font-family:'GHB';font-weight:700;font-size:26px;letter-spacing:.2em;color:#fff}
.ghcd{position:absolute;left:0;top:200px;width:1920px;text-align:center}
.ghcdn{display:block;font-family:'GHK';font-weight:900;font-size:400px;line-height:1;color:#fff;font-variant-numeric:tabular-nums;
  text-shadow:0 0 30px __P__,0 0 70px rgba(255,46,147,.6),0 12px 0 rgba(60,0,60,.5)}
.ghcdl{margin-top:10px;font-family:'GHB';font-weight:700;font-size:56px;letter-spacing:.3em;color:#fff;text-shadow:0 4px 20px rgba(60,0,60,.6)}
.ghcdd{margin-top:14px;font-family:'GHB';font-weight:600;font-size:34px;letter-spacing:.35em;color:__Y__}
.ghpip{position:absolute;box-sizing:border-box;padding:10px;background:#140A22;border:3px solid __P__;border-radius:10px;
  box-shadow:0 0 22px rgba(255,46,147,.55),0 26px 70px rgba(0,0,0,.6)}
.ghpip img{width:100%;height:100%;object-fit:cover;display:block;border-radius:4px}
.ghpipb{position:absolute;inset:-40px;background-size:cover;background-position:center;filter:blur(26px) brightness(.45) saturate(1.2)}
.ghstk{position:absolute;width:110px;opacity:0;transform:skewX(-16deg);mix-blend-mode:screen;filter:blur(3px);
  background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,190,230,.95) 50%,rgba(255,255,255,0))}
.ghpl{position:absolute;left:0;width:1920px;text-align:center;font-family:'GHB';font-weight:700;font-size:34px;letter-spacing:.18em;color:#fff;
  text-shadow:0 3px 14px rgba(0,0,0,.8)}
""".replace("__Y__", YEL).replace("__P__", PINK).replace("__V__", VIOLET).replace("__N__", NAVY).replace("__B__", BLUE).replace("__O__", ORANGE) \
   .replace("__TOPO__", TOPO).replace("__SKY__", SKY).replace("__SKYLINE__", SKYLINE)

THEME = {"accent": PINK, "hl_h": "100%", "css": CSS,
         "faces": [("GHK", "Montserrat-Black.ttf", "900"), ("GHB", "Montserrat-SemiBold.ttf", "600"), ("GHB", "Montserrat-Bold.ttf", "700"),
                   ("GHI", "Inter.ttf", "100 900")]}


def demo(clips=None):
    """reel of every template. clips = list of footage files (GTA trailer takes); defaults to research/gta6/clips/*.mp4"""
    import glob, shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "gamehype", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="gamehype")
    C = clips or sorted(glob.glob(os.path.join(ROOT, "research", "gta6", "clips", "*.mp4")))
    t = 0.0

    def foot(i, d, start=0.0):
        nonlocal t
        b = ctx.bg(C[i % len(C)], t, d, move="none", start=start)
        ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:1.06,duration:{d:.2f},ease:"none"}},{t:.3f});')
        a = t; t += d
        return a
    W_ = lambda txt, a, step=0.32: [{"w": w, "s": a + k * step, "e": a + k * step + step} for k, w in enumerate(txt.split())]
    a = foot(0, 3.2); gh_word(ctx, a, 3.2, W_("Thirty million people will skip work", a + 0.2, 0.42))
    gh_title(ctx, t, 3.4, "November 19, 2026", sub="the biggest launch ever"); t += 3.4
    a = foot(1, 3.5); gh_source(ctx, a, 3.5, "Local news · Miami"); gh_word(ctx, a, 3.5, W_("A giant Vice City sign in Miami", a + 0.2, 0.45))
    gh_article(ctx, t, 5.0, "GAMEWIRE", "His 80-hour play-through was mostly the main story",
               "Nelson said his 80-hour play-through of the game included the main story and only a few optional goals.",
               "his 80-hour play-through", byline="By staff writer · Feb 12, 2026"); t += 5.0
    gh_bars(ctx, t, 5.0, [["GTA V", 30], ["RDR 2", 55], ["GTA VI", 80]], unit="H", title="Hours to finish the story"); t += 5.0
    a = foot(2, 3.6); gh_arrow(ctx, a + 0.3, 3.2, 1180, 420, label="Look here", angle=200)
    gh_post(ctx, t, 4.6, "gamewire", "There's so much more to GTA 6 than what you've seen in the trailer.", name="GameWire",
            img=C[3 % len(C)], likes="5.2M views · 48K likes"); t += 4.6
    gh_legend(ctx, t, 5.6, [["★", "Weapon marker", "Police know the weapon you used: drop it to lose the marker"],
                            ["◉", "CCTV marker", "Cameras saw the crime: destroy or erase the footage"],
                            ["▲", "Clothing marker", "Change your outfit to lose it"],
                            ["■", "Vehicle marker", "Switch cars to drop it"]], title="How the new police works"); t += 5.6
    a = foot(4, 3.4); gh_word(ctx, a, 3.4, W_("And the game isn't even out yet", a + 0.2, 0.42))
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[gamehype] demo {t:.1f}s -> {hf}")


def demo_gta6():
    """GTA 6 Farm reel (chapter card, Leonida map, stamps, countdown, a ringed detail) on the official pack's videos
    (library/gta6/pack/media - python -m studio.gta6 pack download) -> projects/_motion_demo/gamehype_gta6/hf"""
    import shutil, subprocess, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "gamehype_gta6", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "src"))
    media = os.path.join(ROOT, "library", "gta6", "pack", "media")
    cuts = [("trailer1", 2.77, 2.2), ("trailer2", 34.7, 2.5), ("trailer2", 63.2, 2.9), ("trailer2", 52.0, 3.2)]   # one take each (shots.json v2)
    C = []
    for k, (v, a, d) in enumerate(cuts):
        out = os.path.join(hf, "src", f"c{k}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", os.path.join(media, v + ".mp4"), "-t", str(d + 0.5), "-an",
                        "-vf", "scale=1920:1080,fps=30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True)
        C.append(out)
    ctx = M.Ctx(hf, theme="gamehype")
    t = 0.0

    def foot(i, d):
        nonlocal t
        b = ctx.bg(C[i], t, d, move="none")
        ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:1.06,duration:{d:.2f},ease:"none"}},{t:.3f});')
        a = t; t += d
        return a
    W_ = lambda txt, a, step=0.32: [{"w": w, "s": a + k * step, "e": a + k * step + step} for k, w in enumerate(txt.split())]
    gh_countdown(ctx, t, 3.4, 15, date="November 19, 2026"); t += 3.4
    a = foot(0, 2.2); gh_stamp(ctx, a + 0.4, 1.8, "confirmed", sub="Rockstar Newswire"); gh_word(ctx, a, 2.2, W_("Preload starts November tenth", a + 0.1, 0.4))
    gh_chapter(ctx, t, 2.4, 2, "The map, region by region", sub="Vice City to the Keys", bg=C[1]); t += 2.4
    gh_map(ctx, t, 5.2, ["vice_city", "grassrivers", "leonida_keys"], title="Leonida", sub="Rockstar's Florida", focus=0); t += 5.2
    a = foot(2, 2.9); gh_stamp(ctx, a + 0.4, 2.4, "rumour", sub="Unconfirmed report", x=1460, y=250)
    a = foot(3, 3.2); gh_stamp(ctx, a + 0.4, 2.6, "spoilers", text="Spoilers from here", x=960, y=900, angle=-4)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[gamehype] GTA 6 demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo_gta6() if sys.argv[1:2] == ["gta6"] else demo()
