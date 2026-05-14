# LocalVoice — Open Source Voice AI

A full voice AI pipeline running 100% locally using open-source models from Hugging Face.

```
Mic → WebSocket → Whisper (STT) → Qwen 2.5 (LLM) → Kokoro (TTS) → Speaker
```

![Workflow Architecture](./assets/architecture.png)
![Docker architecture](./assets/dockerarch.png)



## Models

| Stage | Model | Size | Notes |
|-------|-------|------|-------|
| STT   | `openai/whisper-small` | ~240 MB | CPU-friendly, accurate |
| LLM   | `Qwen/Qwen2.5-0.5B-Instruct` | ~1 GB (4-bit) | Fast, good quality for size |
| TTS   | `hexgrad/Kokoro-82M` | ~330 MB | Best open-source TTS at this size |


## Latency targets

| Stage | Target |
|-------|--------|
| STT (Whisper small) | < 400 ms |
| LLM first token | < 300 ms |
| TTS first audio chunk | < 200 ms |
| End-to-end (time to first audio) | < 1 second |

## Project structure

```
localvoice/
├── README.md
├── docker-compose.yml
│
├── api/                        # FastAPI backend
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                 # FastAPI app + WebSocket endpoint
│   ├── pipeline.py             # orchestration
│   ├── models/
│   │   ├── stt.py              # Whisper wrapper
│   │   ├── llm.py              # Qwen wrapper
│   │   └── tts.py              # Kokoro wrapper
│   └── .env.example
│
├── client/                     # React frontend
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx             # Main component
│       ├── hooks/
│       │   ├── useWebSocket.js # WS connection management
│       │   └── useAudioRecorder.js  # Mic → PCM chunks
│       └── components/
│           ├── VoiceButton.jsx
│           └── TranscriptDisplay.jsx
│
└── docker/
    └── .env                    # Runtime env vars
```

## Quickstart

### Prerequisites
- Docker + Docker Compose
- 8 GB RAM, 5 GB free disk (for models)

### Run

```bash
git clone https://github.com/salisai/voiceai.git
cd localvoice

# First run: downloads models (~1.6 GB, one time only)
docker-compose up --build

# Open browser
open http://localhost:3000
```

Models are cached in a Docker volume. Second run starts in ~10 seconds.

### Development (without Docker)

**Backend:**
```bash
cd api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd client
npm install
npm run dev
```

## Architecture decisions

- **WebSocket** for audio streaming. Keeps latency low by avoiding per-request overhead.
- **Streaming TTS** — audio is sent back in chunks as it's synthesized, not after full generation.
- **Sentence-level LLM → TTS handoff** — TTS starts after the first sentence, not after the full LLM response.
- **Models loaded once** at startup and held in memory — no per-request model loading.

