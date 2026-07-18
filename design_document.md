# Architecture & Design Decisions Document
**Project:** AI Automated Video Dubbing Pipeline

---

## 🏗️ 1. Architectural Diagram

The system operates via an asynchronous **FastAPI** backend that delegates heavy video processing tasks to a **LangGraph State Machine**. The pipeline consists of 5 deterministic nodes executing sequentially.

```mermaid
graph TD
    User([User / API Client])
    
    subgraph FastAPI Backend
        API[FastAPI Endpoint: /api/dub]
        JobCache[(In-Memory Job Dictionary)]
    end
    
    subgraph LangGraph Pipeline
        Node1[1. Audio Extraction]
        Node2[2. Transcribe & Diarization]
        Node3[3. Translate Segments]
        Node4[4. Text-To-Speech]
        Node5[5. Audio/Video Sync]
        
        Node1 -->|Extracted Audio| Node2
        Node2 -->|Diarized Transcripts| Node3
        Node3 -->|Translated Script| Node4
        Node4 -->|Dubbed Audio| Node5
        Node5 -->|Final MP4| EndNode[Complete]
    end
    
    User -->|Submit URL/File| API
    API -->|Generate Job ID| JobCache
    API -->|Trigger Background Task| Node1
    
    %% Async callbacks
    JobCache -.->|Status Polling: /api/jobs| User
```

---

## 🧠 2. Core Design Decisions

### A. Why LangGraph for the Workflow?
* **Decision:** Instead of writing one massive Python function, the business logic is split into 5 distinct nodes managed by a `StateGraph`.
* **Reasoning:** Video processing can fail at any stage (e.g., download failure, API timeout). A clear state machine architecture ensures modularity, traceability, and easier debugging. State arguments (`DubbingState`) are strictly typed and passed automatically.

### B. Why FastAPI for the Backend?
* **Decision:** FastAPI was chosen over Flask or Django.
* **Reasoning:** FastAPI natively excels at asynchronous operations. Using its `BackgroundTasks` feature, a user can submit a 10-minute video, immediately receive a HTTP 200 response with a `job_id`, and then independently poll for the status while the heavy LangGraph pipeline runs out-of-band without blocking the server.

### C. The "Hybrid AI" Approach (Local vs Commercial APIs)
* **Decision:** Dynamic routing between local open-source models and paid commercial APIs based on the Target Language context.
* **Reasoning:** 
    * **English/General Mode:** Utilizes Local `faster-whisper` and `pyannote-diarization`. This pushes compute to the hardware and makes the application $0 to operate globally.
    * **Indian Languages Mode (Hinglish):** Routes to **Sarvam AI APIs** (`saaras` & `bulbul`). While this incurs a cost, generic global AI models struggle with deep Indian dialects. Sarvam AI ensures production-grade accuracy and natural-sounding regional dictation, answering the classic trade-off of *Cost vs Quality*.

### D. Audio/Video Timestamp Synchronization
* **Decision:** Implementing custom Speed-Fitting (`ffmpeg atempo`) and silence padding (`pydub`).
* **Reasoning:** Translated audio is rarely the exact same length as the original spoken dialogue. If the Hindi TTS generation is 1.5x longer than the original English spoken segment, the video timeline will drift, creating a "lip-sync" disconnect. The algorithm selectively speeds up or trims audio dynamically to match the absolute millisecond duration of the source speech constraint.
 
### E. Automated PyTest Suite with Extensive Mocking
* **Decision:** Creating an automated test suite (`/tests`) using PyTest and Pytest-Mocker.
* **Reasoning:** Doing API calls to Sarvam or downloading Gigabytes of AI models during a standard test ruins CI/CD scaling (wastes time & money). By applying the Dependency Inversion principle through mocks, we guarantee that the State Machine structurally manipulates inputs exactly as intended, confirming pipeline stability in <1 second instead of minutes.
