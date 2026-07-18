import pytest
from app.nodes.step5_sync import sync_audio_video_node

def test_sync_node(mocker):
    """Test standard video and audio synchronization node."""
    # Mocking os.path.exists so it doesn't fail looking for dummy files
    mocker.patch("app.nodes.step5_sync.os.path.exists", return_value=True)
    
    # Mock 'sync_audio_video' so we don't start FFmpeg/MoviePy which take long
    mocker.patch(
        "app.nodes.step5_sync.sync_audio_video",
        return_value="outputs/final_video_job_123.mp4"
    )
    mocker.patch("app.nodes.step5_sync.os.makedirs")
    mocker.patch("app.nodes.step5_sync.json.dump")
    mocker.patch("builtins.open", mocker.mock_open())
    
    state_in = {
        "job_id": "job_123",
        "video_path": "inputs/my_video.mp4",
        "dubbed_audio_path": "temp/dubbed_audio_job_123.wav"
    }
    
    state_out = sync_audio_video_node(state_in)
    
    assert state_out["final_video_path"] == "outputs/final_video_job_123.mp4"
    assert state_out["job_id"] == "job_123"
