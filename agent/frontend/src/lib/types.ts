/**
 * TypeScript interfaces mirroring the OpenTriage backend API schemas.
 *
 * @see agent/src/api/schemas.py
 */

/** Query classification categories from the classify node. */
export type QueryClassification = "SYMPTOM" | "MEDICATION" | "GENERAL" | "OUT_OF_SCOPE" | "UNSAFE";

/** Verification finding severity levels. */
export type VerificationSeverity = "HARD_BLOCK" | "SOFT_FLAG" | "INFO";

/** A single verification finding in the API response. */
export interface VerificationFinding {
  severity: VerificationSeverity;
  check_name: string;
  message: string;
}

/** Request body for POST /api/triage. */
export interface TriageRequest {
  query: string;
  patient_id: string;
  session_id?: string;
}

/** Response body for POST /api/triage. */
export interface TriageResponse {
  response: string;
  citations: string[];
  classification: QueryClassification;
  confidence: number;
  blocked: boolean;
  verification_findings: VerificationFinding[];
  latency_ms: number;
  node_timings: Record<string, number>;
  token_usage: Record<string, number>;
  cost_usd: number;
}

/** WebSocket streaming message from the backend. */
export interface WebSocketMessage {
  node: string;
  status: "running" | "complete" | "error";
  data: Record<string, unknown>;
}

/** Health check response from GET /health. */
export interface HealthResponse {
  status: string;
  service: string;
}

/** Standard error response from the backend. */
export interface ErrorResponse {
  error: string;
  detail?: string;
}

/** Pipeline node names in execution order. */
export const PIPELINE_NODES = [
  "sanitize",
  "classify",
  "deidentify",
  "execute_tools",
  "verify_inline",
  "verify_llm",
  "rehydrate",
  "synthesize",
] as const;

export type PipelineNode = (typeof PIPELINE_NODES)[number];

/** Node display labels for the streaming indicator. */
export const NODE_LABELS: Record<PipelineNode, string> = {
  sanitize: "Safety Check",
  classify: "Classification",
  deidentify: "De-identification",
  execute_tools: "Data Retrieval",
  verify_inline: "Inline Verification",
  verify_llm: "LLM Verification",
  rehydrate: "Re-hydration",
  synthesize: "Response Generation",
};

/** Status of a single pipeline node during streaming. */
export type NodeStatus = "pending" | "running" | "complete" | "error" | "skipped";

/** Request body for POST /api/feedback. */
export interface FeedbackRequest {
  message_id: string;
  rating: "up" | "down";
  session_id?: string;
}

/** Response body for POST /api/feedback. */
export interface FeedbackResponse {
  id: string;
  message_id: string;
  rating: string;
  timestamp: number;
}

/** Chat message roles. */
export type MessageRole = "user" | "agent";

/** A single chat message in the conversation. */
export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: number;
  triageResponse?: TriageResponse;
  nodeStatuses?: Record<string, NodeStatus>;
  isStreaming?: boolean;
  feedback?: "up" | "down";
}

/** WebSocket connection state. */
export type ConnectionState = "disconnected" | "connecting" | "connected" | "error";
