# """
# Node 1: Audio Extraction
# Supports YouTube URLs (including Shorts), YouTube short links, and local files.
# Logic preserved from test_step1.py.
# """

# import os
# import shutil
# import subprocess
# import sys
# from pathlib import Path

# from app.state import DubbingState


# def _find_exe(name: str) -> str:
#     """Find an executable, checking both PATH and common Windows install dirs."""
#     # Check PATH first
#     found = shutil.which(name)
#     if found:
#         return found
#     # Common locations ffmpeg is installed to on Windows
#     candidates = [
#         rf"C:\ffmpeg\bin\{name}.exe",
#         rf"C:\Program Files\ffmpeg\bin\{name}.exe",
#         rf"C:\tools\ffmpeg\bin\{name}.exe",
#     ]
#     for c in candidates:
#         if os.path.exists(c):
#             return c
#     raise FileNotFoundError(
#         f"'{name}' not found on PATH. "
#         f"Please install it and ensure it is on your system PATH.\n"
#         f"Download: https://www.gyan.dev/ffmpeg/builds/"
#     )


# # ============================================
# # YOUTUBE DOWNLOAD
# # ============================================
# def download_youtube_video(url: str) -> str:
#     """
#     Download a YouTube video (any URL format incl. Shorts) via yt-dlp.
#     Uses `sys.executable -m yt_dlp` so it works even when yt-dlp isn't
#     on the system PATH (it was installed as a Python package into this venv).
#     """
#     print(f"  📥 Downloading YouTube video: {url}")

#     os.makedirs("inputs", exist_ok=True)
#     output_path = "inputs/youtube_video.mp4"

#     # Use the current Python interpreter to call yt_dlp as a module.
#     # This avoids PATH issues on Windows where the yt-dlp binary may not
#     # be registered but the Python package is available.
#     cmd = [
#         sys.executable, "-m", "yt_dlp",
#         "-f", "best[ext=mp4]/best",
#         "-o", output_path,
#         "--quiet",
#         "--no-warnings",
#         url,
#     ]

#     try:
#         result = subprocess.run(cmd, check=True, capture_output=True)
#         if not os.path.exists(output_path):
#             raise RuntimeError("yt-dlp ran but output file was not created")
#         print(f"  ✅ Video downloaded: {output_path}")
#         return output_path
#     except subprocess.CalledProcessError as e:
#         stderr = e.stderr.decode(errors="replace").strip()
#         raise RuntimeError(f"yt-dlp download failed: {stderr}") from e


# # ============================================
# # PATH RESOLUTION
# # ============================================
# def resolve_video_path(user_input: str) -> str:
#     """
#     Resolve user input to a local video path.
#     Handles:
#       - YouTube URLs (http/https) — incl. youtu.be, Shorts, etc.
#       - Absolute local paths
#       - Paths relative to inputs/
#     """
#     # YouTube / internet URL
#     if user_input.startswith(("http://", "https://")):
#         return download_youtube_video(user_input)

#     # Absolute or relative path that already exists
#     if os.path.exists(user_input):
#         print(f"  📂 Local file detected: {user_input}")
#         return user_input

#     # Check inside inputs/
#     in_inputs = os.path.join("inputs", user_input)
#     if os.path.exists(in_inputs):
#         print(f"  📂 Found in inputs/: {in_inputs}")
#         return in_inputs

#     raise FileNotFoundError(
#         f"Cannot resolve video path: '{user_input}'. "
#         "Expected a YouTube URL, an absolute path, or a filename inside inputs/."
#     )


# # ============================================
# # AUDIO EXTRACTION
# # ============================================
# def extract_audio(video_path: str) -> str:
#     """Extract audio from a local video file using ffmpeg."""
#     if not os.path.exists(video_path):
#         raise FileNotFoundError(f"Video not found: {video_path}")

#     audio_path = "temp/test_video_audio.wav"
#     os.makedirs("temp", exist_ok=True)

#     print(f"  🎵 Extracting audio from: {video_path}")

#     ffmpeg = _find_exe("ffmpeg")
#     cmd = [
#         ffmpeg,
#         "-i", video_path,
#         "-q:a", "0",
#         "-map", "a",
#         audio_path,
#         "-y",
#         "-loglevel", "quiet",
#     ]

#     try:
#         subprocess.run(cmd, check=True, capture_output=True)
#         size_kb = os.path.getsize(audio_path) / 1024
#         print(f"  ✅ Audio extracted → {audio_path} ({size_kb:.1f} KB)")
#         return audio_path
#     except subprocess.CalledProcessError as e:
#         stderr = e.stderr.decode(errors="replace").strip()
#         raise RuntimeError(f"ffmpeg audio extraction failed: {stderr}") from e


# # ============================================
# # LANGGRAPH NODE
# # ============================================
# def extract_audio_node(state: DubbingState) -> dict:
#     """Node 1 — extract audio from video and update state."""
#     user_input: str = state.get("video_path", "").strip()

#     if not user_input:
#         raise ValueError(
#             "video_path is missing from state. "
#             "Please provide a YouTube URL or local file path."
#         )

#     # Resolve (may download from YouTube)
#     video_path = resolve_video_path(user_input)

#     # Extract audio
#     audio_path = extract_audio(video_path)

#     return {
#         "video_path": video_path,   # update to resolved local path
#         "audio_path": audio_path,
#     }
"""
Node 1: Audio Extraction
Supports YouTube URLs (including Shorts), YouTube short links, and local files.
Logic preserved from test_step1.py.
"""

import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from app.state import DubbingState


def _find_exe(name: str) -> str:
    """Find an executable, checking both PATH and common Windows install dirs."""
    # Check PATH first
    found = shutil.which(name)
    if found:
        return found
    # Common locations ffmpeg is installed to on Windows
    candidates = [
        rf"C:\ffmpeg\bin\{name}.exe",
        rf"C:\Program Files\ffmpeg\bin\{name}.exe",
        rf"C:\tools\ffmpeg\bin\{name}.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError(
        f"'{name}' not found on PATH. "
        f"Please install it and ensure it is on your system PATH.\n"
        f"Download: https://www.gyan.dev/ffmpeg/builds/"
    )


# ============================================
# YOUTUBE DOWNLOAD
# ============================================
def download_youtube_video(url: str, job_id: str) -> str:
    """
    Download a YouTube video (any URL format incl. Shorts) via yt-dlp.
    Uses `sys.executable -m yt_dlp` so it works even when yt-dlp isn't
    on the system PATH (it was installed as a Python package into this venv).

    The output filename is namespaced by `job_id` so that pasting a new
    YouTube URL for a new job never reuses (or gets clobbered by) a
    previously downloaded video.
    """
    print(f"  📥 Downloading YouTube video: {url}")

    os.makedirs("inputs", exist_ok=True)
    output_path = f"inputs/youtube_{job_id}.mp4"

    # Use the current Python interpreter to call yt_dlp as a module.
    # This avoids PATH issues on Windows where the yt-dlp binary may not
    # be registered but the Python package is available.
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "best[ext=mp4]/best",
        "-o", output_path,
        "--quiet",
        "--no-warnings",
        url,
    ]

    try:
        result = subprocess.run(cmd, check=True, capture_output=True)
        if not os.path.exists(output_path):
            raise RuntimeError("yt-dlp ran but output file was not created")
        print(f"  ✅ Video downloaded: {output_path}")
        return output_path
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"yt-dlp download failed: {stderr}") from e


# ============================================
# PATH RESOLUTION
# ============================================
def resolve_video_path(user_input: str, job_id: str) -> str:
    """
    Resolve user input to a local video path.
    Handles:
      - YouTube URLs (http/https) — incl. youtu.be, Shorts, etc.
      - Absolute local paths
      - Paths relative to inputs/
    """
    # YouTube / internet URL
    if user_input.startswith(("http://", "https://")):
        return download_youtube_video(user_input, job_id)

    # Absolute or relative path that already exists
    if os.path.exists(user_input):
        print(f"  📂 Local file detected: {user_input}")
        return user_input

    # Check inside inputs/
    in_inputs = os.path.join("inputs", user_input)
    if os.path.exists(in_inputs):
        print(f"  📂 Found in inputs/: {in_inputs}")
        return in_inputs

    raise FileNotFoundError(
        f"Cannot resolve video path: '{user_input}'. "
        "Expected a YouTube URL, an absolute path, or a filename inside inputs/."
    )


# ============================================
# AUDIO EXTRACTION
# ============================================
def extract_audio(video_path: str, job_id: str) -> str:
    """Extract audio from a local video file using ffmpeg."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    audio_path = f"temp/audio_{job_id}.wav"
    os.makedirs("temp", exist_ok=True)

    print(f"  🎵 Extracting audio from: {video_path}")

    ffmpeg = _find_exe("ffmpeg")
    cmd = [
        ffmpeg,
        "-i", video_path,
        "-q:a", "0",
        "-map", "a",
        audio_path,
        "-y",
        "-loglevel", "quiet",
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True)
        size_kb = os.path.getsize(audio_path) / 1024
        print(f"  ✅ Audio extracted → {audio_path} ({size_kb:.1f} KB)")
        return audio_path
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"ffmpeg audio extraction failed: {stderr}") from e


# ============================================
# LANGGRAPH NODE
# ============================================
def extract_audio_node(state: DubbingState) -> dict:
    """Node 1 — extract audio from video and update state."""
    user_input: str = state.get("video_path", "").strip()

    if not user_input:
        raise ValueError(
            "video_path is missing from state. "
            "Please provide a YouTube URL or local file path."
        )

    # job_id should always be set by the caller (main.py / run.py) before
    # the graph starts, but fall back to a fresh uuid so the node is still
    # safe to call standalone/in tests.
    job_id = state.get("job_id") or uuid.uuid4().hex[:8]

    # Resolve (may download from YouTube) — namespaced by job_id so a new
    # URL for a new job never reuses a previously cached download.
    video_path = resolve_video_path(user_input, job_id)

    # Extract audio (also namespaced by job_id)
    audio_path = extract_audio(video_path, job_id)

    return {
        "job_id": job_id,
        "video_path": video_path,   # update to resolved local path
        "audio_path": audio_path,
    }