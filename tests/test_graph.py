from app.graph import graph

def test_graph_compiles():
    """Test if the LangGraph workflow compiles correctly and contains all steps."""
    # Ensure it's not None
    assert graph is not None
    
    # Check that all the required nodes exist in the compiled graph
    nodes = list(graph.nodes.keys())
    assert "extract_audio" in nodes
    assert "transcribe" in nodes
    assert "translate" in nodes
    assert "generate_tts" in nodes
    assert "sync_audio_video" in nodes
