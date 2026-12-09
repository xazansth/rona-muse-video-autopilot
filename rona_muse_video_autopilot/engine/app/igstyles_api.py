# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Instagram styles tab API (the page's "Instagram styles" tab, index.html #pIg): the editing styles rebuilt from Instagram reels
(grammar only - research/ig_reels/STYLES.md), shipped in library/style_pack/ig_* (request.json "pack": true, "group": "instagram") and
listed together with any member style of the same group in user_styles/ (a member's own copy wins, studio/user_styles.path).

  GET /api/igstyles   -> {"styles": [{id, name, niche, tagline, studio: "shorts" | "headcast", clip: bool (also a Clipping Farm
                          clip style), upload: "topic" | "clips" | "facecam", ready, preview, poster, credits, mine}]}

Each style opens in its own studio: "shorts" -> Shorts Studio "My short styles" (suse(id) on the page, the shortstyle.json recipe),
"headcast" -> Head Cast Studio (huse(id), theme.py HEADCAST); "clip" styles are also Clipping Farm clip styles (puse(id), theme.py CLIP).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

from flask import Blueprint, jsonify

bp = Blueprint("igstyles", __name__)
GROUP = "instagram"
ORDER = ["ig_map_explain", "ig_glitch_doc", "ig_scatter_doc", "ig_city_type", "ig_collage_talk", "ig_archive_talk"]
# strongest formats of the study first (research/ig_reels/REELS.md "What performs"); You Decide Story and Toon Explainer were removed
# (2026-10-30): the tab is for edits of vlogs and real footage, not animated stories


def _tagline(sid, r):
    try:
        from studio import user_styles as U
        mod = U._load(sid)
    except Exception:                                   # a broken theme never breaks the tab
        mod = None
    clip = getattr(mod, "CLIP", None) if mod else None
    hc = getattr(mod, "HEADCAST", None) if mod else None
    tag = (clip or {}).get("tagline") or (hc or {}).get("tagline") or r.get("notes") or ""
    return tag, bool(clip), bool(hc)


def styles():
    from studio import user_styles as U
    out = []
    for r in U.requests():
        if r.get("group") != GROUP or r.get("hidden"):
            continue
        sid = r["id"]
        tag, clip, hc = _tagline(sid, r)
        studio = "headcast" if (hc or r.get("format") == "headcast") else "shorts"
        eng = (r.get("shortstyle") or {}).get("engine")
        upload = "facecam" if studio == "headcast" else ("clips" if eng == "montage" else "topic")
        has = lambda f: os.path.exists(U.path(sid, f))
        out.append({"id": sid, "name": r.get("name") or sid, "niche": r.get("niche") or "", "tagline": tag, "studio": studio,
                    "clip": clip, "upload": upload, "ready": r.get("status") == "ready",
                    "preview": f"/user_styles/{sid}/preview.mp4" if has("preview.mp4") else None,
                    "poster": f"/user_styles/{sid}/poster.jpg" if has("poster.jpg") else None,
                    "credits": r.get("preview_credits") or [], "mine": not (r.get("pack") or os.path.isdir(os.path.join(U.PACK, sid)))})
    out.sort(key=lambda s: (ORDER.index(s["id"]) if s["id"] in ORDER else len(ORDER), s["name"]))
    return out


@bp.get("/api/igstyles")
def igstyles():
    return jsonify(styles=styles())
