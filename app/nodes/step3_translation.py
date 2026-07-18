"""
Node 3: Translation with Speaker Label Preservation
Logic preserved from test_step3.py.
"""

import os
import json
import sys
import subprocess
import traceback

from dotenv import load_dotenv

from app.state import DubbingState

load_dotenv()

TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "hi")
TRANSLATION_ENGINE = os.getenv("TRANSLATION_ENGINE", "google")

# ============================================
# NLLB LAZY GLOBALS
# ============================================
_nllb_tokenizer = None
_nllb_model = None

NLLB_LANG_CODES = {
    "hi": "hin_Deva", "es": "spa_Latn", "fr": "fra_Latn", "de": "deu_Latn",
    "it": "ita_Latn", "pt": "por_Latn", "ru": "rus_Cyrl", "ja": "jpn_Jpan",
    "ko": "kor_Hang", "ar": "arb_Arab", "bn": "ben_Beng", "ta": "tam_Taml",
    "te": "tel_Telu", "kn": "kan_Knda", "ml": "mal_Mlym", "mr": "mar_Deva",
    "gu": "guj_Gujr", "pa": "pan_Guru", "or": "ory_Orya",
}


def _pip_install(*packages):
    subprocess.check_call([sys.executable, "-m", "pip", "install", *packages, "-q"])


# ============================================
# GOOGLE TRANSLATE
# ============================================
def translate_google(text: str, target_lang: str = "hi") -> str | None:
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        _pip_install("deep-translator")
        from deep_translator import GoogleTranslator
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except Exception as e:
        print(f"  ❌ Google Translate error: {e}")
        return None


# ============================================
# NLLB (LOCAL MODEL)
# ============================================
def _load_nllb():
    global _nllb_tokenizer, _nllb_model
    if _nllb_model is not None:
        return _nllb_tokenizer, _nllb_model
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    except ImportError:
        _pip_install("transformers", "sentencepiece", "accelerate")
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    print("  📥 Loading NLLB model (one-time)...")
    model_name = "facebook/nllb-200-distilled-600M"
    _nllb_tokenizer = AutoTokenizer.from_pretrained(model_name)
    _nllb_model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    print("  ✅ NLLB model loaded")
    return _nllb_tokenizer, _nllb_model


def translate_nllb(text: str, target_lang: str = "hi") -> str | None:
    try:
        tokenizer, model = _load_nllb()
        tgt_code = NLLB_LANG_CODES.get(target_lang, "hin_Deva")
        inputs = tokenizer(text, return_tensors="pt", truncation=True)
        forced_bos_token_id = tokenizer.convert_tokens_to_ids(tgt_code)
        outputs = model.generate(**inputs, forced_bos_token_id=forced_bos_token_id, max_length=200)
        return tokenizer.decode(outputs[0], skip_special_tokens=True)
    except Exception as e:
        print(f"  ❌ NLLB error: {e}")
        return None


# ============================================
# TRANSLATION ROUTER
# ============================================
def translate_text(text: str, target_lang: str | None = None) -> str | None:
    if target_lang is None:
        target_lang = TARGET_LANGUAGE
    if TRANSLATION_ENGINE.lower() == "nllb":
        return translate_nllb(text, target_lang)
    return translate_google(text, target_lang)


# ============================================
# SEGMENT TRANSLATION
# ============================================
def translate_segments_with_speakers(segments: list, target_lang: str | None = None) -> dict:
    if target_lang is None:
        target_lang = TARGET_LANGUAGE

    print(f"  🔄 Translating {len(segments)} segments → {target_lang} (engine: {TRANSLATION_ENGINE})")

    translated_segments = []
    speaker_texts: dict = {}

    for i, seg in enumerate(segments):
        original = seg.get("text", "")
        if not original:
            continue

        speaker = seg.get("speaker", "SPEAKER_01")
        translated = translate_text(original, target_lang)

        if translated:
            translated_segments.append({
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
                "speaker": speaker,
                "original": original,
                "translated": translated,
            })
            speaker_texts.setdefault(speaker, []).append(translated)
        else:
            print(f"  ⚠️ Segment {i+1} translation failed, keeping original")
            translated_segments.append({
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
                "speaker": speaker,
                "original": original,
                "translated": original,
            })

    speaker_transcripts = {sp: " ".join(texts) for sp, texts in speaker_texts.items()}
    full_text = " ".join(s["translated"] for s in translated_segments)

    print(f"  ✅ {len(translated_segments)} segments translated")
    return {
        "segments": translated_segments,
        "full_text": full_text,
        "speaker_transcripts": speaker_transcripts,
    }


# ============================================
# LANGGRAPH NODE
# ============================================
def translation_node(state: DubbingState) -> dict:
    """Node 3 — translate transcription segments."""
    segments = state.get("segments")
    if not segments:
        raise ValueError(
            "segments are missing from LangGraph state — "
            "transcription may have produced 0 segments."
        )

    speakers = state.get("speakers", [])
    speaker_genders = state.get("speaker_genders", {})
    target_lang = state.get("target_language", TARGET_LANGUAGE)

    print(f"  📊 Segments: {len(segments)} | 👥 Speakers: {len(speakers)}")
    print(f"  🌐 Target language: {target_lang} | 🔧 Engine: {TRANSLATION_ENGINE}")

    translation_result = translate_segments_with_speakers(segments, target_lang)

    # Persist to disk for reference
    save_data = {
        "original_text": " ".join(s.get("text", "") for s in segments),
        "translated_text": translation_result["full_text"],
        "target_language": target_lang,
        "engine": TRANSLATION_ENGINE,
        "segments": translation_result["segments"],
        "speaker_transcripts": translation_result["speaker_transcripts"],
        "speakers": speakers,
        "speaker_genders": speaker_genders,
    }
    os.makedirs("temp", exist_ok=True)
    with open("temp/translated.json", "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)
    print("  💾 Translation saved: temp/translated.json")

    return {
        "translated_segments": translation_result["segments"],
        "translated_full_text": translation_result["full_text"],
        "speaker_transcripts": translation_result["speaker_transcripts"],
        "target_language": target_lang,
    }
