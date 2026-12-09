# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Renders work offline: the pages' GSAP comes from this PC, not from the CDN.

Every render page (hf_build, motion, textfx, clipper, stickman, threed ...) loads
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js">
- an outside request on every render, and no render at all without the internet. The same file (GSAP 3.14.2, GreenSock's
"standard no-charge" licence: https://gsap.com/standard-license) is kept in library/vendor/gsap-<version>/gsap.min.js.
Right before a render starts, localize(<page dir>) copies it beside the page and points the page's script tag at that copy
(the page generators stay unchanged: a page opened by hand still loads the CDN). A version this PC does not have keeps its
CDN link - a render never breaks because of this. RONA_OFFLINE_GSAP=0 (.env / environment): off.

  python -m studio.vendor check <page dir>    which GSAP links a page has and whether this PC has each one
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(ROOT, "library", "vendor")
_CDN = re.compile(r"https://cdn\.jsdelivr\.net/npm/gsap@(\d+\.\d+\.\d+)/dist/([A-Za-z0-9_.-]+\.js)")


def _off():
    try:
        from studio import netproxy
        return netproxy._get("RONA_OFFLINE_GSAP") == "0"
    except Exception:
        return os.environ.get("RONA_OFFLINE_GSAP", "").strip() == "0"


def local_file(version, name="gsap.min.js"):
    """this PC's copy of gsap@<version>/dist/<name>, or None"""
    p = os.path.join(VENDOR, f"gsap-{version}", name)
    return p if os.path.isfile(p) else None


def _local_name(version, name):
    return f"gsap-{version}-{name}"                   # beside the page: two versions never overwrite each other


def localize(page_dir, pattern="*.html"):
    """every page in page_dir (not its sub folders) -> its GSAP CDN links point at a copy beside it. -> how many links changed.
    Never raises: a page it cannot read or write keeps its CDN link."""
    if _off() or not page_dir or not os.path.isdir(page_dir):
        return 0
    n = 0
    for page in glob.glob(os.path.join(glob.escape(page_dir), pattern)):
        try:
            html = open(page, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        if "cdn.jsdelivr.net/npm/gsap@" not in html:
            continue
        hits = {}

        def swap(m):
            src = local_file(m.group(1), m.group(2))
            if not src:
                return m.group(0)                      # not on this PC: the CDN stays
            dst = os.path.join(page_dir, _local_name(m.group(1), m.group(2)))
            try:
                if not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(src):
                    shutil.copyfile(src, dst)
            except OSError:
                return m.group(0)
            hits[m.group(0)] = 1
            return _local_name(m.group(1), m.group(2))
        new = _CDN.sub(swap, html)
        if new != html:
            try:
                tmp = page + ".gsap.tmp"
                open(tmp, "w", encoding="utf-8").write(new)
                os.replace(tmp, page)
                n += len(hits)
            except OSError:
                pass
    return n


def check(page_dir):
    out = []
    for page in sorted(glob.glob(os.path.join(glob.escape(page_dir), "*.html"))):
        html = open(page, encoding="utf-8", errors="replace").read()
        for m in _CDN.finditer(html):
            out.append(f"{os.path.basename(page)}: CDN gsap {m.group(1)}/{m.group(2)} - "
                       + ("this PC has it" if local_file(m.group(1), m.group(2)) else "NOT on this PC (stays on the CDN)"))
        for m in re.finditer(r'src="(gsap-\d+\.\d+\.\d+-[^"]+)"', html):
            out.append(f"{os.path.basename(page)}: local {m.group(1)} - "
                       + ("present" if os.path.isfile(os.path.join(page_dir, m.group(1))) else "MISSING"))
    return out or ["no GSAP links"]


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        print("\n".join(check(sys.argv[2])))
    else:
        sys.exit(__doc__)
