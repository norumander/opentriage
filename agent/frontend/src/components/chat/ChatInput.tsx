"use client";

import { useState, useCallback, useRef } from "react";

const MAX_LENGTH = 2000;

interface ChatInputProps {
  onSend: (message: string) => void;
  disabled?: boolean;
  placeholder?: string;
}

export function ChatInput({
  onSend,
  disabled = false,
  placeholder = "Describe the clinical concern...",
}: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const trimmed = value.trim();
  const canSend = trimmed.length > 0 && trimmed.length <= MAX_LENGTH && !disabled;

  const handleSend = useCallback(() => {
    if (!canSend) return;
    onSend(trimmed);
    setValue("");
    textareaRef.current?.focus();
  }, [canSend, trimmed, onSend]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        handleSend();
      }
    },
    [handleSend],
  );

  return (
    <div className="border-t border-slate-400 px-4 py-3">
      <div className="flex gap-2">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder={placeholder}
          rows={2}
          maxLength={MAX_LENGTH}
          className="focus:ring-clinical-primary/20 flex-1 resize-none rounded-md border border-slate-500 bg-white px-3 py-2 text-sm focus:ring-2 focus:outline-none disabled:bg-slate-300"
          aria-label="Clinical query input"
        />
        <button
          onClick={handleSend}
          disabled={!canSend}
          className="bg-clinical-primary hover:bg-clinical-primary/90 self-end rounded-md px-4 py-2 text-sm font-medium text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
          aria-label="Send query"
        >
          Send
        </button>
      </div>
      <div className="mt-1 flex justify-between text-xs text-slate-600">
        <span>Ctrl+Enter to send</span>
        <span aria-live="polite">
          {value.length}/{MAX_LENGTH}
        </span>
      </div>
    </div>
  );
}
