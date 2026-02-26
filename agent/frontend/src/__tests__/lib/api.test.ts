import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { postTriage, healthCheck, ApiError } from "@/lib/api";
import type { TriageRequest, TriageResponse, HealthResponse } from "@/lib/types";

const mockTriageResponse: TriageResponse = {
  response: "Based on the patient record, symptoms are consistent with acute bronchitis.",
  citations: ["Condition/abc-123", "MedicationRequest/def-456"],
  classification: "SYMPTOM",
  confidence: 0.85,
  blocked: false,
  verification_findings: [],
  system_errors: [],
  confidence_assessed: true,
  tool_details: [],
  latency_ms: 2340,
  node_timings: { sanitize: 5, classify: 120, synthesize: 800 },
  token_usage: { input_tokens: 3200, output_tokens: 450 },
  cost_usd: 0.023,
};

const mockHealthResponse: HealthResponse = {
  status: "healthy",
  service: "opentriage",
};

describe("postTriage", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends a triage request and returns the response", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(mockTriageResponse), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const request: TriageRequest = {
      query: "Patient reports chest pain and shortness of breath",
      patient_id: "550e8400-e29b-41d4-a716-446655440000",
    };

    const result = await postTriage(request);

    expect(result.response).toContain("acute bronchitis");
    expect(result.classification).toBe("SYMPTOM");
    expect(result.confidence).toBe(0.85);
    expect(result.citations).toHaveLength(2);
    expect(result.blocked).toBe(false);

    expect(fetch).toHaveBeenCalledWith("http://localhost:8080/api/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  });

  it("includes session_id when provided", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(mockTriageResponse), { status: 200 }),
    );

    const request: TriageRequest = {
      query: "Check medications",
      patient_id: "550e8400-e29b-41d4-a716-446655440000",
      session_id: "session-abc",
    };

    await postTriage(request);

    const body = JSON.parse(vi.mocked(fetch).mock.calls[0][1]?.body as string);
    expect(body.session_id).toBe("session-abc");
  });

  it("throws ApiError on 422 validation error", async () => {
    const errorBody = { error: "Validation error", detail: "query too short" };
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(errorBody), { status: 422 }),
    );

    const request: TriageRequest = { query: "", patient_id: "abc" };

    try {
      await postTriage(request);
      expect.fail("Expected ApiError to be thrown");
    } catch (e) {
      expect(e).toBeInstanceOf(ApiError);
      expect((e as ApiError).status).toBe(422);
      expect((e as ApiError).body.error).toBe("Validation error");
    }
  });

  it("throws ApiError on 429 rate limit", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ error: "Rate limit exceeded" }), { status: 429 }),
    );

    const request: TriageRequest = {
      query: "test",
      patient_id: "550e8400-e29b-41d4-a716-446655440000",
    };

    try {
      await postTriage(request);
      expect.fail("Expected ApiError to be thrown");
    } catch (e) {
      expect(e).toBeInstanceOf(ApiError);
      expect((e as ApiError).status).toBe(429);
      expect((e as ApiError).message).toBe("Rate limit exceeded");
    }
  });

  it("handles non-JSON error responses", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response("Internal Server Error", { status: 500, statusText: "Internal Server Error" }),
    );

    const request: TriageRequest = {
      query: "test",
      patient_id: "550e8400-e29b-41d4-a716-446655440000",
    };

    await expect(postTriage(request)).rejects.toThrow(ApiError);
  });
});

describe("healthCheck", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns health status when backend is healthy", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(mockHealthResponse), { status: 200 }),
    );

    const result = await healthCheck();

    expect(result.status).toBe("healthy");
    expect(result.service).toBe("opentriage");
    expect(fetch).toHaveBeenCalledWith("http://localhost:8080/health");
  });

  it("throws ApiError when backend is down", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ error: "Service unavailable" }), { status: 503 }),
    );

    await expect(healthCheck()).rejects.toThrow(ApiError);
  });
});
