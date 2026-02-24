import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ChatMessage } from "@/components/chat/ChatMessage";
import type { ChatMessage as ChatMessageType } from "@/lib/types";

const userMessage: ChatMessageType = {
  id: "msg-1",
  role: "user",
  content: "Patient reports shortness of breath",
  timestamp: Date.now(),
};

const agentMessage: ChatMessageType = {
  id: "msg-2",
  role: "agent",
  content: "Based on the patient record, symptoms are consistent with acute bronchitis.",
  timestamp: Date.now(),
};

const streamingMessage: ChatMessageType = {
  id: "msg-3",
  role: "agent",
  content: "",
  timestamp: Date.now(),
  isStreaming: true,
};

describe("ChatMessage", () => {
  it("renders user message content", () => {
    render(<ChatMessage message={userMessage} />);
    expect(screen.getByText("Patient reports shortness of breath")).toBeInTheDocument();
  });

  it("renders agent message content", () => {
    render(<ChatMessage message={agentMessage} />);
    expect(screen.getByText(/consistent with acute bronchitis/)).toBeInTheDocument();
  });

  it("shows processing indicator for streaming messages with no content", () => {
    render(<ChatMessage message={streamingMessage} />);
    expect(screen.getByText("Processing...")).toBeInTheDocument();
  });

  it("displays timestamp", () => {
    render(<ChatMessage message={userMessage} />);
    const time = screen.getByRole("listitem").querySelector("time");
    expect(time).toBeInTheDocument();
  });

  it("applies user styling for user messages", () => {
    render(<ChatMessage message={userMessage} />);
    const listItem = screen.getByRole("listitem");
    expect(listItem.className).toContain("justify-end");
  });

  it("applies agent styling for agent messages", () => {
    render(<ChatMessage message={agentMessage} />);
    const listItem = screen.getByRole("listitem");
    expect(listItem.className).toContain("justify-start");
  });
});
