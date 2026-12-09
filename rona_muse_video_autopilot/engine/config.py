import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.abspath(__file__)))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.abspath(__file__)))  # licence: also when run by path
import os
import subprocess
import sys
from dotenv import load_dotenv

try:  # use the OS certificate store (fixes SSL errors behind proxies/antivirus)
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

load_dotenv()

# API Keys - Gemini: every key of .env (GEMINI_API_KEY, GEMINI_API_KEY_2 ... _9, studio.gemkeys) - the first one that does not
# rest on every model (its day used up / refused by Google), else the first one; the old main.py modules keep their own retries
try:
    from studio import gemkeys as _gemkeys
    GEMINI_API_KEY = _gemkeys.first_value() or os.getenv("GEMINI_API_KEY")   # (no key in the pool: whatever was set, as before)
except Exception:                     # noqa: BLE001 - (an old checkout without studio/gemkeys.py)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
EUROPEANA_API_KEY = os.getenv("EUROPEANA_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
SERPER_API_KEY = os.getenv("SERPER_API_KEY")
VIMEO_ACCESS_TOKEN = os.getenv("VIMEO_ACCESS_TOKEN")

# Validate keys early
if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
    print("Error: no Gemini key set in .env (GEMINI_API_KEY, or GEMINI_API_KEY_2 ... GEMINI_API_KEY_9)")
    sys.exit(1)
if not PEXELS_API_KEY or PEXELS_API_KEY == "your_pexels_api_key_here":
    print("Warning: PEXELS_API_KEY not set in .env — Pexels source will be skipped")
    PEXELS_API_KEY = None
if not EUROPEANA_API_KEY:
    print("Warning: EUROPEANA_API_KEY not set in .env — Europeana source will be skipped")
if not SERPER_API_KEY and not SERPAPI_KEY:
    print("Warning: No Google Images API key set — Google search will be skipped")

# Gemini model names (only 3.x: Google answers 404 "no longer available to new users" for gemini-2.5-* on keys made since
# Nov 2026 - a member's report, 2026-11-12; the transcription model is used only by the old main.py pipeline)
GEMINI_TRANSCRIPTION_MODEL = "gemini-3.5-flash"
GEMINI_QUERY_MODEL = "gemini-3.5-flash"

# Video output settings
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080
OUTPUT_FPS = 30

# Segment settings
MIN_SEGMENT_DURATION = 4   # seconds — merge shorter segments
MAX_SEGMENT_DURATION = 9   # seconds — split longer segments

# Query generation settings
QUERY_WORD_RANGE = (3, 6)  # min-max words for Pexels search queries

# Crossfade duration between clips (seconds)
CROSSFADE_DURATION = 0.5

# Transition pools for intelligent selection (VidRush 70/30 strategy)
HOOK_TRANSITIONS = ["zoomin", "fadeblack", "pixelize", "radial", "circlecrop", "dissolve"]
CORE_TRANSITIONS = ["fade", "slideleft", "slideright", "wipeleft", "wiperight", "smoothleft", "smoothright"]
OUTRO_TRANSITIONS = ["fadeblack", "fadewhite", "dissolve"]

# Mood-to-transition bias: maps visual_mood to preferred transition style
MOOD_TRANSITIONS = {
    "energetic": ["pixelize", "zoomin", "slideleft", "radial"],
    "calm": ["fade", "dissolve", "fadewhite"],
    "dramatic": ["fadeblack", "radial", "zoomin", "circlecrop"],
    "professional": ["fade", "wipeleft", "slideright", "dissolve"],
    "playful": ["pixelize", "circlecrop", "smoothleft", "smoothright"],
    "dark": ["fadeblack", "dissolve", "radial"],
    "warm": ["fade", "dissolve", "fadewhite", "smoothright"],
    "cold": ["fadeblack", "wipeleft", "slideleft"],
}

# Video encoder — None = auto-detect (the graphics card's encoder if available, else libx264)
VIDEO_ENCODER_OVERRIDE = None

# the clip cutter's choice (studio.enc): NVIDIA NVENC, AMD AMF or Intel Quick Sync, tested once per boot - member report
# 2026-11-11: a Radeon PC encoded everything on the processor
try:
    from studio import enc as _enc
except Exception:
    _enc = None


def _detect_encoder() -> str:
    """studio.enc's choice (the card's encoder that passed its test, else libx264); without it: try NVENC, fall back to libx264."""
    if VIDEO_ENCODER_OVERRIDE:
        return VIDEO_ENCODER_OVERRIDE
    if _enc is not None:
        return _enc.codec()
    try:
        subprocess.run(
            ["ffmpeg", "-f", "lavfi", "-i", "nullsrc=s=64x64:d=0.1",
             "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, check=True, timeout=10,
        )
        return "h264_nvenc"
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return "libx264"


VIDEO_ENCODER = _detect_encoder()

# Extra flags needed per encoder (appended to ffmpeg command)
ENCODER_FLAGS = {
    "h264_nvenc": ["-pix_fmt", "yuv420p"],
    "libx264": ["-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p"],
}
if _enc is not None:    # AMD / Intel: exactly the args their test ran (constant QP - no -b:v)
    ENCODER_FLAGS.update({_enc.AMF[1]: _enc.AMF[2:], _enc.QSV[1]: _enc.QSV[2:]})

# Footage sources — ordered by priority (first = highest priority)
# Available: "google", "wikimedia", "europeana", "ytcc", "archive", "vimeo", "pexels"
# ytcc = YouTube, Creative Commons licensed videos only (via yt-dlp, no key needed)
# vimeo = Vimeo Creative Commons (modern/industrial content, skipped for archival styles)
FOOTAGE_SOURCES = ["google", "wikimedia", "europeana", "ytcc", "archive", "vimeo", "pexels"]

# Parallel download settings
MAX_DOWNLOAD_WORKERS = 3

# Paths
TEMP_DIR = "temp"
OUTPUT_DIR = "output"
OUTPUT_FILENAME = "final_edited.mp4"
