"""
Node 2: Transcription + Speaker Diarization
Logic preserved from test_step2.py.
Heavy models (Whisper, Pyannote) are loaded lazily on first call.
"""

import os
import json
import sys
import time
import threading
import itertools
import traceback
import subprocess
from pathlib import Path

from dotenv import load_dotenv

from app.state import DubbingState

load_dotenv()

# ============================================
# CONFIGURATION (mirrors test_step2.py)
# ============================================
HF_TOKEN = os.getenv("HUGGINGFACE_TOKEN") or os.getenv("HF_TOKEN")

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_LANGUAGE = os.getenv("WHISPER_LANGUAGE", "en")

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_STT_MODEL = os.getenv("SARVAM_BATCH_STT_MODEL", "saaras:v3")
SARVAM_STT_LANGUAGE = os.getenv("SARVAM_STT_LANGUAGE", "hi-IN")
SARVAM_NUM_SPEAKERS = os.getenv("SARVAM_NUM_SPEAKERS")

_SARVAM_BATCH_VALID_MODELS = {
    "saarika:v2.5", "saaras:v3", "saaras:v3-realtime",
    "saarika:v1", "saarika:v2", "saarika:flash",
}
if SARVAM_STT_MODEL not in _SARVAM_BATCH_VALID_MODELS:
    SARVAM_STT_MODEL = "saaras:v3"

ENABLE_DIARIZATION = os.getenv("ENABLE_DIARIZATION", "true").lower() == "true"
ENABLE_GENDER_DETECTION = os.getenv("ENABLE_GENDER_DETECTION", "true").lower() == "true"
GENDER_PITCH_THRESHOLD_HZ = float(os.getenv("GENDER_PITCH_THRESHOLD_HZ", "165"))

# ============================================
# LAZY GLOBALS (loaded once on first call)
# ============================================
_whisper_model = None
_diarization_pipeline = None
_models_loaded = False


def _ensure_packages():
    """Install faster-whisper, librosa, sarvamai if missing."""
    for pkg, import_name in [
        ("faster-whisper", "faster_whisper"),
        ("librosa", "librosa"),
    ]:
        try:
            __import__(import_name)
        except ImportError:
            print(f"  📦 Installing {pkg}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

    try:
        from sarvamai import SarvamAI  # noqa
    except ImportError:
        print("  📦 Installing sarvamai SDK...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "sarvamai", "-q"])


def _load_models():
    """Load Whisper + Pyannote exactly once."""
    global _whisper_model, _diarization_pipeline, _models_loaded
    if _models_loaded:
        return

    _ensure_packages()

    from faster_whisper import WhisperModel

    print(f"  📥 Loading Whisper model: {WHISPER_MODEL}")
    _whisper_model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    print("  ✅ Whisper model loaded")

    if ENABLE_DIARIZATION:
        if not HF_TOKEN:
            print("  ⚠️ HUGGINGFACE_TOKEN not set — diarization disabled")
        else:
            try:
                from huggingface_hub import login
                from pyannote.audio import Pipeline

                login(token=HF_TOKEN)
                print("  ⏳ Loading Pyannote diarization pipeline...")
                _diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-community-1",
                    token=HF_TOKEN,
                )
                print("  ✅ Pyannote pipeline loaded")
            except Exception as e:
                print(f"  ⚠️ Pyannote failed to load: {e}")
                _diarization_pipeline = None

    _models_loaded = True


# ============================================
# SPEAKER DIARIZATION
# ============================================
def detect_speakers(audio_path: str) -> list:
    """Identify speakers using pyannote/speaker-diarization-community-1."""
    if _diarization_pipeline is None:
        print("  ⚠️ Diarization pipeline not loaded, skipping speaker detection")
        return []

    import torch
    import soundfile as sf

    print("  🎤 Detecting speakers with Pyannote Community-1...")
    try:
        data, sample_rate = sf.read(audio_path, dtype="float32")
        if data.ndim == 1:
            waveform = torch.from_numpy(data).unsqueeze(0)
        else:
            waveform = torch.from_numpy(data.T)

        output = _diarization_pipeline({"waveform": waveform, "sample_rate": sample_rate})
        annotation = getattr(output, "speaker_diarization", output)

        speakers = []
        for segment, _, speaker in annotation.itertracks(yield_label=True):
            speakers.append({"start": segment.start, "end": segment.end, "speaker": speaker})

        unique = set(s["speaker"] for s in speakers)
        print(f"  ✅ Found {len(unique)} speaker(s)")
        return speakers

    except Exception as e:
        print(f"  ❌ Speaker diarization failed: {e}")
        return []


def detect_speaker_genders(audio_path: str, speaker_segments: list) -> dict:
    """Pitch-based gender detection (same logic as test_step2.py)."""
    if not speaker_segments:
        return {}

    import librosa
    import numpy as np

    print("  🧑‍🤝‍🧑 Detecting speaker genders (pitch-based)...")
    try:
        y, sr = librosa.load(audio_path, sr=16000, mono=True)
    except Exception as e:
        print(f"  ⚠️ Could not reload audio for gender detection: {e}")
        return {}

    unique_speakers = sorted(set(s["speaker"] for s in speaker_segments))
    gender_map = {}

    for speaker in unique_speakers:
        segs = [s for s in speaker_segments if s["speaker"] == speaker]
        pitches = []
        for seg in segs:
            start_sample = int(seg["start"] * sr)
            end_sample = int(seg["end"] * sr)
            chunk = y[start_sample:end_sample]
            if len(chunk) < sr * 0.3:
                continue
            try:
                f0 = librosa.yin(chunk, fmin=60, fmax=400, sr=sr)
                f0 = f0[f0 > 0]
                if len(f0) > 0:
                    pitches.extend(f0.tolist())
            except Exception:
                continue

        if not pitches:
            gender_map[speaker] = "unknown"
            continue

        import numpy as np
        avg_pitch = float(np.mean(pitches))
        gender = "female" if avg_pitch >= GENDER_PITCH_THRESHOLD_HZ else "male"
        gender_map[speaker] = gender
        print(f"    👤 {speaker}: avg pitch {avg_pitch:.1f} Hz → {gender}")

    return gender_map


def assign_speakers_to_segments(segments: list, speaker_segments: list) -> list:
    """Assign speaker labels to transcription segments by overlap."""
    if not speaker_segments:
        for seg in segments:
            seg["speaker"] = "SPEAKER_01"
        return segments

    for seg in segments:
        seg_start, seg_end = seg["start"], seg["end"]
        assigned_speaker = "SPEAKER_01"
        max_overlap = 0
        for sp in speaker_segments:
            overlap = max(0, min(seg_end, sp["end"]) - max(seg_start, sp["start"]))
            if overlap > max_overlap:
                max_overlap = overlap
                assigned_speaker = sp["speaker"]
        seg["speaker"] = assigned_speaker

    return segments


# ============================================
# SPINNER HELPER
# ============================================
def _run_with_loader(func, message: str = "Processing"):
    done = threading.Event()
    box = {}

    def _target():
        try:
            box["result"] = func()
        except Exception as e:
            box["error"] = e
        finally:
            done.set()

    worker = threading.Thread(target=_target, daemon=True)
    worker.start()

    spinner_frames = itertools.cycle(["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"])
    start_time = time.time()
    while not done.is_set():
        elapsed = time.time() - start_time
        frame = next(spinner_frames)
        sys.stdout.write(f"\r  {frame} {message}... ({elapsed:.0f}s elapsed)")
        sys.stdout.flush()
        time.sleep(0.12)

    sys.stdout.write("\r" + " " * 70 + "\r")
    sys.stdout.flush()
    worker.join()

    if "error" in box:
        raise box["error"]
    return box.get("result")


# ============================================
# WHISPER TRANSCRIPTION
# ============================================
def transcribe_whisper(audio_path: str) -> dict:
    """Transcribe with faster-whisper + Pyannote diarization."""
    print(f"  🌐 Mode: English (Whisper + Pyannote)")
    segments_gen, info = _whisper_model.transcribe(audio_path, language=WHISPER_LANGUAGE)

    result = []
    for seg in segments_gen:
        result.append({"start": seg.start, "end": seg.end, "text": seg.text.strip()})

    print(f"  📝 {len(result)} segments detected by Whisper")

    speaker_genders = {}
    if ENABLE_DIARIZATION:
        speaker_segs = detect_speakers(audio_path)
        result = assign_speakers_to_segments(result, speaker_segs)
        if ENABLE_GENDER_DETECTION and speaker_segs:
            speaker_genders = detect_speaker_genders(audio_path, speaker_segs)
    else:
        for seg in result:
            seg["speaker"] = "SPEAKER_01"

    unique_speakers = list(set(seg.get("speaker", "SPEAKER_01") for seg in result))
    for sp in unique_speakers:
        speaker_genders.setdefault(sp, "unknown")

    return {
        "text": " ".join(s["text"] for s in result),
        "segments": result,
        "language": info.language,
        "engine": "Whisper",
        "model": WHISPER_MODEL,
        "speakers": unique_speakers,
        "speaker_genders": speaker_genders,
    }


# ============================================
# SARVAM TRANSCRIPTION (Hinglish)
# ============================================
def transcribe_sarvam(audio_path: str) -> dict:
    """Transcribe with Sarvam Batch API (supports Hinglish + diarization)."""
    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY is not set in .env")

    from sarvamai import SarvamAI

    print(f"  🌐 Mode: Hinglish (Sarvam Batch API)")
    client = SarvamAI(api_subscription_key=SARVAM_API_KEY)

    job_kwargs = {
        "model": SARVAM_STT_MODEL,
        "mode": "transcribe",
        "language_code": SARVAM_STT_LANGUAGE,
        "with_diarization": True,
    }
    if SARVAM_NUM_SPEAKERS:
        job_kwargs["num_speakers"] = int(SARVAM_NUM_SPEAKERS)

    job = client.speech_to_text_job.create_job(**job_kwargs)
    job.upload_files(file_paths=[audio_path])
    job.start()

    _run_with_loader(job.wait_until_complete, "🎧 Sarvam transcribing + diarizing")

    file_results = job.get_file_results()
    if not file_results.get("successful"):
        failed = file_results.get("failed", [])
        err = failed[0]["error_message"] if failed else "unknown error"
        raise RuntimeError(f"Sarvam batch job failed: {err}")

    output_dir = "temp/sarvam_batch_output"
    os.makedirs(output_dir, exist_ok=True)
    job.download_outputs(output_dir=output_dir)

    output_files = [f for f in os.listdir(output_dir) if f.endswith(".json")]
    if not output_files:
        raise RuntimeError("Sarvam batch job succeeded but no output JSON found")

    with open(os.path.join(output_dir, output_files[0]), "r", encoding="utf-8") as f:
        result_data = json.load(f)

    full_text = result_data.get("transcript", "") or ""
    diarized = result_data.get("diarized_transcript", {}) or {}
    entries = diarized.get("entries", [])

    segments = []
    speakers_in_order = []
    for entry in entries:
        speaker_id = entry.get("speaker_id", "0")
        try:
            speaker_label = f"SPEAKER_{int(speaker_id):02d}"
        except (TypeError, ValueError):
            speaker_label = f"SPEAKER_{speaker_id}"
        if speaker_label not in speakers_in_order:
            speakers_in_order.append(speaker_label)
        segments.append({
            "start": entry.get("start_time_seconds", 0),
            "end": entry.get("end_time_seconds", 0),
            "speaker": speaker_label,
            "text": entry.get("transcript", ""),
        })

    if not segments:
        segments = [{"start": 0, "end": 0, "speaker": "SPEAKER_00", "text": full_text}]
        speakers_in_order = ["SPEAKER_00"]

    speaker_genders = {sp: "unknown" for sp in speakers_in_order}
    if ENABLE_GENDER_DETECTION:
        detected = detect_speaker_genders(audio_path, segments)
        speaker_genders.update(detected)

    return {
        "text": full_text.strip(),
        "segments": segments,
        "language": result_data.get("language_code", SARVAM_STT_LANGUAGE),
        "engine": "Sarvam Batch API",
        "model": SARVAM_STT_MODEL,
        "speakers": speakers_in_order,
        "speaker_genders": speaker_genders,
    }


# ============================================
# LANGGRAPH NODE
# ============================================
def transcription_node(state: DubbingState) -> dict:
    """Node 2 — transcribe audio + detect speakers."""
    audio_path = state.get("audio_path")
    if not audio_path:
        raise ValueError("audio_path is missing from LangGraph state")
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    _load_models()

    language_mode = state.get("language_mode", "english")
    print(f"  📁 Audio: {audio_path}")

    if language_mode.lower() == "hinglish":
        result = transcribe_sarvam(audio_path)
    else:
        result = transcribe_whisper(audio_path)

    # Save transcription JSON for reference
    os.makedirs("temp", exist_ok=True)
    with open("temp/transcription.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"  💾 Transcription saved: temp/transcription.json")

    speakers = result.get("speakers", [])
    speaker_genders = result.get("speaker_genders", {})
    segments = result.get("segments", [])

    print(f"  📝 Segments: {len(segments)} | 👥 Speakers: {len(speakers)}")
    if speaker_genders:
        for sp, g in speaker_genders.items():
            print(f"     {sp}: {g}")

    return {
        "segments": segments,
        "speakers": speakers,
        "speaker_genders": speaker_genders,
        "detected_language": result.get("language", "en"),
    }
