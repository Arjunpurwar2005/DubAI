# """
# run.py — Single entry point for the video dubbing pipeline.

# Usage:
#     python run.py
#     uv run python run.py
# """

# import os
# import sys
# import traceback

# from dotenv import load_dotenv

# load_dotenv()

# # ============================================
# # LANGUAGE OPTIONS
# # ============================================
# LANGUAGES = {
#     "1":  ("hi", "Hindi 🇮🇳"),
#     "2":  ("es", "Spanish 🇪🇸"),
#     "3":  ("fr", "French 🇫🇷"),
#     "4":  ("de", "German 🇩🇪"),
#     "5":  ("it", "Italian 🇮🇹"),
#     "6":  ("pt", "Portuguese 🇵🇹"),
#     "7":  ("ru", "Russian 🇷🇺"),
#     "8":  ("ja", "Japanese 🇯🇵"),
#     "9":  ("ko", "Korean 🇰🇷"),
#     "10": ("ar", "Arabic 🇸🇦"),
#     "11": ("bn", "Bengali 🇮🇳"),
#     "12": ("ta", "Tamil 🇮🇳"),
#     "13": ("te", "Telugu 🇮🇳"),
#     "14": ("kn", "Kannada 🇮🇳"),
#     "15": ("ml", "Malayalam 🇮🇳"),
#     "16": ("mr", "Marathi 🇮🇳"),
#     "17": ("gu", "Gujarati 🇮🇳"),
#     "18": ("pa", "Punjabi 🇮🇳"),
#     "19": ("or", "Odia 🇮🇳"),
# }

# DEFAULT_TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "hi")


# def print_banner():
#     print()
#     print("=" * 60)
#     print("🎬  VIDEO DUBBING PIPELINE")
#     print("    Powered by LangGraph + Whisper + Sarvam + Edge-TTS")
#     print("=" * 60)
#     print()


# def get_video_input() -> str:
#     print("📌 Enter a YouTube URL (including Shorts) or a local video path.")
#     print("   Examples:")
#     print("     https://www.youtube.com/shorts/abc123")
#     print("     https://youtu.be/abc123")
#     print("     https://www.youtube.com/watch?v=abc123")
#     print("     inputs/my_video.mp4")
#     print()
#     user_input = input("👉 Video URL or path: ").strip()
#     if not user_input:
#         print("❌ No input provided. Exiting.")
#         sys.exit(1)
#     return user_input


# def get_language_mode() -> str:
#     print()
#     print("📌 Choose transcription mode:")
#     print("   1. English  (Whisper + Pyannote diarization)")
#     print("   2. Hinglish (Sarvam Batch API + speaker diarization)")
#     choice = input("👉 Enter 1 or 2 (default: 1): ").strip()
#     return "hinglish" if choice == "2" else "english"


# def get_target_language() -> str:
#     print()
#     print("📌 Choose target language for dubbing:")
#     for key, (code, name) in LANGUAGES.items():
#         print(f"   {key:>2}. {name} ({code})")
#     print()
#     choice = input(f"👉 Enter number 1-19 (default: {DEFAULT_TARGET_LANGUAGE}): ").strip()

#     if choice in LANGUAGES:
#         code, name = LANGUAGES[choice]
#         print(f"   ✅ Selected: {name}")
#         return code

#     # Allow raw language code
#     for key, (code, name) in LANGUAGES.items():
#         if choice == code:
#             return code

#     # Fall back to env default
#     print(f"   ℹ️ Invalid choice, using default: {DEFAULT_TARGET_LANGUAGE}")
#     return DEFAULT_TARGET_LANGUAGE


# def run_pipeline(video_input: str, language_mode: str, target_language: str):
#     print()
#     print("=" * 60)
#     print("🎬 Starting video dubbing pipeline...")
#     print("=" * 60)

#     # Import graph lazily (so prompts are shown before heavy imports)
#     from app.graph import graph

#     initial_state = {
#         "video_path": video_input,
#         "language_mode": language_mode,
#         "target_language": target_language,
#     }

#     # Run each node, streaming updates so we can print progress
#     step_names = {
#         "extract_audio": ("1/5", "Extracting audio"),
#         "transcribe":    ("2/5", "Transcribing audio and detecting speakers"),
#         "translate":     ("3/5", "Translating segments"),
#         "generate_tts":  ("4/5", "Generating dubbed audio"),
#         "sync_audio_video": ("5/5", "Synchronizing audio with video"),
#     }

#     final_state = None

#     try:
#         for step_output in graph.stream(initial_state):
#             # step_output is { node_name: updated_state_dict }
#             for node_name, node_state in step_output.items():
#                 if node_name == "__end__":
#                     continue
#                 if node_name in step_names:
#                     step_num, step_label = step_names[node_name]
#                     print()
#                     print(f"[{step_num}] {step_label}...")

#                 if node_name == "extract_audio" and node_state:
#                     audio_path = node_state.get("audio_path", "")
#                     print(f"✅ Audio extracted: {audio_path}")

#                 elif node_name == "transcribe" and node_state:
#                     segs = node_state.get("segments", [])
#                     speakers = node_state.get("speakers", [])
#                     print(f"✅ Transcription complete")
#                     print(f"   👥 Speakers detected: {len(speakers)}")
#                     print(f"   📝 Segments: {len(segs)}")

#                 elif node_name == "translate" and node_state:
#                     segs = node_state.get("translated_segments", [])
#                     print(f"✅ Translation complete")
#                     print(f"   🌐 Segments translated: {len(segs)}")

#                 elif node_name == "generate_tts" and node_state:
#                     dubbed = node_state.get("dubbed_audio_path", "")
#                     print(f"✅ Dubbed audio generated: {dubbed}")

#                 elif node_name == "sync_audio_video" and node_state:
#                     final_path = node_state.get("final_video_path", "")
#                     print(f"✅ Audio/video synchronization complete")
#                     final_state = node_state

#         print()
#         print("=" * 60)
#         print("🎉 Pipeline completed successfully!")
#         print()
#         final_path = (final_state or {}).get("final_video_path", "outputs/ (check folder)")
#         print(f"Final output:")
#         print(f"  {final_path}")
#         print("=" * 60)
#         print()

#     except (ValueError, FileNotFoundError) as e:
#         print()
#         print(f"❌ Pipeline stopped: {e}")
#         print("⏹️  Fix the issue above and try again.")
#         sys.exit(1)

#     except Exception as e:
#         print()
#         print(f"❌ Unexpected error: {e}")
#         traceback.print_exc()
#         sys.exit(1)


# # ============================================
# # ENTRY POINT
# # ============================================
# if __name__ == "__main__":
#     print_banner()

#     video_input   = get_video_input()
#     language_mode = get_language_mode()
#     target_lang   = get_target_language()

#     run_pipeline(video_input, language_mode, target_lang)
"""
run.py — Single entry point for the video dubbing pipeline.

Usage:
    python run.py
    uv run python run.py
"""

import os
import sys
import uuid
import traceback

from dotenv import load_dotenv

load_dotenv()

# ============================================
# LANGUAGE OPTIONS
# ============================================
LANGUAGES = {
    "1":  ("hi", "Hindi 🇮🇳"),
    "2":  ("es", "Spanish 🇪🇸"),
    "3":  ("fr", "French 🇫🇷"),
    "4":  ("de", "German 🇩🇪"),
    "5":  ("it", "Italian 🇮🇹"),
    "6":  ("pt", "Portuguese 🇵🇹"),
    "7":  ("ru", "Russian 🇷🇺"),
    "8":  ("ja", "Japanese 🇯🇵"),
    "9":  ("ko", "Korean 🇰🇷"),
    "10": ("ar", "Arabic 🇸🇦"),
    "11": ("bn", "Bengali 🇮🇳"),
    "12": ("ta", "Tamil 🇮🇳"),
    "13": ("te", "Telugu 🇮🇳"),
    "14": ("kn", "Kannada 🇮🇳"),
    "15": ("ml", "Malayalam 🇮🇳"),
    "16": ("mr", "Marathi 🇮🇳"),
    "17": ("gu", "Gujarati 🇮🇳"),
    "18": ("pa", "Punjabi 🇮🇳"),
    "19": ("or", "Odia 🇮🇳"),
}

DEFAULT_TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "hi")


def print_banner():
    print()
    print("=" * 60)
    print("🎬  VIDEO DUBBING PIPELINE")
    print("    Powered by LangGraph + Whisper + Sarvam + Edge-TTS")
    print("=" * 60)
    print()


def get_video_input() -> str:
    print("📌 Enter a YouTube URL (including Shorts) or a local video path.")
    print("   Examples:")
    print("     https://www.youtube.com/shorts/abc123")
    print("     https://youtu.be/abc123")
    print("     https://www.youtube.com/watch?v=abc123")
    print("     inputs/my_video.mp4")
    print()
    user_input = input("👉 Video URL or path: ").strip()
    if not user_input:
        print("❌ No input provided. Exiting.")
        sys.exit(1)
    return user_input


def get_language_mode() -> str:
    print()
    print("📌 Choose transcription mode:")
    print("   1. English  (Whisper + Pyannote diarization)")
    print("   2. Hinglish (Sarvam Batch API + speaker diarization)")
    choice = input("👉 Enter 1 or 2 (default: 1): ").strip()
    return "hinglish" if choice == "2" else "english"


def get_target_language() -> str:
    print()
    print("📌 Choose target language for dubbing:")
    for key, (code, name) in LANGUAGES.items():
        print(f"   {key:>2}. {name} ({code})")
    print()
    choice = input(f"👉 Enter number 1-19 (default: {DEFAULT_TARGET_LANGUAGE}): ").strip()

    if choice in LANGUAGES:
        code, name = LANGUAGES[choice]
        print(f"   ✅ Selected: {name}")
        return code

    # Allow raw language code
    for key, (code, name) in LANGUAGES.items():
        if choice == code:
            return code

    # Fall back to env default
    print(f"   ℹ️ Invalid choice, using default: {DEFAULT_TARGET_LANGUAGE}")
    return DEFAULT_TARGET_LANGUAGE


def run_pipeline(video_input: str, language_mode: str, target_language: str):
    print()
    print("=" * 60)
    print("🎬 Starting video dubbing pipeline...")
    print("=" * 60)

    # Import graph lazily (so prompts are shown before heavy imports)
    from app.graph import graph

    # Unique per-run identifier so intermediate/output files (downloaded
    # video, extracted audio, dubbed audio, final video) never collide
    # with a previous run — this is what fixes the "pasting a new YouTube
    # URL reuses the old cached video" bug.
    job_id = f"cli_{uuid.uuid4().hex[:8]}"
    print(f"🆔 Job ID: {job_id}")

    initial_state = {
        "job_id": job_id,
        "video_path": video_input,
        "language_mode": language_mode,
        "target_language": target_language,
    }

    # Run each node, streaming updates so we can print progress
    step_names = {
        "extract_audio": ("1/5", "Extracting audio"),
        "transcribe":    ("2/5", "Transcribing audio and detecting speakers"),
        "translate":     ("3/5", "Translating segments"),
        "generate_tts":  ("4/5", "Generating dubbed audio"),
        "sync_audio_video": ("5/5", "Synchronizing audio with video"),
    }

    final_state = None

    try:
        for step_output in graph.stream(initial_state):
            # step_output is { node_name: updated_state_dict }
            for node_name, node_state in step_output.items():
                if node_name == "__end__":
                    continue
                if node_name in step_names:
                    step_num, step_label = step_names[node_name]
                    print()
                    print(f"[{step_num}] {step_label}...")

                if node_name == "extract_audio" and node_state:
                    audio_path = node_state.get("audio_path", "")
                    print(f"✅ Audio extracted: {audio_path}")

                elif node_name == "transcribe" and node_state:
                    segs = node_state.get("segments", [])
                    speakers = node_state.get("speakers", [])
                    print(f"✅ Transcription complete")
                    print(f"   👥 Speakers detected: {len(speakers)}")
                    print(f"   📝 Segments: {len(segs)}")

                elif node_name == "translate" and node_state:
                    segs = node_state.get("translated_segments", [])
                    print(f"✅ Translation complete")
                    print(f"   🌐 Segments translated: {len(segs)}")

                elif node_name == "generate_tts" and node_state:
                    dubbed = node_state.get("dubbed_audio_path", "")
                    print(f"✅ Dubbed audio generated: {dubbed}")

                elif node_name == "sync_audio_video" and node_state:
                    final_path = node_state.get("final_video_path", "")
                    print(f"✅ Audio/video synchronization complete")
                    final_state = node_state

        print()
        print("=" * 60)
        print("🎉 Pipeline completed successfully!")
        print()
        final_path = (final_state or {}).get("final_video_path", "outputs/ (check folder)")
        print(f"Final output:")
        print(f"  {final_path}")
        print("=" * 60)
        print()

    except (ValueError, FileNotFoundError) as e:
        print()
        print(f"❌ Pipeline stopped: {e}")
        print("⏹️  Fix the issue above and try again.")
        sys.exit(1)

    except Exception as e:
        print()
        print(f"❌ Unexpected error: {e}")
        traceback.print_exc()
        sys.exit(1)


# ============================================
# ENTRY POINT
# ============================================
if __name__ == "__main__":
    print_banner()

    video_input   = get_video_input()
    language_mode = get_language_mode()
    target_lang   = get_target_language()

    run_pipeline(video_input, language_mode, target_lang)