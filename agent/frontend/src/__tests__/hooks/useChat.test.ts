import { describe, expect, it } from "vitest";
import { chatReducer, type ChatState, type ChatAction } from "@/hooks/useChat";
import type { TriageResponse } from "@/lib/types";

const emptyState: ChatState = {
  messages: [],
  patientId: "",
  isLoading: false,
};

const mockTriageResponse: TriageResponse = {
  response: "Findings consistent with acute bronchitis.",
  citations: ["Condition/abc-123"],
  classification: "SYMPTOM",
  confidence: 0.85,
  blocked: false,
  verification_findings: [],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 2340,
  node_timings: { sanitize: 5, classify: 120 },
  token_usage: { input_tokens: 3200, output_tokens: 450 },
  cost_usd: 0.023,
};

describe("chatReducer", () => {
  it("sets patient ID", () => {
    const result = chatReducer(emptyState, {
      type: "SET_PATIENT_ID",
      patientId: "550e8400-e29b-41d4-a716-446655440000",
    });
    expect(result.patientId).toBe("550e8400-e29b-41d4-a716-446655440000");
  });

  it("adds a user message and sets loading", () => {
    const result = chatReducer(emptyState, {
      type: "ADD_USER_MESSAGE",
      content: "Patient has chest pain",
    });
    expect(result.messages).toHaveLength(1);
    expect(result.messages[0].role).toBe("user");
    expect(result.messages[0].content).toBe("Patient has chest pain");
    expect(result.isLoading).toBe(true);
  });

  it("adds an agent message placeholder", () => {
    const result = chatReducer(emptyState, {
      type: "ADD_AGENT_MESSAGE",
      id: "agent-1",
    });
    expect(result.messages).toHaveLength(1);
    expect(result.messages[0].role).toBe("agent");
    expect(result.messages[0].id).toBe("agent-1");
    expect(result.messages[0].isStreaming).toBe(true);
    expect(result.messages[0].content).toBe("");
  });

  it("sets agent triage response and clears loading", () => {
    const withAgent = chatReducer(emptyState, {
      type: "ADD_AGENT_MESSAGE",
      id: "agent-1",
    });
    const result = chatReducer(withAgent, {
      type: "SET_AGENT_RESPONSE",
      id: "agent-1",
      triageResponse: mockTriageResponse,
    });
    expect(result.isLoading).toBe(false);
    expect(result.messages[0].content).toBe(mockTriageResponse.response);
    expect(result.messages[0].triageResponse).toEqual(mockTriageResponse);
    expect(result.messages[0].isStreaming).toBe(false);
  });

  it("updates node status for streaming", () => {
    const withAgent = chatReducer(emptyState, {
      type: "ADD_AGENT_MESSAGE",
      id: "agent-1",
    });
    const result = chatReducer(withAgent, {
      type: "SET_NODE_STATUS",
      id: "agent-1",
      node: "sanitize",
      status: "complete",
    });
    expect(result.messages[0].nodeStatuses?.sanitize).toBe("complete");
  });

  it("sets error and clears loading", () => {
    const withAgent = chatReducer(emptyState, {
      type: "ADD_AGENT_MESSAGE",
      id: "agent-1",
    });
    const result = chatReducer(withAgent, {
      type: "SET_ERROR",
      id: "agent-1",
      error: "Connection failed",
    });
    expect(result.isLoading).toBe(false);
    expect(result.messages[0].content).toBe("Connection failed");
    expect(result.messages[0].isStreaming).toBe(false);
  });

  it("clears all messages", () => {
    const withMessages = chatReducer(emptyState, {
      type: "ADD_USER_MESSAGE",
      content: "Hello",
    });
    const result = chatReducer(withMessages, { type: "CLEAR_MESSAGES" });
    expect(result.messages).toHaveLength(0);
  });

  it("preserves other messages when updating a specific one", () => {
    let state: ChatState = emptyState;
    state = chatReducer(state, { type: "ADD_USER_MESSAGE", content: "Query 1" });
    state = chatReducer(state, { type: "ADD_AGENT_MESSAGE", id: "agent-1" });
    state = chatReducer(state, { type: "ADD_USER_MESSAGE", content: "Query 2" });
    state = chatReducer(state, { type: "ADD_AGENT_MESSAGE", id: "agent-2" });

    const result = chatReducer(state, {
      type: "SET_AGENT_RESPONSE",
      id: "agent-1",
      triageResponse: mockTriageResponse,
    });

    expect(result.messages).toHaveLength(4);
    expect(result.messages[1].content).toBe(mockTriageResponse.response);
    expect(result.messages[3].isStreaming).toBe(true);
  });

  it("returns unchanged state for unknown action", () => {
    const result = chatReducer(emptyState, { type: "UNKNOWN" } as unknown as ChatAction);
    expect(result).toBe(emptyState);
  });
});
