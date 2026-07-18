import pytest
from app.nodes.step1_audio_extraction import resolve_video_path, extract_audio_node

def test_resolve_video_path_local(mocker):
    """Test if a local video path is resolved correctly without downloading."""
    # We mock 'os.path.exists' inside the module to pretend the file exists
    mocker.patch("app.nodes.step1_audio_extraction.os.path.exists", return_value=True)
    
    path = resolve_video_path("my_local_video.mp4", "job_123")
    assert path == "my_local_video.mp4"

def test_resolve_video_path_youtube(mocker):
    """Test if providing a YouTube URL triggers the download function."""
    # We mock the download function so yt-dlp doesn't actually run!
    mock_dl = mocker.patch("app.nodes.step1_audio_extraction.download_youtube_video", return_value="inputs/youtube_job_123.mp4")
    
    path = resolve_video_path("https://youtube.com/watch?v=faketest123", "job_123")
    
    assert path == "inputs/youtube_job_123.mp4"
    mock_dl.assert_called_once_with("https://youtube.com/watch?v=faketest123", "job_123")

def test_extract_audio_node(mocker):
    """Test the complete workflow of Node 1."""
    # Mocking external processes
    mocker.patch("app.nodes.step1_audio_extraction.resolve_video_path", return_value="inputs/local.mp4")
    mocker.patch("app.nodes.step1_audio_extraction.extract_audio", return_value="temp/audio_job_123.wav")
    
    state_in = {"video_path": "local.mp4", "job_id": "job_123"}
    state_out = extract_audio_node(state_in)
    
    # Check if the output state dictionary has the correct values
    assert state_out["video_path"] == "inputs/local.mp4"
    assert state_out["audio_path"] == "temp/audio_job_123.wav"
    assert state_out["job_id"] == "job_123"
