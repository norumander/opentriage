"use client";

import type { VerificationFinding } from "@/lib/types";

interface FindingsListProps {
  findings: VerificationFinding[];
}

const SEVERITY_STYLES: Record<string, string> = {
  HARD_BLOCK: "text-safety-alert font-semibold",
  SOFT_FLAG: "text-confidence-medium font-medium",
  INFO: "text-slate-600",
};

/** Verification findings list with severity-coded styling. */
export function FindingsList({ findings }: FindingsListProps) {
  if (findings.length === 0) return null;

  return (
    <div className="mt-3">
      <h4 className="text-xs font-medium text-slate-500">Verification Findings</h4>
      <ul className="mt-1 space-y-1.5">
        {findings.map((finding, index) => (
          <li key={`${finding.check_name}-${index}`} className="text-xs">
            <span className={SEVERITY_STYLES[finding.severity] ?? SEVERITY_STYLES.INFO}>
              [{finding.severity}]
            </span>{" "}
            <span className="text-slate-700">{finding.message}</span>
            <span className="ml-1 text-slate-400">({finding.check_name})</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
