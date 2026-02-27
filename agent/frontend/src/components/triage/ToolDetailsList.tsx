"use client";

import type { ToolDetail } from "@/lib/types";
import { TOOL_LABELS } from "@/lib/types";

interface ToolDetailsListProps {
  details: ToolDetail[];
}

/** Renders per-tool execution summaries as a 2-column card grid. */
export function ToolDetailsList({ details }: ToolDetailsListProps) {
  if (details.length === 0) return null;

  return (
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
      {details.map((detail) => (
        <div
          key={detail.tool_name}
          className="rounded-lg border border-slate-200 px-3 py-2"
        >
          <div className="flex items-center gap-1.5">
            {detail.success ? (
              <svg
                className="h-3.5 w-3.5 flex-shrink-0 text-confidence-high"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            ) : (
              <svg
                className="h-3.5 w-3.5 flex-shrink-0 text-safety-alert"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            )}
            <span className="text-xs font-medium text-slate-700">
              {TOOL_LABELS[detail.tool_name] ?? detail.tool_name}
            </span>
          </div>
          {detail.data_summary && (
            <p className="mt-1 text-xs text-slate-500">{detail.data_summary}</p>
          )}
          {detail.error && (
            <p className="mt-1 text-xs text-safety-alert">{detail.error}</p>
          )}
        </div>
      ))}
    </div>
  );
}
