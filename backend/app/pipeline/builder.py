import logging
from typing import Tuple

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineTask, PipelineParams
from pipecat.transports.network.fastapi_websocket import (
    FastAPIWebsocketTransport,
    FastAPIWebsocketParams,
)
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.google.llm import GoogleLLMService
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext

from app.pipeline.prompts.system_prompt import build_system_prompt
from app.pipeline.processors.context_injector import ContextInjectorProcessor
from app.pipeline.processors.markdown_strip import MarkdownStripProcessor

logger = logging.getLogger(__name__)


async def build_voice_pipeline(
    websocket,
    settings,
) -> Tuple[Pipeline, PipelineTask]:
    """Build and return the Phase 1 Garvis voice pipeline.

    Pipeline order:
        transport.input()
          -> DeepgramSTTService          (STT with server-side VAD/endpointing)
          -> context_aggregator.user()   (accumulates user utterance into context)
          -> ContextInjectorProcessor    (Phase 2+: will inject RAG context)
          -> GoogleLLMService            (Gemini 2.0 Flash, streams tokens)
          -> context_aggregator.assistant() (buffers tokens into sentences)
          -> MarkdownStripProcessor      (strip markdown before TTS reads it)
          -> CartesiaTTSService          (TTS, 16kHz PCM output)
          -> transport.output()

    No Silero VAD — Deepgram handles endpointing server-side.
    No WAV headers — frontend AudioScheduler expects raw Int16 PCM.
    """

    # ------------------------------------------------------------------ #
    # Transport                                                             #
    # audio_in_enabled=True  → receive PCM from browser (REQUIRED)        #
    # vad_enabled=False       → no local VAD; Deepgram handles it         #
    # add_wav_header=False    → frontend expects raw PCM                   #
    # vad_audio_passthrough=True → pass all audio without VAD gating      #
    # ------------------------------------------------------------------ #
    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,       # was missing — this was the bug
            audio_out_enabled=True,
            add_wav_header=False,
            vad_enabled=False,
            vad_audio_passthrough=True,
            audio_in_sample_rate=16000,
            audio_out_sample_rate=16000,
        ),
    )

    # ------------------------------------------------------------------ #
    # STT — Deepgram Nova-2 with server-side VAD + endpointing            #
    # ------------------------------------------------------------------ #
    stt = DeepgramSTTService(
        api_key=settings.DEEPGRAM_API_KEY,
    )

    # ------------------------------------------------------------------ #
    # LLM — Gemini 2.0 Flash                                              #
    # ------------------------------------------------------------------ #
    llm = GoogleLLMService(
        api_key=settings.GEMINI_API_KEY,
        model="models/gemini-2.5-flash",
    )

    # Context carries the conversation history + system prompt through    #
    # the pipeline. create_context_aggregator returns paired              #
    # user/assistant processors that share the same context object.       #
    system_prompt = build_system_prompt()
    context = OpenAILLMContext(
        messages=[{"role": "system", "content": system_prompt}]
    )
    context_aggregator = llm.create_context_aggregator(context)

    # ------------------------------------------------------------------ #
    # Custom processors                                                    #
    # ------------------------------------------------------------------ #
    context_injector = ContextInjectorProcessor()
    markdown_strip = MarkdownStripProcessor()

    # ------------------------------------------------------------------ #
    # TTS — Cartesia sonic-english, 16kHz PCM (matches frontend context)  #
    # ------------------------------------------------------------------ #
    tts = CartesiaTTSService(
        api_key=settings.CARTESIA_API_KEY,
        model_id="sonic-english",
        voice_id="a0e99841-438c-4a64-b679-ae501e7d6091",
        sample_rate=16000,
    )

    # ------------------------------------------------------------------ #
    # Pipeline assembly                                                    #
    # ------------------------------------------------------------------ #
    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            context_aggregator.user(),
            context_injector,
            llm,
            context_aggregator.assistant(),
            markdown_strip,
            tts,
            transport.output(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(allow_interruptions=True),
    )

    # ------------------------------------------------------------------ #
    # Connection lifecycle                                                  #
    # ------------------------------------------------------------------ #
    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("Garvis: client connected — voice pipeline active")

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Garvis: client disconnected — cancelling pipeline task")
        await task.cancel()

    return pipeline, task
