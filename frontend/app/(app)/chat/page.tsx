"use client";

import { ChatInterface } from "@/components/chat/chat-interface";

export default function ChatPage() {
  return (
    <div className="space-y-4">
      <div>
        <p className="text-xs uppercase tracking-wider text-ink-3">AI Chat</p>
        <h1 className="text-2xl font-semibold tracking-tight">Conversational analytics</h1>
        <p className="text-sm text-ink-2">Ask in English. Get SQL, charts, and business actions in seconds.</p>
      </div>
      <ChatInterface />
    </div>
  );
}
