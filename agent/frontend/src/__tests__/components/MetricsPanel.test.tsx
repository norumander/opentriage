import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MetricsPanel } from "@/components/metrics/MetricsPanel";
import type { TriageResponse } from "@/lib/types";

const responseWithMetrics: TriageResponse = {
  response: "Test response",
  citations: [],
  classification: "SYMPTOM",
  confidence: 0.85,
  blocked: false,
  verification_findings: [],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 2340,
  node_timings: {
    sanitize: 5,
    classify: 120,
    deidentify: 15,
    execute_tools: 800,
    verify_inline: 10,
    verify_llm: 450,
    rehydrate: 3,
    synthesize: 937,
  },
  token_usage: { input_tokens: 3200, output_tokens: 450 },
  cost_usd: 0.023,
};

const responseWithNoMetrics: TriageResponse = {
  response: "Test response",
  citations: [],
  classification: "GENERAL",
  confidence: 0.5,
  blocked: false,
  verification_findings: [],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 0,
  node_timings: {},
  token_usage: {},
  cost_usd: 0,
};

describe("MetricsPanel", () => {
  it("renders nothing when no metrics available", () => {
    const { container } = render(<MetricsPanel response={responseWithNoMetrics} />);
    expect(container.innerHTML).toBe("");
  });

  it("renders collapsible panel with Performance Metrics title", () => {
    render(<MetricsPanel response={responseWithMetrics} />);
    expect(screen.getByText("Performance Metrics")).toBeInTheDocument();
  });

  it("shows node timings after expanding", async () => {
    const user = userEvent.setup();
    render(<MetricsPanel response={responseWithMetrics} />);

    await user.click(screen.getByText("Performance Metrics"));

    expect(screen.getByText("Node Timings")).toBeInTheDocument();
    expect(screen.getByText("Safety Check")).toBeInTheDocument();
    expect(screen.getByText("Classification")).toBeInTheDocument();
    expect(screen.getByText("Response Generation")).toBeInTheDocument();
  });

  it("shows token usage after expanding", async () => {
    const user = userEvent.setup();
    render(<MetricsPanel response={responseWithMetrics} />);

    await user.click(screen.getByText("Performance Metrics"));

    expect(screen.getByText("Input tokens")).toBeInTheDocument();
    expect(screen.getByText("3,200")).toBeInTheDocument();
    expect(screen.getByText("Output tokens")).toBeInTheDocument();
    expect(screen.getByText("450")).toBeInTheDocument();
  });

  it("displays estimated cost", async () => {
    const user = userEvent.setup();
    render(<MetricsPanel response={responseWithMetrics} />);

    await user.click(screen.getByText("Performance Metrics"));

    expect(screen.getByText("Estimated cost")).toBeInTheDocument();
    expect(screen.getByText("$0.0230")).toBeInTheDocument();
  });

  it("displays total latency", async () => {
    const user = userEvent.setup();
    render(<MetricsPanel response={responseWithMetrics} />);

    await user.click(screen.getByText("Performance Metrics"));

    expect(screen.getByText("Total latency")).toBeInTheDocument();
    expect(screen.getByText("2,340ms")).toBeInTheDocument();
  });
});
