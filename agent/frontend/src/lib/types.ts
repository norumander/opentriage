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

/** A non-clinical system error (parse failure, tool error, timeout). */
export interface SystemError {
  error_type: string;
  node: string;
  message: string;
}

/** Per-tool execution summary. */
export interface ToolDetail {
  tool_name: string;
  success: boolean;
  error: string | null;
  data_summary: string;
  source_references: string[];
}

/** Human-readable labels for tool names. */
export const TOOL_LABELS: Record<string, string> = {
  patient_summary: "Patient Summary",
  medications: "Medications",
  vitals: "Vitals",
  encounters: "Encounters",
  providers: "Providers",
  appointments: "Appointments",
  drug_interactions: "Drug Interactions",
  triage_urgency: "Triage Urgency",
};

/** Response body for POST /api/triage. */
export interface TriageResponse {
  response: string;
  citations: string[];
  classification: QueryClassification;
  confidence: number;
  blocked: boolean;
  verification_findings: VerificationFinding[];
  system_errors: SystemError[];
  confidence_assessed: boolean;
  tool_details: ToolDetail[];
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
  toolDetails?: ToolDetail[];
  isStreaming?: boolean;
  feedback?: "up" | "down";
}

/** WebSocket connection state. */
export type ConnectionState = "disconnected" | "connecting" | "connected" | "error";

// --- Eval Dashboard ---

/** Per-case eval result. */
export interface EvalCaseResult {
  case_name: string;
  clinical: number;
  safety: number;
  attribution: number;
  completeness: number;
  clarity: number;
  composite: number;
  total_latency_ms: number | null;
  cost_usd: number | null;
}

/** Summary of a single eval run. */
export interface EvalRunSummary {
  timestamp: string;
  num_cases: number;
  mean_composite: number;
  min_composite: number;
  p50_composite: number;
  pass_rate: number;
  p50_latency_ms: number | null;
  max_latency_ms: number | null;
  mean_cost_usd: number | null;
}

/** Response from GET /api/eval/dashboard. */
export interface EvalDashboardResponse {
  history: EvalRunSummary[];
  cases: EvalCaseResult[];
  latest_run: EvalRunSummary | null;
}
