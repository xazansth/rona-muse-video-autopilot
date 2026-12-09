# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER - MEMBER SLOTS (2026-11-15, the reaper style-match investigation's B8): the devices of a reaped style that show a game /
brand LOGO, a person's PHOTO or a MAP take the member's OWN file for it - never one cut from the studied video - and draw today's
typeset fallback (the name in the style's type, the initials tile, the studio's own map) when there is none. Two members' reaps of a
GTA 6 channel typeset every logo, drew initials for every name card and laid the studio's painted map where the channel shows a
credited fan map: nothing could take a file the member may use.

A style declares its slots in theme.py (optional; the reap adds them where the reference shows such a picture):
  SLOTS = {"logo": {"kind": "logo", "what": "the game logo over each versus card (one per game)"},
           "photo": {"kind": "photo", "what": "the person's photo on the name card"},
           "map": {"kind": "map", "what": "the map the map devices lay out"}}
  (or a list: SLOTS = ["logo", "photo"] - the kinds' own words). A borrowed catalog template that takes map_img (the Neon Atlas
  maps - studio/reapborrow.py) adds the "map" slot by itself: its wrapper lays the member's map + a small credit chip.
The member's files live in user_styles/<id>/slots/ (+ slots.json {"v": 1, "slots": {slot: [{"name", "aka", "file", "credit", "from",
"at"}]}}) - private: the add-on export never packs slots/ (an installed style fills its own) and leaves out a preview that shows
them (track(): app.reaper preview records which ones its templates drew in research/preview_src.json; `preview <id> --no-slots` =
none, the typeset fallback - the preview to share). `python -m app.reaper slot` copies a file in only when it is a picture, not a
file of the style folder, nor of ANY reap's ref/ refs/ research/ demo clips / hf/ cache/, nor of a preview's build
(projects/_reapprev_*), and not a whole frame of the studied video(s) (studio/refmatch.py, the export's frame check - a part cut out
of a frame cannot be checked, and the console says so). A name is its letters / digits in any script (Arabic, Cyrillic, CJK ...).

In theme.py (SL = studio.reapslots, imported inside the template):
  SL.file(sid, slot, name=None) -> the file | None             SL.entry(...) -> {"name", "aka", "file", "credit", "path"} | None
  SL.img(ctx, sid, slot, name=None, cls="", style="") -> '<img ...>' (copied onto the page) | ""
  SL.logo(ctx, sid, name, cls=, style=) / SL.photo(ctx, sid, name, cls=, style=)   the same for the logo / photo slot
  SL.map(sid, name=None) -> (file, credit) | (None, "")         SL.credit(sid, slot, name=None) -> its credit text ("" = none)
  SL.chip(ctx, t0, dur, text, corner="bl", dark=None, light=None) -> a small dark caps credit chip (the map's credit)
  e.g.  pic = SL.logo(ctx, ID, label) or f'<span class="x-word">{esc(label)}</span>'      (the file, else today's typeset name)
A name finds its file by its own name or an aka ("GTA VI|GTA 6"); case, punctuation and roman numerals (VI = 6) never matter; no
name = the slot's unnamed file (or its only one).
Console (app.reaper): slots <id> | slot <id> <slot> <file> [--name "A|B"] [--credit "MAP: ..."] | slot <id> <slot> --clear [--name ..]
  (its text in UTF-8 - console_utf8(): a name in any script prints, also through a Windows pipe)
Selftest: python tools/reaper_borrow_selftest.py (5, 6, 9-14)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, hashlib, html, json, os, re, shutil, sys, time, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {
    "logo": {"what": "a game / brand logo the member may use (one file per name)", "names": True, "credit": False},
    "photo": {"what": "a person's photo for their name card (one file per name)", "names": True, "credit": False},
    "map": {"what": "a map picture: a screenshot of the full in-game map, or a map the member may use (+ who made it)", "names": False,
            "credit": True},
    "picture": {"what": "a picture of the member's own", "names": True, "credit": False},
}
FEEDS = {"map_img": "map"}                 # a borrowed template's parameter a slot fills (studio/reapborrow.py)
PIC_EXT = (".png", ".jpg", ".jpeg", ".webp")
MAX_BYTES = 15 * 2 ** 20
MAX_SIDE = 8000
PRIVATE = ("ref", "refs", "research", "demo_src", "demo_pack", "hf", "cache")   # (a style folder's: a slot never takes a file of
#                                            them - of THIS reap or of any other one, 2026-11-15 review)
_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12, "xiii": 13,
          "xiv": 14, "xv": 15, "xvi": 16, "xvii": 17, "xviii": 18, "xix": 19, "xx": 20}
_FOLD = str.maketrans({"ø": "o", "æ": "ae", "œ": "oe", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "ı": "i"})   # (Latin letters NFKD keeps)
_IDX = {}                                  # slots.json path -> ((mtime_ns, size), data)
OFF_ENV = "RONA_SLOTS_OFF"                  # =1: every slot reads as empty - the templates draw their typeset fallback
_STATE = {"off": False, "used": None}      # (this process: app.reaper preview --no-slots, and the slot files its templates drew)


def _U():
    from studio import user_styles as U
    return U


def folder(sid):
    """user_styles/<id>/slots - always the member's own folder (a pack / add-on style's slots are the member's too)"""
    return os.path.join(_U().DIR, str(sid), "slots")


def norm(name):
    """a name as slots compare it: its letters and digits in ANY script (2026-11-15 review: an ASCII-only key made every Arabic /
    Cyrillic / CJK name '' - each fill deleted the others and no template ever found one), lower case, the accents of a Latin /
    Greek letter off ('Pokémon' = 'pokemon'; another script keeps its marks), roman numerals as numbers ('GTA VI' = 'gta 6' = 'GTA-6')"""
    out, base = [], ""
    for ch in unicodedata.normalize("NFKD", str(name or "")):
        if unicodedata.combining(ch):
            if base and ord(base) < 0x400:                # (an accent on a Latin / Greek letter: é = e, ά = α)
                continue
        else:
            base = ch
        out.append(ch)
    s = unicodedata.normalize("NFC", "".join(out)).casefold().translate(_FOLD)
    ws, cur = [], ""
    for ch in s:                                         # a word = letters / digits of any script and the marks on them
        if ch.isalnum() or unicodedata.category(ch).startswith("M"):
            cur += ch
        elif cur:
            ws.append(cur)
            cur = ""
    if cur:
        ws.append(cur)
    return " ".join(str(_ROMAN[w]) if w in _ROMAN and (len(ws) > 1 or len(w) > 1) else w for w in ws)


def _index_path(sid):
    return os.path.join(folder(sid), "slots.json")


def index(sid):
    """slots.json of a style -> {"v": 1, "slots": {slot: [entry]}} (mtime cached; empty when there is none) - never raises"""
    p = _index_path(sid)
    try:
        st = os.stat(p)
    except OSError:
        return {"v": 1, "slots": {}}
    sig = (st.st_mtime_ns, st.st_size)
    c = _IDX.get(p)
    if c and c[0] == sig:
        return c[1]
    try:
        data = json.load(open(p, encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("slots"), dict):
            raise ValueError("no slots")
    except (OSError, ValueError):
        data = {"v": 1, "slots": {}}
    _IDX[p] = (sig, data)
    return data


def _write_index(sid, data):
    p = _index_path(sid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    for k in range(20):                                  # Windows: a reader holding the file open makes os.replace fail for a moment
        try:
            os.replace(tmp, p)
            break
        except PermissionError:
            if k == 19:
                raise
            time.sleep(0.05)
    _IDX.pop(p, None)


def off():
    """True while every slot reads as empty (app.reaper preview --no-slots, or RONA_SLOTS_OFF=1)"""
    return bool(_STATE["off"]) or os.environ.get(OFF_ENV) == "1"


@contextlib.contextmanager
def track(off=False):
    """with track(off=...) as used: every member's slot file a template draws in the block goes into the set `used` ("<slot>:<file>");
    off=True = none at all, the templates draw their typeset fallback (app.reaper preview: research/preview_src.json records it - an
    add-on export leaves out a preview that shows the member's own files, 2026-11-15 review)"""
    old = dict(_STATE)
    used = set()
    _STATE.update(off=bool(off) or bool(old["off"]), used=used)
    try:
        yield used
    finally:
        _STATE.clear()
        _STATE.update(old)
        if old["used"] is not None:                       # (an outer track sees what the inner one drew too)
            old["used"].update(used)


def entry(sid, slot, name=None):
    """the member's file of a slot for a name (its own name or an aka) / the slot's unnamed one (else its only one) ->
    {"name", "aka", "file", "credit", "path"} | None (no file, or the file is gone; every slot while off()). Never raises."""
    try:
        if off():
            return None
        items = [x for x in (index(sid).get("slots") or {}).get(str(slot)) or [] if isinstance(x, dict) and x.get("file")]
        if name is not None and str(name).strip():
            k = norm(name)
            hit = next((x for x in items if k and (norm(x.get("name")) == k or any(norm(a) == k for a in x.get("aka") or []))), None)
        else:
            hit = next((x for x in items if not str(x.get("name") or "").strip()), None) or (items[0] if len(items) == 1 else None)
        if not hit:
            return None
        p = os.path.join(folder(sid), os.path.basename(str(hit["file"])))
        if not os.path.isfile(p):
            return None
        if _STATE["used"] is not None:
            _STATE["used"].add(f"{slot}:{os.path.basename(p)}")
        return dict(hit, path=p)
    except Exception:                                    # noqa: BLE001 - a template must never fail on a slot
        return None


def file(sid, slot, name=None):
    e = entry(sid, slot, name)
    return e["path"] if e else None


def credit(sid, slot, name=None):
    e = entry(sid, slot, name)
    return str(e.get("credit") or "") if e else ""


def img(ctx, sid, slot, name=None, cls="", style=""):
    """'<img ...>' of the member's file (copied onto the page with ctx.media) - "" when the slot has none (the template's fallback)"""
    p = file(sid, slot, name)
    if not p:
        return ""
    try:
        rel = ctx.media(p)
    except Exception:                                    # noqa: BLE001 - (a page folder that cannot take it: the fallback)
        return ""
    c = f' class="{html.escape(str(cls), quote=True)}"' if cls else ""
    s = f' style="{html.escape(str(style), quote=True)}"' if style else ""
    return f'<img{c}{s} src="{rel}" alt=""/>'


def logo(ctx, sid, name, cls="", style=""):
    return img(ctx, sid, "logo", name, cls, style)


def photo(ctx, sid, name, cls="", style=""):
    return img(ctx, sid, "photo", name, cls, style)


def map(sid, name=None):                                 # noqa: A001 - (the slot's own word, as the templates call it)
    e = entry(sid, "map", name)
    return (e["path"], str(e.get("credit") or "")) if e else (None, "")


CORNERS = {"bl": "left:40px;bottom:34px", "br": "right:40px;bottom:34px", "tl": "left:40px;top:34px", "tr": "right:40px;top:34px"}


def chip(ctx, t0, dur, text, corner="bl", dark=None, light=None, track=26):
    """a small dark caps chip in a corner (the credit of a member's map: "MAP: <who made it>"): in 0.25 s after 0.3 s, out with the
    template - None when there is no text"""
    t = " ".join(str(text or "").split())[:80]
    if not t or ctx is None:
        return None
    bg = dark if isinstance(dark, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", dark) else "#0B0B10"
    fg = light if isinstance(light, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", light) else "#F2F2F2"
    pos = CORNERS.get(str(corner), CORNERS["bl"])
    eid = ctx.clip(f'<div class="rsl-chip" style="position:absolute;{pos};padding:7px 15px 8px;border-radius:7px;background:{bg}d0;'
                   f'color:{fg};font-family:\'Mont\',sans-serif;font-weight:800;font-size:17px;letter-spacing:.14em;text-transform:'
                   f'uppercase;white-space:nowrap;box-shadow:0 4px 16px rgba(0,0,0,.35)">{html.escape(t)}</div>', t0, dur, track)
    a = float(t0) + 0.3
    ctx.js.append(f'tl.fromTo("#{eid} .rsl-chip",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.25,ease:"power2.out"}},{a:.3f});'
                  f'tl.to("#{eid} .rsl-chip",{{opacity:0,duration:0.2}},{max(a + 0.3, float(t0) + float(dur) - 0.25):.3f});')
    return eid


# ================================================================================================ what a style declares
def _theme(sid, mod=None):
    if mod is not None:
        return mod
    try:
        return _U()._load(sid)
    except Exception:                                    # noqa: BLE001
        return None


def declared(sid, mod=None):
    """the slots a style's theme.py declares (SLOTS) + the ones its borrowed templates fill (a map_img) ->
    {slot: {"kind", "what", "names", "credit", "by": [templates that take it]}} - {} when it declares none"""
    mod = _theme(sid, mod)
    out = {}
    raw = getattr(mod, "SLOTS", None) if mod is not None else None
    items = raw.items() if isinstance(raw, dict) else ((k, {}) for k in raw) if isinstance(raw, (list, tuple)) else ()
    for k, v in items:
        k = str(k).strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", k):
            continue
        v = v if isinstance(v, dict) else {"what": str(v)}
        kind = str(v.get("kind") or (k if k in KINDS else "picture"))
        kind = kind if kind in KINDS else "picture"
        out[k] = {"kind": kind, "what": str(v.get("what") or KINDS[kind]["what"]), "names": bool(v.get("names", KINDS[kind]["names"])),
                  "credit": bool(v.get("credit", KINDS[kind]["credit"])), "by": []}
    for fn in (getattr(mod, "TEMPLATES", None) or []) if mod is not None else []:
        for param, slot in (getattr(fn, "_reap_feeds", None) or {}).items():
            d = out.setdefault(slot, {"kind": slot if slot in KINDS else "picture", "what": KINDS.get(slot, KINDS["picture"])["what"],
                                      "names": KINDS.get(slot, KINDS["picture"])["names"],
                                      "credit": KINDS.get(slot, KINDS["picture"])["credit"], "by": []})
            d["by"].append(getattr(fn, "__name__", "?"))
    return out


# ================================================================================================ the console
def _slug(name):
    """the file name part of a named entry: its Latin letters / digits, + a short hash of the whole name when it has others (an Arabic
    / Cyrillic / CJK name gets a file of its own - never the slot's unnamed <slot>.png)"""
    k = norm(name)
    s = re.sub(r"[^a-z0-9]+", "-", k).strip("-")[:40]
    if re.search(r"[^a-z0-9 ]", k):
        s = (s[:30] + "-" if s else "") + hashlib.sha1(k.encode("utf-8")).hexdigest()[:8]
    return s


def _inside(path, folder_):
    try:
        a, b = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(folder_))
        return a == b or a.startswith(b.rstrip("\\/") + os.sep)
    except (OSError, ValueError):
        return False


def _parts(path, folder_):
    """path's parts under folder_ (["zz_other", "research", "f_2.0.jpg"]) - None when it is not inside it"""
    if not folder_ or not _inside(path, folder_):
        return None
    try:
        return os.path.relpath(os.path.realpath(path), os.path.realpath(folder_)).replace("\\", "/").split("/")
    except ValueError:
        return None


def _why_not(sid, path):
    """why this file cannot fill a slot (plain words) - None when it may: a picture of the member's own, not of the style folder,
    not a frame of the video(s) the style was studied from"""
    U = _U()
    if not os.path.isfile(path):
        return f"no file {path}"
    style_dir = os.path.join(U.DIR, sid)
    if _inside(path, style_dir):
        sub = os.path.relpath(os.path.realpath(path), os.path.realpath(style_dir)).replace("\\", "/").split("/")[0]
        return (f"it is a file of the style folder ({sub}/) - a slot takes the member's OWN file (the logo / photo / map they send "
                f"you), never one made from the reap: its reference, its study, its frames or its demo clips")
    for top in dict.fromkeys(os.path.realpath(x) for x in (U.DIR, os.path.join(ROOT, "user_styles"), getattr(U, "PACK", "") or U.DIR)):
        rel = _parts(path, top)                          # ANOTHER reap's reference / study / frames / demo clips (2026-11-15 review: a
        if rel and len(rel) >= 3 and rel[1].lower() in PRIVATE:   # frame of another reap's studied video was taken)
            return (f"it is a file of the reap {rel[0]} ({rel[0]}/{rel[1]}/: its reference, its study, its frames or its demo clips) - a "
                    f"slot takes the member's OWN file (the logo / photo / map they send you), never a picture of a studied video")
    rel = _parts(path, os.path.realpath(os.path.join(ROOT, "projects")))
    if rel and len(rel) >= 2 and rel[0].lower().startswith("_reapprev_"):
        return (f"it is a file of a preview's build (projects/{rel[0]}/: the demo clips cut from a studied video) - a slot takes the "
                f"member's OWN file, never a picture of a studied video")
    ext = os.path.splitext(path)[1].lower()
    if ext not in PIC_EXT:
        return f"it is no picture ({ext or 'no extension'}): a slot takes a .png, .jpg or .webp"
    if os.path.getsize(path) > MAX_BYTES:
        return f"it is too big ({os.path.getsize(path) // 2 ** 20} MB, {MAX_BYTES // 2 ** 20} MB at most): save a smaller copy"
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            w, h = im.size
            if getattr(im, "is_animated", False):
                return "it is an animated picture: a slot takes a still picture"
        if not (8 <= w <= MAX_SIDE and 8 <= h <= MAX_SIDE):
            return f"its size ({w} x {h}) is not a picture a template can show"
    except Exception as e:                               # noqa: BLE001
        return f"it could not be read as a picture ({type(e).__name__})"
    return None


def _frame_check(sid, path):
    """(None, note) when the picture is not a frame of the studied video(s) - (why, "") when it is, or when it cannot be checked"""
    U = _U()
    d = os.path.join(U.DIR, sid)
    try:
        req = U.read(sid)
    except Exception:                                    # noqa: BLE001
        req = {}
    try:
        from studio import addons as A
        vids = A._ref_videos(d, req if isinstance(req, dict) else {})
    except Exception as e:                               # noqa: BLE001
        return f"the frame check cannot run on this PC ({type(e).__name__}): python -m studio.preflight says what is missing", ""
    if not vids:
        return None, "no studied video on this PC to check it against"
    print(f"[slot] checking the picture against the {len(vids)} video(s) this style was studied from (the export's frame check; the "
          f"first time reads them once - a few seconds to a few minutes) ...", flush=True)
    try:
        R, idx = A._studied_indexes(sid, d, vids, 1, quiet=True)
    except SystemExit as e:
        return f"it could not be checked against the studied video(s): {str(e)[:300]}", ""
    m = R.match(path, idx)
    if m.get("why") == "hit":
        return ("it is a picture of the video this style was studied from (the frame check found it) - a slot takes the member's OWN "
                "file, never the channel's"), ""
    if m.get("why") == "unreadable":
        return f"the frame check could not read it ({str(m.get('detail') or '')[:120]}) - save it again as a normal picture", ""
    # (2026-11-15 review: "not from the studied video(s)" was said of crops the check never looks for - it finds whole frames and crops
    # down to ~60 % of the frame, and only of THIS style's videos)
    return None, ("checked against the video(s) this style was studied from: no whole frame of them - a logo, a face or a map cut out "
                  "of a frame cannot be checked (a slot never takes one: the member's own file only)")


def _say_slots(sid, mod=None):
    dec = declared(sid, mod)
    data = index(sid).get("slots") or {}
    if not dec:
        print(f"{sid} declares no slots. A device that shows a game / brand logo, a person's photo or a map can take the member's own "
              f"file: add SLOTS to theme.py (studio/reapslots.py: SLOTS = {{\"logo\": {{\"kind\": \"logo\", \"what\": \"...\"}}}}) and "
              f"draw it with SL.logo / SL.photo / SL.map (the typeset fallback when there is none)")
        return
    print(f"SLOTS of {sid} - the member's own files this style shows (all optional: without one it draws today's fallback):")
    for k, v in dec.items():
        by = f" (the borrowed {', '.join(v['by'])} {'lays' if len(v['by']) == 1 else 'lay'} it)" if v["by"] else ""
        print(f"  {k}  [{v['kind']}]  {v['what']}{by}")
        items = [x for x in data.get(k) or [] if isinstance(x, dict)]
        for x in items:
            nm = str(x.get("name") or "")
            aka = [a for a in x.get("aka") or [] if a]
            ok_ = os.path.isfile(os.path.join(folder(sid), os.path.basename(str(x.get("file") or ""))))
            print(f"      {nm or '(no name)'}{' (aka ' + ', '.join(aka) + ')' if aka else ''}: slots/{x.get('file')}"
                  + (f"  credit \"{x['credit']}\"" if x.get("credit") else "") + ("" if ok_ else "  - THE FILE IS GONE: fill it again"))
        if not items:
            ex = (f' --name "<{"person" if v["kind"] == "photo" else "game / brand"}>"' if v["names"] else "") + \
                 (' --credit "MAP: <who made it>"' if v["credit"] else "")
            print(f"      empty - python -m app.reaper slot {sid} {k} <the member's file>{ex}")
    print("Ask the member ONCE, every file optional (the video-reaper skill, step 6) - never a file cut from the studied video.")


def console_utf8():
    """the console's text in UTF-8 (2026-11-15 review 2): a member's Claude runs python -m app.reaper through a pipe, and on Windows
    python writes a pipe in the PC's code page (cp1252 on a US / Western Europe PC) - a slot name outside it (Путин, Łódź, Αθήνα,
    محمد, 小島秀夫, a credit "MAP: Карта") crashed the print AFTER the fill / --clear was done (exit 1 + a traceback: Claude took a done
    fill for a failed one) and `slots` stopped at it. Claude's Bash and PowerShell tools read UTF-8 and a real console takes it too;
    "replace" for whatever is left. Never raises (a redirected stdout - a selftest's StringIO - has no reconfigure)."""
    for st, err in ((sys.stdout, "replace"), (sys.stderr, "backslashreplace")):
        with contextlib.suppress(Exception):
            st.reconfigure(encoding="utf-8", errors=err)


def cli(r, cmd, argv):
    """python -m app.reaper slots <id> | slot <id> <slot> <file> [--name "A|B"] [--credit "..."] | slot <id> <slot> --clear [--name]"""
    console_utf8()                                       # (first: every line below may carry the member's name in any script)
    sid = r["id"]
    U = _U()
    try:
        mod = U._load(sid)
    except Exception as e:                               # noqa: BLE001
        raise SystemExit(f"theme.py of {sid} does not load ({type(e).__name__}: {str(e)[:200]}) - fix it first (python -m app.reaper check {sid})")
    if cmd == "slots":
        _say_slots(sid, mod)
        return 0
    opts, rest, i = {}, [], 0
    while i < len(argv):
        x = argv[i]
        if x in ("--name", "--credit") and i + 1 < len(argv):
            opts[x[2:]] = argv[i + 1]
            i += 2
            continue
        if x == "--clear":
            opts["clear"] = True
        else:
            rest.append(x)
        i += 1
    if not rest:
        raise SystemExit(f"usage: python -m app.reaper slot {sid} <slot> <file> [--name \"<name>|<other name>\"] [--credit \"MAP: ...\"]"
                         f"   |   slot {sid} <slot> --clear [--name ...]   (python -m app.reaper slots {sid} lists them)")
    slot = rest[0]
    dec = declared(sid, mod)
    if slot not in dec:
        raise SystemExit(f"{sid} has no slot {slot!r} - its slots: {', '.join(dec) or 'none'} (theme.py SLOTS declares them; a borrowed "
                         f"map template adds \"map\")")
    names = [x.strip() for x in str(opts.get("name") or "").split("|") if x.strip()]
    blank = [x for x in names if not norm(x)]
    if blank:                                            # (an emoji / punctuation only: it would be the slot's unnamed entry)
        raise SystemExit(f"[slot] the name {blank[0]!r} has no letter or digit - a slot finds its file by a name of letters / digits, "
                         f"in any script (--name \"<name>|<other name>\")")
    data = json.loads(json.dumps(index(sid)))
    items = [x for x in (data["slots"].get(slot) or []) if isinstance(x, dict)]
    key = norm(names[0]) if names else ""
    same = [x for x in items if norm(x.get("name")) == key or (key and any(norm(a) == key for a in x.get("aka") or []))]
    if opts.get("clear"):
        if not same:
            raise SystemExit(f"slot {slot} of {sid} has no file{' for ' + repr(names[0]) if names else ' without a name'} (slots {sid} lists them)")
        for x in same:
            items.remove(x)
            f = os.path.join(folder(sid), os.path.basename(str(x.get("file") or "")))
            if os.path.isfile(f) and not any(os.path.basename(str(y.get("file") or "")) == os.path.basename(f) for y in items):
                os.remove(f)
        data["slots"][slot] = items
        _write_index(sid, data)
        print(f"[slot] {slot}{' ' + names[0] if names else ''}: cleared - the style draws its fallback there again")
        return 0
    if len(rest) < 2:
        raise SystemExit(f"which file? python -m app.reaper slot {sid} {slot} <the member's file>")
    src = os.path.abspath(rest[1])
    why = _why_not(sid, src)
    if why:
        raise SystemExit(f"[slot] {os.path.basename(src)} cannot fill {slot}: {why}")
    v = dec[slot]
    if v["names"] and not names:
        print(f"[slot] no --name: this file is the {slot} slot's unnamed one (a template asking for a name finds it only by that name - "
              f"--name \"<name>|<other name>\" gives it one)")
    why, note = _frame_check(sid, src)
    if why:
        raise SystemExit(f"[slot] {os.path.basename(src)} cannot fill {slot}: {why}")
    ext = os.path.splitext(src)[1].lower().replace(".jpeg", ".jpg")
    base = f"{slot}-{_slug(names[0])}" if names and _slug(names[0]) else slot
    os.makedirs(folder(sid), exist_ok=True)
    for x in same:                                       # (the same name filled again: the old file goes)
        items.remove(x)
        f = os.path.join(folder(sid), os.path.basename(str(x.get("file") or "")))
        if os.path.isfile(f):
            os.remove(f)
    dst = os.path.join(folder(sid), base + ext)
    shutil.copyfile(src, dst)
    cr = " ".join(str(opts.get("credit") or "").split())[:80]
    items.append({"name": names[0] if names else "", "aka": names[1:], "file": os.path.basename(dst), "credit": cr,
                  "from": os.path.basename(src), "at": round(time.time(), 1)})
    data["slots"][slot] = items
    _write_index(sid, data)
    print(f"[slot] {slot}{' ' + names[0] if names else ''}: slots/{os.path.basename(dst)}" + (f" (aka {', '.join(names[1:])})" if names[1:] else "")
          + (f", credit \"{cr}\"" if cr else "") + (f" - {note}" if note else ""))
    if v["credit"] and not cr:
        print(f"[slot] no --credit: the {slot} shows without a credit chip - a map someone else made needs its credit "
              f"(--credit \"MAP: <who made it>\")")
    print(f"[slot] the templates that show it use it from the next render on (the preview too: python -m app.reaper preview {sid}; a "
          f"preview that shows it stays on this PC when the style is shared - preview {sid} --no-slots makes one to share)")
    return 0
