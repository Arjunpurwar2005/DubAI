# 🎬 AI Video Dubbing Pipeline (FastAPI + LangGraph)

An automated, intelligent, and scalable video dubbing architecture powered by **FastAPI** and **LangGraph**. This project extracts audio from videos (supporting YouTube URLs or local files), transcribes text, performs speaker diarization, translates the script, synthesizes speaker-aware dubbed audio, and seamlessly syncs it back into the original video.

---

## 🌟 Key Features

* **5-Stage State Machine workflow:** Utilizes **LangGraph** to ensure strong deterministic state transitions between processes.
* **YouTube Support Native:** Downloads video/audio automatically via `yt-dlp`.
* **Multi-Model Audio Processing:**
  * **Hinglish Mode:** Leverages the **Sarvam AI Batch STT API** for premium Hinglish transcription and Diarization.
  * **English Mode:** Leverages **faster-whisper** (OpenAI) and **Pyannote/HuggingFace** for local open-source transcription and speaker clustering.
* **Intelligent Text-to-Speech (TTS):** 
  * Generates high-quality regional Indian language voices using **Sarvam AI (bulbul:v2)**.
  * Generates native foreign languages (e.g. Spanish, English) using **Edge-TTS Neural voices**.
* **Audio-Video Synchronization:** Prevents timeline drift by smartly padding or speed-fitting audio using FFmpeg and MoviePy.
* **Comprehensive Testing Suite:** Includes a complete `pytest` architecture mocking heavy AI elements for fast CICD testing.

---

## 🚀 Setup & Installation

### 1. Prerequisites
Ensure you have the following installed on your system:
* **Python 3.10+**
* **FFmpeg:** (Required for audio extraction and video syncing)
  * Windows: Download from [Gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or install via `winget install ffmpeg`. Ensure it is added to your system `PATH`.

### 2. Environment Setup
Clone the repository and create a virtual environment:

```bash
# Clone the repository
git clone <your-repo-url>
cd dubbed

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# On Windows:
.venv\Scripts\activate
# On Mac/Linux:
source .venv/bin/activate
```

### 3. Install Dependencies
Install all required libraries for the application and the testing suite:

```bash
pip install -r requirements.txt
pip install -r requirements-test.txt
```

*(Note: Heavy dependencies like `sarvamai`, `faster-whisper`, `pyannote`, and `edge-tts` might take a moment to install.)*

### 4. Environment Variables (`.env`)
Create a `.env` file in the root directory and add the necessary API keys:

```ini
# --- REQUIRED FOR HINGLISH STT & INDIAN TTS ---
SARVAM_API_KEY=your_sarvam_api_key_here

# --- REQUIRED FOR ENGLISH SPEAKER DIARIZATION ---
HUGGINGFACE_TOKEN=your_hf_token_here
ENABLE_DIARIZATION=true

# --- DEFAULTS ---
WHISPER_MODEL=base
TARGET_LANGUAGE=hi
VIDEO_QUALITY=medium
```

---

## 💻 Usage Instructions

### Method 1: Command Line Interface (CLI)
Run the pipeline directly from your terminal using the interactive helper:

```bash
python run.py
```
*You will be prompted to paste a YouTube URL (or local file path), select the input transcription mode (English/Hinglish), and select your target dubbing language.*

### Method 2: FastAPI & Web Server
Start the backend server for API endpoints and web interface access:

```bash
uvicorn main:app --reload
```
* **UI Access:** Open your browser and navigate to `http://localhost:8000` to interact with the frontend.
* **API Docs:** Open `http://localhost:8000/docs` to view Swagger UI documentation.

---

## 🧪 Testing Suite

This project includes a professionally structured Pytest suite that effectively mocks hardware-intense AI inference models to ensure fast structural testing.

To run all tests (API Endpoints, LangGraph Structure, and Individual State Nodes):
```bash
pytest tests/ -v
```

Specifically test the FastAPI endpoints:
```bash
pytest tests/test_api.py -v
```

---

## 📂 Architecture Mapping

```text
├── app/
│   ├── graph.py                 # Defines the LangGraph workflow structure
│   ├── state.py                 # TypedDict defining the state passed across nodes
│   └── nodes/
│       ├── step1_audio_extraction.py
│       ├── step2_transcription.py
│       ├── step3_translation.py
│       ├── step4_tts.py
│       └── step5_sync.py
├── inputs/                      # Unprocessed videos/audios go here
├── outputs/                     # Final dubbed .mp4 files are saved here
├── temp/                        # Ephemeral runtime cache storage
├── tests/                       # Complete Pytest suite (conftest.py + Node Mocks)
├── main.py                      # FastAPI Backend logic
└── run.py                       # CLI Wrapper
```

===========================================================================
**Built efficiently leveraging Hybrid AI (Local + Cloud compute).**
