import { useState, useCallback, useRef } from "react";
import { useWebSocket } from "./hooks/useWebSocket";
import { useAudioRecorder } from "./hooks/useAudioRecorder";

const STAGE_LABELS = {
  stt: "Transcribing...",
  llm: "Thinking...",
  tts: "Speaking...",
  no_speech: "No speech detected",
};

export default function App() {
  const [transcript, setTranscript] = useState("");
  const [response, setResponse] = useState("");
  const [stage, setStage] = useState(null);
  const [messages, setMessages] = useState([]);
  const audioQueueRef = useRef([]);
  const playingRef = useRef(false);

  // --- Audio playback queue ---
  const playNextChunk = useCallback(async () => {
    if (playingRef.current || audioQueueRef.current.length === 0) return;
    playingRef.current = true;
    const chunk = audioQueueRef.current.shift();
    try {
      const ctx = new AudioContext();
      const buffer = await ctx.decodeAudioData(chunk);
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(ctx.destination);
      src.onended = () => {
        playingRef.current = false;
        playNextChunk();
      };
      src.start();
    } catch (e) {
      playingRef.current = false;
      playNextChunk();
    }
  }, []);

  const handleAudioChunk = useCallback((arrayBuffer) => {
    audioQueueRef.current.push(arrayBuffer);
    playNextChunk();
  }, [playNextChunk]);

  const handleTranscript = useCallback((text) => {
    setTranscript(text);
  }, []);

  const handleDone = useCallback((text) => {
    setResponse(text);
    setStage(null);
    setMessages((prev) => [
      ...prev,
      { role: "user", text: transcript },
      { role: "assistant", text },
    ]);
  }, [transcript]);

  const { sendAudio, connected } = useWebSocket({
    onTranscript: handleTranscript,
    onAudioChunk: handleAudioChunk,
    onStatus: setStage,
    onDone: handleDone,
    onError: (e) => console.error("WS error:", e),
  });

  const { start, stop, recording } = useAudioRecorder(sendAudio);

  const handleButtonDown = () => { if (connected) start(); };
  const handleButtonUp = () => {
    if (recording) {
      stop();
      setStage("stt");
    }
  };

  return (
    <div className="app">
      <header>
        <h1>LocalVoice</h1>
        <span className={`dot ${connected ? "on" : "off"}`} />
        <span className="conn-label">{connected ? "Connected" : "Connecting..."}</span>
      </header>

      <div className="messages">
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            <span className="role">{m.role === "user" ? "You" : "AI"}</span>
            <p>{m.text}</p>
          </div>
        ))}
        {transcript && stage && (
          <div className="bubble user live">
            <span className="role">You</span>
            <p>{transcript}</p>
          </div>
        )}
      </div>

      {stage && (
        <div className="status-bar">{STAGE_LABELS[stage] ?? stage}</div>
      )}

      <div className="controls">
        <button
          className={`mic-btn ${recording ? "active" : ""}`}
          onMouseDown={handleButtonDown}
          onMouseUp={handleButtonUp}
          onTouchStart={handleButtonDown}
          onTouchEnd={handleButtonUp}
          disabled={!connected}
        >
          {recording ? "Release to send" : "Hold to speak"}
        </button>
      </div>
    </div>
  );
}
