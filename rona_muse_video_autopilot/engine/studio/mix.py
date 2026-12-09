# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE MIX (2026-12-04): how much of a video is moving clips and how much is photos - the member's own choice. The owner: "the
percentage should be up to them with a switcher or directly to their claude chat ... claude can tell them the speed with percentage,
an approximate". The levels come from 13 reference videos of 6 makers measured on 2026-12-03 (80 moments each):
  auto      THE BALANCE's budget formula (studio/brain.py clips_for): this PC's speed decides - the longer a clip takes to find here,
            the more photos
  designed  about 25 % of the shots are moving clips (7 references at 20-27.5 %, mean 24 %)
  mixed     about 40 % (4 references - the same makers' biggest hits - at 34-42.5 %, mean 38 %)
  footage   as before the mix: nothing swapped for photos, never more photos by itself - the member's off switch
  <n>       a whole number of percent, 0 to 99 (100 = footage)
Every level stays inside THE BALANCE's limits (brain._bounds: never under F, never above the style's own share M; the look guard of
plan_gemini.balance_pass keeps most of the first minute in clips - about 70 % - and gives a photo-only stretch over 30 s a clip
where the style's share allows): a MIX LIMIT line says when one changed the choice.

THE ORDER OF SAY (resolve): this request's own choice (options.mix: app.status new --mix, app.status mix <slug> <value>, the card in
My videos) > its own more-photos word (--image-first / --no-image-first / app.status image-first: as before the mix, whatever is saved
later) > the member's saved choice (<projects folder>/.mix.json "mix": python -m studio.mix set, HOME's Clips and photos box) >
RONA_BALANCE when set to anything (1 / true / yes / on = auto, anything else = as before) > RONA_MIX_DEFAULT (read like the PC
switches: the env file's last line, then the environment; "today" = as before - the kill switch) > made before this PC first ran
the auto default ("before" below: as before) > SHIPPED. SHIPPED is "auto" since 2026-12-08 (the owner: "Yes, flip it on"): a
request with no choice of its own on a PC with none saved gets the studio's automatic mix, and the first video it makes gets ONE
MIX NOTE (claim_first: .mix.json "told", once, under its lock - app.status done for the console, app/jobs.py for the page; never
spent on a console Channel Autopilot video, where nobody reads it). RONA_MIX_DEFAULT=today is the kill switch per PC. Known trap: a
PC whose env file says RONA_BALANCE=0 stays as before the mix until the member saves a choice - app.status show says so in one line.
BEFORE (2026-12-08, first_sight): this PC's first sight of the auto default is .mix.json "before" - written at the top of app/jobs.py
new_job (before the new request exists) and when resolve reaches the default. Every request in the projects folder then, and a full
request whose linked 60-second sample was planned then, keeps "today" (source "before": no question, its look as it was). A CLIPS
AND PHOTOS answer given before that moment with no level saved meant "as before": it counts as never asked (asked once more).

  python -m studio.mix                                the member's lasting choice + every level for a 10-minute video on THIS PC
  python -m studio.mix set <value>                    saves it: auto, designed, mixed, footage, a percent, default (= none of theirs)
  python -m studio.mix --minutes <m> [--style <id>]   every level for a voice-over of m minutes
  python -m app.status mix <slug> [<value>]           one request's levels, or its own choice while it waits (before its plan)
  python -m studio.mix asked <slug> <value>|keep      the member's answer to app.status show's CLIPS AND PHOTOS question

BEFORE THE VIDEO - ON (ASK below; off 2026-12-05 to 2026-12-08 while the photos were basic - the owner then: "the clips and photo
release etc balance feature member should choose to turn it on by themselve since rnow its basic" -, back with the rebuilt image
engine and the auto default): the question below; HOME's box opens by itself once per browser (Auto badged default, not
recommended); the more-photos tip only where the default is "today" (studio/suggest.py photo_nudge) - and the brain adds no photos
by itself (studio/brain.py BY_ITSELF): the automatic mix sets them. As built (2026-12-05, the owner: "before members start a video
... they should know the the photo share before the video
starts; they have the right to check and raise or decrease the switcher ... give him 3 suggestion or if they want to be precise they
use the slider in the app/ anyway i just want time gain and good quality not back and forth"): a member who never chose (nothing
saved, the request no choice or more-photos word of its own, never asked - .mix.json "asked") is asked ONCE, in the chat, before
the plan of a waiting chat video - never a sample, a Channel Autopilot video, the page's own or a Team mode video, never with
RONA_BALANCE or RONA_MIX_DEFAULT=today set on the PC or a planned 60-second sample's look to keep: app.status show prints a CLIPS
AND PHOTOS block (ask_lines) in the MIX line's place - this video now, 3 suggestions (auto first, recommended: this
PC's speed decides - the owner: "their claude know whats best working on their pc"), keep it, and the exact way (a number, the
slider). The answer (studio.mix asked) is the member's lasting choice - this video and every next one - and the question never
comes again; a choice saved before (HOME's box, studio.mix set) counts as asked. Every later chat video says its MIX line, kept as
before the mix too. THE SLIDER (HOME's box - so the Editor's -, a waiting video's card; the owner: "10-20-30-40 and so on ... an
estimate ... not just trying to be precise like 33"): the percents in steps of STEP (5) that this video takes as they are - no limit
changes them -, each with its clips, photos and time (slider); 25 and 40 are Designed and Mixed.
Check: python tools/mix_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPPED = "auto"      # THE ONE CONSTANT: the studio's default mix - "auto" since 2026-12-08 (the owner: "Yes, flip it on"); "today" = as before the mix. Kill switch per PC: RONA_MIX_DEFAULT=today. tools/mix_selftest.py pins it
ENV = "RONA_MIX_DEFAULT"
FILE = ".mix.json"
LEVELS = ("auto", "designed", "mixed", "footage")
TARGET = {"designed": 0.25, "mixed": 0.40}
MIX_SOURCES = ("request", "setting", "override", "default")
ASK_SOURCES = ("default", "override")             # (2026-12-05) a request that follows nothing the member chose: asked once (ask_lines)
STEP = 5                                          # (2026-12-05) the slider's notches: 15, 20, 25 ... - an estimate, never "33"
ASK = True                                        # (2026-12-08, the Balance on) the CLIPS AND PHOTOS question once before a chat video's plan
#                                                   and HOME's box opening by itself once per browser: ON - off 2026-12-05..08 while the photos
#                                                   were basic, back with the rebuilt image engine and the auto default; the more-photos tip
#                                                   only where the default is "today" (studio/suggest.py photo_nudge)
TYPICAL_S = 600.0
SOURCE_WORDS = {"request": "this request's own choice", "setting": "the member's saved choice", "override": "RONA_MIX_DEFAULT on this PC",
                "default": "the studio's default",
                "before": "made before Auto became the studio's default: as before"}   # (2026-12-08: first_sight - never asked)
_ON = ("1", "true", "yes", "on")          # (studio/brain.py balance_on's words)
_TEAM = "MIX: {slug} is a Team mode video (it goes between your PCs) - its mix cannot change on this PC now"


class Refused(Exception):
    """a mix this request cannot take now: .code (bad, desk, planned, team, busy, none) and .msg - the one line to say"""

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code, self.msg = code, msg


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _opts(j):
    o = j.get("options") if isinstance(j, dict) else None
    return o if isinstance(o, dict) else {}


def _j(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _pct_rule(n):
    if 0 <= n <= 99:
        return n
    if n == 100:
        return "footage"
    raise ValueError(f"{n} is no percent from 0 to 100")


def parse(v, allow_default=True):
    """a mix as the member says it -> "auto" | "designed" | "mixed" | "footage" | an int 0..99 | "default" (no choice of its own;
    ValueError when allow_default is False). "off" = footage, "reset" = default, "30" / "30%" / "30 %" / 30 = 30, 100 = footage"""
    if isinstance(v, bool) or not isinstance(v, (int, str)):
        raise ValueError(f"{v!r} is no mix")
    if isinstance(v, int):
        return _pct_rule(v)
    s = v.strip().lower()
    if s == "off":
        return "footage"
    if s in ("reset", "default"):
        if not allow_default:
            raise ValueError("default is no mix here")
        return "default"
    if s in LEVELS:
        return s
    if s.endswith("%"):
        s = s[:-1].strip()
    if not re.fullmatch(r"\d{1,3}", s):
        raise ValueError(f"{v!r} is no mix")
    return _pct_rule(int(s))


def is_hundred(raw):
    return str(raw).strip().lower().rstrip("%").strip() == "100"


def label(v):
    return f"{v} %" if _num(v) else str(v)


def target(v):
    """a fixed level's share of the shots (designed .25, mixed .40, 30 -> .30) - None for auto / footage / today"""
    if v in TARGET:
        return TARGET[v]
    return v / 100.0 if _num(v) else None


def engaged(v):
    """a level that sets the clips itself (auto, designed, mixed, a percent) - not footage, not "today\""""
    return v in ("auto", "designed", "mixed") or (isinstance(v, int) and not isinstance(v, bool))


def proj_of(root):
    """the projects folder of a project's folder"""
    return os.path.dirname(os.path.normpath(os.path.abspath(root)))


def _proj(proj=None):
    """the projects folder (app.status's - a self-test points it at its own; studio/brain.py _proj's rule)"""
    if proj:
        return proj
    try:
        from app import status as STA
        return STA.PROJ
    except Exception:                                     # noqa: BLE001
        return os.path.join(ROOT, "projects")


def path(proj=None):
    return os.path.join(_proj(proj), FILE)


def _read(proj=None):
    from studio import jsonio as JIO
    d = JIO.read_json(path(proj), default={})
    return d if isinstance(d, dict) else {}


def saved(proj=None):
    """the member's saved choice (never "default") - None when none is saved or it cannot be read"""
    try:
        return parse(_read(proj).get("mix"), allow_default=False)
    except Exception:                                     # noqa: BLE001
        return None


def save(v, proj=None, ask=None):
    """the member's lasting choice (v parsed; "default" = none of theirs) into .mix.json - one locked read-modify-write that keeps
    the first-video note ("told"); a "default" with no file writes nothing; a file another program holds raises OSError and nothing
    is written (never a rewrite that loses the note or the choice). A choice saved is a member who knows the mix: "asked" is set
    when it is not (ask: the CLIPS AND PHOTOS answer's own record - studio.mix asked; else {"by": "set"})"""
    from studio import jsonio as JIO
    p = path(proj)
    if v == "default" and not os.path.isfile(p):
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        d = JIO.read_json(p, default={}, strict=True)
        d = d if isinstance(d, dict) else {}
        old = isinstance(d.get("asked"), dict) and _stale(d["asked"], d)   # (2026-12-08: an answer from before Auto - replaced)
        if v == "default":
            if not os.path.isfile(p):
                return
            d.pop("mix", None)
            d.pop("at", None)
        else:
            d["mix"], d["at"] = v, round(time.time(), 1)
        if not isinstance(d.get("asked"), dict) or old:
            d["asked"] = ask if isinstance(ask, dict) else {"slug": "", "at": round(time.time(), 1), "answer": v, "by": "set",
                                                            "value": SHIPPED if v == "default" else v}
        JIO.write_json(p, d, indent=1, ensure_ascii=True)


def _env(name):
    try:
        from studio import netproxy
        return str(netproxy._get(name) or "").strip()
    except Exception:                                     # noqa: BLE001 - a settings read never stops a plan
        return str(os.environ.get(name) or "").strip()


def switch_raw():
    """RONA_BALANCE as this PC says it (studio/brain.py SWITCH, read through studio.netproxy._get) - "" = not set"""
    return _env("RONA_BALANCE")


def override():
    """RONA_MIX_DEFAULT on this PC -> a level, "today" (as before the mix - the kill switch) or None (not set / not a level)"""
    raw = _env(ENV).lower()
    if not raw:
        return None
    if raw == "today":
        return "today"
    try:
        return parse(raw, allow_default=False)
    except ValueError:
        return None


def first_sight(proj=None, make=False):
    """(2026-12-08, the Balance on) this PC's first sight of the auto default -> the .mix.json "before" record {"at", "slugs": every
    folder of the projects folder holding a job.json then, "samples": those of them that are planned 60-second samples}, written
    ONCE under the file's lock (claim_first's way): at the top of app/jobs.py new_job (make: the projects folder made first), so it
    is there before any new request exists, and when resolve() reaches the studio's default. None: SHIPPED is "today" (nothing to
    keep) or no projects folder yet (no request either). OSError: the file is held by another program - nothing written"""
    b = _read(proj).get("before")
    if isinstance(b, dict):
        return b
    root = _proj(proj)
    if SHIPPED == "today" or not (make or os.path.isdir(root)):
        return None
    from studio import jsonio as JIO
    os.makedirs(root, exist_ok=True)
    p = path(proj)
    with JIO.locked(p):
        d = JIO.read_json(p, default={}, strict=True)
        d = d if isinstance(d, dict) else {}
        if not isinstance(d.get("before"), dict):
            slugs = sorted(s for s in os.listdir(root) if os.path.isfile(os.path.join(root, s, "job.json")))
            d["before"] = {"at": int(time.time() * 10) / 10.0, "slugs": slugs,      # (at rounded down: a later answer is never older)
                           "samples": [s for s in slugs if os.path.isfile(os.path.join(root, s, "plan.json"))
                                       and _opts(_j(os.path.join(root, s, "job.json"))).get("sample")]}
            JIO.write_json(p, d, indent=1, ensure_ascii=True)
    return d["before"]


def _made_before(job, proj=None, fs=None):
    """(2026-12-08) this request was made before this PC first ran the auto default (first_sight's record fs): its slug in the
    record's list, or - no slug (a hand-made job.json) - created before it; or a full request whose linked 60-second sample was
    planned before it (studio/brain.py _linked's link: that look carries over); or made --like one in the list (a sample of a
    full request from before; a full request from a sample from before, planned then or later); or sent by Team mode from a PC
    where it was made before (options.mix_before). fs None: no record needed; False: the file was held - a request counts as
    before until a call writes the record. (Not _before: that one words a MIX SET's old value)"""
    if not isinstance(job, dict) or not job:
        return False
    if _opts(job).get("mix_before") is True:              # (Team mode: made before Auto on its home PC - studio/teamsend.py)
        return True
    slug, cr = str(job.get("slug") or ""), job.get("created")
    if fs is False:
        return bool(slug or _num(cr))
    if not isinstance(fs, dict):
        return False
    if not slug:
        return bool(_num(cr) and _num(fs.get("at")) and cr < fs["at"])
    if slug in (fs.get("slugs") or []):
        return True
    o, root = _opts(job), _proj(proj)
    lk = str(o.get("like") or "")
    x = _j(os.path.join(root, lk, "job.json")) if lk and lk in (fs.get("slugs") or []) else None
    x = x if isinstance(x, dict) else None
    if o.get("sample") and x is not None and not _opts(x).get("sample"):
        return True                                       # (a sample previewing a full request from before: that request's look)
    if not o.get("sample") and x is not None and _opts(x).get("sample") and x.get("status") not in ("error", "cancelled"):
        return True                                       # (a full request from a sample from before - planned then or later)
    if o.get("sample"):
        return False
    for s in fs.get("samples") or []:                     # (a sample planned before: made --like this request, or it --like the sample)
        x = _j(os.path.join(root, s, "job.json"))
        if (isinstance(x, dict) and _opts(x).get("sample") and x.get("status") not in ("error", "cancelled")
                and (s == str(o.get("like") or "") or str(_opts(x).get("like") or "") == slug)
                and os.path.isfile(os.path.join(root, s, "plan.json"))):
            return True
    return False


def resolve(job=None, proj=None):
    """the mix this request follows -> (value, source): the module text's order of say. Source "word" / "switch" = as before the
    mix ("switch" with auto: THE BALANCE as RONA_BALANCE runs it); value "today" = as before the mix; (2026-12-08) source "before" =
    made before this PC first ran the auto default (first_sight - written here when the default is reached, slug or not): as before"""
    o = _opts(job)
    if "mix" in o:
        try:
            return parse(o["mix"], allow_default=False), "request"
        except ValueError:
            pass
    w = o.get("image_first")
    if w is False or (w is True and o.get("image_first_by") != "brain"):
        return "today", "word"
    s = saved(proj)
    if s is not None:
        return s, "setting"
    raw = switch_raw()
    if raw:
        return ("auto" if raw.lower() in _ON else "today"), "switch"
    ov = override()
    if ov is not None:
        return ov, "override"
    if SHIPPED != "today":                                # (2026-12-08) this PC's first sight of the auto default: an older request
        try:                                              #  keeps "today" (HOME's box resolves with no slug: the record is written too)
            fs = first_sight(proj)
        except OSError:                                   # (the file held by another program: a request counts as before this time)
            fs = False
        if _made_before(job, proj, fs):
            return "today", "before"
    return SHIPPED, "default"


def state(job=None, proj=None):
    """{"value", "source", "engaged": the mix sets the clips, "footage": the mix is off for it, "runs": THE BALANCE runs for it}"""
    v, s = resolve(job, proj)
    eng = s in MIX_SOURCES and engaged(v)
    foot = s in MIX_SOURCES and v == "footage"
    if eng:
        runs = True
    else:
        from studio import brain as B
        runs = not foot and B.balance_on()
    return {"value": v, "source": s, "engaged": eng, "footage": foot, "runs": bool(runs)}


def active(job=None, proj=None):
    """a mix of the member or the studio for this request (footage too) - not as before the mix"""
    v, s = resolve(job, proj)
    return s in MIX_SOURCES and v != "today"


def no_mix_reason(style):
    """a style whose videos take no mix -> why, in plain words ("" = it takes one)"""
    st = str(style or "")
    if not st:
        return "Rona Studio builds this video's style with its own clip rhythm"
    if st.startswith("stickman_"):
        return "a stickman video: drawn, no footage search"
    from studio import styles as S
    return "" if S.image_first_ok(st) else "its style keeps its own footage"


_REASONS = {"no style picked (Rona Studio builds the style)": "no style picked: Rona Studio builds the style with its own clip rhythm",
            "a style Rona Studio builds for this video (its own measured rhythm)":
                "Rona Studio builds this video's style with its own clip rhythm",
            "a stickman video (drawn - studio.stickman builds it)": "a stickman video: drawn, no footage search",
            "its style keeps its own footage": "its style keeps its own footage",
            "a commentary video (its footage is the work)": "a commentary video: its footage is the work",
            "a GTA 6 video (its footage is the game)": "a GTA 6 video: its footage is the game",
            "the voice-over's length is not known yet": "length"}


def member_reason(why):
    """a brain "off" why in the member's words; "length" = the voice-over's length is not known yet; None = no such reason"""
    return _REASONS.get(str(why or ""))


def hh(m):
    from studio import brain as B
    return B._hhmm(m)


def pct(k, n):
    return int(100.0 * float(k or 0) / float(n) + 0.5) if _num(n) and n > 0 else 0


def _rec(slug, job, proj, v, com=None):
    """THE BALANCE's record for this request at level v (nothing read back, nothing recorded)"""
    from studio import brain as B
    return B.balance(slug, job, com=com, root=os.path.join(_proj(proj), slug), force=v)


def _foot(slug, job):
    """this video's footage minutes as before the mix (the ESTIMATE's own: app.status footage_est, plain) - None: no pace known"""
    try:
        from app import status as STA
        return STA.footage_est(slug, job if isinstance(job, dict) else {}, skip=(slug,), plain=True)[1]
    except Exception:                                     # noqa: BLE001
        return None


def _secs(slug, job):
    try:
        from app import status as STA
        return STA._secs_of(slug, job if isinstance(job, dict) else {})[0]
    except Exception:                                     # noqa: BLE001
        return None


def _off_reason(rec):
    """a level's record that is off for a reason the member reads -> that reason ("" = on, no length yet, or no such reason)"""
    if (rec or {}).get("on"):
        return ""
    r = member_reason((rec or {}).get("why"))
    return "" if r in (None, "length") else r


def limit_line(rec, asked):
    """the MIX LIMIT line of a level a limit changed ("" = none); asked = the level's own share"""
    kind, n = (rec.get("mix") or {}).get("limit"), rec.get("shots")
    if not kind:
        return ""
    tail = f" - about {pct(rec['clips'], n)} % instead of {int(100.0 * float(asked or 0) + 0.5)} %"
    if kind == "floor":
        return (f"MIX LIMIT: every video keeps at least {pct(rec['floor'], n)} % moving clips (most of the first minute and the "
                f"action lines keep theirs){tail}")
    if kind == "event":
        return f"MIX LIMIT: a news event or sport video keeps at least {pct(rec['floor'], n)} % moving clips for its real footage{tail}"
    if kind == "clipled":
        return f"MIX LIMIT: this style is clip-led: it keeps at least half moving clips{tail}"
    return f"MIX LIMIT: the mix never goes above this style's own share, about {pct(rec['ceil'], n)} % moving clips{tail}"


def desc(v, rec=None, foot=None, style=None):
    """a level for one video in plain words (MIX SET); style: the video's own ("" = Rona Studio builds it) - footage on a style with no
    mix keeps that style's own look"""
    if v == "footage":
        return (("footage: its style's own look, as before the mix" if style is not None and no_mix_reason(style) else
                 "footage: mostly moving clips, as before the mix") + " (nothing swapped for photos)"
                + (f", footage about {hh(foot)} on this PC" if _num(foot) else ""))
    if rec and rec.get("on"):
        return (f"{label(v)}: about {pct(rec['clips'], rec['shots'])} % moving clips ({rec['clips']} clips, {rec['photos']} photos of "
                f"about {rec['shots']} shots), footage about {hh(rec['est_min'])} on this PC")
    r = _off_reason(rec)
    if r:
        return f"{label(v)}, not for this video - {r}"
    if v == "auto":
        return "auto: this PC's speed decides - its clips and time once the voice-over's length is known"
    return (f"{label(v)}: about {int(100.0 * (target(v) or 0) + 0.5)} % moving clips - its clips and time once the voice-over's length "
            f"is known")


def _src(s):
    return SOURCE_WORDS.get(s, str(s))


def _yn(j):
    return "yes" if _opts(j).get("image_first") is True else "no"


def planned_line(pb):
    """the PLANNED line: what the plan's post-pass made with the mix (plan.json "balance")"""
    m = pb.get("mix") if isinstance(pb.get("mix"), dict) else {}
    n, k, g = int(pb.get("shots") or 0), int(pb.get("clips") or 0), int(pb.get("graphics") or 0)
    return (f"MIX: {label(m.get('value'))} - planned: {k} of {n} shots are moving clips (about {pct(k, n)} %), {pb.get('photos')} photos"
            + (f", {g} motion graphics" if g else "") + f", footage about {hh(pb.get('est_min') or 0)} on this PC ({_src(m.get('source'))}; "
            "fixed now that its shots are planned)")


def _plan_bal(proj, slug):
    """(plan.json there?, its "balance" record or None)"""
    pl = os.path.join(_proj(proj), slug, "plan.json")
    if not os.path.exists(pl):
        return False, None
    p = _j(pl)
    pb = p.get("balance") if isinstance(p, dict) else None
    return True, (pb if isinstance(pb, dict) else None)


def _busy(slug, status, ap):
    return (f"MIX: {slug} is {status} - the mix is chosen while a request waits for the Claude console, before its plan"
            + ("; a Channel Autopilot video follows the member's saved choice, else the studio's default (Auto): python -m studio.mix "
               "set <value> (Autopilot has no mix of its own)" if ap else ""))


def asked(proj=None):
    """the CLIPS AND PHOTOS question's record (.mix.json "asked": {"slug", "at", "answer", "by": "asked" | "set", "value"}) - None:
    never asked and nothing ever saved, or (2026-12-08) an answer given before this PC first ran the auto default with no level saved
    (_stale: it meant "as before" - asked once more)"""
    d = _read(proj)
    a = d.get("asked")
    return a if isinstance(a, dict) and not _stale(a, d) else None


def _stale(a, d):
    """(2026-12-08) an "asked" record older than .mix.json's "before" record while no level is saved (a saved level wins)"""
    b = d.get("before")
    if not (isinstance(b, dict) and _num(b.get("at")) and _num(a.get("at")) and a["at"] < b["at"]):
        return False
    try:
        parse(d.get("mix"), allow_default=False)
    except ValueError:
        return True
    return False


def _mark_asked(rec, proj=None):
    """the answer "keep" into .mix.json "asked" (once, under its lock: an answer given stays the first) -> written? OSError: the file
    is held by another program - nothing written"""
    from studio import jsonio as JIO
    p = path(proj)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        d = JIO.read_json(p, default={}, strict=True)
        d = d if isinstance(d, dict) else {}
        if isinstance(d.get("asked"), dict) and not _stale(d["asked"], d):   # (2026-12-08: an answer from before Auto - replaced)
            return False
        d["asked"] = rec
        JIO.write_json(p, d, indent=1, ensure_ascii=True)
    return True


def _chat_req(j):
    """a request the member's Claude makes in the chat - not a sample, a Channel Autopilot video, the page's own runner or a Team
    mode video (app.status long_lines / start_lines' rule, and Team mode's: its mix cannot change on one PC)"""
    o = _opts(j)
    return not (o.get("sample") or o.get("autopilot") or o.get("runner") not in (None, "claude") or (j or {}).get("team"))


def _brain_photos(slug, j, com=None, proj=None):
    """as before the mix, the brain turns more photos on by itself for this video (a long one: studio/brain.py photos)"""
    try:
        from studio import brain as B
        ph = B.photos(slug, j, com=com, root=os.path.join(_proj(proj), slug))
    except Exception:                                     # noqa: BLE001 - (the plain words then)
        return False
    return bool(ph.get("on") and ph.get("by") == "brain")


def _by_itself():
    """the brain still turns more photos on by itself for a long video (studio/brain.py BY_ITSELF - off since 2026-12-05)"""
    try:
        from studio import brain as B
        return bool(B.BY_ITSELF)
    except Exception:                                     # noqa: BLE001 - (cannot tell: the words of the shipped rule)
        return False


def _today_words(slug, j, com=None, proj=None):
    """as before the mix for THIS video in plain words (the question's "now", the kept MIX line)"""
    if _brain_photos(slug, j, com, proj):
        return "as before the mix - more photos by itself for this long video (about half the shots; its MORE PHOTOS line)"
    fm = _foot(slug, j)
    return "as before the mix - mostly moving clips" + (f", footage about {hh(fm)} on this PC" if _num(fm) else "")


def slider(rec, r1=False):
    """THE SLIDER (HOME's Clips and photos box - so the Editor's -, a waiting video's card): the percents in steps of STEP that this
    video takes as they are (no limit changes them), from its auto record (shots, graphics, c, p, floor, ceil) -> {"min", "max",
    "points": [[pct, clips, photos, minutes, level], ...]} - level: "designed" / "mixed" where the notch is that level's share (the
    slider saves the level then), else None; None = no notch. THE BALANCE's own numbers (mix_k, balance_est): the slider, the levels,
    the chat and the plan say the same. r1: the minutes rounded as a request's record rounds them (studio/brain.py balance). One
    notch per video: two percents that make the same clips (a short video) are one notch - Designed's or Mixed's, else the nearer"""
    from studio import brain as B
    if not isinstance(rec, dict):
        return None
    n, g = int(rec.get("shots") or 0), int(rec.get("graphics") or 0)
    if n <= 0 or not all(_num(rec.get(x)) for x in ("c", "p", "floor", "ceil")):
        return None
    lv = {int(100.0 * t + 0.5): k for k, t in TARGET.items()}
    pts, at = [], {}
    for v in range(STEP, 100, STEP):
        k, raw = B.mix_k(v, n, g, rec["c"], rec["p"], 0, rec["floor"], rec["ceil"])
        if raw != k:                                      # (a limit would change it: not a notch here)
            continue
        m = B.balance_est({"clips": k, "shots": n, "graphics": g, "c": rec["c"], "p": rec["p"]})
        p = [v, int(k), max(0, n - g - int(k)), max(1, int((round(m, 1) if r1 else m) + 0.5)), lv.get(v)]
        i = at.get(int(k))
        if i is None:
            at[int(k)] = len(pts)
            pts.append(p)
        elif not pts[i][4] and (p[4] or abs(v - pct(k, n)) < abs(pts[i][0] - pct(k, n))):
            pts[i] = p                                    # (two percents, one video: Designed's or Mixed's notch, else the nearer)
    return {"min": pts[0][0], "max": pts[-1][0], "points": pts} if pts else None


def _ask_due(slug, j, com=None, proj=None):
    """the CLIPS AND PHOTOS question is due -> this video's auto record, else None: a waiting chat video (_chat_req) before its
    plan, a style that takes a mix, its length known, following nothing the member chose (ASK_SOURCES) and never asked;
    RONA_NO_SUGGEST (a run nobody reads, a test), RONA_MIX_DEFAULT=today (this PC keeps its videos as before the mix) or a planned
    60-second sample linked to it (studio/brain.py _sample_look: its look carries over - the member saw it) - never; ASK off - never"""
    if not ASK:                                           # ASK off: never asked
        return None
    from studio import effort as EF
    if not isinstance(j, dict) or j.get("kind") in EF.TOOLS or str(j.get("status") or "waiting") != "waiting":
        return None
    if os.environ.get("RONA_NO_SUGGEST") or not _chat_req(j) or asked(proj) is not None or _plan_bal(proj, slug)[0]:
        return None
    v_, s_ = resolve(j, proj)
    if no_mix_reason(_opts(j).get("style")) or s_ not in ASK_SOURCES or (s_ == "override" and v_ == "today"):
        return None
    try:
        from studio import brain as B
        if B._sample_look(os.path.join(_proj(proj), slug), j) is not None:
            return None
    except Exception:                                     # noqa: BLE001 - (no sample known: as any other video)
        pass
    ra = _rec(slug, j, proj, "auto", com)
    return ra if ra.get("on") else None


_TAIL = {"auto": " - recommended: this PC's speed decides", "footage": " - the mix off", "top": " - the most clips this video takes",
         "low": " - the fewest clips: the shortest footage step"}


def ask_lines(slug, job, com=None, proj=None):
    """app.status show's CLIPS AND PHOTOS block (the module text's BEFORE THE VIDEO) - [] = not due. It takes the MIX line's place:
    this video now, three suggestions (auto first - recommended - unless it is what the video has: then "keep it" is; the others
    with the most clips first), keep it, the exact way, the limits that change a level, and the one command for the answer"""
    j = job if isinstance(job, dict) else {}
    ra = _ask_due(slug, j, com, proj)
    if not ra:
        return []
    v, s = resolve(j, proj)
    n, sty = ra["shots"], str(_opts(j).get("style") or "")
    recs = {"auto": ra, "designed": _rec(slug, j, proj, "designed", com), "mixed": _rec(slug, j, proj, "mixed", com)}
    if isinstance(v, int) and not isinstance(v, bool) and v not in recs:
        recs[v] = _rec(slug, j, proj, v, com)
    sl = slider(ra, True)
    pts = (sl or {}).get("points") or []
    role = {}
    for pt, rl in ((pts[-1], "top"), (pts[0], "low")) if pts else ():
        if pt[0] not in recs:
            recs[pt[0]] = {"on": True, "clips": pt[1], "shots": n, "photos": pt[2], "est_min": pt[3]}
            role[pt[0]] = rl
    foot, photos_today = _foot(slug, j), v == "today" and _brain_photos(slug, j, com, proj)

    def share(x):
        if x == "footage":
            return 101                                    # (mostly moving clips: the most clips, for the order)
        r = recs.get(x)
        return (x if isinstance(x, int) else pct(r["clips"], n)) if r and r.get("on") else None

    def words(x):
        if x == "footage":
            return desc("footage", None, foot, sty)
        r = recs[x]
        return (f"{label(x)}: about {share(x)} % moving clips ({r['clips']} clips, {r['photos']} photos of about {n} shots), footage "
                f"about {hh(r['est_min'])} on this PC")

    def same(x, y):
        return x == y and type(x) is type(y)

    def kk(x):                                            # (an option's clip count: two buttons never give the same video)
        r = recs.get(x)
        return 10 ** 6 if x == "footage" else (r["clips"] if r and r.get("on") else None)
    seen_k, seen_s = ({kk(v)}, {share(v)}) if engaged(v) else (set(), set())
    picked = []
    for x in (["auto"] + (["footage"] if photos_today else []) + ["mixed", "designed"] + (["footage"] if v != "today" else [])
              + list(role)):                          # (a long video the brain gives more photos by itself: the mix off right after auto)
        k, sh = kk(x), share(x)
        if same(x, v) or k is None or k in seen_k or sh in seen_s or (x in TARGET and (recs[x].get("mix") or {}).get("limit")):
            continue                                      # (the same video twice, or a level a limit would change: its notch says it)
        seen_k.add(k)
        seen_s.add(sh)
        picked.append(x)
        if len(picked) == 3:
            break
    first = [x for x in picked if x == "auto"]
    rest = sorted((x for x in picked if x != "auto"), key=lambda x: -kk(x))
    now = ("nothing chosen - " + _today_words(slug, j, com, proj) if v == "today" else words(v)) + f" ({_src(s)})"
    keep = "keep it - " + now + (_TAIL["auto"] if v == "auto" else "")
    btns = [words(x) + _TAIL.get(role.get(x, x), "") for x in first + rest]
    btns = [keep] + btns if v == "auto" else btns + [keep]
    out = ["CLIPS AND PHOTOS - this member never chose how much of a video is moving clips and how much is photos: ask it ONCE now, "
           "before the plan - ONE question, these lines as reply buttons in this order, in plain words (a plan or start question "
           "printed here too goes in the same message):",
           f"  this video now: {now}"]
    out += [f"  {i}. {b}" for i, b in enumerate(btns, 1)]
    out.append(f"  exact: the member may type any whole number from {pct(ra['floor'], n)} to {pct(ra['ceil'], n)} (% moving clips) - or "
               f"drag the slider in HOME's Clips and photos box (the Editor has it too), {STEP} % a step")
    for x in picked + ([v] if engaged(v) else []):
        r = recs.get(x)
        if (x in TARGET or _num(x)) and r and r.get("on") and (r.get("mix") or {}).get("limit"):
            out.append(limit_line(r, target(x)))
    shown = {x: recs[x] for x in picked + [v] if x in recs and recs[x].get("on") and "est_min" in recs[x]}
    if (v in ("today", "footage") or "footage" in picked) and shown and _slower(shown, foot):
        out.append("NOTE: the footage time comes from this PC's past videos and the others from its clip and photo times - they line up "
                   "once this PC has made a video with the mix.")
    out.append(f"ANSWER: python -m studio.mix asked {slug} <the button's level: auto|designed|mixed|footage|a number>|keep - the member's "
               f"choice for this video and every next one (HOME's Clips and photos box changes it any time); asked once, never again")
    return out


def show_lines(slug, job, com=None, proj=None):
    """app.status show's MIX lines -> (lines, replace: they replace the BALANCE / IMAGE-FIRST / MORE PHOTOS lines); ([], False) = as
    before the mix"""
    from studio import effort as EF
    j = job if isinstance(job, dict) else {}
    o = _opts(j)
    if j.get("kind") in EF.TOOLS:
        return [], False
    pl = _j(os.path.join(_proj(proj), slug, "plan.json"))
    pb = pl.get("balance") if isinstance(pl, dict) else None
    if isinstance(pb, dict) and isinstance(pb.get("mix"), dict):
        return [planned_line(pb)], True
    if isinstance(pl, dict) and pl.get("shots"):
        return [], False
    v, s = resolve(j, proj)
    cmd = f"every level with its time: python -m app.status mix {slug}"
    if s == "word":
        sv = saved(proj)
        if sv is None:
            return [], False
        yn = "yes (--image-first)" if _yn(j) == "yes" else "no (--no-image-first)"
        return [f"MIX: not used for this request - its own more-photos {yn} decides, as before the mix; the member's saved choice "
                f"({label(sv)}) is for requests with no word of their own"
                + (f" (python -m app.status mix {slug} <value> replaces it)" if str(j.get("status") or "waiting") == "waiting" else "")], False
    if (ASK and v == "today" and s in ASK_SOURCES and asked(proj) is not None and _chat_req(j) and not no_mix_reason(o.get("style"))
            and str(j.get("status") or "waiting") == "waiting" and not _off_reason(_rec(slug, j, proj, "auto", com))):
        return [f"MIX: {_today_words(slug, j, com, proj)} (no choice saved - the member knows the mix: HOME's Clips and photos box or "
                f"their word changes it while the video waits; {cmd})"], False
    if s == "switch" and v == "today" and SHIPPED != "today" and not no_mix_reason(o.get("style")):   # (2026-12-08) said once a video
        ov = override()                                   # (what removing the line gives: this PC's RONA_MIX_DEFAULT, else Auto)
        return [f"MIX: RONA_BALANCE={switch_raw()} on this PC keeps every video as before the mix - remove that line from the env file "
                + ("to use the studio's default (Auto)" if ov is None else f"to use this PC's RONA_MIX_DEFAULT ({label(ov)})")], False
    if s not in MIX_SOURCES or v == "today":
        return [], False
    length = f"MIX: {label(v)} ({_src(s)}) - worked out once the voice-over's length is known"
    if v == "footage":
        if no_mix_reason(o.get("style")):                 # (a style with no mix: footage changes nothing - as before, no line)
            return [], False
        if not _secs(slug, j):
            return [length], True
        fm = _foot(slug, j)
        head = "MIX: footage - as before the mix: nothing swapped for photos (mostly moving clips)"
        return [(f"{head}, footage about {hh(fm)} on this PC" if _num(fm) else
                 f"{head} - footage: no time measured on this PC yet, its first video measures it") + f" ({_src(s)}; {cmd})"], True
    from studio import brain as B
    rec = B.balance(slug, job, com=com, root=os.path.join(_proj(proj), slug))
    if not rec.get("on"):
        r = member_reason(rec.get("why"))
        if r is None:
            return [], False
        return ([length] if r == "length" else ["MIX: not for this video - " + r]), True
    e, t0 = rec.get("est_min"), rec.get("today_min")
    ins = f" instead of about {hh(t0)} as before the mix" if _num(t0) and _num(e) and t0 >= e + 1 else ""
    out = [f"MIX: {label(v)} - about {pct(rec['clips'], rec['shots'])} % moving clips: {rec['clips']} clips and {rec['photos']} photos "
           f"of about {rec['shots']} shots, footage about {hh(e)} on this PC{ins} ({_src(s)}; {cmd})"]
    if (rec.get("mix") or {}).get("limit"):
        out.append(limit_line(rec, target(v)))
    fb = o.get("footage_budget")
    if _num(fb) and fb > 0 and v != "auto":
        out.append(f"MIX: the footage budget counts only with auto - this request follows {_src(s)} ({label(v)}); to use it: python -m "
                   f"app.status mix {slug} auto")
    return out, True


def _how(c_runs, p_runs):
    if c_runs and p_runs:
        return "measured here"
    if not (c_runs or p_runs):
        return "typical times - not measured here yet"
    return "the clip time measured here, the photo time typical" if c_runs else "the photo time measured here, the clip time typical"


def _rows(recs, own, foot, cur, req=True):              # (req: a request's table - its number row is for this video)
    """the levels' rows + one MIX LIMIT line per limited fixed level, and the NOTE (or []): recs {level: its record}, own (an int
    level, None: none), foot (the footage minutes as before the mix, None: not measured), cur (the level marked "<- now", None)"""
    out, lim = [], []
    for lv in ("auto", "designed", "mixed") + ((own,) if own is not None else ()):
        r = recs[lv]
        n, k, lt = r["shots"], r["clips"], (r.get("mix") or {}).get("limit")
        if lv == "auto":
            tail = (" (the fewest a video keeps: this PC is slow at finding clips)" if k == r["floor"] else
                    " (this PC finds them in time: all the clips the style allows)" if k == r["ceil"] else " (this PC's speed decides)")
        else:
            tail = " (this video's limit)" if lt else ""
            if lt:
                lim.append(limit_line(r, target(lv)))
        now = "   <- now" if cur is not None and cur == lv and type(cur) is type(lv) else ""
        out.append(f"  {label(lv):<10} about {pct(k, n):>2} % moving clips - {k:>3} clips, {r['photos']:>3} photos - footage about "
                   f"{hh(r['est_min'])} on this PC{tail}{now}")
    now = "   <- now" if cur == "footage" else ""
    out.append(f"  {'footage':<10} mostly moving clips, as before the mix (nothing swapped for photos) - footage"
               + (f" about {hh(foot)} on this PC{now}" if _num(foot) else f": no time measured on this PC yet (its first video measures it){now}"))
    a = recs["auto"]
    out.append(f"  {'a number':<10} any whole number from {pct(a['floor'], a['shots'])} to {pct(a['ceil'], a['shots'])} (% moving clips)"
               + (" for this video" if req else ""))
    note = (["NOTE: the footage time comes from this PC's past videos and the others from its clip and photo times - they line up once "
             "this PC has made a video with the mix."] if _slower(recs, foot) else [])
    return out + lim, note


def _slower(recs, foot):
    """the footage time (this PC's past videos) under a level's (its clip and photo times): the two do not line up yet"""
    return bool(_num(foot) and any(foot < r["est_min"] for r in recs.values()))


def _cur(v, s):
    """the level a table marks "<- now" (None: none)"""
    return v if (s in MIX_SOURCES and v != "today") or (s == "switch" and v == "auto") else None


def table_lines(slug, job, proj=None):
    """python -m app.status mix <slug>: every level for THIS request - its moving clips, photos and footage time on THIS PC"""
    from studio import brain as B, effort as EF
    from app import status as STA
    j = job if isinstance(job, dict) else {}
    o = _opts(j)
    if j.get("kind") in EF.TOOLS:
        return [f"MIX: {slug} is a {j['kind']} request - it has its own desk, no mix there"]
    remake = (f"Another mix = the video made again: python -m app.status new --like {slug} --mix <value>, then python -m app.status "
              f"error {slug} \"replaced by <new slug>\" (only on the member's word)")
    there, pb = _plan_bal(proj, slug)
    if there:
        if pb and isinstance(pb.get("mix"), dict):
            return [planned_line(pb), "Fixed now: its shots are planned. " + remake]
        return [f"MIX: {slug}'s shots are planned - its clips and photos are fixed now. " + remake]
    st = str(j.get("status") or "waiting")
    if st != "waiting":
        return [_busy(slug, st, bool(o.get("autopilot") or o.get("runner") == "autopilot"))]
    style = str(o.get("style") or "")
    r = no_mix_reason(style)
    ra = {} if r else _rec(slug, j, proj, "auto")
    r = r or _off_reason(ra)
    if r:
        return [f"MIX: no mix for {slug} - {r}"]
    if not ra.get("on"):
        if member_reason(ra.get("why")) == "length":
            return [f"MIX for {slug}: its voice-over's length is not known yet - every level with its time once it is (its script or "
                    f"voice-over first)"]
        return [f"MIX: no mix for {slug} - {ra.get('why')}"]
    v, s = resolve(j, proj)
    recs = {"auto": ra, "designed": _rec(slug, j, proj, "designed"), "mixed": _rec(slug, j, proj, "mixed")}
    own = v if isinstance(v, int) and not isinstance(v, bool) else None
    if own is not None:
        recs[own] = _rec(slug, j, proj, own)
    foot = _foot(slug, j)
    out = [f"MIX for {slug} - about {hh((_secs(slug, j) or 0) / 60.0)} of voice-over = about {ra['shots']} shots of about "
           f"{STA._shot_s(style)[0]:g} s ({style}); this PC: {'download proxies' if B._proxy() else 'no download proxy'}, a clip about "
           f"{ra['c']:.0f} s and a photo about {ra['p']:.0f} s to find ({_how(ra.get('c_runs'), ra.get('p_runs'))})"]
    rows, note = _rows(recs, own, foot, _cur(v, s))
    out += rows
    if s == "request":
        out.append(f"NOW: this request's own choice ({label(v)})")
    elif s == "setting":
        out.append(f"NOW: the member's saved choice ({label(v)}) - python -m studio.mix shows or changes it")
    elif s == "word":
        out.append(f"NOW: its own more-photos {_yn(j)} decides, as before the mix (a level here replaces it)")
    elif s == "switch":
        out.append("NOW: RONA_BALANCE is on on this PC: the automatic level, as the owner's test runs it (a level here replaces it for "
                   "this request)" if v == "auto" else "NOW: as before the mix (RONA_BALANCE is off on this PC)")
    elif s == "override":
        out.append(f"NOW: RONA_MIX_DEFAULT on this PC ({label(v)})" if v != "today" else
                   "NOW: as before the mix (RONA_MIX_DEFAULT=today on this PC)")
    elif s == "before":                                   # (2026-12-08) a request made before this PC first ran the auto default
        out.append("NOW: made before Auto became the studio's default - as before the mix (a level here replaces it for this request)")
    else:
        out.append("NOW: nothing chosen - as before the mix (mostly moving clips; " + ("more photos by itself when a video's footage "
                   "would take an hour or more on this PC" if _by_itself() else "more photos only when the member chooses them") + ")"
                   if v == "today" else f"NOW: the studio's default ({label(v)})")
    return out + note + ["Most of the first minute keeps its clips (about 70 %), and a photo-only stretch over 30 s gets a clip where the "
                         "style's share allows: the plan may add a few clips (its ESTIMATE then says so).",
                         f"SET while it waits, before its plan: python -m app.status mix {slug} auto|designed|mixed|footage|<percent>|default"]


def _own(o):
    try:
        return parse(o["mix"], allow_default=False) if "mix" in o else None
    except ValueError:
        return None


def _before(b, word):
    v, s = b["value"], b["source"]
    if s == "request":
        return f"its own choice: {label(v)}"
    if s == "setting":
        return f"the member's saved choice: {label(v)}"
    if s == "word":
        return f"its own more-photos {word or 'yes'}"
    if s == "switch" and v == "auto":
        return "the automatic level RONA_BALANCE turns on"
    if s == "before":                                     # (2026-12-08)
        return SOURCE_WORDS["before"]
    if v == "today":
        return "nothing chosen, as before the mix"
    if s == "override":
        return f"RONA_MIX_DEFAULT on this PC: {label(v)}"
    return f"the studio's default: {label(v)}"


def set_request(slug, value, proj=None):
    """python -m app.status mix <slug> <value>: THIS waiting request's own mix, before its plan ("default" = none of its own) -> the
    lines to print; Refused (.code, .msg) when it cannot take it now"""
    from studio import effort as EF, jsonio as JIO
    raw = str(value if value is not None else "").strip()
    try:
        v = parse(raw)
    except ValueError:
        raise Refused("bad", f"MIX: {raw} is not a level - auto, designed, mixed, footage, default or a whole number of percent from 0 "
                             f"to 100 (30 = about 30 % moving clips)") from None
    p = os.path.join(_proj(proj), slug, "job.json")
    j = _j(p)
    if not isinstance(j, dict):
        raise Refused("none", f"MIX: no mix for {slug} - its request could not be read")
    o = _opts(j)
    if j.get("kind") in EF.TOOLS:
        raise Refused("desk", f"MIX: {slug} is a {j['kind']} request - it has its own desk, no mix there")
    there, pb = _plan_bal(proj, slug)
    if there:
        m = (pb or {}).get("mix")
        br = f" ({label(m.get('value'))}: about {pct(pb.get('clips'), pb.get('shots'))} % moving clips)" if isinstance(m, dict) else ""
        raise Refused("planned", f"MIX: {slug}'s shots are planned{br} - its clips and photos are fixed now. Another mix = the video made "
                                 f"again: python -m app.status new --like {slug} --mix {raw}, then python -m app.status error {slug} "
                                 f"\"replaced by <new slug>\" (only on the member's word)")
    from studio import teamflag
    try:
        teamflag.guard_job(slug, j, "change its clips and photos")
    except SystemExit as e:                               # (the home PC: the guard's own line - how to take it back; the other PC:
        home = (j.get("team") or {}).get("role") == "home" and isinstance(e.code, str) and e.code.strip()   #  ours, not its start)
        raise Refused("team", e.code if home else _TEAM.format(slug=slug)) from None
    st = str(j.get("status") or "waiting")
    if st != "waiting":
        raise Refused("busy", _busy(slug, st, bool(o.get("autopilot") or o.get("runner") == "autopilot")))
    if v not in ("footage", "default"):
        r = no_mix_reason(o.get("style")) or _off_reason(_rec(slug, j, proj, v))
        if r:
            raise Refused("none", f"MIX: no mix for {slug} - {r}")
    before = state(j, proj)
    with JIO.locked(p):                                   # (one read-modify-write of job.json: the page runner and the console take
        jj = JIO.read_json(p, strict=True)                #  the same lock)
        if not isinstance(jj, dict):
            raise Refused("none", f"MIX: no mix for {slug} - its request could not be read")
        oo = jj.get("options")
        if not isinstance(oo, dict):
            oo = jj["options"] = {}
        own0, w0 = _own(oo), oo.get("image_first")
        word = "yes" if w0 is True and oo.get("image_first_by") != "brain" else "no" if w0 is False else ""
        if v == "default":                                # (its own mix or its own more-photos word goes: it follows the saved
            if "mix" not in oo and not word:              #  choice, else the studio's default)
                return [f"MIX: {slug} has no mix of its own - nothing changed"]
            oo.pop("mix", None)
            if word:
                for k in ("image_first", "image_first_by", "image_first_why"):
                    oo.pop(k, None)
        else:
            if own0 is not None and own0 == v and type(own0) is type(v):
                return [f"MIX: {slug} has {label(v)} already - nothing changed"]
            oo["mix"] = v                                 # (one control: its own more-photos word goes - the mix decides now)
            for k in ("image_first", "image_first_by", "image_first_why"):
                oo.pop(k, None)
        JIO.write_json(p, jj, indent=1, ensure_ascii=True)
    sty = str(o.get("style") or "")                       # (footage on a style with no mix: that style's own look)
    if v == "default":
        gone = f"; its own more-photos {word} is removed" if word else ""
        sv = saved(proj)
        if sv is not None:
            return [f"MIX SET: {slug} follows the member's saved choice again: "
                    f"{desc(sv, None if sv == 'footage' else _rec(slug, jj, proj, sv), _foot(slug, jj), sty)}{gone}"]
        a = state(jj, proj)
        av, asrc = a["value"], a["source"]
        fw = ("the automatic level RONA_BALANCE turns on" if asrc == "switch" and av == "auto" else "as before the mix" if av == "today"
              else f"RONA_MIX_DEFAULT on this PC: {label(av)}" if asrc == "override" else f"the studio's default: {label(av)}")
        return [f"MIX SET: {slug} has no choice of its own again - {fw}{gone}"]
    rec = None if v == "footage" else _rec(slug, jj, proj, v)
    out = [f"MIX SET: {slug} - {desc(v, rec, _foot(slug, jj) if v == 'footage' else None, sty)} - this request's own choice now "
           f"(before: {_before(before, word)})" + (f"; it replaces this request's own more-photos {word}" if word else "")]
    if rec and rec.get("on") and (rec.get("mix") or {}).get("limit"):
        out.append(limit_line(rec, target(v)))
    fb = _opts(jj).get("footage_budget")
    if _num(fb) and fb > 0 and v != "auto":
        out.append(f"MIX: its footage budget counts only with auto - not used with {label(v)}")
    return out


def _frame(seconds=None, style="", proj=None):
    """every level for a voice-over of `seconds` (None: a typical 10-minute one) in `style` ("" or a style that keeps its own footage:
    a typical style) on THIS PC - THE BALANCE's own numbers (brain._bounds, mix_k, mix_limit, balance_est) with app.status's shot
    length and pace, so the page, the CLI and the chat say the same"""
    from studio import brain as B, styles as S
    from app import status as STA
    secs = float(seconds) if _num(seconds) and 0 < seconds <= 36000 else None
    base = secs or TYPICAL_S
    st = str(style) if style and S.get(style) else ""
    none = "style" if st and no_mix_reason(st) else ""
    stl = S.get(st) if st and not none else None
    shot_s = STA._shot_s(st if stl else None)[0]
    n = max(1, round(base / shot_s))
    share_m, measured = B._style_share(stl) if stl else (B.CEIL, False)
    ev = bool(stl) and bool(B._SPORT.search(f"{stl.get('niche') or ''} {stl.get('id') or ''}"))
    _fl, cled, floor_n, ceil_n = B._bounds(n, share_m, measured, ev)
    cs = B.costs(proj=proj)
    c, p = cs["c"], cs["p"]
    budget = max(B.BUDGET_MIN, B.BUDGET_PER * base / 60.0)
    pace = STA._pace()[0]
    if pace is None and not STA._nvidia():
        pace = STA.NO_GPU_MIN
    sv, recs = saved(proj), {}
    for v in ("auto", "designed", "mixed") + ((sv,) if isinstance(sv, int) else ()):
        k, raw = B.mix_k(v, n, 0, c, p, budget, floor_n, ceil_n)
        r = {"clips": k, "shots": n, "graphics": 0, "photos": n - k, "c": c, "p": p, "floor": floor_n, "ceil": ceil_n,
             "mix": {"value": v, "limit": B.mix_limit(raw, k, ev, cled)}}
        r["est_min"] = B.balance_est(r)
        recs[v] = r
    return {"secs": secs, "n": n, "shot_s": shot_s, "none": none, "c": c, "p": p, "c_runs": cs["c_runs"], "p_runs": cs["p_runs"],
            "proxy": bool(cs.get("proxy")), "foot": n * pace if pace is not None else None, "recs": recs, "saved": sv}


def _pack(r, lim=True):
    d = {"pct": pct(r["clips"], r["shots"]), "clips": r["clips"], "photos": r["photos"], "min": max(1, int(r["est_min"] + 0.5))}
    if lim:
        d["limit"] = (r.get("mix") or {}).get("limit") or ""
    return d


def _limits(recs):
    """the distinct limits of the fixed levels -> [{"kind", "pct"}] in the order clipled, event, floor, ceil"""
    got = {r["mix"]["limit"]: r for lv, r in recs.items() if lv != "auto" and (r.get("mix") or {}).get("limit")}
    return [{"kind": k, "pct": pct(got[k]["ceil"] if k == "ceil" else got[k]["floor"], got[k]["shots"])}
            for k in ("clipled", "event", "floor", "ceil") if k in got]


def _levels(recs, own, foot, look="mostly"):
    return {"auto": _pack(recs["auto"], False), "designed": _pack(recs["designed"]), "mixed": _pack(recs["mixed"]),
            "footage": {"min": max(1, int(foot + 0.5)) if _num(foot) else None, "look": look},
            "own": dict(_pack(recs[own]), value=own) if own is not None else None}


def page_view(seconds=None, style="", proj=None):
    """HOME's Clips and photos box (app/mix_api.py): every level for this script (seconds; None = a typical 10-minute video) on
    THIS PC, the member's saved choice and what a request with no choice of its own follows now"""
    f = _frame(seconds, style, proj)
    v, s = resolve(None, proj)
    sv = f["saved"]
    return {"saved": sv, "now": {"value": v, "source": s}, "shipped": SHIPPED, "secs": int(f["secs"]) if f["secs"] else None,
            "levels": _levels(f["recs"], sv if isinstance(sv, int) else None, f["foot"], "style" if f["none"] else "mostly"),
            "limits": _limits(f["recs"]), "none": f["none"], "note": _slower(f["recs"], f["foot"]),
            "slider": None if f["none"] else slider(f["recs"]["auto"]), "asked": asked(proj) is not None, "ask": ASK}


def card_view(slug, job, proj=None):
    """a video's Clips and photos on its card in My videos (app/mix_api.py) -> {"state": "set" | "planned" | "busy" | "team" | "",
    "own", "word", "follow", "levels", "limits", "secs", "planned", "first", "note": the times do not line up yet}"""
    from studio import effort as EF
    j = job if isinstance(job, dict) else {}
    o = _opts(j)
    w, t = o.get("image_first"), told(proj)
    fv, fs = resolve({"options": {k: o[k] for k in ("like", "sample") if k in o}, "slug": slug, "created": j.get("created")},
                     proj)                                # (2026-12-08: no choice of its own, but its own age - "before" keeps its look)
    out = {"state": "", "own": _own(o), "word": "yes" if w is True and o.get("image_first_by") != "brain" else "no" if w is False else None,
           "follow": {"value": fv, "source": fs}, "levels": None, "limits": [], "note": False, "secs": None,
           "planned": None, "slider": None,
           "first": ({k: t.get(k) for k in ("pct", "min", "min0")}
                     if t and t.get("slug") == slug and t.get("by") == "page" and not t.get("seen") else None)}
    status, tb = str(j.get("status") or "waiting"), j.get("team") if isinstance(j.get("team"), dict) else {}
    if j.get("kind") in EF.TOOLS:
        return out
    there, pb = _plan_bal(proj, slug)
    if there:
        if isinstance((pb or {}).get("mix"), dict):
            out["state"], out["planned"] = "planned", {"value": pb["mix"].get("value"), "pct": pct(pb.get("clips"), pb.get("shots"))}
        return out
    if (tb.get("role") == "home" and status == "sent") or (tb.get("role") == "worker" and (status == "returned" or not tb.get("claimed"))):
        out["state"] = "team"
        return out
    if status != "waiting":
        out["state"] = "" if status in ("done", "error", "cancelled") else "busy"
        return out
    if no_mix_reason(o.get("style")):
        return out
    ra = _rec(slug, j, proj, "auto")
    if _off_reason(ra):
        return out
    out["state"] = "set"
    if not ra.get("on"):                                  # (its length is not known yet: a typical 10-minute video's levels)
        pv = page_view(None, o.get("style") or "", proj)
        out["levels"], out["limits"], out["note"], out["slider"] = pv["levels"], pv["limits"], pv["note"], pv["slider"]
        if isinstance(out["own"], int) and (pv["levels"].get("own") or {}).get("value") != out["own"]:
            out["levels"] = dict(pv["levels"], own=None)  # (the saved percent is not this video's own: its title says its own)
        return out
    recs = {"auto": ra, "designed": _rec(slug, j, proj, "designed"), "mixed": _rec(slug, j, proj, "mixed")}
    own = out["own"] if isinstance(out["own"], int) else fv if isinstance(fv, int) else None
    if own is not None:
        recs[own] = _rec(slug, j, proj, own)
    foot = _foot(slug, j)
    out["levels"], out["limits"], out["secs"] = _levels(recs, own, foot), _limits(recs), int(_secs(slug, j) or 0) or None
    out["note"], out["slider"] = _slower(recs, foot), slider(ra, True)
    return out


def claim_first(slug, plan_balance, sample, by, proj=None, ap=False):
    """the first-video note (the module text): this plan's balance made by the studio's automatic mix (auto from the studio's default
    or RONA_MIX_DEFAULT - never the member's own choice, RONA_BALANCE's test or a sample) and no note given on this PC yet -> claimed
    in .mix.json "told" (once, under its lock; by = "console" / "page") -> {"pct", "min", "min0"}; None = no note. ap (2026-12-08):
    a console Channel Autopilot video - nobody reads its done there: no note, nothing claimed (a page one keeps it on its card)"""
    from studio import jsonio as JIO
    m = plan_balance.get("mix") if isinstance(plan_balance, dict) else None
    if not isinstance(m, dict) or m.get("value") != "auto" or m.get("source") not in ("default", "override") or sample or ap:
        return None
    pb = plan_balance
    note = {"pct": pct(pb.get("clips"), pb.get("shots")),
            "min": (round(float(pb["est_min"]), 1) or None) if _num(pb.get("est_min")) else None,
            "min0": (round(float(pb["today_min"]), 1) or None) if _num(pb.get("today_min")) else None}
    p = path(proj)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        d = JIO.read_json(p, default={}, strict=True)  # (a file another program holds: OSError - the note waits for the next video)
        d = d if isinstance(d, dict) else {}
        if isinstance(d.get("told"), dict):
            return None
        d["told"] = dict({"slug": slug, "at": round(time.time(), 1), "by": by, "seen": False}, **note)
        JIO.write_json(p, d, indent=1, ensure_ascii=True)
    return note


def note_line(note):
    """the MIX NOTE app.status done prints with that first video (claim_first's note)"""
    mn, m0 = note.get("min"), note.get("min0")
    t = (f", so its footage step was estimated at about {hh(mn)} on this PC instead of about {hh(m0)} as before the mix"
         if _num(mn) and _num(m0) and m0 >= mn + 1 else " - a photo takes seconds to find where a clip can take minutes")
    return ("MIX NOTE (this member's first video made with the studio's automatic mix - say it ONCE, in plain words, then never again): "
            f"this video was made with the automatic mix: about {note.get('pct')} % moving clips, the rest photos and motion graphics{t}. To "
            "change it for the next videos: HOME's Clips and photos box (Auto, Designed about 25 %, Mixed about 40 %, Footage = mostly "
            "moving clips, the mix off) - or tell me, e.g. \"30 % clips\" or \"turn the mix off\".")


def told(proj=None):
    t = _read(proj).get("told")
    return t if isinstance(t, dict) else None


def seen(proj=None):
    """the member saw the first-video note on the page (POST /api/mix/told)"""
    from studio import jsonio as JIO
    if told(proj) is None:
        return
    p = path(proj)
    with JIO.locked(p):
        d = JIO.read_json(p, default={})
        if isinstance(d, dict) and isinstance(d.get("told"), dict) and not d["told"].get("seen"):
            d["told"]["seen"] = True
            JIO.write_json(p, d, indent=1, ensure_ascii=True)


def _saved_words(f, v):
    """(the share words, the 10-minute video's words) of a saved engaged level on the typical frame"""
    r = f["recs"][v]
    return pct(r["clips"], r["shots"]), r["clips"], r["photos"], hh(r["est_min"])


_NOT_SAVED = ("NOT SAVED: the saved choice's file (.mix.json in the projects folder) could not be read just now - another program has "
              "it open; nothing changed, try again in a moment")


def _kept(slug):
    """(2026-12-08) what "keep" stood for when it was said: this video's value then ("auto" on the studio's auto default)"""
    try:
        return resolve(_j(os.path.join(_proj(None), slug, "job.json")), None)[0]
    except Exception:                                     # noqa: BLE001 - (its request unread: the studio's default)
        return SHIPPED


def _asked_cmd(a):
    """python -m studio.mix asked <slug> <value>|keep - the member's answer to the CLIPS AND PHOTOS question: a level = their
    lasting choice (this video and every next one), keep = as it is; either way never asked again"""
    if len(a) < 2:
        sys.exit("usage: python -m studio.mix asked <slug> auto|designed|mixed|footage|<percent>|keep")
    slug, raw = a[0], " ".join(a[1:]).strip()
    rec = {"slug": slug, "at": round(time.time(), 1), "by": "asked"}
    if raw.lower() in ("keep", "keep it"):
        try:
            new = _mark_asked(dict(rec, answer="keep", value=_kept(slug)))
        except OSError:
            sys.exit(_NOT_SAVED)
        print("ASKED: kept as it is - " + ("never asked again" if new else "the member was asked before: nothing changed")
              + "; HOME's Clips and photos box or the member's word (\"more photos\", \"more clips\") changes it any time")
        return 0
    try:
        v = parse(raw, allow_default=False)
    except ValueError:
        sys.exit(f"MIX: {raw} is not an answer - keep, auto, designed, mixed, footage or a whole number of percent from 0 to 100")
    try:
        save(v, ask=dict(rec, answer=v, value=v))
    except OSError:
        sys.exit(_NOT_SAVED)
    j = _j(os.path.join(_proj(None), slug, "job.json"))
    try:
        mine = show_lines(slug, j)[0] if isinstance(j, dict) else []
    except Exception:                                     # noqa: BLE001 - (the saved line alone)
        mine = []
    print(f"SAVED: {label(v)} - the member's choice for this video and every next one on this PC (HOME's Clips and photos box "
          f"changes it any time); never asked again")
    if mine:
        print("\n".join(mine))
    return 0


def main(argv):
    from studio import brain as B, styles as S
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not argv:
        f = _frame(None, "")
        sv, (v, s) = f["saved"], resolve(None)
        if sv == "footage":
            what = "footage: mostly moving clips, as before the mix - never more photos by itself"
        elif sv == "auto":
            what = ("auto: this PC's speed decides (a 10-minute video: about {} % moving clips, {} clips, {} photos, footage about {} on "
                    "this PC)".format(*_saved_words(f, sv)))
        elif sv is not None:
            what = ("{}: about {} % moving clips (a 10-minute video: {} clips, {} photos, footage about {} on this PC)"
                    .format(label(sv), *_saved_words(f, sv)))
        elif s == "switch":
            what = ("not chosen - RONA_BALANCE is on on this PC: the automatic level" if v == "auto" else
                    "not chosen (as before the mix: RONA_BALANCE is off on this PC)")
        elif v == "today":
            what = ("not chosen (as before the mix: RONA_MIX_DEFAULT=today on this PC)" if s == "override" else
                    "not chosen (as before the mix: mostly moving clips, " + ("and more photos by itself when a video's footage would "
                    "take an hour or more on this PC" if _by_itself() else "more photos only when you choose them") + ")")
        else:
            what = f"not chosen - RONA_MIX_DEFAULT on this PC: {label(v)}" if s == "override" else f"not chosen - the studio's default: {label(v)}"
        print("MIX - the member's lasting choice for every next video on this PC: " + what)
        print(f"For a 10-minute voice-over (about {f['n']} shots of about {f['shot_s']:g} s, a typical style); "
              f"{'this PC has download proxies' if f['proxy'] else 'this PC has no download proxy'}, a clip about {f['c']:.0f} s and a "
              f"photo about {f['p']:.0f} s to find ({_how(f['c_runs'], f['p_runs'])}):")
        print("\n".join(_rows(f["recs"], sv if isinstance(sv, int) else None, f["foot"], _cur(v, s), req=False)[0]))
        sw, ov, t = switch_raw(), override(), told()
        print(f"Each video keeps its limits: at least {int(100 * B.FLOOR + 0.5)} % moving clips ({int(100 * B.FLOOR_EVENT + 0.5)} % for "
              f"a news event or sport, half for a clip-led style), never above its style's own share - a MIX LIMIT line says it when one "
              f"applies.")
        print(f"ORDER: this request's own choice > its own more-photos word > the member's saved choice > RONA_BALANCE ("
              + ("not set" if not sw else "on" if sw.lower() in _ON else "off") + ") > RONA_MIX_DEFAULT ("
              + ("not set" if ov is None else label(ov)) + f") > the studio's default ({SHIPPED})")
        print(f"FIRST-VIDEO NOTE: given with {t.get('slug')} on {time.strftime('%Y-%m-%d', time.localtime(float(t.get('at') or 0)))}"
              if t else "FIRST-VIDEO NOTE: not given yet")
        ak = asked()
        if ak and ak.get("by") == "asked":
            qw = "asked with " + str(ak.get("slug")) + " - the answer: " + label(ak.get("answer"))
        elif sv is not None:
            qw = f"not needed - a choice is saved ({label(sv)})"
        elif ak:
            qw = "not needed - the member chose the studio's default"
        elif s == "switch":
            qw = "not asked while RONA_BALANCE is set on this PC"
        elif s == "override" and v == "today":
            qw = "not asked while RONA_MIX_DEFAULT=today is set on this PC"
        elif not ASK:                                     # (2026-12-05, later) the owner: the member turns photos on themselves
            qw = "off - never asked (more photos only when the member chooses them: the slider, a level or their own words)"
        else:
            qw = "not asked yet - the next chat video asks it once, before its plan"
        print("CLIPS AND PHOTOS QUESTION: " + qw)
        print("SET: python -m studio.mix set auto|designed|mixed|footage|<percent>|default (a video with its own choice keeps it; a "
              "planned video keeps its plan)")
        return 0
    if argv[0] == "set":
        try:
            v = parse(" ".join(argv[1:]))
        except ValueError:
            sys.exit("python -m studio.mix set takes auto, designed, mixed, footage, default or a whole number of percent from 0 to 100 "
                     "(set 30 = about 30 % moving clips)")
        sv = saved()
        if v != "default" and sv is not None and sv == v and type(sv) is type(v):
            print(f"SAVED: {label(v)} already - nothing changed")
            return 0
        try:
            save(v)
        except OSError:
            sys.exit("NOT SAVED: the saved choice's file (.mix.json in the projects folder) could not be read just now - another program "
                     "has it open; nothing changed, try again in a moment")
        tail = ". A video with its own choice keeps it; a planned video keeps its plan."
        if v == "default":
            a, src_ = resolve(None)
            print("SAVED: no choice of your own - every next video "
                  + ("follows the automatic level RONA_BALANCE turns on on this PC." if src_ == "switch" and a == "auto" else
                     "is made as before the mix." if a == "today" else
                     f"follows RONA_MIX_DEFAULT on this PC: {label(a)}." if src_ == "override" else
                     f"follows the studio's default: {label(a)}."))
        elif v == "footage":
            print("SAVED: footage for every next video on this PC - mostly moving clips, as before the mix, and never more photos by "
                  "itself: the mix is off.")
        else:
            f = _frame(None, "")
            w = _saved_words(f, v)
            print(("SAVED: auto for every next video on this PC - this PC's speed decides (a 10-minute video: about {} % moving clips, {} "
                   "clips, {} photos, footage about {} on this PC)".format(*w) if v == "auto" else
                   "SAVED: {} for every next video on this PC - about {} % moving clips (a 10-minute video: {} clips, {} photos, footage "
                   "about {} on this PC)".format(label(v), *w)) + tail)
            ll = limit_line(f["recs"][v], target(v))
            if ll:
                print(ll)
        return 0
    if argv[0] == "asked":
        return _asked_cmd(argv[1:])
    if argv[0] == "--minutes" and len(argv) in (2, 4) and (len(argv) == 2 or argv[2] == "--style"):
        try:
            m = float(argv[1])
        except ValueError:
            m = 0.0
        if not 0 < m <= 600:
            sys.exit("--minutes takes the voice-over's minutes, more than 0, up to 600")
        sid = argv[3] if len(argv) == 4 else ""
        if sid and not S.get(sid):
            sys.exit(f"--style {sid}: there is no style with that id")
        if sid and no_mix_reason(sid):
            print(f"MIX: no mix for this style - {no_mix_reason(sid)}")
            return 0
        f = _frame(m * 60.0, sid)
        sv = f["saved"]
        print(f"MIX for a {hh(m)} voice-over - about {f['n']} shots of about {f['shot_s']:g} s ({sid or 'a typical style'}); this PC: "
              f"{'download proxies' if f['proxy'] else 'no download proxy'}, a clip about {f['c']:.0f} s and a photo about "
              f"{f['p']:.0f} s to find ({_how(f['c_runs'], f['p_runs'])})")
        rows, note = _rows(f["recs"], sv if isinstance(sv, int) else None, f["foot"], _cur(*resolve(None)), req=False)
        print("\n".join(rows + note))
        return 0
    sys.exit("usage: python -m studio.mix [set <value>] [asked <slug> <value>|keep] [--minutes <voice-over minutes> [--style <id>]]")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
