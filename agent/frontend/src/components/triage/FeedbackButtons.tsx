"use client";

interface FeedbackButtonsProps {
  messageId: string;
  currentFeedback?: "up" | "down";
  onFeedback: (messageId: string, rating: "up" | "down") => void;
}

/** Thumbs up/down feedback buttons for triage responses. */
export function FeedbackButtons({ messageId, currentFeedback, onFeedback }: FeedbackButtonsProps) {
  return (
    <div className="flex items-center gap-2 border-t border-slate-300 pt-2">
      <span className="text-xs text-slate-500">Was this helpful?</span>
      <button
        type="button"
        aria-label="Thumbs up"
        aria-pressed={currentFeedback === "up"}
        onClick={() => onFeedback(messageId, "up")}
        className={`rounded px-2 py-1 text-sm transition-colors ${
          currentFeedback === "up"
            ? "bg-confidence-high/20 text-confidence-high"
            : "text-slate-400 hover:text-slate-600"
        }`}
      >
        <span aria-hidden="true">👍</span>
      </button>
      <button
        type="button"
        aria-label="Thumbs down"
        aria-pressed={currentFeedback === "down"}
        onClick={() => onFeedback(messageId, "down")}
        className={`rounded px-2 py-1 text-sm transition-colors ${
          currentFeedback === "down"
            ? "bg-confidence-low/20 text-confidence-low"
            : "text-slate-400 hover:text-slate-600"
        }`}
      >
        <span aria-hidden="true">👎</span>
      </button>
    </div>
  );
}
