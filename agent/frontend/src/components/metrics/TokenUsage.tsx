"use client";

interface TokenUsageProps {
  tokenUsage: Record<string, number>;
  costUsd: number;
  latencyMs: number;
}

/** Token count and cost display. */
export function TokenUsage({ tokenUsage, costUsd, latencyMs }: TokenUsageProps) {
  const inputTokens = tokenUsage.input_tokens ?? 0;
  const outputTokens = tokenUsage.output_tokens ?? 0;
  const totalTokens = inputTokens + outputTokens;

  return (
    <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs">
      <div className="text-slate-500">Input tokens</div>
      <div className="font-mono text-slate-700">{inputTokens.toLocaleString()}</div>

      <div className="text-slate-500">Output tokens</div>
      <div className="font-mono text-slate-700">{outputTokens.toLocaleString()}</div>

      <div className="text-slate-500">Total tokens</div>
      <div className="font-mono text-slate-700">{totalTokens.toLocaleString()}</div>

      <div className="text-slate-500">Estimated cost</div>
      <div className="font-mono text-slate-700">${costUsd.toFixed(4)}</div>

      {latencyMs > 0 && (
        <>
          <div className="text-slate-500">Total latency</div>
          <div className="font-mono text-slate-700">{latencyMs.toLocaleString()}ms</div>
        </>
      )}
    </div>
  );
}
