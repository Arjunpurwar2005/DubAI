"""
STEP 3: Text Translation
English text ko target language mein translate karein
Support: 10 Languages
"""

import os
import json
from dotenv import load_dotenv

# ============================================
# LOAD ENVIRONMENT
# ============================================
load_dotenv()

TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "hi")
TRANSLATION_ENGINE = os.getenv("TRANSLATION_ENGINE", "google")

# ============================================
# LANGUAGE LIST
# ============================================
LANGUAGES = {
    "1": {"code": "hi", "name": "Hindi", "flag": "🇮🇳"},
    "2": {"code": "es", "name": "Spanish", "flag": "🇪🇸"},
    "3": {"code": "fr", "name": "French", "flag": "🇫🇷"},
    "4": {"code": "de", "name": "German", "flag": "🇩🇪"},
    "5": {"code": "it", "name": "Italian", "flag": "🇮🇹"},
    "6": {"code": "pt", "name": "Portuguese", "flag": "🇵🇹"},
    "7": {"code": "ru", "name": "Russian", "flag": "🇷🇺"},
    "8": {"code": "ja", "name": "Japanese", "flag": "🇯🇵"},
    "9": {"code": "ko", "name": "Korean", "flag": "🇰🇷"},
    "10": {"code": "ar", "name": "Arabic", "flag": "🇸🇦"},
}

# ============================================
# TRANSLATION ENGINE: Google Translate
# ============================================
def translate_google(text, target_lang="hi"):
    """Google Translate se translation karein"""
    try:
        from googletrans import Translator
        translator = Translator()
        translated = translator.translate(text, dest=target_lang)
        return translated.text
    except ImportError:
        print("⚠️ googletrans not installed. Installing...")
        os.system("pip install googletrans==4.0.0-rc1")
        return translate_google(text, target_lang)
    except Exception as e:
        print(f"❌ Google Translate error: {e}")
        return None

# ============================================
# TRANSLATION ENGINE: NLLB (Local)
# ============================================
def translate_nllb(text, target_lang="hin_Deva"):
    """NLLB model se translation karein (100% local)"""
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        
        print("📥 Loading NLLB model...")
        model_name = "facebook/nllb-200-distilled-600M"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        
        # Language codes for NLLB
        lang_codes = {
            "hi": "hin_Deva",
            "es": "spa_Latn",
            "fr": "fra_Latn",
            "de": "deu_Latn",
            "it": "ita_Latn",
            "pt": "por_Latn",
            "ru": "rus_Cyrl",
            "ja": "jpn_Jpan",
            "ko": "kor_Hang",
            "ar": "arb_Arab"
        }
        
        tgt_code = lang_codes.get(target_lang, "hin_Deva")
        
        # Translate
        inputs = tokenizer(text, return_tensors="pt", truncation=True)
        forced_bos_token_id = tokenizer.lang_code_to_id[tgt_code]
        outputs = model.generate(
            **inputs,
            forced_bos_token_id=forced_bos_token_id,
            max_length=200
        )
        result = tokenizer.decode(outputs[0], skip_special_tokens=True)
        return result
        
    except ImportError:
        print("⚠️ transformers not installed. Installing...")
        os.system("pip install transformers sentencepiece accelerate")
        return translate_nllb(text, target_lang)
    except Exception as e:
        print(f"❌ NLLB error: {e}")
        return None

# ============================================
# MAIN TRANSLATION ROUTER
# ============================================
def translate_text(text, target_lang=None):
    """Route to selected translation engine"""
    if target_lang is None:
        target_lang = TARGET_LANGUAGE
    
    print(f"🌐 Translating to: {target_lang}")
    print(f"🔧 Engine: {TRANSLATION_ENGINE}")
    
    if TRANSLATION_ENGINE.lower() == "nllb":
        return translate_nllb(text, target_lang)
    else:
        return translate_google(text, target_lang)

def translate_segments(segments, target_lang=None):
    """All segments ko translate karein"""
    if target_lang is None:
        target_lang = TARGET_LANGUAGE
    
    print(f"\n🔄 Translating {len(segments)} segments...")
    
    translated_segments = []
    for i, seg in enumerate(segments):
        original = seg.get("text", "")
        if not original:
            continue
        
        print(f"  Segment {i+1}/{len(segments)}: Translating...")
        translated = translate_text(original, target_lang)
        
        if translated:
            translated_segments.append({
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
                "original": original,
                "translated": translated
            })
        else:
            print(f"  ⚠️ Segment {i+1} translation failed, keeping original")
            translated_segments.append({
                "start": seg.get("start", 0),
                "end": seg.get("end", 0),
                "original": original,
                "translated": original
            })
    
    print(f"✅ Translation complete!")
    return translated_segments

# ============================================
# SHOW LANGUAGE MENU
# ============================================
def show_languages():
    """10 languages ka menu dikhayein"""
    print("\n" + "="*50)
    print("🌐 SELECT TARGET LANGUAGE")
    print("="*50)
    
    for key, lang in LANGUAGES.items():
        print(f"  {key}. {lang['flag']} {lang['name']} ({lang['code']})")
    
    print("="*50)

def get_language_choice():
    """User se language choice lein"""
    show_languages()
    
    while True:
        choice = input("\n👉 Enter number (1-10) or language code: ").strip().lower()
        
        # Check if number
        if choice in LANGUAGES:
            return LANGUAGES[choice]["code"]
        
        # Check if language code
        for key, lang in LANGUAGES.items():
            if choice == lang["code"]:
                return lang["code"]
        
        print("❌ Invalid choice! Please enter 1-10 or language code (hi, es, fr, etc.)")

# ============================================
# SAVE FUNCTIONS
# ============================================
def save_translated(data, output_path=None):
    """Translated data ko JSON mein save karein"""
    if output_path is None:
        output_path = "temp/translated.json"
    
    os.makedirs("temp", exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Translated saved to: {output_path}")
    return output_path

def preview_translated(segments, target_lang):
    """Translated text ka preview dikhayein"""
    print("\n📝 Translation Preview:")
    print("="*60)
    
    for seg in segments[:3]:
        original = seg.get("original", "")
        translated = seg.get("translated", "")
        print(f"Original:   {original}")
        print(f"Translated: {translated}")
        print("-"*60)
    
    if len(segments) > 3:
        print(f"... and {len(segments) - 3} more segments")
    print("="*60)

# ============================================
# MAIN
# ============================================
def main():
    print("="*60)
    print("🎬 STEP 3: Text Translation")
    print("="*60)
    
    # Check if transcription exists
    transcription_file = "temp/transcription.json"
    
    if not os.path.exists(transcription_file):
        print(f"\n❌ Transcription not found: {transcription_file}")
        print("Please run test_step2.py first!")
        return False
    
    # Load transcription
    with open(transcription_file, "r", encoding="utf-8") as f:
        transcription = json.load(f)
    
    print(f"\n📁 Loaded: {transcription_file}")
    print(f"📊 Segments: {len(transcription.get('segments', []))}")
    
    # Get target language from user
    target_lang = get_language_choice()
    
    print(f"\n🎯 Target Language: {target_lang}")
    print(f"🔧 Engine: {TRANSLATION_ENGINE}")
    
    try:
        # Translate segments
        segments = transcription.get("segments", [])
        
        if not segments:
            # If no segments, translate full text
            text = transcription.get("text", "")
            print(f"\n📝 Translating full text: {text[:50]}...")
            translated = translate_text(text, target_lang)
            
            result = {
                "original_text": text,
                "translated_text": translated,
                "target_language": target_lang,
                "engine": TRANSLATION_ENGINE,
                "segments": []
            }
        else:
            # Translate each segment
            translated_segments = translate_segments(segments, target_lang)
            
            # Combine all translated text
            full_text = " ".join([s["translated"] for s in translated_segments])
            
            result = {
                "original_text": transcription.get("text", ""),
                "translated_text": full_text,
                "target_language": target_lang,
                "engine": TRANSLATION_ENGINE,
                "segments": translated_segments
            }
        
        # Save
        save_path = save_translated(result)
        
        # Preview
        if result["segments"]:
            preview_translated(result["segments"], target_lang)
        else:
            print(f"\n📝 Translation: {result['translated_text']}")
        
        print("\n" + "="*60)
        print("✅ STEP 3 COMPLETED!")
        print("="*60)
        print(f"📝 Saved to: {save_path}")
        print(f"🌐 Target language: {target_lang}")
        print(f"🔧 Engine: {TRANSLATION_ENGINE}")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

if __name__ == "__main__":
    main()