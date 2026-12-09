# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Our own line icons for the Clipper styles (drawn here, 24x24 grid, round caps) - used instead of emoji / clip-art as the main visual.
  icon(name, size, color, sw)  -> inline <svg>;  names: see ICONS (unknown names fall back to a sparkle)
  is_icon(name) -> True when name is one of ours
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

ICONS = {
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/>',
    "chat": '<path d="M4 5.5h16a1 1 0 0 1 1 1V16a1 1 0 0 1-1 1H10l-4.5 3.5V17H4a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1z"/><path d="M8 10.5h8M8 13.5h5"/>',
    "phone": '<path d="M6.5 3.5l3 .5 1.5 4-2 1.5a11 11 0 0 0 5.5 5.5l1.5-2 4 1.5.5 3a2 2 0 0 1-2 2A16 16 0 0 1 4.5 5.5a2 2 0 0 1 2-2z"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M8 14.5l2.5 2.2L16 13"/>',
    "rocket": '<path d="M12 3c3.5 2 5.5 5.5 5 10l-2.5 3h-5L7 13c-.5-4.5 1.5-8 5-10z"/><circle cx="12" cy="9.5" r="1.8"/>'
              '<path d="M9.5 16l-2.5 4.5 3.5-1.5M14.5 16l2.5 4.5-3.5-1.5"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M7.5 12.3l3 3 6-6.3"/>',
    "inbox": '<path d="M3.5 13.5L6 5h12l2.5 8.5V19a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19z"/><path d="M3.5 13.5H8l1.5 2.5h5l1.5-2.5h4.5"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "handshake": '<path d="M2.5 11l4-4 4 1.5 3-1.5 4 .5 4 3.5"/><path d="M6.5 7l-1 7 5.5 5 2-1.5 2 1.5 3-3 1-5.5"/><path d="M10 13l2 2M12.5 11.5l2.5 2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.5l3.5 2"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
    "bag": '<path d="M5 8h14l-1 12.5H6z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/>',
    "star": '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
    "chart": '<path d="M4 20V4M4 20h16"/><path d="M7.5 15.5l4-4.5 3 2.5 5-6"/>',
    "bolt": '<path d="M13.5 2.5L5 13.5h6l-1 8 8.5-11h-6z"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 20.5a8 8 0 0 1 16 0"/>',
    "users": '<circle cx="9" cy="8.5" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M15.5 5.2a3.5 3.5 0 0 1 0 6.6M17.5 14.5a6.5 6.5 0 0 1 4 5.5"/>',
    "home": '<path d="M3.5 11L12 4l8.5 7"/><path d="M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "sparkle": '<path d="M12 2.5c.8 5 2.5 7 7.5 9.5-5 2.5-6.7 4.5-7.5 9.5-.8-5-2.5-7-7.5-9.5 5-2.5 6.7-4.5 7.5-9.5z"/>',
    "flask": '<path d="M9.5 3h5M10.5 3v6L5 19a1.5 1.5 0 0 0 1.3 2h11.4a1.5 1.5 0 0 0 1.3-2l-5.5-10V3"/><path d="M7.5 15h9"/>',
    "satellite": '<rect x="9" y="9" width="6" height="6" rx="1" transform="rotate(45 12 12)"/><path d="M8.5 8.5L4 4M6 2l-4 4M15.5 15.5L20 20M22 18l-4 4"/>'
                 '<path d="M17 4.5a5 5 0 0 1 2.5 2.5"/>',
    "send": '<path d="M21 3L10 14M21 3l-6.5 18-4.5-7-7-4.5z"/>',
    "lock": '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><circle cx="12" cy="15.5" r="1.3"/>',
    "dollar": '<path d="M12 2.5v19M16.5 6.5c-1-1.3-2.6-2-4.5-2-2.6 0-4.5 1.4-4.5 3.5 0 4.8 9.5 2.7 9.5 7.5 0 2.2-2 3.7-4.8 3.7-2 0-3.8-.8-4.8-2.2"/>',
    "arrow_up": '<path d="M7 17L17 7M9 7h8v8"/>',
    "play": '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l6-3.5z"/>',
    "bell": '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
    "brain": '<path d="M12 5a3 3 0 0 0-5.5-1.5A3 3 0 0 0 4 8a3 3 0 0 0 0 5 3.5 3.5 0 0 0 3 5.5A3 3 0 0 0 12 20zM12 5a3 3 0 0 1 5.5-1.5A3 3 0 0 1 20 8a3 3 0 0 1 0 5 3.5 3.5 0 0 1-3 5.5A3 3 0 0 1 12 20z"/>',
    "food": '<path d="M3.5 12.5h17a8.5 8.5 0 0 1-17 0z"/><path d="M8 9c0-2 1.5-2 1.5-4M12 9c0-2 1.5-2 1.5-4M16 9c0-2 1.5-2 1.5-4"/>',
    "scooter": '<circle cx="6" cy="17.5" r="2.5"/><circle cx="18" cy="17.5" r="2.5"/><path d="M8.5 17.5h7l2-7.5H14M17.5 10l-1-3.5h-2.5M4 13.5h6l1.5 4"/>',
    "box": '<path d="M3.5 7.5L12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5L12 12l8.5-4.5M12 12v9"/>',
    "wave": '<path d="M3 12h2l2-5 3 10 3-14 3 12 2-3h3"/>',
}


def is_icon(name):
    return isinstance(name, str) and name in ICONS


def icon(name, size=48, color="currentColor", sw=1.8, fill="none", style=""):
    body = ICONS.get(name, ICONS["sparkle"])
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round" style="display:block;overflow:visible;{style}">{body}</svg>')
