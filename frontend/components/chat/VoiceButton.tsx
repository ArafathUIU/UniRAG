"use client";

import { useState, useRef } from "react";
import { Mic, MicOff } from "lucide-react";
import { transcribeAudio } from "@/lib/api";

interface VoiceButtonProps {
  onTranscription: (text: string) => void;
}

export default function VoiceButton({ onTranscription }: VoiceButtonProps) {
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorder = useRef<MediaRecorder | null>(null);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];

      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        try {
          const text = await transcribeAudio(blob);
          onTranscription(text);
        } catch {
          // silently fail
        }
        stream.getTracks().forEach((t) => t.stop());
      };

      recorder.start();
      mediaRecorder.current = recorder;
      setIsRecording(true);
    } catch {
      // permission denied
    }
  };

  const stopRecording = () => {
    mediaRecorder.current?.stop();
    setIsRecording(false);
  };

  return (
    <button
      onClick={isRecording ? stopRecording : startRecording}
      className={`rounded-full p-2 transition-colors ${
        isRecording
          ? "text-red-400 bg-red-900/30 animate-pulse"
          : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
      }`}
      title={isRecording ? "Stop recording" : "Start voice input"}
    >
      {isRecording ? <MicOff size={18} /> : <Mic size={18} />}
    </button>
  );
}
