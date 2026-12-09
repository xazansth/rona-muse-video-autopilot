# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""places.py - the named places of the studio page (chat-first plan, lane A item 4, 2026-11-23).
Claude shows the member the exact spot: pane_url("send") = http://localhost:8765/#cat&focus=send . That address is opened in the Claude
desktop app's Browser pane (python -m app.open --pane --at send prints it) or in the member's own browser (python -m app.open --at send),
and app/static/focus.js draws a ring and a small "Claude: here" around the page's [data-focus="send"].

PLACES       name -> {path, hash, focus, what, src} - every tab of HOME's top bar has one (a member asks the chat to open any tab)
               path   the page ("/" = HOME, "/ideation", "/gta6", "/addons", "/nicheapp" = the Niche window)
               hash   the page's own route, without the "#" ("cat", "vids:<slug>", "scripts"; "" = none)
               focus  the [data-focus] name focus.js rings (None = open the place only, no ring)
               what   one plain English line for Claude and the member (console words stay English)
               src    the app/static file that holds the anchor (an Ideation step's anchor is in the step's own page)
             a name with <...> takes what it names: style:<id>, video:<slug>, post:<video>, reap:<id> ("{}" in a field = that value)
pane_url(name, port)  the address. The hash ENDS with "&focus=<name>" (or is "#focus=<name>" when the place has no route), exactly as
             focus.js's split() reads it. Never ?focus=: a query change reloads the page and loses a picked file or a pasted script.
             No file, network or import beyond the name check - safe to call in a selftest.
verify(name) the check that needs this PC: a style the studio has (studio.styles.get), a video with projects/<slug>/job.json.
             (A reaped channel's id is not checked: the page itself shows what it has.)
table_text() every place and what it shows (python -m app.open --places)
at_text()    the two lines python -m app.open --at prints: PANE: <url> and PLACE: <what>
Errors are PlaceError (a ValueError) with a plain sentence that says what to do. Check: python tools/focus_places_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8765
NAME = re.compile(r"^[A-Za-z0-9:._-]{1,80}$")          # = focus.js's NAME (what a focus name may be)
PARAM = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9._-]{0,71}$")   # what a style id / slug / id after the colon may be ("video:" + it
#                                                          stays <= 80; never a dot first: "..")


class PlaceError(ValueError):
    """a plain sentence: what is wrong and what to do"""


def _p(path, route, focus, what, src="index.html"):
    return {"path": path, "hash": route, "focus": focus, "what": what, "src": src}


PLACES = {
    "home": _p("/", "cat", None, "HOME - the video request page on its first tab (opens the page only: nothing is ringed)"),
    "style:<id>": _p("/", "style:{}", "style:{}", "HOME - the style card \"{}\" in the style list, picked"),
    "voiceover": _p("/", "cat", "voiceover", "HOME - the box where the voice-over file is dropped"),
    "script": _p("/", "cat", "script", "HOME - the box where a script is pasted instead of a voice-over file"),
    "voice": _p("/", "cat", "voice", "HOME - the voice picker for a pasted script"),
    "send": _p("/", "cat", "send", "HOME - the Send button that makes the video request"),
    "niche-match": _p("/", "cat", "niche-match", "HOME - the niche box where 1-3 links of the member's niche are added (it shows once "
                                                 "a catalog style is picked: show style:<id> first)"),
    "rules": _p("/", "cat", "rules", "HOME - the box for the member's own rules for this video"),
    "effort": _p("/", "cat", "effort", "HOME - the Full / Faster choice"),
    "sound": _p("/", "cat", "sound", "HOME - the sound effects choice"),
    "my-videos": _p("/", "vids", "my-videos", "My videos - the list of the member's videos"),
    "video:<slug>": _p("/", "vids:{}", "video:{}", "My videos - the card of the video \"{}\""),
    "post:<video>": _p("/", "post:{}", "post", "My videos - the Post on YouTube box of the video \"{}\"", "videopost.js"),
    "proxies": _p("/", "proxies", "proxy-add", "HOME, Download proxies box (at the top of HOME) - where the member's proxies are pasted"),
    "gemini-keys": _p("/", "gemini", "gemini-key", "HOME, Gemini keys box - where the member pastes a Gemini key"),
    "cloud-keys": _p("/", "cloudkeys", "cloud-key", "HOME, Cloud keys box - where the member pastes a cloud render key"),
    "link-channel": _p("/", "cat", "link-channel", "HOME, Link your channel card - the box where the member pastes their channel "
                                                   "link (or the Link it / Change button that shows it)", "linkchannel.js"),
    "smart-finder": _p("/", "cat", "smart-finder", "HOME, Smart finder (its title line) - the member's clip library; the member "
                                                   "opens it and chooses sharing with the community library themselves"),
    "reaper": _p("/", "reap", "reap-link", "Video Reaper - the box where a channel or video link is pasted"),
    "reap:<id>": _p("/", "reap:{}", "reap-card", "Video Reaper - the card of the reaped channel \"{}\""),
    "shorts": _p("/", "shorts", "shorts-idea", "Shorts Studio - the box where the Shorts idea is typed"),
    "headcast": _p("/", "head", "head-upload", "Head Cast - where the facecam recording is dropped"),
    "clipping-farm": _p("/", "pod", "pod-upload", "Clipping Farm - where the podcast file is dropped (or a link pasted)"),
    "script-reaper": _p("/ideation", "scripts", "script-topic", "Ideation, Script Reaper step - the box where the link of a video whose "
                                                                "script works is pasted", "scripts.html"),
    "niche-finder": _p("/ideation", "niche", "niche-start", "Ideation, Niche Finder step - the box that starts a niche check", "niche.html"),
    "my-voices": _p("/ideation", "voices", "voice-add", "Ideation, My voices step - the + Add my voice button (its file box shows "
                                                       "once the member opens it)", "voices.html"),
    "feeds": _p("/ideation", "feeds", "feed-add", "Ideation, My feeds step - where a channel feed is added", "feeds.html"),
    "start": _p("/ideation", "start", None, "Ideation, the Start step (opens the step only: nothing is ringed)", "start.html"),
    "autopilot": _p("/ideation", "autopilot", None, "Ideation, the Autopilot step (opens the step only: its switches are never ringed)", "autopilot.html"),
    "niche-app": _p("/nicheapp", "", "niche-steps", "The Niche window (its own window, beside the Editor) - its 5 steps: find a niche, "
                                                   "watch it, study it, pick a topic, then the script and the video", "nicheapp.html"),
    "reaper-app": _p("/reaperapp", "", "reaper-steps", "The Channel Reaper window (its own window, beside the Editor and the Niche window) - its 5 steps: "
                                                      "study a channel, clone its style, save its script format, your styles, use it", "reaperapp.html"),
    "thumbs-app": _p("/thumbapp", "", "thumbs-ask", "The Thumbnail Studio (its own window) - a layered thumbnail editor: pictures, text, circles and arrows, "
                                                  "and the Ask Claude box for changes", "thumbapp.html"),
    "gta6-footage": _p("/gta6", "footage", "gameplay-link", "GTA 6 Farm, Footage tab - the box where a gameplay link is pasted", "gta6.html"),
    "addons": _p("/addons", "", "addons-market", "Add-ons - the list of add-ons to browse and install", "addons.html"),
    "reaper-intelligence": _p("/", "ri", None, "Rona Studio Intelligence tab - what Rona Studio remembers, its niche studies, the "
                                                  "styles it built (opens the tab only: nothing is ringed)"),
    "animation-builder": _p("/", "anim", None, "The Animation Builder tab - the member's own style from the animations they tick "
                                               "(opens the tab only: nothing is ringed)"),
    "trending-styles": _p("/", "trend", None, "The Trending styles tab - the catalog's styles ranked by what to build first "
                                              "(opens the tab only: nothing is ringed)"),
    "instagram-styles": _p("/", "ig", None, "The Instagram styles tab - editing styles rebuilt from viral reels, each opened in "
                                            "its studio (opens the tab only: nothing is ringed)"),
    "stickman": _p("/", "stick", None, "The Stickman Studio tab - stick-figure videos drawn in code, short or long "
                                       "(opens the tab only: nothing is ringed)"),
    "3d-doc": _p("/", "doc3d", None, "The 3D Doc Studio tab (BETA) - 3D documentaries built in code, in a built-in or cloned "
                                     "look (opens the tab only: nothing is ringed)"),
    "bug": _p("/", "cat", "bug", "HOME - the bug report button (in the top bar)", "bugreport.js"),
}
if os.environ.get("RONA_THUMBAPP", "").strip() != "1":    # the Thumbnail Studio is OFF for members since 2026-12-08 (app.thumbapp.enabled)
    PLACES.pop("thumbs-app", None)
_STATIC = {k for k in PLACES if "<" not in k}
_DYN = {k.partition(":")[0]: k for k in PLACES if "<" in k}          # "style" -> "style:<id>"


def names():
    return list(PLACES)


def resolve(spec):
    """the place a name stands for: a copy of its row with "{}" filled in, plus name (as normalised), kind (style / video / post / reap
    or None) and arg (what follows the colon). PlaceError when it is no place"""
    s = str(spec if spec is not None else "").strip()
    if not s:
        raise PlaceError("Say which place: python -m app.open --at <place> (python -m app.open --places lists them).")
    if s.lower() in _STATIC:
        p = dict(PLACES[s.lower()])
        p.update(name=s.lower(), kind=None, arg=None)
    else:
        head, sep, arg = s.partition(":")
        key = _DYN.get(head.lower())
        if key is None:
            raise PlaceError('There is no place called "%s". The places are: %s (python -m app.open --places says what each one shows).'
                             % (s, ", ".join(PLACES)))
        if not sep or not arg:
            raise PlaceError('"%s" needs the name it shows after the colon: %s' % (head.lower(), key))
        if not PARAM.match(arg):
            raise PlaceError('"%s" is not a name the page can show (letters, digits, . _ - only, at most 72 characters).' % arg)
        p = dict(PLACES[key])
        for f in ("hash", "focus", "what"):
            if p[f]:
                p[f] = p[f].replace("{}", arg)
        p.update(name=head.lower() + ":" + arg, kind=head.lower(), arg=arg)
    if p["focus"] is not None and not NAME.match(p["focus"]):
        raise PlaceError('"%s" is too long a name for the page to ring (80 characters at most).' % p["focus"])
    return p


def pane_url(spec, port=PORT):
    """http://localhost:<port><path>#<route>&focus=<name>  ("#focus=<name>" without a route, "#<route>" without a focus name)"""
    p = resolve(spec)
    try:
        port = int(port)
        if not 0 < port < 65536:
            raise ValueError
    except (TypeError, ValueError):
        raise PlaceError("The port must be a number from 1 to 65535, not %r." % (port,))
    if p["hash"] and p["focus"]:
        frag = "#%s&focus=%s" % (p["hash"], p["focus"])
    elif p["focus"]:
        frag = "#focus=%s" % p["focus"]
    else:
        frag = "#" + p["hash"] if p["hash"] else ""
    return "http://localhost:%d%s%s" % (port, p["path"], frag)


def verify(spec, root=None, style_get=None):
    """the named style / video exists on this PC (PlaceError when not). root = the projects folder, style_get = studio.styles.get -
    both only for tests. A name that names nothing (send, gemini-keys ...) has nothing to check"""
    p = resolve(spec)
    kind, arg = p["kind"], p["arg"]
    if kind == "style":
        get = style_get
        if get is None:
            try:
                from studio import styles
                get = styles.get
            except Exception:                               # (the styles cannot load here: the page itself says what it has)
                return
        try:
            found = get(arg)
        except Exception:
            return
        if not found:
            raise PlaceError('This studio has no style called "%s" (the style cards on HOME list them).' % arg)
    elif kind in ("video", "post"):
        base = root or os.path.join(ROOT, "projects")
        if not os.path.isfile(os.path.join(base, arg, "job.json")):
            raise PlaceError('There is no video "%s" on this PC (projects/%s/job.json is missing) - the My videos tab lists the ones it has.'
                             % (arg, arg))


def table_text():
    """python -m app.open --places: every name, then what it shows"""
    w = max(len(k) for k in PLACES)
    out = ["Places for python -m app.open [--pane] --at <place>   (the name, then what it shows):"]
    for k, v in PLACES.items():
        ph = k[k.index("<"):] if "<" in k else ""
        out.append("  %s  %s" % (k.ljust(w), v["what"].replace("{}", ph)))
    out.append('A name with <...> takes what it names, for example style:caprae or video:<slug of a request from My videos>.')
    return "\n".join(out)


def at_text(spec, port=PORT, check=True, **kw):
    """the lines python -m app.open --at prints: PANE: <url> and PLACE: <what it shows> (kw: verify's root / style_get)"""
    if check:
        verify(spec, **kw)
    return "PANE: %s\nPLACE: %s" % (pane_url(spec, port), resolve(spec)["what"])
