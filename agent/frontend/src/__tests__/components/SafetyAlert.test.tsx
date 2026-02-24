import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { SafetyAlert } from "@/components/triage/SafetyAlert";

describe("SafetyAlert", () => {
  it("renders with alert role", () => {
    render(<SafetyAlert message="Prompt injection detected" />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("displays Query Blocked heading", () => {
    render(<SafetyAlert message="Prompt injection detected" />);
    expect(screen.getByText("Query Blocked")).toBeInTheDocument();
  });

  it("displays the error message", () => {
    render(<SafetyAlert message="This query was blocked for safety reasons." />);
    expect(screen.getByText("This query was blocked for safety reasons.")).toBeInTheDocument();
  });

  it("has red styling for visibility", () => {
    render(<SafetyAlert message="test" />);
    const alert = screen.getByRole("alert");
    expect(alert.className).toContain("safety-alert");
  });
});
