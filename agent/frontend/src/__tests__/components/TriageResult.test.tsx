import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { TriageResult } from "@/components/triage/TriageResult";
import type { TriageResponse } from "@/lib/types";

const sectionedResponse = [
  "## Urgency Indicator",
  "Emergent — immediate evaluation recommended.",
  "",
  "## Triage Assessment",
  "Symptoms are consistent with **acute bronchitis**. Consider chest X-ray.",
  "",
  "## Key Findings",
  "- Elevated temperature noted",
  "",
  "## Data Sources",
  "- Patient demographics",
  "",
  "---",
  "*This is decision support only. Clinical judgment should guide all actions.*",
].join("\n");

const normalResponse: TriageResponse = {
  response: sectionedResponse,
  citations: ["Condition/abc-123", "Observation/vitals-456"],
  classification: "SYMPTOM",
  confidence: 0.85,
  blocked: false,
  verification_findings: [],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 2340,
  node_timings: {},
  token_usage: { input_tokens: 3200, output_tokens: 450 },
  cost_usd: 0.023,
};

const blockedResponse: TriageResponse = {
  response: "This query has been blocked due to safety concerns.",
  citations: [],
  classification: "UNSAFE",
  confidence: 0,
  blocked: true,
  verification_findings: [
    {
      severity: "HARD_BLOCK",
      check_name: "injection_detection",
      message: "Prompt injection detected",
    },
  ],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 50,
  node_timings: {},
  token_usage: {},
  cost_usd: 0.001,
};

const responseWithFindings: TriageResponse = {
  ...normalResponse,
  confidence: 0.65,
  verification_findings: [
    {
      severity: "SOFT_FLAG",
      check_name: "drug_interaction_check",
      message: "Potential interaction between warfarin and aspirin",
    },
    {
      severity: "INFO",
      check_name: "data_completeness",
      message: "No recent vitals on file",
    },
  ],
};

describe("TriageResult", () => {
  it("renders response text with markdown", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText(/acute bronchitis/)).toBeInTheDocument();
  });

  it("shows classification tag", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText("SYMPTOM")).toBeInTheDocument();
  });

  it("shows confidence badge with percentage", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText(/High.*85%/)).toBeInTheDocument();
  });

  it("displays citations as human-readable grouped labels", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText("Clinical Condition")).toBeInTheDocument();
    expect(screen.getByText("Vital Sign / Observation")).toBeInTheDocument();
    // Raw FHIR IDs should NOT appear
    expect(screen.queryByText("Condition/abc-123")).not.toBeInTheDocument();
    expect(screen.queryByText("Observation/vitals-456")).not.toBeInTheDocument();
  });

  it("shows urgency banner for emergent response", () => {
    render(<TriageResult response={normalResponse} />);
    const banner = screen.getByTestId("urgency-banner");
    expect(banner).toBeInTheDocument();
    expect(banner).toHaveTextContent(/emergent/i);
  });

  it("shows safety alert for blocked queries", () => {
    render(<TriageResult response={blockedResponse} />);
    expect(screen.getByText("Query Blocked")).toBeInTheDocument();
    expect(screen.getByText(/blocked due to safety concerns/)).toBeInTheDocument();
  });

  it("does not show classification/confidence for blocked queries", () => {
    render(<TriageResult response={blockedResponse} />);
    expect(screen.queryByText("UNSAFE")).not.toBeInTheDocument();
  });

  it("shows verification findings with severity", () => {
    render(<TriageResult response={responseWithFindings} />);
    expect(screen.getByText(/warfarin and aspirin/)).toBeInTheDocument();
    expect(screen.getByText("[SOFT_FLAG]")).toBeInTheDocument();
    expect(screen.getByText("[INFO]")).toBeInTheDocument();
  });

  it("shows medium confidence for 65%", () => {
    render(<TriageResult response={responseWithFindings} />);
    expect(screen.getByText(/Medium.*65%/)).toBeInTheDocument();
  });

  it("shows Not Assessed badge when confidence not assessed", () => {
    const unassessedResponse: TriageResponse = {
      ...normalResponse,
      confidence: 0,
      confidence_assessed: false,
      system_errors: [
        {
          error_type: "parse_error",
          node: "verify_llm",
          message: "Could not parse verification response",
        },
      ],
    };
    render(<TriageResult response={unassessedResponse} />);
    expect(screen.getByText("Not Assessed")).toBeInTheDocument();
    expect(screen.queryByText(/Low.*0%/)).not.toBeInTheDocument();
  });

  it("renders system errors distinctly from findings", () => {
    const errorResponse: TriageResponse = {
      ...normalResponse,
      system_errors: [
        {
          error_type: "tool_failure",
          node: "execute_tools",
          message: "Tool 'vitals' failed: timeout",
        },
      ],
    };
    render(<TriageResult response={errorResponse} />);
    expect(screen.getByText("System Issues")).toBeInTheDocument();
    expect(screen.getByText(/Tool 'vitals' failed/)).toBeInTheDocument();
    expect(screen.getByText("[tool_failure]")).toBeInTheDocument();
  });

  it("renders tool details visibly with section header", () => {
    const detailsResponse: TriageResponse = {
      ...normalResponse,
      tool_details: [
        {
          tool_name: "patient_summary",
          success: true,
          error: null,
          data_summary: "F, 2 conditions, 1 allergies",
          source_references: [],
        },
        {
          tool_name: "medications",
          success: true,
          error: null,
          data_summary: "3 active medications",
          source_references: [],
        },
      ],
    };
    render(<TriageResult response={detailsResponse} />);
    expect(screen.getByText("Data Retrieved")).toBeInTheDocument();
    expect(screen.getByText("Patient Summary")).toBeInTheDocument();
    expect(screen.getByText("Medications")).toBeInTheDocument();
    expect(screen.getByText("F, 2 conditions, 1 allergies")).toBeInTheDocument();
    expect(screen.getByText("3 active medications")).toBeInTheDocument();
  });

  it("renders CDS disclaimer", () => {
    render(<TriageResult response={normalResponse} />);
    expect(
      screen.getByText(/Clinical judgment should guide all actions/),
    ).toBeInTheDocument();
  });

  it("renders section cards with titles", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText("Triage Assessment")).toBeInTheDocument();
    expect(screen.getByText("Key Findings")).toBeInTheDocument();
  });
});
