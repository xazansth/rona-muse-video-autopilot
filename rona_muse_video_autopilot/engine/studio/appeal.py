# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""APPEAL MAKER (2026-11-30) - a member's channel lost monetisation, or its application was refused: YouTube asks for a written
appeal or a video that shows how the videos are made. The owner: "a workflow where Rona Studio shows the timeline and explains why it
is monetizable and how much work the edits are; the user records the voice-over or clones his voice."

IT IS HONEST, BY DESIGN. YouTube's creator-integrity rule says partners must not misrepresent themselves or use deceptive practices
(the sanction: removal from the programme or channel termination) and its Terms forbid misusing the appeals process. So this module
helps a member present their REAL process and their REAL project files as clearly as it can - and nothing else:
  - a SAY line of the appeal is a sentence this module writes from facts read in the member's projects - naming every project read,
    the weaker ones too. Everything the member says for themselves stays a [YOUR WORDS] item in their own words (saved word for
    word): what the files back of it is said, and no more. A value it cannot read is "not available" and is asked, never guessed;
  - it says plainly that the member works with an AI-assisted editor, then shows what the MEMBER does;
  - `check` compares each answer with the files: SUPPORTED / NOT SHOWN BY THE FILES / CONTRADICTED. A contradicted answer is never
    written into an outline or a video (check, outline and build stop with exit code 1; what was made before it is renamed
    out-of-date) and the check says what is true. The same words are never accepted under another reading, and the result never
    depends on which videos were named: a project read once stays in the facts;
  - it names the weak points of the member's process under YouTube's wording and what to CHANGE first, instead of dressing them up;
  - no staged evidence: build takes the member's own screen recordings, real project files (a source clip next to the finished shot)
    and their own narration - or their OWN cloned voice (user_voices/<id>/meta.json, consent kind "own": studio/voices.py writes it,
    this module only reads it) reading a script they approved. A stock voice, another person's voice, a voice whose record does not
    say it is the member's, any file of the tool's own folders passed as a recording and a result of 4:55 or longer are refused;
  - the member uploads the video (unlisted) and submits the appeal in YouTube Studio themselves. Nothing here uploads or submits.
What it cannot know (said in the texts, not hidden): a narration file without the tool's mark is taken as the member's recording -
a synthetic voice made elsewhere, or a mark that was stripped, is not detected; `--means` is the reading the member's Claude gives.

  python -m studio.appeal new [--policy reused|inauthentic|other] [--channel <url>]   an appeal id + THE QUESTIONS to ask, one by one
  python -m studio.appeal answer <id> <key> "<their words>" [--means <code>[,<code>]] [--date YYYY-MM-DD] [--hours N]
                                           their answer, word for word, with its time. --means = what their words say, picked from
                                           that question's own list (a language-proof reading for the check; their words do not
                                           say it = ask again, never pick for them). An answer saved again keeps the old one in
                                           the appeal's history; the same words under another code are refused.
  python -m studio.appeal show <id>        the answers so far, what is still to ask, the next step  (list = every appeal on this PC)
  python -m studio.appeal videos           the finished videos made in this studio (the names `facts` takes)
  python -m studio.appeal facts <id> <slug> [<slug> ...]   reads the named projects READ-ONLY -> appeals/<id>/facts.json + facts.md.
                                           A project read once STAYS in the facts (every run reads them all again): the result never
                                           depends on which videos were named last.
  python -m studio.appeal forget <id> <slug> "<their words>"   takes a project out - only with the member's own words why it is not a
                                           video of the channel under appeal; kept on record, named by check
  python -m studio.appeal check <id>       the honesty and strength check; exit code 1 while an answer is CONTRADICTED
  python -m studio.appeal outline <id>     appeal_outline.md (the video's beats, under 5 minutes: what is on screen + what they say)
                                           + written_appeal.md (the short written version from the same material) +
                                           narration_draft.txt (the SAY lines as plain text: where a narration script starts)
  python -m studio.appeal checklist [<id>]         YouTube's requirements with their sources + the member's own steps
  python -m studio.appeal how-to-record [<id>]     screen recording on Windows / macOS + what to show in each beat
  python -m studio.appeal build <id> --screen <recording> [<recording> ...] [--compare <slug>:<shot> ...]
                         [--voice <their audio file> | --voice clone:<id> --script <file> --approved] [--subs <file.srt>]
                                           appeals/<id>/appeal.mp4 (1080p H.264 + AAC): the opening card with the channel URL, then
                                           the segments in the order they are given. "<recording>#0:10-1:05" takes only that part.
Everything is kept in appeals/<id>/ (git-ignored: it stays on this PC). This module only ever READS projects/, user_voices/ and
user_styles/. (One exception that is not this module's write: when the member's own cloned voice narrates, the tool's voice command
- studio.voices say, run as it is - keeps its own use counter in user_voices/, as for every voice-over.)
No network: what is said about YouTube's process was read on FACTS_CHECKED from the pages in SRC ([O] = an official YouTube source,
[C] = creator-reported); where a page did not confirm something the texts say NOT CONFIRMED and send the member to the date /
wording YouTube Studio shows them.
Check: python tools/appeal_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import argparse, collections, hashlib, json, os, re, shutil, subprocess, sys, time
from studio import jsonio as JIO     # noqa: E402  (a temp file + replace: a half-written appeal.json never stays)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # the tool's own folder (its fonts, its voice command)
ROOT = HERE
PROJ = os.path.join(ROOT, "projects")               # READ ONLY here
DIR = os.path.join(ROOT, "appeals")                 # the only folder this module writes
VOICES = os.path.join(ROOT, "user_voices")          # read only: the consent record of a cloned voice
USTYLES = os.path.join(ROOT, "user_styles")         # read only: is the style the member's own?
PACK = os.path.join(ROOT, "library", "style_pack")
ADDONS = os.path.join(ROOT, "library", "addons")
FONTS = os.path.join(HERE, "library", "fonts")

LIMIT = 295.0            # build refuses a result of 4:55 or longer (YouTube's page: under 5 minutes)
YT_LIMIT = 300.0
URL_BY = 30.0            # the channel URL inside the first 30 seconds
CARD_S = 6.0             # the opening card: readable, 5 s at least
NA = "not available"
YOURS = "[YOUR WORDS"
FACTS_CHECKED = "2026-11-30"
OK, NS, NO = "SUPPORTED", "NOT SHOWN BY THE FILES", "CONTRADICTED"
BAR = "=" * 78
NOBODY = "Nobody can promise YouTube's decision."
EDGE_RE = re.compile(r"^[a-z]{2,3}-[A-Z]{2,4}-\w+Neural$")     # a free neural (stock) voice, the shape studio/voices.py reads


class AppealError(Exception):
    """a plain sentence: what is refused or missing, and what would make it right"""


def set_root(root):
    """every folder this module reads or writes, under another root (the self-test's own temp folder)"""
    global ROOT, PROJ, DIR, VOICES, USTYLES, PACK, ADDONS
    ROOT = os.path.abspath(root)
    PROJ, DIR = os.path.join(ROOT, "projects"), os.path.join(ROOT, "appeals")
    VOICES, USTYLES = os.path.join(ROOT, "user_voices"), os.path.join(ROOT, "user_styles")
    PACK, ADDONS = os.path.join(ROOT, "library", "style_pack"), os.path.join(ROOT, "library", "addons")


# ------------------------------------------------------------------ what YouTube says (read on FACTS_CHECKED; nothing is fetched)
SRC = {
    "A": ("YouTube Help - the appeal page", "https://support.google.com/youtube/answer/9564590"),
    "B": ("YouTube Help - the rejection FAQ", "https://support.google.com/youtube/answer/9235730"),
    "C": ("YouTube Help - YouTube Partner Programme overview", "https://support.google.com/youtube/answer/72851"),
    "D": ("YouTube Help - monetisation disabled", "https://support.google.com/youtube/answer/1727191"),
    "E": ("YouTube Help - the policy changelog", "https://support.google.com/youtube/answer/10008196"),
    "F": ("YouTube Help - channel monetisation policies", "https://support.google.com/youtube/answer/1311392"),
    "G": ("Creator Insider video, YouTube's VP Trust & Safety, 2026-07-16", "https://www.youtube.com/watch?v=14Vm0CiyUVE"),
    "H": ("YouTube Help - the generative-AI disclosure page", "https://support.google.com/youtube/answer/14328491"),
    "I": ("YouTube Help - the spam policy", "https://support.google.com/youtube/answer/2801973"),
    "J": ("YouTube Terms of Service (dated 2023-12-15)", "https://www.youtube.com/static?template=terms"),
    "K": ("YouTube Help - the impersonation policy", "https://support.google.com/youtube/answer/2801947"),
    "L": ("YouTube blog, 2026-08-10", "https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/"),
    "P1": ("AIR Media-Tech (creator industry, updated 2026-11-06)", "https://air.io/en/youtube-hacks/reused-content-monetization-rejected"),
    "P2": ("ChannelTerminated (creator industry, updated 2026-10-09)", "https://channelterminated.com/demonetized/reused-content/"),
    "P3": ("Natalie Fong, creator video, 2026-05-02", "https://www.youtube.com/watch?v=50yQLLklTP8"),
    "P4": ("MONUMENTAL, creator video, 2026-11-22", "https://www.youtube.com/watch?v=GXoCYNOz4Oo"),
}
LANGS = ("Arabic, Bengali, English, French, Hindi, Indonesian, Japanese, Korean, Mandarin, Portuguese, Russian, Spanish, Thai, "
         "Turkish, Vietnamese")
POLICY = {
    "reused": {
        "name": "reused content",
        "asks": "Reused content as YouTube's policy page words it today [O:F] (paraphrased): repurposing material that is already "
                "online without significant original commentary, substantive modification, or educational or entertainment value. "
                "The test: viewers see a meaningful difference from the original. It is judged for the whole channel, even with "
                "permission, and separately from copyright and fair use. Reviewers look at how the creator made or took part in "
                "the content; if they cannot tell, the whole channel can lose monetisation.",
        "more": "Named as enough added value [O:F]: a critical review, rewritten dialogue with a new voice-over, reactions with "
                "commentary, a storyline plus commentary over others' footage, the creator visible or explaining their "
                "contribution, substantive editing unique to the channel. Named as not enough: low-narrative compilations, "
                "re-uploads, readings of others' text, reactions without voice commentary.",
        "show": "So the video shows what YOU add to the footage - your narration and what it says, your structure, your graphics - "
                "and the difference between a source clip and your finished shot.",
    },
    "inauthentic": {
        "name": "inauthentic content",
        "asks": "Inauthentic content [O:F] (paraphrased; it was called repetitious content until 2025-07-15 [O:F,E], the policy "
                "page's heading now reads Generic or Repetitive Content [O:F] and YouTube says the policy itself is unchanged "
                "[O:G] - which label Studio shows you could NOT be confirmed, so use the words on your screen): template-looking "
                "content, or videos that feel interchangeable in a row. Each video must differ materially and carry creative or "
                "educational value. Allowed: a shared intro and outro, or a series where each episode has its own story. Not "
                "allowed: slideshows, templated storylines or scrolling text with little narrative; AI content from generic "
                "templates that looks mass-produced and lacks the creator's perspective.",
        "more": "AI and automation are acceptable when the result still shows the creator's vision and has value [O:F]; YouTube "
                "says its policies are tool-agnostic [O:G]. The spam policy separately bans automated or AI mass-production of "
                "near-identical videos [O:I].",
        "show": "So the video shows how your videos DIFFER from each other and where your own perspective is: two or three videos "
                "side by side, what is different in each, what only you decided.",
    },
    "other": {
        "name": "the policy YouTube Studio names",
        "asks": "Your message names another policy, or its words do not say which. Read the exact words YouTube Studio shows you "
                "and answer THAT policy by its name: the appeal page asks to refer to the monetisation policies, address the "
                "specific parts and give examples of how the channel complies [O:A].",
        "more": "Reviewers sample the channel's main theme, its most-viewed, newest and highest-watch-time videos, the titles, "
                "thumbnails, descriptions and the About section [O:F].",
        "show": "So the video shows, for the parts of that policy, what your channel really does.",
    },
}

# ------------------------------------------------------------------ the questions (asked one by one, saved word for word)
QUESTIONS = (
    {"key": "policy",
     "ask": "Which policy does YouTube's message name - and what are the exact words YouTube Studio shows you? (Copy them, or send "
            "a screenshot.)",
     "codes": {"reused": "its words say reused content",
               "inauthentic": "its words say inauthentic content (called repetitious content until 2025-07-15; the policy page's "
                              "heading: Generic or Repetitive Content)",
               "other": "another policy, or its words do not say which"}},
    {"key": "route",
     "ask": "What does YouTube Studio offer you when you start the appeal (the Earn tab): a video to send, or a contact with "
            "Creator Support where you write?",
     "codes": {"video": "Studio asks them for an appeal video", "written": "Studio opens a written contact with Creator Support",
               "both": "they see both", "unsure": "they have not looked yet, or cannot tell"}},
    {"key": "deadline",
     "ask": "What date does YouTube Studio show you next to Start Appeal (the Earn tab)?",
     "extra": "--date YYYY-MM-DD (only when they gave a date)"},
    {"key": "channel",
     "ask": "What is the address (URL) of the channel under appeal?"},
    {"key": "topics",
     "ask": "Who picks the topic of each video - and how?",
     "codes": {"self": "they choose every topic themselves",
               "suggested": "a tool or a person suggests ideas and they choose among them",
               "automatic": "a tool picks the topics and starts the videos by itself",
               "other-person": "another person chooses"}},
    {"key": "script",
     "ask": "Who writes the scripts - and how, step by step?",
     "codes": {"self": "they write the script themselves, without an AI writing tool",
               "self-ai-help": "they write it; an AI tool only helps (research, wording, corrections)",
               "ai-draft": "an AI tool drafts it from their topic or notes, then they rewrite or edit it",
               "ai": "an AI tool writes it and they change little or nothing",
               "other-person": "another person writes it"}},
    {"key": "voice",
     "ask": "Whose voice is on your videos - and how is it recorded or made?",
     "codes": {"own-recording": "they record their own voice for each video",
               "own-clone": "a clone of their OWN voice reads the script",
               "tts": "a text-to-speech / AI voice that is not their voice",
               "other-person": "another person speaks (or a clone of that person's voice, with their permission)",
               "mixed": "it differs from video to video"}},
    {"key": "own_input",
     "ask": "What do you add of your own to a video - research, commentary, opinion, anything only you bring?",
     "many": True,
     "codes": {"research": "their own research (sources they read, facts they checked)",
               "commentary": "their own commentary or analysis in the narration",
               "opinion": "their own opinion, verdict or point of view",
               "on-camera": "they appear on camera",
               "own-footage": "footage, photos or recordings they made themselves",
               "none": "nothing beyond what the tool makes"}},
    {"key": "videos",
     "ask": "Which 2-3 videos represent your whole channel - the ones a reviewer would open first (your main theme, the most viewed, "
            "the newest)? Give their titles or links, and say which of them were made in this studio."},
    {"key": "style",
     "ask": "Is the look of your videos your own style, or a ready-made style that other creators use too?",
     "codes": {"own": "a style made for their channel (their own, saved on this PC)",
               "shared": "a ready-made style of the tool that other members use too",
               "mixed": "it differs from video to video"}},
    {"key": "review",
     "ask": "What do you check or change in an edit before you publish it?",
     "codes": {"corrects": "they look at the edit and have shots replaced or things corrected",
               "watches": "they watch the finished video but change nothing",
               "none": "they publish it as it comes out"}},
    {"key": "time",
     "ask": "How long does one video take YOU - and what fills those hours?",
     "extra": "--hours N (only when they gave a number: their own hours for one video)"},
    {"key": "rhythm",
     "ask": "How often do you upload - and do your titles and thumbnails follow one formula, or change from video to video?",
     "many": True,
     "codes": {"daily": "one video a day or more", "several-a-week": "several a week", "weekly": "about one a week",
               "less": "less than one a week",
               "same-formula": "titles and thumbnails follow one formula / one layout",
               "varied": "titles and thumbnails change from video to video"}},
    {"key": "changes",
     "ask": "What have you changed since YouTube's decision - on the channel, or in how you work?",
     "many": True,
     "codes": {"none": "nothing yet", "own-voice": "their own voice (recorded, or a clone of their own voice) on the new videos",
               "own-script": "they write or rewrite the scripts themselves now", "commentary": "their own commentary / opinion added",
               "own-style": "a style of their own instead of a shared one", "varied-titles": "titles and thumbnails varied",
               "slower-uploads": "fewer uploads, more work on each", "on-camera": "they appear on camera now",
               "deleted-videos": "they deleted or hid videos", "other": "something else (their words say what)"}},
)
KEYS = [q["key"] for q in QUESTIONS]
QBY = {q["key"]: q for q in QUESTIONS}
SHOW = {    # how an answer no file can show is shown in the video instead (real things only)
    "topics": "show how you choose: your idea list, your notes, the sources that gave you the idea",
    "script": "show the document you wrote it in - its real drafts, notes or version history",
    "voice": "narrate the appeal yourself, in the voice your videos have",
    "own_input": "play a few seconds of a video where your own analysis or opinion is said, and show the script lines that carry it; "
                 "for research, your sources or notes",
    "style": "show your style next to another channel's video of the same kind",
    "review": "show a review as it really happens: the edit or its contact sheets, and one shot you had replaced",
    "time": "say your own hours exactly - never rounded up - and what fills them",
    "rhythm": "your channel page already shows it (upload dates, titles, thumbnails): say it the way the page shows it",
    "changes": "show each change on the channel: the new videos, the new voice, the new style. A change that cannot be shown yet is "
               "a plan - say it as a plan",
}


# ------------------------------------------------------------------ small helpers
def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _stamp(t):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(float(t)))
    except (TypeError, ValueError, OverflowError, OSError):
        return NA


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _d(x):
    """a dict, or an empty one: a project file of another version may hold anything where a dict is expected"""
    return x if isinstance(x, dict) else {}


def _int(x):
    return int(x) if _num(x) else 0


def _mmss(s):
    s = int(float(s) + 1e-6)                             # whole seconds, cut (4:54.6 is never announced as the 4:55 build refuses)
    return f"{s // 60}:{s % 60:02d}"


def _q(text):
    """their words on one line (the saved answer itself keeps every line break)"""
    return " ".join(str(text or "").split())


def _j(path):
    return JIO.read_json(path, None)


def _text(path):
    return JIO.read_text(path, None, errors="replace")


def _ls(folder):
    try:
        return sorted(os.listdir(folder))
    except OSError:
        return []


def _inside(base, path):
    """path is the folder `base` or lies in it - by the folders themselves, so another spelling counts too: another case on a Mac's
    case-insensitive disk, a link, a short name (os.path.samefile on each folder above the path)"""
    b, p = os.path.realpath(base), os.path.realpath(path)
    bn, pn = os.path.normcase(b), os.path.normcase(p)
    if pn == bn or pn.startswith(bn.rstrip("\\/") + os.sep):
        return True
    try:
        if not os.path.exists(b):
            return False
        cur = p
        while True:
            if os.path.exists(cur) and os.path.samefile(cur, b):
                return True
            up = os.path.dirname(cur)
            if up == cur:
                return False
            cur = up
    except OSError:
        return False


def _wt(path, text):
    """the one writer of every text file of this module: inside appeals/, never anywhere else (build's media files go to
    appeals/<id>/work and appeals/<id>/ - checked there)"""
    if not _inside(DIR, path):
        raise AppealError(f"the Appeal Maker only writes inside appeals/ - not {path}")
    try:
        return JIO.write_text(path, text)
    except OSError as e:                                 # (Windows: the file is open in a program that locks it)
        raise AppealError(f"{os.path.basename(path)} could not be written ({type(e).__name__}) - close it if it is open in another "
                          "program, then run the command again")


def _wj(path, obj):
    return _wt(path, json.dumps(obj, indent=1, ensure_ascii=False))


def _ff(name="ffmpeg"):
    p = shutil.which(name)
    if p:
        return p
    if os.name == "nt":                                 # winget installs may not be on PATH yet (the same folder app/jobs.py reads)
        import glob
        for h in glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg*\bin")):
            if os.path.isfile(os.path.join(h, name + ".exe")):
                return os.path.join(h, name + ".exe")
    raise AppealError("FFmpeg was not found on this PC (python -m studio.preflight says how to get it) - nothing was built.")


def _probe(path):
    """ffprobe's reading of a media file: {"seconds", "video", "audio", "w", "h", "vcodec", "acodec", "tags"} - None when unreadable"""
    if not path or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run([_ff("ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        d = json.loads(r.stdout or "{}")
    except (AppealError, OSError, ValueError, subprocess.SubprocessError):
        return None
    fmt, streams = d.get("format") or {}, [s for s in d.get("streams") or [] if isinstance(s, dict)]
    if not streams:
        return None
    tags = {}
    for t in [fmt.get("tags") or {}] + [s.get("tags") or {} for s in streams]:
        for k, v in t.items():
            tags.setdefault(str(k).lower(), str(v))
    vs = next((s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    au = next((s for s in streams if s.get("codec_type") == "audio"), None)
    try:
        secs = float(fmt.get("duration"))
    except (TypeError, ValueError):
        secs = None
    return {"seconds": secs, "video": bool(vs), "audio": bool(au), "w": (vs or {}).get("width"), "h": (vs or {}).get("height"),
            "vcodec": (vs or {}).get("codec_name"), "acodec": (au or {}).get("codec_name"), "tags": tags}


def _ai_tag(tags):
    """the mark the tool puts on every voice it makes ("AI voice: <name>" in the file's comment / title) -> the name part, or None"""
    for k in ("comment", "title", "description"):
        v = str((tags or {}).get(k) or "").strip()
        if v.lower().startswith("ai voice:"):
            return v[9:].strip() or "?"
    return None


# ------------------------------------------------------------------ the appeal's own file (appeals/<id>/appeal.json)
def _adir(aid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,40}", str(aid or "")):
        raise AppealError(f"'{aid}' is not an appeal id (python -m studio.appeal list shows them, new makes one)")
    return os.path.join(DIR, aid)


def load(aid):
    a = _j(os.path.join(_adir(aid), "appeal.json"))
    if not isinstance(a, dict) or a.get("id") != aid:
        raise AppealError(f"there is no appeal '{aid}' on this PC (python -m studio.appeal list shows them, new makes one)")
    a.setdefault("answers", {}); a.setdefault("history", []); a.setdefault("projects", [])
    return a


def save(a):
    _wj(os.path.join(_adir(a["id"]), "appeal.json"), a)
    return a


def channel_url(text):
    """the channel's address out of their words -> https://www.youtube.com/@handle | /channel/UC... | /c/... | /user/... (else a
    plain refusal: a video link, a Studio link and a bare name are no channel address)"""
    t = str(text or "").strip()
    m = re.search(r"(?<![\w.\-])(?:https?://)?(?:www\.|m\.)?youtube\.com/(@[\w.\-%]+|channel/UC[\w-]{10,}|c/[\w.\-%]+|user/[\w.\-%]+)",
                  t, re.I)                               # (youtube.com itself: not another site that ends in it, not a Studio link)
    if m:
        return "https://www.youtube.com/" + m.group(1).rstrip(".")
    m = re.fullmatch(r"@[\w.\-]{3,60}", t)
    if m:
        return "https://www.youtube.com/" + t
    raise AppealError("That is not a channel address. Open the channel's page and copy what the address bar shows - "
                      "https://www.youtube.com/@yourhandle or https://www.youtube.com/channel/UC... (a video link or a Studio "
                      "link is not it).")


def new(policy=None, channel=None):
    if policy not in (None, "reused", "inauthentic", "other"):
        raise AppealError("--policy is reused, inauthentic or other (or leave it out: the first question asks it)")
    url = channel_url(channel) if channel else None
    while True:
        aid = time.strftime("%Y%m%d") + "-" + os.urandom(2).hex()
        if not os.path.exists(os.path.join(DIR, aid)):
            break
    now = _now()
    a = {"v": 1, "id": aid, "created": now, "changed": now, "changed_ts": time.time(), "policy": policy, "channel": url, "answers": {},
         "history": [], "projects": [], "left_out": []}
    return save(a)


def _codes_line(q):
    return " | ".join(q["codes"])


def question_lines(q, aid, n=None):
    """one question, the way the member's Claude asks and saves it"""
    k = q["key"]
    out = [f"{(str(n) + '. ') if n else ''}{k} - ASK: \"{q['ask']}\""]
    cmd = f"     save: python -m studio.appeal answer {aid} {k} \"<their exact words>\""
    if q.get("codes"):
        cmd += " --means <" + ("one or more, comma-separated" if q.get("many") else "one") + ">"
    if q.get("extra"):
        cmd += "   [" + q["extra"] + "]"
    out.append(cmd)
    for c, what in (q.get("codes") or {}).items():
        out.append(f"        {c:15s} = {what}")
    if q.get("codes"):
        out.append("        (the code THEIR words say; their words do not say it = ask again - never pick one for them)")
    return out


def missing(a):
    """the questions still to ask (the channel's address given with `new --channel` needs no second asking)"""
    return [k for k in KEYS if k not in (a.get("answers") or {}) and not (k == "channel" and a.get("channel"))]


def answer(aid, key, text, means=None, date=None, hours=None):
    """their answer, word for word, with its time -> the appeal. Returns (the appeal, what it was read as)"""
    a = load(aid)
    if key not in QBY:
        raise AppealError(f"'{key}' is not one of the questions: {', '.join(KEYS)}")
    q, text = QBY[key], str(text or "").strip()
    if not text:
        raise AppealError("their answer is empty - save the words they said, exactly")
    rec = {"text": text, "at": _now()}
    if q.get("codes"):
        codes = [c.strip().lower() for c in str(means or "").split(",") if c.strip()]
        bad = [c for c in codes if c not in q["codes"]]
        if not codes or bad or (len(codes) > 1 and not q.get("many")):
            why = ("--means is missing" if not codes else f"unknown: {', '.join(bad)}" if bad else "this question takes ONE code")
            raise AppealError(f"{key}: {why}. Save it with --means <" + _codes_line(q) + ">" + (" (several: a,b)" if q.get("many") else "")
                              + " - the one THEIR words say:\n" + "\n".join(f"   {c:15s} = {w}" for c, w in q["codes"].items())
                              + "\n(their words do not say it: ask them again - never pick one for them)")
        if "none" in codes and len(codes) > 1:
            raise AppealError(f"{key}: 'none' stands alone - it cannot go with {', '.join(c for c in codes if c != 'none')}")
        rec["means"] = list(dict.fromkeys(codes))
    elif means:
        raise AppealError(f"{key} takes no --means (it is saved as their words)")
    if key == "channel":
        a["channel"] = channel_url(text)
    if key == "policy":
        a["policy"] = rec["means"][0]
    if date:
        if key != "deadline" or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date)):
            raise AppealError("--date goes with the deadline answer, as YYYY-MM-DD (the date Studio shows them)")
        try:
            time.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise AppealError(f"{date} is not a date (YYYY-MM-DD)")
        rec["date"] = date
    if hours is not None:
        if key != "time" or not _num(hours) or not 0 < float(hours) < 2000:
            raise AppealError("--hours goes with the time answer: their own hours for one video, a number")
        rec["hours"] = float(hours)
    old = a["answers"].get(key)
    if rec.get("means"):                                 # the same words never get a second reading: a verdict is not escaped by
        for prev in [old] + [h for h in a["history"] if isinstance(h, dict) and h.get("key") == key]:   # saving them under another code
            if prev and _q(prev.get("text")).lower() == _q(text).lower() and list(prev.get("means") or []) != rec["means"]:
                raise AppealError(f"{key}: these are the words saved before as \"{', '.join(prev.get('means') or [])}\" - the same words "
                                  "cannot mean something else now. Ask the member again and save what they say NOW, in their own "
                                  "words, with the code THOSE words say.")
    if old:
        a["history"].append(dict(old, key=key, replaced=rec["at"]))
    a["answers"][key] = rec
    a["changed"], a["changed_ts"] = rec["at"], time.time()
    save(a)
    return a, rec


# ------------------------------------------------------------------ facts: the member's projects, READ ONLY
def _project_dir(slug):
    s = str(slug or "").strip().replace("\\", "/").strip("/")
    s = s[9:] if s.startswith("projects/") else s
    if not re.fullmatch(r"[\w][\w.\-]{0,150}", s) or s.endswith("."):
        raise AppealError(f"'{slug}' is not a project name (the folder's name under projects/ - python -m studio.appeal videos lists them)")
    names = _ls(PROJ)                                    # the folder's REAL name: "Solo" and "solo" are one video on Windows / macOS
    real = s if s in names else next((n for n in names if n.lower() == s.lower()), None)
    if not real or not os.path.isdir(os.path.join(PROJ, real)):
        raise AppealError(f"there is no projects/{s}/ on this PC (python -m studio.appeal videos lists the videos made here)")
    return real, os.path.join(PROJ, real)


def _voices():
    out = []
    for d in _ls(VOICES):
        if d.startswith("."):
            continue
        m = _j(os.path.join(VOICES, d, "meta.json"))
        if isinstance(m, dict) and m.get("id") == d:
            out.append(m)
    return out


def voice_record(ref):
    """one of My voices - "clone:<id>", an id or its name - as studio/voices.py saved it (user_voices/<id>/meta.json), or None.
    Read only: this module never writes there."""
    ref = str(ref or "").strip()
    vid = ref[6:] if ref.lower().startswith("clone:") else ref
    if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", vid):
        m = _j(os.path.join(VOICES, vid, "meta.json"))
        if isinstance(m, dict) and m.get("id") == vid:
            return m
    if ref.lower().startswith("clone:"):
        return None
    for m in _voices():
        if str(m.get("name") or "").strip().lower() == ref.lower():
            return m
    return None


def clone_owner(meta):
    """whose voice a saved clone is, by the consent record studio/voices.py wrote: ("own" | "permission" | "unrecorded", words)"""
    c = _d(_d(meta).get("consent"))
    name = _d(meta).get("name") or _d(meta).get("id") or "?"
    who = _d(c.get("by")).get("name") or "the member"
    if c.get("kind") == "own":
        return "own", (f"your own cloned voice '{name}' (saved with the sentence \"{c.get('text') or 'This is my own voice'}\", "
                       f"confirmed by {who} on {c.get('at') or NA})")
    if c.get("kind") == "permission":
        return "permission", (f"the cloned voice of {c.get('speaker') or 'another person'} ('{name}', saved with their written "
                              "permission) - not your own voice")
    return "unrecorded", f"a cloned voice '{name}' whose record does not say whose voice it is"


def _iso_epoch(text):
    """"2026-10-22T11:51:50Z" (how studio/voices.py stamps a consent) -> seconds, or None"""
    import calendar
    try:
        return calendar.timegm(time.strptime(str(text)[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return None


def _voice_fact(pd, job, words):
    """whose voice the project's voice-over is, as far as the files say: kind = recording (the request itself was the member's audio
    file) | own_clone | permission_clone | clone_unrecorded | stock | voicebox | fish | not available. Decided by what the FILES say
    made the voice-over - the tool's mark on the audio, the engine the job / the word list recorded - never by the voice NAMED in the
    request alone (an audio request keeps whatever the form's voice picker showed). A saved voice counts only when the request's id
    AND the name the files give agree, and its consent record is not newer than the voice file."""
    job = _d(job)
    o = _d(job.get("options"))
    ov = str(o.get("voice") or "").strip()
    audio = os.path.join(pd, os.path.basename(str(job.get("audio") or "voice.mp3")))
    pr = _probe(audio)
    tag = _ai_tag(pr["tags"]) if pr else None
    engines = [x for x in (str(job.get("voice_engine") or ""), str(_d(words).get("engine") or "")) if x]
    made = " | ".join(engines + (["AI voice: " + tag] if tag else []))

    def out(kind, say, **kw):
        return dict({"kind": kind, "say": say, "named": ov or NA, "file_mark": ("AI voice: " + tag) if tag else "none"}, **kw)

    if not made:                                         # nothing says a voice of this tool made it
        if not pr or not pr["audio"]:
            return out(NA, "the project's voice file could not be read")
        if ov in ("own", "uploaded"):
            return out("recording", "an audio file you uploaded as the voice-over (the request says so; the file cannot say whose "
                                    "voice it is)")
        if job.get("kind") or o.get("source_link") or not os.path.basename(audio).lower().startswith("voice"):
            return out(NA, "this project's sound is the recording it was made from, not a voice-over made for it - whose voice it is, "
                           f"is {NA}")
        if not any(os.path.isfile(os.path.join(pd, f)) for f in ("script.txt", "script.md")):
            return out("recording", "an audio file uploaded as the request (no script, no mark of a voice made by this tool - the file "
                                    "cannot say whose voice it is)")
        return out(NA, "a script and a voice file without this tool's mark (an older voice-over, or a file put there by hand) - whose "
                       f"voice it is, is {NA}")
    low = made.lower()
    neural = re.search(r"\b([a-z]{2,3}-[A-Z]{2,4}-\w+Neural)\b", made)
    if "edge-tts" in low or neural:                      # a free neural voice: the same for everyone who picks it
        nm = neural.group(1) if neural else (ov if EDGE_RE.match(ov) else "a free neural voice")
        return out("stock", f"a stock text-to-speech voice ({nm})", name=nm)
    if tag and re.search(r"\(voicebox\)\s*$", tag, re.I):    # a Voicebox profile that is none of My voices: never read as a clone
        return out("voicebox", "a Voicebox profile voice - the files do not record whose voice it is")
    name = next((m.group(1) for m in (re.search(r"my voice '(.+)'\s*$", e) for e in engines) if m), None) or tag
    name = name.strip() if name else None
    same = lambda v: bool(name) and str(v.get("name") or "").strip().lower() == name.lower()        # noqa: E731
    pid = ov.split(":", 1)[1].strip() if ov.startswith(("voicebox:", "fish:")) else ""
    meta, why = None, ""
    if ov.lower().startswith("clone:"):                  # the request's own voice id: it and the files' name must agree
        mv = voice_record(ov)
        if mv and same(mv):
            meta = mv
        else:
            why = (f"the request names {ov}, which is no longer saved on this PC" if not mv else
                   f"the request names {ov} ('{mv.get('name')}') but the files say the voice was '{name or '?'}'")
    elif pid:                                            # a Voicebox profile / Fish model that belongs to one of My voices
        for v in _voices():
            e = _d(v.get("engines"))
            if pid in (str(_d(e.get("voicebox")).get("profile_id") or ""), str(_d(e.get("fish")).get("model_id") or "")) and same(v):
                meta = v
    elif name:                                           # no id in the request (a Script Reaper video): the name, when ONE voice has it
        hits = [v for v in _voices() if same(v)]
        meta = hits[0] if len(hits) == 1 else None
        why = f"{len(hits)} saved voices are called '{name}'" if len(hits) > 1 else ""
    if meta:
        c = _d(meta.get("consent"))
        born = _iso_epoch(c.get("at")) or _iso_epoch(meta.get("created"))
        try:
            spoken = os.path.getmtime(audio)
        except OSError:
            spoken = None
        if born and spoken and born > spoken + 3600:     # that record did not exist yet when this voice-over was made
            meta, why = None, (f"a voice called '{name}' was saved on this PC only AFTER this voice-over was made (its record: "
                               f"{c.get('at') or meta.get('created')})")
    if meta:
        who, say = clone_owner(meta)
        return out({"own": "own_clone", "permission": "permission_clone"}.get(who, "clone_unrecorded"), say, id=meta.get("id"),
                   name=meta.get("name"), speaker=_d(meta.get("consent")).get("speaker") if who == "permission" else None)
    if not why and ("fish audio" in low or ov.startswith("fish:")):
        return out("fish", "a voice of a Fish Audio account - the files do not record whose voice it is")
    if not why and ("voicebox" in low or ov.startswith("voicebox:")):
        return out("voicebox", "a Voicebox profile voice - the files do not record whose voice it is")
    return out("clone_unrecorded", f"a generated voice ({name or made}) - " + (why or "it is not saved on this PC")
               + ": whose voice it is, is not recorded here", name=name or made)


def _script_fact(pd, job, words):
    o = _d(_d(job).get("options"))
    txt, md = _text(os.path.join(pd, "script.txt")), _text(os.path.join(pd, "script.md"))
    body = "\n".join(ln for ln in (txt or "").splitlines() if not ln.lstrip().startswith("#"))
    n = len(body.split()) if body.strip() else None
    spoken = len(words["words"]) if isinstance(words, dict) and isinstance(words.get("words"), list) and words["words"] else None
    files = [f for f, t in (("script.txt", txt), ("script.md", md)) if t]
    if o.get("script_id"):                               # the request itself names the Script Reaper script it was made from
        origin, say = "tool_writer", f"it came from the Script Reaper, the tool's script writer (script {o.get('script_id')})"
    elif files:
        origin, say = "file", "a script file is in the project - a file cannot say who wrote it"
    elif spoken:
        origin, say = "audio", "no script file: the request was a finished voice-over (its words are counted from the audio)"
    else:
        origin, say = NA, "no script and no word list could be read"
    return {"files": files or NA, "words": n if n else NA, "spoken_words": spoken if spoken else NA, "origin": origin, "say": say}


def _catalog_ids():
    try:
        from studio import styles as _S                 # the shipped catalog's list (a plain list: no theme is loaded)
        return {s["id"] for s in _S.STYLES}
    except Exception:                                   # noqa: BLE001 - not readable = "not available", never a guess
        return set()


def _style_fact(job, plan):
    o = _d(_d(job).get("options"))
    sid = str(o.get("style") or _d(plan).get("style") or _d(plan).get("theme") or "").strip()
    name = str(o.get("style_name") or "").strip()
    if not sid or not re.fullmatch(r"[\w][\w.\-]{0,80}", sid):
        return {"id": NA, "name": name or NA, "own": NA, "origin": NA, "say": "the request records no style"}
    req = _j(os.path.join(USTYLES, sid, "request.json"))
    if isinstance(req, dict) and (req.get("shared") is True or req.get("addon")):       # in user_styles/, yet not made by the member:
        name = str(req.get("name") or name or sid)                                    # a style file Rona shared, or an add-on
        return {"id": sid, "name": name, "own": False, "origin": "shared" if req.get("shared") is True else "addon",
                "say": f"\"{name}\", a style that was shared with you (installed from a style file or the Add-ons market): other "
                       "members can have it too"}
    if isinstance(req, dict) and not req.get("pack"):
        name = str(req.get("name") or name or sid)
        ab = req.get("anim_builder") if isinstance(req.get("anim_builder"), dict) else None
        if ab and ab.get("composed"):
            origin, how = "own_composed", "built for this channel's niche by Rona Studio"
        elif ab:
            origin, how = "own_builder", "put together by you in the Animation Builder"
        elif req.get("channel") or req.get("url") or req.get("source") or req.get("files") or req.get("niche_refs"):
            origin, how = "own_reference", "built with the Video Reaper from reference videos you chose"
        else:
            origin, how = "own", "saved as your own"
        if req.get("base_style") and not ab:
            how += f", on the catalog style '{req.get('base_style')}'"
        return {"id": sid, "name": name, "own": True, "origin": origin,
                "say": f"your own style \"{name}\" (user_styles/{sid}/ on this PC - {how})"}
    name = name or sid
    if os.path.isdir(os.path.join(PACK, sid)) or (isinstance(req, dict) and req.get("pack")):
        return {"id": sid, "name": name, "own": False, "origin": "pack",
                "say": f"\"{name}\", a ready-made style that ships with the tool: every member has it"}
    if os.path.isdir(os.path.join(ADDONS, sid)):
        return {"id": sid, "name": name, "own": False, "origin": "addon",
                "say": f"\"{name}\", a style another member shared in the Add-ons market"}
    if sid in _catalog_ids():
        return {"id": sid, "name": name, "own": False, "origin": "catalog",
                "say": f"\"{name}\", a catalog style of the tool: every member has it"}
    return {"id": sid, "name": name, "own": NA, "origin": NA,
            "say": f"\"{name}\" - not saved as your own under user_styles/ and not a catalog style: whose it is, is {NA}"}


YT_PLATFORMS = ("youtube", "youtube-frame", "vimeo")
GROUPS = (("video_sites", "clips cut from videos on YouTube / Vimeo", YT_PLATFORMS),
          ("free_libraries", "free-licence libraries (Wikimedia, Openverse, Pexels, Pixabay, archive.org, the tool's own stock)",
           ("wikimedia", "openverse", "pexels", "pixabay", "archive", "library")),
          ("web", "pictures and pages from the web", ("web", "web-image")),
          ("ai_images", "AI-generated images", ("ai-image",)),
          ("made_in_editor", "graphics made in the editor instead of footage", ("template", "none")))


def _edit_fact(plan, src):
    E = {"shots": NA, "by_kind": NA, "graphics": NA, "graphic_kinds": NA, "footage": NA}
    shots = [s for s in (_d(plan).get("shots") if isinstance(_d(plan).get("shots"), list) else []) if isinstance(s, dict)]
    if shots:
        tpl = [str(s["template"].get("type") or "graphic") if isinstance(s.get("template"), dict) else "graphic"
               for s in shots if s.get("template")]
        ov = [str(x.get("type") or "overlay") if isinstance(x, dict) else "overlay" for s in shots
              for x in (s.get("overlays") if isinstance(s.get("overlays"), list) else [])]
        E.update(shots=len(shots), by_kind=dict(collections.Counter(str(s.get("kind") or "unknown") for s in shots)),
                 graphics=len(tpl) + len(ov), graphic_kinds=len(set(tpl) | set(ov)))
    rows = [v for v in src.values() if isinstance(v, dict)] if isinstance(src, dict) else []
    if rows:
        by = collections.Counter(str(v.get("platform") or "unknown") for v in rows)
        grp = {g: sum(by.get(p, 0) for p in ps) for g, _, ps in GROUPS}
        grp["other"] = len(rows) - sum(grp.values())
        yt = [v for v in rows if v.get("platform") in YT_PLATFORMS]
        clips = []
        for v in rows:
            try:
                d = float(v.get("to") or 0) - float(v.get("from") or 0)
            except (TypeError, ValueError):
                continue
            if d > 0:
                clips.append(d)
        E["footage"] = {"sources": len(rows), "by_platform": dict(by), "groups": grp,
                        "video_site_videos": len({str(v.get("url")) for v in yt if v.get("url")}) if yt else 0,
                        "video_site_channels": len({str(v.get("channel")) for v in yt if v.get("channel")}) if yt else 0,
                        "avg_clip_seconds": round(sum(clips) / len(clips), 1) if clips else NA,
                        "free_licence": sum(1 for v in rows if re.search(r"\bcc\b|cc0|cc by|creative commons|public domain|no restrictions",
                                                                         str(v.get("license") or ""), re.I))}
    return E


def _sound_fact(pd):
    c = _j(os.path.join(pd, "sound", "cues.json"))
    if not isinstance(c, dict):
        return {"effects": NA, "music": NA}
    return {"effects": len(c["cues"]) if isinstance(c.get("cues"), list) else NA, "music": bool(c.get("music"))}


def _review_fact(pd, src):
    """what the files keep of the edit's reviews. They show THAT shots were reviewed and replaced in the editor - never who asked."""
    L = _j(os.path.join(pd, "effort.json"))
    ev = [e for e in (L.get("events") if isinstance(L, dict) else None) or [] if isinstance(e, dict)]
    rows = [v for v in src.values() if isinstance(v, dict)] if isinstance(src, dict) else None
    sheets = sum(1 for f in _ls(pd) if re.fullmatch(r"(rv|lines|sheet)_\d+\.jpg", f))
    rvd = os.path.join(pd, "review")
    for f in _ls(rvd):
        sub = os.path.join(rvd, f)
        sheets += 1 if re.fullmatch(r"b\d+_.*\.jpg", f) else sum(1 for g in _ls(sub) if re.fullmatch(r"b\d+_.*\.jpg", g)) if os.path.isdir(sub) else 0
    passes = sum(1 for e in ev if e.get("step") in ("review", "look2") and e.get("do") == "split")
    redos = sum(1 for e in ev if e.get("step") == "redo" and e.get("do") == "done")
    R = {"sheets": sheets,
         "passes": passes or NA,                         # (the ledger is newer than many videos: no entry = not recorded, never "0")
         "redo_rounds": NA,
         "shots_replaced": sum(1 for v in rows if v.get("redo_at") and not v.get("kept") and v.get("file")          # (a redo that found
                               and v.get("platform") not in ("none", "template")) if rows is not None else NA,     #  nothing replaced nothing)
         "hand_picked": sum(1 for v in rows if v.get("pick")) if rows is not None else NA}
    if redos or os.path.isfile(os.path.join(rvd, "redone.json")) or (_num(R["shots_replaced"]) and R["shots_replaced"]):
        R["redo_rounds"] = f"at least {max(1, redos)}"   # (earlier rounds may be older than the ledger)
    return R


def _log_hours(pd):
    """the hours the editor's log shows it working on this video (lines less than 10 minutes apart) - the PC's time, not the member's"""
    txt = _text(os.path.join(pd, "job.log"))
    prev, active, n = None, 0.0, 0
    for m in re.finditer(r"^(\d\d):(\d\d):(\d\d)\s", txt or "", re.M):
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        if prev is not None:
            d = t - prev + (86400 if t < prev else 0)
            active += d if d <= 600 else 0
        prev, n = t, n + 1
    return round(active / 3600, 1) if n >= 2 else NA


def _video_fact(pd, job):
    job = _d(job)
    rel = str(job.get("video") or "").replace("\\", "/")
    rel = rel[9:] if rel.startswith("projects/") else rel
    outd = os.path.join(pd, "out")
    outs = [os.path.join(outd, f) for f in _ls(outd) if f.lower().endswith(".mp4") and os.path.isfile(os.path.join(outd, f))]
    outs.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    path = os.path.join(PROJ, *rel.split("/")) if rel else None
    named = bool(path and os.path.isfile(path) and _inside(pd, path))
    path = path if named else (outs[0] if outs else None)
    V = {"file": NA, "seconds": NA, "at": NA, "status": str(job.get("status") or NA), "others": [os.path.basename(p) for p in outs]}
    if path:
        pr = _probe(path)
        V.update(file="projects/" + os.path.relpath(path, PROJ).replace(os.sep, "/"), at=round(os.path.getmtime(path), 1),
                 seconds=round(pr["seconds"], 1) if pr and pr["seconds"] else NA)
    return V


def _exports_fact(pd):
    out = {"premiere": [], "capcut": []}
    for sub in ("premiere", "fast"):
        base = os.path.join(pd, "out", sub)
        for n in _ls(base):
            d = os.path.join(base, n)
            if n.endswith("_premiere") and os.path.isfile(os.path.join(d, "timeline.xml")):
                m = _j(os.path.join(d, "manifest.json"))
                tr = _d(_d(m).get("tracks"))
                vt = [t for t in (tr.get("video") if isinstance(tr.get("video"), list) else []) if isinstance(t, dict)]
                at = [t for t in (tr.get("audio") if isinstance(tr.get("audio"), list) else []) if isinstance(t, dict)]
                out["premiere"].append({"folder": "projects/" + os.path.relpath(d, PROJ).replace(os.sep, "/"), "fast_export": sub == "fast",
                                        "built": str(_d(m).get("built") or NA),
                                        "video_tracks": len(vt) or NA, "audio_tracks": len(at) or NA,
                                        "clips": sum(_int(t.get("clips")) for t in vt + at) or NA})
    base = os.path.join(pd, "out", "capcut")
    for n in _ls(base):
        m = _j(os.path.join(base, n, "kit.json"))
        if isinstance(m, dict) and m.get("state") == "done":
            tr = _d(m.get("tracks"))
            vt = [t for t in (tr.get("video") if isinstance(tr.get("video"), list) else []) if isinstance(t, dict)]
            at = [t for t in (tr.get("audio") if isinstance(tr.get("audio"), list) else []) if isinstance(t, dict)]
            out["capcut"].append({"name": str(m.get("name") or n), "built": str(m.get("built") or NA),
                                  "in_capcut": os.path.isdir(str(m.get("draft_folder") or "")),
                                  "video_tracks": len(vt) or NA, "audio_tracks": len(at) or NA,
                                  "clips": sum(_int(t.get("clips")) for t in vt + at) or NA})
    return out


def _shot_ranges(plan, video_secs):
    """[(shot id, start, end, the shot)] of a plan, on the voice-over's clock"""
    rows = _d(plan).get("shots") if isinstance(_d(plan).get("shots"), list) else []
    shots = sorted((s for s in rows if isinstance(s, dict) and _num(s.get("start")) and isinstance(s.get("id"), (int, str))),
                   key=lambda s: s["start"])
    out = []
    for i, s in enumerate(shots):
        end = shots[i + 1]["start"] if i + 1 < len(shots) else (video_secs if _num(video_secs) and video_secs > s["start"] else s["start"] + 4.0)
        out.append((s["id"], float(s["start"]), float(end), s))
    return out


def _compare_row(pd, plan, src, video, shot_id):
    """one shot whose source clip is still on this PC, next to where it sits in the finished video -> the row, or (None, why)"""
    if not _num(video.get("seconds")) or video.get("file") in (None, NA):
        return None, "the project has no finished video on this PC"
    for sid, a0, a1, s in _shot_ranges(plan, video.get("seconds")):
        if str(sid) != str(shot_id):
            continue
        row = (src or {}).get(str(sid)) if isinstance(src, dict) else None
        if not isinstance(row, dict) or row.get("platform") in ("none", "template") or not row.get("file"):
            return None, f"shot {sid} has no source clip (it is a graphic made in the editor)"
        f = str(row["file"]).replace("\\", "/")
        ap = os.path.join(pd, *f.split("/"))
        if not os.path.isfile(ap) or not _inside(pd, ap):
            return None, f"the source clip of shot {sid} is no longer on this PC"
        if a1 - a0 < 2.0:
            return None, f"shot {sid} is shorter than 2 seconds - too short to compare"
        if a1 > video["seconds"] + 0.5:                  # the plan runs longer than the video file on this PC (a sample, an old render)
            return None, (f"shot {sid} lies after the end of the finished video on this PC ({_mmss(video['seconds'])} long) - it cannot "
                          "be shown next to its source clip")
        return {"shot": sid, "start": round(a0, 3), "end": round(a1, 3), "source_file": f,
                "image": os.path.splitext(f)[1].lower() in (".jpg", ".jpeg", ".png", ".webp"),
                "platform": str(row.get("platform") or NA), "source_title": _q(row.get("title"))[:120], "source_url": row.get("url") or NA,
                "graphic": bool(s.get("template") or s.get("overlays"))}, None
    return None, f"there is no shot {shot_id} in this project's plan"


def _compare_fact(pd, plan, src, video):
    """up to 8 shots that can be shown as "source clip | finished shot": the ones with a graphic first, spread over the video"""
    rows = []
    for sid, _a0, _a1, _s in _shot_ranges(plan, video.get("seconds")):
        r, _why = _compare_row(pd, plan, src, video, sid) if isinstance(src, dict) and str(sid) in src else (None, "")
        if r:
            rows.append(r)

    def spread(xs, n):
        return xs if len(xs) <= n else [xs[int(i * (len(xs) - 1) / (n - 1))] for i in range(n)] if n > 1 else xs[:1]

    g = spread([r for r in rows if r["graphic"]], 5)
    rest = spread([r for r in rows if r not in g], 8 - len(g))
    return sorted(g + rest, key=lambda r: r["start"])


_UNREAD = {     # what a fact is when its files have a shape this module does not know: "not available", never a guess, never a stop
    "script": {"files": NA, "words": NA, "spoken_words": NA, "origin": NA, "say": "the script could not be read"},
    "voice": {"kind": NA, "say": "the project's voice could not be read", "named": NA, "file_mark": NA},
    "video": {"file": NA, "seconds": NA, "at": NA, "status": NA, "others": []},
    "edit": {"shots": NA, "by_kind": NA, "graphics": NA, "graphic_kinds": NA, "footage": NA},
    "sound": {"effects": NA, "music": NA},
    "review": {"sheets": NA, "passes": NA, "redo_rounds": NA, "shots_replaced": NA, "hand_picked": NA},
    "style": {"id": NA, "name": NA, "own": NA, "origin": NA, "say": "the style could not be read"},
    "exports": {"premiere": [], "capcut": []},
    "compare": [],
    "log": NA,
}


def _safe(name, fn, *args):
    try:
        return fn(*args)
    except Exception:                                    # noqa: BLE001 - see _UNREAD
        return json.loads(json.dumps(_UNREAD[name]))


def read_project(slug):
    """the facts of one project - READ ONLY: nothing under projects/ is opened for writing. A value it cannot read is "not
    available", never a guess."""
    slug, pd = _project_dir(slug)
    job, plan, src, words = (_j(os.path.join(pd, f)) for f in ("job.json", "plan.json", "sources.json", "words.json"))
    job, plan, src, words = (x if isinstance(x, dict) else None for x in (job, plan, src, words))
    if job is None and plan is None:
        raise AppealError(f"projects/{slug}/ has no job.json and no plan.json - it is not a video made in this studio")
    o = _d(_d(job).get("options"))
    made = ("autopilot" if o.get("autopilot") or o.get("runner") == "autopilot" else "chat" if o.get("runner") == "claude" else NA)
    rules = _q(o.get("rules")) if isinstance(o.get("rules"), str) else ""
    if rules.startswith(("B-roll first: real footage of exactly what is said", "The stream itself is the footage")):
        rules = ""                                       # the form's own pre-filled words are not the member's directions
    video = _safe("video", _video_fact, pd, job)
    created = _d(job).get("created")
    cal = round((video["at"] - created) / 3600, 1) if _num(video.get("at")) and _num(created) and video["at"] > created else NA
    return {"slug": slug, "folder": f"projects/{slug}", "title": _q(_d(job).get("title")) or NA,
            "kind": str(_d(job).get("kind") or "long-form video"), "made": made,
            "directions": rules[:400] if rules else NA,
            "script": _safe("script", _script_fact, pd, job, words), "voice": _safe("voice", _voice_fact, pd, job, words), "video": video,
            "edit": _safe("edit", _edit_fact, plan, src), "sound": _safe("sound", _sound_fact, pd),
            "review": _safe("review", _review_fact, pd, src), "style": _safe("style", _style_fact, job, plan),
            "time": {"request_at": _stamp(created) if _num(created) else NA,
                     "video_file_at": _stamp(video["at"]) if _num(video.get("at")) else NA,
                     "calendar_hours": cal, "editor_log_hours": _safe("log", _log_hours, pd)},
            "exports": _safe("exports", _exports_fact, pd), "compare": _safe("compare", _compare_fact, pd, plan, src, video)}


def facts_text(F):
    """the plain summary of facts.json"""
    L = [f"FACTS for appeal {F.get('appeal')} - read {F.get('read_at')} from the projects below, READ ONLY (nothing there was changed).",
         f"A value that could not be read is \"{NA}\" - it was not guessed."]
    for p in F.get("projects") or []:
        e, fo, r, t, v, x = p["edit"], p["edit"]["footage"], p["review"], p["time"], p["video"], p["exports"]
        L += ["", f"{p['folder']}/  -  {p['title']}" + ("   (its folder is no longer on this PC: this is its last reading)" if p.get("gone") else "")]
        L.append("  made             : " + {"autopilot": "started and run by Channel Autopilot (the studio made it by itself)",
                                            "chat": "in the chat, by your Claude"}.get(p["made"], NA))
        if p["directions"] != NA:
            L.append(f"  rules            : the request carries these rules for the edit: \"{p['directions']}\"")
        s = p["script"]
        L.append("  script           : " + (f"{s['words']} words ({', '.join(s['files'])})" if s["files"] != NA else
                                            f"no script file; the voice-over has {s['spoken_words']} words") + f" - {s['say']}")
        L.append(f"  voice            : {p['voice']['say']}")
        L.append(f"  finished video   : {v['file']}" + (f", {_mmss(v['seconds'])}" if _num(v["seconds"]) else "")
                 + (f" (the request's status: {v['status']})" if v["status"] not in ("done", NA) else ""))
        if _num(e["shots"]):
            L.append(f"  shots            : {e['shots']} (" + ", ".join(f"{n} {k}" for k, n in sorted(e["by_kind"].items(), key=lambda kv: -kv[1])) + ")")
            L.append(f"  graphics         : {e['graphics']} on-screen graphics ({e['graphic_kinds']} kind{'s' if e['graphic_kinds'] != 1 else ''})")
        else:
            L.append(f"  shots / graphics : {NA}")
        if isinstance(fo, dict):
            g = fo["groups"]
            parts = [f"{g[k]} {label}" for k, label, _ in GROUPS if g.get(k)] + ([f"{g['other']} other"] if g.get("other") else [])
            L.append(f"  footage          : {fo['sources']} sources - " + "; ".join(parts))
            if g.get("video_sites"):
                L.append(f"                     the video clips come from {fo['video_site_videos']} different videos of "
                         f"{fo['video_site_channels']} channels" + (f", {fo['avg_clip_seconds']} s a clip on average"
                                                                    if _num(fo["avg_clip_seconds"]) else ""))
            L.append(f"                     {fo['free_licence']} of them carry a free licence (Creative Commons / public domain)")
        else:
            L.append(f"  footage          : {NA}")
        so = p["sound"]
        if _num(so["effects"]):
            L.append(f"  sound            : {so['effects']} sound effects placed" + (", a music bed" if so["music"] is True else ""))
        L.append(f"  review           : {r['sheets']} review sheet(s) on this PC; review passes {r['passes']}; redo rounds "
                 f"{r['redo_rounds']}; shots replaced {r['shots_replaced']}; moments picked by hand from a longer film "
                 f"{r['hand_picked']}  (the files show THAT it was reviewed in the editor, not who asked)")
        L.append(f"  style            : {p['style']['say']}")
        L.append(f"  time             : request {t['request_at']} -> video file {t['video_file_at']} = "
                 + (f"{t['calendar_hours']} h on the calendar" if _num(t["calendar_hours"]) else NA)
                 + (f"; the editor's log shows about {t['editor_log_hours']} h of activity" if _num(t["editor_log_hours"]) else "")
                 + "  (the PC's time and the waiting - NOT your own hours)")
        ep = "; ".join(f"Premiere Pro: {q['folder']} ({q['clips']} clips on {q['video_tracks']} video + {q['audio_tracks']} audio tracks)"
                       for q in x["premiere"])
        ec = "; ".join(f"CapCut: \"{q['name']}\"" + ("" if q["in_capcut"] else " (its kit is here; the project is no longer in CapCut)")
                       for q in x["capcut"])
        L.append("  editable project : " + ("; ".join(z for z in (ep, ec) if z) or
                 f"none yet - make one: python -m studio.premiere {p['slug']}  or  python -m studio.capcut {p['slug']}  (the editor-export skill)"))
        if p["compare"]:
            L.append("  side-by-side     : source clip | finished shot can be built for shot(s) "
                     + ", ".join(f"{c['shot']}{'*' if c['graphic'] else ''}" for c in p["compare"])
                     + f"  (* = with a graphic)  ->  build --compare {p['slug']}:<shot>")
        else:
            L.append("  side-by-side     : none (no source clip of this project is on this PC, or it has no finished video here)")
    return L


def load_facts(aid):
    F = _j(os.path.join(_adir(aid), "facts.json"))
    return F if isinstance(F, dict) and isinstance(F.get("projects"), list) else {"appeal": aid, "projects": []}


def _save_facts(a, projects):
    aid = a["id"]
    F = {"v": 1, "appeal": aid, "read_at": _now(),
         "note": f"read only - nothing under projects/ was changed; a value that could not be read is \"{NA}\"",
         "projects": projects}
    _wj(os.path.join(_adir(aid), "facts.json"), F)
    lines = facts_text(F)
    _wt(os.path.join(_adir(aid), "facts.md"), "\n".join(lines) + "\n")
    a["projects"] = [p["slug"] for p in projects]
    a["changed"], a["changed_ts"] = _now(), time.time()
    save(a)
    return F, lines


def facts(aid, slugs):
    """read the named projects and ADD them to the appeal's facts; every project read before is read again (its folder gone = its
    last reading is kept and marked). A project never leaves the facts silently: only `forget`, with the member's own words why it
    is not a video of the channel - the appeal covers the whole channel, and a result must not depend on which videos were named."""
    a = load(aid)
    real = []
    for s in slugs:
        if str(s).strip():
            r, _pd = _project_dir(s)                     # (the folder's real name: one video is never counted twice)
            real += [r] if r not in real else []
    if not real:
        raise AppealError("name the project(s) of the videos that represent the channel: python -m studio.appeal facts "
                          f"{aid} <slug> [<slug> ...]   (python -m studio.appeal videos lists the videos made here)")
    old = [p for p in load_facts(aid)["projects"] if isinstance(p, dict) and p.get("slug")]
    out = []
    for p in old:
        if p["slug"] in real:
            continue
        try:
            out.append(read_project(p["slug"]))
        except AppealError:
            out.append(dict(p, gone=True))               # its folder is no longer on this PC: what was read stays on record
    return _save_facts(a, out + [read_project(r) for r in real])


def forget(aid, slug, words):
    """take a project out of the appeal's facts - only with the member's own words why it is NOT a video of the channel under appeal
    (a wrong folder, a test, another channel's video). It stays on record in the appeal and `check` names it."""
    a = load(aid)
    words = str(words or "").strip()
    old = [p for p in load_facts(aid)["projects"] if isinstance(p, dict)]
    hit = next((p for p in old if str(p.get("slug")).lower() == str(slug).strip().lower()), None)
    if not hit:
        raise AppealError(f"'{slug}' is not among the projects read for this appeal ({', '.join(p['slug'] for p in old) or 'none'})")
    if len(words.split()) < 4:
        raise AppealError("REFUSED: a video of the channel under appeal is never left out of the facts - the appeal covers the whole "
                          "channel [O:A]. Only a project that is NOT one of the channel's videos is forgotten, with the member's own "
                          f"words why: python -m studio.appeal forget {aid} {hit['slug']} \"<their words>\"")
    a.setdefault("left_out", []).append({"slug": hit["slug"], "title": hit.get("title"), "at": _now(), "words": words})
    return _save_facts(a, [p for p in old if p is not hit])


def videos():
    """the finished videos made in this studio - READ ONLY: (folder name, title, the day its video file was made)"""
    rows = []
    for n in _ls(PROJ):
        j = _j(os.path.join(PROJ, n, "job.json"))
        if not isinstance(j, dict) or j.get("status") != "done" or re.search(r"_p\d+$", n):
            continue
        v = _safe("video", _video_fact, os.path.join(PROJ, n), j)
        rows.append((n, _q(j.get("title")) or NA, _stamp(v["at"])[:10] if _num(v.get("at")) else NA))
    return sorted(rows, key=lambda r: r[2], reverse=True)


# ------------------------------------------------------------------ check: each answer against the files, then the weak points
_RANK = {OK: 0, NS: 1, NO: 2}
_GENERATED = "the voice-over was generated, not recorded"
_OWN_VOICE_FIRST = ("To appeal with your own voice, record the next videos yourself - or clone YOUR OWN voice (the voices skill) and "
                    "use it - and show those videos")
_VOICE = {      # (what their words say, what the files show) -> (verdict, what follows: for CONTRADICTED, what is true / would make it true)
    ("own-recording", "recording"): (NS, "the files show a voice-over you uploaded, not one made by a voice of this tool - they cannot "
                                         "show whose voice it is or how it was recorded. The appeal does: narrate it yourself, in that "
                                         "same voice, and show your recording set-up as it really is"),
    ("own-recording", "own_clone"): (NO, "what is true for this video: a clone of your own voice reads the script - it was not recorded "
                                         "for the video"),
    ("own-recording", "permission_clone"): (NO, "what is true for this video: it is another person's voice, cloned with their written "
                                                "permission"),
    ("own-recording", "clone_unrecorded"): (NO, "what is true for this video: a generated voice. Whose voice it is, is not recorded on "
                                                "this PC - only you can say, and show your original recording"),
    ("own-recording", "stock"): (NO, "nothing makes it true for this video: its voice is a stock text-to-speech voice. " + _OWN_VOICE_FIRST),
    ("own-recording", "voicebox"): (NO, "what is true for this video: a generated voice (a Voicebox profile). Whose voice it is, is not "
                                        "recorded here - only you can say, and show your original recording"),
    ("own-recording", "fish"): (NO, "what is true for this video: a generated voice (Fish Audio). Whose voice it is, is not recorded "
                                    "here - only you can say, and show your original recording"),
    ("own-clone", "own_clone"): (OK, "show it: your voice in My voices with its line \"This is my own voice\" (python -m studio.voices "
                                     "list prints it), and your original recording"),
    ("own-clone", "permission_clone"): (NO, "what is true for this video: it is another person's voice, cloned with their written permission"),
    ("own-clone", "clone_unrecorded"): (NS, "the record of this voice does not say whose voice it is: show your original recording of "
                                            "yourself, or add your voice again with the sentence \"This is my own voice\" (the voices skill)"),
    ("own-clone", "stock"): (NO, "what is true for this video: a stock text-to-speech voice, not a clone of yours. " + _OWN_VOICE_FIRST),
    ("own-clone", "voicebox"): (NS, "the files do not record whose voice this Voicebox profile is: show the profile and your original "
                                    "recording of yourself"),
    ("own-clone", "fish"): (NS, "the files do not record whose voice this Fish Audio voice is: show it in your account and your "
                                "original recording of yourself"),
    ("own-clone", "recording"): (NS, "the files show an audio file you uploaded, with no mark of a voice made by this tool: if you "
                                     "cloned your voice in another tool, show that tool's voice profile and your original recording"),
    ("tts", "stock"): (OK, ""), ("tts", "voicebox"): (OK, ""), ("tts", "fish"): (OK, ""), ("tts", "clone_unrecorded"): (OK, ""),
    ("tts", "own_clone"): (NS, "the files show your own cloned voice on this video - say what is true for each video"),
    ("tts", "permission_clone"): (NS, "the files show another person's cloned voice on this video - say what is true for each video"),
    ("tts", "recording"): (NS, "the files show an uploaded audio file on this video - say what is true for each video"),
    ("other-person", "permission_clone"): (OK, "keep their written permission ready in case you are asked for it"),
    ("other-person", "recording"): (NS, "the files show an uploaded recording; they cannot show whose voice it is - say who speaks"),
    ("other-person", "stock"): (NO, "what is true for this video: a stock text-to-speech voice, not a person"),
    ("other-person", "own_clone"): (NO, "this voice was saved with the sentence \"This is my own voice\". If it is another person's "
                                        "voice, that record is wrong: delete the voice and add it again with their written permission "
                                        "(the voices skill)"),
    ("other-person", "clone_unrecorded"): (NS, "the files do not record whose voice it is - say who speaks, and keep their permission"),
    ("other-person", "voicebox"): (NS, "the files do not record whose voice it is - say who speaks, and keep their permission"),
    ("other-person", "fish"): (NS, "the files do not record whose voice it is - say who speaks, and keep their permission"),
}
_SCRIPT = {
    ("self", "tool_writer"): (NO, "what is true for this video: the tool's script writer drafted the script. If you rewrite it, say "
                                  "that and show what you changed; or write your next scripts yourself and say it for those videos"),
    ("self", "file"): (NS, "a file cannot show who wrote it: show the document you wrote it in - its real drafts, notes or version history"),
    ("self", "audio"): (NS, "there is no script file here (the request was a finished voice-over): show your script document"),
    ("self-ai-help", "tool_writer"): (NS, "the script came through the tool's script writer; the files do not show how much of it is "
                                          "your own writing: show your own draft or notes next to the final script"),
    ("self-ai-help", "file"): (NS, "a file cannot show who wrote it: show the document you wrote it in, and where the AI tool helped"),
    ("self-ai-help", "audio"): (NS, "there is no script file here (the request was a finished voice-over): show your script document"),
    ("ai-draft", "tool_writer"): (NS, "the files show the draft from the tool's script writer, as you say - they do not show your "
                                      "rewriting: open the script and point at the lines you changed"),
    ("ai-draft", "file"): (NS, "a file cannot show who wrote it: show the AI draft next to your final script"),
    ("ai-draft", "audio"): (NS, "there is no script file here: show the AI draft next to your final script"),
    ("ai", "tool_writer"): (OK, ""), ("ai", "file"): (NS, "a file cannot show who wrote it"), ("ai", "audio"): (NS, "there is no script file here"),
    ("other-person", "tool_writer"): (NO, "what is true for this video: the tool's script writer made this script, not a person. Name "
                                          "the videos that person really wrote, and say this one as it is"),
    ("other-person", "file"): (NS, "a file cannot show who wrote it: say who writes, and show how the script reaches you"),
    ("other-person", "audio"): (NS, "there is no script file here: say who writes, and show how the script reaches you"),
}
_PER_VIDEO = "\"it differs from video to video\" is yours to say video by video - the lines above are what the files show for each"


def _claim(key, ans, rows, extra_show=""):
    """rows: [(verdict, the line that says what the files show, what follows it)] -> one claim with the worst verdict"""
    v = max((r[0] for r in rows), key=lambda x: _RANK[x]) if rows else NS
    uniq = lambda xs: list(dict.fromkeys(x for x in xs if x))        # noqa: E731
    means = ans.get("means") or []
    return {"key": key, "text": ans.get("text"), "means": means, "verdict": v, "lines": [r[1] for r in rows],
            "fix": uniq(r[2] for r in rows if r[0] == NO),
            "show": uniq([r[2] for r in rows if r[0] != NO] + ([extra_show] if v != NO else [])),
            "backed": BACKED.get((key, means[0])) if v == OK and means else None}


def _no_project(key):
    return [(NS, "no project was read for this appeal (python -m studio.appeal facts <id> <slug> ...) - for a video that was not made "
                 "in this studio no file here can show it", SHOW.get(key, ""))]


def _chk_voice(ans, P):
    code = (ans.get("means") or [""])[0]
    rows = []
    for p in P:
        v = p.get("voice") or {}
        kind, say = v.get("kind"), f"{p['slug']}: {v.get('say') or NA}"
        if code == "mixed":                              # never "supported": their words may say anything - the lines carry the facts
            rows.append((NS, say, _PER_VIDEO))
        elif kind == NA:
            rows.append((NS, say, SHOW["voice"]))
        else:
            vd, nxt = _VOICE.get((code, kind), (NS, SHOW["voice"]))
            rows.append((vd, (say + (f" - {_GENERATED}" if vd == NO and code == "own-recording" else "")), nxt))
    c = _claim("voice", ans, rows or _no_project("voice"))
    who = sorted({str((p.get("voice") or {}).get("speaker")) for p in P if (p.get("voice") or {}).get("speaker")})
    if c["verdict"] == OK and code == "other-person" and who:    # WHOSE voice the record names - their words may name someone else
        c["backed"] = f"the voice is the cloned voice of {', '.join(who)}, saved with their written permission"
    return c


def _chk_script(ans, P):
    code = (ans.get("means") or [""])[0]
    rows = []
    for p in P:
        s = p.get("script") or {}
        n = f"{s.get('words')} words" if s.get("words") != NA else f"no script file, the voice-over has {s.get('spoken_words')} words"
        vd, nxt = _SCRIPT.get((code, s.get("origin")), (NS, SHOW["script"]))
        rows.append((vd, f"{p['slug']}: {n} - {s.get('say') or NA}", nxt))
    return _claim("script", ans, rows or _no_project("script"))


def _chk_style(ans, P):
    code = (ans.get("means") or [""])[0]
    rows = []
    for p in P:
        st = p.get("style") or {}
        own, say = st.get("own"), f"{p['slug']}: {st.get('say') or NA}"
        if code == "mixed":
            rows.append((NS, say, _PER_VIDEO))
        elif own is True and code == "own":
            how = {"own_reference": "It was built with the Video Reaper from reference videos you chose: call it your channel's own "
                                    "style - never a look designed from scratch or one nobody else could have",
                   "own_composed": "Rona Studio built it for your niche: call it your channel's own style, and say how it was made if asked"}
            rows.append((OK, say, how.get(st.get("origin"), "show it: your style's card in the studio, next to a video that uses it")))
        elif own is False and code == "own":
            rows.append((NO, say, "what is true for this video: a ready-made style, not one of your own. To make it true, make your own "
                                  "style (the Video Reaper or the Animation Builder), use it on your next videos and say it for those"))
        elif own is False and code == "shared":
            rows.append((OK, say, ""))
        elif own is True and code == "shared":
            rows.append((NS, say, "the files show your own style on this video - say what is true for each video"))
        else:
            rows.append((NS, say, SHOW["style"]))
    return _claim("style", ans, rows or _no_project("style"))


def _chk_topics(ans, P):
    code = (ans.get("means") or [""])[0]
    rows = []
    for p in P:
        if p.get("made") == "autopilot":
            rows.append((OK if code == "automatic" else NS, f"{p['slug']}: started and run by Channel Autopilot",
                         "" if code == "automatic" else "say exactly which part of the choice was yours on a video Autopilot started"))
    return _claim("topics", ans, rows or [(NS, "no file records who chose a topic", SHOW["topics"])])


def _chk_review(ans, P):
    rows = []
    for p in P:
        r = p.get("review") or {}
        seen = any(_num(r.get(k)) and r[k] for k in ("shots_replaced", "sheets"))
        rows.append((NS, f"{p['slug']}: the files show {r.get('sheets')} review sheet(s) and {r.get('shots_replaced')} shot(s) replaced "
                         "in the editor - they show THAT it was reviewed, not who asked for it"
                     + (" (this video was run by Channel Autopilot)" if p.get("made") == "autopilot" else ""),
                     SHOW["review"] if seen else "the files show no review of this video: say only what you really checked"))
    return _claim("review", ans, rows or [(NS, "no file records what you checked yourself", SHOW["review"])])


def _chk_time(ans, P):
    rows = []
    h = ans.get("hours")
    for p in P:
        t = p.get("time") or {}
        if not _num(t.get("calendar_hours")):
            continue
        line = (f"{p['slug']}: {t['calendar_hours']} h passed between the request and the video file"
                + (f"; the editor's log shows about {t['editor_log_hours']} h of activity" if _num(t.get("editor_log_hours")) else "")
                + " - the PC's time, not yours")
        nxt = SHOW["time"]
        if _num(h) and h > t["calendar_hours"]:
            nxt = (f"you said about {h:g} h a video, and only {t['calendar_hours']} h passed between this request and its video: so most "
                   "of your hours are BEFORE the request (topic, research, script, voice) - say it that way, or correct the number")
        rows.append((NS, line, nxt))
    return _claim("time", ans, rows or [(NS, "no file records your own hours", SHOW["time"])])


def _chk_own_input(ans, P):
    rows = []
    if "own-footage" in (ans.get("means") or []):        # the files list every shot's source: none is marked as the member's own
        for p in P:
            fo = (p.get("edit") or {}).get("footage")
            if isinstance(fo, dict):
                g = fo["groups"]
                rows.append((NS, f"{p['slug']}: its {fo['sources']} sources, as the files list them: "
                                 + "; ".join(f"{g[k]} {label}" for k, label, _ in GROUPS if g.get(k))
                                 + (f"; {g['other']} other" if g.get("other") else "") + " - none is marked as footage of your own",
                             "say which shots are your own footage, and show the original files in their folder"))
    return _claim("own_input", ans, rows + [(NS, "no file of a project can show what you add of your own", SHOW["own_input"])])


def _chk_plain(key):
    return lambda ans, P: _claim(key, ans, [(NS, "no file of a project can show this", SHOW[key])])


CHECKS = {"voice": _chk_voice, "script": _chk_script, "style": _chk_style, "topics": _chk_topics, "review": _chk_review,
          "time": _chk_time, "own_input": _chk_own_input, "rhythm": _chk_plain("rhythm"), "changes": _chk_plain("changes")}
ADMITS = {"topics": {"automatic"}, "script": {"ai"}, "voice": {"tts"}, "own_input": {"none"}, "style": {"shared"},
          "review": {"watches", "none"}, "changes": {"none"}}     # said against their own interest: nothing to prove for them


def _weak(a, P):
    """the weak points of the process under YouTube's wording - from the files and from what the member said themselves; never one
    that neither of them shows"""
    ans = a.get("answers") or {}
    code = lambda k: list((ans.get(k) or {}).get("means") or [])        # noqa: E731
    own = set(code("own_input"))
    seen = "on-camera" in own                            # they said they appear on camera
    W = []

    def add(key, what, tags, change):
        W.append({"key": key, "what": what, "tags": tags, "change": change})

    shared = [p for p in P if (p.get("style") or {}).get("own") is False]
    if (P and len(shared) == len(P)) or (not P and "shared" in code("style")):
        names = ", ".join(sorted({str((p["style"] or {}).get("name")) for p in shared})) or "a ready-made style"
        add("style", f"Every video you showed me uses a ready-made style ({names}): other channels that use the tool can have the same "
                     "look. YouTube's wording is about template-looking content and videos that feel interchangeable.",
            "[O:F]", "give the channel its own look: make your own style (the Video Reaper or the Animation Builder), use it on the "
                     "next videos, and show those.")
    if "none" in own:
        add("own_input", "You named nothing of your own in the videos - no research, commentary or opinion. YouTube asks for significant "
                         "original commentary, substantive modification, or educational or entertainment value, and its reviewers look "
                         "at how the creator took part.",
            "[O:F]", "put yourself in the script: your analysis, your comparison, what you think and why - then let it be heard.")
    if "ai" in code("script"):
        add("script", "You said an AI tool writes the scripts and you change little or nothing. YouTube's wording names AI content from "
                      "generic templates that looks mass-produced and lacks the creator's perspective.",
            "[O:F]", "write or rewrite each script yourself from your own research - and keep your drafts: they are real evidence.")
    stock = [p["slug"] for p in P if (p.get("voice") or {}).get("kind") == "stock"]
    if stock or "tts" in code("voice"):
        add("voice", ("The voice on " + ", ".join(stock) + " is a stock text-to-speech voice." if stock else "You said the voice is a "
                      "text-to-speech voice that is not yours.") + " No monetisation rule against an AI voice could be confirmed (NOT "
                     "CONFIRMED officially)" + (" - you said you appear on camera: then that is where a reviewer meets you, not in the "
                                                "voice." if seen else " - but with it no person is heard in the video, and reviewers "
                                                "look at how the creator took part."),
            "[O:F]", "record your own voice - or clone YOUR OWN voice in the tool (the voices skill) - and use it from now on.")
    auto = [p["slug"] for p in P if p.get("made") == "autopilot"]
    if (P and len(auto) == len(P)) or "automatic" in code("topics"):
        add("topics", ("The files show the studio made " + ", ".join(auto) + " by itself (Channel Autopilot started and ran the edit)."
                       if auto else "You said a tool picks the topics and starts the videos by itself.")
            + " An appeal has to show what YOU do: reviewers look at how the creator made or took part in the content, and the spam "
              "policy bans automated mass-production of near-identical videos.",
            "[O:F] [O:I]", "make the next videos with you in the loop - your topic, your script work, your review of the shots - and "
                           "show those.")
    if "same-formula" in code("rhythm"):
        add("rhythm", "Your titles and thumbnails follow one formula. Creators report one title formula and one thumbnail layout among "
                      "the signs of a templated channel; YouTube's reviewers sample titles and thumbnails.",
            "[C:P3] [O:F]", "vary them video by video on the next uploads - a title and a thumbnail made for that one story.")
    unheard = "tts" in code("voice") or (not code("voice") and bool(P) and len(stock) == len(P))     # no person's voice, as far as known
    if "daily" in code("rhythm") and unheard and not seen:
        add("rhythm", "Daily uploads, with a voice that is not a person's" + (" and nobody on camera" if own else " (whether you appear "
                      "on camera was not asked yet)") + ". Creators report daily uploads and no visible human among the signs of a "
                      "templated channel; the spam policy bans automated or AI mass-production of near-identical videos.",
            "[C:P3] [O:I]", "slow down to the pace at which you really work on each video, and let a person be seen or heard: your "
                            "voice, your face, your name.")
    if a.get("policy") == "reused" and not own & {"commentary", "opinion", "on-camera"}:
        heavy = []
        for p in P:
            fo = (p.get("edit") or {}).get("footage")
            if isinstance(fo, dict) and fo["sources"] and fo["groups"].get("video_sites", 0) / fo["sources"] >= 0.5:
                heavy.append(f"{p['slug']} ({fo['groups']['video_sites']} of {fo['sources']} shots)")
        if heavy:
            add("footage", "Half or more of the shots are clips cut from online videos: " + ", ".join(heavy) + ". The reused-content "
                           "test is whether viewers see a meaningful difference from the original; permission or fair use does not "
                           "change it." + (" What you named of your own is not commentary or opinion in the narration." if own else
                                           " Everything then depends on what YOU add - and you have not told me that yet (the "
                                           "own_input question)."),
                "[O:F] [C:P2]", "the difference has to come from you - narration that analyses, your own structure and graphics - and "
                                "the appeal shows it: a source clip next to your finished shot.")
    if "deleted-videos" in code("changes"):
        add("changes", "You deleted or hid videos after the decision. YouTube's appeal page says not to delete videos first: the channel "
                       "is judged as it stands.",
            "[O:A]", "delete nothing more. If the appeal mentions it, say it as it happened - never leave it out to look better.")
    if len(P) < 2:
        add("videos", ("Only one video of the channel was read." if P else "No video of the channel was read yet.") + " The appeal page "
                      "asks to cover the whole channel, not hand-picked videos; YouTube's reviewers sample the main theme, the "
                      "most-viewed, the newest and the highest-watch-time videos.",
            "[O:A] [O:F]", "name the videos a reviewer would open first - also the ones you are less proud of - and run facts on those "
                           "made in this studio.")
    if "none" in code("changes") and any(w["key"] not in ("videos",) for w in W):
        add("changes", "You changed nothing since the decision, and the points above stand. The channel is judged as it stands; creators "
                       "report that an appeal which argues instead of showing fails.",
            "[O:A] [C:P3]", "change the points above first, publish videos made the new way, then appeal - or re-apply on the date "
                            "YouTube Studio shows you.")
    return W


OUTPUTS = ("appeal_outline.md", "written_appeal.md", "narration_draft.txt", "appeal.mp4", "appeal.en.srt", "build.json")


def stale_outputs(a):
    """the outline / video files made BEFORE the last answer or the last reading of the facts: they no longer say what the appeal says"""
    d, changed = _adir(a["id"]), a.get("changed_ts")
    if not _num(changed):
        return []
    return [f for f in OUTPUTS if os.path.isfile(os.path.join(d, f)) and os.path.getmtime(os.path.join(d, f)) < changed]


def set_aside(aid):
    """an answer is contradicted: the outline and the video made earlier may carry it - they are renamed "<name>.out-of-date<ext>"
    (kept, never deleted) so that nothing made before the contradiction is taken for the appeal"""
    d, moved = _adir(aid), []
    for f in OUTPUTS:
        p = os.path.join(d, f)
        if os.path.isfile(p):
            stem, ext = os.path.splitext(f)
            try:
                os.replace(p, os.path.join(d, f"{stem}.out-of-date{ext}"))
                moved.append(f)
            except OSError:
                pass
    return moved


def run_check(a, F):
    """each answer against the files -> {"claims", "noted", "weak", "missing", "contradicted", "days_left", "left_out", "gone"}"""
    P = [p for p in (F or {}).get("projects") or [] if isinstance(p, dict)]
    ans = a.get("answers") or {}
    claims, noted = [], []
    for k in KEYS:
        if k not in ans:
            continue
        if k in CHECKS:
            c = CHECKS[k](ans[k], P)
            c["admitted"] = bool(c["means"]) and set(c["means"]) <= ADMITS.get(k, set())
            claims.append(c)
        else:
            noted.append({"key": k, "text": ans[k].get("text"), "means": ans[k].get("means") or [], "date": ans[k].get("date")})
    days = None
    d = (ans.get("deadline") or {}).get("date")
    if d:
        import datetime
        try:
            days = (datetime.date.fromisoformat(d) - datetime.date.today()).days
        except ValueError:
            days = None
    return {"claims": claims, "noted": noted, "weak": _weak(a, P), "missing": missing(a), "projects": [p["slug"] for p in P],
            "contradicted": sum(1 for c in claims if c["verdict"] == NO), "days_left": days,
            "left_out": [x for x in a.get("left_out") or [] if isinstance(x, dict)], "gone": [p["slug"] for p in P if p.get("gone")]}


def check_text(a, C):
    aid = a["id"]
    L = [f"APPEAL CHECK - {aid}   ({len(a['answers'])} of {len(KEYS)} questions answered; projects read: "
         f"{', '.join(C['projects']) or 'none'})", BAR, "YOUR ANSWERS AGAINST YOUR FILES"]
    if not C["claims"]:
        L.append("  (no answer about your process is saved yet)")
    for c in C["claims"]:
        L.append(f"  [{c['verdict']}] {c['key']}: \"{_q(c['text'])}\"" + (f"   (read as: {', '.join(c['means'])})" if c["means"] else ""))
        L += [f"      {ln}" for ln in c["lines"]]
        if c["verdict"] == NO:
            L.append("      It must NOT be said, written or shown as true.")
            L += [f"        - {x}" for x in c["fix"]]
        elif c["verdict"] == NS and c.get("admitted"):
            L.append("      Said as it is, against their own interest: nothing to prove.")
        elif c["verdict"] == NS:
            L.append("      Allowed in the appeal - but only as it is true, and the video must show it another way:")
            L += [f"        - {x}" for x in c["show"]]
        else:
            L.append(f"      The files back this much: {c.get('backed') or 'what the line above says'}. Anything more in their words is "
                     "theirs alone to stand by.")
            L += [f"      -> {x}" for x in c["show"]]
    if C["contradicted"]:
        L += ["", "  A CONTRADICTED answer is corrected by the member, never by a new reading: ask them again and save what they say NOW "
                  "(their own words, the code those words say). The same words are not accepted under another code."]
    if C["noted"]:
        L += ["", "NOTED (no file check needed)"]
        for n in C["noted"]:
            L.append(f"  {n['key']}: \"{_q(n['text'])}\"" + (f"   (read as: {', '.join(n['means'])})" if n["means"] else "")
                     + (f"   (date: {n['date']})" if n.get("date") else ""))
    if C["days_left"] is not None:
        L.append(f"  The date they gave is {'in ' + str(C['days_left']) + ' day(s)' if C['days_left'] >= 0 else str(-C['days_left']) + ' day(s) AGO'}"
                 " - the date YouTube Studio shows next to Start Appeal is the one that counts [O:A]: look again before you rely on it.")
    if C["left_out"] or C["gone"]:
        L += ["", "LEFT OUT OF THE FACTS (a video of the channel under appeal may never be left out: the appeal covers the whole channel [O:A])"]
        L += [f"  {x.get('slug')} - taken out on {x.get('at')}; the member's words why it is not a video of this channel: \"{_q(x.get('words'))}\""
              for x in C["left_out"]]
        L += [f"  {s} - its folder is no longer on this PC: its last reading still counts" for s in C["gone"]]
    L += ["", "WEAK POINTS UNDER YOUTUBE'S WORDING (what a reviewer may see - said as it is, not dressed up)"]
    if not C["weak"]:
        L.append("  none found in what was read and said. That is no promise: the files do not show the channel page, its titles, its "
                 "thumbnails or its other videos.")
    for i, w in enumerate(C["weak"], 1):
        L += [f"  {i}. {w['what']} {w['tags']}", f"     CHANGE FIRST: {w['change']}"]
    n_weak = sum(1 for w in C["weak"] if w["key"] != "videos")           # (too few videos read is a gap of this check, not of the channel)
    if n_weak:
        L += ["", "HONEST READING: " + (
            f"as the channel stands, a reviewer may see what the policy describes in {n_weak} way(s). The Appeal Maker does not "
            "dress that up, and an appeal is judged on the channel as it stands [O:A]. Two honest routes: change the points above, "
            "publish videos made the new way and show THEM - or, if the date Studio shows you is close, appeal with what is true "
            "today. A rejected appeal means waiting to re-apply (the date Studio shows you) [O:A].")]
    if C["missing"]:
        L += ["", "NOT ANSWERED YET: " + ", ".join(C["missing"]) + f"   (python -m studio.appeal show {aid} prints the questions)"]
    old = stale_outputs(a)
    if old and not C["contradicted"]:
        L += ["", "OUT OF DATE: " + ", ".join(old) + " were made before the last answer / the last reading of the facts - make them again."]
    L += ["", BAR]
    if C["contradicted"]:
        L.append(f"RESULT: {C['contradicted']} answer(s) CONTRADICTED by the files. No outline and no video is made while one is left "
                 "(exit code 1).")
        L.append("        The member says what is true (a new answer, their words) - or makes it true first. Then run check again.")
    else:
        L.append("RESULT: no answer is contradicted by the files. Next: python -m studio.appeal outline " + aid)
    L.append(NOBODY)
    return L


def check(aid):
    a = load(aid)
    C = run_check(a, load_facts(aid))
    lines = check_text(a, C)
    if C["contradicted"]:
        moved = set_aside(aid)
        if moved:
            lines.insert(-1, "        Made before this: " + ", ".join(moved) + " - renamed .out-of-date (kept, not the appeal any more).")
    _wj(os.path.join(_adir(aid), "check.json"), dict(C, at=_now()))
    return C, lines


def _stop_if_contradicted(a, C, doing):
    bad = [c for c in C["claims"] if c["verdict"] == NO]
    if bad:
        set_aside(a["id"])
        raise AppealError(f"REFUSED: {doing} is not made while an answer is contradicted by the files - "
                          + "; ".join(f"{c['key']} (\"{_q(c['text'])[:70]}\")" for c in bad)
                          + f". python -m studio.appeal check {a['id']} says what is true for each one.")


# ------------------------------------------------------------------ the outline: beats under 5 minutes + the written version
BACKED = {      # what the files back when an answer is SUPPORTED - said by this module, never taken from their free words
    ("voice", "own-clone"): "the voice is a clone of your own voice",
    ("voice", "other-person"): "the voice is another person's, cloned with their written permission",
    ("voice", "tts"): "the voice is a generated voice that is not yours",
    ("style", "own"): "the style is saved on this PC as your own",
    ("style", "shared"): "the style is a ready-made one",
    ("script", "ai"): "the script came from the tool's script writer",
    ("topics", "automatic"): "Channel Autopilot started the video",
}


def _line(a, C, key, prompt):
    """what they say for one question: ALWAYS a [YOUR WORDS] item - their answer is theirs to say and to stand by, and their free
    words may say more than any file shows. A SAY line is only ever a sentence this module wrote from the files. So: no answer yet
    = a gap; an answer = their words, with what the files back of it, or that the files do not show it. A CONTRADICTED answer is
    never written (the outline stops before this)."""
    ans = (a.get("answers") or {}).get(key)
    if not ans:
        return [f"{YOURS}: {prompt}]   (not asked yet: python -m studio.appeal show {a['id']})"]
    q = _q(ans["text"]).replace("]", ")").replace("[", "(")
    c = next((x for x in C["claims"] if x["key"] == key), None)
    if c is None or (c.get("admitted") and c["verdict"] != OK):      # nothing a file could back or contradict: their own statement
        return [f"{YOURS} - you told me: \"{q}\"]"]
    if c["verdict"] == OK:
        return [f"{YOURS} - you told me: \"{q}\" - your files back this much of it: {c.get('backed') or 'see the fact lines'}. Anything "
                "more in it is yours alone to stand by]"]
    if c["verdict"] == NS:
        return ([f"{YOURS} - you told me: \"{q}\" - your files do not show it: say it only as it is true, and show it on screen]"]
                + [f"    show it: {s}" for s in c["show"][:2]])
    return []


def _name(p):
    return p["title"] if p["title"] != NA else p["slug"]


def _titles(ps):
    return ("my video - " + _name(ps[0]) + " -") if len(ps) == 1 else ("my videos - " + "; ".join(_name(p) for p in ps) + " -")


def _group_says(P):
    """first-person sentences the files show, one per kind of fact, naming EVERY project read - a video is never left out because
    its fact is the weaker one. Only what the files show: who chose, who reviewed and whose hours are the member's own words."""
    G = {"voice": [], "script": [], "style": [], "made": []}

    def groups(key_of):
        out = {}
        for p in P:
            out.setdefault(key_of(p), []).append(p)
        return out

    for (kind, speaker), ps in groups(lambda p: (p["voice"]["kind"], p["voice"].get("speaker") or "")).items():
        t = _titles(ps)
        if kind == "own_clone":
            G["voice"].append(f"The voice on {t} is my own voice, cloned: the voice tool of my editor learned it from a recording of me "
                              "and reads the script with it.")
        elif kind == "recording":
            G["voice"].append(f"The voice-over of {t} is an audio file I uploaded.")
        elif kind == "stock":
            G["voice"].append(f"The voice on {t} is a text-to-speech voice.")
        elif kind == "permission_clone":
            G["voice"].append(f"The voice on {t} is the voice of {speaker or 'another person'}, cloned with their written permission.")
        elif kind in ("voicebox", "fish", "clone_unrecorded"):
            G["voice"].append(f"The voice on {t} is a generated voice.")
    for origin, ps in groups(lambda p: p["script"]["origin"]).items():
        if origin == "tool_writer":
            G["script"].append(f"The script{'s' if len(ps) > 1 else ''} of {_titles(ps)} {'were' if len(ps) > 1 else 'was'} drafted with "
                               "an AI writing tool.")
        for p in ps:
            s = p["script"]
            if s["files"] != NA and _num(s["words"]):
                G["script"].append(f"The script of my video - {_name(p)} - is {s['words']:,} words long.")
            elif s["files"] == NA and _num(s["spoken_words"]):
                G["script"].append(f"The voice-over of my video - {_name(p)} - has {s['spoken_words']:,} words.")
    how = {"own_reference": ", built with my editor from reference videos", "own_composed": ", built by my editor for my niche",
           "own_builder": ", put together in my editor's animation builder"}
    for (own, origin), ps in groups(lambda p: (p["style"]["own"], p["style"].get("origin"))).items():
        if own is True:
            G["style"].append(f"The look of {_titles(ps)} is a style saved as my own in my editor{how.get(origin, '')}.")
        elif own is False:
            G["style"].append(f"The look of {_titles(ps)} is " + ("a style that was shared with me." if origin in ("shared", "addon") else
                                                                 "a ready-made style of my editor."))
    auto = [p for p in P if p.get("made") == "autopilot"]
    if auto:
        G["made"].append(f"The edit{'s' if len(auto) > 1 else ''} of {_titles(auto)} {'were' if len(auto) > 1 else 'was'} started and run "
                         "by my editor's autopilot.")
    return G


def _edit_says(p):
    """the numbers of ONE project's edit (the one whose timeline is shown), as the files give them"""
    t, e, r, ed = f"my video - {_name(p)} -", p["edit"], p["review"], []
    if p.get("directions") not in (None, NA):
        ed.append(f"The request for {t} carried these rules for the edit: '{p['directions'][:200]}'")
    if _num(e["shots"]):
        ed.append(f"The edit of {t} has {e['shots']:,} shots and {e['graphics']:,} on-screen graphics.")
    fo = e["footage"]
    if isinstance(fo, dict) and fo["groups"].get("video_sites"):
        ed.append(f"{fo['groups']['video_sites']:,} of its {fo['sources']:,} shots are clips from {fo['video_site_videos']:,} different "
                  "online videos" + (f", about {fo['avg_clip_seconds']:g} seconds each" if _num(fo["avg_clip_seconds"]) else "") + ".")
    if _num(p["sound"]["effects"]) and p["sound"]["effects"]:
        ed.append(f"{p['sound']['effects']:,} sound effects are placed on it.")
    if _num(r["shots_replaced"]) and r["shots_replaced"]:
        k = r["shots_replaced"]
        ed.append(f"After review in the editor, {k:,} shot{'s were' if k != 1 else ' was'} replaced with other footage.")
    return ed


def _tool_line(P):
    """the line that says the tool plainly - only for the videos whose project was read (the files show how THOSE were made), each
    one named; with no project read, how they edit is theirs to say"""
    if not P:
        return f"{YOURS}: how you edit and with which tools - name every tool you use, AI tools too]"
    scripted = [p["script"]["files"] != NA for p in P]
    src = "the script and the voice-over" if all(scripted) else "the voice-over" if not any(scripted) else \
        "the voice-over (and the script, where there is one)"
    return (f"I use an AI-assisted editor. For {_titles(P)} it built the edit{'' if len(P) == 1 else 's'} (the shots, the graphics, the "
            f"sound) from {src}.")


def _export_says(p):
    """what the timeline on screen is, when the files hold an export of that video's edit: said as an export, with its day"""
    x, out = p["exports"], []
    for q in x["premiere"]:
        nums = (f": {q['clips']} clips on {q['video_tracks']} video and {q['audio_tracks']} audio tracks"
                if all(_num(q[k]) for k in ("clips", "video_tracks", "audio_tracks")) else "")
        out.append(f"This timeline is my editor's export of that edit for Premiere Pro, made on {str(q['built'])[:10]}{nums}.")
    for q in x["capcut"]:
        out.append(f"This timeline is my editor's export of that edit as a CapCut project, made on {str(q['built'])[:10]}.")
    return out


def beats(a, F, C):
    """the video appeal's beats: [{"n", "start", "end", "title", "screen": [...], "say": [...]}] - they add up to under 5 minutes and
    the channel URL is on screen and said inside the first 30 seconds. SAY lines are sentences this module wrote from the files
    (and the channel address); everything the member says for themselves is a [YOUR WORDS] item."""
    url = a.get("channel") or "<your channel's address>"
    P = [p for p in F.get("projects") or [] if isinstance(p, dict)]
    p0 = P[0] if P else None
    G = _group_says(P)
    pol = POLICY.get(a.get("policy") or "other", POLICY["other"])
    pw = _q(((a.get("answers") or {}).get("policy") or {}).get("text")).replace("]", ")").replace("[", "(")
    fact = lambda xs: [f"SAY (fact from your files): \"{x}\"" for x in xs]         # noqa: E731
    B = []

    def beat(secs, title, screen, say):
        start = B[-1]["end"] if B else 0.0
        B.append({"n": len(B) + 1, "start": start, "end": start + secs, "title": title, "screen": screen, "say": say})

    beat(CARD_S, "Opening card (build makes it)",
         [f"A plain card with the channel's address: {url}"],
         ["(nothing to say - or start beat 2's first line over it)"])
    beat(URL_BY - CARD_S, "The channel, and the decision you answer",
         [f"Your channel page in the browser, the address bar visible ({url}). Scroll the Videos tab slowly."],
         [f"SAY (fact): \"This is my channel: {url}.\"",
          f"{YOURS}: your name, or the name you publish under, and that you run this channel - if a team works on it, say who does what]"]
         + ([f"SAY (the policy you named): \"This video answers YouTube's decision about {pol['name']}.\""]        # (only once THEY named
            if pw and a.get("policy") in ("reused", "inauthentic") else [])                                         #  it: a saved answer)
         + [(f"{YOURS} - the exact words YouTube Studio shows for the decision (you told me: \"{pw}\")]" if pw else
             f"{YOURS}: the exact policy name YouTube Studio shows you - this video answers it by name]")])
    beat(30, "What the channel is, across all of it",
         ["The Videos tab, then the 2-3 videos you named, opened one after the other for a few seconds each.",
          "Not only your best ones: the appeal page asks to cover the whole channel, not hand-picked videos [O:A]."],
         [f"{YOURS}: what the channel is about and who it is for - one sentence]"]
         + _line(a, C, "videos", "which videos represent the channel, by title")
         + [f"(what the policy asks - do not read this out, answer it) {pol['asks']}"])
    sc = []
    if p0 and p0["script"]["files"] != NA:
        sc.append(f"The script of \"{_name(p0)}\" - the real file: {p0['folder']}/{p0['script']['files'][0]}"
                  + (f" ({p0['script']['words']:,} words)" if _num(p0["script"]["words"]) else "") + ".")
    sc += ["Or the document you really wrote it in, with its own history, drafts or notes - only if they exist.",
           "Your research: the sources, tabs or notes you really used."]
    beat(40, "Topic, research, script - your part", sc,
         _line(a, C, "topics", "who picks the topic of a video, and how")
         + _line(a, C, "script", "who writes the script, and how") + fact(G["script"])
         + _line(a, C, "own_input", "what you add of your own: research, commentary, opinion"))
    vk = {p["voice"]["kind"] for p in P}
    vs = []
    if "own_clone" in vk:
        vs.append("Your voice in the studio's My voices (python -m app.open --pane --at my-voices) with its line \"This is my own "
                  "voice\" - and your original recording of yourself, played for a few seconds.")
    if "recording" in vk or not P:
        vs.append("Your recording set-up as it really is: the microphone, the recording app with a real session or the audio file in its folder.")
    if vk & {"stock", "voicebox", "fish", "clone_unrecorded", "permission_clone"}:
        vs.append("The voice as it really is - do not show a microphone session that did not make this voice-over.")
    beat(30, "The voice", vs or ["How the voice-over is really made."],
         fact(G["voice"]) + _line(a, C, "voice", "whose voice it is and how it is recorded or made"))
    es, ex = [], []
    if p0:
        x = p0["exports"]
        have = [f"Premiere Pro project {q['folder']}" for q in x["premiere"]] + [f"CapCut project \"{q['name']}\"" for q in x["capcut"]]
        ex = _export_says(p0)
        es.append(f"Your editor's export of the edit of \"{_name(p0)}\", open in Premiere Pro or CapCut: scroll the whole timeline, show "
                  "the tracks, play 5-10 seconds.")
        es.append("It is on this PC: " + "; ".join(have) + "." if have else
                  f"Make the export first: python -m studio.premiere {p0['slug']}  or  python -m studio.capcut {p0['slug']}  (the "
                  "editor-export skill has the steps) - then run facts and outline again: this beat then carries the export's real numbers.")
    else:
        es.append("The editing project of one of your videos, open in the editor you really use: scroll the whole timeline.")
    es.append("An export is a VIEW of the real edit, made with your editor's export on the day you made it: show it as that. Do not act "
              "out editing for the camera, and do not say you cut it by hand unless you did.")
    tl = _tool_line(P)
    beat(60, "The edit - the timeline of one of your videos", es,
         [tl if tl.startswith(YOURS) else f"SAY (fact - say it plainly): \"{tl}\""]
         + fact(G["made"])
         + ([f"{YOURS}: if other videos on the channel are made another way, say how - leave no tool out]"] if P else [])
         + (fact(ex[:1]) if ex else ([f"{YOURS}: what this timeline is - your editor's export of that video's edit - and the day you "
                                      "made the export]"] if p0 else []))
         + (fact(_edit_says(p0)) if p0 else [])
         + _line(a, C, "review", "what you check, replace and correct yourself before you publish - only what you really do")
         + _line(a, C, "time", "how long one video takes YOU, and what fills those hours"))
    cs = []
    for p in P:
        if p["compare"]:
            cs.append(f"build makes it from the real files: --compare {p['slug']}:<shot>  (shots with their source clip on this PC: "
                      + ", ".join(str(c["shot"]) for c in p["compare"]) + ")")
    beat(30, "A source clip next to your finished shot",
         cs or ["A clip as you found it, next to the same moment in your video - recorded by you (no project here has both on this PC)."],
         (["SAY (fact): \"On the left is the clip as it was found. On the right is the same moment in my video.\""] if cs else [])
         + [f"{YOURS}: what you added at this moment - what your narration says here, your point, the graphic]",
            f"({pol['show']})"])
    beat(25, "Your videos side by side",
         ["Two or three of your videos next to each other (two browser windows, or the Videos tab): their topics, their stories, their "
          "titles and thumbnails - as they really are."],
         fact(G["style"])
         + [f"{YOURS}: how these videos differ from each other - the story, the structure, what you say in each]"]
         + _line(a, C, "style", "whether the look of your videos is your own style or a ready-made one")
         + _line(a, C, "rhythm", "how often you upload, and how your titles and thumbnails change"))
    beat(20, "What you changed, and the close",
         ["Each change, on the channel itself: the new videos, the new voice, the new style."],
         _line(a, C, "changes", "what you changed since the decision - only what is really done; a plan is said as a plan")
         + ["SAY: \"Thank you for reviewing my channel.\""])
    return B


def outline_text(a, F, C):
    aid = a["id"]
    B = beats(a, F, C)
    total = B[-1]["end"]
    route = (((a.get("answers") or {}).get("route") or {}).get("means") or [""])[0]
    L = [f"# Appeal video outline - {aid}", "",
         f"Built {_now()} from your own answers and from facts read in your projects ({', '.join(C['projects']) or 'no project read'}).",
         "Every line below is either a fact your files show (SAY), or yours alone ([YOUR WORDS]). Nothing here is invented -",
         "and nothing may be added that is not true for you.", ""]
    if route == "written":
        L += ["- You told me YouTube Studio offers you the WRITTEN route (a contact with Creator Support): then written_appeal.md is the "
              "one to use, and this video only if Studio asks for one [O:A].", ""]
    L += [f"- TOTAL {_mmss(total)} - under YouTube's 5 minutes [O:A]; build refuses 4:55 or longer. Each recording a little shorter than its beat.",
          "- The channel's address is on screen from 0:00 and said before 0:30 [O:A].",
          "- HOW YOU APPEAR - the Appeal Maker's advice, in this order: (1) you on camera, (2) your live voice over the screen "
          "recordings, (3) your OWN cloned voice reading the script you approved. Creators report that a channel with no visible human "
          "is read as templated [C:P3]. YouTube's page itself says only: \"Show yourself in the video, or provide a voiceover\" [O:A] - "
          "whether a cloned voice counts as that voiceover is NOT CONFIRMED.",
          f"- Narrate in one of: {LANGS} - or add real English subtitles, not auto-generated (build --subs) [O:A].",
          "- A SAY line is a sentence written from your files: say it in your own way, without changing what it states. A [YOUR WORDS] "
          "line is yours alone - a gap to fill, or something you told me: keep it only as it is true. Where it says what your files "
          "back, that much is backed and no more.", ""]
    for b in B:
        L.append(f"## Beat {b['n']} - {_mmss(b['start'])} to {_mmss(b['end'])} ({int(b['end'] - b['start'])} s) - {b['title']}")
        L.append("ON SCREEN (a real file or screen of yours):")
        L += [f"- {s}" for s in b["screen"]]
        L.append("WHAT YOU SAY:")
        L += [f"- {s}" for s in b["say"]]
        L.append("")
    L += ["## Never in this video",
          "- A sentence that is not true for you - also not a small one, also not \"to be safe\".",
          "- Staged evidence: a pretend editing session, footage, drafts, dates or documents made up for the appeal, someone else's "
          "face or voice as yours, a stock voice presented as you. (Your editor's export of a real edit is shown as an export.)",
          "- Anything left out to look better: other channels, deleted videos, the tool you use, a video of the channel.",
          "- Arguing instead of showing (lost income, other channels, unfairness): creators report it fails [C:P3].", ""]
    if C["weak"]:
        L += ["## Before you record",
              f"check named {len(C['weak'])} weak point(s) under YouTube's wording (python -m studio.appeal check {aid}). Change the ones "
              "you can first - and none of them may be hidden.", ""]
    L += [f"Next: python -m studio.appeal how-to-record {aid}   then   python -m studio.appeal build {aid} --screen <your recordings in "
          "beat order> ...", "YOU upload the video (unlisted) and YOU submit the appeal in YouTube Studio - python -m studio.appeal "
          f"checklist {aid}.", NOBODY, ""]
    return L, B


def written_text(a, F, C):
    aid = a["id"]
    P = [p for p in F.get("projects") or [] if isinstance(p, dict)]
    G = _group_says(P)
    pw = _q(((a.get("answers") or {}).get("policy") or {}).get("text")).replace("]", ")").replace("[", "(")
    pol = POLICY.get(a.get("policy") or "other", POLICY["other"])
    par = lambda title, lines: [f"## {title}"] + [f"- {x}" for x in lines] + [""]          # noqa: E731
    fact = lambda xs: [f"FACT (from your files): {x}" for x in xs]                         # noqa: E731
    L = [f"# Written appeal - draft {aid}", "",
         "From the same material as the video outline: facts your files show, and what is yours alone to say.",
         "Where it goes: YouTube Studio > Earn > the appeal option > Start Appeal, which opens a contact with Creator Support; if it is "
         "missing: https://support.google.com/youtube/gethelp [O:A].",
         "Its length limit, fields and required content are NOT CONFIRMED officially: fit what the form on your screen shows. Creators "
         "advise to keep it short and answer the policy the decision names [C:P2]. Never paste it into the appeal video's description [O:A].",
         "", f"Channel: {a.get('channel') or YOURS + ': your channel address]'}",
         "Decision I am answering: " + (f"{YOURS} - the exact words YouTube Studio shows (you told me: \"{pw}\")]" if pw else
                                        YOURS + ": the exact words YouTube Studio shows]"), ""]
    L += par("1. Who I am and what the channel is", [f"{YOURS}: who you are, what the channel is about, who it is for]"]
             + _line(a, C, "videos", "the videos that represent the channel"))
    L += par("2. How a video is made - my part",
             _line(a, C, "topics", "who picks the topics") + _line(a, C, "script", "who writes the scripts, and how") + fact(G["script"])
             + _line(a, C, "voice", "whose voice it is") + fact(G["voice"])
             + [_tool_line(P) if not P else "FACT (say it plainly): " + _tool_line(P)] + fact(G["made"])
             + (fact(_edit_says(P[0])) if P else []) + fact(G["style"]) + _line(a, C, "style", "your own style, or a ready-made one")
             + _line(a, C, "review", "what you check and change yourself") + _line(a, C, "time", "your own hours on a video"))
    L += par("3. What I add of my own", _line(a, C, "own_input", "your research, commentary, opinion")
             + [f"(the policy, for you - not for the text) {pol['asks']}"])
    L += par("4. What I changed since the decision", _line(a, C, "changes", "what is really changed; a plan is said as a plan"))
    L += par("5. What I can show", ["The appeal video (unlisted, on this channel), if YouTube Studio asks for one, shows each point above on screen.",
                                    f"{YOURS}: anything else you can really show if asked - never offer what does not exist]"])
    L += ["Every [YOUR WORDS] line is yours alone: fill the gap, or keep what you told me only as it is true. " + NOBODY, ""]
    return L


def outline(aid):
    a = load(aid)
    F = load_facts(aid)
    C = run_check(a, F)
    _stop_if_contradicted(a, C, "an outline")
    if not a.get("channel"):
        raise AppealError("the outline needs the channel's address (it must be on screen in the first 30 seconds): ask it, then "
                          f"python -m studio.appeal answer {aid} channel \"<their words>\"")
    L, B = outline_text(a, F, C)
    if not B[-1]["end"] < LIMIT or not B[1]["end"] <= URL_BY:
        raise AppealError("the outline's own timings broke YouTube's limits - tell Rona (a bug report): nothing was written")
    d = _adir(aid)
    _wt(os.path.join(d, "appeal_outline.md"), "\n".join(L))
    _wt(os.path.join(d, "written_appeal.md"), "\n".join(written_text(a, F, C)))
    _wt(os.path.join(d, "narration_draft.txt"), "\n".join(narration_draft(B)) + "\n")
    return {"outline": os.path.join(d, "appeal_outline.md"), "written": os.path.join(d, "written_appeal.md"), "beats": B,
            "seconds": B[-1]["end"], "weak": len(C["weak"])}


def narration_draft(B):
    """the outline's lines as plain text, beat by beat: where a narration script starts (for the member's own cloned voice, or to
    read from). The SAY lines are plain sentences; every [YOUR WORDS ...] bracket is the member's to resolve - a gap to fill, or
    something they told that no file shows, to keep only as it is true. build reads no script that still has a bracket."""
    out = []
    for b in B:
        for s in b["say"]:
            m = re.match(r'SAY[^:"]*: "(.*)"$', s)
            if m:
                out.append(m.group(1))
            elif s.startswith(YOURS):
                out.append(s[:s.index("]") + 1])
        out.append("")
    return out


# ------------------------------------------------------------------ the checklist + how to record
def checklist_text(a=None):
    aid = (a or {}).get("id") or "<id>"
    dl = (a or {}).get("answers", {}).get("deadline") if a else None
    L = [f"APPEAL CHECKLIST" + (f" - {aid}" if a else ""), BAR,
         f"[O:x] = an official YouTube source, [C:x] = creator-reported; the sources are listed at the end. Read on {FACTS_CHECKED}:",
         "YouTube changes these pages - when the words YouTube Studio or a help page shows you differ, theirs win.", "",
         "THE VIDEO APPEAL - what YouTube's appeal page asks (offered only to eligible channels; Studio decides the route) [O:A]",
         "  [ ] Under 5 minutes [O:A].  (build refuses 4:55 or longer, so the upload never lands on the limit.)",
         "  [ ] Unlisted - not private, not public [O:A]. Creators report a private appeal video fails [C:P1,P3].",
         "  [ ] A NEW upload, on the channel under appeal, submitted from the owner's account [O:A].",
         "  [ ] The channel's URL within the first 30 seconds [O:A]. The page says include - not whether shown or spoken: the opening",
         "      card shows it and the outline has you say it.",
         "  [ ] Video only: no appeal information in the description [O:A].",
         f"  [ ] Narrated in a supported language - {LANGS} -",
         "      or with English subtitles that are not auto-generated [O:A]  (build --subs <your .srt>).",
         "  [ ] It refers to the monetisation policies, addresses the specific parts and gives examples of how the channel complies [O:A].",
         "  [ ] It covers the whole channel, not hand-picked videos [O:A].",
         "  [ ] It shows visually how the content was filmed or edited, tied to videos that are on the channel [O:A].",
         "  [ ] Face and voice are options, not obligations - the page's words: \"Show yourself in the video, or provide a voiceover\"",
         "      [O:A]. A video with neither: NOT CONFIRMED officially.",
         "  [ ] Music artists: show how the music is made and who else contributed [O:A].",
         "  [ ] A script, raw footage, a voice-over session, an editing timeline: NOT named on YouTube's page - they are how creators",
         "      read its filming-and-editing requirement [C:P2,P3]. Show the ones that really exist for your videos; never make one up.",
         "      (Your editor's export of a video's real edit is shown as exactly that: an export, with the day it was made.)",
         "",
         "BEFORE YOU APPEAL",
         "  [ ] Do not delete videos first: the channel is judged as it stands [O:A].",
         "  [ ] The deadline is the date YouTube Studio shows next to Start Appeal [O:A]."
         + (f"  You told me: \"{_q(dl.get('text'))}\"." if dl else "  (not asked yet)"),
         "      What the help pages say: 21 days for a suspended channel, from the suspension [O:A,D,G], and for a rejected application",
         "      [O:B,C] - those two pages do not say what starts that clock - and 7 days after a scheduled-suspension notice, where",
         "      appealing pauses the suspension [O:A,D]. Count nothing yourself: use the date Studio shows you.",
         "  [ ] Say only what is true. YouTube's Terms forbid misusing any appeals process, including groundless or frivolous",
         "      submissions [O:J]; its creator-integrity rule says partners must be who they say they are and must not misrepresent",
         "      themselves or use deceptive practices - the sanction is removal from the programme or channel termination [O:F].",
         "      (A rule about one untrue sentence inside an appeal: NOT CONFIRMED officially - the rules above are the ones that are.)",
         "  [ ] No other channel to get around the decision, and no programme application from a related channel during a suspension:",
         "      the risk is the termination of every channel [O:F]. Violations can disable monetisation on all of an owner's accounts [O:F].",
         "  [ ] AI: cloning your own voice needs no disclosure [O:H]; AI-copying another person's voice so that it looks authorised is",
         "      impersonation [O:K]. A monetisation rule about AI voice-overs: NOT CONFIRMED officially. Realistic AI-made or altered",
         "      content is disclosed at upload [O:H].",
         "",
         "YOUR OWN STEPS - the tool and Claude never upload the video and never submit the appeal",
         f"  1. Watch appeals/{aid}/appeal.mp4 from start to end. Everything said and shown in it is true for you - or it is not sent.",
         "  2. YOU upload it to the channel under appeal: a new upload, UNLISTED, nothing about the appeal in its description [O:A].",
         "  3. YOU copy the video's URL, open YouTube Studio > Earn, start the appeal, paste the URL and press Submit [O:A].",
         "     The written route: Earn > the appeal option > Start Appeal opens a contact with Creator Support; if it is missing:",
         "     https://support.google.com/youtube/gethelp [O:A]. Its length limit and fields: NOT CONFIRMED - fit what the form shows.",
         "  4. Then you wait. YouTube says it decides within 14 days and, if you win, approves or re-approves within 30 days [O:A];",
         "     creators report answers from 30 minutes to a few days [C:P3,P4].",
         "",
         "IF THE APPEAL IS REJECTED",
         "  - Re-apply 90 days after the suspension or rejection date [O:A,G]. No second appeal after a rejected pre-suspension appeal",
         "    [O:A,D]; in other cases a second appeal is NOT CONFIRMED officially - check what Studio shows you.",
         "  - Re-applying WITHOUT an appeal: 30 days after a first rejection; 90 days after a later rejection, an earlier re-application",
         "    or a suspension [O:B,C,D]. A re-application review takes about a month [O:B].",
         "  - The help pages disagree on some of these numbers [O:A] [O:B,C] [O:E]: trust the date YouTube Studio displays.",
         "  - From 2027-02-01 new applicants need 8,000 watch hours or 20 million Shorts views [O:L]; whether re-applicants are covered",
         "    is NOT CONFIRMED officially.",
         "  - In the EU an out-of-court dispute settlement is also open [O:A].",
         "", NOBODY, "", "SOURCES"]
    L += [f"  {k:3s} {name} - {url}" for k, (name, url) in SRC.items()]
    return L


def record_text(a=None, B=None):
    aid = (a or {}).get("id") or "<id>"
    L = ["HOW TO RECORD YOUR SCREEN - your own recordings (the tool starts no capture)", BAR,
         "Windows 10 / 11 - Xbox Game Bar",
         "  1. Open the window to show (the browser with your channel, Premiere Pro, CapCut, your script).",
         "  2. Win+Alt+R starts recording that window; Win+Alt+R again stops it.",
         "  3. To narrate while you record: Win+G opens the Game Bar - turn the microphone on in its Capture box (Win+Alt+M switches it).",
         "  4. The recording is an .mp4 in your Videos\\Captures folder.",
         "  Game Bar records ONE app window at a time and not the desktop or File Explorer: one file per beat is what build wants anyway.",
         "macOS - the Screenshot toolbar",
         "  1. Shift+Cmd+5, then Record Entire Screen or Record Selected Portion.",
         "  2. Options: pick your microphone to narrate while you record, then Record.",
         "  3. Stop with the Stop button in the menu bar (or Cmd+Ctrl+Esc). The .mov lands on the Desktop (or where Options says).",
         "",
         "One file per beat, named in order (2_channel.mp4, 3_videos.mp4 ...). Keep each a little shorter than its beat.",
         "Who speaks: you on camera, or your live voice while you record (the Appeal Maker's first advice) - or record silently and narrate afterwards into ONE",
         "audio file (build --voice <file>), or let your OWN cloned voice read the script you approved (build --voice clone:<id>",
         "--script <file> --approved). Never a stock voice, never someone else's.",
         "Close what you do not want on screen (mail, chats, tabs) - not to hide anything from the appeal, only what is private and not part of it.",
         "", "WHAT TO SHOW IN EACH BEAT" + (f" (appeals/{aid}/appeal_outline.md has what you say)" if a else "")]
    if B:
        for b in B:
            L.append(f"  Beat {b['n']} - {_mmss(b['start'])} to {_mmss(b['end'])} - {b['title']}")
            L += [f"      {s}" for s in b["screen"]]
    else:
        L += ["  1. the opening card with your channel's address (build makes it)   2. your channel page, its address visible, in the "
              "first 30 seconds", "  3. the videos that represent the channel   4. your script document and your research   5. your voice: "
              "the recording, or your cloned-voice profile", "  6. the editing project of one of your videos open in Premiere Pro or "
              "CapCut   7. a source clip next to your finished shot", "  8. your videos side by side   9. what you changed since the decision",
              f"  (python -m studio.appeal outline {aid} writes the beats with their times and your own lines)"]
    L += ["", f"Then: python -m studio.appeal build {aid} --screen <file of beat 2> <file of beat 3> ... [--compare <slug>:<shot>]",
          "      \"<file>#0:10-1:05\" takes only that part of a recording."]
    return L


# ------------------------------------------------------------------ build: the appeal video, from the member's own recordings
VF = ("scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30,"
      "format=yuv420p")
ENC_A = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
SILENCE = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]


def _enc_v(crf):
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", "30"]


def _foreign(path):
    """a file from the tool's own folders -> why it is not a screen recording / a narration of the member's, else None. NOTHING under
    projects/ is one: its files are downloaded footage, the renderer's copies of it, exports, podcast episodes and the videos' own
    sound - wherever in the project they sit"""
    for base, why in ((PROJ, "a project's folder (downloaded footage, renders, exports and the videos' own sound live there)"),
                      (USTYLES, "a Video Reaper style's folder (reference videos of other channels)"),
                      (VOICES, "the voices folder"), (os.path.join(ROOT, "library"), "the tool's library"),
                      (os.path.join(ROOT, "research"), "the tool's research folder"),
                      (os.path.join(ROOT, "script_lab"), "the Script Reaper's folder"),
                      (os.path.join(ROOT, "output"), "the tool's output folder"), (os.path.join(ROOT, "temp"), "the tool's temp folder")):
        if _inside(base, path):
            return why
    return None


def _secs(txt):
    try:
        parts = [float(x) for x in str(txt).split(":")]
    except ValueError:
        return None
    return sum(v * 60 ** i for i, v in enumerate(reversed(parts))) if 1 <= len(parts) <= 3 else None


def _cut_arg(val):
    """"<file>" or "<file>#<from>-<to>" (seconds or m:ss) -> (path, from | None, to | None)"""
    v = str(val)
    if os.path.isfile(v):
        return os.path.abspath(v), None, None
    f, sep, rng = v.rpartition("#")
    m = re.fullmatch(r"\s*([\d:.]+)\s*-\s*([\d:.]+)\s*", rng) if sep else None
    if m and os.path.isfile(f):
        a0, a1 = _secs(m.group(1)), _secs(m.group(2))
        if a0 is None or a1 is None or a1 <= a0:
            raise AppealError(f"{val}: the part to take is <from>-<to>, e.g. \"{f}#0:10-1:05\"")
        return os.path.abspath(f), a0, a1
    raise AppealError(f"there is no recording {val} (a file of your own screen recording; \"<file>#0:10-1:05\" takes a part of it)")


def voice_spec(voice, script=None, approved=False):
    """who narrates -> None (the recordings keep their own sound: the member speaking live) | {"mode": "file", ...} (their own
    narration file) | {"mode": "clone", ...} (their OWN cloned voice + the script they approved). Every refusal is made here,
    before anything is encoded."""
    if not voice:
        if script or approved:
            raise AppealError("--script and --approved go with --voice clone:<id> (your own cloned voice reading the script you approved)")
        return None
    v = str(voice).strip()
    if v.lower().startswith("clone:"):
        meta = voice_record(v)
        if not meta:
            raise AppealError(f"REFUSED: there is no saved voice {v} on this PC (python -m studio.voices list). The appeal is narrated "
                              "by YOU: record it, or use a clone of your OWN voice.")
        who, say = clone_owner(meta)
        if who != "own":
            raise AppealError(f"REFUSED: {v} is {say}. Only YOUR OWN voice narrates your appeal"
                              + (" - never another person's, even with their permission." if who == "permission" else
                                 ". What would make it right: add your voice again with the sentence \"This is my own voice\" (the "
                                 "voices skill) - or record the narration yourself."))
        if not script or not os.path.isfile(script):
            raise AppealError("REFUSED: a cloned voice reads a script YOU approved - give it: --script <the narration text file>")
        txt = _text(script) or ""
        if not txt.strip():
            raise AppealError(f"{script} is empty - the narration your voice reads is missing")
        if "[your words" in txt.lower():
            raise AppealError("REFUSED: the script still has [YOUR WORDS] brackets - only you can fill a gap or decide to keep what you "
                              "told (only as it is true, and shown on screen). Then approve the whole text.")
        if not approved:
            raise AppealError("REFUSED: your cloned voice only reads a script you approved. Show the member the whole text; after "
                              "their own yes to it in the chat, run build again with --approved (Claude never adds it by itself).")
        return {"mode": "clone", "id": meta["id"], "name": meta.get("name") or meta["id"], "script": os.path.abspath(script),
                "words": len(txt.split()), "sha256": hashlib.sha256(txt.encode("utf-8")).hexdigest()}
    if os.path.isfile(v):
        why = _foreign(v)
        if why:
            raise AppealError(f"REFUSED: {v} is in {why} - that is not a narration of yours")
        pr = _probe(v)
        if not pr or not pr["audio"] or not _num(pr["seconds"]):
            raise AppealError(f"{v} has no sound that can be read - record your narration as a normal audio file (wav, mp3, m4a)")
        tag = _ai_tag(pr["tags"])
        if tag:
            meta = None if re.search(r"\((edge-tts|voicebox)\)\s*$", tag, re.I) else voice_record(tag)
            if meta and clone_owner(meta)[0] == "own":
                raise AppealError(f"REFUSED as a plain file: {v} was made with your cloned voice '{tag}'. Build it as --voice "
                                  f"clone:{meta['id']} --script <the text> --approved, so the script you approved is on record.")
            raise AppealError(f"REFUSED: {v} is a generated voice (its file says \"AI voice: {tag}\") - a stock or unrecorded voice "
                              "never narrates an appeal as you. Record it yourself, or use a clone of your OWN voice.")
        return {"mode": "file", "path": os.path.abspath(v), "seconds": float(pr["seconds"])}
    raise AppealError(f"REFUSED: \"{v}\" is not a recording of yours" + (" - it is a stock text-to-speech voice" if EDGE_RE.match(v)
                      or v.lower().startswith(("voicebox:", "fish:")) else " (no such file)")
                      + ". The appeal is narrated by YOU: speak while you screen-record, give your own narration file, or use a clone "
                        "of your OWN voice (--voice clone:<id> --script <file> --approved).")


def clone_say(voice_id, script_path, out_path):
    """the member's own cloned voice reads the approved script, with the tool's own voice command, as it is (studio.voices say)"""
    r = subprocess.run([sys.executable, "-m", "studio.voices", "say", "clone:" + voice_id, "--file", script_path, "-o", out_path],
                       cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not os.path.isfile(out_path):
        raise AppealError("your cloned voice could not read the script: " + ((r.stderr or r.stdout or "").strip()[-400:] or "no output")
                          + "  (python -m studio.voices doctor says what is missing - or record the narration yourself)")
    return out_path


def _font(size):
    from PIL import ImageFont
    for n in ("InterTight-600.ttf", "Inter.ttf", "Archivo-800.ttf", "Montserrat-Bold.ttf", "DMSans.ttf"):
        p = os.path.join(FONTS, n)
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:                           # noqa: BLE001 - the next font
                continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _fit(d, text, font, width):
    text = str(text)
    while len(text) > 4 and d.textlength(text, font=font) > width:
        text = text[:-5].rstrip() + "..."
    return text


def card_png(path, url):
    """the opening card: plain, the channel's address as large as it fits"""
    from PIL import Image, ImageDraw
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), (16, 18, 24))
    d = ImageDraw.Draw(im)
    size = 112
    while size > 44 and d.textlength(url, font=_font(size)) > W - 240:
        size -= 4
    f1, f2 = _font(46), _font(size)
    for text, y, font, fill in (("Appeal video for the YouTube channel", 380, f1, (170, 176, 188)), (url, 480, f2, (255, 255, 255))):
        d.text(((W - d.textlength(text, font=font)) / 2, y), text, font=font, fill=fill)
    d.rectangle([(W - 520) // 2, 480 + size + 44, (W + 520) // 2, 480 + size + 48], fill=(245, 165, 36))
    im.save(path)


def compare_png(path, left, right, image=False):
    """the frame around "source clip | finished shot": what each side is, in plain words"""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1920, 1080), (16, 18, 24))
    d = ImageDraw.Draw(im)
    fh, fs = _font(40), _font(28)
    d.text((16, 170), ("SOURCE PICTURE" if image else "SOURCE CLIP") + " - as it was found", font=fh, fill=(245, 165, 36))
    d.text((968, 170), "THE SAME MOMENT IN MY VIDEO", font=fh, fill=(245, 165, 36))
    d.text((16, 800), _fit(d, left, fs, 936), font=fs, fill=(170, 176, 188))
    d.text((968, 800), _fit(d, right, fs, 936), font=fs, fill=(170, 176, 188))
    im.save(path)


def _run(cmd, cwd=None, what="ffmpeg"):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise AppealError(f"{what} failed: " + ((r.stderr or "").strip()[-500:] or f"exit {r.returncode}"))
    return r


def build(aid, segments, voice=None, script=None, approved=False, subs=None, card_seconds=CARD_S, log=print):
    """appeals/<id>/appeal.mp4 from the member's OWN recordings: the opening card, then `segments` in their order - [("screen",
    "<file>[#a-b]"), ("compare", "<slug>:<shot>"), ...] - 1080p H.264 + AAC. Refused: an answer contradicted by the files, no
    recording, a stock / another person's / an unrecorded voice, a cloned voice without an approved script, 4:55 or longer."""
    a = load(aid)
    F = load_facts(aid)
    _stop_if_contradicted(a, run_check(a, F), "an appeal video")
    url = a.get("channel")
    if not url:
        raise AppealError(f"the opening card needs the channel's address: python -m studio.appeal answer {aid} channel \"<their words>\"")
    if not any(k == "screen" for k, _ in segments or []):
        raise AppealError("build needs at least one screen recording of your own (--screen <file>): python -m studio.appeal "
                          f"how-to-record {aid}")
    if not _num(card_seconds) or not 5 <= card_seconds <= 15:
        raise AppealError("the opening card stays 5 to 15 seconds")
    nar = voice_spec(voice, script, approved)            # every voice refusal, before anything else
    if subs and (not os.path.isfile(subs) or not (_text(subs) or "").strip()):
        raise AppealError(f"there is no subtitle file {subs} (your own English subtitles as an .srt - not auto-generated)")
    ff = _ff("ffmpeg")
    byslug = {p["slug"]: p for p in F.get("projects") or [] if isinstance(p, dict)}
    plan = [{"kind": "card", "seconds": float(card_seconds), "what": "the opening card"}]
    for kind, val in segments:
        if kind == "screen":
            path, a0, a1 = _cut_arg(val)
            why = _foreign(path)
            if why:
                raise AppealError(f"REFUSED: {val} is in {why} - build takes YOUR OWN screen recordings. A source clip of a project is "
                                  "only shown next to your finished shot (--compare <slug>:<shot>), labelled as the source.")
            pr = _probe(path)
            if not pr or not pr["video"] or not _num(pr["seconds"]):
                raise AppealError(f"{val} is not a video that can be read - record it again (python -m studio.appeal how-to-record)")
            a1 = min(a1, pr["seconds"]) if a1 is not None else None
            if a0 is not None and a0 >= pr["seconds"]:
                raise AppealError(f"{val}: the recording is only {_mmss(pr['seconds'])} long")
            plan.append({"kind": "screen", "path": path, "from": a0, "to": a1, "audio": pr["audio"],
                         "seconds": (a1 - a0) if a0 is not None else pr["seconds"], "what": os.path.basename(path)})
        else:
            slug, _, shot = str(val).rpartition(":")
            if slug not in byslug:
                raise AppealError(f"--compare {val}: '{slug}' is not a project this appeal read - run python -m studio.appeal facts "
                                  f"{aid} <slug> ... first (the side-by-side is cut from those real files only)")
            _s, pd = _project_dir(slug)
            pj, sj = _j(os.path.join(pd, "plan.json")), _j(os.path.join(pd, "sources.json"))
            video = _video_fact(pd, _j(os.path.join(pd, "job.json")))
            row, why = _compare_row(pd, pj if isinstance(pj, dict) else None, sj if isinstance(sj, dict) else None, video, shot)
            if not row:
                raise AppealError(f"--compare {val}: {why}")
            secs = min(6.0, row["end"] - row["start"] - 0.45)
            plan.append({"kind": "compare", "slug": slug, "row": row, "seconds": secs, "what": f"{slug} shot {row['shot']}",
                         "left": os.path.join(pd, *row["source_file"].split("/")), "right": os.path.join(PROJ, *video["file"].split("/")[1:]),
                         "title": byslug[slug].get("title") or slug})
    pic = sum(s["seconds"] for s in plan)

    def too_long(total, why=""):
        rows = "\n".join(f"   {_mmss(s['seconds']):>5s}  {s['what']}" for s in plan)
        return AppealError(f"REFUSED: the appeal video would be {_mmss(total)} - build stops at 4:55 (YouTube's page: under 5 minutes)."
                           f"{why}\n{rows}\nCut {int(total - LIMIT) + 5} seconds or more: a shorter recording, or a part of one "
                           "(\"<file>#0:10-1:05\").")

    if pic >= LIMIT:
        raise too_long(pic)
    if nar and nar["mode"] == "file" and max(pic, nar["seconds"]) >= LIMIT:
        raise too_long(max(pic, nar["seconds"]), f" Your narration is {_mmss(nar['seconds'])} long.")
    if nar and nar["mode"] == "clone" and nar["words"] / 2.2 >= LIMIT:
        raise too_long(nar["words"] / 2.2, f" The script has {nar['words']} words - about that long when it is read.")
    d = _adir(aid)
    work = os.path.join(d, "work")                       # the media files are written here and in appeals/<id>/ only
    if not _inside(DIR, work):
        raise AppealError("the Appeal Maker only writes inside appeals/")
    shutil.rmtree(work, ignore_errors=True)
    try:
        os.makedirs(work, exist_ok=True)
    except OSError as e:
        raise AppealError(f"appeals/{aid}/work could not be made ({type(e).__name__}) - close any program that has a file of it open")
    try:
        if nar and nar["mode"] == "clone":
            log(f"[appeal] your cloned voice '{nar['name']}' reads the script you approved ({nar['words']} words) ...")
            _wt(os.path.join(d, "narration.txt"), _text(nar["script"]) or "")
            npath = clone_say(nar["id"], nar["script"], os.path.join(work, "narration.mp3"))
            pr = _probe(npath)
            if not pr or not pr["audio"] or not _num(pr["seconds"]):
                raise AppealError("the cloned voice made no sound that can be read - python -m studio.voices doctor")
            nar.update(path=npath, seconds=float(pr["seconds"]))
            if max(pic, nar["seconds"]) >= LIMIT:
                raise too_long(max(pic, nar["seconds"]), f" The narration came out {_mmss(nar['seconds'])} long.")
        mute = bool(nar)
        files = []
        for i, s in enumerate(plan):
            out = os.path.join(work, f"seg_{i:02d}.mp4")
            log(f"[appeal] {i + 1}/{len(plan)} {s['what']} ({_mmss(s['seconds'])})")
            if s["kind"] == "card":
                card_png(os.path.join(work, "card.png"), url)
                _run([ff, "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", os.path.join(work, "card.png")]
                     + SILENCE + ["-t", f"{s['seconds']:.3f}", "-vf", VF] + _enc_v(16) + ENC_A + [out], what="the opening card")
            elif s["kind"] == "screen":
                cmd = [ff, "-y", "-hide_banner", "-loglevel", "error"]
                cmd += ["-ss", f"{s['from']:.3f}", "-to", f"{s['to']:.3f}"] if s["from"] is not None else []
                cmd += ["-i", s["path"]]
                if s["audio"] and not mute:
                    cmd += ["-map", "0:v:0", "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0"]
                else:
                    cmd += SILENCE + ["-map", "0:v:0", "-map", "1:a:0", "-shortest"]
                _run(cmd + ["-vf", VF] + _enc_v(16) + ENC_A + [out], what=f"reading {s['what']}")
            else:
                r, n = s["row"], s["seconds"]
                compare_png(os.path.join(work, f"cmp_{i:02d}.png"), f"source: {r['platform']} - {r['source_title']}",
                            f"at {_mmss(r['start'])} in: {s['title']}", image=r["image"])
                pane = "scale=936:526:force_original_aspect_ratio=decrease,pad=936:526:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30"
                cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", os.path.join(work, f"cmp_{i:02d}.png")]
                cmd += (["-loop", "1", "-framerate", "30", "-i", s["left"]] if r["image"] else ["-i", s["left"]])
                cmd += ["-ss", f"{r['start'] + 0.45:.3f}", "-i", s["right"]]
                rp = _probe(s["right"])
                keep = bool(rp and rp["audio"]) and not mute
                cmd += [] if keep else SILENCE
                fc = (f"[1:v]{pane},tpad=stop_mode=clone:stop_duration={n:.3f}[l];[2:v]{pane}[r];[0:v]fps=30[b];"
                      f"[b][l]overlay=16:250[t];[t][r]overlay=968:250,format=yuv420p[v]")
                cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "2:a:0" if keep else "3:a:0", "-t", f"{n:.3f}"]
                _run(cmd + _enc_v(16) + ENC_A + [out], what=f"the side-by-side of {s['what']}")
            files.append(out)
        total = max(pic, nar["seconds"]) if nar else pic
        hold = max(0.0, total - pic)
        final = os.path.join(work, "appeal.mp4")

        def join(burn):
            cmd = [ff, "-y", "-hide_banner", "-loglevel", "error"]
            for f in files:
                cmd += ["-i", os.path.basename(f)]
            n = len(files)
            if nar:
                cmd += ["-i", nar["path"]]
                fc = "".join(f"[{i}:v:0]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cv]"
                fc += f";[{n}:a:0]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad[ca]"
            else:
                fc = "".join(f"[{i}:v:0][{i}:a:0]" for i in range(n)) + f"concat=n={n}:v=1:a=1[cv][ca]"
            vl = "cv"
            if hold > 0.05:
                fc += f";[{vl}]tpad=stop_mode=clone:stop_duration={hold:.3f}[hv]"
                vl = "hv"
            if burn:
                fc += f";[{vl}]subtitles=subs.srt[sv]"
                vl = "sv"
            cmd += ["-filter_complex", fc, "-map", f"[{vl}]", "-map", "[ca]", "-t", f"{total:.3f}"]
            return _run(cmd + _enc_v(20) + ENC_A + ["-movflags", "+faststart", "appeal.mp4"], cwd=work, what="joining the appeal video")

        burned = False
        log(f"[appeal] joining {len(files)} segments" + (" under your narration" if nar else "") + (" with your subtitles" if subs else ""))
        if subs:
            shutil.copyfile(subs, os.path.join(work, "subs.srt"))
            try:
                join(True)
                burned = True
            except AppealError as e:
                log(f"[appeal] the subtitles could not be drawn into the picture ({str(e)[-160:]}) - the video is made without them; "
                    "upload the .srt with the video instead")
                join(False)
        else:
            join(False)
        pr = _probe(final)
        if not pr or not pr["video"] or not _num(pr["seconds"]):
            raise AppealError("the joined video could not be read back - nothing was delivered")
        if pr["seconds"] >= LIMIT:
            raise too_long(pr["seconds"])
        dst = os.path.join(d, "appeal.mp4")
        try:
            os.replace(final, dst)
        except PermissionError:                          # Windows: the earlier appeal.mp4 is open in a player
            raise AppealError(f"appeals/{aid}/appeal.mp4 is open in another program - close the video player, then run build again")
        if subs:
            shutil.copyfile(subs, os.path.join(d, "appeal.en.srt"))
        if nar and nar["mode"] == "clone":
            a["script"] = {"sha256": nar["sha256"], "words": nar["words"], "approved_at": _now(), "voice": "clone:" + nar["id"]}
            save(a)
        res = {"video": dst, "seconds": round(pr["seconds"], 2), "size": [pr["w"], pr["h"]], "vcodec": pr["vcodec"], "acodec": pr["acodec"],
               "built": _now(), "voice": {"mode": nar["mode"] if nar else ("live" if any(s.get("audio") for s in plan if s["kind"] == "screen")
                                                                          else "none"),
                                          **({"clone": nar["id"]} if nar and nar["mode"] == "clone" else {})},
               "subtitles": "burned in" if burned else ("appeal.en.srt (upload it with the video)" if subs else "none"),
               "hold_last_seconds": round(hold, 2),
               "segments": [{"kind": s["kind"], "what": s["what"], "seconds": round(s["seconds"], 2)} for s in plan]}
        _wj(os.path.join(d, "build.json"), res)
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ the console
def show_text(a):
    aid = a["id"]
    L = [f"APPEAL {aid} - made {a.get('created')}", f"  channel : {a.get('channel') or '(not asked yet)'}",
         f"  policy  : {POLICY[a['policy']]['name'] if a.get('policy') in POLICY else '(not asked yet)'}",
         f"  projects: {', '.join(a.get('projects') or []) or '(none read yet - facts)'}", "  answers :"]
    for k in KEYS:
        r = a["answers"].get(k)
        L.append(f"    {k:10s} " + (f"\"{_q(r['text'])[:110]}\"" + (f"  ({', '.join(r['means'])})" if r.get("means") else "")
                                    + f"  [{r['at']}]" if r else "(given with new --channel)" if k == "channel" and a.get("channel") else "-"))
    for x in a.get("left_out") or []:
        L.append(f"  left out: {x.get('slug')} ({x.get('at')}) - their words: \"{_q(x.get('words'))[:110]}\"")
    old = stale_outputs(a)
    if old:
        L.append("  OUT OF DATE (made before the last answer / the last reading of the facts): " + ", ".join(old))
    miss = missing(a)
    if miss:
        L += ["", f"STILL TO ASK ({len(miss)}) - one at a time, their answer saved word for word:"]
        for k in miss:
            L += question_lines(QBY[k], aid, KEYS.index(k) + 1)
    d = _adir(aid)
    have = lambda f: os.path.isfile(os.path.join(d, f))                 # noqa: E731
    nxt = ("ask the next question above" if miss else f"python -m studio.appeal facts {aid} <slug> [<slug> ...]" if not a.get("projects")
           else f"python -m studio.appeal check {aid}" if not have("check.json") else f"python -m studio.appeal outline {aid}"
           if not have("appeal_outline.md") else f"python -m studio.appeal how-to-record {aid}, then build" if not have("appeal.mp4")
           else f"the member watches appeals/{aid}/appeal.mp4, uploads it unlisted and submits the appeal themselves (checklist)")
    return L + ["", "NEXT: " + nxt]


class _Seg(argparse.Action):
    """--screen / --compare, kept in the order they were typed: that is the order of the video"""

    def __call__(self, parser, ns, values, option_string=None):
        segs = list(getattr(ns, "segments", None) or [])
        segs += [("screen" if option_string == "--screen" else "compare", v) for v in values]
        ns.segments = segs


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m studio.appeal", description="Appeal Maker: an honest appeal from the member's real "
                                 "process and real project files. The member uploads and submits it themselves.")
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("new"); p.add_argument("--policy", choices=["reused", "inauthentic", "other"]); p.add_argument("--channel")
    p = sp.add_parser("answer"); p.add_argument("id"); p.add_argument("key"); p.add_argument("words", nargs="+")
    p.add_argument("--means"); p.add_argument("--date"); p.add_argument("--hours", type=float)
    p = sp.add_parser("show"); p.add_argument("id")
    sp.add_parser("list")
    p = sp.add_parser("facts"); p.add_argument("id"); p.add_argument("slugs", nargs="*")
    p = sp.add_parser("forget"); p.add_argument("id"); p.add_argument("slug"); p.add_argument("words", nargs="*")
    sp.add_parser("videos")
    for c in ("check", "outline"):
        p = sp.add_parser(c); p.add_argument("id")
    for c in ("checklist", "how-to-record"):
        p = sp.add_parser(c); p.add_argument("id", nargs="?")
    p = sp.add_parser("build"); p.add_argument("id")
    p.add_argument("--screen", nargs="+", action=_Seg, dest="segments", default=[], metavar="RECORDING")
    p.add_argument("--compare", nargs="+", action=_Seg, dest="segments", metavar="SLUG:SHOT")
    p.add_argument("--voice"); p.add_argument("--script"); p.add_argument("--approved", action="store_true")
    p.add_argument("--subs"); p.add_argument("--card-seconds", type=float, default=CARD_S)
    try:
        o = ap.parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    say = lambda lines: print("\n".join(lines), flush=True)             # noqa: E731
    try:
        if o.cmd == "new":
            a = new(o.policy, o.channel)
            aid = a["id"]
            say([f"APPEAL {aid} - kept in appeals/{aid}/ on this PC", BAR,
                 "Ask the member these questions ONE BY ONE, in plain calm words, and save each answer word for word.",
                 "Never answer one for them, never improve an answer. What they do not know yet stays open."]
                + [ln for i, q in enumerate(QUESTIONS, 1) for ln in question_lines(q, aid, i)
                   + ([f"     (already saved: {a['channel']} - only confirm it with them)"] if q["key"] == "channel" and a.get("channel") else [])
                   + ([f"     (--policy {a['policy']} is noted; still ask for the exact words Studio shows and save them)"]
                      if q["key"] == "policy" and a.get("policy") else []) + [""]]
                + [f"Then: python -m studio.appeal facts {aid} <the project of each video they named that was made in this studio>",
                   f"      python -m studio.appeal check {aid}", NOBODY])
        elif o.cmd == "answer":
            a, rec = answer(o.id, o.key, " ".join(o.words), o.means, o.date, o.hours)
            miss = missing(a)
            say([f"saved {o.key} at {rec['at']}, word for word" + (f" - read as: {', '.join(rec['means'])}" if rec.get("means") else "")
                 + (f" - channel {a['channel']}" if o.key == "channel" else "")]
                + (["", f"NEXT QUESTION ({len(miss)} left):"] + question_lines(QBY[miss[0]], o.id, KEYS.index(miss[0]) + 1) if miss else
                   ["", "Every question is answered. Next: python -m studio.appeal facts " + o.id + " <slug> [<slug> ...]  (the videos "
                    "they named that were made in this studio), then check."]))
        elif o.cmd == "show":
            say(show_text(load(o.id)))
        elif o.cmd == "list":
            rows = [a for a in (_j(os.path.join(DIR, n, "appeal.json")) for n in _ls(DIR)) if isinstance(a, dict) and a.get("id")]
            say([f"{a['id']}  {a.get('created')}  {a.get('channel') or '-'}  answers {len(a.get('answers') or {})}/{len(KEYS)}" for a in rows]
                or ["no appeal on this PC yet (python -m studio.appeal new)"])
        elif o.cmd == "facts":
            _F, lines = facts(o.id, o.slugs)
            say(lines + ["", f"saved: appeals/{o.id}/facts.json + facts.md ({len(_F['projects'])} project(s) in all - a project read once "
                         f"stays; `forget` takes one out, with the member's own words why)   Next: python -m studio.appeal check {o.id}"])
        elif o.cmd == "forget":
            _F, lines = forget(o.id, o.slug, " ".join(o.words))
            say([f"{o.slug} is out of the facts of {o.id}; their words are kept and check names it. Projects read now: "
                 f"{', '.join(p['slug'] for p in _F['projects']) or 'none'}", f"Next: python -m studio.appeal check {o.id}"])
        elif o.cmd == "videos":
            rows = videos()
            say([f"FINISHED VIDEOS MADE IN THIS STUDIO ({len(rows)}) - the name to give `facts` is the first column"]
                + ([f"  {n:40s}  {d}  {t}" for n, t, d in rows] or ["  none yet in projects/"]))
        elif o.cmd == "check":
            C, lines = check(o.id)
            say(lines)
            return 1 if C["contradicted"] else 0
        elif o.cmd == "outline":
            r = outline(o.id)
            say([f"appeals/{o.id}/appeal_outline.md - {len(r['beats'])} beats, {_mmss(r['seconds'])} (under 5 minutes; the channel's "
                 "address in the first 30 seconds)", f"appeals/{o.id}/written_appeal.md - the short written version",
                 f"appeals/{o.id}/narration_draft.txt - the same SAY lines as plain text (where a script for their own cloned voice "
                 "starts: every bracket in it is theirs to resolve before they approve it)",
                 "Read both WITH the member: every [YOUR WORDS] gap is theirs to fill, every SAY line stays true to what it states."]
                + ([f"check named {r['weak']} weak point(s): say them to the member as they are, with what to change first."] if r["weak"] else [])
                + [f"Next: python -m studio.appeal how-to-record {o.id}", NOBODY])
        elif o.cmd == "checklist":
            a = load(o.id) if o.id else None
            lines = checklist_text(a)
            if a:
                _wt(os.path.join(_adir(o.id), "checklist.md"), "\n".join(lines) + "\n")
            say(lines)
        elif o.cmd == "how-to-record":
            a = load(o.id) if o.id else None
            B = None
            if a and a.get("channel"):
                F = load_facts(o.id)
                C = run_check(a, F)
                B = beats(a, F, C) if not C["contradicted"] else None
            say(record_text(a, B))
        elif o.cmd == "build":
            r = build(o.id, o.segments, o.voice, o.script, o.approved, o.subs, o.card_seconds)
            say(["", f"APPEAL VIDEO READY: appeals/{o.id}/appeal.mp4 - {_mmss(r['seconds'])} ({r['size'][0]}x{r['size'][1]}, "
                 f"{r['vcodec']} + {r['acodec']}), narration: {r['voice']['mode']}, subtitles: {r['subtitles']}"]
                + (["NOBODY IS HEARD IN IT: none of the recordings has sound and no narration was given. YouTube's page asks to show "
                    "yourself or provide a voiceover [O:A] - record with the microphone on, or give your narration (--voice <your file>)."]
                   if r["voice"]["mode"] == "none" else [])
                + ([f"The last picture is held for {r['hold_last_seconds']:.0f} s while the narration ends - record more screen for that "
                    "part if you can."] if r["hold_last_seconds"] >= 1 else [])
                + ["THE MEMBER'S OWN STEPS (the tool and Claude never do them):",
                   "  1. They watch it from start to end: everything said and shown is true for them - or it is not sent.",
                   "  2. THEY upload it to the channel under appeal: a new upload, UNLISTED, no appeal text in the description.",
                   "  3. THEY open YouTube Studio > Earn, start the appeal, paste the video's URL and press Submit.",
                   f"  python -m studio.appeal checklist {o.id} has every requirement with its source.", NOBODY])
        else:
            ap.print_help()
        return 0
    except AppealError as e:
        print(str(e), flush=True)
        return 1
    except OSError as e:                                 # a full disk, a file another program holds: a plain line, not a traceback
        print(f"The Appeal Maker could not read or write a file ({type(e).__name__}: {e}) - close any program that has a file of "
              "appeals/ open, check the disk, then run the command again.", flush=True)
        return 1


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # a title or an answer with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
