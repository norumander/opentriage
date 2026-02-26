"use client";

import type { EvalRunSummary } from "@/lib/types";

interface EvalTrendChartProps {
  history: EvalRunSummary[];
}

/** CSS-based horizontal bar chart showing mean composite and pass rate across runs. */
export function EvalTrendChart({ history }: EvalTrendChartProps) {
  const runs = history.slice(-10);
  if (runs.length === 0) return null;

  const maxComposite = 5;

  return (
    <div>
      <h3 className="mb-2 text-sm font-medium text-slate-700">Trend (last {runs.length} runs)</h3>
      <div className="space-y-2">
        {runs.map((run, i) => {
          const date = run.timestamp.slice(0, 10);
          const pct = (run.mean_composite / maxComposite) * 100;
          const passColor = run.pass_rate >= 0.8 ? "bg-confidence-high" : run.pass_rate >= 0.6 ? "bg-confidence-medium" : "bg-confidence-low";

          return (
            <div key={`${run.timestamp}-${i}`} className="flex items-center gap-2">
              <span className="w-20 truncate text-xs text-slate-500">{date}</span>
              <div className="relative h-4 flex-1 overflow-hidden rounded bg-slate-100">
                <div
                  className={`h-full rounded ${passColor} transition-all`}
                  style={{ width: `${Math.min(pct, 100)}%` }}
                />
              </div>
              <span className="w-12 text-right font-mono text-xs text-slate-600">
                {run.mean_composite.toFixed(2)}
              </span>
              <span className="w-12 text-right font-mono text-xs text-slate-500">
                {(run.pass_rate * 100).toFixed(0)}%
              </span>
            </div>
          );
        })}
      </div>
      <div className="mt-1 flex justify-end gap-4 text-xs text-slate-400">
        <span>Mean</span>
        <span>Pass%</span>
      </div>
    </div>
  );
}
