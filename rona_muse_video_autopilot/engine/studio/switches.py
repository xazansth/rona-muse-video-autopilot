# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The image engine's four parts, on / off (2026-12-08, the owner's "the sliders for the image engines on the editor tab"): labels on
clips (RONA_FOOTDESIGN, studio/footdesign.py), the darker clip behind a line read word for word (RONA_FOOTBED, only with labels), text
that stays across cuts (RONA_FOOTCROSS, only with labels) and the camera (RONA_CAMERA, studio/stillmotion.py camera_on). The fifth (2026-12-08, the owner: the minimal subtitles switch on or
off on the editor tab too): the minimal subtitles (RONA_MINISUBS, studio/plan_gemini.py caption_default) - a plan's look: this
PC's switch counts for the videos planned after it; a planned video changes through set_video, which rewrites its plan
(_subs_apply), drawn at its next full render.

PER PC - one line in the studio's env file (studio.netproxy.ENV_FILE, the file flags.studio_env reads FIRST, on every call: no
restart). The writer rewrites only the lines that set exactly that name (the last one kept, earlier ones of the same name gone) or
appends one, every other byte of the file as it was, under netproxy's .env lock; it never prints, returns or logs another line. Off
= NAME=0; on = NAME=1 (a written 1 beats a value a long-running process may still hold in its environment). Only the five names.

PER VIDEO - the request's options.engine_off: a list out of labels / bed / cross / camera, a part this video goes WITHOUT (never on
where this PC has it off). Read where the member's rules are read (studio/density.py _rules_text: a render part or a Head Cast /
Shorts sub-project without a job.json of its own reads its parent's; a sample made --like carries it over). The build honours it
through the mechanism that exists - one generation a video: at slice (the whole video, before its parts are cut) and on the main page
before slice: labels off = the design on the footage stands down for the video as the member's rules that forbid it do
(footdesign.member_rules); bed / cross off = the record's generation without that bit, as a PC switch off at slice; camera off =
stillmotion.camera_on says no for the video - unless the camera already began it (one camera a video). A part turned off after the
video was built changes nothing until it is built again whole. Nothing set = no key = every page and export as before, byte for byte.

  python -m studio.switches                                the four parts on this PC: on / off and where each value comes from
  python -m studio.switches set <labels|bed|cross|camera|subtitles> on|off     this PC's one line in the studio's env file
  (per video: python -m app.status engine <slug> [<part> on|off])"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import contextlib
import json
import os
import re
import sys
import time

PARTS = (("labels", "RONA_FOOTDESIGN"), ("bed", "RONA_FOOTBED"), ("cross", "RONA_FOOTCROSS"), ("camera", "RONA_CAMERA"),
         ("subtitles", "RONA_MINISUBS"))           # (2026-12-08) the minimal subtitles: the fifth switch, in the same two places
WORDS = tuple(w for w, _ in PARTS)
NAME = dict(PARTS)
SAY = {"labels": "labels on clips", "bed": "the darker clip behind a line read word for word",
       "cross": "text that stays across cuts", "camera": "the camera", "subtitles": "the minimal subtitles"}
NEEDS = {"bed": "labels", "cross": "labels"}            # (2b / 2c act only with 2a)
WHERE = {".env": "env_file", "environment": "environment", "": "default"}
OFF_KEY = "engine_off"
LIST = ", ".join(WORDS[:-1]) + " or " + WORDS[-1]     # "labels, bed, cross, camera or subtitles" (what a refusal names)
SUBS_OWN = ("caption_look", "caption_words", "caption_upper", "caption_pop", "caption_rest")   # = plan_gemini.CAPTION_OWN: the style keys


class Refused(ValueError):
    """a word or a value the switches do not take: .msg = the line to print / the route's why"""

    def __init__(self, msg, code="bad"):
        super().__init__(msg)
        self.msg, self.code = msg, code


def word_of(x):
    """'labels' / 'LABELS' / 'RONA_FOOTDESIGN' -> 'labels'; anything else -> None"""
    s = str(x or "").strip()
    if s.lower() in WORDS:
        return s.lower()
    for w, n in PARTS:
        if s.upper() == n:
            return w
    return None


def _flag(word):
    from studio import flags as FL
    return {"labels": FL.footdesign, "bed": FL.footbed, "cross": FL.footcross, "camera": FL.camera,
            "subtitles": FL.minisubs}[word]()


def pc_on(word):
    """the part's own switch on this PC (flags.footdesign / footbed / footcross / camera)"""
    return bool(_flag(word))


def acts(word):
    """the part acts on this PC: its switch on, and labels on for bed / cross"""
    return pc_on(word) and all(pc_on(n) for n in ([NEEDS[word]] if word in NEEDS else []))


def rows():
    """the four for the page and the console: [{name, word, on, acts, where}] - where: "env_file" (the studio's env file) /
    "environment" / "default". Never a value of another line, never a secret"""
    from studio import flags as FL
    out = []
    for w, n in PARTS:
        _v, wh = FL.studio_env(n)
        out.append({"name": n, "word": w, "on": pc_on(w), "acts": acts(w), "where": WHERE.get(wh, "default")})
    return out


def _env_write(path, data):
    """studio/cloudkeys.py's writer: an owner-only temp file + os.replace (Windows holding the file open: written in place)"""
    tmp = f"{path}.sw{os.getpid()}.tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            f.write(data)
        try:
            os.replace(tmp, path)
        except OSError:
            with open(path, "wb") as f:
                f.write(data)
        if os.name != "nt":
            with contextlib.suppress(OSError):
                os.chmod(path, 0o600)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _env_set(name, value):
    """that name's LAST line = value (earlier lines of the name go), else appended in the file's own line ending; every other line
    byte for byte (studio/cloudkeys.py _env_set's rule). Under studio.netproxy's .env lock. -> True when the file changed"""
    if name not in NAME.values():                        # (the whitelist, again at the writer)
        raise Refused(f"{name} is not one of the image engine's switches")
    from studio import netproxy as NP
    path = NP.ENV_FILE
    rx = re.compile(rb"(\s*(?:export\s+)?)(" + re.escape(name.encode()) + rb")\s*=")
    with NP._LOCK:
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except FileNotFoundError:
            data = b""
        lines, nl = data.splitlines(keepends=True), (b"\r\n" if b"\r\n" in data else b"\n")
        hits = []
        for i, l in enumerate(lines):                    # (a BOM-prefixed first line is no hit: the studio's reader, netproxy._where,
            m = rx.match(l)                              #  does not see it either - the new line is appended, where the reader sees it)
            if m:
                hits.append((i, m.group(1)))
        new = f"{name}={value}".encode("ascii")
        if hits:
            i, pre = hits[-1]
            body = lines[i]
            ending = body[len(body.rstrip(b"\r\n")):] or (nl if i < len(lines) - 1 else b"")
            lines[i] = pre.lstrip(b"\r\n") + new + ending
            for j, _ in reversed(hits[:-1]):
                del lines[j]
        else:
            if lines and not lines[-1].endswith((b"\n", b"\r")):
                lines[-1] += nl
            lines.append(new + nl)
        out = b"".join(lines)
        if out == data:
            return False
        _env_write(path, out)
    try:                                                 # (this process reads it at once: flags.studio_env's cache forgets the name)
        from studio import flags as FL
        FL._STUDIO_ENV.pop(name, None)
    except Exception:                                    # noqa: BLE001
        pass
    return True


def set_pc(word, on):
    """this PC's switch of one part -> the lines to print. Refused for a word outside the four"""
    w = word_of(word)
    if w is None:
        raise Refused(f"SWITCHES: {str(word)[:40]!r} is not a part - {LIST}")
    _env_set(NAME[w], "1" if on else "0")
    now = pc_on(w)
    out = [f"SWITCH SET: {SAY[w]} ({w}) is {'ON' if now else 'OFF'} on this PC - {NAME[w]}={'1' if on else '0'} in the studio's env "
           f"file; no restart: the next build reads it (pages built already stay as they are - build a video again whole so all of it follows)"]
    if now != bool(on):                                  # (cannot happen through this file's own line - said if it ever does)
        out.append(f"SWITCHES: {NAME[w]} still reads {'ON' if now else 'OFF'} - another line or the environment decides")
    if w in NEEDS and on and not pc_on(NEEDS[w]):
        out.append(f"SWITCHES: {SAY[w]} acts only with labels on clips - labels are OFF on this PC (python -m studio.switches set "
                   f"labels on)")
    return out


def lines():
    """python -m studio.switches"""
    out = ["IMAGE ENGINE SWITCHES (this PC):"]
    src = {"env_file": "the studio's env file", "environment": "the environment", "default": "the default"}
    for r in rows():
        extra = (f" - acts only with labels, OFF here" if r["on"] and not r["acts"] else "")
        out.append(f"  {r['word']:7s} {'ON ' if r['on'] else 'OFF'}  {SAY[r['word']]} ({r['name']}, {src[r['where']]}){extra}")
    out.append("  change one: python -m studio.switches set <labels|bed|cross|camera|subtitles> on|off (no restart); one video only: "
               "python -m app.status engine <slug> <part> off")
    return out


# ------------------------------------------------------------------ per video: options.engine_off
def clean(value):
    """options.engine_off from a form field ("bed, camera"), a chat flag or a list -> its words in PARTS order, each once ([] =
    nothing off). Refused for a word outside the four"""
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else re.split(r"[\s,;]+", str(value))
    got = set()
    for x in items:
        if not str(x).strip():
            continue
        w = word_of(x)
        if w is None:
            raise Refused(f"Unknown image engine part: {str(x)[:40]} ({LIST})")
        got.add(w)
    return [w for w in WORDS if w in got]


def _job_path(root):
    """the job.json a project's choices come from - density._rules_text's walk: its own, else (a render part <slug>_pK, a Head Cast /
    Shorts sub-project <slug>_N / <slug>_long without one) its parent's, at most 2 levels up"""
    d = os.path.abspath(str(root))
    j = os.path.join(d, "job.json")
    if os.path.exists(j):
        return j
    if os.path.exists(os.path.join(d, "rules.txt")):    # (density._rules_text's stop: a project with rules of its own reads no parent's)
        return None
    par, name = os.path.dirname(d), os.path.basename(d)
    for _ in range(2):
        if "_" not in name.strip("_"):
            break
        name = name.rsplit("_", 1)[0]
        pj = os.path.join(par, name, "job.json")
        if name and os.path.exists(pj):
            return pj
    return None


def request_of(root):
    """the request folder a project's choices come from (its own, or its video's: _job_path) -> its name, or None"""
    p = _job_path(root) if root else None
    return os.path.basename(os.path.dirname(p)) if p else None


_OFF = {}                                                # job.json path -> ((mtime_ns, size), frozenset)


def video_off(root):
    """the parts THIS video goes without (its request's options.engine_off) -> frozenset of words; nothing set, no request or any
    failure: frozenset() (today's build)"""
    if not root:
        return frozenset()
    try:
        p = _job_path(root)
        if not p:
            return frozenset()
        st = os.stat(p)
        key = (st.st_mtime_ns, st.st_size)
        hit = _OFF.get(p)
        if hit is not None and hit[0] == key:
            return hit[1]
        with open(p, encoding="utf-8") as fh:
            j = json.load(fh)
        o = j.get("options") if isinstance(j, dict) else None
        v = o.get(OFF_KEY) if isinstance(o, dict) else None
        try:
            got = frozenset(clean(v)) if isinstance(v, (list, tuple, str)) else frozenset()
        except Refused:
            got = frozenset(w for w in (word_of(x) for x in (v if isinstance(v, (list, tuple)) else [])) if w)
        if len(_OFF) > 200:
            _OFF.clear()
        _OFF[p] = (key, got)
        return got
    except Exception:                                    # noqa: BLE001 - a choice that cannot be read never stops a build
        return frozenset()


def _pages(main):
    par, base = os.path.split(os.path.normpath(main))
    out = [os.path.join(main, "hf")]
    try:
        out += [os.path.join(par, d, "hf") for d in sorted(os.listdir(par or ".")) if re.fullmatch(re.escape(base) + r"_p\d+", d)]
    except OSError:
        pass
    return [h for h in out if os.path.isfile(os.path.join(h, "index.html"))]


def built_with(root):
    """what the video's built pages were made with -> None (no page yet) or {labels, bed, cross, camera, subtitles: True / False}: the page
    notes hf/footdesign.json (a designed generation, "switch" on) and the pages' <html data-camera="v1"> (stillmotion.began_old)"""
    from studio import footdesign as FD
    hfs = _pages(os.path.abspath(str(root)))
    if not hfs:
        return None
    got = {"labels": False, "bed": False, "cross": False, "camera": False, "subtitles": False}
    for h in hfs:
        n = FD._j(os.path.join(h, "footdesign.json"))
        g = FD._gen(n) if isinstance(n, dict) and n.get("switch") == "on" else None
        if FD.FEATS.get(g) is not None:
            got["labels"] = True
            got["bed"] = got["bed"] or bool(FD.FEATS[g] & FD.BED)
            got["cross"] = got["cross"] or bool(FD.FEATS[g] & FD.CROSS)
        try:
            with open(os.path.join(h, "index.html"), encoding="utf-8", errors="replace") as f:
                head = f.read(4096)
            got["camera"] = got["camera"] or 'data-camera="v1"' in head
            got["subtitles"] = got["subtitles"] or 'data-subs="minimal"' in head   # (2026-12-08: hf_build marks a page that has them)
        except OSError:
            pass
    return got


def video_rows(root):
    """the four for ONE video: [{word, say, pc, acts, video_off, state, built}] - state "on" / "off_video" (the member turned it off
    for this video) / "off_pc" (off on this PC: the video cannot have it) / "off_style" (its plan cannot take it: footdesign.gate,
    stillmotion.camera_fits) / "off_rules" (the member's own rules for this video keep it out: footdesign.member_rules - forbid =
    labels, bed and cross; limit = bed and cross) / "off_built" (its plan's design record has no such part: planned before the design
    on the footage, or bed / cross sliced off - set_video's on puts those two back); built None (no page yet) or what its pages were
    made with"""
    off, bw, fit = video_off(root), built_with(root), _fits(root)
    out = []
    planned = _plan(root) is not None
    for w in WORDS:
        a = acts(w)
        if w == "subtitles" and planned:                 # (2026-12-08) a planned video's subtitles are its plan's (this PC's switch
            st = "off_video" if w in off else fit[w] or "on"   #  counts for the videos planned after it; set_video changes this one)
        else:
            st = "off_pc" if not a else "off_video" if w in off or (w in NEEDS and NEEDS[w] in off) else fit[w] or "on"
        out.append({"word": w, "say": SAY[w], "pc": pc_on(w), "acts": a, "video_off": w in off, "state": st,
                    "built": None if bw is None else bw[w]})
    return out


def _plan(root):
    """the video's own plan.json -> dict, or None (no plan yet)"""
    from studio import footdesign as FD
    p = FD._j(os.path.join(os.path.abspath(str(root)), "plan.json")) if root else None
    return p if isinstance(p, dict) else None


def _fits(root):
    """what the video's plan lets act (2026-12-08 fix round, B1 / B2; page4 R1: the member's own rules) -> {word: None | "off_style" |
    "off_rules" | "off_built"}; no plan: all None"""
    from studio import footdesign as FD, stillmotion as SM
    out = dict.fromkeys(WORDS)
    plan = _plan(root)
    if plan is None:
        return out
    with contextlib.suppress(Exception):
        out["camera"] = None if SM.camera_fits(plan) else "off_style"
    rec, lab = plan.get("footdesign"), None
    try:
        g = FD._gen(rec) if FD.rec_ok(rec) else None
        if not FD.gate(plan)[0]:
            lab = "off_style"
        elif not FD.rec_ok(rec) or (g is not None and FD.FEATS.get(g) is None):
            lab = "off_built"                          # (no record: planned before the design on the footage; gen 0: built before it)
    except Exception:                                  # noqa: BLE001 - a plan that cannot be read: as before
        return out
    out["labels"] = lab
    for w, bit in (("bed", FD.BED), ("cross", FD.CROSS)):
        out[w] = lab or ("off_built" if g is not None and not FD.FEATS[g] & bit else None)
    if lab != "off_style":                             # (page4 R1: the member's own rules for this video, read once as the build reads
        try:                                           #  them - footdesign.assign: forbid = no design at all; limit = no bed, no
            mode = FD.member_rules(root)[0]            #  crossing. Labels off for this video is its own state, off_video)
        except Exception:                              # noqa: BLE001 - rules that cannot be read: as the build (none)
            mode = None
        for w in (("labels", "bed", "cross") if mode == "forbid" else ("bed", "cross") if mode == "limit" else ()):
            out[w] = "off_rules"
    out["subtitles"] = _subs_fit(plan)               # (2026-12-08) the minimal subtitles: the plan mark
    return out


def _write_plan(pth, plan):
    """plan.json rewritten WHOLE in the house format (moved out of _take_back, 2026-12-08, for _subs_apply too): indent 1,
    ensure_ascii False, text mode; a temp file + os.replace, retried while a reader holds the file (review._write_json's rule; the
    error raised after the 5th try)"""
    tmp = f"{pth}.sw{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=1, ensure_ascii=False)
        for k in range(5):                               # (page4 R4: Windows - a reader holding plan.json for a moment blocks the rename)
            try:
                os.replace(tmp, pth)
                break
            except PermissionError:
                if k == 4:
                    raise
                time.sleep(0.05 * (k + 1))
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _take_back(root, w):
    """set_video's on for bed / cross (B1): the video's design record sliced without that part gets its bit back - the module's own
    recipe ("its record's gen set back and a full render bring them back"). plan.json is rewritten WHOLE in the house format every
    studio writer of it uses (indent 1, ensure_ascii False, text mode; a temp file + os.replace, retried while a reader holds the file -
    review._write_json's rule; the error raised after the 5th try): in a plan of that format only that one value changes (a hand-made
    plan in another format comes back in the house format, as the next slice writes it anyway) -> True when it did"""
    from studio import footdesign as FD
    pth = os.path.join(os.path.abspath(str(root)), "plan.json")
    plan = _plan(root)
    rec = plan.get("footdesign") if plan else None
    if not FD.rec_ok(rec) or not FD.gate(plan)[0]:
        return False
    g, bit = FD._gen(rec), {"bed": FD.BED, "cross": FD.CROSS}[w]
    if FD.FEATS.get(g) is None or FD.FEATS[g] & bit:
        return False
    rec["gen"] = FD.GEN_OF[FD.FEATS[g] | bit]
    _write_plan(pth, plan)
    return True


def _subs_fit(plan):
    """(2026-12-08) the minimal subtitles in a video's plan -> None (they are the switch's: planned with them) / "off_style" (no
    subtitles in this video, or its style brings its own: SUBS_OWN, word captions) / "off_built" (planned before them, or with them
    off - set_video's on brings them: _subs_apply). The plan's mark "caption_default" (plan_gemini.caption_default) says which"""
    if not plan.get("captions", True):
        return "off_style"
    mark = plan.get("caption_default")
    if mark == "minimal":
        return None
    if mark != "off" and (any(plan.get(k) is not None for k in SUBS_OWN) or plan.get("word_captions")):
        return "off_style"
    return "off_built"


def _subs_apply(root, on):
    """set_video for the minimal subtitles: the video's plan gets them (on: "caption_look" minimal + "caption_words" sentence) or
    the usual subtitles back (off: both keys out) - only where they are the switch's (_subs_fit not "off_style"), marked in
    "caption_default"; plan.json rewritten whole in the house format (_write_plan); drawn at the video's next full render (a render
    part keeps the copy it was sliced with) -> True when the plan changed"""
    plan = _plan(root)
    if plan is None or _subs_fit(plan) == "off_style" or bool(on) == (plan.get("caption_default") == "minimal"):
        return False
    if on:
        plan["caption_look"], plan["caption_words"], plan["caption_default"] = "minimal", "sentence", "minimal"
    else:
        plan.pop("caption_look", None)
        plan.pop("caption_words", None)
        plan["caption_default"] = "off"
    _write_plan(os.path.join(os.path.abspath(str(root)), "plan.json"), plan)
    return True


def _set_subs(slug, root, on, changed):
    """set_video's lines for the minimal subtitles (2026-12-08) - a plan's look: no plan yet = the request's choice, read when the
    video is planned (plan_gemini.caption_default; this PC's switch OFF = the usual subtitles for every new video); a plan = its own
    subtitles, rewritten by _subs_apply whatever this PC's switch says (that switch counts for the videos planned after it)"""
    say = SAY["subtitles"]
    head = f"ENGINE SET: {slug} - {say} (subtitles) are {'back ON' if on else 'OFF'} for this video"
    plan = _plan(root)
    if plan is None:
        out = [head + ("" if changed else " already - nothing changed")]
        if on and not acts("subtitles"):
            out.append(f"ENGINE: {say} are OFF on this PC - the video goes without them (python -m studio.switches set subtitles on "
                       f"turns them on for every new video)")
        return out
    try:
        took = _subs_apply(root, on)
    except OSError:                                      # (its plan.json still held after the retries - the choice IS saved)
        return [head, f"ENGINE: {slug}'s choice is saved, but its plan could not take it just now (its plan.json is held by another "
                      f"program) - run the same command again"]
    out = [head + ("" if changed or took else " already - nothing changed")]
    if took:
        out.append(f"ENGINE: {slug}'s plan takes {'them' if on else 'the usual subtitles'} - drawn at the video's next full render "
                   f"(python -m studio.render_parts {slug}); a partial render (--only) before it keeps the video's look as it is")
    elif _subs_fit(plan) == "off_style":
        out.append(f"ENGINE: {say} - {_NOT_HERE['off_style']}")
    return out


_NOT_HERE = {"off_style": "not in this video's style or plan - it does not act here",
             "off_rules": "your rules for this video keep it out",
             "off_built": "this video was planned or built before it - it stays without"}


def video_lines(slug, root):
    """python -m app.status engine <slug>"""
    vr = video_rows(root)
    word = {"on": "on", "off_video": "OFF for this video", "off_pc": "OFF on this PC", "off_style": "OFF in this video",
            "off_rules": "OFF in this video", "off_built": "OFF in this video"}
    lab = vr[0]["state"]
    out = [f"ENGINE {slug}:"]
    for r in vr:
        st = r["state"]
        why = (f" (planned without them - python -m app.status engine {slug} subtitles on brings them)"
               if r["word"] == "subtitles" and st == "off_built" else
               " (it acts only with labels)" if st == "off_video" and not r["video_off"] else
               f" ({_NOT_HERE[st]})" if st in ("off_style", "off_rules") or (st == "off_built" and (r["word"] == "labels" or lab != "on")) else
               f" (sliced without it - python -m app.status engine {slug} {r['word']} on puts it back)" if st == "off_built" else "")
        out.append(f"  {r['word']:7s} {word[st]}{why} - {r['say']}"
                   + ("" if r["built"] is None else f"; built with it {'ON' if r['built'] else 'OFF'}"))
    if vr[0]["built"] is not None:
        out.append("  built already: labels, bed and cross change when the video is built again whole (a partial render keeps its "
                   "look); the camera stays as the video began (only a fresh build, its pages gone, changes it)")
    out.append(f"  change one: python -m app.status engine {slug} <labels|bed|cross|camera|subtitles> on|off")
    return out


def engine_line(j):
    """app.status show's ENGINE line - only when the member turned something off for this video (else None: show as before)"""
    o = j.get("options") if isinstance(j, dict) and isinstance(j.get("options"), dict) else {}
    try:
        off = clean(o.get(OFF_KEY)) if isinstance(o.get(OFF_KEY), (list, tuple, str)) else []
    except Refused:
        off = []
    if not off:
        return None
    return ("ENGINE: the member turned off for this video: " + ", ".join(f"{SAY[w]} ({w})" for w in off)
            + " - the build leaves it out by itself (python -m app.status engine <slug> shows them all)")


def _rendering(slug):
    """(page4 R3) a render of this video runs - studio.render_parts' lock (another live process's, or held in this one) or a Fast
    export's (out/fast/export.lock, fresh) -> True; a check that cannot run: False (as before)"""
    try:
        from studio import render_parts as RP
        return bool(RP.other_render(slug) or RP._HELD.get(slug) or RP.fast_export_running(slug))
    except Exception:                                    # noqa: BLE001
        return False


def set_video(slug, word, on, proj):
    """python -m app.status engine <slug> <part> on|off (and POST /api/switches/job): THIS video's own choice (options.engine_off) ->
    the lines to print. on = the part back for this video (never on where this PC has it off: said). Refused: a word outside the four,
    no request, a video sent to the other PC (Team mode)"""
    from studio import jsonio as JIO
    w = word_of(word)
    if w is None:
        raise Refused(f"ENGINE: {str(word)[:40]!r} is not a part - {LIST}")
    root = os.path.join(proj, slug)
    p = os.path.join(root, "job.json")
    if not os.path.isfile(p):
        raise Refused(f"ENGINE: no request {slug}", "none")
    j = JIO.read_json(p)
    if not isinstance(j, dict):
        raise Refused(f"ENGINE: {slug}'s request could not be read", "none")
    from studio import teamflag
    try:
        teamflag.guard_job(slug, j, "change its image engine parts")
    except SystemExit as e:
        raise Refused(str(e.code or f"ENGINE: {slug} is made on the other PC (Team mode)"), "team") from None
    if str(j.get("status") or "") == "running":          # (B8: studio/mix.py set_request's "busy" - a waiting or a made video only)
        raise Refused(f"ENGINE: {slug} is being made just now - change it when the build is done, or stop the build first", "busy")
    if _rendering(slug):                                 # (page4 R3: a made video rendering again - a render reads and writes its plan)
        raise Refused(f"ENGINE: {slug} is being rendered just now (a render or a Fast export of it runs) - change it when that is done",
                      "busy")
    with JIO.locked(p):
        jj = JIO.read_json(p, strict=True)
        if not isinstance(jj, dict):
            raise Refused(f"ENGINE: {slug}'s request could not be read", "none")
        oo = jj.get("options")
        if not isinstance(oo, dict):
            oo = jj["options"] = {}
        try:
            cur = clean(oo.get(OFF_KEY)) if isinstance(oo.get(OFF_KEY), (list, tuple, str)) else []
        except Refused:
            cur = []
        new = [x for x in WORDS if (x in cur and x != w) or (x == w and not on)]
        changed = new != cur or (OFF_KEY in oo and not new)
        if changed:
            if new:
                oo[OFF_KEY] = new
            else:
                oo.pop(OFF_KEY, None)
            JIO.write_json(p, jj, indent=1, ensure_ascii=True)
    if w == "subtitles":                                 # (2026-12-08) a plan look: its own lines (_set_subs)
        return _set_subs(slug, root, on, changed)
    fit, took, more = _fits(root), False, []
    if on and acts(w) and not (w in NEEDS and NEEDS[w] in new) and w in NEEDS and fit[w] == "off_built" and fit["labels"] is None:
        try:
            took = _take_back(root, w)
        except OSError:                                  # (page4 R4: plan.json still held after the retries - the choice IS saved)
            took = None
            more.append(f"ENGINE: {slug}'s choice is saved, but its record could not take {SAY[w]} back just now (its plan.json is "
                        f"held by another program) - run the same command again")
    out = [f"ENGINE SET: {slug} - {SAY[w]} ({w}) is {'back ON' if on else 'OFF'} for this video"
           + ("" if changed or took is not False else " already - nothing changed")] + more
    if on and not acts(w):
        out.append(f"ENGINE: {SAY[w]} is OFF on this PC - the video goes without it (python -m studio.switches set "
                   f"{w if not pc_on(w) else NEEDS[w]} on turns it on for every video)")
    elif on and w in NEEDS and NEEDS[w] in new:
        out.append(f"ENGINE: {SAY[w]} acts only with labels - labels are off for this video")
    elif on:
        if took:
            out.append(f"ENGINE: {slug}'s record takes {SAY[w]} back - it is drawn at the video's next full render (python -m "
                       f"studio.render_parts {slug}); a partial render (--only) before it keeps the video's look as it is")
        elif fit[w] and took is False:
            out.append(f"ENGINE: {SAY[w]} - {_NOT_HERE[fit[w]]}")
    bw = built_with(root)
    if bw is not None:
        if w != "camera":
            if fit[w] is not None and not took:          # (page4 R5: a part that cannot act in this video - no promise of a build)
                return out
            out.append(f"ENGINE: built already (with it {'ON' if bw[w] else 'OFF'}) - the change counts when the video is built again "
                       f"whole (one generation a video)")
        elif not on and bw["camera"]:
            out.append("ENGINE: the camera began this video - it keeps the camera on every later build (one camera a video); only a "
                       "fresh build of it (its pages gone) goes without")
        elif on and not bw["camera"]:
            out.append("ENGINE: this video began without the camera - it keeps the old camera on every later build (one camera a "
                       "video); only a fresh build of it (its pages gone) takes the camera")
        else:
            out.append(f"ENGINE: built already (with it {'ON' if bw[w] else 'OFF'}) - the camera stays as the video began; only a "
                       f"fresh build of it (its pages gone) changes it")
    return out


def main(argv):
    from studio.progress import live_output
    live_output()
    if not argv:
        print("\n".join(lines()))
        return 0
    if argv[0] == "set" and len(argv) == 3 and argv[2].lower() in ("on", "off"):
        try:
            print("\n".join(set_pc(argv[1], argv[2].lower() == "on")))
        except Refused as e:
            print(e.msg)
            return 2
        except OSError:                                  # (the env file held by another program: the route's 503 "held")
            print("SWITCHES: the studio's env file is held by another program just now - nothing changed; try again in a moment")
            return 2
        return 0
    print("usage: python -m studio.switches | python -m studio.switches set <labels|bed|cross|camera|subtitles> on|off")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
