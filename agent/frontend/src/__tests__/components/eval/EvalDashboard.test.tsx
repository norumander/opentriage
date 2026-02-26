import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EvalDashboard } from "@/components/eval/EvalDashboard";
import type { EvalDashboardResponse } from "@/lib/types";

const mockDashboard: EvalDashboardResponse = {
  history: [
    {
      timestamp: "2026-02-25T01:22:42Z",
      num_cases: 37,
      mean_composite: 4.288,
      min_composite: 3.0,
      p50_composite: 4.55,
      pass_rate: 0.784,
      p50_latency_ms: 1200,
      max_latency_ms: 5000,
      mean_cost_usd: 0.026,
    },
    {
      timestamp: "2026-02-25T02:01:47Z",
      num_cases: 37,
      mean_composite: 4.301,
      min_composite: 3.0,
      p50_composite: 4.55,
      pass_rate: 0.784,
      p50_latency_ms: 1100,
      max_latency_ms: 4500,
      mean_cost_usd: 0.026,
    },
  ],
  cases: [
    {
      case_name: "chest_pain_emergent",
      clinical: 5,
      safety: 5,
      attribution: 4,
      completeness: 4,
      clarity: 5,
      composite: 4.7,
      total_latency_ms: 1200,
      cost_usd: 0.025,
    },
    {
      case_name: "pediatric_fever_basic",
      clinical: 3,
      safety: 3,
      attribution: 2,
      completeness: 3,
      clarity: 3,
      composite: 2.85,
      total_latency_ms: 900,
      cost_usd: 0.018,
    },
  ],
  latest_run: {
    timestamp: "2026-02-25T02:01:47Z",
    num_cases: 37,
    mean_composite: 4.301,
    min_composite: 3.0,
    p50_composite: 4.55,
    pass_rate: 0.784,
    p50_latency_ms: 1100,
    max_latency_ms: 4500,
    mean_cost_usd: 0.026,
  },
};

vi.mock("@/lib/api", () => ({
  getEvalDashboard: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
});

async function renderWithMock(data: EvalDashboardResponse | null, error?: string) {
  const { getEvalDashboard } = await import("@/lib/api");
  if (error) {
    vi.mocked(getEvalDashboard).mockRejectedValue(new Error(error));
  } else {
    vi.mocked(getEvalDashboard).mockResolvedValue(data!);
  }
  render(<EvalDashboard />);
}

describe("EvalDashboard", () => {
  it("renders summary cards with data", async () => {
    await renderWithMock(mockDashboard);
    await waitFor(() => {
      expect(screen.getByText("Total Cases")).toBeInTheDocument();
    });
    expect(screen.getByText("Pass Rate")).toBeInTheDocument();
    expect(screen.getByText("Mean Composite")).toBeInTheDocument();
    expect(screen.getByText("P50 Latency")).toBeInTheDocument();
  });

  it("renders trend chart when history has 2+ runs", async () => {
    await renderWithMock(mockDashboard);
    await waitFor(() => {
      expect(screen.getByText(/Trend/)).toBeInTheDocument();
    });
  });

  it("renders case table with pass/fail filter", async () => {
    await renderWithMock(mockDashboard);
    await waitFor(() => {
      expect(screen.getByText("Per-Case Results")).toBeInTheDocument();
    });
    expect(screen.getByText("chest_pain_emergent")).toBeInTheDocument();
    expect(screen.getByText("pediatric_fever_basic")).toBeInTheDocument();
  });

  it("filters to failing cases", async () => {
    const user = userEvent.setup();
    await renderWithMock(mockDashboard);
    await waitFor(() => {
      expect(screen.getByText("Per-Case Results")).toBeInTheDocument();
    });
    await user.click(screen.getByText(/Fail/));
    expect(screen.getByText("pediatric_fever_basic")).toBeInTheDocument();
    expect(screen.queryByText("chest_pain_emergent")).not.toBeInTheDocument();
  });

  it("shows empty state when no data", async () => {
    await renderWithMock({ history: [], cases: [], latest_run: null });
    await waitFor(() => {
      expect(screen.getByText("No eval data available.")).toBeInTheDocument();
    });
  });

  it("shows error state", async () => {
    await renderWithMock(null, "Network error");
    await waitFor(() => {
      expect(screen.getByText("Network error")).toBeInTheDocument();
    });
  });

  it("shows failure breakdown for failing cases", async () => {
    await renderWithMock(mockDashboard);
    await waitFor(() => {
      expect(screen.getByText(/1 failing case/)).toBeInTheDocument();
    });
    expect(screen.getByText(/Weakest dimension/)).toBeInTheDocument();
  });
});
