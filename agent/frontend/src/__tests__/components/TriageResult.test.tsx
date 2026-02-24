import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { TriageResult } from "@/components/triage/TriageResult";
import type { TriageResponse } from "@/lib/types";

// Mock next/dynamic to render the component directly in tests
vi.mock("next/dynamic", () => ({
  default: (loader: () => Promise<{ default: React.ComponentType }>) => {
    let Component: React.ComponentType | null = null;
    loader().then((mod) => {
      Component = mod.default;
    });
    return function DynamicMock(props: Record<string, unknown>) {
      // Synchronously resolve since react-markdown is available in test env
      if (!Component) {
        const ReactMarkdown = require("react-markdown").default;
        return <ReactMarkdown {...props} />;
      }
      return <Component {...props} />;
    };
  },
}));

const normalResponse: TriageResponse = {
  response: "Symptoms are consistent with **acute bronchitis**. Consider chest X-ray.",
  citations: ["Condition/abc-123", "Observation/vitals-456"],
  classification: "SYMPTOM",
  confidence: 0.85,
  blocked: false,
  verification_findings: [],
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

  it("displays citations as FHIR resource IDs", () => {
    render(<TriageResult response={normalResponse} />);
    expect(screen.getByText("Condition/abc-123")).toBeInTheDocument();
    expect(screen.getByText("Observation/vitals-456")).toBeInTheDocument();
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
});
