"use client";

import type { TriageResponse } from "@/lib/types";
import { CollapsiblePanel } from "@/components/shared/CollapsiblePanel";
import { NodeTimings } from "./NodeTimings";
import { TokenUsage } from "./TokenUsage";

interface MetricsPanelProps {
  response: TriageResponse;
}

/** Collapsible performance metrics panel showing timings, tokens, and cost. */
export function MetricsPanel({ response }: MetricsPanelProps) {
  const hasTimings = Object.keys(response.node_timings).length > 0;
  const hasTokens = Object.keys(response.token_usage).length > 0;

  if (!hasTimings && !hasTokens) return null;

  return (
    <CollapsiblePanel title="Performance Metrics">
      <div className="space-y-4">
        {hasTimings && <NodeTimings timings={response.node_timings} />}
        {hasTokens && (
          <TokenUsage
            tokenUsage={response.token_usage}
            costUsd={response.cost_usd}
            latencyMs={response.latency_ms}
          />
        )}
      </div>
    </CollapsiblePanel>
  );
}
