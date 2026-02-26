"use client";

import { useCallback, useReducer } from "react";
import type { ChatMessage, ToolDetail, TriageResponse, NodeStatus } from "@/lib/types";

/** Actions that modify chat state. */
export type ChatAction =
  | { type: "SET_PATIENT_ID"; patientId: string }
  | { type: "ADD_USER_MESSAGE"; content: string }
  | { type: "ADD_AGENT_MESSAGE"; id: string }
  | { type: "SET_AGENT_RESPONSE"; id: string; triageResponse: TriageResponse }
  | { type: "SET_AGENT_CONTENT"; id: string; content: string }
  | { type: "SET_STREAMING"; id: string; isStreaming: boolean }
  | { type: "SET_NODE_STATUS"; id: string; node: string; status: NodeStatus }
  | { type: "SET_TOOL_DETAILS"; id: string; toolDetails: ToolDetail[] }
  | { type: "SET_ERROR"; id: string; error: string }
  | { type: "SET_FEEDBACK"; id: string; feedback: "up" | "down" }
  | { type: "CLEAR_MESSAGES" };

export interface ChatState {
  messages: ChatMessage[];
  patientId: string;
  isLoading: boolean;
}

const initialState: ChatState = {
  messages: [],
  patientId: "",
  isLoading: false,
};

let messageCounter = 0;

function generateId(): string {
  messageCounter += 1;
  return `msg-${Date.now()}-${messageCounter}`;
}

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case "SET_PATIENT_ID":
      return { ...state, patientId: action.patientId };

    case "ADD_USER_MESSAGE":
      return {
        ...state,
        isLoading: true,
        messages: [
          ...state.messages,
          {
            id: generateId(),
            role: "user",
            content: action.content,
            timestamp: Date.now(),
          },
        ],
      };

    case "ADD_AGENT_MESSAGE":
      return {
        ...state,
        messages: [
          ...state.messages,
          {
            id: action.id,
            role: "agent",
            content: "",
            timestamp: Date.now(),
            isStreaming: true,
          },
        ],
      };

    case "SET_AGENT_RESPONSE": {
      return {
        ...state,
        isLoading: false,
        messages: state.messages.map((msg) =>
          msg.id === action.id
            ? {
                ...msg,
                content: action.triageResponse.response,
                triageResponse: action.triageResponse,
                isStreaming: false,
              }
            : msg,
        ),
      };
    }

    case "SET_AGENT_CONTENT":
      return {
        ...state,
        messages: state.messages.map((msg) =>
          msg.id === action.id ? { ...msg, content: action.content } : msg,
        ),
      };

    case "SET_STREAMING":
      return {
        ...state,
        isLoading: action.isStreaming,
        messages: state.messages.map((msg) =>
          msg.id === action.id ? { ...msg, isStreaming: action.isStreaming } : msg,
        ),
      };

    case "SET_NODE_STATUS":
      return {
        ...state,
        messages: state.messages.map((msg) =>
          msg.id === action.id
            ? {
                ...msg,
                nodeStatuses: { ...msg.nodeStatuses, [action.node]: action.status },
              }
            : msg,
        ),
      };

    case "SET_TOOL_DETAILS":
      return {
        ...state,
        messages: state.messages.map((msg) =>
          msg.id === action.id ? { ...msg, toolDetails: action.toolDetails } : msg,
        ),
      };

    case "SET_ERROR":
      return {
        ...state,
        isLoading: false,
        messages: state.messages.map((msg) =>
          msg.id === action.id ? { ...msg, content: action.error, isStreaming: false } : msg,
        ),
      };

    case "SET_FEEDBACK":
      return {
        ...state,
        messages: state.messages.map((msg) =>
          msg.id === action.id ? { ...msg, feedback: action.feedback } : msg,
        ),
      };

    case "CLEAR_MESSAGES":
      return { ...state, messages: [] };

    default:
      return state;
  }
}

export function useChat() {
  const [state, dispatch] = useReducer(chatReducer, initialState);

  const setPatientId = useCallback(
    (patientId: string) => dispatch({ type: "SET_PATIENT_ID", patientId }),
    [],
  );

  const addUserMessage = useCallback(
    (content: string) => dispatch({ type: "ADD_USER_MESSAGE", content }),
    [],
  );

  const addAgentMessage = useCallback((id: string) => {
    dispatch({ type: "ADD_AGENT_MESSAGE", id });
  }, []);

  const setAgentResponse = useCallback((id: string, triageResponse: TriageResponse) => {
    dispatch({ type: "SET_AGENT_RESPONSE", id, triageResponse });
  }, []);

  const setNodeStatus = useCallback((id: string, node: string, status: NodeStatus) => {
    dispatch({ type: "SET_NODE_STATUS", id, node, status });
  }, []);

  const setToolDetails = useCallback((id: string, toolDetails: ToolDetail[]) => {
    dispatch({ type: "SET_TOOL_DETAILS", id, toolDetails });
  }, []);

  const setError = useCallback((id: string, error: string) => {
    dispatch({ type: "SET_ERROR", id, error });
  }, []);

  const setFeedback = useCallback(
    (id: string, feedback: "up" | "down") => dispatch({ type: "SET_FEEDBACK", id, feedback }),
    [],
  );

  const clearMessages = useCallback(() => dispatch({ type: "CLEAR_MESSAGES" }), []);

  return {
    state,
    dispatch,
    setPatientId,
    addUserMessage,
    addAgentMessage,
    setAgentResponse,
    setNodeStatus,
    setToolDetails,
    setError,
    setFeedback,
    clearMessages,
  };
}
