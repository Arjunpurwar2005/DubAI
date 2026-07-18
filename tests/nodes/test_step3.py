import pytest
from app.nodes.step3_translation import translation_node

def test_translation_node(mocker):
    """Test if translation node processes segments correctly."""
    # We mock 'translate_text' so it doesn't make real network calls for translation.
    mocker.patch("app.nodes.step3_translation.translate_text", return_value="Translated Text")
    mocker.patch("app.nodes.step3_translation.os.makedirs")
    mocker.patch("app.nodes.step3_translation.json.dump")
    mocker.patch("builtins.open", mocker.mock_open())
    
    # Fake input state mimicking output of Step 2
    state_in = {
        "segments": [{"start": 0, "end": 1, "speaker": "SPEAKER_01", "text": "Original text"}],
        "speakers": ["SPEAKER_01"],
        "target_language": "hi"
    }
    
    state_out = translation_node(state_in)
    
    # We expect the state to now contain translated fields
    assert len(state_out["translated_segments"]) == 1
    assert state_out["translated_segments"][0]["translated"] == "Translated Text"
    assert state_out["translated_full_text"] == "Translated Text"
    assert state_out["target_language"] == "hi"
    assert "SPEAKER_01" in state_out["speaker_transcripts"]
