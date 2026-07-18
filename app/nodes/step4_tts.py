# """
# Node 4: TTS / Dubbed Audio Generation with Speaker-Aware Voices
# Logic preserved from test_step4.py.
# """

# import os
# import sys
# import json
# import time
# import asyncio
# import subprocess
# import traceback
# import base64

# from dotenv import load_dotenv
# from pydub import AudioSegment

# from app.state import DubbingState

# load_dotenv()

# SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
# SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v2")

# # ============================================
# # LANGUAGE ROUTING
# # ============================================
# INDIAN_LANGUAGES = {"hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "pa", "or"}

# SARVAM_LANG_CODE_MAP = {
#     "hi": "hi-IN", "bn": "bn-IN", "ta": "ta-IN", "te": "te-IN",
#     "kn": "kn-IN", "ml": "ml-IN", "mr": "mr-IN", "gu": "gu-IN",
#     "pa": "pa-IN", "or": "od-IN",
# }

# SARVAM_VOICE_MAP = {
#     "female": ["anushka", "manisha", "vidya", "arya"],
#     "male": ["abhilash", "karun", "hitesh"],
# }

# MULTILINGUAL_FALLBACK_VOICES = {
#     "male": ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural"],
#     "female": ["en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural"],
# }

# VOICE_MAP = {
#     "hi": {
#         "female": [os.getenv("EDGE_TTS_VOICE_HINDI_FEMALE", "hi-IN-SwaraNeural")],
#         "male": [os.getenv("EDGE_TTS_VOICE_HINDI_MALE", "hi-IN-MadhurNeural")],
#     },
#     "en": {
#         "female": [
#             os.getenv("EDGE_TTS_VOICE_ENGLISH_FEMALE", "en-US-JennyNeural"),
#             os.getenv("EDGE_TTS_VOICE_ENGLISH_FEMALE_2", "en-US-AriaNeural"),
#         ],
#         "male": [
#             os.getenv("EDGE_TTS_VOICE_ENGLISH_MALE", "en-US-GuyNeural"),
#             os.getenv("EDGE_TTS_VOICE_ENGLISH_MALE_2", "en-US-ChristopherNeural"),
#         ],
#     },
#     "es": {
#         "female": [
#             os.getenv("EDGE_TTS_VOICE_SPANISH_FEMALE", "es-ES-ElviraNeural"),
#             os.getenv("EDGE_TTS_VOICE_SPANISH_FEMALE_2", "es-ES-AbrilNeural"),
#         ],
#         "male": [
#             os.getenv("EDGE_TTS_VOICE_SPANISH_MALE", "es-ES-AlvaroNeural"),
#             os.getenv("EDGE_TTS_VOICE_SPANISH_MALE_2", "es-ES-DarioNeural"),
#         ],
#     },
#     "fr": {
#         "female": [
#             os.getenv("EDGE_TTS_VOICE_FRENCH_FEMALE", "fr-FR-DeniseNeural"),
#             os.getenv("EDGE_TTS_VOICE_FRENCH_FEMALE_2", "fr-FR-EloiseNeural"),
#         ],
#         "male": [
#             os.getenv("EDGE_TTS_VOICE_FRENCH_MALE", "fr-FR-HenriNeural"),
#             os.getenv("EDGE_TTS_VOICE_FRENCH_MALE_2", "fr-FR-JeromeNeural"),
#         ],
#     },
#     "de": {
#         "female": [
#             os.getenv("EDGE_TTS_VOICE_GERMAN_FEMALE", "de-DE-KatjaNeural"),
#             os.getenv("EDGE_TTS_VOICE_GERMAN_FEMALE_2", "de-DE-AmalaNeural"),
#         ],
#         "male": [
#             os.getenv("EDGE_TTS_VOICE_GERMAN_MALE", "de-DE-ConradNeural"),
#             os.getenv("EDGE_TTS_VOICE_GERMAN_MALE_2", "de-DE-KillianNeural"),
#         ],
#     },
#     "ja": {
#         "female": [os.getenv("EDGE_TTS_VOICE_JAPANESE_FEMALE", "ja-JP-NanamiNeural")],
#         "male": [os.getenv("EDGE_TTS_VOICE_JAPANESE_MALE", "ja-JP-KeitaNeural")],
#     },
# }

# # ============================================
# # AUTO-INSTALL EDGE-TTS
# # ============================================
# try:
#     from edge_tts import Communicate
# except ImportError:
#     subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts", "pydub", "requests", "-q"])
#     from edge_tts import Communicate

# try:
#     import requests
# except ImportError:
#     subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "-q"])
#     import requests


# # ============================================
# # VOICE ASSIGNMENT
# # ============================================
# def _build_pool(target_lang: str, gender: str):
#     if target_lang in INDIAN_LANGUAGES:
#         return list(SARVAM_VOICE_MAP.get(gender, [])), []
#     lang_map = VOICE_MAP.get(target_lang, VOICE_MAP["en"])
#     native = list(lang_map.get(gender, []))
#     fallback = list(MULTILINGUAL_FALLBACK_VOICES.get(gender, []))
#     return native, fallback


# def assign_voices_to_speakers(speakers: list, target_lang: str, speaker_genders: dict | None = None) -> dict:
#     speaker_genders = speaker_genders or {}

#     male_native, male_fallback = _build_pool(target_lang, "male")
#     female_native, female_fallback = _build_pool(target_lang, "female")

#     male_speakers = [s for s in speakers if speaker_genders.get(s) == "male"]
#     female_speakers = [s for s in speakers if speaker_genders.get(s) == "female"]
#     unknown_speakers = [s for s in speakers if speaker_genders.get(s, "unknown") not in ("male", "female")]

#     def extend_pool(native, fallback, needed, gender_label):
#         pool = list(native)
#         if needed > len(pool):
#             for v in fallback:
#                 if v not in pool:
#                     pool.append(v)
#                 if needed <= len(pool):
#                     break
#         return pool

#     male_pool = extend_pool(male_native, male_fallback, len(male_speakers), "male")
#     female_pool = extend_pool(female_native, female_fallback, len(female_speakers), "female")
#     combined_pool = male_pool + female_pool or list(VOICE_MAP["en"]["female"]) + list(VOICE_MAP["en"]["male"])

#     speaker_to_voice = {}
#     for i, sp in enumerate(male_speakers):
#         speaker_to_voice[sp] = male_pool[i % len(male_pool)] if male_pool else combined_pool[0]
#     for i, sp in enumerate(female_speakers):
#         speaker_to_voice[sp] = female_pool[i % len(female_pool)] if female_pool else combined_pool[0]
#     for i, sp in enumerate(unknown_speakers):
#         speaker_to_voice[sp] = combined_pool[i % len(combined_pool)]

#     return speaker_to_voice


# # ============================================
# # TTS BACKENDS
# # ============================================
# async def _generate_speech_async(text: str, voice: str, output_path: str):
#     communicate = Communicate(text, voice)
#     with open(output_path, "wb") as f:
#         async for chunk in communicate.stream():
#             if chunk["type"] == "audio":
#                 f.write(chunk["data"])
#     return output_path


# def text_to_speech(text: str, voice: str, output_path: str):
#     return asyncio.run(_generate_speech_async(text, voice, output_path))


# def text_to_speech_sarvam(text: str, speaker: str, target_lang: str, output_path: str, pace: float = 1.0):
#     if not SARVAM_API_KEY:
#         raise RuntimeError("SARVAM_API_KEY not set in .env – required for Sarvam TTS")

#     lang_code = SARVAM_LANG_CODE_MAP.get(target_lang, "hi-IN")
#     url = "https://api.sarvam.ai/text-to-speech"
#     payload = {
#         "inputs": [text],
#         "target_language_code": lang_code,
#         "speaker": speaker,
#         "pitch": 0,
#         "pace": pace,
#         "loudness": 1.0,
#         "speech_sample_rate": 22050,
#         "enable_preprocessing": True,
#         "model": SARVAM_TTS_MODEL,
#     }
#     headers = {"api-subscription-key": SARVAM_API_KEY, "Content-Type": "application/json"}
#     response = requests.post(url, json=payload, headers=headers, timeout=60)
#     if response.status_code != 200:
#         raise RuntimeError(f"Sarvam TTS error {response.status_code}: {response.text[:300]}")

#     audios = response.json().get("audios", [])
#     if not audios:
#         raise RuntimeError(f"Sarvam TTS returned no audio: {response.json()}")

#     with open(output_path, "wb") as f:
#         f.write(base64.b64decode(audios[0]))
#     return output_path


# def synthesize_segment(text: str, voice: str, target_lang: str, output_path: str):
#     if target_lang in INDIAN_LANGUAGES:
#         return text_to_speech_sarvam(text, voice, target_lang, output_path)
#     return text_to_speech(text, voice, output_path)


# def text_to_speech_with_retry(text, voice, output_path, target_lang="hi", retries=2, delay=1.5):
#     last_error = None
#     for attempt in range(1, retries + 2):
#         try:
#             return synthesize_segment(text, voice, target_lang, output_path)
#         except Exception as e:
#             last_error = e
#             if attempt <= retries:
#                 print(f"    ⏳ Retry {attempt}/{retries} after error: {e}")
#                 time.sleep(delay)
#             else:
#                 raise last_error


# # ============================================
# # AUDIO FITTING (prevent timeline drift)
# # ============================================
# def fit_audio_to_duration(audio_path: str, target_ms: int, min_speed=0.85, max_speed=1.8) -> AudioSegment:
#     audio = AudioSegment.from_file(audio_path)
#     current_ms = len(audio)
#     if target_ms <= 0 or current_ms <= target_ms:
#         return audio

#     speed_factor = max(min_speed, min(current_ms / target_ms, max_speed))
#     sped_up_path = audio_path + "_fit.wav"
#     fitted = audio

#     cmd = ["ffmpeg", "-y", "-i", audio_path, "-filter:a", f"atempo={speed_factor:.3f}", "-loglevel", "quiet", sped_up_path]
#     try:
#         subprocess.run(cmd, check=True, capture_output=True)
#         fitted = AudioSegment.from_file(sped_up_path)
#         os.remove(sped_up_path)
#     except Exception as e:
#         print(f"    ⚠️ atempo speed-fit failed ({e}), will hard-trim instead")

#     if len(fitted) > target_ms:
#         fitted = fitted[:target_ms]

#     return fitted


# # ============================================
# # GENERATE DUBBED AUDIO
# # ============================================
# def generate_dubbed_audio(segments: list, target_lang: str, speaker_genders: dict | None = None, output_dir: str = "temp") -> tuple[str, dict]:
#     speaker_genders = speaker_genders or {}
#     os.makedirs(output_dir, exist_ok=True)

#     unique_speakers = []
#     for seg in segments:
#         sp = seg.get("speaker", "SPEAKER_01")
#         if sp not in unique_speakers:
#             unique_speakers.append(sp)

#     speaker_voices = assign_voices_to_speakers(unique_speakers, target_lang, speaker_genders)
#     combined_audio = AudioSegment.empty()
#     segment_audio_paths = []

#     print(f"  🗣️ Generating speech for {len(segments)} segments (lang: {target_lang})")

#     for i, seg in enumerate(segments):
#         text = seg.get("translated", "") or seg.get("text", "")
#         if not text:
#             continue

#         speaker = seg.get("speaker", f"SPEAKER_{i+1:02d}")
#         voice = speaker_voices.get(speaker)
#         if voice is None:
#             voice = assign_voices_to_speakers([speaker], target_lang, speaker_genders)[speaker]
#             speaker_voices[speaker] = voice

#         gender_tag = speaker_genders.get(speaker, "unknown")
#         print(f"  Segment {i+1}/{len(segments)}: {speaker} ({gender_tag}) → {voice}")

#         seg_duration_ms = int((seg.get("end", 0) - seg.get("start", 0)) * 1000)
#         if seg_duration_ms <= 0:
#             seg_duration_ms = 800

#         ext = "wav" if target_lang in INDIAN_LANGUAGES else "mp3"
#         audio_path = f"{output_dir}/seg_{i:04d}.{ext}"
#         audio = None
#         try:
#             text_to_speech_with_retry(text, voice, audio_path, target_lang=target_lang)
#             audio = fit_audio_to_duration(audio_path, seg_duration_ms)
#         except Exception as e:
#             print(f"  ⚠️ TTS failed for segment {i+1}: {e}  → inserting silence")
#             audio = AudioSegment.silent(duration=seg_duration_ms)

#         start_ms = int(seg.get("start", 0) * 1000)
#         current_ms = len(combined_audio)
#         if start_ms > current_ms:
#             combined_audio += AudioSegment.silent(duration=start_ms - current_ms)

#         combined_audio += audio
#         if os.path.exists(audio_path):
#             segment_audio_paths.append(audio_path)

#     print("\n  🎤 Voice Assignment Summary:")
#     for sp, v in speaker_voices.items():
#         print(f"     👤 {sp} → {v}")

#     dubbed_path = f"{output_dir}/dubbed_audio.wav"
#     combined_audio.export(dubbed_path, format="wav")

#     for path in segment_audio_paths:
#         if os.path.exists(path):
#             os.remove(path)

#     print(f"  ✅ Dubbed audio saved: {dubbed_path}")
#     print(f"  📁 Duration: {len(combined_audio)/1000:.2f}s")
#     return dubbed_path, speaker_voices


# # ============================================
# # LANGGRAPH NODE
# # ============================================
# def tts_node(state: DubbingState) -> dict:
#     """Node 4 — generate dubbed audio with per-speaker voices."""
#     translated_segments = state.get("translated_segments")
#     if not translated_segments:
#         raise ValueError(
#             "translated_segments are missing from LangGraph state — "
#             "translation may have produced 0 segments."
#         )

#     target_lang = state.get("target_language", "hi")
#     speaker_genders = state.get("speaker_genders", {})
#     speakers = state.get("speakers", [])

#     print(f"  📊 Segments: {len(translated_segments)} | 👥 Speakers: {len(speakers)}")
#     print(f"  🌐 Target language: {target_lang}")

#     dubbed_path, speaker_voices = generate_dubbed_audio(
#         translated_segments, target_lang, speaker_genders
#     )

#     # Save metadata
#     metadata = {
#         "audio_path": dubbed_path,
#         "segments": len(translated_segments),
#         "speakers": speakers,
#         "language": target_lang,
#         "voice_map": speaker_voices,
#     }
#     os.makedirs("temp", exist_ok=True)
#     with open("temp/tts_metadata.json", "w", encoding="utf-8") as f:
#         json.dump(metadata, f, indent=2, ensure_ascii=False)

#     return {"dubbed_audio_path": dubbed_path}
"""
Node 4: TTS / Dubbed Audio Generation with Speaker-Aware Voices
Logic preserved from test_step4.py.
"""

import os
import sys
import json
import time
import uuid
import asyncio
import subprocess
import traceback
import base64

from dotenv import load_dotenv
from pydub import AudioSegment

from app.state import DubbingState

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v2")

# ============================================
# LANGUAGE ROUTING
# ============================================
INDIAN_LANGUAGES = {"hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "pa", "or"}

SARVAM_LANG_CODE_MAP = {
    "hi": "hi-IN", "bn": "bn-IN", "ta": "ta-IN", "te": "te-IN",
    "kn": "kn-IN", "ml": "ml-IN", "mr": "mr-IN", "gu": "gu-IN",
    "pa": "pa-IN", "or": "od-IN",
}

SARVAM_VOICE_MAP = {
    "female": ["anushka", "manisha", "vidya", "arya"],
    "male": ["abhilash", "karun", "hitesh"],
}

MULTILINGUAL_FALLBACK_VOICES = {
    "male": ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural"],
    "female": ["en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural"],
}

VOICE_MAP = {
    "hi": {
        "female": [os.getenv("EDGE_TTS_VOICE_HINDI_FEMALE", "hi-IN-SwaraNeural")],
        "male": [os.getenv("EDGE_TTS_VOICE_HINDI_MALE", "hi-IN-MadhurNeural")],
    },
    "en": {
        "female": [
            os.getenv("EDGE_TTS_VOICE_ENGLISH_FEMALE", "en-US-JennyNeural"),
            os.getenv("EDGE_TTS_VOICE_ENGLISH_FEMALE_2", "en-US-AriaNeural"),
        ],
        "male": [
            os.getenv("EDGE_TTS_VOICE_ENGLISH_MALE", "en-US-GuyNeural"),
            os.getenv("EDGE_TTS_VOICE_ENGLISH_MALE_2", "en-US-ChristopherNeural"),
        ],
    },
    "es": {
        "female": [
            os.getenv("EDGE_TTS_VOICE_SPANISH_FEMALE", "es-ES-ElviraNeural"),
            os.getenv("EDGE_TTS_VOICE_SPANISH_FEMALE_2", "es-ES-AbrilNeural"),
        ],
        "male": [
            os.getenv("EDGE_TTS_VOICE_SPANISH_MALE", "es-ES-AlvaroNeural"),
            os.getenv("EDGE_TTS_VOICE_SPANISH_MALE_2", "es-ES-DarioNeural"),
        ],
    },
    "fr": {
        "female": [
            os.getenv("EDGE_TTS_VOICE_FRENCH_FEMALE", "fr-FR-DeniseNeural"),
            os.getenv("EDGE_TTS_VOICE_FRENCH_FEMALE_2", "fr-FR-EloiseNeural"),
        ],
        "male": [
            os.getenv("EDGE_TTS_VOICE_FRENCH_MALE", "fr-FR-HenriNeural"),
            os.getenv("EDGE_TTS_VOICE_FRENCH_MALE_2", "fr-FR-JeromeNeural"),
        ],
    },
    "de": {
        "female": [
            os.getenv("EDGE_TTS_VOICE_GERMAN_FEMALE", "de-DE-KatjaNeural"),
            os.getenv("EDGE_TTS_VOICE_GERMAN_FEMALE_2", "de-DE-AmalaNeural"),
        ],
        "male": [
            os.getenv("EDGE_TTS_VOICE_GERMAN_MALE", "de-DE-ConradNeural"),
            os.getenv("EDGE_TTS_VOICE_GERMAN_MALE_2", "de-DE-KillianNeural"),
        ],
    },
    "ja": {
        "female": [os.getenv("EDGE_TTS_VOICE_JAPANESE_FEMALE", "ja-JP-NanamiNeural")],
        "male": [os.getenv("EDGE_TTS_VOICE_JAPANESE_MALE", "ja-JP-KeitaNeural")],
    },
}

# ============================================
# AUTO-INSTALL EDGE-TTS
# ============================================
try:
    from edge_tts import Communicate
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts", "pydub", "requests", "-q"])
    from edge_tts import Communicate

try:
    import requests
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "-q"])
    import requests


# ============================================
# VOICE ASSIGNMENT
# ============================================
def _build_pool(target_lang: str, gender: str):
    if target_lang in INDIAN_LANGUAGES:
        return list(SARVAM_VOICE_MAP.get(gender, [])), []
    lang_map = VOICE_MAP.get(target_lang, VOICE_MAP["en"])
    native = list(lang_map.get(gender, []))
    fallback = list(MULTILINGUAL_FALLBACK_VOICES.get(gender, []))
    return native, fallback


def assign_voices_to_speakers(speakers: list, target_lang: str, speaker_genders: dict | None = None) -> dict:
    speaker_genders = speaker_genders or {}

    male_native, male_fallback = _build_pool(target_lang, "male")
    female_native, female_fallback = _build_pool(target_lang, "female")

    male_speakers = [s for s in speakers if speaker_genders.get(s) == "male"]
    female_speakers = [s for s in speakers if speaker_genders.get(s) == "female"]
    unknown_speakers = [s for s in speakers if speaker_genders.get(s, "unknown") not in ("male", "female")]

    def extend_pool(native, fallback, needed, gender_label):
        pool = list(native)
        if needed > len(pool):
            for v in fallback:
                if v not in pool:
                    pool.append(v)
                if needed <= len(pool):
                    break
        return pool

    male_pool = extend_pool(male_native, male_fallback, len(male_speakers), "male")
    female_pool = extend_pool(female_native, female_fallback, len(female_speakers), "female")
    combined_pool = male_pool + female_pool or list(VOICE_MAP["en"]["female"]) + list(VOICE_MAP["en"]["male"])

    speaker_to_voice = {}
    for i, sp in enumerate(male_speakers):
        speaker_to_voice[sp] = male_pool[i % len(male_pool)] if male_pool else combined_pool[0]
    for i, sp in enumerate(female_speakers):
        speaker_to_voice[sp] = female_pool[i % len(female_pool)] if female_pool else combined_pool[0]
    for i, sp in enumerate(unknown_speakers):
        speaker_to_voice[sp] = combined_pool[i % len(combined_pool)]

    return speaker_to_voice


# ============================================
# TTS BACKENDS
# ============================================
async def _generate_speech_async(text: str, voice: str, output_path: str):
    communicate = Communicate(text, voice)
    with open(output_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
    return output_path


def text_to_speech(text: str, voice: str, output_path: str):
    return asyncio.run(_generate_speech_async(text, voice, output_path))


def text_to_speech_sarvam(text: str, speaker: str, target_lang: str, output_path: str, pace: float = 1.0):
    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY not set in .env – required for Sarvam TTS")

    lang_code = SARVAM_LANG_CODE_MAP.get(target_lang, "hi-IN")
    url = "https://api.sarvam.ai/text-to-speech"
    payload = {
        "inputs": [text],
        "target_language_code": lang_code,
        "speaker": speaker,
        "pitch": 0,
        "pace": pace,
        "loudness": 1.0,
        "speech_sample_rate": 22050,
        "enable_preprocessing": True,
        "model": SARVAM_TTS_MODEL,
    }
    headers = {"api-subscription-key": SARVAM_API_KEY, "Content-Type": "application/json"}
    response = requests.post(url, json=payload, headers=headers, timeout=60)
    if response.status_code != 200:
        raise RuntimeError(f"Sarvam TTS error {response.status_code}: {response.text[:300]}")

    audios = response.json().get("audios", [])
    if not audios:
        raise RuntimeError(f"Sarvam TTS returned no audio: {response.json()}")

    with open(output_path, "wb") as f:
        f.write(base64.b64decode(audios[0]))
    return output_path


def synthesize_segment(text: str, voice: str, target_lang: str, output_path: str):
    if target_lang in INDIAN_LANGUAGES:
        return text_to_speech_sarvam(text, voice, target_lang, output_path)
    return text_to_speech(text, voice, output_path)


def text_to_speech_with_retry(text, voice, output_path, target_lang="hi", retries=2, delay=1.5):
    last_error = None
    for attempt in range(1, retries + 2):
        try:
            return synthesize_segment(text, voice, target_lang, output_path)
        except Exception as e:
            last_error = e
            if attempt <= retries:
                print(f"    ⏳ Retry {attempt}/{retries} after error: {e}")
                time.sleep(delay)
            else:
                raise last_error


# ============================================
# AUDIO FITTING (prevent timeline drift)
# ============================================
def fit_audio_to_duration(audio_path: str, target_ms: int, min_speed=0.85, max_speed=1.8) -> AudioSegment:
    audio = AudioSegment.from_file(audio_path)
    current_ms = len(audio)
    if target_ms <= 0 or current_ms <= target_ms:
        return audio

    speed_factor = max(min_speed, min(current_ms / target_ms, max_speed))
    sped_up_path = audio_path + "_fit.wav"
    fitted = audio

    cmd = ["ffmpeg", "-y", "-i", audio_path, "-filter:a", f"atempo={speed_factor:.3f}", "-loglevel", "quiet", sped_up_path]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        fitted = AudioSegment.from_file(sped_up_path)
        os.remove(sped_up_path)
    except Exception as e:
        print(f"    ⚠️ atempo speed-fit failed ({e}), will hard-trim instead")

    if len(fitted) > target_ms:
        fitted = fitted[:target_ms]

    return fitted


# ============================================
# GENERATE DUBBED AUDIO
# ============================================
def generate_dubbed_audio(segments: list, target_lang: str, job_id: str, speaker_genders: dict | None = None, output_dir: str = "temp") -> tuple[str, dict]:
    speaker_genders = speaker_genders or {}
    os.makedirs(output_dir, exist_ok=True)

    unique_speakers = []
    for seg in segments:
        sp = seg.get("speaker", "SPEAKER_01")
        if sp not in unique_speakers:
            unique_speakers.append(sp)

    speaker_voices = assign_voices_to_speakers(unique_speakers, target_lang, speaker_genders)
    combined_audio = AudioSegment.empty()
    segment_audio_paths = []

    print(f"  🗣️ Generating speech for {len(segments)} segments (lang: {target_lang})")

    for i, seg in enumerate(segments):
        text = seg.get("translated", "") or seg.get("text", "")
        if not text:
            continue

        speaker = seg.get("speaker", f"SPEAKER_{i+1:02d}")
        voice = speaker_voices.get(speaker)
        if voice is None:
            voice = assign_voices_to_speakers([speaker], target_lang, speaker_genders)[speaker]
            speaker_voices[speaker] = voice

        gender_tag = speaker_genders.get(speaker, "unknown")
        print(f"  Segment {i+1}/{len(segments)}: {speaker} ({gender_tag}) → {voice}")

        seg_duration_ms = int((seg.get("end", 0) - seg.get("start", 0)) * 1000)
        if seg_duration_ms <= 0:
            seg_duration_ms = 800

        ext = "wav" if target_lang in INDIAN_LANGUAGES else "mp3"
        audio_path = f"{output_dir}/seg_{job_id}_{i:04d}.{ext}"
        audio = None
        try:
            text_to_speech_with_retry(text, voice, audio_path, target_lang=target_lang)
            audio = fit_audio_to_duration(audio_path, seg_duration_ms)
        except Exception as e:
            print(f"  ⚠️ TTS failed for segment {i+1}: {e}  → inserting silence")
            audio = AudioSegment.silent(duration=seg_duration_ms)

        start_ms = int(seg.get("start", 0) * 1000)
        current_ms = len(combined_audio)
        if start_ms > current_ms:
            combined_audio += AudioSegment.silent(duration=start_ms - current_ms)

        combined_audio += audio
        if os.path.exists(audio_path):
            segment_audio_paths.append(audio_path)

    print("\n  🎤 Voice Assignment Summary:")
    for sp, v in speaker_voices.items():
        print(f"     👤 {sp} → {v}")

    dubbed_path = f"{output_dir}/dubbed_audio_{job_id}.wav"
    combined_audio.export(dubbed_path, format="wav")

    for path in segment_audio_paths:
        if os.path.exists(path):
            os.remove(path)

    print(f"  ✅ Dubbed audio saved: {dubbed_path}")
    print(f"  📁 Duration: {len(combined_audio)/1000:.2f}s")
    return dubbed_path, speaker_voices


# ============================================
# LANGGRAPH NODE
# ============================================
def tts_node(state: DubbingState) -> dict:
    """Node 4 — generate dubbed audio with per-speaker voices."""
    translated_segments = state.get("translated_segments")
    if not translated_segments:
        raise ValueError(
            "translated_segments are missing from LangGraph state — "
            "translation may have produced 0 segments."
        )

    target_lang = state.get("target_language", "hi")
    speaker_genders = state.get("speaker_genders", {})
    speakers = state.get("speakers", [])
    job_id = state.get("job_id") or uuid.uuid4().hex[:8]

    print(f"  📊 Segments: {len(translated_segments)} | 👥 Speakers: {len(speakers)}")
    print(f"  🌐 Target language: {target_lang}")

    dubbed_path, speaker_voices = generate_dubbed_audio(
        translated_segments, target_lang, job_id, speaker_genders
    )

    # Save metadata (namespaced by job_id to avoid clobbering concurrent jobs)
    metadata = {
        "audio_path": dubbed_path,
        "segments": len(translated_segments),
        "speakers": speakers,
        "language": target_lang,
        "voice_map": speaker_voices,
    }
    os.makedirs("temp", exist_ok=True)
    with open(f"temp/tts_metadata_{job_id}.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return {"job_id": job_id, "dubbed_audio_path": dubbed_path}