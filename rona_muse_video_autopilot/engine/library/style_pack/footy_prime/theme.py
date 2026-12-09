"""Footy Prime - the best of Footy Punch, Footy CRT and Footy Narrative in one style (library/style_pack/footy_prime/theme.py,
built-in style pack), 2026-10-18.

One look: warm cinematic grade + grain over everything (CRT), NO vignette, footage first. On top, ONE device per beat, picked from the three:
  Narrative: fn_footage (warm graded footage, the base shot), fn_cutout (spotlight cut-out), fn_stamp, fn_headline, fn_gold, fn_quote
  CRT:       fc_room (footage on a retro TV in a dim room, power off / channel flips), fc_title (thin year title), fc_lower
  Punch:     fp_crest (club crest pop), fp_stat (lime word on a red brush), fp_fee (club -> club transfer fee), fp_flags, fp_shot (B&W punch)
RULES (what makes it feel edited by a person):
  - never the same device on two beats in a row; each device at most twice per minute, and the second time far from the first;
  - after every one or two graphic beats, let the footage breathe: a plain fn_footage shot of 1.5-3 s with no text at all;
  - one idea on screen at a time - a beat with a device has nothing else on it (no extra titles / stickers);
  - counters only once per minute (a fee OR a count, not both back to back).
The templates come from the three styles (registered from their own folders); this file only joins their CSS and fonts.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

ID = "footy_prime"
SOURCES = ("footy_narrative", "footy_crt", "footy_punch")


def _themes():
    from studio import motion as M
    return [M.THEMES[t] for t in SOURCES if t in M.THEMES]


# no vignette in Footy Prime (user's choice 2026-10-18): the footage stays clean to the edges. The TV screen's own inner shadow stays.
NO_VIGNETTE = ".fnvig,.fnvig.soft,.fcfvig,.fcrvig,.fpvig,.fcgrade .ca{display:none!important}"


class _LazyTheme(dict):
    """motion.THEMES is filled while the styles load, so the joined CSS / fonts are read on first use"""
    def __missing__(self, k):
        if k == "css":
            self["css"] = "".join(th["css"].replace("__A__", th.get("accent", "#F2C14E")) for th in _themes()) + NO_VIGNETTE
            return self["css"]
        if k == "faces":
            seen, out = set(), []
            for th in _themes():
                for f in th.get("faces", []):
                    if f[0] not in seen:
                        seen.add(f[0]); out.append(f)
            self["faces"] = out; return out
        raise KeyError(k)

    def get(self, k, d=None):
        try:
            return self[k]
        except KeyError:
            return d


THEME = _LazyTheme(accent="#F2C14E", hl_h="100%")
TEMPLATES = []

STYLE = {
    "name": "Footy Prime",
    "niche": "Football player stories / transfers / careers",
    "tagline": "Footage-first football storytelling: one premium device per beat, never repeated back to back, shots that breathe.",
    "description": "The best of our three football styles in one edit: warm cinematic footage that breathes, a spotlight cut-out of the player, "
                   "a retro TV in a dim room that switches off or flips channels, REJECTED stamps, news-headline pages, club crests and "
                   "transfer-fee cards, a lime brush word, flag pops, gold titles and a gold closing quote - one device per beat, never the "
                   "same one twice in a row, plain footage between them.",
    "templates": ["Graded footage", "Spotlight cut-out", "Retro TV", "Stamp", "Headline page", "Crest pop", "Brush word", "Transfer fee",
                  "Lower third", "Gold title", "Flag pop", "Gold quote"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "1.5-4",
    "planner": """STYLE: FOOTY PRIME (football stories)
- Footage first: fn_footage is the base shot. ONE device per beat from: fn_cutout, fc_room, fn_stamp, fn_headline, fp_crest, fp_stat,
  fp_fee, fc_lower, fn_gold, fc_title, fp_flags, fn_quote (close). Never the same device twice in a row; plain footage (no text) after
  every one or two device beats; one counter per minute. Grain/grade over all: fc_grade(ctx, 0, END).
""",
}


def demo(hf):
    import shutil
    from studio import motion as M
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    M.fc_title(ctx, 0, 2.5, "2016", "London")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 2.5))
