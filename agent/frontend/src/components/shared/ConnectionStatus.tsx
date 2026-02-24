"use client";

import type { WsState } from "@/lib/ws";

const STATE_CONFIG: Record<WsState, { color: string; label: string }> = {
  connected: { color: "bg-ws-connected", label: "Connected" },
  connecting: { color: "bg-ws-connected animate-pulse", label: "Connecting..." },
  disconnected: { color: "bg-ws-disconnected", label: "Disconnected" },
  error: { color: "bg-ws-error", label: "Connection error" },
};

interface ConnectionStatusProps {
  state: WsState;
}

/** Green/red dot showing WebSocket connection state. */
export function ConnectionStatus({ state }: ConnectionStatusProps) {
  const config = STATE_CONFIG[state];

  return (
    <div
      className="flex items-center gap-1.5 px-3 py-1 text-xs text-slate-500"
      role="status"
      aria-live="polite"
    >
      <span className={`inline-block h-2 w-2 rounded-full ${config.color}`} />
      {config.label}
    </div>
  );
}
