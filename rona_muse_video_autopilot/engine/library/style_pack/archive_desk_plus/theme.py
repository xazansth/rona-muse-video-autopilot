"""Archive Desk+ - Claude's upgrade of Archive Desk (library/style_pack/archive_desk_plus/theme.py, built-in style pack).
The cloned document camera (ad_* templates) mixed with the strongest devices of our other styles, so a history short gets
context the original never had: the Documentary year scrub for the date, the Car Investigation arc map for an attack route,
the Deep Dive lit-country map for a place, the Documentary gold counter for a toll and the polaroid for the closing photo.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import importlib.util, os

ID = "archive_desk_plus"
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("archive_desk_theme", os.path.join(os.path.dirname(HERE), "archive_desk", "theme.py"))
AD = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(AD)


def _css():
    from studio import motion as M
    extra = ""
    for t in ("documentary", "carinvest", "deepdive"):          # borrowed templates need their own CSS on the page
        th = M.THEMES.get(t)
        if th:
            extra += th["css"].replace("__A__", th["accent"])
    return AD.CSS + extra + ".cimap{filter:brightness(1.9) contrast(1.1)}"     # the night map reads too dark between paper scenes


def _faces():
    from studio import motion as M
    f = list(AD.FACES)
    for t in ("documentary", "carinvest", "deepdive"):
        for face in (M.THEMES.get(t) or {}).get("faces", []):
            if face[0] not in [x[0] for x in f]:
                f.append(face)
    return f


class _LazyTheme(dict):
    """motion.THEMES is filled while this file loads, so the borrowed CSS is read on first use"""
    def __missing__(self, k):
        if k == "css":
            self["css"] = _css(); return self["css"]
        if k == "faces":
            self["faces"] = _faces(); return self["faces"]
        raise KeyError(k)

    def get(self, k, d=None):
        try:
            return self[k]
        except KeyError:
            return d


THEME = _LazyTheme(accent=AD.RED, hl_h="100%")
TEMPLATES = []

STYLE = {**AD.STYLE, "name": "Archive Desk+",
         "tagline": "Archive Desk plus maps, year scrubs, counters and polaroids from our other styles.",
         "description": "The Archive Desk document camera mixed with the Documentary year scrub, the Car Investigation arc map, the Deep Dive "
                        "lit-country map, the gold counter and the polaroid: documents for the evidence, maps and numbers for the context.",
         "planner": AD.STYLE["planner"] + "- Mix in: year_scrub (dates), arc_map (routes / attacks), country_map (places), gold_counter (tolls), polaroid (closing photo).\n"}


def demo(hf):
    AD.demo(hf)
