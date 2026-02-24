"use client";

import dynamic from "next/dynamic";
import type { TriageResponse } from "@/lib/types";

const ReactMarkdown = dynamic(() => import("react-markdown"), { ssr: false });
import { ConfidenceBadge } from "./ConfidenceBadge";
import { ClassificationTag } from "./ClassificationTag";
import { CitationList } from "./CitationList";
import { SafetyAlert } from "./SafetyAlert";
import { FindingsList } from "./FindingsList";
import { MetricsPanel } from "@/components/metrics/MetricsPanel";
import { FeedbackButtons } from "./FeedbackButtons";

interface TriageResultProps {
  response: TriageResponse;
  messageId?: string;
  currentFeedback?: "up" | "down";
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
}

/** Rich triage response rendering with confidence, citations, and safety. */
export function TriageResult({ response, messageId, currentFeedback, onFeedback }: TriageResultProps) {
  const hasFindings = response.verification_findings.length > 0;

  return (
    <div className="space-y-3">
      {response.blocked && <SafetyAlert message={response.response} />}

      {!response.blocked && (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <ClassificationTag classification={response.classification} />
            <ConfidenceBadge confidence={response.confidence} />
          </div>

          <div className="prose prose-sm max-w-none text-slate-800">
            <ReactMarkdown>{response.response}</ReactMarkdown>
          </div>
        </>
      )}

      <CitationList citations={response.citations} />

      {hasFindings && <FindingsList findings={response.verification_findings} />}

      <MetricsPanel response={response} />

      {messageId && onFeedback && (
        <FeedbackButtons
          messageId={messageId}
          currentFeedback={currentFeedback}
          onFeedback={onFeedback}
        />
      )}
    </div>
  );
}
