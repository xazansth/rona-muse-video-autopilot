# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Rona Studio on the desktop (2026-11-30, the owner: "we have a short cut for the editor ... the home studio that was in localhost
could be also an app"): ONE icon the member double-clicks - the studio starts by itself when it is not running, then the window
opens. No chat, no command to remember.

  python -m app.shortcut add [editor|studio|niche|reaper]      put the icon on the desktop (editor = the Editor window, the default;
                                                        studio = the full studio in a window of its own; niche = the Niche window)
  python -m app.shortcut remove [editor|studio|niche|reaper]   take it off again (only the tool's own icon, by its own name)
  python -m app.shortcut menu [remove]                  Windows (2026-12-01, "pinned on the taskbar"): "Rona Studio - Editor" and
                                                        "Rona Studio - Niche" in the Start menu (the member's own Start Menu\\Programs)
                                                        - Windows lets no program pin itself to the taskbar: the member right-clicks
                                                        one there -> More -> Pin to taskbar (a click on it starts the studio too).
                                                        remove: both entries go again (only the tool's own, by their own names)
  python -m app.shortcut status                         which icons and Start menu entries are there
  python -m app.shortcut run editor|studio|niche|reaper what the icon runs: start the studio if needed, then open the window

The icon - Windows: "Rona Studio - Editor.lnk" on the member's Desktop (the shell's own Desktop folder, so one moved into OneDrive
is found), made with Windows' own shortcut object; it runs  cmd /c ""<this copy's python>" -m app.shortcut run editor || pause"
in this folder, with the Editor's icon (app/static/px/editor.ico). macOS: "Rona Studio - Editor.command" (a small shell file that
does the same). A window opens for a moment, says what it does and closes by itself; when something is wrong (the licence ended,
the studio did not start) it STAYS open with the reason - `|| pause` is outside Python on purpose: a stop by the licence check
is shown too. Linux: no icon (add says so; python -m app.editor open does the same). A Start menu entry is the same .lnk, in the
Start menu's own folder. macOS has no Start menu, and an open app window's Dock icon is Chrome's / Edge's own (Keep in Dock keeps
the browser): the .command icon (editor, niche, reaper) dragged into the Dock, next to the Trash, stays there - a click runs it, the studio starts too.
A click on an icon / entry always opens a window (app.editor open_window new=True): the member wants one in front - an Editor
window that is open already may sit behind other windows, and nothing can bring it forward.
The icon holds this copy's own paths: a member who moves the folder runs `add` (`menu`) again.
What was made is remembered in projects/.shortcuts.json (git-ignored): `made()` is the suggestions' "they have it already".
Exit codes - add / remove / menu: 0 done, 2 not possible here (the reason is printed); run: app.editor open_window's own (0 = open)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.environ.get("RONA_SHORTCUT_PROJECTS") or os.path.join(ROOT, "projects")     # (the env vars: a selftest's own folders)
STATE = os.path.join(PROJ, ".shortcuts.json")
KINDS = {"editor": {"name": "Rona Studio - Editor", "ico": "editor.ico", "what": "the Editor window"},
         "studio": {"name": "Rona Studio - Studio", "ico": "reaper.ico", "what": "the full studio in a window of its own"},
         "niche": {"name": "Rona Studio - Niche", "ico": "reaper.ico", "what": "the Niche window"},
         "reaper": {"name": "Rona Studio - Channel Reaper", "ico": "reaper.ico", "what": "the Channel Reaper window"}}   # (2026-12-08: a desktop icon only - not in MENU)
MENU = ("editor", "niche")                                 # the Start menu entries: the two app windows (pinned to the taskbar from there)
EXT = ".lnk" if os.name == "nt" else ".command"
WHY = {"kind": "editor, studio, niche or reaper",
       "os": "desktop icons are made on Windows and macOS - on this system run: python -m app.editor open",
       "no_desktop": "no Desktop folder was found for this user",
       "menu_os": "Start menu entries are made on Windows only (macOS: python -m app.shortcut add, then add niche / add reaper - the member drags "
                  "each icon from the desktop into the Dock, next to the Trash)",
       "no_menu": "no Start menu folder was found for this user",
       "failed": "the icon could not be made (the system refused it)"}
_PS = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:RONA_SC_LNK);$s.TargetPath=$env:RONA_SC_TARGET;"
       "$s.Arguments=$env:RONA_SC_ARGS;$s.WorkingDirectory=$env:RONA_SC_DIR;$s.Description=$env:RONA_SC_DESC;"
       "if($env:RONA_SC_ICON){$s.IconLocation=$env:RONA_SC_ICON};$s.WindowStyle=1;$s.Save()")


class Err(Exception):
    def __init__(self, code):
        super().__init__(WHY.get(code, code))
        self.code = code


def can():
    """does this system get a desktop icon?"""
    return os.name == "nt" or sys.platform == "darwin"


_DESKTOP_ID = (0xB4BFCC3A, 0xDB2C, 0x424C, (0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41))     # FOLDERID_Desktop
_PROGRAMS_ID = (0xA77F5D77, 0x2E2B, 0x44C3, (0xA6, 0xA2, 0xAB, 0xA6, 0x01, 0x05, 0x4A, 0x51))    # FOLDERID_Programs (Start Menu\Programs)


def _win_desktop(folder=_DESKTOP_ID):
    """Windows: the shell's own folder for this user - the Desktop (FOLDERID_Desktop - a Desktop moved into OneDrive too), or the
    Start menu's Programs (FOLDERID_Programs) | "" """
    try:
        import ctypes
        from ctypes import wintypes

        class _Guid(ctypes.Structure):
            _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        fid = _Guid(folder[0], folder[1], folder[2], (ctypes.c_ubyte * 8)(*folder[3]))
        out = ctypes.c_wchar_p()
        fn = ctypes.windll.shell32.SHGetKnownFolderPath
        fn.argtypes = [ctypes.POINTER(_Guid), wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
        fn.restype = ctypes.c_long
        if fn(ctypes.byref(fid), 0, None, ctypes.byref(out)) != 0:
            return ""
        try:
            return out.value or ""
        finally:
            free = ctypes.windll.ole32.CoTaskMemFree
            free.argtypes, free.restype = [ctypes.c_void_p], None
            free(ctypes.cast(out, ctypes.c_void_p))
    except (ImportError, AttributeError, OSError, ValueError):
        return ""


def desktop():
    """this member's Desktop folder ("" = none found)"""
    own = os.environ.get("RONA_DESKTOP")                    # (a selftest's own folder)
    if own:
        return own if os.path.isdir(own) else ""
    home = os.path.expanduser("~")
    for p in ([_win_desktop()] if os.name == "nt" else []) + [os.path.join(home, "Desktop"), os.path.join(home, "OneDrive", "Desktop")]:
        if p and os.path.isdir(p):
            return p
    return ""


def start_menu():
    """Windows: this member's own Start menu folder (Start Menu\\Programs - what the Start menu lists, pinned to the taskbar from
    there) | "" (none found, or not Windows)"""
    own = os.environ.get("RONA_STARTMENU")                  # (a selftest's own folder)
    if own:
        return own if os.path.isdir(own) else ""
    if os.name != "nt":
        return ""
    appdata = os.environ.get("APPDATA") or ""
    for p in (_win_desktop(_PROGRAMS_ID), os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs") if appdata else ""):
        if p and os.path.isdir(p):
            return p
    return ""


def path_of(kind, where="desktop"):
    """where this icon (where="desktop") / this Start menu entry (where="menu") sits, or would sit | "" """
    d = start_menu() if where == "menu" else desktop()
    return os.path.join(d, KINDS[kind]["name"] + EXT) if d and kind in KINDS else ""


def _key(kind, where):
    return kind if where != "menu" else "menu:" + kind     # (projects/.shortcuts.json: a desktop icon under its kind, as before)


def _state():
    try:
        with open(STATE, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(st):
    os.makedirs(PROJ, exist_ok=True)
    tmp = f"{STATE}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def _ours(kind, p):
    """only a file this tool makes is ever touched: its own name, its own extension"""
    return bool(p) and os.path.basename(p) == KINDS[kind]["name"] + EXT and os.path.isfile(p)


def on(kind="editor", where="desktop"):
    """is this icon on the desktop (this entry in the Start menu: where="menu") now?"""
    if kind not in KINDS:
        return False
    rec = _state().get(_key(kind, where))
    return any(_ours(kind, p) for p in {path_of(kind, where), rec.get("path") if isinstance(rec, dict) else ""})


def made(kind="editor"):
    """was it ever made here (also when they took it off again: never suggested twice)?"""
    return kind in _state() or on(kind)


def _python():
    from app import open as AO                             # noqa: N811 - (this copy's own Python: the .venv's)
    return AO.python_exe()


def _win_make(path, kind):
    sysroot = os.environ.get("SystemRoot") or r"C:\Windows"
    ico = os.path.join(ROOT, "app", "static", "px", KINDS[kind]["ico"])
    ps = os.path.join(sysroot, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    env = dict(os.environ, RONA_SC_LNK=path, RONA_SC_TARGET=os.path.join(sysroot, "System32", "cmd.exe"),
               RONA_SC_ARGS=f'/c ""{_python()}" -m app.shortcut run {kind} || pause"', RONA_SC_DIR=ROOT,
               RONA_SC_DESC=f"{KINDS[kind]['name']}: starts the studio and opens {KINDS[kind]['what']}",
               RONA_SC_ICON=ico if os.path.isfile(ico) else "")
    try:
        subprocess.run([ps if os.path.isfile(ps) else "powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-Command", _PS], env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=90,
                       creationflags=0x08000000)           # CREATE_NO_WINDOW
    except (OSError, subprocess.SubprocessError):
        pass                                               # (add() looks at the file: missing = "failed")


def _mac_make(path, kind):
    import shlex
    body = ("#!/bin/bash\n"
            f"# {KINDS[kind]['name']} - made by: python -m app.shortcut add {kind}   (take it off: python -m app.shortcut remove {kind})\n"
            f"cd {shlex.quote(ROOT)} || exit 1\n"
            f"{shlex.quote(_python())} -m app.shortcut run {kind} || {{ echo; read -n 1 -s -r -p 'Press any key to close this window'; echo; }}\n")
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
        os.chmod(path, 0o755)
    except OSError:
        pass


def add(kind="editor", make=None, where="desktop"):
    """put this icon on the desktop (where="menu": this entry in the Start menu - Windows only) -> its path. Err: kind / os /
    no_desktop / menu_os / no_menu / failed. Making it again replaces it (the same name)"""
    if kind not in KINDS:
        raise Err("kind")
    menu_ = where == "menu"
    if not can() or (menu_ and os.name != "nt" and not os.environ.get("RONA_STARTMENU")):
        raise Err("menu_os" if menu_ else "os")
    p = path_of(kind, where)
    if not p:
        raise Err("no_menu" if menu_ else "no_desktop")
    (make or (_win_make if os.name == "nt" else _mac_make))(p, kind)
    if not os.path.isfile(p):
        raise Err("failed")
    st = _state()
    st[_key(kind, where)] = {"path": p, "at": int(time.time())}
    _save(st)
    return p


def remove(kind="editor", where="desktop"):
    """take this icon off the desktop (this entry out of the Start menu: where="menu") -> how many files went (0 = it was not
    there). Only the tool's own icon / entry, by its own name"""
    if kind not in KINDS:
        raise Err("kind")
    key = _key(kind, where)
    st = _state()
    rec = st.get(key) if isinstance(st.get(key), dict) else {}
    n = 0
    for p in {path_of(kind, where), rec.get("path") or ""}:
        if _ours(kind, p):
            try:
                os.remove(p)
                n += 1
            except OSError:
                raise Err("failed") from None
    if key in st or n:
        st[key] = {"removed": int(time.time())}
        _save(st)
    return n


def menu(put=True, make=None):
    """`menu` / `menu remove`: the Start menu entries of the two app windows (MENU: the Editor, the Niche window) in or out -> their
    paths (put) / how many files went (remove). Err as add / remove"""
    if put:
        return [add(k, make=make, where="menu") for k in MENU]
    return sum(remove(k, where="menu") for k in MENU)


def run(kind, say=print, E=None, AO=None, sleep=time.sleep, N=None):
    """what the icon runs -> the exit code (0 = the window is open). On anything else the window that ran it stays open with the
    reason (the icon's own `|| pause`). A studio that is still starting gets one more try by itself."""
    say(f"{KINDS[kind]['name']}: starting - this window closes by itself ...")
    if E is None:
        from app import editor as E                        # noqa: N811
    if AO is None:
        from app import open as AO                         # noqa: N811
    if kind in ("niche", "reaper") and N is None:
        if kind == "niche":
            from app import nicheapp as N                  # noqa: N811
        else:
            from app import reaperapp as N                 # noqa: N811 - (the Channel Reaper window: the same open_window shape)
    go = ((lambda: E.open_window(None, say=say, new=True)) if kind == "editor" else (lambda: N.open_window(None, say=say)) if kind in ("niche", "reaper")
          else (lambda: E.open_studio(say=say)))          # (editor: new=True - a click wants a window in front, the open one may sit behind)
    code = go()
    if code == 4 and not AO.running():                     # (it waits for the GPU install, or is slow to start: it serves by itself)
        say("... waiting one more minute for the studio")
        for _ in range(12):
            sleep(5)
            if AO.running():
                break
        code = go()
    if code:
        say("")
        say(f"It did not open. In the Claude chat, say: open the {'niche window' if kind == 'niche' else 'channel reaper window' if kind == 'reaper' else 'editor'} - Claude starts "
            "it and tells you what was wrong.")
    return code


def status_text():
    out = []
    for k, v in KINDS.items():
        p = path_of(k)
        out.append(f"{v['name']}: " + (f"on the desktop ({p})" if on(k) else "not on the desktop" + ("" if can() else " (no icon on this system)")))
    if os.name == "nt" or os.environ.get("RONA_STARTMENU"):
        for k in MENU:
            p = path_of(k, "menu")
            out.append(f"{KINDS[k]['name']}: " + (f"in the Start menu ({p}) - right-click it there -> More -> Pin to taskbar" if on(k, "menu")
                                                 else "not in the Start menu (python -m app.shortcut menu puts it there)"))
    return out


def main(a):
    cmd = a[0] if a else ""
    kind = a[1] if len(a) > 1 else "editor"
    if cmd == "status":
        print("\n".join(status_text()))
        return 0
    if cmd == "menu":
        put = kind != "remove"
        if len(a) > 1 and kind not in ("remove", "add"):
            sys.exit(__doc__)
        try:
            if put:
                for p in menu(True):
                    print(f"In the Start menu: {p}")
                print("Pin them to the taskbar: open the Start menu, right-click Rona Studio - Editor (then Rona Studio - Niche) -> More "
                      "-> Pin to taskbar (or type Rona Studio in Start and choose Pin to taskbar). A click on one starts the studio when "
                      "it is not running, then opens that window. Take them out again: python -m app.shortcut menu remove")
            else:
                n = menu(False)
                print("Rona Studio - Editor / Niche: " + ("taken out of the Start menu" if n else "they were not in the Start menu"))
        except Err as e:
            print(f"The Start menu entries: not possible here - {e}")
            return 2
        return 0
    if cmd not in ("add", "remove", "run") or kind not in KINDS or (cmd == "run" and len(a) < 2):
        sys.exit(__doc__)
    if cmd == "run":
        return run(kind)
    try:
        if cmd == "add":
            p = add(kind)
            print(f"{KINDS[kind]['name']} is on the desktop: {p}")
            print(f"A double click starts the studio when it is not running and opens {KINDS[kind]['what']}. "
                  f"Take it off: python -m app.shortcut remove {kind}")
        else:
            n = remove(kind)
            print(f"{KINDS[kind]['name']}: " + ("taken off the desktop" if n else "it was not on the desktop"))
    except Err as e:
        print(f"{KINDS.get(kind, {}).get('name', kind)}: not possible here - {e}")
        return 2
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                          # a path with an accent prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
