"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { TriageWebSocket, type WsState } from "@/lib/ws";
import { getWsBaseUrl } from "@/lib/api";
import type {
  QueryClassification,
  SystemError,
  ToolDetail,
  TriageResponse,
  WebSocketMessage,
  NodeStatus,
} from "@/lib/types";

interface UseWebSocketOptions {
  onNodeUpdate: (messageId: string, node: string, status: NodeStatus) => void;
  onToolDetails?: (messageId: string, toolDetails: ToolDetail[]) => void;
  onComplete: (messageId: string, response: TriageResponse) => void;
  onError: (messageId: string, error: string) => void;
}

/**
 * React hook wrapping TriageWebSocket.
 * Accumulates node outputs during streaming and reconstructs
 * the TriageResponse from the final complete message.
 */
export function useWebSocket({ onNodeUpdate, onToolDetails, onComplete, onError }: UseWebSocketOptions) {
  const [wsState, setWsState] = useState<WsState>("disconnected");
  const wsRef = useRef<TriageWebSocket | null>(null);
  const activeMessageRef = useRef<string | null>(null);
  const nodeDataRef = useRef<Record<string, Record<string, unknown>>>({});
  const nodeTimingsRef = useRef<Record<string, number>>({});
  const nodeStartRef = useRef<number>(0);

  useEffect(() => {
    return () => {
      wsRef.current?.disconnect();
    };
  }, []);

  const handleMessage = useCallback(
    (message: WebSocketMessage) => {
      const messageId = activeMessageRef.current;
      if (!messageId) return;

      if (message.node === "complete") {
        // Reconstruct TriageResponse from accumulated data
        const synthData = nodeDataRef.current["synthesize"] ?? {};
        const classifyData = nodeDataRef.current["classify"] ?? {};
        const verifyData = nodeDataRef.current["verify_inline"] ?? {};
        const verifyLlmData = nodeDataRef.current["verify_llm"] ?? {};
        const execToolsData = nodeDataRef.current["execute_tools"] ?? {};

        const findings = [
          ...((verifyData.verification_findings ?? []) as TriageResponse["verification_findings"]),
          ...((verifyLlmData.verification_findings ??
            []) as TriageResponse["verification_findings"]),
        ];

        // Merge system_errors from execute_tools and verify_llm
        const systemErrors: SystemError[] = [
          ...((execToolsData.system_errors ?? []) as SystemError[]),
          ...((verifyLlmData.system_errors ?? []) as SystemError[]),
        ];

        const toolDetails = (execToolsData.tool_details ?? []) as ToolDetail[];

        const response: TriageResponse = {
          response: (synthData.response as string) ?? "",
          citations: (synthData.citations as string[]) ?? [],
          classification: (classifyData.classification as QueryClassification) ?? "GENERAL",
          confidence:
            (verifyLlmData.confidence as number) ?? (verifyData.confidence as number) ?? 0,
          blocked: (synthData.blocked as boolean) ?? false,
          verification_findings: findings,
          system_errors: systemErrors,
          confidence_assessed: (verifyLlmData.confidence_assessed as boolean) ?? false,
          tool_details: toolDetails,
          latency_ms: 0,
          node_timings: { ...nodeTimingsRef.current },
          token_usage: (message.data.token_usage as Record<string, number>) ?? {},
          cost_usd: (message.data.cost_usd as number) ?? 0,
        };

        onComplete(messageId, response);
        activeMessageRef.current = null;
        nodeDataRef.current = {};
        nodeTimingsRef.current = {};
        return;
      }

      if (message.status === "running") {
        nodeStartRef.current = performance.now();
        onNodeUpdate(messageId, message.node, "running");
      } else if (message.status === "complete") {
        const elapsed = performance.now() - nodeStartRef.current;
        nodeTimingsRef.current[message.node] = Math.round(elapsed);
        nodeDataRef.current[message.node] = message.data;
        onNodeUpdate(messageId, message.node, "complete");

        // Surface tool details during streaming when execute_tools completes
        if (message.node === "execute_tools" && onToolDetails) {
          const details = (message.data.tool_details ?? []) as ToolDetail[];
          if (details.length > 0) {
            onToolDetails(messageId, details);
          }
        }
      } else if (message.status === "error") {
        onNodeUpdate(messageId, message.node, "error");
        onError(messageId, (message.data.error as string) ?? "Pipeline error");
      }
    },
    [onNodeUpdate, onToolDetails, onComplete, onError],
  );

  const getOrCreateWs = useCallback(() => {
    if (!wsRef.current) {
      wsRef.current = new TriageWebSocket(getWsBaseUrl(), {
        onMessage: handleMessage,
        onStateChange: setWsState,
        onError: (error) => {
          const messageId = activeMessageRef.current;
          if (messageId) {
            onError(messageId, error);
          }
        },
      });
    }
    return wsRef.current;
  }, [handleMessage, onError]);

  const sendQuery = useCallback(
    (messageId: string, query: string, patientId: string, sessionId?: string) => {
      activeMessageRef.current = messageId;
      nodeDataRef.current = {};
      nodeTimingsRef.current = {};
      const ws = getOrCreateWs();
      ws.send({ query, patient_id: patientId, session_id: sessionId });
    },
    [getOrCreateWs],
  );

  const disconnect = useCallback(() => {
    wsRef.current?.disconnect();
    wsRef.current = null;
  }, []);

  return { wsState, sendQuery, disconnect };
}
