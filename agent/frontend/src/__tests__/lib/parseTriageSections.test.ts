import { describe, expect, it } from "vitest";
import {
  parseTriageSections,
  extractUrgencyLevel,
} from "@/lib/parseTriageSections";

const FULL_RESPONSE = `## Urgency Indicator
Emergent — immediate evaluation recommended.

## Triage Assessment
Patient presents with symptoms consistent with acute coronary syndrome.

## Key Findings
- Elevated blood pressure noted
- History of hypertension on record

## Considerations
- Consider ECG and troponin levels
- No recent lab results available

## Data Sources
- Patient demographics
- Active conditions
- Vital signs

---
*This is decision support only. Clinical judgment should guide all actions.*`;

describe("parseTriageSections", () => {
  it("splits markdown into sections", () => {
    const sections = parseTriageSections(FULL_RESPONSE);
    expect(sections).toHaveLength(5);
    expect(sections[0].id).toBe("urgency-indicator");
    expect(sections[0].title).toBe("Urgency Indicator");
    expect(sections[1].id).toBe("triage-assessment");
    expect(sections[2].id).toBe("key-findings");
    expect(sections[3].id).toBe("considerations");
    expect(sections[4].id).toBe("data-sources");
  });

  it("strips trailing CDS disclaimer", () => {
    const sections = parseTriageSections(FULL_RESPONSE);
    const lastContent = sections[sections.length - 1].content;
    expect(lastContent).not.toContain("decision support only");
  });

  it("falls back to single section when no headings", () => {
    const plain = "This is a plain response with no sections.";
    const sections = parseTriageSections(plain);
    expect(sections).toHaveLength(1);
    expect(sections[0].id).toBe("triage-assessment");
    expect(sections[0].content).toBe(plain);
  });

  it("handles preamble text before first heading", () => {
    const withPreamble = "Some intro text.\n\n## Key Findings\n- Finding one";
    const sections = parseTriageSections(withPreamble);
    expect(sections).toHaveLength(2);
    expect(sections[0].id).toBe("triage-assessment");
    expect(sections[0].content).toBe("Some intro text.");
  });

  it("handles empty content", () => {
    const sections = parseTriageSections("");
    expect(sections).toHaveLength(1);
    expect(sections[0].id).toBe("triage-assessment");
  });
});

describe("extractUrgencyLevel", () => {
  it("extracts emergent", () => {
    const sections = parseTriageSections(FULL_RESPONSE);
    expect(extractUrgencyLevel(sections)).toBe("emergent");
  });

  it("extracts urgent", () => {
    const sections = [
      { id: "urgency-indicator", title: "Urgency Indicator", content: "Urgent — within 1 hour." },
    ];
    expect(extractUrgencyLevel(sections)).toBe("urgent");
  });

  it("extracts semi-urgent", () => {
    const sections = [
      { id: "urgency-indicator", title: "Urgency Indicator", content: "Semi-Urgent — within 4 hours." },
    ];
    expect(extractUrgencyLevel(sections)).toBe("semi-urgent");
  });

  it("extracts non-urgent", () => {
    const sections = [
      { id: "urgency-indicator", title: "Urgency Indicator", content: "Non-Urgent — routine." },
    ];
    expect(extractUrgencyLevel(sections)).toBe("non-urgent");
  });

  it("returns null when no urgency section", () => {
    const sections = [
      { id: "triage-assessment", title: "Triage Assessment", content: "Some text." },
    ];
    expect(extractUrgencyLevel(sections)).toBeNull();
  });

  it("returns null when urgency section has no recognized level", () => {
    const sections = [
      { id: "urgency-indicator", title: "Urgency Indicator", content: "Unclear." },
    ];
    expect(extractUrgencyLevel(sections)).toBeNull();
  });
});
