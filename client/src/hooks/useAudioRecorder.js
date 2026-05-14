import { useRef, useCallback, useState } from "react";

const SAMPLE_RATE = 16000;  // Whisper expects 16kHz
const CHUNK_MS = 100;       // Send audio every 100ms

export function useAudioRecorder(onChunk) {
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const [recording, setRecording] = useState(false);

  const start = useCallback(async () => {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        sampleRate: SAMPLE_RATE,
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
      },
    });

    streamRef.current = stream;
    const recorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
    recorderRef.current = recorder;

    recorder.ondataavailable = async (e) => {
      if (e.data.size > 0) {
        const arrayBuffer = await e.data.arrayBuffer();
        onChunk(arrayBuffer);
      }
    };

    recorder.start(CHUNK_MS);
    setRecording(true);
  }, [onChunk]);

  const stop = useCallback(() => {
    recorderRef.current?.stop();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    setRecording(false);
  }, []);

  return { start, stop, recording };
}
