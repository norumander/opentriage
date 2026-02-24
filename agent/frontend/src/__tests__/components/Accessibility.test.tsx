import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ChatMessage } from "@/components/chat/ChatMessage";
import { FeedbackButtons } from "@/components/triage/FeedbackButtons";
import type { ChatMessage as ChatMessageType } from "@/lib/types";

describe("Accessibility attributes", () => {
  it("ChatMessage has role=listitem", () => {
    const msg: ChatMessageType = {
      id: "msg-1",
      role: "user",
      content: "test",
      timestamp: Date.now(),
    };
    render(<ChatMessage message={msg} />);
    expect(screen.getByRole("listitem")).toBeInTheDocument();
  });

  it("ChatMessage has descriptive aria-label for user messages", () => {
    const msg: ChatMessageType = {
      id: "msg-1",
      role: "user",
      content: "test",
      timestamp: Date.now(),
    };
    render(<ChatMessage message={msg} />);
    expect(screen.getByLabelText("Your message")).toBeInTheDocument();
  });

  it("ChatMessage has descriptive aria-label for agent messages", () => {
    const msg: ChatMessageType = {
      id: "msg-2",
      role: "agent",
      content: "response",
      timestamp: Date.now(),
    };
    render(<ChatMessage message={msg} />);
    expect(screen.getByLabelText("Agent message")).toBeInTheDocument();
  });

  it("FeedbackButtons have aria-pressed attribute", () => {
    render(<FeedbackButtons messageId="m1" onFeedback={vi.fn()} />);
    const upBtn = screen.getByLabelText("Thumbs up");
    const downBtn = screen.getByLabelText("Thumbs down");
    expect(upBtn).toHaveAttribute("aria-pressed", "false");
    expect(downBtn).toHaveAttribute("aria-pressed", "false");
  });

  it("FeedbackButtons reflect current selection in aria-pressed", () => {
    render(<FeedbackButtons messageId="m1" currentFeedback="up" onFeedback={vi.fn()} />);
    expect(screen.getByLabelText("Thumbs up")).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByLabelText("Thumbs down")).toHaveAttribute("aria-pressed", "false");
  });

  it("FeedbackButtons emoji spans have aria-hidden for screen readers", () => {
    const { container } = render(
      <FeedbackButtons messageId="m1" onFeedback={vi.fn()} />,
    );
    const emojiSpans = container.querySelectorAll("span[aria-hidden='true']");
    expect(emojiSpans.length).toBe(2);
  });
});
