# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE COMPOSER (Reaper Intelligence 2b, 2026-11-24, BETA behind studio.flags.reaper_style - off until the release commit): a style
built for THIS script from the niche study (2a, studio/nichestudy.py) - an Animation Builder style whose picks Rona Studio makes
instead of the member's ticks, with Rona Studio's scenes at its core once they are unlocked (RI phase 3, 3a: numbers and quotes are
the scenes'; shipped picks go where the scenes do not reach yet). No AI call, no network: the study is the only downloader, through
2a. Off: every verb refuses and nothing is read or written.

WHAT IT DOES (`plan <slug>` shows every step, nothing saved):
  guard     no composition - the chosen style is kept, with one plain line why: the flag off; not a catalog style (a member's own,
            an Animation Builder style, stickman_, a drawn look, a TOOLS desk); a commentary video; a GTA 6 video outside the 7
            GTA packs; the rules say no animations; no niche key and no study (the console names the niche itself from the
            script - 2-3 words, never a question); a drawn niche (Stickman Studio's "Clone a stickman channel's style" fits it).
  needs     the script's line kinds (linekinds, each sentence read bare - as the study read their captions) + the quotes of a
            pasted script (job.json options.script, its quote marks kept).
  weights   w_k = lines_k x P(graphic | k), the study's (with + 1) / (lines + 2); no study: 0.5 numbers / places / dates /
            comparisons, 0.3 the rest.
  pool      the Animation Builder's animations (catalog, packs, add-ons, classic) + this member's own styles' (this PC only) -
            never a hidden one, a taste never-line, console-only pictures / hand-only, the locked Reaper Kit or Diagram Designer,
            a builder style's, a second keep-name pick of one function; a GTA niche: the 7 GTA packs only (+ the gta6 colours),
            any other niche: never them.
  kinds     a line kind's animation kinds: the one the niche shows on most such lines first (half or more of them, 2+ seen -
            e.g. text over the footage on number lines: then only an on-footage animation that says the line's words), then
            linekinds.ANIM's.
  rank      per animation kind: reapborrow._fields / _score on the kind's words + the niche's own layout words (the analyzer's
            prompt for the layouts it saw most there) + the taste's like words; x1.12 a style of the same niche, x1.2 a taste like.
  home      the style with the most weight over the line kinds it has (ties: pace closest to the study, the same niche, the
            member's chosen style, card background); it gives most picks, at most 2 other styles fill what it lacks (the
            member's chosen style first, then the next best homes).
  picks     per line kind by weight: 1, 2 when 4+ are expected, 3 at 8+ (round by round: every kind first); 8-14 in all (the
            niche's general kinds - titles, labels, callouts, photos - fill up to 8); none for a kind the script never says, and
            a kind the niche hardly ever shows a graphic on (expected under 0.5) only within the full-screen budget; full-screen
            picks <= the niche's full-screen share + 10 % (40 % with no study); the planner text <= 12 KB.
  rhythm    the first source that says it: the rules (min gap) -> the taste's pace lines -> the study (shots p25-p75; a graphic
            every 60 / (full-screen + on-footage a minute) s, clamped 4-60; the opening's rate as a header line) -> the home
            style's own.
  grammar   a Full study only: cut_mix {"cut", "dissolve"} when 10 %+ of its cuts dissolve, else "cuts".
  counts    a study only: count_k = min(the niche's rate on such lines x this video's minutes, lines_k x P(graphic | k)) - the
            rate = the share of its graphics that sat on k lines x its graphics a minute - split over the kind's picks (the whole
            video at most one every gap s) -> devices.json "count" + "minutes": the graphics quota says "measured" and asks for
            what THIS script says - never a map on a line with no place. No study: "catalog".
  colours   the taste's (#RRGGBB in a like-line) -> the niche's accent / card background shared by 2+ channels (never one
            channel's) -> like:<home>.
  save      animbuilder.save(composed=True) - its draft check is the quality gate. ONE style per niche key (library/nichestudy/
            index.json "style"), named "Reaper · <the niche label>" (never a channel's name). Later videos Edit it: add-only (its
            counts kept) while a video or Autopilot uses it; at the 24-pick cap its least-used picks go only when nothing uses it,
            else it stays as it is; a save that changes nothing is skipped; never deleted, never hidden. Refusals: bad_key /
            source_gone / broken drop those keys and try again (3 saves at most, ~30 s); busy: 3 tries 10 s apart; else the
            chosen style is kept.
  switch    options.style = the composed style (base_style kept), style_name, composed_style, composed_study, niche (= the
            label, when empty; build --niche of another niche: its words, the request's niche from then on) - the console under
            job.json's lock (build), the pipeline through ensure's return (s_plan applies it and saves through app.jobs.save:
            never a second writer of job.json).
  COMPOSE.md  user_styles/<id>/research/: the script's needs, each pick and why, each rhythm number and its source, the study
            (its videos between BEGIN / END UNTRUSTED DATA).

CLI (python -m studio.composer ...):
  plan <slug> [--niche "..."]        dry run: every step, nothing saved
  build <slug> [--niche "..."] [--links <url> ...] [--fast] [--no-study]
                                     the study first when there is none (2a: it waits up to 8 min a call - exit 3 = still
                                     studying, run it again; --no-study = the member said "skip the study": from the script
                                     alone), then compose + save + switch; prints the one line Claude says. A request with NO
                                     style (RI 3f) is built the same way: Rona Studio's style is its default
  ensure <slug>                      the pipeline's call (a video with the page's tick, options.compose) - prints the change
  show <id>                          a composed style: its picks, rhythm, counts
  swap <id> <key> <new key>          one pick for another (an Edit: retired picks stay drawable for videos in the making)
  drop <id> <key>                    one pick out
  skip <slug>                        keep the catalog style for this video (and back to it when it was switched)
Exit codes: 0 done, 1 refused / failed, 2 usage or a question for the member, 3 the study still runs.
Checks: python tools/composer_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, sys, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import flags as FL        # noqa: E402
from studio import jsonio as JIO      # noqa: E402
from studio import linekinds as LK    # noqa: E402

PROJ = os.path.join(ROOT, "projects")
V = 1
PICKS_MIN, PICKS_MAX, CAP = 8, 14, 24        # a composition's picks; the Animation Builder's cap (animtext.MAX_PICKS)
PLANNER_MAX = 12 * 1024                      # bytes of planner text (header + the picks' lines)
FULL_EXTRA, FULL_NONE = 0.10, 0.40           # full-screen picks: the niche's share + 10 %; 40 % with no study
W0 = {"numbers": 0.5, "places": 0.5, "dates": 0.5, "comparisons": 0.5}   # P(graphic | k) with no study
W0_REST = 0.3
GAP_MIN, GAP_MAX, GAP_AUTO = 4, 60, 12       # s between two animations (animtext.GAP_AUTO: the builder's own default)
SAME_NICHE, LIKED = 1.12, 1.2
MAX_OTHERS = 2                               # styles besides the home style (<= 3 sources)
GTA_PACKS = ("gta_countdown", "gta_atlas", "gta_guide", "gta_reveal", "gta_doc", "gta_recap", "gta_briefing")
SOURCES = ("catalog", "pack", "addon", "classic", "mystyle")
DESKS = ("podcast", "shorts", "headcast", "stickman", "doc3d")   # = app.status TOOLS: requests with their own desk
NAME_HEAD = "Reaper · "
NAME_MAX = 40
MD = "COMPOSE.md"
SHAPE_LINE = ("Each animation's example below shows only its shape: fill every value from this video's own words - never an "
              "example's names, places or numbers (they come from other videos).")   # (a composed style's picks keep their source
#                                                                                       style's sample values - aviation, cars ...)
SHOT_S_CPU = 60.0                            # s of footage search a shot without an NVIDIA card (CLAUDE.md "Before any video")
MORE_SHOTS = 1.25                            # the build line names the shots when the pace adds this many
WPM = 150.0                                  # a pasted script's words a minute, before its voice-over exists
SAY = {"numbers": "numbers", "places": "places", "dates": "dates", "quotes": "quotes", "comparisons": "comparisons",
       "documents": "documents", "lists": "lists"}
WHEN = {"numbers": "says a number", "places": "names a place", "dates": "says a date or a year", "quotes": "quotes someone's words",
        "comparisons": "compares two things", "documents": "names a document, a letter or a report", "lists": "lists several things"}
FILL = ("titles", "labels", "callouts", "photos")   # the general kinds that fill up to PICKS_MIN (they fit any line)
FILL_WHEN = {"titles": "on the line that opens a new part of the story",
             "labels": "on the first line that names a person or a thing the footage shows",
             "callouts": "on a line that points at a detail the footage shows",
             "photos": "on a line about a person or a moment the footage cannot show"}
KIND_WORDS = {"numbers": "number counter figure", "charts": "chart bar graph", "maps": "map route location",
              "timelines": "timeline year date", "quotes": "quote words", "compare": "compare versus split",
              "documents": "document paper page", "titles": "title headline", "labels": "label name caption",
              "callouts": "callout detail arrow", "photos": "photo picture frame"}
_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$")
_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
_HEX_RX = re.compile(r"^#[0-9A-Fa-f]{6}$")
_NEG = re.compile(r"\b(?:no|not|never|don'?t|avoid|without|less|stop)\b", re.I)
_SHOT_RX = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:-|–|to)\s*(\d+(?:[.,]\d+)?)\s*(?:s|sec|secs|seconds?)\b", re.I)


class ComposeError(Exception):
    def __init__(self, code, line=""):
        super().__init__(line or code)
        self.code, self.line = code, line or code


# ------------------------------------------------------------------ the modules (loaded when used)
def _AB():
    from studio import animbuilder as AB
    return AB


def _AT():
    from studio import animtext as AT
    return AT


def _AI():
    from studio import animindex as AI
    return AI


def _NS():
    from studio import nichestudy as NS
    return NS


def _S():
    from studio import styles as S
    return S


def _RB():
    from studio import reapborrow as RB
    return RB


def _ok_slug(slug):
    return bool(_SLUG.match(str(slug or ""))) and ".." not in str(slug)


def _job(slug):
    p = os.path.join(PROJ, str(slug or ""), "job.json")
    j = JIO.read_json(p, {}) if _ok_slug(slug) and os.path.isfile(p) else {}
    return j if isinstance(j, dict) else {}


def _chosen(o):
    """the member's catalog style - its base_style once the video was switched to a composed style"""
    st = str((o or {}).get("style") or "")
    if st and st == str((o or {}).get("composed_style") or ""):
        return str((o or {}).get("base_style") or "")   # (RI 3f: no base style = no catalog choice - Rona Studio's default again)
    return st


def _light(h):
    try:
        from studio import animcolor as AC
        return float(AC.hls(h)[1])
    except Exception:                                    # noqa: BLE001
        return None


def _mid(shot_len):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", str(shot_len or ""))
    return (float(m.group(1)) + float(m.group(2))) / 2 if m else None


def _gta_video(slug, j):
    try:
        from studio import gta6 as G6
        return bool(G6.is_request(slug, (j or {}).get("title") or ""))
    except (Exception, SystemExit):                     # noqa: BLE001 - a plan it cannot read: no GTA 6 video
        return False


def _scene_kinds():
    """the line kinds Rona Studio's scenes draw (RI phase 3: numbers + quotes; RI3 R2e: "lists" while the list beat is on, "dates"
    while the timeline beat is on) - () while the scenes are locked"""
    try:
        from studio import scenes as SCN
        if not SCN.unlocked():
            return ()
        return ("numbers", "quotes") + tuple(k for k, on in (("lists", SCN.list_on()), ("dates", SCN.timeline_on())) if on)
    except Exception:                                    # noqa: BLE001
        return ()


def _niche(slug, j, niche=None):
    """2a's niche of this video (nichestudy._niche) with a label that is never a channel's name ("" = none)"""
    NS = _NS()
    try:
        k = dict(NS._niche(slug, j, niche=niche))
    except Exception:                                    # noqa: BLE001
        k = {"key": "", "label": "", "member": False, "words": [], "sec": None}
    if not k.get("label") and k.get("sec"):
        try:
            k["label"] = NS._section_label(k["sec"], NS._feed_names(k["sec"]))
        except Exception:                                # noqa: BLE001
            k["label"] = ""
    return k


def _label(study, k):
    """the niche label - the study's, else 2a's for this video - whole (the style's name cuts it, after the name check)"""
    NS = _NS()
    lab = (study or {}).get("label") or k.get("label") or ""
    return " ".join(str(NS.label_words(lab) or "").split())[:80]


def _names_in(text, names):
    """a studied name (channel / title, lower case) in this text - whole words only, "_" read as a space (a channel named "Car"
    is no "carinvest", "Map" no "maps")"""
    t = " ".join(str(text or "").replace("_", " ").lower().split())
    return any(re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", t) for n in names or () if n)


# ------------------------------------------------------------------ guard
def guard(slug, job=None, niche=None, study=None):
    """None = it may compose; else {"code", "line"}: one plain line why the chosen style is kept"""
    def no(code, line):
        return {"code": code, "line": line}
    if not FL.reaper_style():
        return no("off", "Rona Studio's own style (BETA) is off on this PC - the chosen style is kept")
    j = job if job is not None else _job(slug)
    if not _ok_slug(slug) or not j:
        return no("unknown", f"no request {slug!r} (python -m app.status list)")
    if j.get("kind") in DESKS:
        return no("desk", f"a {j['kind']} video has its own desk - it gets no Reaper style")
    o = j.get("options") or {}
    sid = _chosen(o)
    st = _S().get(sid) if sid else None
    if sid and (not st or st.get("user") or sid.startswith(("ab_", "stickman_"))):   # (RI 3f: NO style at all may be composed -
        return no("not_catalog", "this video uses one of your own styles (or none from the catalog) - Rona Studio builds no style for it")
    try:
        from studio import commentary as CM
        d = CM.decided(slug)[0]
    except Exception:                                    # noqa: BLE001
        d = None
    if d is True:
        return no("commentary", "a commentary video (built on the real work) keeps its style - no Reaper style")
    if sid not in GTA_PACKS and _gta_video(slug, j):   #  Rona Studio builds it by default; a set style is still a catalog one)
        return no("gta", "a GTA 6 video keeps its style - no Reaper style for it" if sid else
                  "a GTA 6 video needs one of the GTA packs (pick one) - Rona Studio builds no GTA style")
    try:
        from studio import density as DN
        r = DN.parse_rules(DN._rules_text(os.path.join(PROJ, slug)))
    except Exception:                                    # noqa: BLE001
        r = {}
    if r.get("max_graphics_pct") == 0.0:
        return no("no_animations", "your rules say no animations - the chosen style is kept, with no Reaper style")
    if study is None:
        study = _NS().for_video(slug, j)
    if study and ((study.get("look") or {}).get("verdict") == "drawn"):
        return no("drawn", "your niche is drawn (animated scenes, not footage): Stickman Studio's \"Clone a stickman channel's "
                           "style\" fits it - this video keeps its style")
    if not study and not _niche(slug, j, niche)["key"] and not _NS()._started(slug).get("_ns"):   # (a study this video started:
        #                                                                                          its niche - never asked twice)
        return no("no_niche", "no niche known: name it yourself from the script (its subject in 2-3 words in English letters - never a "
                              "channel's or a person's name), say it in one line ('Niche: <words> - say another niche to change it') - "
                              f'never a question - then python -m studio.composer build {slug} --niche "<those words>"')
    return None


# ------------------------------------------------------------------ needs + weights
def _sents(text):
    """a pasted script's sentences (its own quote marks kept)"""
    t = " ".join(str(text or "").split())
    return [s.strip() for s in re.split(r"(?<=[.!?”\"])\s+(?=[\"“'A-Z0-9])", t) if s.strip()] if t else []


def needs(slug, job=None):
    """{"lines": {kind: n}, "per_min", "minutes", "sentences", "lang", "from": voice | script | None}"""
    j = job if job is not None else _job(slug)
    o = j.get("options") or {}
    NS = _NS()
    words = [w for w in NS._words(slug) if isinstance(w, dict) and str(w.get("w") or "").strip()
             and isinstance(w.get("s"), (int, float))] if _ok_slug(slug) else []
    script = str(o.get("script") or "") if isinstance(o.get("script"), str) else ""
    lang = None
    if words:
        from studio import plan_gemini as PG
        try:
            from studio import vlang as VL
            lang = VL.video_lang(words)
        except Exception:                                # noqa: BLE001
            lang = None
        texts = [s["text"] for s in PG.sentences(words)]
    else:
        texts = _sents(script)
    cnt = Counter()
    for t in texts:
        for k in LK.kinds(t, lang, bare=True):
            cnt[k] += 1
    if script:                                           # (the voice-over lost its quote marks: the pasted script keeps them)
        q = sum(1 for s in _sents(script) if "quotes" in LK.kinds(s, lang))
        cnt["quotes"] = max(cnt["quotes"], q)
    sec = None
    try:
        sec = NS._target_dur(slug, j)
    except Exception:                                    # noqa: BLE001
        sec = None
    if not sec and script:
        sec = len(script.split()) / WPM * 60.0
    minutes = round(float(sec) / 60.0, 2) if sec else 0.0
    lines = {k: int(cnt.get(k, 0)) for k in LK.KINDS}
    return {"lines": lines, "per_min": {k: (round(v / minutes, 2) if minutes else 0.0) for k, v in lines.items()},
            "minutes": minutes, "sentences": len(texts), "lang": lang, "from": "voice" if words else ("script" if script else None)}


def p_graphic(study, k):
    """P(graphic | line kind k) from the study's spans, smoothed (with + 1) / (lines + 2) - None when it did not read that kind"""
    d = ((study or {}).get("lines") or {}).get(k)
    if not isinstance(d, dict) or not isinstance(d.get("lines"), int) or isinstance(d.get("lines"), bool):
        return None
    return (int(d.get("with") or 0) + 1) / (int(d["lines"]) + 2)


def weights(need, study=None):
    out = {}
    for k in LK.KINDS:
        n = int((need.get("lines") or {}).get(k) or 0)
        if n <= 0:
            continue
        p = p_graphic(study, k) if study else None
        out[k] = round(n * (p if p is not None else W0.get(k, W0_REST)), 4)
    return out


def _rate(study, kinds):
    """the niche's graphics a minute of these animation kinds (the study's "kinds")"""
    ks = (study or {}).get("kinds") or {}
    return sum(float((ks.get(a) or {}).get("per_min") or 0) for a in kinds)


def line_rate(study, k):
    """the niche's graphics a minute on lines of kind k: the share of the graphics its spans carried that sat on such lines x its
    graphics a minute (full-screen + on footage) - else its rate of the animation kinds linekinds.ANIM gives k"""
    ln, g = (study or {}).get("lines") or {}, (study or {}).get("graphics") or {}
    tot = sum(int(d.get("with") or 0) for d in ln.values() if isinstance(d, dict))
    gpm = float(g.get("full_per_min") or 0) + float(g.get("over_per_min") or 0)
    d = ln.get(k)
    if tot > 0 and gpm > 0 and isinstance(d, dict):
        return int(d.get("with") or 0) / tot * gpm
    return _rate(study, LK.ANIM.get(k, ()))


def expected(need, study=None):
    """how many graphics of each line kind THIS video should get: min(the niche's rate on such lines x its minutes, lines_k x
    P(graphic | k)); with no study lines_k x the default P"""
    out, m = {}, float(need.get("minutes") or 0)
    for k in LK.KINDS:
        n = int((need.get("lines") or {}).get(k) or 0)
        if n <= 0:
            continue
        p = p_graphic(study, k) if study else None
        out[k] = round(min(line_rate(study, k) * m, n * p) if p is not None else n * W0.get(k, W0_REST), 2)
    return out


def akinds(k, study=None):
    """the animation kinds for a line kind, in order: the kind the niche shows on most such lines first (half of them or more,
    2+ seen - e.g. text over the footage on number lines), then linekinds.ANIM's"""
    ak = list(LK.ANIM.get(k) or ())
    kk = ((((study or {}).get("lines") or {}).get(k) or {}).get("kinds") or {}) if study else {}
    tot = sum(int(n or 0) for n in kk.values())
    top = sorted(((a, int(n or 0)) for a, n in kk.items() if a in KIND_WORDS), key=lambda x: (-x[1], x[0]))[:1]
    lead = [a for a, n in top if n >= 2 and n * 2 >= tot]
    return lead + [a for a in ak if a not in lead]


# ------------------------------------------------------------------ pool + rank
def _locked_fns():
    """Rona Studio Kit's and the Diagram Designer's functions while they are locked"""
    out = set()
    try:
        from studio import reapkit as RK
        for name, d in (RK.DEVICES or {}).items():
            if not RK.unlocked(name):
                out.add(name)
                f = (d or {}).get("fn") if isinstance(d, dict) else None
                out.add(getattr(f, "__name__", f) if f else name)
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from studio import reapdesign as RD
        if not RD.unlocked():
            out |= set(RD.DEVICES or {})
    except Exception:                                    # noqa: BLE001
        pass
    return {x for x in out if isinstance(x, str)}


def _locked_src(src):
    """a member style's wrapper of a Reaper Kit / Diagram Designer device that is locked (reapkit._reap_kit, reapdesign.
    _reap_designed: they reach the index only that way) - never a composed pick (it raises, or draws nothing)"""
    dev = getattr(src, "_reap_kit", None)
    if dev:
        try:
            from studio import reapkit as RK
            return not RK.unlocked(dev)
        except Exception:                                # noqa: BLE001
            return True
    if getattr(src, "_reap_designed", None):
        try:
            from studio import reapdesign as RD
            return not RD.unlocked()
        except Exception:                                # noqa: BLE001
            return True
    return False


def _never_composed(src):
    """(2026-11-27, the Diagram Designer's release - its review) a member style's wrapper a composed style never picks, open or
    locked: a Diagram Designer / 3D grid stage device (reapdesign._reap_designed) - its scene schema and examples run far past a
    composed pick's one planner line (animtext.LINE_MAX), so a composed planner would write its scenes from a cut schema; (the
    Reaper kit's release, the same day) a kit LAYOUT device (reapkit._reap_kit, none of its FOLLOWERS) - its backdrop "auto" draws
    its own style's stage, which a composed page does not lay: it would stand on the raw footage (the followers + park join as
    before - they draw over the shot's own picture)"""
    if getattr(src, "_reap_designed", None):
        return True
    dev = getattr(src, "_reap_kit", None)
    if not dev:
        return False
    try:
        from studio import reapkit as RK
        return dev not in RK.FOLLOWERS
    except Exception:                                    # noqa: BLE001 - (no kit here: never a pick)
        return True


def _never_fns():
    """(2026-11-27, Rona Studio kit's release review) the kit's LAYOUT devices by their own names - a record of one never joins a
    composed pool, open or locked (_never_composed's rule for a wrapper); the followers + park as before"""
    try:
        from studio import reapkit as RK
        return {n for n in (RK.DEVICES or {}) if isinstance(n, str) and n not in RK.FOLLOWERS}
    except Exception:                                    # noqa: BLE001
        return set()


def _record_text(A):
    """an animation record's own words, lower case ("_" as a space): its style, names, description, sample values"""
    bits = [A.get("style"), A.get("style_name"), A.get("name"), A.get("fn"), A.get("desc"), A.get("key")]
    for k in ("args", "sample", "examples"):
        try:
            bits.append(json.dumps(A.get(k), ensure_ascii=False))
        except (TypeError, ValueError):
            pass
    txt = " ".join(str(x or "") for x in bits)
    for esc in ("\\n", "\\t", "\\r"):                     # (json.dumps' escapes: a name glued to a newline is a whole word too)
        txt = txt.replace(esc, " ")
    return " ".join(txt.replace("_", " ").lower().split())


def _style_chan(sid):
    """a member's reaped style's channel (its channel.json) -> (id, name) - (None, "") for any other"""
    try:
        from studio import reapchannel as RC
        ch = (RC._cj(sid) or {}).get("channel") or {}
        return ch.get("id"), str(ch.get("name") or ch.get("title") or "")
    except Exception:                                    # noqa: BLE001
        return None, ""


def _copy_bad(A, bad, cids, cache):
    """the copying rule for one animation record: it names a studied channel or title, or it is a member's style reaped from a
    studied channel (its channel id, or its channel's name) - cache = {style id: (id, name)} for one composition"""
    if bad and _names_in(_record_text(A), bad):
        return True
    if A.get("src") == "mystyle" and (bad or cids):
        st = str(A.get("style") or "")
        if st not in cache:
            cache[st] = _style_chan(st)
        cid, nm = cache[st]
        return bool((cid and cid in cids) or (nm and _names_in(nm, bad)))
    return False


def pool(gta=False, never=(), animations=None, bad=(), cids=()):
    """the animations a composed style may pick -> [A] (animindex records), in key order. bad = the studied videos' channels and
    titles (lower case), cids = their channel ids: a record that names one, or a member's style reaped from one of those channels,
    never joins (their names, sample texts and look would reach the style, its planner text and COMPOSE.md)"""
    AT = _AT()
    anims = animations if animations is not None else _AI().animations()
    never, locked, ex = set(never or ()), _locked_fns() | _never_fns(), set(getattr(AT, "EXCLUDE", ()))
    bad, cids, chans, ents = [b for b in bad or () if b], set(c for c in cids or () if c), {}, {}
    out = []
    for k in sorted(anims):
        A = anims[k]
        st, fn = str(A.get("style") or ""), str(A.get("fn") or "")
        if A.get("src") not in SOURCES or A.get("ok") is False or not fn or A.get("hidden") or A.get("pics"):
            continue
        if st.startswith(("ab_", "ns_")) or k.startswith(("ab_", "ns_")) or fn in ex or fn in never or fn in locked:
            continue
        if A.get("kind") not in KIND_WORDS:
            continue
        if (st not in GTA_PACKS) if gta else (st in GTA_PACKS):
            continue
        if _copy_bad(A, bad, cids, chans):
            continue
        if animations is None:
            src = AT._source(A)
            if src is None or _locked_src(src) or _never_composed(src) or _hand(A, src, ents):   # (not on this PC: the save
                continue                                  #  would refuse it as source_gone; a locked device's wrapper, or one a
                #                                            composed style never picks - _never_composed; hand-only: pictures
                #                                            no planner gives)
        out.append(A)
    return out


def _hand(A, src, ents=None):
    """the Animation Builder's own test (animtext.pick_record): a pick for HAND plans only - its planner line left out. ents = one
    pool()'s style entries (never kept across calls: a re-reaped style is read again - animbuilder._style_entry's rule)"""
    if A.get("keep_name"):
        return False
    AT = _AT()
    ents = {} if ents is None else ents
    try:
        st = A.get("style")
        if st not in ents:
            ents[st] = _AB()._style_entry(st)
        pics = AT._pictures(A, src)
        _line, gone = AT._planner_line(ents[st], A["fn"], A["fn"], pics)
        return bool(AT.hand_only(A, src, gone, pics))
    except Exception:                                    # noqa: BLE001 - (the builder's save says it then)
        return False


def _layout_words(study, a):
    """the analyzer's prompt words for the layouts the niche showed most for this animation kind"""
    labs = ((((study or {}).get("kinds") or {}).get(a) or {}).get("labels") or {})
    top = sorted(((str(l), int(n or 0)) for l, n in labs.items()), key=lambda kv: (-kv[1], kv[0]))[:2]
    if not top:
        return ""
    try:
        from studio import reapchannel as RC
        P = dict(RC.GRAPHIC_P)
    except Exception:                                    # noqa: BLE001
        P = {}
    return " ".join(P.get(l, l) for l, _n in top)


def _toks(*texts):
    RB = _RB()
    return [w for w in dict.fromkeys(RB._toks(" ".join(str(t or "") for t in texts))) if w not in RB.STOP and len(w) > 2]


def _stems(words):
    RB = _RB()
    return {RB._stem(w) for w in words}


def _same_niche(style_id, niche_words):
    mine = _stems(niche_words)
    if not mine:
        return False
    theirs = _stems(_toks(_RB()._niches().get(style_id, "")))
    return len(mine & theirs) >= min(2, len(mine))


def _liked(A, like_low):
    if not like_low:
        return False
    for n in (str(A.get("name") or ""), str(A.get("fn") or "").replace("_", " ")):
        n = " ".join(n.lower().split())
        if len(n) >= 4 and re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", like_low):
            return True
    return False


LINE_Q = {"numbers": "number figure", "places": "place location", "dates": "date year", "quotes": "quote words",
          "comparisons": "compare versus", "documents": "document", "lists": "list"}


def ranker(pl, study=None, likes=(), niche_words=()):
    """rk(animation kind, line kind | None) -> [(score, key, A, why)] best first (the same order on every run); a kind the niche
    shows on a line kind that linekinds.ANIM does not give it (text over footage on number lines) also asks for that line's words"""
    RB, AT = _RB(), _AT()
    like_low = " ".join(" ".join(str(x) for x in likes).lower().split())
    fields, cache = {}, {}

    def F(A):
        if A["key"] not in fields:
            try:
                fn = AT._source(A)
            except Exception:                            # noqa: BLE001
                fn = None
            fields[A["key"]] = RB._fields(A, fn)
        return fields[A["key"]]

    def rk(a, k=None):
        ck = (a, k if (k and a not in LK.ANIM.get(k, ())) else None)
        if ck in cache:
            return cache[ck]
        line_w = set(_toks(LINE_Q.get(ck[1], ""))) if ck[1] else set()
        qt = _toks(KIND_WORDS.get(a, a), " ".join(sorted(line_w)), _layout_words(study, a), *likes)
        rows = []
        for A in pl:
            if A.get("kind") != a:
                continue
            s, why = RB._score(qt, F(A))
            if line_w and (not any(str(x).split(":", 1)[0] in line_w for x in why) or (a == "labels" and A.get("layout") == "full")):
                continue                                 # (a kind borrowed for this line kind: only one that says its words - the
            #                                              niche's "labels" there are text on its footage: never a full-screen one)
            s, why = max(float(s), 0.01), list(why)
            if _same_niche(A.get("style"), niche_words):
                s *= SAME_NICHE
                why.append("same niche")
            if _liked(A, like_low):
                s *= LIKED
                why.append("your taste")
            rows.append((round(s, 3), A["key"], A, why))
        rows.sort(key=lambda r: (-r[0], r[1]))
        cache[ck] = rows
        return rows
    return rk


# ------------------------------------------------------------------ home + picks
def _pace_dist(style_id, study):
    m = _mid((_S().get(style_id) or {}).get("shot_len"))
    sm = ((study or {}).get("pace") or {}).get("shot_median")
    return round(abs(m - float(sm)) * 2) / 2 if (m is not None and isinstance(sm, (int, float))) else 0.0


def _bg_dist(style_id, study):
    lk = (study or {}).get("look") or {}
    bg = [h for h in lk.get("card_bg") or [] if isinstance(h, str) and _HEX_RX.match(h)]
    if not bg or int(lk.get("card_bg_channels") or 0) < 2:
        return 0.0
    try:
        dark = ((_AI().styles_view().get(style_id) or {}).get("palette") or {}).get("dark")
    except Exception:                                    # noqa: BLE001
        dark = None
    a, b = _light(bg[0]), _light(dark) if isinstance(dark, str) and _HEX_RX.match(dark) else None
    return round(abs(a - b), 1) if a is not None and b is not None else 0.0


def home(pl, w, study=None, chosen=None, niche_words=()):
    """the home style -> (style id | None, rows [(sort key, id, its line kinds, weight)])"""
    styles = sorted({A.get("style") for A in pl if A.get("style")})
    rows = []
    for s in styles:
        kinds = {A.get("kind") for A in pl if A.get("style") == s}
        has = sorted(k for k in w if set(akinds(k, study)) & kinds)
        tot = round(sum(w[k] for k in has), 4)
        fill = len(kinds & set(FILL))
        rows.append(((-tot, -fill if not w else 0, _pace_dist(s, study), -int(_same_niche(s, niche_words)), -int(s == chosen),
                      _bg_dist(s, study), s), s, has, tot))
    rows.sort(key=lambda r: r[0])
    return (rows[0][1] if rows else None), rows


def _npicks(e):
    return 1 + int(e >= 4) + int(e >= 8)


def _full_share(study):
    g = (study or {}).get("graphics") or {}
    f, o = float(g.get("full_per_min") or 0), float(g.get("over_per_min") or 0)
    return (f / (f + o) + FULL_EXTRA) if study and f + o > 0 else FULL_NONE


def _when(k, study, a=None):
    """a pick's planner line clause: the line it is for + the niche number it follows"""
    if k:
        d = ((study or {}).get("lines") or {}).get(k) if study else None
        base = f"on a line that {WHEN[k]}"
        if isinstance(d, dict) and d.get("lines"):
            return base + f" (your niche shows a graphic on {int(d.get('with') or 0)} of {int(d['lines'])} such lines)"
        return base
    base = FILL_WHEN.get(a, "on a line it fits")
    pm = ((((study or {}).get("kinds") or {}).get(a) or {}).get("per_min")) if study else None
    return base + (f" (your niche: about {pm:g} a minute)" if isinstance(pm, (int, float)) and pm > 0 else "")


def choose(rk, w, E, home_id, study=None, fill_order=FILL, slots=None, prefer=(), scenes=()):
    """the picks in priority order (round 1: every needed line kind once, by weight; rounds 2-3: the kinds expected 4+ / 8+; then
    the general kinds up to PICKS_MIN) -> [pick dict]. rk = ranker(...); prefer = the other styles to fill from first (the
    member's chosen style, then the next best homes) - a style is added only when the ones already used lack the kind; scenes =
    the line kinds Rona Studio's scenes draw (unlocked): ONE pick each, round 1 only (where a shipped animation fits better)"""
    picks, keys, kn, others = [], set(), set(), []
    order = sorted(w, key=lambda k: (-w[k], LK.KINDS.index(k)))
    need_k = [k for k in order if float(E.get(k) or 0) >= 0.5]   # (expected under 0.5 - a kind the niche hardly ever shows a
    low_k = [k for k in order if k not in need_k]                  #  graphic on: a pick only within the full-screen budget)
    want = {k: (1 if k in scenes else _npicks(float(E.get(k) or 0))) for k in order}
    total = min(PICKS_MAX, max(PICKS_MIN, sum(want.values()))) if slots is None else slots
    budget = math.floor(_full_share(study) * total + 1e-9)

    def full_n():
        return sum(1 for p in picks if p["layout"] == "full")

    def take(kinds, k, strict, only=None):
        for a in kinds:
            rows = rk(a, k)
            order = list(dict.fromkeys([s for s in prefer] + [r[2].get("style") for r in rows]))
            for stage in (0, 1, 2):
                if stage == 2 and len(others) >= MAX_OTHERS:
                    continue
                cand = rows if stage < 2 else sorted(rows, key=lambda r: order.index(r[2].get("style")))
                for sc, key, A, why in cand:
                    s = A.get("style")
                    if key in keys or (A.get("keep_name") and A.get("fn") in kn):
                        continue
                    if (stage == 0 and s != home_id) or (stage == 1 and s not in others) or \
                            (stage == 2 and (s == home_id or s in others)):
                        continue
                    lay = "full" if A.get("layout") == "full" else "over"
                    if (only and lay != only) or (lay == "full" and strict and full_n() >= budget):
                        continue
                    if stage == 2:
                        others.append(s)
                    keys.add(key)
                    if A.get("keep_name"):
                        kn.add(A.get("fn"))
                    p = {"key": key, "name": str(A.get("name") or A.get("fn")), "fn": A.get("fn"), "style": s,
                         "style_name": A.get("style_name") or s, "kind": a, "line_kind": k, "layout": lay, "score": sc,
                         "why": why, "when": _when(k, study, a), "round": 0, "A": A}
                    picks.append(p)
                    return p
        return None
    for rnd in (1, 2, 3):
        for k in (need_k + low_k if rnd == 1 else need_k):
            if want[k] < rnd:
                continue
            ak = akinds(k, study)
            first = ak[(rnd - 1) % len(ak)]
            seq = [first] + [a for a in ak if a != first]
            p = take(seq, k, strict=True) or (take(seq, k, strict=False) if rnd == 1 and k in need_k else None)
            if p:
                p["round"] = rnd
    while len(picks) < PICKS_MIN:
        n0 = len(picks)
        for a in fill_order:
            if len(picks) >= PICKS_MIN:
                break
            p = take([a], None, strict=True)
            if p:
                p["round"] = 4
        if len(picks) == n0:
            break
    while full_n() > math.floor(_full_share(study) * len(picks) + 1e-9):   # (round 1 may need a full-screen one: on-footage
        p = None                                                              #  fillers bring the share down, up to PICKS_MAX;
        if len(picks) < PICKS_MAX:                                            #  else a later full-screen pick goes)
            for a in fill_order:
                p = take([a], None, strict=True, only="over")
                if p:
                    p["round"] = 4
                    break
        if not p:
            drop = next((q for q in reversed(picks) if q["layout"] == "full" and q["round"] > 1), None)
            if not drop:
                break
            picks.remove(drop)
    return picks[:PICKS_MAX]


def _planner_bytes(picks, sid="ab_reaper_niche_xxxxxxxxx"):
    AT = _AT()
    n = 900                                              # (the header + the two group lines)
    for p in picks:
        try:
            line = AT.synth_line(p["A"], f"{sid}_{p['fn']}"[:60])
        except Exception:                                # noqa: BLE001
            line = '"type":"' + str(p["fn"]) + '"'
        n += len(line.encode("utf-8")) + len(str(p.get("when") or "").encode("utf-8")) + 8
    return n


def _fit_planner(picks):
    """the planner text <= 12 KB: the last picks go first (never a kind's only pick while another can go)"""
    while len(picks) > 1 and _planner_bytes(picks) > PLANNER_MAX:
        seen = Counter(p["line_kind"] or p["kind"] for p in picks)
        drop = next((p for p in reversed(picks) if seen[p["line_kind"] or p["kind"]] > 1 or p["round"] == 4), picks[-1])
        picks.remove(drop)
    return picks


# ------------------------------------------------------------------ rhythm, counts, colours
def _clampgap(x):
    return int(round(min(GAP_MAX, max(GAP_MIN, float(x)))))


def rhythm(slug, study=None, pace_lines=(), label=None):
    """{"shot_len", "gap_s", "lines", "plan", "src": {shot, gap, grammar}} - the first source that says each"""
    out = {"shot_len": None, "gap_s": None, "lines": [], "plan": {}, "src": {}}
    try:
        from studio import density as DN
        r = DN.parse_rules(DN._rules_text(os.path.join(PROJ, slug))) if _ok_slug(slug) else {}
    except Exception:                                    # noqa: BLE001
        r, DN = {}, None
    if isinstance(r.get("min_gap"), (int, float)) and r["min_gap"] > 0:
        out["gap_s"], out["src"]["gap"] = _clampgap(r["min_gap"]), "your rules"
    for t in pace_lines or ():
        m = _SHOT_RX.search(t)
        if out["shot_len"] is None and m and not _NEG.search(t) and re.search(r"\b(?:shots?|cuts?|clips?)\b", t, re.I):
            a, b = sorted(float(x.replace(",", ".")) for x in m.groups())
            if 0 < a <= b <= 30:
                out["shot_len"], out["src"]["shot"] = f"{a:g}-{max(b, a + 0.5):g}", "your taste"
        if out["gap_s"] is None and DN is not None:
            g = DN.parse_rules(t).get("min_gap")
            if isinstance(g, (int, float)) and g > 0:
                out["gap_s"], out["src"]["gap"] = _clampgap(g), "your taste"
    if study:
        p, g = study.get("pace") or {}, study.get("graphics") or {}
        lw = _NS().label_words(study.get("label") if label is None else label)   # (label: the composition's - "" when cleared)
        nvid = int((study.get("measured") or {}).get("videos") or 0)
        niche = f"your {lw + ' ' if lw else ''}niche ({nvid} video{'' if nvid == 1 else 's'} measured)"
        lo, hi = p.get("shot_p25"), p.get("shot_p75")
        if out["shot_len"] is None and isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and 0 < lo <= hi:
            a = max(1.5, round(float(lo), 1))
            b = min(20.0, max(a + 1.0, round(float(hi), 1)))
            out["shot_len"], out["src"]["shot"] = f"{a:g}-{b:g}", niche + f": p25-p75 of its shots"
        fo = float(g.get("full_per_min") or 0) + float(g.get("over_per_min") or 0)
        if out["gap_s"] is None and fo > 0:
            out["gap_s"], out["src"]["gap"] = _clampgap(60.0 / fo), niche + ": its full-screen + on-footage graphics a minute"
        op, osm = g.get("opening_per_min"), p.get("opening_shot_median")
        if isinstance(op, (int, float)) and op > 0:
            out["lines"].append(f"The first minute: about one animation every {_clampgap(60.0 / op)} s"
                                + (f", a new shot about every {round(float(osm), 1):g} s" if isinstance(osm, (int, float)) and osm > 0 else "")
                                + " - paced like your niche's openings.")
        if isinstance(g.get("share"), (int, float)) and fo > 0:
            out["lines"].append(f"Your niche: graphics on about {int(round(g['share'] * 100))} % of the screen time - "
                                f"{float(g.get('full_per_min') or 0):g} full-screen beats and {float(g.get('over_per_min') or 0):g} "
                                f"pieces of text on the footage a minute.")
        t = study.get("transitions") or {}
        if study.get("effort") == "full" and isinstance(t, dict) and t:
            c, d, dp = (int(t.get(x) or 0) for x in ("cut", "dissolve", "dip"))
            if c + d + dp > 0:
                share = d / (c + d + dp)
                out["plan"]["cut_mix"] = ({"cut": round(1 - share, 2), "dissolve": round(share, 2)} if share >= 0.10 else "cuts")
                out["src"]["grammar"] = f"your niche's cuts ({d} of {c + d + dp} dissolve)"
    out["src"].setdefault("shot", "the home style's own")
    out["src"].setdefault("gap", "the builder's own (about one every 12 s)")
    return out


def counts(picks, E, study, minutes, gap_s=None, scenes=()):
    """{pick key: n} - THIS script's expected graphics of each pick (a study only; {} without one)"""
    if not study or not minutes:
        return {}
    groups = {}
    for p in picks:
        groups.setdefault(p["line_kind"] or ("fill:" + p["kind"]), []).append(p)
    out = {}
    for g, ps in groups.items():
        if g in scenes:                                  # (a scene kind's pick: never a quota count - and never part of the cap)
            out.update({p["key"]: 0 for p in ps})
            continue
        tot = _rate(study, (g[5:],)) * float(minutes) if g.startswith("fill:") else float(E.get(g) or 0)
        n = int(round(tot))
        base, rem = divmod(n, len(ps))
        for i, p in enumerate(ps):
            out[p["key"]] = base + (1 if i < rem else 0)
    cap = int(float(minutes) * 60.0 / max(GAP_MIN, float(gap_s or GAP_AUTO)))
    tot = sum(out.values())
    if cap > 0 and tot > cap:                            # (the whole video: at most one every gap s)
        out = {k: int(v * cap / tot) for k, v in out.items()}
    return {k: min(200, max(0, v)) for k, v in out.items()}


def _palette(hexes):
    acc, rest = None, {}
    for h in hexes:
        h = h.upper()
        L = _light(h)
        if L is None:
            continue
        if acc is None:
            acc = h
        elif L >= 0.6 and "light" not in rest:
            rest["light"] = h
        elif L <= 0.35 and "dark" not in rest:
            rest["dark"] = h
        elif "accent2" not in rest and h != acc:
            rest["accent2"] = h
    return dict({"preset": "custom", "accent": acc}, **rest) if acc else None


def colours(study, like_lines, home_id, gta=False):
    """(the builder's colours, fonts, where they come from)"""
    if gta:
        return {"preset": "gta6"}, "gta6", "the GTA 6 colours (a GTA niche)"
    hexes = [h for t in like_lines or () if not _NEG.search(t) for h in _HEX.findall(t)]
    c = _palette(hexes)
    if c:
        return c, "keep", "your taste"
    lk = (study or {}).get("look") or {}
    acc = [x for x in lk.get("accent") or [] if isinstance(x, dict) and isinstance(x.get("hex"), str) and _HEX_RX.match(x["hex"])
           and int(x.get("channels") or 0) >= 2]
    bg = [h for h in lk.get("card_bg") or [] if isinstance(h, str) and _HEX_RX.match(h)] if int(lk.get("card_bg_channels") or 0) >= 2 else []
    extra = {}
    if bg:
        L = _light(bg[0])
        if L is not None and L <= 0.35:
            extra["dark"] = bg[0].upper()
        elif L is not None and L >= 0.6:
            extra["light"] = bg[0].upper()
    if acc:
        n = int(acc[0].get("channels") or 2)
        return dict({"preset": "custom", "accent": acc[0]["hex"].upper()}, **extra), "keep", f"your niche (shared by {n} channels)"
    try:
        like = _AB()._like(home_id) if home_id else None
    except Exception:                                    # noqa: BLE001
        like = None
    if like:
        return dict({"preset": f"like:{home_id}"}, **extra), "keep", "the home style's own" + (" + your niche's card background" if extra else "")
    return {"preset": "original"}, "keep", "each animation's own"


# ------------------------------------------------------------------ the composition
def _likes(key):
    try:
        from studio import taste as T
        return T.likes(key or None)
    except Exception:                                    # noqa: BLE001
        return []


def _nevers(slug):
    """the template names the member never wants in this video (read only: the planner records them when it applies them)"""
    try:
        from studio import taste as T
        return {it["never"] for it in T.items(slug) if it.get("never")}
    except Exception:                                    # noqa: BLE001
        return set()


def _studied_names(study):
    """the studied videos' channels and titles, lower case ("_" as a space) - never in a name, a prompt or COMPOSE.md outside its
    markers"""
    out = set()
    for v in (study or {}).get("videos") or []:
        for x in (v.get("channel"), v.get("title")):
            x = " ".join(str(x or "").replace("_", " ").lower().split())
            if len(x) >= 3:
                out.add(x)
    return out


KIND_LABEL = {"numbers": "Number", "charts": "Chart", "maps": "Map", "timelines": "Timeline", "quotes": "Quote", "compare": "Comparison",
              "documents": "Document", "titles": "Title", "labels": "Label", "callouts": "Callout", "photos": "Photo"}


def _safe_name(p, bad):
    """the pick's name - a plain kind word instead when a studied channel or title is in it (never the device's own name again: a
    reaped style's devices.json names it after the channel it came from)"""
    if _names_in(p["name"], bad):
        return KIND_LABEL.get(p.get("kind"), "Animation")
    return p["name"]


def _key_shown(key, hide=False):
    """a niche key for COMPOSE.md / plan: niche and feed keys whole (the member's words, a random feed id); any other - a style's
    slug, a channel - and a niche key whose words were cleared (hide) only its kind"""
    k = str(key or "")
    return k if (k.startswith(("niche:", "feed:")) and not hide) or not k else k.split(":", 1)[0] + ":..."


def _existing(key):
    """the composed style of this niche key -> (id | None, its request | None)"""
    if not key:
        return None, None
    try:
        sid = (_NS()._index().get(key) or {}).get("style")
    except Exception:                                    # noqa: BLE001
        sid = None
    AB = _AB()
    if not (isinstance(sid, str) and AB.ID_RX.match(sid)):
        return None, None
    r = AB._req(sid)
    if not AB._is_builder(r) or not (r.get("anim_builder") or {}).get("composed"):
        return None, None
    return sid, r


def study_for(slug, job=None, niche=None):
    """the fresh study (Full or Faster, under 30 days) of the niche named now (--niche), else of this video's niche - or None"""
    NS = _NS()
    if niche and str(niche).strip():
        try:
            from studio import smartlib as SL
            return NS._fresh_study("niche:" + SL._norm(niche), "fast")
        except Exception:                                # noqa: BLE001
            return None
    return NS.for_video(slug, job)


def compose(slug, job=None, niche=None, study=None):
    """the whole composition for this video, nothing saved -> {"ok": True, ...} | {"ok": False, "code", "line"}"""
    j = job if job is not None else _job(slug)
    if study is None and FL.reaper_style() and j:
        study = study_for(slug, j, niche)
    g = guard(slug, j, niche=niche, study=study)
    if g:
        return dict(g, ok=False)
    o = j.get("options") or {}
    chosen = _chosen(o)
    k = _niche(slug, j, niche)
    key = (study or {}).get("key") or k.get("key") or ""
    bad = _studied_names(study)
    label = _label(study, k)
    cleared = bool(label) and _names_in(label, bad)      # (a studied channel / title IN the niche words - never the other way:
    if cleared:                                          #  "yachts" in a studied title is the niche itself)
        label = ""
    need = needs(slug, j)
    if not need["sentences"]:
        return {"ok": False, "code": "no_words", "line": "no words to read yet (no transcript and no pasted script) - the chosen style "
                                                          "is kept for now"}
    gta = chosen in GTA_PACKS
    likes = _likes(key)
    like_lines = [it["text"] for it in likes if it.get("area") in ("graphics", "other")]
    pace_lines = [it["text"] for it in likes if it.get("area") == "pace"]
    pos_likes = [t for t in like_lines if not _NEG.search(t)]
    cids = {v.get("cid") for v in (study or {}).get("videos") or [] if v.get("cid")}
    sid, req = _existing(key)
    rec0 = (req or {}).get("anim_builder") or {}
    retired = {p.get("key") for p in rec0.get("retired") or [] if isinstance(p, dict)}
    pl = [A for A in pool(gta=gta, never=_nevers(slug), bad=bad, cids=cids) if A["key"] not in retired]   # (a pick taken out
    chans, bad_old = {}, {}                                                                                   #  stays out)
    for p in rec0.get("picks") or []:                    # (an old pick the copying rule refuses now: it goes, or a kind word)
        A0 = _AI().entry(p.get("key")) if isinstance(p, dict) else None
        if A0 and _copy_bad(A0, bad, cids, chans):
            bad_old[p["key"]] = KIND_LABEL.get(A0.get("kind"), "Animation")
    scn = _scene_kinds()
    w_all, E = weights(need, study), expected(need, study)
    w = dict(w_all)                                      # (scenes unlocked: their kinds keep ONE shipped pick each - choose())
    niche_words = _toks(label, key.split(":", 1)[-1] if key.startswith("niche:") else "")
    rk = ranker(pl, study, pos_likes, niche_words)
    hid, hrows = home(pl, w, study, chosen, niche_words)
    if not hid:
        return {"ok": False, "code": "no_pool", "line": "no animation on this PC fits this video - the chosen style is kept"}
    ks = (study or {}).get("kinds") or {}
    fills = sorted(FILL, key=lambda a: (-float((ks.get(a) or {}).get("per_min") or 0), FILL.index(a))) if study else list(FILL)
    prefer = [s for s in [chosen] + [r[1] for r in hrows] if s and s != hid]
    picks = _fit_planner(choose(rk, w, E, hid, study, fills, prefer=prefer, scenes=scn))
    for p in picks:                                      # (a scene kind's pick: never pushed by the quota - the scenes draw
        if p.get("line_kind") in scn:                    #  those lines; it is there where a shipped animation fits better)
            p["when"] = p["when"] + " - only where it fits better than a Reaper scene (most such lines are drawn as scenes)"
    if not picks:
        return {"ok": False, "code": "no_pool", "line": "no animation on this PC fits this video - the chosen style is kept"}
    rh = rhythm(slug, study, pace_lines, label=label)
    cnt = counts(picks, E, study, need["minutes"], rh["gap_s"], scenes=scn)
    cols, fonts, csrc = colours(study, like_lines, hid, gta)
    chan_w = {w for b in ((v.get("channel") or "") for v in (study or {}).get("videos") or []) for w in _toks(b)}
    for p in picks:
        p["label"] = _safe_name(p, bad)
        p["why"] = [x for x in p["why"] if str(x).split(":", 1)[0] not in chan_w]   # (a taste word naming a studied channel)
        p["count"] = cnt.get(p["key"]) if study else None
        p.pop("A", None)
    measured = {"lines": [SHAPE_LINE] + rh["lines"][:3], "minutes": need["minutes"] or None}
    if rh["shot_len"]:
        measured["shot_len"] = rh["shot_len"]
    if rh["gap_s"]:
        measured["gap_s"] = rh["gap_s"]
    if rh["plan"]:
        measured["plan"] = rh["plan"]
    if cnt:
        measured["count"] = cnt
    if study:
        m = study.get("measured") or {}
        measured["source"] = (f"{label or 'your'} niche: {m.get('videos')} videos of {m.get('channels')} channels "
                              f"({study.get('effort')})")[:120]
    measured = {kk: v for kk, v in measured.items() if v not in (None, [], {})}
    S = _S()
    lw = label or "my niche"
    name = (NAME_HEAD + lw)[:NAME_MAX].strip()
    cst = S.get(chosen) or {}
    mid_new = _mid(rh["shot_len"]) or _mid((S.get(hid) or {}).get("shot_len"))
    mid_old = _mid(cst.get("shot_len"))
    sec = float(need["minutes"] or 0) * 60.0
    shots = {"new": int(round(sec / mid_new)) if mid_new else None, "old": int(round(sec / mid_old)) if mid_old else None}
    return {"ok": True, "v": V, "slug": slug, "key": key, "label": label, "name": name, "study": (study or {}).get("id"),
            "study_source": (study or {}).get("source"), "videos": int(((study or {}).get("measured") or {}).get("videos") or 0),
            "chosen": chosen, "chosen_name": cst.get("name") or chosen or "no style", "gta": gta, "scenes": list(scn), "need": need,
            "weights": w_all, "expected": E, "home": hid, "home_name": (S.get(hid) or {}).get("name") or hid,
            "home_rows": [(r[1], r[3], r[2]) for r in hrows[:5]], "picks": picks, "rhythm": rh, "colors": cols, "fonts": fonts,
            "colors_src": csrc, "look": chosen if cst else None, "measured": measured, "existing": sid,
            "existing_name": (req or {}).get("name"), "shots": shots, "full_share": round(_full_share(study), 2), "_study": study,
            "cleared": cleared, "bad_old": bad_old}


# ------------------------------------------------------------------ saving + switching
def _whens(comp):
    return {p["key"]: p["when"] for p in comp["picks"]}


def _merge(comp, req, in_use, log=print):
    """the keys of an Edit of the niche's style -> (keys, measured | None (kept), note) - add-only while it is in use"""
    rec = req.get("anim_builder") or {}
    old = [p.get("key") for p in rec.get("picks") or [] if isinstance(p, dict) and p.get("key")]
    gone = {p.get("key") for p in rec.get("retired") or [] if isinstance(p, dict)}   # (a pick the member - or an Edit - took out:
    mine = [p["key"] for p in comp["picks"]]                                           #  never quietly back)
    add = [k for k in mine if k not in old and k not in gone]
    bad_old = comp.get("bad_old") or {}
    if bad_old and not in_use:                           # (the copying rule refuses an old pick now: it goes - an Edit retires it,
        old = [k for k in old if k not in bad_old]       #  so a video in the making still draws it)
    keys = old + add
    if len(keys) > CAP:
        if in_use:
            log(f"[composer] {comp['existing']}: {CAP} picks and in use ({', '.join(in_use[:3])}) - it stays as it is")
            return old, None, "cap_in_use"
        AI = _AI()
        uses = {k: int((AI.entry(k) or {}).get("uses") or 0) for k in old}
        spare = sorted((k for k in old if k not in mine), key=lambda k: (uses[k], old.index(k)))   # (the oldest least-used first)
        drop = set(spare[:len(keys) - CAP])
        keys = [k for k in old if k not in drop] + add
        keys = keys[:CAP]
    return keys, (None if in_use else comp["measured"]), ("add_only" if in_use else "")


def save(comp, log=print):
    """the composed style through animbuilder.save -> its result ({"ok": True, "id", "name", "skipped"?} or a refusal)"""
    AB = _AB()
    sid = comp.get("existing")
    whens = _whens(comp)
    measured = comp["measured"]
    labels = {p["key"]: p["label"] for p in comp["picks"] if p.get("label") and p["label"] != p["name"]}
    labels.update(comp.get("bad_old") or {})             # (an old pick the copying rule refuses, kept while in use: a kind word)
    if sid:
        req = AB._req(sid) or {}
        if req.get("hidden"):
            return {"ok": False, "code": "hidden", "why": [sid]}
        in_use = AB._users(sid, skip=comp.get("slug"))  # (never the video it is built for: a rebuild after its study)
        keys, measured, note = _merge(comp, req, in_use, log)
        rec = req.get("anim_builder") or {}
        old = [p.get("key") for p in rec.get("picks") or [] if isinstance(p, dict)]
        same_m = measured is None or AB._clean_measured(measured) == AB._clean_measured(rec.get("measured"))
        relabel = any((p.get("label") or "") != labels[p.get("key")] for p in rec.get("picks") or []
                      if isinstance(p, dict) and p.get("key") in (comp.get("bad_old") or {}))
        if keys == old and same_m and not relabel:
            return {"ok": True, "id": sid, "name": req.get("name"), "skipped": True, "note": note}
        whens = dict({p.get("key"): p.get("when") or "" for p in rec.get("picks") or [] if isinstance(p, dict) and p.get("key")}, **whens)
        body = {"update": sid, "keys": keys}
        if labels:
            body["labels"] = dict({p.get("key"): p.get("label") for p in rec.get("picks") or [] if isinstance(p, dict)
                                   and p.get("key") and p.get("label")}, **labels)
    else:
        note = ""
        body = {"name": comp["name"], "niche": comp["label"] or "", "keys": [p["key"] for p in comp["picks"]],
                "colors": comp["colors"], "fonts": comp["fonts"], "look": comp["look"], "pace": "auto", "density": "auto"}
        if labels:
            body["labels"] = labels
    lab = {p["key"]: p["label"] for p in comp["picks"]}
    if sid:                                              # (an old pick refused under the label it carries in the style)
        lab.update({p.get("key"): p.get("label") for p in (req.get("anim_builder") or {}).get("picks") or []
                    if isinstance(p, dict) and p.get("key") and p.get("label")})
    t0, fixes, busy, names = time.time(), 0, 0, 1
    while True:
        r = AB.save(body, composed=True, measured=measured, whens=whens)
        if r.get("ok"):
            r["note"] = note
            return r
        code, why = r.get("code"), [str(x) for x in r.get("why") or []]
        if code in ("bad_key", "source_gone", "broken") and fixes < 2 and time.time() - t0 < 30:
            keys = [k for k in body["keys"] if k not in why and lab.get(k) not in why and _label_of(k) not in why]
            if keys and keys != body["keys"]:
                log(f"[composer] the builder refused {', '.join(why[:4])} ({code}) - saving without {'them' if len(why) > 1 else 'it'}")
                body["keys"] = keys
                if isinstance(measured, dict) and isinstance(measured.get("count"), dict):
                    measured = dict(measured, count={k: v for k, v in measured["count"].items() if k in keys})
                fixes += 1
                continue
        if code == "busy" and busy < 2:
            busy += 1
            time.sleep(10)
            continue
        if code == "name_taken" and not sid and names < 4:
            names += 1
            body["name"] = (NAME_HEAD + (comp["label"] or "my niche"))[:NAME_MAX - 2].strip() + f" {names}"
            continue
        return r


def _label_of(key):
    try:
        return str((_AI().entry(key) or {}).get("name") or "")
    except Exception:                                    # noqa: BLE001
        return ""


def change(job, comp, res, niche=None):
    """the request's options change for the composed style (ensure returns it; build applies it under the lock). niche = the
    words build --niche named now (2026-11-27 review): another niche (another key) is the request's niche from then on - never
    the first one left in options.niche (smartlib.niche_of reads it first); the request's own niche again, or words no key can
    hold, leave options.niche as it is"""
    o = (job or {}).get("options") or {}
    ch = {"style": res["id"], "style_name": res.get("name") or comp["name"], "composed_style": res["id"],
          "composed_study": comp.get("study")}
    if o.get("style") != res["id"]:
        ch["base_style"] = _chosen(o) or o.get("base_style")   # (the member's catalog choice NOW - a skip, then another style)
    nk = _NS()._norm(niche)                              # (its key's words: "" when no key can hold them)
    if nk and nk != _NS()._norm(o.get("niche")):         # (another niche: its words, with the page's own 80-character cut)
        ch["niche"], ch["niche_set"] = " ".join(str(niche).split())[:80], True
    elif not str(o.get("niche") or "").strip() and comp.get("label"):
        ch["niche"] = comp["label"]
    return ch


def apply_to(options, ch):
    """put a change() into a request's options (the pipeline's in-memory job, or build's locked read)"""
    for k in ("style", "style_name", "composed_style", "composed_study"):
        if k in ch:
            options[k] = ch[k]
    if ch.get("base_style"):
        options["base_style"] = ch["base_style"]
    if ch.get("niche") and (ch.get("niche_set") or not str(options.get("niche") or "").strip()):   # (niche_set: build --niche)
        options["niche"] = ch["niche"]
    return options


def _joblog(slug, msg):
    try:
        with open(os.path.join(PROJ, slug, "job.log"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')}  {msg}\n")
    except OSError:
        pass


def _apply(slug, ch):
    p = os.path.join(PROJ, slug, "job.json")
    with JIO.locked(p):
        j = JIO.read_json(p, None, strict=True)
        if not isinstance(j, dict):
            raise ComposeError("unknown", f"no request {slug}")
        apply_to(j.setdefault("options", {}), ch)
        JIO.write_json(p, j)
    return j


def _register(comp, sid):
    """index.json "style" of the niche key (one style per niche)"""
    if comp.get("key"):
        try:
            _NS()._index_put(comp["key"], {"style": sid})
        except Exception as e:                           # noqa: BLE001
            print(f"[composer] the niche index was not updated ({type(e).__name__})")


def compose_md(comp, sid, name, study=None, rec=None, note=""):
    """research/COMPOSE.md - the SAVED style (rec = its request's anim_builder: an Edit keeps its colours and footage look, an
    add-only Edit its rhythm and counts), with this script's needs and this composition's reasons"""
    NS = _NS()
    rec = rec if isinstance(rec, dict) else None
    n = comp["need"]
    L = [f"# {name} - how Rona Studio built it", "",
         f"Built {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} for the video {comp['slug']} by studio/composer.py (v{V}); "
         f"see it again: python -m studio.composer plan {comp['slug']}. Style id {sid}, niche key "
         f"{_key_shown(comp['key'], comp.get('cleared')) or '-'}.", "",
         "## The script's needs", "",
         f"{n['sentences']} sentences, {n['minutes']} min (read from the {'voice-over' if n['from'] == 'voice' else 'pasted script'}).",
         "", "| line kind | lines | a minute | weight | expected graphics |", "|---|---|---|---|---|"]
    for k in LK.KINDS:
        if n["lines"].get(k):
            L.append(f"| {k} | {n['lines'][k]} | {n['per_min'].get(k)} | {comp['weights'].get(k, 0)} | {comp['expected'].get(k, 0)} |")
    if comp.get("scenes"):
        L += ["", f"Rona Studio's scenes draw the {' and '.join(comp['scenes'])} lines (one shipped pick each, only where it fits "
                  "better - never a quota count)."]
    mine = {p["key"]: p for p in comp["picks"]}
    saved = [p for p in (rec or {}).get("picks") or [] if isinstance(p, dict) and p.get("key")] or comp["picks"]
    cnt = (((rec or {}).get("measured") or {}).get("count") or {}) if rec else {p["key"]: p.get("count") for p in comp["picks"]}
    L += ["", f"## The picks (home style: {comp['home_name']})", "",
          "| # | animation | kind | layout | for | score | why | the niche number it follows | count |", "|---|---|---|---|---|---|---|---|---|"]
    for i, sp in enumerate(saved, 1):
        p = mine.get(sp.get("key"))
        if p:
            L.append(f"| {i} | {p['label']} ({p['key']}) | {p['kind']} | {p['layout']} | {p['line_kind'] or 'any line'} | {p['score']} | "
                     f"{'; '.join(p['why'][:4]) or '-'} | {p['when']} | {cnt.get(p['key'], '-')} |")
        else:
            L.append(f"| {i} | {sp.get('label')} ({sp.get('key')}) | {sp.get('kind')} | {sp.get('layout')} | - | - | kept from an earlier "
                     f"video of this niche | {sp.get('when') or '-'} | {cnt.get(sp.get('key'), '-')} |")
    rh, kept = comp["rhythm"], note in ("add_only", "cap_in_use")
    inf = (rec or {}).get("info") or {}
    L += ["", "## Rhythm", ""]
    if kept:
        L += [f"- shots {inf.get('shot_len')} s, about one animation every {inf.get('gap_s')} s, the counts above - kept as they were: "
              "another video in the making uses this style (this script's numbers were not saved)"]
    else:
        pg = (rec or {}).get("pace") not in (None, "", "auto")      # (the member's Rhythm choice on the page wins: say so)
        dn = (rec or {}).get("density") not in (None, "", "auto")
        L += [f"- shots {inf.get('shot_len') or rh['shot_len'] or 'the home style own'} s - "
              f"{'your Rhythm choice on the page' if pg else rh['src'].get('shot')}",
              f"- about one animation every {inf.get('gap_s') or rh['gap_s'] or GAP_AUTO} s - "
              f"{'your Rhythm choice on the page' if dn else rh['src'].get('gap')}"]
        L += [f"- {x}" for x in rh["lines"]]
        if rh["plan"].get("cut_mix") is not None:
            L.append(f"- transitions: {json.dumps(rh['plan']['cut_mix'])} - {rh['src'].get('grammar')}")
    sh = comp["shots"]
    if sh.get("new") and sh.get("old") and not kept:
        L.append(f"- about {sh['new']} shots (the chosen style {comp['chosen_name']}: about {sh['old']})")
    if rec and comp.get("existing"):
        lk = rec.get("look")
        L += ["", "## Colours", "", f"- {json.dumps(rec.get('colors'))} - kept from when this style was first built (an Edit never "
              f"changes them); footage look: {(_S().get(lk) or {}).get('name') or lk or 'natural'}"]
    else:
        L += ["", "## Colours", "", f"- {json.dumps(comp['colors'])} - {comp['colors_src']}; footage look: {comp['chosen_name'] if comp.get('chosen') else 'natural (no style picked)'}"]
    if study:
        L += ["", "## The study", "", NS.line(dict(study, label=comp.get("label") or "")), "",
              f"Study {study.get('id')} ({study.get('effort')}, from {study.get('from') or study.get('source')}). The videos it measured "
              "(text written by other people):", ""]
        from studio import untrusted as UD
        vl = "\n".join(f"v{v.get('n')}  {v.get('title') or v.get('id')}  -  {v.get('channel') or '?'}" for v in study.get("videos") or [])
        L.append(UD.wrap(vl + "\n"))
    else:
        L += ["", "## The study", "", "None yet - paced like the home style; the next build after a niche study follows the niche."]
    return "\n".join(L) + "\n"


def _write_md(sid, text):
    from studio import user_styles as U
    try:
        d = os.path.join(U.DIR, sid, "research")
        os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, f"{MD}.{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, os.path.join(d, MD))
    except OSError as e:
        print(f"[composer] {MD} not written ({type(e).__name__})")


def _gpu():
    try:
        from studio import preflight as PF
        return bool(PF.nvidia_name())
    except Exception:                                    # noqa: BLE001
        return False


def built_line(comp, name, note="", skipped=False):
    """the one line Claude says after a build (note: save()'s - "add_only" = another video in the making uses the style)"""
    n = comp["need"]["lines"]
    top = sorted((k for k in LK.KINDS if n.get(k)), key=lambda k: (-n[k], LK.KINDS.index(k)))[:3]
    needs_ = ", ".join(f"{n[k]} {SAY[k] if n[k] != 1 else SAY[k][:-1]}" for k in top) or "no numbers, places or dates"
    picks = ", ".join(p["label"] for p in comp["picks"][:3])
    if comp.get("study"):
        pace = ("paced like the channel you analysed" if comp.get("study_source") == "measured"
                else f"paced like your niche ({comp['videos']} video{'' if comp['videos'] == 1 else 's'} measured)")
    else:
        pace = f"paced like the {comp['home_name']} style - your niche is not studied yet"
    if skipped:
        return f"'{name}' already fits this script ({needs_}) - nothing new to add; {pace}."
    if note == "add_only":
        return (f"Added to '{name}' for this script: {needs_} -> {picks}; its pace and counts stay as they are (another video in the "
                f"making uses this style).")
    line = f"Built '{name}' for this script: {needs_} -> {picks}; {pace}"
    sh = comp["shots"]
    if sh.get("new") and sh.get("old") and sh["new"] >= sh["old"] * MORE_SHOTS:
        line += f"; ~{sh['new']} shots instead of ~{sh['old']}"
        if not _gpu():
            line += f" - about {max(1, round(sh['new'] * SHOT_S_CPU / 3600.0)):g} h on this PC"
    return line + "."


def run(slug, job=None, niche=None, study=None, log=print, write_job=False):
    """compose + save (+ the switch under the lock when write_job) -> (change | None, the line to say, the result)"""
    j = job if job is not None else _job(slug)
    comp = compose(slug, j, niche=niche, study=study)
    if not comp.get("ok"):
        return None, comp["line"], comp
    res = save(comp, log)
    if not res.get("ok"):
        why = {"hidden": "your Reaper style for this niche is hidden on this PC",
               "busy": "the Animation Builder is busy saving another style"}.get(res.get("code"))
        if not why:
            try:
                why = _AB().say(res)
            except Exception:                            # noqa: BLE001
                why = str(res.get("code"))
        return None, (f"no Reaper style this time ({why}) - " + (f"the chosen style {comp['chosen_name']} is kept" if comp.get("chosen")
                      else "the video is planned with no style")), res
    sid, name = res["id"], res.get("name") or comp["name"]
    if res.get("note") == "cap_in_use":                  # (full and in use: the style as it is, never "built for this script")
        _register(comp, sid)
        ch = change(j, comp, res, niche)
        if write_job:
            _apply(slug, ch)
            _joblog(slug, f"Style: {name}, Rona Studio's style for this niche, as it is (full and in use)")
        return ch, (f"Using '{name}' as it is: it already holds {CAP} animations and another video uses it, so nothing was added "
                    f"for this script."), dict(res, composition=comp)
    _register(comp, sid)
    rec = (_AB()._req(sid) or {}).get("anim_builder")
    _write_md(sid, compose_md(comp, sid, name, comp.get("_study"), rec, res.get("note") or ""))
    ch = change(j, comp, res, niche)
    if write_job:
        _apply(slug, ch)
        _joblog(slug, f"Style built for your niche by Rona Studio: {name} (from {ch.get('base_style') or comp['chosen'] or 'no style'})")
    saved = [p for p in (rec or {}).get("picks") or [] if isinstance(p, dict)]
    have = {p.get("key") for p in saved}
    said = dict(comp, picks=[p for p in comp["picks"] if p["key"] in have] or [{"label": p.get("label")} for p in saved[:3]])
    return ch, built_line(said, name, res.get("note") or "", bool(res.get("skipped"))), dict(res, composition=comp)


def ensure(slug, job=None, log=print):
    """the pipeline's call (in-process): a video with the page's tick (options.compose) -> the options change for s_plan to apply
    and save through app.jobs.save, or None (its style stays) - never writes job.json itself"""
    j = job if job is not None else _job(slug)
    o = (j or {}).get("options") or {}
    if not FL.reaper_style() or o.get("compose") is not True:
        return None
    if o.get("composed_style") and o.get("style") == o["composed_style"]:
        return None                                      # (a Resume: the video keeps the style it was built with)
    try:
        ch, line, _res = run(slug, j, log=log)
    except Exception as e:                               # noqa: BLE001 - a composition never stops the video
        log(f"[composer] no Reaper style ({type(e).__name__}: {str(e)[:160]}) - " +
            ("the chosen style is kept" if o.get("style") else "the video is planned with no style"))
        return None
    if not ch and (_res or {}).get("code") == "no_niche":   # (2026-11-27 review: the app's own pipeline has no Claude to name the
        line = "no niche known - no Reaper style: " + (     #  niche - one plain line in the job log, never the console's steps)
            "the chosen style is kept" if o.get("style") else "the video is planned with no style")
    log(f"[composer] {line}")
    return ch


# ------------------------------------------------------------------ CLI
def _print_plan(comp):
    n = comp["need"]
    print(f"[composer] {comp['slug']}: niche key {_key_shown(comp['key'], comp.get('cleared')) or '-'}, label {comp['label'] or '-'}, study {comp['study'] or 'none'}; "
          f"chosen style {comp['chosen']}")
    print(f"needs ({n['sentences']} sentences, {n['minutes']} min, from the {n['from']}): "
          + ", ".join(f"{k} {v}" for k, v in n["lines"].items() if v))
    print("weights: " + ", ".join(f"{k} {v}" for k, v in comp["weights"].items()) + "  |  expected: "
          + ", ".join(f"{k} {v}" for k, v in comp["expected"].items()))
    if comp["scenes"]:
        print(f"Rona Studio's scenes draw: {', '.join(comp['scenes'])}")
    print(f"home: {comp['home']} ({comp['home_name']}); next: " + "; ".join(f"{s} {t}" for s, t, _h in comp["home_rows"][1:4]))
    for i, p in enumerate(comp["picks"], 1):
        print(f"  {i:2d}. {p['key']:44s} {p['kind']:10s} {p['layout']:4s} for {p['line_kind'] or 'any':11s} score {p['score']:<6g} "
              f"count {p['count'] if p.get('count') is not None else '-'}  ({'; '.join(p['why'][:3])})")
    rh = comp["rhythm"]
    print(f"rhythm: shots {rh['shot_len'] or '(home)'} s [{rh['src']['shot']}]; one every {rh['gap_s'] or GAP_AUTO} s [{rh['src']['gap']}]"
          + (f"; cuts {json.dumps(rh['plan'].get('cut_mix'))} [{rh['src'].get('grammar')}]" if rh["plan"] else ""))
    for x in rh["lines"]:
        print(f"  header: {x}")
    print(f"colours: {json.dumps(comp['colors'])} [{comp['colors_src']}]; full-screen share at most {comp['full_share']}")
    print(f"style: {comp['existing'] + ' (an Edit)' if comp['existing'] else 'new'} '{comp['existing_name'] or comp['name']}'")
    print("would say: " + built_line(comp, comp["existing_name"] or comp["name"]))


def _opt(a, flag):
    if flag in a:
        i = a.index(flag)
        if i + 1 < len(a) and not a[i + 1].startswith("--"):
            return a[i + 1]
    return None


def _links(a):
    if "--links" not in a:
        return None
    out = []
    for x in a[a.index("--links") + 1:]:
        if x.startswith("--"):
            break
        out.append(x)
    return out or None


def _style_req(sid):
    AB = _AB()
    if not (isinstance(sid, str) and AB.ID_RX.match(sid)):
        return None
    r = AB._req(sid)
    return r if AB._is_builder(r) and (r.get("anim_builder") or {}).get("composed") else None


def _edit(sid, keys, whens=None):
    AB = _AB()
    r = AB.save({"update": sid, "keys": keys}, composed=True, measured=None, whens=whens)
    if not r.get("ok"):
        print(f"[composer] refused: {AB.say(r)}")
        return 1
    print(f"{sid}: saved ({r.get('n')} picks, version {r.get('version')})")
    return 0


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 2
    cmd, rest = a[0], a[1:]
    if cmd not in ("plan", "build", "ensure", "show", "swap", "drop", "skip"):
        print(f"unknown command {cmd!r} (plan | build | ensure | show | swap | drop | skip)")
        return 2
    if not FL.reaper_style():
        print("Rona Studio's own style (BETA) is off on this PC - nothing composed (RONA_REAPER_STYLE=1 turns it on for tests).")
        return 1
    if not rest:
        print(f"usage: python -m studio.composer {cmd} <{'id' if cmd in ('show', 'swap', 'drop') else 'slug'}> ...")
        return 2
    x = rest[0]
    if cmd in ("show", "swap", "drop"):
        r = _style_req(x)
        if not r:
            print(f"{x!r} is not a style Rona Studio composed on this PC")
            return 1
        rec = r["anim_builder"]
        keys = [p.get("key") for p in rec.get("picks") or [] if isinstance(p, dict) and p.get("key")]
        if cmd == "show":
            me = rec.get("measured") or {}
            print(f"{x}: {r.get('name')} (version {rec.get('version')}, {len(keys)} picks); shots {(rec.get('info') or {}).get('shot_len')} s, "
                  f"one every {(rec.get('info') or {}).get('gap_s')} s; {me.get('source') or 'no study'}")
            for p in rec.get("picks") or []:
                print(f"  {p.get('key'):44s} {str(p.get('kind')):10s} {str(p.get('layout')):4s} count "
                      f"{(me.get('count') or {}).get(p.get('key'), '-')}  {p.get('when') or ''}")
            from studio import user_styles as U
            print(f"COMPOSE.md: {os.path.join(U.DIR, x, 'research', MD)}")
            return 0
        if cmd == "drop":
            if len(rest) < 2 or rest[1] not in keys:
                print(f"usage: python -m studio.composer drop {x} <one of its keys: {', '.join(keys[:6])} ...>")
                return 2
            if len(keys) <= 1:
                print("its only pick stays (a style needs one)")
                return 1
            return _edit(x, [k for k in keys if k != rest[1]])
        if len(rest) < 3 or rest[1] not in keys:
            print(f"usage: python -m studio.composer swap {x} <one of its keys> <a new key (python -m studio.composer plan <slug>)>")
            return 2
        new = rest[2]
        if new in keys or not _AI().entry(new):
            print(f"{new!r} is no animation this style can take (already in it, or unknown)")
            return 1
        whens = {p.get("key"): p.get("when") or "" for p in rec.get("picks") or [] if isinstance(p, dict) and p.get("key")}
        whens[new] = whens.pop(rest[1], "")
        return _edit(x, [new if k == rest[1] else k for k in keys], whens)
    slug = x
    j = _job(slug)
    if not j:
        print(f"no request {slug!r} (python -m app.status list)")
        return 1
    if cmd == "skip":
        from studio import teamflag as _tf
        _tf.guard_job(slug, j, "change its style")
        p = os.path.join(PROJ, slug, "job.json")
        with JIO.locked(p):
            jj = JIO.read_json(p, None, strict=True)
            o = jj.setdefault("options", {})
            o["compose"] = False
            on_it = bool(o.get("composed_style")) and o.get("style") == o["composed_style"]
            back = on_it and o.get("base_style")
            if back:
                o["style"] = o["base_style"]
                o["style_name"] = (_S().get(o["base_style"]) or {}).get("name") or o["base_style"]
            elif on_it:                                  # (RI 3f: a request with no style - back to none: the plain planner)
                o["style"], o["style_name"] = None, None
            for kk in ("composed_style", "composed_study"):
                o.pop(kk, None)
            JIO.write_json(p, jj)
        _joblog(slug, "Rona Studio's own style skipped: " + ("the catalog style stays" if o.get("style") else "planned with no style"))
        print(f"{slug}: " + (f"keeps the catalog style {o.get('style')}" + (" (switched back)" if back else "") if o.get("style")
                             else "planned with no style (Rona Studio's own style skipped)"))
        return 0
    if cmd == "ensure":
        ch = ensure(slug, j)
        print(json.dumps(ch) if ch else "no change")
        return 0
    niche = _opt(rest, "--niche")
    if cmd == "plan":
        comp = compose(slug, j, niche=niche)
        if not comp.get("ok"):
            print(comp["line"])
            return 2 if comp.get("code") == "no_niche" else 1
        _print_plan(comp)
        return 0
    from studio import teamflag as _tf                   # build
    _tf.guard_job(slug, j, "change its style")
    links, fast, no_study = _links(rest), "--fast" in rest, "--no-study" in rest
    g = guard(slug, j, niche=niche)
    if g and not (g["code"] == "no_niche" and links):   # (links named now: their study is keyed by them - no niche question)
        print(g["line"])
        return 2 if g["code"] == "no_niche" else 1
    NS = _NS()
    study = None if links else study_for(slug, j, niche)   # (links named now: a study of those videos)
    if study is None and not no_study:                   # (--no-study: "skip the study" - from the script alone)
        try:
            ns = NS.start(slug, "fast" if fast else None, answered=True, job=j, links=links, niche=niche)
        except NS.NSError as e:
            print(f"[composer] no niche study ({e.code}): {e} - building from the script alone")
        else:
            rc = NS.wait(ns)
            if rc == 3:
                again = " ".join([f"python -m studio.composer build {slug}"] + (['--niche "' + str(niche).replace('"', "") + '"'] if niche else []) +
                                 (["--links"] + [f'"{x}"' for x in links] if links else []) + (["--fast"] if fast else []))
                print(f"[composer] the niche study still runs: {NS.state(ns)['line']} - run the same command again in a few minutes "
                      f"({again})")
                return 3
            study = NS._study(ns) if rc == 0 else None
            if rc != 0:
                print("[composer] the niche study stopped - building from the script alone")
    ch, line, res = run(slug, _job(slug), niche=niche, study=study, write_job=True)
    print(line)
    return 0 if ch else 1


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # (a console that is no UTF-8 one never stops it - console_output_selftest)
    try:                                               # (the build line Claude repeats carries "Reaper · <niche>": UTF-8 through a pipe)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:                                  # noqa: BLE001
        pass
    sys.exit(main())
