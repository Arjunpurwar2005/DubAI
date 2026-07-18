# """
# Shared LangGraph state for the video dubbing pipeline.
# """

# from typing import TypedDict, Any, Optional


# class DubbingState(TypedDict, total=False):
#     # Node 1 input / Node 5 input
#     video_path: str

#     # Node 1 output / Node 2 input
#     audio_path: str

#     # Node 2 config (set by run.py)
#     language_mode: str  # "english" | "hinglish"

#     # Node 2 output / Node 3 input
#     segments: list
#     speakers: list
#     speaker_genders: dict
#     detected_language: str

#     # Node 3 config (set by run.py)
#     target_language: str  # ISO 639-1 e.g. "hi", "es"

#     # Node 3 output / Node 4 input
#     translated_segments: list
#     translated_full_text: str
#     speaker_transcripts: dict

#     # Node 4 output / Node 5 input
#     dubbed_audio_path: str

#     # Node 5 output
#     final_video_path: str

#     # Pipeline-level error
#     error: str
"""
Shared LangGraph state for the video dubbing pipeline.
"""

from typing import TypedDict, Any, Optional


class DubbingState(TypedDict, total=False):
    # Unique identifier for this pipeline run — used to namespace all
    # intermediate/output files so concurrent or repeated runs never collide.
    job_id: str

    # Node 1 input / Node 5 input
    video_path: str

    # Node 1 output / Node 2 input
    audio_path: str

    # Node 2 config (set by run.py)
    language_mode: str  # "english" | "hinglish"

    # Node 2 output / Node 3 input
    segments: list
    speakers: list
    speaker_genders: dict
    detected_language: str

    # Node 3 config (set by run.py)
    target_language: str  # ISO 639-1 e.g. "hi", "es"

    # Node 3 output / Node 4 input
    translated_segments: list
    translated_full_text: str
    speaker_transcripts: dict

    # Node 4 output / Node 5 input
    dubbed_audio_path: str

    # Node 5 output
    final_video_path: str

    # Pipeline-level error
    error: str