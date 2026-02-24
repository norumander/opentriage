"use client";

import { PIPELINE_NODES, NODE_LABELS, type NodeStatus, type PipelineNode } from "@/lib/types";

interface StreamingIndicatorProps {
  nodeStatuses: Record<string, NodeStatus>;
}

function NodeStep({ node, status }: { node: PipelineNode; status: NodeStatus }) {
  return (
    <div className="flex items-center gap-2 py-1">
      <StatusIcon status={status} />
      <span
        className={`text-xs ${
          status === "running"
            ? "font-medium text-slate-800"
            : status === "complete"
              ? "text-slate-500"
              : status === "error"
                ? "text-safety-alert"
                : "text-slate-300"
        }`}
      >
        {NODE_LABELS[node]}
      </span>
    </div>
  );
}

function StatusIcon({ status }: { status: NodeStatus }) {
  switch (status) {
    case "running":
      return (
        <span className="bg-clinical-primary-light inline-block h-2.5 w-2.5 animate-pulse rounded-full" />
      );
    case "complete":
      return <span className="bg-confidence-high inline-block h-2.5 w-2.5 rounded-full" />;
    case "error":
      return <span className="bg-safety-alert inline-block h-2.5 w-2.5 rounded-full" />;
    case "skipped":
      return <span className="inline-block h-2.5 w-2.5 rounded-full bg-slate-300" />;
    default:
      return <span className="inline-block h-2.5 w-2.5 rounded-full border border-slate-300" />;
  }
}

/**
 * Vertical stepper showing 8-node pipeline progress during streaming.
 */
export function StreamingIndicator({ nodeStatuses }: StreamingIndicatorProps) {
  const hasAnyActivity = Object.keys(nodeStatuses).length > 0;
  if (!hasAnyActivity) return null;

  return (
    <div className="rounded-md border border-slate-200 bg-white px-3 py-2" role="status">
      <p className="mb-1 text-xs font-medium text-slate-500">Pipeline Progress</p>
      {PIPELINE_NODES.map((node) => (
        <NodeStep key={node} node={node} status={nodeStatuses[node] ?? "pending"} />
      ))}
    </div>
  );
}
