# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - colours and CSS text (pure text / colour functions: the standard library only, no studio imports).

The render runtime (studio/animbuilder_rt.py) builds an Animation Builder style from other styles' templates: each source style's CSS
is recoloured into the member's colours and SCOPED to the scope class its picks' root elements carry, so several styles can share one
page without restyling each other; each wrapped call's HTML / JS is recoloured the same way. Everything here works on text.

  norm(c) -> "#RRGGBB" | None            "#abc" / "#AABBCC" / "#AABBCCDD" / "rgb(1,2,3)" / "rgba(1,2,3,.5)" (alpha dropped)
  hls(hex) -> (h_deg, l, s)              hexof(h, l, s) -> "#RRGGBB"
  colors(text, css=True) -> Counter      every colour literal ("#RRGGBB" -> how often): hex (#RGB / #RGBA only in CSS), rgb() / rgba();
                                         in CSS only declaration values count (never a selector, a prelude or a comment); never inside
                                         url(...); in HTML / JS never an element id a selector names ('tl.to("#c12 .x"' / href="#a")
  roles(counts, accent, semantic=()) -> {"main", "second", "light", "dark", "semantic", "grey": [(hex, n)]}
        semantic = the given colours (never the accent); dark = L <= .16 (a saturated navy stage too: cards and washes); main = S >= .28,
        L <= .88, hue within 38 deg of the accent (the accent itself always); second = the other saturated ones; light = L >= .86,
        S < .35; grey = the rest
  cmap(roles, src, dst) -> {src_hex: dst_hex}   src / dst = {"accent", "accent2", "light", "dark"} (dst None = keep): main shifted
        by the accent's move (hue offset, S ratio and L offset kept: gradients and glows keep their shape, the accent lands exactly on
        the member's colour), second by accent2's move from its centre (centre2: the most used MID-TONE second colour, so dark cards
        stay dark), light / dark take the target's hue + saturation with their L offset kept; semantic and grey never change. Only
        real changes are in the map.
  centre2(second) -> hex                the second colour's centre
  recolor(text, mp, css=True, fonts=None) -> str   only colours that are KEYS of mp: #RRGGBB, #RRGGBBAA (alpha kept), rgb() / rgba()
        (notation and alpha kept), #RGB / #RGBA only when css; never inside url(...); __A__ / __Y__ untouched; fonts = {alias: alias}
        renames quoted family names ('GCN', "InterV")
  rules(css) -> [(head, body)]           the top-level rules (comments out; a statement such as @import -> (text, None))
  split_top(s, ch=",") -> [str]          split on ch outside () [] and quotes (":is(a,b)" stays whole)
  scope_css(css, cls, keep_global=False) -> (css, n_dropped)   every selector also needs the scope class: sel with ".{cls}" in its
        first compound before any pseudo (".x::before" -> ".x.ab3::before", "*" -> "*.ab3": rules for the root element itself still
        match), then ".{cls} sel" (descendants) - in that order, so a list's last token stays the source's own compound (Fast
        export's footage_rules reads it: never the scope class; a backdrop-filter / mix-blend-mode rule of several selectors is
        written as one rule per selector, so it finds each one); @media / @supports / @container / @layer recurse, @font-face /
        @keyframes / other at-rules stay as they are; a GLOBAL selector (html, body, :root, *, .clip, .media, .clip.media, .full,
        .vig) is dropped (or kept as it is when keep_global) - its custom properties stay, moved onto ".{cls}"; "body .x" -> ".x"
        (then scoped).
        n_dropped = the global selectors whose rule loses more than custom properties (a footage grade, a font on body: a "look")
  strip_globals(css) -> str              the same walk without scoping: global selectors out, their custom properties kept as :root{..}
  tag_roots(html, classes) -> str        the classes added to the class attribute of EVERY depth-0 element of one ctx.els entry
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import colorsys, re
from collections import Counter

ROLES = ("main", "second", "light", "dark", "semantic", "grey")
GLOBAL = {"html", "body", ":root", "*", ".clip", ".media", ".clip.media", ".media.clip", ".full", ".vig"}
VOID = {"img", "source", "br", "hr", "input", "meta", "link", "track", "wbr", "area", "base", "col", "embed", "param"}
RECURSE = ("@media", "@supports", "@container", "@layer", "@document")
_FOOTAGE_PROP = re.compile(r"(?:^|[;{\s])(?:-webkit-)?(?:backdrop-filter|mix-blend-mode)\s*:", re.I)   # what fastx.footage_rules reads
BAND = 38.0                                        # deg: the accent family (gta_countdown CORAL sits 27.9 deg from SUN)

_HEX = re.compile(r"(?<![&\w#])#([0-9A-Fa-f]{3,8})(?![0-9A-Za-z_-])")
_RGB = re.compile(r"\b(rgba?)\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(,\s*[\d.]+%?)?\s*\)"
                  r"|\b(rgba?)\(\s*(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s*(/\s*[\d.]+%?)?\s*\)", re.I)
_URL = re.compile(r"\burl\(", re.I)
_SEL_BEFORE = re.compile(r"""(?:\(\s*["'`]|href\s*=\s*["']?)\s*$""", re.I)             # tl.to("#id ..", querySelector('#id'), href="#a"
_SEL_AFTER = re.compile(r"\s*[.>\[~]|:")                                                # "#id .x", "#id>b", "#id:hover"
_TAG = re.compile(r"<!--.*?-->|<(/?)([A-Za-z][A-Za-z0-9:_-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>", re.S)
_CLASS = re.compile(r"""(\sclass\s*=\s*)("([^"]*)"|'([^']*)'|([^\s"'>/]+))""", re.I)


# ----------------------------------------------------------------------------------------------------------- colours
def _clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def norm(c):
    """a colour -> "#RRGGBB" (upper case) or None: "#abc", "#abcd", "#AABBCC", "#AABBCCDD", "AABBCC", rgb()/rgba(), (r, g, b)"""
    if c is None or isinstance(c, bool):
        return None
    if isinstance(c, (tuple, list)) and len(c) >= 3 and all(isinstance(x, (int, float)) for x in c[:3]):
        return "#%02X%02X%02X" % tuple(int(_clamp(round(x), 0, 255)) for x in c[:3])
    s = str(c).strip()
    m = re.fullmatch(r"#([0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})|([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})", s)
    if m:
        h = m.group(1) or m.group(2)
        h = "".join(ch * 2 for ch in h[:3]) if len(h) in (3, 4) else h[:6]
        return "#" + h.upper()
    m = _RGB.fullmatch(s)
    if m:
        r, g, b = (m.group(2), m.group(3), m.group(4)) if m.group(1) else (m.group(7), m.group(8), m.group(9))
        return "#%02X%02X%02X" % tuple(min(255, int(x)) for x in (r, g, b))
    return None


def hls(hexc):
    """"#RRGGBB" -> (hue in degrees, lightness 0-1, saturation 0-1)"""
    h = norm(hexc)
    if not h:
        raise ValueError(f"not a colour: {hexc!r}")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    H, L, S = colorsys.rgb_to_hls(r, g, b)
    return H * 360.0, L, S


def hexof(h, l, s):
    r, g, b = colorsys.hls_to_rgb((float(h) % 360.0) / 360.0, _clamp(float(l)), _clamp(float(s)))
    return "#%02X%02X%02X" % tuple(int(round(_clamp(x) * 255)) for x in (r, g, b))


def _hd(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


# ----------------------------------------------------------------------------------------------------------- where colours are
def _url_spans(text):
    """(a, b) of every url(...) - a data URI or an SVG reference "url(#g3)" is never a colour to map"""
    out = []
    for m in _URL.finditer(text):
        i, depth, q = m.end(), 1, None
        while i < len(text):
            c = text[i]
            if q:
                if c == "\\":
                    i += 1
                elif c == q:
                    q = None
            elif c in "\"'":
                q = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if not depth:
                    break
            i += 1
        out.append((m.start(), i + 1))
    return out


def _css_value_spans(text):
    """(a, b) of the declaration text of a style sheet - after a selector's "{" up to ";" / "}" (never a selector, an at-rule
    prelude or a comment)"""
    spans, n, i, depth, seg, paren, q = [], len(text), 0, 0, 0, 0, None
    while i < n:
        c = text[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
            i += 1
            continue
        if c == "/" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            if depth > 0:
                spans.append((seg, i))
            seg = j
            i = j
            continue
        if c in "\"'":
            q = c
        elif c == "(":
            paren += 1
        elif c == ")":
            paren = max(0, paren - 1)
        elif not paren:
            if c == "{":
                depth += 1
                seg = i + 1
            elif c == "}":
                if depth > 0:
                    spans.append((seg, i))
                    depth -= 1
                seg = i + 1
            elif c == ";":
                if depth > 0:
                    spans.append((seg, i))
                seg = i + 1
        i += 1
    if depth > 0:
        spans.append((seg, n))
    return spans


def _inside(spans, a, b):
    lo, hi = 0, len(spans)
    while lo < hi:                                       # the last span starting at or before a
        mid = (lo + hi) // 2
        if spans[mid][0] <= a:
            lo = mid + 1
        else:
            hi = mid
    k = lo - 1
    return k >= 0 and spans[k][0] <= a and b <= spans[k][1]


def _iter_colors(text, css=True, sel=True):
    """every colour literal of a text that may be mapped -> (start, end, "#RRGGBB", kind, parts) in text order;
    kind "hex": parts = the digits; kind "rgb": parts = (fn, sep, alpha part). sel=False (Python source of a style module, where an
    element id is never a literal): no id-selector guard"""
    if not text:
        return []
    urls = _url_spans(text)
    vals = _css_value_spans(text) if css else None
    found = []
    for m in _HEX.finditer(text):
        d = m.group(1)
        if len(d) not in ((3, 4, 6, 8) if css else (6, 8)):
            continue
        a, b = m.start(), m.end()
        if css and not _inside(vals, a, b):
            continue
        if not css and sel and (_SEL_BEFORE.search(text, max(0, a - 16), a) or _SEL_AFTER.match(text, b)):
            continue
        found.append((a, b, norm("#" + d), "hex", d))
    for m in _RGB.finditer(text):
        a, b = m.start(), m.end()
        if css and not _inside(vals, a, b):
            continue
        if m.group(1):
            fn, r, g, bl, alpha, sep = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5) or "", ","
        else:
            fn, r, g, bl, alpha, sep = m.group(6), m.group(7), m.group(8), m.group(9), m.group(10) or "", " "
        hx = "#%02X%02X%02X" % tuple(min(255, int(x)) for x in (r, g, bl))
        found.append((a, b, hx, "rgb", (fn, sep, alpha.strip())))
    if urls:
        found = [f for f in found if not any(ua <= f[0] < ub for ua, ub in urls)]
    found.sort(key=lambda f: f[0])
    return found


def colors(text, css=True):
    """every colour literal of a text -> Counter {"#RRGGBB": n} (see _iter_colors for what counts)"""
    return Counter(f[2] for f in _iter_colors(str(text or ""), css))


# ----------------------------------------------------------------------------------------------------------- roles + map
def roles(counts, accent, semantic=()):
    """a palette's colours by role -> {role: [(hex, n)]} (most used first)"""
    acc = norm(accent)
    sem = {norm(x) for x in (semantic or ()) if norm(x)} - {acc}
    ah = al = as_ = None
    if acc:
        ah, al, as_ = hls(acc)
    out = {k: [] for k in ROLES}
    merged = Counter()
    for hx, n in (counts or {}).items():
        h = norm(hx)
        if h:
            merged[h] += int(n or 0)
    for hx, n in sorted(merged.items(), key=lambda kv: (-kv[1], kv[0])):
        if hx in sem:
            out["semantic"].append((hx, n))
            continue
        h, l, s = hls(hx)
        if hx == acc:
            out["main"].append((hx, n))
        elif l <= 0.16:                                  # (first: a saturated navy stage at L .15 is a card, not a second colour)
            out["dark"].append((hx, n))
        elif s >= 0.28 and l <= 0.88:
            band = acc is not None and as_ >= 0.15 and _hd(h, ah) <= BAND
            out["main" if band else "second"].append((hx, n))
        elif l >= 0.86 and s < 0.35:
            out["light"].append((hx, n))
        else:
            out["grey"].append((hx, n))
    return out


def _shift(c, a, m):
    """c moved the way a moves to m: hue offset, saturation ratio, lightness offset (c == a lands exactly on m)"""
    if c == a:
        return m
    ch, cl, cs = hls(c)
    ah, al, as_ = hls(a)
    mh, ml, ms = hls(m)
    s = ms if as_ < 0.05 else cs * ms / as_
    return hexof(mh + (ch - ah), _clamp(cl + ml - al), _clamp(s))


def _tone(c, ref, target):
    """light / dark parts: the target's hue and saturation, c's lightness offset from the reference kept"""
    if c == ref:
        return target
    _, cl, _ = hls(c)
    th, tl, ts = hls(target)
    _, rl, _ = hls(ref) if ref else (0, cl, 0)
    return hexof(th, _clamp(tl + (cl - rl)), ts)


def _first(lst):
    return lst[0][0] if lst else None


def centre2(lst):
    """the second colour's centre: the most used MID-TONE one (L .3-.8) - a saturated dark card colour (gta_countdown NIGHT, Flight
    Test NAVY) as the centre would turn every dark card bright with a bright second colour; else the most used"""
    for hx, _ in lst or []:
        if 0.3 <= hls(hx)[1] <= 0.8:
            return hx
    return _first(lst)


def cmap(roles_, src, dst):
    """{source colour: member colour} for one source palette (only real changes)"""
    roles_ = roles_ or {}
    src, dst = src or {}, dst or {}
    mp = {}
    a, m = norm(src.get("accent")), norm(dst.get("accent"))
    if a and m:
        for hx, _ in roles_.get("main", []):
            mp[hx] = _shift(hx, a, m)
        mp[a] = m
    a2, m2 = norm(src.get("accent2")) or centre2(roles_.get("second", [])), norm(dst.get("accent2"))
    if a2 and m2:
        for hx, _ in roles_.get("second", []):
            mp[hx] = _shift(hx, a2, m2)
    for role in ("light", "dark"):
        ref, tgt = norm(src.get(role)) or _first(roles_.get(role, [])), norm(dst.get(role))
        if tgt:
            for hx, _ in roles_.get(role, []):
                mp[hx] = _tone(hx, ref, tgt)
    return {k: v for k, v in mp.items() if k and v and k != v}


def recolor(text, mp, css=True, fonts=None):
    """text with every colour that is a key of mp replaced (see the module docstring); fonts = {alias: new alias}"""
    if not text or not isinstance(text, str):
        return text
    m2 = {}
    for k, v in (mp or {}).items():
        a, b = norm(k), norm(v)
        if a and b and a != b:
            m2[a] = b
    out = text
    if m2:
        parts, last = [], 0
        for a, b, hx, kind, info in _iter_colors(text, css):
            new = m2.get(hx)
            if not new:
                continue
            if kind == "hex":
                alpha = info[6:8] if len(info) == 8 else (info[3] * 2 if len(info) == 4 else "")
                rep = new + alpha.upper()
            else:
                fn, sep, alpha = info
                r, g, bl = (int(new[i:i + 2], 16) for i in (1, 3, 5))
                rep = f"{fn}({r}{sep}{g}{sep}{bl}{(' ' + alpha) if (alpha and sep == ' ') else alpha})"
            parts.append(text[last:a])
            parts.append(rep)
            last = b
        if parts:
            parts.append(text[last:])
            out = "".join(parts)
    for alias, new in (fonts or {}).items():
        if alias and new and alias != new:
            out = re.sub(r"""(['"])""" + re.escape(alias) + r"\1", lambda mm, _n=new: f"{mm.group(1)}{_n}{mm.group(1)}", out)
    return out


# ----------------------------------------------------------------------------------------------------------- CSS walking
def _strip_comments(css):
    out, i, n, q = [], 0, len(css), None
    while i < n:
        c = css[i]
        if q:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(css[i + 1])
                i += 2
                continue
            if c == q:
                q = None
            i += 1
            continue
        if c == "/" and css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            q = c
        out.append(c)
        i += 1
    return "".join(out)


def _scan_to(css, i, stops):
    """the index of the next stop character outside quotes / () / [] from i (len(css) when none)"""
    n, depth, q = len(css), 0, None
    while i < n:
        c = css[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
        elif c in "([":
            depth += 1
        elif c in ")]":
            depth = max(0, depth - 1)
        elif not depth and c in stops:
            return i
        i += 1
    return n


def _block_end(css, j):
    """the index of the "}" closing the "{" at j (len(css) when it never closes); braces inside () or quotes do not count"""
    n, depth, i, q, par = len(css), 0, j, None, 0
    while i < n:
        c = css[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
        elif c == "(":
            par += 1
        elif c == ")":
            par = max(0, par - 1)
        elif par:
            pass
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if not depth:
                return i
        i += 1
    return n


def rules(css):
    """the top-level rules of a style sheet -> [(head, body)]; a statement (@import ...;) -> (statement, None)"""
    css = _strip_comments(str(css or ""))
    out, i, n = [], 0, len(css)
    while i < n:
        while i < n and css[i] in " \t\r\n\f":
            i += 1
        if i >= n:
            break
        j = _scan_to(css, i, "{;}")
        if j >= n:
            tail = css[i:].strip()
            if tail:
                out.append((tail, None))
            break
        if css[j] == ";":
            st = css[i:j + 1].strip()
            if st != ";":
                out.append((st, None))
            i = j + 1
            continue
        if css[j] == "}":                                # a stray closing brace: skipped
            i = j + 1
            continue
        k = _block_end(css, j)
        out.append((css[i:j].strip(), css[j + 1:k]))
        i = k + 1
    return out


def split_top(s, ch=","):
    """s split on ch outside quotes, () and []"""
    out, cur, depth, q, i = [], [], 0, None, 0
    s = str(s or "")
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if c == "\\" and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
            cur.append(c)
        elif c in "([":
            depth += 1
            cur.append(c)
        elif c in ")]":
            depth = max(0, depth - 1)
            cur.append(c)
        elif c == ch and not depth:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur))
    return out


def _compounds(sel):
    """a selector -> [compound, combinator, compound, ...] (combinators " ", ">", "+", "~"; brackets / parens / quotes kept whole)"""
    parts, cur, depth, q, i, comb = [], [], 0, None, 0, None
    s = sel.strip()
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if c == q:
                q = None
        elif c == "\\" and i + 1 < len(s):
            cur.append(s[i:i + 2])
            i += 2
            continue
        elif c in "\"'":
            q = c
            cur.append(c)
        elif c in "([":
            depth += 1
            cur.append(c)
        elif c in ")]":
            depth = max(0, depth - 1)
            cur.append(c)
        elif not depth and (c.isspace() or c in ">+~"):
            if cur:
                parts.append("".join(cur))
                cur = []
                comb = " "
            if c in ">+~":
                comb = c
            elif comb is None:
                comb = " "
        else:
            if comb is not None and parts:
                parts.append(comb)
            comb = None
            cur.append(c)
        i += 1
    if cur:
        parts.append("".join(cur))
    return parts


def _join(parts):
    out = ""
    for k, p in enumerate(parts):
        if k % 2:
            out += " " if p == " " else f" {p} "
        else:
            out += p
    return out


def _is_global(compound):
    return compound.strip().lower() in GLOBAL


def _insert_class(compound, cls):
    """".x::before" -> ".x.cls::before", "*" -> "*.cls", "video" -> "video.cls", ":is(a,b)" -> ".cls:is(a,b)" """
    depth, q, i = 0, None, 0
    while i < len(compound):
        c = compound[i]
        if q:
            if c == q:
                q = None
        elif c == "\\":
            i += 2
            continue
        elif c in "\"'":
            q = c
        elif c in "([":
            depth += 1
        elif c in ")]":
            depth = max(0, depth - 1)
        elif c == ":" and not depth:
            return compound[:i] + "." + cls + compound[i:]
        i += 1
    return compound + "." + cls


def _scope_sel(sel, cls):
    """one selector -> [sel with .cls in its first compound, ".cls sel"], None when it is GLOBAL, [] when empty. The descendant
    form goes LAST: the list's last whitespace token is then the source's own last compound (".x.ab0,.ab0 .x" ends on ".x") -
    studio/fastx.footage_rules reads the classes of a selector list's last token, and ".ab0 .x,.x.ab0" put ab0 itself into its
    blend / backdrop sets (every root of that source's picks baked in a Fast export). The CSS matches the same either way."""
    parts = _compounds(sel)
    if not parts:
        return []
    while len(parts) >= 3 and _is_global(parts[0]):     # "body .x" / "html > body .x" -> ".x"
        parts = parts[2:]
    if len(parts) == 1 and _is_global(parts[0]):
        return None
    rest = _join(parts)
    return [_join([_insert_class(parts[0], cls)] + parts[1:]), f".{cls} {rest}"]


def _custom_props(body):
    """the custom property declarations (--x: ...) of a rule body, joined"""
    keep = []
    for d in split_top(body, ";"):
        k = d.split(":", 1)[0].strip()
        if k.startswith("--") and ":" in d:
            keep.append(d.strip())
    return ";".join(keep)


def _has_other(body):
    """a rule body with a declaration that is no custom property (dropping it loses something)"""
    return any(":" in d and not d.split(":", 1)[0].strip().startswith("--") for d in split_top(body, ";"))


def scope_css(css, cls, keep_global=False):
    """every rule of a style sheet scoped to .cls (see the module docstring) -> (css, how many global selectors were dropped)"""
    out, dropped = [], 0
    for head, body in rules(css):
        if body is None:
            out.append(head if head.endswith(";") else head + ";")
            continue
        low = head.lower()
        if low.startswith("@"):
            if low.startswith(RECURSE) and "{" in body:
                inner, d = scope_css(body, cls, keep_global)
                out.append(f"{head}{{{inner}}}")
                dropped += d
            else:
                out.append(f"{head}{{{body}}}")
            continue
        groups, glob = [], []                           # one group per source selector: [in-compound, descendant] / [global]
        for s in split_top(head):
            if not s.strip():
                continue
            r = _scope_sel(s, cls)
            if r is None:
                glob.append(s.strip())
            elif r:
                groups.append(r)
        if glob:
            if keep_global:
                groups = [[g] for g in glob] + groups
            else:
                dropped += len(glob) if _has_other(body) else 0   # (custom properties alone move onto .cls: nothing lost)
                props = _custom_props(body)
                if props:
                    out.append(f".{cls}{{{props}}}")
        if len(groups) > 1 and _FOOTAGE_PROP.search(body):
            for g in groups:                            # a blend / backdrop rule: one rule per source selector - Fast export's
                out.append(",".join(g) + "{" + body + "}")   # footage_rules reads a list's LAST compound: each one is found
        elif groups:
            out.append(",".join(x for g in groups for x in g) + "{" + body + "}")
    return "".join(out), dropped


def strip_globals(css):
    """a style sheet without its page-global rules (custom properties of those kept as :root{..}), nothing scoped"""
    out = []
    for head, body in rules(css):
        if body is None:
            out.append(head if head.endswith(";") else head + ";")
            continue
        low = head.lower()
        if low.startswith("@"):
            out.append(f"{head}{{{strip_globals(body)}}}" if (low.startswith(RECURSE) and "{" in body) else f"{head}{{{body}}}")
            continue
        keep, glob = [], False
        for s in split_top(head):
            if not s.strip():
                continue
            if _is_global(s):
                glob = True
            else:
                keep.append(s.strip())
        if glob:
            props = _custom_props(body)
            if props:
                out.append(f":root{{{props}}}")
        if keep:
            out.append(",".join(keep) + "{" + body + "}")
    return "".join(out)


# ----------------------------------------------------------------------------------------------------------- HTML
def _add_class(tag, name, cls):
    m = _CLASS.search(tag)
    if m:
        cur = m.group(3) if m.group(3) is not None else (m.group(4) if m.group(4) is not None else (m.group(5) or ""))
        have = cur.split()
        add = [c for c in cls.split() if c not in have]
        if not add:
            return tag
        val = " ".join(have + add)
        q = "'" if m.group(4) is not None and '"' not in val else '"'
        return tag[:m.start(2)] + f"{q}{val}{q}" + tag[m.end(2):]
    k = 1 + len(name)
    return tag[:k] + f' class="{cls}"' + tag[k:]


def tag_roots(html, classes):
    """the classes added to every depth-0 element of an HTML fragment (comments, void elements, "/>", raw <script> / <style>)"""
    if not html or not isinstance(html, str):
        return html
    cls = " ".join(classes) if isinstance(classes, (list, tuple, set)) else str(classes or "")
    cls = " ".join(cls.split())
    if not cls:
        return html
    out, last, depth, pos, n = [], 0, 0, 0, len(html)
    while pos < n:
        m = _TAG.search(html, pos)
        if not m:
            break
        pos = m.end()
        if m.group(0).startswith("<!--"):
            continue
        close, name, _attrs, selfc = m.group(1), m.group(2), m.group(3), m.group(4)
        low = name.lower()
        if close:
            depth = max(0, depth - 1)
            continue
        if depth == 0:
            out.append(html[last:m.start()])
            out.append(_add_class(m.group(0), name, cls))
            last = m.end()
        if selfc or low in VOID:
            continue
        if low in ("script", "style"):                   # raw text: its "<" are no tags
            j = html.lower().find(f"</{low}", m.end())
            pos = n if j < 0 else j
        depth += 1
    out.append(html[last:])
    return "".join(out)
