/** Map raw FHIR citations to human-readable labels. */

export interface GroupedCitation {
  label: string;
  count: number;
}

const RESOURCE_LABELS: Record<string, string> = {
  Patient: "Patient Demographics",
  Condition: "Clinical Condition",
  MedicationRequest: "Medication Order",
  Observation: "Vital Sign / Observation",
  AllergyIntolerance: "Allergy Record",
  Encounter: "Clinical Encounter",
  Procedure: "Procedure",
  Immunization: "Immunization Record",
  DiagnosticReport: "Diagnostic Report",
};

const EXTERNAL_LABELS: Record<string, string> = {
  rxnorm: "RxNorm Drug Database",
  openfda: "OpenFDA Drug Database",
};

/** Convert a single FHIR reference (e.g. "Condition/cond-001") to a label. */
export function fhirLabel(citation: string): string {
  const lower = citation.toLowerCase();

  for (const [key, label] of Object.entries(EXTERNAL_LABELS)) {
    if (lower.includes(key)) return label;
  }

  const resourceType = citation.split("/")[0];
  return RESOURCE_LABELS[resourceType] ?? citation;
}

/** Pluralize a label when count > 1. */
function pluralize(label: string, count: number): string {
  if (count <= 1) return label;
  if (label.endsWith("y") && !label.endsWith("ey")) {
    return label.slice(0, -1) + "ies";
  }
  if (label.endsWith("s")) return label + "es";
  return label + "s";
}

/** Group and deduplicate citations by their label. */
export function groupCitations(citations: string[]): GroupedCitation[] {
  const counts = new Map<string, number>();

  for (const c of citations) {
    const label = fhirLabel(c);
    counts.set(label, (counts.get(label) ?? 0) + 1);
  }

  return Array.from(counts.entries()).map(([label, count]) => ({
    label: count > 1 ? `${pluralize(label, count)} (${count} records)` : label,
    count,
  }));
}
