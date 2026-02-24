"use client";

interface SafetyAlertProps {
  message: string;
}

/**
 * Red alert banner for blocked queries.
 * Prominently displayed per FDA CDS safety requirements.
 */
export function SafetyAlert({ message }: SafetyAlertProps) {
  return (
    <div
      role="alert"
      className="bg-safety-alert-bg border-safety-alert-border rounded-md border px-4 py-3"
    >
      <div className="flex items-start gap-2">
        <span className="text-safety-alert mt-0.5 text-sm font-bold" aria-hidden="true">
          !!
        </span>
        <div>
          <p className="text-safety-alert text-sm font-semibold">Query Blocked</p>
          <p className="mt-1 text-sm text-slate-700">{message}</p>
        </div>
      </div>
    </div>
  );
}
