/**
 * HTTP client for the OpenTriage backend API.
 *
 * Wraps fetch with typed request/response handling and error mapping.
 */

import type {
  ErrorResponse,
  EvalDashboardResponse,
  FeedbackRequest,
  FeedbackResponse,
  HealthResponse,
  TriageRequest,
  TriageResponse,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8080";

/** Error thrown when the API returns a non-OK response. */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly body: ErrorResponse,
  ) {
    super(body.error);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(response: Response, validate?: (data: unknown) => data is T): Promise<T> {
  if (!response.ok) {
    let body: ErrorResponse;
    try {
      body = (await response.json()) as ErrorResponse;
    } catch {
      body = { error: `HTTP ${response.status}: ${response.statusText}` };
    }
    throw new ApiError(response.status, body);
  }
  const data: unknown = await response.json();
  if (validate && !validate(data)) {
    throw new ApiError(response.status, { error: "Invalid response structure from server" });
  }
  return data as T;
}

/** Runtime check that a TriageResponse has the required fields. */
function isTriageResponse(data: unknown): data is TriageResponse {
  if (typeof data !== "object" || data === null) return false;
  const obj = data as Record<string, unknown>;
  return (
    typeof obj.response === "string" &&
    Array.isArray(obj.citations) &&
    typeof obj.confidence === "number" &&
    typeof obj.blocked === "boolean" &&
    Array.isArray(obj.system_errors) &&
    Array.isArray(obj.tool_details)
  );
}

/** POST /api/triage — run a synchronous triage query. */
export async function postTriage(request: TriageRequest): Promise<TriageResponse> {
  const response = await fetch(`${API_BASE}/api/triage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return handleResponse<TriageResponse>(response, isTriageResponse);
}

/** POST /api/feedback — submit thumbs up/down feedback. */
export async function postFeedback(request: FeedbackRequest): Promise<FeedbackResponse> {
  const response = await fetch(`${API_BASE}/api/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return handleResponse<FeedbackResponse>(response);
}

/** GET /health — check backend health. */
export async function healthCheck(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/health`);
  return handleResponse<HealthResponse>(response);
}

/** Returns the configured API base URL. */
export function getApiBaseUrl(): string {
  return API_BASE;
}

/** GET /api/eval/dashboard — fetch eval dashboard data. */
export async function getEvalDashboard(): Promise<EvalDashboardResponse> {
  const response = await fetch(`${API_BASE}/api/eval/dashboard`);
  return handleResponse<EvalDashboardResponse>(response);
}

/** Returns the configured WebSocket base URL. */
export function getWsBaseUrl(): string {
  return process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8080";
}
