# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Two clean takes from one clip (2026-12-01). A shot whose downloaded window was refused for "a cut / black flash inside" is
filled from that SAME window when it holds two clean pieces: the shot becomes two plan shots split at a word, each with its own
clean piece - no new download, no new video (studio/fetch.py: _two_take picks the pieces and the word, _two_pieces cuts and checks
them). The fetch writes the shot's sources.json entry with its 1st piece and a "two" record of the 2nd ({"at": the start of the
word the shot is split at, "file", "from", "to", "match", "pics"}); apply() makes it two plan shots.

  python -m studio.twotake apply <slug>     split every shot a two-take filled (the fetch's end, studio.slice before every render
                                            and studio.review before every look do it by themselves)
  python -m studio.twotake status <slug>    the shots that wait for their split

What apply() does with each shot whose entry holds a "two" record:
- the plan shot keeps its id, its start and the overlays the build lands before the split; a NEW shot - id = the plan's highest
  + 1 (an int, as review.fill's) - starts on the split's word with the line's searches / must_show / list entry and the overlays
  it lands from the split on (split_shot: review.fill's own split of a long shot, shared) and "two_of" = the shot it came from;
- its graphics are read on the plan AS IT IS NOW (the graphics merge writes plan.json while the footage downloads - the fetch
  decided on the plan it read at its start): an overlay goes to the part where the build lands it (its at_word's first start in
  the shot, else its "at" - hf_build ov_on); one that lands before the split and is still on screen there runs on across it
  ("span": true, as the hand plan's split rows - its seconds on screen as before); the template goes to the part that says its
  word (tplsync.word_at on the whole shot: its at_word, else the number / name it shows) - a number never shows before it is said -,
  the style's own footage shot (its base footage template) onto both parts, any other one (on the cut) stays on the shot;
  a graphics merge AFTER the split puts its rows for the shot onto both parts by the same rules (studio/plan_agents.py _gapply);
- the new shot's sources.json row is the shot's video (platform, id, title, channel, url, licence, query) with the 2nd piece's
  file / from / to and its own picture score; the shot's own row loses its "two".
- Idempotent. plan.json and sources.json are read again right before the write (plan.json is written first and its new shot
  carries "two_of": a write cut short is finished by the next call, never split twice). Never while ANOTHER process holds the
  project (studio.joblock: a fetch running elsewhere) - the fetch's own end goes through. A shot that changed since (a card now,
  its 2nd piece gone, the split no longer inside it) keeps its 1st piece, slowed to fit, and loses the record.
- As after review.fill's split: a designed sound's cuts.json no longer matches the plan (the automatic sound pass is used) and
  the style's cut grammar is decided again at the next build.
Never on a redo shot (review redo / the AI check's redo, a shot the assembly line hands over): the redo's own check, its put-back
and its 2nd look know only the shots they asked for (studio/fetch.py _redo_one) - a redo's cut refusal stays a refusal.
Check: python tools/twotake_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys, threading, time

ROW_KEYS = ("platform", "id", "title", "channel", "url", "license", "query", "reupload")   # the video: the new shot's row keeps them
MIN_PIECE = 1.0          # s: a piece shorter than this once the plan changed (a re-time): no split - never a flash of a shot
_LOCK = threading.Lock()


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _raw(p):
    try:
        with open(p, "rb") as f:
            return f.read()
    except OSError:
        return b""


def _write_json(p, data):
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    for i in range(10):                                 # Windows: a reader holding the file open blocks the rename briefly
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 9:
                raise
            time.sleep(0.05 * (i + 1))


def split_shot(s, at, nid, extra=None, words=None, end=None, tpl=None):
    """the plan shot s cut in two `at` s after its start (review.fill: half of a long shot; a two-take: its word) - s keeps its id,
    start and the first part's graphics (s changed in place) -> the new shot: id nid, starting at the cut, kind video, the line's
    searches / must_show (+ its English one) / list entry / ms_search and the 2nd part's overlays (their "at" counted from its own
    start, 0.3 s at least); extra = more keys for it. review.fill (words None): the overlays by their "at", the template stays on s
    - as always. A two-take (words = words.json's words, end = where the shot ended before the split): the overlays by where the
    build lands them (ov_parts), the template by tpl = tpl_part's answer (0 = it stays on s, 1 = the new shot, -1 = both)"""
    ov = s.get("overlays", [])
    if words is None:
        s["overlays"] = [o for o in ov if o.get("at", 0) < at]
        nov = [dict(o, at=max(0.3, o["at"] - at)) for o in ov if o.get("at", 0) >= at]
    else:
        s["overlays"], nov = ov_parts(ov, float(s["start"]), float(end), [float(s["start"]) + at], words)
    new = {"id": nid, "start": round(s["start"] + at, 2), "kind": "video", "queries": s.get("queries", []), "must_show": s.get("must_show"),
           **({"must_show_en": s["must_show_en"]} if s.get("must_show_en") else {}),   # (2026-11-16: its English caption)
           **({"entry": s["entry"]} if s.get("entry") else {}),   # (its list entry: the boat test's shot 47 lost it)
           **({"ms_search": True} if s.get("ms_search") else {}),   # (2026-11-16, bug mwjmxkk5 part 3b: a search, no caption)
           "overlays": nov,
           **(extra or {})}
    if tpl in (1, -1) and isinstance(s.get("template"), dict):
        new["template"] = json.loads(json.dumps(s["template"]))
        if tpl == 1:
            s.pop("template")
    return new


def landing(o, s0, end, words):
    """where the build puts overlay o of a shot that runs s0 .. end (hf_build ov_on) -> (t, t0) in s on the voice's clock: t = the
    first start of its at_word in the shot (Words.find's match: lower case, its edge punctuation off, the word starts with it), else
    s0 + its "at" (0.8 s without one) - the moment that decides its part; t0 = when it shows (0.12 s before its word, at s0 + "at"
    without one; never in the shot's first 0.2 s). None = an "at" it cannot read"""
    if o.get("at_word"):
        term = str(o["at_word"]).lower().strip(".,!?'\"")
        for w in words or ():
            ws = w.get("s") if isinstance(w, dict) else None
            if not isinstance(ws, (int, float)) or isinstance(ws, bool):
                continue
            if ws >= end:
                break
            if ws >= s0 - 0.01 and str(w.get("w") or "").lower().strip(".,!?'\"").startswith(term):
                return float(ws), max(float(ws) - 0.12, s0 + 0.2)
    try:
        a = s0 + float(o.get("at", 0.8))
    except (TypeError, ValueError):
        return None
    return a, max(a, s0 + 0.2)


def ov_parts(ovs, s0, end, cuts, words):
    """a shot's overlays (it runs s0 .. end on the voice's clock) for its parts once it is cut at `cuts` (s on that clock, in order)
    -> one list per part: each overlay on the part where the build puts it (landing: its word's start, else its "at" - review.fill's
    rule), its "at" counted from that part's start (0.3 s at least, as review.fill's); one still on screen at its part's end runs on
    across the cut: "span": true with the seconds it had on the whole shot (hf_build then draws its whole "dur" - the cut never
    shortens or drops it, and it never runs past the shot's old end). A copy each: the overlays given are never changed"""
    edges = [s0] + [float(c) for c in cuts] + [end]
    out = [[] for _ in range(len(edges) - 1)]
    for o in ovs or ():
        if not isinstance(o, dict):
            out[0].append(o)
            continue
        tt = landing(o, s0, end, words)
        k = 0 if tt is None else max([0] + [i for i in range(1, len(out)) if tt[0] >= edges[i] - 1e-6])
        o2 = json.loads(json.dumps(o))
        if k and isinstance(o.get("at"), (int, float)) and not isinstance(o.get("at"), bool):
            o2["at"] = max(0.3, o["at"] - (edges[k] - s0))
        if tt is not None and k < len(out) - 1 and not o.get("span"):
            try:
                dur = float(o.get("dur", 3.2))
            except (TypeError, ValueError):
                dur = 3.2
            whole = min(dur, end - tt[1] - 0.05)       # (its seconds on the whole shot: hf_build's d)
            if whole >= 0.8 and tt[1] + whole > edges[k + 1] - 0.05:
                o2["span"], o2["dur"] = True, round(whole, 2)
        out[k].append(o2)
    return out


def tpl_part(tp, s, end, cuts, words, lands=None, lang=None, base=()):
    """the part of a shot (s runs to end, cut at `cuts`) its template goes to -> -1 = every part (the style's own footage shot - its
    base footage template, `base`, that its "lands" does not put on a word: every footage shot carries it, as hf_build reads it),
    the part that says its word (tplsync.word_at on the WHOLE shot: its at_word, else the number / name it shows - a number never
    on screen before it is said), else 0 - it stays on the cut of the shot's first part (on_cut, a name that IS the shot, the
    style's "lands" cut / delay, nothing it shows said there); None = no template"""
    if not isinstance(tp, dict) or not tp:
        return None
    from studio import stylekeys as SK, tplsync as TS
    if tp.get("type") in base and SK.lands_for(lands, tp.get("type"), log=None) != "word":
        return -1
    try:
        w = TS.word_at(dict(s, end=end), words, tp, lands=lands, lang=lang)
    except Exception:                                   # noqa: BLE001 - its word not read: it stays on the cut, as before
        w = None
    if not w:
        return 0
    edges = [float(s["start"])] + [float(c) for c in cuts]
    return max([0] + [i for i in range(1, len(edges)) if float(w[0]) >= edges[i] - 1e-6])


def base_templates(plan):
    """the style's base footage templates (studio/plan_agents.py base_templates - a member / pack style's own footage shot; a
    catalog style has none, nothing is loaded for it), as hf_build reads them; set() when they cannot be read"""
    sid = (plan or {}).get("style")
    try:
        from studio import styles as _S
        if sid and sid not in {x["id"] for x in _S.STYLES}:
            from studio import plan_agents as _PA              # (about 1 s to load: only for a template on a split shot)
            return set(_PA.base_templates(_S.get(sid)))
    except Exception:                                   # noqa: BLE001 - none read: such a template stays on the shot's cut
        pass
    return set()


def pending(reg):
    """the shot ids (str) whose sources.json entry holds a two-take's "two" record - they wait for their split"""
    return [k for k, v in (reg or {}).items() if isinstance(v, dict) and isinstance(v.get("two"), dict)]


def _busy(slug):
    """ANOTHER process holds the project (a fetch / a download running elsewhere) - never this process's own lock (the fetch's end)"""
    try:
        from studio import joblock as JL
        info = JL.holder(slug)
        return bool(info) and info.get("pid") != os.getpid()
    except Exception:                                   # noqa: BLE001 - a check that cannot run never blocks the split
        return False


def apply(slug, say=print):
    """every shot a two-take filled -> two plan shots (the module docstring) -> how many shots were split now (0: none waits),
    None = another process holds the project (nothing written: the next call does it)"""
    from studio import srcjson as SJ
    root = os.path.join("projects", slug)
    pp, sp = os.path.join(root, "plan.json"), os.path.join(root, "sources.json")
    if not os.path.isfile(pp) or not pending(SJ.read(sp)):
        return 0
    if _busy(slug):
        return None
    with _LOCK, SJ._lock(pp):                           # (one split at a time: this process's threads and every process -
        return _apply(root, pp, sp, say or (lambda m: None))   # plan.json.lock, held for milliseconds)


def _word(words, t):
    w = next((x.get("w") for x in words if isinstance(x, dict) and isinstance(x.get("s"), (int, float))
              and abs(float(x["s"]) - t) < 0.006), None)
    return str(w or "").strip(" .,;:!?\"'()[]\u2026")


def _apply(root, pp, sp, say):
    from studio import srcjson as SJ
    for _ in range(3):                                  # (another step wrote plan.json while this one decided: again on it)
        raw = _raw(pp)
        try:
            plan = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):        # (a step caught in the middle of a non-atomic write: a moment later)
            time.sleep(0.2)
            continue
        reg = SJ.read(sp)
        shots = plan.get("shots") if isinstance(plan, dict) else None
        todo = pending(reg)
        if not isinstance(shots, list) or not todo:
            return 0
        wd = _j(os.path.join(root, "words.json"), {})
        wd = wd if isinstance(wd, dict) else {}
        words = wd.get("words") if isinstance(wd.get("words"), list) else []
        try:
            total = float(wd.get("duration") or 0.0) + 0.4  # (the last shot runs to the voice's end, as review.fill counts it)
        except (TypeError, ValueError):
            total = 0.0
        S = sorted((s for s in shots if isinstance(s, dict) and isinstance(s.get("start"), (int, float))
                    and not isinstance(s.get("start"), bool)), key=lambda s: float(s["start"]))
        ids = [s["id"] for s in shots if isinstance(s, dict) and isinstance(s.get("id"), int) and not isinstance(s.get("id"), bool)]
        nxt, by = max(ids, default=0) + 1, {str(s.get("id")): s for s in S}
        rows, new, done, dropped = {}, [], [], []
        base = lang = None                              # (read once, only for a split shot that holds a template now)
        gfx = {}                                        # shot id -> (the template that went to the new shot / both, where, spans)
        for sid in sorted(todo, key=lambda k: float(by[k]["start"]) if k in by else float("inf")):
            e = reg[sid]
            tw, bare = e["two"], {k: v for k, v in e.items() if k != "two"}
            s, why = by.get(sid), None
            try:
                at, f, fr, to = float(tw["at"]), str(tw["file"]), float(tw["from"]), float(tw["to"])
            except (KeyError, TypeError, ValueError):
                at = f = fr = to = None
                why = "its record is broken"
            if why is None and s is None:
                why = "the shot is no longer in the plan"
            child = None
            if why is None:
                child = next((x for x in S if x.get("two_of") == s.get("id") and abs(float(x["start"]) - at) < 0.02), None)
            if why is None and child is None:           # (not split yet - a write cut short left it in the plan already)
                k = next(i for i, x in enumerate(S) if x is s)
                end = float(S[k + 1]["start"]) if k + 1 < len(S) else total
                if s.get("kind") != "video":
                    why = f"the shot is a {s.get('kind')} shot now"
                elif not os.path.isfile(os.path.join(root, *f.split("/"))):
                    why = f"its 2nd piece {f} is gone"
                elif not (float(s["start"]) + MIN_PIECE <= at <= end - MIN_PIECE):
                    why = f"the split at {at:.2f} s no longer falls inside the shot ({float(s['start']):.2f}-{end:.2f} s)"
                else:
                    tpk, tp_ = None, s.get("template")       # (the template as the plan holds it NOW: a graphics merge may have
                    if isinstance(tp_, dict) and tp_:        #  put it there while the footage downloaded)
                        if base is None:
                            base = base_templates(plan)
                        if lang is None:
                            from studio import vlang as VL
                            lang = VL.video_lang(root)
                        tpk = tpl_part(tp_, s, end, [at], words, plan.get("lands"), lang, base)
                    nsp = lambda ovs: sum(1 for o in ovs or () if isinstance(o, dict) and o.get("span"))
                    sp0 = nsp(s.get("overlays"))
                    child = split_shot(s, at - float(s["start"]), nxt, {"two_of": s.get("id")}, words=words, end=end, tpl=tpk)
                    nxt += 1
                    new.append(child)
                    S = sorted(S + [child], key=lambda x: float(x["start"]))
                    gfx[sid] = (tp_.get("type") if tpk in (1, -1) else None, tpk,
                                nsp(s.get("overlays")) + nsp(child.get("overlays")) - sp0)
            rows[sid] = bare
            if why is not None:
                dropped.append((sid, why))
                continue
            row = {k: e[k] for k in ROW_KEYS if e.get(k) is not None}
            row.update({"file": f, "from": fr, "to": to, "kind": "video"})
            if tw.get("match") is not None:
                row["match"] = tw["match"]
            if tw.get("pics"):
                row["pics"] = tw["pics"]
            row["two_of"] = s.get("id")
            rows[str(child["id"])] = row
            done.append((sid, child["id"], at))
        if new:
            plan["shots"] = sorted(shots + new, key=lambda x: x["start"])
            if _raw(pp) != raw:
                continue                                # (changed meanwhile: decided again on the new plan)
            _write_json(pp, plan)                       # (first: its new shots name their parent - a cut-short write is finished
        SJ.merge(sp, rows, [str(s["id"]) for s in plan["shots"] if isinstance(s, dict)])   # by the next call, never twice)
        for sid, nid, at in done:
            w = _word(words, at)
            typ, tpk, nsp_ = gfx.get(sid, (None, None, 0))
            say(f"[two-take] shot {sid}: split at {at:.2f} s" + (f" (the word '{w}')" if w else "")
                + f" - its 2nd clean take is shot {nid}"
                + (f"; its template {typ} goes with its word to shot {nid}" if tpk == 1 else
                   f"; the style's own footage shot {typ} on both" if tpk == -1 else "")
                + (f"; {nsp_} overlay(s) run on across the split (span)" if nsp_ else ""))
        for sid, why in dropped:
            say(f"[two-take] shot {sid}: not split - {why}; it keeps its 1st take (slowed to fit)")
        return len(done)
    say("[two-take] plan.json kept changing while the split was decided - the next render / line check splits the shots")
    return 0


def status(slug):
    """[(shot id, its "two" record)] - the shots that wait for their split"""
    from studio import srcjson as SJ
    reg = SJ.read(os.path.join("projects", slug, "sources.json"))
    return [(k, reg[k]["two"]) for k in pending(reg)]


def main(a):
    if len(a) >= 2 and a[0] in ("apply", "status"):
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        if not os.path.isfile(os.path.join("projects", slug, "plan.json")):
            print(f"[two-take] no such video (no projects/{slug}/plan.json)")
            return 2
        if a[0] == "apply":
            n = apply(slug)
            print("[two-take] a footage search holds this video now - its end splits the shots" if n is None
                  else f"[two-take] {n} shot(s) split" if n else "[two-take] no shot waits for its split")
            return 0
        rows = status(slug)
        print(f"{slug}: {len(rows)} shot(s) wait for their split" + (" (the next render / line check does it)" if rows else ""))
        for k, tw in rows:
            print(f"  shot {k}: at {tw.get('at')} s, 2nd take {tw.get('file')} ({tw.get('from')}-{tw.get('to')} s of its video)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
