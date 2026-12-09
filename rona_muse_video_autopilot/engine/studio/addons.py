# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ADD-ONS MARKET - members share what they build (Reaper styles, script formats, presets); Rona approves; everyone installs.

  python -m studio.addons export style <user style id> [name="<its market name>"] [description="..."] [keep=<file>,preview]
                                                                   -> addons_out/<id>-<version>.ybaddon
  python -m studio.addons export format <script catalogue id>      (a Script Reaper format)
  python -m studio.addons export preset <name> style=<style id> niche="..." notes="..." [project=<slug>]
  python -m studio.addons export guide <name> file=<guide.md> [config=<settings.json>] [images=a.png,b.jpg]
                                                                   (a breakthrough: API integration, cloud GPU setup... - text only, no code)
  python -m studio.addons scan <file.ybaddon>                      safety report (blocks dangerous code / files, runs the antivirus)
  python -m studio.addons submit <file.ybaddon>                    scan, then send it to Rona for review (needs `gh` logged in)
  python -m studio.addons market                                   approved add-ons (library/addons/) and which are installed
  python -m studio.addons install <id> | uninstall <id>
  python -m studio.addons review <id> <1-5> "comment"              rate an installed add-on (posted on its review thread)

Package (.ybaddon) = zip with manifest.json {format, id, name, kind: style|format|preset, version, author, description, niche,
created, files: {path: sha256}} + the files. Approved add-ons live in library/addons/<id>/ (shipped with git pull); a member's
installed list is addons_enabled.json (git-ignored). Installed styles load like built-in styles; formats show in the Script
Reaper; presets are style + plan settings + niche instructions for "make my video".
Safety: only data / media / font files and template Python that passes the static check below; nothing runs at install that
Rona has not approved; the review is done by Claude + Rona, never automatically.
The studied creator's work stays private (2026-11-11: 4 of 7 shared styles carried it): a style export never packs the reference
videos, Rona Studio's study (research/, the studied channel's channel.json), its demo clips (demo_src/, demo_pack/), reel.mp4 (the
full-size copy of preview.mp4), the style's own caches (cache/ - theme.py rebuilds it; it held cut-outs of the studied video's
frames, 2026-11-12 -, __pycache__/) or any hidden file / folder (.reel.hf-transaction-*: a render's scratch copies) - at any depth, in
any upper / lower case -, nor what `app.reaper drawn` set aside at the top (catalog_build/, drawn_build/: the 2026-11-15 check),
nor the member's own slot files (the top-level slots/: their logos, photos, map - studio/reapslots.py;
whoever installs the style fills their own; a style's own assets/slots/ deeper in ships) and a preview + poster that show them
(research/preview_src.json: the slot files the preview drew - `app.reaper preview <id> --no-slots` makes one to share, and every
next step the export / the scan gives says it; the manifest only counts them, never names them: a slot file carries the name of
the person / brand it shows - only the member's console names them; why the preview stays home is kept one reason at a time too,
manifest "preview_why" + "preview_slots": the scan's advice reads those, never the preview_check text split at "; "), and the
preview + poster are left out when they show the video(s) studied - the preview, the poster, every
other picture / clip of the package, every picture inside its text files (data: URIs, base64) and each demo clip are compared frame
by frame with the references on this PC (_preview_check with studio/refmatch.py since 2026-11-12, the references' indexes kept in
research/.frame_index; a file the check cannot read is left out too, as "could not be checked"; the check FAILS CLOSED: a reference
it cannot read, or only in part, or no FFmpeg, stops the export; so does a picture inside a text file that shows them or cannot be
read, a file theme.py needs that shows them, a preview older than its demo clips (render it again) and two files whose names differ
only in case; keep= = the member's word that a flagged file is not from them, for Rona's hand check). The market card's text is
never the private request notes, and links / @handles are taken out of it; the
studied creator's name never ships: a style named after the channel it was studied from does not export (name="..." gives it
one, and the packed theme.py's catalog strings say it too), an id that carries it is replaced, and any other line naming it
stops the export.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import ast, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKET = os.path.join(ROOT, "library", "addons")
OUT = os.path.join(ROOT, "addons_out")
ENABLED = os.path.join(ROOT, "addons_enabled.json")
REPO = "xazansth/Rona"
FORMAT = 1

ALLOWED_EXT = {".py", ".json", ".md", ".txt", ".css", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".mp4", ".webm", ".mp3", ".wav",
               ".ttf", ".otf", ".woff", ".woff2"}
MAX_FILE, MAX_TOTAL = 30_000_000, 60_000_000
SAFE_IMPORTS = {"os", "os.path", "re", "json", "math", "random", "colorsys", "html", "itertools", "functools", "string", "textwrap", "time",
                "importlib", "importlib.util", "studio", "studio.motion", "studio.geomap", "studio.motion_documentary", "studio.motion_deepdive",
                "studio.motion_carinvest", "studio.user_styles", "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFilter", "PIL.ImageFont",
                "PIL.ImageEnhance", "PIL.ImageChops", "PIL.ImageOps", "numpy", "glob", "hashlib", "copy", "collections", "dataclasses",
                "typing", "statistics", "fractions", "decimal", "bisect", "heapq", "uuid", "datetime", "unicodedata"}
BLOCK_CALLS = {"system", "popen", "spawnl", "spawnv", "execv", "execl", "startfile", "exec", "eval", "compile", "__import__", "remove", "unlink",
               "rmdir", "removedirs", "rmtree", "chmod", "chown", "kill", "fork", "urlopen", "getattr", "setattr", "delattr", "globals",
               "vars", "breakpoint", "input"}
BLOCK_NAMES = {"subprocess", "socket", "urllib", "requests", "http", "ctypes", "pickle", "marshal", "base64", "codecs", "winreg", "shutil",
               "sys", "builtins", "__builtins__", "ftplib", "smtplib", "telnetlib", "asyncio", "threading", "multiprocessing", "zipfile",
               "tarfile", "webbrowser", "keyring", "sqlite3"}
MAGIC = {".png": [(0, b"\x89PNG")], ".jpg": [(0, b"\xff\xd8\xff")], ".jpeg": [(0, b"\xff\xd8\xff")], ".gif": [(0, b"GIF8")],
         ".webp": [(0, b"RIFF")], ".mp4": [(4, b"ftyp")], ".webm": [(0, b"\x1a\x45\xdf\xa3")],
         ".mp3": [(0, b"ID3"), (0, b"\xff\xfb"), (0, b"\xff\xfa"), (0, b"\xff\xf3"), (0, b"\xff\xf2"), (0, b"\xff\xe3"), (0, b"\xff\xe2")],
         ".wav": [(0, b"RIFF")], ".ttf": [(0, b"\x00\x01\x00\x00"), (0, b"true")], ".otf": [(0, b"OTTO")], ".woff": [(0, b"wOFF")],
         ".woff2": [(0, b"wOF2")]}                         # (offset, signature): a file STARTS with what it is (2026-11-13 review: the
#                                                         old "anywhere in its first 16 bytes" passed an MP4 named .mp3 - its brand
#                                                         'ID3 ' at byte 8 - and a font that was 'wOF2' + 12 zero bytes + a JPEG)
MAGIC_AT = {".webp": (0, b"RIFF", 8, b"WEBP"), ".wav": (0, b"RIFF", 8, b"WAVE")}   # a RIFF file says WHAT it is at byte 8 (an MJPEG
#                                                         AVI renamed .webp passed the old 'RIFF' test - 4 s of creator footage)


KEY_SCAN_EXT = (".md", ".json", ".txt", ".css", ".py", ".svg")    # the text files the key rules read (every kind of add-on)


def _own_secret(text):
    """'' or what of THIS PC's own secrets the text holds, in plain words: a saved Gemini key (studio.gemkeys, by value - any
    format), a saved proxy's password / token (studio.netproxy). Never the value itself."""
    try:
        from studio import gemkeys
        if gemkeys.scrub(text) != text:
            return "your own Gemini key"
    except Exception:                                   # noqa: BLE001
        pass
    try:
        from studio import netproxy
        if netproxy.scrub(text) != text:
            return "your own download proxy's password"
    except Exception:                                   # noqa: BLE001
        pass
    try:
        from studio import cloudkeys                    # the member's RunPod / Vast.ai key (Cloud render), by value
        if cloudkeys.scrub(text) != text:
            return "your own cloud render key (RunPod / Vast.ai)"
    except Exception:                                   # noqa: BLE001
        pass
    return ""


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _author():
    try:
        return subprocess.run(["gh", "api", "user", "-q", ".login"], capture_output=True, text=True, timeout=20).stdout.strip() or "member"
    except Exception:
        return "member"


# ------------------------------------------------------------------ export
def _pack(manifest, files):
    """files: {path in package: bytes} -> OUT/<id>-<version>.ybaddon, written to a temp file there first and moved into place
    (os.replace): two exports of one style at once (the page's Share button + the console) never leave or read a half-written
    package (2026-11-12 review: one export's read-back hit "Bad CRC-32" while the other rewrote it)"""
    os.makedirs(OUT, exist_ok=True)
    manifest.update(format=FORMAT, created=time.strftime("%Y-%m-%d"), files={p: _sha(b) for p, b in files.items()})
    out = os.path.join(OUT, f"{manifest['id']}-{manifest['version']}.ybaddon")
    fd, tmp = tempfile.mkstemp(prefix=f".{manifest['id']}-", suffix=".ybaddon.tmp", dir=OUT)
    try:
        with os.fdopen(fd, "wb") as fh:
            with zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False))
                for p, b in files.items():
                    z.writestr(p, b)
        for i in range(40):                             # Windows: the old package may be open for a moment (a scan reads it)
            try:
                os.replace(tmp, out)
                break
            except PermissionError:
                if i == 39:
                    raise
                time.sleep(0.25)
        tmp = None
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
    print("exported", out); return out


PRIVATE_DIRS = ("ref", "refs", "research", "demo_src", "demo_pack", "hf", "cache", "__pycache__")   # never packed, at any
#                                                         depth, in any case: a style's reference video, its channel windows (reapchannel refs/),
#                                                         its studies, its demo clips (demo_src/: Rona Studio's cuts; demo_pack/: media a member
#                                                         gathers for the preview - only `app.reaper preview` reads either, its check frames _look/
#                                                         held frames of the studied video), the preview's render folder (hf/media holds copies of
#                                                         them), the style's own cache (theme.py rebuilds it when it is missing - teal_dossier's
#                                                         held 14 rembg cut-outs of the studied video's frames, 2026-11-12) and compiled Python
TOP_PRIVATE_DIRS = ("slots", "catalog_build", "drawn_build")   # never packed at the TOP of the style folder, in any case: the member's own slot files
#                                                         (user_styles/<id>/slots/: their logos / photos / map, studio/reapslots.py - whoever
#                                                         installs the style fills their own, 2026-11-15); a style's own folder of that name
#                                                         deeper in (assets/slots/: a casino style's reels) ships - its templates draw it.
#                                                         catalog_build/ + drawn_build/ (the 2026-11-15 check of d1498e0): what
#                                                         `app.reaper drawn` set aside - the catalog build while a request is a drawn look,
#                                                         the drawn look's own theme / preview after --undo - never the style that ships
PRIVATE_FILES = ("reel.mp4", "channel.json")            # (top level) Rona Studio's full-size copy of preview.mp4 and the studied channel's
#                                                         details (its videos, titles, links) - an installed style reads neither
PRIVATE_DIR_WHY = {"cache": "the style's own cache (theme.py rebuilds it; it can hold cut-outs / frames of the demo clips)",
                   "__pycache__": "compiled Python (rebuilt by itself)",
                   "demo_pack": "the preview's demo media (only `python -m app.reaper preview` reads them; their check frames can be "
                                "the studied video's)",
                   "slots": "the member's own files the style shows (their logos, photos, map - python -m app.reaper slots: whoever "
                            "installs the style fills their own)",
                   "catalog_build": "the catalog build python -m app.reaper drawn set aside (its old theme, preview and demo clips)",
                   "drawn_build": "a drawn look's own files python -m app.reaper drawn --undo set aside (its theme.json, preview, poster)"}


def _private(rel):
    """why a style package path must never ship (None: it may): a private folder or a hidden file / folder at any depth (any
    upper / lower case: a folder renamed "Ref" on Windows is still the studied video), a private top-level file, the request notes"""
    parts = rel.replace("\\", "/").split("/")
    for i, x in enumerate(parts[:-1]):
        if x.lower() in PRIVATE_DIRS or (i == 0 and x.lower() in TOP_PRIVATE_DIRS):
            return PRIVATE_DIR_WHY.get(x.lower(), "the reference videos, Rona Studio's study or its demo clips") + f" (folder {x}/)"
        if x.startswith("."):
            return f"a hidden folder ({x}/: a tool's scratch files - a render's transaction folder holds copies of its media)"
    name = parts[-1]
    if name.startswith("."):
        return "a hidden file"
    if len(parts) == 1 and name.lower() in PRIVATE_FILES:
        return PRIVATE_WHY.get(name.lower(), "a private file")
    if len(parts) == 1 and name.lower().startswith("request") and name.lower().endswith(".json") and name != "request.json":
        return "the private request notes"
    return None
_END = r"[^\s)\]>.,;:!?'\"]"                             # a link ends on a letter / digit / '/': "(see https://...)." keeps ")."
_TLD = (r"com|net|org|io|ai|ee|gg|ly|tv|fm|me|co|de|fr|uk|ca|au|br|es|nl|ru|jp|info|biz|xyz|link|app|dev|blog|site|page|online|store|shop|bio|"
        r"lnk|substack")                                 # bare domains (no path) - lower case only: "look.Video" is a typo, not a site
LINKS = re.compile(r"(?i:(?:https?://|www\.)[^\s)\]>]*" + _END + r")"
                   r"|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,6}/(?:[^\s)\]>]*" + _END + r")?"          # linktr.ee/x, youtu.be/x, zz.de/videos
                   r"|\b[\w-]+(?:\.[\w-]+)*\.(?:" + _TLD + r")\b"                                # zzcreator.com, zz.substack.com
                   r"|(?<![\w@.])@[\w.-]*\w")                                                    # @handles
VIDEO_SITES = re.compile(r"\b(?:youtube\.com|youtu\.be|tiktok\.com|instagram\.com|twitch\.tv|facebook\.com|x\.com|twitter\.com|"
                         r"rumble\.com|vimeo\.com|dailymotion\.com)\b", re.I)
VIDEO_LINK = re.compile(VIDEO_SITES.pattern + r"/\S|(?<![\w@.])@[\w.-]{2,}", re.I)   # a channel / video link or an @handle (a bare
#                                                         "youtube.com" is only the platform's name: it stays and passes the scan)
STUDIED_HOSTS = re.compile(r"(?:https?:)?//[\w.-]*\b(?:youtube(?:-nocookie)?\.com|youtu\.be|ytimg\.com|ggpht\.com|googlevideo\.com|"
                           r"tiktok\.com|tiktokcdn(?:-us)?\.com|instagram\.com|cdninstagram\.com|facebook\.com|fbcdn\.net|vimeo\.com|"
                           r"vimeocdn\.com|twitch\.tv|jtvnw\.net|dailymotion\.com|dmcdn\.net|rumble\.com|x\.com|twitter\.com|twimg\.com)"
                           r"/[^\s\"'()<>\]]*",
                           re.I)                   # a link INTO a video site or its picture / stream servers (2026-11-13 review: a
#                                                         style's CSS / SVG / JSON pointing at i.ytimg.com/vi/<id>/maxresdefault.jpg put the
#                                                         studied video's thumbnail in every member's render, and the link names the video).
#                                                         Not VIDEO_LINK: its @handle part reads @media / @font-face in CSS as a handle
MEDIA_HOSTS = re.compile(r"\b(?:ytimg\.com|ggpht\.com|googlevideo\.com|tiktokcdn(?:-us)?\.com|cdninstagram\.com|fbcdn\.net|vimeocdn\.com|"
                         r"jtvnw\.net|dmcdn\.net|twimg\.com)/", re.I)     # ... of those, the servers of their pictures / streams
REMOTE_PIC = re.compile(r"""(?:url\(\s*['"]?|(?:xlink:)?href\s*=\s*['"]|\bsrc\s*=\s*['"])((?:https?:)?//[^\s'")<>]+)""", re.I)  # CSS / SVG
CARD_MAX = {"name": 120, "description": 1500, "niche": 300}   # the scan reads at most this much (a hand-made package has no limit)


def _hotlinks(files):
    """[(file, line, link, blocks)] of every link into a video site / its picture servers in the package's text files, read as a
    browser / parser reads them too (HTML entities, CSS escapes, %-encoding, JSON's "\\/"). blocks = False only for a link to a video
    PAGE in a CREDITS.md (a CC BY clip's source is credited with its link - Rona checks it is not the studied video); a link to the
    picture / stream servers (ytimg.com ...) always blocks: nothing credits a thumbnail"""
    out = []
    for p, b in sorted(files.items()):
        if not p.lower().endswith(KEY_SCAN_EXT):
            continue
        credits = os.path.basename(p).lower() == "credits.md"
        for i, line in enumerate(b.decode("utf-8", "replace").splitlines(), 1):
            if "/" not in line and "%2" not in line.lower() and "&#" not in line and "\\" not in line:
                continue                                  # (no link can be on a line without a slash in some form)
            for v in _text_variants(line[:20000]):
                m = STUDIED_HOSTS.search(v.replace("\\/", "/"))
                if m:
                    out.append((p, i, m.group(0)[:120], not credits or bool(MEDIA_HOSTS.search(m.group(0)))))
                    break
    return out


def _links(text):
    """the web addresses / @handles in text, a bare platform name ("made for youtube.com") left out"""
    return [m.group(0) for m in LINKS.finditer(text) if not VIDEO_SITES.fullmatch(m.group(0))]


def _short(text, n=400):
    """text on one line, at most n characters, cut at a sentence end (else a word end + '…') - never in the middle of a word"""
    t = " ".join(str(text or "").split())
    if len(t) <= n:
        return t
    end = max([m.end() for m in re.finditer(r"[.!?][)\]\"'’”]*(?=\s|$)", t[:n + 1]) if m.end() <= n] or [0])
    if end >= n // 2:
        return t[:end]
    sp = t[:n - 1].rfind(" ")
    return (t[:sp] if sp > 0 else t[:n - 1]).rstrip(" ,;:-(") + "…"


def _clean_desc(text, n=400):
    """a market card's text: no links and no @handles (the channel / video a style was studied from stays private), whole words,
    one line - a bare platform name ("made for youtube.com") stays"""
    t = str(text or "")[:6000]
    t = LINKS.sub(lambda m: m.group(0) if VIDEO_SITES.fullmatch(m.group(0)) else "", t)
    t = re.sub(r"\(\s*[,;:]?\s*\)|\[\s*\]", "", t)
    t = re.sub(r"\s+([,.;:!?)])", r"\1", " ".join(t.split()))
    return _short(t.strip(" ,;:-"), n)


# ------------------------------------------------------------------ the studied creator's name never ships
GENERIC = set("history facts science news insider documentary documentaries docs stories story mystery mysteries crime finance money tech "
              "technology gaming games cars travel nature wildlife sports football music art space explained education kids daily top best "
              "world real true life health food cooking business motivation animation animations cartoon cartoons film films movies movie "
              "cinema shorts clips viral trending media studio studios channel tv official network productions academy explainer explainers "
              "lore geography maps war military aviation planes ships naval ocean animals horror comedy podcast reviews review truth secrets "
              "the".split())                     # a channel named only with such words ("HISTORY", "Real Stories") is a hint, not a refusal


def _toks(s):
    """the words of s (any script), lower case; each with its accent-free spelling too"""
    import unicodedata
    out = []
    for w in re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", str(s or "")).casefold()):
        a = unicodedata.normalize("NFKD", w).encode("ascii", "ignore").decode()
        out.append((w, a if a and a != w else w))
    return out


def _names_in(text, names):
    """the first name of names that text carries as whole words: its words in a row ("Zz Rev Creator style"), or run together
    ("ZzRevCreator", "TEDEd" for "TED-Ed"), any script and accent - never inside another word ("Animated Education" holds no "TED-Ed")"""
    tt = _toks(text)
    for c in names:
        ct = [a for _, a in _toks(re.sub(r"^\s*the\s+", "", str(c), flags=re.I))] or [a for _, a in _toks(c)]
        joined = "".join(ct)
        if len(joined) < 3:
            continue
        for v in (0, 1):                                  # the word as written / without its accents
            words = [x[v] for x in tt]
            for i in range(len(words)):
                run = ""
                for j in range(i, min(len(words), i + len(ct) + 3)):
                    run += words[j]
                    if run == joined or words[i:j + 1] == ct:
                        return c
                    if len(run) >= len(joined):
                        break
    return None


def _generic(name):
    return all(a in GENERIC for _, a in _toks(name))


def _studied_names(d, req):
    """the names of the creator(s) a style was studied from: channel.json (display name, the @handles of its links), request.json (the
    channel link's handle, the downloaded video's uploader, a channel name typed on the form) and an upload's own tags / .info.json"""
    out = set()
    try:
        cj = json.load(open(os.path.join(d, "channel.json"), encoding="utf-8"))
    except (OSError, ValueError):
        cj = {}
    cj = cj if isinstance(cj, dict) else {}
    for c in (cj.get("channel"), req.get("channel")):
        if isinstance(c, dict):
            out |= {str(c[k]) for k in ("name", "title", "handle", "uploader") if isinstance(c.get(k), str)}
    src = req.get("source") if isinstance(req.get("source"), dict) else {}
    out |= {str(v) for v in (src.get("uploader"), src.get("channel"), req.get("channel_name"), req.get("ref_channel")) if isinstance(v, str)}
    blob = json.dumps(cj, ensure_ascii=False)[:300000] + " " + json.dumps(req, ensure_ascii=False)[:300000]
    out |= set(re.findall(r"/(?:@|c/|user/)([\w.\-]{3,})", blob))
    try:
        from app import reaper as R                      # the downloader's tags in an uploaded file (artist / uploader / channel ...)
        out |= set(R._upload_names(dict(req, id=os.path.basename(d))))
    except Exception:                                    # noqa: BLE001 - a probe failure never blocks the export
        pass
    return sorted({x.strip().lstrip("@") for x in out if len(x.strip().lstrip("@")) >= 3})


def _preset_creators(req):
    """the creators the built-in Head Cast / doc3d presets were studied on - never in a shared style's name or tagline"""
    try:
        from app import reaper as R
        return sorted(R._creator_names(dict(req, source={}, files=[])))
    except Exception:                                    # noqa: BLE001
        return []


def _display_names(src):
    """theme.py's own catalog strings, read without running it: STYLE / HEADCAST / CLIP name + tagline + description"""
    out = {}
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return out
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) and any(
                isinstance(t, ast.Name) and t.id in ("STYLE", "HEADCAST", "CLIP") for t in n.targets):
            for k, v in zip(n.value.keys, n.value.values):
                if isinstance(k, ast.Constant) and k.value in ("name", "tagline", "description") and isinstance(v, ast.Constant) \
                        and isinstance(v.value, str):
                    out.setdefault(k.value, v.value)
    return out


def _rename_in_strings(src, old, new):
    """theme.py with every string / comment holding one of the old display names now saying new (code itself untouched)"""
    import tokenize
    olds = sorted({o for o in old if o and o.strip() and o != new}, key=len, reverse=True)
    if not olds:
        return src
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return src
    lines = src.splitlines(keepends=True)
    for t in reversed(toks):                              # from the end: earlier positions stay valid
        if t.type not in (tokenize.STRING, tokenize.COMMENT) and getattr(tokenize, "FSTRING_MIDDLE", -1) != t.type:
            continue
        s = t.string
        for o in olds:
            s = s.replace(o, new)
        if s == t.string:
            continue
        (r0, c0), (r1, c1) = t.start, t.end
        head, tail = lines[r0 - 1][:c0], lines[r1 - 1][c1:]
        lines[r0 - 1:r1] = [head + s + tail]
    out = "".join(lines)
    try:
        ast.parse(out)
    except SyntaxError:
        return src
    return out


TEXT_EXT = (".py", ".css", ".json", ".md", ".txt", ".svg")


def _re_id(files, old, new):
    """the package under a fresh id: every whole-word old id in its text files (ID, the <id>_<what> templates, the CSS classes) and its
    file names becomes new - the member's own style keeps its id"""
    pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(old) + r"(?![A-Za-z0-9])")
    out = {}
    for p, b in files.items():
        if p.lower().endswith(TEXT_EXT):
            b = pat.sub(new, b.decode("utf-8", "replace")).encode("utf-8")
        out[pat.sub(new, p)] = b
    return out


def _fresh_id(shown, sid):
    """an add-on id of its own (from the market name) that no approved add-on, style or user style uses yet"""
    base = re.sub(r"[^a-z0-9]+", "_", _ascii(shown).lower()).strip("_")[:30] or "style"
    if base == sid:
        base = "style_" + base
    taken = set(os.listdir(MARKET)) if os.path.isdir(MARKET) else set()
    try:
        from studio import user_styles as U, styles as S
        taken |= set(os.listdir(U.DIR)) | set(getattr(S, "STYLES", {}) or {})
    except Exception:                                    # noqa: BLE001
        pass
    aid, i = base, 2
    while aid in taken:
        aid, i = f"{base[:27]}_{i}", i + 1
    return aid


def _ascii(s):
    import unicodedata
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()


def _names_in_files(files, names):
    """(file, line, name) of every line of the package's text files that still names one of names"""
    hits = []
    for p, b in sorted(files.items()):
        if not p.lower().endswith(TEXT_EXT):
            continue
        for i, line in enumerate(b.decode("utf-8", "replace").splitlines(), 1):
            c = _names_in(line[:2000], names)
            if c:
                hits.append((p, i, c))
    return hits


JUNK_NAMES = {"unknown", "various artists", "youtube", "tiktok", "instagram", "twitter", "facebook", "none", "null", "n/a", "lavf"}


def _shared_word(text, names):
    """a distinctive word (5+ letters, not a niche word) of a studied name that text holds as a whole word - a hint only"""
    tt = {x for w, a in _toks(text) for x in (w, a)}
    return next((w for c in names for w, a in _toks(c) if len(a) >= 5 and a not in GENERIC and (a in tt or w in tt)), None)


def export_style(sid, version="1.0", description="", name=None, keep=""):
    """a member's Video Reaper style as an add-on (what stays private: the module docstring). name="..." = its own market name (the
    packed theme.py's catalog strings say it too); keep="a.png,preview" = files the frame check flagged that the member says do NOT
    come from the video they studied: they ship, marked for Rona's hand check"""
    from studio import user_styles as U
    d = os.path.join(U.DIR, sid)
    if not os.path.exists(os.path.join(d, "theme.py")):
        raise SystemExit(f"no user style {sid} (user_styles/{sid}/theme.py)")
    req = U.read(sid) if os.path.exists(os.path.join(d, "request.json")) else {"name": sid, "niche": ""}
    req = req if isinstance(req, dict) else {"name": sid, "niche": ""}
    if req.get("anim_builder"):
        raise SystemExit(f"{sid} is made with the Animation Builder from other styles' animations - sharing it as an add-on is not "
                         f"possible yet")
    files = {}
    for r, dirs, fs in os.walk(d):
        dirs[:] = [x for x in dirs if x.lower() not in PRIVATE_DIRS and not x.startswith(".")    # never the reference video / windows /
                   and not (r == d and x.lower() in TOP_PRIVATE_DIRS)]                            # research / demo media / caches, nor
        for f in fs:                                                                              # the member's own slots/ (the top)
            rel = os.path.relpath(os.path.join(r, f), d).replace("\\", "/")
            low = rel.lower()
            if _private(rel) or ("/" not in rel and low.startswith("request") and low.endswith(".json")):
                continue                                      # (request.json is written below, without the private notes)
            if os.path.splitext(f)[1].lower() in ALLOWED_EXT:
                files[rel] = open(os.path.join(r, f), "rb").read()
    files = _canonical(sid, files)
    if any(x.lower() == "slots" and os.path.isdir(os.path.join(d, x)) for x in os.listdir(d)):
        print(f"[export] {sid}: your slot files (slots/: your logos, photos, map) stay on this PC - whoever installs the style fills "
              f"their own (python -m app.reaper slots); without them it draws its typeset fallback")
    slot_why, slot_files = _slot_preview(d) if any(k in files for k in PREVIEW_NAMES) else (None, [])
    if slot_why:                                          # (2026-11-15 review: a preview rendered with the member's logo / photo / fan map
        for k in PREVIEW_NAMES:                           # shipped those pixels to every member while the export said they stay here)
            files.pop(k, None)
    if not any(os.path.basename(k).lower() == "credits.md" for k in files):
        cr = _credits_of_demo(d)
        if cr:                                            # (demo_pack/ never ships: its CREDITS.md - the preview's sources - does)
            files["CREDITS.md"] = cr
            print(f"[export] {sid}: the preview's credits (demo_pack/CREDITS.md) ship as CREDITS.md")
    theme = files.get("theme.py", b"").decode("utf-8", "replace")
    disp = _display_names(theme)
    shown = " ".join(str(name or "").split()) or " ".join(str(disp.get("name") or req.get("name") or sid).split())
    if len(shown) > CARD_MAX["name"]:
        raise SystemExit(f"{sid}: its market name is too long ({len(shown)} characters, {CARD_MAX['name']} at most) - export it with a "
                         f"shorter one: python -m studio.addons export style {sid} name=\"...\"")
    studied = [c for c in _studied_names(d, req) if c.lower() not in JUNK_NAMES]
    spec, gen = [c for c in studied if not _generic(c)], [c for c in studied if _generic(c)]
    names = spec + [c for c in _preset_creators(req) if not _generic(c) and c not in spec]
    again = f"python -m studio.addons export style {sid} name=\"<your own name>\""
    hit = _names_in(shown, names)
    if hit:
        raise SystemExit(f"{sid}: its name \"{shown}\" carries the name of the channel it was studied from ({hit}). A shared style goes "
                         f"out under a name of its own - export it with one: {again}")
    desc = _clean_desc(description)
    hit = _names_in(desc, names)
    if hit:
        raise SystemExit(f"{sid}: the description names the channel it was studied from ({hit}) - describe the style in your own words")
    aid = _fresh_id(shown, sid) if _names_in(sid, names) else sid     # the id is in every template name: the add-on gets its own

    def named(fs):
        """the package with its catalog strings saying shown and its id aid"""
        fs = dict(fs)
        if "theme.py" in fs:
            t = fs["theme.py"].decode("utf-8", "replace")
            t2 = _rename_in_strings(t, {str(x) for x in (req.get("name"), disp.get("name")) if x}, shown)
            fs["theme.py"] = t2.encode("utf-8") if t2 != t else fs["theme.py"]
        return _re_id(fs, sid, aid) if aid != sid else fs

    probe = named(files)                                  # the slow frame check runs only once the names are right
    for k, v in _display_names(probe.get("theme.py", b"").decode("utf-8", "replace")).items():
        hit = _names_in(v, names)
        if hit:
            raise SystemExit(f"{sid}: theme.py's catalog {k} (\"{_short(v, 80)}\") names the channel it was studied from ({hit}) - "
                             f"write it in your own words, then export again")
    still = _names_in_files(probe, spec)
    if still:
        where = ", ".join(f"{p} line {i}" for p, i, _ in still[:6]) + (" ..." if len(still) > 6 else "")
        raise SystemExit(f"{sid}: the style still names the channel it was studied from ({still[0][2]}): {where}. A shared style never "
                         f"names the creator it copied - take the name out of those lines (comments too), then export again")
    links = [x for x in _hotlinks(probe) if x[3]]
    if links:                                             # (2026-11-13 review: a CSS / SVG / JSON link to i.ytimg.com/vi/<id>/...)
        where = ", ".join(f"{p} line {i}" for p, i, _, _ in links[:6]) + (" ..." if len(links) > 6 else "")
        raise SystemExit(f"{sid}: the style links a video site or its picture servers ({links[0][2][:90]}): {where}. An installed style "
                         f"would load that picture (a video's thumbnail) into every member's video, and the link names the video - "
                         f"take those links out (put a picture you may share in the style as a file, assets/...), then export again")
    for p, i, u, _ in [x for x in _hotlinks(probe) if not x[3]][:4]:
        print(f"[export] {sid}: {p} line {i} credits a video link ({u[:80]}) - fine for a clip you may share (CC BY); never the "
              f"video you studied")
    niche = _clean_desc(req.get("niche", ""), 120)
    if _names_in(niche, names):
        print(f"[export] {sid}: its niche (\"{niche}\") names the channel you studied - the market card shows no niche")
        niche = ""
    keep = {x.strip().replace("\\", "/") for x in str(keep or "").split(",") if x.strip()}
    check, left, note, kept, unread, why = _preview_check(sid, d, req, files, keep, slots=slot_why)
    needs = [k for k in left if re.search(r"(?<![\w.-])" + re.escape(os.path.basename(k)) + r"(?![\w.-])", theme)]
    cant = [k for k in needs if k in unread]
    if needs and not cant:
        raise SystemExit(f"{sid}: theme.py uses {', '.join(needs[:4])}, which {'shows' if len(needs) == 1 else 'show'} the video you "
                         f"studied - the installed style would miss {'it' if len(needs) == 1 else 'them'}. Put a picture / clip you may share "
                         f"there under the same name (your own, public domain, CC0, or CC BY credited in CREDITS.md), then export again. "
                         f"Not from that video at all? Export with keep={','.join(needs)} - Rona checks it by hand")
    if needs:                                             # (some of them the frame check could not read)
        shows, it = [k for k in needs if k not in unread], "it" if len(cant) == 1 else "they"
        raise SystemExit(f"{sid}: theme.py uses {', '.join(needs[:4])}, which the installed style would miss: "
                         + (f"{', '.join(shows[:4])} {'shows' if len(shows) == 1 else 'show'} the video you studied, and " if shows else "")
                         + f"the frame check could not read {', '.join(cant[:4])} ({unread[cant[0]].replace('unreadable: ', '', 1)[:90]}), so "
                         f"{it} could not be checked - a file that cannot be checked never ships. "
                         + ("Put a picture / clip you may share there under the same name (your own, public domain, CC0, or CC BY credited "
                            "in CREDITS.md) - one you made yourself that cannot be read: save it again as a normal picture / clip -, then "
                            "export again. " if shows else
                            f"Save {'it' if len(cant) == 1 else 'them'} again as a normal picture / clip (or put one you may share there "
                            f"under the same name), then export again. ")
                         + f"Not from that video at all? Export with keep={','.join(needs)} - Rona checks it by hand")
    hc = req.get("format") == "headcast" or bool(req.get("headcast"))
    own = _own_slot_files(d)
    # once the member has slot files, every preview to share is made with --no-slots (2026-11-15 review 2: the advice said a plain
    # `preview <id>`, which drew their files again - the next export left the preview out again: a wasted render on a battery PC)
    redo = f"python -m app.reaper preview {sid}" + (" --no-slots" if own or slot_why else "")
    # the frame check's own reasons the preview stays home for, one by one as _preview_check found them - never check split at "; "
    # (2026-11-15 review 3: the slot reason of a preview made before its record held a "; " of its own, and its second half was read
    # as a studied-video reason: "that footage belongs to its creator ... demo_src/ ... keep=preview" for a style with no demo clip)
    gone = list(why) if check.startswith("left out") else []
    rest = "left out: " + "; ".join(gone) if gone else ""
    if slot_why:
        print(f"[export] {sid}: preview.mp4 / poster.jpg left out - {slot_why} (here: {', '.join(slot_files[:6])}"
              f"{' ...' if len(slot_files) > 6 else ''})." + ("" if gone else
              f" To share a preview: {redo} (the style's typeset fallback where your files would be), then export again; python -m "
              f"app.reaper preview {sid} afterwards puts your files back into your own preview"))
    if gone and _only_unchecked(gone):
        print(f"[export] {sid}: preview.mp4 / poster.jpg {rest} - a file that cannot be checked never ships. "
              + (f"Cut that demo clip again (python -m app.reaper clips {sid} <name>:<start>:<seconds>) or delete it, then make the "
                 f"preview again (" if any(r.startswith("the demo clip ") for r in gone) else "Make the preview again (")
              + (f"python -m app.reaper preview {sid} --raw <a clip of yourself talking>" if hc else redo)
              + "), then export again (it really does not show the video you studied? export with keep=preview - Rona checks it by hand)")
    elif gone:
        print(f"[export] {sid}: preview.mp4 / poster.jpg {rest}. That footage belongs to its creator, so it stays on this PC. To share "
              f"a preview: " + (f"python -m app.reaper preview {sid} --raw <a clip of yourself talking>, then export again" if hc else
                                f"put clips you may share in user_styles/{sid}/demo_src/ under the same names (your own, public domain, CC0, "
                                f"or CC BY credited in CREDITS.md), run {redo}, then export again")
              + " (it really does not show that video? " + ("make that --no-slots preview, then " if slot_why else "")
              + "export with keep=preview - Rona checks it by hand)")
    elif check.startswith("kept by the member"):
        print(f"[export] {sid}: the preview ships because you said it does not show the video you studied - Rona checks it by hand")
    elif check == "kept: your own recording":
        print(f"[export] {sid}: the preview shows YOUR own recording - it goes into the add-on (anyone who installs it sees it)")
    if note:
        print(f"[export] {sid}: its preview, pictures and clips were {note} - Rona checks them by hand")
    for k in left:
        print(f"[export] {sid}: {k} left out - " + (f"it could not be checked: the frame check could not read it "
                                                    f"({unread[k].replace('unreadable: ', '', 1)[:120]})" if k in unread else
                                                    "it shows the video you studied"))
    for k in kept:
        print(f"[export] {sid}: {k} ships as you asked (keep=)" + (" although the frame check could not read it" if k in unread else "")
              + " - Rona checks it by hand")
    files = named(files)
    if aid != sid:
        print(f"[export] {sid}: its id carries the channel's name - the add-on gets the id {aid} (your style here keeps its own)")
        ren = re.compile(r"(?<![A-Za-z0-9])" + re.escape(sid) + r"(?![A-Za-z0-9])")
        left, kept = [ren.sub(aid, k) for k in left], [ren.sub(aid, k) for k in kept]
        unread = {ren.sub(aid, k): v for k, v in unread.items()}
    word = _names_in(shown, gen) or _names_in(aid, gen) or _shared_word(shown, spec) or _shared_word(aid, spec)
    if word:
        print(f"[export] {sid}: its name or id shares \"{word}\" with the channel it was studied from - if that is the channel's own "
              f"name, give the style a name of its own: {again}")
    if not desc:
        print(f"[export] {sid}: no description - the market card gets a plain one; add yours with description=\"what it is for\"")
    meta = {k: req[k] for k in ("format", "headcast") if req.get(k)}       # Head Cast / clipper styles stay in their own tab after install
    files["request.json"] = json.dumps(dict({"id": aid, "name": shown, "niche": niche, "files": [], "status": "ready", "stage": "done",
                                             "pct": 100, "detail": "Add-on", "addon": True, "created": time.time()}, **meta)).encode()
    man = {"id": aid, "name": shown, "kind": "style", "version": version, "author": _author(), "niche": niche,
           "description": desc or _short(f"A video style for {niche}, made with the Video Reaper." if niche
                                         else "A video style made with the Video Reaper.", 400),
           "preview_check": check}
    if isinstance(req.get("format"), str) or hc:
        man["format"] = req.get("format") if isinstance(req.get("format"), str) else "headcast"
    if check.startswith("left out"):                      # (2026-11-15 review 3) the scan's advice reads these, never preview_check
        man["preview_why"] = gone                         # split at "; ": the frame check's reasons one by one ([] = only the slot
        if slot_why:                                      # files keep it home) + whether the member's slot files keep it home (no
            man["preview_slots"] = True                   # names, no count)
    out_hit, out_unread = [k for k in left if k not in unread], [k for k in left if k in unread]
    if out_hit:
        man["left_out"] = out_hit
    if out_unread:
        man["left_out_unchecked"] = out_unread                 # left out because the frame check could not read them
    if kept:
        man["member_kept"] = kept
        if any(k in unread for k in kept):
            man["member_kept_unchecked"] = [k for k in kept if k in unread]    # of those: kept although they could not be read
    if note:
        man["media_check"] = note
    if word:
        man["name_note"] = "its name or id shares a word with the channel it was studied from"
    if own:                                               # (no names, no count: the scan's next step for a preview says --no-slots)
        man["own_slots"] = True
    return _pack(man, files)


# ------------------------------------------------------------------ the studied creator's footage never ships
VID_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
REF_PATH = re.compile(r"^\S*(?:^|[\\/])(?:refs?|research)[\\/]\S*$|^\S*(?:^|[\\/])ref\.(?:mp4|mov|mkv|webm|m4v)$", re.I)   # a whole path
#                                                         (text that only mentions research/BREAKDOWN.md - a CSS comment, a docstring - is no path)


MEDIA_EXT = VID_EXT + IMG_EXT + (".gif",)              # every picture / clip a package can hold (a .gif is read like a clip)
FRAME_INDEX = os.path.join("research", ".frame_index")  # (in a style) the frame check's indexes of its studied videos: research/ never
#                                                         ships (PRIVATE_DIRS) and user_styles/ is git-ignored
PREVIEW_SRC = os.path.join("research", "preview_src.json")   # what preview.mp4 was rendered from (app.reaper preview writes it)
UNCHECKED = "could not be checked (the frame check could not read it)"    # a package file refmatch answers "unreadable" for
PREVIEW_NAMES = ("preview.mp4", "poster.jpg")           # the market reads these two names (the export writes them in lower case)
DEMO_DIRS = ("demo_src", "demo_pack")                   # the media demo() renders the preview from (neither ships)
STALE_TOL = 2.0                                         # seconds (coarse file system clocks)
PAYLOAD_MIN = 2048                                      # bytes: a picture inside a text file smaller than this (an icon) is not checked
PAYLOAD_MAX_N = 200                                     # pictures inside the text files of one package, at most (more: the export stops)


def _rel(p, d):
    """p as a path inside the style folder d ("refs/v1_w1.mp4"), its file name when it is elsewhere"""
    try:
        r = os.path.relpath(p, d).replace("\\", "/")
    except ValueError:                                   # another drive
        r = ""
    return r if r and not r.startswith("../") else os.path.basename(p)


def _took(sec):
    return f"about {max(5, round(sec))} s" if sec < 90 else f"about {round(sec / 60)} min"


def _check_eta(sid, vids, cache, R, n, base=None):
    """the frame check's cost, printed before it runs (measured 2026-11-12 on a loaded PC): reading a studied video the first time
    takes about 3 s per minute of it (refmatch.index: 2.6-3.2 s; 0.8 s on the builder PC), then each of the n files about 1.5 s +
    0.02 s per minute of studied video (m_ship-2.0, 2026-11-13: a file that is no copy now also goes through the mirrored, border
    and crop / zoom passes - a 4 s clip 2.6 s, a picture 1.4 s against a 60-min video on a quiet PC, about twice that while other
    jobs run; round 1 was 0.8 s + 0.035 s) - the indexes are kept in the style's research/.frame_index"""
    mins = {p: R.media_seconds(p) / 60.0 for p in vids}
    new = [p for p in vids if not R.is_cached(p, cache, base)]
    check = n * (1.5 + 0.02 * sum(mins.values()))
    if new:
        m = sum(mins[p] for p in new)
        span = f"{m:.0f} min" if m >= 1 else f"{m * 60:.0f} s"
        print(f"[export] {sid}: checking its preview, pictures and clips against the video(s) you studied - reading "
              f"{'it' if len(vids) == 1 else f'{len(new)} of them'} the first time ({span} of video, about 3 s a minute) and "
              f"checking {n} file(s): {_took(3 * m + check)}; next time {_took(check)}...", flush=True)
    else:
        print(f"[export] {sid}: checking its preview, pictures and clips against the video(s) you studied ({n} file(s), the video(s) "
              f"already read once: {_took(check)})...", flush=True)


def _only_unchecked(pc):
    """the preview was left out only because something could not be checked - the preview / poster itself or a demo clip it is
    checked against -, never for showing the studied video. pc = the frame check's reasons one by one (_preview_check, manifest
    "preview_why"), or an older export's "preview_check" text (its reasons joined with "; " - no slot reason then)"""
    if isinstance(pc, (list, tuple)):                    # (2026-11-15 review 3: never a text split at "; " - a slot reason held one)
        return bool(pc) and all(str(r).endswith(UNCHECKED) for r in pc)
    return pc.startswith("left out: ") and all(r.endswith(UNCHECKED) for r in pc[len("left out: "):].split("; "))


def _ref_videos(d, req):
    """the studied videos on this PC: ref/ + refs/ (a channel request's windows) + the request's own files"""
    out = set()
    for sub in ("ref", "refs"):
        for r, _, fs in os.walk(os.path.join(d, sub)):
            out |= {os.path.normpath(os.path.join(r, f)) for f in fs if f.lower().endswith(VID_EXT)}
    for f in req.get("files") or []:
        p = os.path.normpath(os.path.join(d, str(f)))
        if p.lower().endswith(VID_EXT) and os.path.isfile(p):
            out.add(p)
    return sorted(out)


def _on_disk(d, name):
    """the path of a top-level file of the style folder in whatever upper / lower case it has there (Preview.mp4), or None"""
    p = os.path.join(d, name)
    if os.path.isfile(p):
        return p
    try:
        for n in os.listdir(d):
            if n.lower() == name and os.path.isfile(os.path.join(d, n)):
                return os.path.join(d, n)
    except OSError:
        pass
    return None


def _canonical(sid, files):
    """the package with its top-level preview / poster under the names the market reads (Preview.mp4 -> preview.mp4: the
    capitalised name skipped the demo cross-check, 2026-11-12 review); two paths that differ only in upper / lower case stop the
    export (on Windows / macOS one overwrites the other when installed - the one checked need not be the one shown)"""
    seen = {}
    for p in files:
        seen.setdefault(p.lower(), []).append(p)
    two = sorted(sorted(v) for v in seen.values() if len(v) > 1)
    if two:
        raise SystemExit(f"{sid}: {two[0][0]} and {two[0][1]} differ only in upper / lower case - on Windows and macOS one would "
                         f"overwrite the other when the style is installed. Rename or delete one of them, then export again")
    return {(p.lower() if p.lower() in PREVIEW_NAMES + ("theme.py",) else p): b for p, b in files.items()}   # (a Theme.py too: the
    #                                                     style loader opens theme.py)


def _case_clash(names):
    """[(a, b)] of package paths that differ only in upper / lower case"""
    seen, out = {}, []
    for n in names:
        if n.lower() in seen:
            out.append((seen[n.lower()], n))
        else:
            seen[n.lower()] = n
    return out


def _credits_of_demo(d):
    """the bytes of demo_pack/CREDITS.md (any case) - the preview's sources, written next to its media - or None"""
    dp = os.path.join(d, "demo_pack")
    try:
        for n in sorted(os.listdir(dp)):
            if n.lower() == "credits.md" and os.path.isfile(os.path.join(dp, n)):
                return open(os.path.join(dp, n), "rb").read()
    except OSError:
        pass
    return None


def _demo_files(d):
    """the media demo() renders the preview from: demo_src/ (Rona Studio's cuts) and demo_pack/ (media a member gathers for the
    preview), without their working folders (_look/, _orig/, .x/: check frames and originals a render never reads) - the demo
    cross-check and the stale-preview check look at exactly these"""
    out = []
    for sub in DEMO_DIRS:
        for r, dirs, fs in os.walk(os.path.join(d, sub)):
            dirs[:] = sorted(x for x in dirs if not x.startswith(("_", ".")))
            out += sorted(os.path.join(r, f) for f in fs if f.lower().endswith(MEDIA_EXT) and not f.startswith("."))
    return out


def _sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def demo_fingerprint(d):
    """{demo file of style folder d ("demo_src/a.mp4"): [size, sha256]} - what a preview render reads (_demo_files)"""
    return {_rel(p, d): [os.path.getsize(p), _sha_file(p)] for p in _demo_files(d)}


def note_preview_sources(d, fp, slots=None):
    """app.reaper preview, right after it wrote preview.mp4 + poster.jpg from the demo files fp (demo_fingerprint taken before
    demo() ran): research/preview_src.json - the export's stale-preview check compares the demo files with it (a copy over a file
    keeps its old times: only the content tells); slots = the member's own slot files its templates drew ("<slot>:<file>"; [] = none,
    a --no-slots preview) - the export leaves out a preview that shows them. Never raises."""
    try:
        st = os.stat(os.path.join(d, "preview.mp4"))
        os.makedirs(os.path.join(d, "research"), exist_ok=True)
        out = os.path.join(d, PREVIEW_SRC)
        rec = {"version": 1, "made": time.time(), "preview": [st.st_size, st.st_mtime_ns], "files": fp}
        if slots is not None:
            rec["slots"] = sorted(str(x) for x in slots)
        with open(out + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
        os.replace(out + ".tmp", out)
    except Exception as e:  # noqa: BLE001 - only the export's stale check needs it (it falls back on the file times)
        print(f"[preview] could not note what the preview was made from ({type(e).__name__}: {e})")


SLOT_WHY = "your own slot files"                         # (the reason a preview stays home - the scan's advice reads it)


def _preview_rec(d):
    """research/preview_src.json when it is the record of THIS preview.mp4 (its size + time), else None"""
    pp = _on_disk(d, "preview.mp4")
    try:
        rec = json.load(open(os.path.join(d, PREVIEW_SRC), encoding="utf-8"))
        st = os.stat(pp) if pp else None
        return rec if isinstance(rec, dict) and st is not None and rec.get("preview") == [st.st_size, st.st_mtime_ns] else None
    except (OSError, ValueError, TypeError):
        return None


def _own_slot_files(d):
    """the member's own slot files in the style's top-level slots/ (their logos, photos, map - studio/reapslots.py) - [] when none"""
    try:
        return sorted(f for f in os.listdir(os.path.join(d, "slots")) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    except OSError:
        return []


def _slot_preview(d):
    """(why, files): why preview.mp4 / poster.jpg must stay home because they show (or may show) the member's own slot files - their
    logos, a person's photo, a fan map they may only use themselves (2026-11-15 review) - (None, []) when they do not: the record of
    THIS preview (app.reaper preview: the slot files its templates drew; --no-slots = none); without one (a preview from before that
    record), any slot file in slots/ keeps it home. why goes into the shared manifest (preview_check), the scan's report and the
    GitHub issue, so it only COUNTS them: a slot file is named after the person / brand it shows (2026-11-15 review 2: "photo-jane-
    doe.jpg" shipped there while the export said the files stay on this PC); files = their names, for the member's own console"""
    rec = _preview_rec(d)
    if rec is not None and isinstance(rec.get("slots"), list):
        used = [str(x) for x in rec["slots"]]
        return ((f"it shows {SLOT_WHY} ({len(used)} file{'' if len(used) == 1 else 's'}) - they stay on this PC", used) if used
                else (None, []))
    have = _own_slot_files(d)                            # (2026-11-15 review 3: no "; " inside a reason - preview_check joins them with it)
    return ((f"it may show {SLOT_WHY} ({len(have)} in slots/ - it was made before the preview noted which ones it draws) - they stay "
             f"on this PC", have) if have else (None, []))


def _arrived(p):
    """when a file got its content here: the later of its modification and creation time (a copy keeps its source's modification
    time; Windows and macOS give it a new creation time)"""
    st = os.stat(p)
    return max(st.st_mtime, getattr(st, "st_birthtime", 0) or 0)


def _stale(d, demo):
    """why preview.mp4 / poster.jpg no longer show what demo_src/ + demo_pack/ hold (None: up to date): with the render's own note
    (research/preview_src.json of THIS preview.mp4) any demo file added, changed or gone since; without it, a demo file that came
    after the preview / poster"""
    pv = [p for p in (_on_disk(d, n) for n in PREVIEW_NAMES) if p]
    if not pv:
        return None
    pp = _on_disk(d, "preview.mp4")
    try:
        rec = json.load(open(os.path.join(d, PREVIEW_SRC), encoding="utf-8"))
        st = os.stat(pp) if pp else None
        mine = isinstance(rec, dict) and st is not None and rec.get("preview") == [st.st_size, st.st_mtime_ns] \
            and isinstance(rec.get("files"), dict)
    except (OSError, ValueError, TypeError):
        rec, mine = None, False
    if mine:
        now = demo_fingerprint(d)
        old = {k: list(v) for k, v in rec["files"].items() if isinstance(v, (list, tuple))}
        ch = sorted(k for k in set(now) | set(old) if now.get(k) != old.get(k))
        return ("since it was rendered " + ", ".join(ch[:4]) + (" ..." if len(ch) > 4 else "") +
                (" changed" if all(k in now for k in ch) else " changed or went")) if ch else None
    t = min(_arrived(p) for p in pv)
    newer = sorted((p for p in demo if _arrived(p) > t + STALE_TOL), key=_arrived, reverse=True)
    return ("newer than it: " + ", ".join(_rel(p, d) for p in newer[:4]) + (" ..." if len(newer) > 4 else "")) if newer else None


# ---- pictures inside text files (2026-11-12 review: a creator frame as a data: URI in theme.py's CSS, an SVG, a .css, GUIDE.md or a
#      JSON value shipped unchecked): every data: URI (base64 or not) and every long base64 / hex run of every packaged text file is
#      decoded; each picture / clip in it is checked like a package file
DATA_URI = re.compile(r"data:([a-z][\w.+-]*/[\w.+-]+)?((?:;[\w.+-]+(?:=[^;,\s\"'()<>]*)?)*),", re.I)
B64_MIN, HEX_MIN = PAYLOAD_MIN * 4 // 3, PAYLOAD_MIN * 2  # characters of a base64 / hex run that can hold PAYLOAD_MIN bytes
_RUN = re.compile(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{%d,}={0,2}" % B64_MIN)   # (a run only from its first character: linear,
_HEXRUN = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{%d,}" % HEX_MIN)              #  a bare {2730,} rescans every shorter run)
_JOIN = re.compile(r"(?<=[A-Za-z0-9+/=])(?:\s|\\[nrt]|&#(?:10|13|x0?[aAdD]);)+(?=[A-Za-z0-9+/])")   # base64 wrapped over lines
_LINEY = re.compile(r"[A-Za-z0-9+/]{56}")                 # a line of base64 (wrapped base64 has 64-76 a line)
_MIME_EXT = {"jpeg": ".jpg", "jpg": ".jpg", "pjpeg": ".jpg", "png": ".png", "apng": ".png", "gif": ".gif", "webp": ".webp",
             "bmp": ".bmp", "x-ms-bmp": ".bmp", "tiff": ".tif", "x-icon": ".ico", "vnd.microsoft.icon": ".ico", "avif": ".avif",
             "heic": ".heic", "heif": ".heic", "jxl": ".jxl", "mp4": ".mp4", "webm": ".webm", "quicktime": ".mov", "ogg": ".ogv",
             "x-msvideo": ".avi", "avi": ".avi", "mpeg": ".mpg", "x-matroska": ".mkv", "3gpp": ".3gp"}
TEXT_PAYLOAD_EXT = (".py", ".css", ".json", ".md", ".txt", ".svg", ".html", ".htm", ".js", ".xml", ".csv")


def _sniff(b, strong=False):
    """the file type a payload's bytes say: ".png" / ".jpg" / ... for a picture or a clip, "svg" for SVG text, "font", or None.
    strong = only unmistakable signatures (a base64 run with no data: label in front of it)"""
    h = bytes(b[:32])
    if h.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if h.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if h.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if h[:4] == b"RIFF" and h[8:12] in (b"WEBP", b"AVI "):
        return ".webp" if h[8:12] == b"WEBP" else ".avi"
    if h[4:8] == b"ftyp":
        return ".avif" if h[8:12] in (b"avif", b"avis") else ".heic" if h[8:12] in (b"heic", b"heix", b"mif1", b"msf1") else ".mp4"
    if h.startswith(b"\x1a\x45\xdf\xa3"):
        return ".webm"
    if h.startswith((b"II*\x00", b"MM\x00*")):
        return ".tif"
    if h.startswith((b"wOFF", b"wOF2", b"OTTO")):
        return "font"
    t = bytes(b[:512]).lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if t.startswith(b"<svg") or (t.startswith(b"<?xml") and b"<svg" in bytes(b[:4096]).lower()):
        return "svg"
    if strong:
        return None
    if h.startswith(b"BM") and len(b) > 26:
        return ".bmp"
    if h.startswith(b"\x00\x00\x01\x00"):
        return ".ico"
    if h.startswith((b"\x00\x01\x00\x00", b"true")):
        return "font"
    return None


def _b64(s):
    """the bytes of base64 text (standard or URL-safe alphabet, any padding, wrapped over lines), None when it is not base64"""
    import base64
    import binascii
    core = re.sub(r"\s+", "", s).rstrip("=")
    if len(core) % 4 == 1:
        core = core[:-1]                                  # (one stray character after the payload)
    try:
        return base64.urlsafe_b64decode(core + "=" * (-len(core) % 4))
    except (binascii.Error, ValueError):
        return None


# ---- pictures / clips under another type's NAME (2026-11-13 review: a creator frame / clip saved as clip.json, frame.txt, look.css,
#      frame.md, a whoosh.mp3 that was an MP4, fonts/Title.woff2 = 'wOF2' + 12 zero bytes + a JPEG, an mp3 with the frame as its cover:
#      all shipped and the scan passed - the frame check picked files by name). What a file IS decides, as refmatch decides by content
TEXT_ONLY_EXT = (".txt", ".json", ".md", ".css", ".svg", ".py")    # their bytes must be UTF-8 text: anything else never ships
SOUND_FONT_EXT = (".mp3", ".wav", ".ttf", ".otf", ".woff", ".woff2")   # sound / font data: checked when a picture / clip is in them
FONT_EXT = (".ttf", ".otf", ".woff", ".woff2")
EMBED_MAX = 8                                             # pictures / clips cut out of one sound / font file and checked, at most
_EMBED = re.compile(rb"\x89PNG\r\n\x1a\n|\xff\xd8\xff(?:[\xe0-\xef]..(?:JFIF|JFXX|Exif|Adobe)|\xdb\x00[\x43\x84])|GIF8[79]a"
                    rb"|RIFF....(?:WEBP|AVI )|\x00\x00\x00[\x0c-\x40]ftyp|\x1a\x45\xdf\xa3[\x80-\xff].{0,48}?\x42\x82[\x80-\xff]"
                    rb"(?:webm|matroska)", re.S)  # a picture / clip STARTS here - only signatures of 6+ fixed bytes (compressed
#                                                   sound / font data never holds one by chance: a 3-byte JPEG start would, every few MB)


def _not_text(b):
    """'' when the bytes are plain UTF-8 text, else why not"""
    nul = b.find(b"\x00")
    if nul >= 0:
        return f"it holds NUL bytes (at byte {nul})"
    try:
        b.decode("utf-8")
    except UnicodeDecodeError as e:
        return f"its bytes are not UTF-8 text (at byte {e.start})"
    return ""


def _embedded(b, start=1):
    """[(byte, ext)] where a picture / clip starts inside the bytes (at most EMBED_MAX; from byte `start`: a file that IS one is
    _sniff's)"""
    out = []
    for m in _EMBED.finditer(b, start):
        k = _sniff(b[m.start():m.start() + 64])
        out.append((m.start(), k if k and k.startswith(".") else ".mkv" if m.group(0).startswith(b"\x1a") else ".bin"))
        if len(out) >= EMBED_MAX:
            break
    return out


def _video_stream(path):
    """True when ffprobe finds a picture / video stream in the file (a cover picture of an mp3, a JPEG behind a font's header); an
    ffprobe that cannot run counts as one (fail closed: the frame check then says why it could not read it)"""
    try:
        from studio import refmatch as R
        j, _, why = R._ffprobe(path, "stream=codec_type")
    except Exception:  # noqa: BLE001 - the frame check cannot run: its own stop (_studied_indexes) says so
        return True
    return j is None or any(isinstance(s, dict) and s.get("codec_type") == "video" for s in j.get("streams") or [])


def _inside(path, b):
    """[(what, ext or None, bytes or None)] - the pictures / clips a file that should hold none (text, sound, a font) carries:
    the whole file when its bytes are one (_sniff - checked under its own type's name), else what ffprobe finds in it (ext None:
    the file itself is checked - a cover picture makes it "could not be checked"), else each one that starts inside it
    (_embedded: cut out and checked)"""
    k = _sniff(b)
    if k and k.startswith("."):
        return [(f"its bytes are a {k[1:].upper()} picture / clip", k, b)]
    if _video_stream(path):
        return [("ffprobe finds a picture / clip in it (a cover picture, a picture behind its header)", None, None)]
    return [(f"a {x[1:].upper()} picture / clip starts at byte {o}", x, b[o:o + MAX_FILE]) for o, x in _embedded(b)
            if len(b) - o >= PAYLOAD_MIN]


def _check_inside(R, idx, path, checks):
    """(why, detail) of checks (_inside) against the studied videos: "hit" at the first that shows them, else "unreadable" when
    one could not be read, else "clean" ("" detail). Each cut-out goes through a temp file named by its own type"""
    worst = ("clean", "")
    tmp = tempfile.mkdtemp(prefix="ybaddon_inside_")
    try:
        for n, (what, ext, data) in enumerate(checks):
            f = path
            if data is not None:
                f = os.path.join(tmp, f"x{n}{ext}")
                with open(f, "wb") as fh:
                    fh.write(data)
            r = R.match(f, idx)
            if r["why"] == "hit":
                return "hit", f"{what}: {r['detail']}"
            if r["why"] == "unreadable" and worst[0] == "clean":
                worst = ("unreadable", f"unreadable: {what} - {r['detail'].replace('unreadable: ', '', 1)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return worst


def _font_problem(b, ext):
    """'' when the bytes are one whole font file of that kind, else why not - its table directory (TTF / OTF) or its header's
    length (WOFF / WOFF2) must account for the whole file: a picture after the font (or after a bare header) is not a font"""
    try:
        if ext in (".woff", ".woff2"):
            n = int.from_bytes(b[8:12], "big")
            return "" if n == len(b) else f"its header says {n} bytes, the file has {len(b)}"
        nt = int.from_bytes(b[4:6], "big")
        if not 0 < nt < 200 or 12 + 16 * nt > len(b):
            return "no table directory"
        end = 12 + 16 * nt
        for i in range(nt):
            off, ln = int.from_bytes(b[12 + 16 * i + 8:12 + 16 * i + 12], "big"), int.from_bytes(b[12 + 16 * i + 12:12 + 16 * i + 16], "big")
            if off + ln > len(b):
                return f"table {i + 1} runs past the end"
            end = max(end, off + ln)
        return "" if len(b) - end <= 4 else f"{len(b) - end} bytes after its last table"
    except (IndexError, ValueError):
        return "no table directory"


def _id3_picture(b):
    """True when an mp3's ID3v2 tag holds a picture frame (APIC in v2.3 / v2.4, PIC in v2.2) - its cover"""
    if b[:3] != b"ID3" or len(b) < 10:
        return False
    ver = b[3]
    size = (b[6] & 0x7F) << 21 | (b[7] & 0x7F) << 14 | (b[8] & 0x7F) << 7 | (b[9] & 0x7F)     # (a "syncsafe" number: 7 bits a byte)
    i, end = 10, min(len(b), 10 + size)
    while i + (6 if ver == 2 else 10) <= end:
        if ver == 2:
            fid, n, head = b[i:i + 3], int.from_bytes(b[i + 3:i + 6], "big"), 6
        else:
            fid, head = b[i:i + 4], 10
            raw = b[i + 4:i + 8]
            n = ((raw[0] & 0x7F) << 21 | (raw[1] & 0x7F) << 14 | (raw[2] & 0x7F) << 7 | (raw[3] & 0x7F)) if ver >= 4 else int.from_bytes(raw, "big")
        if not fid.strip(b"\x00"):
            break                                         # (padding)
        if fid in (b"APIC", b"PIC"):
            return True
        if n <= 0:
            break
        i += head + n
    return False


def _css_unescape(t):
    t = re.sub(r"\\([0-9a-fA-F]{1,6})\s?", lambda m: chr(int(m.group(1), 16)) if int(m.group(1), 16) < 0x110000 else "", t)
    return re.sub(r"\\(.)", r"\1", t)


def _text_variants(t):
    """t as written + as a browser / parser reads it (HTML entities, CSS escapes, %-encoding) - each only when t has them -, and each
    with base64 wrapped over lines joined when it has a line of base64"""
    import html
    import urllib.parse
    out = [t]
    if "&" in t and re.search(r"&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);", t):
        out.append(html.unescape(t))
    if re.search(r"\\[0-9a-fA-F]", t):
        out.append(_css_unescape(t))
    if re.search(r"%[0-9a-fA-F]{2}", t):
        out.append(urllib.parse.unquote(t))
    return out + [j for j in (_JOIN.sub("", v) for v in out if _LINEY.search(v)) if j not in out]


def _scan_text(t, line=None, how="", depth=0, count_lines=True):
    """[(line, how, mime, bytes)] of the payloads in one text: data: URIs and long base64 / hex runs (SVG / text payloads are read
    for more of them, up to 3 levels deep). line = the line all of them are on (a Python constant's), else counted in t when
    count_lines (a JSON value: no line)"""
    import urllib.parse
    out = []

    def at(v, pos):
        if line is not None:
            return line
        return v.count("\n", 0, pos) + 1 if count_lines and v is t else None
    for v in _text_variants(t):
        for m in DATA_URI.finditer(v):
            mime, params = (m.group(1) or "text/plain").lower(), (m.group(2) or "").lower()
            rest = v[m.end():m.end() + (64 << 20)]
            if ";base64" in params:
                data = _b64(re.match(r"[A-Za-z0-9+/=_\s-]*", rest).group(0))
            else:
                data = urllib.parse.unquote_to_bytes(re.match(r"[^\s\"'()<>]*", rest).group(0))
            if data:
                out.append((at(v, m.start()), how or "a data: URI", mime, data))
        for m in _RUN.finditer(v):
            data = _b64(m.group(0))
            if data and _sniff(data, strong=True) not in (None, "font"):
                out.append((at(v, m.start()), how or "a base64 string", "", data))
        for m in _HEXRUN.finditer(v):
            hx = m.group(0)
            data = bytes.fromhex(hx[: len(hx) // 2 * 2])
            if _sniff(data, strong=True) not in (None, "font"):
                out.append((at(v, m.start()), how or "a hex string", "", data))
    if depth < 3:                                     # an SVG / text payload can carry pictures of its own
        for ln, h, mime, data in list(out):
            if mime.startswith(("image/svg", "text/")) or mime in ("application/xml", "application/json", "application/xhtml+xml") \
                    or _sniff(data) == "svg":
                out += _scan_text(data[:8 << 20].decode("utf-8", "replace"), ln, f"{h or 'a data: URI'} inside an SVG / text one",
                                  depth + 1, False)
    return out


def _fold(n):
    """the string a + b + ... of string constants makes (None when a part is not a constant)"""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a = _fold(n.left)
        b = _fold(n.right) if a is not None else None
        return a + b if b is not None else None
    return None


def _py_strings(src):
    """(line, str or bytes) of a Python file's string / bytes constants, "a" + "b" chains and "".join([...]) of constants joined
    (an adjacent "a" "b" is one constant already)"""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    out, adds, inner = [], [], set()
    for n in ast.walk(tree):                              # (one walk: a 200 KB theme.py is ~60,000 nodes)
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and len(n.value) >= 64:
            out.append((n.lineno, n.value))
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            adds.append(n)
            inner.update((id(n.left), id(n.right)))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "join" and \
                isinstance(n.func.value, ast.Constant) and isinstance(n.func.value.value, str) and n.args and \
                isinstance(n.args[0], (ast.List, ast.Tuple)) and \
                all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.args[0].elts):
            s = n.func.value.value.join(e.value for e in n.args[0].elts)
            if len(s) >= 64:
                out.append((n.lineno, s))
    for n in adds:                                        # the whole chains only ("a" + "b" + "c", not each "a" + "b")
        if id(n) not in inner:
            s = _fold(n)
            if s and len(s) >= 64:
                out.append((n.lineno, s))
    return out


def _json_strings(t):
    try:
        j = json.loads(t)
    except ValueError:
        return []
    out, todo = [], [j]
    while todo:
        x = todo.pop()
        if isinstance(x, str):
            if len(x) >= 64:
                out.append(x)
        elif isinstance(x, dict):
            todo += list(x.keys()) + list(x.values())
        elif isinstance(x, list):
            todo += x
    return out


def _payloads(rel, data):
    """the pictures / clips inside one packaged text file: [{"file", "line", "how", "ext", "data", "kb"}] - each once (by its bytes);
    an icon under PAYLOAD_MIN bytes, an SVG (vector - its own pictures are looked for in it), a font: not listed"""
    if not rel.lower().endswith(TEXT_PAYLOAD_EXT):
        return []
    t = data.decode("utf-8", "replace")
    found = _scan_text(t)
    if rel.lower().endswith(".py"):
        for ln, s in _py_strings(t):
            if len(s) < PAYLOAD_MIN:                          # (no room for a payload worth checking: an icon at most)
                continue
            if isinstance(s, bytes):
                if _sniff(s, strong=True) not in (None, "font", "svg"):
                    found.append((ln, "a bytes string", "", s))
            else:
                found += _scan_text(s, ln)
    if rel.lower().endswith(".json"):
        for s in _json_strings(t):
            if len(s) >= PAYLOAD_MIN:
                found += _scan_text(s, None, "", 0, False)
    out, seen = [], set()
    for ln, how, mime, b in found:
        kind = _sniff(b)
        sub = mime.split("/", 1)[1].split("+")[0] if "/" in mime else ""
        media = mime.startswith(("image/", "video/")) and not mime.startswith("image/svg")
        ext = kind if kind and kind.startswith(".") else (_MIME_EXT.get(sub, ".bin") if media else None)
        if not ext or kind in ("svg", "font") or len(b) < PAYLOAD_MIN:
            continue
        h = hashlib.sha256(b).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        out.append({"file": rel, "line": ln, "how": how, "ext": ext, "data": b, "kb": round(len(b) / 1024)})
    # a piece of a payload that was also found whole (the first of "a" + "b" constants, base64 broken by an escape) is not one
    return [p for p in out if not any(len(q["data"]) > len(p["data"]) and q["data"].startswith(p["data"]) for q in out)]


def _where(pl):
    return f"{pl['how']} of {pl['kb']} KB" + (f", line {pl['line']}" if pl.get("line") else "")


def _encoded_in(s, n=400):
    """the scan's "long encoded-looking string": s holds a data: URI with n+ characters of payload or a run of n+ base64
    characters (a data: URI's ':;,' hid it from the old whole-string test, 2026-11-12 review)"""
    return any(len(re.match(r"[^\s\"'()<>]*", s[m.end():m.end() + n + 1]).group(0)) >= n for m in DATA_URI.finditer(s)) or \
        bool(re.search(r"[A-Za-z0-9+/]{%d,}" % n, s))


def _studied_indexes(sid, d, vids, n, quiet=False):
    """(refmatch, [an index of every studied video]) - FAIL CLOSED (2026-11-12 review): a studied video that cannot be read, or only in
    part, or no FFmpeg / no frame check at all, stops the export with what to do (a check against part of what was studied is no
    check: files cut from the unread part shipped). quiet = no export lines (a slot's check says its own)"""
    try:
        from studio import refmatch as R
    except Exception as e:  # noqa: BLE001 - numpy / OpenCV missing or broken
        raise SystemExit(f"{sid}: the frame check cannot run on this PC ({type(e).__name__}: {str(e)[:120]}) - a style is only shared "
                         f"once its preview, pictures and clips are checked against the video(s) you studied. Run python -m "
                         f"studio.preflight (it says what is missing), then export again")
    cache = os.path.join(d, FRAME_INDEX)
    if not quiet:
        _check_eta(sid, vids, cache, R, n, d)
    idx, bad, part = [], [], []
    for p in vids:
        ix, why, _ = R.cached_index_why(p, cache, base=d)
        if ix is None:
            bad.append((_rel(p, d), why or "it could not be read"))
        elif not ix.get("complete"):
            part.append((_rel(p, d), str(ix.get("problem") or ""), float(ix.get("coverage") or 0)))
        else:
            idx.append(ix)
    noff = next((w for _, w in bad if "not found" in w and ("ffprobe" in w or "ffmpeg" in w)), None)
    if noff:
        raise SystemExit(f"{sid}: the frame check cannot read the video(s) you studied - FFmpeg ({noff.split()[0]}) was not found on this "
                         f"PC. A style is only shared once its preview, pictures and clips are checked against them, so the export "
                         f"stops: run python -m studio.preflight (it says how to get FFmpeg), then export again")
    if bad or part:
        lines = [f"{r} could not be read ({w[:140]})" for r, w in bad] + \
                [f"{r} could be read only in part ({c:.0%}: {w[:140]})" for r, w, c in part]
        raise SystemExit(f"{sid}: the frame check could not read every video you studied: " + "; ".join(lines[:4])
                         + (" ..." if len(lines) > 4 else "") + ". A style is only shared once its preview, pictures and clips are "
                         f"checked against every video it was studied from, so the export stops. Download it again (a channel's "
                         f"window: delete the broken file, then python -m studio.reapchannel fetch {sid} fetches it again; an uploaded "
                         f"video: put a good copy back in user_styles/{sid}/ref/), or delete it if the style no longer needs it, then "
                         f"export again (python -m studio.preflight checks FFmpeg)")
    R.prune_cache(cache, vids, base=d)                 # (entries of a deleted window, of a style moved before keys were relative)
    return R, idx


NOT_PATH_CALLS = {"get", "pop", "setdefault", "format", "replace", "startswith", "endswith", "split", "strip", "count", "index", "find",
                  "append", "add", "remove", "discard", "print"}    # a "ref" argument there is a key / a word, not a folder


def _demo_reads_ref(src):
    """theme.py's code opens the studied video or Rona Studio's study itself: a path into ref/ / refs/ / research/, or a join with one
    of those folders (its docstrings and comments do not count)"""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    docs = {id(b[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
            for b in [n.body] if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and REF_PATH.search(n.value.strip()):
            return True
        if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) not in NOT_PATH_CALLS and any(
                isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.strip("/\\").lower() in ("ref", "refs", "research")
                for a in n.args):                          # os.path.join / U.path / Path(...) with a "ref" / "refs" / "research" part
            return True
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and isinstance(n.right, ast.Constant) and \
                str(n.right.value).strip("/\\").lower() in ("ref", "refs", "research"):            # pathlib: HERE / "refs"
            return True
    return False


def _check_payloads(sid, payloads, R, idx, keep):
    """checks each picture inside a text file like a package file; one that shows the studied video, or that cannot be read, stops
    the export (a part of a text file cannot be left out) - unless the member keeps that file (keep=<file>: for Rona's hand check).
    Returns ([text files kept], {kept file: why unreadable} for the ones kept although a picture in it could not be read)"""
    shows, cant = [], []
    tmp = tempfile.mkdtemp(prefix="ybaddon_payload_")
    try:
        for i, pl in enumerate(payloads):
            f = os.path.join(tmp, f"p{i}{pl['ext']}")
            with open(f, "wb") as fh:
                fh.write(pl["data"])
            r = R.match(f, idx)
            if r["why"] == "hit":
                shows.append(pl)
            elif r["why"] == "unreadable":
                cant.append((pl, r["detail"].replace("unreadable: ", "", 1)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    kept, kept_unread = [], {}
    for pl in shows:
        if pl["file"] in keep and pl["file"] not in kept:
            kept.append(pl["file"])
    for pl, w in cant:
        if pl["file"] in keep:
            if pl["file"] not in kept:
                kept.append(pl["file"])
            if not any(x["file"] == pl["file"] for x in shows):
                kept_unread[pl["file"]] = f"unreadable: a picture inside it ({_where(pl)}): {w}"
    shows = [pl for pl in shows if pl["file"] not in keep]
    cant = [(pl, w) for pl, w in cant if pl["file"] not in keep]
    if shows or cant:
        fs = sorted({pl["file"] for pl in shows} | {pl["file"] for pl, _ in cant})
        parts = [f"{pl['file']} holds a picture that shows the video you studied ({_where(pl)})" for pl in shows[:3]] + \
                [f"{pl['file']} holds a picture the frame check could not read ({_where(pl)}: {w[:100]}), so it could not be checked"
                 for pl, w in cant[:3]]
        raise SystemExit(f"{sid}: " + "; ".join(parts) + ". A picture inside a text file cannot be left out on its own, so the export "
                         f"stops. Take it out of {', '.join(fs[:3])} - a picture you may share (your own, public domain, CC0, or CC BY "
                         f"credited in CREDITS.md) can go in the style as a normal file (assets/...) and be used from there -, then "
                         f"export again. Not from that video at all? Export with keep={','.join(fs)} - Rona checks it by hand")
    return kept, kept_unread


def _preview_check(sid, d, req, files, keep=(), slots=None):
    """keeps the studied creator's footage out of a shared style (files = the package, changed in place). Every picture / clip of the
    package - preview.mp4 and poster.jpg included -, every picture inside its text files (data: URIs, base64 - _payloads) and every
    demo clip (demo_src/, demo_pack/) is compared frame by frame with the studied videos on this PC (studio/refmatch.py; their
    indexes are kept in research/.frame_index, so only a new or changed video is read again); the preview + poster go when they were
    made on them: a Head Cast preview on the reference (request.json "preview_src": "reference" - always), a demo() that opens ref/ /
    refs/ / research/ itself, demo clips or package files cut from them, or the preview / poster itself showing them; any other package
    file that shows them goes too. A file the check cannot read is never taken as clean: it goes the same way, as "could not be
    checked" (a demo clip that cannot be read takes the preview with it). It STOPS the export (SystemExit, with what to do) when a
    studied video cannot be read or only in part, when FFmpeg / the frame check cannot run, when a picture inside a text file shows
    them or cannot be read, and when the preview is older than the demo clips it is checked against (render it again). keep =
    package paths (or "preview") the member says do NOT come from the studied video: they stay, listed for Rona's hand check.
    Returns (the manifest's "preview_check", [files left out], the "not checked" note or None, [files kept on the member's word],
    {package file: why the check could not read it} for the ones it could not read, [the frame check's own reasons for the
    preview, one by one - never the slot reason]: the export's advice and the manifest's "preview_why" read these, never
    preview_check split at "; " - 2026-11-15 review 3: a slot reason's own "; " was read as a studied-video reason). slots = why
    the preview stays home for the member's slot files (the export took it out of files already): its demo clips are still
    checked, so the export says BOTH reasons at once - the next preview is made right the first time (2026-11-15 review 2: the
    studied-video reason only showed after a --no-slots render, and its advice drew the slot files again)"""
    keep = set(keep or ())
    has = any(k in files for k in PREVIEW_NAMES)
    sure = req.get("preview_src") == "reference"
    why = ["it was made on the video you studied"] if sure else []
    if not sure and _demo_reads_ref(files.get("theme.py", b"").decode("utf-8", "replace")):
        why.append("its demo opens the video you studied itself (theme.py reads ref/, refs/ or research/)")
    demo = _demo_files(d)
    look_demo = (has or bool(slots)) and not sure and bool(demo)
    old_pv = ([k for k in PREVIEW_NAMES if _on_disk(d, k)]   # (the slot branch: the render itself is checked too - said, never shipped -
              if slots and not sure and not _stale(d, demo) else [])   # unless it is older than its demo clips: then they say it)
    if has and not sure and req.get("preview_src") != "own":
        old = _stale(d, demo)
        if old:
            raise SystemExit(f"{sid}: preview.mp4 / poster.jpg {'is' if sum(k in files for k in PREVIEW_NAMES) == 1 else 'are'} older "
                             f"than the demo clips {'it is' if sum(k in files for k in PREVIEW_NAMES) == 1 else 'they are'} checked "
                             f"against ({old}) - the check would compare clips the preview was not made from. Render the preview again "
                             f"(python -m app.reaper preview {sid}{' --no-slots' if _own_slot_files(d) else ''}), then export again")
    media = [k for k in files if k.lower().endswith(MEDIA_EXT) and not (sure and k in PREVIEW_NAMES)]
    # by CONTENT too (2026-11-13 review: a creator frame / clip named .txt / .json / .css / .md, an MP4 named .mp3, a font holding a
    # JPEG, an mp3 with the frame as its cover all shipped): a text file that is not UTF-8 text never ships (the scan blocks it); a
    # sound / font file that holds a picture / clip has it checked (_inside: the whole file, ffprobe's streams, one cut out of it)
    notext = {k: w for k in sorted(files) if k.lower().endswith(TEXT_ONLY_EXT) for w in (_not_text(files[k]),) if w}
    if "theme.py" in notext:
        raise SystemExit(f"{sid}: theme.py is not plain text ({notext['theme.py']}) - save it as UTF-8 text, then export again")
    inside = {k: c for k in sorted(files) if k.lower().endswith(SOUND_FONT_EXT) and k not in media
              for c in (_inside(os.path.join(d, k), files[k]),) if c}
    payloads = [pl for k in sorted(files) for pl in _payloads(k, files[k])]
    if len(payloads) > PAYLOAD_MAX_N:
        raise SystemExit(f"{sid}: its text files hold {len(payloads)} encoded pictures / clips (data: URIs, base64) - at most "
                         f"{PAYLOAD_MAX_N} are checked. Put them in the style as normal files (assets/...), then export again")
    note, left, kept, idx, unread, flagged = None, [], [], [], {}, []
    R = None
    if look_demo or media or payloads or notext or inside or old_pv:
        vids = _ref_videos(d, req)
        if not vids:                                      # (the slot branch's demo clips / render alone: nothing that ships went unchecked)
            note = ("not checked: the video you studied is not on this PC any more" if has or media or payloads or notext or inside
                    else None)
        else:
            R, idx = _studied_indexes(sid, d, vids, len(media) + len(payloads) + len(notext) + len(inside)
                                      + (len(demo) if look_demo else 0) + len(old_pv))
    for k, w in notext.items():                           # (never ships - checked first only to say whether it shows the studied video)
        r = _check_inside(R, idx, os.path.join(d, k), _inside(os.path.join(d, k), files[k])) if idx else ("clean", "")
        if r[0] != "hit":
            unread[k] = (f"unreadable: it is named {os.path.splitext(k)[1].lower()} but is not text ({w}) - a text file that is not "
                         f"text never ships: save a picture / clip under its own type (.jpg, .png, .mp4 ...) and it is checked like one")
        left.append(k)
        files.pop(k, None)
    for k, c in inside.items():
        r = _check_inside(R, idx, os.path.join(d, k), c) if idx else (
            "unreadable", f"unreadable: {c[0][0]} - the video you studied is not on this PC to compare it with")
        if r[0] == "clean":
            continue
        if r[0] == "unreadable":
            unread[k] = r[1]
        if k in keep:
            kept.append(k)
        else:
            left.append(k)
            files.pop(k, None)
    if idx:
        if look_demo:
            hit, bad = [], []
            for f in demo:
                r = R.match(f, idx)
                if r["why"] == "hit":
                    hit.append(_rel(f, d))
                elif r["why"] == "unreadable":
                    bad.append(_rel(f, d))
                    print(f"[export] {sid}: the demo clip {_rel(f, d)} could not be read by the frame check "
                          f"({r['detail'].replace('unreadable: ', '', 1)[:140]})", flush=True)
            if hit:
                why.append("it shows clips of the video you studied (" + ", ".join(hit[:4]) + (" ..." if len(hit) > 4 else "") + ")")
            why += [f"the demo clip {b} {UNCHECKED}" for b in bad]       # (the preview cannot be checked against it: it goes too)
        for k in media:
            r = R.match((_on_disk(d, k) or os.path.join(d, k)) if k in PREVIEW_NAMES else os.path.join(d, k), idx)
            if r["why"] == "unreadable":
                unread[k] = r["detail"]
            elif r["why"] != "hit":                       # "clean" / "flat"
                continue
            if k in PREVIEW_NAMES:
                why.append(f"{k} {UNCHECKED}" if k in unread else f"{k} itself shows the video you studied")
                flagged.append(k)
            elif k in keep:
                kept.append(k)
            else:
                left.append(k); files.pop(k, None)
        for k in old_pv:                                  # (the slot branch's render: its reasons said with the slot one)
            r = R.match(_on_disk(d, k), idx)
            if r["why"] in ("hit", "unreadable"):
                why.append(f"{k} {UNCHECKED}" if r["why"] == "unreadable" else f"{k} itself shows the video you studied")
        if payloads:
            kt, ku = _check_payloads(sid, payloads, R, idx, keep)
            kept += kt
            unread.update(ku)
        shown = [k for k in left if k not in unread]       # (a file that could not be read proves nothing about the preview)
        if shown and (has or slots):
            why.append("it uses pictures / clips of the video you studied (" + ", ".join(shown[:4]) + (" ..." if len(shown) > 4 else "")
                       + ")")
    if slots:                                             # (never ships: the slot reason first, then what the frame check found)
        return "left out: " + "; ".join([slots] + why), left, note, kept, unread, why
    if not has:
        return "no preview", left, note, kept, unread, why
    if why and not sure and "preview" in keep:
        kept += [k for k in flagged if k in files]         # (only the ones the check flagged themselves: the poster kept along with
        #                                                    a flagged preview was never "found in the studied video")
        return "kept by the member although " + "; ".join(why) + " - Rona checks it by hand", left, note, kept, unread, why
    if why:
        for k in PREVIEW_NAMES:
            files.pop(k, None)
        return "left out: " + "; ".join(why), left, note, kept, unread, why
    if note:
        return note, left, note, kept, unread, why
    if req.get("preview_src") == "own":
        return "kept: your own recording", left, note, kept, unread, why
    return ("kept: the preview itself does not show the video you studied" if kept else
            "kept: neither the preview nor any of its clips comes from the video you studied"), left, note, kept, unread, why


def export_format(cid, version="1.0"):
    from studio import scripter as SC
    p = SC.D("catalogs", cid, "catalog.json")
    if not os.path.exists(p):
        raise SystemExit(f"no script format {cid}")
    c = json.load(open(p, encoding="utf-8"))
    c.pop("source", None)                                   # the competitor's video link stays private
    files = {"catalog.json": json.dumps(c, indent=1, ensure_ascii=False).encode()}
    md = SC.D("catalogs", cid, "catalog.md")
    if os.path.exists(md):
        files["catalog.md"] = open(md, "rb").read()
    aid = "fmt_" + re.sub(r"[^a-z0-9]+", "_", (c.get("name") or cid).lower()).strip("_")[:30]
    return _pack({"id": aid, "name": c.get("name"), "kind": "format", "version": version, "author": _author(),
                  "description": _clean_desc(c.get("promise", "")), "niche": _clean_desc(c.get("niche", ""), 120)}, files)


PRESET_KEYS = ("theme", "burns", "burn_style", "cuts_only", "wipes", "glitch", "icons", "money_rain", "captions", "word_captions",
               "photo_every", "whip_every", "dip_every", "credit_tags", "backdrops", "any_license", "shot_len")


def export_preset(name, style, niche="", notes="", project=None, version="1.0"):
    from studio import styles as S
    if not S.get(style):
        raise SystemExit(f"unknown style {style}")
    plan = {}
    if project:
        pj = json.load(open(os.path.join(ROOT, "projects", project, "plan.json"), encoding="utf-8"))
        plan = {k: pj[k] for k in PRESET_KEYS if k in pj}
    aid = "pre_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:30]
    preset = {"name": name, "style": style, "niche": niche, "plan": plan, "planner_notes": notes}
    return _pack({"id": aid, "name": name, "kind": "preset", "version": version, "author": _author(), "description": _clean_desc(notes),
                  "niche": _clean_desc(niche, 120)}, {"preset.json": json.dumps(preset, indent=1, ensure_ascii=False).encode()})


# ------------------------------------------------------------------ safety scan
def _py_issues(src, name):
    block, warn = [], []
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError) as e:                # (Python 3.11: NUL bytes in the source raise ValueError, not SyntaxError)
        return [f"{name}: does not parse ({e})"], []
    demo = set()                                          # demo() may clear its own preview folder (shutil.rmtree / makedirs)
    for f in ast.walk(tree):
        if isinstance(f, ast.FunctionDef) and f.name == "demo":
            demo |= {x.lineno for x in ast.walk(f) if hasattr(x, "lineno")}
    for n in ast.walk(tree):
        if getattr(n, "lineno", None) in demo and (
                (isinstance(n, ast.Import) and [a.name for a in n.names] == ["shutil"]) or
                (isinstance(n, ast.Name) and n.id == "shutil") or
                (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "rmtree")):
            continue
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]
            for m in mods:
                if m.split(".")[0] in BLOCK_NAMES or (m not in SAFE_IMPORTS and m.split(".")[0] not in {"studio", "PIL"}):
                    block.append(f"{name}:{n.lineno} imports '{m}' (not allowed in add-ons)")
        elif isinstance(n, ast.Call):
            f = n.func
            fn = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if fn in BLOCK_CALLS:
                block.append(f"{name}:{n.lineno} calls '{fn}()'")
            if fn == "open" and len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and any(c in str(n.args[1].value) for c in "wax+"):
                warn.append(f"{name}:{n.lineno} writes a file - check where")
        elif isinstance(n, ast.Name) and n.id in BLOCK_NAMES:
            block.append(f"{name}:{n.lineno} uses '{n.id}'")
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__") and n.attr not in ("__name__", "__file__", "__init__", "__missing__", "__doc__"):
            block.append(f"{name}:{n.lineno} touches '{n.attr}'")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) > 400 and (
                re.fullmatch(r"[A-Za-z0-9+/=\s]+", n.value) or _encoded_in(n.value)):
            warn.append(f"{name}:{n.lineno} long encoded-looking string" + (" (a data: URI)" if DATA_URI.search(n.value) else ""))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.search(r"https?://(?!fonts\.googleapis|cdn\.jsdelivr)", n.value):
            warn.append(f"{name}:{n.lineno} contains a web address: {n.value[:80]}")
    return block, warn


def antivirus(path):
    """Windows Defender (MpCmdRun) or ClamAV when present. Returns (ran, clean, detail)."""
    cands = [os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Windows Defender", "MpCmdRun.exe")]
    pd = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "Microsoft", "Windows Defender", "Platform")
    if os.path.isdir(pd):
        cands += [os.path.join(pd, v, "MpCmdRun.exe") for v in sorted(os.listdir(pd), reverse=True)]
    for exe in cands:
        if os.path.exists(exe):
            r = subprocess.run([exe, "-Scan", "-ScanType", "3", "-File", os.path.abspath(path)], capture_output=True, text=True, timeout=600)
            out = (r.stdout + r.stderr)
            low = out.lower()
            if "failed with hr" in low or "disabled" in low:     # Defender switched off (another antivirus) or not allowed here
                break
            if re.search(r"found \d+ threats?|threat\s*:", low) and "found no threats" not in low:
                return True, False, "Windows Defender found a threat: " + out.strip()[-300:]
            if r.returncode == 0:
                return True, True, "Windows Defender: no threats"
            break
    if shutil.which("clamscan"):
        r = subprocess.run(["clamscan", "-r", "--no-summary", os.path.abspath(path)], capture_output=True, text=True, timeout=600)
        return True, r.returncode == 0, "ClamAV: " + ("clean" if r.returncode == 0 else r.stdout[-300:])
    return False, True, "no usable antivirus on this computer (Defender off or missing) - static checks only"


SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_ ./-]{0,200}")   # a path inside a package: letters, digits, _ - . / and spaces


def _unsafe_name(i):
    """'' or the 'unsafe path' block line for a package entry whose name could leave the scan's temp folder or trick it - the scan
    then unpacks nothing (2026-11-22, security report 1, H-02: it wrote '../x' outside that folder and 'C:/...' at that very
    path, then blocked). zipfile cuts a name at its first NUL and, on Windows, turns \\ into /: the raw name counts too"""
    n, raw = i.filename, i.orig_filename
    if "\x00" in raw or "\x00" in n:
        return f"unsafe path in package: {raw!r} (a NUL in its name)"
    if n.startswith(("/", "\\")) or ".." in n.replace("\\", "/").split("/") or ":" in n:
        return f"unsafe path in package: {n}"
    if "\\" in raw or "\\" in n:
        return f"unsafe path in package: {raw} (a backslash in its name)"
    if not raw.isprintable():                             # (a line break / a right-to-left mark: it would fake the report's lines)
        return f"unsafe path in package: {raw!r} (an invisible / control character in its name)"
    return ""


def _odd_name(n):
    """'' or the block line for any other name outside SAFE_NAME (a comma, a bracket, an accent, a leading dot / space / hyphen,
    over 200 characters): that file is never unpacked, the rest of the scan goes on (a hidden file's own reason comes below)"""
    if SAFE_NAME.fullmatch(n):
        return ""
    return (f"file name not allowed in package: {n} (letters, digits, spaces and _ - . / only - " +
            ("a hidden file / folder never ships: update the tool (git pull) and export again)" if n.startswith(".") else
             "rename that file, and where theme.py names it, then export again)"))


def _stays_in(root, path):
    """True when path - its links, '..' and drive letter resolved - is inside the folder root (never root itself)"""
    r, p = os.path.realpath(root), os.path.realpath(path)
    try:
        return p != r and os.path.commonpath([r, p]) == r
    except ValueError:                                    # (Windows: another drive, or a relative path against an absolute one)
        return False


def scan(pkg):
    """unpacks into a temp folder and checks everything; returns the report dict (ok = nothing blocking). A package with an unsafe
    name (_unsafe_name: '../', a drive letter, a NUL ...) or a link is blocked before anything is unpacked (2026-11-22, H-02); a
    name of other characters (_odd_name) blocks and that file is never unpacked"""
    rep = {"file": os.path.basename(pkg), "block": [], "warn": [], "manifest": None}
    tmp = tempfile.mkdtemp(prefix="ybaddon_")
    try:
        with zipfile.ZipFile(pkg) as z:
            names = z.namelist()
            total = sum(i.file_size for i in z.infolist())
            if total > MAX_TOTAL:
                rep["block"].append(f"package too big ({total / 1e6:.0f} MB > {MAX_TOTAL / 1e6:.0f} MB)")
            unsafe, odd = False, set()
            for i in z.infolist():
                bad = _unsafe_name(i) or _odd_name(i.filename)
                if bad:
                    rep["block"].append(bad)
                    unsafe = unsafe or bad.startswith("unsafe path")
                    odd.add(i.filename)
                if (i.external_attr >> 16) & 0o170000 == 0o120000:
                    rep["block"].append(f"symlink in package: {i.filename}"); unsafe = True
            if unsafe:                                    # nothing is written: the finally below removes the empty temp folder
                rep["antivirus"] = "not run: the package was never unpacked (an unsafe path or a link in it)"
                return rep
            if "manifest.json" not in names:
                rep["block"].append("no manifest.json"); return rep
            man = json.loads(z.read("manifest.json")); rep["manifest"] = man
            if man.get("kind") not in ("style", "format", "preset", "guide"):
                rep["block"].append(f"unknown kind {man.get('kind')}")
            if not re.fullmatch(r"[a-z0-9_]{2,40}", man.get("id", "")):
                rep["block"].append(f"bad id {man.get('id')!r}")
            for a, b2 in _case_clash([n for n in names if not n.endswith("/")]):
                rep["block"].append(f"{a} and {b2} differ only in upper / lower case - on Windows and macOS one would overwrite the "
                                    f"other when installed")
            encoded = []
            for n in names:
                if n.endswith("/") or n == "manifest.json":
                    continue
                b = z.read(n); ext = os.path.splitext(n)[1].lower()
                if ext not in ALLOWED_EXT:
                    rep["block"].append(f"file type not allowed: {n}"); continue
                if len(b) > MAX_FILE:
                    rep["block"].append(f"file too big: {n}")
                if man.get("files", {}).get(n) != _sha(b):
                    rep["block"].append(f"checksum mismatch / unlisted file: {n}")
                if ext in MAGIC and not any(b[o:o + len(m)] == m for o, m in MAGIC[ext]):
                    rep["block"].append(f"{n} is not really a {ext} file")
                elif ext in MAGIC_AT and (b[MAGIC_AT[ext][0]:MAGIC_AT[ext][0] + 4] != MAGIC_AT[ext][1] or
                                          b[MAGIC_AT[ext][2]:MAGIC_AT[ext][2] + 4] != MAGIC_AT[ext][3]):
                    rep["block"].append(f"{n} is not really a {ext} file ({b[8:12]!r} at byte 8)")
                elif ext in FONT_EXT and _font_problem(b, ext):
                    rep["block"].append(f"{n} is not one whole {ext} font ({_font_problem(b, ext)}) - a picture after a font's data is "
                                        f"no font: export again with the font as it was downloaded")
                # what a file IS, not its name (2026-11-13 review: a creator frame / clip as .txt / .json / .css / .md, inside a font
                # or an mp3's cover): text must be text, a sound / font file must hold no picture / clip - the export leaves such a
                # file out (or ships it on the member's keep=, listed in member_kept for Rona's hand check)
                if ext in TEXT_ONLY_EXT and _not_text(b):
                    rep["block"].append(f"{n} is not text ({_not_text(b)}) - a text file that is not text never ships: export again "
                                        f"(the export leaves it out)")
                    continue
                if ext in SOUND_FONT_EXT:
                    hold = ("holds a cover picture" if ext == ".mp3" and _id3_picture(b) else
                            f"holds a picture / clip (byte {_embedded(b)[0][0]})" if _embedded(b) else "")
                    if hold:
                        mk = man.get("member_kept")
                        kept_n = isinstance(mk, list) and n in {str(x) for x in mk}
                        (rep["warn"] if kept_n else rep["block"]).append(
                            f"{n} {hold}" + (" - the member kept it (keep=): Rona checks it by hand" if kept_n else
                                             " - export again (the export checks it and leaves it out when it cannot be shared)"))
                if ext == ".py":
                    bl, wn = _py_issues(b.decode("utf-8", "replace"), n); rep["block"] += bl; rep["warn"] += wn
                if ext in (".svg", ".css", ".md", ".json", ".txt"):
                    t = b.decode("utf-8", "replace").lower()
                    if "<script" in t or "javascript:" in t or re.search(r"\son\w+\s*=", t if ext == ".svg" else ""):
                        rep["block"].append(f"{n} contains script code")
                    if ext == ".css" and "@import" in t:
                        rep["warn"].append(f"{n} imports remote CSS")
                    if ext in (".css", ".svg"):
                        pic = next((m.group(1) for m in REMOTE_PIC.finditer(t) if not STUDIED_HOSTS.search(m.group(1))), None)
                        if pic:
                            rep["warn"].append(f"{n} loads a picture from the web at render time ({pic[:70]}) - Rona checks what it shows")
                if ext in TEXT_PAYLOAD_EXT:
                    encoded += _payloads(n, b)
                dst = os.path.join(tmp, n)                # (its real name: the antivirus pass below names the file it flags)
                if n in odd:                              # (blocked above: never unpacked)
                    continue
                if not _stays_in(tmp, dst):               # (after the name rules above: never a byte outside the temp folder)
                    rep["block"].append(f"unsafe path in package: {n} (it would be written outside the scan's temp folder)")
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, "wb") as fh:
                    fh.write(b)
            for pl in encoded[:6]:                           # (the export compared each with the studied video - Rona looks too)
                rep["warn"].append(f"{pl['file']} holds an encoded picture / clip ({_where(pl)}) - the export compared it with the "
                                   f"video the style was studied from; Rona looks at it")
            if len(encoded) > 6:
                rep["warn"].append(f"... and {len(encoded) - 6} more encoded pictures / clips inside its text files")
            for p in man.get("files", {}):
                if p not in names:
                    rep["block"].append(f"listed file missing: {p}")
            if man.get("kind") == "guide" and any(os.path.splitext(n)[1].lower() not in (".md", ".json", ".png", ".jpg", ".jpeg", ".webp", ".txt")
                                                   for n in names if not n.endswith("/")):
                rep["block"].append("guides may only contain text (.md/.json/.txt) and screenshots - no code")
            # the key rules on EVERY text file of EVERY kind (2026-11-12, bug mwdh701b: a style's planner notes / research md or a
            # preset json can hold a pasted .env line - and GEMINI_API_KEY_2= slipped past the old name rule, the _2 before the =)
            # + this PC's OWN secrets by value: its Gemini keys (studio.gemkeys) and its proxies' passwords (studio.netproxy)
            for n in names:
                if n.endswith("/") or not n.lower().endswith(KEY_SCAN_EXT):
                    continue
                t = z.read(n).decode("utf-8", "replace")
                if re.search(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                             r"RONA-TEAM-1-[A-Za-z0-9_-]{20,}|"     # a Team mode join code (it opens the member's team)
                             # 2026-11-15: AI Studio's new Gemini keys - "AQ." + letters, digits and dots, upper case as Google
                             # writes it (also after GEMINI_API_KEY_7=: the name rule below stops at the first dot). Never inside a
                             # word (FAQ.xxx passes), but right after an escape it is a key (2026-11-15 review): the letter or digit
                             # before its "A" then belongs to a .json's / a .py string's \n \t \r \u00a0 \x0a or a link's %3D
                             r"(?-i:(?:(?<![A-Za-z0-9])|(?<=\\[abfnrtv0])|(?<=\\x[0-9A-Fa-f]{2})|(?<=\\u[0-9A-Fa-f]{4})|"
                             r"(?<=\\U[0-9A-Fa-f]{8})|(?<=%[0-9A-Fa-f]{2}))AQ\.)[A-Za-z0-9._-]{20,}|"
                             r"[A-Za-z0-9_]*(?:api[_-]?key|token|secret|password)[A-Za-z0-9_]*\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,})", t, re.I):
                    rep["block"].append(f"{n} looks like it contains a real API key / token / password - remove it (members add their own)")
                own = _own_secret(t)
                if own:
                    rep["block"].append(f"{n} contains {own} - remove it")
            # links into a video site / its picture servers (2026-11-13 review: CSS / SVG / JSON pointing at i.ytimg.com/vi/<id>/...
            # put the studied video's thumbnail in members' renders and named the video; theme.py's got only "a web address")
            # - a style's files only block (a guide's how-to may link the video it explains: it warns, as the card's link does; the
            # manifest is the card, checked below)
            texts = {n: z.read(n) for n in names if not n.endswith("/") and n.lower().endswith(KEY_SCAN_EXT) and n != "manifest.json"}
            for p_, i_, u_, blocks in _hotlinks(texts)[:8]:
                blocks = blocks and man.get("kind") == "style"
                (rep["block"] if blocks else rep["warn"]).append(
                    f"{p_} line {i_} links a video site / its thumbnails ({u_[:80]}) - " +
                    ("an installed style would fetch that picture (the studied creator's) and the link names the video: take it out"
                     if blocks else "a credited clip's source or a guide's video: Rona checks it is never the video a style was "
                                    "studied from"))
            if man.get("kind") == "style":
                _style_checks(man, [n for n in names if not n.endswith("/")], rep)
            card = {k: str(man.get(k) or "") for k in CARD_MAX}
            if any(len(card[k]) > CARD_MAX[k] for k in CARD_MAX):
                rep["block"].append("the market card's text is too long (at most " + ", ".join(f"{v} characters for its {k}"
                                                                                                for k, v in CARD_MAX.items()) + ")")
            txt = " ".join(card[k][:CARD_MAX[k]] for k in CARD_MAX)
            bad = VIDEO_LINK.search(txt)
            if bad:
                (rep["warn"] if man.get("kind") == "guide" else rep["block"]).append(
                    f"the card's name, description or niche links a channel or a video, or names an @handle (\"{bad.group(0)[:60]}\") - "
                    f"describe it in your own words: the creator you studied stays private")
            elif _links(txt):
                rep["warn"].append(f"the card's text holds a web address (\"{_links(txt)[0][:60]}\") - every member sees it on the market card")
            if man.get("kind") == "style" and "theme.py" not in names:
                rep["block"].append("style add-on without theme.py")
        ran, clean, detail = antivirus(tmp)
        rep["antivirus"] = detail
        if ran and not clean:
            rep["block"].append("antivirus flagged the package: " + detail)
    except zipfile.BadZipFile:
        rep["block"].append("not a valid add-on file")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        rep["ok"] = not rep["block"]                      # (every way out: the early returns above too - _print_report reads it)
    return rep


PRIVATE_WHY = {"reel.mp4": "Rona Studio's full-size copy of preview.mp4", "channel.json": "the details of the channel you studied"}


def _style_checks(man, names, rep):
    """a style package: Rona Studio's private files / folders (any case, any depth: _private), music, the preview's names, and what
    the export's frame check found (manifest "preview_check", "media_check", the left-out and kept lists)"""
    for n in names:
        why = _private(n)
        if why:
            rep["block"].append(f"{n}: a style add-on never carries {why} - update the tool (git pull) and export again: it leaves it out")
        elif "/" not in n and n.lower() in PREVIEW_NAMES and n not in PREVIEW_NAMES:
            rep["block"].append(f"{n}: the preview / poster ships as {n.lower()} (lower case: the market reads that name) - update the "
                                f"tool (git pull) and export again")
        elif n.lower().endswith((".mp3", ".wav")):
            rep["warn"].append(f"{n}: music / sound inside a style - it can only ship when you made it or its licence allows sharing the "
                               f"file itself (YouTube Audio Library tracks do not); the sound-design step picks every video's music")
    has = any("/" not in n and n.lower() in PREVIEW_NAMES for n in names)
    media = [n for n in names if n.lower().endswith(MEDIA_EXT)]
    other = [n for n in media if not ("/" not in n and n.lower() in PREVIEW_NAMES)]
    pc = str(man.get("preview_check") or "")
    nc = ("not checked", "not fully checked")
    lst = lambda v: [str(x) for x in v] if isinstance(v, list) else [str(v)] if v else []   # noqa: E731 - a hand-made manifest
    mc = str(man.get("media_check") or "")
    if not pc and has:
        rep["warn"].append("exported with an older version of the tool - update (git pull) and export again: it checks the preview "
                           "for clips of the video you studied and leaves out the private files")
    elif pc.startswith("left out"):
        sid = str(man.get("id"))
        why = man.get("preview_why")                   # the export's reasons one by one (2026-11-15 review 3: never pc split at "; " -
        if isinstance(why, list):                      # a slot reason held one, its 2nd half read as a studied-video reason)
            why, slot = [str(x) for x in why], man.get("preview_slots") is True   # (slot: the member's own logos / photos / map)
        elif SLOT_WHY in pc:                           # an export of 2026-11-15 from before that list: its text cannot be split safely
            why, slot = None, True
        else:                                          # an export from before the slot reason: its reasons joined with "; "
            why, slot = [x for x in pc[len("left out: "):].split("; ") if x], False
        redo = f"python -m app.reaper preview {sid}" + (" --no-slots" if slot or man.get("own_slots") else "")   # (review 2: a plain
        if why is None:                                                                                        # preview drew them again)
            rep["warn"].append(f"preview.mp4 / poster.jpg {pc}. Exported with an older version of the tool - update (git pull) and "
                               f"export again: the export then gives the exact next step for the preview")
        elif slot and not why:
            rep["warn"].append(f"preview.mp4 / poster.jpg {pc}. To share a preview: {redo} (the style's typeset fallback where the "
                               f"member's files would be), then export again")
        elif _only_unchecked(why):
            how = (f"python -m app.reaper preview {sid} --raw <a clip of yourself talking>" if man.get("format") == "headcast" else redo)
            rep["warn"].append(f"preview.mp4 / poster.jpg {pc} - a file that cannot be checked never ships. "
                               + ("Cut that demo clip again or delete it, then make the preview again "
                                  if any(r.startswith("the demo clip ") for r in why) else "Make the preview again ")
                               + f"({how}), then export again")
        else:
            how = (f"run python -m app.reaper preview {sid} --raw <a clip of yourself talking>" if man.get("format") == "headcast" else
                   f"put clips you may share in demo_src/ under the same names (your own, public domain, CC0, or CC BY credited in "
                   f"CREDITS.md), run {redo}")
            rep["warn"].append(f"preview.mp4 / poster.jpg {pc} - that footage belongs to its creator, so it stays on your PC. To share a "
                               f"preview: {how}, then export again")
        if has:
            rep["block"].append("preview.mp4 / poster.jpg are in the package although the export left them out")
    elif pc.startswith(nc) and has:
        if mc == pc and other:                         # (one note for all of them: never hide the pictures and clips behind it)
            rep["warn"].append(f"the preview, pictures and clips were {pc} - Rona checks them by hand: " + ", ".join(media[:8])
                               + (" ..." if len(media) > 8 else ""))
        else:
            rep["warn"].append(f"the preview was {pc} - Rona checks it by hand")
    elif pc.startswith("kept by the member"):
        rep["warn"].append(f"the preview: {pc}")
    if mc.startswith(nc) and not (pc.startswith(nc) and has and mc == pc):
        rep["warn"].append(f"its pictures and clips were {mc} - Rona checks them by hand"
                           + (": " + ", ".join(other[:8]) + (" ..." if len(other) > 8 else "") if other else ""))
    if man.get("left_out"):
        rep["warn"].append("left out (they show the video you studied): " + ", ".join(lst(man["left_out"])[:6]))
    if man.get("left_out_unchecked"):
        rep["warn"].append("left out (the frame check could not read them, so they could not be checked - save them again as normal "
                           "pictures / clips, then export again): " + ", ".join(lst(man["left_out_unchecked"])[:6]))
    unchecked = lst(man.get("member_kept_unchecked"))
    found = [k for k in lst(man.get("member_kept")) if k not in unchecked]
    if found:
        rep["warn"].append("the member says these do NOT come from the video they studied, although the frame check found them in it - "
                           "Rona checks them by hand: " + ", ".join(found[:8]))
    if unchecked:
        rep["warn"].append("the member kept these although the frame check could not read them (not checked) - Rona checks them by "
                           "hand: " + ", ".join(unchecked[:8]))
    if man.get("name_note"):
        rep["warn"].append(f"{man['name_note']} - if that is the channel's own name, give the style a name of its own "
                           f"(export it with name=\"...\")")
    if has and not any(os.path.basename(n).lower() == "credits.md" for n in names):
        rep["warn"].append("no CREDITS.md: every member sees the preview - list where each clip and photo in it comes from and its "
                           "licence (only footage you may share: your own, public domain, CC0, CC BY)")


def _print_report(rep):
    m = rep.get("manifest") or {}
    print(f"{'PASS' if rep['ok'] else 'BLOCKED'}  {m.get('name')} ({m.get('kind')}, v{m.get('version')}) by {m.get('author')}")
    for b in rep["block"]:
        print("  BLOCK", b)
    for w in rep["warn"]:
        print("  warn ", w)
    print("  ", rep.get("antivirus", ""))


# ------------------------------------------------------------------ submit (member -> Rona)
def submit(pkg, note=""):
    rep = scan(pkg)
    _print_report(rep)
    if not rep["ok"]:
        raise SystemExit("fix the blocked items before submitting")
    m = rep["manifest"]
    b64 = os.path.join(tempfile.gettempdir(), os.path.basename(pkg) + ".b64.txt")
    import base64
    open(b64, "w").write(base64.b64encode(open(pkg, "rb").read()).decode())
    gist = subprocess.run(["gh", "gist", "create", "--desc", f"Rona add-on {m['id']} v{m['version']}", b64], capture_output=True, text=True)
    if gist.returncode != 0:
        raise SystemExit("could not upload (is `gh` logged in? run: gh auth login): " + gist.stderr[:200])
    url = gist.stdout.strip().splitlines()[-1]
    body = (f"**Add-on submission** - {m['name']} ({m['kind']}, v{m['version']}) by @{m['author']}\n\nNiche: {m.get('niche', '')}\n\n"
            f"{m.get('description', '')}\n\n{note}\n\nPackage (base64 .ybaddon, secret gist): {url}\n\nMember-side scan: PASS, "
            f"{len(rep['warn'])} warnings. {rep.get('antivirus', '')}\n\n```json\n{json.dumps({k: v for k, v in m.items() if k != 'files'}, indent=1)}\n```")
    iss = subprocess.run(["gh", "issue", "create", "-R", REPO, "--title", f"[add-on] {m['name']} v{m['version']}", "--body", body],
                         capture_output=True, text=True)
    if iss.returncode != 0:
        raise SystemExit("could not file the submission: " + iss.stderr[:200])
    print("submitted:", iss.stdout.strip(), "- Rona reviews it; once approved it appears in everyone's Add-ons market after an update")
    return iss.stdout.strip()


# ------------------------------------------------------------------ market (approved, shipped in library/addons)
def _enabled():
    try:
        return set(json.load(open(ENABLED)))
    except Exception:
        return set()


def market():
    out = []
    if os.path.isdir(MARKET):
        en = _enabled()
        for a in sorted(os.listdir(MARKET)):
            m = os.path.join(MARKET, a, "manifest.json")
            if os.path.exists(m):
                d = json.load(open(m, encoding="utf-8")); d["installed"] = a in en
                d["preview"] = f"/addons/{a}/preview.mp4" if os.path.exists(os.path.join(MARKET, a, "preview.mp4")) else None
                d["poster"] = f"/addons/{a}/poster.jpg" if os.path.exists(os.path.join(MARKET, a, "poster.jpg")) else None
                d.pop("files", None); out.append(d)
    return out


def set_installed(aid, on=True):
    if not os.path.isdir(os.path.join(MARKET, aid)):
        raise SystemExit(f"no approved add-on {aid}")
    en = _enabled(); (en.add if on else en.discard)(aid)
    json.dump(sorted(en), open(ENABLED, "w")); print(("installed " if on else "uninstalled ") + aid)


def installed_dirs(kind=None):
    """approved + installed add-on folders (used by the style loader / Script Reaper / presets)"""
    en = _enabled(); out = []
    for a in sorted(en):
        p = os.path.join(MARKET, a)
        m = os.path.join(p, "manifest.json")
        if os.path.exists(m) and (kind is None or json.load(open(m, encoding="utf-8")).get("kind") == kind):
            out.append(p)
    return out


def post_review(aid, stars, comment):
    m = json.load(open(os.path.join(MARKET, aid, "manifest.json"), encoding="utf-8"))
    n = m.get("review_issue")
    if not n:
        raise SystemExit("this add-on has no review thread yet")
    stars = max(1, min(5, int(stars)))
    r = subprocess.run(["gh", "issue", "comment", str(n), "-R", REPO, "--body", f"{'★' * stars}{'☆' * (5 - stars)}  {comment}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("could not post the review: " + r.stderr[:200])
    print("review posted")


def ratings(aid):
    """(average stars, count, latest comments) from the add-on's review thread"""
    m = json.load(open(os.path.join(MARKET, aid, "manifest.json"), encoding="utf-8"))
    if not m.get("review_issue"):
        return {"avg": None, "count": 0, "comments": []}
    r = subprocess.run(["gh", "api", f"repos/{REPO}/issues/{m['review_issue']}/comments?per_page=100"], capture_output=True, text=True, timeout=30)
    cs = json.loads(r.stdout or "[]") if r.returncode == 0 else []
    stars = [c["body"][:5].count("★") for c in cs if c.get("body", "").startswith(("★", "☆"))]
    return {"avg": round(sum(stars) / len(stars), 1) if stars else None, "count": len(stars),
            "comments": [{"user": c["user"]["login"], "body": c["body"][:300]} for c in cs[-5:]]}


def export_guide(name, file, config=None, images="", version="1.0", description=""):
    """a breakthrough write-up (how to connect an API, set up cloud GPU rendering...) - text + screenshots, never code or real keys"""
    files = {"guide.md": open(file, "rb").read()}
    if config:
        files["config.json"] = open(config, "rb").read()
    for im in [x for x in images.split(",") if x.strip()]:
        files["img/" + os.path.basename(im.strip())] = open(im.strip(), "rb").read()
    aid = "gde_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:30]
    return _pack({"id": aid, "name": name, "kind": "guide", "version": version, "author": _author(), "description": _short(description),
                  "niche": "tools / setup"}, files)       # (a guide's links - a service, an npm package - stay: its scan only warns)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    kv = lambda xs: dict(x.split("=", 1) for x in xs if "=" in x)
    if a[0] == "export":
        if a[1] == "style":
            export_style(a[2], **kv(a[3:]))
        elif a[1] == "format":
            export_format(a[2], **kv(a[3:]))
        elif a[1] == "preset":
            export_preset(a[2], **kv(a[3:]))
        elif a[1] == "guide":
            export_guide(a[2], **kv(a[3:]))
    elif a[0] == "scan":
        r = scan(a[1]); _print_report(r); sys.exit(0 if r["ok"] else 1)
    elif a[0] == "submit":
        submit(a[1], " ".join(a[2:]))
    elif a[0] == "market":
        for m in market():
            print(f"{m['id']:28s} {m['kind']:7s} {'INSTALLED' if m['installed'] else '-':9s} {m['name']} by {m.get('author')}")
    elif a[0] in ("install", "uninstall"):
        set_installed(a[1], a[0] == "install")
    elif a[0] == "review":
        post_review(a[1], a[2], " ".join(a[3:]))
    else:
        sys.exit(__doc__)
