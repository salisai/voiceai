import { useEffect, useRef, useCallback, useState } from "react";

const WS_URL = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/ws/voice`
  : "ws://localhost:8000/ws/voice";

const RECONNECT_DELAY_MS = 2000;

export function useWebSocket({ onTranscript, onAudioChunk, onStatus, onDone, onError }) {
  const wsRef = useRef(null);
  const [connected, setConnected] = useState(false);

  const connect = useCallback(() => {
    const ws = new WebSocket(WS_URL);
    ws.binaryType = "arraybuffer";
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);

    ws.onmessage = (event) => {
      if (event.data instanceof ArrayBuffer) {
        onAudioChunk?.(event.data);
        return;
      }
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "transcript") onTranscript?.(msg.text);
        else if (msg.type === "status") onStatus?.(msg.stage);
        else if (msg.type === "done") onDone?.(msg.response_text);
        else if (msg.type === "error") onError?.(msg.message);
      } catch (e) {
        console.error("WS parse error", e);
      }
    };

    ws.onclose = (e) => {
      setConnected(false);
      if (e.code !== 1000) {
        setTimeout(connect, RECONNECT_DELAY_MS);
      }
    };

    ws.onerror = () => onError?.("WebSocket error");
  }, [onTranscript, onAudioChunk, onStatus, onDone, onError]);

  useEffect(() => {
    connect();
    return () => wsRef.current?.close(1000, "unmount");
  }, [connect]);

  const sendAudio = useCallback((audioBytes) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(audioBytes);
    }
  }, []);

  return { sendAudio, connected };
}
