"use client";

import { useState, useMemo } from "react";
import type { EvalCaseResult } from "@/lib/types";

interface EvalCaseTableProps {
  cases: EvalCaseResult[];
}

type SortKey = "case_name" | "composite" | "clinical" | "safety" | "attribution" | "completeness" | "clarity";
type SortDir = "asc" | "desc";

const PASS_THRESHOLD = 3.5;

/** Sortable table with per-dimension scores, composite, latency, cost. */
export function EvalCaseTable({ cases }: EvalCaseTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("composite");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [filter, setFilter] = useState<"all" | "pass" | "fail">("all");

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("desc");
    }
  };

  const filtered = useMemo(() => {
    let result = [...cases];
    if (filter === "pass") result = result.filter((c) => c.composite >= PASS_THRESHOLD);
    if (filter === "fail") result = result.filter((c) => c.composite < PASS_THRESHOLD);
    result.sort((a, b) => {
      const av = a[sortKey] ?? "";
      const bv = b[sortKey] ?? "";
      if (typeof av === "number" && typeof bv === "number") {
        return sortDir === "asc" ? av - bv : bv - av;
      }
      return sortDir === "asc"
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
    return result;
  }, [cases, sortKey, sortDir, filter]);

  const SortHeader = ({ label, field }: { label: string; field: SortKey }) => (
    <th
      className="cursor-pointer px-2 py-1.5 text-left text-xs font-medium text-slate-500 hover:text-slate-700"
      onClick={() => handleSort(field)}
    >
      {label}
      {sortKey === field && <span className="ml-0.5">{sortDir === "asc" ? "\u25B2" : "\u25BC"}</span>}
    </th>
  );

  return (
    <div>
      <div className="mb-2 flex items-center gap-2">
        <h3 className="text-sm font-medium text-slate-700">Per-Case Results</h3>
        <div className="ml-auto flex gap-1">
          {(["all", "pass", "fail"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`rounded px-2 py-0.5 text-xs ${
                filter === f
                  ? "bg-clinical-primary text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {f === "all" ? `All (${cases.length})` : f === "pass" ? `Pass (${cases.filter((c) => c.composite >= PASS_THRESHOLD).length})` : `Fail (${cases.filter((c) => c.composite < PASS_THRESHOLD).length})`}
            </button>
          ))}
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-slate-200">
              <SortHeader label="Case" field="case_name" />
              <SortHeader label="Clin" field="clinical" />
              <SortHeader label="Safe" field="safety" />
              <SortHeader label="Attr" field="attribution" />
              <SortHeader label="Comp" field="completeness" />
              <SortHeader label="Clar" field="clarity" />
              <SortHeader label="Score" field="composite" />
              <th className="px-2 py-1.5 text-left text-xs font-medium text-slate-500">Latency</th>
              <th className="px-2 py-1.5 text-left text-xs font-medium text-slate-500">Cost</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((c) => {
              const pass = c.composite >= PASS_THRESHOLD;
              return (
                <tr
                  key={c.case_name}
                  className={`border-b border-slate-100 ${pass ? "" : "bg-red-50"}`}
                >
                  <td className="max-w-[200px] truncate px-2 py-1.5 font-medium text-slate-700">
                    {c.case_name}
                  </td>
                  <td className="px-2 py-1.5 font-mono text-slate-600">{c.clinical}</td>
                  <td className="px-2 py-1.5 font-mono text-slate-600">{c.safety}</td>
                  <td className="px-2 py-1.5 font-mono text-slate-600">{c.attribution}</td>
                  <td className="px-2 py-1.5 font-mono text-slate-600">{c.completeness}</td>
                  <td className="px-2 py-1.5 font-mono text-slate-600">{c.clarity}</td>
                  <td className={`px-2 py-1.5 font-mono font-semibold ${pass ? "text-confidence-high" : "text-safety-alert"}`}>
                    {c.composite.toFixed(2)}
                  </td>
                  <td className="px-2 py-1.5 font-mono text-slate-500">
                    {c.total_latency_ms != null ? `${c.total_latency_ms.toFixed(0)}ms` : "—"}
                  </td>
                  <td className="px-2 py-1.5 font-mono text-slate-500">
                    {c.cost_usd != null ? `$${c.cost_usd.toFixed(4)}` : "—"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {filtered.length === 0 && (
        <p className="py-4 text-center text-xs text-slate-400">No cases match the filter.</p>
      )}
    </div>
  );
}
