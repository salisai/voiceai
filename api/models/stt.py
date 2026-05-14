"""
STT wrapper — openai/whisper-small
Transcribes raw audio bytes to text.
Audio arrives as raw PCM from the browser (16kHz, 16-bit, mono).
"""

import io
import logging
import numpy as np
import whisper
import soundfile as sf

log = logging.getLogger("stt")

MODEL_NAME = "small"  # ~240 MB. Use "base" for faster / less accurate.


class STTModel:
    def __init__(self):
        log.info(f"Loading Whisper {MODEL_NAME}...")
        self.model = whisper.load_model(MODEL_NAME)
        log.info("Whisper ready")

    def transcribe(self, audio_bytes: bytes) -> str:
        """
        Accept raw PCM bytes (16kHz, 16-bit, mono) and return transcript string.
        """
        try:
            # Convert raw PCM bytes to float32 numpy array
            audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

            # Whisper expects float32 at 16kHz
            result = self.model.transcribe(
                audio_array,
                language="en",
                fp16=False,       # CPU inference
                temperature=0.0,  # deterministic
            )
            return result["text"].strip()
        except Exception as e:
            log.error(f"STT error: {e}")
            return ""
