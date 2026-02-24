"use client";

interface CitationListProps {
  citations: string[];
}

/**
 * FHIR resource citation list.
 * Citations are always visible per FDA CDS requirements — never hidden behind a click.
 */
export function CitationList({ citations }: CitationListProps) {
  if (citations.length === 0) return null;

  return (
    <div className="mt-3">
      <h4 className="text-xs font-medium text-slate-500">Sources</h4>
      <ul className="mt-1 space-y-0.5">
        {citations.map((citation) => (
          <li key={citation} className="font-mono text-xs text-slate-600">
            {citation}
          </li>
        ))}
      </ul>
    </div>
  );
}
