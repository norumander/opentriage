import { describe, expect, it } from "vitest";
import { fhirLabel, groupCitations } from "@/lib/fhirLabel";

describe("fhirLabel", () => {
  it("maps Patient reference", () => {
    expect(fhirLabel("Patient/946da617-1234-5678-9abc-def012345678")).toBe(
      "Patient Demographics",
    );
  });

  it("maps Condition reference", () => {
    expect(fhirLabel("Condition/cond-001")).toBe("Clinical Condition");
  });

  it("maps MedicationRequest reference", () => {
    expect(fhirLabel("MedicationRequest/med-001")).toBe("Medication Order");
  });

  it("maps Observation reference", () => {
    expect(fhirLabel("Observation/obs-bp-sys-001")).toBe("Vital Sign / Observation");
  });

  it("maps AllergyIntolerance reference", () => {
    expect(fhirLabel("AllergyIntolerance/allergy-001")).toBe("Allergy Record");
  });

  it("maps rxnorm external source", () => {
    expect(fhirLabel("rxnorm")).toBe("RxNorm Drug Database");
  });

  it("maps openfda external source", () => {
    expect(fhirLabel("openfda")).toBe("OpenFDA Drug Database");
  });

  it("returns raw string for unknown resource types", () => {
    expect(fhirLabel("Unknown/xyz-123")).toBe("Unknown/xyz-123");
  });
});

describe("groupCitations", () => {
  it("groups multiple conditions into one entry", () => {
    const groups = groupCitations([
      "Condition/cond-001",
      "Condition/cond-002",
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Clinical Conditions (2 records)");
    expect(groups[0].count).toBe(2);
  });

  it("keeps distinct types separate", () => {
    const groups = groupCitations([
      "Patient/p-001",
      "Condition/cond-001",
      "MedicationRequest/med-001",
    ]);
    expect(groups).toHaveLength(3);
    expect(groups.map((g) => g.label)).toEqual([
      "Patient Demographics",
      "Clinical Condition",
      "Medication Order",
    ]);
  });

  it("groups medications with correct pluralization", () => {
    const groups = groupCitations([
      "MedicationRequest/med-001",
      "MedicationRequest/med-002",
    ]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("Medication Orders (2 records)");
  });

  it("handles empty citations", () => {
    expect(groupCitations([])).toEqual([]);
  });

  it("deduplicates external sources", () => {
    const groups = groupCitations(["rxnorm", "rxnorm"]);
    expect(groups).toHaveLength(1);
    expect(groups[0].label).toBe("RxNorm Drug Databases (2 records)");
  });
});
