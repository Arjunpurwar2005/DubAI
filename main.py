# import os
# import uuid
# import shutil
# import threading
# from typing import Optional
# from fastapi import FastAPI, BackgroundTasks, UploadFile, File, Form, HTTPException
# from fastapi.responses import FileResponse, HTMLResponse
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.staticfiles import StaticFiles

# # Import graph and state
# from app.graph import graph
# from run import LANGUAGES

# app = FastAPI(title="Video Dubbing API", version="1.0.0")

# # Enable CORS for convenience
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Active jobs database
# jobs = {}
# jobs_lock = threading.Lock()

# # Ensure inputs and outputs directories exist
# os.makedirs("inputs", exist_ok=True)
# os.makedirs("outputs", exist_ok=True)
# os.makedirs("static", exist_ok=True)

# # Step info mapping
# STEP_NAMES = {
#     "extract_audio": ("1/5", "Extracting audio"),
#     "transcribe":    ("2/5", "Transcribing audio and detecting speakers"),
#     "translate":     ("3/5", "Translating segments"),
#     "generate_tts":  ("4/5", "Generating dubbed audio"),
#     "sync_audio_video": ("5/5", "Synchronizing audio with video"),
# }

# def run_dubbing_pipeline(job_id: str, initial_state: dict):
#     with jobs_lock:
#         jobs[job_id]["status"] = "running"
#         jobs[job_id]["current_step"] = "Started pipeline"
#         jobs[job_id]["current_step_num"] = "0/5"

#     try:
#         for step_output in graph.stream(initial_state):
#             for node_name, node_state in step_output.items():
#                 if node_name == "__end__":
#                     continue
                
#                 # Check for step mapping
#                 step_num, step_label = STEP_NAMES.get(node_name, ("?", "Processing"))
                
#                 with jobs_lock:
#                     jobs[job_id]["current_step"] = step_label
#                     jobs[job_id]["current_step_num"] = step_num
                    
#                     if node_name == "extract_audio" and node_state:
#                          jobs[job_id]["audio_path"] = node_state.get("audio_path", "")
#                     elif node_name == "transcribe" and node_state:
#                          jobs[job_id]["segments_count"] = len(node_state.get("segments", []))
#                          jobs[job_id]["speakers_count"] = len(node_state.get("speakers", []))
#                     elif node_name == "translate" and node_state:
#                          jobs[job_id]["translated_count"] = len(node_state.get("translated_segments", []))
#                     elif node_name == "generate_tts" and node_state:
#                          jobs[job_id]["dubbed_audio_path"] = node_state.get("dubbed_audio_path", "")
#                     elif node_name == "sync_audio_video" and node_state:
#                          jobs[job_id]["final_video_path"] = node_state.get("final_video_path", "")

#         # Check if final path exists
#         final_video = jobs[job_id].get("final_video_path")
#         if not final_video or not os.path.exists(final_video):
#             raise FileNotFoundError("Pipeline finished but output video file was not found")

#         with jobs_lock:
#             jobs[job_id]["status"] = "completed"
#             jobs[job_id]["current_step"] = "Execution finished"
#             jobs[job_id]["current_step_num"] = "5/5"

#     except Exception as e:
#         import traceback
#         error_msg = str(e)
#         traceback.print_exc()
#         with jobs_lock:
#             jobs[job_id]["status"] = "failed"
#             jobs[job_id]["error"] = error_msg

# @app.post("/api/dub")
# def dub_video(
#     background_tasks: BackgroundTasks,
#     video_url: Optional[str] = Form(None),
#     video_file: Optional[UploadFile] = File(None),
#     language_mode: str = Form("english"),
#     target_language: str = Form("hi")
# ):
#     if not video_url and not video_file:
#         raise HTTPException(status_code=400, detail="Either video_url or video_file must be provided")

#     job_id = str(uuid.uuid4())
#     video_path = ""

#     if video_file:
#         # Save file to inputs/
#         filename = f"uploaded_{job_id}_{video_file.filename}"
#         video_path = os.path.join("inputs", filename)
#         try:
#             with open(video_path, "wb") as buffer:
#                 shutil.copyfileobj(video_file.file, buffer)
#         except Exception as e:
#             raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
#     else:
#         video_path = video_url

#     # Initialize job state
#     with jobs_lock:
#         jobs[job_id] = {
#             "id": job_id,
#             "status": "pending",
#             "video_path_input": video_path,
#             "language_mode": language_mode,
#             "target_language": target_language,
#             "current_step": "Queueing job",
#             "current_step_num": "0/5",
#             "error": None,
#             "final_video_path": None
#         }

#     initial_state = {
#         "video_path": video_path,
#         "language_mode": language_mode,
#         "target_language": target_language
#     }

#     background_tasks.add_task(run_dubbing_pipeline, job_id, initial_state)
#     return {"job_id": job_id, "status": "pending"}

# @app.get("/api/jobs/{job_id}")
# def get_job_status(job_id: str):
#     with jobs_lock:
#         job = jobs.get(job_id)
#     if not job:
#         raise HTTPException(status_code=404, detail="Job not found")
#     return job

# @app.get("/api/jobs/{job_id}/download")
# def download_job_output(job_id: str):
#     with jobs_lock:
#         job = jobs.get(job_id)
#     if not job:
#         raise HTTPException(status_code=404, detail="Job not found")
#     if job["status"] != "completed":
#         raise HTTPException(status_code=400, detail=f"Job is not completed yet (current status: {job['status']})")
    
#     final_video = job.get("final_video_path")
#     if not final_video or not os.path.exists(final_video):
#          raise HTTPException(status_code=404, detail="Output file not found on disk")
         
#     return FileResponse(final_video, media_type="video/mp4", filename=os.path.basename(final_video))

# @app.get("/api/languages")
# def get_supported_languages():
#     # Return mapping
#     return {k: {"code": v[0], "name": v[1]} for k, v in LANGUAGES.items()}

# # Mount static files (index.html)
# app.mount("/static", StaticFiles(directory="static"), name="static")

# # Mount outputs so video player can stream/source directly from it
# app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

# @app.get("/")
# def read_root():
#     return HTMLResponse(content=open("static/index.html", encoding="utf-8").read(), status_code=200)
import os
import uuid
import shutil
import threading
from typing import Optional
from fastapi import FastAPI, BackgroundTasks, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Import graph and state
from app.graph import graph
from run import LANGUAGES

app = FastAPI(title="Video Dubbing API", version="1.0.0")

# Enable CORS for convenience
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active jobs database
jobs = {}
jobs_lock = threading.Lock()

# Ensure inputs and outputs directories exist
os.makedirs("inputs", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Step info mapping
STEP_NAMES = {
    "extract_audio": ("1/5", "Extracting audio"),
    "transcribe":    ("2/5", "Transcribing audio and detecting speakers"),
    "translate":     ("3/5", "Translating segments"),
    "generate_tts":  ("4/5", "Generating dubbed audio"),
    "sync_audio_video": ("5/5", "Synchronizing audio with video"),
}

def run_dubbing_pipeline(job_id: str, initial_state: dict):
    with jobs_lock:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["current_step"] = "Started pipeline"
        jobs[job_id]["current_step_num"] = "0/5"

    try:
        for step_output in graph.stream(initial_state):
            for node_name, node_state in step_output.items():
                if node_name == "__end__":
                    continue
                
                # Check for step mapping
                step_num, step_label = STEP_NAMES.get(node_name, ("?", "Processing"))
                
                with jobs_lock:
                    jobs[job_id]["current_step"] = step_label
                    jobs[job_id]["current_step_num"] = step_num
                    
                    if node_name == "extract_audio" and node_state:
                         jobs[job_id]["audio_path"] = node_state.get("audio_path", "")
                    elif node_name == "transcribe" and node_state:
                         jobs[job_id]["segments_count"] = len(node_state.get("segments", []))
                         jobs[job_id]["speakers_count"] = len(node_state.get("speakers", []))
                    elif node_name == "translate" and node_state:
                         jobs[job_id]["translated_count"] = len(node_state.get("translated_segments", []))
                    elif node_name == "generate_tts" and node_state:
                         jobs[job_id]["dubbed_audio_path"] = node_state.get("dubbed_audio_path", "")
                    elif node_name == "sync_audio_video" and node_state:
                         jobs[job_id]["final_video_path"] = node_state.get("final_video_path", "")

        # Check if final path exists
        final_video = jobs[job_id].get("final_video_path")
        if not final_video or not os.path.exists(final_video):
            raise FileNotFoundError("Pipeline finished but output video file was not found")

        with jobs_lock:
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["current_step"] = "Execution finished"
            jobs[job_id]["current_step_num"] = "5/5"

    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        with jobs_lock:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = error_msg

@app.post("/api/dub")
def dub_video(
    background_tasks: BackgroundTasks,
    video_url: Optional[str] = Form(None),
    video_file: Optional[UploadFile] = File(None),
    language_mode: str = Form("english"),
    target_language: str = Form("hi")
):
    if not video_url and not video_file:
        raise HTTPException(status_code=400, detail="Either video_url or video_file must be provided")

    job_id = str(uuid.uuid4())
    video_path = ""

    if video_file:
        # Save file to inputs/
        filename = f"uploaded_{job_id}_{video_file.filename}"
        video_path = os.path.join("inputs", filename)
        try:
            with open(video_path, "wb") as buffer:
                shutil.copyfileobj(video_file.file, buffer)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
    else:
        video_path = video_url

    # Initialize job state
    with jobs_lock:
        jobs[job_id] = {
            "id": job_id,
            "status": "pending",
            "video_path_input": video_path,
            "language_mode": language_mode,
            "target_language": target_language,
            "current_step": "Queueing job",
            "current_step_num": "0/5",
            "error": None,
            "final_video_path": None
        }

    initial_state = {
        "job_id": job_id,
        "video_path": video_path,
        "language_mode": language_mode,
        "target_language": target_language
    }

    background_tasks.add_task(run_dubbing_pipeline, job_id, initial_state)
    return {"job_id": job_id, "status": "pending"}

@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.get("/api/jobs/{job_id}/download")
def download_job_output(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail=f"Job is not completed yet (current status: {job['status']})")
    
    final_video = job.get("final_video_path")
    if not final_video or not os.path.exists(final_video):
         raise HTTPException(status_code=404, detail="Output file not found on disk")
         
    return FileResponse(final_video, media_type="video/mp4", filename=os.path.basename(final_video))

@app.get("/api/languages")
def get_supported_languages():
    # Return mapping
    return {k: {"code": v[0], "name": v[1]} for k, v in LANGUAGES.items()}

# Mount static files (index.html)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Mount outputs so video player can stream/source directly from it
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")

@app.get("/")
def read_root():
    return HTMLResponse(content=open("static/index.html", encoding="utf-8").read(), status_code=200)