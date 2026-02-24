"use client";

import type { QueryClassification } from "@/lib/types";

const TAG_STYLES: Record<QueryClassification, string> = {
  SYMPTOM: "bg-blue-100 text-blue-800",
  MEDICATION: "bg-purple-100 text-purple-800",
  GENERAL: "bg-slate-100 text-slate-700",
  OUT_OF_SCOPE: "bg-amber-100 text-amber-800",
  UNSAFE: "bg-red-100 text-red-800",
};

interface ClassificationTagProps {
  classification: QueryClassification;
}

/** Category pill badge for query classification. */
export function ClassificationTag({ classification }: ClassificationTagProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${TAG_STYLES[classification] ?? TAG_STYLES.GENERAL}`}
    >
      {classification}
    </span>
  );
}
