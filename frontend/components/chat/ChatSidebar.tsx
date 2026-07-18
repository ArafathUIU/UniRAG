"use client";

import { useState } from "react";
import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";

const mockSessions = [
  { id: "1", title: "Compare CSE programs", updatedAt: "2026-07-18" },
  { id: "2", title: "BRACU vs NSU tuition", updatedAt: "2026-07-17" },
  { id: "3", title: "UIU admission requirements", updatedAt: "2026-07-16" },
];

export default function ChatSidebar() {
  const [activeId, setActiveId] = useState<string | null>(null);

  return (
    <aside className="w-64 border-r border-zinc-800 bg-zinc-900/50 flex flex-col">
      <div className="p-3 border-b border-zinc-800">
        <button className="flex items-center gap-2 w-full rounded-lg border border-dashed border-zinc-700 px-3 py-2 text-sm text-zinc-400 hover:text-zinc-200 hover:border-zinc-500 transition-colors">
          <Plus size={16} />
          New Chat
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto p-2 space-y-1">
        {mockSessions.map((session) => (
          <button
            key={session.id}
            onClick={() => setActiveId(session.id)}
            className={cn(
              "flex items-center gap-2 w-full rounded-lg px-3 py-2 text-sm text-left transition-colors group",
              activeId === session.id
                ? "bg-zinc-800 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/50"
            )}
          >
            <MessageSquare size={14} className="shrink-0" />
            <span className="truncate flex-1">{session.title}</span>
            <Trash2
              size={14}
              className="shrink-0 opacity-0 group-hover:opacity-100 hover:text-red-400 transition-opacity"
            />
          </button>
        ))}
      </nav>

      <div className="p-3 border-t border-zinc-800 text-xs text-zinc-600">
        UniRAG v0.1
      </div>
    </aside>
  );
}
