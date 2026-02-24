"use client";

import { PIPELINE_NODES, NODE_LABELS, type PipelineNode } from "@/lib/types";

interface NodeTimingsProps {
  timings: Record<string, number>;
}

/** Per-node timing bars showing execution time for each pipeline node. */
export function NodeTimings({ timings }: NodeTimingsProps) {
  const entries = PIPELINE_NODES.filter((node) => timings[node] != null).map((node) => ({
    node,
    label: NODE_LABELS[node as PipelineNode],
    ms: timings[node],
  }));

  if (entries.length === 0) return null;

  const maxMs = Math.max(...entries.map((e) => e.ms), 1);
  const totalMs = entries.reduce((sum, e) => sum + e.ms, 0);

  return (
    <div>
      <div className="mb-2 flex justify-between text-xs text-slate-500">
        <span>Node Timings</span>
        <span>Total: {totalMs.toLocaleString()}ms</span>
      </div>
      <div className="space-y-1.5">
        {entries.map((entry) => (
          <div key={entry.node} className="flex items-center gap-2">
            <span className="w-28 truncate text-xs text-slate-600">{entry.label}</span>
            <div className="relative h-3 flex-1 overflow-hidden rounded-full bg-slate-100">
              <div
                className="bg-clinical-primary-light h-full rounded-full transition-all"
                style={{ width: `${(entry.ms / maxMs) * 100}%` }}
              />
            </div>
            <span className="w-16 text-right font-mono text-xs text-slate-500">
              {entry.ms.toLocaleString()}ms
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
