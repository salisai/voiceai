"""
VoicePipeline
Connects STT → LLM → TTS with streaming handoff at sentence boundaries.
Key latency trick: start TTS as soon as the first sentence arrives from LLM,
don't wait for the full response.
"""

import asyncio
import re
import logging
from typing import AsyncGenerator

log = logging.getLogger("pipeline")

SENTENCE_END = re.compile(r'(?<=[.!?])\s+|(?<=[.!?])$')

SYSTEM_PROMPT = (
    "You are a helpful voice assistant. "
    "Keep responses concise and conversational — under 3 sentences unless asked for detail. "
    "Do not use markdown, bullet points, or formatting. Speak naturally."
)


class VoicePipeline:
    def __init__(self, stt, llm, tts):
        self.stt = stt
        self.llm = llm
        self.tts = tts

    async def run(self, audio_bytes: bytes, history: list) -> AsyncGenerator[dict, None]:
        # --- Stage 1: STT ---
        transcript = await asyncio.to_thread(self.stt.transcribe, audio_bytes)
        if not transcript.strip():
            yield {"type": "status", "stage": "no_speech"}
            return

        log.info(f"STT: {transcript!r}")
        yield {"type": "transcript", "text": transcript}

        # Update conversation history
        history.append({"role": "user", "content": transcript})

        # --- Stage 2: LLM (streaming) → Stage 3: TTS (sentence-level) ---
        yield {"type": "status", "stage": "llm"}

        full_response = ""
        sentence_buffer = ""
        first_audio_sent = False

        async for token in self.llm.stream(history, SYSTEM_PROMPT):
            full_response += token
            sentence_buffer += token

            # Check if we have a complete sentence to hand off to TTS
            sentences = SENTENCE_END.split(sentence_buffer)
            if len(sentences) > 1:
                # All but the last fragment are complete sentences
                complete = " ".join(sentences[:-1]).strip()
                sentence_buffer = sentences[-1]

                if complete:
                    if not first_audio_sent:
                        yield {"type": "status", "stage": "tts"}
                        first_audio_sent = True

                    async for audio_chunk in self._synthesize(complete):
                        yield audio_chunk

        # Flush any remaining text
        if sentence_buffer.strip():
            async for audio_chunk in self._synthesize(sentence_buffer.strip()):
                yield audio_chunk

        # Update history with assistant response
        history.append({"role": "assistant", "content": full_response})
        yield {"type": "done", "response_text": full_response}

    async def _synthesize(self, text: str) -> AsyncGenerator[dict, None]:
        """Run TTS in thread and yield audio bytes."""
        audio_bytes = await asyncio.to_thread(self.tts.synthesize, text)
        if audio_bytes:
            yield {"type": "audio", "data": audio_bytes}
