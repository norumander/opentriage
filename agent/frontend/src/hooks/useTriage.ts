"use client";

import { useCallback, useRef } from "react";
import { postTriage, ApiError } from "@/lib/api";
import type { TriageResponse } from "@/lib/types";

interface UseTriageOptions {
  onResponse: (id: string, response: TriageResponse) => void;
  onError: (id: string, error: string) => void;
}

/**
 * Hook for HTTP POST triage requests (non-streaming fallback).
 * Used when WebSocket is unavailable.
 */
export function useTriage({ onResponse, onError }: UseTriageOptions) {
  const abortRef = useRef<AbortController | null>(null);

  const sendQuery = useCallback(
    async (messageId: string, query: string, patientId: string, sessionId?: string) => {
      abortRef.current?.abort();
      abortRef.current = new AbortController();

      try {
        const response = await postTriage({
          query,
          patient_id: patientId,
          session_id: sessionId,
        });
        onResponse(messageId, response);
      } catch (err) {
        if (err instanceof ApiError) {
          if (err.status === 429) {
            onError(messageId, "Rate limit exceeded. Please wait before sending another query.");
          } else {
            onError(messageId, err.body.detail ?? err.message);
          }
        } else if (err instanceof Error && err.name !== "AbortError") {
          onError(messageId, "Unable to connect to the triage service. Please try again.");
        }
      }
    },
    [onResponse, onError],
  );

  const cancel = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { sendQuery, cancel };
}
