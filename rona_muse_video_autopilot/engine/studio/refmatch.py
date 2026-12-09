# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE FRAME CHECK (2026-11-12) - does a picture or clip of a shared style come from the creator's video(s) it was studied from?

A style a member shares as an add-on (studio/addons.py export_style) must never carry the studied creator's footage: every picture
and clip of the package (preview.mp4 and poster.jpg included) and every demo clip (demo_src/) is compared here, frame by frame,
with the studied videos on this PC (ref/, refs/). A file that shows them is left out; one that cannot be checked is left out too.

  index(path)               reads one studied video ONCE (every frame, at most 30 a second) into a small index - None when it
                            cannot be read at all. idx["complete"] is False when only part of it could be read (ffmpeg failed or
                            stalled, or under 95 % of its frames came out): idx["problem"] says why, idx["coverage"] how much was
                            read - a check against a video read only in part (or not at all) is no check: the caller stops.
  index_why(path)           (index(path), "") or (None, why it could not be read).
  cached_index(path, dir, base=None) / cached_index_why(...)   the same, kept on disk in dir (a style's research/.frame_index -
                            private, never packed): a video is read again only when it changed (its path, size or modification
                            time) or this check changed (METHOD_VERSION). base = the style folder: the path in the key is then the
                            one inside it (a moved or renamed style keeps its entries). Plain numpy .npz files (no pickle); a
                            damaged one is read again; writes are atomic. prune_cache(dir, paths, base) drops the entries no
                            studied video maps to any more (a window deleted from refs/).
  match(path, indexes)      {"hit": True | False, "why": "hit" | "clean" | "flat" | "unreadable", "ref": the number of the
                            index it comes from | None, "score": the evidence (1.0 = the bar of a hit), "detail": the reason in
                            words}. Never raises.
                              "unreadable" = the file could NOT be checked (corrupt, empty, cut short or partly decoded without
                              a match, no picture in it, too big for ffmpeg, ffmpeg missing or stalled, an invalid index, more
                              than one video track or a cover picture in it, a clip longer than 300 s): never treat it as clean -
                              the packer leaves it out.
                              "flat" = almost no detail in any frame (a plain colour, a blank card): it proves nothing - clean.
  What a file shows is decided by its content, the way a browser shows it (2026-11-12, Build A): a picture is checked upright by
  its EXIF orientation (and as stored, when it has one) with square pixels (a JPEG / PNG density is no pixel shape for a browser);
  an animated PNG / WebP, an MJPEG AVI under a picture's name, any picture file that is really a video, is checked frame by frame
  like a clip; each page of a multi-page TIFF is checked; a picture that is mostly see-through is checked on its colours under
  the transparency too (a frame hidden behind alpha 0); a clip with 2+ video tracks or a cover picture is "unreadable" (a player
  may show the track the check did not read). ffmpeg / ffprobe are found like everywhere in the studio (studio.enc.ffmpeg_exe:
  PATH, else the WinGet folder). Pictures inside text files (data: URIs, base64) are the caller's: studio/addons.py decodes them
  and passes each one here as a file (and a picture / clip under a text, sound or font file's name, or inside one).
  The 2026-11-13 review added: a variable-rate clip (a GIF / APNG / WebP holding a picture 5 s, then a 0.4 s burst) is decoded at
  its finest rate (r_frame_rate), never its average (_sample_fps); a clip with a transparency is checked composited on black too
  (a clip carried in the ALPHA plane; a VP8 / VP9 WebM's alpha through libvpx); a picture that is no hit is decoded again at its
  own size and cut into its cells when it is a SHEET - a contact / sprite sheet, a film strip, a grid, a small picture on a plain
  card (_decide_tiles); a clip longer than 300 s is "unreadable" (it would be searched under 4 frames a second).

How it decides. Every frame becomes a small grey picture (its 16:9 centre crop, its 9:16 centre crop, and the video's own frame when
it is neither of those), cut into 48 blocks of fine detail. A package file is decoded the same way (the WHOLE file, evenly) and its
frames are looked up among the studied frames, then compared block by block:
  - one picture is a hit when nearly every textured block matches one studied frame - or, for a frame under a title box or a lower
    third, when very many detailed blocks still do;
  - a clip is a hit when 3 or more of its frames land on the studied video at ONE time offset (a cut of it, not a look-alike);
  - a sparse frame (an end card, a logo, a title card on a plain background) must also match at twice the size: a member's own card
    in the creator's layout differs in its letters and drawings, a true copy does not.
Round 2 (m_ship-2.0, 2026-11-13) - a copy must show the creator's work, and it is looked for under the usual disguises:
  - WHAT matches decides (_gate): the index marks, per stored frame, the blocks that move within a second of it in its shot (the
    footage). A hit on a moving frame must match half of those too - a member's render of the same TV set / frame / lower third over
    their own footage matches only the still parts; a frame that does not move (a card, a poster, a locked-off template) must match
    like a COPY (90 % of its detailed blocks at NCC 0.85, none that disagrees outright, at most one that half-disagrees) - a copy
    of the WHOLE picture: the member's own title card / photo frame on the creator's template disagrees in one box too, so a copy
    under one box is no hit; a stored picture that held still for STILL_RUN (1 s) passes the moving rule only with no block that
    disagrees outright (the switch from one card to the next is no footage moving - 2026-11-13 review). A pair with at most 30
    detailed blocks of 48 also needs the fine check (round 1: 24);
  - when the plain check finds nothing (_decide): the frames MIRRORED; the picture INSIDE A BORDER (one-colour bars / frame /
    caption margins, the clip on its own blurred copy, straight edges across the frame - trimmed to 16:9 / 9:16 / 4:3 / 1:1 / 4:5 /
    2.39:1 when that close); then CROPS / ZOOMS (_decide_region): the query is put on regions of the studied frame (97 % down to
    60 % of its height in 6 % steps, positions 2.5 search px apart, any aspect - a 4:3, 1:1 or 9:16 cut of a 16:9 frame), searched
    inside the region, each candidate moved onto it (phase correlation) and rescaled (4-8 % steps, again while that still helps),
    then compared on the blocks inside it - on the view's 8 x 6 px block grid, or on a grid aligned to the region when the fixed
    one keeps too few of its blocks whole (a centred 1.6x zoom: 8 -> 15 blocks; a 9:16 cut): a picture must match 95 % of them (a
    copy matches all once aligned; a member's card refined onto the creator's: 85-91 %), a clip 3 frames at one time offset AND
    one crop. Mirrored crops: zooms up to 1.25x only;
  - a single picture that is still no hit: the TILES pass (_decide_tiles) - decoded again at its own size (TILE_LONG), its plain
    border taken off, cut into a grid whose lines run straight across it (2-10 columns / rows, cells of a usual shape: Rona Studio's
    own tile=6x9 research sheets, a sprite sheet, a 2x2 grid without gutters), into the cells between one-colour gutters (a film
    strip's gaps, a contact sheet's white lines), or the one picture on a plain card (3-20 % of it); each cell checked as a picture
    of its own - the plain check, and the crop / zoom pass on a sheet of up to 16 cells.
Measured on 2026-11-13 (refbench2, rebuilt on the builder PC from the repo's own library media - never a member's or a creator's
video: 9 studied videos (stock shots under a drawn creator template, a letterboxed and a 4:3 one, 5 style-pack previews, a poster
slideshow), each split 275 cuts through 55 attacks + 233 negatives - unrelated library media through the same attacks and the
member's OWN renders in the creator's layout):
  (round 1's own test set - 292 of 292 found, 0 of 455 flagged - stayed on the main PC: m_ship-2.0 is not measured on it yet)
  dev (tuned on):   found 242 of 275 (m_ship-1.0: 58), flagged 0 of 233 (m_ship-1.0: 6 - the member's grid / number cards)
  holdout:          found 248 of 275 (m_ship-1.0: 54), flagged 0 of 234 (m_ship-1.0: 6 - the member's grid / number cards); run
                    twice - once frozen (229 found, 0 flagged), once after the two dev changes above (the aligned grid, the
                    scale climb: +19 found, none lost, none flagged). It misses 2 that m_ship-1.0 found: a title box over the
                    creator's number card and over a locked-off shot
  per attack (holdout): zooms 1.03-1.33x 91 of 95 (m_ship-1.0: 6), 1.45-1.6x 26 of 30 (0); an off-centre cut, the 2.39:1 band, a
  1:1 / 4:3 cut 23 of 25 (10); an off-centre 9:16 cut that follows the subject 4 of 5 (0); mirrored 9 of 10 (0); bars / frames /
  captions 29 of 30 (0); on its own blurred copy 22 of 25 (1); re-encodes 29 of 30 (29); title boxes 6 of 10 (8);
  picture-in-picture 5 of 10 (0); split screen 4 of 5 (0). The member's own renders (cards with other words - still, animated,
  zoomed, mirrored -, the creator's lower third over their footage) are 31 of the negatives; the sibling style packs that SHARE
  media with a studied one (the same page, photo, pitch footage, room art) are hits either way and counted in neither.
  Cost (one 60-min fast-cut studied video): its index 160.8 MB (m_ship-1.0: 160.4); on a quiet PC a 4 s clip that is a copy
  0.7 s, a zoomed one 1.5 s, a clean one 2.6 s (it goes through every pass), a picture 1.4 s, a 9:16 clip 3.1 s (the frozen
  round 2); the aligned grid + scale climb cost about the same (interleaved, best of 2, on a loaded PC: a clean clip 5.3 s vs
  5.5, a picture 2.4 vs 1.7, a 9:16 clip 6.7 vs 7.8; m_ship-1.0 there 2.1 / 0.9 / 1.0 s) - the unpacked search vectors are kept
  between the files of one export (VEC_CACHE_MB).
  The 2026-11-13 review fixes (no "copy under one box", the held-still rule, the tiles pass, VFR / alpha decoding, the 300 s
  limit), dev again: found 241 of 275 (one fewer: a title box over 50 % of a still, which only the one-box exception found),
  flagged 0 of 233; of the 421 benchmark pictures (dev + holdout) 21 get cells - 2-4 boxes of a member's own card, a picture on a
  plain card (+~1 s each), one 2 x 1 "grid" of one photo - (dev: none flagged); what the fixes close is held by
  tools/addons_share_selftest.py cases 31 and 34-39.

Limits - what still slips through:
  - picture-in-picture over other footage, a split screen (about half of each found), a frame zoomed past ~1.6x or a low-detail
    frame zoomed far in, a mirrored zoom past 1.25x;
  - a sheet's cells: under 64 x 36 px, past 64 cells (64 spread over it are checked), a grid of more than 10 x 10, cells of an
    unusual shape (none near 16:9 / 9:16 / 4:3 / 3:4 / 1:1 / 4:5 / 2.39:1), a strip of cells without gutters whose cells repeat a
    lined template (graph paper: taken for a texture), a collage of pictures of different sizes; a picture on a plain card under
    3 % of it; a sheet inside a clip (each frame is checked as a picture, never cut into cells);
  - a flash of the studied video shorter than ~0.25 s inside a clip (Q_SEARCH_FPS: about 4 of its frames a second are searched);
    a clip longer than 300 s is never checked ("unreadable": the packer leaves it out);
  - a 16:9 picture letterboxed in a 9:16 frame is checked at 72 px of width (the 9:16 decode): fine detail is lost there;
  - a still card / poster / locked-off shot under ANY title box or lower third (only a copy of the whole picture counts on a frame
    that does not move: the member's own one-box card on the creator's template differs from it in one box too);
  - a single frame mostly covered by a title or a lower third (fewer than 16 detailed blocks still matching);
  - a frame with almost no detail (under 3 detailed blocks): "flat", never a hit;
  - past 30 min of a 16:9 studied video (20 min of a 4:3, 1:1 or 2.39:1 one) its 9:16 crop keeps only every 3rd frame, so a
    vertical still cut from fast motion there can be missed;
  - never tested: speed changes, reversed clips, strong colour or contrast grades, blur, sharpening, rotation.
  It can wrongly flag footage both creators used (stock, public-domain paintings, trailers, the same background art), and a
  member's own card that differs from a creator frame only in a tiny detail (the same end card with one small word changed).
Tools: ffmpeg / ffprobe (subprocess lists, local files only, no console window, a watchdog of max(60 s, 5 x the media length)),
numpy, OpenCV, Pillow (EXIF orientation, TIFF pages), the standard library (two reader threads per decode, no multiprocessing).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import functools
import hashlib
import json
import logging
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import warnings
import weakref

import cv2
import numpy as np

METHOD_VERSION = "m_ship-2.0"
log = logging.getLogger(__name__)

SHORT = 72                    # decode size: short side in pixels (the 16:9 / 9:16 views are cut from this)
MAX_LONG = 8 * SHORT          # decode size: long side at most (a 30000x10 banner must not ask ffmpeg for 216000x72)
AREA = 2304                   # pixels of a verification picture (64x36 for 16:9)
ASPECTS = {"169": 16 / 9, "916": 9 / 16}
ASPECT_TOL = 0.03             # |log(aspect ratio)| under which two aspects are the same
FPS_CAP = 30.0                # reference and query frames per second at most
Q_MAX_FRAMES = 1200           # a query decodes to about this many frames at most: a longer one at a lower rate, evenly
Q_SEARCH_FPS = 4.0            # searched query frames per second of the query ...
N_SEARCH_MAX = Q_MAX_FRAMES   # ... up to every decoded frame (2026-11-13 review: 400 spread a 20-min reel to 1 searched frame per 3 s
#                               and a 1.5 s exact cut in it came back clean). A clip longer than Q_MAX_FRAMES / Q_SEARCH_FPS
#                               (300 s) decodes under 4 frames a second: it is "unreadable" - not checked frame by frame (_match)
SIG = 1.5                     # high-pass = picture minus its Gaussian blur (in pixels of the verification picture)
DEDUP_NCC = 0.85              # a frame whose textured blocks all match the last stored frame this well is not stored
SPARSE_NT = 24                # a frame with at most this many textured blocks (of 48) is sparse - thin evidence, so:
DEDUP_SPARSE = 0.97           #   its runs are stored tighter (every frame of a run within 0.97 of the stored one)
FINE_X = 2                    #   and a hit on it is checked again at 2x the size (text, glyphs): 128x72 for 16:9
SPARSE_Q = 30                 # m_ship-2.0: a pair (query frame, stored entry) with at most this many blocks textured in either is
#                               checked like a sparse one too (the fine data when the entry has it, else NCC >= FINE_NCC on FINE_BF
#                               of its coarse blocks): a member's number card animated like the creator's had 25-26 - just above
#                               SPARSE_NT - and matched 11 frames at 79-88 % under the clip rule (the index keeps SPARSE_NT)
FINE_NCC, FINE_BF = 0.85, 0.85               #   fine check: this share of the blocks textured in either picture
                                             #   must match at this NCC (no fine data: the same on the 64x36 blocks)
CHUNK = 240                   # frames per pipe read
SEARCH_CHUNK = 8192           # stored entries scored at a time by the candidate search (bounded memory)
VERIFY_CHUNK = 1024           # candidate pairs verified at a time (bounded memory)
TOP_REGION = 2 / 3            # a second search pass correlates only the top 2/3 of the picture (captions, lower thirds)
STEP0, STEP_RES = 0.025, 16   # a block's quantisation step is stored as an 8-bit code: STEP0 * 2 ** (code / 16)
LANDSCAPE_916_STRIDE = 3      # a long landscape reference's 9:16 crop keeps every 3rd frame (memory) ...
STRIDE1_VIEW_MIN = 60.0       # ... but every frame while (views x minutes) <= 60: a 16:9 ref up to 30 min (fix 14)
N_SEARCH = 48                 # query frames searched at least (spread over the clip)
K_CAND, K_CAND_PIC = 10, 40   # candidates per searched query frame and reference view (clip / single picture)
E_TEX, E_REF = 1.0, 0.5       # block high-pass rms (grey levels): textured / not flat
B_NCC = 0.6                   # a block matches at this NCC
L2_MIN = 2.0                  # smaller structure-tensor eigenvalue of a "2-D" block
STILL_BF, STILL_M2D, STILL_NT = 0.85, 6, 8      # picture rule: share of blocks textured in either picture, 2-D blocks
RICH_BF, RICH_M2D = 0.55, 16  # picture rule for frames under an overlay (fix 13; m_free: 24 at NCC 0.6): share of the
RICH_NCC = 0.7                # query's textured blocks and 2-D blocks that match at NCC >= RICH_NCC
CLIP_BF, CLIP_N = 0.6, 3      # clip rule: share of the query's textured blocks matched per frame, distinct frames
CLIP_NT, CLIP_M2D = 16, 8     # clip rule, per frame: query-textured blocks and matched 2-D blocks at least (fix 12)
CLIP_STRONG_NCC, CLIP_STRONG_BF = 0.85, 0.5    # ... and half of its query-textured blocks match at NCC >= 0.85
FLAT_M2D = 3                  # a query whose every frame has fewer 2-D blocks than this is flat: never a hit
Q_DISTINCT = 0.98             # query frames this alike (high-pass NCC) count once for the clip rule
OFF_TOL = 0.05                # seconds: offset agreement (~1.5 frames at 30 fps)
TIE = 0.9                     # references within this fraction of the best evidence count as a tie
PIC_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")

# round 2 (m_ship-2.0, 2026-11-13) - the member's OWN render in the creator's layout must come back clean (round 1 flagged a
# member's 2x2 grid card with other words - 40 of 44 blocks matched: at 64x36 a line of different words is the same grey band -
# and a CRT-TV template with other footage on its screen - the room matched 33 of 48 blocks under the "overlay" rule). What tells
# a copy from a rebuild is WHAT matches: the creator's footage moves, the template around it does not.
DYN_NCC = 0.9                 # index: a block whose NCC to the neighbouring stored entry is under this CHANGED between them ...
CUT_SHARE = 0.75              # ... unless this share of the textured blocks changed at once: a cut (or a whip pan), not a moving
#                               part of one picture - that neighbour says nothing about which blocks are footage
DYN_WIN = 1.0                 # s: an entry's moving blocks = the blocks changed anywhere within this time of it in its shot
DYN_MIN = 6                   # an entry with this many changed textured blocks (footage on screen) is "moving": a hit on it must
DYN_BF = 0.5                  #   match this share of those blocks too, not only its still parts (a TV set, a frame, a lower third)
STILL_RUN = 1.0               # s: an entry whose picture held still this long is HELD (a card, a poster): its "moving" blocks are
#                               only what changed into / out of it, so the moving rule needs no block that disagrees outright there
#                               (_gate - 2026-11-13: the creator's title card right after their grid card on the same template, under
#                               CUT_SHARE of the blocks new, took the switch for footage moving, and the member's own title card on
#                               that template matched those "moving" template blocks: hit 1.70)
STATIC_NCC, STATIC_BF = 0.85, 0.9      # an entry with fewer (a card, a poster, a locked-off template) must match like a COPY: this share
CONTRA_NCC, LOW_NCC, LOW_MAX = 0.5, 0.7, 1   # of the blocks textured in either picture at NCC >= 0.85, no block textured in both under
#                                        0.5 and at most 1 under 0.7 - the creator's card re-encoded measured 44/44 at >= 0.97 (a
#                                        heavy VP9 poster 0.94, min 0.72), the member's cards in its grid with their own words
#                                        0.84-0.91 with 1-3 blocks under 0.5 and 2-4 under 0.7. (A "copy under ONE box" exception
#                                        - a title over the creator's still - went, 2026-11-13 review: the member's own title card
#                                        or photo frame on the creator's template disagrees in one rectangle too, and was flagged)

# ffmpeg hardening
PROBE_TIMEOUT = 60.0          # seconds for one ffprobe / one picture decode
WATCHDOG_MIN, WATCHDOG_X = 60.0, 5.0            # a decode is killed after max(60 s, 5 x the media length)
WATCHDOG_UNKNOWN = 1800.0     # ... or after 30 min when the length is unknown
MIN_COVERAGE = 0.95           # a decode that yields fewer frames than this share of duration x fps is incomplete
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)      # Windows: no console window per ffmpeg; 0 elsewhere
_FF_IN = ["-protocol_whitelist", "file,pipe"]                 # local files only (no http / playlists of urls)

# what a query file shows, read the way a browser shows it (Build A, 2026-11-12: probing / decoding only - the rules above unchanged)
HIDDEN_ALPHA, HIDDEN_SHARE = 32, 0.5      # a picture with >= half of its pixels under alpha 32 (12 %) is also checked on its colours
#                                           without the alpha (a creator frame behind alpha 0 ships invisible but whole)
MAX_PAGES = 100                           # a multi-page TIFF: every page is checked, at most this many (more: "unreadable")
_STILL_FORMATS = ("image2",)              # ffprobe format names of a single picture (plus every "..._pipe" one: jpeg_pipe, png_pipe...)
_META_ERR = re.compile(r"exif|xmp|iptc|icc|metadata", re.I)   # a picture decoder's complaint about its metadata, not its pixels


# ------------------------------------------------------------------ small helpers
_FF_FOUND = {}


def _ff(name):
    """the ffmpeg / ffprobe binary to run, found like everywhere in the studio (studio.enc.ffmpeg_exe: PATH first, else the WinGet
    folder on Windows - a studio server started before PATH was refreshed does not see ffmpeg on PATH, and the check was skipped
    there, 2026-11-12 review); the bare name when neither has it (subprocess then raises FileNotFoundError: "... not found").
    A found path is remembered per PATH / LOCALAPPDATA (a missing one is looked for again: setup may install it meanwhile)."""
    k = (name, os.environ.get("PATH", ""), os.environ.get("LOCALAPPDATA", ""))
    p = _FF_FOUND.get(k)
    if p and os.path.isfile(p):
        return p
    try:
        from studio import enc                                 # (the repo root is on sys.path: the licence line above)
        p = enc.ffmpeg_exe(name)
    except Exception:  # noqa: BLE001 - enc not importable: PATH only, as before
        p = shutil.which(name) or name
    if p and os.path.isabs(p) and os.path.isfile(p):
        _FF_FOUND[k] = p
    return p


def _src(path):
    """an ffmpeg input that can only be a local file: "file:" + the absolute path (no protocol / pattern tricks)"""
    return "file:" + os.path.abspath(path)


def _num(s, kind=float):
    """number of an ffprobe field ("30000/1001", "12.5", None ...); 0 when missing or not finite"""
    try:
        if isinstance(s, str) and "/" in s:
            a, b = s.split("/", 1)
            v = float(a) / float(b) if float(b) else 0.0
        else:
            v = float(s or 0)
        return kind(v) if np.isfinite(v) else kind(0)
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return kind(0)


def _sar(s):
    """sample aspect ratio "4:3" -> 1.333; missing / "0:1" / "N/A" / absurd -> 1.0"""
    try:
        a, b = str(s).replace("/", ":").split(":")
        v = float(a) / float(b)
        return v if 0.1 <= v <= 10.0 else 1.0
    except (TypeError, ValueError, ZeroDivisionError):
        return 1.0


def _hms(s):
    """matroska DURATION tag "00:01:23.456000000" -> seconds"""
    try:
        h, m, sec = str(s).split(":")
        return int(h) * 3600 + int(m) * 60 + float(sec)
    except (TypeError, ValueError):
        return 0.0


def _ffmsg(line):
    """an ffmpeg / ffprobe stderr line without its "[demuxer @ 0x..]" prefixes and without the file's path"""
    line = str(line).strip()
    while line.startswith("[") and "]" in line:
        line = line[line.index("]") + 1:].strip()
    if "file:" in line:                                    # "...file:C:\\path\\x.mp4: reason" -> "... reason"
        head, tail = line.split("file:", 1)
        line = (head + (tail.split(": ", 1)[1] if ": " in tail else "the file")).strip()
    return line[:100]


def _unreadable(reason):
    return {"hit": False, "why": "unreadable", "ref": None, "score": 0.0, "detail": f"unreadable: {reason}"}


def _clean(detail, score=0.0, why="clean"):
    return {"hit": False, "why": why, "ref": None, "score": round(float(score), 4), "detail": detail}


# ------------------------------------------------------------------ decoding
_PROBE_FIELDS = ("stream=codec_name,width,height,sample_aspect_ratio,avg_frame_rate,r_frame_rate,nb_frames,duration"
                 ":stream_tags=rotate,DURATION:stream_side_data=rotation:format=duration")


def _ffprobe(path, entries, select=None):
    """(json dict, ffprobe's stderr lines, None) or (None, None, reason)"""
    cmd = [_ff("ffprobe"), "-hide_banner", "-v", "error", *_FF_IN, *(["-select_streams", select] if select else []),
           "-show_entries", entries, "-of", "json", _src(path)]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=PROBE_TIMEOUT, stdin=subprocess.DEVNULL,
                           creationflags=_NO_WINDOW)
    except FileNotFoundError:
        return None, None, "ffprobe not found"
    except subprocess.TimeoutExpired:
        return None, None, f"ffprobe gave no answer in {PROBE_TIMEOUT:.0f} s"
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return None, None, f"ffprobe failed ({type(e).__name__})"
    try:
        j = json.loads(p.stdout or b"{}")
        if not isinstance(j, dict):
            raise TypeError("not an object")
    except (ValueError, AttributeError, TypeError):
        return None, None, "ffprobe answer unreadable"
    return j, (p.stderr or b"").decode("utf-8", "replace").strip().splitlines(), None


def _probe(path):
    """(info, None) for the first real video stream (V:0: no cover art / attached picture), sizes in display geometry
    (sample aspect ratio and rotation applied), or (None, reason) - a studied video (index) is read this way"""
    if not os.path.isfile(path):
        return None, "no such file"
    if os.path.getsize(path) == 0:
        return None, "empty file"
    j, err, why = _ffprobe(path, _PROBE_FIELDS, "V:0")
    if j is None:
        return None, why
    try:
        st = (j.get("streams") or [None])[0]
    except (AttributeError, TypeError, IndexError):
        return None, "ffprobe answer unreadable"
    return _stream_info(st, j, err)


def _stream_info(st, j, err):
    """(info, None) of one ffprobe video stream st (j = the whole answer: its format duration), or (None, "no video stream ...")"""
    if not isinstance(st, dict) or _num(st.get("width"), int) <= 0 or _num(st.get("height"), int) <= 0:
        return None, ("no video stream" + (f" ({_ffmsg(err[-1])})" if err else ""))
    w, h = _num(st["width"], int), _num(st["height"], int)
    rot = 0
    try:
        for sd in st.get("side_data_list") or []:
            if isinstance(sd, dict) and "rotation" in sd:
                rot = int(round(float(sd["rotation"])))
        if not rot:
            rot = int(round(float((st.get("tags") or {}).get("rotate") or 0)))
    except (TypeError, ValueError, OverflowError, AttributeError):
        rot = 0
    sar = _sar(st.get("sample_aspect_ratio"))
    dw, dh = w * sar, float(h)
    if abs(rot) % 180 == 90:
        dw, dh = dh, dw
    fps = _num(st.get("avg_frame_rate"))
    rfps = _num(st.get("r_frame_rate"))
    rfps = rfps if 0 < rfps < 1000 else 0.0          # (a VFR mkv / webm says 1000/1 - "the timebase", no rate at all: 0 = unknown)
    if not 0 < fps < 1000:
        fps = rfps
    fps = fps if 0 < fps < 1000 else 0.0
    tags = st.get("tags") or {}
    dur = _num(st.get("duration")) or _hms(tags.get("DURATION")) or _num((j.get("format") or {}).get("duration"))
    frames = _num(st.get("nb_frames"), int)
    if dur <= 0 and frames > 0 and fps > 0:
        dur = frames / fps
    return {"w": w, "h": h, "aspect": dw / dh, "sar": sar, "rot": rot, "fps": fps, "rfps": rfps, "dur": max(0.0, dur),
            "frames": max(0, frames), "codec": str(st.get("codec_name") or "")}, None


def _sample_fps(info):
    """the rate to decode at: the highest rate the stream can SHOW, never its average (2026-11-13 review). ffmpeg's fps= filter keeps
    one input frame per output slot: a variable-rate file - a GIF / animated WebP / APNG holding an unrelated frame 5 s, then 10 x 40 ms
    of the studied clip, then 5 s more - averages ~1.2 fps, and at that rate the 0.4 s burst fell between two slots (12 frames
    decoded, every one the held frame: "clean"). r_frame_rate is the stream's nominal / finest rate (10-25 there); when ffprobe
    knows none (0: a VFR mkv / webm's 1000/1) FPS_CAP - the callers cap it at FPS_CAP and at Q_MAX_FRAMES / length either way,
    and the fps filter emits exactly length x rate frames, so the decode's expected count and its memory stay bounded"""
    fps = max(info.get("fps") or 0.0, info.get("rfps") or 0.0)
    return FPS_CAP if not fps or not info.get("rfps") else fps


_QUERY_FIELDS = ("stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,avg_frame_rate,r_frame_rate,nb_frames,"
                 "duration,pix_fmt:stream_tags=rotate,DURATION,alpha_mode:stream_side_data=rotation"
                 ":stream_disposition=attached_pic,timed_thumbnails:format=duration,format_name")
_ALPHA_PIX = re.compile(r"^(?:rgba|argb|bgra|abgr|ya|yuva|gbrap|pal8)")   # pixel formats with a transparency (pal8: a GIF's palette)
_VPX_ALPHA = {"vp9": "libvpx-vp9", "vp8": "libvpx"}     # a VP8 / VP9 WebM keeps its alpha in a side track only libvpx decodes (ffmpeg's
#                                                         own decoders report yuv420p and drop it - ffprobe's alpha_mode tag says it)


def _disp(st, key):
    d = st.get("disposition") if isinstance(st, dict) else None
    return bool(isinstance(d, dict) and _num(d.get(key), int))


def _probe_query(path):
    """(info, None) or (None, reason) of a file to CHECK, read the way a browser / player shows it (Build A, 2026-11-12):
      - every stream is listed: a file with 2+ video tracks, or with a cover picture (an attached picture / thumbnail track), cannot
        be checked - the check reads one track, a player may show another (a creator track flagged default shipped behind the
        member's own one; a creator frame as MP4 cover art) - our own renders never carry either;
      - the ONE video stream left is read exactly as _probe reads V:0 (same fields, same numbers);
      - info["kind"]: "picture" (a picture file holding one picture), "pages" (a TIFF with 2+ pages), else "clip" - by CONTENT:
        an animated PNG / WebP (apng / webp_anim), a GIF, an AVI or MP4 under a picture's name are clips (every frame checked);
      - a picture is shown with square pixels (browsers ignore a JPEG's JFIF / a PNG's pHYs density - ffmpeg made it 2:1) and
        upright by its EXIF orientation (info["orient"] 1-8; ffmpeg turned it at decode time but not in the probe)"""
    if not os.path.isfile(path):
        return None, "no such file"
    if os.path.getsize(path) == 0:
        return None, "empty file"
    j, err, why = _ffprobe(path, _QUERY_FIELDS)
    if j is None:
        return None, why
    streams = [s for s in (j.get("streams") or []) if isinstance(s, dict)]
    vids = [s for s in streams if s.get("codec_type") == "video"]
    covers = [s for s in vids if _disp(s, "attached_pic") or _disp(s, "timed_thumbnails")]
    main = [s for s in vids if not any(s is c for c in covers)]
    if covers:
        return None, ("it holds a cover picture (an attached picture) - a player or a file browser can show it, the frame check reads "
                      "only a clip's own video: save it again without it")
    if len(main) > 1:
        return None, (f"it holds {len(main)} video tracks - a player may show another one than the frame check reads: save it again "
                      f"with only its own video")
    info, why = _stream_info(main[0] if main else None, j, err)
    if info is None:
        return None, why
    tags = main[0].get("tags") if isinstance(main[0].get("tags"), dict) else {}
    info["alpha_mode"] = str(tags.get("alpha_mode") or tags.get("ALPHA_MODE") or "") == "1"
    info["alpha"] = bool(_ALPHA_PIX.match(str(main[0].get("pix_fmt") or ""))) or info["alpha_mode"]
    fmt = str((j.get("format") or {}).get("format_name") or "")
    info["fmt"] = fmt
    info["kind"] = "clip"
    if path.lower().endswith(PIC_EXT) and (fmt in _STILL_FORMATS or fmt.endswith("_pipe")):
        pages = _tiff_pages(path) if fmt == "tiff_pipe" else 1
        info["kind"] = "pages" if pages > 1 else "picture"
        info["pages"] = pages
        o = _exif_orientation(path)
        info.update(orient=o, sar=1.0, rot=0,
                    aspect=(info["h"] / info["w"]) if o in (5, 6, 7, 8) else (info["w"] / info["h"]))
    return info, None


def _png_exif(path, limit=64 << 20):
    """the bytes of a PNG's eXIf chunk before its picture data (None when there is none) - read chunk by chunk: Pillow's own
    getexif() decodes the whole picture to look for a late one (a 12000 x 12000 PNG = 576 MB)"""
    with open(path, "rb") as fh:
        if fh.read(8) != b"\x89PNG\r\n\x1a\n":
            return None
        seen = 8
        while seen < limit:
            head = fh.read(8)
            if len(head) < 8:
                return None
            n, typ = int.from_bytes(head[:4], "big"), head[4:]
            if typ == b"eXIf":
                return fh.read(min(n, 1 << 20))
            if typ in (b"IDAT", b"IEND"):
                return None
            fh.seek(n + 4, 1)
            seen += n + 12
    return None


def _exif_orientation(path):
    """1-8: the EXIF orientation a browser turns this picture by (1 = as stored; also when it cannot be read)"""
    try:
        from PIL import Image
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")                   # (Pillow's DecompressionBombWarning: only the header is read here)
            with open(path, "rb") as fh:
                png = fh.read(4) == b"\x89PNG"
            if png:
                raw = _png_exif(path)
                if not raw:
                    return 1
                ex = Image.Exif()
                ex.load(raw if raw.startswith(b"Exif") else b"Exif\x00\x00" + raw)
                o = ex.get(0x0112)
            else:
                with Image.open(path) as im:                  # JPEG APP1 / WebP EXIF / TIFF tags: read with the header
                    o = im.getexif().get(0x0112)
        o = int(o or 1)
        return o if 1 <= o <= 8 else 1
    except Exception:  # noqa: BLE001 - no orientation known: as stored
        return 1


def _tiff_pages(path):
    """how many pages (pictures) a TIFF holds - ffmpeg decodes only the first one"""
    try:
        from PIL import Image
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path) as im:
                return max(1, int(getattr(im, "n_frames", 1) or 1))
    except Exception:  # noqa: BLE001 - Pillow cannot read it: ffmpeg's view (one page) - its decode says the rest
        return 1


def _orient(x, o):
    """a [H, W] picture as stored -> as shown with EXIF orientation o (exactly Pillow's ImageOps.exif_transpose)"""
    if o == 2:
        x = x[:, ::-1]
    elif o == 3:
        x = x[::-1, ::-1]
    elif o == 4:
        x = x[::-1, :]
    elif o == 5:
        x = x.T
    elif o == 6:
        x = np.rot90(x, -1)
    elif o == 7:
        x = np.rot90(x, 2).T
    elif o == 8:
        x = np.rot90(x, 1)
    return np.ascontiguousarray(x)


def _grey(rgba):
    """(grey composited on black - what the check always used, grey of the colours alone, share of nearly see-through pixels)
    of a float32 [H, W, 4] RGBA picture"""
    y = 0.299 * rgba[..., 0] + 0.587 * rgba[..., 1] + 0.114 * rgba[..., 2]
    comp = np.clip(y * (rgba[..., 3] / 255.0) + 0.5, 0, 255).astype(np.uint8)
    return comp, np.clip(y + 0.5, 0, 255).astype(np.uint8), float((rgba[..., 3] < HIDDEN_ALPHA).mean())


def _views_of(rgba, orient):
    """the main grey picture to check + [(what, picture)] more of the same picture: as stored (when its EXIF turns it - a browser
    that ignores the tag shows that), its colours under the transparency (when it is mostly see-through)"""
    comp, col, see = _grey(rgba)
    main = _orient(comp, orient)
    extra = []
    if orient != 1:
        extra.append(("as stored, before its EXIF orientation", comp))
    if see >= HIDDEN_SHARE:
        extra.append(("its colours under the transparency", _orient(col, orient)))
        if orient != 1:
            extra.append(("its colours under the transparency, as stored", col))
    return main, [(w, np.ascontiguousarray(p)[None], np.zeros(1), None) for w, p in extra]


def _decode_size(aspect):
    """(W, H) of the decoded grey frames: SHORT px on the short side, the long side clamped to MAX_LONG"""
    if aspect >= 1.0:
        W, H = int(round(SHORT * aspect)), SHORT
        if W > MAX_LONG:
            W, H = MAX_LONG, int(round(MAX_LONG / aspect))
    else:
        W, H = SHORT, int(round(SHORT / aspect))
        if H > MAX_LONG:
            W, H = int(round(MAX_LONG * aspect)), MAX_LONG
    return max(2, W), max(2, H)


def _watchdog_sec(info):
    d = info["dur"] or (info["frames"] / info["fps"] if info["frames"] and info["fps"] else 0.0)
    return max(WATCHDOG_MIN, WATCHDOG_X * d) if d > 0 else WATCHDOG_UNKNOWN


def _decode(path, info, fps_out, on_chunk, comp=False):
    """Full decode of the first real video stream at fps_out to grey [n, H, W] uint8 chunks passed to on_chunk.
    A reader thread drains the pipe so ffmpeg keeps decoding while on_chunk works on the previous chunk; a second one
    drains stderr; a watchdog kills ffmpeg after max(60 s, 5 x the media length). Returns a status dict
    {frames, rc, killed, err} (rc None: ffmpeg could not be started).
    comp: the frames composited on black through their transparency (premultiplied - what a page or a player shows over a dark
    background; the plain decode is the colours alone, the alpha dropped), a VP8 / VP9 WebM with an alpha track read by libvpx
    (2026-11-13 review: a clip carried in the ALPHA plane over plain white colours was "flat")"""
    W, H = _decode_size(info["aspect"])
    vf = f"fps={fps_out:.6f},scale={W}:{H}:flags=area,setsar=1," +         ("format=gbrap,premultiply=inplace=1,format=gray" if comp else "format=gray")
    dec = ["-c:v", _VPX_ALPHA[info.get("codec")]] if comp and info.get("alpha_mode") and info.get("codec") in _VPX_ALPHA else []
    cmd = [_ff("ffmpeg"), "-hide_banner", "-nostdin", "-v", "error", *_FF_IN, *dec, "-i", _src(path), "-map", "0:V:0",
           "-an", "-sn", "-dn", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"]
    status = {"frames": 0, "rc": None, "killed": False, "err": ""}
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                creationflags=_NO_WINDOW)
    except FileNotFoundError:
        status["err"] = "ffmpeg not found"
        return status
    except (OSError, ValueError) as e:
        status["err"] = f"ffmpeg could not start ({type(e).__name__})"
        return status
    fb = W * H
    chunks = queue.Queue(maxsize=4)
    errs = []

    def read_out():
        try:
            while True:
                buf = proc.stdout.read(fb * CHUNK)
                if len(buf) >= fb:
                    chunks.put(buf)
                if len(buf) < fb * CHUNK:
                    break
        except (OSError, ValueError):
            pass
        finally:
            chunks.put(None)

    def read_err():
        try:
            for line in proc.stderr:
                if len(errs) < 8:
                    errs.append(_ffmsg(line[:300].decode("utf-8", "replace")))
        except (OSError, ValueError):
            pass

    def kill():
        status["killed"] = True
        try:
            proc.kill()
        except OSError:
            pass

    th_out = threading.Thread(target=read_out, daemon=True)
    th_err = threading.Thread(target=read_err, daemon=True)
    dog = threading.Timer(_watchdog_sec(info), kill)
    dog.daemon = True
    th_out.start()
    th_err.start()
    dog.start()
    try:
        while True:
            buf = chunks.get()
            if buf is None:
                break
            n = len(buf) // fb
            status["frames"] += n
            on_chunk(np.frombuffer(buf, np.uint8)[: n * fb].reshape(n, H, W))
    finally:
        dog.cancel()
        if proc.poll() is None and th_out.is_alive():   # the caller stopped early (an exception): stop ffmpeg
            try:
                proc.kill()
            except OSError:
                pass
        while th_out.is_alive():                           # unblock the reader if it waits on a full queue
            try:
                chunks.get(timeout=0.1)
            except queue.Empty:
                pass
        try:
            status["rc"] = proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            kill()
            status["rc"] = proc.wait()
        th_err.join(timeout=5)
        for f in (proc.stdout, proc.stderr):
            try:
                f.close()
            except (OSError, ValueError):
                pass
        status["err"] = " | ".join(errs[:3])[:400]
    return status


def _decode_problem(status, expected):
    """None when a decode is complete, else a short reason (ffmpeg error, watchdog, too few frames)"""
    if status["rc"] is None:
        return status["err"] or "ffmpeg could not start"
    if status["killed"]:
        return f"ffmpeg stalled: stopped by the watchdog after {status['frames']} frames"
    if status["rc"] != 0:
        return f"ffmpeg exit code {status['rc']}" + (f" ({status['err'][:160]})" if status["err"] else "")
    if expected > 0 and status["frames"] < MIN_COVERAGE * expected - 2:
        return f"only {status['frames']} of about {expected:.0f} frames decoded ({status['frames'] / expected:.0%})"
    return None


def _picture(path, info):
    """([1, H, W] grey of a picture as shown (alpha composited on black), problem or None, [(what, [1, h, w])] more views of it to
    check - _views_of) or (None, reason). A picture file (info["kind"] "picture") is decoded at its stored size WITHOUT ffmpeg's own
    turning (-noautorotate) and turned here by its EXIF orientation, so its geometry is always the probe's (ffmpeg 9 turns an EXIF 6
    JPEG at decode time but its probe says 1080x1920: the turned frame was squeezed into 72x128, 2026-11-12 review)."""
    still = info.get("kind") == "picture"
    o = int(info.get("orient") or 1) if still else 1
    W, H = _decode_size(info["w"] / info["h"] if still else info["aspect"])
    cmd = [_ff("ffmpeg"), "-hide_banner", "-nostdin", "-v", "error", *_FF_IN, *(["-noautorotate"] if still else []), "-i",
           _src(path), "-map", "0:V:0", "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=area,setsar=1,format=rgba", "-f", "rawvideo",
           "-pix_fmt", "rgba", "pipe:1"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=PROBE_TIMEOUT, stdin=subprocess.DEVNULL,
                           creationflags=_NO_WINDOW)
    except FileNotFoundError:
        return None, "ffmpeg not found"
    except subprocess.TimeoutExpired:
        return None, f"picture decode took over {PROBE_TIMEOUT:.0f} s"
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return None, f"ffmpeg failed ({type(e).__name__})"
    b = p.stdout or b""
    err = (p.stderr or b"").decode("utf-8", "replace").strip().splitlines()
    if len(b) < W * H * 4:
        return None, f"ffmpeg decoded no picture (exit code {p.returncode}" + (f": {_ffmsg(err[0])})" if err else ")")
    a = np.frombuffer(b, np.uint8)[: W * H * 4].reshape(H, W, 4).astype(np.float32)
    main, extra = _views_of(a, o)
    pix = [e for e in err if not _META_ERR.search(e)]     # (a broken EXIF block: ffmpeg complains, the pixels came out whole -
    problem = None                                        #  a member's photo was "could not be checked", 2026-11-12 review)
    if p.returncode != 0:
        problem = f"ffmpeg exit code {p.returncode}"
    elif pix:
        problem = f"decoded with errors ({_ffmsg(pix[0])})"
    return (main[None], problem, extra), None


def _picture_big(path, info):
    """float32 [H, W] grey of a picture as shown (composited on black, EXIF-turned) at its OWN size, the long side at most TILE_LONG
    - for the tiles pass (_tile_rects: a sheet's cells are a few pixels wide at the check's 72 px) - or None. The composite is
    ffmpeg's (premultiply, then grey: the same numbers as _grey within rounding), so a 4096 x 4096 picture costs 16 MB, never the
    268 MB of a float RGBA copy"""
    o = int(info.get("orient") or 1)
    w, h = int(info.get("w") or 0), int(info.get("h") or 0)
    if w < 2 or h < 2:
        return None
    s = min(1.0, TILE_LONG / max(w, h))
    W, H = max(2, int(round(w * s))), max(2, int(round(h * s)))
    cmd = [_ff("ffmpeg"), "-hide_banner", "-nostdin", "-v", "error", *_FF_IN, "-noautorotate", "-i", _src(path), "-map", "0:V:0",
           "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=area,setsar=1,format=gbrap,premultiply=inplace=1,format=gray",
           "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=PROBE_TIMEOUT, stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    b = p.stdout or b""
    if len(b) < W * H:
        return None
    return _orient(np.frombuffer(b, np.uint8)[: W * H].reshape(H, W), o).astype(np.float32)


def _page_big(path, k):
    """float32 [H, W] grey of page k of a multi-page TIFF as shown (Pillow), the long side at most TILE_LONG - or None"""
    try:
        from PIL import Image
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path) as im:
                im.seek(k)
                w, h = im.size
                s = min(1.0, TILE_LONG / max(w, h))
                im2 = im.convert("RGBA").resize((max(2, int(round(w * s))), max(2, int(round(h * s)))), Image.BOX)
                return _grey(np.asarray(im2, np.float32))[0].astype(np.float32)
    except Exception:  # noqa: BLE001 - the page was checked at the check's own size already; the tiles pass is skipped
        return None


def _pages(path, info):
    """[(grey [1, H, W] of each page as shown, [(what, picture)])] of a multi-page TIFF (Pillow: ffmpeg decodes page 1 only) -
    every page a picture of its own - or (None, reason)"""
    n, k = int(info.get("pages") or 1), 0
    if n > MAX_PAGES:
        return None, f"it holds {n} pages (at most {MAX_PAGES} are checked)"
    out = []
    try:
        from PIL import Image
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)    # a page over ~89 MP: not checked
            with Image.open(path) as im:
                for k in range(n):
                    im.seek(k)
                    w, h = im.size
                    W, H = _decode_size(w / h)
                    rgba = cv2.resize(np.asarray(im.convert("RGBA"), np.float32), (W, H), interpolation=cv2.INTER_AREA)
                    main, extra = _views_of(rgba.reshape(H, W, 4), 1)
                    out.append((main[None], extra))
    except Exception as e:  # noqa: BLE001 - a page that cannot be decoded: the file could not be checked
        return None, f"page {k + 1} of {n} could not be decoded ({type(e).__name__})"
    return out, None


def _sample(path, info, fps_out, comp=False):
    """(frames uint8 [n, H, W] or None, their frame numbers at fps_out, the decode's status) - the whole file decoded at fps_out
    (_decode; comp: composited through its transparency), kept in bounded memory: every step-th decoded frame; when the buffer
    passes 2 x Q_MAX_FRAMES (a wrong or missing duration), every other kept frame goes and the step doubles - an even sample"""
    buf = {"parts": [], "idx": [], "n": 0, "kept": 0, "step": 1}

    def keep(ch):
        i = buf["n"] + np.arange(len(ch))
        buf["n"] += len(ch)
        s = i % buf["step"] == 0
        if s.any():
            buf["parts"].append(ch[s].copy())
            buf["idx"].append(i[s])
            buf["kept"] += int(s.sum())
        if buf["kept"] > 2 * Q_MAX_FRAMES:
            f, ix = np.concatenate(buf["parts"]), np.concatenate(buf["idx"])
            buf["step"] *= 2
            s = ix % buf["step"] == 0
            buf["parts"], buf["idx"], buf["kept"] = [f[s]], [ix[s]], int(s.sum())

    status = _decode(path, info, fps_out, keep, comp)
    if not buf["parts"]:
        return None, None, status
    return np.concatenate(buf["parts"]), np.concatenate(buf["idx"]), status


def _load_query(path, info):
    """((frames uint8 [n, H, W], times [n], problem or None, [(what, frames, times, problem or None)] more views to check), None)
    or (None, reason). A picture is one frame (info["kind"] "picture" - by its content, _probe_query; info without a kind: by its
    extension). A clip with a transparency (info["alpha"]) is decoded twice (2026-11-13 review): its colours alone (as always - a
    clip hidden behind alpha 0) and composited on black (what a page / player shows over a dark background - a clip carried in the
    ALPHA plane over plain white colours was "flat", the still-picture path already composited it); each view keeps its own times"""
    if info.get("kind", "picture" if path.lower().endswith(PIC_EXT) else "clip") in ("picture", "pages"):
        r, why = _picture(path, info)
        if r is None:
            return None, why
        return (r[0], np.zeros(1), r[1], r[2]), None
    fps = _sample_fps(info)                           # (its finest rate, not its average: a short burst in a VFR file - _sample_fps)
    dur = info["dur"] or (info["frames"] / (info["fps"] or fps) if info["frames"] else 0.0)
    fps_out = min(fps, FPS_CAP)
    if dur > 0:
        fps_out = min(fps_out, max(Q_MAX_FRAMES / dur, 1e-3))    # the whole file, evenly, about Q_MAX_FRAMES frames
    f, ix, status = _sample(path, info, fps_out)
    if f is None:                                     # e.g. a still picture under a video extension
        if status["rc"] is None:
            return None, status["err"] or "ffmpeg could not start"
        r, why = _picture(path, info)
        if r is None:
            return None, f"no frame decoded ({_decode_problem(status, 0) or why})"
        return (r[0], np.zeros(1), r[1], r[2]), None
    expected = dur * fps_out if dur > 0 else 0.0
    problem = _decode_problem(status, expected)
    extra = []
    if info.get("alpha"):
        f2, ix2, st2 = _sample(path, info, fps_out, comp=True)
        p2 = _decode_problem(st2, expected) if f2 is not None else (st2["err"] or "no frame decoded")
        extra.append(("composited through its transparency (as shown over a dark page)",
                      f2 if f2 is not None else f[:0], (ix2 if f2 is not None else ix[:0]) / fps_out,
                      f"its transparency could not be decoded ({p2})" if p2 else None))
    return (f, ix / fps_out, problem, extra), None


# ------------------------------------------------------------------ features (whole chunks at a time)
@functools.lru_cache(maxsize=128)
def _area_op(n_in, n_out):
    """[n_out, n_in] box-filter resampling matrix (OpenCV's INTER_AREA when shrinking)"""
    s = n_in / n_out
    m = np.zeros((n_out, n_in), np.float32)
    for o in range(n_out):
        a, b = o * s, (o + 1) * s
        for i in range(int(np.floor(a)), int(np.ceil(b))):
            m[o, min(i, n_in - 1)] += min(b, i + 1) - max(a, i)
    return m / m.sum(1, keepdims=True)


@functools.lru_cache(maxsize=128)
def _gauss_op(n, sigma):
    """[n, n] Gaussian blur matrix with mirrored (reflect-101) borders"""
    if n < 2:
        return np.ones((n, n), np.float32)
    r = int(np.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    m = np.zeros((n, n), np.float32)
    for i in range(n):
        for d, wgt in zip(range(-r, r + 1), k):
            j = i + d
            while j < 0 or j >= n:
                j = -j if j < 0 else 2 * (n - 1) - j
            m[i, j] += wgt
    return m


def _grid(vsize):
    """(block w, block h, blocks across, blocks down) - 8x6 blocks for landscape, 6x8 for portrait"""
    vw, vh = vsize
    bw, bh = (8, 6) if vw >= vh else (6, 8)
    return bw, bh, vw // bw, vh // bh


def _view_size(aspect):
    """verification picture size for an aspect: about AREA pixels, a whole number of blocks"""
    bw, bh = (8, 6) if aspect >= 1 else (6, 8)
    w0 = (AREA * aspect) ** 0.5
    return max(bw, int(round(w0 / bw)) * bw), max(bh, int(round(w0 / aspect / bh)) * bh)


def _crop(frames, aspect):
    """centre crop of [n, H, W] to aspect (w / h)"""
    H, W = frames.shape[1:]
    if W / H > aspect:
        w = max(1, int(round(H * aspect)))
        x = (W - w) // 2
        return frames[:, :, x:x + w]
    h = max(1, int(round(W / aspect)))
    y = (H - h) // 2
    return frames[:, y:y + h, :]


def _sw(a, x, b):
    """a @ x[i] @ b.T for every picture of a stack x [n, H, W] (a [h, H], b [w, W]) -> [n, h, w] float32 - as two plain 2-D matrix
    products (numpy's broadcast of a small matrix over a stack was ~10x slower, 2026-11-13; the same numbers)"""
    n, H, W = x.shape
    y = np.asarray(x, np.float32).reshape(n * H, W) @ b.T                                 # [n*H, w]
    y = y.reshape(n, H, -1).transpose(0, 2, 1).reshape(-1, H) @ a.T                       # [n*w, h]
    return np.ascontiguousarray(y.reshape(n, b.shape[0], a.shape[0]).transpose(0, 2, 1))


def _pictures(frames, vsize):
    """[n, H, W] uint8 -> [n, vh, vw] float32 (area resize)"""
    vw, vh = vsize
    return _sw(_area_op(frames.shape[1], vh), frames, _area_op(frames.shape[2], vw))


def _highpass(pics):
    h, w = pics.shape[1:]
    return pics - _sw(_gauss_op(h, SIG), pics, _gauss_op(w, SIG))


def _search_vec(pics):
    """half-size band-pass (difference of Gaussians), zero mean, unit norm  [n, D] float32"""
    H, W = pics.shape[1:]
    h, w = max(4, H // 2), max(4, W // 2)
    s = _sw(_area_op(H, h), pics, _area_op(W, w))
    x = (_sw(_gauss_op(h, 0.6), s, _gauss_op(w, 0.6)) - _sw(_gauss_op(h, 2.0), s, _gauss_op(w, 2.0))).reshape(len(pics), -1)
    x -= x.mean(1, keepdims=True)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-6)


def _unit(x):
    x = x.reshape(len(x), -1)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-6)


def _blocks(x, vsize):
    """[n, h, w] -> [n, B, bw*bh] in row-major block order"""
    bw, bh, gx, gy = _grid(vsize)
    return x.reshape(len(x), gy, bh, gx, bw).transpose(0, 1, 3, 2, 4).reshape(len(x), gy * gx, bh * bw)


def _block_norm(b):
    """(zero-mean unit-norm blocks, block rms) of [n, B, P]"""
    b = b - b.mean(2, keepdims=True)
    ss = np.einsum("nbp,nbp->nb", b, b)
    return b / (np.sqrt(ss)[..., None] + 1e-6), np.sqrt(ss / b.shape[2])


_STEPS = (STEP0 * 2.0 ** (np.arange(256) / STEP_RES)).astype(np.float32)


def _pack4(b, rms):
    """blocks [n, B, P] -> (uint8 [n, B*P/2] two 4-bit values per byte, uint8 [n, B] step code per block)"""
    step = np.maximum(rms, 0.05) / 2.0                     # +-8 steps = +-4 rms of the block
    code = np.clip(np.rint(STEP_RES * np.log2(step / STEP0)), 0, 255).astype(np.uint8)
    q = (np.clip(np.rint(b / _STEPS[code][:, :, None]), -8, 7) + 8).astype(np.uint8).reshape(len(b), -1)
    return q[:, 0::2] | (q[:, 1::2] << 4), code


def _unpack4(packed, code, nblocks):
    q = np.empty((len(packed), packed.shape[1] * 2), np.float32)
    q[:, 0::2] = packed & 15
    q[:, 1::2] = packed >> 4
    return (q.reshape(len(packed), nblocks, -1) - 8.0) * _STEPS[code][:, :, None]


def _pack_vec(v):
    """unit search vectors [n, D] -> (uint8 [n, D/2] 4-bit values, float16 [n] scale): (q - 8) * scale has unit norm"""
    s = np.maximum(np.abs(v).max(1), 1e-6) / 7.0
    q = np.clip(np.rint(v / s[:, None]), -8, 7)
    norm = np.linalg.norm(q, axis=1)
    q = (q + 8).astype(np.uint8)
    scale = np.where(norm > 0, 1.0 / np.maximum(norm, 1.0), 0.0)      # a flat picture's vector stays zero
    return q[:, 0::2] | (q[:, 1::2] << 4), scale.astype(np.float16)


def _unpack_vec(packed, scale):
    q = np.empty((len(packed), packed.shape[1] * 2), np.float32)
    q[:, 0::2] = packed & 15
    q[:, 1::2] = packed >> 4
    return (q - 8.0) * scale.astype(np.float32)[:, None]


_VEC_CACHE = {}               # id(view["vec"]) -> (a weak reference to that array, [float32 chunks of its unpacked vectors]) - the
VEC_CACHE_MB = 400            # last few views only (a 60-min reference's two views take ~185 MB; one check searches each view up to
#                               ~8 times); an entry goes with its index (weakref.finalize): never kept alive in the studio server
_VEC_LOCK = threading.RLock() # (the studio server can run two exports at once, and a finalizer may fire from the garbage collector
#                               in any thread: an unguarded dict changing size while the size cap sums it raised RuntimeError ->
#                               the file came back "unreadable" and was left out for nothing. Re-entrant: the collector can run a
#                               finalizer inside the locked block of the same thread)


def _vec_drop(key):
    with _VEC_LOCK:
        _VEC_CACHE.pop(key, None)


def _vec_chunks(view):
    """the stored search vectors of a view unpacked, SEARCH_CHUNK at a time ([(first entry, float32 [c, D])]) - unpacked once and
    kept for the next searches of the same view (the plain, mirrored, border and region passes of every package file; unpacking
    the 4-bit codes took ~1.1 s of a 5 s check against a 60-min reference, 2026-11-13). The chunks are read-only for the caller
    (a search multiplies them, never writes them) - the same arrays serve every pass and thread"""
    arr = view["vec"]
    key = id(arr)
    with _VEC_LOCK:
        hit = _VEC_CACHE.pop(key, None)                # (taken out and put back last: the cap drops the least recently used)
        if hit is not None and hit[0]() is arr:
            _VEC_CACHE[key] = hit
    if hit is None or hit[0]() is not arr:
        m = len(view["t0"])                            # (unpacked outside the lock: two threads may both unpack - same numbers)
        chunks = [_unpack_vec(arr[a:a + SEARCH_CHUNK], view["vscale"][a:a + SEARCH_CHUNK]) for a in range(0, m, SEARCH_CHUNK)]
        for c in chunks:
            c.flags.writeable = False                  # (shared by every later search: a write would corrupt them all)
        hit = (weakref.ref(arr), chunks)
        with _VEC_LOCK:
            _VEC_CACHE.pop(key, None)
            _VEC_CACHE[key] = hit
            weakref.finalize(arr, _vec_drop, key)
            while len(_VEC_CACHE) > 1 and sum(c.nbytes for _, cs in _VEC_CACHE.values() for c in cs) > VEC_CACHE_MB * 2 ** 20:
                _VEC_CACHE.pop(next(iter(_VEC_CACHE)))
    for n, c in enumerate(hit[1]):
        yield n * SEARCH_CHUNK, c


def _search(qvec, vshape, view, k):
    """top-k stored entries per query vector by correlation of the search vectors: k from the whole picture and k from
    its top TOP_REGION (a caption, a lower third or a subtitle bar over the bottom must not hide the true entry);
    [n, 2k] (an entry may come twice), scored SEARCH_CHUNK entries at a time"""
    m = len(view["t0"])
    k = min(k, m)
    h, w = vshape
    top = np.zeros((h, w), bool)
    top[: max(1, int(round(h * TOP_REGION)))] = True
    top = top.ravel()
    qt = qvec * top
    qt /= np.linalg.norm(qt, axis=1, keepdims=True) + 1e-6
    best = []
    for q, mask in ((qvec, None), (qt, top)):
        bs = np.full((len(qvec), 0), -np.inf, np.float32)
        bi = np.zeros((len(qvec), 0), np.int64)
        for a, V in _vec_chunks(view):
            S = q @ V.T
            if mask is not None:                       # (q is zero outside the mask: q . (V * mask) / |V * mask|)
                S /= np.sqrt((V * V) @ mask.astype(np.float32))[None, :] + 1e-6
            kk = min(k, S.shape[1])
            c = np.argpartition(-S, kk - 1, axis=1)[:, :kk]
            bs = np.concatenate([bs, np.take_along_axis(S, c, 1)], 1)
            bi = np.concatenate([bi, c + a], 1)
            if bs.shape[1] > k:
                keep = np.argpartition(-bs, k - 1, axis=1)[:, :k]
                bs, bi = np.take_along_axis(bs, keep, 1), np.take_along_axis(bi, keep, 1)
        best.append(bi)
    return np.concatenate(best, 1)


def _two_d(pics, vsize):
    """[n, B] bool: blocks with 2-D structure (smaller structure-tensor eigenvalue >= L2_MIN)"""
    n = len(pics)
    t = np.empty((n, 3) + pics.shape[1:], np.float32)
    for i, p in enumerate(pics):
        gx = cv2.Sobel(p, cv2.CV_32F, 1, 0, ksize=3) / 8.0
        gy = cv2.Sobel(p, cv2.CV_32F, 0, 1, ksize=3) / 8.0
        t[i, 0], t[i, 1], t[i, 2] = gx * gx, gy * gy, gx * gy
    bl = _blocks(t.reshape((n * 3,) + pics.shape[1:]), vsize).mean(2).reshape(n, 3, -1)
    jxx, jyy, jxy = bl[:, 0], bl[:, 1], bl[:, 2]
    return (jxx + jyy) / 2 - np.sqrt(((jxx - jyy) / 2) ** 2 + jxy ** 2) >= L2_MIN


# ------------------------------------------------------------------ index
class _ViewBuilder:
    """one view (aspect) of a reference while it is decoded; a stored entry is a run of frames that look alike"""

    def __init__(self, name, aspect, stride, fps):
        self.name, self.aspect, self.stride, self.fps = name, aspect, stride, fps
        self.vsize = _view_size(aspect)
        self.hp, self.step, self.vec = [], [], []      # per chunk arrays of stored entries
        self.t0, self.t1 = [], []                      # per entry: first and last frame time of its run
        self.last = None                               # (unit blocks, textured mask, sparse) of the last stored entry
        self.seen = 0
        self.fsize = None                              # fine picture size ((0, 0): the decoded crop is too small)
        self.fhp, self.fstep, self.fidx = [], [], []   # fine data of the sparse entries; per entry its row or -1
        self.n_fine = 0
        self.chg, self.cut = [], []                    # per entry: [B] bool, the blocks changed since the previous entry (all
        #                                                False after a cut) / True when a cut (or the start) comes before it

    def add(self, frames, times):
        keep = np.flatnonzero((self.seen + np.arange(len(frames))) % self.stride == 0)
        self.seen += len(frames)
        if not len(keep):
            return
        frames, times = frames[keep], times[keep]
        crop = _crop(frames, self.aspect)
        if self.fsize is None:
            self.fsize = _fine_size(self.vsize, crop.shape[2], crop.shape[1])
        pics = _pictures(crop, self.vsize)
        b = _blocks(_highpass(pics), self.vsize)
        nb, rms = _block_norm(b)
        tex = rms >= E_TEX
        sparse = tex.sum(1) <= SPARSE_NT
        sel = []
        for i in range(len(b)):
            ch, cut = np.zeros(nb.shape[1], bool), True
            if self.last is not None:
                lb, ltex, lsparse = self.last
                thr = DEDUP_SPARSE if (sparse[i] or lsparse) else DEDUP_NCC
                nc = np.einsum("bp,bp->b", nb[i], lb)
                same = (nc >= thr) | ~(tex[i] | ltex)
                if same.all():
                    self.t1[-1] = float(times[i])      # the same picture: the stored run gets longer
                    continue
                # which blocks moved between the last stored entry and this one (the same comparison the run test just made -
                # free): blocks textured in either that changed are the moving part of the picture; a change of nearly every
                # block is a cut (or a whip pan) and says nothing - finish() gathers them over DYN_WIN (m_ship-2.0: DYN_* above)
                tu = tex[i] | ltex
                c = (nc < DYN_NCC) & tu
                if c.sum() < CUT_SHARE * max(1, tu.sum()):
                    ch, cut = c, False
            self.chg.append(ch)
            self.cut.append(cut)
            sel.append(i)
            self.t0.append(float(times[i]))
            self.t1.append(float(times[i]))
            self.last = (nb[i].copy(), tex[i].copy(), bool(sparse[i]))
        if sel:
            hp4, step = _pack4(b[sel], rms[sel])
            self.hp.append(hp4)
            self.step.append(step)
            self.vec.append(_pack_vec(_search_vec(pics[sel])))
            fidx = np.full(len(sel), -1, np.int32)
            sp = [j for j, i in enumerate(sel) if sparse[i]]
            if sp and self.fsize[0]:
                fb = _blocks(_highpass(_pictures(crop[[sel[j] for j in sp]], self.fsize)), self.fsize)
                hp4f, stepf = _pack4(fb, _block_norm(fb)[1])
                self.fhp.append(hp4f)
                self.fstep.append(stepf)
                fidx[sp] = self.n_fine + np.arange(len(sp))
                self.n_fine += len(sp)
            self.fidx.append(fidx)

    def finish(self):
        bw, bh, gx, gy = _grid(self.vsize)
        vw, vh = self.vsize
        fs = self.fsize or (0, 0)
        fnb = (fs[0] // bw) * (fs[1] // bh) if fs[0] else 0
        dvec = max(4, vw // 2) * max(4, vh // 2)
        vscale = [v[1] for v in self.vec]
        self.vec = [v[0] for v in self.vec]
        return {"name": self.name, "aspect": float(self.aspect), "vsize": (int(vw), int(vh)), "nblocks": gx * gy,
                "hp": _join(self.hp, (gx * gy * bw * bh // 2,), np.uint8),
                "step": _join(self.step, (gx * gy,), np.uint8),
                "vec": _join(self.vec, (dvec // 2,), np.uint8), "vscale": _join(vscale, (), np.float16),
                "t0": np.asarray(self.t0, np.float32),
                "t1": np.asarray(self.t1, np.float32) + np.float32((self.stride - 1) / self.fps),
                "fsize": (int(fs[0]), int(fs[1])), "fidx": _join(self.fidx, (), np.int32),
                "fhp": _join(self.fhp, (fnb * bw * bh // 2,), np.uint8), "fstep": _join(self.fstep, (fnb,), np.uint8),
                "dyn": self._dyn(gx * gy)}

    def _dyn(self, nb):
        """[m, ceil(nb / 8)] packed bits: per stored entry the blocks that change anywhere within DYN_WIN seconds of it in its own
        shot (no cut in between) - the moving part of the picture (footage on a screen, under a lower third). One neighbour is too
        little: footage under a CRT template changed only 11 of its blocks from one entry to the next, a second gives all of them"""
        m = len(self.chg)
        if not m:
            return np.zeros((0, (nb + 7) // 8), np.uint8)
        chg = np.asarray(self.chg, bool).reshape(m, nb)
        t0 = np.asarray(self.t0, np.float64)
        t1 = np.asarray(self.t1, np.float64) + (self.stride - 1) / self.fps
        shot = np.cumsum(np.asarray(self.cut, bool)) - 1             # shot number of each entry
        first = np.searchsorted(shot, shot, "left")                  # its shot's first / last entry
        last = np.searchsorted(shot, shot, "right") - 1
        # transition k = the change from entry k-1 to entry k (chg[k], all False at a cut). Entry j takes the transitions of its own
        # shot within [t0[j] - DYN_WIN, t1[j] + DYN_WIN] (its own change in and out included): k in [lo, hi]
        lo = np.maximum(np.searchsorted(t0, t0 - DYN_WIN, "left"), first)
        hi = np.minimum(np.searchsorted(t0, t1 + DYN_WIN, "right") - 1, last)
        csum = np.concatenate([np.zeros((1, nb), np.int32), np.cumsum(chg, 0, dtype=np.int32)])
        dyn = (csum[np.maximum(hi, lo) + 1] - csum[lo]) > 0
        return np.packbits(dyn, axis=1)


def _fine_size(vsize, cw, ch):
    """FINE_X x the verification size when the decoded crop (cw x ch) has (nearly) that much detail, else (0, 0)"""
    fw, fh = FINE_X * vsize[0], FINE_X * vsize[1]
    return (fw, fh) if cw >= 0.85 * fw and ch >= 0.85 * fh else (0, 0)


def _join(parts, row_shape, dtype):
    """concatenate per-chunk arrays, freeing each chunk as it is copied (peak = result + one chunk)"""
    out = np.empty((sum(len(p) for p in parts),) + row_shape, dtype)
    i = 0
    while parts:
        p = parts.pop(0)
        out[i:i + len(p)] = p
        i += len(p)
    return out


def index(ref_path):
    """the index (a dict) of one studied video, or None when it cannot be read at all (never raises).
    Check idx["complete"] / idx["coverage"] / idx["problem"]: a video read only in part must be named to the user."""
    try:
        return _index(ref_path)
    except Exception as e:  # noqa: BLE001 - an index failure must never take the caller down
        log.warning("refmatch index(%s) failed: %s: %s", ref_path, type(e).__name__, e)
        return None


class _Grab(logging.Handler):
    """collects this thread's refmatch warnings while index() runs (index_why: the reason a video could not be read)"""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.me, self.msgs = threading.get_ident(), []

    def emit(self, record):
        if record.thread == self.me:
            try:
                self.msgs.append(record.getMessage())
            except Exception:  # noqa: BLE001
                pass


def index_why(ref_path):
    """(index(ref_path), "") - or (None, why it could not be read: the reason index() logged, e.g. "ffprobe not found",
    "no video stream (Invalid data found when processing input)"). For an index read only in part, idx["problem"] says why."""
    g = _Grab()
    log.addHandler(g)
    try:
        idx = index(ref_path)
    finally:
        log.removeHandler(g)
    if idx is not None:
        return idx, ""
    head = f"refmatch index({ref_path})"
    for m in reversed(g.msgs):
        if m.startswith(head):
            m = m[len(head):].lstrip(": ")
            for p in ("unreadable reference: ", "failed: "):
                if m.startswith(p):
                    m = m[len(p):] if p != "failed: " else f"the frame check failed on it ({m[len(p):]})"
            return None, m[:300] or "it could not be read"
    return None, "it could not be read"


def _index(ref_path):
    info, why = _probe(ref_path)
    if info is None:
        log.warning("refmatch index(%s): unreadable reference: %s", ref_path, why)
        return None
    asp = info["aspect"]
    fps_out = min(_sample_fps(info), FPS_CAP)          # (a VFR studied video: its finest rate, not its average - _sample_fps)
    native = next((n for n, a in ASPECTS.items() if abs(np.log(asp / a)) < ASPECT_TOL), None)
    builders = [] if native else [_ViewBuilder("nat", asp, 1, fps_out)]
    n_views = len(builders) + len(ASPECTS)
    dur_min = (info["dur"] or (info["frames"] / fps_out if info["frames"] else 0.0)) / 60.0
    long_ref = dur_min <= 0 or n_views * dur_min > STRIDE1_VIEW_MIN      # unknown length counts as long
    for name, a in ASPECTS.items():
        stride = LANDSCAPE_916_STRIDE if (name == "916" and asp >= 1.0 and long_ref) else 1
        builders.append(_ViewBuilder(name, asp if name == native else a, stride, fps_out))
    k = [0]

    def feed(ch):
        times = (k[0] + np.arange(len(ch))) / fps_out
        k[0] += len(ch)
        for b in builders:
            b.add(ch, times)

    status = _decode(ref_path, info, fps_out, feed)
    if k[0] == 0:
        log.warning("refmatch index(%s): no frame decoded: %s", ref_path, _decode_problem(status, 0) or "empty")
        return None
    expected = info["dur"] * fps_out if info["dur"] > 0 else 0.0
    problem = _decode_problem(status, expected)
    if problem:
        log.warning("refmatch index(%s): incomplete reference: %s", ref_path, problem)
    return {"version": METHOD_VERSION, "aspect": float(asp), "native": native or "nat", "fps": float(fps_out),
            "frames": int(k[0]), "duration": float(info["dur"]),
            "coverage": round(min(1.0, k[0] / expected), 4) if expected > 0 else 1.0,
            "complete": problem is None, "problem": problem or "",
            "views": [b.finish() for b in builders]}


# ------------------------------------------------------------------ cache (no pickle)
_VIEW_ARRAYS = {"hp": np.uint8, "step": np.uint8, "vec": np.uint8, "vscale": np.float16, "t0": np.float32,
                "t1": np.float32, "fidx": np.int32, "fhp": np.uint8, "fstep": np.uint8, "dyn": np.uint8}
_TOP_KEYS = {"aspect": float, "native": str, "fps": float, "frames": int, "duration": float, "coverage": float,
             "complete": bool, "problem": str}


def to_arrays(idx):
    """an index -> {name: numpy array | int | float | str}, for numpy.savez(path, **d) with allow_pickle=False"""
    d = {"version": METHOD_VERSION, "n_views": len(idx["views"])}
    for k, kind in _TOP_KEYS.items():
        d[k] = kind(idx[k]) if kind is not bool else int(bool(idx[k]))
    for i, v in enumerate(idx["views"]):
        d[f"v{i}_name"] = str(v["name"])
        d[f"v{i}_aspect"] = float(v["aspect"])
        d[f"v{i}_vw"], d[f"v{i}_vh"] = int(v["vsize"][0]), int(v["vsize"][1])
        d[f"v{i}_nblocks"] = int(v["nblocks"])
        d[f"v{i}_fw"], d[f"v{i}_fh"] = int(v["fsize"][0]), int(v["fsize"][1])
        for k, dt in _VIEW_ARRAYS.items():
            d[f"v{i}_{k}"] = np.ascontiguousarray(v[k], dtype=dt)
    return d


def from_arrays(d):
    """inverse of to_arrays (d: that dict or the numpy.load(..., allow_pickle=False) of its .npz); None when d is not
    a valid index of this METHOD_VERSION (then index the reference again)"""
    try:
        def scalar(x):
            return x.item() if isinstance(x, np.ndarray) else x
        if str(scalar(d["version"])) != METHOD_VERSION:
            return None
        idx = {"version": METHOD_VERSION}
        for k, kind in _TOP_KEYS.items():
            idx[k] = kind(scalar(d[k]))
        views = []
        for i in range(int(scalar(d["n_views"]))):
            vw, vh = int(scalar(d[f"v{i}_vw"])), int(scalar(d[f"v{i}_vh"]))
            v = {"name": str(scalar(d[f"v{i}_name"])), "aspect": float(scalar(d[f"v{i}_aspect"])), "vsize": (vw, vh),
                 "nblocks": int(scalar(d[f"v{i}_nblocks"])),
                 "fsize": (int(scalar(d[f"v{i}_fw"])), int(scalar(d[f"v{i}_fh"])))}
            for k, dt in _VIEW_ARRAYS.items():
                a = np.asarray(d[f"v{i}_{k}"])
                if a.dtype != dt:
                    return None
                v[k] = np.array(a, copy=True)
            bw, bh, gx, gy = _grid((vw, vh))
            m = len(v["t0"])
            fw, fh = v["fsize"]
            fnb = (fw // bw) * (fh // bh) if fw else 0
            nf = len(v["fhp"])
            if (v["nblocks"] != gx * gy or v["hp"].shape != (m, gx * gy * bw * bh // 2) or v["step"].shape != (m, gx * gy)
                    or v["vec"].shape != (m, max(4, vw // 2) * max(4, vh // 2) // 2) or v["vscale"].shape != (m,)
                    or v["t1"].shape != (m,)
                    or v["fidx"].shape != (m,) or v["fhp"].shape != (nf, fnb * bw * bh // 2)
                    or v["dyn"].shape != (m, (gx * gy + 7) // 8)
                    or v["fstep"].shape != (nf, fnb) or (m and (v["fidx"].max() >= nf or v["fidx"].min() < -1))):
                return None
            views.append(v)
        idx["views"] = views
        return idx
    except (KeyError, TypeError, ValueError, AttributeError, OSError):
        return None


CACHE_STALE_TMP = 3600.0      # seconds: a temp file this old in the cache folder is a write that never finished


def _key_path(path, base=None):
    """the path a cache key names: inside base (the style folder) its path there ("style:refs/v1_w1.mp4" - a moved or renamed
    style keeps its entries, 2026-11-12 review), else the normalised absolute path"""
    p = os.path.normcase(os.path.abspath(path))
    if base:
        try:
            r = os.path.relpath(p, os.path.normcase(os.path.abspath(base)))
        except ValueError:                                  # (another drive)
            r = ""
        if r and r != "." and not r.startswith(".."):
            return "style:" + r.replace("\\", "/")
    return p


def _cache_key(path, base=None):
    """(path id, entry id, key) of a studied video: key = its path (_key_path) + size + modification time (ns) +
    METHOD_VERSION; every entry of one path starts with its path id (the older ones go when a new one is written)"""
    st = os.stat(path)
    p = _key_path(path, base)
    key = f"{p}|{st.st_size}|{st.st_mtime_ns}|{METHOD_VERSION}"

    def h(s):
        return hashlib.sha1(s.encode("utf-8", "surrogatepass")).hexdigest()[:16]
    return h(p), h(key), key


def _cache_file(cache_dir, pid, eid):
    return os.path.join(cache_dir, f"{pid}-{eid}.npz")


def is_cached(path, cache_dir, base=None):
    """True when cache_dir holds an index of this very file (same path, size, modification time, METHOD_VERSION) - its
    content is not read here (cached_index reads it, and indexes the video again when the entry is damaged)"""
    try:
        pid, eid, _ = _cache_key(path, base)
        return os.path.isfile(_cache_file(cache_dir, pid, eid))
    except (OSError, ValueError):
        return False


def cached_index(path, cache_dir, base=None):
    """index(path), kept in cache_dir (never raises): read from there when this very file was indexed before by this
    METHOD_VERSION, else indexed and written there - atomically (a temp file + os.replace: two exports at once never leave a
    half-written entry), the older entries of the same path deleted. A damaged entry is ignored and rebuilt. Only a complete
    index is kept (a video read only in part is read again next time). None when the video cannot be read."""
    return cached_index_why(path, cache_dir, base)[0]


def cached_index_why(path, cache_dir, base=None):
    """(cached_index(path, cache_dir, base), why it could not be read or "", True when it came from the cache)"""
    try:
        pid, eid, key = _cache_key(path, base)
    except (OSError, ValueError):
        idx, why = index_why(path)                          # (no such file: index() logs why and answers None)
        return idx, why, False
    f = _cache_file(cache_dir, pid, eid)
    idx = _cache_read(f, key)
    if idx is not None:
        return idx, "", True
    idx, why = index_why(path)
    if idx is not None and idx.get("complete"):
        try:
            same = _cache_key(path, base)[2] == key         # the file did not change while it was read
        except (OSError, ValueError):
            same = False
        if same:
            _cache_write(cache_dir, f, pid, key, idx)
    return idx, why, False


def prune_cache(cache_dir, paths, base=None):
    """deletes the entries of cache_dir that none of these studied videos maps to (a window deleted from refs/, a style's old
    absolute-path entries) and temp files of writes that never finished; returns how many went (never raises). Call it only
    with every studied video of the style - an empty list empties the cache."""
    keep = set()
    for p in paths:
        try:
            keep.add(_cache_key(p, base)[0])
        except (OSError, ValueError):
            pass
    try:
        names = os.listdir(cache_dir)
    except OSError:
        return 0
    n, now = 0, time.time()
    for name in names:
        fp = os.path.join(cache_dir, name)
        try:
            if (name.endswith(".npz") and name.split("-", 1)[0] not in keep) or \
                    (name.endswith(".tmp") and now - os.path.getmtime(fp) > CACHE_STALE_TMP):
                os.remove(fp)
                n += 1
        except OSError:                                     # (in use by another export, or already gone)
            pass
    return n


def _cache_read(f, key):
    """the index kept in f, or None (no such entry, another file's, damaged)"""
    if not os.path.isfile(f):
        return None
    try:
        with np.load(f, allow_pickle=False) as z:
            if "cache_key" not in z.files or str(np.asarray(z["cache_key"]).item()) != key:
                return None
            idx = from_arrays(z)
    except Exception as e:  # noqa: BLE001 - cut short, not a zip, a broken array: the video is indexed again
        idx, why = None, f"{type(e).__name__}: {str(e)[:80]}"
    else:
        why = "not an index of this version"
    if idx is None:
        log.warning("refmatch cache: %s is damaged (%s) - indexing the video again", os.path.basename(f), why)
    return idx


def _cache_write(cache_dir, f, pid, key, idx):
    """writes idx to f through a temp file in the same folder + os.replace, then deletes the older entries of that path and
    temp files of writes that never finished; a failure only costs the time saved (logged, never raised)"""
    tmp = None
    try:
        os.makedirs(cache_dir, exist_ok=True)
        d = to_arrays(idx)
        d["cache_key"] = key
        fd, tmp = tempfile.mkstemp(prefix=pid + "-", suffix=".tmp", dir=cache_dir)
        with os.fdopen(fd, "wb") as fh:
            np.savez(fh, **d)
        os.replace(tmp, f)
        tmp = None
    except Exception as e:  # noqa: BLE001 - the cache only saves time: a failed write never fails the check
        log.warning("refmatch cache: could not keep the index in %s (%s: %s)", cache_dir, type(e).__name__, e)
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
    keep, now = os.path.basename(f), time.time()
    try:
        names = os.listdir(cache_dir)
    except OSError:
        return
    for n in names:
        p = os.path.join(cache_dir, n)
        try:
            if (n.startswith(pid + "-") and n.endswith(".npz") and n != keep and os.path.isfile(f)) or \
                    (n.endswith(".tmp") and now - os.path.getmtime(p) > CACHE_STALE_TMP):
                os.remove(p)
        except OSError:                                     # (in use by another export, or already gone)
            pass


def media_seconds(path):
    """the length of a video in seconds, 0.0 when unknown or unreadable (the export's time estimate)"""
    try:
        info, _ = _probe(path)
        return float(info["dur"]) if info else 0.0
    except Exception:  # noqa: BLE001
        return 0.0


# ------------------------------------------------------------------ match
def _query_features(frames, aspect, vsize):
    crop = _crop(frames, aspect)
    pics = _pictures(crop, vsize)
    hp = _highpass(pics)
    qb, rms = _block_norm(_blocks(hp, vsize))
    u = _unit(hp)
    return {"qb": qb, "rms": rms, "two_d": _two_d(pics, vsize), "qq": u @ u.T, "vec": _search_vec(pics),
            "vshape": (max(4, vsize[1] // 2), max(4, vsize[0] // 2)),
            "crop": crop, "fine": {}}


def _fine_factor(F, view, qi, rj, ncc, rq, rr):
    """[len(qi)] <= 1: how well sparse pairs (query frame qi, stored entry rj) pass the fine check - the share of the
    blocks textured in either picture that match at FINE_NCC, over FINE_BF, at FINE_X x the size (or, without fine
    data for that entry, on the coarse blocks: ncc / rq / rr are the coarse block NCC and rms of the pairs)"""
    tu = (rq >= E_TEX) | (rr >= E_TEX)
    good = (ncc >= FINE_NCC) & (rq >= E_REF) & (rr >= E_REF) & tu
    share = good.sum(1) / np.maximum(tu.sum(1), 1)              # coarse fallback
    fs = tuple(view.get("fsize") or (0, 0))
    rows = view["fidx"][rj] if fs[0] else np.full(len(rj), -1)
    if (rows >= 0).any():
        cache = F["fine"].setdefault(fs, {})
        need = [int(q) for q in np.unique(qi[rows >= 0]) if int(q) not in cache]
        if need:
            nbq, rmq = _block_norm(_blocks(_highpass(_pictures(F["crop"][need], fs)), fs))
            for j, q in enumerate(need):
                cache[q] = (nbq[j], rmq[j])
        has = np.flatnonzero(rows >= 0)
        rb, rmr = _block_norm(_unpack4(view["fhp"][rows[has]], view["fstep"][rows[has]], view["fstep"].shape[1]))
        for k, p in enumerate(has):
            nbq, rmq = cache[int(qi[p])]
            nc = np.einsum("bx,bx->b", nbq, rb[k])
            tuf = (rmq >= E_TEX) | (rmr[k] >= E_TEX)
            gf = (nc >= FINE_NCC) & (rmq >= E_REF) & (rmr[k] >= E_REF) & tuf
            share[p] = gf.sum() / max(1, tuf.sum())
    return np.minimum(1.0, share / FINE_BF)


def _evaluate(F, times, view):
    """evidence that the query frames F (at `times`) come from this reference view"""
    m = len(view["t0"])
    if not m:
        return None
    # search: K best stored entries per query frame
    k = min(K_CAND_PIC if len(F["vec"]) == 1 else K_CAND, m)
    cand = _search(F["vec"], F["vshape"], view, k)
    qi = np.repeat(np.arange(len(F["vec"])), cand.shape[1])
    rj = cand.ravel()
    # verify every candidate block by block (VERIFY_CHUNK pairs at a time: bounded memory for long queries)
    ncc = np.empty((len(rj), view["nblocks"]), np.float32)
    rr = np.empty((len(rj), view["nblocks"]), np.float32)
    for a in range(0, len(rj), VERIFY_CHUNK):
        uj, inv = np.unique(rj[a:a + VERIFY_CHUNK], return_inverse=True)
        rb, rrms = _block_norm(_unpack4(view["hp"][uj], view["step"][uj], view["nblocks"]))
        ncc[a:a + VERIFY_CHUNK] = np.einsum("pbx,pbx->pb", F["qb"][qi[a:a + VERIFY_CHUNK]], rb[inv])
        rr[a:a + VERIFY_CHUNK] = rrms[inv]
    rq = F["rms"][qi]
    tq = rq >= E_TEX
    tu = tq | (rr >= E_TEX)                            # blocks textured in either picture
    matched = (ncc >= B_NCC) & (rq >= E_REF) & (rr >= E_REF)
    M2d = (matched & tq & F["two_d"][qi]).sum(1)
    nt = tq.sum(1)
    bf_q = (matched & tq).sum(1) / np.maximum(nt, 1)   # share of the query's textured blocks that match
    Mu = (matched & tu).sum(1)
    bf_u = Mu / np.maximum(tu.sum(1), 1)               # ... of the blocks textured in either picture
    # picture rule: one frame - nearly every textured block matches, or very many 2-D blocks match (overlays)
    rich = (ncc >= RICH_NCC) & (rq >= E_REF) & (rr >= E_REF) & tq
    e_rich = np.minimum(rich.sum(1) / np.maximum(nt, 1) / RICH_BF, (rich & F["two_d"][qi]).sum(1) / RICH_M2D)
    e_pic = np.maximum(np.where(nt >= STILL_NT, np.minimum(bf_u / STILL_BF, M2d / STILL_M2D), 0.0), e_rich)
    nu = tu.sum(1)
    chk = np.flatnonzero((e_pic >= 1.0) & (nu <= SPARSE_Q))         # sparse frames: look closer before a hit
    if len(chk):
        fine = _fine_factor(F, view, qi[chk], rj[chk], ncc[chk], rq[chk], rr[chk])
        e_pic[chk] = np.where(fine >= 1.0, e_pic[chk], fine)     # a gate: failing it caps the evidence below 1
    gate = _gate(ncc, rq, rr, tu, matched, _dyn(view, rj), _grid(view["vsize"])[2:], F["two_d"][qi], _held(view, rj))   # m_ship-2.0
    e_pic = np.where(gate >= 1.0, e_pic, np.minimum(e_pic, gate))
    p = int(np.argmax(e_pic))
    out = {"e_pic": float(e_pic[p]), "pic": (int(Mu[p]), int(tu[p].sum()), int(M2d[p]), float(view["t0"][rj[p]])),
           "e_clip": 0.0, "clip": None}
    # clip rule: distinct query frames on distinct stored entries at one time offset
    strong = ((ncc >= CLIP_STRONG_NCC) & (rq >= E_REF) & (rr >= E_REF) & tq).sum(1) / np.maximum(nt, 1)
    ok = np.flatnonzero((bf_q >= CLIP_BF) & (M2d >= CLIP_M2D) & (nt >= CLIP_NT) & (strong >= CLIP_STRONG_BF) & (gate >= 1.0))
    sp = ok[nu[ok] <= SPARSE_Q]
    if len(sp):                                                     # sparse frames count only after the fine check
        bad = sp[_fine_factor(F, view, qi[sp], rj[sp], ncc[sp], rq[sp], rr[sp]) < 1.0]
        ok = np.setdiff1d(ok, bad)
    if len(np.unique(qi[ok])) >= CLIP_N:
        best, best_sel, best_off = _clip_offsets(ok, qi, rj, times, view, bf_q, F["qq"])
        if best:
            out["e_clip"] = best / CLIP_N
            out["clip"] = (best, best_off, float(np.median(bf_q[best_sel])))
    out["e"] = max(out["e_pic"], out["e_clip"])
    return out


def _clip_offsets(ok, qi, rj, times, view, bf_q, qq, same=None):
    """the clip rule's count: (most distinct query frames on distinct stored entries at ONE time offset, those pairs, the offset)
    among the passing pairs ok - query frames this alike (Q_DISTINCT) count once; same(a, b) (the region pass): may pairs a and b
    stand together (one crop for the whole clip)"""
    lo = view["t0"][rj[ok]] - times[qi[ok]] - OFF_TOL
    hi = view["t1"][rj[ok]] - times[qi[ok]] + OFF_TOL
    cover = (lo[None, :] <= lo[:, None]) & (lo[:, None] <= hi[None, :])      # [candidate offset, pair]
    best, best_sel, best_off = 0, None, 0.0
    for c in np.argsort(-cover.sum(1))[:8]:
        sel = ok[cover[c]]
        chosen, used, qs = [], set(), []
        for s in sel[np.argsort(-bf_q[sel], kind="stable")]:
            if rj[s] in used or (qs and qq[qi[s], qs].max() >= Q_DISTINCT):
                continue
            if same is not None and chosen and not same(chosen[0], s):
                continue
            chosen.append(s)
            used.add(rj[s])
            qs.append(qi[s])
        if len(chosen) > best:
            best, best_sel, best_off = len(chosen), chosen, float(lo[c] + OFF_TOL)
    return best, best_sel, best_off


def _dyn(view, rj):
    """[len(rj), B] bool: the blocks of these stored entries that move within their shot (index m_ship-2.0)"""
    return np.unpackbits(view["dyn"][rj], axis=1)[:, :view["nblocks"]].astype(bool)


def _held(view, rj):
    """[len(rj)] bool: these stored entries held still for STILL_RUN or longer (a card, a still - their "moving" blocks are only
    what changed into or out of them: _gate)"""
    return (view["t1"][rj] - view["t0"][rj]) >= STILL_RUN


def _gate(ncc, rq, rr, tu, matched, dyn, grid, two_d, held=None):
    """[P] <= 1 per pair (1.0 = passes): a hit must show the creator's FOOTAGE, not only the layout around it (m_ship-2.0).
      - the stored entry moves (DYN_MIN+ textured blocks change within DYN_WIN of it in its shot - footage on a screen, under a
        lower third, in a frame): DYN_BF of those moving blocks must match too. A member's render of the same frame / lower third
        over their OWN footage matches the still parts only;
      - it does not move (a card, a poster, a still, a locked-off template): only a COPY counts - STATIC_BF of the blocks textured
        in either picture at NCC >= STATIC_NCC, none textured in both under CONTRA_NCC, at most LOW_MAX under LOW_NCC (a member's
        card in the creator's grid with its own words matched 40 of 44 blocks at 64x36 under the old rules: the words are the
        blocks that disagree). A copy under ONE box is no copy (2026-11-13 review: the member's own title card / photo frame on the
        creator's template differs from it in exactly one box - flagged 1.40-1.70 while that exception was there).
      - held [P] (_held: the entry held still for STILL_RUN): its "moving" blocks are what changed INTO or OUT OF it - the switch
        from one card to the next on the same template, no footage (2026-11-13: the creator's title card right after their grid
        card had 32 "moving" blocks, the graph paper among them, and the member's own title card on that paper passed the moving
        rule, 1.70). On such an entry the moving rule counts only with no block that disagrees outright (the copy rule's CONTRA /
        LOW tests: the member's own words / photo disagree; a zoomed or re-encoded copy of the still does not), else the copy rule
        decides. (Read at match time: the index keeps its format.)
    grid, two_d: unused since then (kept: the callers pass them)"""
    dt = dyn & tu
    nd = dt.sum(1)
    f_mov = (matched & dt).sum(1) / np.maximum(nd, 1) / DYN_BF
    ok_r = (rq >= E_REF) & (rr >= E_REF)
    good = ((ncc >= STATIC_NCC) & ok_r & tu).sum(1) / np.maximum(tu.sum(1), 1)
    both = (rq >= E_TEX) & (rr >= E_TEX)
    agree = (((ncc < CONTRA_NCC) & both).sum(1) == 0) & (((ncc < LOW_NCC) & both).sum(1) <= LOW_MAX)
    copy = (good >= STATIC_BF) & agree
    # (no "copy under ONE box" exception any more, 2026-11-13 review: the member's OWN one-box card rebuilt on the creator's
    #  template - a title / chapter card with their own words in the creator's box, a photo frame with their own photo - disagrees
    #  in exactly one rectangle too, and was flagged 1.40-1.70 (with it the member's whole preview that showed it for 2.5 s). Cost
    #  on refbench2: dev 1 found file fewer (a title box over a still), holdout 0, flagged 0 - a still under a box is a Limit)
    f_sta = np.where(copy, 1.0, np.minimum(good / STATIC_BF, 0.99))
    if held is not None:
        f_mov = np.where(held & ~agree, f_sta, f_mov)
    return np.minimum(1.0, np.where(nd >= DYN_MIN, f_mov, f_sta))


def _usable(ix):
    """True for an index of this version, False for None (skipped), else the reason it is invalid"""
    if ix is None:
        return False
    if not isinstance(ix, dict) or not isinstance(ix.get("views"), list):
        return "not an index"
    if ix.get("version") != METHOD_VERSION:
        return f"made by {ix.get('version')!r}, not {METHOD_VERSION!r}"
    return True


def match(query_path, indexes):
    """{"hit": bool, "why": "hit" | "clean" | "flat" | "unreadable", "ref": int | None, "score": float, "detail": str} -
    never raises. why "unreadable" (hit False, detail "unreadable: ...") = the file could NOT be checked: never clean."""
    try:
        return _match(query_path, indexes)
    except Exception as e:  # noqa: BLE001 - a failed check must come back as "unreadable", never as clean
        return _unreadable(f"internal error ({type(e).__name__}: {str(e)[:120]})")


def _match(query_path, indexes):
    indexes = list(indexes or [])
    for k, ix in enumerate(indexes):
        u = _usable(ix)
        if u is not True and u is not False:
            return _unreadable(f"reference index #{k} is invalid ({u})")
    live = [k for k, ix in enumerate(indexes) if ix is not None]
    if not live:
        return _unreadable("no usable reference index")
    skipped = len(indexes) - len(live)
    tail = f" ({skipped} reference index(es) missing)" if skipped else ""
    info, why = _probe_query(query_path)                    # (Build A: every stream, the content's kind, as a browser shows it)
    if info is None:
        return _unreadable(why)
    if info.get("kind") == "clip" and (info.get("dur") or 0.0) > Q_MAX_FRAMES / Q_SEARCH_FPS:
        # (2026-11-13 review: a 20-min reel of other footage with a 1.5 s exact cut of the studied video in it came back clean - a
        #  clip this long is decoded under Q_SEARCH_FPS frames a second, so a short cut falls between the samples: never "clean")
        return _unreadable(f"a clip of {info['dur']:.0f} s - one longer than {Q_MAX_FRAMES / Q_SEARCH_FPS:.0f} s is not checked frame "
                           f"by frame (cut it into shorter clips)")
    if info.get("kind") == "pages":                         # a multi-page TIFF: each page is a picture of its own
        pages, why = _pages(query_path, info)
        if pages is None:
            return _unreadable(why)
        first = None
        for n, (fr, extra) in enumerate(pages, 1):
            res = _decide_views(fr, np.zeros(1), extra, indexes, live)
            if not res["hit"]:                              # (a page that is a sheet: its cells at the page's own size)
                g = _page_big(query_path, n - 1)
                rt = _decide_tiles(g, indexes, live) if g is not None else None
                res = rt if rt is not None and rt["hit"] else res
            if res["hit"]:
                res["detail"] = f"page {n} of {len(pages)}: {res['detail']}{tail}"
                return res
            first = first or res
        first["detail"] += tail
        return first
    # (m_ship-1.0 answered "clean" here, without decoding, when no reference view had the file's aspect - a 16:9 clip in a 9:16
    #  frame, a 4:3 crop, a 1:1 square cut from the creator's frame shipped unchecked. Round 2 decodes every file: its picture
    #  inside a border, a crop or zoom of a reference view, can have any aspect)
    q, why = _load_query(query_path, info)
    if q is None:
        return _unreadable(why)
    frames, times, problem, extra = q
    res = _decide_views(frames, times, extra, indexes, live)
    if not res["hit"] and info.get("kind") == "picture":   # a SHEET (sprites, a film strip, a contact sheet, a grid) or a small
        g = _picture_big(query_path, info)                  # picture on a plain card: its cells at the picture's own size
        rt = _decide_tiles(g, indexes, live) if g is not None else None
        res = rt if rt is not None and rt["hit"] else res
    problem = problem or next((e[3] for e in extra if e[3]), None)    # (a view that could not be decoded whole: never clean)
    if problem and not res["hit"]:
        return _unreadable(f"{problem}; the decoded part does not match")
    res["detail"] += tail
    return res


def _decide_views(frames, times, extra, indexes, live):
    """_decide on the file as shown; when that is no hit, on each other view of the same picture / clip (as stored before its EXIF
    orientation, its colours under the transparency, a clip composited through its transparency - each with its own times: a
    clip's are its frames', a picture's 0) - the first hit wins, named; else the answer as shown, unchanged"""
    res = _decide(frames, times, indexes, live)
    if res["hit"]:
        return res
    for what, fr, tm, _ in extra:
        if not len(fr):                                 # (that view could not be decoded: its problem says so - _match)
            continue
        r2 = _decide(fr, tm, indexes, live)
        if r2["hit"]:
            r2["detail"] = f"{r2['detail']} - {what}"
            return r2
    return res


def _decide_plain(frames, times, indexes, live):
    """the m_ship check: the query frames as they are, against the reference views of their own aspect (16:9 / 9:16 centre
    crops, the reference's own frame) - every rule above, the m_ship-2.0 gate (_gate) included"""
    aspect = frames.shape[2] / frames.shape[1]
    span = float(times[-1] - times[0]) if len(times) > 1 else 0.0
    n_search = int(min(N_SEARCH_MAX, max(N_SEARCH, np.ceil(Q_SEARCH_FPS * span))))
    if len(frames) > n_search:                     # spread evenly over the WHOLE query
        pick = np.unique(np.linspace(0, len(frames) - 1, n_search).round().astype(int))
        frames, times = frames[pick], times[pick]
    views = [(k, indexes[k], v) for k in live for v in indexes[k]["views"]
             if abs(np.log(aspect / v["aspect"])) < ASPECT_TOL]
    if not views:
        return _clean(f"no reference view with the query's aspect {aspect:.2f}")
    vs = _view_size(aspect)
    info2d = int(_two_d(_pictures(frames, vs), vs).sum(1).max())
    if info2d < FLAT_M2D:
        return _clean(f"flat: at most {info2d} blocks with 2-D detail", why="flat")
    feats, results = {}, []
    for k, ix, view in views:
        vs = tuple(view["vsize"])
        if vs not in feats:
            feats[vs] = _query_features(frames, view["aspect"], vs)
        ev = _evaluate(feats[vs], times, view)
        if ev:
            results.append((ev["e"], view["name"] == ix["native"], k, view["name"], ev))
    return _verdict(results)


def _verdict(results):
    """the answer from [(evidence, native view, ref number, view name, the evaluation)] - a hit when the best evidence >= 1"""
    if not results:
        return _clean("no candidate")
    top = max(r[0] for r in results)
    if top < 1.0:
        e, nat, k, vn, ev = max(results, key=lambda r: r[0])
        M, nu, M2d, t = ev["pic"]
        return _clean(f"no match: closest ref #{k} {vn} {M}/{nu} blocks ({M2d} 2-D)"
                      + (f", {ev['clip'][0]} consistent frames" if ev["clip"] else ""), top)
    tied = [r for r in results if r[0] >= max(1.0, TIE * top)]         # passing views close to the best one
    e, nat, k, vn, ev = min(tied, key=lambda r: (not r[1], r[2]))      # native view first, then the lower index
    if ev["e_clip"] >= ev["e_pic"]:
        n, off, mbf = ev["clip"]
        detail = f"clip rule: {n} distinct frames agree at offset {off:.2f} s ({mbf:.0%} blocks) in {vn} view"
    else:
        M, nu, M2d, t = ev["pic"]
        detail = f"picture rule: {M}/{nu} textured blocks match ({M2d} 2-D) at {t:.2f} s in {vn} view"
    if ev.get("region"):
        x0, y0, w, h = ev["region"]
        detail += (f" - its {1 / max(h, w):.2f}x crop at ({x0:.2f}, {y0:.2f})" if abs(h - w) < 0.02 else
                   f" - its {w:.2f} x {h:.2f} crop at ({x0:.2f}, {y0:.2f})")
    return {"hit": True, "why": "hit", "ref": k, "score": round(top, 4), "detail": detail}


# ------------------------------------------------------------------ round 2 (m_ship-2.0): mirrored, inside a border, cropped / zoomed
Z_FIRST, Z_RATIO = 1.035, 1.06    # region scales: 1/1.035 (a 3-5 % punch-in), then 6 % apart - a zoom between two steps is at most
#                                   3 % off; the search's blur (Z_BLUR) tolerates it, the refinement (Z_SCALES) takes the rest
Z_HMIN, Z_WMIN = 0.6, 0.28        # the smallest region: 60 % of the reference's height (a 1.67x zoom) and 28 % of its width (a 9:16
#                                   crop of a 16:9 frame is 32 %) - smaller ones hold too few blocks to prove anything
Z_STEP = 2.5                      # region positions at most this many search pixels apart (search = half the verification size)
Z_BLUR = 0.7                      # search px: the region search correlates a blurred query vector - (G * q) . V = q . (G * V): it
#                                   tolerates a region a step off (cheaper than 4x the regions)
Z_FRAMES = 6                      # query frames the region pass searches (spread over the whole clip)
Z_MIRROR_HMIN = 0.8               # the mirrored region pass: zooms up to 1.25x only (a flip + a punch-in, the classic dodge)
Z_KEEP, Z_KEEP_PIC = 6, 24        # stored entries verified per query frame (clip / single picture), each at its best region
Z_DEN = 0.3                       # a stored entry with under this share of its usual detail inside the region is not searched there
Z_REFINE = 0.2                    # a candidate whose blocks agree this well on average (NCC) is refined - the rest are no match
Z_SHIFT = 4.5                     # px (verification size): the most the phase correlation may move a region
Z_SCALES = (1 / 1.08, 1 / 1.04, 1.04, 1.08)    # the refinement's scales around the found one (then 1.5 % steps)
Z_CLIMB, Z_CLIMB_GAIN = 3, 0.02   # (2026-11-13 builder) the Z_SCALES round again from the new best while a round still raised the
#                                   mean block NCC by this much, at most Z_CLIMB rounds: the search often names a region 2-3 scale
#                                   steps too large (a centred 1.6x zoom came first as 1.31x - one round reaches 1.42x at most)
Z_VALID = 0.85                    # a block takes part when this share of it lies inside the region (its rim eroded by 1 px)
Z_NV = 10                         # at least this many blocks take part - on the view's own block grid, or (when that grid keeps
#                                   fewer) on a grid ALIGNED to the region (_align): a centred 1.45x / 1.6x zoom kept 8 whole blocks
#                                   of the fixed 8 x 6 px grid (never compared - 1 in 10 found), 15 on the aligned one
Z_BF, Z_M2D, Z_NT = 0.95, 6, 8    # picture rule on a region: share of the blocks textured in either picture (moved and scaled onto
Z_STRONG = 0.5                    #   it, a copy matches them all: 1.00 on 26 of 30 found zooms, a member's card in the creator's
#                                   layout 0.85-0.91 once refined onto it), matching 2-D blocks, query-textured blocks; half of
#                                   those at NCC >= 0.85
Z_CLIP_BFU = 0.9                  # clip rule on a region: each pair matches this share of the blocks textured in either picture
Z_TEX = 0.5                       # rich pictures only: half the region's blocks textured in the query (a card / a logo / a frame
#                                   with little detail is no evidence once it may also be scaled and moved)
Z_CLIP_NT, Z_CLIP_M2D = 8, 5      # clip rule on a region, per frame (with CLIP_BF and CLIP_STRONG_BF)
Z_POS_TOL, Z_SCALE_TOL = 0.04, 0.04   # one crop for the whole clip: regions this close (share of the view, scale) agree
IN_UNI = 3.0                      # a border row / column: one colour in every frame (std across it under this, in grey levels)
IN_SHARP = 0.3                    # ... or a blurred copy of the clip around it: detail under this share of the picture's own
IN_SHAPES = (16 / 9, 9 / 16, 4 / 3, 3 / 4, 1.0, 4 / 5, 2.39)   # an inner picture this close (IN_SNAP, log) to a usual shape is
IN_SNAP = 0.1                     #   trimmed to it exactly (a guess is often 1-2 rows too tall: the rim blends)
IN_EDGE = 4.0                     # a straight edge across the whole frame: its step this many times a typical row's
IN_EDGE_DET = 0.7                 # ... with at least this share of the detail outside between them (a picture-in-picture is no
#                                   blurrier than the footage around it; a blurred copy is far blurrier)
IN_MIN, IN_MAX = 0.2, 0.93        # an inner picture covers 20-93 % of the frame (a thinner border is the region pass's)
# the TILES pass (2026-11-13 review: several studied frames shrunk into ONE picture were never compared - a 3x3 sprite sheet, a film
# strip, a 2x2 grid without gutters, Rona Studio's own research/sheet_*.jpg format (tile=6x9) 0 of 6 found, a still at 0.4x on a
# plain card missed: each is under IN_MIN of the frame, and the region pass only zooms INTO a studied frame). A single picture that
# is no hit is decoded again at its own size and cut into its cells (_tile_rects), each checked as a picture of its own
TILE_LONG = 4096                  # the picture's long side at most (a 6x9 sheet of 320 px cells is 1920 x 1620: its own size)
TILE_CELL = (64, 36)              # a cell has at least this many pixels on its long / short side (fewer prove nothing)
TILE_MAX = 64                     # cells checked at most (a bigger sheet: this many, spread over it - a Limit)
TILE_N = 10                       # columns / rows guessed at most on a sheet without gutters
TILE_EDGE = 1.2                   # a line between cells: the step across it this many times the steps beside it (median over the line)
TILE_LINES = 0.6                  # ... found at this share of a grid's cuts at least (two cells of one still shot have no line), at
#                                   every cut of a grid of 2-4 cells a side (a title box over half a frame gave 2 of 3: a "4 x 4 sheet")
TILE_PEAK, TILE_WIN = 2.0, 24     # ... a peak: TILE_PEAK x the 75th percentile of the lines within TILE_WIN px (a screen's pixel grid
#                                   in a stock shot is "lines" everywhere: a 6 x 2 and a 10 x 4 "sheet" of one photo)
TILE_PEAKS, TILE_XTRA = 2, 2.0    # ... a STRIP (one row / column of cells) with at most max(TILE_PEAKS, TILE_XTRA x its own) other
#                                   lines: graph paper / stripes (a texture of lines every 48 px: 78 of them) is no strip - its full-
#                                   height cells would be crops of a member's own card on the creator's template (_tile_rects)
TILE_INNER = 0.03                 # one picture on a plain border (no other cell): at least this share of the whole picture (and under
#                                   IN_MIN: a bigger one is the border pass's)
TILE_AREA, TILE_COVER = 0.01, 0.4  # a sheet with gutters: each cell 1 % of the picture at least, together 40 % of it (a title's letters,
#                                   graph paper's squares, a TV set's wall panels are cut by one-colour lines too - they are no sheet)
TILE_FULL = 0.75                  # a grid: this share of its cells hold a picture (not one colour)
TILE_REGION = 16                  # the crop / zoom pass runs on each cell of a sheet of at most this many cells (cost)


def _decide(frames, times, indexes, live):
    """the frame check of one picture / clip (m_ship-2.0): the plain check (m_ship's, _decide_plain); when it finds nothing, the
    same frames MIRRORED (the classic Content ID dodge), the picture INSIDE A BORDER (letterbox / pillarbox bars, a white or
    coloured frame, a meme caption strip, the clip over its own blurred copy - studio/shorts.py fit_vf 'blur' / 'band' / 'box' /
    'frame34'), then CROPS / ZOOMS of the reference views (_decide_region: a punch-in, a zoom, an off-centre or band crop, a 4:3 /
    1:1 / 9:16 cut of a 16:9 frame) - each mirrored too. The first hit wins, named ("... - mirrored", "... - the picture inside
    its border"); else the plain answer"""
    res = _decide_plain(frames, times, indexes, live)
    if res["hit"] or res["why"] == "flat":
        return res
    pick = np.unique(np.linspace(0, len(frames) - 1, min(len(frames), Z_FRAMES)).round().astype(int))
    tries = [(_decide_plain, frames, times, "mirrored", True, None)]
    inner = []
    for x0, y0, x1, y1 in _inner_rects(frames):
        fi = np.ascontiguousarray(frames[:, y0:y1, x0:x1])
        where = f"the picture inside its border ({x1 - x0}x{y1 - y0} of {frames.shape[2]}x{frames.shape[1]})"
        inner.append((fi, where))
        tries += [(_decide_plain, fi, times, where, False, None), (_decide_plain, fi, times, where + ", mirrored", True, None)]
    tries.append((_decide_region, frames[pick], times[pick], "", False, None))
    tries += [(_decide_region, fi[pick], times[pick], where, False, None) for fi, where in inner]
    tries.append((_decide_region, frames[pick], times[pick], "mirrored", True, Z_MIRROR_HMIN))
    for fn, fr, tm, what, mirror, hmin in tries:
        fr = np.ascontiguousarray(fr[:, :, ::-1]) if mirror else fr
        r = fn(fr, tm, indexes, live) if hmin is None else fn(fr, tm, indexes, live, hmin)
        if r["hit"]:
            r["detail"] += f" - {what}" if what else ""
            return r
    return res


def _inner_rects(frames):
    """[(x0, y0, x1, y1)] in decoded pixels: the picture inside a border, at most three guesses (none when there is no border):
      1. UNIFORM bars - black / white / coloured bars and frames, the blank margins of a meme caption strip: rows / columns that
         hold one colour in every frame (std across them under IN_UNI grey levels); the inner picture = the longest run of other
         rows, then the longest run of other columns inside it (a caption's words are a run of their own, apart from the picture);
      2. a BLURRED copy around it (studio/shorts.py fit_vf 'blur' / 'band' / 'box' / 'frame34', a blurred 16:9 behind a 9:16 clip):
         the longest run of rows (then columns) whose detail - the mean |high-pass| over the frames - reaches IN_SHARP of the
         picture's typical detail (boxblur 28 at 1080p leaves ~2 px of blur here; footage keeps its detail);
      3. straight EDGES across the whole frame - the rim of a picture on its own darkened, blurred copy (fit_vf darkens it by 0.13).
    Each guess within IN_SNAP of a usual picture shape (16:9, 9:16, 4:3, 3:4, 1:1, 4:5, 2.39:1) is trimmed to it exactly around its
    centre (a guess a row too tall made a 16:9 picture 1.59:1 - too far from any view for the plain check)"""
    f = frames.astype(np.float32)
    n, H, W = f.shape
    if H < 16 or W < 16:
        return []

    def longest(on):
        """[a, b) the longest run of True"""
        best, a0 = (0, 0), None
        for i, v in enumerate(np.append(on, False)):
            if v and a0 is None:
                a0 = i
            elif not v and a0 is not None:
                best = max(best, (a0, i), key=lambda r: r[1] - r[0])
                a0 = None
        return best

    out = []
    # 1. uniform bars: the largest std of a row (column) over the frames
    rs = f.std(2).max(0)
    y0, y1 = longest(rs >= IN_UNI)
    if y1 - y0 >= 8:
        cs = f[:, y0:y1].std(1).max(0)
        x0, x1 = longest(cs >= IN_UNI)
        if x1 - x0 >= 8:
            out.append((x0, y0, x1, y1))
    # 2. detail: blurred surroundings
    hp = np.abs(f - _sw(_gauss_op(H, 1.0), f, _gauss_op(W, 1.0))).mean(0)

    def run(prof):
        on = prof >= IN_SHARP * max(float(np.percentile(prof, 75)), 1e-3)
        on[1:-1] |= on[:-2] & on[2:]                  # (one quiet row inside a picture does not split it)
        return longest(on)
    y0, y1 = run(hp[:, 1:-1].mean(1))
    if y1 - y0 >= 8:
        x0, x1 = run(hp[y0:y1].mean(0))
        if x1 - x0 >= 8:
            out.append((x0, y0, x1, y1))
    # 3. straight edges across the whole frame (the rim of a picture on its own darkened, blurred copy; bars): per row boundary the
    #    median over the width of the |step| - in a clip its 25th percentile over the frames (the rim stays, the footage's own
    #    edges move) -, the pair of the strongest (IN_EDGE x the typical step) with more detail between them than outside
    det = hp.mean(1)

    def edges(g, n_, d):
        prof = np.percentile(np.median(np.abs(np.diff(g, axis=1)), axis=2), 25, axis=0)     # [n_ - 1]
        thr = IN_EDGE * max(float(np.median(prof)), 0.5)
        pk = sorted(set([int(i) + 1 for i in np.argsort(-prof)[:8] if prof[i] >= thr] + [0, n_]))
        best = None
        for a_ in pk:
            for b_ in pk:
                if b_ - a_ >= 8 and (a_ > 0 or b_ < n_):
                    inner_d = float(d[a_:b_].mean())
                    outer_d = float(np.concatenate([d[:a_], d[b_:]]).mean())
                    if inner_d < IN_EDGE_DET * outer_d:
                        continue
                    sc = (prof[a_ - 1] if a_ > 0 else 0) + (prof[b_ - 1] if b_ < n_ else 0)
                    if best is None or sc > best[0]:
                        best = (sc, a_, b_)
        return (best[1], best[2]) if best else (0, n_)
    y0, y1 = edges(f, H, det)
    x0, x1 = edges(f.transpose(0, 2, 1), W, hp.mean(0))
    if (y0, y1) != (0, H) or (x0, x1) != (0, W):
        out.append((x0, y0, x1, y1))
    rects = []
    for x0, y0, x1, y1 in out:
        # (the rim row / column the downscale blended with the border is neither: drop it - inside the frame only)
        x0, y0, x1, y1 = x0 + (x0 > 0), y0 + (y0 > 0), x1 - (x1 < W), y1 - (y1 < H)
        w, h = x1 - x0, y1 - y0
        a = w / h
        best = min(IN_SHAPES, key=lambda s: abs(np.log(a / s)))
        if abs(np.log(a / best)) < IN_SNAP:                          # trim the longer side to the exact shape, centred
            if a > best:
                w2 = int(round(h * best))
                x0 += (w - w2) // 2
                x1 = x0 + w2
            else:
                h2 = int(round(w / best))
                y0 += (h - h2) // 2
                y1 = y0 + h2
        share = (x1 - x0) * (y1 - y0) / (H * W)
        r = (int(x0), int(y0), int(x1), int(y1))
        if IN_MIN <= share <= IN_MAX and not any(max(abs(p - q) for p, q in zip(r, o)) <= 2 for o in rects):
            rects.append(r)
    return rects


def _snap(x0, y0, x1, y1):
    """a cell trimmed (centred) to the usual picture shape (IN_SHAPES) within IN_SNAP of its own - as _inner_rects does"""
    w, h = x1 - x0, y1 - y0
    a = w / h
    best = min(IN_SHAPES, key=lambda s: abs(np.log(a / s)))
    if abs(np.log(a / best)) < IN_SNAP:
        if a > best:
            w2 = int(round(h * best))
            x0 += (w - w2) // 2
            x1 = x0 + w2
        else:
            h2 = int(round(w / best))
            y0 += (h - h2) // 2
            y1 = y0 + h2
    return int(x0), int(y0), int(x1), int(y1)


def _tile_rects(g):
    """([(x0, y0, x1, y1, name)] cells in pixels of g, what) - the pictures a SHEET holds (_decide_tiles), none when g is one picture.
    g = float32 [H, W] grey of the picture at its own size (_picture_big). Each cell has TILE_CELL pixels at least, is trimmed to its
    usual shape when that close (_snap), at most TILE_MAX (spread evenly):
      1. its plain outer border goes (rows of one colour - std under IN_UNI -, then columns, then rows again);
      2. a GRID: (cols, rows) in 1..TILE_N whose lines at k / cols of the width, k / rows of the height are each a straight edge
         across the whole sheet (strong(): the step across it TILE_EDGE x the steps beside it, its median along the line - a cell's
         own rows change smoothly, its rim does not) at TILE_LINES of the cuts - a strip (one row / column) with few other such
         lines (TILE_PEAKS / TILE_XTRA: graph paper, stripes - a texture is no strip) - and whose cell snaps to a usual shape; the most cells win (a 2x2 grid without gutters, a sprite sheet, ffmpeg's tile=6x9 - Rona Studio's own
         research/sheet_*.jpg -, a film strip's frames once its gaps are cut);
      3. else GUTTERS: rows of one colour across it cut it into bands, columns of one colour across a band into cells (white /
         black gutters, a film strip's gaps - its sprocket rows hold no cell that big); only cells that come in a set of 2+ of one
         size (a sheet's cells are equal: the plain parts of ONE picture - a card's title, its boxes - are not cells);
      4. else ONE picture inside a plain border (step 1) of TILE_INNER+ of the whole (a still at 0.4x on a card; the border pass
         at the check's 72 px wants IN_MIN)"""
    H, W = g.shape
    mw, mh = TILE_CELL
    if H < mh or W < mh:
        return [], ""

    def big(w, h):
        return max(w, h) >= mw and min(w, h) >= mh

    def runs(on, n0):
        """[(a, b)]: the runs of True, at least n0 long"""
        d = np.diff(np.concatenate([[0], on.astype(np.int8), [0]]))
        return [(int(a), int(b)) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a >= n0]

    def span(on):
        i = np.flatnonzero(on)
        return (int(i[0]), int(i[-1]) + 1) if len(i) else (0, 0)
    # 1. the plain outer border
    y0, y1 = span(g.std(1) >= IN_UNI)
    x0, x1 = span(g[y0:y1].std(0) >= IN_UNI) if y1 > y0 else (0, 0)
    if x1 > x0:
        a, b = span(g[y0:y1, x0:x1].std(1) >= IN_UNI)
        y0, y1 = y0 + a, y0 + b
    if x1 - x0 < mh or y1 - y0 < mh:
        return [], ""
    t = g[y0:y1, x0:x1]
    h, w = t.shape
    # 2. a grid: lines at regular steps, straight across the whole sheet
    def strong(u, axis):
        """[n - 1] bool: the boundaries between rows (axis 0) / columns (axis 1) that are a straight edge across the sheet - per
        column the step ACROSS the boundary (3 px: JPEG smears a cell's rim over 2-3 rows) against the steps of the same reach just
        inside on both sides, its median over the whole length >= TILE_EDGE (a cell's own rows change smoothly, its rim does
        not: a sheet's lines measured 1.3-10, footage and photos 0.3-0.9 at their 99th percentile)"""
        u = u if axis == 0 else u.T
        u = u[:, ::max(1, u.shape[1] // 1024)]          # (the median along a line needs no more than ~1000 of its pixels: a 4096 px
        n, d = len(u), 2                                #  picture's temporaries stay ~16 MB each, not 64)
        out = np.zeros(max(0, n - 1), bool)
        if n < 6 * d + 2:
            return out
        i = np.arange(3 * d, n - 3 * d)
        cross = np.abs(u[i + d] - u[i - d + 1])
        ref = 0.5 * (np.abs(u[i - d] - u[i - 3 * d + 1]) + np.abs(u[i + 3 * d] - u[i + d + 1]))
        prof = np.zeros(n - 1)
        prof[i] = np.median(cross / (ref + 4.0), axis=1)
        w = TILE_WIN                                    # ... and a PEAK among the lines around it: a texture of lines (a screen's
        pad = np.pad(prof, w, mode="edge")              #  pixel grid, stripes) is strong everywhere - no cell's rim
        around = np.percentile(np.lib.stride_tricks.sliding_window_view(pad, 2 * w + 1), 75, axis=1)
        return (prof >= TILE_EDGE) & (prof >= TILE_PEAK * around)

    def lines(st, n, length, strip):
        """cutting length into n equal parts finds a straight edge at most cuts (+-1.5 px; 0.6 of them - two cells of one still
        shot side by side have none between them); a STRIP (one row / column of cells) also has not many more edges elsewhere.
        (Why only a strip: its cells are the picture's full height / width - the member's own card on the creator's graph paper
        cut at lines 640 px apart gave 9:16 strips that are the creator's template; a sheet's cells are half the picture at most,
        no crop of a studied frame the region pass takes (60 % of its height) - and a sheet whose cells repeat one card has its
        lines across it: the selftest's 6x9 sheet ends on 3 rows of graph-paper cards, 60+ lines)"""
        on, k_on = np.zeros(len(st), bool), 0
        for k in range(1, n):
            c = k * length / n - 1                                      # (st[i]: between pixel i and i + 1)
            lo, hi = max(0, int(np.floor(c - 1.5))), min(len(st), int(np.ceil(c + 1.5)) + 1)
            if hi > lo:
                on[lo:hi] = True
                k_on += bool(st[lo:hi].any())
        rest = st & ~on
        extra = int((np.diff(np.concatenate([[0], rest.astype(np.int8), [0]])) == 1).sum())     # separate lines off the grid
        need = n - 1 if n - 1 <= 3 else max(1, int(np.ceil(TILE_LINES * (n - 1))))    # (2-4 cells a side: every line - a title box
        return k_on >= need and (not strip or extra <= max(TILE_PEAKS, TILE_XTRA * (n - 1)))   # over half the frame has 2 of 3)
    cand = []                                           # (c, r, area: x0, y0, w, h)
    for u, ux, uy in [(t, x0, y0)] + ([(g, 0, 0)] if t.shape != g.shape else []):
        # (the whole picture too: a sheet whose last cells end on one colour - a static card - lost them to step 1's "border")
        uh, uw = u.shape
        sx, sy = strong(u, 1), strong(u, 0)
        okx = {c: c == 1 or lines(sx, c, uw, False) for c in range(1, TILE_N + 1)}       # (a sheet: no texture guard)
        oky = {r: r == 1 or lines(sy, r, uh, False) for r in range(1, TILE_N + 1)}
        for c in [c for c, v in okx.items() if v]:
            for r in [r for r, v in oky.items() if v]:
                cw, ch = uw / c, uh / r
                if (c, r) == (1, 1) or not big(cw, ch) or min(abs(np.log(cw / ch / s_)) for s_ in IN_SHAPES) >= IN_SNAP:
                    continue
                if (r == 1 and not lines(sx, c, uw, True)) or (c == 1 and not lines(sy, r, uh, True)):
                    continue                            # (a strip: the texture guard)
                cand.append((c, r, ux, uy, uw, uh))

    def filled(c, r, ux, uy, uw, uh):
        """TILE_FULL of the cells hold a picture (not one colour: the member's card at half size on black cut 4 x 4 had 12 black)"""
        s = g[uy:uy + uh:4, ux:ux + uw:4]
        sh, sw = s.shape
        k = sum(float(s[i * sh // r:(i + 1) * sh // r, j * sw // c:(j + 1) * sw // c].std()) >= IN_UNI for i in range(r) for j in range(c))
        return k >= TILE_FULL * c * r
    best = next((x for x in sorted(cand, key=lambda x: -x[0] * x[1]) if filled(*x)), None)     # the most cells win
    cells, what = [], ""
    if best:
        c, r, ux, uy, uw, uh = best
        what = f"a {c} x {r} sheet"
        for i in range(r):
            for j in range(c):
                cells.append((ux + int(round(j * uw / c)), uy + int(round(i * uh / r)), ux + int(round((j + 1) * uw / c)),
                              uy + int(round((i + 1) * uh / r)), f"cell {i + 1},{j + 1} of the {c} x {r} sheet"))
    else:
        # 3. gutters: bands of rows, then cells of columns in each band - kept in sets of one size
        found = []
        for i, (a, b) in enumerate(runs(t.std(1) >= IN_UNI, mh)):
            for j, (c, d) in enumerate(runs(t[a:b].std(0) >= IN_UNI, mh)):
                if big(d - c, b - a):
                    found.append((x0 + c, y0 + a, x0 + d, y0 + b, f"cell {i + 1},{j + 1} of the sheet"))
        same = lambda p, q: abs(np.log((p[2] - p[0]) / (q[2] - q[0]))) < 0.04 and abs(np.log((p[3] - p[1]) / (q[3] - q[1]))) < 0.04  # noqa: E731
        cells = [p for p in found if sum(same(p, q) for q in found) >= 2 and (p[2] - p[0]) * (p[3] - p[1]) >= TILE_AREA * W * H]
        if sum((p[2] - p[0]) * (p[3] - p[1]) for p in cells) < TILE_COVER * w * h:
            cells = []                                  # (a title's letters, graph paper's squares, a TV set's wall panels are no
        what = "a sheet with gutters" if cells else ""  #  sheet: its cells are pictures that fill most of it)
        if not cells and (x0, y0, x1, y1) != (0, 0, W, H) and TILE_INNER * W * H <= w * h < IN_MIN * W * H:
            # (one picture on a plain card: from IN_MIN up the border pass checked it already - here the smaller ones)
            cells, what = [(x0, y0, x1, y1, "the picture on its plain card (at its own size)")], "one picture on a plain card"
    out = []
    for cx0, cy0, cx1, cy1, name in cells:
        r = _snap(cx0, cy0, cx1, cy1)
        if big(r[2] - r[0], r[3] - r[1]):
            out.append(r + (name,))
    if len(out) > TILE_MAX:
        out = [out[i] for i in np.unique(np.linspace(0, len(out) - 1, TILE_MAX).round().astype(int))]
    return out, what


def _decide_tiles(g, indexes, live):
    """the TILES pass: the cells of a sheet (_tile_rects of g, the picture at its own size), each checked as a picture of its own - the
    plain check, then (a sheet of at most TILE_REGION cells) the crop / zoom pass; the first hit wins, its detail naming the cell.
    None when g holds no cells, else the first hit or a clean answer"""
    cells, what = _tile_rects(g)
    if not cells:
        return None
    # each cell at the check's own decode size (SHORT px on its short side, like any picture - _decode_size): the full size only
    # found the grid; at 900 x 450 px a cell's crop / zoom pass resampled 6x the pixels for nothing (and cells of one shape batch)
    crops = [(cv2.resize(np.ascontiguousarray(g[y0:y1, x0:x1]), _decode_size((x1 - x0) / (y1 - y0)), interpolation=cv2.INTER_AREA)
              .clip(0, 255).round().astype(np.uint8), f"{name} ({x1 - x0}x{y1 - y0} px)") for x0, y0, x1, y1, name in cells]
    for fr, name in crops:                                  # the plain check, cell by cell (a cell of no reference view's shape
        r = _decide_plain(fr[None], np.zeros(1), indexes, live)   #  costs nothing: "no reference view with its aspect")
        if r["hit"]:
            r["detail"] += f" - {name}"
            return r
    if len(crops) <= TILE_REGION:
        # the crop / zoom pass on the cells of one size TOGETHER, as the frames of one query (times 10^4 s apart: never one time
        # offset, so only the picture rule can hit) - one search for all of them (cell by cell, a member's own 2x2 grid card cost
        # 4 searches: 0.6-2.3 s -> 3.9-7.3 s, 2026-11-13); on a hit, the cell is named by checking them one by one
        groups = {}
        for fr, name in crops:
            groups.setdefault(fr.shape, []).append((fr, name))
        for grp in groups.values():
            r = _decide_region(np.stack([fr for fr, _ in grp]), np.arange(len(grp)) * 1e4, indexes, live)
            if r["hit"]:
                for fr, name in grp if len(grp) > 1 else ():
                    r1 = _decide_region(fr[None], np.zeros(1), indexes, live)
                    if r1["hit"]:
                        r1["detail"] += f" - {name}"
                        return r1
                r["detail"] += f" - {grp[0][1] if len(grp) == 1 else f'one of {len(grp)} cells of {what}'}"
                return r
    return _clean(f"no match in its {len(cells)} cell(s) ({what})")


def _region_hyps(a_q, view):
    """[(x0, y0, w, h)]: the regions of a reference view (shares of its width / height) a picture of aspect a_q may have been cut
    from - h from the largest that fits down to Z_HMIN in Z_RATIO steps (the plain picture h = w = 1 is _decide_plain's), w = h x
    a_q / view aspect, positions at most Z_STEP search pixels apart (a centred one when it fits only there)"""
    vw, vh = view["vsize"]
    hw, hh = max(4, vw // 2), max(4, vh // 2)
    r = a_q / view["aspect"]
    h = min(1.0, 1.0 / r)
    if abs(h - 1.0) < 0.02 and abs(r - 1.0) < 0.02:
        h = 1.0 / Z_FIRST
    out = []
    while h >= Z_HMIN - 1e-9:
        w = h * r
        if Z_WMIN <= w <= 1.0 + 1e-6:
            nx = 1 + int(np.ceil((1 - w) * hw / Z_STEP - 1e-6))
            ny = 1 + int(np.ceil((1 - h) * hh / Z_STEP - 1e-6))
            xs = [(1 - w) / 2] if nx == 1 else np.linspace(0, 1 - w, nx)
            ys = [(1 - h) / 2] if ny == 1 else np.linspace(0, 1 - h, ny)
            out += [(float(x), float(y), float(w), float(h)) for y in ys for x in xs]
        h /= Z_RATIO
    return out


def _place(n_in, n_out, a, length):
    return _place_c(int(n_in), int(n_out), round(float(a), 4), round(float(length), 4))


@functools.lru_cache(maxsize=512)
def _place_c(n_in, n_out, a, length):
    """([n_out, n_in] resampling matrix, [n_out] share of each output pixel inside) that puts n_in input pixels on the output
    interval [a, a + length) (fractional): each output pixel averages the input under it (a box filter, OpenCV's INTER_AREA when
    shrinking); an output pixel outside takes the nearest edge pixel (no false edge for the search's band-pass at the rim)"""
    s = n_in / length
    o = np.arange(n_out, dtype=np.float64)
    lo, hi = (o - a) * s, (o + 1 - a) * s
    i = np.arange(n_in, dtype=np.float64)
    m = np.clip(np.minimum(hi[:, None], i[None, :] + 1) - np.maximum(lo[:, None], i[None, :]), 0, None)
    cov = m.sum(1) / (hi - lo)
    empty = m.sum(1) <= 1e-9
    m[empty & (hi <= 0), 0] = 1.0
    m[empty & (lo >= n_in), n_in - 1] = 1.0
    return (m / m.sum(1, keepdims=True)).astype(np.float32), cov


def _canvas(frames, region, vsize):
    """the query frames [n, H, W] float32 put on region (x0, y0, w, h) of a reference view's picture (vsize) -> ([n, vh, vw],
    [vh, vw] share of each pixel inside the region)"""
    x0, y0, w, h = region
    vw, vh = vsize
    ay, cy = _place(frames.shape[1], vh, y0 * vh, h * vh)
    ax, cx = _place(frames.shape[2], vw, x0 * vw, w * vw)
    return _sw(ay, frames, ax), np.outer(cy, cx)


def _unblocks(b, vsize):
    """[n, B, bw*bh] blocks -> [n, vh, vw] pictures (the inverse of _blocks)"""
    bw, bh, gx, gy = _grid(vsize)
    return b.reshape(len(b), gy, gx, bh, bw).transpose(0, 1, 3, 2, 4).reshape(len(b), gy * bh, gx * bw)


def _search_masked(Q, nf, masks, view, k):
    """(top-k stored entries [nf, k], their region number, their scores) per query FRAME: every entry scored at its best region by
    NCC INSIDE the region's mask (Q: [n_regions x nf, D], region-major, rows zero-mean and unit-norm inside their mask, zero outside;
    masks [n_regions, D] 0/1): q . V / |V - mean(V)| over the mask - the stored vectors are whole pictures, the region is a part of
    one; an entry with little detail there (Z_DEN) is not searched there. (An entry once per frame, at its best region: the top-k
    per frame and region took 1.2 s of argpartition against a 60-min reference)"""
    m = len(view["t0"])
    k = min(k, m)
    M = masks.astype(np.float32)
    nh, D = M.shape
    cnt = M.sum(1)
    bs = np.full((nf, 0), -np.inf, np.float32)
    bi = np.zeros((nf, 0), np.int64)
    bh = np.zeros((nf, 0), np.int64)
    for a, V in _vec_chunks(view):
        s1, s2 = V @ M.T, (V * V) @ M.T                                # [c, nh]
        den = np.sqrt(np.maximum(s2 - s1 * s1 / cnt, 0.0))
        inv = np.where(den >= Z_DEN * np.sqrt(cnt / D), 1.0 / np.maximum(den, 1e-9), 0.0).T.astype(np.float32)   # [nh, c]
        S3 = (Q @ V.T).reshape(nh, nf, -1) * inv[:, None, :]           # [nh, nf, c]
        S = S3.max(0)                                                  # [nf, c] each entry at its best region
        S[S == 0] = -np.inf                                            # (not searched there)
        kk = min(k, S.shape[1])
        c = np.argpartition(-S, kk - 1, axis=1)[:, :kk]
        h = np.take_along_axis(S3, np.broadcast_to(c[None], (nh,) + c.shape), 2).argmax(0)    # [nf, kk] (their best region)
        bs = np.concatenate([bs, np.take_along_axis(S, c, 1)], 1)
        bi = np.concatenate([bi, c + a], 1)
        bh = np.concatenate([bh, h], 1)
        if bs.shape[1] > k:
            keep = np.argpartition(-bs, k - 1, axis=1)[:, :k]
            bs, bi, bh = (np.take_along_axis(x, keep, 1) for x in (bs, bi, bh))
    return bi, bh, bs


def _region_fine(frame, region, view, j, ncc, rq, rr, tu):
    """<= 1: how well a sparse region pair passes the fine check - the share of the blocks textured in either picture matching at
    FINE_NCC, over FINE_BF, at the stored fine size (the query frame put on the region at that size); without fine data for the
    entry, the same on the coarse blocks (ncc, rq, rr, tu: the pair's coarse NCC, rms, textured blocks)"""
    fs = tuple(view.get("fsize") or (0, 0))
    row = int(view["fidx"][j]) if fs[0] else -1
    if row < 0:
        good = (ncc >= FINE_NCC) & (rq >= E_REF) & (rr >= E_REF) & tu
        return min(1.0, good.sum() / max(1, tu.sum()) / FINE_BF)
    canv, ins = _canvas(frame.astype(np.float32), region, fs)
    inside = cv2.erode((ins >= 0.999).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    valid = _blocks(inside[None], fs)[0].mean(1) >= Z_VALID
    qb, qr = _block_norm(_blocks(_highpass(canv), fs))
    rb, rrf = _block_norm(_unpack4(view["fhp"][[row]], view["fstep"][[row]], view["fstep"].shape[1]))
    nc = np.einsum("bx,bx->b", qb[0], rb[0])
    tuf = valid & ((qr[0] >= E_TEX) | (rrf[0] >= E_TEX))
    good = (nc >= FINE_NCC) & (qr[0] >= E_REF) & (rrf[0] >= E_REF) & tuf
    return min(1.0, good.sum() / max(1, tuf.sum()) / FINE_BF)


def _align(region, vsize):
    """(ox, oy) pixels: the block grid that starts at the region's first whole pixel inside its 1-px eroded rim (x0 * vw rounded
    up, + 1) - a region's blocks then lie wholly inside it (the view's own grid cut most of a centred 1.45x zoom's blocks in two)"""
    vw, vh = vsize
    bw, bh, _, _ = _grid(vsize)
    return (int(np.ceil(region[0] * vw - 1e-6)) + 1) % bw, (int(np.ceil(region[1] * vh - 1e-6)) + 1) % bh


def _roll(x, o, cut=False):
    """[n, h, w] moved left by ox and up by oy (np.roll) so the fixed-grid block functions (_blocks, _two_d) see the grid aligned
    at o; cut: the pixels that wrapped round (the last ox columns / oy rows - outside the region anyway) are zeroed"""
    ox, oy = o
    if not ox and not oy:
        return x
    y = np.roll(x, (-oy, -ox), axis=(1, 2))
    if cut:
        y = y.copy()
        if oy:
            y[:, y.shape[1] - oy:, :] = 0
        if ox:
            y[:, :, y.shape[2] - ox:] = 0
    return y


def _dyn_rolled(dyn, offs, vsize):
    """[P, B] the moving-block map (index, on the view's grid) read on each pair's comparison grid (offs [P, 2]): a block of a
    moved grid is moving when any block of the view's grid it overlaps moves - the stricter reading (more moving blocks must match
    for a hit: _gate)"""
    _, _, gx, gy = _grid(vsize)
    d = dyn.reshape(len(dyn), gy, gx)
    out = d.copy()
    sx, sy = offs[:, 0] > 0, offs[:, 1] > 0
    out[sx, :, :-1] |= d[sx, :, 1:]
    out[sy, :-1, :] |= d[sy, 1:, :]
    both = sx & sy
    out[both, :-1, :-1] |= d[both, 1:, 1:]
    return out.reshape(len(dyn), -1)


def _decide_region(frames, times, indexes, live, hmin=None):
    """the query frames as a CROP / ZOOM of a reference view (m_ship-2.0): _evaluate_region on every view a region of the query's
    aspect fits in (hmin: only regions at least this share of the view's height - the mirrored pass looks at small zooms only)"""
    a_q = frames.shape[2] / frames.shape[1]
    vs = _view_size(a_q)
    if int(_two_d(_pictures(frames, vs), vs).sum(1).max()) < FLAT_M2D:
        return _clean("flat", why="flat")
    results, prep = [], {}
    for k in live:
        ix = indexes[k]
        for view in ix["views"]:
            # the reference's own frame view holds every crop of it (the 16:9 / 9:16 views are crops of it themselves); a view
            # of the query's own aspect too (its zooms there are sharper: a 9:16 crop of a 16:9 frame has 36 px of width there,
            # 20 in the frame view)
            if (view["name"] != ix["native"] and abs(np.log(a_q / view["aspect"])) >= 0.02) or not len(view["t0"]):
                continue
            key = (tuple(view["vsize"]), round(float(view["aspect"]), 4))
            if key not in prep:                      # (the query's region vectors depend on the view's size only: every
                prep[key] = _region_queries(frames, view, hmin)   # reference with that view shares them)
            if prep[key] is not None:
                ev = _evaluate_region(frames, times, view, prep[key])
                if ev:
                    results.append((ev["e"], view["name"] == ix["native"], k, view["name"], ev))
    return _verdict(results)


def _region_queries(frames, view, hmin=None):
    """(search vectors [n_frames x n_regions, D], their region number, their frame, region masks [n_regions, D], regions) of the
    query frames on every region of _region_hyps on a view of this size - None when no region fits. The vectors are blurred by
    Z_BLUR, zero-mean and unit-norm inside the region (its rim eroded by 1 search px), zero outside"""
    a_q = frames.shape[2] / frames.shape[1]
    hyps = [h for h in _region_hyps(a_q, view) if hmin is None or h[3] >= hmin]
    if not hyps:
        return None
    vw, vh = vsize = tuple(view["vsize"])
    hw, hh = max(4, vw // 2), max(4, vh // 2)
    fr = frames.astype(np.float32)
    nf = len(fr)
    dq, dh = _area_op(vh, hh), _area_op(vw, hw)
    gy_, gx_ = _gauss_op(hh, Z_BLUR), _gauss_op(hw, Z_BLUR)
    k3 = np.ones((3, 3), np.uint8)
    Q, hyp_of, frm_of, masks, regions = [], [], [], [], []
    for reg in hyps:
        canv, ins = _canvas(fr, reg, vsize)
        mk = (dq @ (ins >= 0.999).astype(np.float32) @ dh.T) >= 0.999       # inside, at the search size, rim eroded by 1 px
        mk = cv2.erode(mk.astype(np.uint8), k3).astype(bool).ravel()
        if mk.sum() < 24:
            continue
        q = _search_vec(canv).reshape(nf, hh, hw)
        q = _sw(gy_, q, gx_).reshape(nf, -1) * mk
        q -= (q.sum(1, keepdims=True) / mk.sum()) * mk
        q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-6
        Q.append(q)
        hyp_of += [len(masks)] * nf
        frm_of += list(range(nf))
        masks.append(mk)
        regions.append(reg)
    if not Q:
        return None
    return np.concatenate(Q), np.asarray(hyp_of), np.asarray(frm_of), np.stack(masks), regions


def _evaluate_region(frames, times, view, prepared):
    """evidence that the query frames show a REGION of this reference view: (1) every frame on every region (_region_queries),
    searched by the band-pass vector inside the region (_search_masked); (2) per frame its best Z_KEEP candidates, each region
    refined (phase correlation of the high-pass pictures: Z_SHIFT px at most, then the best of Z_SCALES) and compared block by block
    on the blocks inside it; (3) the picture rule (Z_*: rich pictures only) and the clip rule (CLIP_N frames at one time offset AND
    one crop), both behind the m_ship-2.0 gate"""
    vw, vh = vsize = tuple(view["vsize"])
    fr = frames.astype(np.float32)
    nf = len(fr)
    one = nf == 1
    k3 = np.ones((3, 3), np.uint8)
    Q, hyp_of, frm_of, masks, regions = prepared
    cand, hy, score = _search_masked(Q, nf, masks, view, Z_KEEP_PIC if one else Z_KEEP)
    pairs = [(f, int(cand[f, o]), regions[int(hy[f, o])]) for f in range(nf) for o in np.argsort(-score[f])
             if np.isfinite(score[f, o])]
    if not pairs:
        return None
    uj = np.unique([p[1] for p in pairs])
    pos = {int(j): n for n, j in enumerate(uj)}
    rhp = _unpack4(view["hp"][uj], view["step"][uj], view["nblocks"])                  # [u, B, P] the stored high-pass
    rpic = _unblocks(rhp, vsize).astype(np.float64)
    P = len(pairs)
    ncc = np.zeros((P, view["nblocks"]), np.float32)
    rq, rr = np.zeros_like(ncc), np.zeros_like(ncc)
    td = np.zeros(ncc.shape, bool)
    regs = np.zeros((P, 4))
    offs = np.zeros((P, 2), int)                     # the block grid each pair was compared on ((0, 0): the view's own)
    feats, rblk = {}, {}

    def rblocks(u, o):
        """(unit blocks [B, P], rms [B]) of stored entry u on the block grid moved by o = (ox, oy) - the stored high-pass picture
        re-cut into blocks there (_roll); (0, 0) = the stored blocks themselves"""
        if (u, o) not in rblk:
            b_, r_ = _block_norm(_blocks(_roll(rpic[u:u + 1].astype(np.float32), o), vsize))
            rblk[(u, o)] = (b_[0], r_[0])
        return rblk[(u, o)]

    def qfeat(f, r2):
        """(canvas, high-pass, query blocks, their rms, valid blocks, inside mask, grid offset) of frame f on region r2 - kept: the
        candidates of one frame and region share it. The blocks are cut on the view's own grid, or - when that keeps fewer than
        Z_NV whole blocks inside the region and the grid aligned to the region keeps more - on the aligned one (_align)"""
        key = (f,) + tuple(round(float(v), 5) for v in r2)
        if key not in feats:
            canv, ins = _canvas(fr[f:f + 1], r2, vsize)
            inside = cv2.erode((ins >= 0.999).astype(np.uint8), k3).astype(np.float32)
            hq = _highpass(canv)
            o = (0, 0)
            valid = _blocks(inside[None], vsize)[0].mean(1) >= Z_VALID
            oa = _align(r2, vsize)
            if valid.sum() < Z_NV and oa != o:           # (only then: where the fixed grid can compare, its answer stands -
                va = _blocks(_roll(inside[None], oa, cut=True), vsize)[0].mean(1) >= Z_VALID   # always aligning lost 5 dev
                if va.sum() > valid.sum():               #  files that it found, near-full regions whose rim blocks blend)
                    o, valid = oa, va
            qb, qr = _block_norm(_blocks(_roll(hq, o), vsize))
            feats[key] = (canv, hq[0], qb[0], qr[0], valid, inside, o)
        return feats[key]

    def fit(f, u, r2):
        """(mean block NCC over the region's textured blocks, NCC, region, the query's features) of frame f on region r2 against
        stored entry u; None when too few blocks lie inside"""
        q = qfeat(f, r2)
        valid = q[4]
        if valid.sum() < Z_NV:
            return None
        rb_, rr_ = rblocks(u, q[6])
        nc = np.einsum("bx,bx->b", q[2], rb_)
        t = valid & ((q[3] >= E_TEX) | (rr_ >= E_TEX))
        return float(nc[t].mean()) if t.any() else -1.0, nc, r2, q

    def shift(f, u, best, reg):
        """(best, region) after one phase-correlation step of region reg (best = its fit)"""
        inside = best[3][5].astype(np.float64)
        win = cv2.GaussianBlur(inside, (0, 0), 1.0) * inside
        (dx, dy), _ = cv2.phaseCorrelate(rpic[u] * win, best[3][1].astype(np.float64) * win)
        if abs(dx) <= Z_SHIFT and abs(dy) <= Z_SHIFT and (abs(dx) > 0.2 or abs(dy) > 0.2):
            r1 = (reg[0] - dx / vw, reg[1] - dy / vh, reg[2], reg[3])
            b1 = fit(f, u, r1)
            if b1 is not None and b1[0] > best[0]:
                return b1, r1
        return best, reg

    for n, (f, j, reg) in enumerate(pairs):
        u = pos[j]
        best = fit(f, u, reg)
        if best is None:
            continue
        # move the region onto the stored picture: phase correlation of the high-pass pictures, inside the region only (a region
        # 1-2 px off - the search's grid - leaves fine detail near NCC 0: every candidate gets this one step); a promising one is
        # also tried at Z_SCALES around it (the search ranks a region 1-2 scale steps too large about as high as the right one:
        # a 1.45x zoom came first as 1.31x, 2026-11-13), each shifted again, then the finest step
        best, reg = shift(f, u, best, reg)
        if best[0] >= Z_REFINE:
            for _ in range(Z_CLIMB):                 # (again from the new best while a round still helps: Z_CLIMB above)
                start = best[0]
                for s_ in Z_SCALES:
                    x0, y0, w, h = reg
                    r2 = (x0 + w * (1 - s_) / 2, y0 + h * (1 - s_) / 2, w * s_, h * s_)
                    b2 = fit(f, u, r2)
                    if b2 is not None:
                        b2, r2 = shift(f, u, b2, r2)
                        if b2[0] > best[0]:
                            best, reg = b2, r2
                if best[0] < start + Z_CLIMB_GAIN:
                    break
            for s_ in (1 / 1.015, 1.015):
                x0, y0, w, h = reg
                b2 = fit(f, u, (x0 + w * (1 - s_) / 2, y0 + h * (1 - s_) / 2, w * s_, h * s_))
                if b2 is not None and b2[0] > best[0]:
                    best = b2
        _, nc, r2, q = best
        valid = q[4]
        ncc[n], rq[n], rr[n], regs[n] = nc, np.where(valid, q[3], 0.0), np.where(valid, rblocks(u, q[6])[1], 0.0), r2
        td[n] = _two_d(_roll(q[0], q[6]), vsize)[0] & valid              # (2-D detail on the grid it was compared on)
        offs[n] = q[6]
    rj = np.asarray([p[1] for p in pairs])
    qi = np.asarray([p[0] for p in pairs])
    tq = rq >= E_TEX
    tu = tq | (rr >= E_TEX)
    nv = (rq > 0).sum(1)                                                # (rq / rr are 0 outside the region)
    matched = (ncc >= B_NCC) & (rq >= E_REF) & (rr >= E_REF)
    M2d = (matched & tq & td).sum(1)
    nt = tq.sum(1)
    bf_q = (matched & tq).sum(1) / np.maximum(nt, 1)
    Mu = (matched & tu).sum(1)
    bf_u = Mu / np.maximum(tu.sum(1), 1)
    strong = ((ncc >= CLIP_STRONG_NCC) & (rq >= E_REF) & (rr >= E_REF) & tq).sum(1) / np.maximum(nt, 1)
    rich = (nv >= Z_NV) & (nt >= Z_TEX * np.maximum(nv, 1))
    gate = _gate(ncc, rq, rr, tu, matched, _dyn_rolled(_dyn(view, rj), offs, vsize) & (rq > 0), _grid(vsize)[2:], td, _held(view, rj))
    e_pic = np.where(rich & (nt >= Z_NT) & (strong >= Z_STRONG), np.minimum(bf_u / Z_BF, M2d / Z_M2D), 0.0)
    e_pic = np.where(gate >= 1.0, e_pic, np.minimum(e_pic, gate))
    # sparse pairs (a card, a title) must also match at twice the size, like _decide_plain's: the region's own picture at the stored
    # fine size (or, with no fine data, NCC >= FINE_NCC on FINE_BF of the coarse blocks) - a member's card in the creator's
    # layout with other numbers matched 20 of 22 blocks at 64x36 once moved and scaled onto it (2026-11-13)
    sp = np.flatnonzero((tu.sum(1) <= SPARSE_Q / view["nblocks"] * nv) & (nv >= Z_NV))    # (sparse: by share - a region has fewer blocks)
    fine = np.ones(P)
    for n in sp:
        fine[n] = _region_fine(fr[qi[n]:qi[n] + 1], regs[n], view, int(rj[n]), ncc[n], rq[n], rr[n], tu[n])
    e_pic = np.where(fine >= 1.0, e_pic, np.minimum(e_pic, fine))
    p = int(np.argmax(e_pic))
    out = {"e_pic": float(e_pic[p]), "pic": (int(Mu[p]), int(tu[p].sum()), int(M2d[p]), float(view["t0"][rj[p]])),
           "e_clip": 0.0, "clip": None, "region": tuple(float(v) for v in regs[p])}
    ok = np.flatnonzero(rich & (bf_q >= CLIP_BF) & (M2d >= Z_CLIP_M2D) & (nt >= Z_CLIP_NT) & (strong >= CLIP_STRONG_BF)
                        & (gate >= 1.0) & (fine >= 1.0) & (bf_u >= Z_CLIP_BFU))
    if not one and len(np.unique(qi[ok])) >= CLIP_N:
        uq = _unit(_highpass(_pictures(frames, vsize)))

        def same(a, b):                              # one crop for the whole clip
            ra, rb_ = regs[a], regs[b]
            return (abs(ra[3] / rb_[3] - 1) <= Z_SCALE_TOL and abs(ra[0] - rb_[0]) <= Z_POS_TOL
                    and abs(ra[1] - rb_[1]) <= Z_POS_TOL)
        best, best_sel, best_off = _clip_offsets(ok, qi, rj, times, view, bf_q, uq @ uq.T, same)
        if best:
            out["e_clip"] = best / CLIP_N
            out["clip"] = (best, best_off, float(np.median(bf_q[best_sel])))
            if out["e_clip"] >= out["e_pic"]:
                out["region"] = tuple(float(v) for v in regs[best_sel[0]])
    out["e"] = max(out["e_pic"], out["e_clip"])
    return out
