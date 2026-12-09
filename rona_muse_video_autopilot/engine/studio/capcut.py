# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CapCut project export: a finished video -> a real CapCut desktop project on this computer (Windows / Mac), with every cut, clip, the
voice, the music bed and every sound effect on its own track, so the member can tweak the edit by hand in CapCut.

  python -m studio.capcut <slug | slug:clip id | projects/<slug>/out/<video>.mp4> ["Project name"] [--template "<CapCut project>"]
                          [--drafts <CapCut's projects folder>] [--again]
  python -m studio.capcut --check [--drafts ...]       CapCut found? running? which of the member's projects can be the format template
                                                      (and why the others cannot)

  -> CapCut -> Projects -> "<name>": a new folder in CapCut's projects folder, added to CapCut's project list (root_meta_info.json; a
     backup copy root_meta_info.json.bak_<time> is saved next to it first). The member's other CapCut projects are not touched.
  -> projects/<slug>/out/capcut/<name>/   the KIT the project reads its media from: media/ (the clips + the finished video), audio/ and
     audio/sfx/ (voice, music, every sound effect) - hard links of the project's own files, so it costs almost no disk - plus captions.srt,
     CREDITS.txt, READ_ME.txt, markers.txt and kit.json. The studio never moves it and free_space.py never deletes it while its CapCut
     project exists (only an unfinished kit, or one whose CapCut project was deleted). CapCut for Mac reads none of it: the project
     plays its own copy of those files, <project>/Resources/rona_kit/ (media_inside, below).

Based on the CapCut workflow Rona shared (make_capcut.py): CapCut's own project files are copied from one of the member's OWN CapCut
projects as the format template, so they match the member's CapCut version. That workflow was tested by its author with CapCut 9.6 on
Windows, whose draft_content.json is plain JSON; a CapCut version that encrypts it is refused (the template must read as JSON). Kept from
it: the projects folder per system (Windows %LOCALAPPDATA%\\CapCut\\User Data\\Projects\\com.lveditor.draft, Mac ~/Movies/CapCut/User
Data/Projects/com.lveditor.draft), never while CapCut runs (tasklist / pgrep), the newest project with a video AND an audio clip as the
template (or --template), times in microseconds, upper-case ids in the project and lower-case ones in the lists, the six side files
copied from the template, draft_cover.jpg, CapCut 9.x's per-timeline copy (Timelines/<id>/ + Timelines/project.json), draft_meta_info.json
with the media panel built from the template's own entry, the project list entry copied from the template's, compact UTF-8 JSON, and an
explicit name that is taken is refused, never overwritten.
Changed: the picture and the sound come from the same per-engine timeline as the Premiere export (studio/premiere.py build_model) - every
engine (long-form, shorts, facecam / Head Cast, podcast + stream clips, 3D, stickman, 3D documentaries), the clean shots with their
camera moves as Scale / Position keyframes, the graphics windows as pieces of the finished video, every sound layer at its measured level -
so nothing is re-mixed (no `sounddesign apply --stems` run) and no picture-only copy is made (every video clip has volume 0). Canvas,
frame rate and sizes come from the video (a short is 1080x1920). The template's LOOK is not copied: clip scale / position / rotation /
flip / crop are reset, only the side materials CapCut gives a freshly imported clip / sound are kept (speed, canvas, sound channels,
colour slot, voice separation, beats - each reset to its fresh-import values: a whitelist, FRESH_REFS) and the clip / sound materials
are put back to a fresh import's (no Remove background, Stabilize, Enhance, Retouch, Isolate voice, loudness / noise processing, grade,
transition, animation, effect, filter or mask of the template's). The projects folder is CapCut's own Draft location when the member
moved it (Settings -> Draft location = currentCustomDraftPath in User Data/Config/globalSetting), else CapCut's default. A template is
never taken from an older plain project while the member's NEWEST project is encrypted (their CapCut updated to an encrypting
version). Every check (CapCut folder, CapCut
running, template, name) runs before anything is built; CapCut running is checked again right before the write; the project folder is
built next to CapCut's projects and renamed into place, and taken out again if the project list cannot be updated.

CapCut for Mac (2026-10-26, a member's report: "make a project first" on CapCut 9.5 for Mac although he had one): CapCut for Mac saves a
project's timeline as draft_info.json - newer Mac builds have no draft_content.json beside it -, CapCut for Windows as draft_content.json.
The project file is now whichever the template has (_main_file: both = the one CapCut wrote last; a Mac project's Timelines/<main
timeline>/draft_info.json when it is newer than the root copy - CapCut for Mac 9.2.8+ reads that one and keeps the root as a mirror), and
the new project is written with the template's own file name(s), at the root and in Timelines/<id>/, its list entry pointing at that
file (never template-2.tmp / *.bak / draft_virtual_store.json: CapCut rebuilds them). Mac folders: ~/Movies/CapCut/User Data, else - only
when that holds no project list - the App Store build's sandbox container ~/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/
User Data ("container"); when CapCut's own files spell the folder through that container (its Data/Movies is a link to ~/Movies: the
list's root_path, the entries, draft_meta_info.json), the new project's paths in them are spelled the same way and its list entry is
copied from the template's (_capcut_root - decided from the text, the container is never read; the files still go through ~/Movies);
the Draft location setting is the same Config/globalSetting line as on Windows (Mac tools read it there). An
encrypted draft_info.json (base64 text) is refused like an encrypted draft_content.json. Running = pgrep for the executable "CapCut" in
any case, or any program inside CapCut.app/Contents/MacOS/ (ps when pgrep cannot answer); closing CapCut's window leaves it running on a
Mac, so the messages say how to quit it. Media paths are absolute POSIX paths there (fw only turns Windows backslashes into slashes).
Mac test status: NOT tested in CapCut for Mac - it follows community reverse-engineering (capcut-cli docs + CHANGELOG, pyCapCut /
pyJianYingDraft issues, Mac tools) and is checked on synthetic CapCut 9.5-for-Mac projects by tools/capcut_selftest.py. Windows output is
byte for byte what it was (a Windows template has only draft_content.json). $RONA_CAPCUT_SYSTEM (tests only) acts as another system.
CapCut for Mac reads only its own folders (2026-11-08, the first real Mac: a member's Fast export --capcut with the studio in
~/Documents opened with every track, but every clip "File not accessible", the player "Unsupported Media"): CapCut from the Mac App
Store is sandboxed (com.apple.security.app-sandbox, like every Mac App Store app) - it opens its container, its projects folder
(~/Movies, through the container's Data/Movies link) and files picked in its own dialogs, never a kit in ~/Documents, the home folder or
another drive, and macOS's Files and Folders / Full Disk Access do not lift a sandbox. So on a Mac the project carries its own copy of
every file it plays (media_inside: <project>/Resources/rona_kit/, the kit's media/ audio/ layout, APFS clones = no extra disk on the
same drive) and its paths name those copies, spelled the way CapCut spells its projects folder; the kit keeps its files for the member
(captions, credits, markers, READ_ME). The member's own local fix of the same kind (hard links there) played all 36 clips; ours is not
seen in CapCut for Mac yet - a rename / Duplicate project in CapCut may break absolute paths into the project folder (watch for it).

Honest limits: graphics, titles and captions are pictures from the finished video (not editable text); 3D / stickman / 3D documentaries
have no source clips (V1 = the finished video cut at every scene); captions come as captions.srt to import. Test status: no project
made by THIS module has been opened in CapCut yet. Its file format follows real CapCut 9.6.0 (Windows) project files read on the build
PC - a project made in CapCut and one made by Rona's script that CapCut opened and saved again: CapCut kept every id of the script's
project, added an empty main video track in front of the clip track (flag 0, then the clips on a flag-2 track), snapped every clip to a
whole frame (frame x 1e6 // fps) and attaches a "beats" material to every sound. This module writes it that way from the start: the
template's own track layout and flags, frame-exact times, a clean "beats" per sound (the template's beat marks never), every material
linked to its media panel entry (local_material_id), the template's timeline name. tools/capcut_selftest.py checks it on a synthetic
9.6 template and - read only, on a copy - on the real CapCut projects of the PC it runs on. Taken from how CapCut / JianYing project
files are known to work, not yet seen in CapCut itself: a clip's scale 1.0 = fitted inside the canvas, its position in half-canvas
units (y up), the Scale / Position / Volume keyframes (KFTypeScaleX ... KFTypeVolume); the +12 dB volume bound is Premiere's (CapCut's
real maximum is not checked)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import copy, json, os, platform, re, shutil, subprocess, sys, time, unicodedata, uuid, zlib

from studio import premiere as PR

US = 1_000_000
VERSION = 1                                         # bump when the kit / project layout changes
PHOTO_US = 10_800_000_000                           # CapCut's length for a picture (3 h)
COPY_FILES = ("draft_settings", "draft_agency_config.json", "draft_biz_config.json", "attachment_pc_common.json", "timeline_layout.json",
              "performance_opt_info.json")
# The template's clip is the member's newest clip: whatever they did to it (a grade, Remove background, Stabilize, Enhance, Isolate voice,
# Normalize loudness, Reduce noise, rounded corners, a chroma key ...) must never reach our clips. So a WHITELIST: only the materials
# CapCut 9.6 gives a FRESHLY IMPORTED clip / sound (read on real 9.6.0 projects) are copied, each reset to its fresh-import values;
# every other kind the template clip points at is left out. Unknown top-level fields keep the template's value (another CapCut version's
# defaults); unknown fields inside a reset block are emptied.
FRESH_REFS = {
    "speeds": {"type": "speed", "mode": 0, "speed": 1.0, "curve_speed": None},
    "placeholder_infos": {"type": "placeholder_info", "meta_type": "none", "res_path": "", "res_text": "", "error_path": "", "error_text": ""},
    "canvases": {"type": "canvas_color", "color": "", "blur": 0.0, "image": "", "album_image": "", "image_id": "", "image_name": "",
                 "source_platform": 0, "team_id": ""},
    "sound_channel_mappings": {"audio_channel_mapping": 0, "is_config_open": False},
    "material_colors": {"is_color_clip": False, "is_gradient": False, "solid_color": "", "gradient_colors": [], "gradient_percents": [],
                        "gradient_angle": 90.0, "width": 0.0, "height": 0.0},
    "vocal_separations": {"type": "vocal_separation", "choice": 0, "removed_sounds": [], "time_range": None, "production_path": "",
                          "final_algorithm": "", "enter_from": ""},
    "beats": {"enable_ai_beats": False, "gear": 404, "gear_count": 0, "mode": 404, "user_beats": [], "user_delete_ai_beats": None,
              "ai_beats": {"melody_url": "", "melody_path": "", "beats_url": "", "beats_path": "", "melody_percents": [0.0], "beat_speed_infos": []}},
}
KEEP_REF_KINDS = frozenset(FRESH_REFS)
_E = ""                                             # (short for the tables below)
FRESH_VMAT = {                                      # a freshly imported video's material (CapCut 9.6.0), minus what video_seg sets
    "unique_id": _E, "media_path": _E, "local_id": _E, "reverse_path": _E, "intensifies_path": _E, "reverse_intensifies_path": _E,
    "intensifies_audio_path": _E, "cartoon_path": _E, "category_id": _E, "category_name": "local", "material_id": _E, "material_url": _E,
    "crop": {"upper_left_x": 0.0, "upper_left_y": 0.0, "upper_right_x": 1.0, "upper_right_y": 0.0, "lower_left_x": 0.0, "lower_left_y": 1.0,
             "lower_right_x": 1.0, "lower_right_y": 1.0}, "crop_ratio": "free", "audio_fade": None, "crop_scale": 1.0, "extra_type_option": 0,
    "stable": {"stable_level": 0, "matrix_path": _E, "time_range": {"start": 0, "duration": 0}},
    "matting": {"flag": 0, "path": _E, "interactiveTime": [], "has_use_quick_brush": False, "strokes": [], "has_use_quick_eraser": False,
                "expansion": 0, "feather": 0, "reverse": False, "custom_matting_id": _E, "enable_matting_stroke": False, "is_clould": False,
                "mask_video_path": _E, "cloud_product_fps": 0.0},
    "source": 0, "source_platform": 0, "formula_id": _E,
    "video_algorithm": {"algorithms": [], "time_range": None, "path": _E, "gameplay_configs": [], "ai_in_painting_config": [],
                        "complement_frame_config": None, "motion_blur_config": None, "deflicker": None, "noise_reduction": None,
                        "quality_enhance": None, "super_resolution": None, "ai_background_configs": [], "smart_complement_frame": None,
                        "aigc_generate": None, "aigc_generate_list": [], "mouth_shape_driver": None, "ai_expression_driven": None,
                        "ai_motion_driven": None, "image_interpretation": None,
                        "story_video_modify_video_config": {"task_id": _E, "is_overwrite_last_video": False, "tracker_task_id": _E,
                                                            "generate_id": _E, "generate_card_id": _E}, "skip_algorithm_index": []},
    "is_unified_beauty_mode": False, "is_set_beauty_mode": False, "object_locked": None, "smart_motion": None, "multi_camera_info": None,
    "freeze": None, "picture_from": "none", "picture_set_category_id": _E, "picture_set_category_name": _E, "team_id": _E,
    "origin_material_id": _E, "request_id": _E, "has_sound_separated": False, "is_text_edit_overdub": False, "is_ai_generate_content": False,
    "is_video_copilot_aigc_content": False, "aigc_type": "none", "is_copyright": False, "aigc_history_id": _E, "aigc_item_id": _E,
    "local_material_from": _E, "smart_match_info": None, "beauty_face_preset_infos": [], "beauty_body_preset_id": _E,
    "beauty_face_auto_preset": {"preset_id": _E, "name": _E, "rate_map": _E, "scene": _E}, "beauty_face_auto_preset_infos": [],
    "beauty_body_auto_preset": None, "live_photo_timestamp": -1, "live_photo_cover_path": _E, "content_feature_info": None, "corner_pin": None,
    "surface_trackings": [],
    "video_mask_stroke": {"resource_id": _E, "path": _E, "type": _E, "color": _E, "size": 0.0, "alpha": 0.0, "distance": 0.0, "texture": 0.0,
                          "horizontal_shift": 0.0, "vertical_shift": 0.0},
    "video_mask_shadow": {"resource_id": _E, "path": _E, "color": _E, "alpha": 0.0, "blur": 0.0, "distance": 0.0, "angle": 0.0},
    "pre_applied_vip_materials": [], "workflow_node_id": _E}
FRESH_AMAT = {                                      # a freshly imported sound's material (CapCut 9.6.0), minus what audio_seg sets
    "unique_id": _E, "type": "extract_music", "category_name": "local", "wave_points": [], "music_id": _E, "app_id": 0, "text_id": _E,
    "tone_type": _E, "source_platform": 0, "video_id": _E, "effect_id": _E, "resource_id": _E, "third_resource_id": _E, "category_id": _E,
    "intensifies_path": _E, "formula_id": _E, "team_id": _E, "tone_speaker": _E, "mock_tone_speaker": _E, "tone_effect_id": _E,
    "tone_effect_name": _E, "tone_platform": _E, "cloned_model_type": _E, "tone_category_id": _E, "tone_category_name": _E,
    "tone_second_category_id": _E, "tone_second_category_name": _E, "tone_emotion_name_key": _E, "tone_emotion_style": _E,
    "tone_emotion_role": _E, "tone_emotion_selection": _E, "tone_emotion_scale": 0.0, "moyin_emotion": _E, "request_id": _E, "query": _E,
    "search_id": _E, "sound_separate_type": _E, "is_text_edit_overdub": False, "is_ugc": False, "is_ai_clone_tone": False,
    "is_ai_clone_tone_post": False, "source_from": _E, "copyright_limit_type": "none", "aigc_history_id": _E, "aigc_item_id": _E,
    "music_source": _E, "pgc_id": _E, "pgc_name": _E, "similiar_music_info": {"original_song_id": _E, "original_song_name": _E},
    "ai_music_type": 0, "ai_music_enter_from": _E, "lyric_type": 0, "tts_task_id": _E, "tts_generate_scene": _E, "ai_music_generate_scene": 0,
    "tts_benefit_info": {"benefit_type": "none", "benefit_log_id": _E, "benefit_log_extra": _E, "benefit_amount": -1},
    "tts_language_info": None, "is_ai_generate_content": False, "aigc_audio_type": "none", "aigc_audio_generate_info": None}
FRESH_SEG = {                                       # a freshly placed clip / sound (CapCut 9.6.0): the same on both
    "reverse": False, "cartoon": False, "intensifies_audio": False, "is_tone_modify": False, "template_id": _E, "group_id": _E,
    "caption_info": None, "is_placeholder": False, "keyframe_refs": [], "visible": True, "common_keyframes": [], "speed": 1.0, "desc": _E,
    "state": 0, "is_loop": False, "raw_segment_id": _E, "lyric_keyframes": None, "digital_human_template_group_id": _E,
    "color_correct_alg_result": _E, "segment_color_tag": _E, "track_attribute": 0, "template_scene": "default",
    "render_timerange": {"start": 0, "duration": 0},
    "responsive_layout": {"enable": False, "target_follow": _E, "size_layout": 0, "horizontal_pos_layout": 0, "vertical_pos_layout": 0},
    "enable_hsl": False, "enable_color_curves": True, "enable_hsl_curves": True, "enable_color_wheels": True, "enable_smart_color_adjust": False,
    "enable_color_match_adjust": False, "enable_color_correct_adjust": False, "enable_adjust_mask": False, "enable_video_mask": True,
    "enable_mask_stroke": False, "enable_mask_shadow": False, "enable_color_adjust_pro": False, "hdr_vivid_settings": None}
FRESH_VSEG = {"uniform_scale": {"on": True, "value": 1.0}, "enable_lut": True, "enable_adjust": True}
FRESH_ASEG = {"enable_lut": False, "enable_adjust": False}
ENV_DRAFTS = "RONA_CAPCUT_DRAFTS"                    # CapCut's projects folder, set by hand / by the selftest
ENV_SYSTEM = "RONA_CAPCUT_SYSTEM"                    # tests only: act as this system (Windows / Darwin) - the selftest's Mac checks
SETTING_KEY = "currentCustomDraftPath"              # CapCut's own "Draft location" (User Data/Config/globalSetting, a Qt ini)
MAIN_FILES = ("draft_content.json", "draft_info.json")      # a project's timeline file: CapCut for Windows / CapCut for Mac
MAC_CONTAINER = ("Library", "Containers", "com.lemon.lvoverseas", "Data", "Movies", "CapCut", "User Data")    # the App Store build's sandbox
ENV_INSIDE = "RONA_CAPCUT_INSIDE"                    # tests only: 1 / 0 = the project carries its own media / reads the kit (media_inside)
INSIDE = ("Resources", "rona_kit")                   # CapCut for Mac: the project's own copy of its media, inside its folder (media_inside)
# a media panel entry (draft_meta_info.json, group type 0) when the template's group has none to copy: the shape CapCut 9.6 for Windows
# writes (read on the build PC) = the one that made CapCut 9.1 stop asking to relink (pyCapCut issue #13); CapCut for Mac decides from
# this group whether a clip's file is there ("file inaccessible" when it is empty)
MEDIA_ENTRY = {"ai_group_type": "", "create_time": -1, "duration": 0, "enter_from": 0, "extra_info": "", "file_Path": "", "height": 0,
               "id": "", "import_time": -1, "import_time_ms": -1, "item_source": 1, "material_color_tag": "", "md5": "", "metetype": "video",
               "roughcut_time_range": {"duration": -1, "start": -1}, "sub_time_range": {"duration": -1, "start": -1}, "type": 0, "width": 0}
# CapCut's Screen blend (Video > Basic > Blend > Mode: Screen) = a "mix_mode" entry in materials.effects that the clip lists in its
# extra_material_refs. Checked in CapCut 9.6.0 for Windows (2026-10-27, tools/capcut_fx_probe.py): this entry with an empty path draws
# the leak as Screen, and CapCut keeps its ids when it saves (it only fills in path = its own Resources/MixMode/<hash> and its language's
# name) - the same effect_id / resource_id as a Screen set by hand in CapCut. Fast export's light leaks / film burns (V2) use it.
SCREEN_EFFECT_ID, SCREEN_RESOURCE_ID = "871339", "6758325170760323597"
SCREEN_ENTRY = {"effect_id": SCREEN_EFFECT_ID, "resource_id": SCREEN_RESOURCE_ID, "third_resource_id": _E, "name": "Screen", "report_name": _E,
                "type": "mix_mode", "sub_type": "none", "path": _E, "value": 1.0, "visible": True, "item_effect_type": 0, "category_id": _E,
                "category_name": _E, "category_key": _E, "sub_category_id": _E, "sub_category_name": _E, "platform": "all",
                "apply_target_type": 0, "source_platform": 0, "version": _E, "adjust_params": [], "time_range": None, "formula_id": _E,
                "enable_skin_tone_correction": False, "algorithm_artifact_path": _E, "intensity_key": _E, "face_adjust_params": [],
                "exclusion_group": [], "panel_id": _E, "bloom_params": None, "request_id": _E, "color_match_info": None,
                "multi_language_current": _E}
TMP = ".rona-capcut-"                                # our temp folders inside CapCut's projects folder (skipped as templates)
FPS_SET = (24, 25, 30, 50, 60)
MAX_VOL = 10 ** (11.9 / 20)                         # +11.9 dB: louder cues get a pre-gained copy (premiere.loud_copies)
LOCK_FRESH = 120
NO_TEMPLATE = ("CapCut needs one project of your own first (this tool copies its file format, so the project always matches your "
               "CapCut version): open CapCut, start a new project, drag in any video clip AND any audio file (a song or a voice "
               "recording), put both on the timeline, wait a few seconds (CapCut saves by itself), close CapCut, then try again.")
LOCKED = ("your CapCut version encrypts its project files, so this tool cannot write a project for it (it follows a workflow made for "
          "CapCut 9.x, whose project files are plain text). Download for Premiere Pro still works for this video.")
LOCKED_NEWEST = 'your newest CapCut project ("{name}") is saved encrypted: ' + LOCKED
RUNNING = "CapCut is open - close it first (it rewrites its project list when it quits), then try again."
RUNNING_LATE = "CapCut was opened while the project was being made - close it, then try again (nothing was added to CapCut)."
# on a Mac, closing CapCut's window leaves it running (in the Dock) and the check keeps refusing: the Mac words say how to quit it
MAC_QUIT = "quit CapCut (CapCut menu -> Quit CapCut, or Cmd+Q - closing its window is not enough)"
_MAC_WORDS = {RUNNING: "CapCut is open - close it first: quit it (CapCut menu -> Quit CapCut, or Cmd+Q - closing its window is not enough, "
                       "it keeps running in the Dock), then try again (it rewrites its project list when it quits).",
              RUNNING_LATE: "CapCut was opened while the project was being made - close it (quit it: CapCut menu -> Quit CapCut, or Cmd+Q), "
                            "then try again (nothing was added to CapCut)."}


class CapCutError(PR.ExportError):
    """a plain-words reason the CapCut project cannot be made (shown to the member as it is). code: running, no_capcut, no_template,
    locked, name_taken, not_writable, disk"""

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


class _Unusable(Exception):
    """a CapCut project that cannot be the format template (the text says why). fmt: what it tells of the format the member's CapCut
    writes - "locked" (encrypted), "plain" (plain JSON, unusable for another reason), None (cannot tell: damaged / half-saved)"""

    def __init__(self, msg, fmt="plain"):
        super().__init__(msg)
        self.fmt = fmt


def nid():
    return str(uuid.uuid4()).upper()


def fw(p):
    return str(p).replace("\\", "/")


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _read_json(path):
    """CapCut's JSON (a BOM is tolerated). Anything that is not UTF-8 JSON starting with { raises ValueError (= encrypted)"""
    b = open(path, "rb").read()
    if b.startswith(b"\xef\xbb\xbf"):
        b = b[3:]
    s = b.decode("utf-8")                            # UnicodeDecodeError is a ValueError
    if not s.lstrip().startswith("{"):
        raise ValueError("not a JSON object")
    return json.loads(s)


def _encrypted(path):
    """the project file (draft_content.json on Windows, draft_info.json on CapCut for Mac) holds something that is not JSON text at all
    (CapCut / JianYing versions that encrypt it: binary, or base64 text on a Mac) - not an empty file or a JSON cut short (damaged, or
    CapCut was still saving it)"""
    try:
        with open(path, "rb") as f:
            b = f.read(256)
    except OSError:
        return False
    b = (b[3:] if b.startswith(b"\xef\xbb\xbf") else b).lstrip(b" \t\r\n")
    return bool(b) and not b.startswith(b"{")


# ------------------------------------------------------------------ CapCut on this computer
def _system():
    """the system CapCut runs on here: platform.system() - or $RONA_CAPCUT_SYSTEM (the selftest acts as a Mac on a Windows PC)"""
    return os.environ.get(ENV_SYSTEM) or platform.system()


def for_system(msg, system=None):
    """a message as a member on this system must read it: on a Mac "close CapCut" says how to quit it (closing its window leaves it
    running). Windows: the text unchanged."""
    if (system or _system()) != "Darwin":
        return msg
    return _MAC_WORDS.get(msg) or msg.replace("close CapCut, then", MAC_QUIT + ", then")


def user_data(system=None, env=None, home=None):
    """CapCut's "User Data" folder: Windows %LOCALAPPDATA%\\CapCut\\User Data, Mac ~/Movies/CapCut/User Data (None elsewhere; a Mac
    whose CapCut keeps it only in its App Store container: _mac_user_data)"""
    env = os.environ if env is None else env
    system = system or _system()
    home = home or os.path.expanduser("~")
    if system == "Windows":
        return os.path.join(env.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"), "CapCut", "User Data")
    if system == "Darwin":
        return os.path.join(home, "Movies", "CapCut", "User Data")
    return None


def _qt_value(s):
    """one value of a Qt ini file (CapCut's globalSetting): quotes off, \\\\ -> \\, \\xHHHH -> the character"""
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == '"':
        s = s[1:-1]
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            n = s[i + 1]
            m = re.match(r"[0-9a-fA-F]{1,4}", s[i + 2:]) if n == "x" else None
            if m:
                out.append(chr(int(m.group(), 16))); i += 2 + len(m.group()); continue
            out.append({"n": "\n", "t": "\t", "r": "\r"}.get(n, n)); i += 2; continue
        out.append(s[i]); i += 1
    return "".join(out)


def _setting_root(ud):
    """the projects folder CapCut's own settings name (Settings -> Draft location: currentCustomDraftPath in User Data/Config/globalSetting),
    or None (no such file / line). Read on CapCut 9.6 for Windows. CapCut for Mac keeps the same Qt ini at the same place under its User
    Data (~/Movies/CapCut/User Data/Config/globalSetting: read there by a community Mac auto-export tool, and listed with updateInfo in an
    audit of CapCut for Mac's settings) - not seen on a member's Mac yet; nothing else is guessed (CapCut's sandbox preferences plist is
    not read: macOS 14+ may ask the member to allow reading another app's data). A "~/..." value is expanded."""
    try:
        with open(os.path.join(ud, "Config", "globalSetting"), encoding="utf-8", errors="replace") as f:
            for line in f:
                k, sep, v = line.partition("=")
                if sep and k.strip() == SETTING_KEY:
                    v = _qt_value(v)
                    return (os.path.expanduser(v) if v.startswith("~") else v) or None
    except (OSError, TypeError):
        pass
    return None


def _mac_user_data(home):
    """(CapCut for Mac's User Data folder, where it came from): ~/Movies/CapCut/User Data ("default": the website build's, and the App
    Store build's too - its sandbox container links ~/Movies), or the App Store build's container ~/Library/Containers/com.lemon.lvoverseas/
    Data/Movies/CapCut/User Data ("container") when only THAT one holds CapCut's projects (its project list root_meta_info.json, else its
    projects folder while ~/Movies has none). The container is looked at only when ~/Movies has no project list: on macOS 14+ reading
    another app's container can make macOS ask the member for permission."""
    a = os.path.join(home, "Movies", "CapCut", "User Data")
    pa = os.path.join(a, "Projects", "com.lveditor.draft")
    if os.path.isfile(os.path.join(pa, "root_meta_info.json")):
        return a, "default"
    b = os.path.join(home, *MAC_CONTAINER)
    pb = os.path.join(b, "Projects", "com.lveditor.draft")
    if os.path.isfile(os.path.join(pb, "root_meta_info.json")) or (os.path.isdir(pb) and not os.path.isdir(pa)):
        return b, "container"                        # (one folder linked as both has no project list in either: ~/Movies is kept)
    return a, "default"


def _same_dir(a, b, system):
    if os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b)):
        return True
    if system == "Darwin":                           # APFS: case-insensitive, and ~/Movies = the container's Movies (a link)
        try:
            return os.path.samefile(a, b)
        except OSError:
            return False
    return False


# the App Store build's sandbox container spells ~/Movies as <home>/Library/Containers/com.lemon.lvoverseas/Data/Movies (a link to it)
_CONTAINER_MOVIES = re.compile(r"^(.+?)/" + "/".join(map(re.escape, MAC_CONTAINER[:5])) + r"(?=/|$)", re.I)


def _mac_key(p):
    """a CapCut for Mac path as one comparable text: forward slashes, NFC, any case (APFS), no trailing slash"""
    return unicodedata.normalize("NFC", fw(p)).rstrip("/").casefold()


def _mac_same(spelled, root):
    """CapCut for Mac: does `spelled` (a path from CapCut's own files) name the projects folder `root`? The same text (any case / NFC);
    or `spelled` is the App Store container's spelling of root's ~/Movies path (the sandbox's Data/Movies is a link to ~/Movies: one
    folder, two spellings - decided from the text: reading inside another app's container can make macOS 14+ ask the member for
    permission, so it is never looked at); or, both outside any app container, the same folder on disk (os.path.samefile)"""
    if _mac_key(spelled) == _mac_key(root):
        return True
    cont = lambda p: "/library/containers/" in _mac_key(p) + "/"
    if cont(spelled) and not cont(root):
        return _mac_key(_CONTAINER_MOVIES.sub(r"\1/Movies", fw(spelled), count=1)) == _mac_key(root)
    if cont(spelled) or cont(root):
        return False
    try:
        return os.path.samefile(spelled, root)
    except (OSError, ValueError):
        return False


def _capcut_root(root, store, tpl):
    """CapCut's projects folder as CapCut itself spells it in its files, for the paths written into the new project's draft_meta_info.json
    and its project list entry (draft_fold_path, draft_json_file, draft_cover): Windows - root, as before. CapCut for Mac - the first of
    the list's root_path, the template's draft_root_path, the other entries' draft_root_path that names THIS folder (_mac_same), spelled
    as CapCut spells it; else root. The App Store build (sandboxed) may spell it through its container (~/Library/Containers/
    com.lemon.lvoverseas/Data/Movies/... = ~/Movies/...): the new project then sits under its draft_root_path as text too, like CapCut's
    own entries. Every file is still written through root - only the text in CapCut's JSON follows CapCut."""
    if _system() != "Darwin":
        return root
    st = store if isinstance(store, dict) else {}
    cands = [st.get("root_path"), (getattr(tpl, "meta", None) or {}).get("draft_root_path")]
    cands += [e.get("draft_root_path") for e in st.get("all_draft_store") or [] if isinstance(e, dict)]
    seen = set()
    for c in cands:
        if not isinstance(c, str) or not c.strip() or c in seen:
            continue
        seen.add(c)
        if _mac_same(c, root):
            return root if fw(c).rstrip("/") == fw(root).rstrip("/") else c
    return root


def locate(system=None, env=None, home=None):
    """(CapCut's projects folder, where that came from): $RONA_CAPCUT_DRAFTS ("env"), else the Draft location in CapCut's own settings
    ("setting" - a member who moved it to another drive), else CapCut's default ("default"): Windows %LOCALAPPDATA%\\CapCut\\User Data\\
    Projects\\com.lveditor.draft, Mac ~/Movies/CapCut/User Data/Projects/com.lveditor.draft - or, on a Mac whose CapCut keeps its projects
    only in its App Store container, that one ("container", _mac_user_data). (None, None) = a system without CapCut desktop."""
    env = os.environ if env is None else env
    if env.get(ENV_DRAFTS):
        return os.path.abspath(env[ENV_DRAFTS]), "env"
    ud = user_data(system, env, home)
    if not ud:
        return None, None
    system, src = system or _system(), "default"
    if system == "Darwin":
        ud, src = _mac_user_data(home or os.path.expanduser("~"))
    default = os.path.join(ud, "Projects", "com.lveditor.draft")
    s = _setting_root(ud)
    if s and not _same_dir(s, default, system):
        return s, "setting"
    return default, src


def drafts_note(where, system=None, home=None):
    """Mac only: a plain line when CapCut's settings file is not there (its Draft location could not be read, so the project goes to
    CapCut's usual projects folder) - None otherwise"""
    if (system or _system()) != "Darwin" or where not in ("default", "container"):
        return None
    ud = _mac_user_data(home or os.path.expanduser("~"))[0]
    if os.path.isfile(os.path.join(ud, "Config", "globalSetting")):
        return None
    return ("CapCut's settings were not found on this Mac, so the project goes to CapCut's usual projects folder: if you moved CapCut's "
            "Draft location (CapCut -> Settings), tell Claude that folder.")


def media_inside(system=None):
    """does the project carry its own copy of every file it plays (inside its own folder: INSIDE) instead of reading the kit? Every
    CapCut for Mac: the Mac App Store build is sandboxed and opens only its own folders - a kit in ~/Documents, the home folder or on
    another drive shows every clip "File not accessible" (2026-11-08, a member's Fast export with the studio in ~/Documents), and the
    studio cannot tell the builds apart reliably, while the copies cost no disk on the same drive (APFS clones). Windows: never (CapCut
    reads the kit, byte for byte as before). $RONA_CAPCUT_INSIDE=1 / 0 forces it (tests only)."""
    force = os.environ.get(ENV_INSIDE)
    if force in ("0", "1"):
        return force == "1"
    return (system or _system()) == "Darwin"


def drafts_root(system=None, env=None, home=None):
    """CapCut's projects folder (see locate). None = a system without CapCut desktop."""
    return locate(system, env, home)[0]


def find_capcut(drafts=None):
    root = drafts or drafts_root()
    return {"root": root, "found": bool(root) and os.path.isdir(root)}


def capcut_running(system=None, run=None):
    """Rona's check (tasklist / pgrep), case-insensitive (Mac: _mac_running). A check that fails counts as 'not running'."""
    system = system or _system()
    try:
        if system == "Windows":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CapCut.exe", "/NH"], capture_output=True, text=True, timeout=30,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return "capcut.exe" in (r.stdout or "").lower()
        if system == "Darwin":
            return _mac_running(run or subprocess.run)
    except Exception:                                # noqa: BLE001
        return False
    return False


def _mac_running(run):
    """CapCut for Mac is CapCut.app, its executable Contents/MacOS/CapCut (CFBundleExecutable "CapCut", bundle id com.lemon.lvoverseas):
    `pgrep -i -x capcut` finds that process name in any case (pgrep -x alone is case-sensitive), `pgrep -i -f` any program inside the
    app's MacOS folder (an executable renamed by a later build). pgrep answers 0 = found, 1 = none; when it cannot answer (another code,
    not there) the process list is read (`ps -axo comm=`: full paths on macOS). CapCut's helpers (CapCut.app/Contents/Frameworks/...,
    "CapCut Helper") are not CapCut itself."""
    codes = []
    for args in (["pgrep", "-i", "-x", "capcut"], ["pgrep", "-i", "-f", r"/CapCut\.app/Contents/MacOS/"]):
        try:
            rc = run(args, capture_output=True, timeout=30).returncode
        except Exception:                            # noqa: BLE001
            rc = None
        if rc == 0:
            return True
        codes.append(rc)
    if all(rc == 1 for rc in codes):
        return False
    out = run(["ps", "-axo", "comm="], capture_output=True, text=True, timeout=30).stdout or ""
    for line in out.splitlines():
        p = line.strip().lower()
        if p.rsplit("/", 1)[-1] == "capcut" or "/capcut.app/contents/macos/" in p:
            return True
    return False


def _need_capcut(root):
    if not root:
        raise CapCutError("no_capcut", "CapCut desktop runs on Windows and Mac only - this computer has no CapCut projects folder.")
    if not os.path.isdir(root):
        where, src = locate()
        if src == "setting" and os.path.normcase(os.path.abspath(where)) == os.path.normcase(os.path.abspath(root)):
            raise CapCutError("no_capcut", for_system(
                f"CapCut keeps its projects in {root} (its Draft location setting), and that folder was not found - if it is on another "
                "drive, connect that drive; else open CapCut -> Settings -> Draft location to check it, close CapCut, then try again."))
        raise CapCutError("no_capcut", for_system(f"CapCut's projects folder was not found ({root}) - install CapCut desktop, make one "
                                                  "project with a video clip and an audio file, close CapCut, then try again."))
    if capcut_running():
        raise CapCutError("running", for_system(RUNNING))


# ------------------------------------------------------------------ the member's own project as the format template
def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0.0


def _main_timeline(folder):
    """the main timeline's id in a project's Timelines/project.json (CapCut 9.x), or None"""
    try:
        v = str(_read_json(os.path.join(folder, "Timelines", "project.json")).get("main_timeline_id") or "")
    except (OSError, ValueError, AttributeError):
        return None
    return v if re.fullmatch(r"[\w-]{1,80}", v) else None


def _main_file(folder):
    """(path, name, names) of a CapCut project's timeline file, or None when it has none. CapCut for Windows saves it as
    draft_content.json, CapCut for Mac as draft_info.json - newer Mac builds have no draft_content.json beside it (a member's CapCut 9.5
    for Mac; capcut-cli docs + CHANGELOG 0.16.0). names = the ones at the project's root, in MAIN_FILES order: the new project is written
    with the same names. Both at the root (another CapCut build, or a tool, left the other one): the one written LAST - CapCut rewrites
    the file it works from on every save, so the older one is a leftover; the same time: draft_content.json (the tested Windows 9.6
    layout). A Mac project (draft_info.json) whose Timelines/<main timeline>/draft_info.json is newer than its root copy: that one -
    CapCut for Mac 9.2.8+ reads it and keeps the root copy only as a mirror that can lag behind (capcut-cli version-support). Only a
    per-timeline copy (no root file): that one. Never a *.bak, template*.tmp or crypto_key_store.dat. Windows: always the root
    draft_content.json, as before."""
    names = [n for n in MAIN_FILES if os.path.isfile(os.path.join(folder, n))]

    def nested(n):                                   # Timelines/<main timeline>/<n> (project.json is read only when needed)
        main = _main_timeline(folder)
        p = os.path.join(folder, "Timelines", main, n) if main else None
        return p if p and os.path.isfile(p) else None
    if not names:
        for n in MAIN_FILES:
            p = nested(n)
            if p:
                return p, n, [n]
        return None
    path = os.path.join(folder, names[0])
    if len(names) > 1 and _mtime(os.path.join(folder, names[1])) > _mtime(path):
        path = os.path.join(folder, names[1])
    name = os.path.basename(path)
    if name == "draft_info.json":
        p = nested(name)
        if p and _mtime(p) > _mtime(path):
            path = p
    return path, name, names


class Template:
    """one of the member's CapCut projects, read only: its parsed files and the first video / audio clip to copy the format from.
    main_path / main_name / main_names: its timeline file (_main_file); mac = CapCut for Mac's layout (draft_info.json)"""

    def __init__(self, folder):
        self.folder = folder
        mf = _main_file(folder)
        if not mf:
            raise _Unusable("no project file (draft_content.json / draft_info.json)", None)
        cj, self.main_name, self.main_names = mf
        self.main_path, self.mac = cj, self.main_name == "draft_info.json"
        try:
            c = _read_json(cj)
        except (OSError, ValueError):
            if _encrypted(cj):
                raise _Unusable("locked (this CapCut version encrypts its project files)", "locked") from None
            raise _Unusable("its project file cannot be read (damaged, or CapCut was still saving it)", None) from None
        self.content, self.mtime = c, os.path.getmtime(cj)
        mats = c.get("materials") if isinstance(c.get("materials"), dict) else {}
        self.by_id = {}
        for kind, lst in mats.items():
            if isinstance(lst, list):
                for x in lst:
                    if isinstance(x, dict) and "id" in x:
                        self.by_id[x["id"]] = (kind, x)
        tracks = [t for t in c.get("tracks") or [] if isinstance(t, dict)]

        def first(ttype, kind):
            best = None
            for t in tracks:
                if t.get("type") != ttype:
                    continue
                for s in t.get("segments") or []:
                    hit = self.by_id.get(s.get("material_id")) if isinstance(s, dict) else None
                    if hit and hit[0] == kind and hit[1].get("path"):
                        if kind != "videos" or hit[1].get("type", "video") == "video":
                            return t, s, hit[1]
                        best = best or (t, s, hit[1])
            return best
        v, a = first("video", "videos"), first("audio", "audios")
        if not v:
            raise _Unusable("no video clip on its timeline")
        if not a:
            raise _Unusable("no audio file on its timeline")
        (self.vtrack, self.vseg, self.vmat), (self.atrack, self.aseg, self.amat) = v, a
        for s in (self.vseg, self.aseg):
            for k in ("source_timerange", "target_timerange"):
                if not isinstance(s.get(k), dict) or "start" not in s[k] or "duration" not in s[k]:
                    raise _Unusable(f"unknown format: {k}")
        mp = os.path.join(folder, "draft_meta_info.json")
        if not os.path.isfile(mp):
            raise _Unusable("no draft_meta_info.json")
        try:
            self.meta = _read_json(mp)
        except (OSError, ValueError):
            raise _Unusable("draft_meta_info.json unreadable") from None
        pj = os.path.join(folder, "Timelines", "project.json")
        self.project = None
        if os.path.isfile(pj):
            try:
                self.project = _read_json(pj)
            except (OSError, ValueError):
                raise _Unusable("Timelines/project.json unreadable") from None
        self.name = str(self.meta.get("draft_name") or os.path.basename(folder))
        self.has_kf = "common_keyframes" in self.vseg
        kfl = next((x for s in (self.vseg, self.aseg) for x in s.get("common_keyframes") or [] if isinstance(x, dict)), None)
        self.kf_list = kfl
        self.kf = next((k for k in (kfl or {}).get("keyframe_list") or [] if isinstance(k, dict)), None)
        self.has_clip = isinstance(self.vseg.get("clip"), dict)
        self.has_ri, self.has_tri = "render_index" in self.vseg, "track_render_index" in self.vseg
        self.track_attr = "attribute" in self.vtrack
        vi = next(i for i, t in enumerate(tracks) if t is self.vtrack)
        # CapCut 9.6 keeps an empty main video track before the track the clips sit on (flag 0, then flag 2): copied as it is
        self.pre_tracks = [t for t in tracks[:vi] if t.get("type") == "video" and not t.get("segments")]
        tl = next((x for x in (self.project or {}).get("timelines") or [] if isinstance(x, dict)), {})
        self.timeline_name = str(tl.get("name") or "Timeline 01")
        self.version = c.get("new_version") or c.get("version") or self.meta.get("draft_new_version")
        self.last_app = (c.get("last_modified_platform") or c.get("platform") or {}).get("app_version")     # e.g. 9.6.0
        kits = fw(os.path.join(os.path.normcase(PR.PROJ), "")).lower()
        own = "/" + "/".join(INSIDE).lower() + "/"     # a Mac project of ours reads its own copies (media_inside)
        vids = [fw(os.path.normcase(str(x.get("path") or ""))).lower() for k, x in self.by_id.values() if k == "videos"]
        self.ours = bool(vids) and all((p.startswith(kits) and "/out/capcut/" in p) or own in p for p in vids)


def read_template(folder):
    """a Template, or _Unusable with one plain-words reason. The template is never modified."""
    return Template(folder)


def _draft_name(folder):
    try:
        return str(_read_json(os.path.join(folder, "draft_meta_info.json")).get("draft_name") or os.path.basename(folder))
    except (OSError, ValueError):
        return os.path.basename(folder)


def list_templates(root):
    """[(folder, mtime, ok, reason)]: every CapCut project folder, the usable ones first - newest first by its project file's time
    (draft_content.json / draft_info.json: _main_file), projects this studio made (their clips live in projects/*/out/capcut/, or on a
    Mac in their own Resources/rona_kit/) after the member's own"""
    rows = []
    try:
        names = os.listdir(root)
    except OSError:
        return []
    for n in names:
        d = os.path.join(root, n)
        mf = None if n.startswith((".", TMP)) else _main_file(d)
        if not mf:
            continue
        try:
            t = Template(d)
            rows.append((d, t.mtime, True, "", t.ours))
        except _Unusable as e:
            rows.append((d, _mtime(mf[0]), False, str(e), False))
    rows.sort(key=lambda r: (not r[2], r[4], -r[1]))
    return [r[:4] for r in rows]


def pick_template(root, name=None):
    if not name:
        t = _first_usable(root)
        if t:
            return t
    rows = list_templates(root)
    if name:
        want = str(name).strip().lower()
        for folder, _, ok, reason in rows:
            if want in (os.path.basename(folder).lower(), _draft_name(folder).strip().lower()):
                if ok:
                    return Template(folder)
                raise CapCutError("locked" if reason.startswith("locked") else "no_template",
                                  f'the CapCut project "{name}" cannot be the format template: {reason}.' + (" " + LOCKED if reason.startswith("locked") else ""))
        raise CapCutError("no_template", f'there is no CapCut project called "{name}" (its folder name or its name in CapCut).')
    _none_usable(rows)                               # raises: nothing usable (the reasons of each project in the message)


def _first_usable(root):
    """the newest usable project, read one by one from the newest (a member with many big projects: only as many as needed are
    parsed); one this studio made only when none of the member's own is usable. An encrypted project NEWER than every plain one = the
    CapCut installed now encrypts (it updated since the older plain projects were saved): refused, never an older plain project as the
    template (a damaged / half-saved newest project tells nothing and is skipped)."""
    try:
        names = [n for n in os.listdir(root) if not n.startswith((".", TMP))]
    except OSError:
        return None
    cands = []
    for n in names:
        mf = _main_file(os.path.join(root, n))       # draft_content.json (Windows) / draft_info.json (CapCut for Mac)
        try:
            cands.append((os.path.getmtime(mf[0]), os.path.join(root, n)))
        except (OSError, TypeError):
            continue
    ours, plain_seen = None, False
    for _, d in sorted(cands, reverse=True):
        try:
            t = Template(d)
        except _Unusable as e:
            if e.fmt == "locked" and not plain_seen:
                raise CapCutError("locked", LOCKED_NEWEST.format(name=_draft_name(d))) from None
            plain_seen = plain_seen or e.fmt == "plain"
            continue
        plain_seen = True
        if not t.ours:
            return t
        ours = ours or t
    return ours


def _none_usable(rows):
    if rows and all(r[3].startswith("locked") for r in rows):
        raise CapCutError("locked", LOCKED)
    raise CapCutError("no_template", for_system(NO_TEMPLATE) + (" (Your CapCut projects so far: " + "; ".join(
        f'"{_draft_name(f)}" - {r}' for f, _, _, r in rows[:4]) + ")" if rows else ""))


# ------------------------------------------------------------------ names
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}


def clean_name(name):
    return re.sub(r"\s+", " ", str(name or "").replace("*", "").replace("|", " ")).strip()[:100]


def folder_name(name):
    """the project's folder in CapCut's projects folder: the name, safe on Windows and Mac"""
    n = re.sub(r"\s+", " ", _BAD.sub(" ", unicodedata.normalize("NFC", clean_name(name)))).strip().rstrip(". ")[:80].rstrip(". ")
    n = n or "Project"
    return n + "_" if n.split(".")[0].upper() in _RESERVED else n


def _store(root):
    """(root_meta_info.json path, its parsed content or None when the file is missing). An unreadable list stops before anything is built."""
    rp = os.path.join(root, "root_meta_info.json")
    if not os.path.isfile(rp):
        return rp, None
    try:
        rm = _read_json(rp)
    except (OSError, ValueError):
        raise CapCutError("locked", "CapCut's project list (root_meta_info.json) cannot be read - " + LOCKED) from None
    return rp, rm


def taken(root, store, name):
    f = folder_name(name).lower()
    if os.path.exists(os.path.join(root, folder_name(name))):
        return True
    low = clean_name(name).lower()
    for e in (store or {}).get("all_draft_store") or []:
        if not isinstance(e, dict):
            continue
        if clean_name(e.get("draft_name")).lower() == low or os.path.basename(fw(e.get("draft_fold_path") or "").rstrip("/")).lower() == f:
            return True
    return False


def pick_name(root, store, name, default):
    if name:
        nm = clean_name(name)
        if not nm:
            raise CapCutError("name_taken", "that name is empty - pick another one.")
        if taken(root, store, nm):
            raise CapCutError("name_taken", f'a CapCut project called "{nm}" already exists - pick another name (an existing project is '
                                            "never overwritten).")
        return nm
    base = clean_name(default)[:80] or "My video"
    for k in range(1, 200):                          # " 2", " 3" always fit in the 80-character folder name (a long title is cut first)
        nm = base if k == 1 else (base[:80 - len(f" {k}")].rstrip(" .") or "My video") + f" {k}"
        if not taken(root, store, nm):
            return nm
    raise CapCutError("name_taken", f'too many CapCut projects called "{base}" - pick a name.')


# ------------------------------------------------------------------ kits of a video (the page / free_space read these)
def kits_dir(job):
    return job.P("out", "capcut")


def _stat_files(kit, files):
    """{kit path: [size, mtime_ns]} of the files the CapCut project reads: most are hard links of the project's own files, so a studio
    step that rewrites one in place (a facecam re-cut, a re-render, the sound pass again) changes the CapCut project too - kits_of
    sees it by these numbers"""
    out = {}
    for rel in files:
        try:
            s = os.stat(os.path.join(kit, *rel.split("/")))
            out[rel] = [s.st_size, s.st_mtime_ns]
        except OSError:
            pass
    return out


def _changed(kit, m):
    """the kit files that are not what the CapCut project was made with any more (rewritten since through their hard link, or gone)"""
    out = []
    for rel, (size, mt) in (m.get("media_stat") or {}).items():
        try:
            s = os.stat(os.path.join(kit, *rel.split("/")))
            if s.st_size != size or s.st_mtime_ns != mt:
                out.append(rel)
        except OSError:
            out.append(rel)
    return out


def kits_of(job):
    """every finished kit of this video, newest first: kit.json + "exists" (its CapCut project folder is still there) + "changed" (kit
    files rewritten since, through their hard link) + "fresh" (made from the video as it is now, by this version, nothing changed)"""
    out, d = [], kits_dir(job)
    try:
        names = os.listdir(d)
    except OSError:
        return []
    st = os.stat(job.video)
    for n in names:
        m = PR._j(os.path.join(d, n, "kit.json"))
        if not isinstance(m, dict) or m.get("state") != "done" or m.get("video") != job.rel:
            continue
        ch = _changed(os.path.join(d, n), m)
        m = dict(m, kit=os.path.join(d, n), exists=os.path.isdir(m.get("draft_folder") or ""), changed=ch,
                 fresh=m.get("v") == VERSION and abs(m.get("video_mtime", 0) - st.st_mtime) <= 1 and m.get("video_size") == st.st_size and not ch
                 and bool(m.get("inside")) == media_inside())    # a Mac project from before media_inside reads the kit: red - not "fresh"
        out.append(m)
    out.sort(key=lambda m: m.get("built") or "", reverse=True)
    return out


def latest(target, drafts=None):
    """the newest CapCut project of this video in THIS CapCut (its projects folder) that is still there and matches the video (None =
    make one)"""
    try:
        job = target if isinstance(target, PR.Job) else PR.Job(target)
    except PR.ExportError:
        return None
    root = drafts or drafts_root()
    same = lambda r: bool(root) and os.path.normcase(os.path.abspath(r or "")) == os.path.normcase(os.path.abspath(root))
    return next((m for m in kits_of(job) if m["exists"] and m["fresh"] and same(m.get("drafts_root"))), None)


# ------------------------------------------------------------------ the CapCut project, built from the template + the model
def _fps_of(info):
    f = ((info or {}).get("v") or {}).get("fps") or 30.0
    return min(FPS_SET, key=lambda x: abs(x - f))


def _ratio(w, h):
    for a, b in ((16, 9), (9, 16), (1, 1), (4, 3), (3, 4), (21, 9), (2, 1), (4, 5)):
        if w * b == h * a:
            return f"{a}:{b}"
    return "original"


def _reset(d, pairs):
    for k, v in pairs:
        if k in d:
            d[k] = copy.deepcopy(v)


def _blank(k, v):
    """the empty value of v's own type (a dict: every field emptied)"""
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return -1 if k.endswith("_id") else 0             # CapCut's "no cloud entry" ids are -1
    if isinstance(v, float):
        return 0.0
    if isinstance(v, dict):
        return {kk: _blank(kk, vv) for kk, vv in v.items()}
    return "" if isinstance(v, str) else [] if isinstance(v, list) else v


def _fresh(cur, fresh):
    """the template's value put back to a fresh import's: its own fields kept (another CapCut version's layout), the known ones fresh,
    the unknown ones inside a reset block emptied; None (that version's "off") stays None"""
    if cur is None:
        return None
    if isinstance(cur, dict) and isinstance(fresh, dict):
        return {k: (_fresh(v, fresh[k]) if k in fresh else _blank(k, v)) for k, v in cur.items()}
    return copy.deepcopy(fresh)


def _apply_fresh(d, table):
    for k, v in table.items():
        if k in d:
            d[k] = _fresh(d[k], v)


def _uncloud(e):
    """a list / meta entry copied from the template keeps none of the template's cloud / removal / project-type state (an AI shorts,
    article, Pippit or enterprise project's flags stay with it)"""
    for k in list(e):
        if k.startswith(("draft_cloud_", "tm_draft_cloud_", "cloud_", "draft_is_", "pippit_", "draft_enterprise_")):
            v = e[k]
            e[k] = "false" if isinstance(v, str) and v in ("true", "false") else _blank(k, v)
    _reset(e, (("tm_draft_removed", 0), ("draft_segment_extra_info", []), ("draft_materials_copied_info", []), ("draft_type", ""),
               ("draft_web_article_video_enter_from", ""), ("draft_deeplink_url", ""), ("draft_has_unfinished_aigc_video_effect", False),
               ("draft_need_rename_folder", False)))


IDENTITY_CLIP = {"alpha": 1.0, "flip": {"horizontal": False, "vertical": False}, "rotation": 0.0, "scale": {"x": 1.0, "y": 1.0},
                 "transform": {"x": 0.0, "y": 0.0}}
FULL_CROP = {"lower_left_x": 0.0, "lower_left_y": 1.0, "lower_right_x": 1.0, "lower_right_y": 1.0, "upper_left_x": 0.0, "upper_left_y": 0.0,
             "upper_right_x": 1.0, "upper_right_y": 0.0}


def _clean_seg(s, video=True):
    """a template clip / sound -> a freshly placed one: no speed, reverse, template, colour switches or caption of its own"""
    _apply_fresh(s, FRESH_SEG)
    _apply_fresh(s, FRESH_VSEG if video else FRESH_ASEG)
    if isinstance(s.get("clip"), dict):
        s["clip"] = {**s["clip"], **copy.deepcopy(IDENTITY_CLIP)}


def _clean_vmat(m):
    """the template clip's material -> a fresh import's: no crop, Remove background (matting), Stabilize, Enhance (video_algorithm),
    Retouch (beauty_*), corner pin, tracking, mask stroke / shadow, reverse / freeze / AI files of its own"""
    _apply_fresh(m, FRESH_VMAT)


def _clean_amat(m):
    """the template sound's material -> a fresh import's: no music / TTS / voice-clone / AI ids or processed files of its own"""
    _apply_fresh(m, FRESH_AMAT)


def _split_overlaps(segs):
    """segments of one lane -> as few tracks as needed, never two at once on one track (a CapCut track cannot overlap)"""
    tracks = []
    for s in sorted(segs, key=lambda s: (s["target_timerange"]["start"], s["target_timerange"]["duration"])):
        st = s["target_timerange"]["start"]
        for tr in tracks:
            last = tr[-1]["target_timerange"]
            if last["start"] + last["duration"] <= st:
                tr.append(s); break
        else:
            tracks.append([s])
    return tracks


class Draft:
    """the CapCut project: the timeline file (draft_content.json / CapCut for Mac's draft_info.json) from the template + the model
    (kit-relative clips, seconds). seen: the folder CapCut reads the media from - None = the kit itself (Windows); CapCut for Mac
    (media_inside): the project's own copy, <project>/Resources/rona_kit as CapCut spells its projects folder. Files are always read
    (probed, measured) in the kit."""

    def __init__(self, tpl, kit, W, H, fps, seen=None):
        self.tpl, self.kit, self.W, self.H, self.fps, self.seen = tpl, kit, W, H, fps, seen
        d = copy.deepcopy(tpl.content)
        d["id"], d["name"] = nid(), ""
        for k, v in list((d.get("materials") or {}).items()):
            if isinstance(v, list):
                d["materials"][k] = []
        d.setdefault("materials", {})
        if isinstance(d.get("keyframes"), dict):
            d["keyframes"] = {k: [] for k in d["keyframes"]}
        for k in ("relationships", "time_marks"):
            if isinstance(d.get(k), list):
                d[k] = []
        cfg = d.get("config")
        if isinstance(cfg, dict):
            _reset(cfg, (("subtitle_taskinfo", []), ("lyrics_taskinfo", []), ("attachment_info", []), ("subtitle_recognition_id", ""),
                         ("lyrics_recognition_id", "")))
        # the template's own cover, and its "function assistant" switches (Normalize loudness, Enhance voice, Retouch, auto colour ...
        # with the template's clip ids): a fresh project's
        _reset(d, (("cover", None), ("retouch_cover", None), ("static_cover_image_path", ""), ("keyframe_graph_list", []),
                   ("lyrics_effects", []), ("extra_info", None)))
        fa = d.get("function_assistant_info")
        if isinstance(fa, dict):
            d["function_assistant_info"] = {k: False if isinstance(v, bool) else [] if isinstance(v, list) else "" if isinstance(v, str) else v
                                            for k, v in fa.items()}
        cc = d.get("canvas_config") if isinstance(d.get("canvas_config"), dict) else {}
        d["canvas_config"] = {**cc, "width": W, "height": H, "ratio": _ratio(W, H)}
        d["fps"] = float(fps)
        self.d, self.M = d, d["materials"]
        self.media_ids = {}                          # kit path -> the media panel entry's id (draft_meta_info.json)
        self.media = []                              # (path, kind, duration us, w, h) for the media panel
        self.size = 0
        self.kf_written = 0

    # ---- helpers
    def path(self, rel):
        return os.path.join(self.kit, *rel.split("/"))

    def shown(self, p):
        """a kit file as the project names it (a material's path, its media panel entry): the kit path, or its copy in `seen`"""
        return fw(os.path.join(self.seen, os.path.relpath(p, self.kit)) if self.seen else p)

    def _media(self, p, kind, dur, w=0, h=0):
        if p not in self.media_ids:
            self.media_ids[p] = str(uuid.uuid4())
            self.media.append((p, kind, dur, w, h))
            try:
                self.size += os.path.getsize(p)
            except OSError:
                pass
        return self.media_ids[p]

    def refs(self, seg_t, speed=1.0):
        """the template clip's side materials, WHITELIST only (FRESH_REFS: what CapCut gives a freshly imported clip / sound), each
        reset to its fresh values: the template's speed curve, background blur, Isolate voice, beat marks ... stay with it, and every
        other kind (transitions, effects, filters, masks, colour grades, loudness, noise reduction, chroma key, corners ...) is left out"""
        out, have_speed = [], False
        for r in seg_t.get("extra_material_refs") or []:
            hit = self.tpl.by_id.get(r)
            if not hit or hit[0] not in KEEP_REF_KINDS:
                continue
            kind, x = hit
            y = copy.deepcopy(x)
            _apply_fresh(y, FRESH_REFS[kind])
            y["id"] = nid()
            if kind == "speeds":
                y["speed"] = float(speed); have_speed = True
            self.M.setdefault(kind, []).append(y)
            out.append(y["id"])
        if abs(speed - 1.0) > 1e-6 and not have_speed:
            y = {"curve_speed": None, "id": nid(), "mode": 0, "speed": float(speed), "type": "speed"}
            self.M.setdefault("speeds", []).append(y)
            out.append(y["id"])
        return out

    def _kf(self, prop, pts):
        """a keyframe list in the template's own format when it has one (else CapCut's usual: linear, values in a list)"""
        kl = copy.deepcopy(self.tpl.kf_list) if self.tpl.kf_list else {"id": "", "keyframe_list": [], "material_id": "", "property_type": ""}
        kl.update(id=nid(), property_type=prop, material_id="")
        rows = []
        for off, v in pts:
            k = copy.deepcopy(self.tpl.kf) if self.tpl.kf else {"curveType": "Line", "graphID": "", "left_control": {"x": 0.0, "y": 0.0},
                                                               "right_control": {"x": 0.0, "y": 0.0}, "id": "", "time_offset": 0, "values": []}
            k.update(id=nid(), time_offset=int(off), values=[round(float(v), 6)])
            _reset(k, (("curveType", "Line"), ("graphID", ""), ("left_control", {"x": 0.0, "y": 0.0}), ("right_control", {"x": 0.0, "y": 0.0})))
            rows.append(k)
        kl["keyframe_list"] = rows
        self.kf_written += len(rows)
        return kl

    def frames(self, t0, t1, min_one=False):
        """(start, end) in microseconds on the project's frame grid, the way CapCut writes them (frame x 1e6 // fps)"""
        F0, F1 = int(round(t0 * self.fps + 1e-6)), int(round(t1 * self.fps + 1e-6))      # the frames Premiere's export uses
        if min_one:
            F1 = max(F1, F0 + 1)
        return F0 * US // self.fps, F1 * US // self.fps

    def tol(self):
        """how far a keyframe may sit outside its clip and still belong to it: the clip's ends are snapped to the frame grid (up to half
        a frame in or out), the model's keyframes are not - a fade's 'off' at the cue's own end must not be lost"""
        return US // self.fps + 1000

    @staticmethod
    def _offsets(keys, t0_us, dur_us, conv, tol=1000):
        """[(seconds, value)] -> [(microseconds into the clip, value)]: a key up to tol before the start / after the end lands on it"""
        out = []
        for t, v in keys or []:
            off = int(round(t * US)) - t0_us
            if -tol <= off <= dur_us + tol:
                off = max(0, min(dur_us, off))
                if out and out[-1][0] == off:
                    out[-1] = (off, conv(v))
                else:
                    out.append((off, conv(v)))
        return out

    # ---- video
    def video_seg(self, c):
        p = self.path(c["file"])
        info = PR.probe(p) or {}
        v = info.get("v") or {}
        sw, sh = v.get("w") or self.W, v.get("h") or self.H
        still = bool(info.get("still"))
        mdur = PHOTO_US if still else int(round((v.get("dur") or info.get("dur") or 0) * US))
        sp = float(c.get("speed", 1.0))
        st, en = self.frames(c["t0"], c["t1"])
        if en <= st:
            return None
        a = max(0, int(round((c["a"] + (st / US - c["t0"]) * sp) * US)))
        sd = int(round((en - st) * sp))
        if not still and a + sd > mdur:              # rounding: give the last microseconds back rather than run past the media
            sd = mdur - a
            en = st + int(sd / sp)
            if sd <= 0 or en <= st:
                return None
        m = copy.deepcopy(self.tpl.vmat)
        _clean_vmat(m)
        m.update(id=nid(), path=self.shown(p), material_name=os.path.basename(p), duration=mdur, width=sw, height=sh,
                 has_audio=bool(info.get("a")) and not still, type="photo" if still else "video")
        mid = self._media(p, "photo" if still else "video", mdur, sw, sh)
        if "local_material_id" in m:
            m["local_material_id"] = mid
        self.M.setdefault("videos", []).append(m)
        s = copy.deepcopy(self.tpl.vseg)
        _clean_seg(s)
        s.update(id=nid(), material_id=m["id"], extra_material_refs=self.refs(self.tpl.vseg, sp), volume=0.0, last_nonzero_volume=1.0,
                 source_timerange={"start": 0 if still else a, "duration": (en - st) if still else sd},
                 target_timerange={"start": st, "duration": en - st})
        if "speed" in s or abs(sp - 1) > 1e-6:
            s["speed"] = sp
        # framing: CapCut's scale 1.0 = the clip fitted inside the canvas; position in half-canvas units, y up
        fit = min(self.W / sw, self.H / sh)
        k = (c["scale"] / 100.0) if c.get("scale") is not None else max(self.W / sw, self.H / sh)
        cx, cy = c.get("center") or (0.0, 0.0)
        sc = lambda pct: round(pct / 100.0 / fit, 6)
        px = lambda h: round(h * sw / (self.W / 2), 6)
        py = lambda vv: round(-vv * sh / (self.H / 2), 6)
        if isinstance(s.get("clip"), dict):
            s["clip"]["scale"] = {"x": round(k / fit, 6), "y": round(k / fit, 6)}
            s["clip"]["transform"] = {"x": px(cx), "y": py(cy)}
        if c.get("blend") == "screen":               # Fast export's light leaks / film burns (SCREEN_ENTRY)
            s["extra_material_refs"].append(self.screen())
        # opacity (Fast export's leaks fading in and out: [(seconds, 0-100 %)]): the first value on the clip, the fade as keyframes
        ok = self._offsets(c.get("okeys"), st, en - st, lambda o: round(max(0.0, min(100.0, float(o))) / 100.0, 6), self.tol())
        if ok and isinstance(s.get("clip"), dict):  # no keyframes to carry the fade (a template without them): its fullest value, never
            s["clip"]["alpha"] = ok[0][1] if self.tpl.has_kf and len(ok) >= 2 else max(v for _, v in ok)   # a fade-in's 0 (an invisible leak)
        if self.tpl.has_kf and (c.get("skeys") or c.get("ckeys") or len(ok) >= 2):
            kl = []
            sk = self._offsets(c.get("skeys"), st, en - st, sc, self.tol())
            ck = self._offsets(c.get("ckeys"), st, en - st, lambda hv: hv, self.tol())
            if len(sk) >= 2:
                kl += [self._kf("KFTypeScaleX", sk), self._kf("KFTypeScaleY", sk)]
            if len(ck) >= 2:
                kl += [self._kf("KFTypePositionX", [(o, px(hv[0])) for o, hv in ck]), self._kf("KFTypePositionY", [(o, py(hv[1])) for o, hv in ck])]
            if len(ok) >= 2:
                kl.append(self._kf("KFTypeAlpha", ok))
            s["common_keyframes"] = kl
        return s

    def screen(self):
        """a Screen blend for one clip (SCREEN_ENTRY, its own id): the id for the clip's extra_material_refs"""
        e = dict(copy.deepcopy(SCREEN_ENTRY), id=nid())
        self.M.setdefault("effects", []).append(e)
        return e["id"]

    # ---- audio
    def audio_seg(self, c):
        p = self.path(c["file"])
        info = PR.probe(p) or {}
        mdur = int(round((info.get("dur") or 0) * US))
        st, en = self.frames(c["t0"], c["t1"], min_one=True)
        a = max(0, int(round((c["a"] + (st / US - c["t0"])) * US)))
        dur = min(en - st, mdur - a)
        if dur <= 0 or mdur <= 0:
            return None
        m = copy.deepcopy(self.tpl.amat)
        _clean_amat(m)
        m.update(id=nid(), path=self.shown(p), name=os.path.basename(p), duration=mdur)
        if self.tpl.amat.get("music_id"):            # CapCut 9.6 gives every imported sound its own one
            m["music_id"] = str(uuid.uuid4())
        mid = self._media(p, "music", mdur)
        if "local_material_id" in m:
            m["local_material_id"] = mid
        self.M.setdefault("audios", []).append(m)
        lin = lambda db: 0.0 if db == "off" else round(min(MAX_VOL, 10 ** (float(db) / 20)), 6)
        level = lin(c.get("db", 0.0))
        on = c.get("enabled", True)
        s = copy.deepcopy(self.tpl.aseg)
        _clean_seg(s, video=False)
        s.update(id=nid(), material_id=m["id"], extra_material_refs=self.refs(self.tpl.aseg, 1.0),
                 volume=level if on else 0.0, last_nonzero_volume=level if level > 0 else 1.0,
                 source_timerange={"start": a, "duration": dur}, target_timerange={"start": st, "duration": dur})
        if on and self.tpl.has_kf and c.get("keys"):
            ks = self._offsets(c["keys"], st, dur, lin, self.tol())
            if ks and ks[0][0] > 0:
                ks.insert(0, (0, level))
            if len(ks) >= 2:
                s["common_keyframes"] = [self._kf("KFTypeVolume", ks)]
        return s

    def track(self, ttype, segs, name):
        """a track like the template's (its flag kept: CapCut 9.6 puts clips on a flag-2 track), never muted / hidden / locked"""
        t = copy.deepcopy(self.tpl.vtrack if ttype == "video" else self.tpl.atrack)
        t.update(id=nid(), segments=segs, type=ttype, name=name, is_default_name=False)
        _reset(t, (("attribute", 0),))
        return t

    def assemble(self, vtracks, atracks):
        """the template's empty leading track(s) + ours; every segment's render_index = its track's place among the tracks of its
        kind, track_render_index = its track's place in the list (as CapCut writes them)"""
        pre = []
        for t in self.tpl.pre_tracks:
            x = copy.deepcopy(t)
            x["id"] = nid()
            pre.append(x)
        tracks = pre + vtracks + atracks
        nv = na = 0
        for i, t in enumerate(tracks):
            k = nv if t["type"] == "video" else na
            for s in t["segments"]:
                if self.tpl.has_ri:
                    s["render_index"] = k
                if self.tpl.has_tri:
                    s["track_render_index"] = i
            if t["type"] == "video":
                nv += 1
            else:
                na += 1
        return tracks


def _short_lane(name, clips):
    """a CapCut track name: the Premiere lane name without its "(switched off)" note - "(muted)" when every clip is at volume 0"""
    off = bool(clips) and all(not c.get("enabled", True) for c in clips)
    n = re.sub(r"\s*\((?:reference, |alone, )?switched off\)", "", name).strip()
    return n + (" (muted)" if off else "")


# ------------------------------------------------------------------ the kit
def _sound_only(src, work):
    """an audio-only file of a video file the sound tracks use (a CapCut audio clip reads an audio file)"""
    os.makedirs(work, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", os.path.splitext(os.path.basename(src))[0]).strip("-")[:60] or "sound"
    for ext, codec in ((".m4a", ["-c:a", "copy"]), (".wav", ["-c:a", "pcm_s16le"])):
        dst = os.path.join(work, f"sound-of-{stem}-{zlib.crc32(os.path.abspath(src).encode()) % 10**6}{ext}")
        if os.path.isfile(dst):
            return dst
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-map", "0:a:0", *codec, dst], capture_output=True, text=True)
        if not r.returncode and os.path.isfile(dst) and (PR.probe(dst) or {}).get("a"):
            return dst
    return src


def _can_link(folder):
    a = os.path.join(folder, f".linktest-{uuid.uuid4().hex[:6]}")
    b = a + "-2"
    try:
        open(a, "wb").close()
        os.link(a, b)
        return True
    except OSError:
        return False
    finally:
        for p in (a, b):
            try:
                os.remove(p)
            except OSError:
                pass


def _clone(src, dst):
    """dst = src at no extra disk where the drive allows it: on a Mac an APFS clone (clonefile: a file of its own sharing src's data,
    so what CapCut opens is never a second name of a file outside its folders), else a hard link, else a copy"""
    if sys.platform == "darwin":
        try:
            import ctypes
            f = ctypes.CDLL(None, use_errno=True).clonefile
            f.argtypes, f.restype = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int), ctypes.c_int
            if f(os.fsencode(src), os.fsencode(dst), 0) == 0:
                return
        except (OSError, AttributeError):
            pass
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _carry_media(D, dst):
    """media_inside: every file the project plays (D.media - the kit's clips, sounds, pictures and the finished video) into the new
    project's own folder dst (<tmp>/Resources/rona_kit, the kit's media/ audio/ layout kept); the project's paths already name them
    there (Draft.shown). A real copy only where the drive cannot clone / hard-link (the studio on another drive than CapCut's
    projects) - refused in plain words when the disk cannot hold it, before anything is copied. Returns the bytes copied."""
    os.makedirs(dst, exist_ok=True)
    files = [p for p, *_ in D.media]
    linkable, dev = _can_link(dst), os.stat(dst).st_dev
    need = sum(os.path.getsize(p) for p in files if not linkable or os.stat(p).st_dev != dev)
    free = shutil.disk_usage(dst).free
    if need and free < need + 500 * 2**20:
        size = lambda n: f"{n / 2**30:.1f} GB" if n >= 2**30 else f"{n / 2**20:.0f} MB"
        raise CapCutError("disk", f"not enough free disk space for the CapCut project: CapCut for Mac only reads its own folders, so the "
                                  f"project carries its own copy of its clips, and {size(need)} must be copied (your studio folder is on "
                                  f"another drive than CapCut's projects) - {size(free)} is free.")
    for p in files:
        q = os.path.join(dst, os.path.relpath(p, D.kit))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        _clone(p, q)
    return need


def _kit_name(kits, name):
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()).strip("-")[:60] or "project"
    n, k = base, 2
    while os.path.exists(os.path.join(kits, n)):
        n = f"{base}-{k}"; k += 1
    return os.path.join(kits, n)


_WORDS = ((r"Scale / Center keyframes", "Scale / Position keyframes"), (r"add a Lumetri Color look in Premiere", "add an Adjust / Filter look in CapCut"),
          (r"switch it on and mute the others", "raise its volume and mute the others"), (r"switched off", "muted (volume 0)"),
          (r"\bPremiere( Pro)?\b", "CapCut"))


def for_capcut(text):
    """a note of the shared model (written for Premiere) in CapCut's words"""
    for a, b in _WORDS:
        text = re.sub(a, b, text)
    return text


def _tc(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def open_steps():
    """the READ_ME's steps 2-3 (Open in CapCut and Fast export): where CapCut reads the clips from - this kit (Windows), or the
    project's own copy (CapCut for Mac: media_inside)"""
    if media_inside():
        return ("  2. The project carries its own copy of every clip, inside CapCut's projects folder (CapCut for Mac only reads its own\n"
                "     folders). This folder keeps the same files for you, with the captions, credits and markers - CapCut does not need it.\n"
                "  3. A clip still shows red: tell Claude, with a screenshot.")
    return ("  2. CapCut reads every clip of the project from THIS folder: keep it where it is - do not move, rename or delete it.\n"
            "  3. A clip shows red / \"Media not found\": click it, choose Link media, and pick the file it names in this folder's media or audio\n"
            "     folder. CapCut then finds the other files by itself.")


def readme(ctx, vtracks, vrows, arows, name, tpl, kf, final_rel, extra, notes):
    cg = PR.captions_advice(ctx, vtracks, "capcut")
    vol = ("Every volume is set to the level it has in your finished video (measured on it)" if ctx.master is not None or ctx.gain else
           "Every volume is set to the level of the mix")
    mac_note = (" (your CapCut for Mac saves its projects its own way: this project is written the way your Mac project is, not yet "
                "tested in CapCut for Mac itself)") if tpl.mac else ""
    cam = ("The push-ins, punch-ins, zooms and pans are on the clips as keyframes (Scale and Position)." if kf else
           "No zoom or pan keyframes are on the clips" + (": your template project's CapCut format has none (each clip shows the framing it "
                                                          "starts with)." if not tpl.has_kf else " (this video has none)."))
    return f"""{ctx.job.title} - CapCut project "{name}"
{'=' * 60}

OPEN IT IN CAPCUT
  1. Open CapCut (desktop). Your project is under Projects: "{name}". Open it.
{open_steps()}
  Made for CapCut desktop on Windows and Mac, in the file format of your own CapCut project "{tpl.name}". The workflow it follows was
  tested by its author with CapCut 9.6 on Windows{mac_note}; CapCut versions that encrypt their project files are refused.

WHAT IS ON EACH TRACK (in CapCut: the video tracks, then the audio tracks)
{chr(10).join(f"  {k}  {n}" + ("" if c else "  (empty - not in the project)") for k, n, c in vrows)}
{chr(10).join(f"  {k}  {n}" for k, n in arows)}
  Muted tracks hold their clips at volume 0: select the clips and raise Volume to hear them.

CAPTIONS AND GRAPHICS
{chr(10).join('  ' + x for x in cg)}

GOOD TO KNOW
  - Your finished video is in CapCut's media panel and in media/{os.path.basename(final_rel)}: drag it onto a track above the others to
    compare, then delete it.
  - {cam}
  - {vol}. Every video clip is muted (volume 0): the sound is on the audio tracks.
  - markers.txt lists every text, number, graphic and chapter moment with its time.
{''.join(f'  - {x}{chr(10)}' for x in extra + notes)}
LICENCES
  The footage, music and sounds in this folder are for YOUR videos only: do not share or sell them as files.
  CREDITS.txt lists what needs a credit in your video description.
"""


# ------------------------------------------------------------------ the export
def check(drafts=None, template=None):
    """what the page / console shows before a build: CapCut found, running, the template it would use (or why none)"""
    root, where = (drafts, "given") if drafts else locate()
    out = {"root": root, "root_from": where, "found": bool(root) and os.path.isdir(root), "running": False, "template": None, "reason": None,
           "templates": [], "notes": [x for x in (drafts_note(where),) if x]}
    if not out["found"]:
        out["reason"] = "no_capcut"
        try:
            _need_capcut(root)
        except CapCutError as e:
            out["error"] = str(e)
        return out
    out["running"] = capcut_running()
    out["templates"] = [{"folder": os.path.basename(f), "name": _draft_name(f), "ok": ok, "reason": r} for f, _, ok, r in list_templates(root)]
    try:
        t = pick_template(root, template)
        out["template"], out["template_file"] = t.name, t.main_name
    except CapCutError as e:
        out["reason"] = e.code
        out["error"] = str(e)
    return out


def export(target, name=None, template=None, drafts=None, again=False, progress=None, quiet=False):
    """make the CapCut project (+ its kit). progress(pct, words). Returns the kit manifest (kit.json + "existing": True when the video's
    project was already in CapCut and `again` was not asked)."""
    say = (lambda *a: None) if quiet else (lambda *a: print("[capcut]", *a, flush=True))
    prog = progress or (lambda p, w: None)
    t_start = time.time()
    job = PR.Job(target)
    PR._creator_guard(job.slug, job.video)            # (another creator's gameplay only in a video that allows it - never an old render)
    root, where = (drafts, "given") if drafts else locate()
    if not again and not name:
        m = latest(job, root)
        if m:
            say(f'already in CapCut: Projects -> "{m["name"]}" (kit {m["kit"]}) - --again makes another copy')
            return dict(m, existing=True)
    prog(1, "checking CapCut")
    _need_capcut(root)
    tpl = pick_template(root, template)
    _, store = _store(root)
    nm = pick_name(root, store, name, job.title)
    os.makedirs(kits_dir(job), exist_ok=True)
    with PR._Lock(os.path.join(kits_dir(job), "_build"), prog, what="CapCut project"):
        if not again and not name:
            m = latest(job, root)                    # the other build of this video may just have made it
            if m:
                return dict(m, existing=True)
        say(f'format template: "{tpl.name}" ({os.path.basename(tpl.folder)}), CapCut {tpl.last_app or "?"} (format {tpl.version or "?"})'
            + (" - CapCut for Mac's layout (draft_info.json)" if tpl.mac else ""))
        ctx, vtracks, alanes, marks = PR.build_model(job, prog, say)
        kit = _kit_name(kits_dir(job), nm)
        os.makedirs(kit)
        try:
            return _build(job, ctx, vtracks, alanes, marks, root, tpl, nm, kit, prog, say, t_start, where)
        except BaseException:
            m = PR._j(os.path.join(kit, "kit.json")) or {}
            if m.get("state") != "done":
                shutil.rmtree(kit, ignore_errors=True)
            raise


def preflight(drafts=None, template=None):
    """everything a build needs from CapCut, checked BEFORE a long job (Fast export renders its graphics first): (root, where, template).
    CapCutError in plain words: no CapCut, CapCut open, no project of the member's own to copy the format from, an encrypting CapCut"""
    root, where = (drafts, "given") if drafts else locate()
    _need_capcut(root)
    return root, where, pick_template(root, template)


def export_model(job, ctx, vtracks, alanes, marks, labels, readme_fn, kit_info=None, name=None, template=None, drafts=None,
                 progress=None, quiet=False, default_name=None):
    """a CapCut project of a model made WITHOUT a finished video (Fast export: studio/fastexport.py build_model - V1 the clean clips
    with the camera, V2 the light leaks with the Screen blend and opacity keys, V3 the transparent graphics, V4 the vignette, the
    mastered mix + the muted stems). job: slug-like (P, rel, title); labels: each video track's CapCut name; readme_fn: the READ_ME
    (called as readme_fn(ctx, vtracks, vrows, arows, name, tpl, keyframes written, extra, notes) - fastexport.readme_capcut). The kit goes to projects/<slug>/out/capcut/<name>/ like every CapCut kit (free_space.py keeps it while its
    project exists; kits_of never mixes it up with the finished video's: its "video" is the job's rel). Returns kit.json + kit."""
    say = (lambda *a: None) if quiet else (lambda *a: print("[capcut]", *a, flush=True))
    prog = progress or (lambda p, w: None)
    t_start = time.time()
    root, where, tpl = preflight(drafts, template)
    _, store = _store(root)
    nm = pick_name(root, store, name, default_name or job.title)     # the default gets " 2", " 3" when taken; an explicit name is refused
    say(f'format template: "{tpl.name}" ({os.path.basename(tpl.folder)}), CapCut {tpl.last_app or "?"} (format {tpl.version or "?"})'
        + (" - CapCut for Mac's layout (draft_info.json)" if tpl.mac else ""))
    os.makedirs(kits_dir(job), exist_ok=True)
    with PR._Lock(os.path.join(kits_dir(job), "_build"), prog, what="CapCut project"):
        kit = _kit_name(kits_dir(job), nm)
        os.makedirs(kit)
        try:
            return _build(job, ctx, vtracks, alanes, marks, root, tpl, nm, kit, prog, say, t_start, where,
                          fast={"labels": labels, "readme": readme_fn, "kit": dict(kit_info or {})})
        except BaseException:
            m = PR._j(os.path.join(kit, "kit.json")) or {}
            if m.get("state") != "done":
                shutil.rmtree(kit, ignore_errors=True)
            raise


def _build(job, ctx, vtracks, alanes, marks, root, tpl, nm, kit, prog, say, t_start, where=None, fast=None):
    """the kit + the CapCut project. fast (Fast export: no finished video) = {"labels": the CapCut name of each video track, "readme":
    export_model's readme_fn, "kit": extra kit.json fields}; otherwise the finished video goes in the media panel and V1 / V2 are named
    Footage / Graphics"""
    final_folder = os.path.join(root, folder_name(nm))
    same = lambda r: os.path.normcase(os.path.abspath(r or "")) == os.path.normcase(os.path.abspath(root))
    final = None if fast else ctx.final
    stale = [] if fast else [m for m in kits_of(job) if m["exists"] and m.get("changed") and same(m.get("drafts_root"))]
    if fast:
        info, fps = {}, _fps_of({"v": {"fps": ctx.fps}})
        man = {"v": VERSION, "state": "pending", "video": job.rel, **fast.get("kit", {})}
    else:
        info = PR.probe(job.video)
        fps = _fps_of(info)
        st = os.stat(job.video)
        man = {"v": VERSION, "state": "pending", "video": job.rel, "video_mtime": st.st_mtime, "video_size": st.st_size}
    man.update(name=nm, draft_folder=final_folder, drafts_root=root, built=time.strftime("%Y-%m-%d %H:%M:%S"))
    _write(os.path.join(kit, "kit.json"), json.dumps(man, indent=1, ensure_ascii=False))
    # ---- the kit: every file the project reads (hard links), audio as audio files
    prog(40, "putting the clips in the kit")
    vclips = [t["clips"] for t in vtracks]
    allv = [c for cl in vclips for c in cl]
    work = os.path.join(kit, ".work")
    vids = {os.path.abspath(c["src"]) for c in allv} | ({os.path.abspath(final)} if final else set())
    for ln in alanes:
        for i, c in enumerate(ln["clips"]):
            pi = PR.probe(c["src"]) or {}
            if pi.get("v") and not pi.get("still"):  # a video file used for its sound: its sound alone
                ln["clips"][i] = dict(c, src=_sound_only(c["src"], work))
    for sub in ("media", "audio", os.path.join("audio", "sfx")):
        os.makedirs(os.path.join(kit, sub), exist_ok=True)
    M = PR.Media(kit, big=None)                      # never re-cut: a Fast export graphics .mov keeps its transparency
    for c in allv + [c for ln in alanes for c in ln["clips"]] + ([PR.vclip(final, 0.0, ctx.dur, 0.0)] if final else []):
        M.want(c)
    linkable, dev = _can_link(kit), os.stat(kit).st_dev
    need = sum(os.path.getsize(s) for s in M.used if os.path.isfile(s) and (not linkable or os.stat(s).st_dev != dev))
    free = shutil.disk_usage(kit).free
    if need and free < need + 500 * 2**20:                # a hard link costs nothing; a copy (another drive, a disk that cannot link) does
        size = lambda n: f"{n / 2**30:.1f} GB" if n >= 2**30 else f"{n / 2**20:.0f} MB"
        raise CapCutError("disk", f"not enough free disk space for the CapCut kit: {size(need)} of clips must be copied (they are on another "
                                  f"drive, or this drive cannot hard-link them) and {size(free)} is free.")
    sfx_dirs = tuple(os.path.abspath(os.path.join(PR.ROOT, "library", d)) + os.sep for d in ("sfx", "sfx_web", "sfx_local"))
    fx = {os.path.abspath(c["src"]) for ln in alanes if ln["name"].startswith("SFX") for c in ln["clips"]}

    def sub_of(src):
        if src in vids:
            return "media"
        return "audio/sfx" if src.startswith(sfx_dirs) or src in fx else "audio"
    M.collect(sub_of, lambda i, n: prog(40 + int(30 * (i + 1) / max(n, 1)), "putting the clips in the kit"))
    shutil.rmtree(work, ignore_errors=True)
    vclips = [[M.place(c) for c in cl] for cl in vclips]
    allv = [c for cl in vclips for c in cl]
    for ln in alanes:
        ln["clips"] = [M.place(c) for c in ln["clips"]]
    final_rel = M.place(PR.vclip(final, 0.0, ctx.dur, 0.0))["file"] if final else None
    loud = PR.loud_copies(kit, alanes, M)
    PR.probe_all([os.path.join(kit, *c["file"].split("/")) for c in allv] + [os.path.join(kit, *c["file"].split("/")) for ln in alanes
                                                                             for c in ln["clips"]])
    # ---- the CapCut project
    prog(75, "writing the CapCut project")
    _, store = _store(root)
    json_root = _capcut_root(root, store, tpl)          # CapCut for Mac's own spelling of root (its App Store container); Windows: root
    inside = media_inside()                             # CapCut for Mac: the project plays its own copies (<project>/Resources/rona_kit)
    D = Draft(tpl, kit, ctx.w, ctx.h, fps, seen=os.path.join(json_root, folder_name(nm), *INSIDE) if inside else None)
    tracks, vrows, arows = [], [], []
    labels = (fast or {}).get("labels") or ["V1 Footage", "V2 Graphics"]
    for k, (clips, label, long_) in enumerate(zip(vclips, labels, [t["name"] for t in vtracks])):
        segs = [s for s in (D.video_seg(c) for c in clips) if s]
        vrows.append((f"V{k + 1}", long_, bool(segs)))
        for j, tr in enumerate(_split_overlaps(segs) if segs else []):
            tracks.append(D.track("video", tr, label + (f" ({j + 1})" if j else "")))
    na, atracks = 0, []
    for ln in alanes:
        segs = [s for s in (D.audio_seg(c) for c in ln["clips"]) if s]
        if not segs:
            continue
        for j, tr in enumerate(_split_overlaps(segs)):
            na += 1
            nm_ = f"A{na} {_short_lane(ln['name'], ln['clips'])}"
            atracks.append(D.track("audio", tr, nm_))
            off = all(not c.get("enabled", True) for c in ln["clips"]) and "switched off" not in ln["name"]
            arows.append((f"A{na}", ln["name"].replace("switched off", "muted") + (" (muted)" if off else "") + (f" - part {j + 1}" if j else "")))
    if final_rel:
        D._media(os.path.join(kit, *final_rel.split("/")), "video", int(round(((info.get("v") or {}).get("dur") or info["dur"]) * US)),
                 ctx.w, ctx.h)
    total = max(s["target_timerange"]["start"] + s["target_timerange"]["duration"] for t in tracks + atracks for s in t["segments"])
    D.d["tracks"], D.d["duration"] = D.assemble(tracks, atracks), total
    # ---- sidecars in the kit
    plain = [for_capcut(x) for x in ctx.plain]          # the page's yellow lines
    notes = [for_capcut(x) for x in ctx.notes]          # the READ_ME's (+ the CapCut-only lines below)
    extra = []
    if not tpl.has_kf and any(c.get("skeys") or c.get("ckeys") for c in vclips[0]):
        extra.append("Your CapCut version's project format has no keyframes on its clips, so the zooms and pans of your video are not on them.")
    if not tpl.has_kf and any(len(c.get("okeys") or []) >= 2 for cl in vclips for c in cl):
        extra.append("Your CapCut version's project format has no keyframes on its clips, so the light leaks do not fade in and out: each "
                     "shows at its full strength for its whole length.")
    if store is None:
        extra.append("CapCut's project list (root_meta_info.json) was not found: if the project does not show under Projects, restart CapCut.")
    if where == "setting":
        extra.append(f"Your CapCut keeps its projects in {root} (its Draft location setting): the project was made there.")
    if drafts_note(where):                           # Mac: CapCut's settings file not there, its Draft location could not be read
        extra.append(drafts_note(where))
    if inside:
        extra.append("CapCut for Mac only reads its own folders, so this project carries its own copy of every clip inside CapCut's projects "
                     "folder (no extra disk when the studio is on the same drive).")
    if stale:
        extra.append(f'Your earlier CapCut project "{stale[0]["name"]}" reads clips that were made again after it (the video was edited '
                     f'since), so it may show the new clips at its old cuts: use "{nm}" for this version.')
    plain += extra
    if ctx.words or getattr(ctx, "cap_words", None):          # no voice words: the words the short's page shows as captions
        open(os.path.join(kit, "captions.srt"), "w", encoding="utf-8-sig", newline="\r\n").write(PR.captions(ctx.words or ctx.cap_words, ctx.dur,
                                                                                                             plan=PR.caption_plan(ctx)))
    open(os.path.join(kit, "CREDITS.txt"), "w", encoding="utf-8", newline="\r\n").write(PR.credits(ctx))
    open(os.path.join(kit, "markers.txt"), "w", encoding="utf-8", newline="\r\n").write(
        f"Markers of {job.title} (time  what):\n" + "".join(f"{_tc(m['t'])}  {m['name']}\n" for m in marks))
    if fast:
        text = fast["readme"](ctx, vtracks, vrows, arows, nm, tpl, D.kf_written > 0, extra, notes)
    else:
        text = readme(ctx, vtracks, vrows, arows, nm, tpl, D.kf_written > 0, final_rel, extra, notes)
    open(os.path.join(kit, "READ_ME.txt"), "w", encoding="utf-8", newline="\r\n").write(text)
    # ---- the project folder: built next to CapCut's projects, renamed into place, then the project list
    _sweep(root)
    tmp = os.path.join(root, f"{TMP}{uuid.uuid4().hex[:8]}")
    try:
        try:
            os.makedirs(tmp)
        except OSError as e:
            msg = f"CapCut's projects folder cannot be written ({root}): {e}"
            if isinstance(e, PermissionError) and _system() == "Darwin":      # macOS privacy: an external drive / a protected folder
                msg += (" - on a Mac: System Settings -> Privacy & Security -> Files and Folders (for a Draft location on an external "
                        "drive: Removable Volumes) -> allow Terminal (or the app that runs the studio), then try again.")
            raise CapCutError("not_writable", msg) from None
        if inside:                                   # (before the project files: a full disk refuses before anything is written)
            _carry_media(D, os.path.join(tmp, *INSIDE))
        # the cover: a frame of the finished video - Fast export has none: its first clip on V1, half a second in
        first = next((c for c in vclips[0] if not c.get("still")), vclips[0][0] if vclips[0] else None) if fast else None
        cover_from = ((os.path.join(kit, *first["file"].split("/")), first["a"] + min(0.5, (first["t1"] - first["t0"]) / 2)) if first else
                      None) if fast else job.video
        draft_id = _write_project(tmp, final_folder, root, tpl, D, ctx, nm, cover_from, json_root)
        prog(92, "adding it to CapCut's project list")
        with PR._Lock(os.path.join(PR.PROJ, ".capcut_list"), prog, wait=300, what="CapCut project"):
            if capcut_running():
                raise CapCutError("running", for_system(RUNNING_LATE))
            rp, store = _store(root)
            if taken(root, store, nm):
                raise CapCutError("name_taken", f'a CapCut project called "{nm}" was made meanwhile - try again with another name.')
            os.rename(tmp, final_folder)
            try:
                _add_to_list(rp, store, root, tpl, final_folder, draft_id, nm, total, D.size, json_root)
            except BaseException:
                shutil.rmtree(final_folder, ignore_errors=True)
                raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    files = sorted({c["file"] for c in allv} | {c["file"] for ln in alanes for c in ln["clips"]} | ({final_rel} if final_rel else set()))
    man.update(state="done", draft_id=draft_id, template=tpl.name, template_folder=os.path.basename(tpl.folder), drafts_from=where,
               template_version=tpl.version, template_app=tpl.last_app, title=job.title, engine=ctx.engine, size=[ctx.w, ctx.h], fps=fps,
               duration=round(total / US, 3), seconds=round(time.time() - t_start, 1), keyframes=D.kf_written, v1=ctx.v1_kind,
               sound_pass=getattr(ctx, "sd", None), plain=plain, notes=notes, loud_copies=loud, missing_sfx=getattr(ctx, "missing_sfx", []),
               markers=len(marks), final=final_rel, **({"inside": fw(D.seen)} if inside else {}),
               tracks={"video": [{"name": t["name"], "clips": len(t["segments"])} for t in tracks],
                       "audio": [{"name": t["name"], "clips": len(t["segments"])} for t in atracks]},
               bytes=D.size, files=files, media_stat=_stat_files(kit, files))
    _write(os.path.join(kit, "kit.json"), json.dumps(man, indent=1, ensure_ascii=False))
    prog(100, "ready")
    say(f'done: CapCut -> Projects -> "{nm}"  ({man["seconds"]} s) | kit {kit}')
    for t in man["tracks"]["video"] + man["tracks"]["audio"]:
        say(f"  {t['clips']:4d} clips  {t['name']}")
    for x in plain:
        say("  note:", x)
    return dict(man, kit=kit, exists=True, fresh=True)


def _sweep(root):
    """an interrupted build's leftovers in CapCut's projects folder (> 1 h old): our temp project folders and temp project lists"""
    try:
        for e in os.listdir(root):
            p = os.path.join(root, e)
            if (e.startswith(TMP) or e.startswith("root_meta_info.json.rona-")) and time.time() - os.path.getmtime(p) > 3600:
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    except OSError:
        pass


def _cover_name(tpl):
    """the cover's file name: the template's own (draft_meta_info.json draft_cover, a bare file name) - else draft_cover.jpg"""
    c = str(tpl.meta.get("draft_cover") or "")
    return c if re.fullmatch(r"[\w .-]{1,80}\.(?:jpe?g|png)", c, re.I) and not c.startswith(".") else "draft_cover.jpg"


def _write_project(tmp, final_folder, root, tpl, D, ctx, nm, video, json_root=None):
    """the project files into tmp (named as if already at final_folder): the timeline file under the template's own name(s) -
    draft_content.json (Windows), draft_info.json (CapCut for Mac), both when the template has both -, the side files, the cover,
    Timelines/ (the same names), draft_meta_info.json. Never the template's draft*.bak / template*.tmp / draft_virtual_store.json: CapCut
    rebuilds them (a template-2.tmp would hold the template's timeline, and CapCut 8.7+ may prefer it). json_root: root as CapCut spells
    it (_capcut_root) - the folder named in draft_meta_info.json; the files are written through tmp / root. Returns the draft id."""
    json_root = json_root or root
    now = int(time.time() * US)
    js = _dump(D.d)
    for n in tpl.main_names:
        _write(os.path.join(tmp, n), js)
    old_ids = {str(tpl.content.get("id") or "")} | {str((tpl.project or {}).get("main_timeline_id") or "")}
    old_ids.discard("")
    for f in COPY_FILES:
        src = os.path.join(tpl.folder, f)
        if not os.path.isfile(src):
            continue
        if f == "timeline_layout.json":              # it names the template's timeline: ours instead
            try:
                txt = open(src, encoding="utf-8").read()
                json.loads(txt)
                for o in old_ids:
                    txt = txt.replace(o, D.d["id"])
                _write(os.path.join(tmp, f), txt)
                continue
            except (OSError, ValueError):
                pass
        shutil.copy2(src, os.path.join(tmp, f))
    cover_name = _cover_name(tpl)
    cover = os.path.join(tmp, cover_name)
    vf = "scale=640:-2" if ctx.w >= ctx.h else "scale=-2:640"
    src, at = video if isinstance(video, tuple) else (video, min(40.0, ctx.dur / 2))     # (file, seconds): Fast export's first clip
    if src:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", src, "-frames:v", "1", "-vf", vf, cover], capture_output=True)
    if tpl.project is not None:                      # CapCut 9.x keeps a copy per timeline (CapCut for Mac 9.2.8+ reads that one)
        tl = os.path.join(tmp, "Timelines", D.d["id"])
        os.makedirs(tl)
        for n in tpl.main_names:
            _write(os.path.join(tl, n), js)
        if os.path.isfile(cover):
            shutil.copy2(cover, os.path.join(tl, cover_name))
        pj = copy.deepcopy(tpl.project)
        pj.update(id=nid(), main_timeline_id=D.d["id"], create_time=now, update_time=now)
        e0 = next((x for x in pj.get("timelines") or [] if isinstance(x, dict)), None)
        e = copy.deepcopy(e0) if e0 else {}
        e.update(create_time=now, id=D.d["id"], is_marked_delete=False, name=tpl.timeline_name, update_time=now)
        pj["timelines"] = [e]
        _write(os.path.join(tmp, "Timelines", "project.json"), _dump(pj))
    meta = copy.deepcopy(tpl.meta)
    draft_id = nid()
    groups = []
    # the media panel (group type 0): CapCut for Mac decides from it whether a clip's file is there. Its entry is copied from the
    # template's own type-0 entry - only one that has file_Path (else the template's own clip path would stay in every copy) -, else
    # MEDIA_ENTRY; a list without a type-0 group gets one
    g0 = [g for g in meta.get("draft_materials") or [] if isinstance(g, dict) and g.get("type") == 0]
    ent_t = next((e for g in g0 for e in g.get("value") or [] if isinstance(e, dict) and "file_Path" in e), None) or MEDIA_ENTRY
    if isinstance(meta.get("draft_materials"), list) and not g0:
        meta["draft_materials"].insert(0, {"type": 0, "value": []})
    for g in meta.get("draft_materials") or []:
        if not isinstance(g, dict):
            continue
        g = copy.deepcopy(g)
        g["value"] = []
        if g.get("type") == 0 and isinstance(ent_t, dict):
            for p, kind, du, w, h in D.media:
                e = copy.deepcopy(ent_t)
                e.update(id=D.media_ids[p], file_Path=D.shown(p), duration=du, metetype=kind, create_time=now // US, import_time=now // US,
                         import_time_ms=now, width=w, height=h, roughcut_time_range={"duration": du, "start": 0})
                _reset(e, (("extra_info", os.path.basename(p)), ("md5", ""), ("sub_time_range", {"duration": -1, "start": -1}),
                           ("item_source", 1)))
                g["value"].append(e)
        groups.append(g)
    meta.update(draft_materials=groups, draft_fold_path=fw(os.path.join(json_root, os.path.basename(final_folder))), draft_id=draft_id,
                draft_name=nm, draft_root_path=meta.get("draft_root_path") or json_root, tm_duration=D.d["duration"], tm_draft_create=now,
                tm_draft_modified=now)
    meta["draft_timeline_materials_size" if "draft_timeline_materials_size" in meta else "draft_timeline_materials_size_"] = D.size
    _uncloud(meta)
    _write(os.path.join(tmp, "draft_meta_info.json"), _dump(meta))
    return draft_id


def _add_to_list(rp, store, root, tpl, final_folder, draft_id, nm, total, size, json_root=None):
    """root_meta_info.json: a backup copy first, then the new entry (copied from the template's) on top, draft_ids + 1 - written to a
    temp file and swapped in, so the list is never half-written. json_root: root as CapCut spells it (_capcut_root) - the entry's paths
    are spelled from it, like CapCut's own entries next to it"""
    if store is None:
        return
    json_root = json_root or root
    shutil.copy2(rp, rp + f".bak_{int(time.time())}")
    st = store.setdefault("all_draft_store", [])
    base = next((x for x in st if isinstance(x, dict) and fw(x.get("draft_fold_path", "")).rstrip("/") == fw(tpl.folder).rstrip("/")), None)
    if base is None and _system() == "Darwin":       # APFS: case-insensitive, and a copy from an HFS+ disk may keep decomposed accents;
        keys = {_mac_key(tpl.folder), _mac_key(os.path.join(json_root, os.path.basename(tpl.folder)))}   # + CapCut's own spelling
        base = next((x for x in st if isinstance(x, dict) and _mac_key(x.get("draft_fold_path", "")) in keys), None)
    if base is None:
        base = next((x for x in st if isinstance(x, dict)), {})
    # the timeline file the entry names: the template entry's own file name when the new project has it (draft_content.json on Windows,
    # draft_info.json on CapCut for Mac), else the one read from the template
    jf = fw(base.get("draft_json_file") or "").rsplit("/", 1)[-1]
    jf = jf if jf in tpl.main_names else tpl.main_name
    now = int(time.time() * US)
    e = copy.deepcopy(base)
    folder = os.path.join(json_root, os.path.basename(final_folder))    # Windows / the same spelling: final_folder itself
    e.update(draft_cover=fw(os.path.join(folder, _cover_name(tpl))), draft_fold_path=fw(folder), draft_id=draft_id,
             draft_json_file=fw(os.path.join(folder, jf)), draft_name=nm,
             draft_root_path=base.get("draft_root_path") or json_root, tm_draft_create=now, tm_draft_modified=now, tm_duration=total,
             draft_timeline_materials_size=size)
    _uncloud(e)
    st.insert(0, e)
    if isinstance(store.get("draft_ids"), int):
        store["draft_ids"] += 1
    tmp = rp + f".rona-{uuid.uuid4().hex[:6]}"
    _write(tmp, _dump(store))
    os.replace(tmp, rp)


if __name__ == "__main__":
    import argparse
    from studio.progress import live_output
    live_output()                                    # a title / project name with an emoji never crashes a cp1252 console
    ap = argparse.ArgumentParser(description="Make a CapCut desktop project of a finished video (on this computer).")
    ap.add_argument("target", nargs="?", help="<slug>, <slug>:<clip id> or projects/<slug>/out/<video>.mp4")
    ap.add_argument("name", nargs="?", help="the project's name in CapCut (default: the video's title)")
    ap.add_argument("--template", help="which of your CapCut projects to copy the format from (folder name or its name in CapCut)")
    ap.add_argument("--drafts", help="CapCut's projects folder (default: CapCut's own folder on this system)")
    ap.add_argument("--again", action="store_true", help="make another copy even when this video is already in CapCut")
    ap.add_argument("--check", action="store_true", help="CapCut found? running? which projects can be the template?")
    a = ap.parse_args()
    if a.check or not a.target:
        r = check(a.drafts, a.template)
        why = {"setting": "CapCut's Draft location setting", "default": "CapCut's default folder", "env": "RONA_CAPCUT_DRAFTS",
               "given": "--drafts", "container": "CapCut's default folder inside its App Store container (the Mac App Store build)"
               }.get(r["root_from"], "")
        print(f"[capcut] projects folder: {r['root']} ({'found' if r['found'] else 'NOT FOUND'}" + (f", from {why})" if why else ")")
              + ("  - CapCut is OPEN" if r["running"] else ""))
        for t in r["templates"]:
            print(f"  {'ok ' if t['ok'] else '-- '} {t['name']}" + (f"  ({t['reason']})" if not t["ok"] else ""))
        print(f"[capcut] format template: {r['template']}" + (" (CapCut for Mac's layout: draft_info.json)" if r.get("template_file") ==
                                                               "draft_info.json" else "")
              if r["template"] else f"[capcut] {r.get('error') or 'no CapCut here'}")
        for x in r.get("notes") or []:
            print(f"[capcut] note: {x}")
        sys.exit(0)
    try:
        export(a.target, a.name, a.template, a.drafts, again=a.again)
    except PR.ExportError as e:
        sys.exit(f"[capcut] {e}")
