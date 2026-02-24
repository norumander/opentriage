import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { FeedbackButtons } from "@/components/triage/FeedbackButtons";

describe("FeedbackButtons", () => {
  it("renders thumbs up and thumbs down buttons", () => {
    render(<FeedbackButtons messageId="msg-1" onFeedback={vi.fn()} />);
    expect(screen.getByLabelText("Thumbs up")).toBeInTheDocument();
    expect(screen.getByLabelText("Thumbs down")).toBeInTheDocument();
    expect(screen.getByText("Was this helpful?")).toBeInTheDocument();
  });

  it("calls onFeedback with messageId and rating when clicked", () => {
    const onFeedback = vi.fn();
    render(<FeedbackButtons messageId="msg-42" onFeedback={onFeedback} />);

    fireEvent.click(screen.getByLabelText("Thumbs up"));
    expect(onFeedback).toHaveBeenCalledWith("msg-42", "up");

    fireEvent.click(screen.getByLabelText("Thumbs down"));
    expect(onFeedback).toHaveBeenCalledWith("msg-42", "down");
  });

  it("shows selected state for thumbs up", () => {
    render(<FeedbackButtons messageId="msg-1" currentFeedback="up" onFeedback={vi.fn()} />);
    const upBtn = screen.getByLabelText("Thumbs up");
    expect(upBtn.getAttribute("aria-pressed")).toBe("true");
    const downBtn = screen.getByLabelText("Thumbs down");
    expect(downBtn.getAttribute("aria-pressed")).toBe("false");
  });

  it("shows selected state for thumbs down", () => {
    render(<FeedbackButtons messageId="msg-1" currentFeedback="down" onFeedback={vi.fn()} />);
    const downBtn = screen.getByLabelText("Thumbs down");
    expect(downBtn.getAttribute("aria-pressed")).toBe("true");
    const upBtn = screen.getByLabelText("Thumbs up");
    expect(upBtn.getAttribute("aria-pressed")).toBe("false");
  });
});
