"use client";

import { useState, useRef } from "react";
import { Send, Paperclip, Mic } from "lucide-react";

interface ChatInputProps {
  onSend: (text: string) => void;
  disabled?: boolean;
}

export default function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [input, setInput] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    const text = input.trim();
    if (!text || disabled) return;
    onSend(text);
    setInput("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="flex items-end gap-2">
      <button
        className="rounded-full p-2 text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800 transition-colors"
        title="Upload file"
      >
        <Paperclip size={18} />
      </button>

      <textarea
        ref={textareaRef}
        value={input}
        onChange={(e) => {
          setInput(e.target.value);
          e.target.style.height = "auto";
          e.target.style.height = `${Math.min(e.target.scrollHeight, 150)}px`;
        }}
        onKeyDown={handleKeyDown}
        placeholder="Ask about Bangladeshi universities..."
        rows={1}
        className="flex-1 resize-none rounded-xl border border-zinc-700 bg-zinc-900 px-4 py-2.5 text-sm text-zinc-100 placeholder-zinc-500 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
        disabled={disabled}
      />

      <button
        onClick={handleSubmit}
        disabled={!input.trim() || disabled}
        className="rounded-full p-2 text-zinc-400 hover:text-blue-400 hover:bg-zinc-800 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
        title="Send message"
      >
        <Send size={18} />
      </button>
    </div>
  );
}
