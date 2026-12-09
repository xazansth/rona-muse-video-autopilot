# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""A project's files served to the page WITHOUT holding them (2026-12-01 - the owner's timed Autopilot test stopped at shot 16 of 267).

flask.send_file opens the file with Python's open(): on Windows that handle refuses every rename and delete of the file (no
FILE_SHARE_DELETE) for as long as its answer is being sent - and a paused <video> keeps its answer, so the handle, open for long.
The Editor window ("watch it fill in shot by shot") played a clip the footage step was still checking (media/shot_17.mp4); the
step's os.replace(dest, alt) to keep it as the closest clip failed with WinError 32 and the whole footage step stopped.

  open_shared(path)                the file for reading (a binary file object). Windows: CreateFileW with FILE_SHARE_READ |
                                   FILE_SHARE_WRITE | FILE_SHARE_DELETE - another program may rename or delete the file while it
                                   is open (the answer reads on from its open handle: the bytes it began with). macOS / Linux:
                                   open(path, "rb") - a rename there never waits for a reader
  send_file(path, ...)             = flask.send_file, the same answer: mimetype, Content-Disposition (inline + its file name),
                                   Range -> 206, If-None-Match / If-Modified-Since -> 304 (conditional), the ETag and Last-Modified
                                   werkzeug makes for a PATH ("<mtime>-<size>-<adler32 of the path>": a cached file and a ?v= link
                                   stay valid across this change), max_age - only the file is opened shared. A file that is not
                                   there (gone between the look and the open) -> 404
  send_from_directory(dir, p, ...) = flask.send_from_directory: the same safe_join (a path outside dir -> 404), a missing file -> 404
On macOS / Linux, and with USE_X_SENDFILE: flask's own functions, unchanged (a path, as before).
Every route that serves a project's files uses these (app/editor_api.py's _file, /media in app/server.py, Autopilot's video,
the live clips, the live hunt's pictures, the Animation Builder's clips) - and studio/premiere.py's export zip opens its files with
open_shared. Static pages, fonts, add-ons and the library's own pictures keep flask's functions.
Check: python tools/media_lock_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, zlib

import flask
from werkzeug.exceptions import NotFound
from werkzeug.security import safe_join

SHARED = os.name == "nt"                                 # (where a reader's handle can block a rename: Windows only)
GENERIC_READ = 0x80000000
SHARE_ALL = 0x1 | 0x2 | 0x4                              # FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE
OPEN_EXISTING = 3
FILE_ATTRIBUTE_NORMAL = 0x80
_K32 = []


def _kernel32():
    if not _K32:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                  wintypes.DWORD, wintypes.HANDLE]
        k.CreateFileW.restype = wintypes.HANDLE
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.CloseHandle.restype = wintypes.BOOL
        _K32.append(k)
    return _K32[0]


def open_shared(path):
    """path opened for reading -> a binary file object (seek / read / close as open(path, "rb") gives). Windows: shared for read,
    write AND delete - a rename or a delete of the file by another program goes through while it is open (its handle is not
    inherited by child processes: no security attributes). OSError as open() raises it (FileNotFoundError for a missing file)"""
    if not SHARED:
        return open(path, "rb")
    import ctypes, msvcrt
    p = os.fspath(path)
    k = _kernel32()
    h = k.CreateFileW(p, GENERIC_READ, SHARE_ALL, None, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, None)
    if h is None or h == ctypes.c_void_p(-1).value:      # (INVALID_HANDLE_VALUE)
        err = ctypes.get_last_error()
        raise OSError(None, ctypes.FormatError(err).strip(), p, err)   # (winerror -> errno: FileNotFoundError, PermissionError ...)
    try:
        fd = msvcrt.open_osfhandle(h, os.O_RDONLY)       # (binary: no O_TEXT)
    except BaseException:
        k.CloseHandle(h)
        raise
    try:
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _here():
    """this answer opens the file shared (Windows, no X-Sendfile: with X-Sendfile the web server reads the path itself)"""
    return SHARED and not flask.current_app.config.get("USE_X_SENDFILE")


def send_file(path, mimetype=None, as_attachment=False, download_name=None, conditional=True, etag=True, last_modified=None,
              max_age=None):
    """flask.send_file(path, ...) - the file opened shared (open_shared) on Windows; a file that is not there -> 404"""
    kw = dict(mimetype=mimetype, as_attachment=as_attachment, download_name=download_name, conditional=conditional, etag=etag,
              last_modified=last_modified, max_age=max_age)
    if not _here():
        return flask.send_file(path, **kw)
    return _send(os.path.join(flask.current_app.root_path, os.fspath(path)), **kw)   # (flask's own join: _root_path)


def send_from_directory(directory, path, **kw):
    """flask.send_from_directory(directory, path, ...) - the same safe_join and 404s, the file opened shared on Windows"""
    if not _here():
        return flask.send_from_directory(directory, path, **kw)
    p = safe_join(os.fspath(directory), os.fspath(path))
    if p is None:
        raise NotFound()
    p = os.path.join(flask.current_app.root_path, p)
    if not os.path.isfile(p):
        raise NotFound()
    return _send(p, **kw)


def _send(p, mimetype=None, as_attachment=False, download_name=None, conditional=True, etag=True, last_modified=None,
          max_age=None):
    """werkzeug.utils.send_file's answer for the path p, made from the file it opened shared: Content-Length, Last-Modified and
    the ETag from os.fstat of THAT open file (the bytes sent and the validators always belong together - a file replaced between
    a stat and the open cannot mix them), then make_conditional with its size (Range -> 206 / 416, the validators -> 304)"""
    try:
        fh = open_shared(p)
    except OSError:
        raise NotFound() from None                       # (gone since the look: the 404 a missing file gets)
    try:
        st = os.fstat(fh.fileno())
        if etag is True:                                 # (werkzeug's own ETag for a path)
            etag = f"{st.st_mtime}-{st.st_size}-{zlib.adler32(p.encode()) & 0xFFFFFFFF}"
        rv = flask.send_file(fh, mimetype=mimetype, as_attachment=as_attachment,
                             download_name=os.path.basename(p) if download_name is None else download_name,
                             conditional=False, etag=etag, last_modified=st.st_mtime if last_modified is None else last_modified,
                             max_age=max_age)
        rv.content_length = st.st_size
        if conditional:                                  # (RequestedRangeNotSatisfiable goes up as werkzeug's does: a 416)
            rv = rv.make_conditional(flask.request.environ, accept_ranges=True, complete_length=st.st_size)
            if rv.status_code == 304:
                rv.headers.pop("x-sendfile", None)
        return rv
    except BaseException:
        fh.close()                                       # (no answer goes out: the handle never stays open)
        raise
