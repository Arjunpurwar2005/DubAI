import pytest
from app.nodes.step4_tts import tts_node

def test_tts_node(mocker):
    """Test generating dubbed audio metadata from translation segments."""
    # We mock 'generate_dubbed_audio' to prevent real text-to-speech generation
    # like Edge-TTS API calls, saving time and resources.
    mocker.patch(
        "app.nodes.step4_tts.generate_dubbed_audio",
        return_value=("temp/dubbed_audio_job_123.wav", {"SPEAKER_01": "en-US-JennyNeural"})
    )
    mocker.patch("app.nodes.step4_tts.os.makedirs")
    mocker.patch("app.nodes.step4_tts.json.dump")
    mocker.patch("builtins.open", mocker.mock_open())
    
    state_in = {
        "job_id": "job_123",
        "translated_segments": [{"start": 0, "end": 1, "speaker": "SPEAKER_01", "translated": "Hello"}],
        "speakers": ["SPEAKER_01"],
        "target_language": "en"
    }
    
    state_out = tts_node(state_in)
    
    assert state_out["dubbed_audio_path"] == "temp/dubbed_audio_job_123.wav"
    assert state_out["job_id"] == "job_123"
