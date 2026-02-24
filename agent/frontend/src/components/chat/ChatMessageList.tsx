"use client";

import { useEffect, useRef } from "react";
import type { ChatMessage as ChatMessageType } from "@/lib/types";
import { ChatMessage } from "./ChatMessage";

interface ChatMessageListProps {
  messages: ChatMessageType[];
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
}

export function ChatMessageList({ messages, onFeedback }: ChatMessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center p-8">
        <div className="text-center text-slate-600">
          <p className="text-lg font-medium">No messages yet</p>
          <p className="mt-1 text-sm">Enter a patient ID and describe a clinical concern</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4" role="list" aria-label="Chat messages">
      <div className="mx-auto flex max-w-3xl flex-col gap-4">
        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} onFeedback={onFeedback} />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
