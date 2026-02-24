"use client";

import { useCallback } from "react";
import { useChat } from "@/hooks/useChat";
import { useTriage } from "@/hooks/useTriage";
import { useWebSocket } from "@/hooks/useWebSocket";
import { Disclaimer } from "@/components/shared/Disclaimer";
import { ConnectionStatus } from "@/components/shared/ConnectionStatus";
import { PatientIdInput } from "@/components/patient/PatientIdInput";
import { ChatMessageList } from "./ChatMessageList";
import { ChatInput } from "./ChatInput";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function ChatPage() {
  const {
    state,
    setPatientId,
    addUserMessage,
    addAgentMessage,
    setAgentResponse,
    setNodeStatus,
    setError,
  } = useChat();

  const { sendQuery: sendHttp } = useTriage({
    onResponse: setAgentResponse,
    onError: setError,
  });

  const { wsState, sendQuery: sendWs } = useWebSocket({
    onNodeUpdate: setNodeStatus,
    onComplete: setAgentResponse,
    onError: setError,
  });

  const handleSend = useCallback(
    (content: string) => {
      if (!UUID_PATTERN.test(state.patientId)) return;

      addUserMessage(content);
      const agentId = `agent-${Date.now()}`;
      addAgentMessage(agentId);

      // Use WebSocket if already connected; otherwise HTTP POST
      if (wsState === "connected") {
        sendWs(agentId, content, state.patientId);
      } else {
        sendHttp(agentId, content, state.patientId);
      }
    },
    [state.patientId, addUserMessage, addAgentMessage, sendWs, sendHttp, wsState],
  );

  const hasValidPatient = UUID_PATTERN.test(state.patientId);

  return (
    <div className="mx-auto flex h-screen w-full max-w-4xl flex-col bg-slate-50 shadow-sm">
      <Disclaimer />
      <div className="flex items-center justify-between border-b border-slate-200">
        <PatientIdInput
          value={state.patientId}
          onChange={setPatientId}
          disabled={state.isLoading}
        />
        <ConnectionStatus state={wsState} />
      </div>
      <ChatMessageList messages={state.messages} />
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
