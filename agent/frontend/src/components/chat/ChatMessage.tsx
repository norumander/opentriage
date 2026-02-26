"use client";

import { memo } from "react";
import type { ChatMessage as ChatMessageType } from "@/lib/types";
import { TriageResult } from "@/components/triage/TriageResult";
import { StreamingIndicator } from "./StreamingIndicator";

interface ChatMessageProps {
  message: ChatMessageType;
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
}

export const ChatMessage = memo(function ChatMessage({ message, onFeedback }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}
      role="listitem"
      aria-label={`${isUser ? "Your" : "Agent"} message`}
    >
      <div
        className={`max-w-[80%] rounded-lg px-4 py-3 ${
          isUser
            ? "bg-clinical-primary text-white"
            : "border border-slate-400 bg-slate-100 text-slate-800"
        }`}
      >
        {message.isStreaming && !message.content ? (
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-sm text-slate-700">
              <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-slate-600" />
              Processing...
            </div>
            {message.nodeStatuses && (
              <StreamingIndicator
                nodeStatuses={message.nodeStatuses}
                toolDetails={message.toolDetails}
              />
            )}
          </div>
        ) : message.triageResponse ? (
          <TriageResult
            response={message.triageResponse}
            messageId={message.id}
            currentFeedback={message.feedback}
            onFeedback={onFeedback}
          />
        ) : message.role === "agent" && !message.isStreaming && message.content ? (
          <div className="flex items-start gap-2 text-sm">
            <span className="text-safety-alert mt-0.5 font-bold">!</span>
            <span className="text-slate-700">{message.content}</span>
          </div>
        ) : (
          <div className="text-sm whitespace-pre-wrap">{message.content}</div>
        )}
        <time
          className={`mt-1 block text-xs ${isUser ? "text-white/70" : "text-slate-600"}`}
          dateTime={new Date(message.timestamp).toISOString()}
        >
          {new Date(message.timestamp).toLocaleTimeString(undefined, {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </time>
      </div>
    </div>
  );
});
