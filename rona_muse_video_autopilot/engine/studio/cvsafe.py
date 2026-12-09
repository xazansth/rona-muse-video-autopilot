# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""OpenCV with a tool folder whose path has non-English letters (Windows): one place for every OpenCV call that takes a file path.

Bug, 2026-11-12: a member keeps the tool under OneDrive\\<Arabic name for Documents>. The footage step crashed at shot 3 with
OpenCV's '!empty()': cv2.CascadeClassifier(<the venv's face model>) loaded EMPTY (no exception) and detectMultiScale raised. On
Windows OpenCV's own file code opens the name it gets (UTF-8) with the ANSI code page, so ANY letter outside plain ASCII (Arabic,
Cyrillic, Chinese, the é of Café) is a wrong name to it - and the venv's face models live inside the tool folder.
Measured with opencv-python-headless 4.10.0.84 (the requirements.txt pin), Windows 11, a folder named "مستندات Café"
(tools/nonascii_paths_selftest.py runs it all again):
  CascadeClassifier(p), .load(p)             empty / False, no exception; detectMultiScale -> cv2.error '!empty()'   -> cascade()
  imread(p)                                  None, exactly as for a missing file                                     -> imread()
  imwrite(p, img)                            False, nothing written                                                  -> imwrite()
  FaceDetectorYN.create(p), dnn.readNetFromTFLite(p)   cv2.error "Can't read ONNX file" / "can't open"            -> model_path()
  VideoCapture(p), VideoWriter(p)            WORK: the FFmpeg backend (the default, first) opens the UTF-8 name itself; only the
                                             MSMF backend fails and nothing here asks for it -> no helper, those calls stay as-is
macOS / Linux give OpenCV the UTF-8 bytes their file systems use, so there - and on Windows for a path of plain ASCII letters -
every helper below IS the plain OpenCV call: behaviour where nothing was broken stays byte-identical (cascade's classifier comes in
a thin Cascade that only switches OpenCL off in the calling thread before it detects - the same boxes).

  cascade(path, warn=True)       a loaded cv2.CascadeClassifier (a NEW one per call: detectMultiScale is not thread-safe, callers
                                 keep one per thread), or None + ONE plain warning per process when it stays empty: the face check
                                 then skips, it never crashes. It comes in a Cascade: its detectMultiScale runs cpu_only() first
  cpu_only()                     OpenCV's OpenCL off for the calling thread, before a detector on a worker thread (2026-11-21:
                                 OpenCL first started on a worker thread left the process unable to exit on Windows)
  imread(path[, flags])          = cv2.imread: the image, or None for a missing / unreadable file
  imwrite(path, img[, params])   = cv2.imwrite: True, or False when nothing could be written (an unknown extension raises cv2.error,
                                 as cv2.imwrite does)
  model_path(path)               a path OpenCV can open for that file: path itself, else its copy in ascii_dir() (made once, named
                                 after its content); path again when no copy can be made (the caller's own fallback runs, as before)
  ascii_dir()                    where those copies live: ~/.rona_cv2, %LOCALAPPDATA%\\rona_cv2 when the home path itself has such
                                 letters, then the short (8.3) name of the temp folder - the account's own folders only; None
                                 if none works
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib
import os
import shutil
import sys
import tempfile
import threading

HOME_DIR = ".rona_cv2"
SUB = "rona_cv2"
OPENCV_PIN = "opencv-python-headless==4.10.0.84"     # requirements.txt
PIP_FIX = ((".venv\\Scripts\\python.exe" if os.name == "nt" else ".venv/bin/python")
           + f" -m pip install --no-deps --force-reinstall {OPENCV_PIN}")   # a damaged face model (this warning's and preflight's fix)
# (--no-deps: --force-reinstall alone reinstalls numpy too, at the newest opencv allows - past requirements.txt's numpy<2.3)
_LOCK = threading.RLock()
_DIR = []                    # [the ascii_dir() found] (or [None]): looked for once per process
_COPY = {}                   # (abs path, size, mtime) -> its ASCII copy (None = none could be made): one copy per file per process
_BAD = set()                 # model paths whose classifier stayed empty: never tried again (OpenCV prints its own error each try)
_WARNED = []                 # the one warning has been printed


def odd(path):
    """True when OpenCV cannot open this path by itself: Windows and a letter outside plain ASCII"""
    p = os.fspath(path)
    return os.name == "nt" and not p.isascii()


def _say(msg):
    """print that never raises: a path with Arabic letters on a cp1252 console / log pipe would be a UnicodeEncodeError"""
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "replace").decode("ascii"), flush=True)


def _short(path):
    """the 8.3 short form of an existing folder (C:\\Users\\D9~1\\AppData\\Local\\Temp): plain ASCII wherever Windows keeps 8.3
    names (the system drive's default); None when it cannot be asked"""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
        return buf.value if 0 < n < 1024 else None
    except Exception:                                   # noqa: BLE001 - not Windows / no ctypes: no short name
        return None


def ascii_dir():
    """the folder for the ASCII copies (see the module text), None when no plain-ASCII folder can be written"""
    with _LOCK:
        if _DIR:
            return _DIR[0]
        cands = [os.path.join(os.path.expanduser("~"), HOME_DIR)]
        if os.environ.get("LOCALAPPDATA"):
            cands.append(os.path.join(os.environ["LOCALAPPDATA"], SUB))
        if os.name == "nt":
            t = _short(tempfile.gettempdir())
            if t:
                cands.append(os.path.join(t, SUB))
            # (never C:\Users\Public: every account may write there, and _copy reuses a copy found by its name + size - another
            # user could plant a same-size model OpenCV then parses. No own plain folder: None, the one warning, checks skipped)
        else:
            cands.append(os.path.join(tempfile.gettempdir(), SUB))
        got = None
        for d in cands:
            if not d.isascii():
                continue
            try:
                os.makedirs(d, exist_ok=True)
                probe = os.path.join(d, f".probe_{os.getpid()}")
                open(probe, "wb").close()
                os.remove(probe)
                got = d
                break
            except OSError:
                continue
        _DIR.append(got)
        return got


def _copy(path, size):
    """path -> its copy in ascii_dir() (named after its content: the same model from two tool folders shares one copy; written to a
    .part first, then swapped in, so a second process never opens half a file), None when it cannot be made"""
    d = ascii_dir()
    if d is None:
        return None
    try:
        with open(path, "rb") as f:
            h = hashlib.sha1(f.read()).hexdigest()[:12]
        stem, ext = os.path.splitext(os.path.basename(path))
        dst = os.path.join(d, f"{stem if stem.isascii() else 'model'}_{h}{ext if ext.isascii() else ''}")
        if os.path.isfile(dst) and os.path.getsize(dst) == size:
            return dst
        tmp = f"{dst}.{os.getpid()}.{threading.get_ident()}.part"
        shutil.copyfile(path, tmp)
        try:
            os.replace(tmp, dst)
        except OSError:                                 # another process swapped in the same copy a moment ago (and has it open)
            try:
                os.remove(tmp)
            except OSError:
                pass
            if not (os.path.isfile(dst) and os.path.getsize(dst) == size):
                raise
        return dst
    except OSError:
        return None


def model_path(path):
    """a path OpenCV can open for this file (the module text): the path itself, else its ASCII copy, else the path (unchanged)"""
    path = os.fspath(path)
    if not odd(path):
        return path
    try:
        st = os.stat(path)
    except OSError:
        return path                                     # missing: OpenCV reports it exactly as before
    key = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    with _LOCK:
        if key not in _COPY:
            _COPY[key] = _copy(path, st.st_size)
        return _COPY[key] or path


def _warn(path):
    with _LOCK:
        if _WARNED:
            return
        _WARNED.append(path)
    if odd(path):
        _say(f"[opencv] the face finder could not load - OpenCV cannot open files in a folder whose path has non-English letters "
             f"({os.path.dirname(path)}) and no copy could be made in a plain folder - so the face checks are skipped. Fix: move "
             f"the tool to a folder with English letters only, outside OneDrive (for example C:\\Rona)")
    else:
        _say(f"[opencv] the face finder could not load ({os.path.basename(path)} is missing or damaged) - the face checks are "
             f"skipped. Fix: {PIP_FIX}")


def cpu_only():
    """OpenCV's OpenCL off for the CALLING thread (OpenCV keeps that switch per thread) - call it before a detector is made on a
    worker thread. 2026-11-21 (the builder PC's whole-suite run): a face / people detector (CascadeClassifier / HOGDescriptor
    .detectMultiScale) whose FIRST OpenCL use happened on a worker thread left the process unable to exit on Windows (the GPU
    driver's OpenCL runtime, started on a thread that had ended): `python -m studio.thumbnail make` printed its thumbnails and
    never returned; the thumbmaker / rushes_place / livewatch selftests sat at their time limits. The studio hands these detectors
    numpy arrays, which OpenCV runs on the processor anyway (its OpenCL path takes a UMat only): the switch changes no result -
    it only keeps OpenCL from starting there. 2026-11-22 (review): MADE, not only run - HOGDescriptor's setSVMDetector already
    starts OpenCL (its copy of the detector is a UMat)."""
    try:
        import cv2
        cv2.ocl.setUseOpenCL(False)
    except Exception:                                   # noqa: BLE001 - an OpenCV without OpenCL: nothing to switch off
        pass


class Cascade:
    """a loaded cv2.CascadeClassifier (.c) whose detectMultiScale / 2 / 3 run cpu_only() in the calling thread first: any thread
    may use it, a cached one too (studio.rushes keeps one for its pre-scan threads). Everything else is the classifier's own."""
    __slots__ = ("c",)

    def __init__(self, c):
        self.c = c

    def detectMultiScale(self, *a, **k):
        cpu_only()
        return self.c.detectMultiScale(*a, **k)

    def detectMultiScale2(self, *a, **k):
        cpu_only()
        return self.c.detectMultiScale2(*a, **k)

    def detectMultiScale3(self, *a, **k):
        cpu_only()
        return self.c.detectMultiScale3(*a, **k)

    def __getattr__(self, name):
        if name == "c":                                 # (a copy made without __init__: no endless lookup)
            raise AttributeError(name)
        return getattr(self.c, name)


def cascade(path, warn=True):
    """cv2.CascadeClassifier(path) that never hands back an EMPTY classifier (the module text): a new loaded one (in a Cascade:
    its detection never starts OpenCL on a worker thread), or None + one warning per process (warn=False: no warning -
    studio.preflight words its own)"""
    import cv2
    path = os.fspath(path)
    p = model_path(path)
    if p in _BAD:
        return None
    try:
        c = cv2.CascadeClassifier(p)
    except Exception:                                   # noqa: BLE001 - a damaged / cut-off file: OpenCV RAISES (SystemError
        c = None                                        # "returned a result with an exception set") instead of loading empty
    if c is not None and not c.empty():
        return Cascade(c)
    with _LOCK:
        _BAD.add(p)
    if warn:
        _warn(path)
    return None


def imread(path, *flags):
    """= cv2.imread(path[, flags]) (same flags, same result: None for a missing / unreadable file), also on a path OpenCV cannot
    open itself: the bytes read by Python, decoded by cv2.imdecode (the same decoder, the same EXIF turn - checked)"""
    import cv2
    if not odd(path):
        return cv2.imread(path, *flags)
    import numpy as np
    try:
        buf = np.fromfile(os.fspath(path), np.uint8)
    except (OSError, ValueError):                       # missing / a folder / no access: cv2.imread's None
        return None
    if not buf.size:                                    # (imdecode asserts on an empty buffer; imread gives None)
        return None
    try:
        return cv2.imdecode(buf, flags[0] if flags else cv2.IMREAD_COLOR)
    except cv2.error:
        return None


def imwrite(path, img, *params):
    """= cv2.imwrite(path, img[, params]) (True / False), also on a path OpenCV cannot open itself: cv2.imencode by the path's
    extension (the same encoder and params), the bytes written by numpy"""
    import cv2
    if not odd(path):
        return cv2.imwrite(path, img, *params)
    ok, buf = cv2.imencode(os.path.splitext(os.fspath(path))[1], img, *params)
    if not ok:
        return False
    try:
        buf.tofile(os.fspath(path))
    except OSError:                                     # a missing folder / no access: cv2.imwrite's False
        return False
    return True


if __name__ == "__main__":                              # python -m studio.cvsafe: what this PC does (the preflight check, by hand)
    import cv2
    xml = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    print("face model:", xml.encode("ascii", "replace").decode("ascii"))
    print("OpenCV opens it by itself:", not cv2.CascadeClassifier(xml).empty())
    print("through studio.cvsafe:", cascade(xml) is not None)
    if odd(xml):
        print("its plain-letter copies:", ascii_dir())
    sys.exit(0)
