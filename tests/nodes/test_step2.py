import pytest
from app.nodes.step2_transcription import transcription_node

def test_transcription_node_english(mocker):
    """Test if English mode correctly calls the Whisper model."""
    # We fake 'os.path.exists' so it doesn't fail checking the audio file
    mocker.patch("app.nodes.step2_transcription.os.path.exists", return_value=True)
    mocker.patch("app.nodes.step2_transcription._load_models")
    mocker.patch("app.nodes.step2_transcription.os.makedirs")
    mocker.patch("app.nodes.step2_transcription.json.dump")
    # Mock the file writing 'open' function so it doesn't write to disk
    mocker.patch("builtins.open", mocker.mock_open())
    
    # Mock the actual expensive whisper process
    mock_whisper = mocker.patch("app.nodes.step2_transcription.transcribe_whisper", return_value={
        "segments": [{"start": 0, "end": 1, "text": "Hello world"}],
        "speakers": ["SPEAKER_01"],
        "speaker_genders": {"SPEAKER_01": "male"},
        "language": "en"
    })
    
    state_in = {"audio_path": "fake_audio.wav", "language_mode": "english"}
    state_out = transcription_node(state_in)
    
    mock_whisper.assert_called_once_with("fake_audio.wav")
    assert state_out["detected_language"] == "en"
    assert len(state_out["segments"]) == 1
    assert state_out["speakers"] == ["SPEAKER_01"]

def test_transcription_node_hinglish(mocker):
    """Test if Hinglish mode correctly routes to the Sarvam API logic."""
    mocker.patch("app.nodes.step2_transcription.os.path.exists", return_value=True)
    mocker.patch("app.nodes.step2_transcription._load_models")
    mocker.patch("app.nodes.step2_transcription.os.makedirs")
    mocker.patch("app.nodes.step2_transcription.json.dump")
    mocker.patch("builtins.open", mocker.mock_open())
    
    mock_sarvam = mocker.patch("app.nodes.step2_transcription.transcribe_sarvam", return_value={
        "segments": [{"start": 0, "end": 1, "text": "Namaste duniya"}],
        "speakers": ["SPEAKER_01"],
        "speaker_genders": {"SPEAKER_01": "unknown"},
        "language": "hi-IN"
    })
    
    state_in = {"audio_path": "fake_audio.wav", "language_mode": "hinglish"}
    state_out = transcription_node(state_in)
    
    mock_sarvam.assert_called_once_with("fake_audio.wav")
    assert state_out["detected_language"] == "hi-IN"
