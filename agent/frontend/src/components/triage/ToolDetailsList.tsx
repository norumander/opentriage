"use client";

import type { ToolDetail } from "@/lib/types";
import { TOOL_LABELS } from "@/lib/types";

interface ToolDetailsListProps {
  details: ToolDetail[];
}

/** Renders per-tool execution summaries as a list. */
export function ToolDetailsList({ details }: ToolDetailsListProps) {
  if (details.length === 0) return null;

  return (
    <div className="space-y-1.5">
      {details.map((detail) => (
        <div key={detail.tool_name} className="flex items-start gap-2 text-xs">
          <span
            className={`mt-0.5 inline-block h-2 w-2 flex-shrink-0 rounded-full ${
              detail.success ? "bg-confidence-high" : "bg-safety-alert"
            }`}
          />
          <div>
            <span className="font-medium text-slate-700">
              {TOOL_LABELS[detail.tool_name] ?? detail.tool_name}
            </span>
            {detail.data_summary && (
              <span className="ml-1.5 text-slate-500">{detail.data_summary}</span>
            )}
            {detail.error && (
              <span className="ml-1.5 text-safety-alert">{detail.error}</span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
