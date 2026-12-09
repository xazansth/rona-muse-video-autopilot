# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Our own drawn line icons (24x24, stroke) + treated stills of the member's own footage, shared by the Clipper 11 / 12 / 13 styles
(FONTS_ASSETS.md: no emoji / clip-art as the main visual - the visuals are drawn in SVG/CSS or come from the member's footage).

  icon(name, size, color="#fff", sw=1.9)   -> inline <svg> (names: ICONS keys); unknown name -> None
  glyph(K, spec, size, color)              -> icon name | image path | emoji (last resort, the member's own choice)
  still(K, t, crop=None, grade=None)       -> media path of a graded still from the speaker video (K.hf/media/face.mp4) at output time t
                                              crop = [x, y, w, h] in output px (1080x1920); grade = "warm" | "cool" | "duo:<hex>" | "bw"
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, subprocess


def _gear():
    pts = []
    for k in range(32):
        a = 2 * math.pi * k / 32; r = 9.5 if (k // 2) % 2 == 0 else 7.4
        pts.append(f"{12 + r * math.cos(a):.2f},{12 + r * math.sin(a):.2f}")
    return f'<path d="M{" L".join(pts)} Z"/><circle cx="12" cy="12" r="3.2"/>'


ICONS = {
    "rocket": '<path d="M12 2.5c3.2 2.2 5 6 5 10.2L15.2 16H8.8L7 12.7C7 8.5 8.8 4.7 12 2.5z"/><circle cx="12" cy="9.5" r="1.8"/>'
              '<path d="M8.8 16 6 19.5l3.6-.8M15.2 16l2.8 3.5-3.6-.8M10.5 18.5 12 22l1.5-3.5"/>',
    "flask": '<path d="M9 3h6M10 3v6.2L5.2 18a2 2 0 0 0 1.8 3h10a2 2 0 0 0 1.8-3L14 9.2V3M7.6 15h8.8"/>',
    "atom": '<circle cx="12" cy="12" r="1.6"/><ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(60 12 12)"/>'
            '<ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(120 12 12)"/>',
    "globe": '<circle cx="12" cy="12" r="9.2"/><ellipse cx="12" cy="12" rx="4" ry="9.2"/><path d="M2.8 12h18.4M4.5 7h15M4.5 17h15"/>',
    "dna": '<path d="M7 2.5c0 5 10 5 10 9.5S7 16.5 7 21.5M17 2.5c0 5-10 5-10 9.5s10 4.5 10 9.5M8.5 6h7M8.5 18h7M10 12h4"/>',
    "flame": '<path d="M12 2.8c.8 3.6 6 5.8 6 11a6 6 0 0 1-12 0c0-2.8 1.6-4.2 2.8-5.8.9 1.8 1.8 2.3 2.9 2.3.1-2.9-.9-4.8.3-7.5z"/>',
    "drop": '<path d="M12 3 18 11.2a6.2 6.2 0 1 1-12 0z"/>',
    "leaf": '<path d="M5 19.5C5 10.5 10.5 5 20 5c0 9-5 14.8-14.2 14.8M5 19.5l8.5-8.5"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/>'
            '<path d="M9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5"/>',
    "satellite": '<rect x="9" y="9" width="6" height="6" rx="1" transform="rotate(45 12 12)"/><path d="M4.2 4.2 8 8M16 16l3.8 3.8M2.5 8.5l6-6 3 3-6 6zM15.5 18.5l3-3 3 3-3 3z"/>',
    "person": '<circle cx="12" cy="7.8" r="4"/><path d="M4 21c.8-4.6 4-7 8-7s7.2 2.4 8 7"/>',
    "people": '<circle cx="9" cy="8" r="3.4"/><path d="M2.8 20c.6-4 3-6 6.2-6s5.6 2 6.2 6"/><circle cx="17" cy="9" r="2.6"/><path d="M16.5 13.6c2.6.2 4.4 2 4.8 5.4"/>',
    "column": '<path d="M3 6.5h18L12 2.5zM4.5 21h15M3.5 18.5h17M6.5 8.5v8M10 8.5v8M14 8.5v8M17.5 8.5v8"/>',
    "chart": '<path d="M3.5 3.5v17h17"/><path d="M6.5 16l4-5 3.5 3 6-7.5"/><path d="M16 6.5h4v4"/>',
    "home": '<path d="M3.5 11 12 3.8l8.5 7.2M5.8 9.4V20.2h12.4V9.4M10 20.2v-5.6h4v5.6"/>',
    "city": '<path d="M3 21h18M5 21V9h5v12M10 21V4h6v17M16 21v-9h4v9M7 12h1M7 15h1M7 18h1M12.5 7h1M12.5 10h1M12.5 13h1M12.5 16h1M17.6 15h1M17.6 18h1"/>',
    "hospital": '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M12 7.5v9M7.5 12h9"/>',
    "bank": '<path d="M3 9.5h18L12 3.5zM4 21h16M6 12v6M10 12v6M14 12v6M18 12v6"/>',
    "money": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.8"/><path d="M6 9.5v5M18 9.5v5"/>',
    "camera": '<path d="M3 8.2a2 2 0 0 1 2-2h2.6L9.2 4h5.6l1.6 2.2H19a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><circle cx="12" cy="13" r="4"/>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 8h4M3 12h4M3 16h4M17 8h4M17 12h4M17 16h4"/>',
    "scissors": '<circle cx="6" cy="6.5" r="2.8"/><circle cx="6" cy="17.5" r="2.8"/><path d="M8.3 8.2 20 18M8.3 15.8 20 6"/>',
    "pen": '<path d="M12 20.5 4.5 13 12 3.5l7.5 9.5z"/><circle cx="12" cy="12.5" r="1.8"/><path d="M12 3.5v7.2"/>',
    "play": '<rect x="2.5" y="5" width="19" height="14" rx="4"/><path d="M10 9v6l5-3z"/>',
    "bolt": '<path d="M13.2 2.5 4.5 14h7l-1 7.5L19.5 10h-7z"/>',
    "chat": '<path d="M4 5.5h16a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H10l-5 3.5V17.5H4A1.5 1.5 0 0 1 2.5 16V7A1.5 1.5 0 0 1 4 5.5z"/>'
            '<path d="M7.5 11.5h.01M12 11.5h.01M16.5 11.5h.01"/>',
    "heart": '<path d="M12 20s-8-4.8-8-11a4.4 4.4 0 0 1 8-2.5A4.4 4.4 0 0 1 20 9c0 6.2-8 11-8 11z"/>',
    "star": '<path d="M12 2.5c.8 5 4.5 8.7 9.5 9.5-5 .8-8.7 4.5-9.5 9.5-.8-5-4.5-8.7-9.5-9.5 5-.8 8.7-4.5 9.5-9.5z"/>',
    "trophy": '<path d="M7 3.5h10v5a5 5 0 0 1-10 0zM7 5.5H3.5a3.5 3.5 0 0 0 3.8 4M17 5.5h3.5a3.5 3.5 0 0 1-3.8 4M12 13.5v4M8 21h8M9 17.5h6"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "send": '<path d="M3 11.5 21 3l-7.5 18-2.6-7.3z"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "gear": _gear(),
    "user_plus": '<circle cx="10" cy="8" r="4"/><path d="M3 21c.8-4.6 3.6-7 7-7 1.5 0 2.8.4 3.9 1.2M18 14v6M15 17h6"/>',
}


def icon(name, size, color="#fff", sw=1.9, fill="none"):
    body = ICONS.get(name)
    if body is None:
        return None
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round" style="overflow:visible">{body}</svg>')


def glyph(K, spec, size, color="#fff", sw=1.9):
    if not spec:
        return ""
    s = icon(spec, size, color, sw)
    if s:
        return s
    if isinstance(spec, str) and spec.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg")):
        return f'<img src="{K.media(spec)}" style="width:{size}px;height:{size}px;object-fit:contain">'
    return K.emoji(spec, size)


_GR = {"warm": "eq=contrast=1.08:saturation=1.15:gamma=0.97,colorbalance=rs=.06:bs=-.06",
       "cool": "eq=contrast=1.08:saturation=0.9,colorbalance=bs=.08:rs=-.05",
       "bw": "hue=s=0,eq=contrast=1.2"}


def still(K, t, crop=None, grade="warm", w=640):
    """a graded still of the speaker video at output time t (crop in output px) -> media path"""
    src = os.path.join(K.hf, "media", "face.mp4")
    if not os.path.exists(src):
        return None
    K.n += 1; name = f"st_{K.n}_{int(t * 100)}.jpg"; out = os.path.join(K.hf, "media", name)
    vf = []
    if crop:
        x, y, cw, ch = crop; vf.append(f"crop={int(cw)}:{int(ch)}:{int(x)}:{int(y)}")
    vf.append(f"scale={w}:-2:flags=lanczos")
    if grade and grade.startswith("duo:"):
        h = grade[4:].lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        vf += ["hue=s=0,eq=contrast=1.25", f"colorchannelmixer=rr={r:.2f}:gg={g:.2f}:bb={b:.2f}"]
    elif grade in _GR:
        vf.append(_GR[grade])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t, 0):.3f}", "-i", src, "-frames:v", "1", "-vf", ",".join(vf), "-q:v", "3", out])
    return "media/" + name if os.path.exists(out) else None
