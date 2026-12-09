# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""YouTube chapters for a finished long-form video, timed on the REAL voice-over (a member's request, 2026-11-11: "timestamps for
the key moments ... in a TXT file along with the full video ... to add them to our video descriptions as timestamped chapters").

  python -m studio.chapters <slug> [--titles <file>] [--print] [--json]

  -> projects/<slug>/out/CHAPTERS.txt   "0:00 Title" lines, ready to paste into the YouTube description (and the description file's
                                        chapter block, when the project has one, is rewritten with the real times)

Where the chapter NAMES come from (first found): --titles <file> (one per line: "Title" or "Title | the first words of that section"),
the project's script.md DESCRIPTION chapter lines ("m:ss Name"), its BEATS lines ("m:ss | Name | ..."). The script's times are the
writer's GUESS from word counts (a 14-minute Learjet script: 1:53 written, 1:57 spoken; 7:12 written, 7:24 spoken) - here every
chapter starts on the first word of the sentence where that section really starts in the voice (words.json: the voice-over's own
word times; the finished video plays the voice from 0 s - a long-form rendered in parts runs at most ~0.5 s late at its end, below
a chapter's 1 s). How a start is found: the guess scaled to the real length, then the sentence starts within a window around it,
scored on the chapter name's own words (a "Claim 5" chapter starts on "Claim five."); with no word in common, the sentence start
nearest the scaled guess (marked "~" in --print).

YouTube's rules, kept: the first chapter at 0:00, at least 3 chapters, each at least 10 s long, times as m:ss (h:mm:ss past an hour).
Fewer than 3 that pass: no chapters (YouTube would ignore them) - the reason is printed. Shorts get none.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
MIN_LEN = 10.0          # YouTube: every chapter at least 10 s
MIN_N = 3               # YouTube: at least 3 chapters
WINDOW = 0.12           # search this share of the video around a chapter's guess (at least WINDOW_MIN s each side)
WINDOW_MIN = 45.0
HEAD = 14               # the words after a sentence start that a chapter name is compared with
NUMS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen "
        "nineteen twenty").split()
STOP = set(("the a an and or of to in on at for with by from is are was were be it its this that these those what why how who when "
            "which our your their my we you they i he she his her them us do does did not no yes vs versus about into than then so "
            "part").split())
ORDW = set("number no claim chapter part step reason rule tip myth secret thing mistake fact sign level day week rank place".split())
_LINE = re.compile(r"^\s*[-*•]?\s*\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s*(?:[|\-–—:]\s*)?(.+?)\s*$")


def _j(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def fmt(t):
    t = max(0, int(t))
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def secs(ts):
    p = [int(x) for x in ts.split(":")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p)))


def _norm(w):
    w = re.sub(r"[^\w]", "", unicodedata_fold(w.lower()))
    return str(NUMS.index(w)) if w in NUMS else w


def unicodedata_fold(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _stem(k):
    return k[:-2] if k.endswith("es") and len(k) > 4 else k[:-1] if k.endswith("s") and len(k) > 3 and not k.endswith("ss") else k


def _keys(text):
    return [_stem(k) for k in (_norm(w) for w in re.split(r"[\s/\-–—]+", text)) if k and k not in STOP]


def _hit(k, head):
    """how well one word of a chapter name shows at a sentence start: a NUMBER only as the section's own number (in its first 3
    words: "Number 7." / "Claim five." - a "Trailer 2" later in the sentence is not chapter 2), a word early (1) or later (0.6)"""
    if k.isdigit():
        if head[:1] == [k] or (head[:1] and head[0] in ORDW and head[1:2] == [k]):
            return 2.0                                     # "Number 7." / "Claim five." / "4." opens the sentence: that IS the section
        return 0.3 if k in head[:3] else 0.0
    return 1.0 if k in head[:5] else 0.6 if k in head else 0.0


# ------------------------------------------------------------------ the chapter names
def _section(md, name):
    m = re.search(rf"^##\s*{name}\s*\n(.*?)(?=^##\s|\Z)", md, re.S | re.M)
    return m.group(1) if m else ""


def from_script(md):
    """[(guess s, title)] from a script's DESCRIPTION chapter lines, else its BEATS lines; [] when it has neither"""
    for sec, beats in (("DESCRIPTION", False), ("BEATS", True)):
        rows = []
        for line in _section(md, sec).splitlines():
            m = _LINE.match(line)
            if not m:
                continue
            title = m.group(2)
            if beats:
                title = title.split("|")[0]
            title = title.strip(" -|\"'")
            if title:
                rows.append((secs(m.group(1)), title))
        if len(rows) >= 2 and rows[0][0] == 0:
            return rows
    return []


def from_file(path):
    """--titles: "Title" or "Title | first words" per line (an optional leading m:ss is read as the guess)"""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = _LINE.match(line)
            guess, rest = (secs(m.group(1)), m.group(2)) if m else (None, line)
            title, _, first = rest.partition("|")
            rows.append((guess, title.strip(), first.strip()))
    return rows


def script_length(md):
    """the script's own LENGTH line in seconds (what its chapter guesses were made against), None if absent"""
    m = re.search(r"^LENGTH:\s*([\d.]+)\s*min", md, re.M)
    return float(m.group(1)) * 60 if m else None


# ------------------------------------------------------------------ the voice
def sentences(words):
    """[(start s, index)] of every sentence start in the voice (a word after . ? ! or the first word)"""
    out, prev = [], None
    for i, w in enumerate(words):
        if prev is None or re.search(r"[.?!…]['\"’”)]*$", prev):
            out.append((float(w["s"]), i))
        prev = w.get("w") or ""
    return out


def paragraph_starts(md, words, starts):
    """the voice word indexes where a paragraph of the script's narration starts (its first 3 words matched in order on the voice's
    sentence starts) - a section almost always opens a paragraph (the Learjet script: every chapter did)"""
    m = re.search(r"^##\s*SCRIPT\s*\n(.*?)(?=^##\s|\Z)", md or "", re.S | re.M)
    body = m.group(1) if m else ""
    paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    out, j = set(), 0
    heads = [(i, [_norm(x["w"]) for x in words[i:i + 3]]) for _, i in starts]
    for p in paras:
        want = [k for k in (_norm(w) for w in p.split()[:3]) if k]
        if not want:
            continue
        for q in range(j, len(heads)):
            if heads[q][1][:len(want)] == want:
                out.add(heads[q][0]); j = q + 1
                break
    return out


def place(rows, words, dur, est_total=None, md=""):
    """rows [(guess s | None, title, first words)] -> [(start s, title, matched?)] on sentence starts, in order"""
    starts = sentences(words)
    if not starts:
        return []
    paras = paragraph_starts(md, words, starts)
    scale = dur / est_total if est_total else 1.0
    n = len(rows)
    out, floor = [], -1.0
    for k, (guess, title, first) in enumerate(rows):
        if k == 0:
            out.append((0.0, title, True)); floor = 0.0
            continue
        g = guess * scale if guess is not None else dur * k / n
        win = max(WINDOW_MIN * 0.5, dur * 0.05 + g * 0.1)      # a guess drifts with time: 1:12 written was 1:08 spoken, 7:12 was 7:24
        want = list(dict.fromkeys(_keys(first) or _keys(title)))
        best = None
        for t, i in starts:
            if t <= floor + MIN_LEN or abs(t - g) > win:
                continue
            head = [_stem(_norm(x["w"])) for x in words[i:i + HEAD]]
            hit = sum(_hit(kk, head) for kk in want) / max(1, len(want))
            score = hit * 4 + (1.5 if i in paras else 0) - abs(t - g) / win
            if best is None or score > best[0]:
                best = (score, t, hit > 0)
        if best is None:
            continue                                       # no sentence start left in its window: that chapter is dropped
        _, t, ok = best                                    # no word of the name anywhere: the paragraph start (else sentence) nearest the guess
        out.append((t, title, ok)); floor = t
    # every chapter >= MIN_LEN, the last one too
    keep = []
    for j, (t, title, ok) in enumerate(out):
        nxt = out[j + 1][0] if j + 1 < len(out) else dur
        if nxt - t >= MIN_LEN or not keep:
            keep.append((t, title, ok))
    return keep


# ------------------------------------------------------------------ one project
def _video_len(slug, wd):
    try:
        from studio.premiere import _pick_video, probe
        v = _pick_video(slug)
        d = ((probe(v) or {}).get("dur")) if v else None
        if d:
            return float(d)
    except Exception:
        pass
    return float(wd.get("duration") or 0) or (float(wd["words"][-1]["e"]) if wd.get("words") else 0.0)


def build(slug, titles=None):
    """-> {"chapters": [(start, title, matched)], "text": "0:00 ...", "why": reason when none}"""
    pdir = os.path.join(PROJ, slug)
    if not os.path.isdir(pdir):
        raise SystemExit(f"no project '{slug}'")
    if os.path.isfile(os.path.join(pdir, "shorts.json")) or os.path.isfile(os.path.join(pdir, "short.json")):
        return {"chapters": [], "text": "", "why": "a Short gets no chapters"}
    wd = _j(os.path.join(pdir, "words.json")) or {}
    if isinstance(wd, list):                               # (2026-11-15) 3D Doc, stickman and 3D long-form write a plain word list
        wd = {"words": wd}                                 # [{w, s, e}]: read as {"words": [...]} here and in _video_len (report mwdw5pzs)
    words = [w for w in (wd.get("words") or []) if w.get("w") is not None and w.get("s") is not None]
    if not words:
        return {"chapters": [], "text": "", "why": "no voice-over word times (words.json) in this project"}
    md = ""
    for n in ("script.md", "script.txt"):
        p = os.path.join(pdir, n)
        if os.path.isfile(p):
            md = open(p, encoding="utf-8", errors="replace").read()
            break
    if titles:
        rows = from_file(titles)
    else:
        rows = [(g, t, "") for g, t in from_script(md)]
    if len(rows) < MIN_N:
        return {"chapters": [], "text": "", "why": "no chapter names: the script has no DESCRIPTION chapters or BEATS - ask Claude to "
                "write a titles file (one 'Title | first words of the section' per line) and run python -m studio.chapters "
                f"{slug} --titles <file>"}
    dur = _video_len(slug, wd)
    est = script_length(md) if not titles else None
    if not est and rows[-1][0]:
        est = None                                          # no LENGTH: the guesses are read as seconds of the real voice
    ch = place(rows, words, dur, est, md)
    if len(ch) < MIN_N:
        return {"chapters": ch, "text": "", "why": f"only {len(ch)} chapters of at least {int(MIN_LEN)} s - YouTube needs {MIN_N}"}
    return {"chapters": ch, "text": "\n".join(f"{fmt(t)} {title}" for t, title, _ in ch), "why": ""}


CH_BLOCK = re.compile(r"(?:^[ \t]*\(?(?:\d{1,2}:)?\d{1,2}:\d{2}\)?[ \t]+\S.*\n?){2,}", re.M)


def into_description(desc, text):
    """the description with its chapter block (2+ "m:ss Name" lines in a row) replaced by `text`; none: added after the first paragraph"""
    if not text:
        return desc
    if CH_BLOCK.search(desc or ""):
        return CH_BLOCK.sub(lambda m: text + "\n", desc, count=1)
    parts = (desc or "").split("\n\n", 1)
    return parts[0].rstrip() + "\n\n" + text + ("\n\n" + parts[1] if len(parts) > 1 else "\n")


def write(slug, titles=None, say=print):
    """build + write out/CHAPTERS.txt + rewrite the project's DESCRIPTION.txt chapter block; -> the build dict"""
    r = build(slug, titles)
    pdir = os.path.join(PROJ, slug)
    if not r["text"]:
        say(f"no chapters: {r['why']}")
        return r
    os.makedirs(os.path.join(pdir, "out"), exist_ok=True)
    with open(os.path.join(pdir, "out", "CHAPTERS.txt"), "w", encoding="utf-8") as f:
        f.write(r["text"] + "\n")
    dp = os.path.join(pdir, "DESCRIPTION.txt")
    if os.path.isfile(dp):
        d = open(dp, encoding="utf-8").read()
        nd = into_description(d, r["text"]) if CH_BLOCK.search(d) else d
        if nd != d:
            with open(dp, "w", encoding="utf-8") as f:
                f.write(nd)
            say("DESCRIPTION.txt: its chapter lines now carry the real times")
    say(f"chapters -> projects/{slug}/out/CHAPTERS.txt ({len(r['chapters'])})")
    return r


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="python -m studio.chapters", description="YouTube chapters timed on the real voice-over")
    ap.add_argument("slug")
    ap.add_argument("--titles", help="a file: one 'Title' or 'Title | first words of the section' per line")
    ap.add_argument("--print", action="store_true", help="only print them (writes nothing)")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    r = build(o.slug, o.titles) if (o.print or o.json) else write(o.slug, o.titles)
    if o.json:
        print(json.dumps({"chapters": [{"t": round(t, 2), "title": ti, "matched": ok} for t, ti, ok in r["chapters"]],
                          "text": r["text"], "why": r["why"]}, ensure_ascii=False, indent=1))
    elif o.print:
        if r["text"]:
            for t, ti, ok in r["chapters"]:
                print(f"{fmt(t)} {ti}" + ("" if ok else "   ~ (nearest sentence: no word of the name found there)"))
        else:
            print(f"no chapters: {r['why']}")
    elif r["text"]:
        print(r["text"])
    return 0 if r["text"] else 1


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
