# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Channel Reaper window (2026-12-08, the owner: the studio's features sorted into app windows - "the third app is about channel
study, reaping, script reaping"): ONE more page of the studio - http://localhost:8765/reaperapp (app/static/reaperapp.html +
reaperapp.js, served by app/reaperapp_api.py) - in a window of its own beside the Editor and the Niche window, for everything that
studies a channel and turns it into the member's own look and script format. It frames pages the studio already has (nothing is
rewritten, nothing leaves the main studio) and adds one native panel, Use it.

  python -m app.reaperapp                          this how-to
  python -m app.reaperapp open [<step>] [--pane]   the window as its OWN app window (Microsoft Edge / Chrome app mode); the studio is
                                                   started first (app.open's own start). <step> = study | clone | format | styles |
                                                   use, or one page of a step: analyze, reap, match, stickman, doc3d, head, short,
                                                   scripts, built, gta. --pane: print the address for the Browser pane instead.

The 5 steps, in workflow order (each frames an existing page - the address of the frame is in app/static/reaperapp.js):
  1 study   Study a channel     analyze = the Channel Analyzer + its report (HOME's Video Reaper tab, /#reap)
  2 clone   Clone its style     reap = "How to reap a style perfectly" + Reap this style; match = NICHE MATCH (a catalog style tuned to
                                your niche's links); stickman / doc3d / head / short = clone a Stickman or 3D channel's look, a Head Cast
                                reference, a competitor's Short format
  3 format  Save their script format   scripts = the Script Reaper's reap-a-format half (/scripts)
  4 styles  Your styles         built = the styles Rona Studio built, analyzed channels, niche studies (Reaper Intelligence);
                                gta = the GTA 6 Farm's Styles + Add my style
  5 use     Use it              the hand-offs: "Use this style" -> the Editor, "Write a script in this format" -> the Niche window's
                                Script Reaper page
Exit codes of open: 0 = open (or the PANE line printed), 1 = the studio did not start, 2 = no such step, 4 = the studio is still
starting, or runs code from before this window (restart it). Check: python tools/reaperapp_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, sys

STEPS = ("study", "clone", "format", "styles", "use", "analyze", "reap", "match", "stickman", "doc3d", "head", "short", "scripts",
         "built", "gta")


def window_url(step=None, port=8765):
    return f"http://localhost:{port}/reaperapp" + (f"#{step}" if step else "")


def window_here(step=None, port=8765, browser=None, launch=None):
    """the Channel Reaper window opened BY the running studio (POST /api/apps/open, /api/reaperapp/open) -> True = a window of its own
    was started; False = no Edge / Chrome on this PC, or it did not start (the page then opens /reaperapp in a browser tab itself)"""
    from app import editor as E
    b = (browser or E.app_browser)()
    if not b:
        return False
    try:
        (launch or E._launch)(list(b[1]) + [f"--app={window_url(step, port)}"])
        return True
    except OSError:
        return False


def open_window(step=None, pane=False, say=print, AO=None, browser=None, launch=None, fallback=None):
    """`open [<step>] [--pane]` -> the exit code: 0 = open (or the PANE line printed), 1 = the studio did not start, 2 = no such
    step (nothing started), 4 = the studio is still starting, or runs code from before the Channel Reaper window (restart it). The
    studio is started the way app.open starts it; the window is app.editor's (app_browser / _launch / _own_window). AO, browser,
    launch, fallback: the self-test's."""
    from app import editor as E
    if step is not None and step not in STEPS:
        say(f"no step {step} - the steps: {', '.join(STEPS)} (nothing was opened)")
        return 2
    if AO is None:
        from app import open as AO                    # noqa: N811 - (its PORT reads --port from this command line too)
    port = AO.PORT
    if not AO.running():
        st = AO.start()
        if st == AO.WAITING:
            say(AO._still(port))
            return 4
        if not st:
            say("studio did not start - the reason is in studio_server.log.")
            return 1
    code, _ans = AO._http("/reaperapp")
    if code == 404:
        say("The studio runs code from before the Channel Reaper window - restart it, then run this again: python -m app.open --restart --pane")
        return 4
    url = window_url(step, port)
    if pane:
        say(f"PANE: {url}")
        return 0
    return E._own_window(url, "Channel Reaper", "; its menu offers Install", say, browser or E.app_browser, launch or E._launch, fallback)


def main(a):
    cmd = a[0] if a else ""
    if cmd in ("", "help", "-h", "--help"):
        print(__doc__)
        return 0
    if cmd == "open":
        port_val = a[a.index("--port") + 1] if "--port" in a and a.index("--port") + 1 < len(a) else None
        args = [x for x in a[1:] if not x.startswith("--") and x != port_val]
        return open_window(args[0] if args else None, pane="--pane" in a)
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
