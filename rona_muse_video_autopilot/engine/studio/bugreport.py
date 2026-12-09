# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Bug reports: a member sends a bug straight to Rona - from the studio page (the bug button in the top bar) or from the Claude
console ("report a bug"). PRIVATE: it goes to Rona's own check-in service (the Cloudflare Worker named in licenses/devices.json
"url"), never to GitHub - an issue there is read by every member and emails all of them. Nobody but Rona can read a report.

  python -m studio.bugreport new "<what happened>" [--area <area>] [--expected "..."] [--steps "..."] [--project <slug>]
                                 [--fix <file.md>] [--shot <image>] [--title "..."] [--no-details] [--with-fix [--files a,b]]
       -> bug_reports/<id>/report.md = EXACTLY what would be sent (secrets already hidden) + its preview printed. Nothing is sent.
          --with-fix: the report also carries the FIX Claude made on this PC - the diff of its changes to the tool's own tracked
          files (git diff HEAD), the commit they start from and --fix's explanation (Broken: / Fix: / Tested:), for Rona to
          review; a good fix ships to everyone in an update. Never a git-ignored path (videos, styles, settings, cookies, keys),
          a licence file or line, a binary or a new file (not even its name); a change with anything key-like is refused (the
          line is named, nothing saved) - the scan knows the usual key shapes and this PC's own saved keys, not every secret:
          read every line. Needs the official version (origin/main) and no own commits. --files a,b = only those files.
  python -m studio.bugreport fix            what --with-fix would send now (files, +/- lines, what is left out and why) - nothing saved
  python -m studio.bugreport send <id>      send it - ONLY after the member said yes to the preview (a fix: once it is sent or
                                            waits to go, its files are marked ready for the update - git add - so an update that
                                            brings exactly this change merges it away; any other version of them stops the update:
                                            the studio-page-dev skill, After the send)
  python -m studio.bugreport list           this PC's reports: sent / waiting / Rona's answer (fixed, needs more details ...)
  python -m studio.bugreport show <id>      the preview again
  areas: video footage render sound shorts stickman3d ideation autopilot proxies setup page misc

What a report holds: the member's words (what happened, what they expected, steps), the area, a possible cause / fix their
Claude found (--fix), the video's slug + its request state (job.json status / error, the step it was at) + the tails of its
newest logs, the tool version (commit, last update, the member's own edits to the tool's files + their diff - only the files a
fix could carry: never a git-ignored, licence or private one, never a new file's name - the other edits only counted; a diff
with anything key-like on any of its lines is left out, its file names stay), the system (OS, Python, GPU, free disk), the
studio's last log lines, the licence id + the GitHub login
(so Rona knows who sent it). Hidden BEFORE it is saved (scrub()): API keys, tokens, passwords, cookies, proxy logins, licence
codes, email addresses, the member's own saved .env values, the user name in paths. A report made with --with-fix (or the page's "Also
send the fix" box) also carries the fix itself, once: rep["patch"] = the unified diff of the tool's own tracked files, its base
commit, the files and what was left out and why - scanned for anything key-like (the whole fix refused, never masked, never
partly sent), sent exactly as written in bug_reports/<id>/fix.diff, signed with the rest (Rona's fixcheck tells whether it
applies).
Signed with the licence code (HMAC, like the daily check-in): Rona's inbox (tools/bug_inbox.py, owner only) shows which member
sent it and flags made-up ones. A report the service could not take yet (offline, an older service) waits and goes by itself
the next time the page lists the reports (`list` / GET /api/bug/mine) - never twice; one the inbox refused (too big, not the
tool's own format) is never tried again by itself. Max 10 reports a day per member.
Data: bug_reports/ (git-ignored, this PC only)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, glob, hashlib, hmac, io, json, os, platform, re, secrets, shutil, subprocess, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "bug_reports")
AREAS = {"video": "Making a video", "footage": "Footage / clips", "render": "Render / export", "sound": "Sound / voice-over",
         "shorts": "Shorts / Clipping Farm / Head Cast", "stickman3d": "Stickman / 3D", "ideation": "Ideas / scripts / feeds",
         "autopilot": "Autopilot", "proxies": "Download proxies", "setup": "Setup / licence / updates", "page": "The studio page",
         "misc": "Something else"}
STATES = ("draft", "waiting", "sent", "refused")
TEXT_MAX, FIX_MAX, DIFF_MAX, LOG_LINES, SHOT_MAX = 6000, 20000, 20000, 40, 1_400_000
PATCH_MAX, PATCH_FILES_MAX, CONSOLE_DIFF_LINES = 100_000, 20, 150   # a fix's raw diff (bytes, carried ONCE), its files, console lines
LINE_MAX = 20_000                       # a fix's line longer than this is never checked (the longest hand-edited line: ~11,600)
BODY_MAX, INBOX_MAX = 2_250_000, 2_300_000   # new() measures the exact POST body against BODY_MAX; send() never posts > INBOX_MAX (worker.js BUG_MAX_BYTES)
MAX_SENT_DAY = 10
# a fix never carries these (compared lower-case: Windows and macOS do not tell Rona_License.py from rona_license.py)
NEVER = {"rona_license.py", "license", "studio/__init__.py", "app/__init__.py", ".gitignore", ".gitattributes", ".gitmodules"}
GIT_FILES = {".gitignore", ".gitattributes", ".gitmodules"}        # ...in any folder (they change what git does)
NEVER_DIRS = ("licenses/", ".git/", "projects/", "user_styles/", "user_voices/", "bug_reports/", ".lanes/", "script_lab/", "addons_out/", ".venv",
              "library/taste/",                 # (2026-11-23: the member's remembered taste, their own words - git-ignored too)
              "library/scenemem/")              # (RI3 M1: this PC's scene memory - counts and a private salt, git-ignored too)
PRIVATE = re.compile(r"(?i)(?:^|/)(?:\.env(?!\.example$)(?:\..*)?|cookies[^/]*\.txt|[^/]*\.(?:key|pem|p12|pfx|root)|\.rona-device\.json[^/]*|studio_settings\.json|addons_enabled\.json)$")
GATE = re.compile(r"(?i)rona_license|_rona_require|^\s*_require\(\)")  # a REMOVED line like this (also _RONA_LICENSE_OK, any case) = the licence check: never sent
SAFE_NAME = re.compile(r"[A-Za-z0-9._\-]+(?:/[A-Za-z0-9._\-]+)*")    # the tool's own file names (a fix never carries another)
WHY = {"git-ignored": "git-ignored, never sent", "licence": "the licence check, never sent", "private": "a private file, never sent",
       "binary": "not text", "not-text": "not UTF-8 text", "deleted": "a deleted file", "type": "a link or type change",
       "not-asked": "not in this fix", "name": "an unusual file name"}


class FixRefused(ValueError):
    """a fix that cannot go (nothing is saved): .code = none / secret / too_big / own_commits / merging / no_git (the page shows
    those) or why / files (console only); .where = "path:line" of a refused line. The message never holds the matched value."""

    def __init__(self, code, message, where=""):
        super().__init__(message)
        self.code, self.where = code, where


# ------------------------------------------------------------------ hiding secrets
_B = r"(?<![A-Za-z0-9])"        # a token's start: never right after a letter or digit - an underscore hides nothing ("x_AIza...")
# an AQ. key's start (main's add-on scan rule, bb6285e): _B, or right after an escape - the letter or digit before its "A" then
# ends a .json's / a .py string's \n \t \r \x0a, an escaped no-break space or a link's %3D ("tips\nAQ...." passed); FAQ.x
# and aq.x never start one
_AQ = r"(?:(?<![A-Za-z0-9])|(?<=\\[abfnrtv0])|(?<=\\x[0-9A-Fa-f]{2})|(?<=\\u[0-9A-Fa-f]{4})|(?<=\\U[0-9A-Fa-f]{8})|(?<=%[0-9A-Fa-f]{2}))"
_MAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}\b")


def _mail(m):
    """an email address in a report: hidden, unless an example / file name / the tool's own address (EMAIL_OK, FILE_TLD)"""
    s = m.group(0)
    return s if EMAIL_OK.search(s) or _file_name(s) else "[email hidden]"


_HIDE = [
    (re.compile(r"(?i)\b(RONA-LICENSE:)\s*\S+"), r"\1 [hidden]"),
    (re.compile(r"(?i)\bRONA-TEAM-1-[A-Za-z0-9_-]{12,}"), "RONA-TEAM-[join code hidden]"),   # a Team mode join code (it opens a team)
    (re.compile(r"[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]{40,}"), "[licence code hidden]"),
    (re.compile(_B + r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"), "[token hidden]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{30,}"), "[key hidden]"),
    (re.compile(_AQ + r"AQ\.(?=[A-Za-z0-9._-]{0,300}\d)(?=[A-Za-z0-9._-]{0,300}[A-Z])(?=[A-Za-z0-9._-]{0,300}[a-z])[A-Za-z0-9._-]{20,}"), "[key hidden]"),
    (re.compile(_B + r"(?:sk|pk|rk)-[A-Za-z0-9_-]{20,}"), "[key hidden]"),
    (re.compile(_B + r"(?:hf_[A-Za-z0-9]{30,100}|xox[abprs]-[A-Za-z0-9\-]{10,200}|(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])|ya29\.[0-9A-Za-z_\-]{20,500}"
                     r"|\d{8,12}:AA[A-Za-z0-9_\-]{30,40}|rpa_[A-Za-z0-9]{20,200})"), "[token hidden]"),
    (re.compile(r"(?i)(https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d{5,30}/|https://hooks\.slack\.com/services/)[A-Za-z0-9_/\-]{20,200}"),
     r"\1[hidden]"),
    (re.compile(r"(?m)^[^\t\n]*\t(?:TRUE|FALSE)\t[^\t\n]*\t(?:TRUE|FALSE)\t\d+\t[^\n]*$"), "[cookie line hidden]"),   # cookies.txt
    (re.compile(r"(?i)\b(authorization|proxy-authorization|cookie|set-cookie|x-api-key)\s*:\s*[^\n]+"), r"\1: [hidden]"),
    (re.compile(r"(?i)\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|COOKIE)[A-Z0-9_]*)\s*=\s*\S+"), r"\1=[hidden]"),
    (re.compile(r"(?i)\b(password|passwd|pwd|mot de passe|contrase(?:ñ|n)a|senha|passwort|wachtwoord)\b\s*[:=]\s*\S+"), r"\1: [hidden]"),
    (re.compile(r"(?i)\b((?:https?|socks5h?)://)[^\s/@:]+:[^\s/@]+@"), r"\1[login hidden]@"),
    (re.compile(r"(?<![\w.:/@\-])((?:\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){1,10}):\d{2,5}:)[^\s:\"'@/<>{}]{1,128}:[^\s:\"'@/<>{}]{3,256}"),
     r"\1[login hidden]"),                                         # a proxy written host:port:user:password
    (_MAIL, _mail),
    (re.compile(r"(?i)\b([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"']+"), r"\1<user>"),
    (re.compile(r"(/Users/|/home/)[^/\s\"']+"), r"\1<user>"),
]


def scrub(text):
    """text with every key, token, password, cookie, proxy login, licence code, email address, the member's own saved .env values
    and the user name in paths hidden"""
    t = str(text or "")
    try:
        for v in sorted({v for _, v in _env_secrets()}, key=len, reverse=True):
            t = t.replace(v, "[key hidden]")                        # the member's own saved keys of every kind, BY VALUE
    except Exception:
        pass
    try:
        from studio import gemkeys
        t = gemkeys.scrub(t)                                        # every saved Gemini key BY VALUE (GEMINI_API_KEY, _2 ... _9):
    except Exception:                                               # also one of another format, or a bare value in a traceback
        pass
    try:
        from studio import cloudkeys
        t = cloudkeys.scrub(t)                                      # the member's RunPod / Vast.ai key BY VALUE (Cloud render;
    except Exception:                                               # also URL-quoted / base64 - a provider's error page may echo it)
        pass
    try:
        from studio import netproxy
        t = netproxy.scrub(t)                                       # every saved proxy's password / token
    except Exception:
        pass
    for rx, rep in _HIDE:
        t = rx.sub(rep, t)
    return t


# ------------------------------------------------------------------ the key scan of a fix (the ADDED lines only)
# Every quantifier is bounded and no rule starts with an open-ended run: a long line costs a few ms, never minutes (unbounded
# "\b[\w-]*token..." took 16 s on ONE 16 KB line - a fix could hang the member's preview and Rona's fixcheck). (kind, rule,
# value: False = the whole match is the secret, True = the match widened to its whole token, "v" = only the rule's (?P<v>...)
# group - the exemptions (the official copy holds it, a placeholder) look at THAT, never at a variable name around it: an
# "api_key_example = '<real key>'" passed while the whole match was tested). tools/bug_inbox.py (owner only) keeps a copy of
# these rules for Rona's fixcheck - change both (the selftest compares them).
_KEYWORD = r"[A-Z0-9_]{0,64}(?:KEY|TOKEN|SECRET|PASS|PWD|COOKIE|AUTH|CREDENTIAL|SID)[A-Z0-9_]{0,64}"   # (under (?i))
_SECRET = [
    ("a Google / Gemini API key", re.compile(r"AIza[0-9A-Za-z_\-]{30,200}"), False),
    ("a Gemini API key (AQ.)", re.compile(          # dots inside ("AQ.Ab8RN6.e5f6..."), also right after an escape (_AQ)
        _AQ + r"AQ\.(?=[A-Za-z0-9._\-]{0,300}\d)(?=[A-Za-z0-9._\-]{0,300}[A-Z])(?=[A-Za-z0-9._\-]{0,300}[a-z])[A-Za-z0-9._\-]{20,300}"), False),
    ("a GitHub token", re.compile(_B + r"(?:gh[pousr]_[A-Za-z0-9]{20,255}|github_pat_[A-Za-z0-9_]{20,255})"), False),
    ("an API key (sk- / pk- / rk-)", re.compile(_B + r"(?:sk|pk|rk)-[A-Za-z0-9_\-]{20,300}"), False),
    ("a payment key", re.compile(_B + r"(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,200}"), False),
    ("a RunPod key", re.compile(_B + r"rpa_[A-Za-z0-9]{20,200}"), False),
    ("a token (Hugging Face / Slack / AWS / Google OAuth / Telegram)", re.compile(
        _B + r"(?:hf_[A-Za-z0-9]{30,100}|xox[abprs]-[A-Za-z0-9\-]{10,200}|(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])|ya29\.[0-9A-Za-z_\-]{20,500}"
        r"|\d{8,12}:AA[A-Za-z0-9_\-]{30,40})"), False),
    ("a webhook address with its secret", re.compile(r"(?i)https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d{5,30}/[A-Za-z0-9_\-]{30,200}"
                                                    r"|https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,200}"), False),
    ("a private key", re.compile(r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----(?:\\n|\s){1,8}[A-Za-z0-9+/=]{40}"), False),   # also on the joined block
    ("a session token (JWT)", re.compile(_B + r"eyJ[A-Za-z0-9_\-]{10,300}\.eyJ[A-Za-z0-9_\-]{10,4000}\.[A-Za-z0-9_\-]{10,1000}"), False),
    ("a licence code", re.compile(r"(?i)" + _B + r"RONA-LICENSE:\s{0,8}(?P<v>\S{20,400})"), "v"),
    ("a licence code", re.compile(r"[A-Za-z0-9_\-]{40}\.[A-Za-z0-9_\-]{40}"), True),
    ("a login inside a web address", re.compile(r"(?i)" + _B + r"(?:https?|socks5h?|socks4a?|ftp)://(?P<v>[^\s/@:\"'{}%<>]{1,256}:[^\s/@\"'{}%<>]{1,256}@(?:\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){1,10}))"), "v"),
    ("a proxy login (host:port:user:password)", re.compile(r"(?<![\w.:/@\-])(?:\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){1,10}):\d{2,5}:(?P<v>[^\s:\"'@/<>{}]{1,128}:[^\s:\"'@/<>{}]{3,256})"), "v"),
    ("an Authorization value", re.compile(r"(?i)" + _B + r"(?:proxy-)?(?:authorization|x-api-key|api-key)[\"']?\s{0,8}[:=]\s{0,8}[\"']?(?:bearer\s{1,8}|basic\s{1,8}|token\s{1,8})?(?=[A-Za-z0-9._\-+/=]{0,300}\d)(?P<v>[A-Za-z0-9._\-+/=]{16,300})"), "v"),
    ("a cookie (cookies.txt line)", re.compile(r"^[^\t\n]{0,300}\t(?:TRUE|FALSE)\t[^\t\n]{0,300}\t(?:TRUE|FALSE)\t\d{1,14}\t[^\t\n]{1,300}\t[^\n]"), False),
    ("a cookie", re.compile(r"(?i)" + _B + r"(?:set-)?cookie[\"']?\s{0,8}[:=]\s{0,8}[\"']?[A-Za-z0-9_\-.]{1,128}=(?P<v>[^\"'\s;]{8,300})"), "v"),
    ("a login cookie", re.compile(_B + r"(?:__Secure-[0-9A-Za-z_\-]{1,64}|SAPISID|APISID|HSID|SSID|SID|LOGIN_INFO|VISITOR_INFO1_LIVE)[\"']?\s{0,8}[=:\t]\s{0,8}[\"']?(?=[A-Za-z0-9_\-./%]{0,300}\d)(?P<v>[A-Za-z0-9_\-./%]{16,300})"), "v"),
    ("a password written into the code", re.compile(r"(?i)passw(?:or)?d[\w-]{0,40}[\"']?\s{0,8}[:=]\s{0,8}[rbu]?[\"'](?=[^\"'\s]{0,300}[\d!@#$%^&*])(?P<v>[^\"'\s{}<>]{8,300})[\"']"), "v"),
    ("a key / token written into the code", re.compile(
        r"(?i)(?:api[_-]?key|secret|token|pwd|access[_-]?key|private[_-]?key|session[_-]?id|auth[_-]?key)[\w-]{0,40}[\"']?\s{0,8}[:=]\s{0,8}[rbu]?[\"']"
        r"(?=[^\"'\s]{0,1000}\d)(?=[^\"'\s]{0,1000}[A-Za-z])(?P<v>[A-Za-z0-9_\-+/=.]{16,1000})[\"']"), "v"),
    ("a key / token written into the code", re.compile(          # fish_key / pexels_key = "<a random-looking value>"
        _B + r"[A-Za-z0-9]{1,30}_?[Kk][Ee][Yy][\"']?\s{0,8}[:=]\s{0,8}[rbu]?[\"']"
        r"(?:(?=[0-9a-fA-F]{24,1000}[\"'])|(?=[^\"'\s]{0,1000}[A-Z])(?=[^\"'\s]{0,1000}[a-z])(?=(?:[^\"'\s\d]{0,1000}\d){3}))"
        r"(?P<v>[A-Za-z0-9_\-+/=.]{20,1000})[\"']"), "v"),
    ("a key / token written into the code", re.compile(          # os.getenv("PEXELS_API_KEY", "<key>") / environ.setdefault(...)
        r"(?i)(?:getenv|environ\.get|setdefault)\(\s{0,8}[rbuf]{0,2}[\"']" + _KEYWORD + r"[\"']\s{0,8},\s{0,8}[rbu]?[\"']"
        r"(?=[^\"'\s]{0,1000}\d)(?=[^\"'\s]{0,1000}[A-Za-z])(?P<v>[^\"'\s]{12,1000})[\"']"), "v"),
    ("a key / token written into the code", re.compile(          # os.environ["SERPER_API_KEY"] = "<key>"
        r"(?i)environ\[\s{0,8}[rbu]?[\"']" + _KEYWORD + r"[\"']\s{0,8}\]\s{0,8}=\s{0,8}[rbu]?[\"']"
        r"(?=[^\"'\s]{0,1000}\d)(?=[^\"'\s]{0,1000}[A-Za-z])(?P<v>[^\"'\s]{12,1000})[\"']"), "v"),
    ("a key / token / password line (.env)", re.compile(
        r"(?i)^\s{0,8}(?:export\s{1,8})?[A-Z0-9_]{0,64}(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|COOKIE)[A-Z0-9_]{0,64}\s{0,8}[=:]\s{0,8}"
        r"(?=[^\s#]{0,1000}\d)(?=[^\s#]{0,1000}[A-Za-z])(?P<v>[A-Za-z0-9_\-+/=.]{16,1000})\s{0,8}$"), "v"),
    ("an email address", re.compile(r"\b[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}\b"), False),
    ("a path with a user name", re.compile(
        r"(?i)\b[A-Z]:(?:\\\\|\\|/){1,2}Users(?:\\\\|\\|/){1,2}"
        r"(?!(?:Public|Default|All Users|me|you|user|username|name|yourname|your[ _-]?name|someone)(?![A-Za-z0-9._\-]))(?=[A-Za-z0-9._\-]{0,100}[A-Za-z0-9])[A-Za-z0-9._\-]{2,100}"
        r"|(?<![\w.])/(?:Users|home)/(?!(?:Shared|me|you|user|username|name|yourname|someone)(?![A-Za-z0-9._\-]))(?=[A-Za-z0-9._\-]{0,100}[A-Za-z0-9])[A-Za-z0-9._\-]{2,100}"), False),
]
_PEM = next(rx for kind, rx, _ in _SECRET if kind == "a private key")
EMAIL = "an email address"
LONG = f"a line too long to check for keys (over {LINE_MAX:,} characters)"
EMAIL_OK = re.compile(r"(?i)@(?:example\.(?:com|org|net)|[\w.-]+\.(?:example|invalid|test|localhost)|users\.noreply\.github\.com)$"
                      r"|^(?:git@github\.com|noreply@anthropic\.com)$")
FILE_TLD = re.compile(r"(?i)\.(?:png|jpe?g|webp|gif|svg|mp4|mov|wav|mp3|json|js|css|html?|py|txt|md)$")
_MAILISH = re.compile(r"[^@]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}")


def _file_name(s):
    """'logo@2x.png' (a file name, no address) - never 'notes/john.doe@gmail.com.md' (an address with a file ending)"""
    return bool(FILE_TLD.search(s)) and not _MAILISH.fullmatch(FILE_TLD.sub("", s))
PLACEHOLDER = re.compile(r"(?i)your_|xxxx|example|placeholder|dummy|changeme|<[a-z_ ]+>"
                         r"|^(?:user(?:name)?|login|name|me|you|usuario|benutzer|utilisateur|gebruiker)"
                         r":(?:pass(?:word)?|pw|pwd|secret|clave|senha|passwort|wachtwoord|mot-?de-?passe)(?:@|$)")
_TOKEN = re.compile(r"[A-Za-z0-9_\-.]")
_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_OWN = (("gemkeys", "your own Gemini key"), ("cloudkeys", "your own cloud render key"), ("netproxy", "your own download proxy's password"))
ENV_KIND = "one of your own saved keys or settings (.env)"
_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]{0,99})\s*=(.*)$")
_ENV_PLAIN = re.compile(r"(?i)_(?:MODELS?|CONCURRENCY|URL|LANG|LANGUAGE|VOICE|MODE|LEVEL|TIMEOUT|PORT|HOST|DIR|PATH|FORMAT|QUALITY|SIZE|"
                        r"COUNT|LIMIT|THREADS|WORKERS|DEVICE|GPU|ENCODER|THEME|LOOK|REGION)$")       # settings, never secrets
_ENV_NAME = re.compile(r"(?i)KEY|TOKEN|SECRET|PASSWORD|PASSWD|COOKIE|CREDENTIAL|AUTH")


def _env_value(raw):
    v = raw.strip()
    if v[:1] in ("'", '"'):
        return v[1:].split(v[0], 1)[0].strip()
    return re.split(r"\s+#", v, 1)[0].strip()


def _env_secrets():
    """[(name, value)] - the member's own saved values a fix or a report must never carry: every value of 12+ characters in this
    copy's .env (git-ignored: keys of every kind - Pexels, Serper, SerpApi, Vimeo, Fish Audio, AdsPower, proxies ...) and in an
    environment variable named like a key, token, secret or password - never a placeholder, .env.example's own value, a plain
    web address, a number or a setting (a model, a folder, a port ...). Never raises."""
    def usable(name, v, example=None):
        return (len(v) >= 12 and not re.search(r"\s", v) and not PLACEHOLDER.search(v) and v != example
                and not re.fullmatch(r"[\d.,:+\-]+|(?i:true|false|yes|no|on|off|none|null)", v)
                and not (re.match(r"(?i)https?://", v) and "@" not in v)
                and not (_ENV_PLAIN.search(name) and "@" not in v))
    out = []
    try:
        ex = {}
        try:
            for line in open(os.path.join(ROOT, ".env.example"), encoding="utf-8", errors="replace"):
                m = _ENV_LINE.match(line.lstrip("#").strip())
                if m:
                    ex[m.group(1)] = _env_value(m.group(2))
        except OSError:
            pass
        try:
            with open(os.path.join(ROOT, ".env"), "rb") as fh:
                data = fh.read().decode("utf-8", "replace").lstrip("\ufeff")
        except OSError:
            data = ""
        for line in data.splitlines():
            m = _ENV_LINE.match(line)
            if m:
                v = _env_value(m.group(2))
                if usable(m.group(1), v, ex.get(m.group(1))):
                    out.append((m.group(1), v))
        for name, v in os.environ.items():
            v = str(v or "").strip()
            if _ENV_NAME.search(name) and name.upper() not in ("SSH_AUTH_SOCK",) and usable(name, v, ex.get(name)):
                out.append((name, v))
    except Exception:
        pass
    return list(dict.fromkeys(out))


def _hunk_lines(diff, context=False):
    """[(path, "+" | "-", new_line, text)] of a unified diff, read by its hunk counts the way git apply reads them: a removed
    line "-- x" shows as "--- x" and is never taken for a file header; new_line = the line's number in the new file (for a
    removed line: where it was); context=True: its context lines too (" "). Never raises, on any text."""
    out, path, minus, old_left, new_left, nl = [], "", "", 0, 0, 0
    for line in str(diff or "").split("\n"):
        if old_left > 0 or new_left > 0:                                # inside a hunk
            c = line[:1]
            if c == "\\":
                continue
            if c == "+" and new_left > 0:
                out.append((path, "+", nl, line[1:])); nl += 1; new_left -= 1; continue
            if c == "-" and old_left > 0:
                out.append((path, "-", nl, line[1:])); old_left -= 1; continue
            if (c == " " or line == "") and old_left > 0 and new_left > 0:
                if context:
                    out.append((path, " ", nl, line[1:]))
                nl += 1; old_left -= 1; new_left -= 1; continue
            old_left = new_left = 0                                     # its counts lied: read on as a header line
        m = _HUNK.match(line)
        if m:
            old_left = int(m.group(2)) if m.group(2) is not None else 1
            new_left = int(m.group(4)) if m.group(4) is not None else 1
            nl = int(m.group(3))
        elif line.startswith("diff --git "):
            path = minus = ""
        elif line.startswith("--- "):
            minus = _strip(line[4:], "a/")
        elif line.startswith("+++ "):
            p = _strip(line[4:], "b/")
            path = minus if p == "/dev/null" else p
    return out


def _strip(name, prefix):
    name = name[:-1] if name.endswith("\t") else name                 # (git adds a tab after a name that holds a space)
    return name[len(prefix):] if name.startswith(prefix) else name


def _whole(text, m):
    """the whole token around a match (a licence code's first 40 characters are no exemption test)"""
    a, b = m.start(), m.end()
    while a > 0 and _TOKEN.match(text[a - 1]):
        a -= 1
    while b < len(text) and _TOKEN.match(text[b]):
        b += 1
    return text[a:b]


def _value(kind_mode, text, m):
    """the part of a match the exemptions look at (see _SECRET)"""
    if kind_mode == "v":
        return m.group("v")
    return _whole(text, m) if kind_mode else m.group(0)


def _own_values():
    """the member's own licence code (whole + its body part), email and saved .env values - looked for BY VALUE in a fix's
    added lines"""
    vals = [(ENV_KIND, v, False) for _, v in _env_secrets()]
    try:
        import rona_license as yl
        code = open(yl.KEY_FILE, encoding="utf-8").read().strip()
        code = re.sub(r"(?i)^\s*RONA-LICENSE:\s*", "", code).strip()
        if code:
            vals.append(("your licence code", code, False))
            body = code.split(".")[0]
            if len(body) >= 20 and body != code:
                vals.append(("your licence code", body, False))
    except Exception:
        pass
    try:
        import rona_license as yl
        em = str((yl.check() or {}).get("member") or "").strip()
        if "@" in em:
            vals.append(("your email", em, True))
    except Exception:
        pass
    return vals


def secret_hits(diff, head_of=None, own=True, every_line=False):
    """[(path, new_line, kind)] - the ADDED lines of a fix that hold something key-like (_SECRET; the private-key rule also over a
    file's added lines joined). A value the official copy of that file (head_of(path)) already holds is no new secret, nor a
    placeholder, an example / file-name address. own=True: also the member's own saved Gemini / cloud keys, proxy passwords,
    .env values, licence code and email, by value. every_line=True: the removed and context lines too (a plain report's diff
    sends them all). A line over LINE_MAX characters is a hit of its own (LONG: too long to check). Never the value itself.
    Pure: the owner's fixcheck runs the same rules on a diff from anyone (its own copy, own=False)."""
    added = {}
    for path, kind, nl, text in _hunk_lines(diff, context=every_line):
        if kind == "+" or every_line:
            added.setdefault(path, []).append((nl, text))
    heads, out = {}, []

    def head(p):
        if p not in heads:
            try:
                heads[p] = str(head_of(p) or "") if head_of else ""
            except Exception:
                heads[p] = ""
        return heads[p]

    def exempt(kind, s, p):
        if s in head(p) or PLACEHOLDER.search(s):
            return True
        return kind == EMAIL and bool(EMAIL_OK.search(s) or _file_name(s))

    vals = _own_values() if own else []
    for path, rows in added.items():
        kept = []
        for nl, text in rows:
            if len(text) > LINE_MAX:
                out.append((path, nl, LONG)); continue
            kept.append((nl, text))
            for kind, rx, mode in _SECRET:
                for m in rx.finditer(text):
                    if not exempt(kind, _value(mode, text, m), path):
                        out.append((path, nl, kind)); break
        block = "\n".join(t for _, t in kept)
        for m in _PEM.finditer(block):                                  # a key over several lines
            if not exempt("a private key", m.group(0), path):
                out.append((path, kept[block.count("\n", 0, m.start())][0], "a private key"))
        if not own:
            continue
        for mod, kind in _OWN:                                          # the member's own saved keys / proxy passwords, by value
            try:
                sc = __import__("studio." + mod, fromlist=["scrub"]).scrub
                if sc(block) == block:                                  # (the file's added lines at once: a scrubber may read
                    continue                                            #  the .env on every call)
                h = head(path)
                if sc(h) != h:                                          # it also changes the official copy: it matched an
                    continue                                            # everyday word there (a short proxy password), no secret
                out += [(path, nl, kind) for nl, text in kept if sc(text) != text]
            except Exception:
                pass
        for kind, v, fold in vals:
            hv = head(path).lower() if fold else head(path)
            for nl, text in kept:
                if (v.lower() in text.lower() if fold else v in text) and (v.lower() if fold else v) not in hv:
                    out.append((path, nl, kind))
    seen, uniq = set(), []
    for h in sorted(out, key=lambda x: (x[0], x[1])):
        if h not in seen:
            seen.add(h); uniq.append(h)
    return uniq


# ------------------------------------------------------------------ a fix: the tool's own files changed on this PC
def _git(args, data=None, timeout=30, literal=True):
    """(returncode, stdout bytes, stderr bytes) of git in the tool's own folder - bytes: a diff must keep its last new line"""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):            # always this checkout, its own index
        env.pop(k, None)
    if literal:
        env["GIT_LITERAL_PATHSPECS"] = "1"                              # a file name is a name, never a pattern
    else:
        env.pop("GIT_LITERAL_PATHSPECS", None)                          # (check-ignore refuses the literal magic)
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.filemode=false", "-c", "diff.suppressBlankEmpty=false",
                            "-c", "color.ui=false", *args], cwd=ROOT, input=data, capture_output=True, timeout=timeout, env=env,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return -1, b"", str(e).encode()


def _real(p):
    return os.path.normcase(os.path.realpath(os.path.abspath(p)))


def _repo_state():
    """(the full commit id the fix starts from, True = it is on origin/main) - or FixRefused: no git, an unfinished merge, its own
    commits, or origin/main unknown (then HEAD could hold the member's own commits, and the scan's "the official copy already
    holds it" would trust them)"""
    if not shutil.which("git"):
        raise FixRefused("no_git", "git is not installed on this PC - a fix cannot go (describe it in --fix instead)")
    rc, out, _ = _git(["rev-parse", "--show-toplevel"])
    if rc != 0 or _real(out.decode("utf-8", "replace").strip()) != _real(ROOT):
        raise FixRefused("no_git", "this copy of the tool is not its own git checkout (connect me to GitHub) - a fix cannot go")
    rc, out, _ = _git(["rev-parse", "-q", "--verify", "HEAD^{commit}"])
    if rc != 0:
        raise FixRefused("no_git", "this copy of the tool has no commit yet (connect me to GitHub) - a fix cannot go")
    base = out.decode().strip()
    rc, out, _ = _git(["ls-files", "-u", "-z"])
    busy = bool(out.strip(b"\0"))                                       # a conflict waits in the index
    rc, gd, _ = _git(["rev-parse", "--git-dir"])                        # (this worktree's own: its merge / rebase state lives there)
    gd = gd.decode("utf-8", "replace").strip()
    if rc == 0 and gd:
        gd = gd if os.path.isabs(gd) else os.path.join(ROOT, gd)
        busy = busy or any(os.path.exists(os.path.join(gd, x)) for x in ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
                                                                          "rebase-merge", "rebase-apply"))
    if busy:
        raise FixRefused("merging", "an update (a merge / rebase) is not finished on this PC - finish it first (tell Claude: update)")
    rc, out, _ = _git(["rev-parse", "-q", "--verify", "refs/remotes/origin/main^{commit}"])
    if rc != 0:                                                         # (a renamed remote, a copy never updated): HEAD may hold
        raise FixRefused("no_git", "this copy of the tool does not know the official version (origin/main) - update it first "
                                   "(tell Claude: update, or connect me to GitHub), then make the fix report again")
    r2 = _git(["merge-base", "--is-ancestor", base, out.decode().strip()])[0]     # the member's own commits: never trusted
    if r2 == 1:
        raise FixRefused("own_commits", "this copy of the tool has its own commits (not on origin/main) - a fix cannot go as a "
                                        "patch: describe it in --fix and send the report without --with-fix")
    if r2 != 0:
        raise FixRefused("no_git", "git could not compare this copy with the official version (origin/main) - update it first "
                                   "(tell Claude: update), then make the fix report again")
    return base, True


def _norm(p):
    p = str(p or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def _never(key):
    return key in NEVER or key.startswith("licenses/") or key.rsplit("/", 1)[-1] in GIT_FILES


def _private(key):
    return any(key.startswith(d) for d in NEVER_DIRS) or bool(PRIVATE.search(key))


def _changes(files=None):
    """(candidates [{path, add, del}], left out [{path, why}], new files [names]) - the tracked files this checkout changed
    against HEAD (staged + not staged), sorted; files = only those (else FixRefused "files" for a name with no change)"""
    rc, raw, err = _git(["diff", "HEAD", "--raw", "-z", "--no-renames", "--no-abbrev", "--no-relative", "--ignore-submodules=all"])
    if rc != 0:
        raise FixRefused("no_git", "git could not list this copy's changes (" + err.decode("utf-8", "replace").strip()[:200] + ")")
    rc2, num, _ = _git(["diff", "HEAD", "--numstat", "-z", "--no-renames", "--no-relative", "--no-textconv", "--ignore-submodules=all"])
    entries, toks, i = {}, raw.split(b"\0"), 0
    while i + 1 < len(toks):
        meta = toks[i].decode("utf-8", "replace")
        if not meta.startswith(":"):
            i += 1; continue
        parts = meta[1:].split()
        if len(parts) >= 5:
            entries[toks[i + 1].decode("utf-8", "surrogateescape")] = (parts[4][:1], parts[0], parts[1])
        i += 2
    nums = {}
    for t in (num if rc2 == 0 else b"").split(b"\0"):
        bits = t.decode("utf-8", "surrogateescape").split("\t", 2)
        if len(bits) == 3:
            nums[bits[2]] = (bits[0], bits[1])
    want = None if files is None else {_norm(f).lower(): _norm(f) for f in files if _norm(f)}
    if want is not None:
        have = {p.lower() for p in entries}
        miss = [w for k, w in want.items() if k not in have]
        if miss:
            raise FixRefused("files", f"{', '.join(miss)}: no change to {'it' if len(miss) == 1 else 'them'} on this PC "
                                      "(python -m studio.bugreport fix lists what can go)")
    cands, out, new_files, ask = [], [], [], []
    for p in sorted(entries):
        st, m1, m2 = entries[p]
        key = p.lower()
        if st == "A":                                                   # a new file (also a staged one): only COUNTED - its name
            new_files.append(p)                                         # (a private one: "projects/Jane Channel/...") never goes
        elif want is not None and key not in want:
            out.append({"path": p, "why": "not-asked"})
        elif _never(key):
            out.append({"path": p, "why": "licence"})
        elif _private(key):
            out.append({"path": p, "why": "private"})
        elif not SAFE_NAME.fullmatch(p):
            out.append({"path": p, "why": "name"})
        else:
            ask.append(p)
    # a tracked file an ignore rule matches (.claude/settings.json: tracked, yet ".claude/*" ignores it) is NEVER sent - keep
    # --no-index (it reads the rules, not the index): never add an "ignored but tracked" exception
    ignored = set()
    if ask:
        rc, ig, _ = _git(["check-ignore", "--no-index", "-z", "--stdin"], data=b"\0".join(p.encode() for p in ask) + b"\0", literal=False)
        if rc in (0, 1):
            ignored = {x.decode("utf-8", "surrogateescape") for x in ig.split(b"\0") if x}
        else:
            ignored = set(ask)                                          # git could not tell: nothing goes
    for p in ask:
        st, m1, m2 = entries[p]
        if p in ignored:
            out.append({"path": p, "why": "git-ignored"})
        elif st == "D":
            out.append({"path": p, "why": "deleted"})
        elif st == "T" or {m1, m2} & {"120000", "160000"}:
            out.append({"path": p, "why": "type"})
        elif nums.get(p, ("0", "0"))[0] == "-":
            out.append({"path": p, "why": "binary"})
        else:
            a, d = nums.get(p, ("0", "0"))
            cands.append({"path": p, "add": int(a) if a.isdigit() else 0, "del": int(d) if d.isdigit() else 0})
    rc, oth, _ = _git(["ls-files", "--others", "--exclude-standard", "-z", "--", "studio", "app", "tools"])
    new_files += [x.decode("utf-8", "surrogateescape") for x in oth.split(b"\0") if x] if rc == 0 else []
    return cands, out, sorted(set(new_files))


def _file_diff(path):
    """the patch of one tracked file against HEAD (staged + not staged) as bytes, its last new line kept - or None.
    --full-index: the owner's 3-way apply needs the whole blob ids."""
    rc, out, _ = _git(["diff", "HEAD", "--no-color", "--no-ext-diff", "--no-textconv", "--full-index", "--no-renames", "--no-relative",
                       "-U3", "--inter-hunk-context=0", "--ignore-submodules=all", "--src-prefix=a/", "--dst-prefix=b/", "--", path])
    return out if rc == 0 else None


def _head_text(path):
    rc, out, _ = _git(["show", "HEAD:" + path])
    return out.decode("utf-8", "replace") if rc == 0 else ""


def _official_of():
    """_head_text when HEAD is an official commit (on origin/main), else None: a copy with its own commits (or no origin/main)
    has no official copy to exempt a value by"""
    try:
        rc, om, _ = _git(["rev-parse", "-q", "--verify", "refs/remotes/origin/main^{commit}"])
        if rc == 0 and _git(["merge-base", "--is-ancestor", "HEAD", om.decode().strip()])[0] == 0:
            return _head_text
    except Exception:
        pass
    return None


def _why_not(path, raw):
    """'' when this file's patch can go, else why not (binary / not-text / name / licence)"""
    if raw is None:
        return "not-text"
    if b"\0" in raw or b"\nGIT binary patch" in raw or raw.startswith(b"Binary files ") or b"\nBinary files " in raw:
        return "binary"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "not-text"
    head = text.split("\n@@", 1)[0].split("\n")
    if head[0] != f"diff --git a/{path} b/{path}" or f"--- a/{path}" not in head or f"+++ b/{path}" not in head:
        return "name"                                                   # (git named another file: never sent)
    if any(k == "-" and GATE.search(t) for _, k, _, t in _hunk_lines(text)):
        return "licence"                                                # a removed licence line (Rona's fixcheck also refuses an added one)
    return ""


def collect_fix(files=None, names_out=None):
    """the fix on this PC as the report's patch: {v, base, on_origin, files [{path, add, del, sha}], left_out [{path, why}],
    new_files (a count), diff, bytes, sha256} - or FixRefused (nothing saved). names_out (a list) gets the new files' names,
    which never go in the patch."""
    base, on = _repo_state()
    cands, left_out, new_files = _changes(files)
    kept = []
    for c in cands:
        raw = _file_diff(c["path"])
        if raw == b"":
            continue                                                    # (a line-end only change: nothing to send)
        why = _why_not(c["path"], raw)
        if why:
            left_out.append({"path": c["path"], "why": why})
        else:
            kept.append(dict(c, raw=raw))
    if names_out is not None:
        names_out.extend(new_files)
    left_out = sorted(left_out, key=lambda x: x["path"])
    if not kept:
        lo = "; ".join(f"{x['path']} ({WHY.get(x['why'], x['why'])})" for x in left_out)
        raise FixRefused("none", "no change to the tool's own files on this PC can go as a fix" + (f" - left out: {lo}" if lo else "")
                         + (f"; {len(new_files)} new file(s) (new files are never sent)" if new_files else ""))
    if len(kept) > PATCH_FILES_MAX:
        raise FixRefused("too_big", f"the fix changes {len(kept)} files (at most {PATCH_FILES_MAX}) - keep only the files that fix "
                                    "this bug (--files a,b)")
    raw = b"".join(k["raw"] for k in kept)
    if len(raw) > PATCH_MAX:
        raise FixRefused("too_big", f"the fix is {len(raw):,} bytes (at most {PATCH_MAX:,}) - keep only the lines that fix this bug")
    diff = raw.decode("utf-8")
    hits = secret_hits(diff, _head_text, own=True)
    for p, n, kind in hits:
        if kind == LONG:
            raise FixRefused("too_big", f"{p} line {n} is over {LINE_MAX:,} characters - too long to check for keys: keep the "
                                        "change to short lines", where=f"{p}:{n}")
    if hits:
        p, n, kind = hits[0]
        raise FixRefused("secret", f"{p} line {n} holds something that looks like {kind} - take it out of the code (members add "
                                   "their own keys), test again and run this again", where=f"{p}:{n}")
    return {"v": 1, "base": base, "on_origin": on,
            "files": [{"path": k["path"], "add": k["add"], "del": k["del"], "sha": hashlib.sha256(k["raw"]).hexdigest()} for k in kept],
            "left_out": left_out, "new_files": len(new_files), "diff": diff, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _sent_shas():
    """{sha256 of one file's patch: the report that carries it} - reports waiting or sent"""
    out = {}
    for r in _all():
        if r["st"].get("state") in ("waiting", "sent"):
            for f in ((r["rep"].get("patch") or {}).get("files") or []):
                if isinstance(f, dict) and f.get("sha"):
                    out.setdefault(f["sha"], r["id"])
    return out


def fix_summary():
    """for the page's bug button: {"files": [{path, add, del, sent: the report id that already carries this exact change | ""}],
    "new_files": n} - names and line counts only, never the diff. Never raises."""
    try:
        _repo_state()
        cands, _, new_files = _changes()
        sent, out = _sent_shas(), []
        for c in cands:
            raw = _file_diff(c["path"])
            if raw and not _why_not(c["path"], raw):
                out.append({"path": c["path"], "add": c["add"], "del": c["del"], "sent": sent.get(hashlib.sha256(raw).hexdigest(), "")})
        return {"files": out, "new_files": len(new_files)}
    except Exception:
        return {"files": [], "new_files": 0}


def _stage_fix(patch):
    """the member said yes: the fix's files whose change is still EXACTLY what was sent are marked ready for the update (git
    add) - an update that brings the same change then fast-forwards over them (git refuses an unstaged copy, even an identical
    one). -> the paths staged ([] when git refused)"""
    paths = []
    for f in (patch or {}).get("files") or []:
        raw = _file_diff(f.get("path", ""))
        if raw and hashlib.sha256(raw).hexdigest() == f.get("sha"):
            paths.append(f["path"])
    if not paths:
        return []
    return paths if _git(["add", "--", *paths])[0] == 0 else []


# ------------------------------------------------------------------ what a report holds
def _run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def _tail(path, n=LOG_LINES, skip=None):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 200_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    out = []                                                        # no blank lines; a line said again and again = once (xN)
    for l in lines:
        if not l.strip() or (skip and skip.search(l)):
            continue
        if out and out[-1][0] == l:
            out[-1][1] += 1
        else:
            out.append([l, 1])
    return [(l[:400] + (f"   (x{k})" if k > 1 else "")) for l, k in out[-n:]]


_ACCESS = re.compile(r'"(?:GET|POST|PUT|DELETE|HEAD) /\S* HTTP/1\.[01]" \d{3}')     # the server's request lines: no news


def _gpu():
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], timeout=6) if shutil.which("nvidia-smi") else ""
    return out.splitlines()[0].strip() if out else ("Apple " + platform.machine() if sys.platform == "darwin" else "no NVIDIA GPU found")


def _studio():
    try:
        with urllib.request.urlopen("http://localhost:8765/api/version", timeout=2) as r:
            v = json.loads(r.read() or b"{}")
        return "running" + (" - an OLD studio (stale: restart it)" if v.get("stale") else "")
    except Exception:
        return "not running"


def _project(slug):
    root = os.path.join(ROOT, "projects", slug)
    if not slug or not os.path.isdir(root):
        return None
    out = {"slug": slug}
    for name in ("job.json", "progress.json", "target.json"):
        p = os.path.join(root, name)
        if os.path.exists(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            if name == "job.json":
                o = d.get("options") or {}
                d = {k: d[k] for k in ("kind", "status", "style", "error", "stage", "created", "updated", "runner") if k in d}
                d["options"] = {k: o[k] for k in ("voice", "sfx", "aspect", "format", "look", "source_type", "output", "length")
                                if k in o}
            out[name] = d
    logs = []
    for p in glob.glob(os.path.join(root, "*.log")) + glob.glob(os.path.join(root, "*", "*.log")) + glob.glob(os.path.join(root, "*", "*", "*.log")):
        try:
            logs.append((os.path.getmtime(p), p))
        except OSError:
            pass
    out["logs"] = {os.path.relpath(p, root).replace("\\", "/"): _tail(p) for _, p in sorted(logs, reverse=True)[:4]}
    return out


def _nameable(paths):
    """the file names a report may carry - the names a fix could carry: never a licence / git file (_never), a private one
    (_private), an unusual name (SAFE_NAME) or a git-ignored path (git check-ignore --no-index; git cannot tell = none) ->
    (those names in their order, how many others: only counted). The own-edits list and the update status use it. Never raises."""
    paths = list(paths) if isinstance(paths, (list, tuple)) else []
    try:
        ask = [p for p in paths
               if isinstance(p, str) and not _never(p.lower()) and not _private(p.lower()) and SAFE_NAME.fullmatch(p)]
        ignored = set()
        if ask:
            rc, ig, _ = _git(["check-ignore", "--no-index", "-z", "--stdin"],
                             data=b"\0".join(p.encode("utf-8", "surrogateescape") for p in ask) + b"\0", literal=False)
            ignored = ({x.decode("utf-8", "surrogateescape") for x in ig.split(b"\0") if x} if rc in (0, 1)
                       else set(ask))                                   # git could not tell: none named
        names = [p for p in ask if p not in ignored]
        return names, len(paths) - len(names)
    except Exception:
        return [], len(paths)


def _local_edits(limit=30):
    """the details' list of the member's own edits: git status lines of the tool's own files whose NAMES a fix could carry - the
    patch's rules (_nameable: _never, _private, SAFE_NAME, git check-ignore --no-index), and never a new file's name (a file
    force-added under a git-ignored path: "A  projects/<their channel>/script.txt" went to Rona as it was); every other line
    only counted ("+N other local changes not listed"). Never raises."""
    try:
        rc, raw, _ = _git(["status", "--porcelain", "-z", "--untracked-files=no", "--no-renames", "--ignore-submodules=all"])
        if rc != 0:
            return []
        toks, rows, i = raw.split(b"\0"), [], 0
        while i < len(toks):
            t = toks[i].decode("utf-8", "surrogateescape")
            i += 1
            if len(t) > 3 and t[2] == " ":
                rows.append((t[:2], t[3:]))
                if set(t[:2]) & set("RC"):                              # (never with --no-renames) its old name: not listed
                    i += 1
        other, ask = 0, []
        for xy, p in rows:
            if set(xy) & set("ARC"):
                other += 1                                              # a new file: its name never goes (only counted)
            else:
                ask.append((xy, p))
        named = set(_nameable([p for _, p in ask])[0])
        shown = [f"{xy} {p}" for xy, p in ask if p in named]
        other += len(ask) - len(shown) + max(0, len(shown) - limit)
        shown = shown[:limit]
        if other:
            shown.append(f"+{other} other local change{'' if other == 1 else 's'} not listed")
        return shown
    except Exception:
        return []


def details(slug=None, with_diff=True):
    """the technical part of a report (shown to the member before anything is sent); with_diff=False: no diff of the member's
    own edits (a report that carries the fix has it once, as its patch)"""
    d = {"tool": {"commit": _run(["git", "rev-parse", "--short", "HEAD"]), "date": _run(["git", "log", "-1", "--format=%cs"]),
                  "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]), "local_edits": _local_edits()},
         "system": {"os": platform.platform(), "python": platform.python_version(), "gpu": _gpu()}}
    try:
        from studio import whatsnew
        _es = whatsnew.entries()                       # the newest release this copy has: the newest date, the first on a tie
        d["tool"]["update"] = max(enumerate(_es), key=lambda t: (str(t[1].get("date") or ""), -t[0]))[1].get("id", "") if _es else ""
    except Exception:
        pass
    try:
        d["system"]["free_disk_gb"] = round(shutil.disk_usage(ROOT).free / 1e9, 1)
    except OSError:
        pass
    try:
        from studio import gemkeys                                  # "3 keys, 1 resting until 09:00" - counts only, never a key
        d["system"]["gemini"] = gemkeys.summary()
    except Exception:
        pass
    try:
        from studio import cloudkeys                                # "runpod yes, vast no" - counts only, never a key
        d["system"]["cloud_keys"] = cloudkeys.summary()
    except Exception:
        pass
    if d["tool"]["local_edits"] and with_diff:                      # the member's own fix shows exactly what they changed - only
        try:                                                        # the files a fix could carry (never .claude/settings.json, a
            paths = [c["path"] for c in _changes()[0]]               # licence or a private file)
            if paths:                                               # HEAD: a fix `send` staged is still in it (a plain diff: no)
                rc, out, _ = _git(["diff", "HEAD", "--no-color", "--no-ext-diff", "--no-textconv", "--", *paths])
                if rc == 0 and out.strip():
                    diff = out.decode("utf-8", "replace")
                    # the same key scan as a fix's, on EVERY line it sends (removed + context lines too): a hit leaves the diff
                    # out - the file names and counts above still go (scrub() alone let a Pexels key and an email through)
                    hits = secret_hits(diff, _official_of(), own=True, every_line=True)
                    if hits:
                        d["tool"]["diff_left_out"] = [f"{p} line {n}: {kind}" for p, n, kind in hits[:5]]
                    else:
                        d["tool"]["diff"] = diff.strip()[:DIFF_MAX]
        except Exception:
            pass
    try:
        import rona_license as yl
        p = yl.check()
        d["licence"] = {"id": p.get("id"), "until": yl.expiry(p), "github": yl._login()}
    except Exception as e:
        d["licence"] = {"problem": str(e)[:200]}
    d["studio"] = {"state": _studio(), "log": _tail(os.path.join(ROOT, "studio_server.log"), 60, _ACCESS)}
    au = os.path.join(ROOT, "autoupdate.log")
    if os.path.exists(au):
        d["studio"]["autoupdate"] = _tail(au, 8)
    try:                                                            # the automatic update's own status (paused since / why / files)
        with open(os.path.join(ROOT, ".autoupdate", "status.json"), encoding="utf-8") as f:
            su = json.load(f)
        if isinstance(su, dict):
            us = {k: su.get(k) for k in ("last_result", "reason", "skipped_runs", "detail", "blocked_since", "last_ok",
                                         "last_ok_commit", "pip", "offline") if su.get(k) not in (None, "", [])}
            # the files git said were in the way: named by the own-edits list's rules (_nameable), every other only counted - a
            # private name ("projects/<their channel>/...", .env, a git-ignored file) never goes to Rona
            fs = su.get("files")
            names, other = _nameable(fs if isinstance(fs, list) else [fs] if fs not in (None, "", []) else [])
            other += max(0, len(names) - 20)
            if names:
                us["files"] = names[:20]
            if other:
                us["files_not_listed"] = other
            d["studio"]["update_status"] = us
    except (OSError, ValueError):
        pass
    if slug:
        d["project"] = _project(slug) or {"slug": slug, "missing": True}
    return d


def _fix_md(p):
    """the fix's summary in the readable report (its files, counts, base, what was left out) - the patch itself goes once, as
    rep["patch"]["diff"]"""
    fs = [f for f in (p.get("files") or []) if isinstance(f, dict)]
    where = {True: "on origin/main", False: "NOT on origin/main"}.get(p.get("on_origin"), "origin/main unknown")
    L = ["## The fix: a patch for the tool's own files (git diff HEAD on the member's PC)",
         f"From commit {str(p.get('base') or '?')[:12]} ({where}) | {len(fs)} file(s), +{sum(int(f.get('add') or 0) for f in fs)} "
         f"-{sum(int(f.get('del') or 0) for f in fs)} | {int(p.get('bytes') or 0):,} bytes | sha256 {str(p.get('sha256') or '')[:16]}"]
    L += [f"- {f.get('path')}: +{f.get('add')} -{f.get('del')}" for f in fs]
    nots = [f"{x.get('path')} ({WHY.get(x.get('why'), x.get('why'))})" for x in (p.get("left_out") or []) if isinstance(x, dict)]
    if p.get("new_files"):
        nots.append(f"{p['new_files']} new file(s) (new files are never sent)")
    if nots:
        L.append("Not sent: " + "; ".join(nots))
    return L + [""]


def _md(rep, det):
    """the readable report: EXACTLY what is sent (the member sees this before saying yes)"""
    L = [f"# Bug report: {rep['title']}", "",
         f"Area: {AREAS.get(rep['area'], rep['area'])} | from: {'the studio page' if rep['source'] == 'page' else 'Claude (console)'}"
         f" | {rep['at']}" + (f" | video: {rep['project']}" if rep.get("project") else ""), "",
         "## What happened", rep["what"], ""]
    if rep.get("expected"):
        L += ["## What the member expected", rep["expected"], ""]
    if rep.get("steps"):
        L += ["## Steps / context", rep["steps"], ""]
    if rep.get("patch"):
        L += (["## What the fix does (written by the member's Claude: what was broken, the change, how it was tested)", rep["fix"].rstrip(), ""]
              if rep.get("fix") else ["## What the fix does", "(no explanation: sent from the studio page - read the patch)", ""])
        L += _fix_md(rep["patch"])
    elif rep.get("fix"):
        L += ["## Possible cause / fix (found by the member's Claude)", rep["fix"].rstrip(), ""]
    if rep.get("shot"):
        L += ["(a screenshot is attached)", ""]
    elif rep.get("shot_left"):
        L += ["(the screenshot was left out: with the fix the report would be too big for Rona's inbox)", ""]
    if det:
        t, s, lic, st = det["tool"], det["system"], det.get("licence") or {}, det["studio"]
        L += ["## Technical details",
              f"- Tool: {t.get('commit') or '?'} ({t.get('date') or '?'}), branch {t.get('branch') or '?'}, last update "
              f"{t.get('update') or '?'}" + (f", the member's own edits: {'; '.join(t['local_edits'])}" if t.get("local_edits") else ""),
              f"- System: {s.get('os')} | Python {s.get('python')} | GPU: {s.get('gpu')} | free disk {s.get('free_disk_gb', '?')} GB"
              + (f" | Gemini: {s['gemini']}" if s.get("gemini") else ""),
              "- Licence: " + (f"{lic.get('id')} (until {lic.get('until')}), GitHub {lic.get('github') or '-'}" if lic.get("id")
                              else f"problem: {lic.get('problem', '?')}"),
              f"- Studio: {st['state']}"]
        if st.get("log"):
            L += ["", "Studio log (last lines):", "```", *st["log"], "```"]
        if st.get("autoupdate"):
            L += ["", "Automatic updates (autoupdate.log):", "```", *st["autoupdate"], "```"]
        if st.get("update_status"):
            L += [f"- Automatic update status: `{json.dumps(st['update_status'], ensure_ascii=False)[:600]}`"]
        pj = det.get("project")
        if pj:
            L += ["", f"### The video: {pj['slug']}" + (" (no such project on this PC)" if pj.get("missing") else "")]
            for k in ("job.json", "progress.json", "target.json"):
                if k in pj:
                    L += [f"{k}: `{json.dumps(pj[k], ensure_ascii=False)[:1500]}`"]
            for name, lines in (pj.get("logs") or {}).items():
                L += ["", f"{name} (last lines):", "```", *lines, "```"]
        if t.get("diff"):
            L += ["", "### The member's own changes to the tool (git diff)", "```diff", t["diff"], "```"]
        elif t.get("diff_left_out"):
            L += ["", "### The member's own changes to the tool: the diff was left out (only the file names above go) - it holds "
                      "something that looks like a key or private data:", *[f"- {x}" for x in t["diff_left_out"]]]
    return scrub("\n".join(L).strip() + "\n")


# ------------------------------------------------------------------ a report on this PC
def _path(rid, *a):
    return os.path.join(DIR, rid, *a)


def _state(rid):
    try:
        return json.load(open(_path(rid, "state.json"), encoding="utf-8"))
    except Exception:
        return {"state": "draft"}


def _save_state(rid, st):
    tmp = _path(rid, "state.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _path(rid, "state.json"))


def _shot(src, dest, limit=SHOT_MAX):
    """the screenshot as a JPEG of at most `limit` bytes (a phone photo of a screen too); '' when it cannot be read or made
    that small"""
    if limit <= 0:
        return ""
    try:
        from PIL import Image
        im = Image.open(src)
        im = im.convert("RGB")
        for side, q in ((1600, 82), (1280, 72), (1024, 65), (800, 60), (640, 55), (480, 50)):
            c = im.copy()
            c.thumbnail((side, side))
            buf = io.BytesIO()
            c.save(buf, "JPEG", quality=q, optimize=True)
            if buf.tell() <= limit:
                open(dest, "wb").write(buf.getvalue())
                return dest
    except Exception:
        pass
    return ""


_PLACE = {"member": "m" * 40, "licence": "l" * 40, "login": "g" * 40, "sig": "s" * 40}   # each field's longest: an upper bound


def _body(rep, shot_str, signed=None):
    """the exact bytes POSTed to the inbox (send() builds the same, signed): with the placeholder fields its upper bound"""
    report_str = json.dumps(rep, ensure_ascii=False, sort_keys=True)
    return json.dumps(dict(signed or _PLACE, report=report_str, shot=shot_str)).encode()


def _shot_str(rid, rep):
    p = _path(rid, "shot.jpg")
    return base64.b64encode(open(p, "rb").read()).decode() if rep.get("shot") and os.path.exists(p) else ""


def new(what, area="misc", expected="", steps="", project=None, fix="", shot=None, title="", with_details=True, source="console",
        with_fix=False, fix_files=None):
    """save a report on this PC (not sent) -> (id, the preview text = exactly what would be sent: report.md - with a fix, its
    whole patch too). with_fix: the report carries the fix on this PC (collect_fix; FixRefused = nothing saved)."""
    what = (what or "").strip()
    if not what:
        raise ValueError("say what happened first")
    patch = None
    if with_fix:
        if source == "console" and len((fix or "").strip()) < 40:
            raise FixRefused("why", "say what the fix does first: --fix <file> with Broken: / Fix: / Tested: (what failed, what the "
                                    "change does, the commands you ran and their results)")
        patch = collect_fix(fix_files)
    area = area if area in AREAS else "misc"
    rid = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)
    os.makedirs(_path(rid), exist_ok=True)
    try:
        first = re.split(r"(?<=[.!?])\s|\n", what, maxsplit=1)[0]
        t = ""
        for cand in (title, first):                                 # "[Fix]" / "[fix]x" typed by hand: one form only, and only on
            t = re.sub(r"(?i)^\s*\[fix\]\s*", "", scrub((cand or "").strip())).strip()   # a report that carries a fix
            if t:
                break
        if patch:
            t = "[fix] " + t                                        # Rona's inbox list shows FIX for it (the Worker keeps a title)
        rep = {"v": 1, "id": rid, "at": time.strftime("%Y-%m-%d %H:%M"), "area": area, "source": source,
               "title": t[:90], "what": scrub(what[:TEXT_MAX]), "expected": scrub((expected or "")[:TEXT_MAX]),
               "steps": scrub((steps or "")[:TEXT_MAX]), "fix": scrub((fix or "")[:FIX_MAX]), "project": project or ""}
        if patch:
            rep["patch"] = patch
        try:
            from app import i18n
            rep["lang"] = i18n.lang()
        except Exception:
            pass
        det = details(project, with_diff=not patch) if with_details else None
        # measured first, the screenshot left out (the text with its longer "left out" line + both marks: an upper bound) - the
        # inbox takes INBOX_MAX bytes at most: a big fix + a big screenshot must never make a report it refuses
        probe = dict(rep, shot=True, shot_left=True, text=_md(dict(rep, shot_left=True), det))
        size0 = len(_body(probe, ""))
        if size0 > BODY_MAX:
            if patch:
                raise FixRefused("too_big", f"with the fix the report is {size0:,} bytes (at most {BODY_MAX:,}) - keep only the lines "
                                            "that fix this bug")
            raise ValueError(f"the report is {size0:,} bytes (at most {BODY_MAX:,}) - say it shorter")
        limit = min(SHOT_MAX, (BODY_MAX - size0 - 256) * 3 // 4)       # (base64 makes 4 bytes of every 3)
        if shot:
            if _shot(shot, _path(rid, "shot.jpg"), limit):
                rep["shot"] = True
            elif limit < SHOT_MAX:
                rep["shot_left"] = True
        rep["text"] = _md(rep, det)
        size = len(_body(rep, _shot_str(rid, rep)))
        if size > BODY_MAX and rep.get("shot"):                     # (never expected: the measure above is an upper bound)
            os.remove(_path(rid, "shot.jpg"))
            rep.pop("shot", None)
            rep["shot_left"] = True
            rep["text"] = _md(rep, det)
            size = len(_body(rep, ""))
        with open(_path(rid, "report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        md = rep["text"]
        if patch:
            with open(_path(rid, "fix.diff"), "wb") as f:           # byte for byte what goes
                f.write(patch["diff"].encode("utf-8"))
            md += "\n## The patch itself (sent exactly as it is, after the key scan)\n```diff\n" + patch["diff"] + "```\n"
        open(_path(rid, "report.md"), "w", encoding="utf-8").write(md)
        _save_state(rid, {"state": "draft", "made": rep["at"], "bytes": size})
    except BaseException:
        shutil.rmtree(_path(rid), ignore_errors=True)
        raise
    return rid, md


def _service():
    """(the bug inbox's address, the app key) - Rona's check-in service; RONA_BUG_URL only for tests"""
    import rona_license as yl
    dv = yl._devices()
    url = os.environ.get("RONA_BUG_URL") or dv.get("url") or ""
    return url.rstrip("/"), str(dv.get("app") or "")


def _signed(report_str, shot_str):
    import rona_license as yl
    p = yl.check()
    code = open(yl.KEY_FILE, encoding="utf-8").read().strip()
    mh, lid = yl.member_hash(p), str(p.get("id") or "")
    msg = f"{mh}|{lid}|{hashlib.sha256(report_str.encode()).hexdigest()}|{hashlib.sha256(shot_str.encode()).hexdigest()}".encode()
    sig = hmac.new(hashlib.sha256(("rona-bug|" + code).encode()).digest(), msg, "sha256").hexdigest()[:40]
    return {"member": mh, "licence": lid, "login": yl._login(), "sig": sig}


def send(rid):
    """send a saved report (the member said yes) -> ("sent", the inbox's id) | ("waiting", why) | ("error", why). A fix's files
    are marked ready for the update (git add) once the report is sent or waits to go by itself - never while the inbox refuses
    it (a refused report's files are unmarked again: it never reaches Rona, so no update brings that change)"""
    if not os.path.exists(_path(rid, "report.json")):
        return "error", f"no report {rid} on this PC"
    try:
        rep = json.load(open(_path(rid, "report.json"), encoding="utf-8"))
    except Exception as e:
        return "error", f"report {rid} cannot be read ({type(e).__name__})"
    st = _state(rid)
    if st.get("state") == "sent":
        return "sent", st.get("ref", "")
    url, app = _service()
    st.update(state="waiting", asked=st.get("asked") or time.strftime("%Y-%m-%d %H:%M"))
    st.pop("why", None)
    _save_state(rid, st)                                            # the member's yes stands: it goes by itself once it can
    res = _post(rid, rep, st, url, app)
    if rep.get("patch"):
        _fix_staging(rid, rep["patch"])
    return res


def _fix_staging(rid, patch):
    """after a send: a sent / waiting fix's files staged once (_stage_fix), a refused one's unstaged - but never a file whose
    current change another sent / waiting report carries (its update must still merge it away)"""
    st = _state(rid)
    if st.get("state") in ("waiting", "sent") and "staged" not in st:
        st["staged"] = _stage_fix(patch)
        _save_state(rid, st)
    elif st.get("state") == "refused" and st.get("staged") != []:
        others = {sha for sha, r in _sent_shas().items() if r != rid}
        back = [p for p in st.get("staged") or [] if hashlib.sha256(_file_diff(p) or b"").hexdigest() not in others]
        if back:
            _git(["reset", "-q", "--", *back])                      # the index only: the member's files keep their fix
        st["staged"] = []
        _save_state(rid, st)


def _post(rid, rep, st, url, app):
    """one try to POST a saved report -> (result, why); st is saved with what happened"""
    if not url:
        return "waiting", "the bug inbox is not set up on this PC yet (update the tool) - the report is saved and goes by itself later"
    today = time.strftime("%Y-%m-%d")
    if sum(1 for r in _all() if (r["st"].get("sent_at") or "").startswith(today)) >= MAX_SENT_DAY:
        return "waiting", f"{MAX_SENT_DAY} reports went today already - this one goes tomorrow by itself"
    report_str = json.dumps(rep, ensure_ascii=False, sort_keys=True)
    shot_str = _shot_str(rid, rep)
    body = _body(rep, shot_str, _signed(report_str, shot_str))
    if len(body) > INBOX_MAX:                                       # the inbox would refuse it every hour, forever
        st.update(state="refused", why=f"too big for the bug inbox ({len(body):,} bytes)")
        _save_state(rid, st)
        return "error", f"the report is too big for the bug inbox ({len(body):,} bytes, at most {INBOX_MAX:,}) - it is not sent"
    req = urllib.request.Request(url + "/bug", data=body, method="POST",
                                 headers={"content-type": "application/json", "x-rona-app": app, "user-agent": "rona-bugreport/1"})
    st["tries"] = st.get("tries", 0) + 1
    st["last_try"] = time.time()
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            ref = json.loads(r.read() or b"{}").get("id")
    except urllib.error.HTTPError as e:
        try:
            why = (json.loads(e.read() or b"{}").get("error") if e.headers.get("content-type", "").startswith("application/json") else "") or f"HTTP {e.code}"
        except Exception:
            why = f"HTTP {e.code}"
        if e.code in (400, 413):                                    # too big / not the tool's own format: the same every try
            st.update(state="refused", why=str(why)[:200])
            _save_state(rid, st)
            return "error", f"the bug inbox refused it ({why}) - it is not tried again"
        _save_state(rid, st)
        if e.code == 429:
            return "waiting", "10 reports went today already - this one goes tomorrow by itself"
        return ("waiting", f"the bug inbox did not take it ({why}) - it is saved and tried again later") if e.code >= 500 or e.code == 404 \
            else ("error", f"the bug inbox refused it ({why})")
    except Exception as e:
        _save_state(rid, st)
        return "waiting", f"no answer from the bug inbox ({type(e).__name__}) - the report is saved and goes by itself later"
    if not ref:                                                     # an older service without the inbox: it answers {"ok": true}
        _save_state(rid, st)
        return "waiting", "the bug inbox is not ready yet - the report is saved and goes by itself as soon as it is"
    st.update(state="sent", ref=ref, sent_at=time.strftime("%Y-%m-%d %H:%M"), status="new")
    _save_state(rid, st)
    return "sent", ref


def _all():
    out = []
    for p in glob.glob(os.path.join(DIR, "*", "report.json")):
        rid = os.path.basename(os.path.dirname(p))
        try:
            rep = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        out.append({"id": rid, "rep": rep, "st": _state(rid)})
    return sorted(out, key=lambda r: r["id"], reverse=True)


def mine(refresh=True):
    """this PC's reports, newest first: [{id, at, title, area, state, status, note, why}] - sends the waiting ones (the member
    already said yes; at most one try an hour each - never a refused one) and asks the inbox for Rona's answers (at most every
    10 min)"""
    rows = _all()
    if refresh:
        for r in rows:
            if r["st"].get("state") == "waiting" and time.time() - r["st"].get("last_try", 0) > 3600:
                send(r["id"])
        rows = _all()
        sent = [r for r in rows if r["st"].get("state") == "sent" and r["st"].get("ref")]
        if sent and time.time() - max(r["st"].get("checked", 0) for r in sent) > 600:
            url, _ = _service()
            try:
                q = ",".join(r["st"]["ref"] for r in sent[:30])
                with urllib.request.urlopen(urllib.request.Request(f"{url}/bug/status?ids={q}", headers={"user-agent": "rona-bugreport/1"}),
                                            timeout=15) as resp:
                    ans = json.loads(resp.read() or b"{}")
                for r in sent[:30]:
                    a = ans.get(r["st"]["ref"]) or {}
                    r["st"].update(checked=time.time(), status=a.get("status") or r["st"].get("status", "new"), note=a.get("note", r["st"].get("note", "")))
                    _save_state(r["id"], r["st"])
            except Exception:
                pass
    return [{"id": r["id"], "at": r["rep"].get("at"), "title": r["rep"].get("title"), "area": r["rep"].get("area"),
             "state": r["st"].get("state", "draft"), "status": r["st"].get("status", ""), "note": r["st"].get("note", ""),
             "sent_at": r["st"].get("sent_at", ""), "why": r["st"].get("why", "")} for r in rows if r["st"].get("state") != "draft"]


def drop_drafts(days=7):
    """drafts the member never sent, older than `days` (the page's previews)"""
    for r in _all():
        if r["st"].get("state") == "draft" and time.time() - os.path.getmtime(_path(r["id"], "report.json")) > days * 86400:
            shutil.rmtree(_path(r["id"]), ignore_errors=True)


# ------------------------------------------------------------------ console
_WORDS = {"new": "sent", "seen": "seen by Rona", "fixed": "FIXED - update to get it", "need-info": "Rona needs more details",
          "not-a-bug": "not a bug (see Rona's note)"}


def _left(p):
    return "; ".join(f"{x['path']} ({WHY.get(x['why'], x['why'])})" for x in p.get("left_out") or [])


def _fix_line(p, names):
    s = (f"FIX: {len(p['files'])} of the tool's files go as a patch Rona can apply - "
         + ", ".join(f"{f['path']} +{f['add']} -{f['del']}" for f in p["files"])
         + f" (from commit {p['base'][:7]}, {'on origin/main' if p.get('on_origin') else 'origin/main unknown'})")
    if p.get("left_out"):
        s += "; not sent: " + _left(p)
    if names:
        s += (f"; {len(names)} new file(s) (new files are never sent: {', '.join(names[:8])}" + (" ..." if len(names) > 8 else "") + ")")
    return s


def main(a):
    try:
        sys.stdout.reconfigure(errors="replace")                    # a diff's non-Latin text on any console
    except Exception:
        pass
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 0
    cmd = a[0]

    def opt(k, default=""):
        return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else default

    files = [x for x in opt("--files").split(",") if x.strip()] or None
    if cmd == "new":
        if "-h" in a[1:] or "--help" in a[1:]:          # the options (`new --help` crashed with a traceback, `new -h` was saved
            print(__doc__); return 0                     # as a draft report that said "-h")
        flags = {"--area", "--expected", "--steps", "--project", "--fix", "--shot", "--title", "--files"}
        words = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] not in flags]
        fix = opt("--fix")
        fix = open(fix, encoding="utf-8").read() if fix and os.path.exists(fix) else fix
        with_fix = "--with-fix" in a
        try:
            rid, text = new(" ".join(words), opt("--area", "misc"), opt("--expected"), opt("--steps"), opt("--project") or None, fix,
                            opt("--shot") or None, opt("--title"), "--no-details" not in a, "console", with_fix=with_fix, fix_files=files)
        except FixRefused as e:                          # nothing saved: what to change, in one line
            print(f"not saved: the fix cannot go: {e}")
            return 2
        except ValueError as e:                          # no words: nothing saved - said in one line, no traceback
            print(f'not saved: {e} - python -m studio.bugreport new "<what happened>" [--area <area>] ... (--help: every option)')
            return 2
        rep = json.load(open(_path(rid, "report.json"), encoding="utf-8"))
        print(rep["text"])
        p = rep.get("patch")
        if p:
            lines = p["diff"].splitlines()
            print("## The patch itself (sent exactly as it is, after the key scan)\n```diff")
            print("\n".join(lines[:CONSOLE_DIFF_LINES]))
            if len(lines) > CONSOLE_DIFF_LINES:
                print(f"... ({len(lines) - CONSOLE_DIFF_LINES} more lines: the whole fix is in bug_reports/{rid}/fix.diff - it goes "
                      "exactly as written there)")
            print("```")
            try:
                names = _changes()[2]
            except Exception:
                names = []
            print(_fix_line(p, names))
        print(f"--- report {rid} saved on this PC, NOT sent. This text is exactly what goes to Rona (keys, passwords, cookies and "
              f"proxy logins hidden). After the member's yes: python -m studio.bugreport send {rid}")
        if not p:
            fs = [f for f in fix_summary()["files"] if not f["sent"]]
            if fs:
                print(f"--- this PC has its own changes to {len(fs)} of the tool's files ("
                      + ", ".join(f"{f['path']} +{f['add']} -{f['del']}" for f in fs[:6]) + (" ..." if len(fs) > 6 else "")
                      + "). If they fix this bug, make the report with --with-fix and --fix <explanation> instead: Rona reviews the "
                        "fix and, if good, it comes back in an update for everyone (the studio-page-dev skill: A fix to the tool's "
                        "own files).")
        return 0
    if cmd == "fix":
        names = []
        try:
            p = collect_fix(files, names)
        except FixRefused as e:
            print(f"REFUSED: {e}")
            return 2
        print(f"FIX on this PC (what --with-fix sends): base {p['base'][:7]} "
              f"({'on origin/main' if p.get('on_origin') else 'origin/main unknown'})")
        for f in p["files"]:
            print(f"  {f['path']}  +{f['add']} -{f['del']}")
        if p["left_out"]:
            print("left out (never sent): " + _left(p))
        if names:
            print("new files (never sent): " + ", ".join(names))
        print(f"size: {p['bytes']:,} bytes of {PATCH_MAX:,}")
        print("scan: nothing key-like found (no scan knows every key or private detail: read every line before it goes)")
        return 0
    if cmd == "send" and len(a) > 1:
        res, why = send(a[1])
        msg = {"sent": f"sent to Rona (inbox id {why}) - his answer shows in the studio (Report a bug -> Your reports) and in "
                       f"`python -m studio.bugreport list`",
               "waiting": f"saved, not sent yet: {why}", "error": f"NOT sent: {why}"}[res]
        staged = _state(a[1]).get("staged") if res != "error" else None
        if staged:
            msg += (f" | the fix's files are marked ready for the update (git add): {', '.join(staged)} - an update that brings "
                    "exactly this change merges it away by itself; an update that brings ANY other version of these files (Rona "
                    "changed the fix, another change to them came first, or the fix is not in yet) stops with 'your own changes "
                    "block it': then `python -m studio.bugreport list` says whether Rona fixed it (the studio-page-dev skill: "
                    "After the send)")
        print(msg)
        return 0 if res != "error" else 1
    if cmd == "list":
        rows = mine(refresh=True)
        if not rows:
            print("no bug reports sent from this PC"); return 0
        for r in rows:
            s = (_WORDS.get(r["status"], r["status"]) if r["state"] == "sent" else
                 f"NOT sent: {r.get('why') or 'the bug inbox refused it'}" if r["state"] == "refused" else "waiting to be sent")
            print(f"{r['id']}  {r['at']}  [{r['area']}] {r['title'][:70]}  -> {s}" + (f"\n    Rona: {r['note']}" if r.get("note") else ""))
        return 0
    if cmd == "show" and len(a) > 1:
        p = _path(a[1], "report.md")
        print(open(p, encoding="utf-8").read() if os.path.exists(p) else f"no report {a[1]}")
        return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
