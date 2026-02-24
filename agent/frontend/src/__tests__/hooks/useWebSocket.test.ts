import { describe, expect, it, vi, beforeEach } from "vitest";
import { TriageWebSocket, type WsEventHandlers } from "@/lib/ws";

// Mock WebSocket
class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;

  readyState = MockWebSocket.CONNECTING;
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onerror: (() => void) | null = null;
  onclose: ((event: { code: number }) => void) | null = null;
  sentMessages: string[] = [];

  constructor(public url: string) {
    // Simulate connection
    setTimeout(() => {
      this.readyState = MockWebSocket.OPEN;
      this.onopen?.();
    }, 0);
  }

  send(data: string) {
    this.sentMessages.push(data);
  }

  close(code = 1000) {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.({ code });
  }
}

let lastMockWs: MockWebSocket | null = null;

beforeEach(() => {
  lastMockWs = null;
  vi.stubGlobal(
    "WebSocket",
    class extends MockWebSocket {
      constructor(url: string) {
        super(url);
        lastMockWs = this;
      }
    },
  );
});

function createHandlers(): WsEventHandlers & {
  messages: Array<Record<string, unknown>>;
  states: string[];
  errors: string[];
} {
  const messages: Array<Record<string, unknown>> = [];
  const states: string[] = [];
  const errors: string[] = [];
  return {
    messages,
    states,
    errors,
    onMessage: (msg) => messages.push(msg as unknown as Record<string, unknown>),
    onStateChange: (state) => states.push(state),
    onError: (err) => errors.push(err),
  };
}

describe("TriageWebSocket", () => {
  it("starts in disconnected state", () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    expect(ws.state).toBe("disconnected");
  });

  it("connects and transitions to connected state", async () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    ws.connect();

    expect(ws.state).toBe("connecting");
    expect(handlers.states).toContain("connecting");

    // Wait for mock WebSocket to open
    await new Promise((r) => setTimeout(r, 10));

    expect(ws.state).toBe("connected");
    expect(handlers.states).toContain("connected");
  });

  it("parses incoming messages", async () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    ws.connect();

    await new Promise((r) => setTimeout(r, 10));

    const message = { node: "sanitize", status: "complete", data: { sanitized: true } };
    lastMockWs?.onmessage?.({ data: JSON.stringify(message) });

    expect(handlers.messages).toHaveLength(1);
    expect(handlers.messages[0]).toEqual(message);
  });

  it("reports error on invalid JSON messages", async () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    ws.connect();

    await new Promise((r) => setTimeout(r, 10));

    lastMockWs?.onmessage?.({ data: "not-json" });

    expect(handlers.errors).toContain("Failed to parse WebSocket message");
  });

  it("sends data when connected", async () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    ws.connect();

    await new Promise((r) => setTimeout(r, 10));

    ws.send({ query: "chest pain", patient_id: "uuid-123" });

    expect(lastMockWs?.sentMessages).toHaveLength(1);
    expect(JSON.parse(lastMockWs!.sentMessages[0])).toEqual({
      query: "chest pain",
      patient_id: "uuid-123",
    });
  });

  it("disconnects cleanly", async () => {
    const handlers = createHandlers();
    const ws = new TriageWebSocket("ws://localhost:8080", handlers);
    ws.connect();

    await new Promise((r) => setTimeout(r, 10));

    ws.disconnect();
    expect(ws.state).toBe("disconnected");
    expect(handlers.states).toContain("disconnected");
  });

  it("transitions to error after max reconnect attempts", async () => {
    const handlers = createHandlers();
    const _ws = new TriageWebSocket("ws://localhost:8080", handlers);
    _ws.connect();

    await new Promise((r) => setTimeout(r, 10));

    // Simulate abnormal close (triggers reconnect)
    lastMockWs?.onclose?.({ code: 1006 });
    // After first reconnect attempt
    await new Promise((r) => setTimeout(r, 50));
    lastMockWs?.onclose?.({ code: 1006 });
    await new Promise((r) => setTimeout(r, 100));
    lastMockWs?.onclose?.({ code: 1006 });
    await new Promise((r) => setTimeout(r, 200));

    // After 3 failed reconnects, should be in error state
    // (The timing of exponential backoff may vary, so check eventual state)
    lastMockWs?.onclose?.({ code: 1006 });

    expect(handlers.states).toContain("error");
  });
});
