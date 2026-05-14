"""
LocalVoice API
- WebSocket endpoint at /ws/voice
- Models loaded once at startup, held in memory
- Pipeline: audio bytes → STT → LLM → TTS → audio chunks back
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import logging

from pipeline import VoicePipeline
from models.stt import STTModel
from models.llm import LLMModel
from models.tts import TTSModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("localvoice")

# --- app state ---
pipeline: VoicePipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    log.info("Loading models — this takes ~30s on first run...")
    stt = STTModel()
    llm = LLMModel()
    tts = TTSModel()
    pipeline = VoicePipeline(stt, llm, tts)
    log.info("All models loaded. Ready.")
    yield
    log.info("Shutting down.")


app = FastAPI(title="LocalVoice API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "models_ready": pipeline is not None}


@app.websocket("/ws/voice")
async def voice_endpoint(ws: WebSocket):
    await ws.accept()
    log.info("Client connected")
    session_history = []  # conversation memory per connection

    try:
        while True:
            # Receive raw audio bytes from browser
            audio_bytes = await ws.receive_bytes()

            # Send interim acknowledgement so UI can show "processing"
            await ws.send_json({"type": "status", "stage": "stt"})

            async for event in pipeline.run(audio_bytes, session_history):
                await ws.send_json(event) if event["type"] != "audio" else await ws.send_bytes(event["data"])

    except WebSocketDisconnect:
        log.info("Client disconnected cleanly")
    except Exception as e:
        log.error(f"Session error: {e}", exc_info=True)
        try:
            await ws.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
