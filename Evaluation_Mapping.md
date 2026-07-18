# Project Evaluation Criteria Mapping

This document explicitly maps the project's features and architectural decisions to the standard evaluation matrix to assist reviewers in assessing the deliverables.

---

## 1. Scalability and Performance of Solution
* **Async Processing:** The FastAPI backend utilizes non-blocking `BackgroundTasks`. The main threaded server evaluates HTTP requests instantly without waiting for long-running video pipelines to compile.
* **Stateless Workflow:** The `DubbingState` passed between LangGraph nodes ensures the AI pipeline acts functionally without relying on global mutations.
* **Concurrency Safe:** Basic runtime status mapping (`jobs` dict) uses `threading.Lock()` to prevent race conditions during status polls for multiple simultaneous video generations.
* **Component Lazy-Loading:** Heavy models (like Whisper and Pyannote) are loaded lazily strictly when accessed in `step2_transcription.py`, freeing up RAM when the pipeline isn't actively working.

## 2. Accuracy & Effectiveness of AI Components
* **Dynamic Routing for Quality:** English generation routes purely to `faster-whisper` combined with `pyannote-diarization`. However, Indian contexts are forcefully routed to the **Sarvam AI API**, preventing poor algorithmic translations inside complex Indo-Aryan dialects.
* **Diarization & Gender Awareness:** The Speech-To-Text pipeline extracts speaker timestamps and uses librosa F0 pitch-detection to estimate speaker gender. This ensures the output TTS engines pick female/male voices accurately matching the original video.
* **Time Synchronized Delivery:** Custom algorithmic speed-fitting (`ffmpeg atempo` filters) and silence padding calculate exact frame durations to prevent the dubbed audio from bleeding out of sync over long videos.

## 3. Code Quality, Modularity, and Maintainability
* **State Machine Pattern:** Moving away from a monolithic function, the pipeline uses **LangGraph**. If Step 3 (Translation) fails, the state can be isolated or retried without restarting Step 1 (Download), adhering strictly to the Single Responsibility Principle.
* **Layered File Structure:** Individual node logic is separated cleanly inside the `app/nodes/` directory.

## 4. Ease of Deployment and Operational Readiness
* **Container Ready:** The project includes a `Dockerfile` for standardized server containerization, preventing "it works on my machine" issues.
* **Zero-Touch Setup:** The `run.py` CLI script evaluates the execution environment and dynamically auto-installs missing dependencies behind the scenes without user intervention (e.g. evaluating Deep-Translator & MoviePy).
* **Cross-OS Native Tools:** Scripts handle `yt-dlp` using dynamic python interpreter flags, preventing Windows PATH resolution bugs.

## 5. Completeness of Documentation and Test Coverage
* **Thorough Documentation:** Accompanied by a `Readme.md` (Setup), `design_document.md` (Architecture/Mermaid JS Decisions), and `api_usage.txt` (Costings).
* **Automated CI/CD Testing:** A comprehensive PyTest suite (`tests/` folder) tests all 5 nodes and API points independently.
* **Mocked Boundaries:** Tests use `pytest-mock` to isolate testing from external commercial endpoints (like Sarvam and Edge-TTS) enabling free, massive, and instantaneous unit tests suitable for automated GitHub Action pipelines.
