"""
TTS wrapper — hexgrad/Kokoro-82M
Synthesizes text to MP3 audio bytes.
Kokoro is fast (~150ms for a sentence on CPU) and high quality for its size.
"""

import io
import logging
import soundfile as sf
import numpy as np

log = logging.getLogger("tts")

VOICE = "af_heart"   # American female, warm tone. Options: af_heart, af_bella, am_adam
SAMPLE_RATE = 24000  # Kokoro native sample rate


class TTSModel:
    def __init__(self):
        log.info("Loading Kokoro TTS...")
        # Kokoro is imported here to avoid loading at module level
        from kokoro import KPipeline
        self.pipeline = KPipeline(lang_code="a")  # "a" = American English
        log.info("Kokoro TTS ready")

    def synthesize(self, text: str) -> bytes:
        """
        Synthesize text and return WAV bytes.
        Returns empty bytes on failure.
        """
        if not text.strip():
            return b""

        try:
            # Kokoro returns generator of (graphemes, phonemes, audio_array) tuples
            audio_chunks = []
            for _, _, audio in self.pipeline(text, voice=VOICE):
                if audio is not None:
                    audio_chunks.append(audio)

            if not audio_chunks:
                return b""

            # Concatenate all chunks into one array
            full_audio = np.concatenate(audio_chunks)

            # Encode to WAV bytes in memory
            buffer = io.BytesIO()
            sf.write(buffer, full_audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
            return buffer.getvalue()

        except Exception as e:
            log.error(f"TTS error on text {text!r}: {e}")
            return b""
