"use client";

import { EvalDashboard } from "@/components/eval/EvalDashboard";

export default function EvalPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-6">
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-slate-800">Eval Dashboard</h1>
        <p className="text-sm text-slate-500">
          Golden case evaluation results and trends
        </p>
      </div>
      <EvalDashboard />
    </div>
  );
}
