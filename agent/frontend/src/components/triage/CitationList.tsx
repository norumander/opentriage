"use client";

import { groupCitations } from "@/lib/fhirLabel";

interface CitationListProps {
  citations: string[];
}

/**
 * Grouped FHIR resource citation list with human-readable labels.
 * Citations are always visible per FDA CDS requirements — never hidden behind a click.
 */
export function CitationList({ citations }: CitationListProps) {
  if (citations.length === 0) return null;

  const groups = groupCitations(citations);

  return (
    <div className="mt-3">
      <h4 className="text-xs font-medium text-slate-500">Sources Consulted</h4>
      <ul className="mt-1 space-y-0.5">
        {groups.map((group) => (
          <li key={group.label} className="flex items-center gap-1.5 text-xs text-slate-600">
            <span className="inline-block h-1.5 w-1.5 rounded-full bg-blue-400" />
            {group.label}
          </li>
        ))}
      </ul>
    </div>
  );
}
