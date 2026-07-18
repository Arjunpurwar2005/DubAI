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
A template file `.env.example` is provided in the repository. Copy it to create your own `.env` file, then fill in your own API keys:

```bash
# On Windows:
copy .env.example .env
# On Mac/Linux:
cp .env.example .env
```

Your `.env` file should contain:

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

> ⚠️ **Note:** `.env` is git-ignored and never committed. Only `.env.example` (with placeholder values) is tracked in the repository.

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

## 🐳 Docker Deployment

### Pull the Pre-built Image
The image is publicly available on Docker Hub, so anyone can pull and run it directly:

```bash
docker pull arjunpurwar12/videodubber:latest
```

### Run Locally with Docker
1. Create a `.env` file in the project root (see [Environment Variables](#4-environment-variables-env) above) with your own API keys.
2. Run the container:

```bash
docker run -d -p 8000:8000 --name videodubber --env-file .env arjunpurwar12/videodubber:latest
```

3. Access the app:
   * **UI:** `http://localhost:8000`
   * **API Docs:** `http://localhost:8000/docs`

4. To check logs or stop the container:

```bash
docker logs videodubber
docker stop videodubber
docker rm videodubber
```

### Build the Image Yourself (Optional)
If you'd prefer to build from source instead of pulling:

```bash
docker build -t videodubber:local .
```

### Cloud Deployment
The same image can be deployed to any cloud provider that supports Docker containers (AWS EC2, Render, DigitalOcean, etc.):

1. Ensure Docker is installed on your cloud server/VM.
2. Pull the image:
   ```bash
   docker pull arjunpurwar12/videodubber:latest
   ```
3. Run it with your environment variables:
   ```bash
   docker run -d -p 8000:8000 --name videodubber --env-file .env arjunpurwar12/videodubber:latest
   ```
4. Open port 8000 in your cloud provider's firewall/security group settings.
5. Access the app at `http://<your-server-ip>:8000`.

### Prerequisites for Full Functionality
To use all features (Hinglish transcription, TTS, speaker diarization), you'll need your own:
* **Sarvam AI API key** — https://sarvam.ai
* **HuggingFace token** with Pyannote model access accepted — https://huggingface.co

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
