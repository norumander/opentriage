"use client";

import type { SystemError } from "@/lib/types";

interface SystemErrorsListProps {
  errors: SystemError[];
}

/** System errors list with slate/grey styling, distinct from clinical findings. */
export function SystemErrorsList({ errors }: SystemErrorsListProps) {
  if (errors.length === 0) return null;

  return (
    <div className="mt-3 rounded-md border border-slate-300 bg-slate-50 px-3 py-2">
      <h4 className="flex items-center gap-1.5 text-xs font-medium text-slate-600">
        <span aria-hidden="true">&#128295;</span>
        System Issues
      </h4>
      <ul className="mt-1 space-y-1">
        {errors.map((error, index) => (
          <li key={`${error.node}-${index}`} className="text-xs">
            <span className="font-medium text-slate-500">[{error.error_type}]</span>{" "}
            <span className="text-slate-700">{error.message}</span>
            <span className="ml-1 text-slate-400">({error.node})</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
