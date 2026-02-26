"use client";

import { useEffect, useState } from "react";
import type { EvalDashboardResponse } from "@/lib/types";
import { getEvalDashboard } from "@/lib/api";
import { EvalTrendChart } from "./EvalTrendChart";
import { EvalCaseTable } from "./EvalCaseTable";

const PASS_THRESHOLD = 3.5;

function SummaryCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-4 py-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-xl font-semibold text-slate-800">{value}</p>
      {sub && <p className="text-xs text-slate-400">{sub}</p>}
    </div>
  );
}

/** Main eval dashboard with summary cards, trend chart, and case table. */
export function EvalDashboard() {
  const [data, setData] = useState<EvalDashboardResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getEvalDashboard()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load eval data"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <span className="animate-pulse text-sm text-slate-500">Loading eval data...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  if (!data || (data.cases.length === 0 && data.history.length === 0)) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-8 text-center">
        <p className="text-sm text-slate-500">No eval data available.</p>
        <p className="mt-1 text-xs text-slate-400">
          Run <code className="rounded bg-slate-100 px-1">pytest -m eval</code> to generate results.
        </p>
      </div>
    );
  }

  const run = data.latest_run;
  const totalCases = data.cases.length || run?.num_cases || 0;
  const passCount = data.cases.filter((c) => c.composite >= PASS_THRESHOLD).length;
  const passRate = totalCases > 0 ? passCount / totalCases : (run?.pass_rate ?? 0);
  const meanComposite = data.cases.length > 0
    ? data.cases.reduce((s, c) => s + c.composite, 0) / data.cases.length
    : (run?.mean_composite ?? 0);

  // Find weakest dimension across failing cases
  const failingCases = data.cases.filter((c) => c.composite < PASS_THRESHOLD);
  const dimensions = ["clinical", "safety", "attribution", "completeness", "clarity"] as const;
  let weakestDim = "";
  if (failingCases.length > 0) {
    const dimAvgs = dimensions.map((d) => ({
      dim: d,
      avg: failingCases.reduce((s, c) => s + c[d], 0) / failingCases.length,
    }));
    dimAvgs.sort((a, b) => a.avg - b.avg);
    weakestDim = dimAvgs[0].dim;
  }

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <SummaryCard label="Total Cases" value={String(totalCases)} />
        <SummaryCard
          label="Pass Rate"
          value={`${(passRate * 100).toFixed(0)}%`}
          sub={`>= ${PASS_THRESHOLD} composite`}
        />
        <SummaryCard label="Mean Composite" value={meanComposite.toFixed(2)} sub="out of 5.0" />
        <SummaryCard
          label="P50 Latency"
          value={run?.p50_latency_ms != null ? `${run.p50_latency_ms.toFixed(0)}ms` : "—"}
        />
        <SummaryCard
          label="Total Cost"
          value={
            run?.mean_cost_usd != null
              ? `$${(run.mean_cost_usd * totalCases).toFixed(2)}`
              : "—"
          }
          sub={run?.mean_cost_usd != null ? `$${run.mean_cost_usd.toFixed(4)}/query` : undefined}
        />
      </div>

      {/* Failure Breakdown */}
      {failingCases.length > 0 && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3">
          <h3 className="text-sm font-medium text-red-800">
            {failingCases.length} failing case{failingCases.length > 1 ? "s" : ""}
          </h3>
          <p className="mt-0.5 text-xs text-red-600">
            Weakest dimension: <span className="font-medium">{weakestDim}</span>
          </p>
        </div>
      )}

      {/* Trend Chart */}
      {data.history.length >= 2 && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <EvalTrendChart history={data.history} />
        </div>
      )}

      {/* Case Table */}
      {data.cases.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <EvalCaseTable cases={data.cases} />
        </div>
      )}
    </div>
  );
}
