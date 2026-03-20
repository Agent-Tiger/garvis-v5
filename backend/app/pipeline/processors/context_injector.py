"""
ContextInjectorProcessor — Phase 1 passthrough, Phase 2 RAG injector.

In Phase 1 this processor is a no-op: it receives every frame from the
pipeline and forwards it downstream unchanged. Its position in the pipeline
sits between the LLM user-response aggregator and the LLM service so that,
in Phase 2, retrieved context (vector search results, web search snippets,
document chunks) can be injected into the LLM context frame before the
language model sees the user's message. In that phase this class will hold
references to the retrieval clients and will augment OpenAILLMContext frames
with relevant passages before passing them on.
"""

from pipecat.processors.frame_processor import FrameProcessor
from pipecat.frames.frames import Frame


class ContextInjectorProcessor(FrameProcessor):
    """Passthrough in Phase 1. Will inject retrieved context in Phase 2."""

    async def process_frame(self, frame: Frame, direction) -> None:
        await self.push_frame(frame, direction)
