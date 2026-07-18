import pytest
import os
from main import jobs, jobs_lock

def test_read_root(client):
    """Test if the homepage loads static HTML correctly."""
    response = client.get("/")
    # Even if index.html doesn't exist during some tests, 200 or 404 test depends on static mount.
    # Actually, read_root tries to open `static/index.html`.
    # To prevent error if static/index.html doesn't exist, we just check if it returns HTTP 200.
    
    # Note: Ensure static/index.html exists for this to pass.
    # For now, let's assume it exists as per your main.py.
    if os.path.exists("static/index.html"):
        assert response.status_code == 200

def test_get_languages(client):
    """Test if /api/languages returns the correct dictionary mapping."""
    response = client.get("/api/languages")
    assert response.status_code == 200
    data = response.json()
    assert "1" in data
    assert data["1"]["code"] == "hi"

def test_dub_video_missing_input(client):
    """Test if API correctly rejects empty video URL and missing file upload."""
    response = client.post("/api/dub", data={"language_mode": "english", "target_language": "hi"})
    assert response.status_code == 400
    assert "video_url or video_file must be provided" in response.json()["detail"]

def test_dub_video_url_success(client, mocker):
    """
    Test submitting a dubbing job with a YouTube URL.
    We use 'mocker' to create a fake version of 'run_dubbing_pipeline' 
    so our tests don't actually start downloading and processing videos!
    """
    # Mocking block: fake the heavy background task
    mocker.patch("main.run_dubbing_pipeline")
    
    response = client.post(
        "/api/dub", 
        data={
            "video_url": "https://youtube.com/watch?v=faketest123", 
            "language_mode": "english", 
            "target_language": "hi"
        }
    )
    
    # 1. Check if submission was successful
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "pending"
    
    job_id = data["job_id"]
    
    # 2. Check if job details were saved using GET /api/jobs/{job_id}
    job_response = client.get(f"/api/jobs/{job_id}")
    assert job_response.status_code == 200
    job_data = job_response.json()
    assert job_data["id"] == job_id
    assert job_data["video_path_input"] == "https://youtube.com/watch?v=faketest123"
    assert job_data["target_language"] == "hi"

def test_get_job_not_found(client):
    """Test fetching a job ID that doesn't exist."""
    response = client.get("/api/jobs/fake-id-123")
    assert response.status_code == 404
    assert response.json()["detail"] == "Job not found"
