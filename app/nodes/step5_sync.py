# """
# Node 5: Audio + Video Synchronization
# Logic preserved from test_step5.py.
# """

# import os
# import json
# import shutil
# import subprocess
# import sys

# from dotenv import load_dotenv
# from pydub import AudioSegment as PydubAudioSegment


# def _find_exe(name: str) -> str:
#     """Locate an executable on PATH or common Windows install dirs."""
#     found = shutil.which(name)
#     if found:
#         return found
#     candidates = [
#         rf"C:\ffmpeg\bin\{name}.exe",
#         rf"C:\Program Files\ffmpeg\bin\{name}.exe",
#         rf"C:\tools\ffmpeg\bin\{name}.exe",
#     ]
#     for c in candidates:
#         if os.path.exists(c):
#             return c
#     raise FileNotFoundError(
#         f"'{name}' not found. Please install FFmpeg and add it to PATH.\n"
#         f"Download: https://www.gyan.dev/ffmpeg/builds/"
#     )

# from app.state import DubbingState

# load_dotenv()

# OUTPUT_DIR = os.getenv("OUTPUT_DIR", "outputs")
# VIDEO_QUALITY = os.getenv("VIDEO_QUALITY", "medium")
# KEEP_TEMP_FILES = os.getenv("KEEP_TEMP_FILES", "false").lower() == "true"

# # ============================================
# # AUTO-INSTALL MOVIEPY
# # ============================================
# try:
#     from moviepy.editor import VideoFileClip, AudioFileClip
# except ImportError:
#     subprocess.check_call([sys.executable, "-m", "pip", "install", "moviepy", "-q"])
#     from moviepy.editor import VideoFileClip, AudioFileClip

# # ============================================
# # QUALITY SETTINGS
# # ============================================
# QUALITY_SETTINGS = {
#     "low":    {"bitrate": "500k",  "fps": 24, "audio_bitrate": "64k"},
#     "medium": {"bitrate": "1000k", "fps": 30, "audio_bitrate": "128k"},
#     "high":   {"bitrate": "2000k", "fps": 30, "audio_bitrate": "192k"},
# }


# # ============================================
# # HELPERS
# # ============================================
# def check_audio_file(audio_path: str) -> bool:
#     if not os.path.exists(audio_path):
#         return False
#     size = os.path.getsize(audio_path)
#     if size < 1000:
#         print(f"  ⚠️ Audio file too small: {size} bytes")
#         return False
#     print(f"  ✅ Audio file size: {size/1024:.1f} KB")
#     return True


# def get_video_duration(video_path: str) -> float | None:
#     cmd = [
#         "ffprobe", "-v", "error",
#         "-show_entries", "format=duration",
#         "-of", "default=noprint_wrappers=1:nokey=1",
#         video_path,
#     ]
#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True, check=True)
#         return float(result.stdout.strip())
#     except Exception as e:
#         print(f"  ⚠️ Could not read video duration: {e}")
#         return None


# def pad_audio_to_duration(audio_path: str, target_seconds: float, padded_path: str) -> str:
#     audio = PydubAudioSegment.from_file(audio_path)
#     target_ms = int(target_seconds * 1000)
#     current_ms = len(audio)

#     if current_ms == target_ms:
#         return audio_path
#     if current_ms < target_ms:
#         pad_ms = target_ms - current_ms
#         print(f"  ℹ️ Adding {pad_ms/1000:.2f}s silence to match video length")
#         adjusted = audio + PydubAudioSegment.silent(duration=pad_ms)
#     else:
#         trim_ms = current_ms - target_ms
#         print(f"  ℹ️ Trimming {trim_ms/1000:.2f}s from audio end to match video length")
#         adjusted = audio[:target_ms]

#     adjusted.export(padded_path, format="wav")
#     return padded_path


# def sync_with_ffmpeg(video_path: str, audio_path: str, output_path: str) -> bool:
#     print("  🎬 Syncing with FFmpeg...")
#     try:
#         ffmpeg = _find_exe("ffmpeg")
#     except FileNotFoundError as e:
#         print(f"  ❌ {e}")
#         return False
#     cmd = [
#         ffmpeg,
#         "-i", video_path,
#         "-i", audio_path,
#         "-c:v", "copy",
#         "-c:a", "aac",
#         "-map", "0:v:0",
#         "-map", "1:a:0",
#         "-y",
#         output_path,
#     ]
#     try:
#         subprocess.run(cmd, check=True, capture_output=True)
#         print("  ✅ FFmpeg sync complete")
#         return True
#     except subprocess.CalledProcessError as e:
#         print(f"  ❌ FFmpeg failed: {e.stderr.decode(errors='replace')[:300]}")
#         return False


# def sync_with_moviepy(video_path: str, audio_path: str, output_path: str) -> bool:
#     print("  🎬 Syncing with MoviePy (fallback)...")
#     try:
#         video = VideoFileClip(video_path)
#         audio = AudioFileClip(audio_path)

#         if audio.duration > video.duration:
#             audio = audio.subclip(0, video.duration)

#         final_video = video.set_audio(audio)
#         quality = QUALITY_SETTINGS.get(VIDEO_QUALITY, QUALITY_SETTINGS["medium"])
#         final_video.write_videofile(
#             output_path,
#             codec="libx264",
#             audio_codec="aac",
#             bitrate=quality["bitrate"],
#             fps=quality["fps"],
#             audio_bitrate=quality["audio_bitrate"],
#             verbose=False,
#             logger=None,
#         )
#         video.close()
#         audio.close()
#         final_video.close()
#         return True
#     except Exception as e:
#         print(f"  ❌ MoviePy sync failed: {e}")
#         return False


# def sync_audio_video(video_path: str, audio_path: str, output_path: str | None = None) -> str:
#     if not os.path.exists(video_path):
#         raise FileNotFoundError(f"Video not found: {video_path}")
#     if not check_audio_file(audio_path):
#         raise FileNotFoundError(f"Audio file invalid or not found: {audio_path}")

#     if output_path is None:
#         os.makedirs(OUTPUT_DIR, exist_ok=True)
#         base_name = os.path.splitext(os.path.basename(video_path))[0]
#         output_path = f"{OUTPUT_DIR}/{base_name}_dubbed.mp4"

#     print(f"  📹 Video: {video_path}")
#     print(f"  🎵 Audio: {audio_path}")
#     print(f"  📁 Output: {output_path}")

#     # Pad audio to video length
#     video_duration = get_video_duration(video_path)
#     final_audio_path = audio_path
#     if video_duration:
#         audio_dir = os.path.dirname(audio_path) or "."
#         padded_path = os.path.join(audio_dir, "dubbed_audio_padded.wav")
#         final_audio_path = pad_audio_to_duration(audio_path, video_duration, padded_path)

#     # Try FFmpeg first, fallback to MoviePy
#     if not sync_with_ffmpeg(video_path, final_audio_path, output_path):
#         print("  ⚠️ FFmpeg failed, trying MoviePy...")
#         if not sync_with_moviepy(video_path, final_audio_path, output_path):
#             raise RuntimeError("Both FFmpeg and MoviePy failed to sync audio with video")

#     if not os.path.exists(output_path):
#         raise RuntimeError("Output file was not created after sync")

#     file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
#     print(f"  ✅ Final video: {output_path} ({file_size_mb:.1f} MB)")

#     # Verify audio stream
#     try:
#         ffprobe = _find_exe("ffprobe")
#         cmd = [
#             ffprobe, "-v", "error",
#             "-select_streams", "a:0",
#             "-show_entries", "stream=codec_type",
#             "-of", "default=noprint_wrappers=1:nokey=1",
#             output_path,
#         ]
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         if result.stdout.strip() == "audio":
#             print("  ✅ Audio stream verified in output")
#         else:
#             print("  ⚠️ No audio stream found in output!")
#     except Exception:
#         pass

#     return output_path


# # ============================================
# # LANGGRAPH NODE
# # ============================================
# def sync_audio_video_node(state: DubbingState) -> dict:
#     """Node 5 — combine dubbed audio with original video."""
#     video_path = state.get("video_path")
#     dubbed_audio_path = state.get("dubbed_audio_path")

#     if not video_path:
#         raise ValueError("video_path is missing from LangGraph state")
#     if not dubbed_audio_path:
#         raise ValueError("dubbed_audio_path is missing from LangGraph state")
#     if not os.path.exists(video_path):
#         raise FileNotFoundError(f"Video file not found: {video_path}")
#     if not os.path.exists(dubbed_audio_path):
#         raise FileNotFoundError(f"Dubbed audio not found: {dubbed_audio_path}")

#     final_video_path = sync_audio_video(video_path, dubbed_audio_path)

#     # Save sync metadata
#     metadata = {
#         "video_path": video_path,
#         "audio_path": dubbed_audio_path,
#         "output_path": final_video_path,
#         "quality": VIDEO_QUALITY,
#     }
#     os.makedirs("temp", exist_ok=True)
#     with open("temp/sync_metadata.json", "w", encoding="utf-8") as f:
#         json.dump(metadata, f, indent=2, ensure_ascii=False)

#     return {"final_video_path": final_video_path}
"""
Node 5: Audio + Video Synchronization
Logic preserved from test_step5.py.
"""

import os
import json
import shutil
import subprocess
import sys
import uuid

from dotenv import load_dotenv
from pydub import AudioSegment as PydubAudioSegment


def _find_exe(name: str) -> str:
    """Locate an executable on PATH or common Windows install dirs."""
    found = shutil.which(name)
    if found:
        return found
    candidates = [
        rf"C:\ffmpeg\bin\{name}.exe",
        rf"C:\Program Files\ffmpeg\bin\{name}.exe",
        rf"C:\tools\ffmpeg\bin\{name}.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError(
        f"'{name}' not found. Please install FFmpeg and add it to PATH.\n"
        f"Download: https://www.gyan.dev/ffmpeg/builds/"
    )

from app.state import DubbingState

load_dotenv()

OUTPUT_DIR = os.getenv("OUTPUT_DIR", "outputs")
VIDEO_QUALITY = os.getenv("VIDEO_QUALITY", "medium")
KEEP_TEMP_FILES = os.getenv("KEEP_TEMP_FILES", "false").lower() == "true"

# ============================================
# AUTO-INSTALL MOVIEPY
# ============================================
try:
    from moviepy.editor import VideoFileClip, AudioFileClip
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "moviepy", "-q"])
    from moviepy.editor import VideoFileClip, AudioFileClip

# ============================================
# QUALITY SETTINGS
# ============================================
QUALITY_SETTINGS = {
    "low":    {"bitrate": "500k",  "fps": 24, "audio_bitrate": "64k"},
    "medium": {"bitrate": "1000k", "fps": 30, "audio_bitrate": "128k"},
    "high":   {"bitrate": "2000k", "fps": 30, "audio_bitrate": "192k"},
}


# ============================================
# HELPERS
# ============================================
def check_audio_file(audio_path: str) -> bool:
    if not os.path.exists(audio_path):
        return False
    size = os.path.getsize(audio_path)
    if size < 1000:
        print(f"  ⚠️ Audio file too small: {size} bytes")
        return False
    print(f"  ✅ Audio file size: {size/1024:.1f} KB")
    return True


def get_video_duration(video_path: str) -> float | None:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"  ⚠️ Could not read video duration: {e}")
        return None


def pad_audio_to_duration(audio_path: str, target_seconds: float, padded_path: str) -> str:
    audio = PydubAudioSegment.from_file(audio_path)
    target_ms = int(target_seconds * 1000)
    current_ms = len(audio)

    if current_ms == target_ms:
        return audio_path
    if current_ms < target_ms:
        pad_ms = target_ms - current_ms
        print(f"  ℹ️ Adding {pad_ms/1000:.2f}s silence to match video length")
        adjusted = audio + PydubAudioSegment.silent(duration=pad_ms)
    else:
        trim_ms = current_ms - target_ms
        print(f"  ℹ️ Trimming {trim_ms/1000:.2f}s from audio end to match video length")
        adjusted = audio[:target_ms]

    adjusted.export(padded_path, format="wav")
    return padded_path


def sync_with_ffmpeg(video_path: str, audio_path: str, output_path: str) -> bool:
    print("  🎬 Syncing with FFmpeg...")
    try:
        ffmpeg = _find_exe("ffmpeg")
    except FileNotFoundError as e:
        print(f"  ❌ {e}")
        return False
    cmd = [
        ffmpeg,
        "-i", video_path,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "aac",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-y",
        output_path,
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        print("  ✅ FFmpeg sync complete")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ❌ FFmpeg failed: {e.stderr.decode(errors='replace')[:300]}")
        return False


def sync_with_moviepy(video_path: str, audio_path: str, output_path: str) -> bool:
    print("  🎬 Syncing with MoviePy (fallback)...")
    try:
        video = VideoFileClip(video_path)
        audio = AudioFileClip(audio_path)

        if audio.duration > video.duration:
            audio = audio.subclip(0, video.duration)

        final_video = video.set_audio(audio)
        quality = QUALITY_SETTINGS.get(VIDEO_QUALITY, QUALITY_SETTINGS["medium"])
        final_video.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            bitrate=quality["bitrate"],
            fps=quality["fps"],
            audio_bitrate=quality["audio_bitrate"],
            verbose=False,
            logger=None,
        )
        video.close()
        audio.close()
        final_video.close()
        return True
    except Exception as e:
        print(f"  ❌ MoviePy sync failed: {e}")
        return False


def sync_audio_video(video_path: str, audio_path: str, job_id: str, output_path: str | None = None) -> str:
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not check_audio_file(audio_path):
        raise FileNotFoundError(f"Audio file invalid or not found: {audio_path}")

    if output_path is None:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        output_path = f"{OUTPUT_DIR}/{base_name}_{job_id}_dubbed.mp4"

    print(f"  📹 Video: {video_path}")
    print(f"  🎵 Audio: {audio_path}")
    print(f"  📁 Output: {output_path}")

    # Pad audio to video length
    video_duration = get_video_duration(video_path)
    final_audio_path = audio_path
    if video_duration:
        audio_dir = os.path.dirname(audio_path) or "."
        padded_path = os.path.join(audio_dir, f"dubbed_audio_padded_{job_id}.wav")
        final_audio_path = pad_audio_to_duration(audio_path, video_duration, padded_path)

    # Try FFmpeg first, fallback to MoviePy
    if not sync_with_ffmpeg(video_path, final_audio_path, output_path):
        print("  ⚠️ FFmpeg failed, trying MoviePy...")
        if not sync_with_moviepy(video_path, final_audio_path, output_path):
            raise RuntimeError("Both FFmpeg and MoviePy failed to sync audio with video")

    if not os.path.exists(output_path):
        raise RuntimeError("Output file was not created after sync")

    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"  ✅ Final video: {output_path} ({file_size_mb:.1f} MB)")

    # Verify audio stream
    try:
        ffprobe = _find_exe("ffprobe")
        cmd = [
            ffprobe, "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "default=noprint_wrappers=1:nokey=1",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.stdout.strip() == "audio":
            print("  ✅ Audio stream verified in output")
        else:
            print("  ⚠️ No audio stream found in output!")
    except Exception:
        pass

    return output_path


# ============================================
# LANGGRAPH NODE
# ============================================
def sync_audio_video_node(state: DubbingState) -> dict:
    """Node 5 — combine dubbed audio with original video."""
    video_path = state.get("video_path")
    dubbed_audio_path = state.get("dubbed_audio_path")

    if not video_path:
        raise ValueError("video_path is missing from LangGraph state")
    if not dubbed_audio_path:
        raise ValueError("dubbed_audio_path is missing from LangGraph state")
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    if not os.path.exists(dubbed_audio_path):
        raise FileNotFoundError(f"Dubbed audio not found: {dubbed_audio_path}")

    job_id = state.get("job_id") or uuid.uuid4().hex[:8]

    final_video_path = sync_audio_video(video_path, dubbed_audio_path, job_id)

    # Save sync metadata (namespaced by job_id)
    metadata = {
        "video_path": video_path,
        "audio_path": dubbed_audio_path,
        "output_path": final_video_path,
        "quality": VIDEO_QUALITY,
    }
    os.makedirs("temp", exist_ok=True)
    with open(f"temp/sync_metadata_{job_id}.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return {"job_id": job_id, "final_video_path": final_video_path}