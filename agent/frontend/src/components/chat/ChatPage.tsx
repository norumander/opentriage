"use client";

import { useCallback, useEffect, useRef } from "react";
import { useChat } from "@/hooks/useChat";
import { useTriage } from "@/hooks/useTriage";
import { useWebSocket } from "@/hooks/useWebSocket";
import { postFeedback } from "@/lib/api";
import { Disclaimer } from "@/components/shared/Disclaimer";
import { ConnectionStatus } from "@/components/shared/ConnectionStatus";
import { PatientIdInput } from "@/components/patient/PatientIdInput";
import { SamplePatients } from "@/components/patient/SamplePatients";
import { ChatMessageList } from "./ChatMessageList";
import { ChatInput } from "./ChatInput";
import { SamplePrompts } from "./SamplePrompts";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

interface ChatPageProps {
  initialPatientId?: string;
  embedded?: boolean;
}

export function ChatPage({ initialPatientId, embedded }: ChatPageProps = {}) {
  const sessionIdRef = useRef(crypto.randomUUID());
  const {
    state,
    setPatientId,
    addUserMessage,
    addAgentMessage,
    setAgentResponse,
    setNodeStatus,
    setToolDetails,
    setError,
    setFeedback,
  } = useChat();

  // Pre-fill patient ID when provided via URL params (e.g. OpenEMR iframe)
  useEffect(() => {
    if (initialPatientId && UUID_PATTERN.test(initialPatientId)) {
      setPatientId(initialPatientId);
    }
  }, [initialPatientId, setPatientId]);

  const { sendQuery: sendHttp } = useTriage({
    onResponse: setAgentResponse,
    onError: setError,
  });

  const { wsState, sendQuery: sendWs } = useWebSocket({
    onNodeUpdate: setNodeStatus,
    onToolDetails: setToolDetails,
    onComplete: setAgentResponse,
    onError: setError,
  });

  const handleSend = useCallback(
    (content: string) => {
      if (!UUID_PATTERN.test(state.patientId)) return;

      addUserMessage(content);
      const agentId = `agent-${Date.now()}`;
      addAgentMessage(agentId);

      // Use WebSocket unless in error state; WS lazy-connects on first send
      if (wsState === "error") {
        sendHttp(agentId, content, state.patientId, sessionIdRef.current);
      } else {
        sendWs(agentId, content, state.patientId, sessionIdRef.current);
      }
    },
    [state.patientId, addUserMessage, addAgentMessage, sendWs, sendHttp, wsState],
  );

  const handleFeedback = useCallback(
    (messageId: string, rating: "up" | "down") => {
      setFeedback(messageId, rating);
      postFeedback({ message_id: messageId, rating }).catch(() => {
        /* best-effort — silent failure */
      });
    },
    [setFeedback],
  );

  const hasValidPatient = UUID_PATTERN.test(state.patientId);

  // Embedded mode: full-bleed layout for iframe, hide chrome
  if (embedded) {
    return (
      <div className="flex h-screen flex-col bg-slate-200">
        <ChatMessageList messages={state.messages} onFeedback={handleFeedback} />
        {hasValidPatient && !state.isLoading && (
          <SamplePrompts onSelect={handleSend} disabled={state.isLoading} />
        )}
        <ChatInput
          onSend={handleSend}
          disabled={state.isLoading || !hasValidPatient}
          placeholder={
            hasValidPatient
              ? "Describe the clinical concern..."
              : "Loading patient data..."
          }
        />
      </div>
    );
  }

  return (
    <div className="mx-4 my-2 flex h-[calc(100vh-1rem)] max-w-5xl flex-col rounded-lg bg-slate-200 shadow-sm xl:mx-auto">
      <Disclaimer />
      <div className="flex items-center justify-between border-b border-slate-400">
        <PatientIdInput
          value={state.patientId}
          onChange={setPatientId}
          disabled={state.isLoading}
        />
        <ConnectionStatus state={wsState} />
      </div>
      {!hasValidPatient && (
        <SamplePatients onSelect={setPatientId} disabled={state.isLoading} />
      )}
      <ChatMessageList messages={state.messages} onFeedback={handleFeedback} />
      {hasValidPatient && !state.isLoading && (
        <SamplePrompts onSelect={handleSend} disabled={state.isLoading} />
      )}
      <ChatInput
        onSend={handleSend}
        disabled={state.isLoading || !hasValidPatient}
        placeholder={
          hasValidPatient
            ? "Describe the clinical concern..."
            : "Enter a valid patient ID above to begin"
        }
      />
    </div>
  );
}
