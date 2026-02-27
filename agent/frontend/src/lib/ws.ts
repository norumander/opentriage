"use client";

import type { WebSocketMessage } from "./types";

const MAX_RECONNECT_ATTEMPTS = 3;
const BASE_RECONNECT_DELAY = 1000;

export type WsState = "disconnected" | "connecting" | "connected" | "error";

export interface WsEventHandlers {
  onMessage: (message: WebSocketMessage) => void;
  onStateChange: (state: WsState) => void;
  onError: (error: string) => void;
}

/**
 * WebSocket client for streaming triage results.
 *
 * Lazy connection — connects on first send.
 * Auto-reconnect with exponential backoff (up to 3 attempts).
 */
export class TriageWebSocket {
  private ws: WebSocket | null = null;
  private url: string;
  private handlers: WsEventHandlers;
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private _state: WsState = "disconnected";
  private pendingQueue: Array<{ query: string; patient_id: string; session_id?: string }> = [];
  private flushTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(url: string, handlers: WsEventHandlers) {
    this.url = url;
    this.handlers = handlers;
  }

  get state(): WsState {
    return this._state;
  }

  private setState(state: WsState) {
    this._state = state;
    this.handlers.onStateChange(state);
  }

  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN || this._state === "connecting") {
      return;
    }

    this.setState("connecting");

    try {
      this.ws = new WebSocket(`${this.url}/ws/triage`);
    } catch {
      this.setState("error");
      this.handlers.onError("Failed to create WebSocket connection");
      return;
    }

    this.ws.onopen = () => {
      this.reconnectAttempts = 0;
      this.setState("connected");
    };

    this.ws.onmessage = (event: MessageEvent) => {
      try {
        const message = JSON.parse(event.data as string) as WebSocketMessage;
        this.handlers.onMessage(message);
      } catch {
        this.handlers.onError("Failed to parse WebSocket message");
      }
    };

    this.ws.onerror = () => {
      this.handlers.onError("WebSocket connection error");
    };

    this.ws.onclose = (event: CloseEvent) => {
      if (event.code !== 1000 && this.reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
        this.scheduleReconnect();
      } else if (event.code !== 1000) {
        this.setState("error");
      } else {
        this.setState("disconnected");
      }
    };
  }

  send(data: { query: string; patient_id: string; session_id?: string }): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
      return;
    }

    // Queue the message and connect if needed
    this.pendingQueue.push(data);
    this.connect();
    this.scheduleFlush();
  }

  private scheduleFlush(): void {
    if (this.flushTimer) return; // already scheduled
    const tryFlush = () => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.flushTimer = null;
        for (const msg of this.pendingQueue) {
          this.ws.send(JSON.stringify(msg));
        }
        this.pendingQueue = [];
      } else if (this._state === "connecting") {
        this.flushTimer = setTimeout(tryFlush, 50);
      } else {
        this.flushTimer = null;
        this.handlers.onError("Unable to send — connection failed");
        this.pendingQueue = [];
      }
    };
    this.flushTimer = setTimeout(tryFlush, 50);
  }

  disconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.flushTimer) {
      clearTimeout(this.flushTimer);
      this.flushTimer = null;
    }
    this.pendingQueue = [];
    this.reconnectAttempts = MAX_RECONNECT_ATTEMPTS;
    if (this.ws) {
      this.ws.close(1000);
      this.ws = null;
    }
    this.setState("disconnected");
  }

  private scheduleReconnect(): void {
    this.reconnectAttempts += 1;
    const delay = BASE_RECONNECT_DELAY * Math.pow(2, this.reconnectAttempts - 1);
    this.setState("connecting");
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, delay);
  }
}
