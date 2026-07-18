"""
LangGraph graph definition for the video dubbing pipeline.
"""

from langgraph.graph import StateGraph, END

from app.state import DubbingState
from app.nodes.step1_audio_extraction import extract_audio_node
from app.nodes.step2_transcription import transcription_node
from app.nodes.step3_translation import translation_node
from app.nodes.step4_tts import tts_node
from app.nodes.step5_sync import sync_audio_video_node


def build_graph():
    """Build and compile the sequential 5-node dubbing pipeline."""
    workflow = StateGraph(DubbingState)

    workflow.add_node("extract_audio", extract_audio_node)
    workflow.add_node("transcribe", transcription_node)
    workflow.add_node("translate", translation_node)
    workflow.add_node("generate_tts", tts_node)
    workflow.add_node("sync_audio_video", sync_audio_video_node)

    workflow.set_entry_point("extract_audio")

    workflow.add_edge("extract_audio", "transcribe")
    workflow.add_edge("transcribe", "translate")
    workflow.add_edge("translate", "generate_tts")
    workflow.add_edge("generate_tts", "sync_audio_video")
    workflow.add_edge("sync_audio_video", END)

    return workflow.compile()


# Compiled graph (import-safe — no heavy models loaded here)
graph = build_graph()
